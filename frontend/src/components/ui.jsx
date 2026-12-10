// Small shared UI pieces (Sudais's area). Status is always shown as text, never colour alone.
import { useEffect, useRef, useState } from 'react';
import { fetchImageBlob } from '../api.js';

const STATUS_TONE = { open: 'accent', claimed: 'warning', returned: 'success', closed: '', hidden: 'error', duplicate: 'info', removed: 'error',
  pending: 'warning', approved: 'success', rejected: 'error', lost: 'warning', found: 'success' };

export function Badge({ value, label }) {
  const tone = STATUS_TONE[value] ?? '';
  return <span className={`lf-badge ${tone ? `lf-badge--${tone}` : ''}`}>{label || value}</span>;
}

const ALERT_LABEL = { success: 'Success:', danger: 'Error:', warning: 'Warning:', info: 'Note:' };
export function Alert({ kind = 'info', children, className = '' }) {
  if (!children) return null;
  return (
    <div className={`alert alert-${kind} ${className}`} role={kind === 'danger' ? 'alert' : 'status'}>
      <span className="lf-alert-label">{ALERT_LABEL[kind]}</span>{children}
    </div>
  );
}

export function Loading({ text = 'Loading…' }) {
  return <div className="d-flex align-items-center gap-2 text-muted py-4" role="status"><span className="spinner-border spinner-border-sm" aria-hidden="true" />{text}</div>;
}

export function Empty({ children }) { return <div className="lf-empty">{children}</div>; }

export function ErrorBox({ error, onRetry }) {
  if (!error) return null;
  return <Alert kind="danger">{error.message} {onRetry && <button className="btn btn-link p-0 align-baseline" onClick={onRetry}>Try again</button>}</Alert>;
}

/** Form field with label, hint and an error that starts with the word "Error:" (not colour alone). */
export function Field({ label, id, error, hint, children }) {
  return (
    <div className="mb-3">
      <label className="form-label" htmlFor={id}>{label}</label>
      {children}
      {hint && !error && <div className="form-text">{hint}</div>}
      {error && <div className="invalid-feedback" id={`${id}-err`}>Error: {error}</div>}
    </div>
  );
}

export function Pagination({ page, pages, onPage }) {
  if (!pages || pages <= 1) return null;
  const nums = [];
  for (let i = 1; i <= pages; i++) if (i === 1 || i === pages || Math.abs(i - page) <= 1) nums.push(i);
  const out = []; nums.forEach((n, i) => { if (i && n - nums[i - 1] > 1) out.push('gap' + n); out.push(n); });
  return (
    <nav aria-label="Pages" className="mt-3">
      <ul className="pagination">
        <li className={`page-item ${page <= 1 ? 'disabled' : ''}`}><button className="page-link" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button></li>
        {out.map((n) => typeof n === 'string'
          ? <li key={n} className="page-item disabled"><span className="page-link">…</span></li>
          : <li key={n} className={`page-item ${n === page ? 'active' : ''}`}><button className="page-link" aria-current={n === page ? 'page' : undefined} onClick={() => onPage(n)}>{n}</button></li>)}
        <li className={`page-item ${page >= pages ? 'disabled' : ''}`}><button className="page-link" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button></li>
      </ul>
    </nav>
  );
}

/** Photos need the login token, so we fetch them and show a temporary blob URL. */
export function AuthImage({ url, alt, className = 'lf-photo', ...rest }) {
  const [src, setSrc] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let revoked = false, obj = null;
    fetchImageBlob(url).then((b) => { if (revoked) return; obj = URL.createObjectURL(b); setSrc(obj); }).catch(() => setFailed(true));
    return () => { revoked = true; if (obj) URL.revokeObjectURL(obj); };
  }, [url]);
  if (failed) return <div className={`lf-thumb ${className}`}>Photo unavailable</div>;
  if (!src) return <div className={`lf-thumb ${className}`} aria-busy="true">Loading…</div>;
  return <img src={src} alt={alt} className={className} {...rest} />;
}

/** Confirmation dialog for destructive or important actions (NFR-S03). Optional required note. */
export function ConfirmModal({ title, children, confirmLabel = 'Confirm', danger, needNote, noteLabel = 'Reason', onConfirm, onCancel, busy }) {
  const [note, setNote] = useState('');
  const ref = useRef(null);
  useEffect(() => {
    ref.current?.focus();
    const onKey = (e) => { if (e.key === 'Escape') onCancel(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onCancel]);
  const blocked = busy || (needNote && !note.trim());
  return (
    <>
      <div className="modal-backdrop show" />
      <div className="modal d-block" role="dialog" aria-modal="true" aria-labelledby="lf-modal-title" tabIndex={-1}>
        <div className="modal-dialog modal-dialog-centered">
          <div className="modal-content">
            <div className="modal-header">
              <h2 className="modal-title h5" id="lf-modal-title">{title}</h2>
              <button type="button" className="btn-close" aria-label="Close" onClick={onCancel} />
            </div>
            <div className="modal-body">
              {children}
              {needNote && (
                <div className="mt-3">
                  <label className="form-label" htmlFor="lf-modal-note">{noteLabel}</label>
                  <textarea id="lf-modal-note" ref={ref} className="form-control" rows={3} value={note} onChange={(e) => setNote(e.target.value)} />
                </div>
              )}
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={onCancel} ref={needNote ? undefined : ref}>Cancel</button>
              <button className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`} disabled={blocked} onClick={() => onConfirm(note.trim())}>{busy ? 'Working…' : confirmLabel}</button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
