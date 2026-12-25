# Volcados y copias del `.env` fuera de la imagen y del repositorio: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ni un volcado de la base ni una copia del `.env` pueden acabar, por descuido, dentro de la imagen `dale-web` o en el repositorio público, y la guía de migración deja el volcado fuera del proyecto.

**Architecture:** `.gitignore` ignora volcados y toda variante del `.env`; `.dockerignore` pasa a ser una lista de lo que entra, por carpeta y por extensión. Una prueba en la orden local exporta el contexto de construcción con `FROM scratch` y lo compara con lo que sigue git; un script aparte construye la imagen real con trampas y lo llama el job `docker` del CI. La sección 8 de `docs/despliegue.md` usa `~/dale.dump`. El `Dockerfile`, Compose y el código de la web no cambian.

**Tech Stack:** Docker con BuildKit (`docker build --output type=local`), git (`check-ignore`), pytest, POSIX `sh`, GitHub Actions, ruff.

**Spec:** `docs/superpowers/specs/2026-12-25-volcados-fuera-design.md` (revisión en `docs/superpowers/specs/reviews/2026-12-25-volcados-fuera-design.review.md`).

## Global Constraints

- Trampas, las mismas en la prueba del contexto y en el script de la imagen: `dale.dump`, `copia.sql`, `.env`, `.env.bak`, `.env~`, `dale/olvidado.dump`, `dale/.env.bak`, `dale/copia.backup`, `paginas/datos.tar`, `paginas/templates/x.sql.gz`, `docker/dump.sql`, `dale/__pycache__/settings.cpython-312.pyc`.
- Lo que no va a la imagen (lista única, en `tests/test_contexto_imagen.py`): las carpetas `docs/`, `tests/`, `.github/`, `.claude/` y los ficheros `.dockerignore`, `.gitignore`, `.env.example`, `AGENTS.md`, `README.md`, `LICENSE`, `Dockerfile`, `compose.yaml`, `compose.produccion.yaml`. Todo lo demás que sigue git tiene que entrar.
- Las copias para las pruebas se hacen desde `git ls-files` con el contenido del **árbol de trabajo** (para que cuenten los cambios sin confirmar del `.dockerignore`).
- Ninguna prueba de la orden local descarga imágenes ni construye la imagen real.
- Las pruebas pasan con un Postgres desechable como el del README (`POSTGRES_*`, `DJANGO_DEBUG=1`, `DJANGO_SECRET_KEY=pruebas`); en esta máquina, el de la puerta (127.0.0.1:55433).
- Commits, comentarios y textos en castellano, como el resto del repositorio. Defecto `85be6dd5` (tarea `dd96b279`): lo cita el cuerpo del PR.

## Review Focus

- Una migración de Django futura (`paginas/migrations/0001_prueba.py`, subcarpeta nueva con `.py`) tiene que entrar en la imagen: Task 2 la añade a la copia y exige que esté en el contexto.
- Un `.pyc` de una caché local (`dale/__pycache__/…`) no debe entrar, aunque `__pycache__` ya no figure en `.dockerignore`: es una trampa más en Task 2 y Task 3.
- Si BuildKit o el daemon responden pero el `docker build` falla, la prueba **falla** y no se salta: Task 2, `subprocess.run(..., check=True)` en la exportación; el salto solo depende de `docker info` y `docker buildx version`.
- Cuando una trampa entra, el script de la imagen termina con error, dice cuál y borra igualmente la imagen de prueba y el directorio temporal: Task 3, paso en rojo con el `.dockerignore` de `origin/main`.
- `.env.example` sigue sin ignorarse en git (lo copian el README y el CI): Task 1.

---

### Task 1: git ignora volcados y copias del `.env`, y la guía los deja fuera del proyecto

**Files:**
- Modify: `.gitignore`
- Modify: `docs/despliegue.md` (secciones 3 y 8)
- Create: `tests/test_ignorados.py`

**Interfaces:**
- Consumes: nada.
- Produces: nada que usen otras tareas.

- [ ] **Step 1: Escribir la prueba**

```python
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="hace falta git")

IGNORADOS = (
    "dale.dump",
    "copia.sql",
    "copia.sql.gz",
    ".env",
    ".env.bak",
    ".env~",
    "dale/.env.bak",
    "dale/olvidado.dump",
)


def _ignorado(ruta: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", ruta], cwd=RAIZ)
    assert r.returncode in (0, 1), r
    return r.returncode == 0


@pytest.mark.parametrize("ruta", IGNORADOS)
def test_git_ignora_volcados_y_copias_del_env(ruta):
    assert _ignorado(ruta)


def test_git_no_ignora_env_example():
    assert not _ignorado(".env.example")
```

