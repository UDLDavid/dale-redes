#!/bin/sh
# Prueba real de las copias: levanta un db desechable con su propio proyecto de compose, mete datos,
# hace una copia local y otra a un repositorio de restic local, y restaura las dos en una base
# nueva comparando tabla a tabla. Nunca toca la base de producción: solo habla con su propio `db`.
set -eu

RAIZ=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
TMP=$(mktemp -d)
COPIA="$TMP/dale"
export COMPOSE_PROJECT_NAME=dale-comprobar-copia-$$
n=0

limpiar() {
    if [ -d "$COPIA" ]; then
        (cd "$COPIA" && docker compose down -v > /dev/null 2>&1) || true
    fi
    rm -rf "$TMP"
}
trap limpiar EXIT

ok() {
    n=$((n + 1))
    echo "ok $n: $1"
}
falla() {
    echo "FALLO: $1" >&2
    exit 1
}

command -v restic > /dev/null || falla "hace falta restic en el PATH"

# Contenedor de producción, si existe: no puede cambiar
inicio_prod() { docker inspect -f '{{.State.StartedAt}}' dale-db-1 2> /dev/null || echo ninguno; }
PROD_ANTES=$(inicio_prod)

# 1. Copia del repositorio y .env de desarrollo, solo el servicio db
mkdir -p "$COPIA"
git -C "$RAIZ" ls-files -z | (cd "$RAIZ" && xargs -0 -I{} sh -c 'test -f "$1" && mkdir -p "$2/$(dirname "$1")" && cp -p "$1" "$2/$1"' _ {} "$COPIA")
cp "$COPIA/.env.example" "$COPIA/.env"
cd "$COPIA"
docker compose up -d --wait db > /dev/null

# 2. Salvaguarda: el db al que vamos a hablar es de nuestro proyecto y DALE_DIR es la copia
ID=$(docker compose ps -q db)
[ -n "$ID" ] || falla "no hay contenedor db en el proyecto $COMPOSE_PROJECT_NAME"
PROYECTO=$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$ID")
[ "$PROYECTO" = "$COMPOSE_PROJECT_NAME" ] || falla "el db es de otro proyecto: $PROYECTO"
ok "el db es de $COMPOSE_PROJECT_NAME, no de producción"

export DALE_COPIAS_CONF="$TMP/copias.conf"
RESTIC_PASSWORD=$(openssl rand -hex 16)
{
    echo "DALE_DIR=$COPIA"
    echo "COPIAS_DIR=$TMP/copias"
    echo "RESTIC_REPOSITORY=$TMP/repo"
    echo "RESTIC_PASSWORD=$RESTIC_PASSWORD"
} > "$DALE_COPIAS_CONF"
chmod 600 "$DALE_COPIAS_CONF"
# DALE_DIR, tal y como lo verá el script, tiene que ser nuestra copia temporal
DALE_DIR_VISTO=$(. "$DALE_COPIAS_CONF" && echo "$DALE_DIR")
[ "$DALE_DIR_VISTO" = "$COPIA" ] || falla "DALE_DIR no es la copia temporal: $DALE_DIR_VISTO"

psql() { docker compose exec -T db psql -v ON_ERROR_STOP=1 -q -U dale dale; }

# 3. Datos con casos incómodos
psql << 'SQL'
create table prueba_texto (id serial primary key, t text, j json, b bytea, f timestamptz);
insert into prueba_texto (t, j, b, f) values
  ('comilla '' y salto
de línea, "dobles" y \ barra', '{"a": [1, 2, {"b": null}]}', '\xc3a9ff00fe', '2026-12-25 03:30:00+00'),
  (null, null, null, null),
  ('ñandú — €', '[]', '\x', now()),
  ('', '"x"', '\x00', '1999-01-01 00:00:00+00');
create table prueba_numeros (n int, x numeric);
insert into prueba_numeros select g, g / 7.0 from generate_series(1, 1000) g;
SQL
ok "datos de prueba insertados"

# 4. Copia con restic local
sh "$RAIZ/servidor/copia-base.sh" iniciar > /dev/null 2>&1
sh "$RAIZ/servidor/copia-base.sh"
SELLO=$(ls "$TMP/copias" | grep -E '^[0-9]{8}-[0-9]{6}$' | tail -n 1)
[ "$(stat -c %a "$TMP/copias/$SELLO")" = 700 ] || falla "la carpeta de la copia no es 700"
[ "$(stat -c %a "$TMP/copias/$SELLO/dale.dump")" = 600 ] || falla "dale.dump no es 600"
[ "$(stat -c %a "$TMP/copias/$SELLO/dale.env")" = 600 ] || falla "dale.env no es 600"
ok "copia local con permisos 700/600"
snapshots() { RESTIC_REPOSITORY="$TMP/repo" RESTIC_PASSWORD="$RESTIC_PASSWORD" restic snapshots --json | grep -o '"short_id"' | wc -l; }
[ "$(snapshots)" = 1 ] || falla "debería haber una instantánea"
ok "una instantánea en el repositorio de restic"

sleep 1 # otro sello
RESTIC_RETENCION="--keep-last 1" sh "$RAIZ/servidor/copia-base.sh"
[ "$(snapshots)" = 1 ] || falla "la retención remota no dejó una sola instantánea"
ok "la retención remota deja una sola instantánea"

# 5. Restauraciones: local y remota
sh "$RAIZ/servidor/ensayar-restauracion.sh" --estricto
ok "restauración local igual, en filas y contenido"
sh "$RAIZ/servidor/ensayar-restauracion.sh" --estricto --remoto
ok "restauración desde restic igual, en filas y contenido"

# 6. Producción intacta
[ "$(inicio_prod)" = "$PROD_ANTES" ] || falla "el contenedor de producción cambió"
ok "el contenedor dale-db-1 sigue como estaba"

echo "$n comprobaciones: copia local, remota y dos restauraciones iguales"
