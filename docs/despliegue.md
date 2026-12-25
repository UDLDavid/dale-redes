# Despliegue de DALE

Guía para poner DALE en un servidor con Docker, detrás de un Caddy compartido que da el HTTPS, y para
repetirlo en otro servidor. Dominio de ejemplo: `dale.cubahelada.com`; cámbialo por el tuyo.

Cómo encaja: el Caddy del servidor escucha en el 80 y el 443 y hace `reverse_proxy` al contenedor `web`
de DALE por una red de Docker compartida llamada `web`. DALE no publica ningún puerto en el host.

Los comandos son para ejecutar en el servidor, salvo donde se diga lo contrario. Las claves de
producción nunca se escriben a mano ni se imprimen: se generan directamente al `.env`.

## 0. Requisitos

- **Docker Compose ≥ 2.24** (el archivo de producción usa `!reset`):

  ```bash
  docker compose version
  ```

- **La red `web`**. Si no existe, se crea:

  ```bash
  docker network inspect web >/dev/null 2>&1 || docker network create web
  ```

- **Un Caddy unido a la red `web`** que sirva el 80 y el 443. En el VPS actual ya existe
  (`/srv/apps/caddy`, contenedor `caddy`); no hay que hacer nada más que el paso 5.

  Si el servidor no tiene Caddy, este `compose.yml` y este `Caddyfile` mínimos, en
  `/srv/apps/caddy/`, publican el 80 y el 443 directamente:

  ```yaml
  services:
    caddy:
      image: caddy:2
      container_name: caddy
      restart: unless-stopped
      ports:
        - "80:80"
        - "443:443"
      volumes:
        - ./Caddyfile:/etc/caddy/Caddyfile:ro
        - caddy-data:/data
        - caddy-config:/config
      networks: [web]

  volumes:
    caddy-data:    # certificados: incluir en las copias de seguridad
    caddy-config:

  networks:
    web:
      external: true
  ```

  ```bash
  cd /srv/apps/caddy
  touch Caddyfile        # el bloque de DALE se añade en el paso 5
  docker compose up -d
  ```

  > En el VPS actual el 443 llega por OpenVPN (port-share hacia `127.0.0.1:8443`). Eso es cosa de
  > ese servidor y no se copia: en uno nuevo se publica el 443 tal cual, como arriba.

## 1. DNS

Un registro `A` de `dale` hacia la IP pública del servidor, en el panel del registrador. Para
comprobarlo:

```bash
dig +short A dale.cubahelada.com
```

Debe imprimir la IP del servidor. Caddy no consigue el certificado hasta que el DNS resuelve bien.

## 2. Clonar el repositorio

```bash
# Solo en un servidor nuevo: si /srv/apps ya existe (otros servicios), no se toca su dueño
[ -d /srv/apps ] || { sudo mkdir -p /srv/apps && sudo chown "$USER" /srv/apps; }
git clone https://github.com/UDLDavid/dale-redes.git /srv/apps/dale
cd /srv/apps/dale
```

## 3. Crear el `.env`

El `.env` se crea con `umask 077` dentro de un paréntesis, así que queda con permisos `600` sin
cambiar la máscara del resto de la sesión. Las dos claves se generan con `openssl rand` y
van del generador al archivo sin pasar por la pantalla. Cambia el dominio y el correo de contacto
por los tuyos antes de pegar:

```bash
cd /srv/apps/dale
(umask 077 && cp .env.example .env)

DOMINIO=dale.cubahelada.com
CONTACTO=correo-de-contacto@tu-dominio.example   # el correo público de /privacidad/

poner() {  # poner CLAVE VALOR: sustituye la línea CLAVE=... del .env (el valor sin | ni &)
  sed -i "s|^$1=.*|$1=$2|" .env
}
poner DJANGO_DEBUG 0
poner DJANGO_SECRET_KEY "$(openssl rand -hex 32)"
poner POSTGRES_PASSWORD "$(openssl rand -hex 24)"
poner DJANGO_ALLOWED_HOSTS "$DOMINIO"
poner DJANGO_CSRF_TRUSTED_ORIGINS "https://$DOMINIO"
poner DALE_CONTACTO_PRIVACIDAD "$CONTACTO"

# Los dos archivos de Compose de producción, para no repetir -f en cada orden
echo "COMPOSE_FILE=compose.yaml:compose.produccion.yaml" >> .env

ls -l .env      # -rw------- ...
```