(`--no-index` para que cuenten solo los patrones, también con `.env.example`, que sí sigue git.)

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_ignorados.py -q`
Expected: fallan `dale.dump`, `copia.sql`, `copia.sql.gz`, `.env~` y `dale/olvidado.dump`; pasan `.env`, `.env.bak`, `dale/.env.bak` y `.env.example`.

- [ ] **Step 3: Cambiar `.gitignore`**

Sustituir las líneas `.env` y `.env.*` por `.env*` y mantener `!.env.example` justo después. Añadir, con el comentario `# Volcados de la base: nunca en el repositorio (es público)`, las líneas `*.dump`, `*.sql` y `*.sql.gz`.

- [ ] **Step 4: Cambiar `docs/despliegue.md`**

- Sección 8, antes de «En el servidor viejo»: una frase que diga que el volcado y cualquier copia del `.env` van siempre fuera de `/srv/apps/dale`, porque todo lo que hay en esa carpeta es candidato a entrar en git o en la imagen.
- El `pg_dump` escribe en `~/dale.dump` (el `(umask 077 && …)` se mantiene).
- La frase del `scp` pasa a `scp ~/dale.dump <servidor-nuevo>:` y, en el servidor nuevo, `chmod 600 ~/dale.dump` y `ls -l ~/dale.dump` (`-rw-------`).
- Paso 3: `pg_restore … < ~/dale.dump`. Paso 6: `rm ~/dale.dump` en los dos servidores.
- Sección 3, junto a «El `.env` no se sube nunca a git»: una copia del `.env` antes de editarlo se hace fuera del proyecto, `(umask 077 && cp .env ~/dale.env.bak)`.
- Comprobar que no queda ningún `dale.dump` sin `~/`: `grep -n "dale.dump" docs/despliegue.md` solo muestra `~/dale.dump`.

- [ ] **Step 5: Comprobar que pasa**

Run: `uv run pytest tests/test_ignorados.py -q && uv run ruff check . && uv run ruff format --check .`
Expected: 9 pruebas pasan; ruff sin avisos.

- [ ] **Step 6: Commit**

```bash
git add -- .gitignore docs/despliegue.md tests/test_ignorados.py
git commit -m "fix: git ignora volcados y copias del .env, y la migración deja el volcado fuera del proyecto (#21)" -- .gitignore docs/despliegue.md tests/test_ignorados.py
```

---

### Task 2: `.dockerignore` como lista de lo que entra, con su prueba del contexto

**Files:**
- Modify: `.dockerignore`
- Create: `tests/test_contexto_imagen.py`

**Interfaces:**
- Consumes: nada.
- Produces: `TRAMPAS: tuple[str, ...]` en `tests/test_contexto_imagen.py`, con los valores de Global Constraints. Task 3 repite la misma lista en el script de shell (no puede importarla); si cambia una, cambia la otra.

- [ ] **Step 1: Escribir la prueba**

```python
RAIZ = Path(__file__).resolve().parent.parent

TRAMPAS = ...  # las de Global Constraints
ENTRAN_AUNQUE_SEAN_NUEVOS = ("paginas/migrations/0001_prueba.py",)
FUERA_DE_LA_IMAGEN = (
    "docs/",
    "tests/",
    ".github/",
    ".claude/",
    ".dockerignore",
    ".gitignore",
    ".env.example",
    "AGENTS.md",
    "README.md",
    "LICENSE",
    "Dockerfile",
    "compose.yaml",
    "compose.produccion.yaml",
)

pytestmark = pytest.mark.skipif(
    not (_responde("docker", "info") and _responde("docker", "buildx", "version")),
    reason="hace falta el daemon de docker con BuildKit",
)


@pytest.fixture(scope="module")
def contexto(tmp_path_factory) -> set[str]:
    """Rutas (POSIX, relativas) que Docker recibe al construir una copia con trampas."""


def _seguidos() -> list[str]:
    """`git ls-files` de RAIZ."""


def test_ninguna_trampa_entra_en_la_imagen(contexto):
    assert contexto.isdisjoint(TRAMPAS)


def test_entra_justo_lo_que_sigue_git_salvo_lo_que_no_va(contexto):
    esperados = {f for f in _seguidos() if not f.startswith(FUERA_DE_LA_IMAGEN)}
    assert contexto == esperados | set(ENTRAN_AUNQUE_SEAN_NUEVOS)
```

