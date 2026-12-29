#!/bin/bash
# modo_foto.sh — el teleop por la LAN interna, para conducir el Summit fuera del laboratorio. 22-sep-2026.
#
#   bash ~/modo_foto.sh foto [minutos]   # eno1 primero. Con minutos, vuelve solo al cabo de ese rato.
#   bash ~/modo_foto.sh lab              # WiFi primero, como estaba
#   bash ~/modo_foto.sh estado
#
# POR QUÉ. Cada contenedor anuncia su dirección por la interfaz de MAYOR prioridad. Con `wlp4s0` a 10 —lo
# normal en el laboratorio— esa dirección es la de la WiFi, y fuera del alcance del punto de acceso el
# teleop se arrastra AUNQUE gamepad, twist_mux y base_hw estén los tres en el mismo robot. Con `eno1` a 10
# se hablan por la LAN cableada interna (192.168.0.x, la del lidar), que viaja con el robot.
#
# LO QUE CUESTA, y por eso no se queda puesto: con `eno1` primero la estación deja de ver al robot. Para
# una foto da igual; para experimentar, no. De ahí `lab`, y de ahí que `foto N` se revierta sola.
#
# Sólo se recrea `mobile-base` (los tres contenedores del teleop). `nav-loc`, `sensors` y `data-process`
# se quedan como están: si hace falta que Nav2 vuelva a mandar sobre la base, hay que volver a `lab`.
set -u
ENV=$HOME/deploy/config/environment/ros_config.env
COMPOSE=$HOME/deploy/mobile-base
MARCA=/tmp/modo_foto.revierte

WIFI="<NetworkInterface name='wlp4s0' presence_required='false' priority='10'/><NetworkInterface name='eno1' priority='1'/>"
ENO1="<NetworkInterface name='wlp4s0' presence_required='false' priority='1'/><NetworkInterface name='eno1' priority='10'/>"

cual() { awk -F= '/^CYCLONEDDS_URI/{print}' "$ENV" | grep -q "name='eno1' priority='10'" && echo foto || echo lab; }

pon() { # $1 = bloque de interfaces
    python3 - "$ENV" "$1" <<'PY'
import re, sys
env, bloque = sys.argv[1], sys.argv[2]
t = open(env).read()
n = re.subn(r"(?<=<Interfaces>).*?(?=</Interfaces>)", bloque.replace("\\", "\\\\"), t, count=1)
assert n[1] == 1, "no encontré el bloque <Interfaces> en ros_config.env"
open(env, "w").write(n[0])
PY
}

reinicia() {
    cd "$COMPOSE" || exit 1
    docker compose up -d --force-recreate >/dev/null 2>&1
    sleep 6
    echo "  contenedores: $(docker ps --format '{{.Names}}' | awk '/gamepad|twist-mux|base-hw/' | tr '\n' ' ')"
    echo "  joy: $(docker logs --tail 3 mobile-base-gamepad-1 2>&1 | grep -oE 'Opened joystick[^ ]*|Couldn.t open joystick[^ ]*' | tail -1)"
}

case "${1:-estado}" in
  foto)
    [ "$(cual)" = foto ] && { echo "ya está en modo foto"; exit 0; }
    cp -n "$ENV" "$ENV.bak_antes_de_foto_$(date +%Y%m%d_%H%M)" 2>/dev/null
    pon "$ENO1" && echo "ros_config.env -> eno1 primero"
    reinicia
    if [ -n "${2:-}" ]; then
        rm -f "$MARCA"
        setsid nohup bash -c "sleep $(( $2 * 60 )); bash $0 lab > /tmp/modo_foto_revierte.log 2>&1; touch $MARCA" >/dev/null 2>&1 </dev/null &
        echo "  vuelve sola a modo lab dentro de $2 min (log en /tmp/modo_foto_revierte.log)"
    fi
    echo "AVISO: la estación NO ve al robot en este modo. Para experimentar: bash $0 lab";;
  lab)
    [ "$(cual)" = lab ] && { echo "ya está en modo lab"; exit 0; }
    pon "$WIFI" && echo "ros_config.env -> wlp4s0 primero (como en el laboratorio)"
    reinicia;;
  estado)
    echo "modo: $(cual)"
    awk -F= '/^CYCLONEDDS_URI/{print substr($0,16)}' "$ENV" | grep -oE "name='[a-z0-9]+' [^/]*priority='[0-9]+'" | sed 's/^/  /'
    pgrep -f "[s]leep .*modo_foto" >/dev/null && echo "  hay una vuelta automática programada";;
  *) sed -n '2,8p' "$0"; exit 2;;
esac
