# Vía para WhatsApp

Issue #2. Fecha: 2026-12-11. Los datos de cada herramienta cambian a menudo: cada uno lleva
su fuente al final y hay que volver a comprobarlo antes de construir sobre él.

Datos fijados por el equipo: DALE publica en un **canal** de WhatsApp y hay un **número
dedicado** para vincular. Ningún número personal entra en juego.

## En corto

- No hay vía oficial: Meta excluye a los negocios de Cuba de su plataforma de WhatsApp, y
  no hemos encontrado en su documentación que la Cloud API publique en canales.
- La vía no oficial que recomendamos es **WAHA con el motor GOWS**, en Docker, con el número
  dedicado vinculado como un WhatsApp Web más.
- Según la documentación de WAHA, GOWS envía **texto, imagen y vídeo** a un canal. Desde la
  versión 2026.6.1 esas funciones son de WAHA Core, que es gratuito: no hay que pagar Plus.
- Es una vía no oficial: WhatsApp puede bloquear el número. Se reduce el daño con tres
  decisiones: el propietario del canal no es el número dedicado, se publica con ritmo
  moderado y el botón «copiar» queda como plan B.
- Una cosa **no está probada**: la documentación lo promete, pero nosotros aún no hemos
  publicado en un canal real con GOWS. La primera tarea de la fase 4 es esa prueba.

## Cómo lo hace otro proyecto propio

Otro proyecto propio ya usa WhatsApp sin la API oficial. Lo leímos para saber qué se puede
aprovechar. Lo que hace:

- **Librería.** Baileys (paquete `baileys`, rama 6.x), en un servicio de Node dentro de un
  contenedor Docker propio.
- **Sesión.** Vincula un número escaneando un QR que sale en el registro del contenedor. La
  sesión se guarda en una carpeta del disco, montada como volumen, así que sobrevive a
  reinicios.
- **Reconexión.** Si la conexión se cae, espera 5 segundos y vuelve a conectar. Si WhatsApp
  responde con cierre de sesión (código 401), borra la sesión y se detiene; Docker lo
  reinicia y pide un QR nuevo.
- **Qué escucha.** Solo mensajes de **grupos**. Ignora a propósito los canales y las
  difusiones.
- **A dónde van.** Cada mensaje de grupo que cumple un filtro sencillo se envía a una cola de
  mensajes; otro servicio lo procesa.
- **Qué envía.** Casi nada: un mensaje diario de «sigo vivo» a un teléfono de control. No
  publica contenido ni en grupos ni en canales.

