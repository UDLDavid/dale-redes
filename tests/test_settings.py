import ast
import subprocess
import sys
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from dale.entorno import leer_bool, leer_lista


def test_leer_bool_valores(monkeypatch):
    casos = [
        ("1", True),
        ("true", True),
        ("Si", True),
        ("on", True),
        ("0", False),
        ("no", False),
        ("OFF", False),
        ("False", False),
    ]
    for valor, esperado in casos:
        monkeypatch.setenv("X_BOOL", valor)
        assert leer_bool("X_BOOL") is esperado
    monkeypatch.delenv("X_BOOL")
    assert leer_bool("X_BOOL") is False
    assert leer_bool("X_BOOL", defecto=True) is True


def test_leer_bool_valor_raro(monkeypatch):
    monkeypatch.setenv("X_BOOL", "quizas")
    with pytest.raises(ImproperlyConfigured):
        leer_bool("X_BOOL")


def test_leer_lista(monkeypatch):
    monkeypatch.setenv("X_LISTA", " a.com, ,b.com ")
    assert leer_lista("X_LISTA") == ["a.com", "b.com"]


def test_leer_lista_usa_el_defecto(monkeypatch):
    monkeypatch.delenv("X_LISTA", raising=False)
    assert leer_lista("X_LISTA") == []
    assert leer_lista("X_LISTA", "x,y") == ["x", "y"]


def _arrancar(entorno):
    return subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        env={**entorno, "DJANGO_SETTINGS_MODULE": "dale.settings"},
        capture_output=True,
        text=True,
    )


