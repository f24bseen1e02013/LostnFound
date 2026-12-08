"""Lost & Found reports: create, search, view, edit, change status, delete (SRS FR-11 to FR-30).

LESSON 9 - Query parameters. In  GET /reports?q=wallet&type=found&page=2  everything after
the "?" arrives as function parameters with a default value. FastAPI converts and validates
them using the type hints (page must be an int >= 1, type must be "lost" or "found").

LESSON 10 - Building a SQL query step by step. Start with select(Report), add .where(...)
for each filter the user supplied, then count, order and slice one page. Only the filters
that were sent get added, so filters combine freely (FR-26).

LESSON 11 - Business rules live in the endpoint, not in the frontend. The browser can be
tampered with, so the server re-checks who may do what (NFR-SEC06).
"""
import math
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import joinedload, selectinload

from ..deps import CurrentUser, DbSession
from ..models import AuditLog, Report, ReportStatus, ReportStatusHistory, ReportType, Role, User
from ..notifications import notify
from ..uploads import delete_file
from ..schemas import (
    ReportCreate, ReportOut, ReportPage, ReportStatusChange, ReportUpdate, StatusHistoryOut,
)

router = APIRouter(prefix="/reports", tags=["reports"])

# Statuses any signed-in student may browse. The rest are admin moderation states (FR-21, FR-28).
PUBLIC_STATUSES = {ReportStatus.open, ReportStatus.claimed, ReportStatus.returned, ReportStatus.closed}
MODERATION_STATUSES = {ReportStatus.hidden, ReportStatus.duplicate, ReportStatus.removed}


