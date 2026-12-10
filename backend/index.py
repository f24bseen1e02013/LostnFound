"""Entry point for Vercel. The real app lives in app/main.py, which uses package-relative
imports, so it must be loaded as app.main (not run directly as a script)."""
from app.main import app  # noqa: F401
