# Common fixed stack of the G1 WITH THE PRE-ENTRY HOLD (Experiment 2, 18-nov-2026) — SOURCE it:
#
#     cd ~/Documents/g1_pila_parada && source ~/g1env/bin/activate && source tools/pila_parada.sh
#
# Same stack as tools/pila_comun.sh (config/pila_comun_g1.env, untouched). The only addition is the hold at the
# pre-entry point: after aligning, the robot keeps ZERO command until it has been still and aligned for PARADA_S
# seconds, writes the door_frozen marker, and only then crosses. Renxi, «Experiment 2 Context»: «A frozen record is
# valid only when: the robot was stationary at the intended decision point».
#
# Session parameters (plain shell variables, set BEFORE a crossing; they are written to the marks file):
#   PARADA_S    seconds still and aligned before crossing (default 2.0; 0 = no hold, as the approved stack)
#   PARADA_REF  heading reference during align + hold: cam (default) | map | cintas (floor tape lane, prototype)
#   PARADA_TOL  only with cintas: max turn (deg) relative to the lane axis before freezing (default 3.0)
#   PARADA_CARRIL=1  only with cintas: lane mode. Reads the tapes when the door engagement starts (~1.8 m), keeps the
#               lane LINE in the map and walks to the pre-entry point correcting turn and offset on the way.
#   PARADA_CEN  only with cintas: if the lane reading says the robot is further than this (m) from the lane centre,
#               it side-steps towards the centre before freezing (default: off). DEVELOPMENT, prototype.
#   PARADA_D    distance (m) from the door centre to the pre-entry point (default: the stack value, 0.85).
#               DEVELOPMENT ONLY: it moves the decision point, so those records are another condition.
#   PARADA_V, PARADA_YR, PARADA_MAX, PARADA_MAP   optional overrides of the stillness thresholds (m/s, deg/s, s, deg)
#   MARCHA      run (default) | walk

cd ~/Documents/g1_pila_parada || return 1
PILA=$PWD
DIA=$(date +%Y%m%d)
export MARCAS=$HOME/Documents/g1_pila_comun/tasks/marcas_pila_${DIA}.txt   # the same marks file as always
CORTES=$HOME/exp2_g1_enganche/cortes_${DIA}
QUIEN=g1-pila-comun
: "${MARCHA:=run}" "${PARADA_S:=2.0}" "${PARADA_REF:=cam}"
m() { echo "$(date +%T) $*" | tee -a "$MARCAS"; }

_carga_pila() {   # clears every G1_* and loads the stack, then the per-episode variables and the hold
  local v; for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
  while IFS= read -r l; do
    l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"
  done < "$PILA/config/pila_comun_g1.env"
  export G1_SETUP="cup=hand,apron=off,fill=dry,gait=$MARCHA" G1_VCAP="$1" G1_ARM="$2"
  export G1_NOGATE=1   # development starts are NOT at a waypoint; check relocalisation by eye first
  export G1_DOOR_HOLD_S="$PARADA_S" G1_DOOR_HOLD_REF="$PARADA_REF"
  [ -n "$PARADA_V" ] && export G1_DOOR_HOLD_V="$PARADA_V"
  [ -n "$PARADA_YR" ] && export G1_DOOR_HOLD_YR="$PARADA_YR"
  [ -n "$PARADA_MAX" ] && export G1_DOOR_HOLD_MAX="$PARADA_MAX"
  [ -n "$PARADA_MAP" ] && export G1_DOOR_HOLD_MAP="$PARADA_MAP"
  [ -n "$PARADA_TOL" ] && export G1_DOOR_TAPE_TOL="$PARADA_TOL"     # only with PARADA_REF=cintas
  [ -n "$PARADA_D" ] && export G1_DOOR_ENG_D="$PARADA_D"            # m from the door centre to the pre-entry point
  [ -n "$PARADA_CEN" ] && export G1_DOOR_TAPE_CEN="$PARADA_CEN"     # only with cintas: centre in the lane beyond this (m)
  [ "$PARADA_CARRIL" = "1" ] && export G1_DOOR_TAPE_LANE=1         # only with cintas: read early, follow the lane line
  return 0
}
_parada_txt() { echo "parada=${PARADA_S}s ref=$PARADA_REF${PARADA_V:+ v<=$PARADA_V}${PARADA_YR:+ yr<=$PARADA_YR}${PARADA_MAX:+ max=$PARADA_MAX}${PARADA_MAP:+ map<=$PARADA_MAP}${PARADA_TOL:+ tol_cintas<=$PARADA_TOL}${PARADA_D:+ dist=${PARADA_D}m}${PARADA_CEN:+ centra>${PARADA_CEN}m}${PARADA_CARRIL:+ carril=$PARADA_CARRIL}"; }

