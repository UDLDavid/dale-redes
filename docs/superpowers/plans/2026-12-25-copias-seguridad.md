# Copias de seguridad periódicas de la base: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cada día queda, sin que nadie se acuerde, una copia de la base y del `.env` en `/srv/copias/dale/` con permisos restringidos y retención, y otra cifrada con restic fuera del servidor; la restauración está escrita y se prueba con una copia y una restauración reales sobre un stack desechable.

**Architecture:** Scripts POSIX `sh` en una carpeta nueva `servidor/` (fuera de la imagen): `copia-base.sh` (volcado con `pg_dump` dentro de `db`, copia del `.env`, validación, cerrojo, retención local y subida con restic), `ensayar-restauracion.sh` (restaura en un Postgres desechable y compara), `instalar-copias.sh` y las unidades de systemd. Pruebas en dos niveles: `tests/test_copias.py` en la orden local con `docker` y `restic` falsos, y `tests/comprobar_copia.sh` con un stack de compose propio, que llama el job `docker` del CI. La web, el `Dockerfile` y Compose no cambian.

**Tech Stack:** POSIX `sh`, `flock` (util-linux), Docker Compose, Postgres 17 (`pg_dump`, `pg_restore`, `psql`), restic, systemd, pytest, GitHub Actions, ruff.

**Spec:** `docs/superpowers/specs/2026-12-25-copias-seguridad-design.md` (revisión en `docs/superpowers/specs/reviews/2026-12-25-copias-seguridad-design.review.md`).

## Global Constraints

- Configuración: fichero `KEY=valor` en `${DALE_COPIAS_CONF:-/etc/dale-copias.conf}`, cargado con `set -a; . fichero; set +a` si existe; lo que fija manda sobre el entorno. **Toda prueba apunta `DALE_COPIAS_CONF` a un fichero suyo.**
- Variables y valores por defecto: `DALE_DIR` = carpeta padre del script; `COPIAS_DIR=/srv/copias/dale`; `RETENCION_LOCAL=7`; `RESTIC_REPOSITORY` vacío; `RESTIC_RETENCION` = `--keep-daily 7 --keep-weekly 5 --keep-monthly 12` solo si **no está definida** (`${RESTIC_RETENCION-…}`; definida y vacía = no hay `forget`); `COPIA_ESPERA_CERROJO=900` (segundos de `flock -w`).
- Sello: `date -u +%Y%m%d-%H%M%S`. Copia completa: `COPIAS_DIR/<sello>/` con `dale.dump` y `dale.env`; en curso: `COPIAS_DIR/<sello>.parcial/`. Cerrojo: `COPIAS_DIR/.cerrojo`. Carpetas `700`, ficheros `600` (`umask 077`).
- restic: `backup --host dale --tag dale <sello>` lanzado desde `COPIAS_DIR`; `forget --tag dale --group-by host,tags --prune $RESTIC_RETENCION`; ensayo remoto: `check` y `restore latest --host dale --tag dale`.
- Códigos de salida de `copia-base.sh`: `0` copia local y remota hechas; `3` copia local hecha y falta `RESTIC_REPOSITORY`; `2` error de uso; otro distinto de 0 en cualquier otro fallo.
- Imagen del Postgres desechable: `IMAGEN_POSTGRES=${IMAGEN_POSTGRES:-postgres:17}`, la misma que `db` en `compose.yaml`.
- Plantillas de las unidades con los marcadores `@USUARIO@` y `@DALE_DIR@`.
- Nada escribe dentro de `DALE_DIR`; ninguna prueba ni paso toca la base de producción ni `/etc/dale-copias.conf`.
- Las pruebas pasan con un Postgres desechable como el del README (`POSTGRES_*`, `DJANGO_DEBUG=1`, `DJANGO_SECRET_KEY=pruebas`); en esta máquina, el de la puerta (127.0.0.1:55433, contenedor `dale-tanda-pg`).
- Commits, comentarios, mensajes de los scripts y textos en castellano, como el resto del repositorio. No hay defecto de delfoss que citar; el PR menciona #27 y #28 y lleva `Closes #19`.

## Review Focus

