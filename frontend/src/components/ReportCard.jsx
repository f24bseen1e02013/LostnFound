import { Link } from '../router.jsx';
import { Badge, AuthImage } from './ui.jsx';
import { fmtDate } from '../hooks.js';

export default function ReportCard({ r }) {
  return (
    <Link to={`/reports/${r.id}`} className="lf-card-link">
      <div className="card h-100">
        {r.images?.[0] ? <AuthImage url={r.images[0].url} alt="" className="lf-thumb" /> : <div className="lf-thumb">No photo</div>}
        <div className="card-body">
          <div className="d-flex gap-2 mb-2 flex-wrap"><Badge value={r.type} label={r.type === 'lost' ? 'Lost' : 'Found'} /><Badge value={r.status} /></div>
          <h3 className="card-title h6">{r.title}</h3>
          <div className="small text-muted">{r.category} · {r.location}</div>
          <div className="small text-muted lf-mono">{fmtDate(r.date_event)}</div>
        </div>
      </div>
    </Link>
  );
}
