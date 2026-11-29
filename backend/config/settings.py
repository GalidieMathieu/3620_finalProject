"""Local development settings; PostgreSQL is required with no SQLite fallback."""
import os
from pathlib import Path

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
local_csrf_origins = f'http://localhost:{frontend_port},http://127.0.0.1:{frontend_port}' if DEBUG else ''
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get(
    'DJANGO_CSRF_TRUSTED_ORIGINS', local_csrf_origins
).split(',') if origin.strip()]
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
