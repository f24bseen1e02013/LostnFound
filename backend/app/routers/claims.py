"""Claims: a student asks for a found item back, an administrator decides (SRS FR-31 to FR-42).

LESSON 13 - A workflow with states. A claim moves  pending -> approved | rejected  and never
back. Every endpoint first checks "is the claim in the right state?" and answers 409 Conflict
if not. The decision endpoint changes several things (claim, report, other claims,
notifications, audit log) and commits ONCE at the end, so they all succeed or none do.

LESSON 14 - Privacy by design. Claim evidence is visible only to the claimant and admins
(FR-36, FR-42, NFR-SEC07). Everyone else gets 404, so they cannot even tell a claim exists.
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from ..deps import AdminUser, CurrentUser, DbSession
from ..models import AuditLog, Claim, ClaimStatus, ReportStatus, ReportType, Role, User
from ..notifications import notify
from ..pagination import paginate
from ..schemas import (
    HANDOVER_NOTICE, AdminClaimOut, AdminClaimPage, ClaimCreate, ClaimDecision, ClaimOut, ClaimPage,
)
from .reports import change_status, get_visible_report

router = APIRouter(tags=["claims"])


# ------------------------------------------------------------------ helpers
def claim_out(claim: Claim, admin: bool = False) -> ClaimOut | AdminClaimOut:
    base = dict(
        id=claim.id,
        report_id=claim.report_id,
        report_title=claim.report.title,
        status=claim.status,
        explanation=claim.proof_text,
        identifying_details=claim.identifying_details or "",
        created_at=claim.created_at,
        decided_at=claim.decided_at,
        decision_note=claim.decision_note or "",
        notice=HANDOVER_NOTICE if claim.status == ClaimStatus.approved else None,
    )
    if not admin:
        return ClaimOut(**base)
    return AdminClaimOut(
        **base,
        claimant_id=claim.claimant_id,
        claimant_name=claim.claimant.full_name,
        claimant_registration_number=getattr(claim.claimant, "registration_number", None),
        report_status=claim.report.status,
        report_description=claim.report.description,
        report_location=claim.report.location,
    )


def stamp_decision(claim: Claim, new_status: ClaimStatus, admin: User, note: str) -> None:
    """Record who decided, when, and why (FR-39)."""
    claim.status = new_status
    claim.reviewed_by = admin.id
    claim.decision_note = note
    claim.decided_at = func.now()


# ------------------------------------------------------------------ student endpoints
@router.post("/reports/{report_id}/claims", response_model=ClaimOut, status_code=status.HTTP_201_CREATED)
def create_claim(report_id: int, data: ClaimCreate, user: CurrentUser, db: DbSession):
    if user.role == Role.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrators review claims; they cannot submit them")
    report = get_visible_report(db, report_id, user)
    if report.owner_id == user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot claim your own report")
    if report.type != ReportType.found:  # FR-31
        raise HTTPException(status.HTTP_409_CONFLICT, "Only Found reports can be claimed")
    if report.status != ReportStatus.open:  # FR-31, FR-41
        raise HTTPException(status.HTTP_409_CONFLICT, "This report is not open for claims")

    duplicate = db.scalar(select(Claim.id).where(
        Claim.report_id == report.id, Claim.claimant_id == user.id, Claim.status == ClaimStatus.pending))
    if duplicate:  # FR-33
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a pending claim for this report")

    claim = Claim(report_id=report.id, claimant_id=user.id, proof_text=data.explanation,
                  identifying_details=data.identifying_details)  # status starts as pending (FR-34)
    db.add(claim)
    try:
        db.flush()  # the database's unique index catches two simultaneous submissions
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a pending claim for this report")

    for admin in db.scalars(select(User).where(User.role == Role.admin, User.is_active.is_(True))):
        notify(db, admin.id, f'New claim on "{report.title}" is waiting for review.', report.id)
    db.add(AuditLog(actor_id=user.id, action="claim_created", detail=f"claim {claim.id} on report {report.id}"))
    db.commit()
    db.refresh(claim)
    return claim_out(claim)


@router.get("/claims/mine", response_model=ClaimPage)
def my_claims(
    user: CurrentUser,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """FR-35: status and submission date of the claims I made."""
    stmt = (select(Claim).where(Claim.claimant_id == user.id)
            .options(joinedload(Claim.report), joinedload(Claim.claimant))
            .order_by(Claim.created_at.desc(), Claim.id.desc()))
    rows, total, pages = paginate(db, stmt, page, page_size)
    return ClaimPage(items=[claim_out(c) for c in rows], total=total, page=page, page_size=page_size, pages=pages)


@router.get("/claims/{claim_id}", response_model=ClaimOut)
def get_claim(claim_id: int, user: CurrentUser, db: DbSession):
    claim = db.get(Claim, claim_id)
    # 404 for everybody except the claimant and admins, even the report's owner (FR-36, FR-42).
    if claim is None or (claim.claimant_id != user.id and user.role != Role.admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Claim not found")
    return claim_out(claim)


# ------------------------------------------------------------------ administrator endpoints
@router.get("/admin/claims", response_model=AdminClaimPage)
def admin_list_claims(
    admin: AdminUser,
    db: DbSession,
    status_: Annotated[ClaimStatus | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """FR-49: the review queue. Shows pending claims unless another status is asked for."""
    wanted = status_ or ClaimStatus.pending
    stmt = (select(Claim).where(Claim.status == wanted)
            .options(joinedload(Claim.report), joinedload(Claim.claimant))
            .order_by(Claim.created_at.asc(), Claim.id.asc()))  # oldest first
    rows, total, pages = paginate(db, stmt, page, page_size)
    return AdminClaimPage(items=[claim_out(c, admin=True) for c in rows],
                          total=total, page=page, page_size=page_size, pages=pages)


@router.get("/admin/claims/{claim_id}", response_model=AdminClaimOut)
def admin_get_claim(claim_id: int, admin: AdminUser, db: DbSession):
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Claim not found")
    return claim_out(claim, admin=True)  # FR-37: report details plus the claimant's evidence


@router.patch("/admin/claims/{claim_id}/decision", response_model=AdminClaimOut)
def decide_claim(claim_id: int, data: ClaimDecision, admin: AdminUser, db: DbSession):
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Claim not found")
    if claim.status != ClaimStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "This claim has already been decided")

    report = claim.report
    note = data.note.strip()
    approving = data.decision == "approved"
    if not approving and not note:  # FR-38
        raise HTTPException(422, "A decision note is required when rejecting a claim")
    if approving and report.status != ReportStatus.open:
        raise HTTPException(status.HTTP_409_CONFLICT, "The report is no longer open, so this claim cannot be approved")

    if approving:
        stamp_decision(claim, ClaimStatus.approved, admin, note)
        change_status(db, report, ReportStatus.claimed, admin, f"Claim {claim.id} approved")  # FR-41
        # FR-41: no further claims. Other waiting claims on this item can no longer succeed.
        others = db.scalars(select(Claim).where(
            Claim.report_id == report.id, Claim.id != claim.id, Claim.status == ClaimStatus.pending)).all()
        for other in others:
            stamp_decision(other, ClaimStatus.rejected, admin, "Another claim for this item was approved.")
            notify(db, other.claimant_id,
                   f'Your claim for "{report.title}" was closed because another claim was approved.', report.id)
        notify(db, claim.claimant_id,
               f'Your claim for "{report.title}" was approved. This does not complete the handover; '
               "follow the university procedure.", report.id)
    else:
        stamp_decision(claim, ClaimStatus.rejected, admin, note)
        notify(db, claim.claimant_id, f'Your claim for "{report.title}" was rejected: {note}', report.id)

    db.add(AuditLog(actor_id=admin.id, action=f"claim_{data.decision}",
                    detail=f"claim {claim.id} on report {report.id}. {note}".strip()))  # NFR-SEC08
    db.commit()  # one commit: everything above is saved together
    db.refresh(claim)
    return claim_out(claim, admin=True)
