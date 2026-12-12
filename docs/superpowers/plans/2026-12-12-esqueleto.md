# Esqueleto Django, Postgres y CI: plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dejar un proyecto Django que arranca con `docker compose up` junto a Postgres, con
una comprobación de salud en `/salud/` y una CI que pasa linters, pruebas y un arranque de humo.

**Architecture:** Un proyecto Django (`dale/`) configurado solo por variables de entorno y una
app mínima (`salud/`) con una vista. Docker Compose con dos servicios, `db` (Postgres 17) y
`web` (gunicorn). GitHub Actions con dos trabajos: pruebas y arranque con Docker.

**Tech Stack:** Python 3.12, Django 5.2 LTS, psycopg 3, gunicorn, whitenoise, uv, pytest +
pytest-django, ruff, Docker Compose, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-12-esqueleto-design.md` (con su registro de
revisión en `docs/superpowers/specs/reviews/`). Léelo entero antes de empezar.

## Global Constraints

- Repositorio público: ningún secreto en el repo, solo `.env.example` con valores de
  desarrollo evidentes (la clave lleva `inseguro` en el nombre).
- Configuración solo por entorno: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`,
  `DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
  `POSTGRES_HOST` (por defecto `db`), `POSTGRES_PORT` (por defecto `5432`), `PUERTO`. No hay
  `DATABASE_URL`.
- `DJANGO_DEBUG` vale falso si no está definida. Sin `DJANGO_SECRET_KEY` y con `DEBUG`
  apagado, la aplicación no arranca.
- `LANGUAGE_CODE = "es"`, `TIME_ZONE = "America/Havana"`, `USE_TZ = True`.
- `db` no publica puertos; `web` publica solo `127.0.0.1:${PUERTO:-8000}:8000`. En este VPS
  ya están ocupados el 80, el 443, el 8443 y el 55432 del host; el 8000 está libre.
- Los dos servicios llevan `restart: unless-stopped`.
- Textos visibles, mensajes de error y commits en español. Commits terminados en
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- No hacer `git push` ni abrir PR: eso lo hace la sesión principal.

## Review Focus

- **Base colgada (no caída):** `/salud/` debe dar 503 en unos 3 s, no colgar al worker de
  gunicorn. Lo prueba `test_salud_base_colgada_da_503_rapido` (tarea 2).
- **Primer arranque con el volumen vacío:** `pg_isready` sin `-h` puede dar sana a `db`
  durante `initdb` (escucha solo por socket) y la primera migración falla. El healthcheck usa
  `-h 127.0.0.1`; lo prueba el arranque de humo de la tarea 3 con un volumen nuevo.
- **Zona horaria en la imagen slim:** sin datos de zonas, `America/Havana` falla al
  arrancar. Se añade la dependencia `tzdata`; lo prueba
  `test_zona_horaria_de_la_habana_disponible` (tarea 1).
- **Inicio de sesión obligatorio en el futuro (#7):** si se activa
  `LoginRequiredMiddleware`, `/salud/` no debe pedir sesión. La vista lleva
  `@login_not_required`; lo prueba `test_salud_no_pide_sesion` (tarea 2).
- **Despliegue sin `.env`:** sin variables, `DEBUG` queda apagado y falta la clave, así que
  la web se niega a arrancar con un mensaje claro en vez de arrancar insegura. Lo prueba
  `test_sin_clave_y_sin_debug_no_arranca` (tarea 1).

---

## Estructura de archivos

```text
pyproject.toml, uv.lock        dependencias y configuración de ruff y pytest
manage.py
dale/__init__.py
dale/entorno.py                lectura de variables (leer_bool, leer_lista)
dale/settings.py               toda la configuración, desde el entorno
dale/urls.py                   rutas: /salud/ y /admin/
dale/wsgi.py
salud/__init__.py, salud/apps.py
salud/views.py                 comprobar_base() y la vista salud
tests/conftest.py, tests/test_settings.py, tests/test_salud.py
Dockerfile, .dockerignore, docker/arrancar.sh
compose.yaml, .env.example
.github/workflows/ci.yml
README.md                      sección «Desarrollo»
```

Para las pruebas en local hace falta un Postgres. En este VPS, uno desechable en un puerto
libre:

```bash
docker run -d --rm --name dale-pg-pruebas -e POSTGRES_USER=dale -e POSTGRES_PASSWORD=dale \
  -e POSTGRES_DB=dale -p 127.0.0.1:55440:5432 postgres:17
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55440 POSTGRES_USER=dale POSTGRES_PASSWORD=dale \
  POSTGRES_DB=dale DJANGO_DEBUG=1 DJANGO_SECRET_KEY=pruebas
