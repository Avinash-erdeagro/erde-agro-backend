from pathlib import Path
from decouple import config
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config(
    "SECRET_KEY",
    default="django-insecure-lsif3i%f_y9b7sm^((35!u4v1tld6nq$b^ohd$ua-xjd0ka&3b",
)

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="127.0.0.1,localhost",
    cast=lambda value: [item.strip() for item in value.split(",") if item.strip()],
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "rest_framework_simplejwt.token_blacklist",
    # Third-party
    "rest_framework",
    "corsheaders",
    "storages",
    # Local
    "authapp",
    "adminapp",
    "contentapp",
    "farmerapp",
    "billingapp",
    "paymentsapp",
    "fpoapp",
    "satelliteapp",
    "notificationapp",
    "clientapp",
    "orgapp",
    "integrationapp",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "authapp.middleware.PreferredLanguageMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST"),
        "PORT": config("DB_PORT"),
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.AllowAny",
    ),
    "EXCEPTION_HANDLER": "authapp.api.exceptions.custom_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}


# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


AWS_LOCATION = ""
AWS_QUERYSTRING_EXPIRE = 60 * 60 * 24 * 7
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_REGION_NAME = config("AWS_REGION_NAME", default="ap-south-1")
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None

AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME")

# IrriWatch (Hydrosat) satellite data integration
IRRIWATCH_BASE_URL = config("IRRIWATCH_BASE_URL")
IRRIWATCH_TOKEN_URL = config("IRRIWATCH_TOKEN_URL")
IRRIWATCH_BASIC_AUTH = config("IRRIWATCH_BASIC_AUTH")
IRRIWATCH_HTTP_TIMEOUT = config("IRRIWATCH_HTTP_TIMEOUT", cast=int)
IRRIWATCH_DOWNLOAD_TIMEOUT = config("IRRIWATCH_DOWNLOAD_TIMEOUT", cast=int)
IRRIWATCH_ORDER_COMPANY_UUID = config(
    "IRRIWATCH_ORDER_COMPANY_UUID",
    default="ee96b1c7-43c6-4829-b934-d69f74e397bb",
)

# Email (SMTP). All optional: with EMAIL_HOST empty, emails are skipped and
# the reason is stored on the record that wanted to send them.
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
# Port 587 -> EMAIL_USE_TLS=True; port 465 -> EMAIL_USE_SSL=True, EMAIL_USE_TLS=False.
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
EMAIL_USE_SSL = config("EMAIL_USE_SSL", default=False, cast=bool)
EMAIL_TIMEOUT = config("EMAIL_TIMEOUT", default=20, cast=int)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="")

_csv = lambda value: [item.strip() for item in value.split(",") if item.strip()]  # noqa: E731

# Who gets told that farms were ordered via the API and data should be started.
IRRIWATCH_ACTIVATION_EMAIL_TO = config("IRRIWATCH_ACTIVATION_EMAIL_TO", default="", cast=_csv)
IRRIWATCH_ACTIVATION_EMAIL_CC = config("IRRIWATCH_ACTIVATION_EMAIL_CC", default="", cast=_csv)

# S3 bucket for satellite GeoTIFF uploads (dedicated bucket; required)
SATELLITE_DATA_S3_BUCKET = config("SATELLITE_DATA_S3_BUCKET")

# When True, seed/ingest only handle IrriWatch fields that match a local
# FarmSatelliteSubscription. Off in prod (full sync), on in dev.
SATELLITE_SYNC_LOCAL_FARMS_ONLY = False

# Celery
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SOFT_TIME_LIMIT = 300
CELERY_TASK_TIME_LIMIT = 360
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_TASK_DEFAULT_QUEUE = "default"

# HADCL Rubber Yard (server-to-server): the key it sends in X-Api-Key, and the
# HADCL organization whose org units it may place farmers under. Empty = disabled.
RUBBER_YARD_API_KEY = config("RUBBER_YARD_API_KEY", default="")
RUBBER_YARD_ORGANIZATION_ID = config("RUBBER_YARD_ORGANIZATION_ID", default=None, cast=lambda v: int(v) if v else None)
