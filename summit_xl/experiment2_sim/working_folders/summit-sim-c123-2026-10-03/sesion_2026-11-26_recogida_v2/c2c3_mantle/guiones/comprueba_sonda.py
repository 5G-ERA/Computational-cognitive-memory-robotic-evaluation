#!/usr/bin/env python3
"""¿Pasó la sonda con ESTA configuración (esta variante)? Sin red · 28-nov-2026.
Sale de c2c3_terra/guiones/comprueba_sonda.py (d9cfcc62…).

Una sola sonda para C2 y C3 (la misma configuración anclada; la sonda no lleva datos de ninguna condición). Antes de E0
de C3 se comprueba que la sonda de C2 pasó, en modo real y con la configuración de la orden (su sha): si la sonda pasó
con OTRA variante, estas órdenes no son las que tocan. En el ensayo en seco (MANTLE_ENSAYO=DIR) se exige modo prueba y
la configuración de prueba de esa misma variante. Lee sólo sonda.json (comprobaciones y metadatos; la respuesta de la
sonda es {"ok": true}, sin datos).

  comprueba_sonda.py --sonda …/real/C2/sonda/sonda.json --config CFG --sha-config H
"""
import argparse, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sonda", required=True); ap.add_argument("--config", required=True)
    ap.add_argument("--sha-config", required=True)
    a = ap.parse_args()
    f = Path(a.sonda)
    if not f.is_file():
        sys.exit("no hay sonda en %s: la sonda (orden 2 de C2) va antes que E0 de C3" % f)
    try:
        ens = MC.ensayo_dir()
        if MC.sha(a.config) != a.sha_config:
            sys.exit("comprueba_sonda: NO: la configuración %s no tiene el sha de la orden" % a.config)
        s = json.loads(f.read_text(encoding="utf-8"))
        modo, h = ("prueba", MC.sha(ens / "config_prueba" / Path(a.config).name)) if ens else ("real", a.sha_config)
    except (ValueError, OSError) as e:
        sys.exit("comprueba_sonda: NO: %s" % e)
    malas = []
    if s.get("pasa") is not True:
        malas.append("la sonda no pasó: %s" % s.get("comprobaciones"))
    if s.get("modo") != modo:
        malas.append("la sonda es de modo %r, no %r" % (s.get("modo"), modo))
    if (s.get("config") or {}).get("sha256") != h:
        malas.append("la sonda se hizo con otra configuración (%s…, variante %r), no con %s…: las órdenes que tocan son "
                     "las de esa variante" % (str((s.get("config") or {}).get("sha256"))[:12], s.get("variante"), h[:12]))
    if malas:
        sys.exit("comprueba_sonda: NO: " + "; ".join(malas))
    print(json.dumps({"sonda": str(f), "pasa": True, "modo": s["modo"], "variante": s.get("variante"),
                      "config_sha256": h, "hecha": s.get("fin"), "modelo_devuelto": s.get("modelo_devuelto"),
                      "modelo_regla": s.get("modelo_regla"), "comprobaciones": s.get("comprobaciones")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
