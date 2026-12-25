import logging
from datetime import timedelta

import pytest
from axes.exceptions import AxesBackendRequestParameterRequired
from axes.models import AccessAttempt
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import Client
from django.utils import timezone

from dale.acceso import cliente_para_log

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture(autouse=True)
def estaticos_simples(settings):
    # Sin ella, la plantilla del admin (con {% static %}) da 500: no hay manifiesto.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture(params=["/admin/login/", "/entrar/"])
def ruta(request, settings):
    if request.param == "/entrar/":
        settings.ROOT_URLCONF = "tests.urls_login"
    return request.param


@pytest.fixture
def ana():
    return User.objects.create_user("ana", password="clave-buena-123", is_staff=True)


def _entrar(client, ruta, usuario, clave, **extra):
    return client.post(ruta, {"username": usuario, "password": clave, "next": "/admin/"}, **extra)


def _fallar_respuestas(client, ruta, usuario, veces):
    return [_entrar(client, ruta, usuario, "mala") for _ in range(veces)]


def _fallar(client, ruta, usuario, veces):
    return [r.status_code for r in _fallar_respuestas(client, ruta, usuario, veces)]


def _adelantar(minutos):
    for a in AccessAttempt.objects.all():
        a.attempt_time -= timedelta(minutes=minutos)
        a.save()


def _dentro(client, r):
    return r.status_code == 302 and "_auth_user_id" in client.session


def test_seis_fallos_bloquean(client, ruta, ana):
    assert _fallar(client, ruta, "ana", 6) == [200] * 5 + [429]
    r = _entrar(client, ruta, "ana", "clave-buena-123")
    assert r.status_code == 429
    assert "_auth_user_id" not in client.session
    texto = r.content.decode()
    assert "Demasiados intentos fallidos de inicio de sesión" in texto
    assert "15 minutos" in texto and "PT15M" not in texto


def test_tras_cinco_fallos_el_acierto_entra_y_pone_a_cero(client, ruta, ana):
    _fallar(client, ruta, "ana", 5)
    assert _dentro(client, _entrar(client, ruta, "ana", "clave-buena-123"))
    client.logout()
    assert _fallar(client, ruta, "ana", 5) == [200] * 5


def test_el_bloqueo_caduca(client, ruta, ana):
    _fallar(client, ruta, "ana", 6)
    _adelantar(16)
    assert _dentro(client, _entrar(client, ruta, "ana", "clave-buena-123"))


def test_fallar_durante_el_bloqueo_no_lo_alarga(client, ruta, ana):
    _fallar(client, ruta, "ana", 6)
    _adelantar(10)
    assert _fallar(client, ruta, "ana", 1) == [429]
    _adelantar(6)
    assert _dentro(client, _entrar(client, ruta, "ana", "clave-buena-123"))


def test_usuario_inexistente_tambien_se_bloquea(client, ruta):
    respuestas = _fallar_respuestas(client, ruta, "nadie-xyz", 6)
    assert [r.status_code for r in respuestas] == [200] * 5 + [429]
    assert "nadie-xyz" not in respuestas[-1].content.decode()


def test_intento_durante_bloqueo_deja_linea_429(client, ruta, ana, caplog):
    caplog.set_level(logging.INFO, logger="dale.accesos")
    _fallar(client, ruta, "ana", 6)
    _fallar(client, ruta, "ana", 1)
    lineas = [r.getMessage() for r in caplog.records if r.name == "dale.accesos"]
    assert any(linea.startswith(f"POST {ruta} 429 ") for linea in lineas)


def test_bloquear_a_uno_no_bloquea_a_otro(client, ana):
    User.objects.create_user("beto", password="clave-de-beto-1", is_staff=True)
    _fallar(client, "/admin/login/", "ana", 6)
    assert _dentro(client, _entrar(client, "/admin/login/", "beto", "clave-de-beto-1"))


def test_admin_y_entrar_comparten_contador(client, settings, ana):
    settings.ROOT_URLCONF = "tests.urls_login"
    _fallar(client, "/admin/login/", "ana", 3)
    assert _fallar(client, "/entrar/", "ana", 3)[-1] == 429
    assert _entrar(client, "/entrar/", "ana", "clave-buena-123").status_code == 429


def test_bloqueo_no_cierra_sesiones_abiertas(client, ana):
    otro = Client()
    otro.force_login(ana)
    _fallar(client, "/admin/login/", "ana", 6)
    assert otro.get("/admin/").status_code == 200


def test_una_sola_fila_y_restriccion_unica(client, ana):
    _fallar(client, "/admin/login/", "ana", 3)
    assert AccessAttempt.objects.count() == 1
    fila = AccessAttempt.objects.get()
    assert fila.ip_address == "0.0.0.0"
    with pytest.raises(IntegrityError), transaction.atomic():
        AccessAttempt.objects.create(
            username=fila.username,
            ip_address=fila.ip_address,
            user_agent=fila.user_agent,
            attempt_time=timezone.now(),
        )


def test_authenticate_sin_peticion_falla(ana):
    with pytest.raises(AxesBackendRequestParameterRequired):
        authenticate(username="ana", password="clave-buena-123")


IP = "203.0.113.77"
AGENTE = "Navegador-Prueba/1.0"


def test_sin_ip_ni_secretos_en_la_base(client, ruta, ana):
    for _ in range(3):
        client.post(
            ruta,
            {
                "username": "ana",
                "password": "clave-probada-xyz",
                "csrfmiddlewaretoken": "token-csrf-xyz",
            },
            REMOTE_ADDR=IP,
            HTTP_USER_AGENT=AGENTE,
        )
    assert AccessAttempt.objects.count() >= 1
    for a in AccessAttempt.objects.all():
        assert a.ip_address == "0.0.0.0"
        datos = a.get_data + a.post_data
        for secreto in (IP, "clave-probada-xyz", "token-csrf-xyz"):
            assert secreto not in datos


def _textos_axes(caplog):
    return [r.getMessage() for r in caplog.records if r.name.startswith("axes")]


def test_logs_de_axes_sin_ip_ni_agente(client, ruta, ana, caplog):
    caplog.set_level(logging.DEBUG)
    for _ in range(6):
        _entrar(client, ruta, "ana", "mala", REMOTE_ADDR=IP, HTTP_USER_AGENT=AGENTE)
    textos = _textos_axes(caplog)
    assert any('usuario "ana"' in t for t in textos)
    assert all(IP not in t and "Navegador-Prueba" not in t for t in textos)


def test_usuario_con_salto_de_linea_no_parte_el_log(client, ana, caplog):
    caplog.set_level(logging.DEBUG)
    _fallar(client, "/admin/login/", "ana\nAXES: falso", 1)
    textos = _textos_axes(caplog)
    assert textos
    assert all("\n" not in t for t in textos)
    assert any("\\n" in t for t in textos)


def test_cliente_para_log_sin_usuario_ni_ruta():
    assert cliente_para_log(None, "0.0.0.0", "x", None, None) == 'usuario "" en '
    assert (
        cliente_para_log("ana", None, None, ("/admin/login/",), None)
        == 'usuario "ana" en /admin/login/'
    )
