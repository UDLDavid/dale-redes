# Política de privacidad como cartelera: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** La página `/privacidad/` muestra el texto aprobado en el spec, con pruebas que fijan sus promesas.

**Architecture:** Solo cambia el contenido de `<main>` en la plantilla y las pruebas. La vista, la URL, el CSS y los ajustes no se tocan.

**Tech Stack:** Django (plantilla), pytest con pytest-django, ruff.

**Spec:** `docs/superpowers/specs/2026-12-13-privacidad-cartelera-design.md` (sección «Texto aprobado»).

## Global Constraints

- El texto de la página es, palabra por palabra, el de la sección «Texto aprobado» del spec.
- Los `id` de las secciones no cambian: `que-es`, `datos`, `uso`, `comparticion`, `borrar-datos`, `contacto`.
- El correo sale de `{{ contacto }}`, en `mailto:` dentro de `#borrar-datos` y en `#contacto`.
- Sin `<script>`, sin `<link>`, sin `src="http`.
- La página no contiene «publicidad», «publicitari», «de pago», «WhatsApp» ni «Telegram» (sin distinguir mayúsculas).
- Fecha: «Última actualización: 13 de diciembre de 2026.»

## Review Focus

- El correo de contacto vacío o sin configurar: la página sigue respondiendo 200 (lo cubre la vista actual; no cambia).
- Una palabra prohibida que entra por la plantilla con otra grafía («Publicidad», «WHATSAPP»): la prueba compara en minúsculas.
- Que el ancla `#borrar-datos` siga existiendo con el plazo «30 días», porque Meta enlaza ahí: prueba existente.
- Que el borrado para organizaciones prometa borrar, no solo retirar: prueba nueva con «borramos de DALE tus anuncios».

---

### Task 1: Texto nuevo de la política

**Files:**
- Modify: `paginas/templates/paginas/privacidad.html` (solo el contenido de `<main>`)
- Test: `tests/test_privacidad.py`

**Interfaces:**
- Consumes: la vista `paginas.views.privacidad`, que pasa `contacto` a la plantilla.
- Produces: nada que use otra tarea.

- [ ] **Step 1: Cambiar y añadir las pruebas**

En `tests/test_privacidad.py`:

```python
def test_lista_los_datos_que_guarda(client):
    html = client.get("/privacidad/").content.decode()
    for texto in ("cuentas", "anuncios", "tokens"):
        assert texto in html


def test_menciona_el_servicio_de_ia_y_las_redes_sociales(client):
    html = client.get("/privacidad/").content.decode()
    assert "inteligencia artificial" in html
    assert "de las redes sociales" in html


def test_borrado_para_organizaciones(client):
    html = client.get("/privacidad/").content.decode()
    assert "borramos de DALE tus anuncios" in html


def test_no_menciona_publicidad_ni_fuentes_concretas(client):
    html = client.get("/privacidad/").content.decode().lower()
    for palabra in ("publicidad", "publicitari", "de pago", "whatsapp", "telegram"):
        assert palabra not in html
```

- [ ] **Step 2: Comprobar que fallan**

Run: `uv run pytest tests/test_privacidad.py -q`
Expected: fallan `test_lista_los_datos_que_guarda`, `test_menciona_el_servicio_de_ia_y_las_redes_sociales`, `test_borrado_para_organizaciones` y `test_no_menciona_publicidad_ni_fuentes_concretas` (la página actual dice «No hay publicidad»).

- [ ] **Step 3: Sustituir el contenido de `<main>`**

Copiar el «Texto aprobado» del spec: `<h1>` igual que hoy; cada apartado en su `<section id="…">` con `<h2>`; las listas como `<ul>`; en `#borrar-datos`, un `<p>` con el enlace `mailto:` al correo, la lista de dos casos y un `<p>` con el plazo; `#contacto` y `.fecha` como hoy.

- [ ] **Step 4: Comprobar que pasan y que el código está limpio**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan; ruff sin avisos.

- [ ] **Step 5: Commit**

```bash
git add -- paginas/templates/paginas/privacidad.html tests/test_privacidad.py
git commit -m "feat: política de privacidad como cartelera deportiva (#14)" -- paginas/templates/paginas/privacidad.html tests/test_privacidad.py
```
