"""A user's own in-portal notifications (SRS FR-65 to FR-67)."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select, update

from ..deps import CurrentUser, DbSession
from ..models import Notification
from ..pagination import paginate
from ..schemas import NotificationOut, NotificationPage

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPage)
def list_notifications(
    user: CurrentUser,
    db: DbSession,
    unread_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
):
    # Every query filters on user.id, so nobody can read another user's notifications (FR-67).
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    rows, total, pages = paginate(db, stmt.order_by(Notification.created_at.desc(), Notification.id.desc()),
                                  page, page_size)
    unread = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.is_read.is_(False))) or 0
    return NotificationPage(items=[NotificationOut.model_validate(n) for n in rows],
                            total=total, unread=unread, page=page, page_size=page_size, pages=pages)


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, user: CurrentUser, db: DbSession):
    note = db.get(Notification, notification_id)
    if note is None or note.user_id != user.id:  # 404, not 403: do not reveal other users' ids
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    note.is_read = True  # FR-66
    db.commit()
    db.refresh(note)
    return note


@router.post("/read-all")
def mark_all_read(user: CurrentUser, db: DbSession):
    result = db.execute(update(Notification)
                        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
                        .values(is_read=True))
    db.commit()
    return {"marked": result.rowcount}
