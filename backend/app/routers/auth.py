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
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from ..deps import CurrentUser, DbSession
from ..models import AuditLog, Role, User
from ..schemas import Token, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession):
    email = data.email.lower()
    reg = data.registration_number
    exists = db.scalar(select(User).where(or_(User.email == email, User.registration_number == reg)))
    if exists:  # FR-02: reject a duplicate email or registration number
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "An account with this email or registration number already exists")

    # The role is always "student" here. Never let a client choose its own role.
    user = User(
        full_name=data.full_name.strip(),
        email=email,
        registration_number=reg,
        password_hash=hash_password(data.password),
        role=Role.student,
    )
    db.add(user)
    db.flush()  # sends the INSERT so user.id exists, but is not committed yet
    db.add(AuditLog(actor_id=user.id, action="register", detail=email))
    try:
        db.commit()
    except IntegrityError:  # two people registering the same value at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "An account with this email or registration number already exists")
    db.refresh(user)
    return user  # response_model=UserOut strips everything except the safe fields


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    # OAuth2 forms always call the login field "username". Accept the email OR the registration number.
    ident = form.username.strip()
    column, value = (User.email, ident.lower()) if "@" in ident else (User.registration_number, ident.upper())
    user = db.scalar(select(User).where(column == value))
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
