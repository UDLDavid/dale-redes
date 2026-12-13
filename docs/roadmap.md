# Roadmap

DALE es una cartelera de eventos deportivos de Cuba. Esta aplicación es para sus
administradores: preparan los anuncios y, con un botón, los publican en todas las redes. Más
adelante, también leerá eventos de las redes y los dejará en una bandeja, y habrá una web
pública con la cartelera, usuarios y suscripciones.

Cada fase deja algo que el equipo puede usar. El orden pone primero lo seguro (Telegram,
Facebook) y deja para después lo arriesgado (WhatsApp no oficial) y lo que depende de
datos reales (calibrar el lector). El razonamiento está en
[investigacion.md](investigacion.md).

## Fase 0: decisiones, servidor y cuentas

- **Hecho:** licencia (AGPL-3.0), dominio (un subdominio de `cubahelada.com`), postura sobre
  WhatsApp (canal y número dedicado), campos del formulario y orden del lector (Instagram y
  Facebook primero). Todo está en [decisiones.md](decisiones.md).
- **Hecho:** DALE está desplegado en el VPS actual, detrás de su Caddy
  ([despliegue.md](despliegue.md)), y la política de privacidad está publicada en
  `/privacidad/` (#6, #14).
- **Pendiente: las cuentas.** Hoy DALE solo tiene la de WhatsApp. La guía de cada una está en
  [redes.md](redes.md).
  - Meta: la página de Facebook de DALE, la cuenta de Instagram profesional vinculada a ella
    y la app de Meta con acceso estándar.
  - Telegram: el bot (BotFather). Falta decidir si DALE publica en un canal o en un grupo; se
    recomienda canal, porque solo publica DALE.
  - WhatsApp: el número dedicado y el canal.
  - Opcionales: Bluesky (con una contraseña de aplicación) y Threads (con la app de Meta).

**Hecho cuando** hay credenciales de prueba para Facebook e Instagram (y para Telegram, si ya
se decidió el canal o el grupo).

## Fase 1: esqueleto y publicador en borrador

- **Hecho:** proyecto Django con uv, Postgres y Docker Compose; CI con tests y linters (#5).
- Usuarios: inicio y cierre de sesión, sin roles finos (#7).
- **El evento, aparte de sus publicaciones.** El formulario fijo guarda un evento (título,
  días, precios, lugares, contacto, imagen) y de él salen las publicaciones de cada red. Así
  la web pública (fase 8) usa los mismos eventos. Lista de eventos y estado `borrador` (#8).
- Plantillas por red con vista previa: Telegram (HTML), WhatsApp (su marcado), Facebook
  (texto plano) e Instagram (pie + imagen-tarjeta) (#9, #10).
- Botón «copiar» por red: ya sirve a mano aunque no haya ninguna integración (#9).
- **Imágenes con URL pública.** Las imágenes subidas se guardan en un volumen y se sirven en
  una URL pública, con un nombre que no se pueda adivinar, porque las de los borradores aún
  no se han decidido publicar. Instagram solo acepta un JPEG en una URL pública. La
  migración de [despliegue.md](despliegue.md) pasa a copiar también ese volumen.
- **Copias de seguridad** diarias de Postgres y de las imágenes, y una copia aparte del
  `.env` con sus claves, sin la que una restauración no arranca.

**Hecho cuando** el equipo rellena el formulario y obtiene el texto listo para cada red, el
evento queda guardado aparte de sus publicaciones, las imágenes se ven en su URL pública y
hay una copia de seguridad restaurada con éxito.

## Fase 2: publicar y programar en Telegram

- Worker con cola en Postgres; estados `programada → publicando → publicada | fallida`,
  reintentos y registro de cada envío.
- Conector de Telegram (Bot API): texto e imagen en canal o grupo.
- Configuración de destinos desde la web.
- Aviso al equipo cuando un envío falla.

**Hecho cuando** una publicación programada sale sola en el canal de pruebas.

## Fase 3: Facebook e Instagram

- Conexión con Meta: tokens de página de larga duración, renovación y aviso al equipo antes
  de que caduquen.
- Los tokens se guardan cifrados en la base de datos. La clave de cifrado va en el `.env`,
  entra en sus copias y es obligatoria en la migración: sin ella los tokens no se descifran.
- Conector de página de Facebook y conector de Instagram (contenedor + publicación), con las
  imágenes de la fase 1.
- Control de la cuota de Instagram antes de programar.
- Botón «publicar en todas»: publica en las redes conectadas en ese momento. WhatsApp entra
  cuando la fase 4 lo conecte; si se queda en la copia manual, queda fuera.
- Opcionales: Threads y Bluesky, si se abrieron sus cuentas.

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

## Fase 5: lector, primera versión (Instagram y Facebook)

- Empezar eligiendo la vía con [redes.md](redes.md) delante: la oficial (Business Discovery
  para Instagram; Page Public Content Access para Facebook, con revisión de Meta y empresa
  verificada) o un servicio de pago de extracción (Apify, como ejemplo). Se anota la
  elección en [decisiones.md](decisiones.md).
- La política de privacidad ya cubre la lectura de redes sociales y el servicio de IA (#14).
  Antes de leer fuentes ajenas y de pedir la revisión de Meta, se comprueba que siga
  describiendo lo que hace el lector y se corrige si no.
- Conector de la vía elegida y tabla de fuentes con filtros por palabra clave o expresión
  regular.
- Lectura de flyers: si una fuente publica el evento en una imagen, un modelo que lea
  imágenes (DeepSeek) saca los datos. Primero se comprueba con flyers reales.
- Clasificación con DeepSeek (salida JSON) y bandeja de propuestas en la web: aceptar
  (abre el formulario relleno), corregir o descartar.

**Hecho cuando** las propuestas de un día real de Instagram y Facebook llegan a la bandeja.

## Fase 6: calibrar

- Guardar cada decisión del equipo como etiqueta; medir precisión y exhaustividad por
  fuente y por umbral de confianza.
- Ajustar el prompt, los filtros y el umbral con esos datos; tener un juego de ejemplos fijo
  para no empeorar al cambiar el prompt.
- Controlar el gasto del LLM por día.

**Hecho cuando** hay una cifra de precisión aceptada por el equipo y un umbral fijado con
datos.

## Fase 7: más fuentes

- **Grupos de WhatsApp** con WAHA. Si la fase 4 se quedó con la copia manual, WAHA se
  despliega aquí solo para leer. Se usa un número distinto del que publica en el canal:
  [whatsapp.md](whatsapp.md) pide que ese solo publique, y un bloqueo por leer grupos no debe
  llevarse la publicación. Si el equipo decide usar el mismo número, arriesga la
  publicación. Antes de leer grupos se comprueba que la política de privacidad, que ya habla
  de grupos sin nombrar la red, siga siendo exacta.
- Telegram con Telethon: contenedor con una cuenta dedicada que se une a los canales y
  grupos elegidos.
- Facebook por la vía oficial (Page Public Content Access: revisión de Meta y empresa
  verificada), solo si compensa el trámite y no se eligió ya en la fase 5.

**Hecho cuando** las propuestas de un grupo de WhatsApp elegido llegan a la bandeja.

## Fase 8: web pública

- Cartelera pública con los eventos publicados, en el mismo proyecto Django: usa los eventos
  de la fase 1 y puede ir en otro subdominio.
- Usuarios, suscripciones a eventos y notificaciones.
- Antes de abrirla, se amplía la política de privacidad a los datos de sus usuarios.

**Hecho cuando** un visitante ve la cartelera y se suscribe a un evento.

## Fuera del alcance por ahora

- Roles y permisos finos (se pidió «sistema de usuarios, permisos no tanto»).
- Métricas de alcance de lo publicado.
- Nota: un servicio de pago de extracción para leer Instagram y Facebook ya no está fuera
  del alcance: es una de las dos vías que se deciden en la fase 5.