```

Al terminar: `docker stop dale-pg-pruebas`.

### Task 1: Proyecto Django configurado por entorno

**Files:**
- Create: `pyproject.toml`, `uv.lock`, `manage.py`, `dale/__init__.py`, `dale/entorno.py`,
  `dale/settings.py`, `dale/urls.py`, `dale/wsgi.py`
- Test: `tests/conftest.py`, `tests/test_settings.py`

**Interfaces:**
- Produces: `dale.entorno.leer_bool(nombre: str, defecto: bool = False) -> bool` (acepta
  `1/0`, `true/false`, `si/no`, `on/off`, sin distinguir mayúsculas; otro valor lanza
  `ImproperlyConfigured`); `dale.entorno.leer_lista(nombre: str, defecto: str = "") -> list[str]`
  (separa por comas, quita espacios y vacíos). Paquete de configuración `dale.settings`.

- [ ] **Step 1: Crear el proyecto con uv.** `pyproject.toml` con `requires-python = ">=3.12"`,
  dependencias `django>=5.2,<5.3`, `psycopg[binary]>=3.2`, `gunicorn`, `whitenoise`, `tzdata`;
  grupo `dev` con `pytest`, `pytest-django`, `ruff`. Ruff: `line-length = 100`,
  `select = ["E", "F", "I", "UP", "B", "DJ"]`. Pytest: `DJANGO_SETTINGS_MODULE = "dale.settings"`,
  `testpaths = ["tests"]`. `uv lock`.

- [ ] **Step 2: Escribir las pruebas que fallan** en `tests/test_settings.py`:

```python
def test_leer_bool_valores(monkeypatch):
    for valor, esperado in [("1", True), ("true", True), ("Si", True), ("0", False), ("no", False)]:
        monkeypatch.setenv("X_BOOL", valor)
        assert leer_bool("X_BOOL") is esperado
    monkeypatch.delenv("X_BOOL")
    assert leer_bool("X_BOOL") is False

def test_leer_bool_valor_raro(monkeypatch):
    monkeypatch.setenv("X_BOOL", "quizas")
    with pytest.raises(ImproperlyConfigured):
        leer_bool("X_BOOL")

def test_leer_lista(monkeypatch):
    monkeypatch.setenv("X_LISTA", " a.com, ,b.com ")
    assert leer_lista("X_LISTA") == ["a.com", "b.com"]

def test_sin_clave_y_sin_debug_no_arranca():
    # subproceso con un entorno sin DJANGO_SECRET_KEY ni DJANGO_DEBUG
    r = subprocess.run([sys.executable, "-c", "import django; django.setup()"],
                       env={**entorno_minimo, "DJANGO_SETTINGS_MODULE": "dale.settings"},
                       capture_output=True, text=True)
    assert r.returncode != 0
    assert "DJANGO_SECRET_KEY" in r.stderr

def test_con_debug_arranca_sin_clave():
    # mismo subproceso con DJANGO_DEBUG=1: returncode == 0

def test_zona_horaria_de_la_habana_disponible():
    assert settings.TIME_ZONE == "America/Havana"
    assert ZoneInfo("America/Havana")
    assert settings.LANGUAGE_CODE == "es"
