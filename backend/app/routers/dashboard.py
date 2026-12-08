"""The student's own dashboard (SRS FR-61)."""
from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload, selectinload

from ..deps import CurrentUser, DbSession
from ..models import Claim, Notification, Report, ReportStatus
from ..schemas import StudentDashboard
from .claims import claim_out
from .reports import to_out

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=StudentDashboard)
def my_dashboard(user: CurrentUser, db: DbSession):
    """My reports, my claims and their current statuses, in one request."""
    report_counts = dict(db.execute(
        select(Report.status, func.count()).where(Report.owner_id == user.id, Report.status != ReportStatus.removed)
        .group_by(Report.status)).all())
    claim_counts = dict(db.execute(
        select(Claim.status, func.count()).where(Claim.claimant_id == user.id).group_by(Claim.status)).all())
    recent_reports = db.scalars(
        select(Report).where(Report.owner_id == user.id, Report.status != ReportStatus.removed)
        .options(joinedload(Report.owner), selectinload(Report.images))
        .order_by(Report.created_at.desc(), Report.id.desc()).limit(5)).unique().all()
    recent_claims = db.scalars(
        select(Claim).where(Claim.claimant_id == user.id).options(joinedload(Claim.report))
        .order_by(Claim.created_at.desc(), Claim.id.desc()).limit(5)).unique().all()
    unread = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.is_read.is_(False))) or 0
    return StudentDashboard(
        reports_by_status={s.value: n for s, n in report_counts.items()},
        claims_by_status={s.value: n for s, n in claim_counts.items()},
        unread_notifications=unread,
        recent_reports=[to_out(r, user) for r in recent_reports],
        recent_claims=[claim_out(c) for c in recent_claims],
    )
