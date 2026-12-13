# Despliegue y política de privacidad: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** dejar el repo listo para servir DALE detrás del Caddy compartido de un VPS, con la página pública `/privacidad/` y una guía de despliegue reproducible.

**Architecture:** ajustes de producción en `dale/settings.py` leídos del entorno; una app nueva `paginas` con la vista y la plantilla de privacidad; un `compose.produccion.yaml` que se suma a `compose.yaml` y une `web` a la red externa `web` de Caddy; la guía en `docs/despliegue.md`. La puesta en marcha real en el VPS no es parte de este plan: la hace la sesión principal tras integrar el PR.

**Tech Stack:** Django 5 (el del `uv.lock`), pytest + pytest-django, Docker Compose ≥ 2.24, Caddy 2.

**Spec:** `docs/superpowers/specs/2026-12-13-despliegue-design.md` (y su registro de revisión en `docs/superpowers/specs/reviews/2026-12-13-despliegue-design.review.md`).

## Global Constraints

- Todo en español: código, nombres, mensajes, commits, documentación (como el resto del repo).
- El correo real de contacto **nunca** entra en el repo (ni en código, ni en pruebas, ni en docs, ni en commits). En pruebas y en `.env.example` se usa `privacidad@example.org`.
- Las claves de producción nunca se imprimen: la guía las genera con `umask 077` y `openssl rand` directamente al `.env`.
- No se activa `SECURE_SSL_REDIRECT` (la comprobación de salud interna entra por HTTP a `127.0.0.1`).
- `COMPOSE_FILE` no se pone activo en `.env.example` (CI lo copia y en el runner no existe la red `web`).
- La página de privacidad no carga nada externo: ni scripts, ni fuentes, ni imágenes de terceros.
- Dominio: `dale.cubahelada.com`. URL de borrado para Meta: `https://dale.cubahelada.com/privacidad/#borrar-datos`.
- `uv run ruff check .`, `uv run ruff format --check .` y `uv run pytest` en verde al final de cada tarea.

## Review Focus

1. El rastreador de Meta puede pedir la página con `HEAD`: debe responder 200, no 405 (la vista usa `require_safe`, no `require_GET`). Prueba en la tarea 2.
2. Un `DALE_CONTACTO_PRIVACIDAD` presente pero vacío o solo espacios con `DJANGO_DEBUG=0` cuenta como ausente y no arranca. Prueba en la tarea 1.
3. Con `DJANGO_DEBUG=0` la salud interna sigue funcionando por HTTP: `SECURE_SSL_REDIRECT` es `False`. Prueba en la tarea 1.
4. Detrás de Caddy, una petición con `X-Forwarded-Proto: https` cuenta como segura. Prueba en la tarea 2.
5. Con el override, `web` sigue en la red `default` (resuelve `db`) y no publica puertos. Prueba en la tarea 3.

---

### Task 1: Ajustes de producción y variable de contacto

**Files:**
- Modify: `dale/settings.py`
- Modify: `.env.example`
- Modify: `tests/test_settings.py`

**Interfaces:**
- Produces: `settings.DALE_CONTACTO_PRIVACIDAD: str` (correo, sin espacios alrededor).

- [ ] **Step 1: Escribir las pruebas que fallan** en `tests/test_settings.py`, usando el patrón de subproceso que ya hay (`entorno_minimo`). Un ayudante `_ajustes(entorno, *nombres)` que arranca Django en un subproceso e imprime `repr` de un dict con esos ajustes es razonable.

```python
PRODUCCION = {
    "DJANGO_DEBUG": "0",
    "DJANGO_SECRET_KEY": "clave-de-prueba",
    "DALE_CONTACTO_PRIVACIDAD": "privacidad@example.org",
}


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
```

