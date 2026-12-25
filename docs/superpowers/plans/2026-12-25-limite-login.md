# Límite de intentos fallidos de inicio de sesión: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Seis fallos seguidos con un mismo nombre de usuario lo bloquean 15 minutos, en el admin y en cualquier `LoginView`, sin guardar la IP ni escribirla en los logs.

**Architecture:** django-axes, con su backend el primero de `AUTHENTICATION_BACKENDS` y su middleware el último de `MIDDLEWARE`, guardando los intentos en Postgres. Un módulo nuevo `dale/acceso.py` le da a axes una IP fija y una cadena de log sin IP ni agente; una plantilla propia en `paginas` es la página del bloqueo. La política de privacidad y `docs/despliegue.md` lo cuentan.

**Tech Stack:** Django 5.2, django-axes 9.1, pytest con pytest-django (`settings`, `caplog`, `django_db`), uv, ruff.

**Spec:** `docs/superpowers/specs/2026-12-25-limite-login-design.md` (revisión en `docs/superpowers/specs/reviews/2026-12-25-limite-login-design.review.md`).

## Global Constraints

- Dependencia: `django-axes>=9.1,<10`, sin el extra `ipware`; `uv.lock` actualizado (`uv add "django-axes>=9.1,<10"`).
- `AXES_LOCKOUT_PARAMETERS = ["username"]`, `AXES_FAILURE_LIMIT = 6`, `AXES_COOLOFF_TIME = timedelta(minutes=15)`, `AXES_RESET_ON_SUCCESS = True`, `AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False`, `AXES_DISABLE_ACCESS_LOG = True`, `AXES_HTTP_RESPONSE_CODE = 429`.
- `AXES_CLIENT_IP_CALLABLE = "dale.acceso.ip_fija"`, que devuelve siempre `"0.0.0.0"`. **Nunca `None`** (con `NULL`, la restricción única de axes no se cumple en Postgres y dos fallos simultáneos abren un hueco sin límite).
- `AXES_SENSITIVE_PARAMETERS = ["username", "ip_address", "csrfmiddlewaretoken"]`; `AXES_CLIENT_STR_CALLABLE = "dale.acceso.cliente_para_log"`; `AXES_LOCKOUT_TEMPLATE = "paginas/acceso_bloqueado.html"`.
- Cada ajuste `AXES_*` lleva un comentario breve con su porqué, en español, como el resto de `dale/settings.py`.
- Texto de la página del bloqueo, exacto: «Demasiados intentos fallidos de inicio de sesión. Vuelve a intentarlo dentro de 15 minutos.» y «Si no puedes esperar, pide a quien administra DALE que te desbloquee.» Los minutos salen de `cooloff_timedelta` (nunca de `cooloff_time`, que es `PT15M`). Sin `{% static %}` y sin nombrar al usuario.
- Logs de axes sin IP ni agente de usuario; nombre de usuario y ruta escapados con `_escapar` de `dale/registro.py`.
- Las pruebas pasan con un Postgres desechable como el del README (en esta tanda, el de la puerta en `127.0.0.1:55433`), con `POSTGRES_*`, `DJANGO_DEBUG=1` y `DJANGO_SECRET_KEY=pruebas`; `uv run ruff check . && uv run ruff format --check .` limpios.

## Review Focus

- Bloquear a un usuario no bloquea a otro (con la IP fija en `0.0.0.0`, un error en `AXES_LOCKOUT_PARAMETERS` bloquearía a todo el equipo): `test_bloquear_a_uno_no_bloquea_a_otro` en Task 1.
- Los fallos en `/admin/login/` y en `/entrar/` suman en el mismo contador del usuario: `test_admin_y_entrar_comparten_contador` en Task 1.
- Una sesión ya abierta no se cierra cuando alguien bloquea ese usuario: `test_bloqueo_no_cierra_sesiones_abiertas` en Task 1.
- Fallos repetidos del mismo usuario y navegador dejan una sola fila y la restricción única se cumple con la IP fija: `test_una_sola_fila_y_restriccion_unica` en Task 1.
- Un nombre de usuario con salto de línea no parte la línea del log de axes: `test_usuario_con_salto_de_linea_no_parte_el_log` en Task 2.

---

### Task 1: Bloqueo tras seis fallos con django-axes

