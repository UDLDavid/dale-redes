# Proteger la rama principal (issue #22)

Diseño corto. Petición `e8ffba3b` · tarea `7e5bca0b`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). No es un fallo de
código: es un ajuste de GitHub que faltaba, así que no hay defecto de delfoss que citar. Revisado en una ronda
(`reviews/2026-12-25-proteger-main-design.review.md`).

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

### Qué criterios del issue cierra este trabajo

| Criterio del issue #22 | Dónde se cumple |
|---|---|
| Push directo a `main` rechazado | aquí, con el ruleset y la prueba en vivo |
| Push forzado rechazado | aquí (lectura de la regla `non_fast_forward` y prueba en vivo) |
| Borrado de la rama rechazado | aquí (lectura de la regla `deletion` y prueba en vivo) |
| El flujo por PR sigue funcionando | aquí, al fusionar el PR de este issue con el ruleset activo |
| Un cambio con las comprobaciones en rojo no se puede fusionar | **en #30**: queda preparado aquí (`--con-ci`), pero no se puede activar ni probar mientras Actions no corra |

El PR de este trabajo cierra #22 y lo dice en su cuerpo: el último criterio se traslada
explícitamente a #30, que lleva su propio «Cómo se sabrá que está hecho». Se cierra #22 en vez de
dejarlo abierto porque lo que queda depende solo de David (presupuesto de Actions), y un issue
abierto esperando eso escondería que la protección ya está puesta.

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
  por la API que las reglas están activas y empuja commits vacíos (mismo árbol que `main`), de
  modo que un push aceptado no cambia ningún fichero de lo que se despliega. Si algo se
  aceptara, nunca pisa trabajo de otros: no restaura a ciegas (ver «En vivo»).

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
- **El estado del CI se conserva por defecto.** Sin opciones, el script mira si el ruleset que
  ya hay en GitHub tiene `required_status_checks` y lo mantiene igual: reaplicar tras una
  emergencia nunca quita en silencio la exigencia del CI. Con `--con-ci` la añade (desde
  `proteger-main-ci.json`, con `jq`) y con `--sin-ci` la quita; las dos a la vez son un error. Si
  el ruleset no existe todavía, empieza sin CI.
- `--desactivar` deja el ruleset con `enforcement` `disabled` sin tocar sus reglas (para una
  emergencia). Ejecutar el script después sin `--desactivar` lo vuelve a poner `active`, con el
  CI como estaba.
- Al final imprime el estado (`active` o `disabled`), si el CI se exige o no, las reglas que
  GitHub aplica a `main` (`GET …/rules/branches/main`) y una línea de recuento («3 reglas activas
  en main, CI no exigido»).

Vive en `.github/` porque es configuración de GitHub; `.dockerignore` ya lo deja fuera de la
imagen y `tests/test_contexto_imagen.py` ya tiene `.github/` en la lista de lo que no va.

### `tests/comprobar_proteccion.sh`

Comprobación contra GitHub, fuera de la orden de cada día (necesita red y el token):

1. **Lectura (siempre).** `GET …/rules/branches/main` debe incluir `deletion`,
   `non_fast_forward` y `pull_request`, y `GET …/rulesets/<id>` debe tener `enforcement` `active`
   y `bypass_actors` vacío. Con `--con-ci`, también `required_status_checks` con `pruebas` y
   `docker`; sin la opción, solo informa de si el CI se exige. Esta lectura es la prueba de que
   cada regla existe. Si falta algo, falla **sin empujar nada**.
