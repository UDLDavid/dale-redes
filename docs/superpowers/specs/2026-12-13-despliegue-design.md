# Despliegue en el VPS actual y política de privacidad (issue #6)

Diseño corto, aprobado por David el 2026-12-13.

## Para qué

El equipo quiere un entorno real donde probar en cuanto tenga las cuentas y los números, sin esperar a
contratar el VPS definitivo. Meta pide una URL pública de política de privacidad (y otra de
instrucciones para borrar los datos) para dar de alta sus apps. El procedimiento tiene que quedar
escrito para repetirlo en el VPS nuevo.

**Hecho cuando** la web responde por HTTPS en `https://dale.cubahelada.com` desde fuera del VPS,
`/privacidad/` se abre sin iniciar sesión, y `docs/despliegue.md` permite reconstruir el entorno en
otro servidor.

## Datos fijados

- **Dominio:** `dale.cubahelada.com`. El DNS (registro `A` → IP del VPS) ya está puesto en el panel
  del registrador. `cubahelada.com` y `www` también apuntan al VPS y sirven una página
  «próximamente» de la heladería: eso está fuera de DALE y fuera del repo.
- **HTTPS:** lo da el Caddy compartido del VPS (contenedor `caddy`, red de Docker externa `web`,
  Caddyfile en `/srv/apps/caddy/Caddyfile`). No se añade otro proxy ni se abren puertos.
- **Correo de contacto de privacidad:** David ya lo eligió, pero puede cambiar, así que **no va en
  el código ni en el repo**: lo lee la configuración de una variable de entorno y solo vive en el
  `.env` del servidor.
