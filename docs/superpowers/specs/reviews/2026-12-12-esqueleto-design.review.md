# Registro de revisión: 2026-12-12-esqueleto-design

id | ronda | severidad | ubicación | hallazgo | estado | resolución
---|---|---|---|---|---|---
R1-01 | 1 | Riesgo Alto | Diseño › Configuración por variables de entorno | `DJANGO_DEBUG` sin valor por defecto: o un despliegue sin `.env` arranca con DEBUG, o `docker compose up` local falla | aceptado | `DJANGO_DEBUG` falso por defecto; `.env.example` lo pone a verdadero con clave de desarrollo y el arranque local es `cp .env.example .env` + `docker compose up`
R1-02 | 1 | Riesgo Alto | Diseño › Configuración por variables de entorno | `DATABASE_URL` y `POSTGRES_PASSWORD` pueden divergir y la web falla la autenticación | aceptado | Se quita `DATABASE_URL`: la web arma la conexión solo con las `POSTGRES_*` que usa `db` (`POSTGRES_HOST` por defecto `db`)
R1-03 | 1 | Menor | Diseño › Salud | Base colgada: la consulta espera sin límite, gunicorn mata al worker y no llega el 503 | aceptado | Tiempo de espera corto (~3 s) en conexión y consulta, por debajo del `timeout` de gunicorn
R1-04 | 1 | Menor | Diseño › Docker Compose | Sin política de reinicio: tras reiniciar el VPS o una migración fallida no vuelven | aceptado | `restart: unless-stopped` en `db` y `web`
R1-05 | 1 | Menor | Enfoques | «Se despliega igual» en ambos VPS choca con el Caddy existente en el 80 del actual | aceptado | Redactado: misma imagen y mismo `compose`; la exposición en cada VPS la decide el #6
R1-06 | 1 | Menor | Diseño › CI | CI no comprueba `uv.lock` ni que compose arranque y la salud responda | aceptado | Añadidos `uv lock --check` y arranque de humo (`docker compose up -d --wait` + `GET /salud/` 200)

Ronda 1: sin verificar: 3 (healthcheck `pg_isready` sin `-h` durante initdb; tzdata en `python:3.12-slim`; `/salud/` si el #7 activa `LoginRequiredMiddleware`). Línea final B=0 A=2 M=4 omitidos=0, cuadra con el recuento.
