#!/bin/bash
# Lado ROBOT de la sombra (4-nov-2026). Corre EN EL HOST DEL SUMMIT XL (~/exp2_sombra/R, subido con sube_codigo_robot.sh);
# lo llama sombra_robot.sh desde gpuedge por ssh. NO PROBADO EN EL ROBOT: estaba apagado el 4-nov.
# Entorno: ROS 2 Humble del host, dominio 39, cyclonedds y la CYCLONEDDS_URI del contenedor de Nav2 (sin ella un proceso
# del host no recibe el scan). La clave del canal llega en el ENTORNO (EXP2_GPTOSS_CLAVE, puesta por quien llama desde
# stdin): ni se imprime ni se escribe aquí. El orquestador corre en --modo prueba: el modo real exige E1 entero (incluida
# la reserva, que aquí no está) y que este código esté anclado (no lo está).
#   sombra_en_robot.sh corre --lote L --id I --condicion C2|C3 [--decisor real|prueba] [--sin-cuenta] [--espera-max S]
#   sombra_en_robot.sh estado --lote L --id I
#   sombra_en_robot.sh para
set -u
R=$HOME/exp2_sombra/R
LOGS=$HOME/exp2_sombra/logs
cd "$R" || { echo "sombra_en_robot: falta $R (sube_codigo_robot.sh)" >&2; exit 2; }
set +u
source "${ROS_SETUP:-/opt/ros/humble/setup.bash}" || { echo "sombra_en_robot: sin ROS 2 en el host" >&2; exit 2; }
set -u
URI="$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null)"
[ -n "$URI" ] || { echo "sombra_en_robot: sin CYCLONEDDS_URI del contenedor nav-loc-navigation-1" >&2; exit 2; }
export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI="$URI" EXP2_SOMBRA_EN_ROBOT=1 PYTHONDONTWRITEBYTECODE=1
unset ROS_LOCALHOST_ONLY
orden=${1:-}; shift || true
LOTE=""; ID=""; COND=""; DECISOR=real; CUENTA=1; ESPERA=900; CORTE=regla_comun
MARCA=${CORTE_MARCA:-$HOME/ab/CORTE_ALINEADO.json}     # (10-nov) la que escribe summit_ab_robusto.sh con CORTE_MARCA
while [ $# -gt 0 ]; do
  case "$1" in
    --lote) LOTE=$2; shift;; --id) ID=$2; shift;; --condicion) COND=$2; shift;;
    --decisor) DECISOR=$2; shift;; --sin-cuenta) CUENTA=0;; --espera-max) ESPERA=$2; shift;; --corte) CORTE=$2; shift;;
    *) echo "sombra_en_robot: opción $1" >&2; exit 2;;
  esac
  shift
