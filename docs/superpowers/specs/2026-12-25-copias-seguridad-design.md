# Copias de seguridad periódicas de la base, fuera del proyecto y fuera del servidor (issue #19)

Diseño completo. Petición `e8ffba3b` · tarea `08f7089a`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). No es el arreglo de un
fallo: es infraestructura que falta, así que no hay defecto de delfoss que citar. Revisado en una
ronda (`reviews/2026-12-25-copias-seguridad-design.review.md`).

## Intención

DALE está en producción con la base en el volumen de Docker `datos-postgres` y no hay ninguna
copia. Los próximos issues guardan cuentas, eventos y, más adelante, los tokens de Meta: si el
volumen se corrompe, alguien lo borra con un `docker compose down -v` o se pierde el servidor,
se pierde todo. Una copia en el mismo servidor solo cubre los dos primeros casos.

Lo que se quiere es que, sin que nadie se acuerde de hacerlo, cada día quede una copia de la base
y del `.env` fuera del proyecto, con permisos restringidos y una retención definida, y otra fuera
del servidor, cifrada; y que la restauración esté escrita y se pruebe de verdad: en este issue,
con una copia y una restauración reales sobre un stack desechable; en el servidor, con el ensayo
que hace David al instalar (issue #28, porque aplicar en producción es cosa suya).

El `.env` va con el volcado porque sin él la copia no sirve entera: guarda `DJANGO_SECRET_KEY`
(sesiones y, cuando lleguen, lo que se cifre con ella) y la configuración del servidor.

## Objetivos

- Un temporizador de systemd ejecuta cada día una copia que deja, en `/srv/copias/dale/` (fuera de
  `/srv/apps/dale`), una carpeta por copia con el volcado de la base y la copia del `.env`, la
  carpeta con permisos `700` y los ficheros con `600`.
- La copia local tiene una retención definida: se guardan las 7 últimas copias completas.
- Cada copia se sube, cifrada, a un repositorio de restic fuera del servidor, con retención
  definida (7 diarias, 5 semanales, 12 mensuales), o sin retención desde el servidor si el
  destino no permite borrar.
- Si falla cualquier paso, o falta el destino fuera del servidor, la ejecución termina con error y
  la unidad de systemd queda en `failed`; una copia a medias nunca pasa por buena ni borra las
  anteriores, y dos ejecuciones a la vez no se pisan.
- Un script de ensayo restaura un volcado (el último local, el último de fuera del servidor o uno
  dado) en un Postgres desechable, sin tocar la base de producción, y lo compara tabla a tabla con
  la base en marcha.
- `docs/despliegue.md` describe la instalación, el temporizador, la copia del `.env`, el destino
  fuera del servidor, cómo restaurar (también en un servidor nuevo, con la contraseña guardada) y
  el ensayo.
- Una prueba en el job `docker` del CI hace una copia real con un stack de compose propio y
  desechable, la restaura en una base nueva y comprueba que coincide; pruebas ligeras en la orden
  local cubren la lógica del script sin Docker.

## No objetivos

- Elegir el destino fuera del servidor y darle credenciales: lo decide David en #27. El diseño
  admite cualquier repositorio de restic (SFTP, S3, B2, rclone).
- Instalar nada en el servidor de producción ni ensayar contra él: el repositorio trae los scripts
  y la guía; aplicarlos y hacer el primer ensayo es cosa de David (#28).
- Avisos activos cuando una copia falla (correo, Telegram): la unidad queda en `failed` y se ve con
  `systemctl --failed`. Cómo quiere enterarse David va en #27.
- Copias del volumen de Caddy u otros servicios del servidor.
- Copias continuas (WAL, recuperación a un instante): para el volumen de DALE basta un volcado
  diario.

## Anti-objetivos

- **Una copia que existe pero no se puede restaurar.** Por eso se valida cada volcado al hacerlo
  (`pg_restore --list`), el ensayo restaura de verdad, el ensayo remoto empieza con `restic check`
  y la guía insiste en guardar la contraseña de restic fuera del servidor: si se pierde el
  servidor con la única copia de la contraseña, la copia de fuera no sirve.
- **Un fallo silencioso.** Ninguna ruta del script termina en 0 sin copia local completa y subida
  fuera del servidor.
- **Tocar la base de producción al ensayar.** El ensayo restaura en un contenedor desechable, nunca
  en el clúster de `db`. A la base en marcha solo se le piden recuentos de filas por tabla; la
  huella del contenido de cada tabla solo se calcula con `--estricto`, que es para el stack
  desechable de las pruebas.
- **Que una prueba alcance la base de producción.** `tests/comprobar_copia.sh` levanta su propio
  stack con un nombre de proyecto de compose propio, en una copia temporal del repositorio, y se
  niega a seguir si algo apunta fuera de ella.
- **Dejar volcados o copias del `.env` dentro de `/srv/apps/dale`** (la regla de #21): nada del
  script escribe ahí.
- Cargar la orden local de cada día con Docker: la prueba con el stack real va en un script aparte,
  como `tests/comprobar_imagen.sh`.

## Enfoques

1. **Volcado local con `pg_dump` y subida con restic (elegido).** Un script de shell hace el volcado
   dentro del contenedor `db` (como la sección 8 de la guía), copia el `.env`, valida, aplica la
   retención local y sube la carpeta de la copia a un repositorio de restic. restic cifra en el
   cliente, admite casi cualquier destino (SFTP a otra máquina, S3, B2, rclone), aplica la
   retención remota con `forget --prune` y comprueba el repositorio con `check` (lo usa el ensayo
   remoto). Una sola herramienta nueva en el servidor (`apt install restic`). El precio: una
   contraseña más que guardar fuera del servidor.
2. Volcado local, cifrado con `age` a una clave pública y subida con `rclone` o `rsync`. La clave
   privada nunca está en el servidor, que es una ventaja; pero hay que montar a mano la retención
   remota y la comprobación, y son dos herramientas en vez de una. Descartado.
3. `rsync` del volcado a otra máquina por SSH, sin cifrar. Lo más simple, pero deja la base y el
   `.env` en claro en un tercer sitio y ata el diseño a una máquina concreta. Descartado.
4. Un contenedor de copias en `compose.yaml` (con cron dentro). Lo ejecutaría `docker compose up`
   sin instalar nada, pero el issue pide un temporizador del servidor, mezcla las copias con el
   despliegue de la web y un fallo queda escondido en los logs de un contenedor. Descartado.

## Diseño

### Ficheros nuevos

Una carpeta `servidor/` con lo que se ejecuta en el servidor y no va a la imagen:

- `servidor/copia-base.sh`: hace una copia (o, con `iniciar`, crea el repositorio de restic).
- `servidor/ensayar-restauracion.sh`: el ensayo de restauración.
- `servidor/instalar-copias.sh`: la instalación, con `sudo`.
- `servidor/dale-copia.service` y `servidor/dale-copia.timer`: las unidades de systemd, como
  plantillas con el usuario y la ruta del checkout por sustituir.
- `servidor/copias.conf.ejemplo`: la configuración de ejemplo.

`servidor/` se añade a `FUERA_DE_LA_IMAGEN` en `tests/test_contexto_imagen.py`; el `.dockerignore`
ya lo deja fuera.

### Configuración

Un fichero de variables `KEY=valor`, por defecto `/etc/dale-copias.conf` (se puede cambiar con
`DALE_COPIAS_CONF`), con dueño el usuario que despliega y modo `600`. Los dos scripts lo cargan
solos si existe (`set -a; . fichero`), así que la ejecución a mano y la del temporizador son la
misma. Lo que fija el fichero manda sobre el entorno; las pruebas siempre apuntan
`DALE_COPIAS_CONF` a un fichero suyo, para no leer nunca el de `/etc`. Variables:

| Variable | Por defecto | Qué es |
|---|---|---|
| `DALE_DIR` | la carpeta padre del script | el checkout (`/srv/apps/dale`) |
| `COPIAS_DIR` | `/srv/copias/dale` | dónde quedan las copias locales |
| `RETENCION_LOCAL` | `7` | cuántas copias completas locales se guardan |
| `RESTIC_REPOSITORY` | vacío | el destino fuera del servidor |
| `RESTIC_PASSWORD` | vacío | la contraseña del repositorio de restic |
| `RESTIC_RETENCION` | `--keep-daily 7 --keep-weekly 5 --keep-monthly 12` si no está definida | la retención remota; **definida y vacía**, el servidor no borra nada fuera (destino sin borrado) |
| credenciales del destino | — | las que pida restic (`AWS_*`, `B2_*`…); con SFTP, la clave SSH del usuario |

El usuario que despliega está en el grupo `docker`, que equivale a root en ese servidor: proteger
la configuración de ese usuario sería apariencia. Por eso es suya, con `600`, y no de root.

### `servidor/copia-base.sh`

`set -eu` y `umask 077` al principio. Pasos, en este orden:

1. Carga la configuración y comprueba que `DALE_DIR/.env` existe; si no, termina con error y dice
   qué falta. Si `COPIAS_DIR` no existe la crea (con el `umask 077`, queda en `700`); en el
   servidor ya la crea el instalador.
2. **Cerrojo**: toma `flock` sobre `COPIAS_DIR/.cerrojo` esperando como mucho 15 minutos
   (`flock -w 900`). Si no lo consigue, termina con error («otra copia sigue en marcha») sin tocar
   nada. Todo lo que sigue, incluida la limpieza de `.parcial`, pasa con el cerrojo tomado, así
   que una copia a mano y la del temporizador se ponen en fila en vez de pisarse.
3. Crea `COPIAS_DIR/<sello>.parcial/` (`<sello>` = `AAAAMMDD-HHMMSS` en UTC) con `mkdir` sin
   `-p`: si ya existe esa carpeta o una copia completa con ese sello, termina con error en vez de
   escribir encima.
4. Volcado, desde `DALE_DIR` para que valga `COMPOSE_FILE` del `.env`:
   `docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > …/dale.dump`.
5. Copia del `.env`: `cp DALE_DIR/.env …/dale.env`.
6. Validación: `dale.dump` no está vacío y `pg_restore --list` lo lee (dentro del contenedor `db`,
   con el fichero por la entrada estándar).
7. Renombra `<sello>.parcial` a `<sello>`: solo entonces la copia cuenta como completa.
8. Retención local: de las carpetas de `COPIAS_DIR` cuyo nombre es exactamente un sello, conserva
   las `RETENCION_LOCAL` más recientes y borra las demás. Borra también las `*.parcial` que queden
   (con el cerrojo tomado, solo pueden ser de ejecuciones que murieron). No toca ningún otro
   nombre. Por número y no por fecha, para que un temporizador parado semanas no se quede sin
   copias al volver.
9. Fuera del servidor: si `RESTIC_REPOSITORY` está vacío, imprime «Copia local hecha, pero falta el
   destino fuera del servidor (RESTIC_REPOSITORY)» y termina con código 3. Si no, desde
   `COPIAS_DIR` (para que las rutas del repositorio sean relativas y estables):
   `restic backup --host dale --tag dale <sello>`. Después, salvo que `RESTIC_RETENCION` esté
   definida y vacía, `restic forget --tag dale --group-by host,tags --prune $RESTIC_RETENCION`.
   El `--group-by` es imprescindible: por defecto restic agrupa por rutas, cada copia tiene una
   ruta distinta (`<sello>`) y la retención no borraría nunca nada. El `--host dale` fijo hace
   que las instantáneas de un servidor anterior (con otro nombre de máquina) caigan en el mismo
   grupo y la retención también las alcance tras una migración.
10. Imprime un resumen de una línea: sello, tamaño del volcado, copias locales guardadas, si subió y
    si aplicó la retención remota.

Si un paso del 4 al 6 falla, la carpeta `.parcial` se borra (con `trap`) y no se aplica la
retención: las copias anteriores quedan intactas. Si falla restic, la copia local ya está completa
y retenida, y el script termina con error.

Con el argumento `iniciar`, el script solo carga la configuración y ejecuta `restic init` (para el
primer uso del destino; sobre un repositorio que ya existe, restic se niega, así que no hay riesgo
de pisarlo). Cualquier otro argumento es un error de uso.

### `servidor/ensayar-restauracion.sh`

`ensayar-restauracion.sh [--estricto] [--remoto | <carpeta de copia o fichero .dump>]`

- Sin origen: la copia local completa más reciente de `COPIAS_DIR`.
- `--remoto`: primero `restic check` (si falla, termina con error); después
  `restic restore latest --host dale --tag dale` a una carpeta temporal con `700` dentro de
  `COPIAS_DIR` (no en `/tmp`, que puede ser de todos), que se borra al salir. El script busca
  `dale.dump` y `dale.env` dentro de lo restaurado en vez de suponer la ruta exacta (restic puede
  conservar la ruta relativa o la absoluta según la versión).
- Arranca un `postgres` desechable con `docker run -d --rm`, sin puertos publicados y con una
  contraseña aleatoria que no se imprime. La imagen es la del servicio `db` de `compose.yaml`
  (hoy `postgres:17`, que ya está en el servidor). Espera a `pg_isready` con un límite de tiempo y
  restaura con `pg_restore --no-owner --no-privileges --exit-on-error`. El contenedor se para al
  salir (`trap`), pase lo que pase.
- Compara cada tabla del esquema `public` de la base restaurada con la base en marcha (leída con
  `docker compose exec -T db psql` desde `DALE_DIR`). Sin `--estricto`, solo el número de filas;
  con `--estricto`, también una huella del contenido (por ejemplo, `md5` de las filas como texto,
  ordenadas), en las dos bases. Imprime una línea por tabla («igual» o «cambió») y un recuento
  final.
- Si la copia trae `dale.env`, dice si es idéntico al `.env` en marcha (`cmp -s`), sin imprimir
  su contenido.
- Termina con error si la restauración falla o si los conjuntos de tablas no coinciden. Con
  `--estricto`, también si alguna tabla cambió o el `.env` difiere. Sin él, una tabla que cambió
  es esperable en producción (se escribió después del volcado) y solo se informa.

### Temporizador e instalación

`dale-copia.timer`: `OnCalendar=*-*-* 03:30:00`, `RandomizedDelaySec=15min`, `Persistent=true`
(si el servidor estaba apagado a esa hora, la copia se hace al arrancar).

`dale-copia.service`: `Type=oneshot`, `User=<usuario>`,
`ExecStart=<checkout>/servidor/copia-base.sh`. Sin ajustes de prioridad (`Nice`, `IOScheduling…`):
solo afectarían al cliente `docker`, no al `pg_dump` que corre dentro de `db`, y la base es
pequeña. Ejecuta el script del checkout, así que `git pull` lo actualiza.

`servidor/instalar-copias.sh` (con `sudo`, idempotente):

- Usa `SUDO_USER` como usuario (se niega si no hay `SUDO_USER` o es root) y la carpeta padre del
  script como checkout.
- Crea `/srv/copias/dale` con dueño el usuario y `700` (y `/srv/copias` si falta).
- Si no existe `/etc/dale-copias.conf`, lo crea desde `copias.conf.ejemplo`, con dueño el usuario,
  `600`, y genera `RESTIC_PASSWORD` con `openssl rand -hex 32` directamente al fichero, sin
  imprimirla. **Si ya existe, no lo toca** (ni la contraseña): así, en un servidor nuevo, se crea
  antes con la contraseña guardada y el instalador la respeta. Al terminar dice cuál de los dos
  casos fue.
- Escribe las dos unidades en `/etc/systemd/system/` sustituyendo usuario y ruta,
  `systemctl daemon-reload` y `systemctl enable --now dale-copia.timer`.
- Avisa de que falta `apt install restic` si `restic` no está, y termina con un resumen de lo que
  hizo y lo que falta (destino, guardar la contraseña, `iniciar` solo si el repositorio es nuevo).

### `docs/despliegue.md`

Una sección nueva, «Copias de seguridad», tras «Bloqueo por intentos fallidos» (7b):

- Qué se copia (base y `.env`), dónde, con qué permisos, cada cuánto y con qué retención, local y
  fuera del servidor.
- Instalación: `sudo apt install restic`, `sudo servidor/instalar-copias.sh`, rellenar
  `RESTIC_REPOSITORY` y las credenciales del destino en `/etc/dale-copias.conf` (con un ejemplo de
  SFTP y otro de S3/B2), `servidor/copia-base.sh iniciar`, y una primera copia con
  `sudo systemctl start dale-copia.service`.
- **Guardar la contraseña de restic fuera del servidor**, en el gestor de contraseñas de David,
  junto con las credenciales del destino: sin ellas, la copia de fuera no se puede leer. Cómo verla
  una vez para copiarla: `grep RESTIC_PASSWORD /etc/dale-copias.conf`.
- Destino sin borrado: `RESTIC_RETENCION=` (definida y vacía) en la configuración, y la retención
  (`restic forget --tag dale --group-by host,tags --prune …`) se lanza desde otra máquina con
  credenciales que sí pueden borrar.
- Cómo ver que funciona: `systemctl list-timers dale-copia.timer`,
  `systemctl status dale-copia.service`, `journalctl -u dale-copia.service`, `systemctl --failed`,
  `ls -l /srv/copias/dale` y `restic snapshots` (con la configuración cargada).
- Restaurar en producción: primero una copia del estado actual (`servidor/copia-base.sh`; si el
  temporizador está copiando, espera a que acabe gracias al cerrojo), después
  `docker compose stop web`, `pg_restore --clean --if-exists --no-owner` del
  `/srv/copias/dale/<sello>/dale.dump` elegido dentro de `db` (como el paso 3 de la sección 8), y
  `docker compose start web`. El `.env` se recupera de `dale.env` de la misma copia solo si hace
  falta.
- **Ensayo de restauración**: tras instalar (#28) y después una vez al trimestre,
  `servidor/ensayar-restauracion.sh --remoto` (la prueba de que la copia de fuera sirve), y qué
  salida esperar.
- La sección 8 («Migrar a un servidor nuevo» y, con ella, «el servidor se ha perdido») añade los
  pasos para partir de la copia de fuera: instalar restic, **crear `/etc/dale-copias.conf` a mano
  con la `RESTIC_PASSWORD` y las credenciales guardadas en el gestor de contraseñas, antes del
  instalador** (que entonces no genera otra), `restic restore latest --host dale --tag dale` a
  una carpeta fuera de `/srv/apps/dale`, el `.env` de `dale.env` y el volcado por el paso 3 de esa
  sección. No se ejecuta `iniciar`: el repositorio ya existe.

### Pruebas

**En la orden local (`tests/test_copias.py`), sin Docker ni restic.** Ejecutan
`servidor/copia-base.sh` con un `docker` y un `restic` falsos al principio del `PATH` (scripts que
escriben lo que les piden y anotan sus argumentos en un fichero), `DALE_DIR` y `COPIAS_DIR` en
`tmp_path` y `DALE_COPIAS_CONF` apuntando a un fichero de la prueba. Comprueban:

- Una copia correcta deja `COPIAS_DIR/<sello>/` con `700`, `dale.dump` y `dale.env` con `600`, el
  `.env` idéntico al original y ninguna `.parcial`.
- Con 9 copias anteriores (y una carpeta con otro nombre), quedan las 7 más recientes y la de otro
  nombre sigue ahí.
- Si el volcado falla (el `docker` falso termina con error) o sale vacío: código distinto de 0,
  ninguna carpeta nueva ni `.parcial`, y las copias anteriores intactas.
- Con el cerrojo tomado por otro proceso (la prueba lo toma con `flock` y un límite de espera
  corto, que el script admite por una variable solo para pruebas o por configuración), el script
  termina con error, no crea nada y no borra la `.parcial` que había.
- Sin `RESTIC_REPOSITORY`: la copia local queda completa, el código es 3 y la salida nombra
  `RESTIC_REPOSITORY`; restic no se llama.
- Con `RESTIC_REPOSITORY`: restic recibe `backup --host dale --tag dale <sello>` y después
  `forget --tag dale --group-by host,tags --prune` con la retención; con `RESTIC_RETENCION=`
  (vacía) no se llama a `forget`; si restic falla, el código es distinto de 0 y la copia local
  sigue.
- `iniciar` llama a `restic init`; un argumento desconocido es un error de uso.
- Las unidades de `servidor/` ejecutan `servidor/copia-base.sh` y el temporizador tiene
  `Persistent=true`; la imagen que usa el ensayo coincide con la de `db` en `compose.yaml`.

**Con un stack real y desechable (`tests/comprobar_copia.sh`), en el job `docker` del CI.** No
depende de lo que haya preparado el job ni de nada del servidor:

1. Copia los ficheros que sigue git a una carpeta temporal (como `tests/comprobar_imagen.sh`), crea
   allí su `.env` desde `.env.example` y usa un nombre de proyecto de compose propio
   (`COMPOSE_PROJECT_NAME=dale-comprobar-copia-<pid>`). Solo levanta el servicio `db`
   (`docker compose up -d --wait db`): no construye la imagen de la web ni publica puertos.
2. Salvaguarda: antes de tocar nada, comprueba que `DALE_DIR` es su carpeta temporal y que el
   contenedor `db` al que va a hablar pertenece a su proyecto de compose; si no, termina con error.
   Su configuración (`DALE_COPIAS_CONF`) es un fichero temporal: nunca lee `/etc/dale-copias.conf`.
3. Mete datos con `psql` en la base de prueba: un par de tablas con tipos variados (texto con
   comillas y saltos de línea, `NULL`, `json`, `bytea`, fechas) y varias filas.
4. Ejecuta `servidor/copia-base.sh` con `COPIAS_DIR` y un repositorio de restic local en carpetas
   temporales y una contraseña aleatoria; comprueba permisos (`700`/`600`) y que hay una
   instantánea. Ejecuta una segunda copia con `RESTIC_RETENCION=--keep-last 1` y comprueba que
   queda una sola instantánea (la retención remota agrupa bien).
5. Ejecuta `servidor/ensayar-restauracion.sh --estricto` sobre la copia local y después
   `--estricto --remoto`: las dos restauran en una base nueva y coinciden tabla a tabla, en filas
   y contenido, con la de origen, y el `.env` coincide.
6. Al salir (`trap`), `docker compose down -v` de su proyecto y borra lo temporal. Termina con una
   línea de recuento.

En el CI, un paso instala restic (`sudo apt-get install -y restic`) y otro ejecuta el script; como
no usa el stack del job, puede ir antes o después del arranque de humo. No entra en la orden de
cada día. **Quien construya lo ejecuta en local una vez, obligatoriamente, y pega la salida en el
PR**, como con `tests/comprobar_imagen.sh`: `postgres:17` ya está en el VPS y restic es un binario
pequeño que se puede bajar a una carpeta temporal solo para la prueba. Gracias al punto 2, puede
ejecutarse en el VPS aunque allí corra la base de producción.

Siguen pasando todas las pruebas existentes.

## Para quien construya

- La forma exacta de la huella por tabla (una consulta generada con `\gexec`, un bloque `DO`, una
  función en el script) queda a tu criterio, siempre que compare todas las tablas de `public`, que
  el resultado no dependa del orden físico de las filas y que sin `--estricto` a la base en marcha
  solo se le pidan recuentos.
- Cómo se espera a que el Postgres desechable esté listo queda a tu criterio; con límite de
  tiempo, para que el ensayo no se cuelgue.
- Cómo sacan los scripts la imagen de `db` (`docker compose config --images`, una variable con
  `postgres:17` comprobada por la prueba) queda a tu criterio.
- Si el `docker` falso de las pruebas distingue `pg_dump` de `pg_restore --list` por sus
  argumentos o por variables de entorno queda a tu criterio. Lo mismo, el nombre de la variable
  que acorta la espera del cerrojo en las pruebas.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios, `tests/comprobar_copia.sh` y `tests/comprobar_imagen.sh`
  terminan bien en el VPS con su salida en el PR, y la guía describe todo lo de arriba. Nada se
  instala ni se ejecuta contra producción: el ensayo en el servidor lo sigue el issue #28, que el
  PR menciona.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #19.

1. **restic para la copia fuera del servidor**, sobre un volcado local con `pg_dump`. Cifra en el
   cliente, sirve para cualquier destino y trae la retención y la comprobación; las alternativas
   (`age` + `rclone`, `rsync` sin cifrar, un contenedor con cron) piden montar a mano lo que restic
   ya hace, dejan los datos en claro o esconden los fallos.
2. **El destino concreto lo elige David**, en el issue `necesita-david` #27: el diseño funciona con
   cualquiera, y sin él la copia local ya se hace y la unidad queda en `failed` para que se note
   que falta. No bloquea este issue porque, según las notas de la tanda, aplicar en el servidor es
   cosa de David y el repositorio solo trae scripts y guía. En ese issue van también cómo quiere
   enterarse de una copia fallida y si quiere un destino que no permita borrar; para ese caso,
   `RESTIC_RETENCION=` (vacía) desactiva la retención desde el servidor (R1-03).
3. **Copias locales en `/srv/copias/dale/`**, una carpeta por copia con sello UTC, `700`/`600`,
   fuera de `/srv/apps/dale` (regla de #21). Junto a `/srv/apps`, en el mismo disco; la pérdida del
   disco la cubre la copia de fuera.
4. **Retención: 7 copias locales por número** (no por fecha, para no quedarse sin copias si el
   temporizador se para) y **7 diarias, 5 semanales y 12 mensuales fuera del servidor**, agrupadas
   por un `--host dale` fijo y la etiqueta, para que sobrevivan a un cambio de servidor. La base
   es pequeña y el VPS tiene poco disco: siete volcados locales sobran para un error reciente, y la
   historia larga queda fuera, deduplicada.
5. **Temporizador de systemd diario a las 03:30 con `Persistent=true`**, como pide el issue
   («temporizador»), con unidades de sistema que corren como el usuario que despliega e instalador
   idempotente con `sudo`. Sin `Nice` ni `IOSchedulingClass`, que no alcanzarían al `pg_dump`
   (R1-10).
6. **Una sola configuración, `/etc/dale-copias.conf`, del usuario que despliega con `600`**, que
   los scripts cargan solos: así la ejecución a mano es igual que la del temporizador. No se
   protege de ese usuario porque estar en el grupo `docker` ya equivale a root. El instalador no la
   toca si existe, y la guía de un servidor nuevo la crea antes con la contraseña guardada (R1-02).
7. **Cerrojo con `flock`** en la carpeta de copias, con espera de 15 minutos: una copia a mano
   (por ejemplo, antes de restaurar) espera a la del temporizador en vez de pisarla (R1-01).
8. **El ensayo restaura en un Postgres desechable, nunca en el contenedor `db`**. En producción a
   la base en marcha solo se le piden recuentos y una tabla que cambió desde el volcado solo se
   informa; `--estricto` (las pruebas) compara también el contenido y exige que todo coincida
   (R1-05). `--remoto` empieza por `restic check` (R1-09) y prueba la copia de fuera, que es la que
   importa si se pierde el servidor.
9. **El ensayo en el servidor lo hace David al instalar, y lo sigue el issue `necesita-david` #28**
   (R1-04): la IA no aplica nada en producción. En este issue la restauración se prueba de verdad
   con `tests/comprobar_copia.sh`, sobre un stack propio y desechable que nunca alcanza la base de
   producción aunque corra en el mismo VPS (R1-06).
10. **Dos niveles de prueba**, como en #21: la lógica del script en la orden local con `docker` y
    `restic` falsos, y la copia y restauración reales en el job `docker` del CI. **No se corrige
    R1-07**: el criterio del issue («una prueba en el CI») queda cumplido en el job; que hoy no se
    pueda ver en verde es la falta de presupuesto de Actions, que afecta a todos los PR y no se
    arregla desde aquí. Mientras dure, la prueba de que funciona es la salida del script pegada en
    el PR. El presupuesto no se abre aquí como `necesita-david`: es común a toda la tanda y queda
    junto al issue `necesita-david` sobre exigir el CI que deja el trabajo de #22 (que en sí trata
    de proteger la rama principal, R1-08).
11. **Sin avisos activos de fallo** en este issue: la unidad queda en `failed`; el canal de aviso lo
    decide David en #27.
12. **No hay defecto de delfoss**: el issue no es un fallo de código sino infraestructura que
    faltaba (así lo clasificó también la auditoría), y se dice en el issue.
