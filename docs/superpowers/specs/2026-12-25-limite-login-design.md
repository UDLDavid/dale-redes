# Límite de intentos fallidos de inicio de sesión (issue #20)

Diseño corto. Petición `e8ffba3b` · tarea `402b4e9d`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). No es un defecto de
ninguna tarea: es una protección que falta, no código que funcione mal. Revisado en la ronda 1
(`reviews/2026-12-25-limite-login-design.review.md`).

## Intención

El admin de Django está en internet (`dale/urls.py`: `path("admin/", admin.site.urls)`) y
Django no limita los intentos de inicio de sesión. Hoy no hay cuentas y el riesgo es nulo, pero
en cuanto #7 cree las del equipo cualquiera podrá probar contraseñas sin freno contra
`/admin/login/` y contra la pantalla de inicio de sesión nueva. Una cuenta del equipo publicará
en todas las redes de DALE. El freno tiene que estar antes de que existan esas cuentas.

## Objetivos

- Seis intentos fallidos seguidos con un mismo nombre de usuario lo bloquean: el 6.º fallo ya
  responde con la página del bloqueo y, durante 15 minutos, ni la contraseña correcta entra.
- Un inicio de sesión correcto dentro del límite (tras cinco fallos o menos) entra y pone el
  contador a cero.
- «Seguidos» quiere decir dentro de una ventana deslizante: cada intento fallido deja de contar
  15 minutos después de su último fallo. Con un mismo navegador, el bloqueo dura 15 minutos desde
  el 6.º fallo. Si los fallos vienen de varios navegadores, axes guarda una fila por usuario y
  navegador, cada una caduca por su cuenta y el bloqueo puede durar menos; el ritmo de prueba
  sigue siendo, como mucho, de unos seis intentos cada 15 minutos por usuario.
- El bloqueo es siempre temporal: seguir probando contraseñas durante él no lo alarga.
- Cubre a la vez el admin y cualquier inicio de sesión que pase por la autenticación de Django
  con la petición (`authenticate(request, …)`, que es lo que hace `LoginView`), así que cubrirá
  la pantalla del equipo de #7 sin tocarla.
- Quien queda bloqueado ve una página en español que dice que hay demasiados intentos y que
  vuelva a probar dentro de 15 minutos, con estado HTTP 429.
