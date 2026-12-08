"""Admin-only endpoints (SRS 4.5). Shows how a role check protects a route.

LESSON 6 - `admin: AdminUser` means "run require_admin first". A student gets 403 and the
function body never runs. Add it to any endpoint that must be admin-only.
"""
from fastapi import APIRouter
from sqlalchemy import select

from ..deps import AdminUser, DbSession
from ..models import User
from ..schemas import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(admin: AdminUser, db: DbSession):
    return db.scalars(select(User).order_by(User.id)).all()
