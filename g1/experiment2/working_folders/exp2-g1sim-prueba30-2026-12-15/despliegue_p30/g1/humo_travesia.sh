#!/bin/bash
# UNA travesía del G1 SIMULADO hacia B con la pila común + parada, para la PRUEBA DE HUMO (PLAN_HUMO_GEMELO.md).
# BORRADOR del 30-nov-2026 · NO SE HA CORRIDO NUNCA (sólo «bash -n»). Se corre en la máquina del gemelo, y SÓLO con
# el sí de Adrián. Sólo simulación: no toca el robot.
#
# Es la función una() de tools/prueba_parada_gemelo.sh (la del 17-nov) con tres cambios, todos de la prueba y ninguno
# de la pila:
#   1. corta con Ctrl+C (timeout -s INT), no con TERM: así la pila escribe su registro y manda STOP (g1_goto.py:3599-3605).
#      Si a los 15 s sigue viva, KILL (y entonces NO hay registro ni STOP: hay que mandar «quieto» a mano).
#   2. la salida va a una carpeta de fuera del repositorio de la pila ($HUMO_SAL), no a logs_parada/.
#   4. (30-nov, quien encarga) el Python del SISTEMA (/usr/bin/python3, 3.10.12) en vez de ~/g1env, cuyo python3 apunta a un
#      .venv que ya no existe. El 17 y 18-nov corrieron con ~/g1env: las versiones de las librerías pueden no ser las mismas.
#   5. (30-nov, revisión en contra P2.1) se QUITA G1_PERC tras cargar la pila común: apuntaba al servidor de percepción de
#      la máquina (127.0.0.1:8008), que no es de esta prueba. En el gemelo no hay cámara y la vista ya va apagada
#      (G1_NOVIS=1, g1_sim_adapter.py:779); lo que cambia es que la pila no espera ~5 s al servidor al arrancar.
#   6. (30-nov, revisión en contra P4e) el registro se busca por su etiqueta (arm), no «el más nuevo».
#   7. (30-nov tarde, Renxi I188) HUMO_ENGAGE=0 apaga la rutina de puerta (G1_DOOR_ENGAGE=0, g1_goto.py:233, «revierte»): el G1
#      va a B con su propia navegación desde donde se le puso. Sin HUMO_ENGAGE, la rutina va encendida, como en la pila común.
#   3. si se da HUMO_RUIDO=1, la marcha y el ruido declarados el 18-nov (tools/bateria_carril_gemelo.sh:13) con la
#      semilla HUMO_SEMILLA. Sin HUMO_RUIDO, el gemelo va como el 17-nov: rígido y sin ruido.
# Lo que la pila escribe por su cuenta (dataset/, goto.log) queda en su carpeta, como siempre.
#
# uso:  humo_travesia.sh ETIQUETA [tope_s]          p. ej.  humo_travesia.sh HUMO_Q2_1 150
#       HUMO_RUIDO=1 HUMO_SEMILLA=101 humo_travesia.sh HUMO_Q2R_1
# Tiene que correr EN PRIMER PLANO (en el tmux): un proceso lanzado en segundo plano desde un guion no recibe el Ctrl+C.
# (Sin «set -u»: el «activate» de un entorno de Python puede usar variables sin definir.)
PILA=${HUMO_PILA:-$HOME/Documents/g1_pila_parada}
SAL=${HUMO_SAL:-$HOME/exp2_g1_lazo_humo/salidas}
ET=${1:?uso: humo_travesia.sh ETIQUETA [tope_s]}
TOPE=${2:-150}
mkdir -p "$SAL" || exit 1
cd "$PILA" || { echo "no existe $PILA"; exit 1; }
# shellcheck disable=SC1091
PY=${HUMO_PY:-/usr/bin/python3}
"$PY" -c "import numpy, websocket, requests" || { echo "el Python $PY no importa lo que pide la pila"; exit 1; }
if pgrep -f "[g]1_sim_adapter.py" >/dev/null; then
  echo "ya hay una travesía de la pila en marcha: no se lanza otra"; pgrep -af "[g]1_sim_adapter.py"; exit 3
fi
echo "=== $(date '+%F %T') $ET -> B tope=${TOPE}s ruido=${HUMO_RUIDO:-0} semilla=${HUMO_SEMILLA:-} rutina=${HUMO_ENGAGE:-1} rama=$(git branch --show-current) $(git log -1 --format=%h) py=$("$PY" -V 2>&1)" | tee -a "$SAL/RESUMEN.txt"
(
  for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
  while IFS= read -r l; do
    l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"
  done < config/pila_comun_g1.env
  export G1_SETUP="cup=hand,apron=off,fill=dry,gait=run" G1_VCAP=0.30 G1_ARM="$ET" G1_NOGATE=1 G1_ENV=sim
  export G1_DOOR_HOLD_S=2.0 G1_DOOR_HOLD_REF=map
  unset G1_PERC          # ver 5 arriba: que la pila no apunte al servidor de percepción de la máquina
  if [ "${HUMO_ENGAGE:-1}" = "0" ]; then export G1_DOOR_ENGAGE=0; fi   # ver 7 arriba
  if [ "${HUMO_RUIDO:-0}" = "1" ]; then
    export G1_SIM_GAIT=1 G1_SIM_NOISE=1 G1_SIM_KYAW=1.0 G1_SIM_KLAT=0.35 G1_SIM_COUPLE="0.03,0.08" G1_SIM_SEED="${HUMO_SEMILLA:?con HUMO_RUIDO=1 hace falta HUMO_SEMILLA}"
    export G1_DOOR_HOLD_MAX=70
  fi
  env | grep '^G1_' | sort > "$SAL/$ET.env"
  exec timeout -s INT -k 15 "$TOPE" "$PY" src/g1_sim_adapter.py goto B
) > "$SAL/$ET.out" 2>&1
rc=$?
f=$("$PY" - "$ET" <<'BUSCA'
import json, os, sys
et = sys.argv[1]
c = sorted((x for x in os.listdir("dataset") if x.startswith("2") and x.endswith(("_ours_A.json", "_ours_B.json"))), reverse=True)[:30]
for x in c:
    try:
        if json.load(open(os.path.join("dataset", x))).get("arm") == et:
            print(os.path.join("dataset", x))
            break
    except Exception:
        pass
BUSCA
)
echo "    rc=$rc $(date '+%T') registro=${f:-NINGUNO}" | tee -a "$SAL/RESUMEN.txt"
case $rc in
  0)   ;;
  124) echo "    CORTADA por tiempo con Ctrl+C: mira que haya registro «aborted»" | tee -a "$SAL/RESUMEN.txt" ;;
  137) echo "    MATADA (KILL): sin registro y sin STOP -> corre «humo_gemelo.py quieto» AHORA" | tee -a "$SAL/RESUMEN.txt" ;;
  *)   echo "    acabó con código $rc: mira $SAL/$ET.out" | tee -a "$SAL/RESUMEN.txt" ;;
esac
pgrep -f "[g]1_sim_adapter.py" >/dev/null && echo "    OJO: queda un g1_sim_adapter vivo" | tee -a "$SAL/RESUMEN.txt"
exit $rc
