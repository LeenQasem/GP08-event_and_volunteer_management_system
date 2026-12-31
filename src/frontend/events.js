(() => {
  'use strict';

  const TOKEN_KEY = 'evms_access_token';
  const USER_KEY = 'evms_user';
  const $ = id => document.getElementById(id);
  let token = localStorage.getItem(TOKEN_KEY);
  let user = null;
  let availableEvents = [];
  let organizerEvents = [];
  let organizerRequest = 0;
  let editingId = null;
  let appliedIds = new Set();
  let applicationStatuses = new Map();
  let applicationSync = 'not-volunteer';
  let applicationRequest = 0;
  let activeDetailEvent = null;

  function notice(target, message, kind = '') {
    target.textContent = message;
    target.dataset.kind = kind;
  }

  function safeEventMessage(status, backendMessage = '', path = '') {
    const detail = String(backendMessage).toLowerCase();
    if (status === 401) return 'Your session has ended. Sign in again to continue.';
    if (status === 403) return 'Your account does not have permission to perform this action.';
    if (status === 404 && path === '/api/organizer/events') return 'Organizer events could not be loaded. Restart the backend server and try again.';
    if (status === 404) return 'This event could not be found.';
    if (status === 409 && detail.includes('already applied')) return 'You have already applied for this event.';
    if (status === 409 && detail.includes('full')) return 'This event has no places remaining.';
    if (status === 409 && detail.includes('not open')) return 'This event is no longer accepting applications.';
    if (status === 409) return 'The event has changed and this action is no longer available.';
    if (status === 400) return 'Check the information and try again.';
    return 'The event request could not be completed. Please try again.';
  }

  async function api(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
    if (token) headers.Authorization = `Bearer ${token}`;
    let response;
    try { response = await fetch(path, { ...options, headers }); }
    catch { throw new Error('Could not reach the server. Check your connection and try again.'); }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (response.status >= 500) throw new Error('The server could not complete your request. Please try again.');
      const error = new Error(safeEventMessage(response.status, data.error, path));
      error.status = response.status;
      throw error;
    }
    return data;
  }

  function roleName() { return user?.role?.role_name || ''; }
  function formatTimestamp(isoString) {
    let date;
    // The API sends UTC timestamps without an offset; a bare value would be read as local time.
    const value = String(isoString ?? '');
    const hasOffset = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value);
    try { date = new Date(value.includes('T') && !hasOffset ? `${value}Z` : value); }
    catch { return String(isoString ?? ''); }
    if (!isoString || Number.isNaN(date.getTime())) return String(isoString ?? '');
    const options = {
      month: 'short', day: 'numeric', year: 'numeric',
      hour: 'numeric', minute: '2-digit', hour12: true
    };
    try {
      if (typeof Intl !== 'undefined' && typeof Intl.DateTimeFormat === 'function') {
        return new Intl.DateTimeFormat('en-US', options).format(date);
      }
    } catch { /* Fall back to local date fields if Intl formatting is unavailable. */ }
    const month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][date.getMonth()];
    const hour = date.getHours() % 12 || 12;
    const minute = String(date.getMinutes()).padStart(2, '0');
    return `${month} ${date.getDate()}, ${date.getFullYear()}, ${hour}:${minute} ${date.getHours() < 12 ? 'AM' : 'PM'}`;
  }

  function syncSession() {
    try { user = JSON.parse(localStorage.getItem(USER_KEY) || 'null'); } catch { user = null; }
    token = localStorage.getItem(TOKEN_KEY);
    if (!token || !user) { token = null; user = null; }
    $('session-role').hidden = !user;
    $('session-role').textContent = roleName();
    $('sign-out').hidden = !user;
    $('organizer-nav').hidden = roleName() !== 'Event Organizer';
    $('volunteer-nav').hidden = roleName() !== 'Volunteer';
    $('session-name').textContent = user ? `Welcome, ${user.full_name || 'community member'}` : 'Browse available events';
    $('page-subtitle').textContent = roleName() === 'Event Organizer' ? 'Create and manage events, or explore what the community is offering.' : roleName() === 'Volunteer' ? 'Discover open events and apply to volunteer.' : 'Browse open events and find a way to contribute.';
    $('organizer-panel').hidden = roleName() !== 'Event Organizer';
    organizerRequest += 1;
    organizerEvents = [];
    selectedManagedEvent = '';
    managedApplications = [];
    managedTasks.length = 0;
    attendanceByVolunteer.clear();
    $('managed-applications').replaceChildren(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Select an event to load applications.' }));
    $('managed-tasks').replaceChildren(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Select an event to load assigned tasks.' }));
    $('managed-attendance').replaceChildren(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Select an event to load eligible volunteers.' }));
    appliedIds = new Set();
    applicationStatuses = new Map();
    applicationRequest += 1;
    applicationSync = roleName() === 'Volunteer' ? 'loading' : 'not-volunteer';
    renderOrganizerEvents();
    refreshManagedEventOptions();
    renderAvailableEvents();
    if (roleName() === 'Volunteer') loadAppliedEventIds();
    else if (roleName() === 'Event Organizer') loadOrganizerEvents();
    else notice($('organizer-list-note'), 'Sign in as an Event Organizer to load your events.');
  }

  function eventId(item) { return Number(item.event_id); }
  function eventCount(item) { return Number(item.pending_count || 0); }
  function eventCapacity(item) { return Number(item.required_capacity || 0); }
  function eventRemaining(item) {
    if (Number.isFinite(Number(item.available_capacity))) return Number(item.available_capacity);
    return Math.max(0, eventCapacity(item) - eventCount(item));
  }
  function eventMeta(item, organizer) {
    const places = organizer ? `${eventCount(item)} reserved of ${eventCapacity(item)}` : `${eventRemaining(item)} place(s) remaining`;
    return `${item.event_date || 'Date not set'} · ${item.location || 'Location not set'} · ${places}`;
  }
  function makeCard(item, organizer = false) {
    const card = document.createElement('article'); card.className = 'event-card';
    const head = document.createElement('div'); head.className = 'event-card-head';
    const title = document.createElement('h3'); title.textContent = item.title || 'Untitled event';
    const status = document.createElement('span'); status.className = 'status-pill'; status.textContent = item.status || 'Open';
    if (status.textContent.toLowerCase() === 'cancelled') status.dataset.status = 'cancelled';
    head.append(title, status); card.append(head);
    const meta = document.createElement('p'); meta.className = 'event-meta'; meta.textContent = eventMeta(item, organizer); card.append(meta);
    if (status.textContent.toLowerCase() === 'cancelled') {
      const message = document.createElement('p'); message.className = 'event-description'; message.textContent = 'This event is cancelled and cannot accept applications.'; card.append(message);
    }
    const actions = document.createElement('div'); actions.className = 'event-actions';
    if (organizer) {
      const edit = document.createElement('button'); edit.type = 'button'; edit.className = 'secondary-button'; edit.textContent = 'Edit'; edit.disabled = status.textContent.toLowerCase() !== 'open'; edit.addEventListener('click', () => beginEdit(item)); actions.append(edit);
      if (status.textContent.toLowerCase() === 'open') {
        const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'secondary-button'; cancel.textContent = 'Cancel event'; cancel.addEventListener('click', () => cancelEvent(item)); actions.append(cancel);
      }
    } else {
      const details = document.createElement('button'); details.type = 'button'; details.className = 'secondary-button'; details.textContent = 'View details'; details.addEventListener('click', () => showDetails(item)); actions.append(details);
      if (roleName() === 'Volunteer') {
        const apply = document.createElement('button'); apply.type = 'button'; apply.className = 'primary-button';
        const applied = appliedIds.has(eventId(item));
        const synchronized = applicationSync === 'ready';
        apply.textContent = applied ? `Applied · ${applicationStatuses.get(eventId(item)) || 'Pending'}` : applicationSync === 'loading' ? 'Checking applications…' : applicationSync === 'error' ? 'Application status unavailable' : 'Apply to Volunteer';
        apply.disabled = !synchronized || applied || status.textContent.toLowerCase() !== 'open' || eventRemaining(item) < 1;
        apply.addEventListener('click', () => applyToEvent(item, apply)); actions.append(apply);
      }
    }
    card.append(actions);
    return card;
  }

  async function loadAppliedEventIds() {
    const request = ++applicationRequest;
    const requestToken = token;
    try {
      const data = await api('/api/me/applications');
      if (request !== applicationRequest || requestToken !== token || roleName() !== 'Volunteer') return;
      const applications = Array.isArray(data.applications) ? data.applications : [];
      appliedIds = new Set(applications.map(application => Number(application.event_id))
        .filter(eventId => Number.isSafeInteger(eventId) && eventId > 0));
      applicationStatuses = new Map(applications.map(application => [Number(application.event_id), application.status]));
      applicationSync = 'ready';
      renderAvailableEvents();
      updateDetailApplicationButton();
    } catch {
      if (request !== applicationRequest || requestToken !== token || roleName() !== 'Volunteer') return;
      applicationSync = 'error';
      renderAvailableEvents();
      updateDetailApplicationButton();
      notice($('explore-notice'), 'Your application status could not be checked. Apply is disabled until your applications can be loaded.', 'error');
    }
  }

  function updateDetailApplicationButton() {
    if (!activeDetailEvent || $('event-detail-overlay').hidden) return;
    const button = $('event-detail-content').querySelector('.primary-button');
    if (!button || roleName() !== 'Volunteer') return;
    const applied = appliedIds.has(eventId(activeDetailEvent));
    button.textContent = applied ? `Applied · ${applicationStatuses.get(eventId(activeDetailEvent)) || 'Pending'}` : applicationSync === 'loading' ? 'Checking applications…' : applicationSync === 'error' ? 'Application status unavailable' : 'Apply to Volunteer';
    button.disabled = applicationSync !== 'ready' || applied;
  }

  function renderAvailableEvents() {
    const target = $('available-events'); target.replaceChildren();
    if (!availableEvents.length) {
      const empty = document.createElement('div'); empty.className = 'empty-state'; empty.textContent = 'No available events match your search.'; target.append(empty); return;
    }
    availableEvents.forEach(item => target.append(makeCard(item)));
  }

  function renderOrganizerEvents() {
    const target = $('organizer-events'); target.replaceChildren();
    if (!organizerEvents.length) {
      const empty = document.createElement('div'); empty.className = 'empty-state'; empty.textContent = 'You have not created any events yet.'; target.append(empty); return;
    }
    organizerEvents.forEach(item => target.append(makeCard(item, true)));
  }

  function sortOrganizerEvents(events) {
    return [...events].sort((left, right) => String(left.event_date || '').localeCompare(String(right.event_date || '')) || eventId(left) - eventId(right));
  }

  async function loadOrganizerEvents() {
    const request = ++organizerRequest;
    const requestToken = token;
    $('organizer-events').innerHTML = '<div class="empty-state">Loading your events…</div>';
    notice($('organizer-list-note'), 'Loading your events…');
    refreshManagedEventOptions();
    try {
      const data = await api('/api/organizer/events');
      if (request !== organizerRequest || requestToken !== token || roleName() !== 'Event Organizer') return;
      organizerEvents = sortOrganizerEvents(Array.isArray(data.events) ? data.events : []);
      renderOrganizerEvents();
      refreshManagedEventOptions();
      notice($('organizer-list-note'), organizerEvents.length
        ? `${organizerEvents.length} event(s) loaded.`
        : 'You have not created any events yet.');
    } catch (error) {
      if (request !== organizerRequest || requestToken !== token || roleName() !== 'Event Organizer') return;
      organizerEvents = [];
      renderOrganizerEvents();
      refreshManagedEventOptions();
      notice($('organizer-list-note'), error.message, 'error');
    }
  }

  async function loadEvents(filters = {}) {
    const params = new URLSearchParams();
    if (filters.q) params.set('q', filters.q);
    if (filters.date) params.set('date', filters.date);
    if (filters.location) params.set('location', filters.location);
    const useSearch = Boolean(filters.q);
    const query = params.toString();
    const route = `/api/events${useSearch ? '/search' : ''}${query ? `?${query}` : ''}`;
    const button = $('search-submit'); button.disabled = true; button.textContent = 'Loading…';
    $('available-events').innerHTML = '<div class="empty-state">Loading available events…</div>';
    notice($('explore-notice'), '');
    try {
      const data = await api(route); availableEvents = Array.isArray(data.events) ? data.events : []; renderAvailableEvents();
    } catch (error) {
      availableEvents = []; renderAvailableEvents();
      notice($('explore-notice'), error.status === 401 ? 'Your session has ended. Sign in again.' : error.message, 'error');
    } finally { button.disabled = false; button.textContent = 'Search events'; }
  }

  $('event-search-form').addEventListener('submit', event => {
    event.preventDefault();
    loadEvents({ q: $('search-keyword').value.trim(), date: $('search-date').value, location: $('search-location').value.trim() });
  });
  $('reset-search').addEventListener('click', () => { $('event-search-form').reset(); loadEvents(); });

  function clearFieldErrors() {
    $('event-form').querySelectorAll('.field-error').forEach(node => { node.textContent = ''; });
    $('event-form').querySelectorAll('input,textarea').forEach(input => input.removeAttribute('aria-invalid'));
  }
  function fieldError(id, message) { $(id).setAttribute('aria-invalid', 'true'); $(`${id}-error`).textContent = message; }
  function validateForm() {
    clearFieldErrors();
    const values = { title: $('event-title').value.trim(), description: $('event-description').value.trim(), event_date: $('event-date').value, location: $('event-location').value.trim(), required_capacity: Number($('event-capacity').value) };
    let valid = true;
    for (const [key, id, name, max] of [['title','event-title','Title',150],['description','event-description','Description',65535],['event_date','event-date','Event date',Infinity],['location','event-location','Location',255]]) {
      if (!values[key]) { fieldError(id, `Enter ${name.toLowerCase()}.`); valid = false; }
      else if (values[key].length > max) { fieldError(id, `${name} is too long.`); valid = false; }
    }
    if (!Number.isInteger(values.required_capacity) || values.required_capacity < 1 || values.required_capacity > 4294967295) { fieldError('event-capacity', 'Enter a positive whole number.'); valid = false; }
    if (!valid) $('event-form').querySelector('[aria-invalid="true"]')?.focus();
    return valid ? values : null;
  }

  $('event-form').addEventListener('submit', async event => {
    event.preventDefault(); const payload = validateForm(); if (!payload) return;
    const button = $('event-submit'); button.disabled = true; button.setAttribute('aria-busy', 'true');
    try {
      const wasEditing = editingId !== null;
      const path = wasEditing ? `/api/events/${encodeURIComponent(editingId)}` : '/api/events';
      const result = await api(path, { method: wasEditing ? 'PATCH' : 'POST', body: JSON.stringify(payload) });
      const saved = result.event || result;
      organizerEvents = sortOrganizerEvents(wasEditing
        ? organizerEvents.map(item => eventId(item) === editingId ? { ...item, ...saved } : item)
        : [...organizerEvents, saved]);
      refreshManagedEventOptions();
      notice($('organizer-notice'), wasEditing ? 'Event updated.' : 'Event created.', 'success');
      $('event-form').reset(); editingId = null; $('event-submit').querySelector('span').textContent = 'Create event'; $('event-edit-cancel').hidden = true; renderOrganizerEvents();
      if (saved.event_id) refreshOrganizerDetails(saved.event_id);
    } catch (error) { notice($('organizer-notice'), error.message, 'error'); }
    finally { button.disabled = false; button.removeAttribute('aria-busy'); }
  });

  async function refreshOrganizerDetails(id) {
    try {
      const detail = await api(`/api/events/${encodeURIComponent(id)}`);
      organizerEvents = sortOrganizerEvents(organizerEvents.map(item => eventId(item) === Number(id)
        ? { ...item, ...detail, pending_count: detail.occupied_count ?? item.pending_count }
        : item));
      renderOrganizerEvents();
      refreshManagedEventOptions();
    } catch { /* The create or edit succeeded; keep the saved response available. */ }
  }

  function beginEdit(item) {
    editingId = eventId(item); $('event-title').value = item.title || ''; $('event-description').value = item.description || '';
    $('event-date').value = String(item.event_date || '').slice(0, 10); $('event-location').value = item.location || ''; $('event-capacity').value = item.required_capacity || '';
    $('event-submit').querySelector('span').textContent = 'Save changes'; $('event-edit-cancel').hidden = false; $('event-title').focus();
  }
  $('event-edit-cancel').addEventListener('click', () => {
    editingId = null; $('event-form').reset(); clearFieldErrors(); $('event-submit').querySelector('span').textContent = 'Create event'; $('event-edit-cancel').hidden = true;
  });

  async function cancelEvent(item) {
    if (!window.confirm('Cancel this event? Cancelled events cannot accept new applications.')) return;
    try {
      const result = await api(`/api/events/${encodeURIComponent(eventId(item))}/cancel`, { method: 'PATCH', body: '{}' });
      organizerEvents = sortOrganizerEvents(organizerEvents.map(event => eventId(event) === eventId(item) ? { ...event, ...(result.event || result) } : event));
      renderOrganizerEvents();
      refreshManagedEventOptions();
      notice($('organizer-notice'), 'Event cancelled. It can no longer accept applications.', 'success');
    } catch (error) { notice($('organizer-notice'), error.message, 'error'); }
  }

  function appendDetail(content, label, value) {
    const line = document.createElement('p'); line.className = 'event-meta'; line.textContent = `${label}: ${value ?? '—'}`; content.append(line);
  }
  async function showDetails(cardEvent) {
    try {
      const detail = await api(`/api/events/${encodeURIComponent(eventId(cardEvent))}`);
      activeDetailEvent = detail;
      const content = $('event-detail-content'); content.replaceChildren();
      const title = document.createElement('h2'); title.id = 'detail-title'; title.textContent = detail.title || 'Event details'; content.append(title);
      const description = document.createElement('p'); description.className = 'event-description'; description.textContent = detail.description || ''; content.append(description);
      appendDetail(content, 'Date', detail.event_date); appendDetail(content, 'Location', detail.location);
      appendDetail(content, 'Required capacity', detail.required_capacity); appendDetail(content, 'Remaining places', detail.available_capacity); appendDetail(content, 'Status', detail.status);
      if (roleName() === 'Volunteer' && String(detail.status).toLowerCase() === 'open' && Number(detail.available_capacity) > 0) {
        const apply = document.createElement('button'); apply.type = 'button'; apply.className = 'primary-button';
        const applied = appliedIds.has(eventId(detail));
        apply.textContent = applied ? `Applied · ${applicationStatuses.get(eventId(detail)) || 'Pending'}` : applicationSync === 'loading' ? 'Checking applications…' : applicationSync === 'error' ? 'Application status unavailable' : 'Apply to Volunteer';
        apply.disabled = applicationSync !== 'ready' || applied;
        apply.addEventListener('click', () => applyToEvent(detail, apply)); content.append(apply);
      } else if (!user) {
        const login = document.createElement('a'); login.className = 'primary-button'; login.href = '/'; login.textContent = 'Sign in to apply'; content.append(login);
      }
      $('event-detail-overlay').hidden = false; $('detail-close').focus();
    } catch (error) { notice($('explore-notice'), error.message, 'error'); }
  }

  async function applyToEvent(item, button) {
    if (roleName() === 'Volunteer' && (applicationSync !== 'ready' || appliedIds.has(eventId(item)))) {
      button.disabled = true;
      if (applicationSync !== 'ready') notice($('explore-notice'), 'Your application status is still being checked. Please try again when it is available.', 'warning');
      return;
    }
    const id = eventId(item); button.disabled = true; button.setAttribute('aria-busy', 'true');
    try {
      const result = await api(`/api/events/${encodeURIComponent(id)}/applications`, { method: 'POST', body: '{}' });
      appliedIds.add(id);
      applicationStatuses.set(id, result.status || 'Pending');
      applicationSync = 'ready';
      button.textContent = `${result.status || 'Pending'} · Applied`; button.removeAttribute('aria-busy');
      notice($('explore-notice'), 'Your application is submitted with Pending status.', 'success'); renderAvailableEvents();
      const modalButton = $('event-detail-content').querySelector('.primary-button');
      if (modalButton) { modalButton.textContent = 'Pending · Applied'; modalButton.disabled = true; }
    } catch (error) { button.disabled = false; button.removeAttribute('aria-busy'); notice($('explore-notice'), error.message, 'error'); }
  }

  $('detail-close').addEventListener('click', () => { $('event-detail-overlay').hidden = true; });
  $('event-detail-overlay').addEventListener('click', event => { if (event.target === $('event-detail-overlay')) $('event-detail-overlay').hidden = true; });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') $('event-detail-overlay').hidden = true; });

  $('sign-out').addEventListener('click', async () => {
    const button = $('sign-out'); button.disabled = true;
    try {
      await api('/api/auth/logout', { method: 'POST' });
      localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(USER_KEY); appliedIds = new Set(); applicationStatuses = new Map(); applicationSync = 'not-volunteer'; applicationRequest += 1; window.location.assign('/');
    } catch (error) { notice($('explore-notice'), error.message, 'error'); }
    finally { button.disabled = false; }
  });

  let selectedManagedEvent = '';
  let managedApplications = [];
  const attendanceByVolunteer = new Map();
  let managedTasks = [];
  let recordsUnavailable = '';
  const eventDetailsById = new Map();
  const statusClass = value => String(value || '').toLowerCase();
  const eventTitle = id => eventDetailsById.get(Number(id))?.title || [...organizerEvents, ...availableEvents].find(item => eventId(item) === Number(id))?.title || `Event #${id}`;
  function statusPill(status) {
    const pill = document.createElement('span'); pill.className = 'status-pill'; pill.textContent = status || 'Unrecorded';
    pill.dataset.status = statusClass(status); return pill;
  }
  function record(title, detail, status) {
    const row = document.createElement('article'); row.className = 'record-row';
    const name = document.createElement('strong'); name.textContent = title;
    const description = document.createElement('span'); description.className = 'record-detail'; description.textContent = detail;
    row.append(name); if (status) row.append(statusPill(status)); row.append(description); return row;
  }
  function refreshManagedEventOptions() {
    const select = $('managed-event'); const previous = selectedManagedEvent;
    select.replaceChildren();
    if (!organizerEvents.length) {
      const option = new Option('Create an event first', ''); select.add(option); select.disabled = true;
    } else {
      select.disabled = false; select.add(new Option('Select an event', ''));
      organizerEvents.forEach(item => select.add(new Option(item.title || `Event #${eventId(item)}`, String(eventId(item)))));
      if (organizerEvents.some(item => String(eventId(item)) === previous)) select.value = previous;
    }
    selectedManagedEvent = select.value;
    $('task-volunteer').disabled = !selectedManagedEvent;
  }
  async function loadManagedEvent() {
    const eventId = $('managed-event').value; selectedManagedEvent = eventId;
    $('managed-applications').replaceChildren(); $('managed-tasks').replaceChildren(); $('managed-attendance').replaceChildren();
    $('event-statistics').replaceChildren();
    $('event-statistics-status').textContent = eventId ? 'Loading event statistics…' : 'Select an event to load its statistics.';
    $('task-volunteer').replaceChildren(new Option(eventId ? 'Loading approved volunteers…' : 'Select an event first', ''));
    $('task-volunteer').disabled = true; $('task-submit').disabled = true;
    if (!eventId) {
      $('managed-applications').append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Select an event to load applications.' }));
      $('managed-attendance').append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Select an event to load eligible volunteers.' })); return;
    }
    $('managed-applications').innerHTML = '<div class="empty-state">Loading applications…</div>';
    $('managed-attendance').innerHTML = '<div class="empty-state">Loading approved volunteers…</div>';
    notice($('management-note'), '');
    try {
      const [applicationsResult, statisticsResult, tasksResult, attendanceResult] = await Promise.allSettled([
        api(`/api/events/${encodeURIComponent(eventId)}/applications`),
        api(`/api/organizer/events/${encodeURIComponent(eventId)}/statistics`),
        api(`/api/events/${encodeURIComponent(eventId)}/tasks`),
        api(`/api/events/${encodeURIComponent(eventId)}/attendance`)
      ]);
      if ($('managed-event').value !== eventId) return;
      if (statisticsResult.status === 'fulfilled') renderEventStatistics(statisticsResult.value);
      else $('event-statistics-status').textContent = statisticsResult.reason.message || 'Event statistics could not be loaded.';
      if (applicationsResult.status === 'rejected') throw applicationsResult.reason;
      managedTasks = tasksResult.status === 'fulfilled' ? tasksResult.value.tasks || [] : [];
      attendanceByVolunteer.clear();
      if (attendanceResult.status === 'fulfilled') {
        (attendanceResult.value.attendance_records || []).forEach(item => attendanceByVolunteer.set(`${eventId}:${item.volunteer_user_id}`, item));
      }
      recordsUnavailable = [tasksResult, attendanceResult].some(result => result.status === 'rejected')
        ? 'Saved tasks or attendance could not be loaded. Select the event again to retry.' : '';
      if (recordsUnavailable) notice($('management-note'), recordsUnavailable, 'error');
      const data = applicationsResult.value;
      managedApplications = Array.isArray(data.applications) ? data.applications : [];
      const approved = managedApplications.filter(item => item.status === 'Approved');
      $('task-volunteer').replaceChildren(new Option(approved.length ? 'Choose an approved volunteer' : 'No approved volunteers yet', ''));
      approved.forEach(item => $('task-volunteer').add(new Option(item.full_name || `Volunteer #${item.volunteer_user_id}`, String(item.volunteer_user_id))));
      $('task-volunteer').disabled = !approved.length; $('task-submit').disabled = !approved.length;
      renderManagedApplications(); renderManagedAttendance(); renderManagedTasks();
    } catch (error) {
      if ($('managed-event').value !== eventId) return;
      $('managed-applications').innerHTML = '<div class="empty-state">Applications could not be loaded.</div>';
      $('managed-attendance').innerHTML = '<div class="empty-state">Eligible volunteers could not be loaded.</div>';
      $('event-statistics-status').textContent = error.message;
      notice($('management-note'), error.message, 'error');
    }
  }
  async function refreshStatistics(id) {
    try {
      const report = await api(`/api/organizer/events/${encodeURIComponent(id)}/statistics`);
      if (selectedManagedEvent === id) renderEventStatistics(report);
    } catch (error) {
      if (selectedManagedEvent === id) $('event-statistics-status').textContent = error.message;
    }
  }
  function renderEventStatistics(report) {
    const fields = [
      ['total_applications', 'Applications'], ['pending_count', 'Pending'],
      ['approved_count', 'Approved'], ['rejected_count', 'Rejected'],
      ['attended_count', 'Attended'], ['absent_count', 'Absent'],
      ['total_volunteer_hours', 'Volunteer hours']
    ];
    const target = $('event-statistics');
    target.replaceChildren();
    fields.forEach(([key, label]) => {
      const card = document.createElement('article');
      card.className = 'record-row';
      const title = document.createElement('strong'); title.textContent = label;
      const value = document.createElement('span'); value.className = 'record-detail';
      value.textContent = key === 'total_volunteer_hours'
        ? Number(report[key] ?? 0).toFixed(2)
        : new Intl.NumberFormat().format(report[key] ?? 0);
      card.append(title, value); target.append(card);
    });
    $('event-statistics-status').textContent = fields.length ? '' : 'No statistics are available.';
  }
  function renderManagedApplications() {
    const target = $('managed-applications'); target.replaceChildren();
    if (!managedApplications.length) { target.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'No applications have been submitted for this event.' })); return; }
    managedApplications.forEach(item => {
      const row = record(item.full_name || `Volunteer #${item.volunteer_user_id}`, `Submitted ${item.submitted_at ? formatTimestamp(item.submitted_at) : 'date unavailable'}`, item.status);
      if (item.status === 'Pending') {
        const actions = document.createElement('div'); actions.className = 'record-actions';
        for (const decision of ['Approved', 'Rejected']) {
          const button = document.createElement('button'); button.type = 'button'; button.className = decision === 'Approved' ? 'primary-button' : 'secondary-button'; button.textContent = decision;
          button.addEventListener('click', () => decideApplication(item, decision, button)); actions.append(button);
        }
        row.append(actions);
      }
      target.append(row);
    });
  }
  async function decideApplication(item, decision, button) {
    if (!window.confirm(`${decision === 'Approved' ? 'Approve' : 'Reject'} ${item.full_name || 'this application'}?`)) return;
    const buttons = $('managed-applications').querySelectorAll('button'); buttons.forEach(control => { control.disabled = true; });
    try {
      await api(`/api/applications/${encodeURIComponent(item.application_id)}/decision`, { method: 'PATCH', body: JSON.stringify({ decision }) });
      await loadManagedEvent(); notice($('management-note'), `Application ${decision.toLowerCase()}.`, 'success');
    } catch (error) { notice($('management-note'), error.message, 'error'); buttons.forEach(control => { control.disabled = false; }); button.focus(); }
  }
  function renderManagedAttendance() {
    const target = $('managed-attendance'); target.replaceChildren();
    const approved = managedApplications.filter(item => item.status === 'Approved');
    if (!approved.length) { target.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'Attendance is available after an application is approved.' })); return; }
    const managedId = selectedManagedEvent;
    approved.forEach(item => {
      const current = attendanceByVolunteer.get(`${selectedManagedEvent}:${item.volunteer_user_id}`);
      const row = record(item.full_name || `Volunteer #${item.volunteer_user_id}`, current ? `Hours: ${current.hours ?? 'Not recorded'}` : recordsUnavailable || 'No attendance has been recorded yet.', current?.attendance_status || 'Unrecorded');
      const actions = document.createElement('div'); actions.className = 'record-actions';
      for (const attendanceStatus of ['Present', 'Absent']) {
        const button = document.createElement('button'); button.type = 'button'; button.className = 'secondary-button'; button.textContent = attendanceStatus;
        button.addEventListener('click', async () => {
          actions.querySelectorAll('button').forEach(control => control.disabled = true);
          try {
            const saved = await api(`/api/events/${selectedManagedEvent}/attendance/${item.volunteer_user_id}`, { method: 'PUT', body: JSON.stringify({ attendance_status: attendanceStatus }) });
            attendanceByVolunteer.set(`${selectedManagedEvent}:${item.volunteer_user_id}`, saved);
            notice($('management-note'), `Attendance marked ${attendanceStatus.toLowerCase()} for ${item.full_name || 'volunteer'}.`, 'success'); renderManagedAttendance(); refreshStatistics(managedId);
          } catch (error) { notice($('management-note'), error.message, 'error'); actions.querySelectorAll('button').forEach(control => control.disabled = false); }
        }); actions.append(button);
      }
      const hours = document.createElement('input'); hours.type = 'number'; hours.min = '0'; hours.max = '999.99'; hours.step = '0.01'; hours.inputMode = 'decimal'; hours.placeholder = 'Hours'; hours.setAttribute('aria-label', `Hours for ${item.full_name || 'volunteer'}`); hours.value = current?.hours ?? '';
      const saveHours = document.createElement('button'); saveHours.type = 'button'; saveHours.className = 'primary-button'; saveHours.textContent = 'Save hours';
      saveHours.addEventListener('click', async () => {
        const value = hours.value.trim();
        if (!current) { notice($('management-note'), 'Mark attendance before recording hours.', 'warning'); return; }
        if (!value || !/^(?:0|[1-9]\d{0,2})(?:\.\d{1,2})?$/.test(value) || Number(value) > 999.99) { hours.setAttribute('aria-invalid', 'true'); notice($('management-note'), 'Enter hours from 0 to 999.99 with up to two decimal places.', 'error'); hours.focus(); return; }
        hours.removeAttribute('aria-invalid'); actions.querySelectorAll('button').forEach(control => control.disabled = true); hours.disabled = true;
        try {
          const saved = await api(`/api/events/${selectedManagedEvent}/attendance/${item.volunteer_user_id}/hours`, { method: 'PATCH', body: JSON.stringify({ hours: Number(value) }) });
          attendanceByVolunteer.set(`${selectedManagedEvent}:${item.volunteer_user_id}`, { ...current, ...saved });
          notice($('management-note'), 'Volunteer hours saved.', 'success'); renderManagedAttendance(); refreshStatistics(managedId);
        } catch (error) { notice($('management-note'), error.message, 'error'); hours.disabled = false; actions.querySelectorAll('button').forEach(control => control.disabled = false); }
      });
      row.append(actions, hours, saveHours); target.append(row);
    });
  }
  function renderManagedTasks() {
    const target = $('managed-tasks'); target.replaceChildren();
    const tasks = managedTasks.filter(item => String(item.event_id) === String(selectedManagedEvent));
    if (!tasks.length) { target.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: recordsUnavailable || 'No tasks have been assigned for this event yet.' })); return; }
    tasks.forEach(item => target.append(record(item.task_name, `${item.full_name || `Volunteer #${item.volunteer_user_id}`} · ${item.task_description}`, 'Assigned')));
  }
  $('managed-event').addEventListener('change', loadManagedEvent);
  $('task-form').addEventListener('submit', async event => {
    event.preventDefault(); const eventIdValue = $('managed-event').value; const volunteerId = $('task-volunteer').value;
    const applicant = managedApplications.find(item => String(item.volunteer_user_id) === volunteerId && item.status === 'Approved');
    const taskName = $('task-name').value.trim(); const taskDescription = $('task-description').value.trim();
    if (!eventIdValue || !applicant || !taskName || !taskDescription) { notice($('management-note'), 'Select an approved volunteer and enter a task name and description.', 'error'); return; }
    const button = $('task-submit'); button.disabled = true;
    try {
      const result = await api(`/api/events/${encodeURIComponent(eventIdValue)}/tasks`, { method: 'POST', body: JSON.stringify({ volunteer_user_id: Number(volunteerId), task_name: taskName, task_description: taskDescription }) });
      managedTasks.push({ ...result, full_name: applicant.full_name }); $('task-form').reset();
      notice($('management-note'), 'Task assigned successfully.', 'success'); renderManagedTasks();
    } catch (error) { notice($('management-note'), error.message, 'error'); }
    finally { button.disabled = !managedApplications.some(item => item.status === 'Approved'); }
  });
  async function loadVolunteerWorkspace() {
    const ids = ['my-applications', 'my-tasks', 'my-attendance']; ids.forEach(id => $(id).innerHTML = '<div class="empty-state">Loading…</div>');
    notice($('volunteer-note'), '');
    try {
      const [applicationData, taskData, attendanceData] = await Promise.all([api('/api/me/applications'), api('/api/me/tasks'), api('/api/me/attendance')]);
      const applications = applicationData.applications || []; const tasks = taskData.tasks || []; const attendance = attendanceData.attendance_records || [];
      const eventIds = [...new Set([...tasks, ...attendance].map(item => Number(item.event_id)).filter(Number.isFinite))];
      await Promise.all(eventIds.map(async id => { try { eventDetailsById.set(id, await api(`/api/events/${encodeURIComponent(id)}`)); } catch { /* Keep the event ID visible if its details are unavailable. */ } }));
      const appTarget = $('my-applications'); appTarget.replaceChildren();
      if (!applications.length) appTarget.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'You have not submitted any applications yet.' }));
      applications.forEach(item => appTarget.append(record(item.title || `Event #${item.event_id}`, `Event date: ${item.event_date || 'Not provided'}`, item.status)));
      const taskTarget = $('my-tasks'); taskTarget.replaceChildren();
      if (!tasks.length) taskTarget.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'No tasks have been assigned to you yet.' }));
      tasks.forEach(item => taskTarget.append(record(item.task_name, `${eventTitle(item.event_id)} · ${item.task_description}`, 'Assigned')));
      const attendanceTarget = $('my-attendance'); attendanceTarget.replaceChildren();
      $('total-hours').innerHTML = `Accumulated volunteer hours: <strong>${attendanceData.total_hours ?? '0.00'}</strong>`;
      if (!attendance.length) attendanceTarget.append(Object.assign(document.createElement('div'), { className: 'empty-state', textContent: 'No attendance records are available yet.' }));
      attendance.forEach(item => attendanceTarget.append(record(eventTitle(item.event_id), `Hours: ${item.hours ?? 'Not recorded'}`, item.attendance_status)));
    } catch (error) { ids.forEach(id => $(id).innerHTML = '<div class="empty-state">Participation data could not be loaded.</div>'); notice($('volunteer-note'), error.message, 'error'); }
  }
  $('refresh-volunteer').addEventListener('click', loadVolunteerWorkspace);

  window.addEventListener('storage', event => {
    if (event.key !== TOKEN_KEY && event.key !== USER_KEY) return;
    syncSession();
    $('volunteer-workspace').hidden = roleName() !== 'Volunteer';
    $('organizer-workspace').hidden = roleName() !== 'Event Organizer';
    loadEvents();
    if (roleName() === 'Volunteer') loadVolunteerWorkspace();
  });
  window.addEventListener('pageshow', event => {
    if (!event.persisted) return;
    syncSession();
    $('volunteer-workspace').hidden = roleName() !== 'Volunteer';
    $('organizer-workspace').hidden = roleName() !== 'Event Organizer';
    loadEvents();
    if (roleName() === 'Volunteer') loadVolunteerWorkspace();
  });

  syncSession();
  $('volunteer-workspace').hidden = roleName() !== 'Volunteer';
  $('organizer-workspace').hidden = roleName() !== 'Event Organizer';
  if (roleName() === 'Volunteer') loadVolunteerWorkspace();
  loadEvents();
})();