- Una copia a mano mientras corre la del temporizador: la segunda espera al cerrojo y, si se agota, termina con error sin borrar la `.parcial` de la primera. Task 1, `test_cerrojo_tomado_no_toca_nada`.
- Un `pg_dump` que falla a mitad o sale vacío no puede dejar una copia «completa» ni disparar la retención (si no, siete fallos seguidos borrarían todas las buenas). Task 1, `test_volcado_que_falla…` y `test_volcado_vacio…`.
- Un destino sin borrado (`RESTIC_RETENCION=` vacía) no debe llamar a `forget` ni dejar la unidad en `failed` cada noche. Task 2, `test_retencion_vacia_no_llama_a_forget`.
- Ejecutar `tests/comprobar_copia.sh` en el VPS, donde corre la base de producción: el script solo habla con el `db` de su propio proyecto de compose. Task 3, paso de la salvaguarda y comprobación de que el contenedor de producción sigue igual.
- Un texto con comillas, saltos de línea, `NULL`, `json` y `bytea` tiene que salir igual tras volcar y restaurar, y la huella no puede depender del orden físico de las filas. Task 3, datos de `comprobar_copia.sh` y `--estricto`.

---

### Task 1: `servidor/copia-base.sh`, copia local con cerrojo y retención

**Files:**
- Create: `servidor/copia-base.sh` (ejecutable)
- Create: `tests/test_copias.py`
- Modify: `tests/test_contexto_imagen.py` (añadir `"servidor/"` a `FUERA_DE_LA_IMAGEN`)

**Interfaces:**
- Consumes: nada.
- Produces: `servidor/copia-base.sh [iniciar]` con los códigos de Global Constraints; en `tests/test_copias.py`, los ayudantes `falsos(tmp_path) -> Path` (carpeta `bin` con `docker` y `restic` falsos) y `ejecutar(tmp_path, *args, conf: dict[str, str], docker: str = "ok", restic: str = "ok") -> subprocess.CompletedProcess` que Task 2 y Task 4 reutilizan.

- [ ] **Step 1: Escribir los falsos y las pruebas**

Los falsos son scripts `sh` que `falsos()` escribe en `tmp_path/bin` y que anotan cada llamada, una línea con su nombre delante (`docker $*`, `restic $*`), en `tmp_path/llamadas.log`:
- `docker`: con `FALSO_DOCKER=ok`, si los argumentos contienen `pg_dump` escribe `VOLCADO-FALSO` en la salida; si contienen `pg_restore` lee la entrada y sale con 0 si no está vacía. Con `falla` sale con 1 en la llamada de `pg_dump`; con `vacio`, `pg_dump` no escribe nada.
- `restic`: sale con 0, o con 1 si `FALSO_RESTIC=falla`.

`ejecutar()` crea `tmp_path/dale/.env` (si no existe) con una línea conocida, escribe `conf` en `tmp_path/copias.conf` (siempre con `DALE_DIR=tmp_path/dale` y `COPIAS_DIR=tmp_path/copias` salvo que `conf` los cambie) y lanza `sh servidor/copia-base.sh *args` con `PATH=<bin>:$PATH`, `DALE_COPIAS_CONF`, `FALSO_DOCKER`, `FALSO_RESTIC` y `FALSO_LOG`.

