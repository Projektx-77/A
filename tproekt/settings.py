from pathlib import Path
import json
import os
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Роль сервера.
#   central — главный сервер (Django admin, все дилеры). По умолчанию.
#   local   — «сервер дилера» на компьютере дилера: своя база только с данными
#             этого дилера, работает без интернета, принимает телефоны по Wi-Fi
#             и сам синхронизируется с центральным сервером.
# Настраивается командой: python manage.py node_setup (создаёт node_config.json)
# ---------------------------------------------------------------------------
NODE_CONFIG_FILE = Path(os.environ.get('NODE_CONFIG') or BASE_DIR / 'node_config.json')
NODE_CONFIG = {}
if NODE_CONFIG_FILE.exists():
    NODE_CONFIG = json.loads(NODE_CONFIG_FILE.read_text(encoding='utf-8'))
NODE_ROLE = os.environ.get('NODE_ROLE') or NODE_CONFIG.get('role') or 'central'
CENTRAL_URL = (NODE_CONFIG.get('central_url') or '').rstrip('/')

# SECURITY WARNING: keep the secret key used in production secret!
# У сервера дилера свой ключ (токены центрального сервера и дилера не смешиваются)
SECRET_KEY = (
    os.environ.get('SECRET_KEY')
    or NODE_CONFIG.get('secret_key')
    or 'django-insecure-1xkgex4^j#zj-%5mox=jx(+$d^rz6r77*hys@=dgj2rl9^z1^('
)

# SECURITY WARNING: don't run with debug turned on in production!
# Локально DEBUG=True; на хостинге задать DEBUG=False в переменных окружения
DEBUG = os.environ.get('DEBUG', '1').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get('ALLOWED_HOSTS', '*').split(',') if h.strip()
]

# Application definition
INSTALLED_APPS = [
    'import_export',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'glawnoe.apps.GlawnoeConfig',
    'rangefilter',
    'rest_framework',
    'rest_framework_simplejwt',
    'smart_selects',
]

try:
    import corsheaders  # noqa: F401
    HAS_CORSHEADERS = True
    INSTALLED_APPS.append('corsheaders')
except ImportError:
    HAS_CORSHEADERS = False

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
]
if HAS_CORSHEADERS:
    MIDDLEWARE.append('corsheaders.middleware.CorsMiddleware')
else:
    MIDDLEWARE.append('tproekt.cors_middleware.SimpleCorsMiddleware')

MIDDLEWARE += [
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'glawnoe.signals.AuditMiddleware',  # Middleware для системы аудита
    'glawnoe.node_middleware.NodeMiddleware',  # сервер дилера: журнал операций для центрального
]

ROOT_URLCONF = 'tproekt.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tproekt.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        # Сервер дилера держит свою отдельную базу — центральная db.sqlite3 никогда не затрагивается
        'NAME': os.environ.get('DB_PATH') or BASE_DIR / ('db_node.sqlite3' if NODE_ROLE == 'local' else 'db.sqlite3'),
        'OPTIONS': {'timeout': 30},
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Показывать время в формате 24 часа
TIME_FORMAT = 'H:i'  # например, 18:00
DATETIME_FORMAT = 'd.m.Y H:i'  # например, 12.08.2025 18:00

# Internationalization
LANGUAGE_CODE = 'ru'
TIME_ZONE = 'Asia/Ashgabat'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# smart_selects config
USE_DJANGO_JQUERY = True



STATICFILES_DIRS = [BASE_DIR / "static"]





REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    )
}

# Телефон торгового работает оффлайн целый день, поэтому токены живут дольше
# стандартных 5 минут. Обновление: POST /api/token/refresh/
from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=12),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    # Каждое обновление выдаёт новый refresh — пока телефон/сервер дилера
    # хоть раз в месяц выходит на связь, повторно входить не нужно
    'ROTATE_REFRESH_TOKENS': True,
}

# CORS settings for React frontend
CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get(
        'CORS_ALLOWED_ORIGINS',
        'http://localhost:3000,http://127.0.0.1:3000',
    ).split(',') if o.strip()
]

CORS_ALLOW_CREDENTIALS = True

# HTTPS за обратным прокси (PythonAnywhere и т.п.): request.is_secure() по X-Forwarded-Proto
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Доверенные источники для POST в админке по HTTPS (CSRF).
# На хостинге задать CSRF_TRUSTED_ORIGINS=https://ваш-логин.pythonanywhere.com
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get(
        'CSRF_TRUSTED_ORIGINS',
        'http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000',
    ).split(',') if o.strip()
]








