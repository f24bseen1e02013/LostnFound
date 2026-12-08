"""Pydantic schemas = the shape of data going IN and OUT of the API.

LESSON 3 - FastAPI reads these classes and automatically:
  * validates incoming JSON (wrong email or short password -> HTTP 422, no code from you)
  * filters outgoing data (UserOut has no password_hash, so it can never leak)
  * writes the /docs page
"""
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Role


class UserCreate(BaseModel):  # what the client sends to register
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):  # what we send back
    id: int
    full_name: str
    email: EmailStr
    role: Role
    is_active: bool

    model_config = ConfigDict(from_attributes=True)  # lets Pydantic read a database User object


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
