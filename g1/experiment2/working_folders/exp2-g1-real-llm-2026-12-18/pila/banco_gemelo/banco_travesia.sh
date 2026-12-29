#!/bin/bash
# BANCO DEL PARCHE EN EL GEMELO · UNA travesía del G1 SIMULADO con el runner PARCHEADO y G1_DOOR_DECIDE.
# BORRADOR del 18-dic-2026 · NO SE HA CORRIDO NUNCA (sólo «bash -n» en el Mac). Sólo simulación: no toca el robot.
# Se corre en la máquina del gemelo, EN PRIMER PLANO (en un tmux), y SÓLO con el sí de Adrián.
#
# Es humo_travesia.sh del 30-nov (el que usó el bucle congelado) con estos cambios, todos del banco y ninguno de la pila:
#   1. corre $PILA/src_decide/g1_sim_adapter.py (COPIA sin cambiar del adaptador, puesta al lado del runner parcheado para
#      que su «import g1_goto» coja el parcheado: el adaptador importa del directorio donde está, g1_sim_adapter.py:843).
#      Los demás módulos salen de $PILA/src por PYTHONPATH. src/ NO se toca.
#   2. comprueba las huellas antes de arrancar: el runner parcheado (BANCO_SHA_RUNNER, obligatoria) y que la copia del
#      adaptador es idéntica a la de src/.
#   3. pone G1_DOOR_DECIDE (carpeta del canal) y G1_DOOR_DECIDE_MAX (BANCO_ESPERA_S, obligatoria, sin valor por defecto);
#      con BANCO_TARGET="x,y,yaw_grados" (mapa) pone G1_DOOR_TARGET; con BANCO_TOL, G1_DOOR_TARGET_TOL.
#   4. la rutina de puerta va ENCENDIDA (el parche la exige). BANCO_ENGAGE=0 la apaga a propósito: tiene que NEGARSE a arrancar.
#   5. BANCO_REF (por defecto map, como el 30-nov: en el gemelo no hay cámara). BANCO_REF=cintas + BANCO_TARGET: tiene que negarse.
#   6. BANCO_SIN_DECIDE=1: el runner parcheado SIN ninguna variable nueva (tiene que hacer lo de d880bab y no escribir canal).
#   7. BANCO_SENAL=HUP|TERM y BANCO_SENAL_A=segundos: manda esa señal al proceso de la pila a los N s (para verla esperando).
#
# uso:  BANCO_SHA_RUNNER=<sha256> BANCO_ESPERA_S=<s> banco_travesia.sh ETIQUETA [tope_s]
PILA=${BANCO_PILA:-$HOME/Documents/g1_pila_parada}
SAL=${BANCO_SAL:-$HOME/exp2_g1_banco_parche/salidas}
ET=${1:?uso: banco_travesia.sh ETIQUETA [tope_s]}
TOPE=${2:-240}
PY=${BANCO_PY:-/usr/bin/python3}
case "$ET" in *[!A-Za-z0-9_]*) echo "PARAR: la etiqueta sólo letras, cifras y _"; exit 2;; esac
[ -n "${BANCO_SHA_RUNNER:-}" ] || { echo "PARAR: falta BANCO_SHA_RUNNER (la huella del runner parcheado que se quiere probar)"; exit 2; }
if [ "${BANCO_SIN_DECIDE:-0}" != "1" ]; then
  [ -n "${BANCO_ESPERA_S:-}" ] || { echo "PARAR: falta BANCO_ESPERA_S (lo que la pila espera la decisión; sin valor por defecto)"; exit 2; }
fi
[ -n "${BANCO_SENAL:-}" ] && [ "${BANCO_SIN_DECIDE:-0}" = "1" ] && { echo "PARAR: BANCO_SENAL sólo con G1_DOOR_DECIDE (sin él, TERM mata la pila sin parar: es lo de antes)"; exit 2; }
cd "$PILA" || { echo "PARAR: no existe $PILA"; exit 1; }
[ -f src_decide/g1_goto.py ] && [ -f src_decide/g1_sim_adapter.py ] || { echo "PARAR: falta src_decide/g1_goto.py o src_decide/g1_sim_adapter.py"; exit 2; }
H=$(sha256sum src_decide/g1_goto.py | cut -d' ' -f1)
[ "$H" = "$BANCO_SHA_RUNNER" ] || { echo "PARAR: src_decide/g1_goto.py es $H y no $BANCO_SHA_RUNNER"; exit 2; }
cmp -s src/g1_sim_adapter.py src_decide/g1_sim_adapter.py || { echo "PARAR: la copia del adaptador no es idéntica a src/g1_sim_adapter.py"; exit 2; }
# sólo lo que git sigue: en tools/ hay un fichero sin seguimiento que no es de este banco (bateria_luz_gemelo.sh, visto ya el 30-nov)
git diff --quiet HEAD -- src config tools || { echo "PARAR: src/, config/ o tools/ de la pila tienen cambios"; git status --porcelain -- src config tools; exit 2; }
"$PY" -c "import numpy, websocket, requests" || { echo "PARAR: el Python $PY no importa lo que pide la pila"; exit 1; }
if pgrep -f "[g]1_sim_adapter.py" >/dev/null || pgrep -f "[s]rc_decide/g1_goto.py" >/dev/null || pgrep -f "[s]rc/g1_goto.py" >/dev/null; then
  echo "PARAR: ya hay una travesía de la pila en marcha (del gemelo o del ROBOT): no se lanza otra"; exit 3
