# dale-redes

Herramienta para que el equipo de DALE gestione sus publicaciones en redes sociales y
descubra eventos deportivos leyendo otras redes.

Estado: **esqueleto en marcha** (Django, Postgres y CI). Aún no hay pantallas.

Licencia: [AGPL-3.0](LICENSE).

## Qué hará

- **Publicador web con usuarios.** Un formulario fijo por publicación que se convierte en
  plantilla con el mismo estilo siempre, adaptada al formato de cada red. Borradores,
  publicación inmediata y programada en Telegram, Facebook, Instagram y WhatsApp.
- **Lector de redes.** Sigue canales, grupos y cuentas, filtra lo que llega y pide a un LLM
  (DeepSeek) que detecte eventos deportivos; las propuestas aparecen en el publicador para
  que el equipo las revise.
- **Un VPS** con Docker Compose: la web, la base de datos, el worker que publica y lee, y
  los conectores de cada red.

## Documentos

- [Investigación de viabilidad](docs/investigacion.md): qué permite cada red, riesgos,
  alternativas y arquitectura propuesta.
- [Roadmap](docs/roadmap.md): fases, de la fase 0 (decisiones y cuentas) al lector
  calibrado.
- [Cuentas por red](docs/redes.md): qué cuenta pedir en cada red y cómo conectarla para
  publicar y para leer, con fuentes y fecha de consulta.
- [Decisiones](docs/decisiones.md): las respuestas de la fase 0 (licencia, dominio,
  servidor, WhatsApp, cuentas, orden del lector y campos del formulario).
- [Despliegue](docs/despliegue.md): cómo poner DALE en un servidor con Docker detrás del Caddy
  compartido (HTTPS), actualizarlo y migrarlo a otro servidor.

## Desarrollo

Hace falta Docker con Compose.

```bash
cp .env.example .env
docker compose up
```

La web queda en <http://127.0.0.1:8000/salud/>, que responde `{"ok": true}` si la web y la
base funcionan. Solo escucha en `127.0.0.1`; el puerto se cambia con `PUERTO` en `.env`.

Para pasar las pruebas hace falta [uv](https://docs.astral.sh/uv/) y un Postgres. Uno
desechable, en un puerto libre:

```bash
docker run -d --rm --name dale-pg-pruebas -e POSTGRES_USER=dale -e POSTGRES_PASSWORD=dale \
  -e POSTGRES_DB=dale -p 127.0.0.1:55440:5432 postgres:17
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55440 POSTGRES_USER=dale POSTGRES_PASSWORD=dale \
  POSTGRES_DB=dale DJANGO_DEBUG=1 DJANGO_SECRET_KEY=pruebas
uv run pytest
uv run ruff check . && uv run ruff format --check .
docker stop dale-pg-pruebas
```

## La rama main está protegida

Un ruleset de GitHub (`proteger-main`, definido en `.github/proteger-main.json`) rechaza el
push directo, el push forzado y el borrado de `main`, también para la cuenta administradora.
Todo cambio entra por pull request, sin revisores obligatorios.

- Reaplicar o volver a activar la protección (conserva si el CI se exige):
  `sh .github/proteger-main.sh`
- Comprobar que está activa: `sh tests/comprobar_proteccion.sh` (solo lectura) y
  `sh tests/comprobar_proteccion.sh --en-vivo` (intenta los tres empujes prohibidos con commits
  vacíos y debe verlos rechazados; nunca fuerza).
- Exigir el CI en verde cuando Actions vuelva a tener presupuesto (#30):
  `sh .github/proteger-main.sh --con-ci`; `--sin-ci` lo quita. Hacen falta `gh` y `jq`.
- Emergencia: `sh .github/proteger-main.sh --desactivar` (o Settings → Rules → Rulesets →
  `proteger-main` → Enforcement: Disabled). Al terminar, `sh .github/proteger-main.sh`.

## Resumen de la investigación

Detalle, fuentes y fechas de consulta en [redes.md](docs/redes.md).

| Red | Publicar | Leer |
|---|---|---|
| Telegram | Sí (Bot API oficial) | Sí (Telethon, cuenta dedicada) |
| Facebook (página) | Sí (Graph API, acceso estándar para la página propia) | Difícil: Page Public Content Access (revisión de Meta y empresa verificada) o servicio de pago |
| Instagram | Sí, siempre con imagen | Parcial: Business Discovery (solo cuentas profesionales) o servicio de pago |
| WhatsApp | Solo por vía no oficial (WAHA), con riesgo de bloqueo del número | — |

## Método de trabajo

Cada petición se parte en issues y cada issue se trabaja en su rama y su PR, con el
método de delfoss.
