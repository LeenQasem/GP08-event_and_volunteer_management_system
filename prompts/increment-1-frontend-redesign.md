# Task: Increment 1 Frontend Redesign and Implementation — Event & Volunteer Management System

**Agent:** Codex

## 1. Objective

Redesign and improve the frontend of Increment 1 of our Event & Volunteer Management System.

Use the login-page screenshot provided as the primary visual inspiration.

The objective is to create a modern, polished, professional authentication experience while preserving the existing project's architecture, technology stack, backend functionality, database structure, and Increment 1 requirements.

The redesign should improve the appearance and user experience without rebuilding the application or introducing functionality belonging to future increments.

**IMPORTANT: Frontend implementation files are the ONLY application source files you are authorized to modify. Documentation and prompt files are separately authorized exceptions, as explained in Section 17.**

Do not modify backend, database, SQL, or UML implementation files under any circumstances.

---

## 2. Inspect the Existing Project First

Before making any changes:

1. Inspect the complete repository structure.
2. Identify the frontend directory, framework, libraries, and existing architecture.
3. Inspect the backend structure and identify existing authentication APIs and integration points. This is for understanding and integration only.
4. Read the relevant project documentation, particularly:
   - `requirements.md`
   - `incremental_development_plan.md`
   - Relevant Increment 1 design and UML files.
   - Existing authentication and user-management documentation.
   - The root `README.md`.
5. Inspect the existing frontend pages, components, routes, styles, assets, API service modules, and frontend tests.
6. Understand the existing authentication flow, user roles, and database-related behavior sufficiently to ensure correct integration.
7. Identify the exact features that belong to Increment 1.

Use the repository's actual implementation and documentation as the source of truth.

Do not invent requirements or introduce features belonging to future increments.

If a requirement or implementation detail is unclear, report the ambiguity instead of making architectural assumptions.

---

## 3. Visual Design and Creative Direction

Use the provided screenshot as the primary visual inspiration, but do not reproduce it literally.

The screenshot communicates the desired layout, simplicity, spacing, and overall aesthetic rather than a mandatory colour palette.

### Design characteristics

Preserve the following characteristics:

- Minimalist, modern SaaS-style interface.
- Clean and spacious layout.
- Light, uncluttered background.
- Project branding positioned in the upper-left corner.
- Centrally positioned authentication form.
- Generous whitespace.
- Elegant and readable typography.
- Rounded input fields and buttons.
- Subtle borders and restrained shadows.
- Clear visual hierarchy.
- Consistent spacing and alignment.
- Subtle hover, focus, and transition effects.

### Colour scheme

You have creative freedom to choose a colour scheme that suits an Event & Volunteer Management System.

Possible directions include:

- Navy and soft blue.
- Teal and warm neutrals.
- Forest green and off-white.
- Muted purple and light gray.
- Another cohesive and professional colour combination.

Do not feel restricted to the orange/coral colours in the reference.

Choose a cohesive palette containing:

- Primary colour.
- Secondary colour.
- Background colour.
- Surface/input colour.
- Primary and secondary text colours.
- Border colours.
- Success, warning, and error colours.

Apply the palette consistently across all Increment 1 pages.

The final result should feel like a professionally designed software product, not a generic login template.

### Branding

- Use the actual project name and existing logo if available.
- Do not copy Lambda or Optiflow branding.
- If no logo exists, use a tasteful frontend-only text-based brand treatment.
- Do not create unrelated branding or change the project's identity.

### Design quality

Avoid:

- Excessive gradients.
- Unnecessary animations.
- Overly decorative illustrations.
- Excessive shadows.
- Cluttered layouts.
- Inconsistent typography.
- Oversized or distracting visual elements.

Prioritize usability, accessibility, consistency, and responsiveness.

You may make independent design decisions as long as they respect the overall visual direction.

---

## 4. Login Page

Create a polished login experience containing:

- Project logo/name.
- Welcoming heading, such as "Welcome back!"
- Short explanatory subtitle.
- Email input.
- Password input.
- Password visibility toggle.
- Forgot password link, only if password recovery is supported.
- Prominent primary login button.
- Registration link if public registration is supported.

### Login behavior

Implement:

