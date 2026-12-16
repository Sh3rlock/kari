"""Production settings for Railway. Activated via DJANGO_SETTINGS_MODULE=kari.settings_prod."""

from __future__ import annotations

import os
from pathlib import Path

from .settings import *  # noqa: F403

DEBUG = os.environ.get("DEBUG", "False").lower() in {"1", "true", "yes"}

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is required in production")

raw_hosts = os.environ.get("ALLOWED_HOSTS", ".up.railway.app,localhost,127.0.0.1")
ALLOWED_HOSTS = [h.strip() for h in raw_hosts.split(",") if h.strip()]

railway_domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
if railway_domain and railway_domain not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(railway_domain)

raw_origins = os.environ.get("CSRF_TRUSTED_ORIGINS", "")
CSRF_TRUSTED_ORIGINS = [o.strip() for o in raw_origins.split(",") if o.strip()]
if railway_domain:
    origin = f"https://{railway_domain}"
    if origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)

# WhiteNoise: serve collected static files from the app process
MIDDLEWARE = list(MIDDLEWARE)  # noqa: F405
if "whitenoise.middleware.WhiteNoiseMiddleware" not in MIDDLEWARE:
    try:
        security_idx = MIDDLEWARE.index("django.middleware.security.SecurityMiddleware")
        MIDDLEWARE.insert(security_idx + 1, "whitenoise.middleware.WhiteNoiseMiddleware")
    except ValueError:
        MIDDLEWARE.insert(0, "whitenoise.middleware.WhiteNoiseMiddleware")

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_URL = "/static/"

# Uploaded cover/chapter media. Mount a Railway volume here so files survive redeploys.
# Example: volume mount path /data/media  →  MEDIA_ROOT=/data/media
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", str(BASE_DIR / "media")))


STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# Prefer Railway Postgres when available; keep SQLite only for emergency local tests
if os.environ.get("DATABASE_URL") or os.environ.get("PGHOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("PGDATABASE") or os.environ.get("POSTGRES_DB", "railway"),
            "USER": os.environ.get("PGUSER") or os.environ.get("POSTGRES_USER", "postgres"),
            "PASSWORD": os.environ.get("PGPASSWORD") or os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("PGHOST") or os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("PGPORT") or os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        # Lightweight DATABASE_URL parser (avoids an extra dependency)
        # postgres://user:pass@host:port/db
        try:
            from urllib.parse import urlparse, unquote

            parsed = urlparse(database_url)
            if parsed.scheme.startswith("postgres"):
                DATABASES["default"] = {
                    "ENGINE": "django.db.backends.postgresql",
                    "NAME": (parsed.path or "/railway").lstrip("/") or "railway",
                    "USER": unquote(parsed.username or ""),
                    "PASSWORD": unquote(parsed.password or ""),
                    "HOST": parsed.hostname or "",
                    "PORT": str(parsed.port or 5432),
                }
        except Exception:
            pass

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", "True").lower() in {
    "1",
    "true",
    "yes",
}
