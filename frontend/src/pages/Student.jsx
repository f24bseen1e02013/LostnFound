import { useState } from 'react';
import { api } from '../api.js';
import { useAsync, fmtDate, fmtDateTime } from '../hooks.js';
import { Link } from '../router.jsx';
import ReportCard from '../components/ReportCard.jsx';
import { Alert, Badge, Loading, ErrorBox, Empty, Pagination, Field } from '../components/ui.jsx';

function Stat({ label, value }) { return <div className="card card-body h-100"><span className="lf-stat">{value ?? 0}</span><span className="lf-stat-label">{label}</span></div>; }

export function Dashboard() {
  const { data: d, error, loading, reload } = useAsync(() => api.dashboard(), []);
  const mine = useAsync(() => api.reports({ mine: true, page_size: 50 }), []);
  if (loading && !d) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  const rs = d.reports_by_status || {}, cs = d.claims_by_status || {};
  return (
    <>
      <h1 className="lf-page-title">My dashboard</h1>
      <div className="row g-3 lf-section">
        <div className="col-6 col-md-3"><Stat label="Open reports" value={rs.open} /></div>
        <div className="col-6 col-md-3"><Stat label="Pending claims" value={cs.pending} /></div>
        <div className="col-6 col-md-3"><Stat label="Approved claims" value={cs.approved} /></div>
        <div className="col-6 col-md-3"><Stat label="Unread notifications" value={d.unread_notifications} /></div>
      </div>
      <h2 className="h5">My reports</h2>
      {mine.data && (mine.data.items.length === 0
        ? <Empty>You have not reported anything yet. <Link to="/reports/new">Report an item</Link></Empty>
        : <div className="row g-3">{mine.data.items.map((r) => <div className="col-12 col-sm-6 col-lg-4" key={r.id}><ReportCard r={r} /></div>)}</div>)}
    </>
  );
}

export function MyClaims() {
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.myClaims({ page }), [page]);
  return (
    <>
      <h1 className="lf-page-title">My claims</h1>
      <ErrorBox error={error} onRetry={reload} />
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty>You have not made any claims.</Empty> : (
        <div className="d-grid gap-3">
          {data.items.map((c) => (
            <div className="card card-body" key={c.id}>
              <div className="d-flex justify-content-between flex-wrap gap-2"><h2 className="h6 mb-0"><Link to={`/reports/${c.report_id}`}>{c.report_title}</Link></h2><Badge value={c.status} /></div>
              <div className="small text-muted lf-mono mb-2">Submitted {fmtDateTime(c.created_at)}</div>
              <p className="mb-1" style={{ whiteSpace: 'pre-wrap' }}>{c.explanation}</p>
              {c.decision_note && <p className="mb-1 small"><strong>Admin note:</strong> {c.decision_note}</p>}
              {c.notice && <Alert kind="warning" className="mb-0 mt-2">{c.notice}</Alert>}
            </div>))}
        </div>))}
      {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
    </>
  );
}

export function Notifications() {
  const [page, setPage] = useState(1); const [unreadOnly, setUnreadOnly] = useState(false);
  const { data, error, loading, reload } = useAsync(() => api.notifications({ page, unread_only: unreadOnly || '' }), [page, unreadOnly]);
  async function read(id) { await api.markRead(id).catch(() => {}); reload(); }
  async function readAll() { await api.markAllRead().catch(() => {}); reload(); }
  return (
    <>
      <h1 className="lf-page-title">Notifications</h1>
      <div className="d-flex flex-wrap gap-3 align-items-center mb-3">
        <div className="form-check form-switch mb-0"><input className="form-check-input" type="checkbox" role="switch" id="uo" checked={unreadOnly} onChange={(e) => { setPage(1); setUnreadOnly(e.target.checked); }} /><label className="form-check-label" htmlFor="uo">Unread only</label></div>
        <button className="btn btn-sm btn-secondary" onClick={readAll} disabled={!data?.unread}>Mark all as read</button>
        {data && <span className="text-muted small"><span className="lf-mono">{data.unread}</span> unread</span>}
      </div>
      <ErrorBox error={error} onRetry={reload} />
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty>No notifications.</Empty> : (
        <ul className="list-group">
          {data.items.map((n) => (
            <li key={n.id} className={`list-group-item d-flex justify-content-between align-items-start gap-3 ${n.is_read ? '' : 'lf-unread'}`}>
              <div>{!n.is_read && <span className="lf-badge lf-badge--accent me-2">New</span>}{n.message}
                <div className="small text-muted lf-mono">{fmtDateTime(n.created_at)}{n.report_id && <> · <Link to={`/reports/${n.report_id}`}>View report</Link></>}</div></div>
              {!n.is_read && <button className="btn btn-sm btn-outline-secondary flex-none" onClick={() => read(n.id)}>Mark read</button>}
            </li>))}
        </ul>))}
      {data && <Pagination page={data.page} pages={data.pages} onPage={setPage} />}
    </>
  );
}

