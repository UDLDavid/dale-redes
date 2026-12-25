#!/bin/sh
# Construye la imagen real con trampas (volcados y copias del .env) y comprueba que ninguna entra.
set -eu

RAIZ=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
IMAGEN=dale-web:comprobacion
# Misma lista que TRAMPAS en tests/test_contexto_imagen.py: si cambia una, cambia la otra.
TRAMPAS="dale.dump copia.sql .env .env.bak .env~ dale/olvidado.dump dale/.env.bak dale/copia.backup paginas/datos.tar paginas/templates/x.sql.gz docker/dump.sql dale/__pycache__/settings.cpython-312.pyc"

TMP=$(mktemp -d)
limpiar() {
    docker image rm -f "$IMAGEN" >/dev/null 2>&1 || true
    rm -rf "$TMP"
}
trap limpiar EXIT

git -C "$RAIZ" ls-files -z | (cd "$RAIZ" && xargs -0 -I{} sh -c 'test -f "$1" && mkdir -p "$2/$(dirname "$1")" && cp -p "$1" "$2/$1"' _ {} "$TMP")
n=0
for t in $TRAMPAS; do
    mkdir -p "$TMP/$(dirname "$t")"
    : > "$TMP/$t"
    n=$((n + 1))
done

docker build -q -t "$IMAGEN" "$TMP" >/dev/null

# shellcheck disable=SC2016
docker run --rm --entrypoint sh "$IMAGEN" -c '
    fallo=0
    for t in '"$TRAMPAS"'; do
        if [ -e "/app/$t" ]; then
            echo "Entró en la imagen: $t"
            fallo=1
        fi
    done
    exit $fallo'

docker run --rm --env-file "$RAIZ/.env.example" "$IMAGEN" python manage.py check >/dev/null

echo "$n trampas fuera de la imagen; manage.py check sin errores"
