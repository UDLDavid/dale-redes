# Cuentas por red y cómo conectarlas

Issue #1. Fecha de consulta de todas las fuentes: 2026-12-12. Esta guía dice, red por red, qué
cuenta pedir y cómo enlazarla al sistema para **publicar** y para **leer**. Las cuotas, los
precios y los trámites de las plataformas cambian a menudo: cada dato lleva su fuente y hay
que volver a comprobarlo antes de construir sobre él.

Cómo se lee:

- Cada cifra y cada trámite lleva un enlace y la fecha de consulta (2026-12-12, salvo que se
  diga otra). La lista completa de enlaces está al final, en [Fuentes](#fuentes).
- *(no confirmado)* significa que no encontramos una fuente que lo diga. Es un **riesgo**,
  no un hecho: hay que comprobarlo antes de contar con ello.
- Las decisiones ya tomadas (qué cuentas tiene DALE hoy, el dominio, el orden del lector)
  están en [decisiones.md](decisiones.md). Hoy DALE solo tiene la cuenta de WhatsApp; las
  primeras que se quieren abrir son Instagram y Facebook.
- Esta guía no lleva capturas de pantalla: los pasos en Meta o en BotFather mostrarían
  nombres, teléfonos o correos de personas.

## Resumen

| Red | Cuenta | Publicar | Leer | Trámites | Coste | Riesgo principal |
|---|---|---|---|---|---|---|
| Instagram | Profesional (empresa o creador) vinculada a una página de Facebook ([Meta][ig-fb-login]) | Sí, siempre con imagen en JPEG ([Meta][ig-pub]) | Parcial: Business Discovery, solo cuentas profesionales ([Meta][ig-bd]), o servicio de pago | App de Meta con acceso estándar, sin revisión para cuentas propias ([Meta][ig-overview]) | API sin precio en las páginas consultadas *(no confirmado)*; servicio de pago desde 1,50 USD por 1.000 resultados ([Apify][apify-ig]) | Meta y Cuba *(no confirmado)*; la vía de pago va contra las condiciones de Meta ([Meta][meta-tos]) |
| Facebook (página) | Página de Facebook, con una persona administradora | Sí, con la Graph API ([Meta][fb-posts]) | Solo páginas ajenas con Page Public Content Access ([Meta][ppca]), o servicio de pago *(precio no confirmado)* | App de Meta con acceso estándar para la propia página ([Meta][meta-access]); revisión y empresa verificada para leer ([Meta][ppca]) | API sin precio en las páginas consultadas *(no confirmado)* | Leer desde Cuba se ve muy difícil *(no confirmado)* (véase [Cuba y Meta](#cuba-y-meta)) |
| Telegram | Bot (BotFather); para leer, cuenta de usuario dedicada | Sí, bot administrador del canal ([Telegram][tg-features]) | Sí, con la API de usuario y un `api_id` ([Telegram][tg-api-id]) | `api_id` en my.telegram.org ([Telegram][tg-api-id]) | Sin precio en las páginas consultadas *(no confirmado)* | Cuenta de lectura bloqueada si se abusa ([Telegram][tg-api-id]) |
| WhatsApp | Canal y número dedicado | Solo por vía no oficial (WAHA) | — | Ninguno oficial: Meta excluye a Cuba ([Meta][meta-support]) | Gratis con WAHA Core ([whatsapp.md](whatsapp.md)) | Bloqueo del número ([whatsapp.md](whatsapp.md#riesgos-y-cómo-reducirlos)) |
| Threads | Cuenta de Threads | Sí, hasta 250 publicaciones en 24 horas ([Meta][threads-posts]) | *(no confirmado)* | Permisos `threads_basic` y `threads_content_publish` ([Meta][threads-posts]) | Sin precio en las páginas consultadas *(no confirmado)* | Si la app no tiene acceso avanzado, solo publica para probadores ([Meta][threads-posts]) |
| X | Cuenta de X y créditos de API | Sí, desde 0,015 USD por publicación ([X][x-pricing]) | Sí, 0,005 USD por publicación leída ([X][x-pricing]) | Comprar créditos en la consola de desarrolladores ([X][x-pricing]) | De pago por uso ([X][x-pricing]) | Coste que crece con el uso; desde Cuba *(no confirmado)* |
| TikTok | Cuenta de TikTok y app de desarrollador | Sí, pero sin auditoría solo en modo privado ([TikTok][tiktok-post]) | *(no confirmado)* | Auditoría de la app para publicar en abierto ([TikTok][tiktok-post]) | Sin precio en las páginas consultadas *(no confirmado)* | Sin auditoría, nada es público |
| Bluesky | Cuenta de Bluesky | Sí, con contraseña de aplicación ([AT Protocol][atproto-xrpc]) | *(no confirmado)* | Ninguno encontrado *(no confirmado)* | Sin precio en las páginas consultadas *(no confirmado)* | Límites de uso sin cifra confirmada |

## Pasos comunes de Meta

Instagram, Facebook y Threads cuelgan de Meta. Estos pasos se hacen una sola vez y valen para
las tres, **en este orden**: cada uno necesita el anterior. Van aquí, antes de las redes,
porque las secciones de Instagram y Facebook remiten a ellos. Los pasos 1 a 6 y el 9 se
pueden hacer ya; el 7 depende del VPS y el dominio, que aún no existen.

1. **Una persona administradora con cuenta personal de Facebook.** Para registrarse como
   desarrolladora de Meta hay que iniciar sesión con una cuenta de Facebook
   ([Meta][meta-register]). Conviene una persona de confianza del equipo, con el correo y el
   teléfono que Meta usará para avisar de cambios.
2. **Crear la página de Facebook** de DALE desde esa cuenta. Los pasos oficiales están en la
   [ayuda de Meta][fb-help-page]; no pudimos leer esa página entera, así que los pasos
   concretos son *(no confirmado)* y hay que seguir las pantallas de Meta.
3. **Registrarse como desarrolladora** en Meta for Developers: aceptar las Condiciones de la
   plataforma y las Políticas, confirmar un código que llega al teléfono y al correo, y
   elegir la ocupación ([Meta][meta-register]).
4. **Crear la app** en <https://developers.facebook.com/apps/creation/>: nombre y correo de
   contacto y, después, elegir uno o más casos de uso ([Meta][meta-create-app]). Si se usa
   Instagram con inicio de sesión de Instagram, la app debe ser de tipo *Business*
   ([Meta][ig-ig-login]). Las apps Business, Consumer y Gaming reciben acceso estándar a todos
   los permisos de forma automática ([Meta][meta-access]). Toda app nueva empieza en **modo de
   desarrollo** ([Meta][meta-modes]).
5. **Añadir a la app el producto o caso de uso.** Se pueden añadir casos de uso compatibles al
   crear la app o más tarde, y no se pueden quitar después; algunos productos, como Facebook
   Login for Business, pueden venir incluidos ([Meta][meta-create-app]). Para Instagram con
   inicio de sesión de Facebook, la guía de Meta dice que se añada el producto *Facebook
   Login* en el panel de la app, con la configuración por defecto, y que se implemente el
   inicio de sesión con Facebook Login for Business ([Meta][ig-fb-login]). El nombre exacto
   del menú del panel para añadirlo no lo dan esas páginas *(no confirmado)*; hay que seguir
   las pantallas de Meta.
6. **Dar roles en la app a las demás personas.** Con acceso estándar, los permisos solo se
   pueden pedir a quienes tienen un rol en la app ([Meta][meta-access]): quien publique desde
   DALE necesita ese rol. Las invitaciones se envían desde la sección *Roles* del panel de la
   app; solo las administradoras pueden asignar roles; para ser administradora, desarrolladora
   o de analítica hay que tener cuenta de desarrollador de Meta, y las personas testadoras
   pueden ser usuarias normales ([Meta][meta-roles]). Si la app está vinculada a un portafolio
   de empresa, los roles se gestionan en Business Manager ([Meta][meta-roles]). Aparte, la
   persona que publique debe poder hacer tareas en la página (`CREATE_CONTENT`, `MANAGE` y
   `MODERATE`, [Meta][fb-posts]).
7. **Página de política de privacidad en el subdominio** (propuesta:
   `dale.cubahelada.com/privacidad`, véase [decisiones.md](decisiones.md#dominio)). **Este paso
   depende del VPS y del dominio, que aún no existen**: el VPS está sin contratar
   ([decisiones.md](decisiones.md#servidor)) y la página irá en ese subdominio. Las
   condiciones de Meta piden una política pública, de fácil acceso, también para los robots
   de Meta y con una dirección **sin bloqueo geográfico**, que se escribe en el campo
   *Privacy Policy URL* de los ajustes básicos de la app ([Meta][meta-terms], sección 4.a;
   [ajustes básicos][meta-basic]). Importa para Cuba: la página debe poder abrirse desde fuera
   del país. Qué debe decir la política: no lo hemos estudiado *(no confirmado)*.
   **Mientras tanto:** no encontramos en las páginas consultadas una alternativa con fuente
   (otro alojamiento ni otra forma de cumplir el requisito) *(no confirmado)*, y la página de
   ajustes básicos no dice si el campo es obligatorio en modo de desarrollo; solo marca como
   obligatorios para el modo en vivo otros campos, como la URL de las condiciones de servicio
   ([Meta][meta-basic]). Lo que sí se puede hacer sin el dominio son los pasos 1 a 6, la
   cuenta profesional de Instagram y su vínculo con la página, y probar la app en modo de
   desarrollo con las personas que tengan un rol ([Meta][meta-modes]) *(no confirmado si eso
   exige ya la URL)*.
8. **Modo de desarrollo y modo en vivo.** En modo de desarrollo, la app solo la usan las
   personas con un rol y no aparece en las búsquedas; en modo en vivo la puede usar cualquiera,
   pero solo con los permisos aprobados en **App Review** ([Meta][meta-modes]). Para quienes
   tienen un rol, el acceso estándar basta sin revisión ([Meta][meta-access]); App Review
   hace falta si la app debe servir a usuarios sin rol ([Meta][ig-fb-login], [Meta][meta-modes]).
   El plan de DALE (publicar en lo propio) puede quedarse en modo de desarrollo; esa
   conclusión es nuestra, no de Meta *(no confirmado)*. Quien administra la app cambia de
   modo con el interruptor del panel ([Meta][meta-modes]).
9. **Tokens.** Hay tres, uno a partir del otro ([Meta][fb-tokens]):
   1. *Token de usuario (de corta duración).* Se genera en el [Graph API Explorer][meta-explorer]:
      elige la app, añade los permisos que pide la red (en las secciones de Instagram y
      Facebook) y pulsa *Get Access Token* ([Meta][meta-explorer]). Hay que tener un rol en
      la app para verla en la lista. La alternativa es capturar el token cuando la persona
      inicia sesión con Facebook Login en la propia app ([Meta][ig-fb-login]). Los tokens por
      defecto caducan en horas ([Meta][fb-tokens]).
   2. *Token de usuario de larga duración* (unos 60 días): se pide desde el servidor, nunca
      desde el cliente, con `GET oauth/access_token`, el id y el secreto de la app y un token
      válido ([Meta][fb-tokens]). La página no trae los parámetros exactos en la versión que
      leímos *(no confirmado)*: copiarlos de ella.
   3. *Token de página de larga duración:* con el de usuario de larga duración, se consultan
      las páginas de la persona (`GET /{id de usuario en la app}/accounts`) y cada una trae su
      `access_token`; quien lo pida debe tener un rol en la página ([Meta][fb-tokens]). Ese
      token no tiene fecha de caducidad y solo se invalida en ciertos casos
      ([Meta][fb-tokens]).

   El sistema debe guardar los tokens cifrados y avisar al equipo si uno deja de funcionar.

## Instagram

### 1. Qué cuenta hace falta

- **Para publicar:** una cuenta de Instagram **profesional** (empresa o creador), conectada a
  una página de Facebook, y una app de Meta con acceso estándar. Es la vía «inicio de sesión
  de Facebook» ([Meta][ig-fb-login]). La alternativa es «inicio de sesión de Instagram», con
  una app de tipo *Business*; que no haga falta página en esa vía es *(no confirmado)*, la
  fuente solo habla de la app Business ([Meta][ig-ig-login]). Recomendamos la primera porque
  la página ya hace falta para Facebook (es una recomendación nuestra).
- **Para leer:** la misma cuenta profesional conectada a la app: Business Discovery se
  consulta desde la cuenta de la persona que usa la app ([Meta][ig-bd]).

### 2. Pasos

**Publicar**

1. Haz primero los [pasos comunes de Meta](#pasos-comunes-de-meta), del 1 al 6 (persona
   administradora, página, cuenta de desarrollador, app, producto y roles). Sin la página ni
   la app no se puede completar lo que sigue.
2. Pasa la cuenta de Instagram a profesional: en la app, Configuración y *Tipo de cuenta y
   herramientas*, y elige empresa o creador ([ayuda de Instagram][ig-help-pro]; los nombres
   de los menús pueden haber cambiado; no pudimos leer esa página entera *(no confirmado)*).
3. Vincúlala a la página de Facebook que creaste en el paso 2 de los pasos comunes
   ([ayuda de Instagram][ig-help-link]). Cuidado: una vez vinculadas, quien tenga acceso a la
   página o a la cuenta puede gestionar las dos ([ayuda de Meta][fb-help-link]; solo conocemos
   su resumen en un buscador *(no confirmado)*).
4. Genera el token de usuario con estos permisos, que se piden por inicio de sesión de
   Facebook: `instagram_basic`, `instagram_content_publish` y `pages_read_engagement`
   ([Meta][ig-pub]) y `pages_show_list`, que sirve para listar las páginas y que la guía
   de Meta pide junto con `instagram_basic` ([Meta][ig-fb-login]). Si la persona tiene su rol
   en la página a través de Business Manager, la página de publicar añade `ads_management` y
   `ads_read` ([Meta][ig-pub]). El acceso estándar basta si la app solo sirve a cuentas
   propias ([Meta][ig-overview]). Cómo generar el token: [paso 9 de los pasos
   comunes](#pasos-comunes-de-meta).
5. Pásalo a token de usuario de larga duración y, de él, a token de página de larga duración
   (paso 9 de los pasos comunes, [Meta][fb-tokens]).
6. Obtén el id de la cuenta de Instagram a partir de la página: con el token, `GET /me/accounts`
   da el id de la página vinculada a la cuenta de Instagram, y
   `GET /{id de la página}?fields=instagram_business_account` devuelve el objeto
   `instagram_business_account`, que trae el id de la cuenta de Instagram
   ([Meta][ig-fb-login]).
7. Publica en dos pasos: crea un contenedor con la dirección pública de la imagen y luego
   publícalo ([Meta][ig-pub]). Antes de publicar en lote, consulta
   `GET /<id de Instagram>/content_publishing_limit` para saber cuánto queda de la cuota
   ([Meta][ig-pub]).
8. Cuando el dominio exista, completa el paso 7 de los pasos comunes (política de privacidad)
   y decide el paso 8 (modo de desarrollo o en vivo).

**Leer**

1. Ten la cuenta profesional del paso anterior conectada a la app.
2. Consulta con Business Discovery por nombre de usuario de la cuenta que quieres leer: solo
   devuelve cuentas profesionales y, de cada una, datos básicos, número de seguidores y
   publicaciones recientes ([Meta][ig-bd]). Los permisos exactos no los lista esa página
   ([Meta][ig-bd]) *(no confirmado)*.
3. **Alternativa de pago.** Un servicio de extracción como Apify: se crea una cuenta, se usa
   su *Instagram Scraper* y se paga por resultado ([Apify][apify-ig]). Véase abajo el coste
   y los riesgos.

### 3. Requisitos, límites y coste

- **Cuota de publicación:** la página de publicar dice 100 publicaciones por API en 24 horas
  móviles en el apartado de requisitos, y 50 en 24 horas en el de carruseles; en los dos, un
  carrusel cuenta como una ([Meta][ig-pub], consultado el 2026-12-12). No aclara la
  diferencia. Hasta confirmarlo, el sistema debe contar con **50**, y consultar el
  endpoint `content_publishing_limit` (`/<id de Instagram>/content_publishing_limit`), que
  indica el uso actual de la cuota de la cuenta ([Meta][ig-pub]). Qué campos devuelve, esa
  página no lo dice *(no confirmado)*.
- **Imagen:** JPEG es el único formato admitido y debe estar en un servidor público en el
  momento de publicar ([Meta][ig-pub]). No hay publicaciones de solo texto: la plantilla
  debe generar una imagen.
- **Revisión de Meta:** el acceso estándar basta si la app solo sirve a cuentas propias o que
  gestionas; el acceso avanzado, que exige revisión de la app y verificación de la empresa,
  hace falta para servir cuentas profesionales ajenas ([Meta][ig-overview]).
- **Business Discovery:** no devuelve datos de cuentas con restricción de edad; omite la
  dirección del medio en vídeos con audio protegido por derechos y en reels cuyo dueño
  desactivó las descargas ([Meta][ig-bd]). Si funciona con acceso estándar para cuentas
  ajenas, la documentación consultada no lo dice *(no confirmado)*. No menciona cuotas
  ([Meta][ig-bd]) *(no confirmado)*.
- **Tokens:** véase el paso 9 de los pasos comunes (60 días de usuario; página sin fecha)
  ([Meta][fb-tokens]). Con inicio de sesión de Instagram, el token que da el panel de la app
  dura 60 días ([Meta][ig-ig-login]).
- **Coste de la API:** las páginas consultadas no mencionan precio de uso *(no confirmado)*.
- **Coste del servicio de pago (Apify):** modelo de pago por evento. La página muestra, por
  cada 1.000 resultados, 2,70 USD en el plan gratuito, 2,30 USD en Starter, 1,90 USD en
  Scale y 1,50 USD en Business ([Apify][apify-ig], consultado el 2026-12-12). Los planes
  cuestan 19, 199 y 999 USD al mes y el gratuito incluye 5 USD de uso al mes, sin tarjeta
  ([Apify][apify-pricing], consultado el 2026-12-12). Los pagos con tarjeta se cobran en el
  acto ([condiciones de Apify][apify-terms], sección 7.4); si una tarjeta emitida en Cuba funcionaría,
  *(no confirmado)*.

### 4. Riesgos y qué afecta a Cuba

- **Cuba y Meta:** véase [la sección propia](#cuba-y-meta). Publicar en la cuenta propia es
  lo menos exigente; leer cuentas ajenas es lo que más trámite pide.
- **Servicio de pago:** las condiciones de Meta dicen que no se debe acceder a datos de sus
  productos ni recogerlos con medios automatizados sin su permiso previo ([Meta][meta-tos],
  sección 3.2). Las condiciones de uso de Instagram ([Instagram][ig-terms]) y las normas de
  Meta para desarrolladores van en el mismo sentido: las API de la plataforma son la única
  vía permitida para acceder a datos de forma programada, salvo permiso previo por escrito
  ([Meta][meta-autodata]). La página de las condiciones de Instagram no pudimos leerla
  (carga vacía): el texto exacto de su cláusula es *(no confirmado)*. Apify dice que solo recoge datos públicos ([Apify][apify-ig]). Los riesgos
  son tres: que Meta actúe contra la vía, que un cambio en Instagram la rompa
  *(no confirmado: es un riesgo general de la extracción, sin fuente)* y que dependamos de
  un tercero y de su precio.
- **Decisión pendiente:** cuál de las dos vías para leer se elige al empezar la fase 5 del
  [roadmap](roadmap.md), con esta guía delante.

## Facebook

### 1. Qué cuenta hace falta

- Una **página** de Facebook de DALE y una persona administradora con cuenta personal
  ([pasos comunes](#pasos-comunes-de-meta)).
- Para publicar: la app de Meta con acceso estándar y un token de página.
- Para leer páginas ajenas: la app, además, con **Page Public Content Access**
  ([Meta][ppca]).

### 2. Pasos

**Publicar**

1. Haz los [pasos comunes de Meta](#pasos-comunes-de-meta), en orden, del 1 al 6: persona
   administradora, página, cuenta de desarrollador, app, producto y roles. No hace falta
   Instagram.
2. Quien publique debe poder hacer en la página las tareas `CREATE_CONTENT`, `MANAGE` y
   `MODERATE` ([Meta][fb-posts]) y tener un rol en la app (paso 6 de los pasos comunes).
3. Genera el token de usuario por inicio de sesión de Facebook con `pages_manage_posts`,
   `pages_manage_engagement`, `pages_read_engagement` y `pages_read_user_engagement`;
   `publish_video` solo si se publican vídeos ([Meta][fb-posts]). Añade `pages_show_list`
   para poder listar las páginas y obtener su token: la guía de Instagram la pide para eso
   ([Meta][ig-fb-login]); que Facebook solo la exija no lo dice la página de publicar
   ([Meta][fb-posts]) *(no confirmado)*. Cómo generar el token: [paso 9 de los pasos
   comunes](#pasos-comunes-de-meta).
4. Obtén el token de página de larga duración (paso 9 de los pasos comunes,
   [Meta][fb-tokens]) y el id de la página con `GET /me/accounts` ([Meta][ig-fb-login]).
5. Publica con `POST /<id de la página>/feed`. Para programar, envía `published=false` y
   `scheduled_publish_time`, que debe estar entre 10 minutos y 30 días después de la
   petición ([Meta][fb-posts]).
6. Cuando el dominio exista, completa el paso 7 de los pasos comunes (política de privacidad)
   y decide el paso 8 (modo de desarrollo o en vivo).

**Leer páginas ajenas**

1. Con la app en modo de pruebas, solo se ve el contenido de páginas cuyo administrador
   también tiene un rol en la app ([Meta][ppca]).
2. Para ver páginas de terceros hay que pedir **Page Public Content Access**: exige revisión
   de la app, verificación de la empresa y, a veces, firmar contratos adicionales
   ([Meta][ppca]). Con la app en modo en vivo y sin esa función, no se ve ningún contenido
   público de páginas ([Meta][ppca]).
3. **Alternativa de pago:** un servicio de extracción como el de Instagram. No consultamos
   su precio *(no confirmado)* y le valen los mismos riesgos de arriba.

### 3. Requisitos, límites y coste

- **Programación:** entre 10 minutos y 30 días ([Meta][fb-posts]).
- **Revisión de Meta:** la guía de publicar en páginas no dice si hace falta revisión para
  las páginas que gestionas ([Meta][fb-posts]) *(no confirmado)*. El acceso estándar basta
  para quienes tienen rol en la app ([Meta][meta-access]).
- **Tokens:** véase el paso 9 de los pasos comunes ([Meta][fb-tokens]).
- **Coste:** no se menciona precio de uso de la API en las páginas consultadas
  *(no confirmado)*.

### 4. Riesgos y qué afecta a Cuba

- Page Public Content Access exige verificar una empresa ([Meta][ppca]); que desde Cuba sea
  muy difícil es *(no confirmado)*: es un riesgo, no un hecho (véase [Cuba y Meta](#cuba-y-meta)).
- Los grupos de Facebook no se pueden leer por API: lo afirma nuestra investigación previa
  ([investigacion.md](investigacion.md#2-veredicto-por-pieza)) sin enlace a una fuente de
  Meta *(no confirmado)*.
- Las publicaciones de Facebook van en texto plano ([investigacion.md](investigacion.md#facebook-página)).

## Telegram

### 1. Qué cuenta hace falta

- **Para publicar:** un **bot** creado con @BotFather, administrador del canal o del grupo.
  Está sin decidir si DALE usará un canal o un grupo ([decisiones.md](decisiones.md#cuentas-actuales)).
- **Para leer:** una **cuenta de usuario dedicada** (no la personal de nadie) con la API de
  usuario, y un `api_id` y un `api_hash` de my.telegram.org ([Telegram][tg-api-id]).

### 2. Pasos

**Publicar**

1. Abre un chat con @BotFather y envía `/newbot`; elige un nombre y un nombre de usuario que
   acabe en `bot` ([Telegram][tg-features]).
2. BotFather entrega un token. Guárdalo como un secreto: quien lo tenga controla el bot. Si
   se filtra, `/token` genera uno nuevo ([Telegram][tg-features]).
3. Añade el bot como administrador del canal o del grupo, con permiso para publicar
   mensajes. Esta página no da los pasos de la aplicación de Telegram
   ([Telegram][tg-features]) *(no confirmado)*: se hacen desde los ajustes del canal.
4. Publica con la Bot API: [`sendMessage`][tg-sendmessage] para texto y [`sendPhoto`][tg-sendphoto]
   para imagen ([Telegram][tg-botapi]).

**Leer**

1. Con la cuenta dedicada, entra en my.telegram.org con su número y abre *API development
   tools* ([Telegram][tg-api-id]).
2. Rellena el formulario y copia `api_id` y `api_hash` ([Telegram][tg-api-id]). El `api_hash`
   es secreto y Telegram no deja revocarlo ([Telethon][telethon]).
3. Con Telethon, crea el cliente con esos valores; la primera vez pide iniciar sesión
   ([Telethon][telethon]). La cuenta se une a los canales y grupos elegidos.

### 3. Requisitos, límites y coste

- **Límites de envío:** en un chat, no más de un mensaje por segundo; en un grupo, no más de
  20 mensajes por minuto ([Telegram][tg-faq]).
- **Lectura:** un bot recibe todos los mensajes de los canales donde es miembro
  ([Telegram][tg-faq]); para canales ajenos hace falta la cuenta de usuario.
- **Un `api_id` por número de teléfono** ([Telegram][tg-api-id]).
- **Revisión y coste:** no hay revisión en las páginas consultadas y no se menciona precio
  para uso normal *(no confirmado)*. Los envíos masivos de pago existen, pero DALE no los
  necesita ([Telegram][tg-faq]).

### 4. Riesgos y qué afecta a Cuba

- Usar la API para inundar, enviar spam o falsear contadores lleva a un bloqueo definitivo, y
  las cuentas que entran con clientes no oficiales quedan bajo observación
  ([Telegram][tg-api-id]). Por eso la cuenta de lectura es dedicada.
- Cuba: no encontramos restricción de Telegram para Cuba *(no confirmado en ninguna
  dirección)*.

## WhatsApp

Resumen; el detalle está en [whatsapp.md](whatsapp.md).

- **Cuenta:** un canal y un número dedicado ([decisiones.md](decisiones.md#whatsapp)).
- **Publicar:** no hay vía oficial. Meta excluye a los negocios de Cuba de la WhatsApp
  Business Platform ([Meta][meta-support], consultado el 2026-12-12). La vía recomendada es
  WAHA con el motor GOWS, no oficial, por probar al empezar la fase 4.
- **Leer:** no se contempla.
- **Coste:** WAHA Core es gratuito desde la versión 2026.6.1 ([whatsapp.md](whatsapp.md#recomendación),
  fuente allí, consultada el 2026-12-11).
- **Riesgo:** WhatsApp puede bloquear el número; el botón «copiar» es el plan B.

## Threads

- **Cuenta:** una cuenta de Threads. Si hace falta vincularla a Instagram *(no confirmado)*.
- **Publicar:** sí, con la Threads API. Hasta 250 publicaciones en 24 horas móviles
  ([Meta][threads-posts]), y el texto admite hasta 500 caracteres. Se crea un contenedor y se publica, con unos 30
  segundos de espera entre pasos ([Meta][threads-posts]). Permisos `threads_basic` y
  `threads_content_publish`; sin acceso avanzado a este último, solo se publica para los
  probadores de la app ([Meta][threads-posts]).
- **Leer:** la página general cita guías de búsqueda por palabra clave y de perfiles, sin
  describirlas ([Meta][threads-overview]): si sirven para leer cuentas ajenas, y con qué
  trámite, es *(no confirmado)*.
- **Coste y Cuba:** no hay precio en las páginas consultadas *(no confirmado)*; se rige por
  lo mismo que el resto de Meta ([Cuba y Meta](#cuba-y-meta)).

## X

- **Cuenta:** una cuenta de X y créditos comprados en la consola de desarrolladores; el
  modelo es de pago por uso, sin suscripciones ([X][x-pricing]).
- **Publicar:** 0,015 USD por publicación; con un enlace dentro, 0,200 USD ([X][x-pricing]).
- **Leer:** 0,005 USD por publicación devuelta, con tope de 3 millones de lecturas por ciclo
  de facturación ([X][x-pricing]).
- **Dudas:** la página no da fecha, avisa de que los precios cambian y la consola muestra los
  vigentes ([X][x-pricing]); consultada el 2026-12-12. No dice si hay plan gratuito
  *(no confirmado)*. Si un pago desde Cuba es posible, *(no confirmado)*.

## TikTok

- **Cuenta:** una cuenta de TikTok y una app registrada en TikTok for Developers con el
  producto Content Posting API ([TikTok][tiktok-post]).
- **Publicar:** hace falta que la app tenga aprobado el permiso `video.publish` y que la
  persona lo autorice. Todo lo que publique una app sin auditar queda en modo privado; para
  publicar en abierto, la app debe pasar una **auditoría** ([TikTok][tiktok-post]). Los
  vídeos admiten subida de archivo o descarga desde un dominio verificado; las fotos, solo
  desde un dominio verificado ([TikTok][tiktok-post]).
- **Leer:** *(no confirmado)*; no investigamos su API de lectura.
- **Coste:** no hay precio en la página consultada *(no confirmado)*.

## Bluesky

- **Cuenta:** una cuenta de Bluesky. Para entrar con una aplicación se puede crear una
  **contraseña de aplicación**, separada de la principal, con permisos algo más limitados
  ([AT Protocol][atproto-xrpc]).
- **Publicar:** con la API del protocolo, iniciando sesión con `createSession`
  ([AT Protocol][atproto-xrpc]). La página no menciona aprobación ni pago
  *(no confirmado)*.
- **Límites:** la página responde con un 429 cuando se supera un límite, sin dar cifras
  ([AT Protocol][atproto-xrpc]); la cifra es *(no confirmado)*.
- **Leer:** *(no confirmado)*.

## Flyers

Si las fuentes publican el evento en una **imagen**, el lector puede sacar los datos con un
modelo que lea imágenes. Según la guía de visión de DeepSeek, `deepseek-flash` acepta
imágenes junto al texto, en JPEG, PNG, GIF o WebP, por dirección pública o en base64
([DeepSeek][ds-vision]). La página de precios marca la visión como disponible en
`deepseek-flash` ([DeepSeek][ds-pricing]). Los precios por millón de tokens de ese modelo son
0,15 USD de entrada y 0,60 USD de salida fuera de hora punta, y el doble en hora punta
([DeepSeek][ds-pricing], consultado el 2026-12-12). Lo que **no** sabemos es cómo lee flyers
de verdad: está *(pendiente de comprobar con flyers reales)* al empezar la fase 5.

## Cuba y Meta

Aquí no se omite nada: lo que no tiene fuente va como riesgo.

**Lo único que una fuente dice de Cuba**

- Meta excluye a los negocios de Cuba de la WhatsApp Business Platform y dice que los
  usuarios de Cuba no pueden recibir mensajes enviados con ella ([Meta][meta-support],
  consultado el 2026-12-12). Es la única fuente que nombra a Cuba, y es de WhatsApp, no de
  Instagram ni de Facebook.

**Lo que dicen las fuentes, sin hablar de Cuba**

- **Publicar en lo propio** (la página de Facebook y la cuenta profesional de Instagram de
  DALE): el acceso estándar basta si la app solo sirve a cuentas propias o gestionadas
  ([Meta][ig-overview]); se concede de forma automática a las apps Business, Consumer y
  Gaming ([Meta][meta-access]); no pide verificar la empresa: esa verificación es para el
  acceso avanzado ([Meta][meta-access]).
- **Leer páginas de Facebook ajenas** exige Page Public Content Access: revisión de la app,
  verificación de la empresa y, a veces, contratos adicionales ([Meta][ppca]). El
  acceso avanzado, que exige las mismas revisión y verificación, es el necesario si la app
  sirve a cuentas profesionales de Instagram que no son tuyas ([Meta][ig-overview]); si
  Business Discovery lo exige para leer cuentas ajenas, es *(no confirmado)*.

**Lo que es riesgo (no confirmado)**

- **Restricciones por sanciones en las condiciones para desarrolladores.** El diseño del
  proyecto parte de que esas condiciones restringen el uso desde países bajo sanciones.
  Buscamos en las Condiciones de la plataforma ([Meta][meta-terms]) y en las Políticas para
  desarrolladores ([Meta][meta-devpolicy]) texto sobre sanciones, control de exportaciones o
  Cuba y **no lo encontramos**. Solo exigen cumplir las leyes aplicables
  ([Meta][meta-terms], sección 11.b). *(No confirmado)*: se trata como riesgo real hasta
  que alguien lo compruebe con Meta.
- **Registrarse como desarrolladora o crear la app desde Cuba**, o con un teléfono y un
  correo cubanos: *(no confirmado)*; la página de registro no dice nada de países
  ([Meta][meta-register]).
- **Verificar la empresa** (necesaria para leer páginas ajenas, para Instagram de terceros
  y para el acceso avanzado) con una organización radicada en Cuba: *(no confirmado)*.
  Que desde Cuba sea muy difícil es una impresión nuestra, sin fuente *(no confirmado)*.
- **Que Meta limite la página, la cuenta o la app por estar en Cuba**, aunque solo publique en
  lo propio: *(no confirmado)*.
- **Pagar un servicio de extracción desde Cuba** (Apify, X): *(no confirmado)*.

**Qué hacer con esto:** empezar por publicar en lo propio, que es lo menos exigente según las
fuentes (que no hablan de Cuba), y dejar para después la lectura de páginas ajenas. Quién abre y administra las
cuentas (una persona dentro o fuera del país) lo decide el equipo; si cambia el riesgo,
*(no confirmado)*.

## Fuentes

Todas consultadas el 2026-12-12, salvo la de WhatsApp de `whatsapp.md` (2026-12-11).

**No pudimos leer** (el contenido llegó vacío o incompleto): la ayuda de Meta para crear una
página, la ayuda de Instagram para pasar a cuenta profesional (solo su resumen en un
buscador), las condiciones de uso de Instagram y las páginas de límites de Bluesky. Lo que dependía de ellas va marcado
*(no confirmado)* o con la advertencia correspondiente.

- Meta: [niveles de acceso][meta-access] · [Instagram Platform: visión general][ig-overview] ·
  [Publicar en Instagram][ig-pub] · [Business Discovery][ig-bd] ·
  [Instagram con inicio de sesión de Facebook][ig-fb-login] ·
  [Instagram con inicio de sesión de Instagram][ig-ig-login] ·
  [Publicar en páginas][fb-posts] · [Tokens de larga duración][fb-tokens] ·
  [Page Public Content Access][ppca] · [Registro de desarrolladores][meta-register] ·
  [Condiciones de la plataforma][meta-terms] · [Políticas para desarrolladores][meta-devpolicy] ·
  [Ajustes básicos de la app][meta-basic] · [Condiciones de Facebook][meta-tos] ·
  [Soporte de WhatsApp Business Platform][meta-support] · [Threads: publicar][threads-posts] ·
  [Threads: visión general][threads-overview] · [Crear una app][meta-create-app] ·
  [Roles de la app][meta-roles] · [Modos de la app][meta-modes] ·
  [Graph API Explorer][meta-explorer] · [Recogida automatizada de datos][meta-autodata]
- Ayuda: [Condiciones de uso de Instagram][ig-terms] (no pudimos leerla) ·
  [Instagram profesional][ig-help-pro] · [Vincular Instagram y una página][ig-help-link] ·
  [Meta: conectar una cuenta de Instagram y una página][fb-help-link] ·
  [Meta: crear una página][fb-help-page]
- Telegram: [Funciones de los bots y BotFather][tg-features] · [Preguntas frecuentes de bots][tg-faq] ·
  [Obtener un `api_id`][tg-api-id] · [Bot API][tg-botapi] · [Telethon: iniciar sesión][telethon]
- Otros: [Precios de X][x-pricing] · [TikTok: Content Posting API][tiktok-post] ·
  [AT Protocol: XRPC][atproto-xrpc]
- De pago y modelos: [Apify: Instagram Scraper][apify-ig] · [Precios de Apify][apify-pricing] ·
  [Condiciones de Apify][apify-terms] · [Precios de DeepSeek][ds-pricing] ·
  [DeepSeek: visión][ds-vision]

[meta-access]: https://developers.facebook.com/documentation/development/graph-api/overview/access-levels
[ig-overview]: https://developers.facebook.com/docs/instagram-platform/overview
[ig-pub]: https://developers.facebook.com/docs/instagram-platform/content-publishing/
[ig-bd]: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/business-discovery
[ig-fb-login]: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/get-started
[ig-ig-login]: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/get-started
[fb-posts]: https://developers.facebook.com/docs/pages-api/posts
[fb-tokens]: https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived
[ppca]: https://developers.facebook.com/docs/features-reference/page-public-content-access
[meta-register]: https://developers.facebook.com/docs/development/register
[meta-terms]: https://developers.facebook.com/terms/
[meta-devpolicy]: https://developers.facebook.com/devpolicy
[meta-basic]: https://developers.facebook.com/docs/development/create-an-app/app-dashboard/basic-settings
[meta-tos]: https://www.facebook.com/terms.php
[meta-support]: https://developers.facebook.com/documentation/business-messaging/whatsapp/support
[meta-create-app]: https://developers.facebook.com/docs/development/create-an-app
[meta-roles]: https://developers.facebook.com/docs/development/build-and-test/app-roles
[meta-modes]: https://developers.facebook.com/docs/development/build-and-test/app-modes
[meta-explorer]: https://developers.facebook.com/docs/graph-api/guides/explorer
[meta-autodata]: https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection
[ig-terms]: https://help.instagram.com/581066165581870
[threads-posts]: https://developers.facebook.com/docs/threads/posts
[threads-overview]: https://developers.facebook.com/docs/threads
[ig-help-pro]: https://help.instagram.com/502981923235522
[ig-help-link]: https://help.instagram.com/570895513091465
[fb-help-link]: https://www.facebook.com/business/help/898752960195806
[fb-help-page]: https://www.facebook.com/business/help/104002523024878
[tg-features]: https://core.telegram.org/bots/features
[tg-faq]: https://core.telegram.org/bots/faq
[tg-botapi]: https://core.telegram.org/bots/api
[tg-sendmessage]: https://core.telegram.org/bots/api#sendmessage
[tg-sendphoto]: https://core.telegram.org/bots/api#sendphoto
[tg-api-id]: https://core.telegram.org/api/obtaining_api_id
[telethon]: https://docs.telethon.dev/en/stable/basic/signing-in.html
[x-pricing]: https://docs.x.com/x-api/getting-started/pricing
[tiktok-post]: https://developers.tiktok.com/doc/content-posting-api-get-started
[atproto-xrpc]: https://atproto.com/specs/xrpc
[apify-ig]: https://apify.com/apify/instagram-scraper
[apify-pricing]: https://apify.com/pricing
[apify-terms]: https://docs.apify.com/legal/general-terms-and-conditions
[ds-pricing]: https://api-docs.deepseek.com/quick_start/pricing
[ds-vision]: https://api-docs.deepseek.com/guides/vision
