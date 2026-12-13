# Decisiones de la fase 0

Issue #1. Aquí quedan escritas, en un solo sitio, las respuestas que ya dio el equipo. Cada
una lleva su fecha. Si una cambia, se añade una línea nueva con la fecha del cambio y no se
borra la anterior.

Las cuentas y trámites de cada red están en [redes.md](redes.md); el razonamiento de fondo,
en [investigacion.md](investigacion.md).

## Licencia

- **Decisión:** AGPL-3.0 (GNU Affero General Public License, versión 3).
- **Fecha:** 2026-12-12.
- **Dónde:** el texto íntegro está en [`LICENSE`](../LICENSE), copiado de la versión oficial de
  la Free Software Foundation (<https://www.gnu.org/licenses/agpl-3.0.txt>, consultado el
  2026-12-12).

## Dominio

- **Decisión:** un subdominio de `cubahelada.com` hasta tener un dominio propio. Propuesta:
  `dale.cubahelada.com`.
- **Fecha:** 2026-12-12.
- **Para qué:** servir la web y la página de política de privacidad que Meta pide para sus
  apps ([redes.md](redes.md#pasos-comunes-de-meta)).

## Servidor

- **Decisión:** un VPS de CPU compartida, **aún sin contratar**. Se recomiendan 2 vCPU y 4 GB
  de RAM (razonamiento en el apartado de recursos de
  [investigacion.md](investigacion.md#6-arquitectura-propuesta)).
- **Fecha:** 2026-12-12.
- **Pendiente:** elegir proveedor y contratarlo (fase 0 del [roadmap](roadmap.md)).
- **Cambio (2026-12-13):** DALE está desplegado en el VPS actual, detrás de su Caddy (guía en
  [despliegue.md](despliegue.md)). Ya no hace falta contratar otro.

## WhatsApp

- **Decisión:** DALE publica en un **canal** de WhatsApp, con un **número dedicado** para
  vincular. Ningún número personal entra en juego. La vía técnica (WAHA con el motor GOWS) se
  confirma con una prueba al empezar la fase 4.
- **Fecha:** 2026-12-11.
- **Detalle:** [whatsapp.md](whatsapp.md).

## Cuentas actuales

- **Decisión:** hoy DALE solo tiene la cuenta de WhatsApp. Las primeras que se quieren abrir
  son **Instagram** y **Facebook**.
- **Fecha:** 2026-12-12.
- **Sin decidir:** si Telegram será un canal o un grupo.
- **Guía:** qué cuenta hace falta en cada red y cómo conectarla, en [redes.md](redes.md).

## Orden del lector

- **Decisión:** el lector de redes empieza por **Instagram y Facebook**. Telegram pasa a una
  fase posterior.
- **Fecha:** 2026-12-12.
- **Pendiente:** elegir entre la vía oficial y un servicio de pago de extracción para leer
  esas dos redes. Se decide al empezar la fase 5 del [roadmap](roadmap.md), con
  [redes.md](redes.md) delante.

## Campos del formulario

- **Decisión:** cada publicación sale de un formulario fijo con estos campos, sacados de
  publicaciones reales de DALE.
- **Fecha:** 2026-12-12.

Campos:

- **Título**, con el emoji del deporte.
- 📌 **Descripción.**
- 📅 **Uno o varios días**, cada uno con su ⏰ **horario.**
- 💵 **Precios:** una lista de concepto, monto y moneda (CUP o USD).
- 📍 **Uno o varios lugares**, cada uno con una **etiqueta** («Salida», «Meta»…).
- 📲 **Contacto o inscripción:** teléfono, enlace o texto libre.
- **Imagen.**

### Ejemplo inventado

Todos los datos son ficticios: el nombre, los lugares, los precios y el teléfono (con las
cifras sustituidas por X). Así se vería publicado:

```text
🏃 Carrera popular de los barrios 5K

📌 Carrera abierta a todas las edades, por un circuito llano de cinco kilómetros.
Hay agua en la meta. Se recomienda llevar gorra.

📅 Sábado 20 de marzo
⏰ 7:30 a. m. (salida)
📅 Domingo 21 de marzo
⏰ 8:00 a. m. (entrega de premios)

💵 Inscripción general: 300 CUP
💵 Inscripción con camiseta: 5 USD

📍 Salida: Parque de ejemplo, junto a la fuente
📍 Meta: Plaza de ejemplo, frente al museo

📲 Inscripción: +53 5XXX XXXX
```

La imagen del cartel va aparte, adjunta a la publicación.