def _ajustes(entorno, *nombres):
    """Arranca Django en un subproceso y devuelve un dict con los ajustes pedidos."""
    codigo = (
        "import django; django.setup(); "
        "from django.conf import settings; "
        f"print(repr({{n: getattr(settings, n) for n in {nombres!r}}}))"
    )
    r = subprocess.run(
        [sys.executable, "-c", codigo],
        env={**entorno, "DJANGO_SETTINGS_MODULE": "dale.settings"},
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    return ast.literal_eval(r.stdout.strip())


PRODUCCION = {
    "DJANGO_DEBUG": "0",
    "DJANGO_SECRET_KEY": "clave-de-prueba",
    "DALE_CONTACTO_PRIVACIDAD": "privacidad@example.org",
}


def test_sin_clave_y_sin_debug_no_arranca(entorno_minimo):
    r = _arrancar(entorno_minimo)
    assert r.returncode != 0
    assert "DJANGO_SECRET_KEY" in r.stderr


def test_con_debug_arranca_sin_clave(entorno_minimo):
    r = _arrancar({**entorno_minimo, "DJANGO_DEBUG": "1"})
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize(
    ("variable", "esperados"),
    [
        ("dale.example.org", ["dale.example.org", "localhost", "127.0.0.1"]),
        ("dale.example.org,localhost", ["dale.example.org", "localhost", "127.0.0.1"]),
    ],
)
def test_allowed_hosts_siempre_incluye_loopback_para_la_salud_interna(
    entorno_minimo, variable, esperados
):
    r = subprocess.run(
        [
            sys.executable,
            "-c",
            "import django; django.setup(); "
            "from django.conf import settings; "
            "print(settings.ALLOWED_HOSTS)",
        ],
        env={
            **entorno_minimo,
            "DJANGO_SETTINGS_MODULE": "dale.settings",
            "DJANGO_ALLOWED_HOSTS": variable,
            "DJANGO_DEBUG": "0",
            "DJANGO_SECRET_KEY": "clave-de-prueba",
            "DALE_CONTACTO_PRIVACIDAD": "privacidad@example.org",
        },
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    hosts = ast.literal_eval(r.stdout.strip())
    assert hosts == esperados


def test_sin_contacto_y_sin_debug_no_arranca(entorno_minimo):
    entorno = {**entorno_minimo, "DJANGO_DEBUG": "0", "DJANGO_SECRET_KEY": "clave-de-prueba"}
    r = _arrancar(entorno)
    assert r.returncode != 0
    assert "DALE_CONTACTO_PRIVACIDAD" in r.stderr


@pytest.mark.parametrize("valor", ["", "   "])
def test_contacto_vacio_cuenta_como_ausente(entorno_minimo, valor):
    r = _arrancar({**entorno_minimo, **PRODUCCION, "DALE_CONTACTO_PRIVACIDAD": valor})
    assert r.returncode != 0
    assert "DALE_CONTACTO_PRIVACIDAD" in r.stderr


def test_produccion_detras_de_caddy(entorno_minimo):
    a = _ajustes(
        {**entorno_minimo, **PRODUCCION, "DALE_CONTACTO_PRIVACIDAD": " privacidad@example.org "},
        "DALE_CONTACTO_PRIVACIDAD",
        "SECURE_PROXY_SSL_HEADER",
        "SESSION_COOKIE_SECURE",
        "CSRF_COOKIE_SECURE",
        "SECURE_SSL_REDIRECT",
    )
    assert a["DALE_CONTACTO_PRIVACIDAD"] == "privacidad@example.org"
    assert a["SECURE_PROXY_SSL_HEADER"] == ("HTTP_X_FORWARDED_PROTO", "https")
    assert a["SESSION_COOKIE_SECURE"] is True
    assert a["CSRF_COOKIE_SECURE"] is True
    assert a["SECURE_SSL_REDIRECT"] is False


def test_desarrollo_sin_contacto_usa_el_de_ejemplo_y_cookies_normales(entorno_minimo):
    a = _ajustes(
        {**entorno_minimo, "DJANGO_DEBUG": "1"},
        "DALE_CONTACTO_PRIVACIDAD",
        "SESSION_COOKIE_SECURE",
        "CSRF_COOKIE_SECURE",
    )
    assert a["DALE_CONTACTO_PRIVACIDAD"] == "privacidad@example.org"
    assert a["SESSION_COOKIE_SECURE"] is False
    assert a["CSRF_COOKIE_SECURE"] is False


def test_zona_horaria_de_la_habana_disponible():
    assert settings.TIME_ZONE == "America/Havana"
    assert ZoneInfo("America/Havana")
    assert settings.LANGUAGE_CODE == "es"
    assert settings.USE_TZ is True


_PEDIR = (
    "import django, sys; django.setup(); "
    "from django.test import Client, override_settings; "
    "c = Client(raise_request_exception=False, HTTP_HOST='localhost'); "
    "override_settings(ROOT_URLCONF='tests.urls_rotas').enable(); "
    "print(' '.join(str(c.get(r).status_code) for r in sys.argv[1:]))"
)


def _pedir(entorno, *rutas):
    """Pide las rutas a `tests.urls_rotas` en un subproceso; devuelve (estados, stderr)."""
    r = subprocess.run(
        [sys.executable, "-c", _PEDIR, *rutas],
        env={**entorno, "DJANGO_SETTINGS_MODULE": "dale.settings"},
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    return r.stdout.split(), r.stderr


@pytest.mark.parametrize("debug", ["0", "1"])
def test_un_500_deja_su_traza_en_stderr_una_sola_vez(entorno_minimo, debug):
    estados, stderr = _pedir({**entorno_minimo, **PRODUCCION, "DJANGO_DEBUG": debug}, "/rota/")
    assert estados == ["500"]
    assert stderr.count("Internal Server Error: /rota/") == 1
    for texto in ("Traceback", "RuntimeError", "fallo-de-prueba"):
        assert texto in stderr


def test_la_linea_de_acceso_sale_en_stderr_sin_depuracion(entorno_minimo):
    estados, stderr = _pedir({**entorno_minimo, **PRODUCCION}, "/bien/")
    assert estados == ["200"]
    assert "INFO dale.accesos: GET /bien/ 200 " in stderr
