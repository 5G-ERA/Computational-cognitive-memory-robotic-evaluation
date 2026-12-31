# Common fixed stack of the G1 (Experiment 2, v5.4) — SOURCE it from the ccm/pila-comun worktree:
#
#     cd ~/Documents/g1_pila_comun && source tools/pila_comun.sh
#
# The stack is config/pila_comun_g1.env, identical for C1, C2 and C3. Development episodes run it as a
# baseline that always attempts the crossing (like Nav2 on the Summit). Choosing to cross = giving a goal on
# the other side of the door; that choice is what the conditions will make later, not the stack.

cd ~/Documents/g1_pila_comun || return 1
PILA=$PWD
DIA=$(date +%Y%m%d)
export MARCAS=$PILA/tasks/marcas_pila_${DIA}.txt
QUIEN=g1-pila-comun
: "${MARCHA:=run}"
m() { echo "$(date +%T) $*" | tee -a "$MARCAS"; }

_carga_pila() {   # clears every G1_* and loads the stack, then the per-episode variables
  local v; for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
  while IFS= read -r l; do
    l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"
  done < "$PILA/config/pila_comun_g1.env"
  export G1_SETUP="cup=hand,apron=off,fill=dry,gait=$MARCHA" G1_VCAP="$1" G1_ARM="$2"
  export G1_NOGATE=1   # development starts are NOT at a waypoint; check relocalisation by eye first
}

# cruzar_gemelo <A|B> <vcap> <LABEL> : one development crossing in the twin
cruzar_gemelo() {
  [ $# -eq 3 ] || { echo "uso: cruzar_gemelo B 0.30 DEV_g01"; return 1; }
  m "GEMELO $3 -> $1 vcap=$2"
  ( _carga_pila "$2" "$3"; export G1_ENV=sim; timeout 300 python3 src/g1_sim_adapter.py goto "$1" )
}

# cruzar_real <A|B> <vcap> <LABEL> : one development crossing on the robot, with the robot semaphore
cruzar_real() {
  [ $# -eq 3 ] || { echo "uso: cruzar_real B 0.30 DEV_r01"; return 1; }
  m "REAL $3 -> $1 vcap=$2 gait=$MARCHA"
  ( _carga_pila "$2" "$3"
    python3 "$PILA/tools/semaforo_robot.py" toma --quien $QUIEN --motivo "$3" || exit $?
    trap 'python3 '"$PILA"'/tools/semaforo_robot.py suelta --quien '"$QUIEN"' >/dev/null 2>&1' EXIT INT TERM
    env | grep '^G1_' | sort | sed 's/^/   /'
    python3 src/g1_goto.py gotoviz "$1" )
}

# contacto <LABEL> <count> <none|light|heavy> "<where>" : the operator's label, at the moment
contacto() {
  [ $# -ge 3 ] || { echo 'uso: contacto DEV_r01 2 light "mano dcha, marco dcho"'; return 1; }
  m "CONTACTO $1 . n $2 . nivel $3 . ${4:-}"
}

# comprueba : did the last leg run the common stack? (no META, no aggressive, no escape, no auto-retreat)
comprueba() { python3 - <<'PY'
import glob, json
f = sorted(g for g in glob.glob("dataset/*_ours_[AB].json") if "_col" not in g and "_end" not in g)[-1]
d = json.load(open(f)); ev = [e.get("kind") for e in d.get("events") or []]
prohib = [k for k in ev if k and (k.startswith("meta2") or k.startswith("meta_state") or k in ("aggressive_on", "escape", "retreat"))]
print(f.split("/")[-1], d.get("arm"), d.get("result"), "%.0fs" % (d.get("duration_s") or 0))
print("  eventos:", sorted(set(ev)))
print("  PILA COMUN:", "OK" if not prohib else "NO -> %s" % sorted(set(prohib)))
PY
}

echo "Pila comun del G1 cargada desde $PILA (rama $(git -C "$PILA" branch --show-current), $(git -C "$PILA" log -1 --format=%h))"
echo "  cruzar_gemelo B 0.30 DEV_g01   |   cruzar_real B 0.30 DEV_r01   |   contacto DEV_r01 2 light \"donde\"   |   comprueba"
