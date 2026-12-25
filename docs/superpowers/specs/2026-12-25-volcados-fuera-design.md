# Volcados y copias del `.env` fuera de la imagen y del repositorio (issue #21)

Diseño corto. Petición `e8ffba3b` · tarea `dddf3322`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). Arregla el defecto
`85be6dd5` de la tarea `dd96b279` (#6, PR #12). Revisado en una ronda
(`reviews/2026-12-25-volcados-fuera-design.review.md`).

## Intención

La sección 8 de `docs/despliegue.md` («Migrar a un servidor nuevo») escribe `dale.dump` en
`/srv/apps/dale`, que es el checkout, y en el servidor nuevo construye la imagen (paso 4,
`docker compose up -d --build`) antes de borrarlo (paso 6). El `Dockerfile` hace
`COPY --chown=dale:dale . .` y `.dockerignore` solo excluye `.git .venv .env docs .worktrees
.superpowers __pycache__ *.pyc estaticos`: el volcado, con todas las cuentas y, más adelante, los
tokens de Meta, queda en una capa de la imagen `dale-web` hasta que se reconstruya y se purgue la
vieja. Lo mismo pasa con cualquier copia del `.env` que no se llame exactamente `.env`
(`.env.bak`, `.env~`). Y git no ignora `*.dump`: un `git add .` lo subiría a un repositorio
público.

Lo que se quiere es que eso no pueda pasar por descuido: que la imagen solo reciba lo que la web
necesita para arrancar, que git ignore los volcados y que la guía no deje nunca un volcado dentro
del proyecto.

## Objetivos

- Con volcados y copias del `.env` presentes en el proyecto al construir, con el nombre que sea
  y en la carpeta que sea, ninguno existe dentro del contenedor.
- Git ignora los volcados (`*.dump`, `*.sql`, `*.sql.gz`) y toda variante del fichero de entorno
  salvo `.env.example`, en cualquier carpeta.
- La guía de migración escribe, copia, lee y borra el volcado fuera de `/srv/apps/dale`.
- Hay tres comprobaciones: una ligera en la orden local del proyecto (qué recibe Docker), una con
  la imagen real que ejecutan el job `docker` del CI y quien construya, y una de git.

## No objetivos

- Las copias de seguridad periódicas: son el issue #19, que guardará sus copias con esta misma
  regla (fuera del checkout).
- Purgar imágenes viejas del servidor. La auditoría listó el contenido de `dale-web:latest` en
  producción y no había ningún volcado; no hay nada que limpiar hoy.
- Impedir un `git add -f`: git no lo permite y no se intenta.
- Cambiar el `Dockerfile` (sigue con `COPY . .`).

## Anti-objetivos

- **Romper la imagen por quitarle algo que necesita.** Si la lista de lo que entra se queda
  corta, la web no arranca. Por eso la prueba exige que cada fichero que sigue git esté en la
  imagen, salvo los de una lista explícita de lo que no va: un fichero o una carpeta nuevos
  obligan a decidir.
- Construir la imagen entera en la orden de cada día: el VPS tiene poco disco y la puerta tiene
  que seguir siendo ligera. La imagen real se comprueba con un script aparte.

## Enfoques

1. **`.dockerignore` como lista de lo que entra, por carpeta y por extensión (elegido).** Empieza
   por `*` y vuelve a admitir solo los ficheros de raíz que usa la web y, dentro de las carpetas
   de código, solo las extensiones que la web usa (`.py`, las plantillas `.html`, el `.sh` de
   arranque). Un volcado con cualquier nombre (`copia.backup`, `dale-2026.pgsql`, `datos.tar`),
   en la raíz o dentro de `dale/`, se queda fuera sin tener que preverlo. El precio: una carpeta o
   una extensión nuevas (estáticos `.css`, por ejemplo) hay que añadirlas; la prueba lo detecta.
2. Ampliar la lista de exclusiones, como propuso la auditoría (`*.dump`, `*.sql`, `.env*` con
   `!.env.example`, `tests`, `.github`, `.claude`). Más corto, pero solo cubre los nombres
   previstos: un volcado llamado de otra forma vuelve a entrar. Descartado.
3. Copiar carpetas concretas en el `Dockerfile` en vez de `COPY . .`. Repite la lista en el
   `Dockerfile` y, al copiar carpetas enteras, cualquier fichero suelto dentro de ellas sigue
   entrando. Descartado.

## Diseño

### `.dockerignore`

```text
# Solo entra lo que la web necesita, por carpeta y por extensión. Todo lo demás (volcados,
# copias del .env, docs, tests, .git…) se queda fuera aunque esté en la carpeta del proyecto.
# Una app, una carpeta o una extensión nuevas se añaden aquí con su «!»; la prueba
# tests/test_contexto_imagen.py falla mientras falten.
*
!manage.py
!pyproject.toml
!uv.lock
!.python-version
!docker/*.sh
!dale/**/*.py
!paginas/**/*.py
!salud/**/*.py
!paginas/templates/**/*.html

# Aunque tengan una extensión admitida
**/.env*
```

Comprobado en el VPS con BuildKit (2026-12-25): con trampas `dale.dump`, `copia.sql`, `.env`,
`.env.bak`, `.env~`, `dale/olvidado.dump`, `dale/.env.bak`, `dale/copia.backup`,
`paginas/datos.tar`, `paginas/templates/x.sql.gz` y `docker/dump.sql`, el contexto solo tiene los
ficheros de código que sigue git, y un `.py` en una subcarpeta nueva (`salud/sub/m.py`) sí entra.
`__pycache__` y `*.pyc` ya no hacen falta: no tienen extensión admitida. La sintaxis exacta queda
a quien construya; la prueba es la que manda.

### `.gitignore`

- Se cambia `.env` y `.env.*` por `.env*` (cubre también `.env~` y `.envrc`, en cualquier
  carpeta) y se mantiene `!.env.example`.
- Se añaden `*.dump`, `*.sql` y `*.sql.gz` con un comentario: «Volcados de la base: nunca en el
  repositorio (es público)». Hoy no hay ningún `.sql` en el repositorio.

### `docs/despliegue.md`, sección 8

- Una frase al principio de la sección: el volcado y cualquier copia del `.env` van siempre fuera
  de `/srv/apps/dale`, porque todo lo que hay en esa carpeta es candidato a entrar en git o en la
  imagen.
- Servidor viejo: el volcado va a `~/dale.dump`, fuera del checkout:
  `(umask 077 && docker compose exec -T db sh -c 'pg_dump …' > ~/dale.dump)`.
- Copiarlo con `scp ~/dale.dump <servidor-nuevo>:` (queda en el `~` del usuario remoto) y, en el
  servidor nuevo, `chmod 600 ~/dale.dump` y `ls -l ~/dale.dump` (`-rw-------`), para no depender de
  cómo lo cree `scp`.
- Servidor nuevo, paso 3: `pg_restore … < ~/dale.dump`.
- Paso 6: `rm ~/dale.dump` en los dos servidores.
- Junto a «El `.env` no se sube nunca a git» (sección 3): si hace falta una copia del `.env` antes
  de editarlo, se hace fuera del proyecto y con `umask 077`, por ejemplo
  `(umask 077 && cp .env ~/dale.env.bak)`.

## Pruebas

### Contexto de construcción, en la orden local (`tests/test_contexto_imagen.py`)

- Se salta solo si no hay daemon o no hay BuildKit: `docker info` o `docker buildx version`
  devuelven distinto de 0 (o no existe `docker`). Si los dos responden, cualquier fallo del
  `docker build` hace **fallar** la prueba, nunca saltarla.
- Copia a `tmp_path` los ficheros que sigue git (`git ls-files`, con su contenido del árbol de
  trabajo, incluido el `.dockerignore`) y añade las trampas de arriba (nombres previstos y no
  previstos, en la raíz y dentro de las carpetas de código).
- Exporta el contexto tal como lo ve Docker, sin descargar nada ni construir la imagen real:
  `docker build -f - --output type=local,dest=<salida> <copia>` con el Dockerfile
  `FROM scratch` / `COPY . /` por la entrada estándar.
- Comprueba que ninguna trampa está en la salida.
- Comprueba que **cada fichero que sigue git** está en la salida, salvo los de una lista explícita
  en la propia prueba de lo que no va a la imagen: las carpetas `docs/`, `tests/`, `.github/` y
  `.claude/` y los ficheros de raíz `.dockerignore`, `.gitignore`, `.env.example`, `AGENTS.md`,
  `README.md`, `LICENSE`, `Dockerfile`, `compose.yaml` y `compose.produccion.yaml`. Un fichero
  nuevo fuera de esa lista que no llegue a la imagen (una carpeta `templates/` de proyecto, un
  `.css`) hace fallar la prueba hasta que se admite en `.dockerignore` o se añade a la lista.

### Imagen real (`tests/comprobar_imagen.sh`)

- Script de shell (`set -eu`) que copia los ficheros que sigue git a un directorio temporal, pone
  las mismas trampas (incluidos `.env` y `.env.bak`), construye la imagen con una etiqueta propia
  (`dale-web:comprobacion`) y, con `docker run --rm --entrypoint sh`, comprueba que ninguna trampa
  existe bajo `/app`. Después ejecuta en la misma imagen `python manage.py check` con
  `--env-file .env.example` (sin base: `check` no se conecta), para saber que la imagen tiene lo
  que Django necesita para cargar. Al salir, con `trap`, borra el directorio temporal y la imagen.
  Imprime qué comprobó y termina con una línea de recuento.
- Vive en `tests/` porque no debe ir dentro de la imagen.
- El job `docker` de `.github/workflows/ci.yml` lo ejecuta como paso propio, antes de construir y
  arrancar con compose. El arranque de humo que ya existe confirma que la imagen con la lista de
  lo que entra sigue arrancando con gunicorn y la base.
- No entra en la orden de cada día (construye la imagen entera). **Quien construya lo ejecuta en
  local una vez, obligatoriamente, y pega la salida en el PR.** `python:3.12-slim` ya está en el
  VPS; solo se descarga la imagen de `uv`, pequeña.

### Git (en `tests/test_contexto_imagen.py` o en un fichero hermano)

- `git check-ignore` en el repositorio devuelve que se ignoran `dale.dump`, `copia.sql`,
  `copia.sql.gz`, `.env`, `.env.bak`, `.env~`, `dale/.env.bak` y `dale/olvidado.dump`, y que
  `.env.example` no se ignora. No hace falta crear los ficheros: `check-ignore` trabaja con rutas.

Siguen pasando todas las pruebas existentes.

## Para quien construya

- Cómo se copian los ficheros a `tmp_path` (`git ls-files -z` y `shutil.copy2`, o
  `git ls-files -z | xargs -0 cp --parents`) queda a tu criterio, siempre que la copia lleve el
  contenido del árbol de trabajo y no el confirmado.
- La forma de la lista de lo que no va a la imagen (tupla de prefijos, conjunto de rutas) queda a
  tu criterio; tiene que ser una sola y legible.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios y `tests/comprobar_imagen.sh` termina bien en el VPS, con su
  salida en el PR.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #21.

1. **`.dockerignore` como lista de lo que entra, por carpeta y por extensión**, no como lista de
   exclusiones. La auditoría proponía ampliar las exclusiones; una lista de lo que entra deja
   fuera cualquier volcado o copia del `.env` sin importar su nombre ni su carpeta, que es lo que
   pide el issue («por descuido»). Tras la revisión (R1-02) se baja al nivel de extensión dentro
   de las carpetas de código. El coste (añadir cada carpeta o extensión nueva) lo vigila la
   prueba, que exige que todo lo que sigue git esté en la imagen salvo una lista explícita.
2. **El volcado de la migración va a `~/dale.dump`** en los dos servidores, como sugería la
   auditoría: está fuera del checkout y no necesita crear carpetas. Se crea con `umask 077` y en el
   servidor nuevo se fuerza `600` con `chmod`, así que no depende de los permisos del `~` ni de
   cómo lo cree `scp`.
3. **Dos comprobaciones de la imagen**: una ligera en la orden local que exporta el contexto con
   `FROM scratch` (sin descargas, segundos) y un script con la imagen real que llaman el CI y
   quien construya, una vez y de forma obligatoria (R1-01). El criterio del issue pide «en el
   CI»: el paso está en el job `docker`; mientras Actions no tenga presupuesto, la prueba de que
   funciona es la salida del script en el PR. Aquí no se abre un issue `necesita-david` por el
   presupuesto de Actions: afecta a todos los PR y lo recoge el trabajo de #22 (proteger la rama
   principal y exigir el CI).
4. **Git ignora también `*.sql` y `*.sql.gz`**, no solo `*.dump`: son las otras dos formas
   habituales de un volcado de Postgres y el repositorio no tiene ninguno.
5. **`.env*` con `!.env.example`** en `.gitignore` y como exclusión final en `.dockerignore`, para
   cubrir copias de editor (`.env~`) que `.env.*` no cubría.
6. **No se abre un issue para purgar imágenes del servidor**: la auditoría ya listó el contenido de
   la imagen en producción y no había volcado.
7. **El defecto ya estaba registrado** (`85be6dd5`, tarea `dd96b279`): el PR lo cita y no se abre
   otro.
