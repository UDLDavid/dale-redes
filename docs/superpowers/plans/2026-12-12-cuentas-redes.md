# Cuentas por red y decisiones de la fase 0: plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Añadir la licencia AGPL-3.0, escribir `docs/decisiones.md` y `docs/redes.md`, y
alinear con ellos `README.md`, `docs/roadmap.md` y `docs/investigacion.md`.

**Architecture:** Es documentación, no código. Las «pruebas» son comprobaciones con
`grep`: secciones presentes, fuentes con fecha y ningún término de la lista privada.

**Tech Stack:** Markdown en español; texto oficial de la AGPL-3.0.

**Spec:** `docs/superpowers/specs/2026-12-12-cuentas-redes-design.md` (con su registro de
revisión en `docs/superpowers/specs/reviews/`). Léelo entero antes de empezar.

## Global Constraints

- Repositorio público. La ruta de la lista privada de términos llega en el encargo y nunca se
  escribe en el repo (ni en archivos ni en mensajes de commit). En este plan se llama
  `<lista>`.
- Búsqueda de términos: `grep -F -i -w -f <lista>`, antes del primer `git push` y antes de
  cada push posterior, sobre el diff, los mensajes de commit, el registro de revisión y el
  borrador del texto del PR. Con una sola coincidencia no se sube la rama. (La línea
  `Author:` de `git log` no cuenta: es metadato de git, ya público.)
- Ninguna captura de pantalla con nombres, teléfonos o correos de personas. El ejemplo del
  formulario es inventado; el teléfono va como `+53 5XXX XXXX`.
- Toda cifra y todo trámite (cuotas, caducidad de tokens, revisión de Meta, precios, costes)
  lleva fuente con enlace y fecha de consulta (2026-12-…), o la marca «*(no confirmado)*».
  En «Cuba y Meta» lo no confirmado se presenta como riesgo, nunca se omite.
- Ya citada: la exclusión de Cuba de la WhatsApp Business Platform
  (`https://developers.facebook.com/documentation/business-messaging/whatsapp/support`).
- Prosa clara en español, frases cortas, sin jerga innecesaria.

## Review Focus

- Una afirmación sobre Meta y Cuba sin fuente presentada como hecho: la tarea 2 la marca.
- Un precio o una cuota sin fecha de consulta (cambian a menudo): la tarea 2 los cuenta.
- El ejemplo del formulario con un teléfono completo o un nombre real: la tarea 1 lo frena.
- `LICENSE` que no sea el texto íntegro de la FSF: la tarea 1 compara su suma.
- El roadmap queda incoherente (Telegram aún como lector de la fase 5, o el *scraping* aún
  fuera de alcance): la tarea 3 lo busca.

---

### Task 1: Licencia y `docs/decisiones.md`

**Files:**
- Create: `LICENSE`, `docs/decisiones.md`

- [ ] **Step 1:** Descarga `https://www.gnu.org/licenses/agpl-3.0.txt` tal cual a `LICENSE`.
  Comprueba: `head -1 LICENSE` da `                    GNU AFFERO GENERAL PUBLIC LICENSE` y
  `wc -l LICENSE` da 661.
- [ ] **Step 2:** Escribe `docs/decisiones.md` con una sección por decisión, cada una con su
  fecha (2026-12-11 o 2026-12-12, según el spec): licencia, dominio, servidor, WhatsApp,
  cuentas actuales, orden del lector y campos del formulario. Copia los valores de «Datos
  fijados» del spec. Debajo de los campos, un ejemplo inventado completo tal como se vería
  publicado (emojis incluidos), con dos días, dos precios (CUP y USD) y dos lugares con
  etiqueta.
- [ ] **Step 3:** Verifica: `grep -c '^## ' docs/decisiones.md` ≥ 7;
  `grep -nE '\+53 ?[0-9]{4}' docs/decisiones.md` no da nada (ningún teléfono completo).
- [ ] **Step 4:** Commit `docs: licencia AGPL-3.0 y registro de decisiones (#1)`.

### Task 2: `docs/redes.md`

**Files:**
- Create: `docs/redes.md`

- [ ] **Step 1:** Investiga con fuentes oficiales primero (Meta for Developers, Telegram,
  documentación de cada API, página de precios de Apify y de DeepSeek). Anota enlace y fecha
  de cada dato.
- [ ] **Step 2:** Escribe la tabla resumen (red, tipo de cuenta, publicar, leer, trámites,
  coste, riesgo principal) y una sección `## <Red>` por red en el orden del spec: Instagram,
  Facebook, Telegram, WhatsApp (resumen y enlace a `whatsapp.md`), Threads, X, TikTok,
  Bluesky. Cada sección prioritaria tiene los cuatro apartados del spec, con pasos
  numerados separados para publicar y para leer. Añade una sección `## Cuba y Meta` y una
  `## Fuentes`.
- [ ] **Step 3:** Cubre todo lo que lista el spec en «Contenido que la guía debe cubrir»:
  Cuba y Meta (publicar en lo propio frente a leer páginas ajenas), leer Instagram
  (Business Discovery frente a servicio de pago, con sus riesgos), leer Facebook (Page
  Public Content Access frente a servicio de pago), flyers con DeepSeek (o pendiente de
  comprobar), Telegram (BotFather y API de usuario) y las cuatro redes secundarias.
- [ ] **Step 4:** Verifica: `grep -c '^## ' docs/redes.md` ≥ 11; cada sección de red tiene al
  menos un enlace (`awk` por secciones o revisión a mano); cada cifra con `USD`, `%`, `día`
  o `horas` tiene un enlace o «no confirmado» en la misma línea o la siguiente.
- [ ] **Step 5:** Commit `docs: guía de cuentas y conexión red por red (#1)`.

### Task 3: README, roadmap e investigación

**Files:**
- Modify: `README.md`, `docs/roadmap.md`, `docs/investigacion.md`

- [ ] **Step 1:** README: línea de licencia (AGPL-3.0, enlace a `LICENSE`) y en «Documentos»
  enlaces a `docs/redes.md` y `docs/decisiones.md`. La tabla «Resumen de la investigación»
  se alinea con `redes.md` en la fila de lectura de Instagram y Facebook.
- [ ] **Step 2:** `docs/roadmap.md`, según «Ajustes en documentos existentes» del spec: fase 0
  (decisiones hechas, VPS y cuentas pendientes, enlace a `redes.md`), fase 5 «Lector, primera
  versión (Instagram y Facebook)» con la elección de vía y la lectura de flyers, fase 7 con
  Telegram (Telethon) y Facebook oficial si no se eligió antes, y el punto del *scraping*
  sustituido en «Fuera del alcance por ahora».
- [ ] **Step 3:** `docs/investigacion.md`: sección 7 con las preguntas 1, 2, 4, 5 y 6
  respondidas y enlazadas a `decisiones.md`; donde diga que el lector arranca en Telegram,
  ajústalo.
- [ ] **Step 4:** Verifica: `grep -n 'Fase 5' docs/roadmap.md` menciona Instagram;
  `grep -niE 'scraping' docs/roadmap.md` ya no lo pone fuera de alcance;
  `grep -c 'decisiones.md' docs/investigacion.md` ≥ 5.
- [ ] **Step 5:** Búsqueda de términos (Global Constraints) sobre
  `git log -p origin/main..HEAD` y `git log --format=%B origin/main..HEAD`: 0 coincidencias
  fuera de las líneas `Author:`.
- [ ] **Step 6:** Commit `docs: roadmap e investigación alineados con las decisiones (#1)`.
  No hagas push: lo hace quien encargó el trabajo tras la revisión.