# ------------------------------------------------------------------ helpers
def like_pattern(text: str) -> str:
    """Make user text safe for LIKE: % and _ are wildcards, so escape them first."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def to_out(report: Report, user: User) -> ReportOut:
    out = ReportOut.model_validate(report)
    out.is_mine = report.owner_id == user.id
    if user.role == Role.admin:  # owner identity is for moderators only (FR-22)
        out.owner_name = report.owner.full_name
    return out


def get_visible_report(db, report_id: int, user: User) -> Report:
    """Return the report, or 404. Moderated reports are visible only to their owner and admins.
    404 (not 403) so outsiders cannot even learn that a hidden report exists."""
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    allowed = report.status in PUBLIC_STATUSES or report.owner_id == user.id or user.role == Role.admin
    if not allowed:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return report


def change_status(db, report: Report, new_status: ReportStatus, actor: User, note: str = "") -> None:
    """The one place a status changes. Keeps history (FR-20) and the audit log (NFR-SEC08)."""
    old = report.status
    report.status = new_status
    db.add(ReportStatusHistory(report_id=report.id, old_status=old, new_status=new_status,
                               actor_id=actor.id, note=note))
    db.add(AuditLog(actor_id=actor.id, action="report_status",
                    detail=f"report {report.id}: {old.value} -> {new_status.value}. {note}".strip()))


# ------------------------------------------------------------------ endpoints
@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(data: ReportCreate, user: CurrentUser, db: DbSession):
    # owner and status are set by the SERVER, never taken from the client (FR-15).
    report = Report(owner_id=user.id, **data.model_dump())
    db.add(report)
    db.flush()  # gives the report its id
    db.add(ReportStatusHistory(report_id=report.id, old_status=None,
                               new_status=ReportStatus.open, actor_id=user.id, note="Created"))
    db.commit()  # confirm to the user only after the data is saved (NFR-Q03)
    db.refresh(report)
    return to_out(report, user)


@router.get("", response_model=ReportPage)
def list_reports(
    user: CurrentUser,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=100, description="Keywords in name, description, category or location")] = None,
    type_: Annotated[ReportType | None, Query(alias="type")] = None,  # "type" is a Python builtin
    category: Annotated[str | None, Query(max_length=60)] = None,
    location: Annotated[str | None, Query(max_length=150)] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    status_: Annotated[ReportStatus | None, Query(alias="status")] = None,
    mine: Annotated[bool, Query(description="Only my own reports")] = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    stmt = select(Report)
    is_admin = user.role == Role.admin

    if mine:
        stmt = stmt.where(Report.owner_id == user.id, Report.status != ReportStatus.removed)
        if status_ is not None:
            stmt = stmt.where(Report.status == status_)
    else:
        if status_ is not None and status_ not in PUBLIC_STATUSES and not is_admin:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Only administrators can list moderated reports")
        # FR-28: by default only active (open) reports are shown.
        stmt = stmt.where(Report.status == (status_ or ReportStatus.open))

    if type_ is not None:
        stmt = stmt.where(Report.type == type_)
    if category:
        stmt = stmt.where(func.lower(Report.category) == category.strip().lower())
    if location:
        stmt = stmt.where(Report.location.ilike(like_pattern(location.strip()), escape="\\"))
    if date_from:
        stmt = stmt.where(Report.date_event >= date_from)
    if date_to:
        stmt = stmt.where(Report.date_event <= date_to)
    if q:
        # FR-24: every word must appear somewhere in name / description / category / location.
        for word in q.split():
            pat = like_pattern(word)
            stmt = stmt.where(or_(
                Report.title.ilike(pat, escape="\\"),
                Report.description.ilike(pat, escape="\\"),
                Report.category.ilike(pat, escape="\\"),
                Report.location.ilike(pat, escape="\\"),
            ))

    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(
        stmt.options(joinedload(Report.owner), selectinload(Report.images))  # load owners and photos up front
        .order_by(Report.created_at.desc(), Report.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).unique().all()
    return ReportPage(
        items=[to_out(r, user) for r in rows],
        total=total, page=page, page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{report_id}", response_model=ReportOut)
def get_report(report_id: int, user: CurrentUser, db: DbSession):
    return to_out(get_visible_report(db, report_id, user), user)


@router.patch("/{report_id}", response_model=ReportOut)
def edit_report(report_id: int, data: ReportUpdate, user: CurrentUser, db: DbSession):
    report = get_visible_report(db, report_id, user)
    if report.owner_id != user.id:  # FR-18, NFR-SEC06
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only edit your own reports")
    if report.status != ReportStatus.open:  # FR-17: only while active and not locked
        raise HTTPException(status.HTTP_409_CONFLICT, "Only active reports can be edited")
    # exclude_unset: only what the client sent; drop explicit nulls (all columns are required).
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    for field, value in changes.items():
        setattr(report, field, value)
    db.commit()
    db.refresh(report)
    return to_out(report, user)


@router.patch("/{report_id}/status", response_model=ReportOut)
def update_status(report_id: int, data: ReportStatusChange, user: CurrentUser, db: DbSession):
    report = get_visible_report(db, report_id, user)
    note = data.note.strip()
    if report.status == data.status:
        raise HTTPException(status.HTTP_409_CONFLICT, "Report already has that status")

    if user.role == Role.admin:  # FR-21, FR-51
        if data.status in MODERATION_STATUSES and not note:
            raise HTTPException(422, "A note is required for moderation actions")
    elif report.owner_id == user.id:  # FR-19: owners may only close their own active report
        if not (report.status == ReportStatus.open and data.status == ReportStatus.closed):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only close your own active report")
    else:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed")

    change_status(db, report, data.status, user, note)
    if user.role == Role.admin and data.status in MODERATION_STATUSES and report.owner_id != user.id:
        # FR-64: tell the owner about a material moderation action on their report
        notify(db, report.owner_id, f'Your report "{report.title}" was set to {data.status.value}. Reason: {note}', report.id)
    db.commit()
    db.refresh(report)
    return to_out(report, user)


@router.get("/{report_id}/history", response_model=list[StatusHistoryOut])
def report_history(report_id: int, user: CurrentUser, db: DbSession):
    report = get_visible_report(db, report_id, user)
    if report.owner_id != user.id and user.role != Role.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed")
    return db.scalars(
        select(ReportStatusHistory).where(ReportStatusHistory.report_id == report.id)
        .order_by(ReportStatusHistory.id)
    ).all()


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: int, user: CurrentUser, db: DbSession):
    report = get_visible_report(db, report_id, user)
    if report.owner_id != user.id:  # FR-18
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only delete your own reports")
    if report.claims:  # keep the record once someone has claimed the item
        raise HTTPException(status.HTTP_409_CONFLICT, "A report with claims cannot be deleted; close it instead")
    db.add(AuditLog(actor_id=user.id, action="report_deleted", detail=f"report {report.id}: {report.title}"))
    files = [img.file_path for img in report.images]
    db.execute(delete(ReportStatusHistory).where(ReportStatusHistory.report_id == report.id))
    db.delete(report)  # images are removed with it (cascade on the relationship)
    db.commit()
    for name in files:  # remove photos from disk only after the database change succeeded
        delete_file(name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
