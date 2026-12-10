import { useState } from 'react';
import ThemePicker from '../theme/ThemePicker.jsx';
import { useTheme } from '../theme/ThemeContext.jsx';
import { THEMES } from '../theme/themes.js';
import { Alert, Badge, ConfirmModal } from '../components/ui.jsx';

/** Appearance settings plus a component sampler so every state can be checked in the active theme. */
export default function Appearance() {
  const { theme } = useTheme();
  const [modal, setModal] = useState(false); const [tab, setTab] = useState('a'); const [sw, setSw] = useState(true);
  const current = THEMES.find((t) => t.id === theme);
  return (
    <>
      <h1 className="lf-page-title">Appearance</h1>
      <p className="lf-page-sub">Choose how the portal looks. Your choice is saved on this device and applies immediately.</p>
      <div className="lf-section"><ThemePicker /></div>
      <h2 className="h5">Preview of components in <span>{current.name}</span></h2>
      <div className="card card-body lf-section">
        <div className="row g-4">
          <div className="col-lg-6">
            <h3 className="h6">Buttons</h3>
            <div className="d-flex flex-wrap gap-2 mb-3">
              <button className="btn btn-primary">Primary</button><button className="btn btn-secondary">Secondary</button><button className="btn btn-outline-primary">Outline</button>
              <button className="btn btn-danger">Danger</button><button className="btn btn-link">Link</button><button className="btn btn-primary" disabled>Disabled</button>
            </div>
            <h3 className="h6">Form controls</h3>
            <label className="form-label" htmlFor="s1">Text input</label><input id="s1" className="form-control mb-2" placeholder="Placeholder" />
            <label className="form-label" htmlFor="s2">Invalid input</label><input id="s2" className="form-control is-invalid" defaultValue="Wrong value" /><div className="invalid-feedback mb-2">Error: this field is required.</div>
            <label className="form-label" htmlFor="s3">Valid input</label><input id="s3" className="form-control is-valid mb-1" defaultValue="Looks good" /><div className="valid-feedback mb-2">Saved.</div>
            <label className="form-label" htmlFor="s4">Select</label><select id="s4" className="form-select mb-2"><option>Electronics</option><option>Keys</option></select>
            <label className="form-label" htmlFor="s5">Disabled</label><input id="s5" className="form-control mb-3" disabled value="Not editable" readOnly />
            <div className="d-flex flex-wrap gap-3">
              <div className="form-check"><input className="form-check-input" type="checkbox" id="c1" defaultChecked /><label className="form-check-label" htmlFor="c1">Checked</label></div>
              <div className="form-check"><input className="form-check-input" type="checkbox" id="c2" /><label className="form-check-label" htmlFor="c2">Unchecked</label></div>
              <div className="form-check"><input className="form-check-input" type="radio" name="r" id="r1" defaultChecked /><label className="form-check-label" htmlFor="r1">Radio</label></div>
              <div className="form-check form-switch"><input className="form-check-input" type="checkbox" role="switch" id="sw" checked={sw} onChange={(e) => setSw(e.target.checked)} /><label className="form-check-label" htmlFor="sw">Switch {sw ? 'on' : 'off'}</label></div>
            </div>
          </div>
          <div className="col-lg-6">
            <h3 className="h6">Status badges</h3>
            <div className="d-flex flex-wrap gap-2 mb-3">{['open', 'claimed', 'returned', 'closed', 'hidden', 'duplicate'].map((s) => <Badge key={s} value={s} />)}</div>
            <h3 className="h6">Alerts</h3>
            <Alert kind="success">Report saved.</Alert><Alert kind="info">Handover happens at the security office.</Alert><Alert kind="warning">Bring your student card.</Alert><Alert kind="danger">Could not save the claim.</Alert>
            <h3 className="h6">Progress</h3>
            <div className="progress mb-2" role="progressbar" aria-label="Upload" aria-valuenow={60} aria-valuemin={0} aria-valuemax={100}><div className="progress-bar" style={{ width: '60%' }} /></div>
            <div className="progress is-error mb-3" role="progressbar" aria-label="Failed upload" aria-valuenow={100} aria-valuemin={0} aria-valuemax={100}><div className="progress-bar" style={{ width: '100%' }} /></div>
            <h3 className="h6">Tabs and tooltip</h3>
            <ul className="nav nav-tabs mb-2" role="tablist">{[['a', 'Details'], ['b', 'History'], ['c', 'Disabled']].map(([k, l]) => <li className="nav-item" key={k}><button className={`nav-link ${tab === k ? 'active' : ''} ${k === 'c' ? 'disabled' : ''}`} role="tab" aria-selected={tab === k} disabled={k === 'c'} onClick={() => setTab(k)}>{l}</button></li>)}</ul>
            <p className="small">Selected tab: {tab === 'a' ? 'Details' : 'History'}. <span className="lf-tip" tabIndex={0} data-tip="Tooltips use the surface tokens">Hover or focus me</span></p>
            <h3 className="h6">Table</h3>
            <div className="lf-table-wrap mb-3"><table className="table table-hover mb-0"><thead><tr><th>Item</th><th>Status</th><th>Date</th></tr></thead><tbody><tr><td>Black backpack</td><td><Badge value="open" /></td><td className="lf-mono">06 Dec</td></tr><tr><td>Student card</td><td><Badge value="returned" /></td><td className="lf-mono">02 Dec</td></tr></tbody></table></div>
            <button className="btn btn-secondary" onClick={() => setModal(true)}>Open dialog</button>
          </div>
        </div>
      </div>
      {modal && <ConfirmModal title="Sample dialog" confirmLabel="OK" onCancel={() => setModal(false)} onConfirm={() => setModal(false)}>Dialogs, overlays and focus rings follow the theme too.</ConfirmModal>}
    </>
  );
}
