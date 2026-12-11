# Roadmap

Cada fase deja algo que el equipo puede usar. El orden pone primero lo seguro (Telegram,
Facebook) y deja para después lo arriesgado (WhatsApp no oficial) y lo que depende de
datos reales (calibrar el lector). El razonamiento está en
[investigacion.md](investigacion.md).

## Fase 0: decisiones y cuentas (antes de programar)

- Responder las preguntas abiertas de la investigación: campos del formulario, cuentas de
  cada red, postura sobre WhatsApp y fuentes a seguir.
- Crear el bot de Telegram y la app de Meta (acceso estándar) y comprobar que la cuenta de
  Instagram es profesional y está vinculada a la página.
- Elegir el VPS y el dominio.

**Hecho cuando** hay un ejemplo real de publicación y credenciales de prueba para
Telegram y Facebook.

## Fase 1: esqueleto y publicador en borrador

- Proyecto Django con uv, Postgres y Docker Compose; CI con tests y linters.
- Usuarios (inicio de sesión; sin roles finos).
- Formulario fijo de publicación, lista de publicaciones y estados `borrador`.
- Plantillas por red con vista previa: Telegram (HTML), WhatsApp (su marcado), Facebook
  (texto plano) e Instagram (pie + imagen-tarjeta).
- Botón «copiar» por red: ya sirve a mano aunque no haya ninguna integración.

**Hecho cuando** el equipo rellena el formulario y obtiene el texto listo para cada red.

## Fase 2: publicar y programar en Telegram

- Worker con cola en Postgres; estados `programada → publicando → publicada | fallida`,
  reintentos y registro de cada envío.
- Conector de Telegram (Bot API): texto e imagen en canal o grupo.
- Configuración de destinos desde la web.

**Hecho cuando** una publicación programada sale sola en el canal de pruebas.

## Fase 3: Facebook e Instagram

- Conexión con Meta (tokens de página de larga duración, renovación y aviso si caducan).
- Conector de página de Facebook y conector de Instagram (contenedor + publicación), con
  imágenes servidas en una URL pública.
- Control de la cuota de Instagram antes de programar.

**Hecho cuando** una misma publicación sale programada en Telegram, Facebook e Instagram.

## Fase 4: WhatsApp

- Primero, una prueba en un canal de pruebas: texto, imagen con pie y formato, y que un
  administrador que no es propietario pueda publicar desde el dispositivo vinculado, con la
  versión de WAHA que se vaya a desplegar ([whatsapp.md](whatsapp.md#recomendación)).
- Según lo decidido en la fase 0: WAHA con el motor GOWS en Docker y un número dedicado
  (publicación en el canal, ritmo moderado, alerta si la sesión se cae) o solo el botón
  «copiar». Se recomienda que el propietario del canal sea una cuenta de confianza y que el
  número dedicado entre como administrador; lo decide el equipo.
- Panel con el estado de la sesión de WhatsApp y reconexión por QR desde la web.

**Hecho cuando** una publicación llega al canal de pruebas, o el equipo decide
quedarse con la copia manual.

## Fase 5: lector, primera versión (Telegram)

- Contenedor Telethon con una cuenta dedicada que se une a los canales y grupos elegidos.
- Tabla de fuentes con filtros por palabra clave o expresión regular.
- Clasificación con DeepSeek (salida JSON) y bandeja de propuestas en la web: aceptar
  (abre el formulario relleno), corregir o descartar.

**Hecho cuando** las propuestas de un día real llegan a la bandeja.

## Fase 6: calibrar

- Guardar cada decisión del equipo como etiqueta; medir precisión y exhaustividad por
  fuente y por umbral de confianza.
- Ajustar el prompt, los filtros y el umbral con esos datos; tener un juego de ejemplos fijo
  para no empeorar al cambiar el prompt.
- Controlar el gasto del LLM por día.

**Hecho cuando** hay una cifra de precisión aceptada por el equipo y un umbral fijado con
datos.

## Fase 7: más fuentes

- Instagram por Business Discovery (cuentas profesionales, consulta periódica).
- Facebook solo si compensa el trámite de Page Public Content Access (revisión de Meta y
  empresa verificada).

## Fuera del alcance por ahora

- Roles y permisos finos (se pidió «sistema de usuarios, permisos no tanto»).
- Métricas de alcance de lo publicado.
- *Scraping* de Facebook o Instagram fuera de las API oficiales.
