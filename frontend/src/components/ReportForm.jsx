import { useState } from 'react';
import { Field, Alert } from './ui.jsx';
import { CATEGORIES } from '../hooks.js';

const toLocalInput = (iso) => { const d = iso ? new Date(iso) : new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };

/** Shared by New and Edit. `initial` is an existing report (edit) or undefined. */
export default function ReportForm({ initial, onSubmit, submitLabel, busy, lockType }) {
  const [f, setF] = useState({
    type: initial?.type || 'lost', title: initial?.title || '', description: initial?.description || '',
    category: initial?.category || CATEGORIES[0], location: initial?.location || '', date_event: toLocalInput(initial?.date_event),
  });
  const [errors, setErrors] = useState({});
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  function validate() {
    const e = {};
    if (f.title.trim().length < 3) e.title = 'Enter a title of at least 3 characters.';
    if (f.description.trim().length < 10) e.description = 'Describe the item in at least 10 characters.';
    if (f.location.trim().length < 2) e.location = 'Enter where it was lost or found.';
    if (!f.date_event) e.date_event = 'Choose a date.';
    else if (new Date(f.date_event) > new Date()) e.date_event = 'The date cannot be in the future.';
    return e;
  }
  function submit(ev) {
    ev.preventDefault();
    const e = validate(); setErrors(e);
    if (Object.keys(e).length) return;
    onSubmit({ ...f, title: f.title.trim(), description: f.description.trim(), location: f.location.trim(), date_event: new Date(f.date_event).toISOString() });
  }
  const bad = (k) => (errors[k] ? 'is-invalid' : '');
  return (
    <form onSubmit={submit} noValidate>
      {!lockType && (
        <fieldset className="mb-3">
          <legend className="form-label">What happened?</legend>
          {['lost', 'found'].map((t) => (
            <div className="form-check form-check-inline" key={t}>
              <input className="form-check-input" type="radio" id={`type-${t}`} name="type" value={t} checked={f.type === t} onChange={set('type')} />
              <label className="form-check-label" htmlFor={`type-${t}`}>{t === 'lost' ? 'I lost something' : 'I found something'}</label>
            </div>))}
        </fieldset>)}
      <Field label="Title" id="title" error={errors.title}><input id="title" className={`form-control ${bad('title')}`} value={f.title} onChange={set('title')} maxLength={150} aria-invalid={!!errors.title} /></Field>
      <Field label="Description" id="description" error={errors.description} hint="Colour, brand, marks. Do not include secrets that only the owner should know (keep those for the claim).">
        <textarea id="description" className={`form-control ${bad('description')}`} rows={4} value={f.description} onChange={set('description')} maxLength={2000} aria-invalid={!!errors.description} /></Field>
      <div className="row">
        <div className="col-md-6"><Field label="Category" id="category"><select id="category" className="form-select" value={f.category} onChange={set('category')}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></Field></div>
        <div className="col-md-6"><Field label="Date and time" id="date_event" error={errors.date_event}><input id="date_event" type="datetime-local" className={`form-control ${bad('date_event')}`} value={f.date_event} onChange={set('date_event')} aria-invalid={!!errors.date_event} /></Field></div>
      </div>
      <Field label="Location" id="location" error={errors.location}><input id="location" className={`form-control ${bad('location')}`} value={f.location} onChange={set('location')} maxLength={150} aria-invalid={!!errors.location} /></Field>
      {Object.keys(errors).length > 0 && <Alert kind="danger">Please fix the highlighted fields.</Alert>}
      <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : submitLabel}</button>
    </form>
  );
}
