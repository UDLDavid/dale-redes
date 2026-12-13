from django.test import override_settings
from django.urls import reverse


def test_url():
    assert reverse("privacidad") == "/privacidad/"


@override_settings(DALE_CONTACTO_PRIVACIDAD="contacto@example.org")
def test_publica_y_con_el_correo_configurado(client):
    r = client.get("/privacidad/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "contacto@example.org" in html
    assert 'href="mailto:contacto@example.org"' in html


def test_head_responde_200(client):
    assert client.head("/privacidad/").status_code == 200


def test_post_no_se_permite(client):
    assert client.post("/privacidad/").status_code == 405


def test_seccion_de_borrado_con_su_compromiso(client):
    html = client.get("/privacidad/").content.decode()
    assert 'id="borrar-datos"' in html
    assert "30 días" in html


def test_lista_los_datos_que_guarda(client):
    html = client.get("/privacidad/").content.decode()
    for texto in ("cuentas", "publicaciones", "tokens"):
        assert texto in html


def test_sin_recursos_externos_y_lista_para_movil(client):
    html = client.get("/privacidad/").content.decode()
    assert "<script" not in html
    assert 'src="http' not in html
    assert "<link" not in html
    assert 'name="viewport"' in html
    assert 'lang="es"' in html


def test_detras_de_caddy_cuenta_como_https(client):
    r = client.get("/privacidad/", HTTP_X_FORWARDED_PROTO="https")
    assert r.wsgi_request.is_secure()
