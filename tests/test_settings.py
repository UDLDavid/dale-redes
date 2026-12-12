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
        },
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    hosts = ast.literal_eval(r.stdout.strip())
    assert hosts == esperados


def test_zona_horaria_de_la_habana_disponible():
    assert settings.TIME_ZONE == "America/Havana"
    assert ZoneInfo("America/Havana")
    assert settings.LANGUAGE_CODE == "es"
    assert settings.USE_TZ is True