fi
mkdir -p "$SAL" || exit 1
CANAL=$SAL/canal/$ET
[ -e "$CANAL" ] && { echo "PARAR: $CANAL ya existe: una etiqueta no se repite"; exit 2; }
[ "${BANCO_SIN_DECIDE:-0}" = "1" ] || mkdir -p "$CANAL"
echo "=== $(date '+%F %T') $ET -> B tope=${TOPE}s espera=${BANCO_ESPERA_S:-} objetivo=${BANCO_TARGET:-} ref=${BANCO_REF:-map} rutina=${BANCO_ENGAGE:-1} sin_decide=${BANCO_SIN_DECIDE:-0} senal=${BANCO_SENAL:-} runner=${H:0:12} rama=$(git branch --show-current) $(git log -1 --format=%h) py=$("$PY" -V 2>&1)" | tee -a "$SAL/RESUMEN.txt"
(
  for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
  while IFS= read -r l; do
    l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"
  done < config/pila_comun_g1.env
  export G1_SETUP="cup=hand,apron=off,fill=dry,gait=run" G1_VCAP=0.30 G1_ARM="$ET" G1_NOGATE=1 G1_ENV=sim
  export G1_DOOR_HOLD_S=2.0 G1_DOOR_HOLD_REF="${BANCO_REF:-map}"
  unset G1_PERC          # como el 30-nov: que la pila no apunte al servidor de percepción de la máquina
  [ "${BANCO_ENGAGE:-1}" = "0" ] && export G1_DOOR_ENGAGE=0
  if [ "${BANCO_SIN_DECIDE:-0}" != "1" ]; then
    export G1_DOOR_DECIDE="$CANAL" G1_DOOR_DECIDE_MAX="$BANCO_ESPERA_S"
    [ -n "${BANCO_TARGET:-}" ] && export G1_DOOR_TARGET="$BANCO_TARGET"
    [ -n "${BANCO_TARGET:-}" ] && [ -n "${BANCO_TOL:-}" ] && export G1_DOOR_TARGET_TOL="$BANCO_TOL"
  fi
  export PYTHONPATH="$PILA/src${PYTHONPATH:+:$PYTHONPATH}"
  env | grep '^G1_' | sort > "$SAL/$ET.env"
  if [ -n "${BANCO_SENAL:-}" ]; then
    "$PY" src_decide/g1_sim_adapter.py goto B & P=$!
    ( sleep "${BANCO_SENAL_A:?con BANCO_SENAL hace falta BANCO_SENAL_A}"; kill -s "$BANCO_SENAL" "$P" 2>/dev/null ) &
    # el tope corta con TERM y no con Ctrl+C: un proceso lanzado en segundo plano desde un guion IGNORA el Ctrl+C, y con
    # G1_DOOR_DECIDE el parche trata TERM como un Ctrl+C (es justo una de las cosas que este banco mira).
    ( sleep "$TOPE"; kill -s TERM "$P" 2>/dev/null; sleep 15; kill -s KILL "$P" 2>/dev/null ) & G=$!
    wait "$P"; r=$?; kill "$G" 2>/dev/null; exit $r
  fi
  exec timeout -s INT -k 15 "$TOPE" "$PY" src_decide/g1_sim_adapter.py goto B
) > "$SAL/$ET.out" 2>&1
rc=$?
echo "    rc=$rc $(date '+%T') canal: $(ls "$CANAL" 2>/dev/null | tr '\n' ' ')" | tee -a "$SAL/RESUMEN.txt"
case $rc in
  124) echo "    CORTADA por el tope con Ctrl+C" | tee -a "$SAL/RESUMEN.txt" ;;
  137) echo "    MATADA (KILL): sin registro y sin STOP -> corre «humo_gemelo.py quieto» AHORA" | tee -a "$SAL/RESUMEN.txt" ;;
esac
pgrep -f "[g]1_sim_adapter.py" >/dev/null && echo "    OJO: queda un g1_sim_adapter vivo" | tee -a "$SAL/RESUMEN.txt"
exit $rc
