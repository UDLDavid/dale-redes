# Roadmap al día: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `docs/roadmap.md` y `docs/decisiones.md` reflejan el estado real y la visión de DALE, y el issue #8 sabe que el evento va aparte.

**Architecture:** Solo documentación y un comentario en GitHub. Se edita el roadmap fase por fase, conservando su formato (lista y «Hecho cuando»).

**Tech Stack:** Markdown, `gh`.

**Spec:** `docs/superpowers/specs/2026-12-13-roadmap-al-dia-design.md`

## Global Constraints

- El roadmap no menciona la publicidad ni los anuncios de pago.
- Ninguna parte del roadmap dice que falte contratar el servidor.
- `decisiones.md`: no se borra ninguna entrada; la nueva lleva fecha 2026-12-13.
- Los enlaces relativos existentes (`investigacion.md`, `decisiones.md`, `redes.md`, `whatsapp.md`) siguen funcionando.

## Review Focus

- Una pieza nueva en una fase anterior a la que la necesita (la URL pública de imágenes debe estar antes de Instagram, en la fase 1).
- Un «Hecho cuando» que siga pidiendo el VPS o que falte en las fases 7 y 8.
- Contradicción con `decisiones.md` (Telegram sin decidir) o con `despliegue.md`.
- Que la fase 7 deje claro el número distinto para leer grupos de WhatsApp.

---

### Task 1: Roadmap, decisiones e issue #8

**Files:**
- Modify: `docs/roadmap.md`
- Modify: `docs/decisiones.md` (apartado «Servidor»)

**Interfaces:** ninguna.

- [ ] **Step 1: Comprobación previa que debe fallar**

Run: `grep -c "Fase 8" docs/roadmap.md; grep -c "2026-12-13" docs/decisiones.md`
Expected: `0` y `0`.

- [ ] **Step 2: Editar `docs/roadmap.md`**

Cada fase según la lista «Objetivos» y «Para quien construya» del spec, en el mismo orden. Fase 0 con «Hecho» y «Pendiente: cuentas». Fase 1 citando #7 a #10 junto a su pieza. Fase 8 nueva antes de «Fuera del alcance por ahora».

- [ ] **Step 3: Añadir en `docs/decisiones.md`, apartado «Servidor»**

Una entrada nueva debajo de la existente: «**Cambio (2026-12-13):** DALE está desplegado en el VPS actual, detrás de su Caddy (guía en [despliegue.md](despliegue.md)). Ya no hace falta contratar otro.»

- [ ] **Step 4: Verificar**

Run: `grep -ciE "publicidad|de pago" docs/roadmap.md; grep -ciE "contratar" docs/roadmap.md; grep -c "Hecho cuando" docs/roadmap.md; uv run ruff check . && uv run ruff format --check .`
Expected: `0`, `0`, 9 («Hecho cuando» en las fases 0 a 8), ruff limpio.

- [ ] **Step 5: Commit**

```bash
git commit -m "docs: roadmap al día con la visión de DALE (#13)" -- docs/roadmap.md docs/decisiones.md
```

- [ ] **Step 6: Comentario en el issue #8**

Run: `gh issue comment 8 --body-file <archivo>` con: el formulario guarda un **evento** aparte de sus publicaciones por red, para que la web pública (fase 8) reutilice los eventos; enlace a `docs/roadmap.md`.
Expected: la URL del comentario.
