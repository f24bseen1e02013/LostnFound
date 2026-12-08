"""Feedback on completed recoveries (SRS FR-54 to FR-60).

A "completed recovery" is a claim an administrator approved. Both people involved, the
claimant and the person who posted the found item, may rate the experience once.
There is deliberately no ticket, escalation or complaint queue here (FR-60).
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from ..config import settings
from ..deps import AdminUser, CurrentUser, DbSession
from ..models import AuditLog, Claim, ClaimStatus, Feedback, Report, Role
from ..notifications import notify
from ..pagination import paginate
from ..schemas import (
    AdminFeedbackOut, AdminFeedbackPage, EligibleRecovery, FeedbackCreate, FeedbackOut, FeedbackPage,
    FeedbackRules,
)

router = APIRouter(tags=["feedback"])


def feedback_out(f: Feedback, admin: bool = False) -> FeedbackOut | AdminFeedbackOut:
    base = dict(id=f.id, claim_id=f.claim_id, report_id=f.claim.report_id, report_title=f.claim.report.title,
                rating=f.rating, comment=f.comment, created_at=f.created_at, reopened=f.reopened)
    if not admin:
        return FeedbackOut(**base)
    return AdminFeedbackOut(**base, author_id=f.user_id, author_name=f.author.full_name)


def check_scale(rating: int, comment: str) -> None:
    """FR-57: validate against the configured scale and comment length."""
    if rating > settings.feedback_max_rating:
        raise HTTPException(422, f"Rating must be between 1 and {settings.feedback_max_rating}")
    if len(comment) > settings.feedback_max_comment:
        raise HTTPException(422, f"Comment must be at most {settings.feedback_max_comment} characters")


def involved_in(claim: Claim, user_id: int) -> bool:
    """The claimant, or the person who posted the found item."""
    return claim.claimant_id == user_id or claim.report.owner_id == user_id


@router.get("/feedback/rules", response_model=FeedbackRules)
def feedback_rules():
    return FeedbackRules(min_rating=1, max_rating=settings.feedback_max_rating,
                         max_comment_length=settings.feedback_max_comment)


@router.get("/feedback/eligible", response_model=list[EligibleRecovery])
def eligible_recoveries(user: CurrentUser, db: DbSession):
    """Completed recoveries I took part in, and whether I already left feedback (FR-54)."""
    claims = db.scalars(
        select(Claim).join(Report, Report.id == Claim.report_id)
        .where(Claim.status == ClaimStatus.approved,
               (Claim.claimant_id == user.id) | (Report.owner_id == user.id))
        .options(joinedload(Claim.report)).order_by(Claim.id.desc()).limit(50)
    ).unique().all()
    done = set(db.scalars(select(Feedback.claim_id).where(Feedback.user_id == user.id)))
    return [EligibleRecovery(claim_id=c.id, report_id=c.report_id, report_title=c.report.title,
                             feedback_submitted=c.id in done) for c in claims]


@router.post("/claims/{claim_id}/feedback", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(claim_id: int, data: FeedbackCreate, user: CurrentUser, db: DbSession):
    if user.role == Role.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Feedback is for students")
    claim = db.get(Claim, claim_id)
    if claim is None or not involved_in(claim, user.id):  # 404: do not reveal other people's claims
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recovery not found")
    if claim.status != ClaimStatus.approved:  # FR-54: only completed recoveries
        raise HTTPException(status.HTTP_409_CONFLICT, "Feedback is available once a claim has been approved")
    check_scale(data.rating, data.comment)
    if db.scalar(select(Feedback.id).where(Feedback.user_id == user.id, Feedback.claim_id == claim.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already left feedback for this recovery")  # FR-56

    feedback = Feedback(user_id=user.id, claim_id=claim.id, rating=data.rating, comment=data.comment)
    db.add(feedback)
    try:
        db.commit()
    except IntegrityError:  # two submissions at the same moment: the database's unique rule wins
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already left feedback for this recovery")
    db.refresh(feedback)
    return feedback_out(feedback)


@router.get("/feedback/mine", response_model=FeedbackPage)
def my_feedback(
    user: CurrentUser,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """FR-59: the author can view what they submitted."""
    stmt = (select(Feedback).where(Feedback.user_id == user.id)
            .options(joinedload(Feedback.claim).joinedload(Claim.report))
            .order_by(Feedback.created_at.desc(), Feedback.id.desc()))
    rows, total, pages = paginate(db, stmt, page, page_size)
    return FeedbackPage(items=[feedback_out(f) for f in rows], total=total, page=page,
                        page_size=page_size, pages=pages)


@router.put("/feedback/{feedback_id}", response_model=FeedbackOut)
def correct_feedback(feedback_id: int, data: FeedbackCreate, user: CurrentUser, db: DbSession):
    """FR-56: allowed only after an administrator reopened the entry, and only once."""
    feedback = db.get(Feedback, feedback_id)
    if feedback is None or feedback.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feedback not found")
    if not feedback.reopened:
        raise HTTPException(status.HTTP_409_CONFLICT, "Feedback can only be changed after an administrator reopens it")
    check_scale(data.rating, data.comment)
    feedback.rating, feedback.comment, feedback.reopened = data.rating, data.comment, False
    db.add(AuditLog(actor_id=user.id, action="feedback_corrected", detail=f"feedback {feedback.id}"))
    db.commit()
    db.refresh(feedback)
    return feedback_out(feedback)


# ------------------------------------------------------------------ administrators
@router.get("/admin/feedback", response_model=AdminFeedbackPage)
def admin_list_feedback(
    admin: AdminUser,
    db: DbSession,
    rating: Annotated[int | None, Query(ge=1)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """FR-52, FR-59: review submitted feedback and ratings (read-only, no complaint workflow)."""
    stmt = select(Feedback)
    if rating is not None:
        stmt = stmt.where(Feedback.rating == rating)
    matching = stmt.order_by(None).subquery()
    average = db.scalar(select(func.avg(matching.c.rating)))  # average over the same filtered rows
    stmt = (stmt.options(joinedload(Feedback.claim).joinedload(Claim.report), joinedload(Feedback.author))
            .order_by(Feedback.created_at.desc(), Feedback.id.desc()))
    rows, total, pages = paginate(db, stmt, page, page_size)
    return AdminFeedbackPage(items=[feedback_out(f, admin=True) for f in rows], total=total,
                             average_rating=round(float(average), 2) if average is not None else None,
                             page=page, page_size=page_size, pages=pages)


@router.post("/admin/feedback/{feedback_id}/reopen", response_model=AdminFeedbackOut)
def reopen_feedback(feedback_id: int, admin: AdminUser, db: DbSession):
    feedback = db.get(Feedback, feedback_id)
    if feedback is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feedback not found")
    if feedback.reopened:
        raise HTTPException(status.HTTP_409_CONFLICT, "Feedback is already reopened")
    feedback.reopened = True
    notify(db, feedback.user_id, "An administrator reopened your feedback so you can correct it.", feedback.claim.report_id)
    db.add(AuditLog(actor_id=admin.id, action="feedback_reopened", detail=f"feedback {feedback.id}"))
    db.commit()
    db.refresh(feedback)
    return feedback_out(feedback, admin=True)
