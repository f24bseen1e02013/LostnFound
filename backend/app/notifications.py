"""In-portal notifications (SRS FR-40, FR-63, FR-64, FR-68: no email or SMS in version 1)."""
from sqlalchemy.orm import Session

from .models import Notification


def notify(db: Session, user_id: int, message: str, report_id: int | None = None) -> None:
    """Queue a notification. The caller commits, so it is saved together with the action itself."""
    db.add(Notification(user_id=user_id, message=message[:255], report_id=report_id))
