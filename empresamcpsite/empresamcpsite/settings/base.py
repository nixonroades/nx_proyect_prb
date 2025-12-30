import os

VERSION = '0.0.0'

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY = 'XXXXXXXXXXXXXXXXXXXXX'

ADMINS = []

# ============================================================================
# APLICACIONES INSTALADAS (solo lo necesario para MCP)
# ============================================================================
INSTALLED_APPS = (
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'usuarios',
    'mcp',
    'parametros',
)

# ============================================================================
# MIDDLEWARE
# ============================================================================
MIDDLEWARE = [
    'EMPRESAmcpsite.middleware.TimeZoneMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

AUTHENTICATION_BACKENDS = ['usuarios.backends.UsuarioSistemaBackend', 'usuarios.backends.LDAPAuthBackend']


# ============================================================================
# TEMPLATES
# ============================================================================
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

AUTH_PASSWORD_VALIDATORS = []

SITE_ID = 1

ROOT_URLCONF = 'EMPRESAmcpsite.urls'

WSGI_APPLICATION = 'EMPRESAmcpsite.wsgi.application'

# ============================================================================
# INTERNACIONALIZACIÓN
# ============================================================================
LANGUAGE_CODE = 'es-es'
TIME_ZONE = os.environ.get('TIME_ZONE', 'Europe/Madrid')
USE_I18N = False
USE_L10N = False
USE_TZ = False

# ============================================================================
# ARCHIVOS ESTÁTICOS
# ============================================================================
STATIC_URL = '/static/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

NLS_LANG = 'SPANISH_SPAIN.WE8MSWIN1252'
os.environ["NLS_LANG"] = str(os.environ.get('NLS_LANG', NLS_LANG))

DBNAME = os.environ.get('EMPRESA_MCP_DBNAME', os.environ.get('SID_EMPRESA', 'EMPRESA'))
DBUSERNAME = os.environ.get('EMPRESA_MCP_DBUSERNAME', os.environ.get('DB_USERNAME', 'maximo'))
DBPASSWORD = os.environ.get('EMPRESA_MCP_DBPASSWORD', os.environ.get('DB_PASSWORD', 'maximominimo'))

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.oracle',
        'NAME': DBNAME,
        'USER': DBUSERNAME,
        'PASSWORD': DBPASSWORD,
        'HOST': '',
        'PORT': '',
    }
}

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {pathname} {funcName}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'mcp-server': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    }
}

SERVER_INFO = {
    'name': 'EMPRESA-mcp-server',
    'version': VERSION,
    'protocolo_version': '2024-11-05'
}

DEBUG = str(os.environ.get('DEBUG', '0')) == '1'

ORACLE = {
    'PAGE_SIZE': 50
}
