"""Opt-in MySQL 8 integration tests. Each run creates a new local schema.

Set RUN_INCREMENT2_MYSQL=1, MYSQL_TEST_USER and MYSQL_TEST_PASSWORD.
MYSQL_TEST_PORT defaults to 3306. No existing schema is selected or removed.
"""

import io
import json
import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

import mysql.connector

import attendance_service
from app import create_app_from_connection
from bootstrap_admin import create_initial_admin
from database import Connection


SQL_DIR = Path(__file__).resolve().parents[1] / "src" / "database"


def statements(filename):
    # The two project scripts contain simple DDL/DML and full-line comments.
    lines = (SQL_DIR / filename).read_text(encoding="utf-8").splitlines()
    sql = "\n".join(line for line in lines if not line.lstrip().startswith("--"))
    return [part.strip() for part in sql.split(";") if part.strip()]


def request(db, method, path, token=None, data=None):
    route, _, query = path.partition("?")
    raw = json.dumps(data).encode() if data is not None else b""
    env = {"REQUEST_METHOD": method, "PATH_INFO": "/api/" + route, "QUERY_STRING": query,
           "wsgi.input": io.BytesIO(raw), "CONTENT_LENGTH": str(len(raw)),
           "CONTENT_TYPE": "application/json"}
    if token:
        env["HTTP_AUTHORIZATION"] = "Bearer " + token
    status = []
    body = create_app_from_connection(db)(env, lambda code, headers: status.append(int(code[:3])))
    return status[0], json.loads(b"".join(body))


