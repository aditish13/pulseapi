import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-pulseapi-dev-key-change-in-production-xyz123'
)

DEBUG = os.environ.get('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'analytics',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'analytics.middleware.RequestLoggingMiddleware',
]

ROOT_URLCONF = 'pulseapi.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
            ],
        },
    },
]

WSGI_APPLICATION = 'pulseapi.wsgi.application'

# No SQL DB needed — using MongoDB via PyMongo directly
DATABASES = {}

# ── MongoDB connection settings ──────────────────────────────────────────
# Reads from environment first (set by docker-compose.yml), falls back to
# localhost for running outside Docker.
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
MONGO_DB_NAME = os.environ.get('MONGO_DB_NAME', 'pulseapi_db')

# ── Redis cache settings ─────────────────────────────────────────────────
# If REDIS_URL is set (e.g. inside Docker Compose), use django-redis.
# Otherwise fall back to Django's in-memory cache so the app still runs
# with zero extra setup on a laptop with no Redis installed.
REDIS_URL = os.environ.get('REDIS_URL')

if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': REDIS_URL,
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            },
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'pulseapi-locmem',
        }
    }

# How long aggregation results are cached, in seconds.
CACHE_TTL_SECONDS = int(os.environ.get('CACHE_TTL_SECONDS', '30'))

CORS_ALLOW_ALL_ORIGINS = True

# API key required in the X-API-Key header for POST /api/ingest/.
# Override via environment variable in any real deployment.
INGEST_API_KEY = os.environ.get('INGEST_API_KEY', 'dev-ingest-key-change-me')

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
