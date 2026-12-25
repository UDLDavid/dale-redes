#!/bin/sh
# Ensaya una restauración: restaura un volcado en un Postgres desechable (nunca en `db`) y lo
# compara tabla a tabla con la base en marcha.
#
# Uso: ensayar-restauracion.sh [--estricto] [--remoto | <carpeta de copia o fichero .dump>]
#   sin origen   la copia local completa más reciente de COPIAS_DIR
#   --remoto     restic check y el último de fuera del servidor
#   --estricto   compara también el contenido y exige que todo coincida (para stacks de prueba)
# Códigos: 0 bien; 2 error de uso; otro, fallo.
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
IMAGEN_POSTGRES=${IMAGEN_POSTGRES:-postgres:17}

ESTRICTO=0
REMOTO=0
ORIGEN=
for arg in "$@"; do
    case "$arg" in
    --estricto) ESTRICTO=1 ;;
    --remoto) REMOTO=1 ;;
    -*)
        echo "Opción desconocida: $arg" >&2
        exit 2
        ;;
    *)
        if [ -n "$ORIGEN" ]; then
            echo "Solo se admite un origen" >&2
            exit 2
        fi
        ORIGEN=$arg
        ;;
    esac
done
if [ "$REMOTO" = 1 ] && [ -n "$ORIGEN" ]; then
    echo "--remoto y una ruta no se pueden usar a la vez" >&2
    exit 2
fi

CONTENEDOR=
RESTAURADO=
limpiar() {
    [ -n "$CONTENEDOR" ] && docker stop "$CONTENEDOR" > /dev/null 2>&1
    [ -n "$RESTAURADO" ] && rm -rf "$RESTAURADO"
    return 0
}
trap limpiar EXIT

# Origen: dónde están dale.dump y, si lo hay, dale.env
if [ "$REMOTO" = 1 ]; then
    mkdir -p "$COPIAS_DIR"
    RESTAURADO="$COPIAS_DIR/ensayo.$$"
    mkdir "$RESTAURADO"
    echo "restic check…"
    restic check
    restic restore latest --host dale --tag dale --target "$RESTAURADO"
    DUMP=$(find "$RESTAURADO" -name dale.dump | head -n 1)
    [ -n "$DUMP" ] || {
        echo "La copia de fuera no trae dale.dump" >&2
        exit 1
    }
elif [ -n "$ORIGEN" ]; then
    if [ -d "$ORIGEN" ]; then DUMP="$ORIGEN/dale.dump"; else DUMP=$ORIGEN; fi
else
    ULTIMA=$(ls "$COPIAS_DIR" 2> /dev/null | grep -E '^[0-9]{8}-[0-9]{6}$' | sort | tail -n 1 || true)
    if [ -z "$ULTIMA" ]; then
        echo "No hay ninguna copia completa en $COPIAS_DIR" >&2
        exit 1
    fi
    DUMP="$COPIAS_DIR/$ULTIMA/dale.dump"
fi
if [ ! -s "$DUMP" ]; then
    echo "No existe o está vacío el volcado: $DUMP" >&2
    exit 1
fi
ENV_COPIA=$(dirname "$DUMP")/dale.env
echo "Volcado: $DUMP"

# Postgres desechable: sin puertos publicados y con contraseña aleatoria que no se imprime
CONTENEDOR=dale-ensayo-$$
docker run -d --rm --name "$CONTENEDOR" \
    -e POSTGRES_PASSWORD="$(openssl rand -hex 16)" -e POSTGRES_USER=dale -e POSTGRES_DB=ensayo \
    "$IMAGEN_POSTGRES" > /dev/null
listo=0
for _ in $(seq 1 60); do
    if docker exec "$CONTENEDOR" pg_isready -h 127.0.0.1 -U dale -d ensayo > /dev/null 2>&1; then
        listo=1
        break
    fi
    sleep 1
done
if [ "$listo" != 1 ]; then
    echo "El Postgres desechable no arrancó en 60 s" >&2
    exit 1
fi
docker exec -i "$CONTENEDOR" pg_restore --no-owner --no-privileges --exit-on-error \
    -U dale -d ensayo < "$DUMP"

restaurada() { docker exec -i "$CONTENEDOR" psql -At -v ON_ERROR_STOP=1 -U dale -d ensayo; }
en_marcha() {
    # shellcheck disable=SC2016
    (cd "$DALE_DIR" && docker compose exec -T db \
        sh -c 'psql -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"')
}
TABLAS_SQL="select tablename from pg_tables where schemaname='public' order by 1"
T_RESTAURADA=$(echo "$TABLAS_SQL" | restaurada)
T_MARCHA=$(echo "$TABLAS_SQL" | en_marcha)
if [ "$T_RESTAURADA" != "$T_MARCHA" ]; then
    echo "Las tablas de la copia y las de la base en marcha no coinciden:" >&2
    echo "copia:    $(echo "$T_RESTAURADA" | tr '\n' ' ')" >&2
    echo "en marcha: $(echo "$T_MARCHA" | tr '\n' ' ')" >&2
    exit 1
fi

# Sin --estricto, a la base en marcha solo se le piden recuentos
resumen() { # $1 = consulta de la función que lee; $2 = tabla
    if [ "$ESTRICTO" = 1 ]; then
        # huella independiente del orden físico de las filas
        echo "select count(*) || ' ' || md5(coalesce(string_agg(t::text, E'\\n' order by t::text), '')) from \"public\".\"$2\" t" | "$1"
    else
        echo "select count(*) from \"public\".\"$2\"" | "$1"
    fi
}
iguales=0
cambiadas=0
for tabla in $T_RESTAURADA; do
    a=$(resumen restaurada "$tabla")
    b=$(resumen en_marcha "$tabla")
    if [ "$a" = "$b" ]; then
        echo "$tabla: igual"
        iguales=$((iguales + 1))
    else
        echo "$tabla: cambió"
        cambiadas=$((cambiadas + 1))
    fi
done

env_distinto=0
if [ -f "$ENV_COPIA" ]; then
    if cmp -s "$ENV_COPIA" "$DALE_DIR/.env"; then
        echo ".env: idéntico al que está en marcha"
    else
        echo ".env: distinto del que está en marcha"
        env_distinto=1
    fi
fi

echo "$iguales tablas iguales, $cambiadas cambiadas"
if [ "$ESTRICTO" = 1 ] && { [ "$cambiadas" -gt 0 ] || [ "$env_distinto" = 1 ]; }; then
    echo "Con --estricto todo tiene que coincidir" >&2
    exit 1
fi
