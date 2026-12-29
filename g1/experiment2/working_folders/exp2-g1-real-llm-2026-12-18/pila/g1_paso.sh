#!/bin/bash
# G1 real, model in the loop: ONE order per step.   DRAFT of 18 Dec 2026 - NOT deployed on gpuedge, NEVER run on the robot.
# A PERSON launches every order. The Mac driver (episodio_g1_llm.py) only writes the order text; it never opens ssh.
#
#   bash g1_paso.sh arranca LABEL                 robot at A -> walks to the stack's own stop, aligns, STOPS and WAITS for the decision
#   bash g1_paso.sh arranca LABEL X Y YAW         same, but walks to the target (map x, y in m; yaw in degrees) and WAITS there
#   bash g1_paso.sh decide  LABEL ID cross        the waiting run CROSSES            (asks ENTER; Natan at the stop)
#   bash g1_paso.sh decide  LABEL ID abort        the waiting run ENDS, no crossing  (nothing moves)
#   bash g1_paso.sh mira    LABEL                 read-only: is it waiting? for how long?
#   SECO=1 bash g1_paso.sh arranca LABEL ...      dry: prints what it would do; the robot does not move
#
# Needs (set by the people, NO defaults here; the session file sesion_llm.env next to this script):
#   ESPERA_DECISION_S   seconds the robot waits, standing, for the decision (G1_DOOR_DECIDE_MAX)
#   VCAP                speed ceiling            MARCHA   gait
#   SHA_PARCHEADO       sha256 of src_decide/g1_goto.py (the patched runner), as approved
#   optional: TOL_OBJETIVO_M (G1_DOOR_TARGET_TOL), PARADA_S / PARADA_REF (the hold; pila_parada.sh has its defaults)
# The stack itself is NOT changed: src/g1_goto.py stays as in commit d880bab. The patched runner is a SEPARATE file,
# $PILA/src_decide/g1_goto.py, and the new branches only run because this script exports G1_DOOR_DECIDE.
set -u
ORD=${1:-}; LABEL=${2:-}
[ -n "$ORD" ] && [ -n "$LABEL" ] || { sed -n 2,11p "$0"; exit 2; }
case "$LABEL" in *[!A-Za-z0-9_]*) echo "STOP: LABEL only letters, digits and _"; exit 2;; esac
AQUI=$(cd "$(dirname "$0")" && pwd); PILA=$HOME/Documents/g1_pila_parada
CANAL=$AQUI/canal/$LABEL; RES=$AQUI/RUNS_G1_LLM.tsv
[ -f "$AQUI/sesion_llm.env" ] || { echo "STOP: $AQUI/sesion_llm.env is missing (the values the people approved)."; exit 3; }
# shellcheck disable=SC1091
. "$AQUI/sesion_llm.env"
for v in ESPERA_DECISION_S VCAP MARCHA SHA_PARCHEADO; do [ -n "${!v:-}" ] || { echo "STOP: $v is not set in sesion_llm.env"; exit 3; }; done
python3 -c 'import math,sys; v=float(sys.argv[1]); sys.exit(0 if math.isfinite(v) and v>0 else 1)' "$ESPERA_DECISION_S" 2>/dev/null \
  || { echo "STOP: ESPERA_DECISION_S must be a finite number > 0 (it is '$ESPERA_DECISION_S')."; exit 3; }

aun_espera() {   # aun_espera ID : 0 only if THIS stop is still waiting for its answer (checked again right before writing)
  [ -f "$CANAL/acuse.json" ] && { echo "STOP: this stop already has its answer (acuse.json). Nothing sent."; return 3; }
  pgrep -f "[s]rc_decide/g1_goto.py" >/dev/null || { echo "STOP: no run is alive: the wait is over. Nothing sent. Tell the driver 'no'."; return 3; }
  python3 - "$CANAL" "$1" <<'PY' || { echo "STOP: the stop is not $1 any more, or its wait is over. Nothing sent. Tell the driver 'no'."; return 3; }
import json, math, os, sys
canal, ident = sys.argv[1], sys.argv[2]
if json.load(open(os.path.join(canal, "estado.json"))).get("id") != ident:
    sys.exit(1)
lat = os.path.join(canal, "latido.json")
if os.path.exists(lat):                       # the robot's own count of its wait: no answer is sent once it has run out
    d = json.load(open(lat))
    if d.get("id") != ident or not (math.isfinite(float(d["espera_s"])) and float(d["espera_s"]) < float(d["max_s"])):
        sys.exit(1)
PY
  return 0
}

escribe_json() {   # escribe_json FILE 'python dict literal args...' : atomic (tmp + rename)
  python3 - "$@" <<'PY'
import json, os, sys, time
ruta, ident, accion = sys.argv[1], sys.argv[2], sys.argv[3]
tmp = ruta + ".%d.tmp" % os.getpid()
with open(tmp, "w") as f:
    json.dump({"id": ident, "accion": accion, "motivo": "people order (g1_paso.sh)", "t_pared": time.time()}, f)
    f.flush(); os.fsync(f.fileno())
os.replace(tmp, ruta)
PY
}