Para revisar el resultado sin enseñar las claves:

```bash
grep -vE '^(#|$|DJANGO_SECRET_KEY|POSTGRES_PASSWORD)' .env
```

Notas:

- Con `COMPOSE_FILE` en el `.env` del servidor basta `docker compose …` a secas en el resto de la guía.
  `COMPOSE_FILE` solo va aquí: nunca activo en `.env.example` (CI lo copia y en el runner no existe
  la red `web`). Si prefieres no usarlo, quita esa línea y escribe en cada orden
  `docker compose -f compose.yaml -f compose.produccion.yaml …`.
- `POSTGRES_PASSWORD` se aplica al crear el volumen de la base. Cambiarla después en el `.env` no
  cambia la de la base ya creada.
- `DALE_CONTACTO_PRIVACIDAD` es obligatoria con `DJANGO_DEBUG=0`: sin ella `web` no arranca.
- El `.env` no se sube nunca a git. Una copia antes de editarlo se hace fuera del proyecto:
  `(umask 077 && cp .env ~/dale.env.bak)`.

## 4. Arrancar

```bash
cd /srv/apps/dale
docker compose up -d --build
docker compose ps
```

`web` no publica ningún puerto, así que no se prueba desde el host: lo que cuenta es que `docker
compose ps` muestre `web` como `healthy` (su comprobación de salud pide `/salud/` por dentro). Puede
tardar hasta un minuto en el primer arranque (migra la base y recoge los estáticos). Si no llega:

```bash
docker compose logs web
```

Ahí salen la línea de cada petición (`GET /ruta 200 3ms`, sin IP ni cadena de consulta), la
traza de cada error del servidor y el aviso «La base no responde: …» con su causa. La
comprobación de salud no deja línea de acceso: cuando falla se ve por ese aviso y por
«Service Unavailable: /salud/».

## 5. Añadir DALE al Caddy

Este es el bloque. Cambia el dominio si hace falta; `dale-web` es el alias de red de `web`:

```caddyfile
dale.cubahelada.com {
	encode zstd gzip
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
		# same-origin, no no-referrer: con no-referrer los formularios envían «Origin: null»
		# y el CSRF de Django los rechaza (403 al iniciar sesión).
		Referrer-Policy same-origin
		-Server
	}
	# Sin registro de peticiones: las cabeceras llevan la cookie de sesión.
	log {
		output discard
	}
	reverse_proxy dale-web:8000
}
```

El Caddyfile está montado en el contenedor como **archivo suelto**: si se guarda renombrando (como
hace `sed -i` o algún editor), el contenedor sigue viendo el archivo viejo. Por eso se edita en el
sitio: se añade con `>>` (o con un editor que escriba sobre el mismo archivo), y nunca con `sed -i`.
Antes de recargar se comprueba que el contenedor ve el bloque nuevo.

```bash
cd /srv/apps/caddy
cp -a Caddyfile "Caddyfile.bak-$(date +%Y%m%d-%H%M)"      # copia previa

cat >> Caddyfile <<'EOF'

dale.cubahelada.com {
	encode zstd gzip
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
		# same-origin, no no-referrer: con no-referrer los formularios envían «Origin: null»
		# y el CSRF de Django los rechaza (403 al iniciar sesión).
		Referrer-Policy same-origin
		-Server
	}
	# Sin registro de peticiones: las cabeceras llevan la cookie de sesión.
	log {
		output discard
	}
	reverse_proxy dale-web:8000
}
EOF

docker exec caddy cat /etc/caddy/Caddyfile | tail -20      # debe mostrar el bloque nuevo
docker exec caddy caddy validate --config /etc/caddy/Caddyfile
docker exec caddy caddy reload --config /etc/caddy/Caddyfile
```

