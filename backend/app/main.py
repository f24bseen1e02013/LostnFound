from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (importing registers the tables)
from .database import Base, engine
from .routers import admin, auth, claims, dashboard, feedback, images, notifications, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup. Creates missing tables (skip this if you used database/schema.sql).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="University Lost & Found Portal", lifespan=lifespan)

# LESSON 7 - CORS: browsers block a React page on :3000 from calling an API on :8000
# unless the API says it is allowed. This is the usual fix.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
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
