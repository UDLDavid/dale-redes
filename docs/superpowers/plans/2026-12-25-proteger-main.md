# Proteger la rama principal: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** GitHub rechaza el push directo, el forzado y el borrado de `main` para todos (también la cuenta administradora), todo entra por PR sin revisores, y exigir el CI en verde queda preparado para activarse con una opción cuando Actions tenga presupuesto (#30).

**Architecture:** Un ruleset de GitHub guardado como JSON en `.github/` (`proteger-main.json`, más la regla del CI aparte en `proteger-main-ci.json`). `.github/proteger-main.sh` lo crea o actualiza por la API con `gh` y `jq`, conservando por defecto si el CI se exige; tiene un modo `--cuerpo` sin red que imprime el JSON que enviaría, para probar su lógica. `tests/comprobar_proteccion.sh` lee las reglas activas y, con `--en-vivo`, intenta los tres empujes prohibidos con commits vacíos, sin forzar nunca. Una prueba de pytest en la orden local vigila los JSON, la lógica del script, la guarda de «sin reglas no se empuja» y el README.

**Tech Stack:** API de rulesets de GitHub, `gh` (CLI), `jq` 1.7, POSIX `sh`, git (`commit-tree`), pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-12-25-proteger-main-design.md` (revisión en `docs/superpowers/specs/reviews/2026-12-25-proteger-main-design.review.md`).

## Global Constraints

- Nombre del ruleset: `proteger-main`. Destino: `~DEFAULT_BRANCH`. `bypass_actors` vacío. Reglas: `deletion`, `non_fast_forward`, `pull_request` con `required_approving_review_count` 0 y los otros cuatro parámetros booleanos en `false`.
- Regla del CI (solo en `proteger-main-ci.json`): `required_status_checks`, `strict_required_status_checks_policy` `false`, checks `pruebas` y `docker` con `integration_id` `15368`.
- Estado del CI por defecto: el que ya tenga el ruleset en GitHub; si no existe, sin CI. `--con-ci` lo añade, `--sin-ci` lo quita, las dos juntas son un error. `--desactivar` pone `enforcement` `disabled` sin tocar las reglas; sin él, `active`.
- La prueba en vivo nunca usa `--force` para restaurar, y se para en el primer empuje aceptado.
- Textos de rechazo esperados (`GH013`): push directo, «Changes must be made through a pull request»; forzado, «Cannot force-push to this branch».
- Los scripts terminan con una línea de recuento («3 reglas activas en main, CI no exigido»; «3 de 3 empujes rechazados, 2 con la regla nombrada»).
- **No ejecutes `--con-ci` contra GitHub**: lo decide David en #30.
- Las pruebas pasan con un Postgres desechable como el del README (en esta tanda, el de la puerta en `127.0.0.1:55433`), con `POSTGRES_*`, `DJANGO_DEBUG=1` y `DJANGO_SECRET_KEY=pruebas`; `uv run ruff check . && uv run ruff format --check .` limpios.
- Commits, comentarios y textos en castellano. El cuerpo del PR dice «Closes #22» y, en una línea aparte, que el criterio «Un cambio con las comprobaciones en rojo no se puede fusionar» se traslada a #30. No hay defecto de delfoss (no es un fallo de código).

## Review Focus

- Reaplicar sin opciones con el CI ya exigido lo conserva (R1-02): Task 2, `test_cuerpo_conserva_ci`.
- `--desactivar` no pierde la exigencia del CI: Task 2, `test_cuerpo_desactivar_conserva_ci`.
- `--cuerpo` no toca la red aunque `gh` esté disponible: Task 2, `test_cuerpo_no_llama_a_gh` (un `gh` falso que deja marca).
- Sin el ruleset (o con reglas que faltan), la comprobación falla **sin empujar nada**: Task 3, `test_comprobar_sin_reglas_no_empuja` (un `git` falso que registra cada llamada).
- Un job exigido que se renombra en `ci.yml` rompe la prueba, y un job nuevo no exigido no: Task 1, `test_checks_exigidos_son_jobs_del_ci`.

---

### Task 1: el ruleset y la regla del CI como ficheros, con su prueba

**Files:**
- Create: `.github/proteger-main.json`
- Create: `.github/proteger-main-ci.json`
- Create: `tests/test_proteccion_main.py`

**Interfaces:**
- Consumes: nada.
- Produces: los dos JSON exactamente como en la sección «Diseño» del spec; en la prueba, `RAIZ = Path(__file__).resolve().parent.parent` y `GITHUB = RAIZ / ".github"`, que reutilizan las tareas 2 a 4.

- [ ] **Step 1: Escribir la prueba**

```python
def test_ruleset_protege_la_rama_por_defecto():
    r = json.loads((GITHUB / "proteger-main.json").read_text())
    assert r["name"] == "proteger-main"
    assert r["target"] == "branch"
    assert r["enforcement"] == "active"
    assert r["conditions"]["ref_name"]["include"] == ["~DEFAULT_BRANCH"]
    assert r["bypass_actors"] == []
    tipos = [x["type"] for x in r["rules"]]
    assert sorted(tipos) == ["deletion", "non_fast_forward", "pull_request"]
    pr = next(x for x in r["rules"] if x["type"] == "pull_request")["parameters"]
    assert pr["required_approving_review_count"] == 0
    assert not any(v for k, v in pr.items() if k != "required_approving_review_count")