# cruzar_gemelo <A|B> <vcap> <LABEL> : one crossing in the twin
cruzar_gemelo() {
  [ $# -eq 3 ] || { echo "uso: cruzar_gemelo B 0.30 PAR_g01"; return 1; }
  m "GEMELO $3 -> $1 vcap=$2 $(_parada_txt)"
  ( _carga_pila "$2" "$3"; export G1_ENV=sim; timeout 300 python3 src/g1_sim_adapter.py goto "$1" )
}

# cruzar_real <A|B> <vcap> <LABEL> : one crossing on the robot, with the robot semaphore
cruzar_real() {
  [ $# -eq 3 ] || { echo "uso: cruzar_real B 0.40 G18_par_01"; return 1; }
  m "REAL $3 -> $1 vcap=$2 gait=$MARCHA $(_parada_txt)"
  ( _carga_pila "$2" "$3"
    python3 "$PILA/tools/semaforo_robot.py" toma --quien $QUIEN --motivo "$3" || exit $?
    trap 'python3 '"$PILA"'/tools/semaforo_robot.py suelta --quien '"$QUIEN"' >/dev/null 2>&1' EXIT INT TERM
    env | grep '^G1_' | sort | sed 's/^/   /'
    python3 src/g1_goto.py gotoviz "$1" )
}

# luz "<text>" : the lighting condition, said by the operator, at the moment
luz() { [ $# -ge 1 ] || { echo 'uso: luz "encendidas en todas las salas"'; return 1; }; m "LUCES $*"; }

# contacto <LABEL> <count> <none|light|heavy> "<where>" : the operator's label, at the moment
contacto() {
  [ $# -ge 3 ] || { echo 'uso: contacto G18_par_01 2 light "mano dcha, marco dcho"'; return 1; }
  m "CONTACTO $1 . n $2 . nivel $3 . ${4:-}"
}

# parada : what the hold did in the LAST crossing (read-only). Did the robot settle? how long? how noisy?
parada() { python3 - "$PILA" <<'PY'
import glob, json, math, os, sys
pila = sys.argv[1]
fs = sorted(g for g in glob.glob(os.path.join(pila, "dataset", "2*_ours_[AB].json")))
if not fs:
    sys.exit("no hay travesias en dataset/")
f = fs[-1]; d = json.load(open(f)); S = d.get("samples") or []; ev = d.get("events") or []
print(os.path.basename(f), d.get("arm"), d.get("result"), "%.0fs" % (d.get("duration_s") or 0))
fz = [e for e in ev if e.get("kind") == "door_frozen"]
H = [i for i, s in enumerate(S) if str(s.get("phase")) in ("ENG-ALH", "ENG-ALF")]
re_ = sum(1 for i in range(1, len(S)) if str(S[i].get("phase")) == "ENG-RE" and str(S[i - 1].get("phase")) != "ENG-RE")
V, W = [], []
for i in H:
    if i and str(S[i - 1].get("phase")) in ("ENG-ALH", "ENG-ALF", "ENG-AL."):
        dt = S[i]["t"] - S[i - 1]["t"]
        if dt > 1e-3:
            V.append(math.hypot(S[i]["x"] - S[i - 1]["x"], S[i]["y"] - S[i - 1]["y"]) / dt)
            W.append(abs((S[i]["yaw"] - S[i - 1]["yaw"] + 180.0) % 360.0 - 180.0) / dt)
def p(L, q):
    L = sorted(L); return L[min(len(L) - 1, int(q * len(L)))] if L else float("nan")
print("  tics en parada: %d   vueltas a alinear (ENG-RE): %d" % (len(H), re_))
if V:
    print("  movimiento aparente durante la parada: v mediana %.3f p95 %.3f max %.3f m/s | giro mediana %.1f p95 %.1f max %.1f deg/s"
          % (p(V, .5), p(V, .95), max(V), p(W, .5), p(W, .95), max(W)))
if fz:
    for e in fz:
        print("  CONGELADO t=%.1fs quieto=%ss espera=%ss rumbo=%s rumbo_mapa=%s ref=%s camara_gobierna=%s (umbrales v<=%s yr<=%s)"
              % (e.get("t", float("nan")), e.get("quieto_s"), e.get("espera_s"), e.get("he"), e.get("he_mapa"),
                 e.get("ref"), e.get("camara_gobierna"), e.get("umbral_v"), e.get("umbral_yr")))
        if e.get("cintas_lecturas") or e.get("cintas_sin_ver"):
            print("  CINTAS giro=%s lateral=%s m lecturas=%s sin_ver=%s tol=%s" % (e.get("cintas_giro"), e.get("cintas_lateral"),
                  e.get("cintas_lecturas"), e.get("cintas_sin_ver"), e.get("tol_deg")) + " centrados=%s" % e.get("cintas_centrados"))
else:
    print("  SIN door_frozen: el robot no llego a quedar congelado en esta travesia")
log = os.path.join(pila, "goto.log")
if os.path.exists(log):
    with open(log, errors="replace") as fh:
        L = fh.readlines()
    k = max((i for i, l in enumerate(L) if l.startswith("=== RUN")), default=0)
    for l in L[k:]:
        if "HOLD timeout" in l or "ALIGN timeout" in l or "DOOR-ENG frozen" in l or "DOOR-TAPE" in l or l.startswith("REACHED"):
            print("  log:", l.rstrip()[:200])
PY
}

# corta <PAR> <INTENTADAS> : aligned cut of the LAST crossing + count of the day (read-only on the recording).
#   PAR e.g. A_a_B_nominal, B_a_A_luz_reducida. It does not wait: run it once the crossing has finished.
corta() {
  [ $# -eq 2 ] || { echo "uso: corta A_a_B_nominal 3"; return 1; }
  pgrep -f "g1_goto.py gotoviz" >/dev/null && { echo "la travesia sigue en marcha: espera a que acabe"; return 1; }
  local f a ex=""
  f=$(ls -t "$PILA"/dataset/2*_ours_?.json | head -1)
  a=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('arm'))" "$f")
  [ "$PARADA_S" != "0" ] && ex="--exige-parada"
  echo "$f -> $CORTES/$a"
  python3 ~/exp2_g1_enganche/corte_alineado_g1.py "$f" --salida "$CORTES/$a" --contexto g1_physical --par "$1" $ex
  python3 ~/exp2_g1_enganche/corte_alineado_g1.py --lote "$CORTES" --intentadas "$2" | tail -1
}

# comprueba : did the last leg run the common stack? (no META, no aggressive, no escape, no auto-retreat)
comprueba() { python3 - "$PILA" <<'PY'
import glob, json, os, sys
f = sorted(g for g in glob.glob(os.path.join(sys.argv[1], "dataset", "*_ours_[AB].json")) if "_col" not in g and "_end" not in g)[-1]
d = json.load(open(f)); ev = [e.get("kind") for e in d.get("events") or []]
prohib = [k for k in ev if k and (k.startswith("meta2") or k.startswith("meta_state") or k in ("aggressive_on", "escape", "retreat"))]
print(f.split("/")[-1], d.get("arm"), d.get("result"), "%.0fs" % (d.get("duration_s") or 0))
print("  eventos:", sorted(set(ev)))
print("  PILA COMUN:", "OK" if not prohib else "NO -> %s" % sorted(set(prohib)))
PY
}

echo "Pila comun del G1 CON PARADA cargada desde $PILA (rama $(git -C "$PILA" branch --show-current), $(git -C "$PILA" log -1 --format=%h))"
echo "  $(_parada_txt)   marcas: $MARCAS"
echo "  luz \"...\"  |  cruzar_real B 0.40 G18_par_01  |  parada  |  contacto G18_par_01 2 light \"donde\"  |  corta A_a_B_nominal 1  |  comprueba"
