from django.test import Client, override_settings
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


def test_post_no_se_permite():
    # Con el CSRF activo, como en producción: debe dar 405 (método no permitido), no 403.
    cliente = Client(enforce_csrf_checks=True)
    assert cliente.post("/privacidad/").status_code == 405


def test_seccion_de_borrado_con_su_compromiso(client):
    html = client.get("/privacidad/").content.decode()
    assert 'id="borrar-datos"' in html
    assert "30 días" in html


def test_lista_los_datos_que_guarda(client):
    html = client.get("/privacidad/").content.decode()
    for texto in ("cuentas", "anuncios", "tokens"):
        assert texto in html


def test_menciona_el_servicio_de_ia_y_las_redes_sociales(client):
    html = client.get("/privacidad/").content.decode()
    assert "inteligencia artificial" in html
    assert "de las redes sociales" in html


def test_borrado_para_organizaciones(client):
    html = client.get("/privacidad/").content.decode()
    assert "borramos de DALE tus anuncios" in html


def test_no_menciona_publicidad_ni_fuentes_concretas(client):
    html = client.get("/privacidad/").content.decode().lower()
    for palabra in ("publicidad", "publicitari", "de pago", "whatsapp", "telegram"):
        assert palabra not in html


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


def test_menciona_los_intentos_fallidos(client):
    html = client.get("/privacidad/").content.decode()
    assert "intentos fallidos de inicio de sesión" in html
    assert "15 minutos" in html
