# Rastro en los logs de los errores de producción y de los fallos de la base (issue #18)

Diseño corto. Petición `e8ffba3b` · tarea `f79b06cb`. Decidido por la IA en modo autónomo el
2026-12-25, con autorización de David (ver «Decisiones tomadas por la IA»). Arregla el defecto
`c2939421` de la tarea `c96e9516` (#5, PR #11).

## Intención

Hoy, en producción, un error del servidor no deja nada en `docker compose logs web`: con
`DJANGO_DEBUG` apagado y sin `LOGGING` en `dale/settings.py`, Django solo enviaría la traza por
correo a `ADMINS`, que está vacío. Tampoco queda nada cuando `/salud/` da 503, porque
`comprobar_base()` (`salud/views.py`) captura el error de la base y devuelve `False` sin
registrarlo. Y gunicorn arranca sin registro de accesos (`docker/arrancar.sh`), mientras Caddy
descarta el suyo a propósito (las cabeceras llevan la cookie de sesión, `docs/despliegue.md`).
En cuanto entren el inicio de sesión (#7) y el formulario (#8), un fallo así será imposible de
diagnosticar. Hay que hacerlo antes de #7.

## Objetivos

- Toda excepción no capturada que acabe en un 500 escribe su traza en la salida de error del
  proceso, también con la depuración apagada.
- Cuando la comprobación de la base falla, queda un aviso (`WARNING`) con la causa.
- Cada petición a la web deja una línea de acceso en la salida del contenedor, salvo las de la
  comprobación de salud que van bien.

## No objetivos

- Avisar a alguien cuando algo falla (correo, Telegram, vigilancia externa): es DR-12, que
  complementa a este issue.
- Rotación de logs en `compose.yaml`: el Docker del servidor ya rota los logs (`max-size 10m`,
  `max-file 3`).
- Logs estructurados (JSON) o un servicio de recogida de logs.
- Registrar el texto de las consultas SQL.

## Anti-objetivos

- **No registrar datos personales ni secretos en la línea de acceso.** Caddy no registra
  peticiones para no guardar la cookie de sesión; el registro nuevo no puede deshacer esa
  decisión. La línea lleva método, ruta sin la cadena de consulta (en ella llegarán los `code`
  de OAuth de las redes), estado y duración: ni IP, ni agente de usuario, ni `Referer`, ni
  cabeceras.
- No subir `django.db.backends` a `DEBUG` (escribiría cada consulta con sus parámetros).
- No ahogar los logs con la comprobación de salud: Compose pide `/salud/` cada 10 s (más de
  8.600 líneas al día).

## Enfoques

1. **Registro de accesos en Django, con un middleware propio (elegido).** Un middleware
   `dale.registro.RegistroDeAccesos`, el primero de `MIDDLEWARE`, mide la petición y escribe una
   línea en el registrador `dale.accesos`. Todo el registro queda en un solo sitio (`LOGGING`),
   se elige exactamente qué campos salen y se prueba con el cliente de pruebas y `caplog`, sin
   arrancar gunicorn.
2. Registro de accesos de gunicorn (`--access-logfile -` con un `--access-logformat` propio).
   Es un parámetro, pero gunicorn no sabe filtrar la comprobación de salud sin una clase de
   registro o un `logconfig_dict` con filtro, y eso no se puede probar con `pytest` sin
   levantar gunicorn. Descartado.
3. Nada en la aplicación, solo el registro de Caddy. Descartado: Caddy lo descarta a propósito
   (cookies) y no vería los errores internos.

Las trazas de los 500 y el aviso de la base no tienen alternativa razonable: `LOGGING` en
ajustes y `logger.warning` en `comprobar_base()`.

## Diseño

### `LOGGING` en `dale/settings.py`

- `version: 1`, `disable_existing_loggers: False`.
- Un formateador `simple`: `"%(asctime)s %(levelname)s %(name)s: %(message)s"`.
- Un manejador `consola`: `logging.StreamHandler` a la salida de error, **sin** el filtro
  `require_debug_true`.
- Raíz: manejador `consola`, nivel `WARNING`.
- `django`: nivel `INFO`, sin manejadores propios (propaga a la raíz). Al redefinirlo se quitan
  los manejadores por defecto de Django (`console` solo con depuración y `mail_admins`), así que
  no hay líneas duplicadas con la depuración encendida. Con esto, `django.request` escribe
  «Internal Server Error: /ruta» con la traza de cada 500.
- `dale`: nivel `INFO` (propaga a la raíz), para la línea de acceso.
- No se toca `django.server` (lo usa `runserver` en desarrollo y conserva su manejador).

### Aviso en `comprobar_base()` (`salud/views.py`)

Un `logger = logging.getLogger(__name__)` del módulo. En el `except (Error, ImproperlyConfigured)
as exc:` se escribe, antes de devolver `False`:

```python
logger.warning("La base no responde: %s: %s", type(exc).__name__, exc)
```

Sin `exc_info`: el aviso se repite cada 10 s mientras la base esté caída, y la traza por dentro
del conector no añade nada a la clase y el mensaje del error, que es la causa.

### Línea de acceso (`dale/registro.py`)

`RegistroDeAccesos(get_response)`, middleware de función o de clase, primero de la lista (antes
de `SecurityMiddleware` y de WhiteNoise), para medir y ver todas las respuestas, también los
estáticos y los 500 (Django ya ha convertido la excepción en respuesta cuando vuelve a él).

Por cada petición escribe en `dale.accesos`, nivel `INFO`:

```text
GET /privacidad/ 200 3ms
```

- `request.method`, `request.path` (sin cadena de consulta), `response.status_code` y la duración
  en milisegundos enteros (`time.monotonic()`).
- No escribe nada si la ruta es `/salud/` y el estado es menor que 400. Un 503 de la salud sí se
  escribe.

### Documentación

En `docs/despliegue.md`, junto a `docker compose logs web`: qué se ve ahí ahora (la línea de cada
petición, las trazas de los 500 y el aviso de la base) y que la comprobación de salud que va bien
no aparece.

## Pruebas

- `tests/test_settings.py`, en un subproceso como las demás de ajustes, con `DJANGO_DEBUG=0`,
  `DJANGO_SECRET_KEY` y `DALE_CONTACTO_PRIVACIDAD`, y un URLconf de pruebas con una vista que
  lanza `RuntimeError("fallo-de-prueba")`, pedida con `Client(raise_request_exception=False)`:
  la respuesta es 500 y la salida de error contiene «Internal Server Error», «Traceback»,
  «RuntimeError» y «fallo-de-prueba». La misma prueba (u otra hermana) comprueba que una
  petición que va bien deja su línea de acceso en la salida de error con la depuración apagada.
- `tests/test_salud.py`, con `caplog`: cuando el cursor lanza `OperationalError("la base no
  responde")`, hay un registro `WARNING` de `salud.views` cuyo mensaje contiene
  «OperationalError» y «la base no responde». Lo mismo con `ImproperlyConfigured`.
- Nuevo `tests/test_registro.py`, con `caplog` y el cliente de pruebas:
  - `GET /privacidad/` deja un `INFO` de `dale.accesos` que empieza por «GET /privacidad/ 200 ».
  - `GET /privacidad/?token=secreto` no escribe «secreto» en ningún registro.
  - `GET /salud/` con la base bien no escribe línea de acceso; con `comprobar_base` forzado a
    `False`, escribe «GET /salud/ 503».
  - La línea no lleva IP ni agente de usuario (una petición con `HTTP_USER_AGENT` y
    `REMOTE_ADDR` reconocibles no los deja en el mensaje).
- Siguen pasando todas las pruebas existentes.

## Para quien construya

- Dónde vive el URLconf con la vista que falla (un módulo bajo `tests/` importable desde el
  subproceso con `PYTHONPATH` en la raíz, o `override_settings(ROOT_URLCONF=…)` en el código del
  subproceso) queda a tu criterio.
- Cómo se escribe el middleware (función o clase) queda a tu criterio; el comportamiento es el
  descrito.
- Hecho cuando las pruebas pasan con la orden del proyecto (Postgres desechable), `ruff check` y
  `ruff format --check` están limpios.

## Decisiones tomadas por la IA

David autorizó el modo autónomo: estas decisiones las tomó la IA en su lugar y se comentan en
el issue #18.

1. **Registro de accesos con un middleware de Django, no con gunicorn.** Permite filtrar la
   comprobación de salud y elegir los campos, y se prueba sin levantar gunicorn. Gunicorn sigue
   sin registro de accesos.
2. **La línea de acceso no lleva IP, agente de usuario, `Referer` ni la cadena de consulta.**
   Mantiene el criterio de Caddy (no guardar cookies ni datos de la persona) y evita guardar los
   `code` de OAuth que llegarán en la consulta. Para diagnosticar basta método, ruta, estado y
   duración.
3. **La comprobación de salud que va bien no se registra; la que falla, sí.** Compose la pide
   cada 10 s y taparía el resto de líneas.
4. **El aviso de la base lleva la clase y el mensaje del error, sin traza.** Se repetiría cada
   10 s mientras la base esté caída; la causa está en el mensaje.
5. **`django` en `INFO` y la raíz en `WARNING`, un único manejador a la salida de error.** Es lo
   que propuso la auditoría; los 404 seguirán apareciendo como aviso de `django.request`, además
   de su línea de acceso, y se acepta.
6. **Sin rotación en `compose.yaml`.** El Docker del servidor ya rota los logs; añadirla al
   repositorio no cambia nada hoy.
7. **El defecto ya estaba registrado** (`c2939421`, tarea `c96e9516`): el PR lo cita y no se
   abre otro.
