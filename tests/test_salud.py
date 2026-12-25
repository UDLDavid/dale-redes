import logging
import time

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.db import OperationalError, connection

from salud.views import comprobar_base, salud


@pytest.mark.django_db(transaction=True)
def test_salud_ok(client):
    r = client.get("/salud/")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_salud_base_caida_da_503(client, monkeypatch):
    monkeypatch.setattr("salud.views.comprobar_base", lambda: False)
    r = client.get("/salud/")
    assert r.status_code == 503
    assert r.json() == {"ok": False}


def test_salud_solo_acepta_get(client):
    assert client.post("/salud/").status_code == 405


@pytest.mark.django_db(transaction=True)
def test_comprobar_base_con_error_devuelve_false(monkeypatch):
    def cursor_roto(*args, **kwargs):
        raise OperationalError("la base no responde")

    monkeypatch.setattr(connection, "cursor", cursor_roto)
    assert comprobar_base() is False


@pytest.mark.django_db(transaction=True)
def test_comprobar_base_con_configuracion_incompleta_devuelve_false(monkeypatch):
    def cursor_sin_configurar(*args, **kwargs):
        raise ImproperlyConfigured("settings.DATABASES is improperly configured")

    monkeypatch.setattr(connection, "cursor", cursor_sin_configurar)
    assert comprobar_base() is False


@pytest.mark.django_db(transaction=True)
def test_salud_base_colgada_da_503_rapido():
    inicio = time.monotonic()
    assert comprobar_base("SELECT pg_sleep(10)", espera_ms=500) is False
    assert time.monotonic() - inicio < 3


@pytest.mark.django_db(transaction=True)
def test_la_espera_no_se_filtra_a_otras_consultas():
    assert comprobar_base("SELECT 1", espera_ms=200) is True
    with connection.cursor() as cursor:
        cursor.execute("SHOW statement_timeout")
        assert cursor.fetchone()[0] == "0"


def test_salud_no_pide_sesion():
    assert getattr(salud, "login_required", True) is False


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    ("error", "clase"),
    [
        (OperationalError("la base no responde"), "OperationalError"),
        (ImproperlyConfigured("la base no responde"), "ImproperlyConfigured"),
    ],
)
def test_comprobar_base_deja_aviso_con_la_causa(monkeypatch, caplog, error, clase):
    def cursor_roto(*args, **kwargs):
        raise error

    monkeypatch.setattr(connection, "cursor", cursor_roto)
    with caplog.at_level(logging.WARNING, logger="salud.views"):
        assert comprobar_base() is False
    avisos = [r for r in caplog.records if r.name == "salud.views"]
    assert len(avisos) == 1
    assert avisos[0].levelno == logging.WARNING
    assert clase in avisos[0].getMessage()
    assert "la base no responde" in avisos[0].getMessage()
    assert avisos[0].exc_info is None


@pytest.mark.django_db(transaction=True)
def test_comprobar_base_bien_no_deja_aviso(caplog):
    with caplog.at_level(logging.WARNING, logger="salud.views"):
        assert comprobar_base() is True
    assert not [r for r in caplog.records if r.name == "salud.views"]