@unittest.skipUnless(os.getenv("RUN_INCREMENT2_MYSQL") == "1", "opt-in Increment 2 MySQL suite")
class Increment2MySQL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getenv("MYSQL_TEST_USER") or not os.getenv("MYSQL_TEST_PASSWORD"):
            raise RuntimeError("Set MYSQL_TEST_USER and MYSQL_TEST_PASSWORD for local testing")
        cls.options = dict(host="127.0.0.1", port=int(os.getenv("MYSQL_TEST_PORT", "3306")),
                           user=os.environ["MYSQL_TEST_USER"], password=os.environ["MYSQL_TEST_PASSWORD"],
                           connection_timeout=5, read_timeout=12, write_timeout=12,
                           charset="utf8mb4", time_zone="+00:00", autocommit=False)
        name = "gp08_i2_test_" + uuid4().hex
        # Never execute the project's CREATE DATABASE or USE statements.
        create, use, *tables = statements("schema.sql")
        seed_use, *seed = statements("seed.sql")
        if (not create.startswith("CREATE DATABASE ") or use != seed_use
                or not use.startswith("USE ") or not all(s.startswith("CREATE TABLE ") for s in tables)
                or len(seed) != 1 or not seed[0].startswith("INSERT INTO roles ")):
            raise RuntimeError("Review schema and seed scripts before running integration tests")
        with mysql.connector.connect(**cls.options) as raw, raw.cursor() as cur:
            cur.execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            print(f"Created isolated schema {name} on MySQL {raw.server_info}", flush=True)
            raw.database = name
            for statement in tables + seed:
                cur.execute(statement)
            raw.commit()
        cls.options["database"] = name
        cls.admin = dict(email=uuid4().hex + "@example.invalid", password=secrets.token_urlsafe(24))
        with closing(Connection(mysql.connector.connect(**cls.options))) as db:
            create_initial_admin(db, "Test Administrator", **cls.admin)

    @contextmanager
    def connection(self):
        with closing(Connection(mysql.connector.connect(**self.options))) as db:
            with closing(db.cursor()) as cur:
                cur.execute("SET SESSION innodb_lock_wait_timeout = 5")
            yield db

    def api(self, method, path, expected, token=None, data=None):
        with self.connection() as db:
            code, result = request(db, method, path, token, data)
        self.assertEqual(code, expected, f"{method} {path} returned {code}")
        return result

    def rows(self, sql, params=()):
        with self.connection() as db, closing(db.cursor()) as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def account(self, organizer=False, method="PATCH"):
        email = uuid4().hex + "@example.invalid"
        credentials = dict(email=email, password=secrets.token_urlsafe(24))
        registered = self.api("POST", "auth/register", 201, data=dict(credentials, name="Test User"))
        self.assertEqual(registered["role"]["role_name"], "Volunteer")
        uid = registered["user_id"]
        if organizer:
            admin = self.api("POST", "auth/login", 200, data=self.admin)
            path = f"admin/users/{uid}/role" if method == "PATCH" else "admin/users/role"
            body = {"role": "EVENT_ORGANIZER"}
            if method == "POST":
                body["user_id"] = uid
            updated = self.api(method, path, 200, admin["access_token"], body)
            self.assertEqual(updated["user_id"], uid)
            self.assertEqual(updated["role"]["role_name"], "Event Organizer")
            self.assertEqual(self.rows("SELECT r.role_name FROM users u JOIN roles r ON u.role_id=r.role_id "
                                       "WHERE u.user_id=?", (uid,)), [("Event Organizer",)])
        login = self.api("POST", "auth/login", 200, data=credentials)
        self.assertEqual(login["user"]["user_id"], uid)
        self.assertEqual(login["user"]["role"]["role_name"], "Event Organizer" if organizer else "Volunteer")
        self.assertNotIn("password_hash", login["user"])
        return uid, login["access_token"]

    def event(self, capacity=2, method="PATCH", event_date="2032-05-12"):
        self.owner, self.organizer = self.account(organizer=True, method=method)
        self.title = "Park " + uuid4().hex
        self.fields = dict(title=self.title, description="Collect litter", event_date=event_date,
                           location="Amman", required_capacity=capacity)
        created = self.api("POST", "events", 201, self.organizer, self.fields)
        self.assertGreater(created["event_id"], 0)
        self.assertEqual(created["organizer_user_id"], self.owner)
        self.assertEqual(created["status"], "Open")
        self.eid = created["event_id"]
        self.path = f"events/{self.eid}"
        self.apply = self.path + "/applications"

    def visible(self, expected):
        for path in ("events", "events/search?q=" + self.title.split()[1]):
            events = self.api("GET", path, 200)["events"]
            self.assertEqual(self.eid in [e["event_id"] for e in events], expected)

    def state(self):
        return self.rows("SELECT status, required_capacity, (SELECT COUNT(*) FROM event_applications "
                         "WHERE event_id=? AND status='Pending') FROM events WHERE event_id=?",
                         (self.eid, self.eid))[0]

    def test_schema(self):
        tables = self.rows("SELECT table_name, engine FROM information_schema.tables "
                           "WHERE table_schema=DATABASE()")
        engines = dict(tables)
        for name in ("roles", "users", "user_sessions", "events", "event_applications"):
            with self.subTest(table=name):
                self.assertIn(name, engines)
                self.assertEqual(engines[name], "InnoDB")
        self.assertEqual(self.rows("SELECT column_name FROM information_schema.statistics "
                                   "WHERE table_schema=DATABASE() AND table_name='event_applications' "
                                   "AND index_name='uq_applications_volunteer_event' AND non_unique=0 "
                                   "ORDER BY seq_in_index"), [("volunteer_user_id",), ("event_id",)])

    def test_admin_promotion_and_event_creation(self):
        for method in ("PATCH", "POST"):
            with self.subTest(method=method):
                self.event(method=method)
                self.assertEqual(self.rows("SELECT organizer_user_id FROM events WHERE event_id=?",
                                           (self.eid,)), [(self.owner,)])

    def test_role_assignment_requires_administrator(self):
        uid, volunteer = self.account()
        _, organizer = self.account(organizer=True)
        for method, path in (("PATCH", f"admin/users/{uid}/role"), ("POST", "admin/users/role")):
            body = {"role": "EVENT_ORGANIZER"}
            if method == "POST":
                body["user_id"] = uid
            with self.subTest(method=method):
                self.api(method, path, 401, data=body)
                self.api(method, path, 401, "invalid", body)
                self.api(method, path, 403, volunteer, body)
                self.api(method, path, 403, organizer, body)
                self.assertEqual(self.rows("SELECT r.role_name FROM users u JOIN roles r ON u.role_id=r.role_id "
                                           "WHERE u.user_id=?", (uid,)), [("Volunteer",)])

    def test_admin_edits_and_deletes_accounts(self):
        admin = self.api("POST", "auth/login", 200, data=self.admin)
        token, admin_id = admin["access_token"], admin["user"]["user_id"]
        uid, volunteer = self.account()
        path, email = f"admin/users/{uid}", uuid4().hex + "@example.invalid"
        self.api("PATCH", path, 403, volunteer, {"full_name": "No"})
        saved = self.api("PATCH", path, 200, token, {"full_name": "New Name", "email": email})
        self.assertEqual((saved["full_name"], saved["email"]), ("New Name", email))
        self.api("PATCH", path, 409, token, {"email": self.admin["email"]})
        self.api("PATCH", path, 400, token, {"role_id": 1})
        self.api("DELETE", f"admin/users/{admin_id}", 400, token)
        self.api("DELETE", path, 200, token)
        self.api("DELETE", path, 404, token)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM user_sessions WHERE user_id=?", (uid,)), [(0,)])
        self.api("GET", "me/tasks", 401, volunteer)

        self.event()
        applicant, applicant_token = self.account()
        self.api("POST", self.apply, 201, applicant_token)
        for user_id in (self.owner, applicant):
            self.api("DELETE", f"admin/users/{user_id}", 409, token)
        first = self.api("GET", "admin/users?limit=1", 200, token)["users"]
        second = self.api("GET", "admin/users?limit=1&offset=1", 200, token)["users"]
        self.assertEqual((len(first), len(second)), (1, 1))
        self.assertLess(first[0]["user_id"], second[0]["user_id"])

    def test_organizer_reloads_saved_tasks_and_attendance(self):
        self.event()
        uid, volunteer = self.account()
        saved = self.api("POST", self.apply, 201, volunteer)
        tasks, attendance = self.path + "/tasks", self.path + "/attendance"
        self.assertEqual(self.api("GET", tasks, 200, self.organizer), {"tasks": []})
        self.assertEqual(self.api("GET", attendance, 200, self.organizer), {"attendance_records": []})
        self.api("PATCH", f"applications/{saved['application_id']}/decision", 200, self.organizer,
                 {"decision": "Approved"})
        task = self.api("POST", tasks, 201, self.organizer,
                        {"volunteer_user_id": uid, "task_name": "Setup", "task_description": "Chairs"})
        record = self.api("PUT", f"{attendance}/{uid}", 200, self.organizer, {"attendance_status": "Present"})
        self.api("PATCH", f"{attendance}/{uid}/hours", 200, self.organizer, {"hours": "2.5"})
        self.assertEqual(self.api("GET", tasks, 200, self.organizer)["tasks"],
                         [dict(task, full_name="Test User")])
        self.assertEqual(self.api("GET", attendance, 200, self.organizer)["attendance_records"],
                         [dict(record, hours="2.50")])
        _, other = self.account(organizer=True)
        for path in (tasks, attendance):
            self.api("GET", path, 401)
            self.api("GET", path, 403, volunteer)
            self.api("GET", path, 403, other)
        self.api("GET", f"events/{2**63}/tasks", 404, self.organizer)
        with self.assertRaises(mysql.connector.Error):
            self.rows("UPDATE attendance SET attendance_status='Maybe' WHERE volunteer_user_id=?", (uid,))

    def test_access_and_ownership(self):
        self.event()
        _, other = self.account(organizer=True)
        _, volunteer = self.account()
        self.api("POST", "events", 401, data=self.fields)
        self.api("POST", "events", 403, volunteer, self.fields)
        self.api("PATCH", self.path, 403, other, {"location": "Other"})
        self.api("PATCH", self.path + "/cancel", 403, other)
        self.api("POST", self.apply, 403, self.organizer)
        self.api("POST", self.apply, 401)
        self.api("POST", self.apply, 400, volunteer, {"volunteer_user_id": self.owner})
        self.api("POST", "auth/logout", 200, volunteer)
        self.api("POST", self.apply, 401, volunteer)
        self.assertEqual(self.state(), ("Open", 2, 0))

    def test_edit_browse_search_details(self):
        self.event()
        self.api("PATCH", self.path, 200, self.organizer, {"location": "Irbid", "required_capacity": 5})
        self.visible(True)
        details = self.api("GET", self.path, 200)
        self.assertEqual(details, dict(self.fields, event_id=self.eid, location="Irbid",
                                       required_capacity=5, available_capacity=5, status="Open"))
        for query, match in (("q=litter&date=2032-05-12&location=irb", True),
                             ("q=litter&date=2032-05-13", False), ("q=litter&location=Amman", False)):
            results = self.api("GET", "events/search?" + query, 200)["events"]
            self.assertEqual(details in results, match)

    def test_applications_and_capacity(self):
        self.event(3)
        uid, first = self.account()
        _, second = self.account()
        _, third = self.account()
        saved = self.api("POST", self.apply, 201, first)
        self.assertGreater(saved["application_id"], 0)
        row = self.rows("SELECT volunteer_user_id, event_id, status, submitted_at "
                        "FROM event_applications WHERE application_id=?", (saved["application_id"],))[0]
        self.assertEqual(row[:3], (uid, self.eid, "Pending"))
        self.assertIsInstance(row[3], datetime)
        self.assertEqual(saved, dict(application_id=saved["application_id"], volunteer_user_id=uid,
                                     event_id=self.eid, status="Pending", submitted_at=row[3].isoformat()))
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 2)
        self.api("POST", self.apply, 409, first)
        self.api("POST", self.apply, 201, second)
        self.api("PATCH", self.path, 409, self.organizer, {"required_capacity": 1})
        self.assertEqual(self.state(), ("Open", 3, 2))
        self.api("PATCH", self.path, 200, self.organizer, {"required_capacity": 2})
        self.api("POST", self.apply, 409, third)
        self.assertEqual(self.state(), ("Open", 2, 2))
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 0)
        self.visible(False)

    def test_cancel_preserves_reservations(self):
        self.event()
        _, first = self.account()
        _, second = self.account()
        saved = self.api("POST", self.apply, 201, first)
        self.visible(True)
        self.api("PATCH", self.path + "/cancel", 200, self.organizer)
        self.api("POST", self.apply, 409, second)
        self.api("PATCH", self.path, 409, self.organizer, {"location": "Other"})
        self.assertEqual(self.state(), ("Cancelled", 2, 1))
        self.assertEqual(self.rows("SELECT application_id FROM event_applications WHERE event_id=?",
                                   (self.eid,)), [(saved["application_id"],)])
        self.visible(False)
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 0)

    def test_real_rollback_and_unique_constraint(self):
        self.event()
        uid, volunteer = self.account()
        self.api("POST", self.apply, 201, volunteer)
        with self.connection() as db, closing(db.cursor()) as cur:
            # A prior uncommitted change proves the service explicitly rolls back
            # on conflict. Check it before connection cleanup could mask a bug.
            cur.execute("UPDATE events SET title='rollback marker' WHERE event_id=?", (self.eid,))
            self.assertEqual(cur.rowcount, 1)
            self.assertEqual(request(db, "POST", self.apply, volunteer)[0], 409)
            cur.execute("SELECT title FROM events WHERE event_id=?", (self.eid,))
            self.assertEqual(cur.fetchall(), [(self.title,)])
            with self.assertRaises(mysql.connector.IntegrityError) as duplicate:
                cur.execute("INSERT INTO event_applications (volunteer_user_id,event_id) VALUES (?,?)",
                            (uid, self.eid))
            self.assertEqual(duplicate.exception.errno, 1062)
        self.assertEqual(self.state(), ("Open", 2, 1))

    def race(self, left, right):
        # The barrier only aligns requests. InnoDB provides all row locking.
        start = Barrier(2, timeout=8)

        def run(args):
            with self.connection() as db:
                with closing(db.cursor()) as cur:
                    # Establish both read snapshots before either request writes.
                    cur.execute("SELECT CONNECTION_ID(), required_capacity FROM events WHERE event_id=?",
                                (self.eid,))
                    session_id, _ = cur.fetchone()
                start.wait()
                code, _ = request(db, *args)
                return session_id, code

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run, args) for args in (left, right)]
            (session1, code1), (session2, code2) = [f.result(timeout=30) for f in futures]
        self.assertNotEqual(session1, session2)
        return code1, code2

    def submit_for_decision(self):
        _, token = self.account()
        application = self.api("POST", self.apply, 201, token)
        return token, f"applications/{application['application_id']}/decision"

    def test_decisions_preserve_capacity_and_uniqueness(self):
        self.event(2)
        first, approve = self.submit_for_decision()
        second, reject = self.submit_for_decision()
        _, other = self.account(organizer=True)
        _, third = self.account()
        self.api("PATCH", approve, 403, other, {"decision": "Approved"})
        result = self.api("PATCH", approve, 200, self.organizer, {"decision": "Approved"})
        self.assertEqual(result["status"], "Approved")
        self.api("PATCH", approve, 409, self.organizer, {"decision": "Rejected"})
        self.visible(False)
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 0)
        self.api("POST", self.apply, 409, third)
        self.api("PATCH", self.path, 409, self.organizer, {"required_capacity": 1})
        self.api("PATCH", reject, 200, self.organizer, {"decision": "Rejected"})
        self.visible(True)
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 1)
        for token, status in ((first, "Approved"), (second, "Rejected")):
            history = self.api("GET", "me/applications", 200, token)["applications"]
            self.assertEqual([a["status"] for a in history], [status])
            self.api("POST", self.apply, 409, token)
        self.api("POST", self.apply, 201, third)
        self.visible(False)

    def test_race_approvals_at_limit(self):
        self.event(2)
        _, left = self.submit_for_decision()
        _, right = self.submit_for_decision()
        # Seed an oversubscribed event to exercise the independent approval limit.
        with self.connection() as db, closing(db.cursor()) as cur:
            cur.execute("UPDATE events SET required_capacity=1 WHERE event_id=?", (self.eid,))
            db.commit()
        def approve(path):
            return ("PATCH", path, self.organizer, {"decision": "Approved"})

        codes = self.race(approve(left), approve(right))
        self.assertCountEqual(codes, [200, 409])
        remaining = right if codes[0] == 200 else left
        self.assertEqual(self.state(), ("Open", 1, 1))
        self.api("PATCH", remaining, 200, self.organizer, {"decision": "Rejected"})
        self.assertEqual(self.rows("SELECT status FROM event_applications WHERE event_id=? ORDER BY status",
                                   (self.eid,)), [("Approved",), ("Rejected",)])
        self.visible(False)

    def test_race_decisions_on_same_application(self):
        self.event(1)
        _, path = self.submit_for_decision()
        codes = self.race(("PATCH", path, self.organizer, {"decision": "Approved"}),
                          ("PATCH", path, self.organizer, {"decision": "Rejected"}))
        self.assertCountEqual(codes, [200, 409])
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], int(codes[1] == 200))

    def test_tasks_require_same_event_approval_and_allow_multiple(self):
        self.event(1)
        uid, token = self.account()
        task = dict(volunteer_user_id=uid, task_name=" Welcome ", task_description="Greet guests")
        path = self.path + "/tasks"
        self.api("POST", path, 409, self.organizer, task)
        app = self.api("POST", self.apply, 201, token)
        self.api("POST", path, 409, self.organizer, task)
        self.api("PATCH", f"applications/{app['application_id']}/decision", 200,
                 self.organizer, {"decision": "Approved"})
        _, other = self.account(organizer=True)
        self.api("POST", path, 403, other, task)
        self.api("POST", path, 403, token, task)
        second = self.api("POST", "events", 201, self.organizer, dict(self.fields, title="Another event"))
        other_path = f"events/{second['event_id']}"
        self.api("POST", other_path + "/tasks", 409, self.organizer, task)
        rejected = self.api("POST", other_path + "/applications", 201, token)
        self.api("PATCH", f"applications/{rejected['application_id']}/decision", 200,
                 self.organizer, {"decision": "Rejected"})
        self.api("POST", other_path + "/tasks", 409, self.organizer, task)
        ids = []
        for _ in range(2):
            saved = self.api("POST", path, 201, self.organizer, task)
            ids.append(saved["task_assignment_id"])
            self.assertEqual(saved, dict(task, task_name="Welcome", task_assignment_id=ids[-1], event_id=self.eid))
        self.assertNotEqual(*ids)
        self.assertEqual(self.rows("SELECT task_assignment_id, event_id, task_name, task_description "
                                   "FROM task_assignments WHERE volunteer_user_id=? ORDER BY task_assignment_id",
                                   (uid,)), [(key, self.eid, "Welcome", "Greet guests") for key in sorted(ids)])
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 0)

    def test_my_tasks_are_private_and_ordered_across_events(self):
        self.event(2)
        first = self.eid
        second = self.api("POST", "events", 201, self.organizer, dict(self.fields, title="Second"))["event_id"]
        uid, token = self.account()
        other_id, other = self.account()
        self.assertEqual(self.api("GET", "me/tasks", 200, token), {"tasks": []})

        def assign(event_id, volunteer_id, session, names):
            app = self.api("POST", f"events/{event_id}/applications", 201, session)
            self.api("PATCH", f"applications/{app['application_id']}/decision", 200,
                     self.organizer, {"decision": "Approved"})
            tasks = []
            for name in names:
                saved = self.api("POST", f"events/{event_id}/tasks", 201, self.organizer,
                                 dict(volunteer_user_id=volunteer_id, task_name=name, task_description="Details"))
                tasks.append(dict(task_assignment_id=saved["task_assignment_id"], event_id=event_id,
                                  task_name=name, task_description="Details"))
            return tasks

        later = assign(second, uid, token, ["Cleanup"])
        private = assign(first, other_id, other, ["Check-in"])
        earlier = assign(first, uid, token, ["Welcome", "Setup"])
        self.assertEqual(self.api("GET", "me/tasks", 200, token), {"tasks": earlier + later})
        self.assertEqual(self.api("GET", "me/tasks", 200, other), {"tasks": private})
        self.api("GET", "me/tasks", 403, self.organizer)
        self.api("GET", f"me/tasks?volunteer_user_id={other_id}", 400, token)
        self.api("GET", "me/tasks", 400, token, {"volunteer_user_id": other_id})

    def test_race_approval_and_task_assignment(self):
        self.event(1)
        uid, token = self.account()
        app = self.api("POST", self.apply, 201, token)
        decision = f"applications/{app['application_id']}/decision"
        task = dict(volunteer_user_id=uid, task_name="Setup", task_description="Arrange chairs")
        approval, assignment = self.race(("PATCH", decision, self.organizer, {"decision": "Approved"}),
                                         ("POST", self.path + "/tasks", self.organizer, task))
        self.assertEqual(approval, 200)
        self.assertIn(assignment, (201, 409))
        self.assertEqual(self.rows("SELECT COUNT(*) FROM task_assignments WHERE event_id=?", (self.eid,)),
                         [(int(assignment == 201),)])

    def attendance_fixture(self):
        self.event()
        uid, token = self.account()
        app = self.api("POST", self.apply, 201, token)
        self.api("PATCH", f"applications/{app['application_id']}/decision", 200,
                 self.organizer, {"decision": "Approved"})
        return uid, token, f"{self.path}/attendance/{uid}"

    def test_attendance_preserves_hours_and_rolls_back(self):
        uid, token, path = self.attendance_fixture()
        present = {"attendance_status": "Present"}
        absent = {"attendance_status": "Absent"}
        _, other = self.account(organizer=True)
        self.api("PUT", path, 403, other, present)
        self.api("PUT", path, 403, token, present)
        second = self.api("POST", "events", 201, self.organizer, dict(self.fields, title="Second"))
        base = f"events/{second['event_id']}"
        other_path = f"{base}/attendance/{uid}"
        self.api("PUT", other_path, 409, self.organizer, present)
        app = self.api("POST", base + "/applications", 201, token)
        self.api("PUT", other_path, 409, self.organizer, present)
        self.api("PATCH", f"applications/{app['application_id']}/decision", 200,
                 self.organizer, {"decision": "Rejected"})
        self.api("PUT", other_path, 409, self.organizer, present)
        self.assertEqual(self.rows("SELECT attendance_id FROM attendance WHERE volunteer_user_id=?", (uid,)), [])

        saved = self.api("PUT", path, 200, self.organizer, present)
        self.assertEqual(saved, dict(present, attendance_id=saved["attendance_id"], event_id=self.eid,
                                     volunteer_user_id=uid, hours="0.00"))
        self.assertEqual(self.api("PUT", path, 200, self.organizer, present), saved)
        # Seed existing hours without introducing an hours API.
        with self.connection() as db, closing(db.cursor()) as cur:
            cur.execute("UPDATE attendance SET hours=3.25 WHERE attendance_id=?", (saved["attendance_id"],))
            db.commit()
        updated = self.api("PUT", path, 200, self.organizer, absent)
        self.assertEqual(updated, dict(saved, attendance_status="Absent", hours="3.25"))
        with self.connection() as db, patch.object(db, "commit", side_effect=RuntimeError("private")):
            code, _ = request(db, "PUT", path, self.organizer, present)
            self.assertEqual(code, 500)
            with closing(db.cursor()) as cur:
                cur.execute("SELECT attendance_status, hours FROM attendance WHERE volunteer_user_id=?", (uid,))
                self.assertEqual(cur.fetchall(), [("Absent", 3.25)])

    def test_race_attendance_on_same_volunteer(self):
        uid, _, path = self.attendance_fixture()
        codes = self.race(("PUT", path, self.organizer, {"attendance_status": "Present"}),
                          ("PUT", path, self.organizer, {"attendance_status": "Absent"}))
        self.assertEqual(codes, (200, 200))
        rows = self.rows("SELECT attendance_status, hours FROM attendance "
                         "WHERE event_id=? AND volunteer_user_id=?", (self.eid, uid))
        self.assertIn(rows, [[("Present", 0)], [("Absent", 0)]])

    def test_hours_replace_across_events_and_rollback(self):
        uid, token, path = self.attendance_fixture()
        hours_path = path + "/hours"
        self.api("PATCH", hours_path, 404, self.organizer, {"hours": 1})
        first = self.api("PUT", path, 200, self.organizer, {"attendance_status": "Absent"})
        for value, expected in [(0, "0.00"), (1.25, "1.25"), ("999.99", "999.99"), (999.99, "999.99")]:
            result = self.api("PATCH", hours_path, 200, self.organizer, {"hours": value})
            self.assertEqual(result, dict(first, hours=expected, total_hours=expected))
        self.api("PATCH", hours_path, 403, token, {"hours": 1})
        _, other = self.account(organizer=True)
        self.api("PATCH", hours_path, 403, other, {"hours": 1})
        second = self.api("POST", "events", 201, self.organizer, dict(self.fields, title="Second"))
        base = f"events/{second['event_id']}"
        attendance = f"{base}/attendance/{uid}"
        target = attendance + "/hours"
        self.api("PATCH", target, 409, self.organizer, {"hours": 1})
        app = self.api("POST", base + "/applications", 201, token)
        self.api("PATCH", target, 409, self.organizer, {"hours": 1})
        self.api("PATCH", f"applications/{app['application_id']}/decision", 200,
                 self.organizer, {"decision": "Approved"})
        saved = self.api("PUT", attendance, 200, self.organizer, {"attendance_status": "Present"})
        result = self.api("PATCH", target, 200, self.organizer, {"hours": "2.50"})
        self.assertEqual(result, dict(saved, hours="2.50", total_hours="1002.49"))
        with self.connection() as db, patch.object(db, "commit", side_effect=RuntimeError("private")):
            code, _ = request(db, "PATCH", target, self.organizer, {"hours": 4})
            self.assertEqual(code, 500)
            with closing(db.cursor()) as cur:
                cur.execute("SELECT hours FROM attendance WHERE attendance_id=?", (saved["attendance_id"],))
                self.assertEqual(str(cur.fetchone()[0]), "2.50")

    def test_race_attendance_and_hours(self):
        uid, _, path = self.attendance_fixture()
        saved = self.api("PUT", path, 200, self.organizer, {"attendance_status": "Present"})
        codes = self.race(("PUT", path, self.organizer, {"attendance_status": "Absent"}),
                          ("PATCH", path + "/hours", self.organizer, {"hours": "3.75"}))
        self.assertEqual(codes, (200, 200))
        self.assertEqual(self.rows("SELECT attendance_id, attendance_status, hours FROM attendance "
                                   "WHERE event_id=? AND volunteer_user_id=?", (self.eid, uid)),
                         [(saved["attendance_id"], "Absent", 3.75)])

    def test_race_hours_same_volunteer_different_organizers(self):
        uid, token, first = self.attendance_fixture()
        self.api("PUT", first, 200, self.organizer, {"attendance_status": "Present"})
        _, other = self.account(organizer=True)
        event = self.api("POST", "events", 201, other, dict(self.fields, title="Second"))
        base = f"events/{event['event_id']}"
        app = self.api("POST", base + "/applications", 201, token)
        self.api("PATCH", f"applications/{app['application_id']}/decision", 200, other, {"decision": "Approved"})
        second = f"{base}/attendance/{uid}"
        self.api("PUT", second, 200, other, {"attendance_status": "Present"})

        start = Barrier(2, timeout=8)
        original = attendance_service._lock_approved

        def synchronized(*args):
            # Both organizers hold their distinct event and approval locks before
            # competing for the same volunteer. All locks are real InnoDB locks.
            original(*args)
            start.wait()

        def update(path, organizer, hours):
            with self.connection() as db, patch.object(db, "rollback", wraps=db.rollback) as rollback:
                code, body = request(db, "PATCH", path + "/hours", organizer, {"hours": hours})
                return code, body.get("total_hours"), rollback.call_count

        with patch.object(attendance_service, "_lock_approved", synchronized), ThreadPoolExecutor(2) as pool:
            left = pool.submit(update, first, self.organizer, "2.25")
            right = pool.submit(update, second, other, "3.50")
            results = left.result(timeout=20), right.result(timeout=20)

        rows = self.rows("SELECT hours FROM attendance WHERE volunteer_user_id=? ORDER BY event_id", (uid,))
        self.assertIn(results, [((200, "2.25", 0), (200, "5.75", 0)), ((200, "5.75", 0), (200, "3.50", 0))])
        self.assertEqual([str(row[0]) for row in rows], ["2.25", "3.50"])
        with self.connection() as db:
            self.assertEqual(str(attendance_service.AttendanceService(db).calculate_total_hours(uid)), "5.75")

    def test_my_attendance_is_private_and_ordered_across_events(self):
        uid, token, path = self.attendance_fixture()
        self.assertEqual(self.api("GET", "me/attendance", 200, token),
                         {"attendance_records": [], "total_hours": "0.00"})
        other_id, other = self.account()
        second = self.api("POST", "events", 201, self.organizer, dict(self.fields, title="Second"))

        def approve(event_id, session):
            app = self.api("POST", f"events/{event_id}/applications", 201, session)
            self.api("PATCH", f"applications/{app['application_id']}/decision", 200, self.organizer,
                     {"decision": "Approved"})

        def record(target, status, hours):
            saved = self.api("PUT", target, 200, self.organizer, {"attendance_status": status})
            self.api("PATCH", target + "/hours", 200, self.organizer, {"hours": hours})
            return dict(attendance_id=saved["attendance_id"], event_id=saved["event_id"],
                        attendance_status=status, hours=hours)

        approve(second["event_id"], token)
        approve(self.eid, other)
        later = record(f"events/{second['event_id']}/attendance/{uid}", "Absent", "2.50")
        private = record(f"{self.path}/attendance/{other_id}", "Present", "4.75")
        earlier = record(path, "Present", "999.99")
        self.assertEqual(self.api("GET", "me/attendance", 200, token),
                         {"attendance_records": [earlier, later], "total_hours": "1002.49"})
        self.assertEqual(self.api("GET", "me/attendance", 200, other),
                         {"attendance_records": [private], "total_hours": "4.75"})
        self.api("GET", "me/attendance", 403, self.organizer)
        self.api("GET", f"me/attendance?volunteer_user_id={other_id}", 400, token)
        self.api("GET", "me/attendance", 400, token, {"user_id": other_id})

    def test_attendance_snapshot_survives_concurrent_hours_commit(self):
        _, token, path = self.attendance_fixture()
        self.api("PUT", path, 200, self.organizer, {"attendance_status": "Present"})
        original = attendance_service.AttendanceService.calculate_total_hours

        def commit_between_read_and_total(service, volunteer_id, **kwargs):
            # A separate MySQL connection commits after history was fetched.
            if "records" in kwargs:
                self.api("PATCH", path + "/hours", 200, self.organizer, {"hours": "7.25"})
            return original(service, volunteer_id, **kwargs)

        with patch.object(attendance_service.AttendanceService, "calculate_total_hours", commit_between_read_and_total):
            before = self.api("GET", "me/attendance", 200, token)
        after = self.api("GET", "me/attendance", 200, token)
        for response, expected in ((before, "0.00"), (after, "7.25")):
            self.assertEqual(response["attendance_records"][0]["hours"], expected)
            self.assertEqual(response["total_hours"], expected)

    def test_increment3_application_to_participation(self):
        # Drive UC05 and UC06 using the IDs published by the previous API responses.
        self.event(2)
        self.api("PATCH", self.path, 200, self.organizer, {"location": "North gate"})
        first, volunteer = self.account()
        second, rejected = self.account()
        for token in (volunteer, rejected):
            self.api("POST", self.apply, 201, token)

        _, other = self.account(organizer=True)
        self.api("GET", self.apply, 403, other)
        pending = self.api("GET", self.apply, 200, self.organizer)["applications"]
        self.assertEqual([(a["volunteer_user_id"], a["status"]) for a in pending],
                         [(first, "Pending"), (second, "Pending")])
        for application, decision, token in zip(pending, ("Approved", "Rejected"), (volunteer, rejected)):
            path = f"applications/{application['application_id']}/decision"
            saved = self.api("PATCH", path, 200, self.organizer, {"decision": decision})
            mine = self.api("GET", "me/applications", 200, token)["applications"]
            self.assertEqual([(a["application_id"], a["status"]) for a in mine],
                             [(saved["application_id"], decision)])

        reviewed = self.api("GET", self.apply, 200, self.organizer)["applications"]
        self.assertEqual([a["status"] for a in reviewed], ["Approved", "Rejected"])
        uid = reviewed[0]["volunteer_user_id"]
        task = self.api("POST", self.path + "/tasks", 201, self.organizer,
                        dict(volunteer_user_id=uid, task_name="Welcome", task_description="Check guests in"))
        self.assertEqual(self.api("GET", "me/tasks", 200, volunteer)["tasks"],
                         [{k: v for k, v in task.items() if k != "volunteer_user_id"}])

        path = f"{self.path}/attendance/{uid}"
        attendance = self.api("PUT", path, 200, self.organizer, {"attendance_status": "Present"})
        recorded = self.api("PATCH", path + "/hours", 200, self.organizer, {"hours": "2.75"})
        self.assertEqual(recorded, dict(attendance, hours="2.75", total_hours="2.75"))
        history = self.api("GET", "me/attendance", 200, volunteer)
        self.assertEqual(history, {"attendance_records": [
            dict(attendance_id=attendance["attendance_id"], event_id=self.eid,
                 attendance_status="Present", hours="2.75")], "total_hours": "2.75"})
        self.assertEqual(self.api("GET", "me/tasks", 200, rejected)["tasks"], [])
        self.assertEqual(self.api("GET", "me/attendance", 200, rejected),
                         {"attendance_records": [], "total_hours": "0.00"})
        self.assertEqual(self.api("GET", self.path, 200)["available_capacity"], 1)

    def test_increment3_foreign_keys_reject_orphans(self):
        self.event()
        uid, _ = self.account()
        statements = (
            "INSERT INTO task_assignments (event_id, volunteer_user_id, task_name, task_description) "
            "VALUES (?, ?, 'Setup', 'Arrange chairs')",
            "INSERT INTO attendance (event_id, volunteer_user_id, attendance_status) VALUES (?, ?, 'Present')",
        )
        for sql in statements:
            for pair in ((0, uid), (self.eid, 0)):
                with self.subTest(sql=sql, pair=pair), self.connection() as db, closing(db.cursor()) as cur:
                    with self.assertRaises(mysql.connector.IntegrityError) as failure:
                        cur.execute(sql, pair)
                    self.assertEqual(failure.exception.errno, 1452)

    def test_increment4_event_and_platform_statistics(self):
        # All tests share one schema, so date-bounded totals need a date no other test uses.
        self.event(2, event_date="2033-03-17")
        volunteer_id, volunteer = self.account()
        application = self.api("POST", self.apply, 201, volunteer)
        self.api("PATCH", f"applications/{application['application_id']}/decision", 200,
                 self.organizer, {"decision": "Approved"})
        attendance = f"{self.path}/attendance/{volunteer_id}"
        self.api("PUT", attendance, 200, self.organizer, {"attendance_status": "Present"})
        self.api("PATCH", attendance + "/hours", 200, self.organizer, {"hours": "2.75"})

        metrics = self.api("GET", f"organizer/events/{self.eid}/statistics", 200, self.organizer)
        self.assertEqual((metrics["total_applications"], metrics["approved_count"],
                          metrics["attended_count"], metrics["total_volunteer_hours"]), (1, 1, 1, "2.75"))
        empty = self.api("POST", "events", 201, self.organizer,
                         dict(self.fields, title="Empty " + uuid4().hex))
        zero = self.api("GET", f"organizer/events/{empty['event_id']}/statistics", 200, self.organizer)
        self.assertEqual((zero["total_applications"], zero["attended_count"],
                          zero["total_volunteer_hours"]), (0, 0, "0.00"))

        admin = self.api("POST", "auth/login", 200, data=self.admin)["access_token"]
        summary = self.api("GET", "admin/statistics", 200, admin)
        expected = self.rows("SELECT (SELECT COUNT(*) FROM users), (SELECT COUNT(*) FROM events), "
                             "(SELECT COUNT(*) FROM event_applications), "
                             "(SELECT COALESCE(SUM(hours), 0.00) FROM attendance)")[0]
        self.assertEqual((summary["total_users"], summary["total_events"],
                          summary["total_applications"], summary["total_volunteer_hours"]),
                         (expected[0], expected[1], expected[2], str(expected[3])))
        bounded = self.api("GET", "admin/statistics?start_date=2033-03-17&end_date=2033-03-17", 200, admin)
        self.assertEqual((bounded["total_events"], bounded["total_applications"],
                          bounded["total_volunteer_hours"]), (2, 1, "2.75"))
        self.api("GET", "admin/statistics", 403, volunteer)
        self.api("GET", f"organizer/events/{self.eid}/statistics", 403, volunteer)
        self.api("GET", "admin/statistics?start_date=2032-13-01", 400, admin)
        self.api("GET", "admin/statistics?start_date=2032-05-13&end_date=2032-05-12", 400, admin)

    def test_race_last_place(self):
        self.event(1)
        _, first = self.account()
        _, second = self.account()
        codes = self.race(("POST", self.apply, first), ("POST", self.apply, second))
        self.assertCountEqual(codes, [201, 409])
        self.assertEqual(self.state(), ("Open", 1, 1))

    def test_race_reduction_and_submission(self):
        self.event(2)
        _, first = self.account()
        _, second = self.account()
        self.api("POST", self.apply, 201, first)
        codes = self.race(("PATCH", self.path, self.organizer, {"required_capacity": 1}),
                          ("POST", self.apply, second))
        self.assertIn((codes, self.state()), [
            ((200, 409), ("Open", 1, 1)), ((409, 201), ("Open", 2, 2))])

    def test_race_cancel_and_submission(self):
        self.event()
        _, volunteer = self.account()
        codes = self.race(("PATCH", self.path + "/cancel", self.organizer),
                          ("POST", self.apply, volunteer))
        self.assertIn((codes, self.state()), [
            ((200, 409), ("Cancelled", 2, 0)), ((200, 201), ("Cancelled", 2, 1))])
        self.api("POST", self.apply, 409, volunteer)
