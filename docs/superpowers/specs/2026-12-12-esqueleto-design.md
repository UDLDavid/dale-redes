# Esqueleto del proyecto: Django, Postgres y CI

Issue #5 · petición `ec3ac41d` · 2026-12-12 · diseño corto, aprobado por la persona.

## Para qué

Es la base de todas las fases. El equipo quiere tener pronto algo en marcha (de momento en el
VPS actual) donde, en cuanto tenga las cuentas y los números, pueda probar que todo funciona.
Este issue no trae pantallas: solo deja la aplicación arrancando, comprobable y con CI.

## Objetivos

- `docker compose up` arranca la web y la base de datos.
- Una comprobación de salud dice si la web y la base responden.
- GitHub Actions pasa linters y pruebas en cada PR.

## Fuera de alcance

Worker y cola de tareas, Caddy y HTTPS (issue #6), HTMX y cualquier pantalla, usuarios
(issue #7), modelos de publicación (issue #8).

## Restricciones

- Pila ya decidida en [investigacion.md](../../investigacion.md#6-arquitectura-propuesta):
  Django, Postgres, Docker Compose, uv.
- El VPS actual comparte puertos con otros proyectos (un Caddy en el 80, otros Postgres): la
  web no publica puertos al exterior y la base no publica ninguno.
- Nada de secretos en el repositorio: solo `.env.example`.

## Enfoques

1. **Django + Postgres en Docker Compose, configuración por entorno** (elegido). Es la pila
   acordada y la misma imagen y el mismo `compose` sirven en el VPS actual y en el definitivo;
   cómo se expone la web en cada uno (el Caddy que ya hay en el actual o uno propio) lo
   decide el #6.
2. Django con SQLite para empezar y Postgres después: más simple hoy, pero la cola de tareas
   de la fase 2 va sobre Postgres y obligaría a migrar. Descartado.
3. Plantilla de proyecto de terceros (cookiecutter-django y similares): trae mucho que no se
   pidió (Celery, Redis, roles). Descartado.

## Diseño

- **Versiones:** Python 3.12, Django 5.2 LTS, psycopg 3, dependencias con uv (`pyproject.toml`
  y `uv.lock`). Servidor gunicorn; estáticos con whitenoise.
- **Configuración por variables de entorno**, documentadas en `.env.example`:
  `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
  `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` (por defecto `db`),
  `POSTGRES_PORT`, `PUERTO`. La conexión de la web se arma solo con esas `POSTGRES_*`, las
  mismas que usa el servicio `db`: no hay `DATABASE_URL`, así que no pueden divergir.
  `DJANGO_DEBUG` vale falso si no está definida; `.env.example` lo pone a verdadero y trae una
  clave de desarrollo, y en local se arranca con `cp .env.example .env` y `docker compose up`.
  Sin `DJANGO_SECRET_KEY` y con `DEBUG` apagado, la aplicación no arranca.
- **Idioma y hora:** `LANGUAGE_CODE = "es"`, `TIME_ZONE = "America/Havana"`, `USE_TZ = True`.
- **Salud:** `GET /salud/` hace una consulta trivial a la base y responde
  `{"ok": true}` con 200; si la base no responde, `{"ok": false}` con 503. No pide sesión.
  La conexión y la consulta llevan un tiempo de espera corto (unos 3 s, por debajo del
  `timeout` de gunicorn), para que una base colgada dé 503 y no un worker muerto.
- **Docker Compose:**
  - `db`: `postgres:17`, volumen con nombre para los datos y `healthcheck` con
    `pg_isready`; sin puertos publicados.
  - `web`: imagen construida desde el `Dockerfile` del repo; espera a que `db` esté sana,
    aplica migraciones, recoge estáticos y arranca gunicorn. Publica
    `127.0.0.1:${PUERTO:-8000}:8000`.
  - Los dos servicios llevan `restart: unless-stopped`, para volver solos tras reiniciar el
    VPS o si `web` cae al arrancar (por ejemplo, una migración fallida).
- **CI (GitHub Actions)**, en cada PR y en cada push a `main`:
  - `ruff check` y `ruff format --check`;
  - `pytest` (con pytest-django) contra un servicio Postgres 17;
  - `uv lock --check`, para que un `pyproject.toml` cambiado sin regenerar `uv.lock` falle;
  - `docker build` de la imagen;
  - arranque de humo: `cp .env.example .env`, `docker compose up -d --wait` y `GET /salud/`
    debe dar 200.
- **Pruebas mínimas:** la salud responde 200 con la base viva y 503 cuando la consulta falla;
  la configuración se niega a arrancar sin clave secreta en producción.
- **README:** cómo arrancar en local con `docker compose up` y cómo pasar las pruebas.

## Lo que queda al constructor

Nombres del paquete del proyecto y de los módulos, forma exacta del `Dockerfile` (multietapa o
no), cómo se leen las variables de entorno (biblioteca pequeña o código propio) y la
estructura de las pruebas.
