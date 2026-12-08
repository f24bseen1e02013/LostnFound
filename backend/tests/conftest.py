"""LESSON 8 - Tests. We swap the real database for a throw-away in-memory one,
so tests never touch your real data."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Role, User
from app.security import hash_password


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False)


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def make_admin(session_factory):
    def _make(email="admin@example.com", password="adminpass1"):
        with session_factory() as db:
            db.add(User(full_name="Admin", email=email, password_hash=hash_password(password), role=Role.admin))
            db.commit()
        return email, password
    return _make


@pytest.fixture(autouse=True)
def isolated_uploads(tmp_path, monkeypatch):
    """Every test saves photos into its own temporary folder, never into ./uploads."""
    from app.config import settings
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    return tmp_path / "uploads"