- Cada fallo que cuenta y cada bloqueo dejan un aviso de axes en los logs (los de #18), sin IP
  ni agente de usuario. Los intentos durante el bloqueo no dejan aviso de axes (con el ajuste
  elegido, axes ni los registra), pero sí su línea de acceso de #18:
  `POST /admin/login/ 429 …ms`.

## No objetivos

- Limitar por IP. Detrás del proxy del servidor, Django ve como origen la IP del proxy (no se
  leen cabeceras de reenvío para la IP), así que un límite por IP bloquearía a todo el equipo a
  la vez. Confirmar qué IP llega queda en #25, para David.
- Frenar a quien prueba una contraseña contra muchos usuarios distintos (rociado de
  contraseñas). Con un equipo pequeño y nombres de usuario no públicos, no compensa.
- Segundo factor, CAPTCHA o avisos por correo de bloqueo.
- Construir la pantalla de inicio de sesión del equipo: es #7.

## Anti-objetivos

- **Nunca un bloqueo permanente.** Quien conozca un nombre de usuario puede bloquearlo a
  propósito; por eso el bloqueo es corto y seguir probando durante él no lo alarga.
- **Nunca un hueco que deje probar sin límite.** Ninguna combinación de peticiones (simultáneas,
  con navegadores distintos) puede hacer que los fallos dejen de contar.
- **No guardar la IP de nadie ni escribir IP o agente de usuario en los logs.** Mantiene el
  criterio de #18 y de Caddy.
- **No guardar contraseñas probadas ni el token CSRF** en la base ni en los logs.
- **No revelar si un usuario existe:** el bloqueo se aplica igual a nombres que no existen.
- No dejar fuera la comprobación de salud ni el resto de páginas públicas: el límite solo actúa
  en los intentos de inicio de sesión.

## Enfoques

1. **django-axes (elegido).** Paquete mantenido de Jazzband, el que recomendó la auditoría. Se
   engancha a la autenticación de Django (un backend y un middleware), así que cubre el admin y
   cualquier `LoginView` sin tocarlos. Guarda los intentos en Postgres, compartidos entre los dos
   workers de gunicorn, trae órdenes para desbloquear y sus registros se ven en el admin. La
   versión 9.1 pide Django ≥ 5.2, la que usa el proyecto. Coste: una dependencia y sus
   migraciones, y hay que ajustarlo para que no guarde la IP.
2. Implementación propia: un modelo con el contador por usuario, un backend que rechaza a los
   bloqueados y las señales `user_login_failed` y `user_logged_in`. Unas 100 líneas con su
   migración, que habría que probar y mantener nosotros, para hacer lo mismo que axes.
   Descartado.
3. Límite en Caddy o solo dejar el admin detrás de la VPN. Caddy no trae limitación de
   peticiones sin un módulo aparte, solo podría limitar por IP (ver no objetivos) y no sabe qué
   intento falló; esconder el admin no protege la pantalla del equipo, y el admin es por donde
   se crean las cuentas (#7). Descartado.

## Diseño

### Dependencia

`django-axes>=9.1,<10` en `dependencies` de `pyproject.toml`, sin el extra `ipware`, y
`uv.lock` actualizado.

### Ajustes (`dale/settings.py`)

- `"axes"` en `INSTALLED_APPS`.
- `AUTHENTICATION_BACKENDS = ["axes.backends.AxesStandaloneBackend",
  "django.contrib.auth.backends.ModelBackend"]` (axes primero).
- `"axes.middleware.AxesMiddleware"` al final de `MIDDLEWARE`.
- Valores, con un comentario breve que explique el porqué de cada uno:

  | Ajuste | Valor | Por qué |
  |---|---|---|
  | `AXES_LOCKOUT_PARAMETERS` | `["username"]` | Por usuario: por IP bloquearía a todos |
  | `AXES_FAILURE_LIMIT` | `6` | El 6.º fallo seguido bloquea; tras cinco, un acierto entra |
  | `AXES_COOLOFF_TIME` | `timedelta(minutes=15)` | Bloqueo corto |
  | `AXES_RESET_ON_SUCCESS` | `True` | Un acierto pone el contador a cero |
  | `AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT` | `False` | Seguir probando no alarga el bloqueo |
  | `AXES_DISABLE_ACCESS_LOG` | `True` | No guardar un registro de cada inicio correcto |
  | `AXES_CLIENT_IP_CALLABLE` | función que devuelve siempre `"0.0.0.0"` | No guardar la IP (abajo por qué no `None`) |
  | `AXES_SENSITIVE_PARAMETERS` | `["username", "ip_address", "csrfmiddlewaretoken"]` | Los dos de axes más el token CSRF, enmascarados |
  | `AXES_CLIENT_STR_CALLABLE` | función propia (abajo) | Logs sin IP ni agente |
  | `AXES_LOCKOUT_TEMPLATE` | la plantilla del bloqueo (abajo) | Página en español |
  | `AXES_HTTP_RESPONSE_CODE` | `429` (el de axes; se deja explícito) | Demasiadas peticiones |

### Funciones para axes (`dale/acceso.py`, nuevo)

- `ip_fija(request) -> str`: devuelve siempre `"0.0.0.0"`. **No puede devolver `None`:** axes
  busca o crea la fila del intento con `select_for_update().get_or_create(username=…,
  ip_address=…, user_agent=…)` y la tabla tiene `unique_together` sobre esos tres campos. Con la
  IP en `NULL`, Postgres no aplica la restricción (dos `NULL` no chocan), dos fallos simultáneos
  del mismo usuario y navegador (gunicorn tiene dos workers) crearían dos filas, y desde entonces
  cada `get_or_create` lanzaría `MultipleObjectsReturned`: un 500 en el que el fallo no cuenta,
  es decir, probar contraseñas sin límite. Con un valor fijo la restricción se cumple y el
  segundo `create` simultáneo choca y `get_or_create` recupera la fila existente.
- `cliente_para_log(username, ip_address, user_agent, path_info, request) -> str`: devuelve
  `usuario "<nombre>" en <ruta>`, con el nombre y la ruta escapados como en
  `dale/registro.py` (`_escapar`, que puede pasar a ser pública o compartirse); sin IP ni agente.
  Si `username` o `path_info` llegan como `None` (axes llama a esta función antes de comprobar
  el usuario), se tratan como cadena vacía y no falla. Si `path_info` llega como tupla o lista,
  se usa su primer elemento, como hace axes. Los avisos de axes salen por `WARNING` y llegan a la
  salida de error por el `LOGGING` de #18.

### Página del bloqueo

Plantilla en una app existente (por ejemplo `paginas/templates/paginas/acceso_bloqueado.html`),
en español, autocontenida como `privacidad.html`, sin `{% static %}`: bajo pytest la depuración
está apagada y, sin `collectstatic`, el almacén de estáticos con manifiesto
(`CompressedManifestStaticFilesStorage`) no encuentra el manifiesto y la página daría 500. Dice,
sin nombrar al usuario: «Demasiados intentos fallidos de inicio de sesión. Vuelve a intentarlo
dentro de 15 minutos.» y que, si no puedes esperar, pidas a quien administra DALE que te
desbloquee. Los minutos salen de `cooloff_timedelta` del contexto de axes (un `timedelta`), no de
`cooloff_time`, que axes da en ISO 8601 (`PT15M`); cómo se convierten a minutos (un filtro de
plantilla, por ejemplo) queda a criterio de quien construya.

### Privacidad (`paginas/templates/paginas/privacidad.html`)

En «Qué datos guarda», un punto más, para el público: los intentos fallidos de inicio de sesión
(el nombre de usuario probado, la página desde la que se intentó, el navegador y los demás
campos del formulario salvo la contraseña, sin la IP), que se guardan para frenar a quien pruebe
contraseñas, dejan de contar a los 15 minutos y se borran en el siguiente intento de inicio de
sesión. Es lo que axes guarda en su tabla `AccessAttempt`: `username`, `user_agent`,
`path_info`, `http_accept`, `get_data` y `post_data` (estos dos con la contraseña, el usuario y
el token CSRF enmascarados; puede quedar `next`), con la IP fija `0.0.0.0`. Axes limpia los
caducados en cada intento, no con un reloj.

### Documentación (`docs/despliegue.md`)

Una sección corta: qué pasa tras seis fallos y cómo desbloquear antes de tiempo, con
`docker compose exec web python manage.py axes_reset_username <usuario>` (o `axes_reset` para
todos), o borrando el intento en el admin («Access attempts»). Que los avisos `AXES:` de
`docker compose logs web` son los fallos y los bloqueos, y que los intentos durante un bloqueo
se ven como líneas de acceso con estado 429.

### Para #7

Un comentario en #7 (ya dejado al escribir el spec, se actualiza a seis fallos): su inicio de
sesión debe pasar la petición a `authenticate` (`LoginView` ya lo hace) y sus pruebas deben
repetir, contra su ruta real, la de seis fallos y bloqueo. Con axes primero en
`AUTHENTICATION_BACKENDS`, un `authenticate()` sin petición lanza
`AxesBackendRequestParameterRequired`, así que un inicio de sesión que se salte el freno falla
en sus pruebas en lugar de pasar en silencio.

## Pruebas

Nuevo `tests/test_limite_login.py`, con la base de pruebas (`django_db`), un usuario creado en
la prueba y el cliente de pruebas. Cada caso de inicio de sesión se prueba contra
`/admin/login/` (usuario `is_staff`) y contra un `LoginView` de Django montado en un URLconf de
pruebas (como `tests/urls_rotas.py`), en lugar de la pantalla de #7, que aún no existe
(parametrizado):

- Seis intentos fallidos seguidos: los cinco primeros devuelven el formulario con su error
  normal (200) y el 6.º, 429 con la página del bloqueo, que dice «15 minutos» y no «PT15M».
  Después, la contraseña correcta devuelve 429 y no deja sesión iniciada.
- Cinco fallos y luego la contraseña correcta: entra (redirige y hay sesión). Tras ese acierto,
  otros cinco fallos no bloquean (el contador volvió a cero).
- El bloqueo es temporal: tras bloquear, con el tiempo adelantado más de 15 minutos (moviendo
  `attempt_time` de los `AccessAttempt` hacia atrás o simulando la hora), la contraseña correcta
  entra.
- Seguir fallando durante el bloqueo no lo alarga (mismo navegador): un fallo a los 10 minutos
  del bloqueo y la contraseña correcta a los 16 minutos del bloqueo entra.
- Un intento durante el bloqueo deja su línea de acceso con 429 en `dale.accesos`.
- Un nombre de usuario que no existe también queda bloqueado tras seis fallos (no se revela si
  existe).
- Una sola fila por usuario y navegador: tras varios fallos del mismo usuario y navegador hay
  un único `AccessAttempt`, con `ip_address` `0.0.0.0`, y crear a mano otro con el mismo
  usuario, IP y agente lanza `IntegrityError` (la restricción que evita las filas duplicadas en
  fallos simultáneos se cumple).
- Sin IP ni secretos: ningún `AccessAttempt` contiene la IP enviada (`REMOTE_ADDR` reconocible),
  la contraseña probada ni el token CSRF; los registros de `axes` capturados con `caplog` no
  contienen la IP ni el agente de usuario enviados y sí el nombre de usuario.
- `cliente_para_log` con `username=None` y con `path_info` en tupla no falla.
- `authenticate()` sin petición lanza `AxesBackendRequestParameterRequired`.

En `tests/test_privacidad.py`, la lista de datos menciona los intentos fallidos de inicio de
sesión. Siguen pasando todas las pruebas existentes (`/salud/` y `/privacidad/` siguen públicas y
sin cambios de comportamiento).

## Para quien construya

- Dónde viven la plantilla del bloqueo y las funciones para axes, y cómo se simula el paso del
  tiempo en las pruebas, queda a tu criterio; el comportamiento es el descrito.
- Si alguna opción de axes 9.1 no hace lo que dice esta tabla, mantén el comportamiento pedido
  por otra vía y anótalo en el PR.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), las
  migraciones de axes se aplican sobre una base vacía, y `ruff check` y `ruff format --check`
  están limpios.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #20.

1. **django-axes, no una implementación propia ni Caddy.** Es lo que recomendó la auditoría,
   cubre el admin y cualquier `LoginView` desde la autenticación de Django y guarda los intentos
   en Postgres, compartidos entre workers.
2. **Bloqueo por nombre de usuario, no por IP.** Django ve la IP del proxy, no la del cliente: un
   límite por IP bloquearía a todo el equipo a la vez. Confirmar qué IP llega queda en #25
   (`necesita-david`).
3. **Seis fallos y 15 minutos** (revisión R1-02). El issue pide que seis fallos seguidos
   bloqueen y que un intento correcto dentro del límite entre: con el límite en 6, tras cinco
   fallos la contraseña correcta entra y el 6.º fallo bloquea, así que se cumplen las dos
   lecturas. La auditoría proponía bloquear tras 5; manda el criterio del issue. Los 15 minutos
   son los de la auditoría.
4. **Seguir probando durante el bloqueo no lo alarga**
   (`AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False`, que axes trae a `True`). Con el
   valor de axes, quien insista mantendría bloqueada una cuenta para siempre, y el issue pide
   que el bloqueo nunca sea permanente. El precio: un atacante puede probar seis contraseñas
   cada 15 minutos por usuario, que con los validadores de contraseña del proyecto es poco.
5. **No se guarda la IP: axes recibe siempre `0.0.0.0`, no `None`** (revisión R1-01). Con `None`
   la restricción única de axes no se cumple en Postgres y dos fallos simultáneos abrirían un
   hueco para probar sin límite. La IP tampoco sirve, porque es la del proxy. Los logs no llevan
   IP ni agente (criterio de #18).
6. **Se guardan, hasta que caducan, el usuario probado, la página, el navegador y los demás
   campos del formulario, con la contraseña y el token CSRF enmascarados** (revisión R1-06). El
   navegador lo exige la tabla de axes; el token CSRF se añade a los parámetros enmascarados.
   La política de privacidad lo dice en palabras del público.
7. **Sin aviso propio para los intentos durante el bloqueo** (revisión R1-03). Axes no los
   registra con la decisión 4; ya quedan como línea de acceso con 429 (#18), y un aviso más por
   intento solo duplicaría esa línea durante un ataque. Se corrige el objetivo para que lo diga.
8. **Ventana deslizante por fila de axes** (revisión R1-05). Con fallos desde varios navegadores
   el bloqueo puede durar menos de 15 minutos, porque cada fila caduca por su cuenta. Se acepta y
   se dice en los objetivos: el ritmo de prueba sigue limitado a unos seis intentos cada 15
   minutos por usuario, y unificar las filas pediría saltarse el modelo de axes.
9. **Sin registro de inicios correctos** (`AXES_DISABLE_ACCESS_LOG`): guardaría datos de cada
   entrada sin que el issue lo pida.
10. **Página de bloqueo propia en español con estado 429**, sin decir si el usuario existe, con
    los minutos sacados de `cooloff_timedelta` (revisión R1-04). La respuesta JSON que axes da a
    las peticiones `XMLHttpRequest` (también 429) no usa la plantilla y devuelve el nombre de
    usuario que mandó quien pide, el límite y el plazo; no revela si el usuario existe y ninguna
    pantalla de DALE inicia sesión por XHR, así que se deja como está.
11. **La pantalla del equipo se cubre de forma genérica y se prueba con un `LoginView` de
    pruebas**, porque #7 aún no existe; se deja un comentario en #7 para que repita la prueba en
    su ruta real.
12. **No es un defecto de delfoss:** el límite es una funcionalidad de seguridad que falta, no
    código que falle; no se registra defecto.
13. **Durante la implementación:** se silencia el aviso `axes.W006` con `SILENCED_SYSTEM_CHECKS`
    (pide `ip_address` en `AXES_LOCKOUT_PARAMETERS`, justo lo que la decisión 2 descarta), y
    `_escapar` de `dale/registro.py` pasa a llamarse `escapar` para usarla desde `dale/acceso.py`.
    La sección de `docs/despliegue.md` se numera «7b» para no renumerar las demás.
