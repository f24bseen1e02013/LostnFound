"""Password hashing and JWT tokens.

LESSON 1 - Never store passwords. Store a *hash*: a one-way scrambled version.
bcrypt is slow on purpose, which makes guessing attacks expensive.

LESSON 2 - A JWT (JSON Web Token) is a signed note: "user 5 is a student, valid until 3pm".
The server signs it with SECRET_KEY, so nobody can forge or edit it.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    # bcrypt only reads the first 72 bytes, so we cut there (the API also limits length to 72).
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode()[:72], password_hash.encode())
    except ValueError:  # e.g. the stored hash is a placeholder, not a real bcrypt hash
        return False


def create_access_token(user_id: int, role: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "role": role, "exp": expires}  # "sub" = subject = who
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    # Raises jwt.PyJWTError if the token is fake, edited or expired.
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
