# Investigación de viabilidad

Fecha: 2026-12-11 (sección 7 actualizada el 2026-12-12). Las cuotas, precios y permisos de las plataformas cambian a menudo:
cada dato lleva su fuente y hay que volver a comprobarlo antes de construir sobre él.

## 1. Qué se pide

Dos aplicaciones que comparten servidor y base de datos:

1. **Publicador.** Una web con usuarios donde el equipo de DALE redacta publicaciones,
   las guarda en borrador, las publica al momento o las programa. Cada publicación sale de
   un formulario fijo que se convierte en una plantilla, para que siempre tenga el mismo
   estilo, y se adapta al formato de cada red (la negrita de WhatsApp no se escribe igual
   que la de Telegram). Redes: Telegram, WhatsApp, Facebook e Instagram, según lo que
   permita cada una.
2. **Lector.** Sigue cuentas, canales y grupos de Instagram, Facebook y Telegram, filtra
   lo que llega (quizá con expresiones regulares) y pasa lo que queda a un LLM (DeepSeek)
   que decide si es un evento deportivo. Lo que parece un evento, o lo que deja dudas, se
   propone al equipo en el publicador para que lo revise. Habrá que calibrarlo.

Todo corre en un VPS de CPU compartida que guarda la base de datos, sirve la web y habla
con las redes mediante contenedores Docker.

## 2. Veredicto por pieza

