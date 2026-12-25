| id | ronda | severidad | ubicación | hallazgo | estado | resolución |
|---|---|---|---|---|---|---|
| R1-01 | 1 | Riesgo Alto | `servidor/copia-base.sh`, paso 7 | Una ejecución a mano (la «copia del estado actual» antes de restaurar) coincide con la del temporizador: cada una borra la `.parcial` de la otra o choca en el mismo sello de segundo; no se pide cerrojo | pendiente | |
| R1-02 | 1 | Riesgo Alto | Temporizador e instalación / docs §8 | Se pierde el servidor; en el nuevo, el instalador genera otra `RESTIC_PASSWORD` y la guía no dice que hay que poner la guardada para leer el repositorio de restic | pendiente | |
| R1-03 | 1 | Riesgo Alto | Decisiones 2 / `copia-base.sh` paso 8 | Con un destino que no permite borrar, como propone el spec, `forget --prune` falla cada noche y la unidad queda en `failed` para siempre | pendiente | |
| R1-04 | 1 | Riesgo Alto | Intención frente a «Para quien construya» | Se promete un ensayo de la restauración en el servidor, pero el criterio de hecho excluye producción y nada lo hace seguir; el «ensayado» del issue queda sin comprobar | pendiente | |
| R1-05 | 1 | Riesgo Alto | Anti-objetivos frente a `ensayar-restauracion.sh` | El ensayo en producción lee el contenido entero de todas las tablas (`md5` de las filas), no solo los recuentos: contradice el anti-objetivo y carga la base | pendiente | |
| R1-06 | 1 | Riesgo Alto | Pruebas, `tests/comprobar_copia.sh` | Al ejecutarlo en el VPS faltan el `.env` y el stack (solo los prepara el CI); con la base de producción en el mismo VPS, un `DALE_DIR` equivocado leería o restauraría contra producción | pendiente | |
| R1-07 | 1 | Menor | Decisiones 8 / issue | El criterio «una prueba en el CI» se acepta con la salida pegada a mano porque Actions no tiene presupuesto: no se puede comprobar en el CI | pendiente | |
| R1-08 | 1 | Menor | Decisiones 8 | Se dice que #22 recoge el presupuesto de Actions, pero #22 trata de proteger la rama principal | pendiente | |
| R1-09 | 1 | Menor | Enfoques 1 frente a Diseño | Se elige restic, entre otras cosas, porque comprueba el repositorio con `check`, pero ningún paso ni la guía ejecutan `restic check` | pendiente | |
| R1-10 | 1 | Menor | `dale-copia.service` | `Nice=10` e `IOSchedulingClass=idle` solo afectan al cliente docker: `pg_dump` corre en el contenedor `db` y no hereda esa prioridad | pendiente | |
