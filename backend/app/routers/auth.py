"""Register, login and "who am I" endpoints (SRS FR-01 to FR-10).

LESSON 5 - A router groups related endpoints. The decorator says the HTTP method + URL:
    @router.post("/register")  ->  POST /auth/register
The function parameters tell FastAPI where each value comes from:
    data: UserCreate   -> JSON body
    form: ...Depends() -> form fields
    db: DbSession      -> injected dependency
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from ..deps import CurrentUser, DbSession
from ..models import AuditLog, Role, User
from ..schemas import Token, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    # The role is always "student" here. Never let a client choose its own role.
    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=Role.student,
    )
    db.add(user)
    db.flush()  # sends the INSERT so user.id exists, but is not committed yet
    db.add(AuditLog(actor_id=user.id, action="register", detail=email))
    db.commit()
    db.refresh(user)
    return user  # response_model=UserOut strips everything except the safe fields


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    # OAuth2 forms always call the login field "username"; we use it for the email.
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    # Same error for "no such user" and "wrong password" so attackers learn nothing.
    if user is None or not user.is_active or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    db.add(AuditLog(actor_id=user.id, action="login", detail=user.email))
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    """Needs a valid token. Returns the logged-in user."""
    return user
