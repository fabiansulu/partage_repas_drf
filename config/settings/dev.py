"""
Django Settings - DEVELOPMENT
"""
from .base import *  # noqa

DEBUG = True

# Disable throttling in dev
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []  # noqa

# Allow all origins in dev
CORS_ALLOW_ALL_ORIGINS = True

# Use local file storage in dev
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# Email backend prints to console
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# django-debug-toolbar
INSTALLED_APPS += ['debug_toolbar']  # noqa
MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']  # noqa
INTERNAL_IPS = ['127.0.0.1', '::1']

# Celery runs tasks synchronously in dev (optional, comment to use Redis)
# CELERY_TASK_ALWAYS_EAGER = True

# Logging - more verbose
LOGGING['root']['level'] = 'DEBUG'  # noqa
LOGGING['loggers']['apps']['level'] = 'DEBUG'  # noqa

# Simpler password hashing for faster tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]