done
D=$R/F5b_exploracion/corridas/sombra/$LOTE/$ID
case "$orden" in
  corre)
    [ -n "$LOTE" ] && [ -n "$ID" ] && [ -n "$COND" ] || { echo "faltan --lote --id --condicion" >&2; exit 2; }
    [ -e "$D" ] && { echo "sombra_en_robot: $D ya existe (un episodio por orden)" >&2; exit 2; }
    if pgrep -f "[c]orre_sombra_robot.py" > /dev/null; then echo "sombra_en_robot: ya hay una sombra corriendo" >&2; exit 2; fi
    mkdir -p "$LOGS" "$HOME/exp2_sombra/extras"
    EXTRA=$HOME/exp2_sombra/extras/${LOTE}_${ID}.json
    case "$CORTE" in
      regla_comun) DISPARO_MAS="";;
      alineado) DISPARO_MAS=", \"corte\": \"alineado\", \"marca\": \"$MARCA\""; rm -f "$MARCA" "$MARCA.acuse" "$MARCA.tmp";;
      *) echo "sombra_en_robot: --corte regla_comun|alineado" >&2; exit 2;;
    esac
    if [ "$DECISOR" = real ]; then
      [ -n "${EXP2_GPTOSS_CLAVE:-}" ] || { echo "sombra_en_robot: sin clave del canal en el entorno" >&2; exit 2; }
      python3 -c 'import urllib.request as u, sys; sys.exit(0 if u.urlopen("http://127.0.0.1:18300/v1/models", timeout=10).status == 200 else 5)' \
        || { echo "sombra_en_robot: sin canal en 127.0.0.1:18300 (¿túnel?)" >&2; exit 5; }
      printf '{"decisor_llm": {"modo": "real", "memoria": "memoria_1.json"}, "sombra_disparo": {"modo": "movimiento", "espera_max_s": %s%s}}\n' "$ESPERA" "$DISPARO_MAS" > "$EXTRA"
    else
      printf '{"decisor_llm": {"modo": "prueba", "memoria": "memoria_1.json", "respuesta_prueba": "%s"}, "sombra_disparo": {"modo": "movimiento", "espera_max_s": %s%s}}\n' \
        "$R/M3_lazo/adelante_fijo/respuesta_adelante_fijo.txt" "$ESPERA" "$DISPARO_MAS" > "$EXTRA"
    fi
    LOG=$LOGS/${LOTE}_${ID}.log
    setsid nohup nice -n 19 /usr/bin/python3 -B M3_lazo/corre_sombra_robot.py --lote "$LOTE" --id "$ID" --condicion "$COND" \
      --dominio 39 --extra "$EXTRA" --modo prueba > "$LOG" 2>&1 < /dev/null &
    PID=$!
    echo "$PID" > "$LOGS/${LOTE}_${ID}.pid"
    if [ "$CUENTA" = 1 ]; then
      PARAR=$LOGS/${LOTE}_${ID}.PARAR_CUENTA
      setsid nohup nice -n 19 /usr/bin/python3 -B F34_summit_real_C3/cuenta_ordenes_sombra.py --salida "$LOGS/${LOTE}_${ID}_cuenta.json" \
        --parar "$PARAR" > "$LOGS/${LOTE}_${ID}_cuenta.log" 2>&1 < /dev/null &
      setsid nohup bash -c "while kill -0 $PID 2>/dev/null; do sleep 2; done; date > '$PARAR'" > /dev/null 2>&1 < /dev/null &
    fi
    echo "sombra lanzada: PID $PID, decisor $DECISOR, corte $CORTE, carpeta $D, registro $LOG";;
  estado)
    [ -f "$D/SOMBRA_ARMADA.json" ] && echo "ARMADA" || echo "SIN_ARMAR"
    [ -f "$D/SOMBRA_EJECUCION.json" ] && python3 -c '
import json, sys
e = json.load(open(sys.argv[1]))
print(json.dumps({k: e.get(k) for k in ("estado", "rc", "resumen", "fronteras", "error")}, ensure_ascii=False, indent=1))' "$D/SOMBRA_EJECUCION.json"
    pgrep -af "[c]orre_sombra_robot.py|[l]azo_sombra_ros.py|[s]eguridad_nodo_ros.py.*salida_sombra|[c]uenta_ordenes_sombra.py" | cut -c1-160
    # Si el ejecutor vive: sus publicadores y sus clientes de servicio (un cliente de acción de verdad tendría
    # …/_action/send_goal). OJO: «Action Clients:» de ros2 node/action info cuenta a quien se suscribe a
    # _action/feedback y _action/status, y el registrador v3 lo hace como evidencia: ahí saldrá, y no es un cliente.
    # Tráfico de las interfaces inalámbricas en 5 s (la ficha de red: el DDS del robot saca multicast por la WiFi; con
    # la sombra armada hay ~100 eventos/s de seguridad y su salida a 50 Hz): compárese con y sin la sombra.
    a=$(awk '/wl/ {gsub(":"," "); print $1, $2, $10}' /proc/net/dev); sleep 5
    b=$(awk '/wl/ {gsub(":"," "); print $1, $2, $10}' /proc/net/dev)
    printf '%s\n%s\n' "$a" "$b" | awk '{if ($1 in rx) printf "%s: recibe %.1f kB/s, envía %.1f kB/s\n", $1, ($2-rx[$1])/5120, ($3-tx[$1])/5120; else {rx[$1]=$2; tx[$1]=$3}}'
    uptime
    if pgrep -f "[l]azo_sombra_ros.py" > /dev/null; then
      timeout 40 ros2 node info --include-hidden --no-daemon --spin-time 5 /ejecutor_f5b_exploracion 2>&1 \
        | sed -n '/Publishers:/,/Service Servers:/p;/Service Clients:/,/Action Servers:/p'
    fi;;
  para)
    pkill -INT -f "[c]orre_sombra_robot.py" && echo "SIGINT al orquestador (para el ejecutor y la seguridad)" || echo "no había orquestador"
    pkill -INT -f "[c]uenta_ordenes_sombra.py" || true;;
  *) echo "uso: sombra_en_robot.sh corre|estado|para ..." >&2; exit 2;;
esac
