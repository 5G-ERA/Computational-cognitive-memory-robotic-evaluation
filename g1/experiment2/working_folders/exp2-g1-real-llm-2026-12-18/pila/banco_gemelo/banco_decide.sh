#!/bin/bash
# BANCO DEL PARCHE EN EL GEMELO · escribe decision.json en el canal de una travesía que espera (o mira el canal).
# BORRADOR del 18-dic-2026 · NO SE HA CORRIDO NUNCA. Sólo simulación. No es g1_paso.sh: ése busca el proceso del robot real
# (src_decide/g1_goto.py) y en el gemelo el proceso es el adaptador, así que «g1_paso.sh decide» NO se puede probar aquí.
#
# uso:  banco_decide.sh ETIQUETA mira
#       banco_decide.sh ETIQUETA cross|abort            con el id de estado.json (lo normal)
#       banco_decide.sh ETIQUETA cross_sin_id           decisión SIN id            -> la pila NO debe obedecer
#       banco_decide.sh ETIQUETA cross_otra_id          decisión con OTRO id       -> la pila NO debe obedecer
#       banco_decide.sh ETIQUETA rara                   acción desconocida, id bien -> la pila NO debe cruzar
SAL=${BANCO_SAL:-$HOME/exp2_g1_banco_parche/salidas}
ET=${1:?uso: banco_decide.sh ETIQUETA mira|cross|abort|cross_sin_id|cross_otra_id|rara}; Q=${2:?falta la orden}
CANAL=$SAL/canal/$ET
[ -d "$CANAL" ] || { echo "PARAR: no existe $CANAL"; exit 2; }
/usr/bin/python3 - "$CANAL" "$Q" <<'PYEOF'
import json, os, sys, time
canal, q = sys.argv[1], sys.argv[2]
def lee(n):
    try:
        return json.load(open(os.path.join(canal, n)))
    except Exception as e:
        return {"_no_se_lee": type(e).__name__}
est, lat, acu = lee("estado.json"), lee("latido.json"), lee("acuse.json")
print("estado.json: id=%r claves=%s" % (est.get("id"), sorted(est)[:14]))
print("latido.json: %s" % {k: lat.get(k) for k in ("id", "espera_s", "max_s", "_no_se_lee") if k in lat})
print("acuse.json : %s" % {k: acu.get(k) for k in sorted(acu)[:8]})
if q == "mira":
    sys.exit(0)
ident = est.get("id")
if not ident:
    sys.exit("PARAR: estado.json no tiene id: no hay parada a la que contestar")
d = {"cross": {"id": ident, "accion": "cross"}, "abort": {"id": ident, "accion": "abort"},
     "cross_sin_id": {"accion": "cross"}, "cross_otra_id": {"id": ident + "_OTRA", "accion": "cross"},
     "rara": {"id": ident, "accion": "sprint"}}.get(q)
if d is None:
    sys.exit("PARAR: orden desconocida %r" % q)
d.update(motivo="banco del parche (gemelo)", t_pared=time.time())
ruta = os.path.join(canal, "decision.json"); tmp = ruta + ".%d.tmp" % os.getpid()
with open(tmp, "w") as f:
    json.dump(d, f); f.flush(); os.fsync(f.fileno())
os.replace(tmp, ruta)
print("escrito decision.json: %s" % {k: d[k] for k in ("id", "accion") if k in d})
PYEOF
