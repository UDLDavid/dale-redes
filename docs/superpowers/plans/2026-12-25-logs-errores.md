# Rastro en los logs de los errores y de los fallos de la base: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Con la depuración apagada, cada 500 deja su traza en la salida de error, el fallo de la base deja un aviso con su causa y cada petición deja una línea de acceso sin datos personales.

**Architecture:** Un `LOGGING` en `dale/settings.py` con un único manejador a la salida de error; un `logger.warning` en `comprobar_base()`; un middleware nuevo `dale.registro.RegistroDeAccesos`, primero de `MIDDLEWARE`, que escribe en el registrador `dale.accesos`. Gunicorn, Compose y Caddy no cambian.

**Tech Stack:** Django 5.2 (`logging`, middleware), pytest con pytest-django (`caplog`, subprocesos), ruff.

**Spec:** `docs/superpowers/specs/2026-12-25-logs-errores-design.md` (revisión en `docs/superpowers/specs/reviews/2026-12-25-logs-errores-design.review.md`).

## Global Constraints

- Formato de todos los registros: `"%(asctime)s %(levelname)s %(name)s: %(message)s"`, a la salida de error (`logging.StreamHandler`), sin filtro `require_debug_true`.
- Niveles: raíz `WARNING`; `django` `INFO` sin manejadores propios; `dale` `INFO`. `django.db.backends` no se toca (nunca a `DEBUG`). `django.server` no se toca.
- Línea de acceso, nivel `INFO`, registrador `dale.accesos`: `"<MÉTODO> <ruta> <estado> <ms>ms"`, p. ej. `GET /privacidad/ 200 3ms`. Ruta = `request.path`, sin cadena de consulta. Ni IP, ni agente de usuario, ni `Referer`, ni cabeceras.
- Método y ruta escapados con `valor.encode("unicode_escape").decode("ascii")` (como `django.utils.log.log_response`).
- `/salud/` nunca deja línea de acceso, vaya bien o mal.
- Aviso de la base: `logger.warning("La base no responde: %s: %s", type(exc).__name__, exc)`, sin `exc_info`.
- Las pruebas pasan con un Postgres desechable como el del README (`POSTGRES_*`, `DJANGO_DEBUG=1`, `DJANGO_SECRET_KEY=pruebas`).

## Review Focus

- La depuración encendida no duplica las trazas (el manejador `console` de Django desaparece al redefinir `django`): prueba de Task 1 parametrizada con `DJANGO_DEBUG` 0 y 1, «Internal Server Error» aparece una sola vez.
- Una vista que lanza excepción también deja su línea de acceso con 500 (el middleware recibe la respuesta ya convertida): prueba de Task 3 con `/rota/`.
- Una ruta con caracteres no ASCII (`/a%C3%B1o/`) sale escapada y en una sola línea, igual que en los registros de Django: prueba de Task 3.
- La cadena de consulta no llega a ningún registro, tampoco al de `django.request` de un 404 (`django.request` usa `request.path`): prueba de Task 3 con `/no-existe/?token=secreto`.
- Con la base caída, `/salud/` deja el aviso de `salud.views` y ninguna línea de acceso: prueba de Task 3 con `comprobar_base` forzado a `False`.

---

### Task 1: `LOGGING` y la traza de los 500

**Files:**
- Modify: `dale/settings.py` (añadir `LOGGING` al final)
- Create: `tests/urls_rotas.py`
- Test: `tests/test_settings.py`

**Interfaces:**
- Consumes: el diccionario `PRODUCCION` y la fixture `entorno_minimo` ya existentes en las pruebas.
- Produces: el registrador `dale` en `INFO` (lo usa Task 3); `tests/urls_rotas.py` con `urlpatterns` que tiene `rota/` (vista que lanza `RuntimeError("fallo-de-prueba")`) y `bien/` (vista que devuelve `HttpResponse("ok")`), importable como `tests.urls_rotas` (lo usa Task 3).

- [ ] **Step 1: Crear `tests/urls_rotas.py` y escribir la prueba**

`tests/urls_rotas.py`: dos vistas, `rota` (lanza `RuntimeError("fallo-de-prueba")`) y `bien` (devuelve `HttpResponse("ok")`), en `urlpatterns` con las rutas `rota/` y `bien/`.

En `tests/test_settings.py`:

```python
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
```

`HTTP_HOST='localhost'` es obligatorio: el subproceso no llama a `setup_test_environment()`, `testserver` no está en `ALLOWED_HOSTS` y sin él la respuesta sería 400 (revisión R1-01). El helper `_pedir` puede escribirse de otra forma (p. ej. un `with override_settings(...)` en varias líneas); lo que fija la prueba son las aserciones.

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_settings.py -q -k traza`
Expected: con `debug="0"` falla (no hay «Internal Server Error» en stderr); con `debug="1"` ya pasa (el manejador `console` de Django escribe con la depuración encendida) y debe seguir pasando tras el cambio.

- [ ] **Step 3: Añadir `LOGGING` a `dale/settings.py`**

Con los valores de Global Constraints: `version: 1`, `disable_existing_loggers: False`, formateador `simple`, manejador `consola` (`logging.StreamHandler`, formateador `simple`), `root: {"handlers": ["consola"], "level": "WARNING"}`, `loggers: {"django": {"level": "INFO"}, "dale": {"level": "INFO"}}`. Un comentario de una línea: sin filtro de depuración para que los 500 salgan en producción.

- [ ] **Step 4: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
git add -- dale/settings.py tests/urls_rotas.py tests/test_settings.py
git commit -m "feat: las trazas de los 500 salen en stderr con la depuración apagada (#18)" -- dale/settings.py tests/urls_rotas.py tests/test_settings.py
```