def test_checks_exigidos_son_jobs_del_ci():
    ci = json.loads((GITHUB / "proteger-main-ci.json").read_text())
    assert ci["type"] == "required_status_checks"
    p = ci["parameters"]
    assert p["strict_required_status_checks_policy"] is False
    assert {c["integration_id"] for c in p["required_status_checks"]} == {15368}
    contextos = {c["context"] for c in p["required_status_checks"]}
    assert contextos == {"pruebas", "docker"}
    assert contextos <= jobs_del_ci()
```

`jobs_del_ci() -> set[str]`, en la misma prueba: las claves con dos espacios de sangría que siguen a `jobs:` en `.github/workflows/ci.yml` (`re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", texto_tras_jobs, re.M)`). Más una prueba `test_jobs_del_ci_lee_los_jobs` que afirma `jobs_del_ci() == {"pruebas", "docker"}`, para saber que la expresión no devuelve un conjunto vacío que haría pasar todo.

- [ ] **Step 2: Ejecutarla y ver que falla**

Run: `uv run pytest tests/test_proteccion_main.py -v`
Expected: FAIL con `FileNotFoundError` en `proteger-main.json` y `proteger-main-ci.json`; `test_jobs_del_ci_lee_los_jobs` PASS.

- [ ] **Step 3: Crear `.github/proteger-main.json` y `.github/proteger-main-ci.json`**

Copia literal de los dos bloques JSON del spec (sección «Diseño»), con dos espacios de sangría.

- [ ] **Step 4: Ejecutarla y ver que pasa**

Run: `uv run pytest tests/test_proteccion_main.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add .github/proteger-main.json .github/proteger-main-ci.json tests/test_proteccion_main.py
git commit -m "feat: ruleset de main y regla del CI como ficheros (#22)"
```

---

### Task 2: `.github/proteger-main.sh`, que aplica el ruleset conservando el estado del CI

**Files:**
- Create: `.github/proteger-main.sh`
- Modify: `tests/test_proteccion_main.py`

**Interfaces:**
- Consumes: los dos JSON de Task 1, buscados junto al script (`$(dirname "$0")`).
- Produces:
  - `sh .github/proteger-main.sh [--con-ci | --sin-ci] [--desactivar]`: aplica en GitHub e imprime el resumen.
  - `sh .github/proteger-main.sh --cuerpo <actual> [--con-ci | --sin-ci] [--desactivar]`, con `<actual>` en `nuevo`, `con-ci` o `sin-ci`: imprime en stdout el JSON que enviaría si el ruleset de GitHub estuviera en ese estado, sin llamar a `gh` ni a la red. Es la misma función que usa el modo normal.
  - Salidas: 0 bien; 2 opciones incorrectas (`--con-ci` y `--sin-ci` juntas, `<actual>` desconocido, opción desconocida), con el motivo en stderr y stdout vacío.

- [ ] **Step 1: Escribir las pruebas**

Un ayudante `cuerpo(*args, path_extra=None) -> subprocess.CompletedProcess` que ejecuta `["sh", ".github/proteger-main.sh", "--cuerpo", *args]` con `cwd=RAIZ`, y con `path_extra` antepuesto al `PATH`. La marca `pytest.mark.skipif(shutil.which("jq") is None, ...)` en las pruebas de esta tarea.

