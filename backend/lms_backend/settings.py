import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

_raw_secret = os.getenv("DJANGO_SECRET_KEY", "").strip()
_placeholder_prefixes = ("change_this", "replace_with", "lms-dev-secret")
if not _raw_secret or _raw_secret.startswith(_placeholder_prefixes) or len(_raw_secret) < 32:
    if not DEBUG:
        raise RuntimeError("DJANGO_SECRET_KEY must be set to a strong >=32 char secret when DEBUG=False.")
    _raw_secret = secrets.token_hex(48)
SECRET_KEY = _raw_secret

ALLOWED_HOSTS = [
    h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()
]

INSTALLED_APPS = [
    "daphne",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "channels",
    "lms_api",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "lms_api.security_utils.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "lms_backend.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "lms_backend.wsgi.application"
ASGI_APPLICATION = "lms_backend.asgi.application"

# Redis + Django Channels + Celery (gracefully falls back locally if Redis is not running)
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")


def _redis_available(url: str) -> bool:
    if os.getenv("DISABLE_REDIS", "").lower() == "true":
        return False
    try:
        import redis as _redis_lib

        client = _redis_lib.from_url(url, socket_connect_timeout=0.35)
        return bool(client.ping())
    except Exception:
        return False


USE_REDIS = _redis_available(REDIS_URL)

if USE_REDIS:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [REDIS_URL]},
        }
    }
else:
    CHANNEL_LAYERS = {
        "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
    }

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TASK_ALWAYS_EAGER = not USE_REDIS
CELERY_TASK_EAGER_PROPAGATES = True

# Oracle Database ONLY (no SQLite, MySQL, PostgreSQL, or MongoDB)
ORACLE_HOST = os.getenv("ORACLE_HOST", "localhost")
ORACLE_PORT = os.getenv("ORACLE_PORT", "1521")
ORACLE_SERVICE = os.getenv("ORACLE_SERVICE", "dee")
ORACLE_USER = os.getenv("ORACLE_USER", "lms_admin")
ORACLE_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
ORACLE_CONNECT_STRING = os.getenv(
    "ORACLE_CONNECT_STRING", f"{ORACLE_HOST}:{ORACLE_PORT}/{ORACLE_SERVICE}"
)
ORACLE_CLIENT_LIB_DIR = os.getenv("ORACLE_CLIENT_LIB_DIR", "")

DATABASES = {
    "default": {
        "ENGINE": "lms_api.oracle_backend",
        "NAME": ORACLE_CONNECT_STRING,
        "USER": ORACLE_USER,
        "PASSWORD": ORACLE_PASSWORD,
    }
}

CORS_ALLOWED_ORIGINS = list(
    {
        origin.strip().rstrip("/")
        for origin in [
            os.getenv("FRONTEND_URL", "http://localhost:5173"),
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
        if origin.strip()
    }
)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "origin",
    "x-csrftoken",
    "x-requested-with",
]

# Security Hardening & Payload Limits
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

ENABLE_HTTPS = os.getenv("ENABLE_HTTPS", "False").lower() == "true"
if ENABLE_HTTPS:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "lms_api.auth_utils.LMSJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "lms_api.auth_utils.IsAuthenticatedLMS",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/minute",
        "user": "300/minute",
        "auth_login": "20/hour",
        "auth_register": "15/hour",
        "otp": "10/hour",
        "otp_verify": "15/hour",
        "contact": "10/hour",
        "sandbox": "60/hour",
    },
}

_raw_jwt = os.getenv("JWT_SECRET", "").strip()
if not _raw_jwt or _raw_jwt.startswith(_placeholder_prefixes) or len(_raw_jwt) < 32:
    if not DEBUG:
        raise RuntimeError("JWT_SECRET must be set to a strong >=32 char secret when DEBUG=False.")
    _raw_jwt = SECRET_KEY
JWT_SECRET = _raw_jwt
JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "168"))
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
CODE_SANDBOX_URL = os.getenv("CODE_SANDBOX_URL", "")
CODE_SANDBOX_API_KEY = os.getenv("CODE_SANDBOX_API_KEY", "")

# Email OTP Configuration (uses console/dev preview if SMTP_HOST is not set)
EMAIL_HOST = os.getenv("SMTP_HOST", "")
EMAIL_PORT = int(os.getenv("SMTP_PORT", "587"))
EMAIL_HOST_USER = os.getenv("SMTP_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("SMTP_PASS", "")
EMAIL_USE_TLS = os.getenv("SMTP_TLS", "True").lower() == "true"
DEFAULT_FROM_EMAIL = os.getenv("SMTP_FROM", EMAIL_HOST_USER or "noreply@lms.edu")
EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