```python
pytestmark = pytest.mark.skipif(shutil.which("flock") is None, reason="hace falta flock")

SELLO = re.compile(r"^\d{8}-\d{6}$")

def _copias(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir() if SELLO.match(p.name))

def test_copia_correcta_deja_carpeta_700_y_ficheros_600(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    copias = tmp_path / "copias"
    (sello,) = _copias(copias)
    c = copias / sello
    assert stat.S_IMODE(c.stat().st_mode) == 0o700
    for f in ("dale.dump", "dale.env"):
        assert stat.S_IMODE((c / f).stat().st_mode) == 0o600
    assert (c / "dale.dump").read_text().strip() == "VOLCADO-FALSO"
    assert (c / "dale.env").read_bytes() == (tmp_path / "dale/.env").read_bytes()
    assert not list(copias.glob("*.parcial"))

def test_retencion_local_guarda_las_7_mas_recientes(tmp_path):
    # 9 copias antiguas (20200101-000000 … 20200109-000000), una carpeta "otra" y una .parcial vieja
    ...
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0
    quedan = _copias(tmp_path / "copias")
    assert len(quedan) == 7 and quedan[:6] == [f"2020010{i}-000000" for i in range(4, 10)]
    assert (tmp_path / "copias/otra").is_dir()
    assert not list((tmp_path / "copias").glob("*.parcial"))

@pytest.mark.parametrize("modo", ["falla", "vacio"])
def test_volcado_que_falla_o_sale_vacio_no_deja_copia_ni_borra(tmp_path, modo):
    # 9 copias antiguas como arriba
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"}, docker=modo)
    assert r.returncode not in (0, 3)
    assert len(_copias(tmp_path / "copias")) == 9
    assert not list((tmp_path / "copias").glob("*.parcial"))
    assert "restic" not in (tmp_path / "llamadas.log").read_text()

def test_cerrojo_tomado_no_toca_nada(tmp_path):
    # crea copias/ con una .parcial "20991231-000000.parcial" y toma copias/.cerrojo con
    # `flock copias/.cerrojo sleep 30` en un Popen; espera a que el cerrojo esté tomado
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo", "COPIA_ESPERA_CERROJO": "1"})
    assert r.returncode not in (0, 3)
    assert "otra copia" in (r.stdout + r.stderr)
    assert (tmp_path / "copias/20991231-000000.parcial").is_dir()
    assert _copias(tmp_path / "copias") == []

def test_sin_env_termina_con_error(tmp_path): ...  # DALE_DIR sin .env: código ≠ 0, la salida nombra .env

def test_no_escribe_en_dale_dir(tmp_path): ...     # tras una copia, DALE_DIR solo contiene .env
```

Añadir `"servidor/"` a `FUERA_DE_LA_IMAGEN` en `tests/test_contexto_imagen.py`.

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_copias.py -q`
Expected: todas fallan (no existe `servidor/copia-base.sh`).

- [ ] **Step 3: Escribir `servidor/copia-base.sh`**

Pasos 1 a 8 y 10 del spec (el paso 9, restic, en Task 2; mientras tanto, con `RESTIC_REPOSITORY` definido el script termina en 0 tras la retención). Detalles que no da el spec:
- Cerrojo con descriptor: `exec 9>"$COPIAS_DIR/.cerrojo"` y `flock -w "$COPIA_ESPERA_CERROJO" 9 || { echo "otra copia sigue en marcha" >&2; exit 1; }`.
- `trap` que borra `"$COPIAS_DIR/$SELLO.parcial"` si existe al salir con error; se desactiva tras el `mv` del paso 7.
- Vacío: `[ -s …/dale.dump ]`. Validación: `docker compose exec -T db pg_restore --list < …/dale.dump >/dev/null`.
- Retención: `ls` de nombres que casan con `[0-9]{8}-[0-9]{6}` (con `grep -E '^[0-9]{8}-[0-9]{6}$'`), `sort -r`, borrar a partir del `RETENCION_LOCAL + 1`.
- Mensajes de error a la salida de errores, en castellano, nombrando lo que falta.

- [ ] **Step 4: Comprobar que pasa**

Run: `uv run pytest tests/test_copias.py tests/test_contexto_imagen.py -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas pasan; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
chmod +x servidor/copia-base.sh
git add -- servidor/copia-base.sh tests/test_copias.py tests/test_contexto_imagen.py
git commit -m "feat: copia local de la base y del .env con cerrojo y retención (#19)" -- servidor/copia-base.sh tests/test_copias.py tests/test_contexto_imagen.py
```

---

### Task 2: subida con restic y `iniciar`

**Files:**
- Modify: `servidor/copia-base.sh`
- Modify: `tests/test_copias.py`

**Interfaces:**
- Consumes: `ejecutar()` y los falsos de Task 1.
- Produces: el paso 9 del spec y el argumento `iniciar`, con los códigos de Global Constraints.

- [ ] **Step 1: Escribir las pruebas**

```python
def _restic(tmp_path) -> list[str]:
    return [l for l in (tmp_path / "llamadas.log").read_text().splitlines() if l.startswith("restic ")]

def test_sin_destino_copia_local_y_codigo_3(tmp_path):
    r = ejecutar(tmp_path, conf={})
    assert r.returncode == 3
    assert "RESTIC_REPOSITORY" in r.stdout + r.stderr
    assert len(_copias(tmp_path / "copias")) == 1 and _restic(tmp_path) == []