- `_responde(*orden) -> bool`: `True` si la orden existe y devuelve 0 (salida capturada); `False` si devuelve otro código o lanza `FileNotFoundError`.
- `contexto`: copia los ficheros de `_seguidos()` desde el árbol de trabajo a un directorio de `tmp_path_factory`, conservando las carpetas; crea vacíos los de `TRAMPAS` y `ENTRAN_AUNQUE_SEAN_NUEVOS` (con sus carpetas); ejecuta `docker build -q -f - --output type=local,dest=<salida> <copia>` con `input="FROM scratch\nCOPY . /\n"` y `check=True`, y devuelve las rutas de los ficheros de `<salida>` relativas a ella.

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_contexto_imagen.py -q`
Expected: fallan las dos pruebas (con el `.dockerignore` actual entran `dale.dump`, `copia.sql`, `.env.bak` y otras trampas, y también `.github/` y `tests/`). Si sale `skipped`, el daemon o BuildKit no responden: arreglarlo antes de seguir, porque esta tarea no se puede dar por buena saltada.

- [ ] **Step 3: Escribir `.dockerignore`**

El contenido del apartado «`.dockerignore`» del spec, con su comentario de cabecera: `*`; las excepciones `!manage.py`, `!pyproject.toml`, `!uv.lock`, `!.python-version`, `!docker/*.sh`, `!dale/**/*.py`, `!paginas/**/*.py`, `!salud/**/*.py`, `!paginas/templates/**/*.html`; y al final `**/.env*`.

- [ ] **Step 4: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan, ninguna de `test_contexto_imagen.py` saltada; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
git add -- .dockerignore tests/test_contexto_imagen.py
git commit -m "fix: la imagen solo recibe el código de la web, nunca volcados ni copias del .env (#21)" -- .dockerignore tests/test_contexto_imagen.py
```

---

### Task 3: comprobación con la imagen real, en el CI y en local

**Files:**
- Create: `tests/comprobar_imagen.sh` (ejecutable)
- Modify: `.github/workflows/ci.yml` (job `docker`)

**Interfaces:**
- Consumes: el `.dockerignore` de Task 2 y la lista de trampas de Global Constraints (copiada, no importada).
- Produces: `sh tests/comprobar_imagen.sh`, sin argumentos, ejecutable desde cualquier carpeta del repositorio; sale con 0 si ninguna trampa entra y `manage.py check` va bien, y con distinto de 0 en otro caso.

- [ ] **Step 1: Escribir el script**

POSIX `sh` con `set -eu` y una línea de comentario con su propósito. Comportamiento:
- La raíz es `git -C "$(dirname "$0")" rev-parse --show-toplevel`.
- Copia `git ls-files` (árbol de trabajo) a un `mktemp -d` y crea vacías las trampas de Global Constraints.
- `trap` en `EXIT` que borra el directorio temporal y la imagen `dale-web:comprobacion` (`docker image rm -f`, sin fallar si no existe).
- `docker build -q -t dale-web:comprobacion <copia>`.
- `docker run --rm --entrypoint sh dale-web:comprobacion -c …` que recorre las trampas y, si alguna existe bajo `/app`, escribe `Entró en la imagen: <ruta>` y sale con 1.
- `docker run --rm --env-file <raíz>/.env.example dale-web:comprobacion python manage.py check`.
- Última línea: `<n> trampas fuera de la imagen; manage.py check sin errores`, con `n` contado por el propio script.

- [ ] **Step 2: Comprobar que falla con el `.dockerignore` viejo y limpia al fallar**

Run:
```bash
git show origin/main:.dockerignore > .dockerignore && sh tests/comprobar_imagen.sh; echo "salida $?"; git checkout -- .dockerignore && docker image ls -q dale-web:comprobacion | wc -l
```
Expected: `Entró en la imagen: dale.dump` (u otra trampa), `salida 1`, y `0` imágenes `dale-web:comprobacion` al final. `git status --short .dockerignore` no muestra cambios.

- [ ] **Step 3: Comprobar que pasa con el `.dockerignore` nuevo**

Run: `sh tests/comprobar_imagen.sh`
Expected: termina con `12 trampas fuera de la imagen; manage.py check sin errores` y código 0. Guardar la salida: va en el cuerpo del PR (Actions no corre en esta cuenta).

- [ ] **Step 4: Llamarlo desde el job `docker` del CI**

En `.github/workflows/ci.yml`, job `docker`, justo después de `actions/checkout@v4`, un paso `name: Volcados y copias del .env fuera de la imagen` con `run: sh tests/comprobar_imagen.sh`. Los pasos de compose y el arranque de humo no cambian.

- [ ] **Step 5: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run --with pyyaml python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`
Expected: todas las pruebas pasan; ruff sin avisos; el YAML del CI se lee sin error.

- [ ] **Step 6: Commit**

```bash
chmod +x tests/comprobar_imagen.sh
git add -- tests/comprobar_imagen.sh .github/workflows/ci.yml
git commit -m "test: comprobar con la imagen real que no entran volcados ni copias del .env (#21)" -- tests/comprobar_imagen.sh .github/workflows/ci.yml
```
