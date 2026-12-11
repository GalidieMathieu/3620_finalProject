"""Local development settings; PostgreSQL is required with no SQLite fallback."""
import os
from pathlib import Path
from urllib.parse import urlsplit

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
if not SECRET_KEY:
    raise RuntimeError('DJANGO_SECRET_KEY must be set')
DEBUG = os.environ.get('DJANGO_DEBUG', 'false').lower() == 'true'
ALLOWED_HOSTS = [host.strip() for host in os.environ.get(
    'DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,api'
).split(',') if host.strip()]
# Vite keeps the browser Origin when it proxies to the internal API host.
frontend_port = os.environ.get('FRONTEND_PORT', '5173')
LOCAL_FRONTEND_ORIGINS = (f'http://localhost:{frontend_port}', f'http://127.0.0.1:{frontend_port}')
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get(
    'DJANGO_CSRF_TRUSTED_ORIGINS', ','.join(LOCAL_FRONTEND_ORIGINS) if DEBUG else ''
).split(',') if origin.strip()]
PUBLIC_APP_ORIGIN = os.environ.get('NORTHSTAR_PUBLIC_ORIGIN', f'http://localhost:{frontend_port}').rstrip('/')
HTTPS_ONLY = os.environ.get('DJANGO_HTTPS_ONLY', 'false').lower() == 'true'
public_origin = urlsplit(PUBLIC_APP_ORIGIN)
if (
    public_origin.scheme not in ('https', 'http') or not public_origin.hostname
    or public_origin.username or public_origin.password or public_origin.path
    or public_origin.query or public_origin.fragment
    or (HTTPS_ONLY and public_origin.scheme != 'https')
):
    raise RuntimeError('NORTHSTAR_PUBLIC_ORIGIN must be a bare application origin using the configured scheme')
SESSION_COOKIE_SECURE = HTTPS_ONLY
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 8 * 60 * 60
CSRF_COOKIE_SECURE = HTTPS_ONLY
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_FAILURE_VIEW = 'apps.customer.session.csrf_failure'
SECURE_SSL_REDIRECT = HTTPS_ONLY
SECURE_REFERRER_POLICY = 'no-referrer'
SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_HSTS_SECONDS', '0'))
if os.environ.get('DJANGO_TRUST_PROXY_HTTPS', 'false').lower() == 'true':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
PASSWORD_RESET_TIMEOUT = 60 * 60
EMAIL_BACKEND = os.environ.get('DJANGO_EMAIL_BACKEND', (
    'django.core.mail.backends.filebased.EmailBackend' if DEBUG
    else 'django.core.mail.backends.smtp.EmailBackend'
))
EMAIL_FILE_PATH = os.environ.get('DJANGO_EMAIL_FILE_PATH', '/tmp/northstar-email')
EMAIL_HOST = os.environ.get('DJANGO_EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('DJANGO_EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('DJANGO_EMAIL_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('DJANGO_EMAIL_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('DJANGO_EMAIL_USE_TLS', 'true').lower() == 'true'
EMAIL_TIMEOUT = 5
DEFAULT_FROM_EMAIL = os.environ.get('DJANGO_DEFAULT_FROM_EMAIL', 'Northstar <northstar@localhost>')
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'apps.customer',
    'apps.simulation',
    'apps.market_data',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.debug',
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'
DATABASES = {'default': {
    'ENGINE': 'django.contrib.gis.db.backends.postgis',
    'NAME': os.environ.get('POSTGRES_DB', 'northstar'),
    'USER': os.environ.get('POSTGRES_USER', 'northstar'),
    'PASSWORD': os.environ['POSTGRES_PASSWORD'],
    'HOST': os.environ.get('POSTGRES_HOST', 'db'),
    'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    'OPTIONS': {'connect_timeout': 5},
}}
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
MARKET_ARTIFACT_ROOT = os.environ.get('MARKET_ARTIFACT_ROOT', '/var/lib/northstar/market')
MARKET_IMPORT_ROOT = os.environ.get('MARKET_IMPORT_ROOT', '/imports')
MARKET_FORECAST_ROOT = os.environ.get('MARKET_FORECAST_ROOT')
MARKET_CONTRACT_ROOT = Path(os.environ.get('MARKET_CONTRACT_ROOT', BASE_DIR.parent / 'contracts/v1'))
MARKET_MAX_JSON_BYTES = 16 * 1024 * 1024
MARKET_MAX_PREPARED_BYTES = 128 * 1024 * 1024
MARKET_MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MARKET_MAX_CSV_FIELD_CHARS = 32768
MARKET_MAX_DATASETS = 100
MARKET_MAX_ARTIFACTS = 100
MARKET_MAX_GEOGRAPHIES = 50000
MARKET_MAX_ROWS = 500000