Además, añadir `"DALE_CONTACTO_PRIVACIDAD": "privacidad@example.org"` al entorno de `test_allowed_hosts_siempre_incluye_loopback_para_la_salud_interna` (arranca con `DJANGO_DEBUG=0` y dejaría de arrancar).

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_settings.py -v`
Expected: FAIL en las cuatro pruebas nuevas.

- [ ] **Step 3: Implementar en `dale/settings.py`**
  - `DALE_CONTACTO_PRIVACIDAD`: `os.environ.get(...)` con `.strip()`; si queda vacío, `"privacidad@example.org"` con `DEBUG` y `ImproperlyConfigured("Falta DALE_CONTACTO_PRIVACIDAD (obligatoria con DJANGO_DEBUG apagado)")` sin él, igual que `DJANGO_SECRET_KEY`.
  - `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` siempre, con un comentario: lo pone Caddy.
  - `SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG`.
  - Comentario junto a esos ajustes: no se activa `SECURE_SSL_REDIRECT` porque redirige Caddy y la salud interna va por HTTP.
  - `.env.example`: la variable con un comentario en el estilo del archivo (correo público de la página `/privacidad/`; obligatorio en producción) y valor `privacidad@example.org`.

- [ ] **Step 4: Ejecutar y ver que pasan**

Run: `uv run pytest -v && uv run ruff check . && uv run ruff format --check .`
Expected: todo en verde.

- [ ] **Step 5: Commit**

```bash
git add dale/settings.py .env.example tests/test_settings.py
git commit -m "feat: ajustes de producción detrás de Caddy y correo de contacto (#6)"
```

### Task 2: Página pública `/privacidad/`

**Files:**
- Create: `paginas/__init__.py`, `paginas/apps.py`, `paginas/views.py`, `paginas/templates/paginas/privacidad.html`
- Modify: `dale/settings.py` (`INSTALLED_APPS` += `"paginas"`), `dale/urls.py`
- Test: `tests/test_privacidad.py`

**Interfaces:**
- Consumes: `settings.DALE_CONTACTO_PRIVACIDAD` (tarea 1).
- Produces: vista `paginas.views.privacidad`, URL `privacidad/` con nombre `"privacidad"`.

- [ ] **Step 1: Escribir las pruebas que fallan** en `tests/test_privacidad.py` (cliente de Django, sin base de datos):

```python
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
```

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_privacidad.py -v`
Expected: FAIL (`NoReverseMatch` / 404).

- [ ] **Step 3: Implementar**
  - `paginas/views.py`: `privacidad(request) -> HttpResponse` con `@login_not_required` y `@require_safe`; renderiza `paginas/privacidad.html` con `contacto = settings.DALE_CONTACTO_PRIVACIDAD`.
  - `dale/urls.py`: `path("privacidad/", privacidad, name="privacidad")`.
  - Plantilla: documento HTML completo, `lang="es"`, `meta viewport`, CSS en un `<style>` propio, legible en el móvil. Título «Política de privacidad de DALE». Contenido, en este orden y con el sentido del spec:
    1. Qué es DALE: la herramienta interna de un equipo para preparar y publicar sus eventos en redes sociales.
    2. Qué datos guarda: las cuentas de los miembros del equipo; las publicaciones que preparan, que pueden incluir datos de contacto del evento pensados para publicarse; y los tokens de acceso a las redes conectadas (Facebook, Instagram y las que se añadan).
    3. Para qué los usa: solo para publicar lo que el equipo decide. Sin publicidad ni analítica de terceros.
    4. Con quién los comparte: con nadie; no se venden. Solo se envía a cada red lo que se publica en ella.
    5. Sección `<section id="borrar-datos">` titulada «Cómo pedir que se borren tus datos». Texto fijado por David (copia exacta del compromiso): «Si lo pides, borramos tu cuenta, los tokens de acceso y las publicaciones guardadas en DALE que contengan tus datos. Lo que ya se publicó en una red social, el equipo lo retira de esa red. Hacemos ambas cosas en un plazo máximo de 30 días.» Antes, cómo pedirlo: escribiendo al correo (enlace `mailto:`). Después: también se puede quitar el acceso de DALE desde la configuración de la propia red.
    6. Contacto: el correo, con enlace `mailto:`.
    7. «Última actualización: 13 de diciembre de 2026.»

- [ ] **Step 4: Ejecutar y ver que pasan**

Run: `uv run pytest -v && uv run ruff check . && uv run ruff format --check .`
Expected: todo en verde.

- [ ] **Step 5: Commit**

```bash
git add paginas dale/settings.py dale/urls.py tests/test_privacidad.py
git commit -m "feat: página pública de política de privacidad (#6)"
```

### Task 3: Compose de producción

**Files:**
- Create: `compose.produccion.yaml`
- Test: `tests/test_compose_produccion.py`

**Interfaces:**
- Produces: el alias de red `dale-web` (puerto 8000) en la red externa `web`, que usa el bloque de Caddy de la tarea 4.

- [ ] **Step 1: Escribir la prueba que falla.** Ejecuta `docker compose -f compose.yaml -f compose.produccion.yaml config --format json` desde la raíz del repo, con `env_file` resuelto contra una copia temporal de `.env.example` (por ejemplo, copiando el repo mínimo necesario a `tmp_path` o pasando `--env-file` y creando `.env` en `tmp_path` con `--project-directory`; lo que funcione sin dejar un `.env` en el repo). Se salta con `pytest.mark.skipif(shutil.which("docker") is None, ...)`. Comprueba:

```python
web = config["services"]["web"]
assert not web.get("ports")
assert set(web["networks"]) == {"default", "web"}
assert "dale-web" in web["networks"]["web"]["aliases"]
assert config["networks"]["web"]["external"] is True
assert config["networks"]["web"]["name"] == "web"
assert set(config["services"]["db"].get("networks", {"default": None})) == {"default"}
```