- **Claves de producción** (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`): se generan en el VPS, en un
  `.env` con permisos `600`, y nunca entran en git ni en mensajes.

## Enfoques considerados

1. **La web se une a la red `web` de Caddy** con un archivo de Compose de producción que se suma al
   de siempre. Caddy hace `reverse_proxy` a un alias estable del contenedor. Es como ya están
   montados los otros servicios del VPS (reels). **Elegido.**
2. Caddy llega a un puerto publicado en el host a través de la puerta de enlace de Docker (como
   aegis). Obliga a publicar el puerto en una interfaz que no es `127.0.0.1` y ata la configuración a
   una IP interna de Docker. Descartado.
3. Un Caddy propio dentro del Compose de DALE. Chocaría con el Caddy que ya ocupa el 80 y el 443.
   Descartado.

## Qué se construye

### Ajustes de producción (`dale/settings.py`)

- Detrás de Caddy, Django debe saber que la petición llegó por HTTPS: `SECURE_PROXY_SSL_HEADER`
  con `X-Forwarded-Proto` (Caddy la envía).
- Con `DJANGO_DEBUG` apagado: cookies de sesión y CSRF solo por HTTPS. No se activa
  `SECURE_SSL_REDIRECT`: la redirección a HTTPS ya la hace Caddy, y la comprobación de salud
  interna del contenedor entra por HTTP a `127.0.0.1`.
- Nueva variable `DALE_CONTACTO_PRIVACIDAD` (correo). Obligatoria con `DJANGO_DEBUG` apagado, como
  ya pasa con `DJANGO_SECRET_KEY`; en desarrollo tiene un valor de ejemplo.
- `.env.example` documenta la variable nueva. Las pruebas de ajustes que arrancan con
  `DJANGO_DEBUG=0` deben pasar la variable.

### Página `/privacidad/`

- Pública (sin iniciar sesión), en español, HTML sencillo y legible en el móvil, sin recursos
  externos (ni fuentes ni scripts de terceros).
- Contenido:
  - qué es DALE: la herramienta interna de un equipo para preparar y publicar sus eventos en redes;
  - qué datos guarda: las cuentas de los miembros del equipo, las publicaciones que preparan
    (que pueden incluir datos de contacto del evento, pensados para publicarse) y los tokens de
    acceso a las redes conectadas (Facebook, Instagram y las que se añadan);
  - para qué los usa: solo para publicar lo que el equipo decide; no hay publicidad ni analítica
    de terceros;
  - que no se venden ni se comparten, salvo lo que se envía a cada red al publicar;
  - sección con ancla `#borrar-datos`, «Cómo pedir que se borren tus datos»: escribir al correo
    de contacto. Compromiso (decidido por David el 2026-12-13), con este sentido: «Si lo pides,
    borramos tu cuenta, los tokens de acceso y las publicaciones guardadas en DALE que contengan
    tus datos. Lo que ya se publicó en una red social, el equipo lo retira de esa red. Hacemos
    ambas cosas en un plazo máximo de 30 días.» También se puede quitar el acceso desde la
    configuración de la propia red. Esta sección es la URL de instrucciones de borrado de Meta
    (`https://dale.cubahelada.com/privacidad/#borrar-datos`);
  - el correo de contacto, que sale de `DALE_CONTACTO_PRIVACIDAD`;
  - fecha de la última actualización.
- Pruebas: responde 200 sin sesión, muestra el correo configurado y tiene el ancla de borrado.

### Compose de producción (`compose.produccion.yaml`)

- Se usa junto al de siempre: `docker compose -f compose.yaml -f compose.produccion.yaml up -d
  --build` (o con `COMPOSE_FILE` en el `.env`, si el constructor lo ve más limpio; que la guía diga
  cuál). Si se usa `COMPOSE_FILE`, va solo en el `.env` del servidor; en `.env.example`, como mucho
  comentada: CI copia ese archivo y en el runner no existe la red `web`.
- `web` se une también a la red externa `web`, con un alias estable (`dale-web`) para que Caddy no
  dependa del nombre del proyecto de Compose. El override lista en `web` las dos redes, `default` y
  `web`: si solo nombra `web`, el servicio sale de la red por defecto, no resuelve `db` y la
  migración del arranque falla.
- En producción `web` no publica puerto en el host.
- `db` se queda solo en la red interna de DALE.

### Guía `docs/despliegue.md`

Paso a paso para un servidor con Docker y el Caddy compartido:

0. Requisitos y cómo comprobarlos: Docker Compose ≥ 2.24 (por `!reset`; `docker compose version`),
   la red `web` (`docker network inspect web`; si falta, `docker network create web`) y un Caddy
   unido a ella que sirva el 80 y el 443. Para un servidor sin él, la guía da un `compose.yml` y un
   Caddyfile mínimos con el 80 y el 443 publicados directamente; el 443 vía OpenVPN → `8443` es
   cosa de este VPS y no se copia.
1. DNS: registro `A` de `dale` hacia la IP del servidor (y cómo comprobarlo con `dig`).
2. Clonar el repo en `/srv/apps/dale`.
3. Crear el `.env` desde `.env.example` con `umask 077`, generando las claves sin que se impriman
   (por ejemplo con `openssl rand`), y rellenar dominio, orígenes CSRF y correo de contacto.
4. Arrancar con los dos archivos de Compose y comprobar `/salud/` sin puerto publicado: que `web`
   queda `healthy` en `docker compose ps` (su comprobación de salud pide `/salud/`).
5. El bloque de Caddy (copiable) y cómo validarlo y recargarlo sin cortar los demás sitios. El
   Caddyfile está montado como archivo suelto, así que se edita en el sitio (añadir con `>>` o un
   editor que no guarde renombrando; nada de `sed -i`) y, antes de recargar, se comprueba que el
   contenedor ve el bloque nuevo (`docker exec caddy cat /etc/caddy/Caddyfile`) y que valida.
6. Comprobar desde fuera: `/salud/` y `/privacidad/` por HTTPS.
7. Actualizar: `git pull` y reconstruir.
8. Migrar al VPS nuevo: los mismos pasos más llevarse la base (`pg_dump` / restaurar) y cambiar el
   registro DNS. Orden: en el paso 4 se arranca solo `db`, se restaura el volcado y después se
   levanta `web`; si `web` arranca antes, migra la base vacía y la restauración choca con esas
   tablas.
9. Las URL que van a Meta: privacidad y borrado de datos.

## Puesta en marcha en este VPS

Después de integrar el PR, en la sesión principal (no en el worker): seguir la guía tal cual en
este VPS (es su primera prueba), generar el `.env` con las claves sin verlas, añadir el bloque
`dale.cubahelada.com` al Caddyfile con copia previa y editándolo en el sitio (paso 5 de la guía),
recargar Caddy y comprobar desde fuera.
Lo que falle de la guía se corrige en ella.

## Fuera de este issue

- Copias de seguridad automáticas de la base.
- Despliegue automático al integrar un PR.
- Página de inicio o de acceso para el equipo (llegan con los issues de la app).
- La página «próximamente» de `cubahelada.com`.

## Lo que queda al constructor

Nombres de la app y la plantilla de la página, el estilo de la página, la forma exacta de
`compose.produccion.yaml` (`!reset` de los puertos o equivalente) y si la guía usa `-f` o
`COMPOSE_FILE`.
