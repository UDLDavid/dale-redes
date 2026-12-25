# Límite de intentos fallidos de inicio de sesión (issue #20)

Diseño corto. Petición `e8ffba3b` · tarea `402b4e9d`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). No es un defecto de
ninguna tarea: es una protección que falta, no código que funcione mal.

## Intención

El admin de Django está en internet (`dale/urls.py`: `path("admin/", admin.site.urls)`) y
Django no limita los intentos de inicio de sesión. Hoy no hay cuentas y el riesgo es nulo, pero
en cuanto #7 cree las del equipo cualquiera podrá probar contraseñas sin freno contra
`/admin/login/` y contra la pantalla de inicio de sesión nueva. Una cuenta del equipo publicará
en todas las redes de DALE. El freno tiene que estar antes de que existan esas cuentas.

## Objetivos

- Tras 5 intentos fallidos seguidos con un mismo nombre de usuario, ese usuario queda bloqueado
  15 minutos: ni con la contraseña correcta entra hasta que pase el plazo.
- Un inicio de sesión correcto antes de llegar al límite entra y pone el contador a cero.
- El bloqueo es siempre temporal: termina 15 minutos después del fallo que lo provocó, aunque se
  sigan probando contraseñas durante el bloqueo.
- Cubre a la vez el admin y cualquier inicio de sesión que pase por la autenticación de Django
  con la petición (`authenticate(request, …)`, que es lo que hace `LoginView`), así que cubrirá
  la pantalla del equipo de #7 sin tocarla.
- Quien queda bloqueado ve una página en español que dice que hay demasiados intentos y que
  vuelva a probar en 15 minutos, con estado HTTP 429.
- Cada fallo y cada bloqueo deja un aviso en los logs (los de #18), sin IP ni agente de usuario.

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
- **No guardar la IP de nadie ni escribir IP o agente de usuario en los logs.** Mantiene el
  criterio de #18 y de Caddy.
- **No guardar contraseñas probadas** en la base ni en los logs.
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
  | `AXES_FAILURE_LIMIT` | `5` | El 5.º fallo seguido bloquea |
  | `AXES_COOLOFF_TIME` | `timedelta(minutes=15)` | Bloqueo corto |
  | `AXES_RESET_ON_SUCCESS` | `True` | Un acierto pone el contador a cero |
  | `AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT` | `False` | Seguir probando no alarga el bloqueo |
  | `AXES_DISABLE_ACCESS_LOG` | `True` | No guardar un registro de cada inicio correcto |
  | `AXES_CLIENT_IP_CALLABLE` | función que devuelve `None` | No guardar la IP |
  | `AXES_CLIENT_STR_CALLABLE` | función propia (abajo) | Logs sin IP ni agente |
  | `AXES_LOCKOUT_TEMPLATE` | la plantilla del bloqueo (abajo) | Página en español |
  | `AXES_HTTP_RESPONSE_CODE` | `429` (el de axes; se deja explícito) | Demasiadas peticiones |

  «Seguidos» quiere decir que cada fallo llega antes de que caduque el anterior: un intento
  fallido caduca a los 15 minutos de su último fallo, y entonces el contador vuelve a empezar.

### Funciones para axes (`dale/acceso.py`, nuevo)

- `sin_ip(request) -> None`: axes no guarda ni usa la IP.
- `cliente_para_log(username, ip_address, user_agent, path_info, request) -> str`: devuelve
  `usuario "<nombre>" en <ruta>`, con el nombre y la ruta escapados como en
  `dale/registro.py` (`_escapar`, que puede pasar a ser pública o compartirse); sin IP ni agente.
  Los avisos de axes salen por `WARNING` y llegan a la salida de error por el `LOGGING` de #18.

### Página del bloqueo

Plantilla en una app existente (por ejemplo `paginas/templates/paginas/acceso_bloqueado.html`),
en español, autocontenida como `privacidad.html` (sin `{% static %}`: bajo pytest daría 500,
DR-06). Dice, sin nombrar al usuario: «Demasiados intentos fallidos de inicio de sesión. Vuelve
a intentarlo dentro de 15 minutos.» (los minutos, de la variable `cooloff_time` del contexto de
axes o del ajuste) y que, si no puedes esperar, pidas a quien administra DALE que te desbloquee.

### Privacidad (`paginas/templates/paginas/privacidad.html`)

En «Qué datos guarda», un punto más: los intentos fallidos de inicio de sesión (el nombre de
usuario probado y el navegador, sin la IP), que se guardan para frenar a quien pruebe
contraseñas, dejan de contar a los 15 minutos y se borran en el siguiente intento de inicio de
sesión (axes limpia los caducados en cada intento, no con un reloj). Es lo que axes guarda en su tabla
`AccessAttempt` (`user_agent` es obligatorio en ella; `get_data` y `post_data`, con la contraseña
enmascarada).

### Documentación (`docs/despliegue.md`)

Una sección corta: qué pasa tras 5 fallos y cómo desbloquear antes de tiempo, con
`docker compose exec web python manage.py axes_reset_username <usuario>` (o `axes_reset` para
todos), o borrando el intento en el admin («Access attempts»). Y que los avisos `AXES:` de
`docker compose logs web` son los fallos y los bloqueos.

### Para #7

Un comentario en #7: su inicio de sesión debe pasar la petición a `authenticate` (`LoginView`
ya lo hace) y sus pruebas deben repetir, contra su ruta real, la de 5 fallos y bloqueo. Con axes
primero en `AUTHENTICATION_BACKENDS`, un `authenticate()` sin petición lanza
`AxesBackendRequestParameterRequired`, así que un inicio de sesión que se salte el freno falla
en sus pruebas en lugar de pasar en silencio.

