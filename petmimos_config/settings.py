"""
Django settings for petmimos_config project.
"""

from dotenv import load_dotenv

load_dotenv()
from pathlib import Path
import os

# Carrega as variáveis do .env
load_dotenv()
DEBUG = os.getenv('DEBUG') == 'True'

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ============================================================
# CHAVES DA API - LENDO DO .env
# ============================================================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-=5=pqnw7v5a7%fc4vg)hodhe**07al124gmzf%#b*+m$=(geqi"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []

# ============================================================
# APLICATIVOS INSTALADOS
# ============================================================
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "members",
    "corsheaders",
    # "django_ratelimit",  # COMENTADO
    # "axes",              # COMENTADO (REMOVIDO)
]

# ============================================================
# BACKENDS DE AUTENTICAÇÃO
# ============================================================
AUTHENTICATION_BACKENDS = [
    # "axes.backends.AxesStandaloneBackend",  # COMENTADO
    "django.contrib.auth.backends.ModelBackend",
]

# ============================================================
# CORS (Cross-Origin Resource Sharing)
# ============================================================
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
# ============================================================
# MEDIA FILES (UPLOAD DE IMAGENS)
# ============================================================
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ============================================================
# AUTENTICAÇÃO (PARA ALTERAR SENHA)
# ============================================================
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/perfil/"
# NUNCA use isso em produção:
# CORS_ALLOW_ALL_ORIGINS = True  # ❌ PERIGOSO!

# ============================================================
# MIDDLEWARE
# ============================================================
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # CORS deve vir antes do CommonMiddleware
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # "axes.middleware.AxesMiddleware",  # COMENTADO (REMOVIDO)
]

# ============================================================
# URLS E TEMPLATES
# ============================================================
ROOT_URLCONF = "petmimos_config.urls"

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

WSGI_APPLICATION = "petmimos_config.wsgi.application"

# ============================================================
# BANCO DE DADOS
# ============================================================
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ============================================================
# VALIDAÇÃO DE SENHAS
# ============================================================
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ============================================================
# INTERNACIONALIZAÇÃO
# ============================================================
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ============================================================
# ARQUIVOS ESTÁTICOS
# ============================================================
STATIC_URL = "/static/"
STATICFILES_DIRS = [
    BASE_DIR / "static",
]
STATIC_ROOT = BASE_DIR / "staticfiles"

# ============================================================
# CACHE
# ============================================================
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache_table",
    }
}

# ============================================================
# ⚠️ AXES REMOVIDO COMPLETAMENTE
# ============================================================
# As configurações abaixo foram removidas porque o Axes
# foi desativado para facilitar os testes.
# Se quiser reativar no futuro, descomente as linhas
# no INSTALLED_APPS, MIDDLEWARE e AUTHENTICATION_BACKENDS.