case "$ORD" in
mira)
  for n in estado.json latido.json acuse.json fin.json; do [ -f "$CANAL/$n" ] && echo "  $n  $(date -r "$CANAL/$n" +%T)" || echo "  $n  -"; done
  [ -f "$CANAL/latido.json" ] && python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("  waiting %.0f s of %.0f s" % (d["espera_s"], d["max_s"]))' "$CANAL/latido.json"
  pgrep -f "[s]rc_decide/g1_goto.py" >/dev/null && echo "  a run is ALIVE" || echo "  no run alive"
  exit 0;;

decide)
  ID=${3:-}; ACC=${4:-}
  case "$ACC" in cross|abort) ;; *) echo "STOP: decide LABEL ID cross|abort"; exit 2;; esac
  [ -f "$CANAL/estado.json" ] || { echo "STOP: no run of $LABEL is waiting (no estado.json)."; exit 3; }
  [ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("id"))' "$CANAL/estado.json")" = "$ID" ] || { echo "STOP: the waiting stop is not $ID."; exit 3; }
  aun_espera "$ID" || exit 3
  if [ "$ACC" = "cross" ]; then
    [ -t 0 ] || { echo "STOP: 'cross' needs a person at a terminal (ssh -t). Nothing sent."; exit 3; }
    echo "Door fully open, nobody in the doorway, Natan AT the stop."
    # keys pressed BEFORE this question do not count: the terminal's pending input is thrown away, then the ENTER is asked
    python3 -c 'import termios; termios.tcflush(0, termios.TCIFLUSH)' || { echo "STOP: could not clear the pending keys. Nothing sent."; exit 3; }
    read -r -p "Press ENTER: the robot CROSSES.  (Ctrl+C = do not cross) " _ || { echo; echo "STOP: no ENTER (input closed). Nothing sent."; exit 3; }
    aun_espera "$ID" || exit 3                 # the wait may have ended while the question was on the screen
  fi
  escribe_json "$CANAL/decision.json" "$ID" "$ACC" || { echo "STOP: the decision could NOT be written."; exit 3; }
  echo "  decision '$ACC' written for $ID  ($(date +%T))"
  exit 0;;

arranca) ;;
*) sed -n 2,11p "$0"; exit 2;;
esac

# ---------------------------------------------------------------- arranca
TX=${3:-}; TY=${4:-}; TYAW=${5:-}
if [ -n "$TX" ]; then [ -n "$TY" ] && [ -n "$TYAW" ] || { echo "STOP: a target needs X Y YAW"; exit 2; }; fi
[ "$(git -C "$PILA" log -1 --format=%h)" = "d880bab" ] || { echo "STOP: the stack is not at commit d880bab. Tell Adrian."; exit 3; }
git -C "$PILA" diff --quiet HEAD -- src config tools || { echo "STOP: src/config/tools differ from the commit. Tell Adrian."; exit 3; }
[ -f "$PILA/src_decide/g1_goto.py" ] || { echo "STOP: the patched runner src_decide/g1_goto.py is not installed."; exit 3; }
[ "$(sha256sum "$PILA/src_decide/g1_goto.py" | cut -d' ' -f1)" = "$SHA_PARCHEADO" ] || { echo "STOP: src_decide/g1_goto.py is not the approved file."; exit 3; }
pgrep -f "[g]1_goto.py" >/dev/null && { echo "STOP: a G1 run is still going. Wait for it to end."; exit 3; }
[ -e "$CANAL" ] && { echo "STOP: $LABEL was already used (its channel folder exists). A label is never reused."; exit 3; }
unset PARADA_TOL PARADA_CARRIL PARADA_CEN PARADA_D PARADA_V PARADA_YR PARADA_MAX PARADA_MAP
export MARCHA
source "$PILA/tools/pila_parada.sh" || { echo "STOP: could not load the stack."; exit 3; }
echo; echo ">>> $LABEL  ->  ${TX:+target $TX $TY $TYAW, then }WAIT for the decision up to $ESPERA_DECISION_S s   (speed ceiling $VCAP, gait $MARCHA, $(_parada_txt))"
entorno() {   # the stack's own loader, then ONLY the new variables
  _carga_pila "$VCAP" "$LABEL"
  export G1_DOOR_DECIDE="$CANAL" G1_DOOR_DECIDE_MAX="$ESPERA_DECISION_S"
  [ -n "$TX" ] && export G1_DOOR_TARGET="$TX,$TY,$TYAW"
  [ -n "$TX" ] && [ -n "${TOL_OBJETIVO_M:-}" ] && export G1_DOOR_TARGET_TOL="$TOL_OBJETIVO_M"
  export PYTHONPATH="$PILA/src${PYTHONPATH:+:$PYTHONPATH}"          # src_decide/g1_goto.py imports the stack's own modules
}
if [ "${SECO:-0}" = "1" ]; then
  echo "DRY: would check the chain, ask lights and battery, take the command channel, wait for ENTER, and run src_decide/g1_goto.py gotoviz B with:"
  ( entorno; env | grep '^G1_' | sort | sed -E 's/(G1_PERC=).*/\1(set)/' | tr '\n' ' '; echo )
  exit 0
