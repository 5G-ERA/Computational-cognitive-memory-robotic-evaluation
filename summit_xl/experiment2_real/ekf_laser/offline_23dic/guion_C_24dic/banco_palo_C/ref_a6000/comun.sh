# Funciones comunes del BANCO DE PALO del kit del 18-dic-2026. Se cargan con `.`; no hacen nada por sí solas.
# Todo ocurre en carpetas de ESTA máquina: el «robot» es una carpeta (su «casa») y `ssh`, `rsync`, `scp`, `ros2`, `docker`
# y `pkill` son de mentira. Sin ROS, sin DDS, sin red, sin robot, sin gemelo, sin modelos.
B=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); K=$(dirname "$B")
NUEVO=$K/kit; VIEJO=$K/kit_20261217_llm_original; AB_REAL=$B/summit_ab_real_copia_banco.sh
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
PASA=0; FALLA=0
ok() { if [ "$2" = 1 ]; then PASA=$((PASA+1)); echo "PASA  $1 ${3:-}"; else FALLA=$((FALLA+1)); echo "FALLA $1 ${3:-}"; fi; }
si() { "$@" > /dev/null 2>&1 && echo 1 || echo 0; }      # si ORDEN… → 1 si sale con 0

guardas() {
  command -v ros2 > /dev/null && { echo "PARA: esta máquina tiene ROS (ros2 en el PATH): el banco de palo no corre aquí"; exit 2; }
  [ -e /opt/ros ] && { echo "PARA: esta máquina tiene /opt/ros: el banco de palo no corre aquí"; exit 2; }
  [ "$(uname)" = Linux ] || { echo "PARA: el banco necesita Linux con bash 4 o más (timeout, setsid, pgrep)"; exit 2; }
  [ "$(PATH="$B/stubs_linux:$PATH" command -v docker)" = "$B/stubs_linux/docker" ] || { echo "PARA: el docker de mentira no va delante en el PATH"; exit 2; }
  local n; n=$(pgrep -fc "[s]ummit_ab_robusto.sh corre|[s]can_latido.py|[c]orre_sombra_robot.py|[a]yudante_ros.py")
  [ "$n" = 0 ] || { echo "PARA: en esta máquina ya hay $n procesos con los nombres que usa el banco (otra corrida viva): no arranco"; exit 2; }
}

# robot_crea CASA KIT [real|palo] → la «casa» de un robot de palo con ese kit «desplegado»
robot_crea() {
  local RB=$1 KD=$2 sab=${3:-real} f
  mkdir -p "$RB/ab" "$RB/exp2_sombra/R/F34_summit_real_C3" "$RB/exp2_sombra/R/F5b_exploracion/corridas/sombra" "$RB/deploy/config/override/navigation" "$RB/deploy/nav-loc"
  printf 'vano_antes 1.86 -3.52 -89.0\nvano_despues 1.70 -4.90 -89.0\nB 1.60 -6.20 148.5\nA 2.50 0.50 0.0\n' > "$RB/ab/marcas.txt"
  echo "2.50 0.50 -89.0" > "$RB/pose.txt"; : > "$RB/movimientos.log"; : > "$RB/ros2_llamadas.log"
  for f in summit_ab_robusto.sh cruza_vano_v2.py foto_costmap_puerta.py foto_params.sh ayudante_ros.py; do [ -f "$KD/$f" ] && cp -p "$KD/$f" "$RB/"; done
  if [ "$sab" = real ]; then cp -p "$AB_REAL" "$RB/summit_ab.sh"; else cp -p "$B/summit_ab_palo.sh" "$RB/summit_ab.sh"; fi
  cp -p "$B/scan_latido.py" "$RB/scan_latido.py"
  cp -p "$B/corre_sombra_robot.py" "$B/sombra_en_robot.sh" "$RB/exp2_sombra/R/F34_summit_real_C3/"
  cp -p "$NUEVO/b1_nav2_params.yaml" "$RB/deploy/config/override/navigation/nav.yaml"
  printf '#!/bin/bash\necho "nav2 activado (de palo)"\n' > "$RB/summit_nav2_activa.sh"
  date -u -d '2 hours ago' +%Y-%m-%dT%H:%M:%S.000000000Z > "$RB/nav2_arrancado.txt"       # el «contenedor» arrancó hace 2 h
  cat > "$RB/entorno_palo.sh" <<EOF
export PATH="$B/stubs_linux:\$PATH" STUB_DIR="$RB" LATIDO="$RB/latido.json" LATIDO_PY="$RB/scan_latido.py" CYCLONEDDS_URI=de_palo_no_se_usa
export PYTHONPATH="$B/stubs_py" CRUZA="$B/cruza_palo.py" LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
[ -f "$RB/entorno_extra.sh" ] && . "$RB/entorno_extra.sh"
EOF
}
latido_inicia() { rm -f "$1/FIN_LATIDO" "$1/LASER_MUDO"; ( export STUB_DIR=$1 LATIDO=$1/latido.json; exec python3 "$1/scan_latido.py" ) & PLAT=$!; sleep 1.2; }
latido_para() { touch "$1/FIN_LATIDO"; wait "$PLAT" 2>/dev/null; }

