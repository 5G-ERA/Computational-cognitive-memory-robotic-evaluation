#!/bin/bash
# Gate check for the real session of 17 Dec 2026. Reads ONE recorded state against Kimi's and Opus's releases.
# No model, no robot command, nothing sent anywhere: it only copies one record from the lab machine and reads it here.
#   gate_check.sh summit T20            (today's run T20; another day: DIA=20261123 gate_check.sh summit T17)
#   gate_check.sh g1 20261217_101500_ours_B.json
#   gate_check.sh summit|g1 /local/path/to/file      (a file already on this Mac)
set -u
AQUI=$(cd "$(dirname "$0")" && pwd); ROBOT=${1:-}; QUE=${2:-}; DIA=${DIA:-$(date +%Y%m%d)}; HOST=${LAB_HOST:-gpuedge}
case "$ROBOT" in summit|g1) ;; *) sed -n 2,7p "$0"; exit 2;; esac
[ -n "$QUE" ] || { sed -n 2,7p "$0"; exit 2; }
if [ -f "$QUE" ]; then F=$QUE
elif [ "$ROBOT" = summit ]; then
  case "$QUE" in T[0-9]*) ;; *) echo "summit: give the run id, like T20"; exit 2;; esac
  F=$AQUI/registros/summit/sombra_$DIA/$QUE/salidas/registro.jsonl; mkdir -p "$(dirname "$F")"
  scp -q -o ConnectTimeout=8 -o BatchMode=yes "$HOST:/home/ros/summit_sesiones/sombra/sombra_$DIA/$QUE/salidas/registro.jsonl" "$F" \
    || { echo ">>> could not copy the record of $QUE (sombra_$DIA) from the lab machine. Is the run finished and collected?"; exit 3; }
else
  case "$QUE" in *_ours_*.json) ;; *) echo "g1: give the run file name, like 20261217_101500_ours_B.json"; exit 2;; esac
  F=$AQUI/registros/g1/$QUE; mkdir -p "$(dirname "$F")"
  scp -q -o ConnectTimeout=8 -o BatchMode=yes "$HOST:Documents/G1_UNITREE_ROBOT_META_REASONING/dataset/$QUE" "$F" \
    || { echo ">>> could not copy $QUE from the lab machine"; exit 3; }
fi
PYX="nice -n 15 /usr/bin/python3 -B -E"
K=$($PYX "$AQUI/puerta_${ROBOT}_brazo.py" kimi "$F") || { echo ">>> the reader failed for Kimi's release: paste this to Claude"; exit 4; }
O=$($PYX "$AQUI/puerta_${ROBOT}_brazo.py" claude-opus-cc "$F") || { echo ">>> the reader failed for Opus's release: paste this to Claude"; exit 4; }
$PYX - "$ROBOT" "$QUE" "$K" "$O" "$AQUI/gate_log.jsonl" <<'PY'
import json, sys, time
robot, que, k, o, log = sys.argv[1:6]; k, o = json.loads(k), json.loads(o)
EN = {"dentro": "INSIDE", "fuera": "OUTSIDE", "sin_resolver": "UNRESOLVED (a reading is missing)"}
ra, rb = ("A", "B") if robot == "summit" else ("R1", "R2")
print("=" * 64)
if k["estado"] != "leido":
    print("%s %s: NO READING (%s). The gate cannot say INSIDE." % (robot.upper(), que, k["estado"]))
else:
    if robot == "summit":
        print("SUMMIT %s   state at the aligned stop" % que)
        for n in ("A", "B"):
            d, l, t = k["lect_" + n]; print("  reading %s: %.2f m before the door, %.2f m sideways, %.1f deg" % (n, d, l, t))
    else:
        L = k["lecturas"]; f = lambda v, u: ("%.2f %s" % (v, u)) if isinstance(v, (int, float)) else "missing"
        print("G1 %s   state at the aligned point (%s)" % (k["run"], "frozen tick" if "door_frozen" in k["instante"] else "last aligning tick"))
        print("  %s before the door, %s sideways, %s; speed %s; clearance left %s, right %s" % (
            f(L["d_m"], "m"), f(L["l_m"], "m"), f(L["theta_deg"], "deg"), f(L["v_lineal"], "m/s"), f(L["holgura_izq_m"], "m"), f(L["holgura_der_m"], "m")))
        print("  camera number: luma %s, illum_b %s   run result: %s" % (k.get("luma"), k.get("illum_b"), k.get("result")))
    for nombre, x in (("Kimi", k), ("Opus", o)):
        a, b = EN[x[ra]], EN[x[rb]]
        print("  %-5s %s" % (nombre + ":", a if a == b else "reading %s: %s | reading %s: %s  <-- THE TWO READINGS DIFFER" % (ra, a, rb, b)))
print("=" * 64)
open(log, "a", encoding="utf-8").write(json.dumps({"cuando": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "robot": robot, "que": que, "kimi": k, "opus": o}, ensure_ascii=False) + "\n")
PY
