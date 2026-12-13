# Política de privacidad con DALE como cartelera (issue #14)

Diseño corto. Petición `8a4af2ea`. Aprobado por la persona el 2026-12-13.

## Intención

La página `/privacidad/` decía que DALE es «la herramienta interna de un equipo» y no
mencionaba los anuncios recogidos de otras redes ni el servicio de inteligencia artificial
que los lee. DALE es una cartelera de eventos deportivos de Cuba: el equipo publica en su web
y en sus redes los anuncios de gimnasios, clubes y organizaciones, y el lector (fase 5)
recogerá anuncios de Facebook, Instagram y, en fases posteriores, grupos de WhatsApp y
Telegram. Meta revisará la app con esta URL, así que la página tiene que describir
lo que DALE hace.

## Objetivos

- Sustituir el texto de la página por el aprobado (abajo), con los mismos apartados y
  anclajes.
- Mantener el correo configurable (`DALE_CONTACTO_PRIVACIDAD`), la fecha de actualización y
  la página sin recursos externos.

## No objetivos

- La web pública con usuarios, suscripciones y notificaciones: se añade a la política cuando
  exista.
- Cambios en la vista, la URL, los estilos o los ajustes.

## Anti-objetivos

- **No mencionar la publicidad.** En la web y las redes de DALE puede haber anuncios de pago
  (gimnasios, eventos de pago), pero la persona no quiere decirlo de forma explícita. La
  página no dice «publicidad» ni promete que no la haya. «Anuncios deportivos» cubre ambos
  casos.
- No prometer nada que deje de ser verdad con anuncios de pago: la única garantía es que la
  aplicación no usa analítica de terceros.
- **No nombrar WhatsApp como fuente.** Leer sus grupos exige un cliente no oficial, que
  WhatsApp prohíbe ([whatsapp.md](../../whatsapp.md)), y Meta revisa esta URL. La página habla
  de «las redes sociales», sin nombrar ninguna como fuente: cubre todas las previstas y no
  hay que tocarla con cada fuente nueva (decisión de la persona, 2026-12-13, hallazgos
  R1-01 y R1-02 de la revisión).

## Enfoques

1. **Sustituir el texto de la plantilla y ajustar las pruebas (elegido).** Es contenido
   estático; la vista ya pasa el correo.
2. Guardar el texto en la base de datos o en un ajuste para editarlo sin desplegar.
   Descartado: la política cambia pocas veces y cada cambio debe quedar en el historial.

## Texto aprobado

Los `id` de las secciones no cambian: `que-es`, `datos`, `uso`, `comparticion`,
`borrar-datos`, `contacto`.

**Qué es DALE** (`que-es`)
DALE es una cartelera de eventos deportivos de Cuba. Reúne los anuncios de gimnasios, clubes
y organizaciones deportivas y los publica en su web y en sus redes sociales. Esta aplicación
es la herramienta interna con la que el equipo de DALE prepara y publica esos anuncios.

**Qué datos guarda** (`datos`)
- Las cuentas de los miembros del equipo.
- Los anuncios: los que escribe el equipo y los que recoge de las redes sociales, en
  publicaciones públicas y grupos de gimnasios, clubes y organizaciones deportivas. Pueden
  incluir el nombre de la organización, imágenes y los datos de contacto que se publicaron
  para difundir el evento. De los grupos, DALE solo guarda los mensajes que anuncian un
  evento.
- Los tokens de acceso que genera un miembro del equipo al conectar las cuentas de DALE en
  cada red (Facebook, Instagram y las que se añadan). Sirven para publicar en esas cuentas
  y para consultar publicaciones públicas de otras cuentas; no dan acceso a sus mensajes ni
  a lo que no hayan hecho público.

**Para qué los usa** (`uso`)
Para preparar y difundir anuncios deportivos en la web y las redes de DALE. Esta aplicación
no usa analítica de terceros.

**Con quién los comparte** (`comparticion`)
No se venden. Cada red social recibe lo que se publica en ella. Los mensajes recogidos que
pasan un filtro de palabras clave (su texto, sus imágenes y los datos de contacto que
incluyan) se envían a un servicio externo de inteligencia artificial, que decide si
anuncian un evento y extrae sus datos. No se comparten con nadie más.

**Cómo pedir que se borren tus datos** (`borrar-datos`)
Escribe a *(correo de contacto, enlace `mailto:`)*.
- Si eres del equipo: borramos tu cuenta y los tokens de acceso que generaste. También
  puedes quitar el acceso de DALE desde la configuración de cada red.
- Si eres una organización o apareces en un anuncio: borramos de DALE tus anuncios y los
  datos tuyos que contengan, y los retiramos de sus redes.

Lo hacemos en un plazo máximo de 30 días.

**Contacto** (`contacto`): el correo, como hoy.

Fecha: «Última actualización: 13 de diciembre de 2026.»

## Pruebas

- La prueba de los datos que guarda busca «cuentas», «anuncios» y «tokens» (antes
  «publicaciones»).
- Nueva: la página menciona el servicio de inteligencia artificial.
- Nueva: la página no menciona la publicidad: sin distinguir mayúsculas, no aparecen
  «publicidad», «publicitari» ni «de pago».
- Nueva: la página no nombra WhatsApp ni Telegram (sin distinguir mayúsculas) y dice que
  los anuncios se recogen «de las redes sociales».
- Siguen las de 200, HEAD, POST 405, correo, `#borrar-datos` con «30 días», sin recursos
  externos y HTTPS detrás de Caddy.

## Para quien construya

- Mantener el HTML y el CSS actuales; solo cambia el contenido de `<main>`.
- Hecho cuando las pruebas pasan, `ruff` está limpio y la página responde 200 con el texto
  nuevo.
