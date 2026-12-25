"""Configuración del proyecto, toda desde variables de entorno."""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from dale.entorno import leer_bool, leer_lista

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = leer_bool("DJANGO_DEBUG")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "clave-de-desarrollo-inseguro"
    else:
        raise ImproperlyConfigured("Falta DJANGO_SECRET_KEY (obligatoria con DJANGO_DEBUG apagado)")

# Correo público de la página /privacidad/. Vacío o solo espacios cuenta como ausente.
DALE_CONTACTO_PRIVACIDAD = os.environ.get("DALE_CONTACTO_PRIVACIDAD", "").strip()
if not DALE_CONTACTO_PRIVACIDAD:
    if DEBUG:
        DALE_CONTACTO_PRIVACIDAD = "privacidad@example.org"
    else:
        raise ImproperlyConfigured(
            "Falta DALE_CONTACTO_PRIVACIDAD (obligatoria con DJANGO_DEBUG apagado)"
        )

# localhost y 127.0.0.1 siempre van: el healthcheck de Compose pide http://127.0.0.1:8000/salud/
# desde dentro del contenedor y, sin ellos, Django respondería 400 y `web` nunca estaría sano.
ALLOWED_HOSTS = list(dict.fromkeys([*leer_lista("DJANGO_ALLOWED_HOSTS"), "localhost", "127.0.0.1"]))
CSRF_TRUSTED_ORIGINS = leer_lista("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "salud",
    "paginas",
    "axes",
]

MIDDLEWARE = [
    "dale.registro.RegistroDeAccesos",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "dale.urls"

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

AUTHENTICATION_BACKENDS = [
    # axes primero: así rechaza al usuario bloqueado antes de mirar la contraseña.
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Límite de intentos fallidos de inicio de sesión (django-axes).
# Se cuenta por nombre de usuario, no por IP: DALE no guarda direcciones (ver /privacidad/).
AXES_LOCKOUT_PARAMETERS = ["username"]
# Aviso esperado: sin IP en el parámetro es a propósito (la IP es fija y no distingue a nadie).
SILENCED_SYSTEM_CHECKS = ["axes.W006"]
# Seis fallos seguidos bloquean al usuario.
AXES_FAILURE_LIMIT = 6
# El bloqueo dura 15 minutos y caduca solo.
AXES_COOLOFF_TIME = timedelta(minutes=15)
# Un acierto pone el contador a cero.
AXES_RESET_ON_SUCCESS = True
# Insistir durante el bloqueo no lo alarga: quien tiene la contraseña espera como mucho 15 minutos.
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
# Sin registro de accesos correctos: solo se guardan los fallos.
AXES_DISABLE_ACCESS_LOG = True
# 429 Too Many Requests en lugar del 403 por defecto.
AXES_HTTP_RESPONSE_CODE = 429
# IP fija (nunca None): la restricción única de axes no funciona con NULL en Postgres.
AXES_CLIENT_IP_CALLABLE = "dale.acceso.ip_fija"
# Axes guarda en la base (y registra) los campos del formulario: se descartan los secretos.
AXES_SENSITIVE_PARAMETERS = ["username", "ip_address", "csrfmiddlewaretoken"]
# Cadena de cliente de los logs de axes: usuario y ruta escapados, sin IP ni agente.
AXES_CLIENT_STR_CALLABLE = "dale.acceso.cliente_para_log"
# Página propia del bloqueo, sin recursos estáticos y sin nombrar al usuario.
AXES_LOCKOUT_TEMPLATE = "paginas/acceso_bloqueado.html"

WSGI_APPLICATION = "dale.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", ""),
        "USER": os.environ.get("POSTGRES_USER", ""),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", "db"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "OPTIONS": {"connect_timeout": 3},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Havana"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "estaticos"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Detrás de Caddy: él termina el HTTPS y avisa con X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Cookies de sesión y CSRF solo por HTTPS fuera del modo de depuración.
# No se activa SECURE_SSL_REDIRECT: redirige Caddy y la comprobación de salud interna
# del contenedor entra por HTTP a 127.0.0.1.
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Sin filtro de depuración: los 500 y los avisos salen por stderr también en producción.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "consola": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "root": {"handlers": ["consola"], "level": "WARNING"},
    "loggers": {
        "django": {"level": "INFO"},
        "dale": {"level": "INFO"},
    },
}
