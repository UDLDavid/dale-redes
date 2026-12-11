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

## Objetivos

- Explicar cómo conecta WhatsApp el otro proyecto y qué parte se puede reutilizar.
- Explicar por qué no hay vía oficial (la API de Meta no publica en canales y excluye a
  negocios de Cuba).
- Comparar las vías no oficiales parecidas: Baileys, whatsmeow, WAHA y Evolution API (con
  una línea para whatsapp-web.js).
- Dar una recomendación y sus riesgos con mitigaciones.

## Fuera de alcance

- Código, contenedores o configuración: llegan en la fase 4 del roadmap.
- Otras redes (issue #1).

## Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| **WAHA con motor GOWS** (elegido) | API HTTP en Docker, independiente del lenguaje; motor ligero en Go; documenta canales | Capa más entre la app y WhatsApp |
| Baileys directo, como el otro proyecto | Experiencia previa; control total | Obliga a mantener un servicio en Node junto a una app en Python |
| Evolution API | Multinúmero, muchas integraciones | Pide Postgres y Redis propios; canales peor documentados |
| whatsapp-web.js | Muy usado | Arranca un navegador entero; pesado para un VPS compartido |

## Diseño

- Documento nuevo `docs/whatsapp.md` con las secciones: cómo lo hace el otro proyecto,
  por qué no hay vía oficial, tabla de vías, recomendación, riesgos y mitigaciones, qué se
  reutiliza, fuentes.
- `docs/investigacion.md`: la sección de WhatsApp queda resumida y enlaza al documento
  nuevo; la tabla de veredictos se actualiza si cambia algo.
- La recomendación se condiciona a comprobar en la documentación de WAHA que el motor GOWS
  publica en canales con texto e imagen; si no, se dice qué motor sí y con qué coste.

## Queda a quien construya

- La forma de la tabla comparativa y las fuentes concretas que se citan.
