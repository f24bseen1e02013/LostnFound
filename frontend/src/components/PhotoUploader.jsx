import { useEffect, useRef, useState } from 'react';
import { api, uploadImage } from '../api.js';
import { useAsync } from '../hooks.js';
import { Alert } from './ui.jsx';

/** Picks images, checks them against the backend's rules, uploads each with a progress bar. */
export default function PhotoUploader({ reportId, existing = 0, onDone, onChange }) {
  const rules = useAsync(() => api.uploadRules(), []);
  const [items, setItems] = useState([]); // {name, pct, state:'uploading'|'done'|'error', msg}
  const input = useRef(null);
  useEffect(() => { onChange?.(items.some((i) => i.state === 'uploading')); }, [items]); // eslint-disable-line

  const maxMb = rules.data ? Math.round(rules.data.max_bytes / 1048576) : 5;
  const maxN = rules.data?.max_images_per_report ?? 5;

  async function pick(e) {
    const files = [...e.target.files]; e.target.value = '';
    let room = maxN - existing - items.filter((i) => i.state === 'done').length;
    for (const file of files) {
      const id = Math.random();
      const upd = (p) => setItems((l) => l.map((i) => (i.id === id ? { ...i, ...p } : i)));
      setItems((l) => [...l, { id, name: file.name, pct: 0, state: 'uploading' }]);
      if (room <= 0) { upd({ state: 'error', msg: `Limit of ${maxN} photos reached.` }); continue; }
      if (rules.data && !rules.data.allowed_types.includes(file.type)) { upd({ state: 'error', msg: 'Only JPG, PNG or WebP images are allowed.' }); continue; }
      if (rules.data && file.size > rules.data.max_bytes) { upd({ state: 'error', msg: `Larger than ${maxMb} MB.` }); continue; }
      room--;
      try { await uploadImage(reportId, file, (pct) => upd({ pct })); upd({ state: 'done', pct: 100 }); onDone?.(); }
      catch (err) { room++; upd({ state: 'error', msg: err.message }); }
    }
  }
  return (
    <div>
      <label className="form-label" htmlFor="photos">Photos (optional)</label>
      <input id="photos" ref={input} type="file" className="form-control" accept="image/jpeg,image/png,image/webp" multiple onChange={pick} />
      <div className="form-text">Up to {maxN} photos, JPG/PNG/WebP, {maxMb} MB each.</div>
      <ul className="list-unstyled mt-2 mb-0">
        {items.map((i) => (
          <li key={i.id} className="mb-2">
            <div className="d-flex justify-content-between small"><span>{i.name}</span><span className="lf-mono">{i.state === 'done' ? 'Uploaded' : i.state === 'error' ? 'Failed' : `${i.pct}%`}</span></div>
            <div className={`progress ${i.state === 'error' ? 'is-error' : i.state === 'done' ? 'is-success' : ''}`} role="progressbar" aria-label={`Upload ${i.name}`} aria-valuenow={i.pct} aria-valuemin={0} aria-valuemax={100}><div className="progress-bar" style={{ width: `${i.state === 'error' ? 100 : i.pct}%` }} /></div>
            {i.msg && <div className="invalid-feedback">Error: {i.msg}</div>}
          </li>))}
      </ul>
      {rules.error && <Alert kind="warning">Could not load upload rules; the server will still check your files.</Alert>}
    </div>
  );
}