2. **En vivo (`--en-vivo`).** Solo si la lectura pasó. Hace `git fetch`, guarda el SHA de
   `origin/main` y crea commits vacíos con `git commit-tree` (sin tocar ninguna rama local), con
   el árbol de `main`, así que ninguno cambia un fichero de lo que se despliega. Los intentos van
   en este orden y **el primero que se acepte detiene el script** (no se hace ninguno más):
   1. *Push directo*: un commit hijo de `main`, `git push origin <c>:refs/heads/main`. Debe
      rechazarse con un mensaje que nombre la regla de PR («Changes must be made through a pull
      request»). Si se acepta, **no se restaura**: el commit está vacío y deshacerlo exigiría
      forzar (lo impide `non_fast_forward`) y podría pisar una fusión ajena. El script avisa con
      el SHA aceptado, dice que la protección no funciona y termina con error.
   2. *Push forzado*: un commit hijo de `main~1`, `git push --force origin <c>:refs/heads/main`.
      Debe rechazarse con un mensaje que nombre la regla de forzado («Cannot force-push to this
      branch»), no solo la de PR: así se ve que `non_fast_forward` actúa por sí misma. Si se
      acepta, el script recupera el commit perdido **sin forzar**: crea un commit de fusión con
      padres `<c>` y el SHA guardado y el árbol del SHA guardado, y lo empuja como avance rápido
      sobre `<c>`. Si `main` se movió entretanto, ese push falla solo, sin pisar nada, y el script
      imprime los SHA y los pasos para repararlo a mano (`--desactivar`, arreglar, reaplicar).
   3. *Borrado*: `git push origin :refs/heads/main`. Basta con que se rechace: GitHub rechaza
      siempre el borrado de la rama por defecto, con o sin ruleset, así que la regla `deletion`
      la demuestra la lectura. Si se aceptara, el script vuelve a crear la rama con
      `git push origin <SHA guardado>:refs/heads/main` (crear no es forzar) y termina con error.

   Imprime el mensaje de GitHub de cada intento y una línea final de recuento («3 de 3 empujes
   rechazados, 2 con la regla nombrada»).

Los textos esperados son los de los rechazos `GH013` de GitHub, que listan cada regla
incumplida. Si en la primera ejecución real GitHub no nombra la regla de forzado cuando también
se incumple la de PR, quien construya relaja solo esa comprobación a «rechazado con `GH013`», lo
explica en el PR y anota que `non_fast_forward` queda demostrada por la lectura. No se relaja en
silencio.

### Prueba en la orden local (`tests/test_proteccion_main.py`)

Sin red ni token, para que nadie rompa los ficheros sin enterarse:

- `.github/proteger-main.json` es JSON válido, apunta a `~DEFAULT_BRANCH`, tiene `enforcement`
  `active`, `bypass_actors` vacío, las reglas `deletion`, `non_fast_forward` y `pull_request` con
  `required_approving_review_count` 0, y **no** tiene `required_status_checks`.
- `.github/proteger-main-ci.json` es JSON válido y cada uno de sus `context` es un job de
  `.github/workflows/ci.yml` (las claves bajo `jobs:`; sin dependencia nueva, basta con leerlas
  con una expresión regular). Se exige que estén incluidos, no que coincidan: un job nuevo que
  no se quiera exigir no rompe la prueba, y un job exigido que se renombre o se borre sí.
- `README.md` contiene literalmente las cuatro órdenes de la sección de documentación
  (`sh .github/proteger-main.sh`, `sh .github/proteger-main.sh --desactivar`,
  `sh .github/proteger-main.sh --con-ci` y `sh tests/comprobar_proteccion.sh --en-vivo`), para
  que un cambio de nombre del script no deje la guía apuntando a nada.

### Documentación

- `README.md`, junto a la sección de desarrollo, una sección «`main` está protegida» con:
  - qué está prohibido (push directo, forzado, borrado) y que todo entra por PR sin revisores;
  - reaplicar o volver a activar: `sh .github/proteger-main.sh` (conserva si el CI se exige);
  - comprobar: `sh tests/comprobar_proteccion.sh` y, con empujes de prueba,
    `sh tests/comprobar_proteccion.sh --en-vivo`;
  - exigir el CI cuando Actions corra: `sh .github/proteger-main.sh --con-ci` (y `--sin-ci`
    para quitarlo), con referencia a #30;
  - emergencia: `sh .github/proteger-main.sh --desactivar` (o, sin el repositorio a mano,
    Settings → Rules → Rulesets → `proteger-main` → Enforcement: Disabled); al terminar,
    `sh .github/proteger-main.sh` para volver a activarla.
- `docs/despliegue.md`, sección 7: una línea que recuerde que `main` solo cambia por PR, así que
  lo que se actualiza en el servidor pasó por uno.

## Para quien construya