**Files:**
- Modify: `pyproject.toml`, `uv.lock` (con `uv add`)
- Modify: `dale/settings.py` (`INSTALLED_APPS`, `MIDDLEWARE`, `AUTHENTICATION_BACKENDS`, ajustes `AXES_*` menos `AXES_SENSITIVE_PARAMETERS` y `AXES_CLIENT_STR_CALLABLE`, que son de Task 2)
- Create: `dale/acceso.py` (solo `ip_fija` en esta tarea)
- Create: `paginas/templates/paginas/acceso_bloqueado.html`
- Create: `tests/urls_login.py`
- Modify: `docs/despliegue.md`
- Test: `tests/test_limite_login.py`

**Interfaces:**
- Consumes: el registrador `dale.accesos` de `dale/registro.py` (línea `"<MÉTODO> <ruta> <estado> <ms>ms"`).
- Produces: `dale.acceso.ip_fija(request) -> str`; `tests/urls_login.py` con `urlpatterns` = `admin/` (`admin.site.urls`) y `entrar/` (`LoginView.as_view(template_name="admin/login.html")`); en `tests/test_limite_login.py`, las ayudas `_fallar(client, ruta, usuario, veces)`, `_entrar(client, ruta, usuario, clave) -> HttpResponse` y `_adelantar(minutos)` (resta minutos a `attempt_time` de todos los `AccessAttempt`) y la fixture `estaticos_simples` (autouse), que Task 2 reutiliza.

- [ ] **Step 1: Escribir las pruebas**

En `tests/test_limite_login.py`:

- Fixture autouse `estaticos_simples(settings)`: `settings.STORAGES = {**settings.STORAGES, "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}`. Sin ella, la plantilla del admin (con `{% static %}`) da 500 bajo pytest: la depuración está apagada y no hay manifiesto.
- Fixture `ruta` parametrizada con `"/admin/login/"` y `"/entrar/"`; para `/entrar/` pone `settings.ROOT_URLCONF = "tests.urls_login"`.
- Fixture `ana`: `User.objects.create_user("ana", password="clave-buena-123", is_staff=True)`.
- `_fallar` hace `client.post(ruta, {"username": usuario, "password": "mala", "next": "/admin/"})` `veces` veces y devuelve la lista de estados; `_fallar_respuestas` (o un parámetro) da también las respuestas, para mirar la página del bloqueo.
- `_entrar` hace el mismo `post` con la clave dada. «Entra» = estado 302 y `"_auth_user_id" in client.session`.

```python
def test_seis_fallos_bloquean(client, ruta, ana):
    assert _fallar(client, ruta, "ana", 6) == [200] * 5 + [429]
    r = _entrar(client, ruta, "ana", "clave-buena-123")
    assert r.status_code == 429
    assert "_auth_user_id" not in client.session
    texto = r.content.decode()
    assert "Demasiados intentos fallidos de inicio de sesión" in texto
    assert "15 minutos" in texto and "PT15M" not in texto

def test_tras_cinco_fallos_el_acierto_entra_y_pone_a_cero(client, ruta, ana): ...
    # 5 fallos → _entrar 302 con sesión; client.logout(); 5 fallos más → todos 200

def test_el_bloqueo_caduca(client, ruta, ana): ...
    # 6 fallos; _adelantar(16); _entrar → 302 con sesión

def test_fallar_durante_el_bloqueo_no_lo_alarga(client, ruta, ana): ...
    # 6 fallos; _adelantar(10); _fallar 1 → [429]; _adelantar(6); _entrar → 302

def test_usuario_inexistente_tambien_se_bloquea(client, ruta): ...
    # _fallar(client, ruta, "nadie-xyz", 6) == [200] * 5 + [429]; la página del 6.º
    # no contiene "nadie-xyz" (no nombra al usuario)

def test_intento_durante_bloqueo_deja_linea_429(client, ruta, ana, caplog): ...
    # caplog.set_level(INFO, "dale.accesos"); 6 fallos; 1 más; alguna línea de dale.accesos
    # empieza por f"POST {ruta} 429 "
```

Sin parametrizar por ruta:

```python
def test_bloquear_a_uno_no_bloquea_a_otro(client, ana): ...
    # crea "beto"; 6 fallos de "ana" en /admin/login/; _entrar "beto" → 302

def test_admin_y_entrar_comparten_contador(client, settings, ana): ...
    # ROOT_URLCONF = "tests.urls_login"; 3 fallos en /admin/login/ y 3 en /entrar/
    # → el último es 429; _entrar en /entrar/ → 429

def test_bloqueo_no_cierra_sesiones_abiertas(client, ana): ...
    # otro = Client(); otro.force_login(ana); 6 fallos en client; otro.get("/admin/") → 200

def test_una_sola_fila_y_restriccion_unica(client, ana): ...
    # 3 fallos; AccessAttempt.objects.count() == 1 y su ip_address == "0.0.0.0";
    # crear otra con el mismo username, ip_address y user_agent dentro de
    # transaction.atomic() lanza IntegrityError

def test_authenticate_sin_peticion_falla(ana): ...
    # pytest.raises(AxesBackendRequestParameterRequired): authenticate(username="ana", password=...)
```

Todas con `pytest.mark.django_db` (marca de módulo).

- [ ] **Step 2: Comprobar que fallan**

Run: `uv run pytest tests/test_limite_login.py -q`
Expected: fallan por importación (`axes` no está instalado) o, si se escribe antes la dependencia, por estados 200 donde se espera 429.

- [ ] **Step 3: Añadir la dependencia**

Run: `uv add "django-axes>=9.1,<10"`
Expected: `pyproject.toml` con la línea en `dependencies` y `uv.lock` actualizado.

- [ ] **Step 4: Escribir `ip_fija`, la plantilla, `tests/urls_login.py` y los ajustes**

- `dale/acceso.py`: docstring de módulo («Ajustes de axes: sin IP ni agente.») y `ip_fija(request) -> str` que devuelve `"0.0.0.0"`, con un docstring de dos líneas sobre por qué no `None` (la restricción única de axes con `NULL`).
- `paginas/templates/paginas/acceso_bloqueado.html`: página completa, autocontenida, con la misma cabecera (`lang="es"`, `viewport`) que `privacidad.html`; el texto exacto de Global Constraints, con los minutos como `{% widthratio cooloff_timedelta.seconds 60 1 %}`.
- `dale/settings.py`: `"axes"` al final de `INSTALLED_APPS`; `"axes.middleware.AxesMiddleware"` al final de `MIDDLEWARE`; `AUTHENTICATION_BACKENDS` con axes primero; los `AXES_*` de Global Constraints salvo `AXES_SENSITIVE_PARAMETERS` y `AXES_CLIENT_STR_CALLABLE`, juntos en un bloque con su comentario de porqué. `from datetime import timedelta`.

- [ ] **Step 5: Documentar en `docs/despliegue.md`**

Una sección corta tras la de los logs: tras seis fallos seguidos con un usuario, ese usuario queda bloqueado 15 minutos (también en el admin); desbloquear antes con `docker compose exec web python manage.py axes_reset_username <usuario>` (o `axes_reset` para todos) o borrando el intento en el admin («Access attempts»); los avisos `AXES:` de `docker compose logs web` son los fallos y los bloqueos, y los intentos durante un bloqueo se ven como líneas de acceso con 429.

- [ ] **Step 6: Comprobar que pasa todo**

Run: `uv run python manage.py makemigrations --check --dry-run && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: «No changes detected»; todas las pruebas pasan (las migraciones de axes se aplican en la base de pruebas, vacía); ruff sin avisos.

- [ ] **Step 7: Commit**

```bash
git add -- pyproject.toml uv.lock dale/settings.py dale/acceso.py paginas/templates/paginas/acceso_bloqueado.html tests/urls_login.py tests/test_limite_login.py docs/despliegue.md
git commit -m "feat: bloqueo de 15 minutos tras seis fallos de inicio de sesión (#20)" -- pyproject.toml uv.lock dale/settings.py dale/acceso.py paginas/templates/paginas/acceso_bloqueado.html tests/urls_login.py tests/test_limite_login.py docs/despliegue.md
```

---

### Task 2: Sin IP, agente ni secretos en logs y base, y la política de privacidad

**Files:**
- Modify: `dale/acceso.py` (añadir `cliente_para_log`)
- Modify: `dale/registro.py` (solo si `_escapar` pasa a pública; si se renombra, se actualiza su uso)
- Modify: `dale/settings.py` (`AXES_SENSITIVE_PARAMETERS`, `AXES_CLIENT_STR_CALLABLE`)
- Modify: `paginas/templates/paginas/privacidad.html`
- Test: `tests/test_limite_login.py`, `tests/test_privacidad.py`

**Interfaces:**
- Consumes: `_fallar`, `_entrar`, `ruta`, `ana` y `estaticos_simples` de Task 1; `_escapar(valor: str) -> str` de `dale/registro.py`.
- Produces: `dale.acceso.cliente_para_log(username: str | None, ip_address: str | None, user_agent: str | None, path_info: str | tuple | list | None, request) -> str`, que devuelve `f'usuario "{u}" en {ruta}'` con `u` y `ruta` escapados (`None` → `""`; tupla o lista → su primer elemento).

- [ ] **Step 1: Escribir las pruebas**

En `tests/test_limite_login.py`:

```python
def test_sin_ip_ni_secretos_en_la_base(client, ruta, ana):
    for _ in range(3):
        client.post(ruta, {"username": "ana", "password": "clave-probada-xyz",
                           "csrfmiddlewaretoken": "token-csrf-xyz"},
                    REMOTE_ADDR="203.0.113.77", HTTP_USER_AGENT="Navegador-Prueba/1.0")
    for a in AccessAttempt.objects.all():
        assert a.ip_address == "0.0.0.0"
        datos = a.get_data + a.post_data
        for secreto in ("203.0.113.77", "clave-probada-xyz", "token-csrf-xyz"):
            assert secreto not in datos