fi
echo "--- chain check (read-only)"; CHK=$(python3 "$PILA/tools/listo.py" 2>&1); echo "$CHK"
FALTA=$(echo "$CHK" | sed -n 's/^>>> NO listo. Falta: //p' | tr -d ' ')
case "$CHK" in *">>> LISTO"*) ;; *)
  DURO=$(echo "$FALTA" | tr ',' '\n' | grep -v -x -e pose -e nube | tr '\n' ' ')
  if [ -z "$FALTA" ] || [ -n "${DURO// /}" ]; then echo; echo "STOP: the chain is not ready (${DURO:-see the error above})."; exit 4; fi
  echo "NOTE: the check says '$FALTA' is missing; as on 17 Dec the laser cloud comes once the run starts. Look at the POSE line.";;
esac
read -r -p "Lights ON in BOTH rooms? (y/n) " L; [ "$L" = "y" ] || { echo "STOP: turn the lights on in both rooms first."; exit 4; }
luz "encendidas en todas las salas ($LABEL, dicho por el operador)"
read -r -p "Battery level now (as the app shows it): " BAT; m "BATERIA $LABEL $BAT"
echo "Robot ${TX:+where the last stop left it}${TX:-at A, relocalised in the app}. Door fully open, nobody in the doorway. Natan at the stop."
# The command channel is taken BEFORE the run starts (rule: never connect to the app page while a run is alive).
echo "--- command channel"
ENG=$(cd "$HOME/exp2_g1_enganche" && timeout 30 python3 engancha_canal.py mira 2>&1 | grep '^antes:')
case "$ENG" in
  *"'enganchado': True"*) echo "  the station already has the app's command channel";;
  *) echo "  taking the app's command channel (sticks at zero, the robot does not move)"
     R=$(cd "$HOME/exp2_g1_enganche" && timeout 30 python3 engancha_canal.py engancha 2>&1 | grep -e '^engancha:' -e '^despues:'); echo "$R" | sed 's/^/  /'
     case "$R" in *"'ok': True"*"'enganchado': True"*) echo "  channel taken";; *) echo "STOP: could not take the command channel."; exit 4;; esac;;
esac
read -r -p "Press ENTER to start: the robot WALKS ${TX:+to the target}${TX:-to its stop before the door} and WAITS there.  (Ctrl+C = cancel) " _
mkdir -p "$CANAL"; T0=$(date +%T); T0E=$(date +%s)
# A dropped ssh (SIGHUP) or a kill (SIGTERM) must not end this wrapper before the run has stopped and fin.json is written:
# the runner handles both itself (clean STOP + acuse.json); this shell just waits for it and goes on.
trap ':' HUP TERM
( entorno
  python3 "$PILA/tools/semaforo_robot.py" toma --quien g1-pila-comun --motivo "$LABEL" || exit $?
  trap 'python3 '"$PILA"'/tools/semaforo_robot.py suelta --quien g1-pila-comun >/dev/null 2>&1' EXIT INT TERM HUP
  cd "$PILA" && python3 src_decide/g1_goto.py gotoviz B ); RC=$?
echo; echo "--- after the run"; comprueba; parada
# the run file of this label -> a fixed name in the channel folder, with what this wrapper knows
python3 - "$PILA/dataset" "$LABEL" "$CANAL" "$RC" "$SHA_PARCHEADO" "$BAT" "$T0E" <<'PY'
import glob, hashlib, json, os, shutil, sys, time
ds, label, canal, rc, sha_p, bat, t0e = sys.argv[1:8]
# The run file is found by its LABEL (a label is never reused), among the files written since this run started.
# Not by today's date: a run that starts before midnight and ends after it has yesterday's date in its name.
r, varios = None, 0
for f in sorted(glob.glob(os.path.join(ds, "*_ours_?.json"))):
    try:
        if os.path.getmtime(f) >= float(t0e) and json.load(open(f)).get("arm") == label: r = f; varios += 1
    except Exception: pass
fin = {"label": label, "exit_code": int(rc), "run_file": os.path.basename(r) if r else None, "runner_sha256": sha_p, "battery": bat,
       "run_files_with_this_label": varios, "t_pared": time.time()}
if r:
    shutil.copyfile(r, os.path.join(canal, "run.json"))
    fin["run_sha256"] = hashlib.sha256(open(r, "rb").read()).hexdigest()
json.dump(fin, open(os.path.join(canal, "fin.json"), "w"))
print("  %s: run file %s" % (label, fin["run_file"] or "NONE WRITTEN"))
PY
[ -f "$RES" ] || printf 'label\tstart\ttarget\tbattery\texit_code\n' > "$RES"
printf '%s\t%s\t%s\t%s\t%s\n' "$LABEL" "$T0" "${TX:+$TX,$TY,$TYAW}" "$BAT" "$RC" >> "$RES"