- [ ] **Step 2: Ejecutar y ver que falla**

Run: `uv run pytest tests/test_compose_produccion.py -v`
Expected: FAIL (no existe `compose.produccion.yaml`).

- [ ] **Step 3: Escribir `compose.produccion.yaml`**: en `web`, `ports: !reset []` y `networks:` con `default: {}` y `web: {aliases: [dale-web]}`; red `web` con `external: true` y `name: web`. Comentario al principio: cómo se usa (`docker compose -f compose.yaml -f compose.produccion.yaml …`), que exige Compose ≥ 2.24 por `!reset`, y por qué `default` va listada (sin ella `web` no resuelve `db`).

- [ ] **Step 4: Ejecutar y ver que pasa**

Run: `uv run pytest -v && uv run ruff check . && uv run ruff format --check .`
Expected: todo en verde. Comprobar también que `git status` no muestra un `.env` nuevo.

- [ ] **Step 5: Commit**

```bash
git add compose.produccion.yaml tests/test_compose_produccion.py
git commit -m "feat: compose de producción en la red de Caddy (#6)"
```

### Task 4: Guía `docs/despliegue.md`

**Files:**
- Create: `docs/despliegue.md`
- Modify: `README.md` (un enlace a la guía donde encaje)

**Interfaces:**
- Consumes: `compose.produccion.yaml` y el alias `dale-web` (tarea 3); `DALE_CONTACTO_PRIVACIDAD` (tarea 1); `/privacidad/#borrar-datos` (tarea 2).

- [ ] **Step 1: Escribir la guía** con los pasos 0-9 del spec, en este orden y con órdenes copiables:
  0. Requisitos y cómo comprobarlos: `docker compose version` (≥ 2.24), `docker network inspect web` (si falta, `docker network create web`), un Caddy unido a `web` con el 80 y el 443. Para un servidor sin él, un `compose.yml` y un Caddyfile mínimos con el 80 y el 443 publicados directamente. Nota: en el VPS actual el 443 entra por OpenVPN (port-share hacia `127.0.0.1:8443`); eso no se copia.
  1. DNS: registro `A` de `dale` hacia la IP del servidor; comprobarlo con `dig +short A dale.cubahelada.com`.
  2. Clonar en `/srv/apps/dale`.
  3. `.env`: `umask 077`, copiar `.env.example`, poner `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS=dale.cubahelada.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://dale.cubahelada.com`, `DALE_CONTACTO_PRIVACIDAD=<correo>`, y generar `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD` con `openssl rand` sin que se impriman en pantalla (p. ej. `sed` sobre el archivo con el valor en una variable, o `printf ... >> .env` tras borrar la línea). `COMPOSE_FILE=compose.yaml:compose.produccion.yaml` puede ir aquí, en el `.env` del servidor (nunca activo en `.env.example`), y la guía dice que entonces basta `docker compose up -d --build`.
  4. Arrancar y comprobar que `web` queda `healthy` en `docker compose ps` (no hay puerto publicado; el healthcheck pide `/salud/`).
  5. Bloque de Caddy copiable para `dale.cubahelada.com` (`encode zstd gzip`, cabeceras como los demás sitios del VPS, `reverse_proxy dale-web:8000`). El Caddyfile está montado como archivo suelto: editar en el sitio (`>>` o un editor que no guarde renombrando; nada de `sed -i`), copia previa, comprobar con `docker exec caddy cat /etc/caddy/Caddyfile`, `caddy validate` y `caddy reload`.
  6. Comprobar desde fuera: `curl -fsS https://dale.cubahelada.com/salud/` y `curl -fsSI https://dale.cubahelada.com/privacidad/`.
  7. Actualizar: `git pull` y `docker compose up -d --build`.
  8. Migrar al VPS nuevo: `pg_dump` en el viejo; en el nuevo, pasos 0-3, arrancar solo `db`, restaurar, y después levantar `web` (si `web` arranca antes, migra la base vacía y la restauración choca); por último, cambiar el registro DNS.
  9. Las URL para Meta: `https://dale.cubahelada.com/privacidad/` y `https://dale.cubahelada.com/privacidad/#borrar-datos`.

- [ ] **Step 2: Comprobar** que no hay datos privados ni el correo real: `git grep -n '@' docs/despliegue.md` solo muestra `example.org` o marcadores. Que las órdenes de Compose usan los dos archivos o `COMPOSE_FILE` de forma coherente en todos los pasos.

- [ ] **Step 3: Commit**

```bash
git add docs/despliegue.md README.md
git commit -m "docs: guía de despliegue y migración (#6)"
```