def test_con_destino_sube_y_aplica_retencion(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0
    (sello,) = _copias(tmp_path / "copias")
    backup, forget = _restic(tmp_path)
    assert backup == f"restic backup --host dale --tag dale {sello}"
    assert forget == ("restic forget --tag dale --group-by host,tags --prune "
                      "--keep-daily 7 --keep-weekly 5 --keep-monthly 12")

def test_retencion_vacia_no_llama_a_forget(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo", "RESTIC_RETENCION": ""})
    assert r.returncode == 0
    assert [l.split()[1] for l in _restic(tmp_path)] == ["backup"]

def test_restic_que_falla_da_error_y_conserva_la_copia(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"}, restic="falla")
    assert r.returncode not in (0, 3)
    assert len(_copias(tmp_path / "copias")) == 1

def test_iniciar_llama_a_restic_init(tmp_path):
    r = ejecutar(tmp_path, "iniciar", conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0 and _restic(tmp_path) == ["restic init"]
    assert not (tmp_path / "copias").exists() or _copias(tmp_path / "copias") == []

def test_argumento_desconocido_es_error_de_uso(tmp_path):
    assert ejecutar(tmp_path, "otra", conf={}).returncode == 2
```

El falso de restic tiene que ver el directorio de trabajo: añadir a `falsos()` que anote también `pwd` en `tmp_path/restic.pwd` y comprobar en `test_con_destino…` que es `tmp_path/copias`.

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_copias.py -q`
Expected: fallan las seis nuevas; las de Task 1 siguen pasando.

- [ ] **Step 3: Implementar el paso 9 y `iniciar`**

`RESTIC_RETENCION` con `${RESTIC_RETENCION-…}` (sin `:`) y sin comillas al pasarla a `forget`, para que se parta en argumentos. `iniciar` termina tras `restic init` sin crear copias; si falta `RESTIC_REPOSITORY`, error. El resumen del paso 10 dice si subió y si aplicó la retención.

- [ ] **Step 4: Comprobar que pasa**

Run: `uv run pytest tests/test_copias.py -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas pasan; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
git add -- servidor/copia-base.sh tests/test_copias.py
git commit -m "feat: copia cifrada con restic fuera del servidor, con retención (#19)" -- servidor/copia-base.sh tests/test_copias.py
```

---

### Task 3: ensayo de restauración y prueba real en el CI

**Files:**
- Create: `servidor/ensayar-restauracion.sh` (ejecutable)
- Create: `tests/comprobar_copia.sh` (ejecutable)
- Modify: `tests/test_copias.py`
- Modify: `.github/workflows/ci.yml` (job `docker`)

**Interfaces:**
- Consumes: `servidor/copia-base.sh` de Tasks 1 y 2; `ejecutar()`/`falsos()` para las pruebas de uso.
- Produces: `servidor/ensayar-restauracion.sh [--estricto] [--remoto | <carpeta de copia o fichero .dump>]`: 0 si restaura y compara bien según el modo, 2 en error de uso, otro distinto de 0 si falla; `sh tests/comprobar_copia.sh`, sin argumentos, desde cualquier carpeta del repositorio.

- [ ] **Step 1: Escribir `tests/comprobar_copia.sh`** (la prueba que falla)

POSIX `sh`, `set -eu`, comentario de propósito. Sigue los puntos 1 a 6 de «Con un stack real y desechable» del spec. Concreciones:
- Copia como `tests/comprobar_imagen.sh` (`git ls-files` del árbol de trabajo a `mktemp -d`); `cp .env.example .env` dentro de la copia.
- `export COMPOSE_PROJECT_NAME=dale-comprobar-copia-$$`; `docker compose up -d --wait db` dentro de la copia.
- Salvaguarda: `docker compose ps -q db` no vacío y `docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}'` de ese id igual a `$COMPOSE_PROJECT_NAME`; `DALE_DIR` en la configuración temporal es la copia. Si no, `exit 1` antes de escribir nada.
- Datos con `docker compose exec -T db psql -v ON_ERROR_STOP=1 -U dale dale`: tabla `prueba_texto(id serial, t text, j json, b bytea, f timestamptz)` con filas que incluyen `'comilla '' y salto\nde línea'`, `NULL` en cada columna y un `bytea` no ASCII; tabla `prueba_numeros` con 1000 filas de `generate_series`.
- Configuración temporal: `DALE_DIR`, `COPIAS_DIR=<tmp>/copias`, `RESTIC_REPOSITORY=<tmp>/repo`, `RESTIC_PASSWORD` de `openssl rand -hex 16`; `servidor/copia-base.sh iniciar` y luego una copia; comprobar `700`/`600` con `stat -c %a`, `restic snapshots --json` con una instantánea; segunda copia con `RESTIC_RETENCION=--keep-last 1` (`sleep 1` antes, para otro sello) y una sola instantánea.
- `servidor/ensayar-restauracion.sh --estricto` y `--estricto --remoto`.
- Comprobar al final que el contenedor `dale-db-1`, si existe, tiene el mismo `StartedAt` que al principio (no se reinició ni se tocó).
- `trap` en `EXIT`: `docker compose down -v` del proyecto y `rm -rf` del temporal.
- Última línea: `<n> comprobaciones: copia local, remota y dos restauraciones iguales`, con `n` contado.

Pruebas de uso en `tests/test_copias.py` (con los falsos, sin Docker):

```python
def test_ensayo_remoto_y_ruta_a_la_vez_es_error_de_uso(tmp_path):
    assert ensayar(tmp_path, "--remoto", "x.dump").returncode == 2

def test_ensayo_sin_copias_locales_da_error(tmp_path):
    r = ensayar(tmp_path)  # COPIAS_DIR vacío
    assert r.returncode not in (0, 2) and "copia" in r.stdout + r.stderr

def test_imagen_del_ensayo_es_la_de_db():
    imagen = re.search(r"^\s+image:\s*(postgres:\S+)", (RAIZ / "compose.yaml").read_text(), re.M)[1]
    assert f"IMAGEN_POSTGRES:-{imagen}}}" in (RAIZ / "servidor/ensayar-restauracion.sh").read_text()
```

`ensayar(tmp_path, *args)` es como `ejecutar()` pero lanza `servidor/ensayar-restauracion.sh`.

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_copias.py -q; sh tests/comprobar_copia.sh; echo "salida $?"; docker ps -a --filter name=dale-comprobar-copia -q | wc -l`
Expected: fallan las tres pruebas nuevas; el script termina con `salida` distinta de 0 al no encontrar `servidor/ensayar-restauracion.sh`, y `0` contenedores de prueba al final (el `trap` limpió). restic tiene que estar en el `PATH`: si no lo está, bajar el binario de la última versión de restic a una carpeta temporal y añadirla al `PATH` solo para esta orden.

- [ ] **Step 3: Escribir `servidor/ensayar-restauracion.sh`**

Lo que dice el apartado del spec. Concreciones:
- Origen: sin argumento, la carpeta de sello más reciente de `COPIAS_DIR`; con `--remoto`, `restic check` y `restic restore latest --host dale --tag dale --target "$COPIAS_DIR/ensayo.$$"` (`700`), y `dale.dump`/`dale.env` se buscan con `find` dentro; con una ruta, la carpeta (que tiene `dale.dump`) o el fichero.
- Contenedor: `docker run -d --rm --name dale-ensayo-$$ -e POSTGRES_PASSWORD=<openssl rand -hex 16> -e POSTGRES_USER=dale -e POSTGRES_DB=ensayo "$IMAGEN_POSTGRES"`; espera con `pg_isready -h 127.0.0.1` hasta 60 s; `docker exec -i … pg_restore --no-owner --no-privileges --exit-on-error -U dale -d ensayo < dale.dump`.
- Tablas: `select tablename from pg_tables where schemaname='public' order by 1` en las dos bases; recuento con `select count(*)`; con `--estricto`, huella `select md5(coalesce(string_agg(t::text, E'\n' order by t::text), '')) from <tabla> t`.
- La base en marcha se lee con `docker compose exec -T db psql -At -U "$POSTGRES_USER" -d "$POSTGRES_DB"` desde `DALE_DIR` (las variables, dentro de `sh -c` en el contenedor, como en `copia-base.sh`).
- `trap` en `EXIT` que para el contenedor y borra la carpeta de ensayo remoto.

- [ ] **Step 4: Llamarlo desde el CI**

En `.github/workflows/ci.yml`, job `docker`, después del paso `Volcados y copias del .env fuera de la imagen`: un paso `name: Instalar restic` con `run: sudo apt-get update && sudo apt-get install -y restic` y otro `name: Copia y restauración de la base` con `run: sh tests/comprobar_copia.sh`.

- [ ] **Step 5: Comprobar que pasa**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && sh tests/comprobar_copia.sh && docker ps -a --filter name=dale-comprobar-copia -q | wc -l`
Expected: todas las pruebas pasan; ruff sin avisos; el script termina con su línea de recuento y código 0; `0` contenedores de prueba. **Guardar la salida del script: va en el cuerpo del PR** (Actions no corre en esta cuenta).

- [ ] **Step 6: Commit**

```bash
chmod +x servidor/ensayar-restauracion.sh tests/comprobar_copia.sh
git add -- servidor/ensayar-restauracion.sh tests/comprobar_copia.sh tests/test_copias.py .github/workflows/ci.yml
git commit -m "feat: ensayo de restauración y prueba real de copia y restauración (#19)" -- servidor/ensayar-restauracion.sh tests/comprobar_copia.sh tests/test_copias.py .github/workflows/ci.yml
```

---

### Task 4: temporizador, configuración de ejemplo e instalador

**Files:**
- Create: `servidor/dale-copia.service`, `servidor/dale-copia.timer`, `servidor/copias.conf.ejemplo`
- Create: `servidor/instalar-copias.sh` (ejecutable)
- Modify: `tests/test_copias.py`

**Interfaces:**
- Consumes: `servidor/copia-base.sh`.
- Produces: las plantillas con `@USUARIO@` y `@DALE_DIR@`; `sudo servidor/instalar-copias.sh`, sin argumentos.

- [ ] **Step 1: Escribir las pruebas**

```python
def test_temporizador_diario_y_persistente():
    t = (RAIZ / "servidor/dale-copia.timer").read_text()
    assert "OnCalendar=*-*-* 03:30:00" in t and "Persistent=true" in t
    assert "RandomizedDelaySec=15min" in t

def test_servicio_ejecuta_la_copia_como_el_usuario():
    s = (RAIZ / "servidor/dale-copia.service").read_text()
    assert "Type=oneshot" in s and "User=@USUARIO@" in s
    assert "ExecStart=@DALE_DIR@/servidor/copia-base.sh" in s
    assert "Nice=" not in s and "IOScheduling" not in s

def test_ejemplo_de_configuracion_sin_secretos():
    c = (RAIZ / "servidor/copias.conf.ejemplo").read_text()
    assert re.search(r"^RESTIC_PASSWORD=$", c, re.M) and re.search(r"^RESTIC_REPOSITORY=$", c, re.M)

def test_instalador_sin_root_se_niega():
    if os.geteuid() == 0:
        pytest.skip("se ejecuta como root")
    r = subprocess.run(["sh", str(RAIZ / "servidor/instalar-copias.sh")], capture_output=True, text=True)
    assert r.returncode != 0 and "sudo" in r.stdout + r.stderr
```

- [ ] **Step 2: Comprobar que falla**

Run: `uv run pytest tests/test_copias.py -q`
Expected: fallan las cuatro nuevas.

- [ ] **Step 3: Escribir las unidades, el ejemplo y el instalador**

- Unidades: lo del apartado «Temporizador e instalación» del spec; la `.service` con `Description=` y la `.timer` con `[Install] WantedBy=timers.target`.
- `copias.conf.ejemplo`: una línea comentada por variable de la tabla del spec, con `RESTIC_REPOSITORY=` y `RESTIC_PASSWORD=` vacías y ejemplos comentados de SFTP (`sftp:usuario@host:/ruta/dale`) y S3/B2 (con sus `AWS_*`/`B2_*`), y de `RESTIC_RETENCION=` para un destino sin borrado.
- `instalar-copias.sh`: los puntos del spec, en orden: root (`id -u` = 0, si no «hace falta sudo») y `SUDO_USER` no vacío ni `root`; `install -d -m 700 -o "$SUDO_USER" -g "$(id -gn "$SUDO_USER")"` de `/srv/copias/dale`; la configuración solo si no existe (`install -m 600 -o … ejemplo /etc/dale-copias.conf` y `sed -i "s|^RESTIC_PASSWORD=.*|RESTIC_PASSWORD=$(openssl rand -hex 32)|"`, sin `echo` ni `set -x`); las unidades con `sed "s|@USUARIO@|…|; s|@DALE_DIR@|…|"` a `/etc/systemd/system/`, `systemctl daemon-reload` y `systemctl enable --now dale-copia.timer`; aviso si falta `restic`; resumen final que dice si la configuración se creó o ya existía. Escrito para poder repetirse sin cambiar nada más.

- [ ] **Step 4: Comprobar que pasa**

Run:
```bash
uv run pytest tests/test_copias.py -q && uv run ruff check . && uv run ruff format --check .
d=$(mktemp -d) && for u in dale-copia.service dale-copia.timer; do sed 's|@USUARIO@|nobody|; s|@DALE_DIR@|/srv/apps/dale|' "servidor/$u" > "$d/$u"; done && systemd-analyze verify --man=no "$d/dale-copia.service" "$d/dale-copia.timer"; rm -rf "$d"
```
Expected: todas pasan; ruff sin avisos; `systemd-analyze` solo avisa de que `/srv/apps/dale/servidor/copia-base.sh` no existe en esta máquina (ningún error de sintaxis de las unidades).

- [ ] **Step 5: Commit**

```bash
chmod +x servidor/instalar-copias.sh
git add -- servidor/dale-copia.service servidor/dale-copia.timer servidor/copias.conf.ejemplo servidor/instalar-copias.sh tests/test_copias.py
git commit -m "feat: temporizador de systemd e instalador de las copias (#19)" -- servidor/dale-copia.service servidor/dale-copia.timer servidor/copias.conf.ejemplo servidor/instalar-copias.sh tests/test_copias.py
```

---

### Task 5: guía de despliegue

**Files:**
- Modify: `docs/despliegue.md`

**Interfaces:**
- Consumes: los nombres, órdenes y valores de Tasks 1 a 4.
- Produces: nada que usen otras tareas.

- [ ] **Step 1: Escribir la sección «Copias de seguridad»** (tras 7b, como sección `7c`)

Lo que enumera el apartado «`docs/despliegue.md`» del spec, en ese orden: qué se copia y retención; instalación (incluido `iniciar` solo con un repositorio nuevo); guardar la contraseña fuera del servidor; destino sin borrado; cómo ver que funciona; restaurar en producción; ensayo trimestral con `--remoto` y un ejemplo de su salida tomado de la ejecución de `tests/comprobar_copia.sh` (sin datos ni secretos).

- [ ] **Step 2: Ampliar la sección 8**

Un apartado «Partir de la copia de fuera (o el servidor se perdió)»: instalar restic; crear `/etc/dale-copias.conf` a mano (`(umask 077 && cp servidor/copias.conf.ejemplo /etc/dale-copias.conf)` con `sudo` y `chown`) con la `RESTIC_PASSWORD` y las credenciales del gestor de contraseñas **antes** de `instalar-copias.sh`; `restic restore latest --host dale --tag dale --target ~/restaurado`; `.env` desde `dale.env` (con `umask 077`); volcado por el paso 3 de la sección; borrar `~/restaurado` al terminar; no ejecutar `iniciar`.

- [ ] **Step 3: Comprobar la guía**

Run: `grep -nE 'copias|restic|ensayar' docs/despliegue.md | wc -l && grep -n 'dale.dump\|dale.env' docs/despliegue.md && uv run pytest -q && sh tests/comprobar_imagen.sh`
Expected: la primera cifra es mayor que 10; ninguna ruta de volcado o copia del `.env` está dentro de `/srv/apps/dale`; todas las pruebas pasan; `comprobar_imagen.sh` termina con su línea de recuento (la carpeta `servidor/` no entra en la imagen). Su salida también va en el PR.

- [ ] **Step 4: Commit**

```bash
git add -- docs/despliegue.md
git commit -m "docs: copias de seguridad, restauración y ensayo en la guía de despliegue (#19)" -- docs/despliegue.md
```
