# Cuentas por red y decisiones de la fase 0: diseño breve

Issue #1. Aprobado por la persona el 2026-12-12.

## Intención

Que el equipo sepa, red por red, qué cuenta pedir y cómo enlazarla al sistema en cuanto se
lo pidan, empezando por Instagram y Facebook, y que las respuestas ya dadas (licencia,
dominio, servidor, WhatsApp, formulario, fuentes del lector) queden escritas en el repo. La
entrega es documentación y el archivo de licencia, no código.

## Datos fijados

- **Licencia:** AGPL-3.0.
- **Dominio:** un subdominio de `cubahelada.com` (propuesta: `dale.cubahelada.com`) hasta
  tener un dominio propio. Ahí irá la página de política de privacidad que pide Meta para
  sus apps.
- **Servidor:** VPS aún sin contratar; se recomiendan 2 vCPU y 4 GB de RAM.
- **WhatsApp:** canal y número dedicado (ya documentado en `docs/whatsapp.md`).
- **Cuentas actuales:** hoy DALE solo tiene la cuenta de WhatsApp; las primeras que se
  quieren abrir son Instagram y Facebook.
- **Lector:** empieza por Instagram y Facebook.
- **Campos del formulario**, sacados de publicaciones reales de DALE:
  - título con el emoji del deporte;
  - 📌 descripción;
  - 📅 uno o varios días, cada uno con su ⏰ horario;
  - 💵 precios como lista de concepto, monto y moneda (CUP o USD);
  - 📍 uno o varios lugares, cada uno con una etiqueta («Salida», «Meta»…);
  - 📲 contacto o inscripción (teléfono, enlace o texto libre);
  - imagen.
- **Privacidad:** las capturas de publicaciones reales no entran en el repo (llevan
  teléfonos de organizadores), ni ninguna captura que muestre nombres, teléfonos o correos
  de personas (por ejemplo, de los pasos en Meta o en BotFather). El ejemplo del formulario
  es inventado: nombres, lugares, precios y teléfono ficticios (el teléfono con las cifras
  sustituidas por X, por ejemplo `+53 5XXX XXXX`, nunca un número completo).
- **Repo público:** no puede aparecer ningún término de una lista privada que está fuera del
  repo. Antes del primer `git push` de la rama se buscan esos términos, como palabra entera
  y sin distinguir mayúsculas (`grep -F -i -w -f <lista>`), en el diff, los mensajes de
  commit, el registro de revisión y el borrador del texto del PR; con una sola coincidencia
  no se sube la rama ni se abre el PR. La búsqueda se repite antes de cada push posterior.
  Las instantáneas de revisión (`docs/superpowers/specs/reviews/*.snap.md`) quedan fuera de
  git con una regla en `.gitignore`. Quien construye recibe la ruta de la lista en el
  encargo, no en el repo.

## Objetivos

- Añadir `LICENSE` con el texto oficial e íntegro de la AGPL-3.0 y mencionarla en el README.
- Escribir `docs/redes.md`: guía red por red para crear y conectar cada cuenta, para
  publicar y para leer.
- Escribir `docs/decisiones.md`: las respuestas de la fase 0 en un solo sitio.
- Alinear `docs/roadmap.md` y `docs/investigacion.md` con esas decisiones.

## Fuera de alcance

- Crear las cuentas o la app de Meta: lo hace el equipo siguiendo la guía.
- Código, contenedores o configuración.
- Elegir entre la vía oficial y el servicio de pago para leer Instagram y Facebook: se
  decide al empezar la fase 5, con la guía delante.
- Repetir lo de WhatsApp: `redes.md` resume en pocas líneas y remite a `whatsapp.md`.

## Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| **Una guía `redes.md` y un registro `decisiones.md`** (elegido) | La guía es para actuar; las decisiones quedan en un sitio fácil de encontrar | Dos archivos nuevos |
| Ampliar `investigacion.md` | Un archivo menos | Mezcla estudio de viabilidad con pasos operativos; se vuelve largo |
| Un archivo por red | Cada guía se lee sola | Muchos archivos casi vacíos para las redes secundarias |

## Diseño

### `docs/redes.md`

Empieza con una tabla resumen: red, tipo de cuenta, publicar (sí/no y vía), leer (sí/no y
vía), trámites, coste y riesgo principal. Después una sección por red, en este orden:

- **Prioritarias:** Instagram, Facebook (página), Telegram, WhatsApp (resumen y enlace a
  `whatsapp.md`).
- **Por si se piden:** Threads, X, TikTok, Bluesky (más breves).

Cada sección responde:

1. **Qué cuenta hace falta** (por ejemplo: Instagram profesional vinculada a una página de
   Facebook; bot de Telegram; app de Meta con acceso estándar).