def test_logs_de_axes_sin_ip_ni_agente(client, ruta, ana, caplog):
    # mismos fallos con REMOTE_ADDR y HTTP_USER_AGENT reconocibles (6, para que haya bloqueo)
    textos = [r.getMessage() for r in caplog.records if r.name.startswith("axes")]
    assert any('usuario "ana"' in t for t in textos)
    assert all("203.0.113.77" not in t and "Navegador-Prueba" not in t for t in textos)

def test_usuario_con_salto_de_linea_no_parte_el_log(client, ana, caplog):
    # _fallar(client, "/admin/login/", "ana\nAXES: falso", 1)
    # ningún registro de axes contiene "\n" y alguno contiene "\\n"

def test_cliente_para_log_sin_usuario_ni_ruta():
    assert cliente_para_log(None, "0.0.0.0", "x", None, None) == 'usuario "" en '
    assert cliente_para_log("ana", None, None, ("/admin/login/",), None) == 'usuario "ana" en /admin/login/'
```

En `tests/test_privacidad.py`, `test_menciona_los_intentos_fallidos(client)`: la página contiene «intentos fallidos de inicio de sesión» y «15 minutos».

- [ ] **Step 2: Comprobar que fallan**

Run: `uv run pytest tests/test_limite_login.py tests/test_privacidad.py -q -k "secretos or logs or salto or cliente_para_log or intentos_fallidos"`
Expected: fallan las de logs (axes escribe IP y agente con su formato propio), el token CSRF en `post_data`, `cliente_para_log` (no existe) y la de privacidad; `test_sin_ip...` puede pasar ya en la parte de la IP.

- [ ] **Step 3: Escribir `cliente_para_log` y los dos ajustes**

`cliente_para_log` en `dale/acceso.py` con la firma de Interfaces; no usa `ip_address`, `user_agent` ni `request`. En `dale/settings.py`, `AXES_SENSITIVE_PARAMETERS` y `AXES_CLIENT_STR_CALLABLE` de Global Constraints, con su comentario. Si `_escapar` se importa desde otro módulo, renombrarla a `escapar` en `dale/registro.py`.

- [ ] **Step 4: Añadir el punto de la política de privacidad**

En «Qué datos guarda» de `paginas/templates/paginas/privacidad.html`, un `<li>` más: «Los intentos fallidos de inicio de sesión: el nombre de usuario probado, la página desde la que se intentó, el navegador y los demás campos del formulario salvo la contraseña, sin la dirección IP. Sirven para frenar a quien pruebe contraseñas, dejan de contar a los 15 minutos y se borran en el siguiente intento de inicio de sesión.»

- [ ] **Step 5: Comprobar que pasa todo**

Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
Expected: todas las pruebas pasan; ruff sin avisos.

- [ ] **Step 6: Commit**

```bash
git add -- dale/acceso.py dale/registro.py dale/settings.py paginas/templates/paginas/privacidad.html tests/test_limite_login.py tests/test_privacidad.py
git commit -m "feat: intentos fallidos sin IP ni secretos, y la política lo cuenta (#20)" -- dale/acceso.py dale/registro.py dale/settings.py paginas/templates/paginas/privacidad.html tests/test_limite_login.py tests/test_privacidad.py
```
