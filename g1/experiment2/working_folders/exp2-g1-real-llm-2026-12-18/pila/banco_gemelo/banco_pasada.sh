#!/bin/bash
# BANCO DEL PARCHE EN EL GEMELO · UNA pasada de todos los casos, en orden (PLAN_BANCO.md). Sólo simulación, sin modelos.
# Se corre en la máquina del gemelo dentro de un tmux propio, con el gemelo YA arrancado y /odom contestando.
# Cada caso: robot al punto A (salvo donde se dice), travesía en PRIMER plano y, si hace falta, un «actor» en segundo plano
# que hace lo que haría la persona (decidir, cortar, mover). No arregla nada: apunta y sigue con el caso siguiente.
#   uso: bash banco_pasada.sh [caso ...]      sin argumentos = todos; con argumentos = sólo esos (segunda pasada declarada)
set -o pipefail
B=$HOME/exp2_g1_banco_parche; SAL=$B/salidas; PILA=$HOME/Documents/g1_pila_parada
export BANCO_SAL=$SAL HUMO_SAL=$SAL
export BANCO_SHA_RUNNER=${BANCO_SHA_RUNNER:?falta BANCO_SHA_RUNNER}
SUF=${BANCO_SUFIJO:-}                       # sufijo de etiqueta para una repetición o una segunda pasada (p. ej. _R, _P2)
A=(0.99 0.57 -120.3)                        # punto A del gemelo (donde nace el robot; PLAN_HUMO_GEMELO.md §3)
OTRO=(-4.254 1.604 135.0)                   # 0,50 m al otro lado del plano del vano, sobre el eje de la pila (centro -3.90, 1.25; eje 135°)
TGT="-2.55,0.636,135.0"                     # objetivo del banco: sobre la recta A -> punto previo de la pila, 0,75 m antes de él
CORTA=20; LARGA=90                          # esperas del BANCO (s), no del experimento
mkdir -p "$SAL"
h() { /usr/bin/python3 "$B/humo_gemelo.py" "$@"; }
log() { echo "$(date '+%F %T') $*" | tee -a "$SAL/PASADA.txt"; }
vivos() { pgrep -u "$USER" -f "[g]1_sim_adapter.py" | wc -l; }
pid_pila() { pgrep -u "$USER" -f "^/usr/bin/python3 src_decide/g1_sim_adapter.py goto B" | head -1; }
a_A() { h pon --x "${A[0]}" --y "${A[1]}" --yaw "${A[2]}" > "$SAL/$1.pon.txt" 2>&1; log "  pon A rc=$? $(tail -1 "$SAL/$1.pon.txt" | cut -c1-160)"; }
lee() { h lee --n 5 > "$SAL/$1.$2.txt" 2>&1; }           # lee ETIQUETA antes|despues|despues2
espera_fichero() { local i=0; while [ ! -f "$1" ] && [ "$i" -lt $(( $2 * 2 )) ]; do sleep 0.5; i=$((i+1)); done; [ -f "$1" ]; }
registro() {   # copia a salidas/registros/ el registro de la pila con esa etiqueta (arm), si lo hay
  mkdir -p "$SAL/registros"
  /usr/bin/python3 - "$PILA/dataset" "$1" "$SAL/registros" <<'PYEOF'
import json, os, shutil, sys
ds, et, dst = sys.argv[1:4]
c = sorted((x for x in os.listdir(ds) if x.startswith("2") and x.endswith(("_ours_A.json", "_ours_B.json"))), reverse=True)[:40]
for x in c:
    try:
        if json.load(open(os.path.join(ds, x))).get("arm") == et:
            shutil.copy2(os.path.join(ds, x), os.path.join(dst, et + ".json")); print("registro", x); break
    except Exception:
        pass
else:
    print("registro NINGUNO")
PYEOF
}
fin_caso() { local et=$1 rc=$2; lee "$et" despues; sleep 5; lee "$et" despues2
  log "  fin $et rc=$rc · $(registro "$et") · vivos tras el caso: $(vivos) · canal: $(ls "$SAL/canal/$et" 2>/dev/null | tr '\n' ' ')"; }