## Pruebas

Nuevo `tests/test_limite_login.py`, con la base de pruebas (`django_db`), un usuario creado en
la prueba y el cliente de pruebas. Cada caso se prueba contra `/admin/login/` (usuario
`is_staff`) y contra un `LoginView` de Django montado en un URLconf de pruebas (como
`tests/urls_rotas.py`), en lugar de la pantalla de #7, que aún no existe (parametrizado):

- Seis intentos fallidos seguidos: los cuatro primeros devuelven el formulario con su error
  normal (200) y el 5.º y el 6.º, 429 con la página del bloqueo. Después, la contraseña correcta
  devuelve 429 y no deja sesión iniciada.
- Cuatro fallos y luego la contraseña correcta: entra (redirige y hay sesión). Tras ese acierto,
  otros cuatro fallos no bloquean (el contador volvió a cero).
- El bloqueo es temporal: tras bloquear, con el tiempo adelantado más de 15 minutos (moviendo
  `attempt_time` de los `AccessAttempt` hacia atrás o simulando la hora), la contraseña correcta
  entra.
- Seguir fallando durante el bloqueo no lo alarga: un fallo a los 10 minutos del bloqueo y la
  contraseña correcta a los 16 minutos del primer bloqueo entra.
- Un nombre de usuario que no existe también queda bloqueado tras 5 fallos (no se revela si
  existe).
- Sin IP ni secretos: tras los fallos, ningún `AccessAttempt` tiene `ip_address`, ninguno
  contiene la contraseña probada, y los registros de `axes` capturados con `caplog` no
  contienen la IP ni el agente de usuario enviados (`REMOTE_ADDR` y `HTTP_USER_AGENT`
  reconocibles) y sí el nombre de usuario.
- `authenticate()` sin petición lanza `AxesBackendRequestParameterRequired`.

En `tests/test_privacidad.py`, la lista de datos menciona los intentos fallidos de inicio de
sesión. Siguen pasando todas las pruebas existentes (`/salud/` y `/privacidad/` siguen públicas y
sin cambios de comportamiento).

## Para quien construya

- Dónde viven la plantilla del bloqueo y las funciones para axes, y cómo se simula el paso del
  tiempo en las pruebas, queda a tu criterio; el comportamiento es el descrito.
- Si alguna opción de axes 9.1 no hace lo que dice esta tabla (en especial
  `AXES_CLIENT_IP_CALLABLE` devolviendo `None`), mantén el comportamiento pedido por otra vía y
  anótalo en el PR.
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
3. **5 fallos y 15 minutos.** El 5.º fallo seguido bloquea; así «seis intentos fallidos seguidos
   dejan la cuenta bloqueada», como pide el issue. Son los valores de la auditoría.
4. **Seguir probando durante el bloqueo no lo alarga**
   (`AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False`, que axes trae a `True`). Con el
   valor de axes, quien insista mantendría bloqueada una cuenta para siempre, y el issue pide
   que el bloqueo nunca sea permanente. El precio: un atacante puede probar 5 contraseñas cada
   15 minutos por usuario, que con los validadores de contraseña del proyecto es poco.
5. **No se guarda la IP y los logs no llevan IP ni agente.** Mantiene el criterio de #18; la IP
   tampoco sirve, porque es la del proxy. Sí se guardan, hasta que el intento caduca y se
   limpia, el navegador (axes lo exige) y el nombre de usuario probado, y la política de
   privacidad lo dice.
6. **Sin registro de inicios correctos** (`AXES_DISABLE_ACCESS_LOG`): guardaría datos de cada
   entrada sin que el issue lo pida.
7. **Página de bloqueo propia en español con estado 429**, sin decir si el usuario existe.
8. **La pantalla del equipo se cubre de forma genérica y se prueba con un `LoginView` de
   pruebas**, porque #7 aún no existe; se deja un comentario en #7 para que repita la prueba en
   su ruta real.
9. **No es un defecto de delfoss:** el límite es una funcionalidad de seguridad que falta, no
   código que falle; no se registra defecto.
