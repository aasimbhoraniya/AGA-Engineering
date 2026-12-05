"""Application configuration loader with safe defaults and env parsing."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


_load_env_file(BASE_DIR / ".env.local")
_load_env_file(BASE_DIR / ".env")

IS_VERCEL = os.getenv("VERCEL", "").lower() in {"1", "true"}
APP_ENV = os.getenv("APP_ENV", "production" if IS_VERCEL else "development")


def _secret_from_env(name: str) -> str:
    value = os.getenv(name, "")
    if value:
        return value
    if APP_ENV.lower() == "production":
        return ""
    return os.urandom(32).hex()


class Settings:
    APP_ENV: str = APP_ENV
    IS_VERCEL: bool = IS_VERCEL
    APP_HOST: str = os.getenv("APP_HOST", "127.0.0.1")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    PUBLIC_SITE_URL: str = os.getenv("PUBLIC_SITE_URL", "http://127.0.0.1:8000").rstrip("/")

    DATABASE_URL: str = os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL", "")
    BLOB_STORE_ID: str = os.getenv("BLOB_STORE_ID", "")
    DATABASE_PATH: Path = (BASE_DIR / os.getenv("DATABASE_PATH", "./data/aga_engineering.db")).resolve()
    STATIC_DIR: Path = (BASE_DIR / "static").resolve()
    PRIVATE_UPLOAD_DIR: Path = (BASE_DIR / os.getenv("PRIVATE_UPLOAD_DIR", "./storage/private")).resolve()
    PUBLIC_UPLOAD_DIR: Path = (BASE_DIR / os.getenv("PUBLIC_UPLOAD_DIR", "./static/uploads")).resolve()

    AUTH_SECRET: str = _secret_from_env("AUTH_SECRET")
    IP_HASH_SALT: str = _secret_from_env("IP_HASH_SALT")
    SESSION_IDLE_MINUTES: int = int(os.getenv("SESSION_IDLE_MINUTES", "30"))
    SESSION_ABSOLUTE_HOURS: int = int(os.getenv("SESSION_ABSOLUTE_HOURS", "12"))

    SEED_ADMIN_EMAIL: str = os.getenv("SEED_ADMIN_EMAIL", "admin@agaengg.com")
    SEED_ADMIN_PASSWORD: str = os.getenv("SEED_ADMIN_PASSWORD", "")

    MAX_IMAGE_BYTES: int = int(os.getenv("MAX_IMAGE_MB", "10")) * 1024 * 1024
    MAX_GLB_BYTES: int = int(os.getenv("MAX_GLB_MB", "10")) * 1024 * 1024
    MAX_DOC_BYTES: int = int(os.getenv("MAX_DOC_MB", "25")) * 1024 * 1024
    MAX_ATTACHMENT_BYTES: int = int(os.getenv("MAX_ATTACHMENT_MB", "10")) * 1024 * 1024

    ENQUIRY_NOTIFY_TO: str = os.getenv("ENQUIRY_NOTIFY_TO", "sales@agaengg.com")

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


settings = Settings()
if settings.is_production and (
    len(settings.AUTH_SECRET) < 32 or len(settings.IP_HASH_SALT) < 32
):
    raise RuntimeError("Production requires AUTH_SECRET and IP_HASH_SALT of at least 32 characters.")
if settings.IS_VERCEL and not settings.DATABASE_URL:
    raise RuntimeError("Connect a PostgreSQL database to Vercel and provide POSTGRES_URL or DATABASE_URL.")
if settings.IS_VERCEL and not settings.BLOB_STORE_ID:
    raise RuntimeError("Connect a Vercel Blob store to this project.")
if not settings.IS_VERCEL:
    settings.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    settings.PRIVATE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.PUBLIC_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