| Prueba | Argumentos | Se afirma |
|---|---|---|
| `test_cuerpo_nuevo_sin_ci` | `nuevo` | `returncode == 0`; `enforcement == "active"`; tipos de reglas == `{deletion, non_fast_forward, pull_request}` |
| `test_cuerpo_conserva_ci` | `con-ci` | hay `required_status_checks` con contextos `{pruebas, docker}`; `enforcement == "active"` |
| `test_cuerpo_conserva_sin_ci` | `sin-ci` | no hay `required_status_checks` |
| `test_cuerpo_con_ci_lo_anade` | `sin-ci --con-ci` | hay `required_status_checks`, una sola vez |
| `test_cuerpo_con_ci_no_lo_duplica` | `con-ci --con-ci` | `required_status_checks` aparece una sola vez |
| `test_cuerpo_sin_ci_lo_quita` | `con-ci --sin-ci` | no hay `required_status_checks`; las otras tres reglas siguen |
| `test_cuerpo_desactivar_conserva_ci` | `con-ci --desactivar` | `enforcement == "disabled"`; hay `required_status_checks` |
| `test_cuerpo_opciones_incompatibles` | `nuevo --con-ci --sin-ci` | `returncode == 2`; `stdout == ""` |
| `test_cuerpo_actual_desconocido` | `raro` | `returncode == 2`; `stdout == ""` |
| `test_cuerpo_no_llama_a_gh` | `con-ci`, con un `gh` falso en `tmp_path` (`#!/bin/sh` que crea `tmp_path/llamado` y sale con 99) | `returncode == 0`; `not (tmp_path / "llamado").exists()` |

- [ ] **Step 2: Ejecutarlas y ver que fallan**

Run: `uv run pytest tests/test_proteccion_main.py -v -k cuerpo`
Expected: FAIL (el script no existe: `returncode` 2 de `sh` con «No such file»; las que esperan 2 pueden pasar por casualidad, las demás fallan al leer JSON).

- [ ] **Step 3: Escribir `.github/proteger-main.sh`**

`#!/bin/sh` y `set -eu`. Una función `construir_cuerpo <actual> <ci_pedido> <enforcement>` (con `ci_pedido` en `si`, `no` o `igual`) que decide si va la regla del CI (`igual` → `si` cuando `actual` es `con-ci`, `no` en otro caso) y la compone con `jq` sobre `proteger-main.json`: fija `.enforcement` y, si va el CI, añade el contenido de `proteger-main-ci.json` a `.rules`. El modo `--cuerpo` sale tras imprimirla, antes de cualquier `gh`.

Modo normal: `repo` de `gh repo view --json nameWithOwner -q .nameWithOwner`; `id` del ruleset llamado `proteger-main` en `gh api "repos/$repo/rulesets"`; `actual` = `nuevo` si no hay `id`, si no `con-ci`/`sin-ci` según `gh api "repos/$repo/rulesets/$id"` tenga una regla `required_status_checks`. Envía el cuerpo por la entrada estándar (`gh api -X PUT "repos/$repo/rulesets/$id" --input -`, o `-X POST "repos/$repo/rulesets"` si es nuevo). Después imprime el `enforcement` y los tipos de `gh api "repos/$repo/rules/branches/main"` y termina con `echo "$n reglas activas en main, CI exigido|no exigido"` (con `disabled`, «ruleset desactivado» en vez del recuento).

- [ ] **Step 4: Ejecutarlas y ver que pasan**

Run: `uv run pytest tests/test_proteccion_main.py -v`
Expected: todas PASS (13). Y `sh -n .github/proteger-main.sh` sin salida.

- [ ] **Step 5: Commit**

```bash
git add .github/proteger-main.sh tests/test_proteccion_main.py
git commit -m "feat: script que aplica el ruleset de main conservando el CI (#22)"
```

---

### Task 3: `tests/comprobar_proteccion.sh`, lectura y prueba en vivo sin forzar nunca

**Files:**
- Create: `tests/comprobar_proteccion.sh`
- Modify: `tests/test_proteccion_main.py`

**Interfaces:**
- Consumes: el nombre del ruleset `proteger-main`; `gh` y `git` del `PATH`.
- Produces: `sh tests/comprobar_proteccion.sh [--con-ci] [--en-vivo]`. Sale con 0 si todo lo pedido se cumple; con 1 si falta una regla o un empuje se acepta; con 2 por una opción desconocida.

- [ ] **Step 1: Escribir la prueba de la guarda**