Lo que **no** nos sirve tal cual: está en Node y DALE será Python; solo lee grupos; y
nunca ha publicado en un canal. Lo que sí es una buena base se detalla en
[Qué se reutiliza](#qué-se-reutiliza).

## Por qué no hay vía oficial

- **No hemos encontrado que la Cloud API publique en canales.** Está pensada para mensajes uno a uno con
  plantillas aprobadas. Su API de grupos solo permite grupos de hasta 8 participantes, que
  crea la propia API, con entrada por enlace de invitación
  ([resumen de la Groups API][wa-groups]).
- **Meta excluye a Cuba.** La página de soporte de la WhatsApp Business Platform dice:
  «Businesses in Cuba […] are not eligible to use the WhatsApp Business Platform» (los
  negocios de Cuba no pueden usarla) y también que los usuarios de Cuba no pueden recibir
  mensajes enviados con ella ([Meta: soporte][meta-support], consultado el 2026-12-11).
- Conclusión: aunque la API oficial publicara en canales, no serviría a un público en Cuba.
  Queda la vía no oficial.

## Vías no oficiales

Todas emulan un WhatsApp Web (un «dispositivo vinculado» con QR). Ninguna es oficial.
Datos a 2026-12-11.

| Vía | Lenguaje | Recursos | Publica en canales | Lee grupos | Licencia | Mantenimiento |
|---|---|---|---|---|---|---|
| [Baileys][baileys] | TypeScript (Node) | Ligero: WebSocket, sin navegador | Sí, con las limitaciones del protocolo web (ver Evolution API) | Sí | MIT (según su `package.json`) | Activa: v7.2.1 del 2026-12-11 |
| [whatsmeow][whatsmeow] | Go | Ligero: WebSocket, sin navegador | Sí: tiene `UploadNewsletter` y `SendMessage` a canales | Sí | MPL-2.0 | Activa (cambios el 2026-12-09); sin versiones etiquetadas |
| [WAHA][waha] | Capa HTTP sobre varios motores (Docker) | GOWS y NOWEB: ligeros. WEBJS y WPP: navegador entero | Sí: texto, imagen y vídeo en GOWS, NOWEB, WEBJS y WPP ([tabla de motores][waha-engines]) | Sí | Apache-2.0 | Activa: 2026.11.1 del 2026-12-02 |
| [Evolution API][evolution] | TypeScript (Node), sobre Baileys | Pide Postgres y Redis (según su `.env.example`) | Envío fusionado en `develop` por el [PR 2296][evo-pr] (2025-12-11), con limitaciones (los canales solo aparecen tras actividad); no verificado en la versión publicada 2.3.8 | Sí | Apache-2.0 con condiciones añadidas (aviso de uso y logo del panel) | Activa: 2.3.8 del 2026-11-23 |
| [whatsapp-web.js][wwebjs] | JavaScript (Node) | Pesado: arranca un navegador con Puppeteer | Parcial: su código reconoce canales y los lista | Sí | Apache-2.0 | Activa: v1.34.8 del 2026-11-12 |

Notas:

- **WAHA** envuelve motores independientes: GOWS usa whatsmeow (Go; consta en el `go.mod` de su [repositorio][gows]), NOWEB usa una librería
  de Node, WEBJS y WPP controlan un Chrome. Se cambia de motor con una variable de entorno,
  pero sus respuestas y avisos pueden diferir bastante de un motor a otro: se prueba antes de cambiar
  ([motores][waha-engines], [GOWS][waha-gows]).
- **GOWS no lee mensajes antiguos de un canal** (la tabla deja vacía esa casilla) ni borra
  canales. Publicar no lo necesita.
- **Evolution API** avisa de que WhatsApp Web no sincroniza datos del canal (nombre,
  texto de presentación, foto), ni las ediciones ni los borrados, y que no hay sincronía de
  mensajes pasados. Para publicar basta; para gestionar el canal, no.
- **El otro proyecto propio** usa Baileys 6.x; la versión actual es 7.x, un salto de versión
  mayor que habría que revisar si DALE adoptara Baileys.

## Recomendación

**WAHA con el motor GOWS, en Docker, con el número dedicado vinculado y publicando en el
canal con `POST /api/sendText` y `POST /api/sendImage`.**

Por qué:

- **Una API HTTP, sin lenguaje.** DALE es Python; WAHA se llama con peticiones HTTP desde el
  worker, como cualquier otro conector. Baileys y whatsmeow obligarían a mantener un
  servicio propio en Node o en Go.
- **Ligero.** GOWS no arranca navegador y ahorra CPU y memoria, según su propia página
  ([GOWS][waha-gows]); cabe en el VPS compartido.
- **Canales con imagen documentados.** La [tabla de motores][waha-engines] marca como
  soportados en GOWS: enviar texto, imagen y vídeo a un canal, y crear, listar y consultar
  canales. La [página de canales][waha-channels] muestra el envío:
  `POST /api/sendText` con `chatId` terminado en `@newsletter`.
- **Gratis.** Antes de la versión 2026.6.1, las funciones de medios eran de WAHA Plus (se
  conseguía por donación). Desde la **2026.6.1** todo lo que estaba en Plus (sesiones
  ilimitadas, mensajes multimedia, almacenamientos, seguridad) es parte de WAHA Core, gratuito
  y de código abierto, con una única imagen, `devlikeapro/waha`
  ([WAHA Plus][waha-plus], consultado el 2026-12-11; última versión publicada: 2026.11.1).

Cómo se enviaría una imagen ([envío de mensajes][waha-send], consultado el 2026-12-11):

```text
POST /api/sendImage
{ "session": "default",
  "chatId": "<id del canal>@newsletter",
  "file": { "mimetype": "image/jpeg", "url": "<URL pública>", "filename": "tarjeta.jpeg" },
  "caption": "<texto de la publicación>" }
```

WAHA recomienda JPEG y no convierte formatos: la imagen-tarjeta de DALE se genera ya en
JPEG. También admite el contenido en base64 en lugar de una URL.

**Lo que esta comprobación no cubre:**

- Es lo que dice la documentación a 2026-12-11, no una prueba. La tabla de motores no
  indica a qué versión corresponde (habla de «latest»). La [página de canales][waha-channels]
  solo enseña un ejemplo de texto y avisa, en inglés, de que WhatsApp no permite bots ni
  clientes no oficiales y de que esto «no debe considerarse totalmente seguro» (traducción
  nuestra).
- **Prueba obligatoria al empezar la fase 4**, en un canal de pruebas: texto, imagen con
  pie, texto con formato (`*negrita*`) y, si hace falta, vídeo. Con la versión de WAHA que
  se vaya a desplegar.
- **Si GOWS fallara en esa prueba:** NOWEB aparece con las mismas casillas de envío a
  canales (texto, imagen, vídeo) y también es ligero; se cambia con
  `WHATSAPP_DEFAULT_ENGINE=NOWEB` sin coste de licencia. Si ningún motor de WAHA publicara
  bien, la decisión vuelve a la persona: probar whatsmeow o Baileys directos (más trabajo
  propio) o quedarse con el botón «copiar» de la fase 1.

## Riesgos y cómo reducirlos

### Bloqueo del número

WhatsApp prohíbe los clientes no oficiales y puede bloquear el número en cualquier momento
(véase el aviso de [WAHA][waha-channels]).

- Número **dedicado**, solo para DALE, sin uso personal.
- Ritmo moderado: pocas publicaciones al día y nunca ráfagas. Es una pauta nuestra, no una
  cifra de WhatsApp, y se ajusta con lo que se observe.
- Solo publicar en el canal: ni mensajes a desconocidos ni envíos masivos.
- Si el número cae, el equipo sigue publicando a mano con «copiar» (plan B, abajo).

### Perder el canal y quién debe ser propietario

Si el número dedicado es **propietario** del canal y WhatsApp lo bloquea, se puede perder el
canal con sus seguidores. Por eso:

- **El propietario debe ser una cuenta de confianza de la organización**, estable, con su
  teléfono propio y no vinculada a WAHA.
- **El número dedicado se añade como administrador.** WhatsApp permite hasta 16 administradores
  adicionales, que pueden crear, editar y borrar actualizaciones del canal
  ([ayuda de WhatsApp][wa-channel-faq]).
- Si el número dedicado cae, se quita y se añade otro como administrador; el canal y sus
  seguidores siguen intactos.
- **A comprobar en la prueba de la fase 4:** que un administrador que no es propietario pueda
  publicar desde el dispositivo vinculado. No hemos encontrado una página oficial que lo diga
  expresamente. Si no pudiera, la alternativa es que el número dedicado sea propietario y
  aceptar ese riesgo con copia de seguridad: contenido guardado en DALE y plan B listo.

### Caída de la sesión

- Guardar la sesión en un volumen (`.sessions`), como indica [GOWS][waha-gows], para que
  sobreviva a reinicios.
- WAHA emite el evento `session.status`: la aplicación lo escucha y avisa al equipo si la
  sesión no está en marcha.
- Panel con el estado y reconexión por QR desde la web (ya previsto en la fase 4).
- Antes de cada envío programado, comprobar que la sesión está activa; si no, la publicación
  queda «fallida» con el aviso y el texto listo para copiar.

### Ritmo de publicación

- Cola con espacio mínimo entre envíos y tope diario configurable en la aplicación.
- Sin reintentos en bucle: un fallo se reintenta una o dos veces con espera y luego se avisa.

### Plan B: «copiar»

La fase 1 ya da el botón «copiar para WhatsApp» con el texto en su marcado. Si la vía falla
o el número cae, el equipo pega el texto en el canal desde el móvil. No requiere nada más.

## Qué se reutiliza

Del otro proyecto propio se reutilizan **ideas**, no código (otra lengua, otra función):

- **Sesión en un volumen** y QR en el registro del contenedor: en WAHA lo trae hecho (volumen
  `.sessions` y panel con QR).
- **Reconexión automática** con espera corta y reinicio si WhatsApp cierra la sesión: en WAHA,
  GOWS reconecta solo en las caídas recuperables; si la sesión pasa a `FAILED` (sesión
  cerrada o bloqueo temporal), el evento `session.status` avisa y hay que escanear un QR
  nuevo. Reiniciar el contenedor no lo arregla.
- **Mensaje diario de «sigo vivo»**: sirve para detectar una sesión caída antes de que haga
  falta publicar. DALE puede hacer lo mismo con una comprobación del estado de la sesión
  cada día y un aviso al equipo.
- **Ignorar lo que no toca**: filtrar chats que no interesan, como hace con difusiones y
  canales.
- **Experiencia operativa:** el reglaje que ese proyecto ya ha pasado (caídas de sesión,
  reintentos de descifrado) indica que la vía no oficial funciona en producción con
  mantenimiento, no sin él.

No se reutiliza su lector de grupos: el lector de DALE (fase 5) empieza por Instagram y Facebook
([decisiones.md](decisiones.md#orden-del-lector)).

## Fuentes

Todas consultadas el 2026-12-11.

- [Meta: soporte de la WhatsApp Business Platform][meta-support]: exclusión de negocios y
  usuarios de Cuba.
- [Resumen de la Groups API de WhatsApp][wa-groups] (fecha de publicación: 2026-11-06): grupos
  de hasta 8 participantes, creados por la API y con entrada por enlace.
- [WAHA: canales][waha-channels]: envío a `@newsletter` y aviso de seguridad.
- [WAHA: motores][waha-engines]: tabla de funciones por motor (canales, imágenes, vídeo).
- [WAHA: GOWS][waha-gows]: motor sin navegador, volumen de sesiones, evento `session.status`.
- [WAHA: envío de mensajes][waha-send]: `POST /api/sendImage`, JPEG recomendado.
- [WAHA Plus][waha-plus]: Plus integrado en Core desde 2026.6.1.
- [WAHA, versiones publicadas][waha-releases]: 2026.11.1 del 2026-12-02; licencia Apache-2.0 en
  el [repositorio][waha].
- [Evolution API: PR 2296][evo-pr] y su [repositorio][evolution].
- [Baileys][baileys], [whatsmeow][whatsmeow] y [whatsapp-web.js][wwebjs]: repositorios, versión
  y licencia a la fecha de consulta.
- [Ayuda de WhatsApp: crear un canal][wa-channel-faq]: hasta 16 administradores adicionales.

[meta-support]: https://developers.facebook.com/documentation/business-messaging/whatsapp/support
[wa-groups]: https://theautomate.ai/blog/whatsapp-api-send-message-to-group/
[waha-channels]: https://waha.devlike.pro/whatsapp-channels
[waha-engines]: https://waha.devlike.pro/docs/how-to/engines/
[waha-gows]: https://waha.devlike.pro/docs/engines/gows/
[waha-send]: https://waha.devlike.pro/docs/how-to/send-messages/
[waha-plus]: https://waha.devlike.pro/docs/how-to/waha-plus/
[waha-releases]: https://github.com/devlikeapro/waha/releases
[waha]: https://github.com/devlikeapro/waha
[gows]: https://github.com/devlikeapro/gows
[evo-pr]: https://github.com/EvolutionAPI/evolution-api/pull/2296
[evolution]: https://github.com/EvolutionAPI/evolution-api
[baileys]: https://github.com/WhiskeySockets/Baileys
[whatsmeow]: https://github.com/tulir/whatsmeow
[wwebjs]: https://github.com/pedroslopez/whatsapp-web.js
[wa-channel-faq]: https://faq.whatsapp.com/794229125227200/
