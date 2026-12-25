# Proteger la rama principal (issue #22)

Diseño corto. Petición `e8ffba3b` · tarea `7e5bca0b`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). No es un fallo de
código: es un ajuste de GitHub que faltaba, así que no hay defecto de delfoss que citar.

## Intención

El servidor se actualiza con `git pull` desde `main` y el contenedor migra la base al arrancar
(`docs/despliegue.md`, sección 7): un commit roto en `main` llega a producción en la siguiente
actualización. Hoy `main` no tiene ninguna protección (`GET …/branches/main/protection` da 404 y
no hay rulesets), y varios agentes trabajan en el repositorio con la misma cuenta, que es
administradora. Lo que se quiere es que GitHub, y no la disciplina, impida que algo llegue a
`main` sin pasar por un pull request, que nadie pueda reescribir ni borrar la rama y, cuando
GitHub Actions pueda correr, que no se fusione nada con las pruebas o el job `docker` en rojo.

Todo lo que ha entrado en `main` desde #3 lo ha hecho por PR (`git log --first-parent`), así que
exigir PR no cambia el flujo de trabajo actual.

## Objetivos

- Un push directo a `main` (aunque sea un avance rápido) es rechazado por GitHub.
- Un push forzado a `main` y el borrado de `main` son rechazados.
- La regla vale también para la cuenta administradora: no hay excepciones (los agentes usan esa
  cuenta, así que una excepción para administradores anularía la protección).
- Fusionar un PR sin revisores sigue funcionando (`gh pr merge`, en cualquiera de los tres
  métodos), porque el equipo es una persona.
- La configuración vive en el repositorio como fichero, se aplica con un script idempotente y se
  comprueba con otro, sin pasos a mano en la web.