```

`entorno_minimo` = `PATH`, `HOME` y `PYTHONPATH` con la raíz del repo; nada de `DJANGO_*`.

- [ ] **Step 3: Ejecutar y ver que fallan.** `uv run pytest tests/test_settings.py -v` →
  fallan por `ModuleNotFoundError: dale`.

- [ ] **Step 4: Implementar `dale/entorno.py` y `dale/settings.py`.** `DEBUG = leer_bool("DJANGO_DEBUG")`.
  `SECRET_KEY` de `DJANGO_SECRET_KEY`; si falta y `DEBUG` es verdadero, una clave fija de
  desarrollo con `inseguro` en el texto; si falta y `DEBUG` es falso,
  `raise ImproperlyConfigured("Falta DJANGO_SECRET_KEY (obligatoria con DJANGO_DEBUG apagado)")`.
  `ALLOWED_HOSTS = leer_lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")`;
  `CSRF_TRUSTED_ORIGINS = leer_lista("DJANGO_CSRF_TRUSTED_ORIGINS")`. Base de datos con
  `django.db.backends.postgresql` y las `POSTGRES_*` (host `db`, puerto `5432` por defecto) y
  `OPTIONS = {"connect_timeout": 3}`. Apps: admin, auth, contenttypes, sessions, messages,
  staticfiles. `STATIC_ROOT = BASE_DIR / "estaticos"`, whitenoise en `MIDDLEWARE` justo después
  de `SecurityMiddleware` y en `STORAGES`. Idioma y hora como en Global Constraints.
  `dale/urls.py` con `admin/` (la ruta de `/salud/` llega en la tarea 2). `manage.py` y
  `wsgi.py` estándar.

- [ ] **Step 5: Ejecutar y ver que pasan.** `uv run pytest tests/test_settings.py -v` → PASS.
  `uv run ruff check . && uv run ruff format --check .` → sin errores.

- [ ] **Step 6: Commit.** `feat: proyecto Django configurado por entorno (#5)`. Añade también
  `estaticos/` al `.gitignore`.

### Task 2: Comprobación de salud

**Files:**
- Create: `salud/__init__.py`, `salud/apps.py`, `salud/views.py`
- Modify: `dale/settings.py` (añadir `salud` a `INSTALLED_APPS`), `dale/urls.py`
- Test: `tests/test_salud.py`

**Interfaces:**
- Consumes: `dale.settings` (tarea 1).
- Produces: `salud.views.comprobar_base(consulta: str = "SELECT 1", espera_ms: int = 3000) -> bool`;
  vista `salud.views.salud(request) -> JsonResponse`, en la ruta `salud/` con `name="salud"`.

- [ ] **Step 1: Escribir las pruebas que fallan** en `tests/test_salud.py` (marca
  `@pytest.mark.django_db(transaction=True)` donde toque la base):

```python
def test_salud_ok(client):
    r = client.get("/salud/")
    assert r.status_code == 200
    assert r.json() == {"ok": True}

def test_salud_base_caida_da_503(client, monkeypatch):
    monkeypatch.setattr("salud.views.comprobar_base", lambda: False)
    r = client.get("/salud/")
    assert r.status_code == 503
    assert r.json() == {"ok": False}

def test_comprobar_base_con_error_devuelve_false(monkeypatch):
    # connection.cursor lanza django.db.OperationalError → comprobar_base() is False

def test_salud_base_colgada_da_503_rapido():
    inicio = time.monotonic()
    assert comprobar_base("SELECT pg_sleep(10)", espera_ms=500) is False
    assert time.monotonic() - inicio < 3

def test_salud_no_pide_sesion():
    assert getattr(salud, "login_required", True) is False
```

- [ ] **Step 2: Ejecutar y ver que fallan.** `uv run pytest tests/test_salud.py -v` → fallan
  por `ModuleNotFoundError: salud`.

- [ ] **Step 3: Implementar.** `comprobar_base`: dentro de `transaction.atomic()`, ejecutar
  `SET LOCAL statement_timeout = <espera_ms>` y después la consulta; cualquier
  `django.db.Error` → `False`. El tiempo de espera es local a esa transacción: no afecta a
  migraciones ni a otras consultas. La vista `salud` lleva `@login_not_required` (Django 5.1+)
  y solo acepta GET (`require_GET`); responde `{"ok": True}` 200 o `{"ok": False}` 503.

- [ ] **Step 4: Ejecutar y ver que pasan.** `uv run pytest -v` → todas PASS; ruff sin errores.

- [ ] **Step 5: Commit.** `feat: comprobación de salud en /salud/ (#5)`.

### Task 3: Docker Compose