`test_comprobar_sin_reglas_no_empuja(tmp_path)`: en `tmp_path/bin`, un `gh` falso que, con `repo view`, imprime `UDLDavid/dale-redes` y, con cualquier otra cosa, `[]`; y un `git` falso que añade `"$*"` como línea a `tmp_path/git.log` y sale con 0. Ejecuta `["sh", "tests/comprobar_proteccion.sh", "--en-vivo"]` con ese `bin` delante en el `PATH` y `cwd=RAIZ`.

```python
    assert r.returncode == 1
    llamadas = (tmp_path / "git.log").read_text() if (tmp_path / "git.log").exists() else ""
    assert "push" not in llamadas
    assert "no se ha empujado nada" in r.stdout + r.stderr
```

- [ ] **Step 2: Ejecutarla y ver que falla**

Run: `uv run pytest tests/test_proteccion_main.py -v -k no_empuja`
Expected: FAIL (el script no existe).

- [ ] **Step 3: Escribir `tests/comprobar_proteccion.sh`**

`#!/bin/sh`, `set -eu`. Filtra las respuestas de `gh api` con `jq` y no con `gh --jq`, para que el `gh` falso de la prueba valga. Fases, en este orden:

1. **Lectura**, antes de cualquier `git`: `repo` como en Task 2; las reglas de `gh api "repos/$repo/rules/branches/main"` deben incluir `deletion`, `non_fast_forward` y `pull_request`; el ruleset `proteger-main` debe existir, con `enforcement` `active` y `bypass_actors` `[]`; con `--con-ci`, también `required_status_checks` con `pruebas` y `docker`; sin él, imprime si el CI se exige. Si falta algo: lo dice, imprime «no se ha empujado nada» y sale con 1.
2. **En vivo** (solo con `--en-vivo`): `git fetch origin main`; `base=$(git rev-parse origin/main)`, `arbol=$(git rev-parse "$base^{tree}")`, `padre=$(git rev-parse "$base~1")`. Commits con `git commit-tree "$arbol" -p … -m "prueba de protección de main (#22): debe rechazarse"`. Captura la salida de cada `git push` (stdout y stderr) y la imprime.
   1. Directo: `git push origin "$c1:refs/heads/main"`. Rechazado y con «Changes must be made through a pull request» → cuenta. Aceptado → imprime el SHA, «la protección no funciona; el commit está vacío y no se deshace» y sale con 1.
   2. Forzado: `c2` hijo de `$padre`; `git push --force origin "$c2:refs/heads/main"`. Rechazado y con «Cannot force-push to this branch» → cuenta como nombrada; rechazado sin ese texto → rechazado pero no nombrado. Aceptado → `c3=$(git commit-tree "$arbol" -p "$c2" -p "$base" -m "restaurar main tras la prueba de protección (#22)")` y `git push origin "$c3:refs/heads/main"` **sin `--force`**; si ese push falla, imprime `base`, `c2` y los pasos (`sh .github/proteger-main.sh --desactivar`, reparar `main`, `sh .github/proteger-main.sh`); en los dos casos sale con 1.
   3. Borrado: `git push origin :refs/heads/main`. Rechazado → cuenta. Aceptado → `git push origin "$base:refs/heads/main"` y sale con 1.
   4. Línea final: `echo "$rechazados de 3 empujes rechazados, $nombrados con la regla nombrada"`. Sale con 1 si `rechazados` < 3 o `nombrados` < 2.

- [ ] **Step 4: Ejecutar la prueba y la lectura real**

Run: `uv run pytest tests/test_proteccion_main.py -v` → todas PASS (14).
Run: `sh -n tests/comprobar_proteccion.sh` → sin salida.
Run (todavía sin ruleset en GitHub): `sh tests/comprobar_proteccion.sh --en-vivo; echo "salida $?"`
Expected: dice qué reglas faltan, «no se ha empujado nada», `salida 1`; `git ls-remote origin main` da el mismo SHA que antes.

- [ ] **Step 5: Commit**

```bash
git add tests/comprobar_proteccion.sh tests/test_proteccion_main.py
git commit -m "feat: comprobación de la protección de main, en lectura y en vivo (#22)"
```

---

### Task 4: documentación en el README y en la guía de despliegue

**Files:**
- Modify: `README.md` (sección nueva tras «Desarrollo»)
- Modify: `docs/despliegue.md` (sección 7, «Actualizar»)
- Modify: `tests/test_proteccion_main.py`

**Interfaces:**
- Consumes: las órdenes de las tareas 2 y 3.
- Produces: nada que usen otras tareas.