actor_decide() {   # actor_decide ETIQUETA orden...   (cada orden 6 s después de la anterior; «mira» antes y al final)
  local et=$1; shift
  espera_fichero "$SAL/canal/$et/estado.json" 180 || { log "  actor: no apareció estado.json"; return; }
  for q in "$@"; do
    sleep 6; { echo "--- $(date +%T) mira antes de $q"; bash "$B/banco_decide.sh" "$et" mira; } >> "$SAL/$et.actor.txt" 2>&1
    log "  actor: $q"; { echo "--- $(date +%T) $q"; bash "$B/banco_decide.sh" "$et" "$q"; } >> "$SAL/$et.actor.txt" 2>&1
  done
  sleep 6; { echo "--- $(date +%T) mira final"; bash "$B/banco_decide.sh" "$et" mira; } >> "$SAL/$et.actor.txt" 2>&1
}
actor_senal() {    # actor_senal ETIQUETA HUP|TERM espera|cruce
  local et=$1 s=$2 cuando=$3 p
  espera_fichero "$SAL/canal/$et/estado.json" 180 || { log "  actor: no apareció estado.json"; return; }
  sleep 5
  if [ "$cuando" = "cruce" ]; then
    { echo "--- $(date +%T) cross"; bash "$B/banco_decide.sh" "$et" cross; } >> "$SAL/$et.actor.txt" 2>&1
    espera_fichero "$SAL/canal/$et/acuse.json" 30 || { log "  actor: no apareció acuse.json tras cross"; return; }
    sleep 4
  fi
  p=$(pid_pila); [ -n "$p" ] || { log "  actor: no encuentro el proceso de la pila"; return; }
  { echo "--- $(date +%T) justo antes de la señal"; h lee --n 2; } >> "$SAL/$et.actor.txt" 2>&1
  kill -s "$s" "$p"; log "  actor: SIG$s al proceso $p ($cuando) rc=$?"
  { echo "--- $(date +%T) tras la señal"; h lee --n 5; sleep 3; echo "--- $(date +%T) 3 s después"; h lee --n 5; } >> "$SAL/$et.actor.txt" 2>&1
}
actor_plano() {    # mueve el robot al otro lado del plano del vano mientras la pila espera (misma orden que «pon», sin mandar cero)
  local et=$1 z
  espera_fichero "$SAL/canal/$et/estado.json" 180 || { log "  actor: no apareció estado.json"; return; }
  sleep 5
  z=$(h lee --n 1 | head -1 | sed -E 's/.* z ([-+0-9.]+) .*/\1/')
  { echo "--- $(date +%T) antes de mover (z=$z)"; h lee --n 2
    docker exec g1sim gz model --world-name=lab --model-name=g1 "--pose-x=${OTRO[0]}" "--pose-y=${OTRO[1]}" "--pose-z=$z" --pose-R=0 --pose-P=0 \
      "--pose-Y=$(/usr/bin/python3 -c "import math;print('%.5f' % math.radians(${OTRO[2]}))")"; echo "gz model rc=$?"
    sleep 1; echo "--- $(date +%T) tras mover"; h lee --n 5; } >> "$SAL/$et.actor.txt" 2>&1
  log "  actor: robot movido al otro lado del plano"
}
quiere() { [ ${#CASOS[@]} -eq 0 ] && return 0; local c; for c in "${CASOS[@]}"; do [ "$c" = "$1" ] && return 0; done; return 1; }
CASOS=("$@")
log "=== PASADA sufijo='$SUF' casos='${CASOS[*]:-todos}' runner=${BANCO_SHA_RUNNER:0:12} guion=$(sha256sum "$0" | cut -c1-12)"
h lee --n 1 > /dev/null 2>&1 || { log "PARAR: /odom no contesta"; exit 9; }

if quiere a; then
  ET=BANCO_a0_REF$SUF; log "CASO a0 · referencia: runner SIN parchear (humo_travesia.sh del 30-nov, rutina encendida)"
  a_A "$ET"; lee "$ET" antes; bash "$B/humo_travesia.sh" "$ET" 150; fin_caso "$ET" $?
  ET=BANCO_a1_SIN$SUF; log "CASO a1 · runner parcheado SIN ninguna variable nueva"
  a_A "$ET"; lee "$ET" antes; BANCO_SIN_DECIDE=1 bash "$B/banco_travesia.sh" "$ET" 150; fin_caso "$ET" $?
fi
if quiere b; then
  ET=BANCO_b_SINRUTINA$SUF; log "CASO b · G1_DOOR_DECIDE con la rutina de puerta apagada: tiene que negarse"
  a_A "$ET"; lee "$ET" antes; BANCO_ESPERA_S=$CORTA BANCO_ENGAGE=0 bash "$B/banco_travesia.sh" "$ET" 60; fin_caso "$ET" $?
fi
if quiere c; then
  ET=BANCO_c_CINTAS$SUF; log "CASO c · objetivo con la referencia por cintas: tiene que negarse"
  a_A "$ET"; lee "$ET" antes; BANCO_ESPERA_S=$CORTA BANCO_REF=cintas BANCO_TARGET=$TGT bash "$B/banco_travesia.sh" "$ET" 60; fin_caso "$ET" $?
fi
if quiere d; then
  ET=BANCO_d_TIEMPO$SUF; log "CASO d · espera corta ($CORTA s) sin decisión: aborta por tiempo"
  a_A "$ET"; lee "$ET" antes; actor_decide "$ET" & BANCO_ESPERA_S=$CORTA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere e; then
  ET=BANCO_e_CROSS$SUF; log "CASO e · «cross» con el id de la parada: cruza"
  a_A "$ET"; lee "$ET" antes; actor_decide "$ET" cross & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere fg; then
  ET=BANCO_fg_IDS$SUF; log "CASO f+g · «cross» con id de OTRA parada, luego SIN id (no cruza con ninguno), luego acción desconocida (acaba sin cruzar)"
  a_A "$ET"; lee "$ET" antes; actor_decide "$ET" cross_otra_id cross_sin_id rara & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere h; then
  ET=BANCO_h_ABORT$SUF; log "CASO h · «abort»: no cruza"
  a_A "$ET"; lee "$ET" antes; actor_decide "$ET" abort & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
  # el caso i va SIEMPRE detrás del h: sale de donde el h dejó parado al robot (como un «Target» tras una parada)
  ET=BANCO_i_OBJETIVO$SUF; log "CASO i · objetivo alcanzable DESDE la parada anterior (sin volver a A): va, espera, y con «cross» cruza"
  lee "$ET" antes; actor_decide "$ET" cross & BANCO_ESPERA_S=$LARGA BANCO_TARGET=$TGT bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere j; then
  ET=BANCO_j1_HUP$SUF; log "CASO j1 · SIGHUP durante la espera"
  a_A "$ET"; lee "$ET" antes; actor_senal "$ET" HUP espera & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
  ET=BANCO_j2_TERM$SUF; log "CASO j2 · SIGTERM durante la espera"
  a_A "$ET"; lee "$ET" antes; actor_senal "$ET" TERM espera & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere k; then
  ET=BANCO_k_TERMCRUCE$SUF; log "CASO k · SIGTERM durante el cruce (4 s después del acuse de «cross»)"
  a_A "$ET"; lee "$ET" antes; actor_senal "$ET" TERM cruce & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
if quiere l; then
  ET=BANCO_l_PLANO$SUF; log "CASO l · freno del plano: durante la espera el robot aparece al otro lado del plano del vano"
  a_A "$ET"; lee "$ET" antes; actor_plano "$ET" & BANCO_ESPERA_S=$LARGA bash "$B/banco_travesia.sh" "$ET" 240; rc=$?; wait; fin_caso "$ET" $rc
fi
h quieto >> "$SAL/PASADA.txt" 2>&1
log "=== FIN de la pasada · vivos: $(vivos)"
