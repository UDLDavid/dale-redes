# Registro de revisión: 2026-12-11-whatsapp-design

id | ronda | severidad | ubicación | hallazgo | estado | resolución
---|---|---|---|---|---|---
R1-01 | 1 | Riesgo Alto | Datos fijados / Objetivos | Sin comprobación previa al PR de que no se filtran nombre, rutas o datos del otro proyecto | aceptado | Datos fijados: lista de términos entregada fuera del repo y búsqueda en diff, commits, PR y registro antes de abrir el PR
R1-02 | 1 | Riesgo Alto | Objetivos | No dice cómo accede quien construye al otro proyecto sin filtrar su ruta | aceptado | Datos fijados: la ruta llega en el encargo o la conversación, nunca en el repo
R1-03 | 1 | Riesgo Alto | Diseño | La comprobación en la documentación de WAHA no exige enlace, versión ni fecha | aceptado | Diseño: la comprobación cita enlace, versión y edición (Core/Plus) de WAHA y fecha de consulta
R1-04 | 1 | Riesgo Alto | Diseño / Enfoques considerados | Sin salida si GOWS (o ningún motor) no publica imagen en canales | aceptado | Tabla: «elegido, sujeto a la comprobación»; Diseño: si ningún motor puede, el documento presenta alternativas (otra vía o botón «copiar») y decide la persona
R1-05 | 1 | Riesgo Alto | Datos fijados | Roadmap y preguntas abiertas siguen con grupos y canal | aceptado | Diseño: roadmap fase 4 pasa a canal; preguntas abiertas 2 (WhatsApp) y 3 se marcan respondidas. README no menciona grupos de WhatsApp (líneas 12 y 33), no se toca
R1-06 | 1 | Riesgo Alto | Objetivos | «Excluye a negocios de Cuba» sin fuente | aceptado | Objetivos: solo se afirma con fuente citada; sin ella, se omite
R1-07 | 1 | Menor | Enfoques considerados | whatsmeow en objetivos pero no en la tabla | aceptado | Tabla: fila «whatsmeow directo»
R1-08 | 1 | Menor | Datos fijados | No dice quién es propietario del canal ni cubre perderlo si bloquean el número | aceptado | Diseño: los riesgos incluyen perder el canal y qué cuenta conviene como propietaria; la elección de propietario queda a la persona
R1-09 | 1 | Menor | Diseño | «La tabla de veredictos se actualiza si cambia algo» no dice qué fila | aceptado | Diseño: nombra la fila «Publicar en WhatsApp (canal o grupo existente)»

Ronda 1: sin verificar = 3 (WAHA Core quizá no envía imágenes, cubierto en parte por R1-03 al exigir la edición; NOWEB basado en Baileys; Evolution API quizá sin Redis obligatorio). Línea final B=0 A=6 M=3 omitidos=0: cuadra con el recuento.
