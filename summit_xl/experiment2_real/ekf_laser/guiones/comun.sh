# Comun a instala.sh, activa.sh, quita.sh y mira.sh. Se ejecutan EN EL ROBOT, desde la carpeta del kit
# (la copia de esta carpeta entera: guiones/, config/, compose/, binario/). No se ejecuta solo.
# (sin `set -o pipefail` a proposito: con el, `docker ... | grep -q` falla a ratos por SIGPIPE; lo cazo la prueba de flujo)
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY="${DEPLOY:-$HOME/deploy}"
CFG="$DEPLOY/config/override/ekf-laser"       # se monta en /ekf_laser del contenedor
PERFIL="$DEPLOY/ekf-laser"                    # compose del perfil nuevo
NAVLOC="$DEPLOY/nav-loc"
OVR="$NAVLOC/compose.override.yaml"
MARCA="robot_odom_ekf"
HAZLO=0; for a in "$@"; do [ "$a" = "--hazlo" ] && HAZLO=1; done
di()  { echo "[$(date +%H:%M:%S)] $*"; }
haz() { if [ $HAZLO = 1 ]; then di "+ $*"; "$@"; else di "(en seco) $*"; fi; }
muere() { di "PARO: $*"; exit 1; }
en_robot() {
  [ -d "$DEPLOY/nav-loc" ] && [ -d "$DEPLOY/mobile-base" ] && [ -r "$DEPLOY/config/environment/images.env" ] \
    || muere "esto no parece el robot (no hay $DEPLOY/nav-loc, mobile-base e images.env)"
}
imagen_ekf() {  # nombre completo de la imagen, leido de images.env sin ejecutarlo entero
  ( set -a; . "$DEPLOY/config/environment/images.env" >/dev/null 2>&1; echo "$IMAGE_EKF" )
}
estado_ekf() {  # ausente | parado | sombra | activo
  local id; id=$(docker ps -aq --filter "label=com.docker.compose.project=ekf-laser" 2>/dev/null | head -1)
  [ -z "$id" ] && { echo ausente; return; }
  [ "$(docker inspect -f '{{.State.Running}}' "$id")" = true ] || { echo parado; return; }
  if docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$id" | grep -qx "EKF_PUBLISH_TF=true"; then echo activo; else echo sombra; fi
}
override_es_nuestro() { [ -f "$OVR" ] && grep -q "$MARCA" "$OVR"; }