### Task 2: Aviso cuando falla la comprobación de la base

**Files:**
- Modify: `salud/views.py`
- Test: `tests/test_salud.py`

**Interfaces:**
- Consumes: la raíz con el manejador `consola` (Task 1).
- Produces: `salud.views.logger = logging.getLogger(__name__)`; nada más que use otra tarea.

- [ ] **Step 1: Escribir las pruebas**

En `tests/test_salud.py` (añadir `import logging`):

```python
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
```

- [ ] **Step 2: Comprobar que fallan**

Run: `uv run pytest tests/test_salud.py -q -k aviso`
Expected: fallan las dos variantes de `test_comprobar_base_deja_aviso_con_la_causa` (no hay registros).

- [ ] **Step 3: Escribir el aviso en `salud/views.py`**

`import logging`, `logger = logging.getLogger(__name__)` a nivel de módulo, `except (Error, ImproperlyConfigured) as exc:` y, antes de `return False`, el `logger.warning` exacto de Global Constraints.

- [ ] **Step 4: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
git add -- salud/views.py tests/test_salud.py
git commit -m "feat: aviso con la causa cuando falla la comprobación de la base (#18)" -- salud/views.py tests/test_salud.py
```

### Task 3: Línea de acceso por petición y documentación

**Files:**
- Create: `dale/registro.py`
- Modify: `dale/settings.py` (primera entrada de `MIDDLEWARE`)
- Modify: `docs/despliegue.md` (junto a `docker compose logs web`)
- Test: `tests/test_registro.py` (nuevo) y `tests/test_settings.py`

**Interfaces:**
- Consumes: el registrador `dale` en `INFO` y `tests.urls_rotas` con `rota/` y `bien/` (Task 1); `_pedir(entorno, *rutas) -> (list[str], str)` en `tests/test_settings.py` (Task 1).
- Produces: `dale.registro.RegistroDeAccesos(get_response)`, middleware invocable `(request) -> HttpResponse`; registrador `dale.accesos`.

- [ ] **Step 1: Escribir las pruebas**

`tests/test_registro.py`:

```python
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
```

La prueba de la salud caída no comprueba aquí el aviso de `salud.views`, porque `comprobar_base` está sustituida: el aviso ya lo prueba Task 2.

En `tests/test_settings.py`:

```python
def test_la_linea_de_acceso_sale_en_stderr_sin_depuracion(entorno_minimo):
    estados, stderr = _pedir({**entorno_minimo, **PRODUCCION}, "/bien/")
    assert estados == ["200"]
    assert "INFO dale.accesos: GET /bien/ 200 " in stderr
```

- [ ] **Step 2: Comprobar que fallan**

Run: `uv run pytest tests/test_registro.py tests/test_settings.py -q`
Expected: fallan las pruebas que esperan una línea de acceso (`ValueError: not enough values to unpack` o la aserción de stderr); `test_salud_bien_no_deja_linea` y `test_salud_mal_no_deja_linea` pasan ya.

- [ ] **Step 3: Escribir `RegistroDeAccesos` en `dale/registro.py` y ponerlo el primero de `MIDDLEWARE`**

Middleware de clase (`__init__(self, get_response)`, `__call__(self, request)`), o de función con la misma interfaz. Mide con `time.monotonic()` alrededor de `get_response(request)`; si `request.path == "/salud/"` no escribe; si no, `logger.info("%s %s %s %dms", metodo, ruta, response.status_code, ms)` con `logger = logging.getLogger("dale.accesos")` y método y ruta escapados según Global Constraints (una función auxiliar `_escapar(valor: str) -> str`). Docstring de una línea con el porqué: sin IP, agente ni consulta, como Caddy.

- [ ] **Step 4: Documentar en `docs/despliegue.md`**

Tras el bloque de `docker compose logs web` del apartado 4, un párrafo: ahí salen la línea de cada petición (`GET /ruta 200 3ms`, sin IP ni consulta), la traza de cada error del servidor y el aviso «La base no responde: …» con su causa; la comprobación de salud no deja línea de acceso, y cuando falla se ve por ese aviso y por «Service Unavailable: /salud/».

- [ ] **Step 5: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan; ruff sin avisos.

- [ ] **Step 6: Commit**

```bash
git add -- dale/registro.py dale/settings.py docs/despliegue.md tests/test_registro.py tests/test_settings.py
git commit -m "feat: línea de acceso por petición, sin datos personales (#18)" -- dale/registro.py dale/settings.py docs/despliegue.md tests/test_registro.py tests/test_settings.py
```
