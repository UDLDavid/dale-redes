# Vía para WhatsApp: diseño breve

Issue #2. Aprobado por la persona el 2026-12-11.

## Intención

Decidir con fundamento cómo se conectará DALE a WhatsApp. Es la pieza de más riesgo del
sistema y ya hay experiencia propia en otro proyecto que conviene aprovechar. La entrega es
conocimiento: un documento con la opinión razonada, no código.

## Datos fijados

- DALE publica en un **canal** de WhatsApp.
- Hay un **número dedicado** que se vinculará como administrador del canal; no se arriesga
  ningún número personal.
- El repositorio es público: el otro proyecto se describe de forma genérica («otro proyecto
  propio»), sin nombre, organización, rutas ni datos suyos.
- Quien construye recibe la ruta del otro proyecto fuera del repositorio (en el encargo o
  la conversación), junto con la lista de términos que no pueden aparecer (nombre,
  organización, rutas, números). Antes de abrir el PR busca esos términos en el diff, los
  mensajes de commit, el texto del PR y el registro de revisión; con una sola coincidencia
  no se abre el PR.

## Objetivos

- Explicar cómo conecta WhatsApp el otro proyecto y qué parte se puede reutilizar.
- Explicar por qué no hay vía oficial (la API de Meta no publica en canales). Que además
  excluya a negocios de Cuba solo se afirma con una fuente citada; sin ella, se omite.
- Comparar las vías no oficiales parecidas: Baileys, whatsmeow, WAHA y Evolution API (con
  una línea para whatsapp-web.js).
- Dar una recomendación y sus riesgos con mitigaciones.

## Fuera de alcance

- Código, contenedores o configuración: llegan en la fase 4 del roadmap.
- Otras redes (issue #1).

## Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| **WAHA con motor GOWS** (elegido, sujeto a la comprobación de Diseño) | API HTTP en Docker, independiente del lenguaje; motor ligero en Go; documenta canales | Capa más entre la app y WhatsApp |
| Baileys directo, como el otro proyecto | Experiencia previa; control total | Obliga a mantener un servicio en Node junto a una app en Python |
| whatsmeow directo | Librería en Go, base del motor GOWS; sin capa intermedia | Obliga a escribir y mantener un servicio en Go junto a una app en Python |
| Evolution API | Multinúmero, muchas integraciones | Pide Postgres y Redis propios; canales peor documentados |
| whatsapp-web.js | Muy usado | Arranca un navegador entero; pesado para un VPS compartido |

## Diseño

- Documento nuevo `docs/whatsapp.md` con las secciones: cómo lo hace el otro proyecto,
  por qué no hay vía oficial, tabla de vías, recomendación, riesgos y mitigaciones, qué se
  reutiliza, fuentes. Los riesgos incluyen perder el canal si se bloquea el número
  dedicado, y qué cuenta conviene que sea su propietaria.
- `docs/investigacion.md`: la sección de WhatsApp queda resumida y enlaza al documento
  nuevo; la fila «Publicar en WhatsApp (canal o grupo existente)» de la tabla de
  veredictos se ajusta a la vía y el motor recomendados, y las preguntas abiertas 2 (la
  parte de WhatsApp) y 3 se marcan respondidas: canal y número dedicado.
- `docs/roadmap.md`, fase 4: «envío a grupos y canal» y «grupo o canal de pruebas» pasan a
  canal, como fijan los datos de arriba.
- La recomendación se condiciona a comprobar en la documentación de WAHA que el motor GOWS
  publica en canales con texto e imagen; la comprobación cita enlace, versión y edición de
  WAHA (Core o Plus) y fecha de consulta. Si GOWS no puede, se dice qué motor sí y con qué
  coste; si ningún motor de WAHA puede, el documento lo dice y presenta las alternativas
  (otra vía de la tabla o el botón «copiar») para que decida la persona.

## Queda a quien construya

- La forma de la tabla comparativa y las fuentes concretas que se citan.
