"""
Django settings for the Public Service Request and Complaint Management System.

Configuration is read from environment variables where it matters for security
(secret key, debug flag, allowed hosts). The fallback values are for local
development and academic demonstration only.
"""

import os
from pathlib import Path

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path: Path) -> None:
    """Read KEY=VALUE lines from a local .env file. Real environment variables win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file(BASE_DIR / ".env")


def env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


# --- Core security -----------------------------------------------------------
# A development-only key is used when PSR_SECRET_KEY is not set. Never deploy
# with this fallback: set PSR_SECRET_KEY in the environment for production.
SECRET_KEY = os.environ.get(
    "PSR_SECRET_KEY",
    "dev-only-insecure-key-change-me-7f3c9a1e5b2d4f6a8c0e1b3d5f7a9c2e",
)
DEBUG = env_bool("PSR_DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("PSR_ALLOWED_HOSTS", "127.0.0.1,localhost,testserver").split(",") if h.strip()]

# --- Applications --------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Project applications
    "core",
    "accounts",
    "departments",
    "complaints",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Database ------------------------------------------------------------------
# SQLite file on disk: records persist across application restarts.
# PSR_DB_ENGINE=sqlite (default) or mysql (XAMPP MariaDB / MySQL).
PSR_DB_ENGINE = os.environ.get("PSR_DB_ENGINE", "sqlite").strip().lower()
if PSR_DB_ENGINE in {"mysql", "mariadb"}:
    DATABASES = {
        "default": {
            "ENGINE": "config.mariadb",
            "NAME": os.environ.get("PSR_DB_NAME", "public_service_db"),
            "USER": os.environ.get("PSR_DB_USER", "root"),
            "PASSWORD": os.environ.get("PSR_DB_PASSWORD", ""),
            "HOST": os.environ.get("PSR_DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("PSR_DB_PORT", "3306"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
            "TEST": {"CHARSET": "utf8mb4", "COLLATION": "utf8mb4_general_ci"},
        }
    }
    # MariaDB cannot index Lower(name). Its case-insensitive utf8mb4_general_ci
    # collation plus unique=True on the same column gives the same guarantee.
    SILENCED_SYSTEM_CHECKS = ["models.W044"]
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get("PSR_DB_PATH", str(BASE_DIR / "db.sqlite3")),
        }
    }

# --- Authentication --------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:dashboard"
LOGOUT_REDIRECT_URL = "core:home"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# PBKDF2-SHA256 (Django default) is used for password hashing.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

# --- Sessions and cookies -------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 8  # 8 hours
SESSION_COOKIE_SECURE = env_bool("PSR_SECURE_COOKIES", False)
CSRF_COOKIE_SECURE = env_bool("PSR_SECURE_COOKIES", False)
CSRF_COOKIE_SAMESITE = "Lax"
# Extra https origins allowed to submit forms, e.g. a public tunnel:
# PSR_CSRF_TRUSTED_ORIGINS=https://*.trycloudflare.com
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("PSR_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

# --- Internationalisation ----------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("PSR_TIME_ZONE", "Africa/Nairobi")
USE_I18N = True
USE_TZ = True

# --- Static and media files ----------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Map Django message levels to Bootstrap alert classes.
MESSAGE_TAGS = {
    message_constants.DEBUG: "secondary",
    message_constants.INFO: "info",
    message_constants.SUCCESS: "success",
    message_constants.WARNING: "warning",
    message_constants.ERROR: "danger",
}

# Email is written to the console: no external mail service is required.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "no-reply@psr.local"

# --- Application settings ------------------------------------------------------------
PSR_SITE_NAME = "CitizenConnect"
PSR_SITE_TAGLINE = "Public Service Request & Complaint Management"
PSR_REFERENCE_PREFIX = "PSR"
PSR_PAGE_SIZE = 10

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "psr": {"handlers": ["console"], "level": os.environ.get("PSR_LOG_LEVEL", "INFO")},
    },
}