**Files:**
- Create: `Dockerfile`, `.dockerignore`, `docker/arrancar.sh`, `compose.yaml`, `.env.example`

**Interfaces:**
- Consumes: `dale.wsgi:application`, ruta `/salud/` (tareas 1 y 2).
- Produces: servicios `db` y `web`; `docker compose up -d --wait` termina con los dos sanos.

- [ ] **Step 1: `Dockerfile`.** Base `python:3.12-slim`; uv copiado de
  `ghcr.io/astral-sh/uv`; `uv sync --frozen --no-dev`; usuario sin privilegios; `EXPOSE 8000`;
  `CMD ["docker/arrancar.sh"]`. `.dockerignore` excluye `.git`, `.venv`, `.env`, `docs`,
  `.worktrees`, `__pycache__`.

- [ ] **Step 2: `docker/arrancar.sh`** (`set -e`): `migrate --noinput`,
  `collectstatic --noinput`, `exec gunicorn dale.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 30`.

- [ ] **Step 3: `compose.yaml`.**
  - `db`: `postgres:17`, `env_file: .env`, volumen con nombre `datos-postgres` en
    `/var/lib/postgresql/data`, `restart: unless-stopped`, sin `ports`, healthcheck
    `pg_isready -h 127.0.0.1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"` cada 5 s, 10 reintentos.
  - `web`: `build: .`, `env_file: .env`, `depends_on: db: condition: service_healthy`,
    `ports: ["127.0.0.1:${PUERTO:-8000}:8000"]`, `restart: unless-stopped`, healthcheck con
    `python -c` y `urllib.request.urlopen("http://127.0.0.1:8000/salud/")` cada 10 s, 5
    reintentos, `start_period: 20s`.

- [ ] **Step 4: `.env.example`** con todas las variables de Global Constraints:
  `DJANGO_DEBUG=1`, `DJANGO_SECRET_KEY=desarrollo-inseguro-cambiar`,
  `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`, `POSTGRES_DB=dale`, `POSTGRES_USER=dale`,
  `POSTGRES_PASSWORD=dale`, `POSTGRES_HOST=db`, `POSTGRES_PORT=5432`, `PUERTO=8000`, cada una
  con un comentario de una línea en español.

- [ ] **Step 5: Arranque de humo con un volumen nuevo.**

```bash
cp .env.example .env && docker compose up -d --build --wait && curl -fsS http://127.0.0.1:8000/salud/
```

  Esperado: `{"ok": true}`. Después `docker compose down -v` (borra el volumen de prueba) y
  `rm .env`.

- [ ] **Step 6: Commit.** `feat: Docker Compose con web y Postgres (#5)`.

### Task 4: CI y README

**Files:**
- Create: `.github/workflows/ci.yml`
- Modify: `README.md`

- [ ] **Step 1: `ci.yml`**, en `pull_request` y en `push` a `main`, con dos trabajos:
  - `pruebas`: servicio `postgres:17` (usuario, clave y base `dale`, puerto 5432 en el
    runner, `--health-cmd pg_isready`); `astral-sh/setup-uv`; `uv lock --check`;
    `uv sync --frozen`; `uv run ruff check .`; `uv run ruff format --check .`;
    `uv run pytest` con `POSTGRES_HOST=localhost` y `DJANGO_DEBUG=1`.
  - `docker`: `cp .env.example .env`; `docker compose up -d --build --wait`;
    `curl -fsS http://127.0.0.1:8000/salud/`; si falla, `docker compose logs` antes de salir.
    (`docker compose build` va implícito en `--build`: cubre el «docker build» del spec.)

- [ ] **Step 2: Validar el YAML.** `uv run python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/ci.yml'))"`
  (o `uvx --from pyyaml`) → sin error. La CI real se comprueba al abrir el PR.

- [ ] **Step 3: README.** Cambiar el estado («Aún no hay código») por «esqueleto en marcha» y
  añadir la sección «Desarrollo»: `cp .env.example .env`, `docker compose up`, la URL
  `http://127.0.0.1:8000/salud/`, y cómo pasar las pruebas con el Postgres desechable de
  arriba y `uv run pytest`.

- [ ] **Step 4: Commit.** `ci: pruebas, linters y arranque con Docker en cada PR (#5)`.
