#!/usr/bin/env python3
"""Aparta una sonda que NO pasó, con su autorización (gastada), para poder lanzar otra · 28-nov-2026 (nuevo; con Terra
se hacía a mano con dos `mv`). No borra nada, no llama a nada.

  …/real/C2/sonda                      → …/real/C2/sonda_fallida_N
  …/real/C2/AUTORIZACION_sonda.txt     → …/real/C2/AUTORIZACION_sonda_fallida_N.txt
  …/real/C2/tokens/tokens_sonda.json   → …/real/C2/tokens/tokens_sonda_fallida_N.json   (si la 2b ya se corrió)
con N el primer número libre. Se niega si la sonda PASÓ con una configuración que sigue siendo una de las del alias
(esa sonda es la que deja lanzar E0). La autorización apartada no vuelve a valer: su sello está en gasto.jsonl.

  aparta_sonda.py --alias A --base …/real/C2 [--dir-alias D]
"""
import argparse, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", required=True); ap.add_argument("--base", required=True); ap.add_argument("--dir-alias")
    a = ap.parse_args()
    base = Path(a.base)
    if base.name != "C2" or base.parent.name != "real":
        sys.exit("--base tiene que ser la carpeta …/real/C2 (la sonda es una sola, la de C2)")
    sonda, aut, tok = base / "sonda", base / "AUTORIZACION_sonda.txt", base / "tokens" / "tokens_sonda.json"
    if not sonda.is_dir():
        sys.exit("no hay ninguna sonda que apartar en %s" % sonda)
    try:
        d = Path(a.dir_alias) if a.dir_alias else MC.dir_alias(a.alias)
        v = MC.lee_variantes(d)
        ens = MC.ensayo_dir()
    except (ValueError, OSError, KeyError) as e:
        sys.exit("aparta_sonda: %s" % e)
    f = sonda / "sonda.json"
    if f.is_file():
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            s = {}
        cfg = s.get("config") or {}
        nombre = Path(str(cfg.get("ruta", ""))).name
        vigente = any(x["fichero"] == nombre and (ens is not None or x["sha256"] == cfg.get("sha256"))
                      for x in v["variantes"].values())
        if s.get("pasa") is True and vigente:
            sys.exit("la sonda de %s PASÓ (variante %r): no se aparta; es la que deja lanzar E0" % (sonda, s.get("variante")))
    n = 1
    while (base / ("sonda_fallida_%d" % n)).exists() or (base / ("AUTORIZACION_sonda_fallida_%d.txt" % n)).exists() \
            or (base / "tokens" / ("tokens_sonda_fallida_%d.json" % n)).exists():
        n += 1
    hechos = []
    for viejo, nuevo in ((sonda, base / ("sonda_fallida_%d" % n)),
                         (aut, base / ("AUTORIZACION_sonda_fallida_%d.txt" % n)),
                         (tok, base / "tokens" / ("tokens_sonda_fallida_%d.json" % n))):
        if viejo.exists():
            viejo.rename(nuevo)
            hechos.append({"de": str(viejo), "a": str(nuevo), "sha256": MC.sha(nuevo) if nuevo.is_file() else None})
    print(json.dumps({"apartada": n, "renombrados": hechos,
                      "nota": "la autorización apartada está gastada (su sello está en gasto.jsonl): la sonda siguiente "
                              "necesita OTRO sí de Adrián"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