| Pieza | ¿Se puede? | Vía | Riesgo |
|---|---|---|---|
| Publicar en Telegram (canal o grupo) | Sí, fácil | Bot API oficial; el bot es admin del canal | Bajo |
| Publicar en una página de Facebook | Sí | Graph API (Pages), permisos `pages_manage_posts`; programa con `scheduled_publish_time` | Bajo-medio: hay que crear una app de Meta |
| Publicar en Instagram | Sí, con condiciones | Content Publishing API; cuenta profesional (empresa o creador); **siempre con imagen o vídeo**, nunca solo texto | Medio: la imagen debe estar en una URL pública |
| Publicar en WhatsApp (canal) | Solo por vía no oficial | WAHA con el motor GOWS (Docker): número dedicado vinculado como WhatsApp Web; texto e imagen en el canal según la documentación de WAHA, por probar al inicio de la fase 4 ([detalle](whatsapp.md#recomendación)) | **Alto**: va contra los términos de WhatsApp y el número puede ser bloqueado |
| Publicar en WhatsApp por la vía oficial | Casi nunca sirve | Cloud API: no encontramos que publique en canales; sus grupos son de hasta 8 personas y creados por la API; Meta excluye a los negocios de Cuba ([detalle](whatsapp.md#por-qué-no-hay-vía-oficial)) | — |
| Leer canales y grupos de Telegram | Sí, fácil | Cliente MTProto (Telethon) con una cuenta de usuario | Bajo-medio: usar una cuenta dedicada |
| Leer cuentas de Instagram ajenas | Parcial | Business Discovery: solo cuentas profesionales, consultadas desde la cuenta propia | Medio: Meta oculta medios con descargas desactivadas o derechos de autor |
| Leer páginas de Facebook ajenas | Difícil | Page Public Content Access, que exige revisión de la app por Meta y empresa verificada | Alto (trámite) |
| Leer grupos de Facebook | No | Meta retiró la Groups API en 2024 | — |
| Clasificar con un LLM | Sí, barato | DeepSeek `deepseek-flash` con salida JSON | Bajo |
| Hospedarlo en un VPS compartido | Sí | Docker Compose: web, worker, Postgres, WAHA y Telethon | Bajo |

## 3. Publicación, red por red

### Telegram

- Se crea un bot con @BotFather y se le hace administrador del canal o del grupo.
  `sendMessage` y `sendPhoto` publican; no hace falta revisión ni pago.
- Formato: `parse_mode=HTML` (`<b>`, `<i>`, `<a href>`) o `MarkdownV2`. HTML es más
  seguro, porque MarkdownV2 obliga a escapar muchos caracteres.
- La programación la hace nuestra aplicación: la Bot API no programa mensajes.

### Facebook (página)

- Hace falta una app en Meta for Developers con el caso de uso de páginas. Si solo sirve
  páginas propias, basta el **acceso estándar** para las personas con un rol en la app,
  sin revisión de Meta ([acceso estándar y avanzado][meta-access]).
- Permisos para publicar: `pages_manage_posts`, `pages_manage_engagement`,
  `pages_read_engagement` y `pages_read_user_engagement`; `publish_video` solo si se publican
  vídeos ([Meta][fb-posts], consultado el 2026-12-12). Para listar las páginas y obtener su
  token se pide además `pages_show_list`, que es la que lista el flujo de Instagram
  ([Meta][ig-fb-login]); que Facebook solo la exija no lo dice la página de publicar
  *(no confirmado)*. El token de página puede ser de larga duración. Los pasos están en
  [redes.md](redes.md#facebook).
- Las publicaciones de Facebook no admiten negrita ni cursiva: el texto va plano (hay quien
  usa letras Unicode «negritas», que los lectores de pantalla leen mal; no lo
  recomendamos).

### Instagram

- Requiere cuenta profesional. Hay dos vías: Instagram con inicio de sesión de Facebook
  (cuenta vinculada a una página) o Instagram con inicio de sesión de Instagram. Para
  cuentas propias basta el acceso estándar ([Meta][ig-overview]).
- Se publica en dos pasos: se crea un contenedor con la URL **pública** de la imagen y luego
  se publica. Admite carrusel, reels e historias.
- Límite: la página de publicar dice 100 publicaciones por API en 24 horas móviles en el
  apartado de requisitos y 50 en 24 horas en el de carruseles, sin aclarar la diferencia
  ([Meta][ig-publishing], consultado el 2026-12-12). Hasta confirmarlo se cuenta con **50**, y
  el sistema debe consultar el endpoint `content_publishing_limit` para saber cuánto
  queda. Véase [redes.md](redes.md#3-requisitos-límites-y-coste).
- **No hay publicaciones de solo texto.** Consecuencia de diseño: la plantilla debe poder
  generar una **imagen** (una tarjeta con los datos del formulario), no solo un texto.
- El texto del pie no admite formato; los enlaces no son clicables.

### WhatsApp

Es la pieza delicada. La API oficial no publica en canales y Meta excluye a los negocios de
Cuba; queda una vía no oficial: **WAHA con el motor GOWS** y un número dedicado, con el botón
«copiar» como plan B. Formato propio: `*negrita*`, `_cursiva_`, `~tachado~` y ` ```monoespacio``` `.
Detalle, riesgos y fuentes en [whatsapp.md](whatsapp.md#recomendación).

### Alternativa: Postiz

[Postiz][postiz] es un programador de publicaciones de código abierto (AGPL-3.0),
autoalojable con Docker, que ya publica en Telegram, páginas de Facebook e Instagram y
tiene una API pública (`POST /public/v1/posts`, con `type` `now` o `schedule`)
([plataformas][postiz-platforms]). **No tiene WhatsApp**, ni plantillas por formulario, ni
lector con LLM.

Recomendación: **no adoptarlo como base**. Cubriría tres redes, pero lo que más necesita
DALE (el formulario-plantilla, WhatsApp y el lector) quedaría fuera, y es una pila pesada
(Node, Postgres, Redis y más) para un VPS compartido. Las llamadas a Telegram y Meta son
pocas y sencillas: escribirlas cuesta menos que adaptar Postiz. Sí sirve como referencia
de cómo resuelve el OAuth de Meta.

## 4. Lectura de redes

- **Telegram.** Un bot solo lee los grupos donde está y los canales donde es admin. Para
  seguir canales públicos ajenos hace falta un cliente de usuario (Telethon, MTProto) con
  una cuenta dedicada: recibe en tiempo real todo lo que llega a los canales y grupos a
  los que se une. Es la fuente más rica y la más fácil, pero el lector no empieza por ella:
  empieza por Instagram y Facebook y Telegram llega después
  ([decisiones.md](decisiones.md#orden-del-lector)).
- **Instagram.** Business Discovery devuelve publicaciones recientes (pie, fecha, enlace)
  de cuentas **profesionales**, buscadas por usuario desde la cuenta de DALE. Desde
  septiembre de 2026 Meta oculta los medios de cuentas que desactivaron las descargas o
  que tienen problemas de derechos de autor ([changelog][ig-changelog]). Los clubes y
  federaciones suelen ser cuentas profesionales, así que cubre buena parte. Sin
  tiempo real: hay que consultar cada cierto tiempo. La alternativa es un servicio de pago de
  extracción, con sus riesgos ([redes.md](redes.md#instagram)).
- **Facebook.** Leer páginas ajenas exige Page Public Content Access, que pasa por la
  revisión de Meta y por verificar la empresa ([Meta][ppca]). Los grupos no se pueden leer
  por API. La alternativa, un servicio de pago de extracción, va contra las condiciones de
  Meta y puede romperse ([redes.md](redes.md#facebook)). Qué vía se elige se decide al
  empezar la fase 5 ([decisiones.md](decisiones.md#orden-del-lector)).

## 5. Filtro y LLM

Lo que llega pasa por tres etapas:

1. **Filtro barato:** palabras clave y expresiones regulares por fuente (deportes, fechas,
   horas, lugares). Descarta la mayoría de mensajes sin gastar en el LLM.
2. **LLM:** DeepSeek `deepseek-flash` con salida JSON. Devuelve
   `{es_evento, confianza, tipo, titulo, fecha, hora, lugar, resumen}`. Precio a
   2026-12-11: 0,15 / 0,60 USD por millón de tokens de entrada y salida fuera de hora
   punta (el doble en hora punta) ([DeepSeek][ds-pricing]). Mil mensajes de unos 500 tokens
   cuestan del orden de 0,10-0,20 USD.
3. **Bandeja de propuestas** en el publicador. Si la confianza es alta, la propuesta llega
   con el formulario ya relleno; si es dudosa, se marca como «revisar». El equipo acepta,
   corrige o descarta. Cada decisión se guarda: es el conjunto con el que se calibra el
   umbral y se mejora el prompt (precisión y exhaustividad medidas, no a ojo).

## 6. Arquitectura propuesta

```text
                 VPS (Docker Compose)
 ┌──────────────────────────────────────────────────────────┐
 │  web (Django + HTMX) ── Postgres ── worker (tareas)       │
 │     │ usuarios, formulario,          │ publica a su hora  │
 │     │ plantillas, bandeja            │ lee fuentes        │
 │     ▼                                ▼                    │
 │  Caddy (HTTPS, imágenes públicas)   conectores:           │
 │                                      · Telegram Bot API   │
 │                                      · Meta Graph API     │
 │                                      · WAHA (contenedor)  │
 │                                      · Telethon (contenedor lector)
 │                                      · DeepSeek API       │
 └──────────────────────────────────────────────────────────┘
```

- **Django** trae usuarios, sesiones, administración y formularios: encaja con «sistema de
  usuarios, sin muchos permisos». HTMX basta para la interfaz; no hace falta una SPA.
- **Worker** con una cola sobre Postgres (Procrastinate o similar): publica a la hora
  programada, reintenta y lee las fuentes. Sin Redis.
- **Modelo de datos (borrador):** `Publicacion` (campos del formulario, estado
  `borrador | programada | publicando | publicada | fallida`, fecha), `Destino` (red y
  canal configurados), `Envio` (una publicación en un destino: estado, id remoto, error),
  `Fuente` (cuenta o canal seguido, filtros), `Mensaje` (lo leído) y `Propuesta` (veredicto
  del LLM y decisión del equipo).
- **Plantillas por red:** un renderizador por destino a partir de los mismos campos:
  Telegram en HTML, WhatsApp con su marcado, Facebook en texto plano e Instagram con pie y
  una imagen-tarjeta generada (Pillow o HTML renderizado).
- **Recursos:** web, worker y Postgres caben en 1-2 GB de RAM. WAHA con el motor ligero
  (GOWS) usa poco; con el motor de navegador (WEBJS) añade 0,5-1 GB. Un VPS
  compartido de 2 vCPU y 4 GB va holgado.

## 7. Preguntas abiertas

1. Campos del formulario: **respondida** (2026-12-12): título con emoji del deporte,
   descripción, uno o varios días con su horario, precios (concepto, monto y moneda), uno o
   varios lugares con etiqueta, contacto o inscripción, e imagen. Hay un ejemplo inventado en
   [decisiones.md](decisiones.md#campos-del-formulario).
2. Cuentas: **respondida** (2026-12-12): hoy DALE solo tiene la de WhatsApp (canal con número
   dedicado); Instagram y Facebook son las primeras por abrir; Telegram, sin decidir si será
   canal o grupo. Si la cuenta de Instagram será profesional y estará vinculada a la página,
   se resuelve al crearla ([redes.md](redes.md#instagram)). Ver
   [decisiones.md](decisiones.md#cuentas-actuales).
3. WhatsApp: respondida. Canal y número dedicado; ver [whatsapp.md](whatsapp.md) (vía
   sujeta a la prueba de la fase 4).
4. Fuentes a seguir primero: **respondida** (2026-12-12): Instagram y Facebook, no Telegram.
   La vía (oficial o servicio de pago) se elige en la fase 5. Ver
   [decisiones.md](decisiones.md#orden-del-lector).
5. VPS y dominio: **respondida** (2026-12-12): VPS de CPU compartida aún sin contratar, con 2
   vCPU y 4 GB de RAM recomendados; hasta tener dominio propio, un subdominio de
   `cubahelada.com`. Ver [decisiones.md](decisiones.md#servidor).
6. Licencia: **respondida** (2026-12-12): AGPL-3.0. Ver
   [decisiones.md](decisiones.md#licencia).

## Fuentes

- [Meta: niveles de acceso][meta-access] · [Instagram Platform][ig-overview] ·
  [Content Publishing][ig-publishing] · [Business Discovery][ig-bd] ·
  [Changelog de Instagram][ig-changelog] · [Page Public Content Access][ppca] ·
  [Publicar en páginas][fb-posts] · [Instagram con inicio de sesión de Facebook][ig-fb-login]
- [WhatsApp: vía recomendada](whatsapp.md) · [WhatsApp y grupos por API (2026)][wa-groups] ·
  [WAHA: canales][waha-channels]
- [Postiz][postiz] · [Plataformas de Postiz][postiz-platforms] · [API pública de Postiz][postiz-api]
- [Precios de DeepSeek][ds-pricing]

[meta-access]: https://developers.facebook.com/documentation/development/graph-api/overview/access-levels
[ig-overview]: https://developers.facebook.com/documentation/instagram-platform/overview
[ig-publishing]: https://developers.facebook.com/docs/instagram-platform/content-publishing/
[ig-bd]: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/business-discovery
[ig-changelog]: https://developers.facebook.com/documentation/instagram-platform/changelog
[ppca]: https://developers.facebook.com/docs/features-reference/page-public-content-access
[fb-posts]: https://developers.facebook.com/docs/pages-api/posts
[ig-fb-login]: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/get-started
[wa-groups]: https://theautomate.ai/blog/whatsapp-api-send-message-to-group/
[waha-channels]: https://waha.devlike.pro/whatsapp-channels
[postiz]: https://github.com/gitroomhq/postiz-app
[postiz-platforms]: https://docs.postiz.com/general/platforms/overview
[postiz-api]: https://docs.postiz.com/public-api/introduction
[ds-pricing]: https://api-docs.deepseek.com/quick_start/pricing
