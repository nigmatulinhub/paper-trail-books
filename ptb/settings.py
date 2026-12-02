"""Django settings for the Paper Trail Books online shop.

All settings that differ between a laptop and AWS come from environment
variables, so the same code runs in both places:

- On a laptop: SQLite database, cover images saved in ./media, DEBUG on.
- On AWS Elastic Beanstalk: RDS PostgreSQL (DB_* variables), cover images in
  S3 (AWS_STORAGE_BUCKET_NAME), DEBUG off. .ebextensions/01_django.config sets
  the non-secret values; secrets are set as environment properties in the
  Elastic Beanstalk console, never in the code.
"""
import os
import urllib.request
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


# True only on the Elastic Beanstalk servers (set in .ebextensions/01_django.config).
ON_AWS = env_bool("PTB_ON_AWS")

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
DEBUG = env_bool("DJANGO_DEBUG", default=not ON_AWS)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if ON_AWS:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY as an Elastic Beanstalk environment property.")
    SECRET_KEY = "dev-only-insecure-key-do-not-use-on-aws"

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")


def ec2_private_ip():
    """Return this server's private IP address from the EC2 metadata service.

    The load balancer's health checks use the server's private IP as the Host
    header, so Django has to allow it or the checks fail with "Bad Request".
    """
    try:
        token_request = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        token = urllib.request.urlopen(token_request, timeout=1).read().decode()
        ip_request = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/local-ipv4",
            headers={"X-aws-ec2-metadata-token": token},
        )
        return urllib.request.urlopen(ip_request, timeout=1).read().decode()
    except OSError:
        return None


if ON_AWS:
    private_ip = ec2_private_ip()
    if private_ip:
        ALLOWED_HOSTS.append(private_ip)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "storages",
    "catalog",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves CSS/JS from the app server
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "ptb.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "ptb.wsgi.application"

# ---------------------------------------------------------------------------
# Database: RDS PostgreSQL on AWS, SQLite on a laptop
# ---------------------------------------------------------------------------
if os.environ.get("DB_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": os.environ["DB_HOST"],
            "PORT": os.environ.get("DB_PORT", "5432"),
            "NAME": os.environ.get("DB_NAME", "paper_trail_books"),
            "USER": os.environ.get("DB_USER", "ptb_admin"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "CONN_MAX_AGE": 60,
            # Encrypt the connection between the app server and the database (R8).
            "OPTIONS": {"sslmode": "require"},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Language and time: the shop and its customers are in Australia
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-au"
TIME_ZONE = "Australia/Sydney"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files (CSS, JS) and uploaded files (book covers)
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME")

# On AWS, CSS/JS file names get a content hash (cache-busting) and are
# pre-compressed. build_bundle.py runs collectstatic on the laptop and ships
# staticfiles/ inside the zip, because Elastic Beanstalk configuration
# deployments re-extract the zip without re-running container_commands.
USE_MANIFEST_STATIC = ON_AWS or env_bool("PTB_COLLECTING_STATIC")

STORAGES = {
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if USE_MANIFEST_STATIC
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}

if AWS_STORAGE_BUCKET_NAME:
    # Covers go to the private S3 bucket. The bucket is never public: each page
    # gets a presigned URL that works for one hour (A2 section 9.4).
    # The servers get S3 permission from their IAM instance role, so no keys
    # are stored anywhere.
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": AWS_STORAGE_BUCKET_NAME,
            "region_name": os.environ.get("AWS_S3_REGION_NAME", "ap-southeast-2"),
            "signature_version": "s3v4",
            "querystring_auth": True,
            "querystring_expire": 3600,
            "file_overwrite": False,
            "default_acl": None,
            "location": "media",
        },
    }
else:
    STORAGES["default"] = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
    MEDIA_URL = "media/"
    MEDIA_ROOT = BASE_DIR / "media"

# ---------------------------------------------------------------------------
# Security once the site is live
# ---------------------------------------------------------------------------
if ON_AWS:
    # The load balancer tells Django whether the visitor used HTTPS.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

if env_bool("PTB_HTTPS"):
    # Switch on once the site has an HTTPS certificate.
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600

# ---------------------------------------------------------------------------
# Logging: everything goes to the console, which Elastic Beanstalk sends to
# its logs (and to CloudWatch once log streaming is on).
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

# Customer login pages (Django's built-in views, templates/registration/login.html)
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "catalog:home"
LOGOUT_REDIRECT_URL = "catalog:home"