- Required-field validation.
- Email-format validation.
- Password validation appropriate to existing requirements.
- Loading state while authentication is processing.
- Appropriate error messages for failed authentication.
- Clear feedback for invalid credentials.
- Prevention of accidental repeated submissions.
- Proper handling of network and server errors.

Do not display errors by default.

Only show errors when a relevant validation or authentication failure occurs.

A successful login must use the actual backend authentication response.

---

## 5. Registration Page

If user registration is part of Increment 1, implement a registration page matching the login page's visual design.

Include only the fields required by the existing requirements and backend implementation.

Ensure:

- Appropriate input validation.
- Password confirmation if required.
- Clear validation messages.
- Loading states.
- Duplicate-email handling.
- Registration success/failure feedback.
- Navigation back to login.

### Role restrictions

Respect the existing user-role model and registration rules.

Never allow users to grant themselves administrator or other privileged roles through frontend input.

The backend must remain responsible for enforcing role assignment and authorization.

Do not invent additional user types or role-management capabilities.

---

## 6. Password Recovery

Only include password recovery if it is supported by the existing Increment 1 requirements and backend.

If supported, integrate with the actual backend functionality.

Do not create fake password-reset forms that display success without performing a real operation.

If password recovery is not implemented, do not present it as a working feature.

---

## 7. Backend Integration — CRITICAL

The redesigned frontend must remain integrated with the existing backend.

This is a major acceptance criterion.

Inspect the existing backend authentication endpoints and frontend API integration before implementation.

### Requirements

- Reuse existing API endpoints.
- Reuse the existing API service structure.
- Respect existing request and response formats.
- Respect existing authentication mechanisms.
- Respect existing session/token handling.
- Respect existing error-response formats.
- Respect existing authorization and role rules.
- Use the existing backend base URL and configuration approach.
- Do not hardcode credentials or authentication tokens.
- Do not connect the frontend directly to MySQL.
- Do not implement authentication exclusively in the frontend.
- Do not replace real authentication with mock authentication.
- Do not create duplicate authentication logic.

### Login flow

Verify that the following workflow functions correctly:

1. User enters their credentials.
2. Frontend validates the inputs.
3. Frontend sends the authentication request to the existing backend.
4. Backend authenticates the user.
5. Frontend handles the returned authentication result.
6. Authenticated user is redirected to the appropriate destination according to existing role-based rules.

### Registration flow

If supported:

1. User enters the required registration information.
2. Frontend validates the inputs.
3. Registration request is sent to the existing backend.
4. Backend performs registration and role assignment.
5. Frontend displays the actual result.

### Important restriction

If any backend endpoint or functionality is missing:

- Do not modify the backend.
- Do not create a substitute mock endpoint.
- Do not pretend the integration works.
- Clearly document which functionality is missing.
- Implement the frontend only to the extent supported by the existing backend.

---

## 8. Role-Based Navigation and Protected Pages

Respect the existing user roles and authorization implementation.

- Redirect authenticated users according to existing role-based rules.
- Prevent unauthenticated users from accessing protected frontend routes.
- Preserve existing authentication state management.
- Ensure logout works with the existing authentication mechanism.
- Do not treat frontend route protection as a replacement for backend authorization.
- Do not invent dashboards or role-specific features belonging to future increments.

Only implement navigation and protected-page behavior already supported by Increment 1.

---

## 9. Responsive Design and Accessibility

Ensure the interface works correctly on:

- Desktop.
- Laptop.
- Tablet.
- Mobile.

Implement:

- Responsive layouts.
- Appropriate input labels.
- Keyboard navigation.
- Visible focus indicators.
- Accessible buttons.
- Appropriate contrast.
- Clear validation feedback.
- Consistent spacing.
- Proper input types.
- Usable touch targets on mobile.

Do not sacrifice functionality for appearance.

---

## 10. Reusable Frontend Architecture

Keep the frontend implementation organized and maintainable.

- Reuse existing project conventions.
- Avoid unnecessary duplication.
- Extract reusable components where appropriate.
- Keep API communication separate from presentation components where consistent with the existing architecture.
- Maintain clear separation of responsibilities.
- Reuse existing dependencies and libraries.
- Avoid unnecessary new dependencies.

Do not introduce an entirely new frontend architecture.

Do not restructure the existing frontend unnecessarily.

---

