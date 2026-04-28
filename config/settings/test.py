"""
Test settings — uses plain PostgreSQL (no PostGIS/GDAL required).
GeoDjango PointField is stubbed out to JSONField via conftest.py.
"""
from .base import *  # noqa: F401,F403
import os

SECRET_KEY = 'test-secret-key-not-for-production'
DEBUG = True

# ─── Database: plain postgres container on host port 5435 ────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('TEST_DB_NAME', 'partage_repas_test'),
        'USER': os.environ.get('TEST_DB_USER', 'partage_user'),
        'PASSWORD': os.environ.get('TEST_DB_PASSWORD', 'partage_password'),
        'HOST': os.environ.get('TEST_DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('TEST_DB_PORT', '5435'),
        'TEST': {
            'NAME': 'partage_repas_test',
        },
    }
}

# ─── Remove geo app — will be stubbed in conftest.py instead ─────────────────
INSTALLED_APPS = [
    app for app in INSTALLED_APPS  # noqa: F405
    if app not in {
        'django.contrib.gis',
        'storages',          # django-storages not installed in test env
        'social_django',     # needs tables we don't care about in unit tests
    }
]

# ─── Channels: in-memory (no Redis needed) ────────────────────────────────────
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    }
}

# ─── Cache: local memory ──────────────────────────────────────────────────────
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# ─── Celery: run tasks synchronously in tests ────────────────────────────────
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# ─── Email: suppress in tests ────────────────────────────────────────────────
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# ─── Media: temp dir ─────────────────────────────────────────────────────────
MEDIA_ROOT = '/tmp/partage_repas_test_media/'

# ─── Disable migrations (tables created directly from models) ────────────────
class DisableMigrations:
    def __contains__(self, item):
        return True

    def __getitem__(self, item):
        return None

MIGRATION_MODULES = DisableMigrations()

# ─── Password hashing: fast for tests ────────────────────────────────────────
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# ─── Disable throttling ──────────────────────────────────────────────────────
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_CLASSES': [],
    'DEFAULT_THROTTLE_RATES': {},
}

# ─── Use a dummy SMS / Firebase (will be mocked) ─────────────────────────────
FIREBASE_CREDENTIALS_PATH = ''

# ─── Static files ────────────────────────────────────────────────────────────
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# ─── Disable file-based logging (no logs/ directory needed) ──────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {'class': 'logging.StreamHandler'},
    },
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}
