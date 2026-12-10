from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (importing registers the tables)
from .config import settings
from .database import Base, SessionLocal, engine
from .models import Role, User
from .security import hash_password
from .routers import admin, auth, claims, dashboard, feedback, images, notifications, reports


def ensure_admin() -> None:
    """Create the admin from ADMIN_EMAIL / ADMIN_PASSWORD when set and not present yet."""
    email = settings.admin_email.strip().lower()
    if not email or len(settings.admin_password) < 8:
        return
    with SessionLocal() as db:
        if db.query(User).filter(User.email == email).first() is None:
            db.add(User(full_name=settings.admin_name, email=email, password_hash=hash_password(settings.admin_password), role=Role.admin))
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup. Creates missing tables (skip this if you used database/schema.sql).
    Base.metadata.create_all(bind=engine)
    ensure_admin()
    yield


app = FastAPI(title="University Lost & Found Portal", lifespan=lifespan)

# LESSON 7 - CORS: browsers block a React page on :3000 from calling an API on :8000
# unless the API says it is allowed. This is the usual fix.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(reports.router)
app.include_router(images.router)
app.include_router(claims.router)
app.include_router(notifications.router)
app.include_router(feedback.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    return {"status": "ok"}
