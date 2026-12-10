import { useState } from 'react';
import { api } from '../api.js';
import { useAsync, fmtDate, fmtDateTime, STATUSES } from '../hooks.js';
import { Link, useRouter } from '../router.jsx';
import { Alert, Badge, Loading, ErrorBox, Empty, Pagination, ConfirmModal } from '../components/ui.jsx';

const TABS = [['/admin', 'Overview'], ['/admin/claims', 'Claims'], ['/admin/reports', 'Reports'], ['/admin/users', 'Users'], ['/admin/feedback', 'Feedback'], ['/admin/activity', 'Activity']];
export function AdminShell({ children }) {
  const { path } = useRouter();
  return (<>
    <h1 className="lf-page-title">Administration</h1>
    <ul className="nav nav-pills mb-3 flex-wrap">{TABS.map(([to, l]) => <li className="nav-item" key={to}><Link to={to} className={`nav-link ${path === to ? 'active' : ''}`} aria-current={path === to ? 'page' : undefined}>{l}</Link></li>)}</ul>
    {children}
  </>);
}
const Stat = ({ label, value }) => <div className="card card-body h-100"><span className="lf-stat">{value ?? 0}</span><span className="lf-stat-label">{label}</span></div>;
const Table = ({ head, children }) => <div className="lf-table-wrap"><table className="table table-hover mb-0"><thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{children}</tbody></table></div>;

export function AdminOverview() {
  const { data: d, error, loading, reload } = useAsync(() => api.adminDashboard(), []);
  if (loading && !d) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  const stats = [['Active lost', d.active_lost_reports], ['Active found', d.active_found_reports], ['Pending claims', d.pending_claims], ['Claimed', d.claimed_reports], ['Returned', d.returned_reports], ['Hidden', d.hidden_reports], ['Users', d.users_total], ['Active users', d.users_active], ['Feedback', d.feedback_count]];
  return (<div className="row g-3">
    <div className="col-12"><div className="row g-3">{stats.map(([l, v]) => <div className="col-6 col-md-4 col-lg-2" key={l}><Stat label={l} value={v} /></div>)}</div></div>
    <div className="col-lg-6"><h2 className="h5">Recent reports</h2><ul className="list-group">{d.recent_reports.map((r) => <li className="list-group-item d-flex justify-content-between gap-2" key={r.id}><Link to={`/reports/${r.id}`}>{r.title}</Link><Badge value={r.status} /></li>)}</ul></div>
    <div className="col-lg-6"><h2 className="h5">Recent activity</h2><ul className="list-group">{d.recent_activity.map((a) => <li className="list-group-item small" key={a.id}><span className="lf-mono">{a.action}</span> — {a.detail}<div className="text-muted lf-mono">{fmtDateTime(a.created_at)}</div></li>)}</ul></div>
  </div>);
}

export function AdminClaims() {
  const [status, setStatus] = useState('pending'); const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.adminClaims({ status, page }), [status, page]);
  const [open, setOpen] = useState(null); const [dec, setDec] = useState(null); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  async function decide(note) {
    setBusy(true);
    try { await api.decide(dec.claim.id, dec.decision, note); setMsg({ kind: 'success', text: `Claim ${dec.decision}.` }); setDec(null); setOpen(null); reload(); }
    catch (x) { setMsg({ kind: 'danger', text: x.message }); setDec(null); } finally { setBusy(false); }
  }
  return (<>
    <div className="d-flex gap-3 align-items-center mb-3"><label className="form-label mb-0" htmlFor="cs">Status</label><select id="cs" className="form-select w-auto" value={status} onChange={(e) => { setPage(1); setStatus(e.target.value); }}><option value="">All</option><option>pending</option><option>approved</option><option>rejected</option></select></div>
    {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}<ErrorBox error={error} onRetry={reload} />
    {loading && !data && <Loading />}
    {data && (data.items.length === 0 ? <Empty>No claims.</Empty> : <div className="d-grid gap-3">{data.items.map((c) => (
      <div className="card card-body" key={c.id}>
        <div className="d-flex justify-content-between flex-wrap gap-2"><h2 className="h6 mb-0"><Link to={`/reports/${c.report_id}`}>{c.report_title}</Link> <span className="text-muted fw-normal">· claimed by {c.claimant_name}{c.claimant_registration_number && <span className="lf-mono"> ({c.claimant_registration_number})</span>}</span></h2><Badge value={c.status} /></div>
        <div className="small text-muted lf-mono">{fmtDateTime(c.created_at)}</div>
        <p className="mt-2 mb-1" style={{ whiteSpace: 'pre-wrap' }}>{c.explanation}</p>
        {c.identifying_details && <p className="mb-1 small"><strong>Details:</strong> {c.identifying_details}</p>}
        <p className="small text-muted mb-2">Report: {c.report_description}</p>
        {c.decision_note && <p className="small mb-2"><strong>Decision note:</strong> {c.decision_note}</p>}
        {c.status === 'pending' && <div className="d-flex gap-2"><button className="btn btn-sm btn-primary" onClick={() => setDec({ claim: c, decision: 'approved' })}>Approve</button><button className="btn btn-sm btn-outline-danger" onClick={() => setDec({ claim: c, decision: 'rejected' })}>Reject</button></div>}
      </div>))}</div>)}
    {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
    {dec && <ConfirmModal title={`${dec.decision === 'approved' ? 'Approve' : 'Reject'} this claim?`} danger={dec.decision === 'rejected'} needNote noteLabel="Note for the claimant" confirmLabel={dec.decision === 'approved' ? 'Approve' : 'Reject'} busy={busy} onCancel={() => setDec(null)} onConfirm={decide}>{dec.claim.report_title}</ConfirmModal>}
  </>);
}

