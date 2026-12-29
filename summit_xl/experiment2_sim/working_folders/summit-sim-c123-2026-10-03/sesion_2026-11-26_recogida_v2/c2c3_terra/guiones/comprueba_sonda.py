#!/usr/bin/env python3
"""¿Pasó la sonda de Terra con ESTA configuración? Sin red · 28-nov-2026.

Una sola sonda para C2 y C3 (la misma configuración anclada; la sonda no lleva datos de ninguna condición). Antes de E0 de
C3 se comprueba que la sonda de C2 pasó, en modo real y con la configuración anclada (sha). En el ensayo en seco
(TERRA_ENSAYO=DIR) se exige modo prueba y la configuración de prueba del ensayo. Lee sólo sonda.json (comprobaciones y
metadatos; la respuesta de la sonda es {"ok": true}, sin datos).

  comprueba_sonda.py --sonda real/C2/sonda/sonda.json --sha-config H
"""
import argparse, hashlib, json, os, sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sonda", required=True); ap.add_argument("--sha-config", required=True)
    a = ap.parse_args()
    f = Path(a.sonda)
    if not f.is_file():
        sys.exit("no hay sonda en %s: la sonda (orden 2 de C2) va antes que E0 de C3" % f)
    s = json.loads(f.read_text(encoding="utf-8"))
    ens = os.environ.get("TERRA_ENSAYO")
    modo, h = ("prueba", sha(Path(ens) / "config_prueba.json")) if ens else ("real", a.sha_config)
    malas = []
    if s.get("pasa") is not True:
        malas.append("la sonda no pasó: %s" % s.get("comprobaciones"))
    if s.get("modo") != modo:
        malas.append("la sonda es de modo %r, no %r" % (s.get("modo"), modo))
    if (s.get("config") or {}).get("sha256") != h:
        malas.append("la sonda se hizo con otra configuración (%s…), no con %s…" % (
            str((s.get("config") or {}).get("sha256"))[:12], h[:12]))
    if malas:
        sys.exit("comprueba_sonda: NO: " + "; ".join(malas))
    print(json.dumps({"sonda": str(f), "pasa": True, "modo": s["modo"], "config_sha256": h, "hecha": s.get("fin"),
                      "comprobaciones": s.get("comprobaciones")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
