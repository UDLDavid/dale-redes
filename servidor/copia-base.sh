#!/bin/sh
# Hace una copia de la base y del .env en COPIAS_DIR, con cerrojo y retención local.
# Configuración: ${DALE_COPIAS_CONF:-/etc/dale-copias.conf} (KEY=valor); manda sobre el entorno.
# Códigos de salida: 0 copia local y remota hechas; 3 copia local hecha y falta RESTIC_REPOSITORY;
# 2 error de uso; cualquier otro, fallo.
set -eu
umask 077

CONF=${DALE_COPIAS_CONF:-/etc/dale-copias.conf}
if [ -f "$CONF" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$CONF"
    set +a
fi

DALE_DIR=${DALE_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
COPIAS_DIR=${COPIAS_DIR:-/srv/copias/dale}
RETENCION_LOCAL=${RETENCION_LOCAL:-7}
COPIA_ESPERA_CERROJO=${COPIA_ESPERA_CERROJO:-900}
case "$RETENCION_LOCAL" in
'' | *[!0-9]* | 0)
    echo "RETENCION_LOCAL tiene que ser un número entero de 1 o más (vale: $RETENCION_LOCAL)" >&2
    exit 1
    ;;
esac
# definida y vacía = destino sin borrado: no hay forget
RESTIC_RETENCION=${RESTIC_RETENCION---keep-daily 7 --keep-weekly 5 --keep-monthly 12}

case "${1:-}" in
"") ;;
iniciar)
    # primer uso del destino; sobre un repositorio que ya existe restic se niega
    if [ -z "${RESTIC_REPOSITORY:-}" ]; then
        echo "Falta RESTIC_REPOSITORY en la configuración ($CONF)" >&2
        exit 1
    fi
    exec restic init
    ;;
*)
    echo "Uso: $0 [iniciar]" >&2
    exit 2
    ;;
esac

# Paso 1: .env y carpeta de copias
if [ ! -f "$DALE_DIR/.env" ]; then
    echo "Falta $DALE_DIR/.env: sin él no hay copia entera" >&2
    exit 1
fi
mkdir -p "$COPIAS_DIR"

# Paso 2: cerrojo; una copia a mano espera a la del temporizador en vez de pisarla
exec 9>"$COPIAS_DIR/.cerrojo"
if ! flock -w "$COPIA_ESPERA_CERROJO" 9; then
    echo "otra copia sigue en marcha: no se hace nada" >&2
    exit 1
fi

# Paso 3: carpeta en curso; mkdir sin -p para no escribir encima de nada
SELLO=$(date -u +%Y%m%d-%H%M%S)
PARCIAL="$COPIAS_DIR/$SELLO.parcial"
FINAL="$COPIAS_DIR/$SELLO"
if [ -e "$FINAL" ] || ! mkdir "$PARCIAL"; then
    echo "Ya existe una copia con el sello $SELLO" >&2
    exit 1
fi
limpiar() {
    [ -d "$PARCIAL" ] && rm -rf "$PARCIAL"
    return 0
}
trap limpiar EXIT

cd "$DALE_DIR"

# Paso 4: volcado dentro de db
# shellcheck disable=SC2016
docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$PARCIAL/dale.dump"

# Paso 5: copia del .env
cp "$DALE_DIR/.env" "$PARCIAL/dale.env"

# Paso 6: validación
if [ ! -s "$PARCIAL/dale.dump" ]; then
    echo "El volcado salió vacío" >&2
    exit 1
fi
if ! docker compose exec -T db pg_restore --list < "$PARCIAL/dale.dump" > /dev/null; then
    echo "El volcado no se puede leer con pg_restore" >&2
    exit 1
fi

# Paso 7: solo ahora la copia cuenta como completa
mv "$PARCIAL" "$FINAL"
trap - EXIT

# Paso 8: retención local, por número; las .parcial que queden son de ejecuciones muertas
rm -rf "$COPIAS_DIR"/*.parcial
ls "$COPIAS_DIR" | grep -E '^[0-9]{8}-[0-9]{6}$' | sort -r | tail -n +"$((RETENCION_LOCAL + 1))" |
    while read -r vieja; do
        rm -rf "${COPIAS_DIR:?}/$vieja"
    done
GUARDADAS=$(ls "$COPIAS_DIR" | grep -cE '^[0-9]{8}-[0-9]{6}$' || true)

TAMANO=$(wc -c < "$FINAL/dale.dump")
if [ -z "${RESTIC_REPOSITORY:-}" ]; then
    echo "Copia local hecha, pero falta el destino fuera del servidor (RESTIC_REPOSITORY)" >&2
    echo "$SELLO: volcado de $TAMANO bytes, $GUARDADAS copias locales, sin subir"
    exit 3
fi

# Paso 9: fuera del servidor, desde COPIAS_DIR (restic guarda la ruta absoluta <COPIAS_DIR>/<sello>)
cd "$COPIAS_DIR"
restic backup --host dale --tag dale "$SELLO"
if [ -n "$RESTIC_RETENCION" ]; then
    # --group-by: por defecto restic agrupa por ruta y, con una ruta distinta por copia, no borraría nada
    # shellcheck disable=SC2086
    restic forget --tag dale --group-by host,tags --prune $RESTIC_RETENCION
    RETENIDO="retención remota aplicada"
else
    RETENIDO="sin retención remota desde el servidor"
fi

# Paso 10: resumen
echo "$SELLO: volcado de $TAMANO bytes, $GUARDADAS copias locales, subida a restic hecha, $RETENIDO"