export function AdminReports() {
  const [status, setStatus] = useState(''); const [q, setQ] = useState(''); const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.adminReports({ status, q, page }), [status, q, page]);
  return (<>
    <div className="row g-3 mb-3"><div className="col-md-4"><label className="form-label" htmlFor="rs">Status</label><select id="rs" className="form-select" value={status} onChange={(e) => { setPage(1); setStatus(e.target.value); }}><option value="">All</option>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select></div>
      <div className="col-md-4"><label className="form-label" htmlFor="rq">Search</label><input id="rq" className="form-control" value={q} onChange={(e) => { setPage(1); setQ(e.target.value); }} /></div></div>
    <ErrorBox error={error} onRetry={reload} />{loading && !data && <Loading />}
    {data && (data.items.length === 0 ? <Empty>No reports.</Empty> : <Table head={['Title', 'Type', 'Status', 'Owner', 'Date']}>{data.items.map((r) => <tr key={r.id}><td><Link to={`/reports/${r.id}`}>{r.title}</Link></td><td>{r.type}</td><td><Badge value={r.status} /></td><td>{r.owner_name}</td><td className="lf-mono">{fmtDate(r.created_at)}</td></tr>)}</Table>)}
    {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
  </>);
}

export function AdminUsers() {
  const [q, setQ] = useState(''); const [active, setActive] = useState(''); const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.adminUsers({ q, is_active: active, page }), [q, active, page]);
  const [target, setTarget] = useState(null); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  async function go(reason) {
    setBusy(true);
    try { await api.setUserActive(target.id, !target.is_active, reason); setMsg({ kind: 'success', text: `${target.full_name} ${target.is_active ? 'deactivated' : 'reactivated'}.` }); setTarget(null); reload(); }
    catch (x) { setMsg({ kind: 'danger', text: x.message }); setTarget(null); } finally { setBusy(false); }
  }
  return (<>
    <div className="row g-3 mb-3"><div className="col-md-5"><label className="form-label" htmlFor="uq">Search name, email, reg. no.</label><input id="uq" className="form-control" value={q} onChange={(e) => { setPage(1); setQ(e.target.value); }} /></div>
      <div className="col-md-3"><label className="form-label" htmlFor="ua">Account</label><select id="ua" className="form-select" value={active} onChange={(e) => { setPage(1); setActive(e.target.value); }}><option value="">All</option><option value="true">Active</option><option value="false">Deactivated</option></select></div></div>
    {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}<ErrorBox error={error} onRetry={reload} />{loading && !data && <Loading />}
    {data && (data.items.length === 0 ? <Empty>No users.</Empty> : <Table head={['Name', 'Email', 'Reg. no.', 'Role', 'Account', '']}>{data.items.map((u) => <tr key={u.id}><td>{u.full_name}</td><td>{u.email}</td><td className="lf-mono">{u.registration_number}</td><td>{u.role}</td><td><Badge value={u.is_active ? 'approved' : 'rejected'} label={u.is_active ? 'Active' : 'Deactivated'} /></td><td className="text-end">{u.role !== 'admin' && <button className={`btn btn-sm ${u.is_active ? 'btn-outline-danger' : 'btn-outline-secondary'}`} onClick={() => setTarget(u)}>{u.is_active ? 'Deactivate' : 'Reactivate'}</button>}</td></tr>)}</Table>)}
    {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
    {target && <ConfirmModal title={`${target.is_active ? 'Deactivate' : 'Reactivate'} ${target.full_name}?`} danger={target.is_active} needNote noteLabel="Reason" confirmLabel={target.is_active ? 'Deactivate' : 'Reactivate'} busy={busy} onCancel={() => setTarget(null)} onConfirm={go}>{target.is_active ? 'They will be signed out and unable to sign in.' : 'They will be able to sign in again.'}</ConfirmModal>}
  </>);
}

export function AdminFeedback() {
  const [rating, setRating] = useState(''); const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.adminFeedback({ rating, page }), [rating, page]);
  return (<>
    <div className="d-flex gap-3 align-items-center mb-3"><label className="form-label mb-0" htmlFor="fr">Rating</label><select id="fr" className="form-select w-auto" value={rating} onChange={(e) => { setPage(1); setRating(e.target.value); }}><option value="">All</option>{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select>
      {data?.average_rating != null && <span className="text-muted">Average <span className="lf-mono">{data.average_rating.toFixed(2)}</span></span>}</div>
    <ErrorBox error={error} onRetry={reload} />{loading && !data && <Loading />}
    {data && (data.items.length === 0 ? <Empty>No feedback.</Empty> : <Table head={['Report', 'By', 'Rating', 'Comment', '']}>{data.items.map((f) => <tr key={f.id}><td>{f.report_title}</td><td>{f.author_name}</td><td className="lf-mono">{f.rating}</td><td>{f.comment}</td><td className="text-end">{!f.reopened && <button className="btn btn-sm btn-outline-secondary" onClick={() => api.reopenFeedback(f.id).then(reload)}>Reopen</button>}</td></tr>)}</Table>)}
    {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
  </>);
}

export function AdminActivity() {
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.adminActivity({ page }), [page]);
  return (<><ErrorBox error={error} onRetry={reload} />{loading && !data && <Loading />}
    {data && (data.items.length === 0 ? <Empty>No activity.</Empty> : <Table head={['When', 'Who', 'Action', 'Detail']}>{data.items.map((a) => <tr key={a.id}><td className="lf-mono">{fmtDateTime(a.created_at)}</td><td>{a.actor_name || '—'}</td><td className="lf-mono">{a.action}</td><td>{a.detail}</td></tr>)}</Table>)}
    {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}</>);
}