- Exigir los checks `pruebas` y `docker` en verde queda preparado en el repositorio y se activa
  con una opción del mismo script en cuanto Actions tenga presupuesto (#30, `necesita-david`).

## No objetivos

- **Exigir hoy los checks del CI.** Actions no corre en esta cuenta (presupuesto agotado): sus
  jobs fallan al instante y un check obligatorio bloquearía todos los merges. Esa parte queda
  preparada pero apagada, y la decisión de activarla y de cómo recuperar el presupuesto va en un
  issue `necesita-david` aparte (#30).
- Exigir revisores, firmas de commits o historial lineal.
- Proteger otras ramas o las etiquetas.
- Cambiar el CI ni la orden local del proyecto.

## Anti-objetivos

- **Bloquear el trabajo de los agentes.** Si la protección impide fusionar los PR (por exigir un
  check que nunca llega o una aprobación que nadie puede dar), el remedio es peor que el riesgo.
  Por eso la regla de PR pide cero aprobaciones y los checks no se exigen hasta que Actions
  funcione.
- **Que la prueba en vivo deje basura en `main`.** Si la protección no estuviera activa, un push
  de prueba aceptado llegaría a producción. La prueba en vivo solo empuja después de comprobar
  por la API que las reglas están activas, empuja commits vacíos (mismo árbol que `main`) y, si
  algo se aceptara, restaura `main` al commit que tenía.

## Enfoques

1. **Ruleset de GitHub guardado como JSON en el repositorio y aplicado con `gh api`
   (elegido).** Los rulesets son el mecanismo actual de GitHub, están en el plan gratuito para
   repositorios públicos, se apuntan a la rama por defecto (`~DEFAULT_BRANCH`) sin depender de
   su nombre, se pueden desactivar y volver a activar sin perder la configuración, y cualquiera
   puede leer las reglas que aplican a `main` con `GET …/rules/branches/main`, lo que permite una
   comprobación sencilla.
2. Protección de rama clásica (`PUT …/branches/main/protection`). Hace lo mismo, pero es la API
   antigua, su cuerpo obliga a rellenar campos que aquí no se usan y no se puede apagar sin
   borrarla. Descartado.
3. Exigir ya un estado de commit `puerta-local` que publique la orden local del proyecto al
   pasar, como sustituto del CI. Mantendría «verde obligatorio» hoy, pero cualquiera con el token
   puede publicar ese estado sin ejecutar nada, cambia la orden del proyecto y contradice la
   indicación de no exigir checks mientras Actions no corra. Descartado; queda como opción en el
   issue `necesita-david`.
4. Configurarlo a mano en la web y documentarlo. Sin fichero ni comprobación, nadie sabe si sigue
   igual mañana. Descartado.

## Diseño

### `.github/proteger-main.json`

El ruleset, tal cual se envía a la API:

```json
{
  "name": "proteger-main",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "bypass_actors": [],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 0,
      "dismiss_stale_reviews_on_push": false,
      "require_code_owner_review": false,
      "require_last_push_approval": false,
      "required_review_thread_resolution": false
    }}
  ]
}
```

### `.github/proteger-main-ci.json`

La regla que se añade con `--con-ci`, guardada aparte para que no se active por descuido:

```json
{"type": "required_status_checks", "parameters": {
  "strict_required_status_checks_policy": false,
  "required_status_checks": [
    {"context": "pruebas", "integration_id": 15368},
    {"context": "docker", "integration_id": 15368}
  ]
}}
```

`15368` es la app de GitHub Actions: así solo vale un check que venga de Actions, no un estado
publicado a mano con el mismo nombre. `strict` va en `false` (no obliga a poner el PR al día con
`main` antes de fusionar), porque con varios agentes fusionando a la vez obligaría a rehacer
cada PR tras cada fusión.

### `.github/proteger-main.sh`

Script de shell (`set -eu`) que aplica el ruleset de forma idempotente:

- Saca el repositorio de `gh repo view --json nameWithOwner`.
- Busca un ruleset llamado `proteger-main` en `GET repos/<repo>/rulesets`: si existe, lo
  actualiza con `PUT …/rulesets/<id>`; si no, lo crea con `POST …/rulesets`. Ejecutarlo dos
  veces deja un solo ruleset.
- Con `--con-ci`, añade la regla de `proteger-main-ci.json` a `rules` antes de enviarlo (con
  `jq`). Sin la opción, la quita si estaba: el fichero del repositorio manda.
- Al final imprime las reglas que GitHub aplica a `main` (`GET …/rules/branches/main`) y termina
  con una línea de recuento («3 reglas activas en main»).

Vive en `.github/` porque es configuración de GitHub; `.dockerignore` ya lo deja fuera de la
imagen y `tests/test_contexto_imagen.py` ya tiene `.github/` en la lista de lo que no va.

### `tests/comprobar_proteccion.sh`

Comprobación contra GitHub, fuera de la orden de cada día (necesita red y el token):

1. **Lectura (siempre).** `GET …/rules/branches/main` debe incluir `deletion`,
   `non_fast_forward` y `pull_request`, y `GET …/rulesets/<id>` debe tener `enforcement` `active`
   y `bypass_actors` vacío. Con `--con-ci`, también `required_status_checks` con `pruebas` y
   `docker`. Si falta algo, falla **sin empujar nada**.
2. **En vivo (`--en-vivo`).** Solo si la lectura pasó. Guarda el SHA de `origin/main` tras un
   `git fetch` y crea commits vacíos con `git commit-tree` (sin tocar ninguna rama local):
   - push directo: un commit hijo de `main` con su mismo árbol, `git push origin <c>:refs/heads/main`;
   - push forzado: un commit hijo de `main~1` con el árbol de `main`, `git push --force …`;
   - borrado: `git push origin :refs/heads/main`.

   Cada uno debe fallar. Si alguno se acepta, el script restaura `main` al SHA guardado con
   `git push --force`, lo dice en voz alta y termina con error. Imprime el mensaje de rechazo de
   GitHub de cada intento y una línea final de recuento («3 de 3 empujes rechazados»).

El borrado de la rama por defecto GitHub lo rechaza siempre, con o sin ruleset; esa regla la
prueba la lectura, y el intento en vivo solo confirma que el rechazo llega.

### Prueba en la orden local (`tests/test_proteccion_main.py`)

Sin red ni token, para que nadie rompa los ficheros sin enterarse:

- `.github/proteger-main.json` es JSON válido, apunta a `~DEFAULT_BRANCH`, tiene `enforcement`
  `active`, `bypass_actors` vacío, las reglas `deletion`, `non_fast_forward` y `pull_request` con
  `required_approving_review_count` 0, y **no** tiene `required_status_checks`.
- `.github/proteger-main-ci.json` es JSON válido y sus `context` coinciden exactamente con los
  jobs de `.github/workflows/ci.yml` (las claves bajo `jobs:`; sin dependencia nueva, basta con
  leerlas con una expresión regular). Si alguien renombra un job, la prueba avisa de que la regla
  exigiría un check que ya no existe.

### Documentación

- `README.md`, junto a la sección de desarrollo: «`main` está protegida». Qué está prohibido
  (push directo, forzado, borrado), que todo entra por PR sin revisores, cómo reaplicar
  (`sh .github/proteger-main.sh`), cómo comprobar (`sh tests/comprobar_proteccion.sh`
  [`--en-vivo`]), cómo exigir el CI cuando Actions corra (`--con-ci`) y cómo desactivarla en una
  emergencia (Settings → Rules → Rulesets → `proteger-main` → Enforcement: Disabled, o el mismo
  cambio por `gh api`; después, volver a ejecutar el script).
- `docs/despliegue.md`, sección 7: una línea que recuerde que `main` solo cambia por PR, así que
  lo que se actualiza en el servidor pasó por uno.

## Para quien construya

- **Aplicar el ruleset es parte del trabajo**: la cuenta tiene permiso de administración. Una
  vez listos los ficheros, ejecuta `sh .github/proteger-main.sh` (sin `--con-ci`) y después
  `sh tests/comprobar_proteccion.sh --en-vivo`, **antes** de fusionar el PR de este issue, y pega
  las dos salidas en el PR. La fusión de ese mismo PR con el ruleset activo es la prueba de que
  el flujo por PR sigue funcionando.
- No ejecutes `--con-ci`: lo decide David en #30.
- Cómo combinar el JSON con `jq`, cómo encontrar el id del ruleset y cómo capturar los mensajes
  de rechazo quedan a tu criterio.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios, el ruleset está activo y la comprobación en vivo da 3 de 3
  rechazados.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #22. No había ninguna «Decisión de David» en el issue.

1. **Ruleset y no protección de rama clásica**: API actual, apuntado a la rama por defecto, se
   desactiva sin perderse y se lee fácil para comprobarlo.
2. **Sin excepciones, ni para la cuenta administradora**: los agentes usan esa misma cuenta, así
   que eximir a los administradores dejaría todo como está. Para una emergencia, el ruleset se
   desactiva (documentado) y se vuelve a aplicar con el script.
3. **PR obligatorio con cero aprobaciones**: es lo que convierte «sin push directo» en una regla
   de GitHub sin exigir revisores, como pide el issue.
4. **Los checks del CI no se exigen hoy**: Actions no corre por presupuesto y un check
   obligatorio bloquearía todos los merges. La regla queda en `.github/proteger-main-ci.json`,
   se activa con `--con-ci` y la decisión va al issue #30 (`necesita-david`), que
   también recoge el presupuesto de Actions (lo que el spec de #21 dejó para este issue).
5. **Checks atados a la app de GitHub Actions y sin `strict`**: evita que un estado publicado a
   mano con el mismo nombre cuente como verde, y evita rehacer cada PR tras cada fusión con
   varios agentes en paralelo.
6. **Lo aplica quien construya, con el script y antes de fusionar su propio PR**: es un ajuste
   de GitHub, no del servidor de producción, la cuenta tiene permiso y se deshace con una orden.
7. **Prueba en vivo con guardas**: solo empuja si la lectura confirma las reglas, con commits
   vacíos, y restaura `main` si algo se aceptara.
8. **No es un fallo de código**: falta un ajuste de GitHub (la auditoría lo clasificó igual), así
   que no se registra defecto en delfoss.
