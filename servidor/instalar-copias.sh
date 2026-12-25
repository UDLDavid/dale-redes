#!/bin/sh
# Instala las copias diarias de DALE: carpeta de copias, configuración y temporizador de systemd.
# Se ejecuta con sudo desde el usuario que despliega y se puede repetir sin estropear nada.
set -eu

if [ "$(id -u)" != 0 ]; then
    echo "Hace falta sudo: sudo $0" >&2
    exit 1
fi
USUARIO=${SUDO_USER:-}
if [ -z "$USUARIO" ] || [ "$USUARIO" = root ]; then
    echo "Ejecútalo con sudo desde el usuario que despliega (no desde root directamente)" >&2
    exit 1
fi
GRUPO=$(id -gn "$USUARIO")
DALE_DIR=$(cd "$(dirname "$0")/.." && pwd)
CONF=/etc/dale-copias.conf

install -d -m 755 /srv/copias
install -d -m 700 -o "$USUARIO" -g "$GRUPO" /srv/copias/dale

if [ -e "$CONF" ]; then
    CONF_ESTADO="ya existía y no se ha tocado"
else
    install -m 600 -o "$USUARIO" -g "$GRUPO" "$DALE_DIR/servidor/copias.conf.ejemplo" "$CONF"
    # la contraseña va al fichero por el entorno: ni se imprime ni aparece en los argumentos
    CLAVE=$(openssl rand -hex 32) awk '/^RESTIC_PASSWORD=/ { print "RESTIC_PASSWORD=" ENVIRON["CLAVE"]; next } { print }' \
        "$CONF" > "$CONF.nuevo"
    chmod 600 "$CONF.nuevo"
    chown "$USUARIO:$GRUPO" "$CONF.nuevo"
    mv "$CONF.nuevo" "$CONF"
    CONF_ESTADO="creada con una RESTIC_PASSWORD nueva"
fi

for unidad in dale-copia.service dale-copia.timer; do
    sed "s|@USUARIO@|$USUARIO|; s|@DALE_DIR@|$DALE_DIR|" "$DALE_DIR/servidor/$unidad" \
        > "/etc/systemd/system/$unidad"
done
systemctl daemon-reload
systemctl enable --now dale-copia.timer

echo "Instalado: temporizador diario (usuario $USUARIO, checkout $DALE_DIR)."
echo "Configuración $CONF: $CONF_ESTADO."
echo "Falta:"
command -v restic > /dev/null || echo "  - sudo apt install restic"
echo "  - rellenar RESTIC_REPOSITORY y las credenciales del destino en $CONF"
echo "  - guardar RESTIC_PASSWORD fuera del servidor (gestor de contraseñas)"
echo "  - servidor/copia-base.sh iniciar (solo si el repositorio es nuevo)"
echo "  - una primera copia: sudo systemctl start dale-copia.service"