# Lo que se le MANDA al robot, sin horas: objetivos, publicaciones y llamadas a servicios, con sus argumentos enteros.
# Las peticiones seguidas a AMCL (una por segundo mientras se espera el acuse) se cuentan como una: dependen del reloj.
manda() { cut -d' ' -f2- "$1/ros2_llamadas.log" | grep -E "^ros2 (action send_goal|topic pub|service call)" | awk '!(/request_nomotion_update/ && $0 == p) {print} {p = $0}'; }
mueve() { cut -d' ' -f2- "$1/movimientos.log"; }                    # lo que «recibió» el robot de palo, sin horas
finl() { grep "=== FIN" "$1" | tail -1 | sed -E 's/^[0-9:]+ //; s/\+[0-9]+s/+Ns/'; }
cuenta_ros2() { cut -d' ' -f2- "$1/ros2_llamadas.log" | awk '{print $2, $3}' | sort | uniq -c | awk '{printf "%s %s ×%s · ", $2, $3, $1}'; }

# El lado de gpuedge: sesion.sh (o cualquier guion del kit) con ssh, rsync y scp de mentira. Usa RB (robot), G (raíz de
# la sesión en «gpuedge») y KG (la copia del kit que hace de «gpuedge»).
ENTG() { env PATH="$B/stubs_ssh:$PATH" ROBOT_DE_PALO="$RB" SESION_RAIZ="$G" SOMBRA_SH="$B/sombra_palo18.sh" MANIFIESTO_PY="$B/palo_R/F34/manifiesto_corte.py" SUMMIT_HOST=robot_de_palo "$@"; }
ses() { ENTG bash "$KG/sesion.sh" "$@"; }
# ses_pty LOG TOPE 'PASO'… -- ARGUMENTOS DE sesion.sh [VAR=valor delante con env]
ses_pty() { local log=$1 tope=$2; shift 2; local p=(); while [ "$1" != -- ]; do p+=(--paso "$1"); shift; done; shift
  ENTG python3 "$B/pty_palo.py" --log "$log" --tope "$tope" ${p[@]+"${p[@]}"} -- "$@"; }
sombra_viva() { local P; P=$(cat "$RB/sombra.pid" 2>/dev/null); [ -n "$P" ] && kill -0 "$P" 2>/dev/null; }
espera_fin_robot() { local i; for i in $(seq 1 "${1:-240}"); do [ "$(pgrep -fc "[s]ummit_ab_robusto.sh corre")" = 0 ] && return 0; sleep 0.5; done; return 1; }
espera_fichero() { local i; for i in $(seq 1 "${2:-120}"); do [ -e "$1" ] && return 0; sleep 0.5; done; return 1; }
jq1() { python3 -c "
import json, sys
d = json.load(open(sys.argv[1]))
for k in sys.argv[2].split('.'):
    d = d[int(k)] if isinstance(d, list) else d.get(k) if isinstance(d, dict) else None
print(d)" "$1" "$2" 2>/dev/null; }
