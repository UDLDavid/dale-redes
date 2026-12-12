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
   acordada y la que se despliega igual en el VPS actual y en el definitivo.
2. Django con SQLite para empezar y Postgres después: más simple hoy, pero la cola de tareas
   de la fase 2 va sobre Postgres y obligaría a migrar. Descartado.
3. Plantilla de proyecto de terceros (cookiecutter-django y similares): trae mucho que no se
   pidió (Celery, Redis, roles). Descartado.

## Diseño

- **Versiones:** Python 3.12, Django 5.2 LTS, psycopg 3, dependencias con uv (`pyproject.toml`
  y `uv.lock`). Servidor gunicorn; estáticos con whitenoise.
- **Configuración por variables de entorno**, documentadas en `.env.example`:
  `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
  `DATABASE_URL` (o las variables `POSTGRES_*`), `PUERTO`. Sin `DJANGO_SECRET_KEY` y con
  `DEBUG` apagado, la aplicación no arranca.
- **Idioma y hora:** `LANGUAGE_CODE = "es"`, `TIME_ZONE = "America/Havana"`, `USE_TZ = True`.
- **Salud:** `GET /salud/` hace una consulta trivial a la base y responde
  `{"ok": true}` con 200; si la base no responde, `{"ok": false}` con 503. No pide sesión.
- **Docker Compose:**
  - `db`: `postgres:17`, volumen con nombre para los datos y `healthcheck` con
    `pg_isready`; sin puertos publicados.
  - `web`: imagen construida desde el `Dockerfile` del repo; espera a que `db` esté sana,
    aplica migraciones, recoge estáticos y arranca gunicorn. Publica
    `127.0.0.1:${PUERTO:-8000}:8000`.
- **CI (GitHub Actions)**, en cada PR y en cada push a `main`:
  - `ruff check` y `ruff format --check`;
  - `pytest` (con pytest-django) contra un servicio Postgres 17;
  - `docker build` de la imagen.
- **Pruebas mínimas:** la salud responde 200 con la base viva y 503 cuando la consulta falla;
  la configuración se niega a arrancar sin clave secreta en producción.
- **README:** cómo arrancar en local con `docker compose up` y cómo pasar las pruebas.

## Lo que queda al constructor

Nombres del paquete del proyecto y de los módulos, forma exacta del `Dockerfile` (multietapa o
no), cómo se leen las variables de entorno (biblioteca pequeña o código propio) y la
estructura de las pruebas.