## 11. STRICT INCREMENT 1 SCOPE

This task concerns Increment 1 only.

Implement only the authentication and user-management functionality already specified for Increment 1.

Do not introduce future-increment features, including:

- Event creation and management.
- Volunteer opportunity management.
- Event applications.
- Attendance management.
- Event scheduling.
- Reports and analytics.
- Notifications or other future functionality.

Do not create placeholder functionality for these features.

---

## 12. STRICT APPLICATION SOURCE FILE RESTRICTIONS

This is a critical requirement.

You are authorized to modify frontend application source files only.

### Allowed frontend modifications

- Frontend pages.
- Frontend components.
- Frontend routes.
- Frontend stylesheets.
- Frontend-specific assets.
- Frontend-specific API service modules.
- Frontend-specific tests.
- Frontend configuration files located inside the frontend directory, only when necessary.

### Forbidden application modifications

- Backend source code.
- Backend routes and controllers.
- Backend authentication logic.
- Backend models.
- Database schemas.
- SQL files.
- Seed files.
- Database documentation.
- Shared API contracts outside the frontend.
- Root-level configuration files.
- Dependency manifests or lockfiles outside the frontend.
- UML diagrams.
- Rendered diagrams.

Documentation and prompt files are addressed separately in Section 17.

Do not:

- Move files.
- Rename files.
- Delete unrelated files.
- Change project architecture.
- Upgrade frameworks.
- Replace libraries.
- Modify shared files.
- Modify files outside the frontend directory for convenience.

If a necessary implementation change would require modifying a forbidden application file, stop and report the issue instead.

---

## 13. Testing and Quality Assurance

Do not consider the task complete simply because the frontend builds or the pages look correct.

Perform the following checks using the existing project setup.

### A. Build verification

- Run the existing frontend build.
- Resolve frontend errors introduced by your changes.
- Check for missing imports and broken references.
- Check browser console errors.

### B. Frontend tests

Run existing frontend tests.

Where appropriate, add or update frontend-only tests for:

- Login form validation.
- Registration form validation.
- Password visibility toggle.
- Authentication loading state.
- Authentication error handling.
- Successful login behavior.
- Logout behavior.
- Protected frontend routes.

### C. Backend integration testing

Where the existing backend is available:

- Test login with valid credentials.
- Test login with invalid credentials.
- Test registration if supported.
- Test duplicate registration if supported.
- Test handling of unauthorized responses.
- Test role-based redirects.
- Test logout.
- Verify that the frontend correctly handles actual backend responses.

Do not use hardcoded mock responses as proof of backend integration.

If the backend is unavailable, distinguish frontend-only testing from actual integration testing.

### D. Responsive testing

Check the interface at desktop, tablet, and mobile viewport sizes.

Verify that no content is clipped, overlapping, or difficult to use.

### E. Regression testing

Verify that the redesign has not broken existing Increment 1 functionality.

Do not modify backend or database files to make tests pass.

---

## 14. Running and Previewing the Frontend

Determine the correct commands from the existing frontend framework and package configuration.

Provide clear instructions for:

1. Installing frontend dependencies if necessary.
2. Starting the backend, if required.
3. Starting MySQL, if required.
4. Starting the frontend development server.
5. Opening the application in a browser.
6. Testing login and registration.

Do not assume the project uses a particular framework or package manager.

Use the actual existing setup.

If the application cannot be run because of missing dependencies, environment variables, or backend services, explain exactly what is needed.

The final report must include the actual commands needed to preview the frontend locally.

---

## 15. Final Implementation and Validation Report

When implementation and verification are complete, provide a detailed but concise report containing:

### A. Implementation summary

- What was redesigned.
- What frontend functionality was implemented.
- The design and colour palette selected.

### B. Modified files

List every modified file and its location.

Separate frontend implementation files from prompt and documentation files.

Briefly explain what each file was changed for.

### C. Backend integration

- Identify the actual backend endpoints used.
- Explain how the frontend communicates with the backend.
- State whether login and registration integration were successfully tested.
- Identify any missing backend functionality.

### D. Testing results

- Build results.
- Frontend test results.
- Backend integration test results.
- Responsive testing results.
- Any failures or unresolved issues.

### E. File-scope verification

Explicitly confirm that:

