import { useState } from 'react';
import { api } from '../api.js';
import { useAsync, CATEGORIES } from '../hooks.js';
import ReportCard from '../components/ReportCard.jsx';
import { Loading, ErrorBox, Empty, Pagination } from '../components/ui.jsx';

export default function Browse() {
  const blank = { q: '', type: '', category: '', location: '', date_from: '', date_to: '' };
  const [draft, setDraft] = useState(blank); const [applied, setApplied] = useState(blank); const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useAsync(() => api.reports({ ...applied, page, page_size: 12 }), [applied, page]);
  const set = (k) => (e) => setDraft({ ...draft, [k]: e.target.value });
  return (
    <>
      <h1 className="lf-page-title">Browse lost &amp; found items</h1>
      <form className="card card-body lf-section" role="search" onSubmit={(e) => { e.preventDefault(); setPage(1); setApplied(draft); }}>
        <div className="row g-3">
          <div className="col-md-6"><label className="form-label" htmlFor="q">Search</label><input id="q" className="form-control" placeholder="wallet, keys, backpack…" value={draft.q} onChange={set('q')} /></div>
          <div className="col-6 col-md-3"><label className="form-label" htmlFor="ftype">Type</label><select id="ftype" className="form-select" value={draft.type} onChange={set('type')}><option value="">All</option><option value="lost">Lost</option><option value="found">Found</option></select></div>
          <div className="col-6 col-md-3"><label className="form-label" htmlFor="fcat">Category</label><select id="fcat" className="form-select" value={draft.category} onChange={set('category')}><option value="">All</option>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></div>
          <div className="col-md-4"><label className="form-label" htmlFor="floc">Location</label><input id="floc" className="form-control" value={draft.location} onChange={set('location')} /></div>
          <div className="col-6 col-md-3"><label className="form-label" htmlFor="dfrom">From</label><input id="dfrom" type="date" className="form-control" value={draft.date_from} onChange={set('date_from')} /></div>
          <div className="col-6 col-md-3"><label className="form-label" htmlFor="dto">To</label><input id="dto" type="date" className="form-control" value={draft.date_to} onChange={set('date_to')} /></div>
          <div className="col-md-2 d-flex align-items-end gap-2"><button className="btn btn-primary flex-fill">Search</button><button type="button" className="btn btn-secondary" onClick={() => { setDraft(blank); setApplied(blank); setPage(1); }}>Clear</button></div>
        </div>
      </form>
      <ErrorBox error={error} onRetry={reload} />
      {loading && !data && <Loading />}
      {data && (data.items.length === 0
        ? <Empty>No items match your search. Try fewer filters, or <a href="#/reports/new">report the item</a> yourself.</Empty>
        : <>
            <p className="text-muted small" aria-live="polite"><span className="lf-mono">{data.total}</span> result{data.total === 1 ? '' : 's'}</p>
            <div className="row g-3">{data.items.map((r) => <div className="col-12 col-sm-6 col-lg-4 col-xl-3" key={r.id}><ReportCard r={r} /></div>)}</div>
            <Pagination page={data.page} pages={data.pages} onPage={setPage} />
          </>)}
    </>
  );
}
