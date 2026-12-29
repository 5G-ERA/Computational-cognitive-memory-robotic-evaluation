#!/usr/bin/env python3
"""Regla B · línea base: ejecuta UNA prueba existente SIN modificarla y apunta qué llm_comun se importó de verdad.

  corre_prueba.py --script …/prueba_llm.py --carpeta corrida_ --enlace sint --sint DIR --informe INFORME.json
  corre_prueba.py --script …/prueba_adaptador.py --informe INFORME.json
  corre_prueba.py --script …/prueba_escalera.py --bloques prueba_llm,… --enlace llm_sint --sint DIR --informe INFORME.json

Dos cosas del entorno, ninguna del código de la prueba (que no se toca: se apunta su sha256):
  1. LA CARPETA SINTÉTICA. Las pruebas crean sus datos sintéticos en <carpeta de trabajo>/sint (o llm_sint) y regla_B/
     cuelga de «…recogida_v2»: corre_llm.dir_sintetico() rechaza una carpeta sintética con «recogida» en su ruta
     RESUELTA. Por eso <carpeta de trabajo>/sint se crea antes como ENLACE a una carpeta de --sint (fuera de la
     recogida). Para saber el nombre de la carpeta de trabajo (lleva la hora), time.strftime("%Y%m%d_%H%M%S") devuelve
     en este proceso un sello fijo, tomado al empezar.
  2. Sin --bloques: runpy (como `python3 prueba_X.py`). Con --bloques (sólo prueba_escalera.py): lo mismo que su main()
     (prueba_sintetica/<sello>, C2_VISTAS_SINTETICAS = <W>/llm_sint) llamando sólo a los bloques que se nombran: los de
     C2.5 y del mapa (prueba_c25, prueba_ccm) necesitan c25/ (con su .venv) y ccm/, que no son de este encargo.
El informe lleva: recuentos, cada comprobación, la ruta y el sha256 del llm_comun, corre_llm y escalera importados en ESTE
proceso, y los llm_comun_sha256 que escribieron los subprocesos (`corre_llm.py valida`) en las validacion.json de la prueba.
"""
import argparse, hashlib, importlib, json, os, runpy, subprocess, sys, time
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--bloques")
    ap.add_argument("--carpeta", help="prefijo de la carpeta de trabajo de la prueba (corrida_, razonamiento_)")
    ap.add_argument("--enlace", help="nombre de su carpeta sintética (sint, llm_sint): se crea como enlace a --sint")
    ap.add_argument("--sint", help="carpeta FUERA de la recogida donde viven de verdad los datos sintéticos")
    ap.add_argument("--etiqueta", default="x")
    ap.add_argument("--informe", required=True)
    a = ap.parse_args()
    script = Path(a.script).resolve()
    FMT = "%Y%m%d_%H%M%S"
    _strftime = time.strftime
    sello = _strftime(FMT)
    time.strftime = lambda fmt, *r: sello if fmt == FMT and not r else _strftime(fmt, *r)
    inicio, t0, rc, error, res, W, destino = hora(), time.time(), None, None, None, None, None
    if a.bloques:
        W = script.parent / "prueba_sintetica" / sello
    elif a.carpeta:
        W = script.parent / (a.carpeta + sello)
    if a.enlace:
        destino = Path(a.sint).resolve() / ("%s_%s_%s_%s" % (a.etiqueta, script.stem, sello, a.enlace))
        if "sint" not in destino.name or "recogida" in str(destino).lower():
            sys.exit("la carpeta sintética tiene que llamarse …sint… y estar fuera de la recogida: %s" % destino)
        destino.mkdir(parents=True)
        W.mkdir(parents=True)
        (W / a.enlace).symlink_to(destino, target_is_directory=True)
    sys.argv = [str(script)]
    try:
        if a.bloques:
            sys.path.insert(0, str(script.parent))
            M = importlib.import_module(script.stem)
            if not W.exists():
                W.mkdir(parents=True)
            CL, _ = M.E._llm()
            os.environ[CL.ENV_SINTETICAS] = str(W / "llm_sint")
            for b in a.bloques.split(","):
                getattr(M, b)(W)
            n = sum(r["pasa"] for r in M.RES)
            (W / "RESULTADO.json").write_text(json.dumps({"hecho": hora(), "pasan": n, "total": len(M.RES),
                                                          "bloques": a.bloques.split(","), "pruebas": M.RES},
                                                         indent=1, ensure_ascii=False))
            rc = 0 if n == len(M.RES) else 1
        else:
            try:
                runpy.run_path(str(script), run_name="__main__")
                rc = 0
            except SystemExit as e:
                rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except BaseException as e:                                   # se apunta y se sigue hasta escribir el informe
        error = "%s: %s" % (type(e).__name__, e)
        rc = 99
    if W is None:                                                # prueba_adaptador: su carpeta lleva el sello fijo
        cand = [p for p in script.parent.iterdir() if p.is_dir() and p.name.endswith(sello)]
        W = cand[0] if len(cand) == 1 else None
    if W is not None and (W / "RESULTADO.json").exists():
        res = json.loads((W / "RESULTADO.json").read_text())
    mods = {}
    for nombre in ("llm_comun", "corre_llm", "escalera"):
        m = sys.modules.get(nombre)
        if m is not None and getattr(m, "__file__", None):
            mods[nombre] = {"fichero": str(Path(m.__file__).resolve()), "sha256": sha(m.__file__)}
    sub = {}
    if W is not None:
        for v in sorted(W.rglob("validacion.json")):
            try:
                s = json.loads(v.read_text()).get("llm_comun_sha256")
            except ValueError:
                s = "ILEGIBLE"
            sub[s] = sub.get(s, 0) + 1
    out = {"script": str(script), "script_sha256": sha(script), "bloques": a.bloques.split(",") if a.bloques else None,
           "inicio": inicio, "fin": hora(), "segundos": round(time.time() - t0), "rc": rc, "error": error,
           "carpeta_de_trabajo": None if W is None else str(W),
           "carpeta_sintetica": None if destino is None else {"enlace": str(W / a.enlace), "destino": str(destino)},
           "pasan": None if res is None else res.get("pasan"), "total": None if res is None else res.get("total"),
           "importado_en_este_proceso": mods,
           "llm_comun_sha256_en_las_validacion_json_de_los_subprocesos": sub,
           "pruebas": None if res is None else [[r["prueba"], bool(r["pasa"])] for r in res.get("pruebas", [])]}
    Path(a.informe).parent.mkdir(parents=True, exist_ok=True)
    Path(a.informe).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== %s · rc %s · %s de %s · llm_comun %s (%s) · subprocesos %s · %s s%s" % (
        script.name, rc, out["pasan"], out["total"], mods.get("llm_comun", {}).get("sha256", "?")[:16],
        mods.get("llm_comun", {}).get("fichero"), {str(k)[:16]: v for k, v in sub.items()}, out["segundos"],
        "" if not error else " · ERROR %s" % error[:300]), flush=True)


if __name__ == "__main__":
    main()