- No backend files were modified.
- No database files were modified.
- No SQL files were modified.
- No UML files were modified.
- No application source files outside the frontend were modified.

### F. Remaining issues

List any incomplete requirements or limitations.

Do not claim a test passed unless it was actually executed successfully.

---

## 16. Final Acceptance Criteria

The task is complete only when:

- The authentication interface reflects the requested visual direction.
- The selected colour scheme is consistent.
- Login functionality works with the existing backend, where supported.
- Registration works if supported by Increment 1.
- Existing authentication and authorization behavior is preserved.
- Role-based navigation works according to existing requirements.
- The interface is responsive.
- Appropriate validation and error states work.
- The frontend builds successfully.
- Applicable frontend tests pass.
- Backend integration has been verified where possible.
- No future-increment functionality has been introduced.
- No forbidden application source files have been modified.
- The prompt has been saved in the existing `/prompts/` directory.
- Relevant documentation has been updated appropriately.
- The root README has been reviewed and updated where necessary.

---

## 17. Prompt Record and Project Documentation

In addition to the frontend implementation, complete the following documentation tasks.

These tasks are explicitly authorized exceptions to the frontend-only application source restriction.

### A. Save the implementation prompt

Save the complete instructions used for this task as a Markdown file inside the existing `/prompts/` directory.

Requirements:

- Follow the naming convention and organization of the existing prompt files.
- Use an appropriate descriptive filename, such as `increment-1-frontend-redesign.md`.
- Preserve the complete prompt, including its scope restrictions and acceptance criteria.
- Inspect existing prompt files before deciding on the final filename and formatting.
- Do not save the prompt as a plain `.txt` file.

### B. Update the root README

Inspect the existing root `README.md`.

Update only the sections that genuinely need updating to reflect the completed Increment 1 frontend implementation.

Consider:

- Frontend technology and structure, if changed.
- Updated frontend directory structure, if applicable.
- Instructions for running the frontend.
- Instructions for running the backend and database, if relevant.
- Any relevant implementation details.

Do not rewrite unrelated README sections or remove existing project information.

Preserve the existing README organization and writing style.

### C. Update relevant project documentation

Inspect existing documentation and update only files that genuinely require changes resulting from this implementation.

Consider:

**`/docs/ai_development_log.md`**

Record:

- Increment/version.
- Frontend implementation task.
- Prompt file reference.
- Changed frontend modules.
- Testing performed.
- Corrections and issues.
- Review status.

Do not invent the reviewer or claim a review has occurred if it has not.

**`/docs/traceability_matrix.md`**

Update implementation references or test references if necessary.

Preserve existing requirement IDs and traceability structure.

Do not invent requirements.

**`/docs/testing.md`**

Record relevant new frontend tests and validation evidence where appropriate.

Clearly distinguish successful, failed, skipped, and pending tests.

**Other documentation**

Update other existing documentation only if the implementation introduced a genuine change that needs documenting.

Do not update requirements or UML diagrams merely to describe the visual redesign.

If the implementation reveals a genuine functional or architectural discrepancy that requires a design change, report it instead of independently modifying UML or other forbidden files.

### D. Documentation restrictions

- Preserve existing documentation structure and conventions.
- Do not delete existing content.
- Do not invent test results.
- Do not rewrite unrelated documentation.
- Do not modify unrelated files.
- Do not modify backend or database implementation files.
- Do not modify UML diagrams.
- Do not change requirement IDs or project scope.

If a documentation change requires information that is not available, leave it clearly identified as pending rather than guessing.

### E. Final file audit

Report all modified files, separating them into:

1. Frontend implementation files.
2. Prompt files.
3. Documentation files.

The only permitted modifications outside the frontend application directory are the explicitly authorized prompt and documentation files described in this section.

---

## 18. Final Instruction

Treat this as a focused frontend redesign of an existing Increment 1 implementation, not an opportunity to rebuild the application.

Preserve the project's architecture and functionality.

Use the screenshot as visual inspiration, not as a strict template.

Choose a cohesive colour palette independently.

Integrate with the existing backend wherever supported.

Test the implementation rather than merely assuming it works.

Save the prompt and maintain the relevant project documentation.

**Frontend application files only, with explicitly authorized prompt and documentation updates. Never modify backend, database, SQL, or UML files.**