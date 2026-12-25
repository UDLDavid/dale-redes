import logging

import pytest
from django.test import Client, override_settings


def _accesos(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "dale.accesos"]


@pytest.fixture(autouse=True)
def _nivel(caplog):
    caplog.set_level(logging.INFO, logger="dale.accesos")


def test_peticion_deja_su_linea(client, caplog):
    client.get("/privacidad/")
    (linea,) = _accesos(caplog)
    assert linea.startswith("GET /privacidad/ 200 ")
    assert linea.endswith("ms")


def test_la_cadena_de_consulta_no_se_registra(client, caplog):
    client.get("/privacidad/?token=secreto")
    client.get("/no-existe/?token=secreto")
    assert _accesos(caplog)[0].startswith("GET /privacidad/ 200 ")
    assert all("secreto" not in r.getMessage() for r in caplog.records)


def test_no_registra_ip_ni_agente(client, caplog):
    client.get("/privacidad/", HTTP_USER_AGENT="Navegador-Raro/9", REMOTE_ADDR="203.0.113.77")
    (linea,) = _accesos(caplog)
    assert "Navegador-Raro" not in linea
    assert "203.0.113.77" not in linea


@pytest.mark.django_db(transaction=True)
def test_salud_bien_no_deja_linea(client, caplog):
    assert client.get("/salud/").status_code == 200
    assert _accesos(caplog) == []


def test_salud_mal_no_deja_linea(client, caplog, monkeypatch):
    monkeypatch.setattr("salud.views.comprobar_base", lambda: False)
    assert client.get("/salud/").status_code == 503
    assert _accesos(caplog) == []


def test_salto_de_linea_en_la_ruta_no_parte_la_linea(client, caplog):
    client.get("/x%0AGET%20/admin/%20200%201ms")
    (linea,) = _accesos(caplog)
    assert "\n" not in linea
    assert "\\n" in linea


def test_ruta_no_ascii_sale_escapada(client, caplog):
    client.get("/a%C3%B1o/")
    (linea,) = _accesos(caplog)
    assert linea.startswith("GET /a\\xf1o/ 404 ")


@override_settings(ROOT_URLCONF="tests.urls_rotas")
def test_una_excepcion_deja_su_linea_con_500(caplog):
    Client(raise_request_exception=False).get("/rota/")
    (linea,) = _accesos(caplog)
    assert linea.startswith("GET /rota/ 500 ")