2. **Pasos para crearla y conectarla**, numerados, por separado para publicar y para leer.
   Para Meta incluye: cuenta personal administradora, página, cuenta de Instagram
   profesional vinculada, app de desarrollador, permisos, tokens de página de larga
   duración y la página de política de privacidad en el subdominio.
3. **Requisitos, límites y coste:** cuotas (por ejemplo, publicaciones por día en
   Instagram), caducidad de tokens, revisión de Meta, precios.
4. **Riesgos y qué afecta a Cuba.**

Toda cifra y todo trámite de la guía (las columnas trámites y coste de la tabla resumen, y
las cuotas, la caducidad de tokens, la revisión de Meta y los precios del apartado 3) lleva
fuente citada (enlace y fecha de consulta) o se marca como no confirmado. Lo mismo vale para
el contenido que la guía debe cubrir, que, si no encuentra fuente, se omite o se marca como
no confirmado (en «Cuba y Meta» no se omite):

- **Cuba y Meta.** Meta excluye a los negocios de Cuba de la plataforma de WhatsApp
  Business (ya citado en `whatsapp.md`). Las condiciones de Meta para desarrolladores
  restringen el uso desde países bajo sanciones. La guía distingue: publicar en la propia
  página y la propia cuenta de Instagram con acceso estándar, sin verificar la empresa; y
  leer páginas de Facebook ajenas, que exige Page Public Content Access, revisión de la app
  y verificación de la empresa, y que desde Cuba se ve muy difícil. Cada una de estas
  afirmaciones lleva su fuente; la que no la tenga se marca como no confirmada y se presenta
  como riesgo, no como hecho.
- **Leer Instagram.** La vía oficial (Business Discovery) solo lee cuentas profesionales y
  exige que DALE tenga también una cuenta profesional conectada a la app. La alternativa son
  servicios de pago de extracción (Apify como ejemplo), con precio por cada mil
  publicaciones y pago con tarjeta internacional. Los riesgos de esa vía (condiciones de uso
  de Meta, cambios que la rompen, dependencia de un tercero) se dicen.
- **Leer Facebook.** Igual: vía oficial con Page Public Content Access o servicio de pago.
- **Flyers.** Si las fuentes publican la información en una imagen, el lector puede sacar
  los datos con un modelo que lea imágenes (DeepSeek, con fuente que confirme que su API
  acepta imágenes; sin ella, se dice como pendiente de comprobar).
- **Telegram:** bot creado con BotFather como administrador del canal para publicar; para
  leer, una cuenta dedicada con la API de usuario (`api_id` de my.telegram.org).
- **Threads, X, TikTok, Bluesky:** tipo de cuenta, si su API permite publicar y leer, coste
  (X cobra por la API) y trámites (TikTok exige auditoría para publicar en público).

### `docs/decisiones.md`

Registro breve con fecha de cada decisión: licencia, dominio, servidor, WhatsApp, cuentas
actuales, orden del lector y campos del formulario. Los campos van en una lista y debajo un
ejemplo inventado completo, tal como se vería publicado.

### Ajustes en documentos existentes

- **README:** una línea con la licencia y enlaces a `redes.md` y `decisiones.md`.
- **`docs/roadmap.md`:**
  - Fase 0: marcar como hechas las decisiones tomadas (licencia, dominio y WhatsApp) y dejar
    pendiente la contratación del VPS y la creación de cuentas, con enlace a `redes.md`.
  - Fase 5 pasa a «Lector, primera versión (Instagram y Facebook)». Empieza eligiendo vía
    (Business Discovery o servicio de pago) con `redes.md` delante. Se mantienen la
    clasificación con DeepSeek, la bandeja de propuestas y se añade la lectura de flyers.
  - Fase 7 («más fuentes») pasa a ser Telegram con Telethon, más Facebook por la vía
    oficial si no se eligió en la fase 5.
  - «Fuera del alcance por ahora»: el punto «*Scraping* de Facebook o Instagram fuera de las
    API oficiales» deja de estar fuera; se sustituye por una nota de que el servicio de pago
    es una de las dos vías a decidir en la fase 5.
- **`docs/investigacion.md`:** la sección 7 marca respondidas las preguntas 1 (formulario),
  2 (cuentas: hoy solo WhatsApp; Instagram y Facebook por abrir; Telegram sin decidir canal
  o grupo), 4 (fuentes: Instagram y Facebook primero), 5 (VPS pendiente, subdominio) y 6
  (AGPL-3.0), cada una con enlace a `decisiones.md`. Donde el texto diga que el lector
  arranca en Telegram, se ajusta.

## Queda a quien construya

- Las fuentes concretas, la forma de la tabla resumen y el ejemplo inventado del formulario.
