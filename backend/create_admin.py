"""Create an admin account (admins cannot register through the public API).
Run from the backend folder:  python create_admin.py
"""
from getpass import getpass

from app import models
from app.database import Base, SessionLocal, engine
from app.models import Role, User
from app.security import hash_password

Base.metadata.create_all(bind=engine)
name = input("Full name: ").strip()
email = input("Email: ").strip().lower()
password = getpass("Password (8+ characters): ")
if len(password) < 8:
    raise SystemExit("Password too short")

with SessionLocal() as db:
    db.add(User(full_name=name, email=email, password_hash=hash_password(password), role=Role.admin))
    db.commit()
print("Admin created.")
