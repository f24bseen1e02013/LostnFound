from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./lostfound.db"
    secret_key: str = "dev-only-secret-change-me-in-env-file-0123456789"
    access_token_expire_minutes: int = 60

    # Image policy (SRS TBD-04 is still open, so these are configurable defaults)
    upload_dir: str = "uploads"
    max_image_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_images_per_report: int = 5

    # Feedback policy (SRS TBD-09 is open): rating scale 1..N and comment length
    feedback_max_rating: int = 5
    feedback_max_comment: int = 500

    # Websites allowed to call this API (comma separated). Add your GitHub Pages address here.
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    # Optional: create this admin automatically at startup if it does not exist yet
    # (hosting free tiers give no shell to run create_admin.py).
    admin_email: str = ""
    admin_password: str = ""
    admin_name: str = "Administrator"

    @field_validator("database_url")
    @classmethod
    def fix_postgres_scheme(cls, v: str) -> str:
        # Render/Heroku give "postgres://..."; SQLAlchemy 2 wants "postgresql://...".
        return "postgresql://" + v[len("postgres://"):] if v.startswith("postgres://") else v

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