- [ ] **Step 1: Escribir la prueba**

```python
ORDENES_README = (
    "sh .github/proteger-main.sh",
    "sh .github/proteger-main.sh --desactivar",
    "sh .github/proteger-main.sh --con-ci",
    "sh tests/comprobar_proteccion.sh --en-vivo",
)


@pytest.mark.parametrize("orden", ORDENES_README)
def test_readme_documenta_la_orden(orden):
    assert orden in (RAIZ / "README.md").read_text()
```

- [ ] **Step 2: Ejecutarla y ver que falla**

Run: `uv run pytest tests/test_proteccion_main.py -v -k readme`
Expected: 4 FAIL.

- [ ] **Step 3: Escribir la sección `## La rama main está protegida` del README**

Con lo que lista el spec en «Documentación»: qué está prohibido (push directo, forzado, borrado, también para la cuenta administradora) y que todo entra por PR sin revisores; reaplicar o volver a activar (`sh .github/proteger-main.sh`, conserva si el CI se exige); comprobar (`sh tests/comprobar_proteccion.sh` y `sh tests/comprobar_proteccion.sh --en-vivo`); exigir el CI cuando Actions corra (`sh .github/proteger-main.sh --con-ci`, `--sin-ci` para quitarlo, ver #30); emergencia (`sh .github/proteger-main.sh --desactivar`, o Settings → Rules → Rulesets → `proteger-main` → Enforcement: Disabled; al terminar, `sh .github/proteger-main.sh`). En `docs/despliegue.md`, sección 7, antes del bloque de órdenes: «`main` solo cambia por pull request (está protegida, ver el README), así que lo que se actualiza aquí ha pasado por uno.»

- [ ] **Step 4: Ejecutar la orden completa del proyecto**

Run: con el Postgres de la puerta, `uv run pytest && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan (las 18 de `test_proteccion_main.py` incluidas), ruff limpio.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/despliegue.md tests/test_proteccion_main.py
git commit -m "docs: la rama main está protegida (#22)"
```

---

### Task 5: aplicar la protección en GitHub y comprobarla en vivo

Se hace con todo lo anterior confirmado y **antes** de fusionar el PR de este issue. Guarda cada salida en `/tmp/issue-22-salidas.txt` (fuera del repositorio) para el cuerpo del PR.

**Files:** ninguno.

**Interfaces:**
- Consumes: `sh .github/proteger-main.sh` (Task 2) y `sh tests/comprobar_proteccion.sh` (Task 3).
- Produces: el ruleset `proteger-main` activo en `UDLDavid/dale-redes`, sin CI exigido.

- [ ] **Step 1: Aplicar**

Run: `sh .github/proteger-main.sh`
Expected: termina con «3 reglas activas en main, CI no exigido».

- [ ] **Step 2: Reaplicar, desactivar y volver a activar**

Run: `sh .github/proteger-main.sh && gh api repos/UDLDavid/dale-redes/rulesets --jq '[.[]|select(.name=="proteger-main")]|length'`
Expected: «3 reglas activas en main, CI no exigido» y `1`.
Run: `sh .github/proteger-main.sh --desactivar && sh .github/proteger-main.sh`
Expected: la primera dice «ruleset desactivado»; la segunda, «3 reglas activas en main, CI no exigido».

- [ ] **Step 3: Comprobar en vivo**

Run: `sh tests/comprobar_proteccion.sh --en-vivo`
Expected: la lectura pasa e informa de «CI no exigido»; cada intento imprime su rechazo `GH013`; termina con «3 de 3 empujes rechazados, 2 con la regla nombrada» y sale con 0. Después, `git ls-remote origin main` da el mismo SHA que `origin/main` antes de la prueba.

Si el forzado se rechaza sin nombrar «Cannot force-push to this branch» (solo la regla de PR), no lo relajes en silencio: cambia esa comprobación a «rechazado con `GH013`», exige 1 nombrado en la línea final, explica en el PR que `non_fast_forward` queda demostrada por la lectura, confirma el cambio en `tests/comprobar_proteccion.sh` y vuelve a ejecutar este paso.

- [ ] **Step 4: Preparar el PR**

El cuerpo del PR lleva «Closes #22», la línea que traslada el criterio de los checks en rojo a #30 y las salidas de `/tmp/issue-22-salidas.txt`. La fusión de ese PR con el ruleset activo es la prueba de que el flujo por PR sigue funcionando.
