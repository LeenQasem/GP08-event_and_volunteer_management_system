(() => {
  'use strict';

  const TOKEN_KEY = 'evms_access_token';
  const USER_KEY = 'evms_user';
  const $ = id => document.getElementById(id);
  let token = localStorage.getItem(TOKEN_KEY);
  let user = null;
  let availableEvents = [];
  let organizerEvents = [];
  let editingId = null;
  let appliedIds = new Set();

  function notice(target, message, kind = '') {
    target.textContent = message;
    target.dataset.kind = kind;
  }

  function safeEventMessage(status, backendMessage = '') {
    const detail = String(backendMessage).toLowerCase();
    if (status === 401) return 'Your session has ended. Sign in again to continue.';
    if (status === 403) return 'Your account does not have permission to perform this action.';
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
      const error = new Error(safeEventMessage(response.status, data.error));
      error.status = response.status;
      throw error;
    }
    return data;
  }

  function roleName() { return user?.role?.role_name || ''; }
  function syncSession() {
    try { user = JSON.parse(localStorage.getItem(USER_KEY) || 'null'); } catch { user = null; }
    token = localStorage.getItem(TOKEN_KEY);
    if (!token || !user) { token = null; user = null; }
    $('session-role').hidden = !user;
    $('session-role').textContent = roleName();
    $('sign-out').hidden = !user;
    $('session-name').textContent = user ? `Welcome, ${user.full_name || 'community member'}` : 'Browse available events';
    $('page-subtitle').textContent = roleName() === 'Event Organizer' ? 'Create and manage events, or explore what the community is offering.' : roleName() === 'Volunteer' ? 'Discover open events and apply to volunteer.' : 'Browse open events and find a way to contribute.';
    $('organizer-panel').hidden = roleName() !== 'Event Organizer';
    $('organizer-list-note').textContent = 'The API does not currently provide an organizer event-list route. Events created during this page session appear below; older events cannot be loaded.';
    organizerEvents = [];
    appliedIds = new Set();
    renderOrganizerEvents();
    renderAvailableEvents();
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
        apply.textContent = appliedIds.has(eventId(item)) ? 'Applied · Pending' : 'Apply to Volunteer';
        apply.disabled = appliedIds.has(eventId(item)) || status.textContent.toLowerCase() !== 'open' || eventRemaining(item) < 1;
        apply.addEventListener('click', () => applyToEvent(item, apply)); actions.append(apply);
      }
    }
    card.append(actions);
    return card;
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
      const empty = document.createElement('div'); empty.className = 'empty-state'; empty.textContent = 'Events created during this page session will appear here.'; target.append(empty); return;
    }
    organizerEvents.forEach(item => target.append(makeCard(item, true)));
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
      organizerEvents = wasEditing
        ? organizerEvents.map(item => eventId(item) === editingId ? { ...item, ...saved } : item)
        : [saved, ...organizerEvents];
      notice($('organizer-notice'), wasEditing ? 'Event updated.' : 'Event created.', 'success');
      $('event-form').reset(); editingId = null; $('event-submit').querySelector('span').textContent = 'Create event'; $('event-edit-cancel').hidden = true; renderOrganizerEvents();
      if (saved.event_id) refreshOrganizerDetails(saved.event_id);
    } catch (error) { notice($('organizer-notice'), error.message, 'error'); }
    finally { button.disabled = false; button.removeAttribute('aria-busy'); }
  });

  async function refreshOrganizerDetails(id) {
    try {
      const detail = await api(`/api/events/${encodeURIComponent(id)}`);
      organizerEvents = organizerEvents.map(item => eventId(item) === Number(id) ? { ...item, ...detail } : item);
      renderOrganizerEvents();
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
      organizerEvents = organizerEvents.map(event => eventId(event) === eventId(item) ? { ...event, ...(result.event || result) } : event);
      renderOrganizerEvents();
      notice($('organizer-notice'), 'Event cancelled. It can no longer accept applications.', 'success');
    } catch (error) { notice($('organizer-notice'), error.message, 'error'); }
  }

  function appendDetail(content, label, value) {
    const line = document.createElement('p'); line.className = 'event-meta'; line.textContent = `${label}: ${value ?? '—'}`; content.append(line);
  }
  async function showDetails(cardEvent) {
    try {
      const detail = await api(`/api/events/${encodeURIComponent(eventId(cardEvent))}`);
      const content = $('event-detail-content'); content.replaceChildren();
      const title = document.createElement('h2'); title.id = 'detail-title'; title.textContent = detail.title || 'Event details'; content.append(title);
      const description = document.createElement('p'); description.className = 'event-description'; description.textContent = detail.description || ''; content.append(description);
      appendDetail(content, 'Date', detail.event_date); appendDetail(content, 'Location', detail.location);
      appendDetail(content, 'Required capacity', detail.required_capacity); appendDetail(content, 'Remaining places', detail.available_capacity); appendDetail(content, 'Status', detail.status);
      if (roleName() === 'Volunteer' && String(detail.status).toLowerCase() === 'open' && Number(detail.available_capacity) > 0) {
        const apply = document.createElement('button'); apply.type = 'button'; apply.className = 'primary-button';
        apply.textContent = appliedIds.has(eventId(detail)) ? 'Applied · Pending' : 'Apply to Volunteer'; apply.disabled = appliedIds.has(eventId(detail));
        apply.addEventListener('click', () => applyToEvent(detail, apply)); content.append(apply);
      } else if (!user) {
        const login = document.createElement('a'); login.className = 'primary-button'; login.href = '/'; login.textContent = 'Sign in to apply'; content.append(login);
      }
      $('event-detail-overlay').hidden = false; $('detail-close').focus();
    } catch (error) { notice($('explore-notice'), error.message, 'error'); }
  }

  async function applyToEvent(item, button) {
    const id = eventId(item); button.disabled = true; button.setAttribute('aria-busy', 'true');
    try {
      const result = await api(`/api/events/${encodeURIComponent(id)}/applications`, { method: 'POST', body: '{}' });
      appliedIds.add(id);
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
      localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(USER_KEY); window.location.assign('/');
    } catch (error) { notice($('explore-notice'), error.message, 'error'); }
    finally { button.disabled = false; }
  });

  syncSession();
  loadEvents();
})();