Si `validate` falla, no recargues: arregla el bloque (o restaura la copia previa con `cat copia >
Caddyfile`, que también escribe en el sitio). `reload` no corta los demás sitios del Caddy.

## 6. Comprobar desde fuera

Desde tu ordenador, no desde el servidor:

```bash
curl -fsS https://dale.cubahelada.com/salud/            # {"ok": true}
curl -fsSI https://dale.cubahelada.com/privacidad/      # HTTP/2 200
```

La primera petición puede tardar unos segundos mientras Caddy consigue el certificado.

## 7. Actualizar

```bash
cd /srv/apps/dale
git pull
docker compose up -d --build
docker compose ps
```

## 7b. Bloqueo por intentos fallidos de inicio de sesión

Tras seis fallos seguidos con un nombre de usuario, ese usuario queda bloqueado 15 minutos
(en el admin y en cualquier otra pantalla de inicio de sesión). No se guarda la IP: el
contador es por usuario. Para desbloquear antes:

```bash
docker compose exec web python manage.py axes_reset_username <usuario>   # un usuario
docker compose exec web python manage.py axes_reset                      # todos
```

También se puede borrar el intento en el admin («Access attempts»). Los avisos `AXES:` de
`docker compose logs web` son los fallos y los bloqueos; los intentos durante un bloqueo se ven
como líneas de acceso con estado 429.

## 8. Migrar a un servidor nuevo

El orden importa: si `web` arranca antes de restaurar, migra la base vacía y la restauración choca
con esas tablas. Por eso se arranca primero solo `db`.

El volcado y cualquier copia del `.env` van siempre fuera de `/srv/apps/dale`: todo lo que hay en
esa carpeta es candidato a entrar en git o en la imagen.

**En el servidor viejo**, un volcado de la base (en formato propio de Postgres):

```bash
cd /srv/apps/dale
(umask 077 && docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > ~/dale.dump)
```

Llévalo al nuevo con `scp ~/dale.dump <servidor-nuevo>:` (el volcado contiene datos y tokens:
bórralo de los dos lados al terminar). En el servidor nuevo, ajusta los permisos y compruébalos:

```bash
chmod 600 ~/dale.dump
ls -l ~/dale.dump      # -rw-------
```

Si quieres que las sesiones abiertas sigan valiendo, copia también `DJANGO_SECRET_KEY` del `.env`
viejo al nuevo; si no, la gente tendrá que volver a entrar.

**En el servidor nuevo**:

1. Pasos 0 a 3 de esta guía (requisitos, DNS aún sin cambiar, clonar, `.env`).
2. Arrancar **solo la base** y esperar a que esté `healthy`:

   ```bash
   cd /srv/apps/dale
   docker compose up -d db
   docker compose ps db
   ```

3. Restaurar el volcado:

   ```bash
   docker compose exec -T db sh -c 'pg_restore --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/dale.dump
   ```

4. Levantar la web (paso 4), añadir el bloque a Caddy (paso 5) y comprobar (paso 6). Mientras el
   DNS no apunte al servidor nuevo, Caddy no conseguirá el certificado: puede ser lo último.
5. **Cambiar el registro DNS** `A` de `dale` a la IP del servidor nuevo y esperar a que
   `dig +short A dale.cubahelada.com` la devuelva. Repite el paso 6.
6. Borrar `~/dale.dump` en ambos servidores.

## 9. URL para Meta

Al dar de alta las apps en Meta:

- URL de la política de privacidad: `https://dale.cubahelada.com/privacidad/`
- URL de instrucciones para borrar datos: `https://dale.cubahelada.com/privacidad/#borrar-datos`

El correo que se muestra ahí sale de `DALE_CONTACTO_PRIVACIDAD` en el `.env`. Si cambia, se edita
ese valor y se ejecuta `docker compose up -d` para que `web` lo relea.
