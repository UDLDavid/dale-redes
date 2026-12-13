# Registro de revisión: 2026-12-13-roadmap-al-dia-design

id | ronda | severidad | ubicación | hallazgo | estado | resolución
---|---|---|---|---|---|---
R1-01 | 1 | Riesgo Alto | Objetivos, Fase 7 | El número que publica en el canal se une a grupos; un bloqueo por leer grupos tumba la publicación de la fase 4 | aceptado | Fase 7 pide un número distinto del que publica (whatsapp.md:145-148 «Solo publicar en el canal»); si el equipo usa el mismo, el roadmap avisa del riesgo
R1-02 | 1 | Riesgo Alto | Objetivos, Fase 7 | Si la fase 4 acaba en copia manual no hay WAHA y la fase 7 depende de él | aceptado | Fase 7: si la fase 4 se quedó con la copia, WAHA se despliega ahí solo para leer
R1-03 | 1 | Riesgo Alto | Objetivos, Fases 5 y 7 | Leer datos de terceros con una política que solo cubre lo del equipo; la revisión PPCA de Meta la mira | aceptado | Nueva viñeta Fase 5: ampliar la política antes de leer fuentes y de pedir la revisión; Fase 7 la amplía a grupos; «Fases 4 a 6» pasa a «Fases 4 y 6»
R1-04 | 1 | Riesgo Alto | Objetivos, Fase 1 | El volumen de imágenes no entra en la migración de despliegue.md (solo pg_dump) | aceptado | Fase 1: la migración de despliegue.md pasa a copiar también el volumen
R1-05 | 1 | Riesgo Alto | Objetivos, Fase 3 | Sin copiar la clave de cifrado al migrar, los tokens no se descifran (despliegue.md:241-242 la trata como opcional) | aceptado | Fase 3: la clave entra en las copias del .env y en la migración como obligatoria
R1-06 | 1 | Riesgo Alto | No objetivos / Fase 1 | Fase 1 en curso (#7-#10); sus piezas nuevas no tienen issue y la fase puede cerrarse sin ellas | aceptado | Sin abrir issues (no objetivo intacto): el «Hecho cuando» de la fase 1 añade evento aparte, imágenes servidas y copias
R1-07 | 1 | Riesgo Alto | Objetivos, Fase 1 | Las copias no cubren el .env ni la clave de cifrado: una restauración deja tokens ilegibles | aceptado | Fase 1: copia aparte del .env con sus claves. caddy-data no se añade: es de la infraestructura compartida de Caddy, no de DALE, y los certificados se vuelven a pedir
R1-08 | 1 | Menor | Objetivos, Fase 3 | «Publicar en todas» llega antes que WhatsApp; no queda claro si lo incluye | aceptado | Fase 3: las redes conectadas en ese momento; WhatsApp entra con la fase 4, o queda fuera si es copia manual
R1-09 | 1 | Menor | Para quien construya | El «Hecho cuando» de la fase 0 sigue pidiendo el VPS contratado, contra el anti-objetivo | aceptado | La fase 0 deja de pedir el VPS: solo credenciales de prueba
R1-10 | 1 | Menor | Para quien construya | La fase 7 no tiene «Hecho cuando» | aceptado | Nuevo: las propuestas de un grupo de WhatsApp elegido llegan a la bandeja
R1-11 | 1 | Menor | Objetivos, Fase 1 | Las imágenes de borradores quedan en una URL pública antes de decidir publicarlas | aceptado | Fase 1: nombre que no se pueda adivinar
R1-12 | 1 | Menor | Objetivos, Fase 1 / Fase 3 | La URL pública de imágenes quedaría en las fases 1 y 3 | aceptado | Fase 3: deja de pedirla, ya la da la fase 1

Ronda 1: sin verificar: 3 (tamaño del VPS frente a 2 vCPU/4 GB en decisiones.md; canal de notificaciones de la fase 8; Threads con la misma app de Meta sin confirmar en redes.md). Línea final B=0 A=7 M=5 omitidos=0: cuadra con el recuento propio.
