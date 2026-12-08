from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./lostfound.db"
    secret_key: str = "dev-only-secret-change-me-in-env-file-0123456789"
    access_token_expire_minutes: int = 60

    # Image policy (SRS TBD-04 is still open, so these are configurable defaults)
    upload_dir: str = "uploads"
    max_image_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_images_per_report: int = 5

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