export function Feedback() {
  const rules = useAsync(() => api.feedbackRules(), []);
  const elig = useAsync(() => api.feedbackEligible(), []);
  const mine = useAsync(() => api.feedbackMine(), []);
  const [form, setForm] = useState(null); // {claimId, rating, comment, editId?}
  const [err, setErr] = useState(''); const [ok, setOk] = useState('');
  const r = rules.data || { min_rating: 1, max_rating: 5, max_comment_length: 500 };
  const list = mine.data?.items || mine.data || [];
  async function save(e) {
    e.preventDefault(); setErr(''); setOk('');
    try {
      const body = { rating: Number(form.rating), comment: form.comment };
      if (form.editId) await api.editFeedback(form.editId, body); else await api.giveFeedback(form.claimId, body);
      setForm(null); setOk('Thank you, your feedback was saved.'); elig.reload(); mine.reload();
    } catch (x) { setErr(x.message); }
  }
  const pending = (elig.data || []).filter((e) => !e.feedback_submitted);
  return (
    <>
      <h1 className="lf-page-title">Feedback</h1>
      <Alert kind="success">{ok}</Alert>
      <h2 className="h5">Rate a recovery</h2>
      {elig.loading && !elig.data ? <Loading /> : pending.length === 0 ? <Empty>No recovered items are waiting for feedback.</Empty> : (
        <ul className="list-group mb-3">{pending.map((e) => <li key={e.claim_id} className="list-group-item d-flex justify-content-between align-items-center">{e.report_title}<button className="btn btn-sm btn-primary" onClick={() => setForm({ claimId: e.claim_id, rating: r.max_rating, comment: '', title: e.report_title })}>Give feedback</button></li>)}</ul>)}
      {form && (
        <form className="card card-body lf-section" onSubmit={save}>
          <h3 className="h6">{form.title}</h3><Alert kind="danger">{err}</Alert>
          <Field label={`Rating (${r.min_rating}–${r.max_rating})`} id="rating"><select id="rating" className="form-select" value={form.rating} onChange={(e) => setForm({ ...form, rating: e.target.value })}>{Array.from({ length: r.max_rating - r.min_rating + 1 }, (_, i) => r.min_rating + i).map((n) => <option key={n} value={n}>{n}</option>)}</select></Field>
          <Field label="Comment (optional)" id="comment"><textarea id="comment" className="form-control" rows={3} maxLength={r.max_comment_length} value={form.comment} onChange={(e) => setForm({ ...form, comment: e.target.value })} /></Field>
          <div className="d-flex gap-2"><button className="btn btn-primary">Save feedback</button><button type="button" className="btn btn-secondary" onClick={() => setForm(null)}>Cancel</button></div>
        </form>)}
      <h2 className="h5">My feedback</h2>
      {list.length === 0 ? <Empty>You have not left any feedback.</Empty> : (
        <ul className="list-group">{list.map((f) => (
          <li key={f.id} className="list-group-item d-flex justify-content-between gap-3">
            <div><strong>{f.report_title}</strong> <span className="lf-badge lf-badge--accent ms-1">{f.rating}/{r.max_rating}</span>{f.comment && <div>{f.comment}</div>}<div className="small text-muted lf-mono">{fmtDate(f.created_at)}</div></div>
            {f.reopened && <button className="btn btn-sm btn-outline-secondary align-self-start" onClick={() => setForm({ editId: f.id, rating: f.rating, comment: f.comment, title: f.report_title })}>Edit</button>}
          </li>))}</ul>)}
    </>
  );
}