- **Aplicar el ruleset es parte del trabajo**: la cuenta tiene permiso de administración. Una
  vez listos los ficheros, ejecuta `sh .github/proteger-main.sh` (sin `--con-ci`) y después
  `sh tests/comprobar_proteccion.sh --en-vivo`, **antes** de fusionar el PR de este issue, y pega
  las dos salidas en el PR. La fusión de ese mismo PR con el ruleset activo es la prueba de que
  el flujo por PR sigue funcionando.
- Prueba también, una vez, que reaplicar conserva el estado del CI sin activarlo de verdad:
  ejecutar el script dos veces seguidas deja un solo ruleset y sin `required_status_checks`, y
  `--desactivar` seguido de `sh .github/proteger-main.sh` lo deja `active`. Pega la salida.
- No ejecutes `--con-ci`: lo decide David en #30.
- El cuerpo del PR dice «Closes #22» y, en una línea aparte, que el criterio «Un cambio con las
  comprobaciones en rojo no se puede fusionar» se traslada a #30.
- Cómo combinar el JSON con `jq`, cómo encontrar el id del ruleset y cómo capturar los mensajes
  de rechazo quedan a tu criterio.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios, el ruleset está activo, la comprobación en vivo da 3 de 3
  rechazados (con la regla nombrada en los dos primeros, o la excepción explicada arriba) y el
  PR cumple el punto anterior sobre #30.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #22. No había ninguna «Decisión de David» en el issue.

1. **Ruleset y no protección de rama clásica**: API actual, apuntado a la rama por defecto, se
   desactiva sin perderse y se lee fácil para comprobarlo.
2. **Sin excepciones, ni para la cuenta administradora**: los agentes usan esa misma cuenta, así
   que eximir a los administradores dejaría todo como está. Para una emergencia, el ruleset se
   desactiva con `--desactivar` (R1-06) y se vuelve a activar con el script, que conserva si el
   CI se exige (R1-02).
3. **PR obligatorio con cero aprobaciones**: es lo que convierte «sin push directo» en una regla
   de GitHub sin exigir revisores, como pide el issue.
4. **Los checks del CI no se exigen hoy**: Actions no corre por presupuesto y un check
   obligatorio bloquearía todos los merges. La regla queda en `.github/proteger-main-ci.json`,
   se activa con `--con-ci` y la decisión va al issue #30 (`necesita-david`), que
   también recoge el presupuesto de Actions (lo que el spec de #21 dejó para este issue). El PR
   cierra #22 y traslada ese criterio a #30 por escrito (R1-01): lo que falta depende solo de
   David, y dejar #22 abierto escondería que la protección ya está puesta.
5. **Checks atados a la app de GitHub Actions y sin `strict`**: evita que un estado publicado a
   mano con el mismo nombre cuente como verde, y evita rehacer cada PR tras cada fusión con
   varios agentes en paralelo.
6. **Lo aplica quien construya, con el script y antes de fusionar su propio PR**: es un ajuste
   de GitHub, no del servidor de producción, la cuenta tiene permiso y se deshace con una orden.
7. **Prueba en vivo con guardas y sin forzar nunca** (R1-03, R1-04): solo empuja si la lectura
   confirma las reglas, con commits vacíos del mismo árbol, se para en el primer empuje aceptado
   y no restaura con `--force`: un push directo aceptado se deja (vacío, inofensivo para el
   despliegue) y un forzado aceptado se repara con un avance rápido que falla solo si `main` se
   movió. Así nunca pisa una fusión de otro agente.
8. **No es un fallo de código**: falta un ajuste de GitHub (la auditoría lo clasificó igual), así
   que no se registra defecto en delfoss.
9. **Rechazos con la regla nombrada** (R1-05): el push directo y el forzado deben nombrar su
   regla en el mensaje `GH013`, para que la prueba en vivo demuestre `non_fast_forward` y no solo
   la de PR. El borrado no puede demostrar nada en vivo (GitHub lo rechaza siempre en la rama por
   defecto); su prueba es la lectura. Si GitHub no nombrara la regla de forzado, la excepción
   está escrita y se explica en el PR.
10. **Los jobs exigidos deben existir en el CI, no coincidir con todos**: un job nuevo no
    exigible no debe romper la prueba local.
