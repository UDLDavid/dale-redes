# Volcados y copias del `.env` fuera de la imagen y del repositorio (issue #21)

Diseño corto. Petición `e8ffba3b` · tarea `dddf3322`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). Arregla el defecto
`85be6dd5` de la tarea `dd96b279` (#6, PR #12).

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

- Con un volcado y una copia del `.env` presentes en el proyecto al construir, ninguno de los dos
  existe dentro del contenedor.
- Git ignora los volcados (`*.dump`, `*.sql`, `*.sql.gz`) y toda variante del fichero de entorno
  salvo `.env.example`.
- La guía de migración escribe, copia, lee y borra el volcado fuera de `/srv/apps/dale`.
- Hay una prueba que lo comprueba en la orden local del proyecto (sin depender de GitHub Actions)
  y otra en el job `docker` del CI.

## No objetivos

- Las copias de seguridad periódicas: son el issue #19, que guardará sus copias con esta misma
  regla (fuera del checkout).
- Purgar imágenes viejas del servidor. La auditoría listó el contenido de `dale-web:latest` en
  producción y no había ningún volcado; no hay nada que limpiar hoy.
- Impedir un `git add -f`: git no lo permite y no se intenta.
- Cambiar el `Dockerfile` (sigue con `COPY . .`).

## Anti-objetivos

- **Romper la imagen por quitarle algo que necesita.** Si la lista de lo que entra se queda
  corta, la web no arranca. Por eso la prueba comprueba también que lo necesario sí está, incluido
  cualquier paquete de Python nuevo de primer nivel.
- Una prueba que descargue imágenes o construya la imagen entera en la orden local: el VPS tiene
  poco disco y la puerta tiene que seguir siendo ligera.

## Enfoques

1. **`.dockerignore` como lista de lo que entra (elegido).** Empieza por `*` y vuelve a admitir
   solo lo que la web usa: `dale`, `paginas`, `salud`, `docker`, `manage.py`, `pyproject.toml`,
   `uv.lock` y `.python-version`. Al final, unas exclusiones que valen también dentro de esas
   carpetas (volcados, `.env*`, cachés de Python). Un volcado con cualquier nombre (`copia.backup`,
   `dale-2026.pgsql`, `datos.tar`) se queda fuera sin tener que preverlo. El precio: una app de
   Django nueva en otra carpeta hay que añadirla a la lista; la prueba lo detecta (ver Pruebas) y
   el arranque de humo del CI también.
2. Ampliar la lista de exclusiones, como propuso la auditoría (`*.dump`, `*.sql`, `.env*` con
   `!.env.example`, `tests`, `.github`, `.claude`). Más corto, pero solo cubre los nombres
   previstos: un volcado llamado de otra forma vuelve a entrar. Descartado.
3. Copiar carpetas concretas en el `Dockerfile` en vez de `COPY . .`. Equivale al primero en lo
   que acaba en la imagen, pero el contexto entero (con el volcado) se sigue enviando al
   constructor y queda en su caché. Descartado.

## Diseño

### `.dockerignore`

```text
# Solo entra lo que la web necesita. Todo lo demás (volcados, copias del .env, docs, tests,
# .git…) se queda fuera aunque esté en la carpeta del proyecto.
*
!dale
!paginas
!salud
!docker
!manage.py
!pyproject.toml
!uv.lock
!.python-version

# Aunque estén dentro de una carpeta admitida
**/*.dump
**/*.sql
**/*.sql.gz
**/.env*
**/__pycache__
**/*.pyc
```

Un comentario en la cabecera dice que una app nueva de primer nivel se añade aquí con su `!`.
La sintaxis exacta (con o sin barra final) la decide quien construya; la prueba es la que manda.

### `.gitignore`

- Se cambia `.env` y `.env.*` por `.env*` (cubre también `.env~` y `.envrc`) y se mantiene
  `!.env.example`.
- Se añaden `*.dump`, `*.sql` y `*.sql.gz` con un comentario: «Volcados de la base: nunca en el
  repositorio (es público)». Hoy no hay ningún `.sql` en el repositorio.

### `docs/despliegue.md`, sección 8

- Servidor viejo: el volcado va a `~/dale.dump`, fuera del checkout:
  `(umask 077 && docker compose exec -T db sh -c 'pg_dump …' > ~/dale.dump)`.
- Copiarlo con `scp ~/dale.dump <servidor-nuevo>:` (queda en el `~` del usuario remoto).
- Servidor nuevo, paso 3: `pg_restore … < ~/dale.dump`.
- Paso 6: `rm ~/dale.dump` en los dos servidores.
- Una frase al principio de la sección: el volcado y cualquier copia del `.env` van siempre fuera
  de `/srv/apps/dale`, porque todo lo que hay en esa carpeta es candidato a entrar en la imagen o
  en git.
- Junto a «El `.env` no se sube nunca a git» (sección 3): si hace falta una copia del `.env` antes
  de editarlo, se hace fuera del proyecto y con `umask 077`, por ejemplo
  `(umask 077 && cp .env ~/dale.env.bak)`.

## Pruebas

- Nuevo `tests/test_contexto_imagen.py`, con el mismo `skipif` de docker que
  `tests/test_compose_produccion.py`:
  - Copia a `tmp_path` los ficheros que sigue git (`git ls-files`, con su contenido del árbol de
    trabajo) y añade trampas: `dale.dump`, `copia.sql`, `.env`, `.env.bak`, `.env~`,
    `dale/olvidado.dump` y `dale/.env.bak`.
  - Exporta el contexto tal como lo ve Docker, sin descargar nada ni construir la imagen real:
    `docker build -f - --output type=local,dest=<salida> <copia>` con el Dockerfile
    `FROM scratch` / `COPY . /` por la entrada estándar.
  - Comprueba que ninguna trampa está en la salida.
  - Comprueba que sí están `manage.py`, `pyproject.toml`, `uv.lock`, `.python-version`,
    `docker/arrancar.sh`, `dale/settings.py` y `paginas/templates/paginas/privacidad.html`, y
    además cada carpeta de primer nivel con `__init__.py` que siga git, salvo `tests` (así una
    app nueva olvidada en `.dockerignore` hace fallar la prueba).
- Job `docker` de `.github/workflows/ci.yml`: antes de construir, crear `dale.dump` y `.env.bak`
  vacíos; después del arranque de humo,
  `docker compose exec -T web sh -c 'test ! -e /app/dale.dump && test ! -e /app/.env.bak'`, con
  `docker compose logs` y `exit 1` si falla, como los pasos de al lado. El arranque de humo que ya
  existe confirma que la imagen con la lista de lo que entra sigue arrancando.
- Una prueba de git: `git check-ignore` de `dale.dump`, `copia.sql`, `.env.bak` y `.env~` en el
  repositorio devuelve que se ignoran, y `.env.example` no.
- Siguen pasando todas las pruebas existentes.

## Para quien construya

- Comprobado al escribir este diseño (2026-12-25, en el VPS): con el `.dockerignore` de arriba y
  las trampas creadas, la exportación con `FROM scratch` da 18 ficheros (los de `dale`,
  `paginas`, `salud`, `docker`, `manage.py`, `pyproject.toml`, `uv.lock` y `.python-version`) y
  ninguna trampa. El propio `.dockerignore` no aparece en la salida, y es lo esperado.
- Cómo se copian los ficheros a `tmp_path` (`git ls-files -z` y `shutil.copy2`, o un
  `git archive` si se prefiere el contenido confirmado) queda a tu criterio, siempre que la copia
  incluya el `.dockerignore` del árbol de trabajo.
- Si `docker build --output` no está disponible (BuildKit apagado), la prueba se salta con un
  motivo claro en vez de fallar.
- Comprueba a mano una vez que la imagen completa arranca (`docker compose up -d --build --wait`
  y `curl /salud/`) si el disco lo permite; si no, déjalo al job `docker` del CI y dilo en el PR.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #21.

1. **`.dockerignore` como lista de lo que entra, no como lista de exclusiones.** La auditoría
   proponía ampliar las exclusiones; una lista de lo que entra deja fuera cualquier volcado o copia
   del `.env` sin importar su nombre, que es lo que pide el issue («por descuido»). El coste (añadir
   cada app nueva) lo vigila la prueba.
2. **El volcado de la migración va a `~/dale.dump`** en los dos servidores, como sugería la
   auditoría: está fuera del checkout, no necesita crear carpetas y el `~` de un usuario normal no
   lo lee nadie más.
3. **La prueba local exporta el contexto de construcción con `FROM scratch`** en vez de construir
   la imagen: no descarga nada, tarda segundos y comprueba lo mismo que importa (qué recibe
   Docker). La comprobación dentro del contenedor real queda en el job `docker` del CI, como pide
   el issue, aunque hoy Actions no corra por falta de presupuesto.
4. **Git ignora también `*.sql` y `*.sql.gz`**, no solo `*.dump`: son las otras dos formas
   habituales de un volcado de Postgres y el repositorio no tiene ninguno.
5. **`.env*` con `!.env.example` en los dos ficheros**, para cubrir copias de editor (`.env~`) que
   `.env.*` no cubría.
6. **No se abre un issue para purgar imágenes del servidor**: la auditoría ya listó el contenido de
   la imagen en producción y no había volcado.
7. **El defecto ya estaba registrado** (`85be6dd5`, tarea `dd96b279`): el PR lo cita y no se abre
   otro.
