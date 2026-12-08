"""Administrator tools (SRS 4.5, FR-9, FR-43 to FR-53, FR-62).

Every endpoint takes `admin: AdminUser`, so students get 403 before any code runs (NFR-SEC01).

LESSON 6 - Role checks:  `admin: AdminUser` means "run require_admin first".
LESSON 15 - Aggregates: dashboards use COUNT queries instead of loading rows into Python.
"""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload, selectinload

from ..deps import AdminUser, DbSession
from ..models import AuditLog, Claim, ClaimStatus, Feedback, Report, ReportStatus, ReportType, Role, User
from ..pagination import paginate
from ..schemas import (
    ActivityOut, ActivityPage, AdminDashboard, ReportOut, ReportPage, UserOut, UserPage, UserStatusChange,
)
from .reports import like_pattern, to_out

router = APIRouter(prefix="/admin", tags=["admin"])


def activity_out(entry: AuditLog) -> ActivityOut:
    return ActivityOut(id=entry.id, actor_id=entry.actor_id,
                       actor_name=entry.actor.full_name if entry.actor else None,
                       action=entry.action, detail=entry.detail, created_at=entry.created_at)


def count(db, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


# ------------------------------------------------------------------ dashboard (FR-43, FR-44, FR-62)
@router.get("/dashboard", response_model=AdminDashboard)
def dashboard(admin: AdminUser, db: DbSession):
    recent = db.scalars(select(Report).options(joinedload(Report.owner), selectinload(Report.images))
                        .order_by(Report.created_at.desc(), Report.id.desc()).limit(5)).unique().all()
    activity = db.scalars(select(AuditLog).options(joinedload(AuditLog.actor))
                          .order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(5)).all()
    return AdminDashboard(
        active_lost_reports=count(db, Report, Report.type == ReportType.lost, Report.status == ReportStatus.open),
        active_found_reports=count(db, Report, Report.type == ReportType.found, Report.status == ReportStatus.open),
        pending_claims=count(db, Claim, Claim.status == ClaimStatus.pending),
        claimed_reports=count(db, Report, Report.status == ReportStatus.claimed),
        returned_reports=count(db, Report, Report.status == ReportStatus.returned),
        hidden_reports=count(db, Report, Report.status == ReportStatus.hidden),
        users_total=count(db, User),
        users_active=count(db, User, User.is_active.is_(True)),
        feedback_count=count(db, Feedback),
        recent_reports=[to_out(r, admin) for r in recent],
        recent_activity=[activity_out(a) for a in activity],
    )


# ------------------------------------------------------------------ accounts (FR-9, FR-45, FR-46)
@router.get("/users", response_model=UserPage)
def list_users(
    admin: AdminUser,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=100, description="Name, email or registration number")] = None,
    role: Role | None = None,
    is_active: bool | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    stmt = select(User)
    if role is not None:
        stmt = stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active.is_(is_active))
    if q:
        pat = like_pattern(q.strip())
        stmt = stmt.where(or_(User.full_name.ilike(pat, escape="\\"), User.email.ilike(pat, escape="\\"),
                              User.registration_number.ilike(pat, escape="\\")))
    rows, total, pages = paginate(db, stmt.order_by(User.id), page, page_size)
    return UserPage(items=[UserOut.model_validate(u) for u in rows], total=total, page=page,
                    page_size=page_size, pages=pages)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def set_user_status(user_id: int, data: UserStatusChange, admin: AdminUser, db: DbSession):
    """Activate or deactivate an account. A deactivated user cannot sign in, and tokens they
    already hold stop working (see get_current_user). The action is written to the audit log."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.id == admin.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "You cannot change your own account status")
    if user.is_active == data.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "The account already has that status")
    reason = data.reason.strip()
    if not data.is_active and not reason:  # FR-46: the action must be explained and recorded
        raise HTTPException(422, "A reason is required to deactivate an account")
    user.is_active = data.is_active
    db.add(AuditLog(actor_id=admin.id, action="account_activated" if data.is_active else "account_deactivated",
                    detail=f"user {user.id} ({user.email}). {reason}".strip()))
    db.commit()
    db.refresh(user)
    return user


# ------------------------------------------------------------------ all reports (FR-47)
@router.get("/reports", response_model=ReportPage)
def list_all_reports(
    admin: AdminUser,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=100)] = None,
    type_: Annotated[ReportType | None, Query(alias="type")] = None,
    status_: Annotated[ReportStatus | None, Query(alias="status")] = None,
    category: Annotated[str | None, Query(max_length=60)] = None,
    owner_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """Every report in every status, including hidden, duplicate and removed ones."""
    stmt = select(Report)
    if type_ is not None:
        stmt = stmt.where(Report.type == type_)
    if status_ is not None:
        stmt = stmt.where(Report.status == status_)
    if category:
        stmt = stmt.where(func.lower(Report.category) == category.strip().lower())
    if owner_id is not None:
        stmt = stmt.where(Report.owner_id == owner_id)
    if date_from:
        stmt = stmt.where(Report.date_event >= date_from)
    if date_to:
        stmt = stmt.where(Report.date_event <= date_to)
    for word in (q or "").split():
        pat = like_pattern(word)
        stmt = stmt.where(or_(Report.title.ilike(pat, escape="\\"), Report.description.ilike(pat, escape="\\"),
                              Report.category.ilike(pat, escape="\\"), Report.location.ilike(pat, escape="\\")))
    stmt = (stmt.options(joinedload(Report.owner), selectinload(Report.images))
            .order_by(Report.created_at.desc(), Report.id.desc()))
    rows, total, pages = paginate(db, stmt, page, page_size)
    return ReportPage(items=[to_out(r, admin) for r in rows], total=total, page=page,
                      page_size=page_size, pages=pages)


# ------------------------------------------------------------------ activity (FR-53, NFR-SEC08)
@router.get("/activity", response_model=ActivityPage)
def activity(
    admin: AdminUser,
    db: DbSession,
    action: Annotated[str | None, Query(max_length=100, description="e.g. claim_approved, report_status")] = None,
    actor_id: int | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    """Who did what and when: report creation, moderation, claim decisions, account changes."""
    stmt = select(AuditLog).options(joinedload(AuditLog.actor))
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if actor_id is not None:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    rows, total, pages = paginate(db, stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()),
                                  page, page_size)
    return ActivityPage(items=[activity_out(a) for a in rows], total=total, page=page,
                        page_size=page_size, pages=pages)
