#!/usr/bin/env python3
"""El texto del lanzador que escribiría HOY guiones/prepara_modelo.py --modelo <id> EN SU SITIO (c2c3_mantle/<alias>/), sin
escribir nada en c2c3_mantle: usa su plantilla LANZADOR y arma el ANCLA como su main (VARIANTES.json del alias y los sha de
hoy de los guiones y del código anclado). Compara con el lanzador que hay y escribe la copia para el ensayo en seco en
lanzadores_ensayo/<alias>/ (lanzador + config/, byte a byte). Sin red; no llama a ningún modelo.
    lanzador_esperado.py ALIAS DESTINO_LANZADORES_ENSAYO"""
import difflib, hashlib, json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
G = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/guiones")
sys.path.insert(0, str(G))
import mantle_comun as MC          # noqa: E402
import corre_mantle as CM          # noqa: E402
import prepara_modelo as PM        # noqa: E402


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def main():
    alias, dest = sys.argv[1], Path(sys.argv[2])
    D = MC.MANTLE / alias
    v = MC.lee_variantes(D)
    modelo, nombre = v["modelo"], v["nombre"]
    assert MC.MODELOS[alias]["id"] == modelo and MC.MODELOS[alias]["nombre"] == nombre
    variantes = {n: {"fichero": MC.nombre_config(alias, n), "sha256": MC.sha(D / "config" / MC.nombre_config(alias, n))}
                 for n in MC.variantes()}
    assert {n: (x["fichero"], x["sha256"]) for n, x in variantes.items()} == \
        {n: (x["fichero"], x["sha256"]) for n, x in v["variantes"].items()}, "VARIANTES.json no casa con las configuraciones"
    ancla = {"alias": alias, "modelo": modelo, "nombre": nombre, "url": MC.URL_MANTLE, "limite_tokens": v["limite_tokens"],
             "configs": {n: [x["fichero"], x["sha256"]] for n, x in variantes.items()},
             "guiones": {g: MC.sha(G / g) for g in CM.GUIONES_ANCLADOS},
             "codigo": {n: MC.sha(p) for n, p in CM.CODIGO_ANCLADO.items()}}
    texto = PM.LANZADOR % {"nombre": nombre, "modelo": modelo, "alias": alias,
                           "ancla": json.dumps(ancla, indent=4, ensure_ascii=False), "guiones": 'str(AQUI.parent / "guiones")'}
    b = texto.encode("utf-8")
    actual = (D / ("lanza_%s.py" % alias)).read_bytes()
    diff = [l for l in difflib.unified_diff(actual.decode().splitlines(), texto.splitlines(), lineterm="", n=0)
            if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    out = {"alias": alias, "modelo": modelo, "lanzador_actual_sha256": sha_b(actual), "lanzador_esperado_sha256": sha_b(b),
           "lineas_que_cambian": diff,
           "anclas_de_codigo_que_no_casan_en_el_actual": sorted(n for n, h in ancla["codigo"].items() if ("\"%s\": \"%s\"" % (n, h)) not in actual.decode()),
           "anclas_de_guiones_que_no_casan_en_el_actual": sorted(n for n, h in ancla["guiones"].items() if ("\"%s\": \"%s\"" % (n, h)) not in actual.decode())}
    d = dest / alias
    if d.exists():
        sys.exit("ya existe %s" % d)
    (d / "config").mkdir(parents=True)
    (d / ("lanza_%s.py" % alias)).write_bytes(b)
    for f in sorted((D / "config").iterdir()):
        if f.is_file():
            shutil.copy2(f, d / "config" / f.name)
    out["copia_para_el_ensayo"] = str(d)
    out["config_copiada_igual"] = all(sha_b(f.read_bytes()) == sha_b((d / "config" / f.name).read_bytes())
                                      for f in (D / "config").iterdir() if f.is_file())
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
