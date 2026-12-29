#!/usr/bin/env python3
"""Regla B · la carga de una política C2 SINTÉTICA con el código del lazo cerrado (una COPIA de runtime/rt) · 28-nov-2026.

  carga_rt.py --runtime COPIA/runtime --politica POL.json --prep PREP --decisiones decisiones_D3.jsonl --vista-d3 V.jsonl
              --neutro DIR_TEMPORAL --otro-llm OTRO/llm_comun.py --salida INFORME.json

Hace, con la copia de rt/ y el llm_comun que esa copia tiene al lado (../llm/llm_comun.py, como en vivo):
  1. lo que hace rt/carga.py con una C2 (l. 131–178), paso a paso y sin acta: rt.politicas.llm_comun() (con su «assert» de
     las nueve variables), comprueba_escalon, ConsensoC2.desde_json, PoliticaLLM; y decide en los estados de una D3
     sintética: tiene que dar lo mismo que decisiones_D3.jsonl de `corre_llm.py consenso`;
  2. rt.procedencia.recalcula: la política rehecha desde sus llamada_k.txt tiene que dar el mismo sha;
  3. rt.carga.carga(): con la política en su sitio (ruta «…sintetica…») se NIEGA por rt/falsas (como debe); con una copia
     en una ruta neutra de un temporal y estricto=False (lo que hacen las baterías de runtime/pruebas con artefactos
     inventados) carga; la copia neutra se BORRA al acabar;
  4. lo que diría el modo estricto de la procedencia (rt.procedencia.llm_de_corrida) de una corrida validada con el OTRO
     llm_comun, y lo que daría rt.procedencia.equivalencia_llm con una pareja HIPOTÉTICA puesta sólo en memoria (no se
     escribe en ningún fichero): para C3 con unas raíces propuestas, y para C2 con LLM_C2_RAICES.
No llama a ningún modelo, no hay red, no usa ROS. Sólo lee lo que se le nombra.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

RAICES_C3_PROPUESTA = ("valida_c3", "decide_c3", "ConsensoC3", "REGLA_C3", "CODIGOS_C3", "C3_CLAVES", "parsea",
                       "comprueba_escalon", "ESCALONES_CONSENSO", "VARS_C3", "SinConsenso", "VERSION_SEMANTICA", "celdas_c3",
                       "carga_ccm")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    for x in ("--runtime", "--politica", "--prep", "--decisiones", "--vista-d3", "--neutro", "--otro-llm", "--salida"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    RT = Path(a.runtime).resolve()
    sys.path.insert(0, str(RT))
    from rt import politicas as PO, procedencia as PR, falsas as FA, carga as CA      # noqa: E402
    out = {"hecho": hora(), "runtime": str(RT), "rt_sha256": {p.name: sha(p) for p in sorted((RT / "rt").glob("*.py"))},
           "pasos": {}}
    P_ = out["pasos"]
    LC = PO.llm_comun()                                           # con su assert: tuple(LC.VARS_C2) == rt.politicas.VARS
    mio = Path(PO.LLM_DIR) / "llm_comun.py"
    out["llm_comun"] = {"LLM_DIR": PO.LLM_DIR, "importado": str(Path(LC.__file__).resolve()), "sha256": sha(LC.__file__),
                        "es_el_de_LLM_DIR": Path(LC.__file__).resolve() == mio.resolve()}
    pol = Path(a.politica)
    d = json.loads(pol.read_text(encoding="utf-8"))
    con_etiquetas = sorted({v for o in d["politicas"].values() for r in o["relationships"] for v in r["variables"]
                            if isinstance(v, str) and v not in LC.VARS_C2})
    P_["0_politica"] = {"fichero": str(pol), "sha256": sha(pol), "k": d["k"], "n": d["n"], "llamadas_validas": d["llamadas_validas"],
                        "nombres_en_relationships_que_no_son_de_estado": con_etiquetas}
    # 1 · lo que hace rt/carga.py con una C2, sin acta
    LC.comprueba_escalon(d)
    C = LC.ConsensoC2.desde_json(d)
    P = PO.PoliticaLLM(C, "C2")

    class Mapa:
        @staticmethod
        def lados_puerta(*_):
            return (0.05, 0.05)                                   # toda posición objetivo es «colocable» en esta prueba

    class Ctx:
        mapa, cfg = Mapa(), {"holgura_min": 0.010}
    filas = [json.loads(x) for x in Path(a.vista_d3).read_text().splitlines() if x.strip()]
    esperado = {}
    for x in Path(a.decisiones).read_text().splitlines():
        if x.strip():
            r = json.loads(x)
            esperado[r["id"]] = {"cross": PO.CROSS, "target": PO.TARGET, "abort": PO.ABORT}[r["accion"]]
    mio_dec = {r["id"]: P.decide({v: r[v] for v in PO.VARS}, Ctx)["accion"] for r in filas}
    P_["1_carga_y_decide"] = {"estados": len(mio_dec), "iguales_a_decisiones_D3_de_corre_llm": mio_dec == esperado,
                              "acciones": {x: sum(1 for v in mio_dec.values() if v == x) for x in (PO.CROSS, PO.TARGET, PO.ABORT)}}
    # 2 · la política sale de sus llamadas
    rec = PR.recalcula(str(pol), a.prep)
    P_["2_recalcula"] = rec
    # 3 · carga(): en su sitio se niega (rt/falsas); en una ruta neutra de un temporal, con estricto=False, carga
    P_["3_falsas_marca_en_su_sitio"] = FA.marca(str(pol))
    cfg = {"consenso_k_de_n": [[4, 5], [8, 10]], "holgura_min": 0.010}
    try:
        CA.carga("C2", [str(pol)], cfg, {}, estricto=False)
        P_["3_carga_en_su_sitio"] = "CARGÓ (no debería: la ruta dice que es sintética)"
    except SystemExit as e:
        P_["3_carga_en_su_sitio"] = "SE NIEGA: %s" % str(e)[:200]
    N = Path(a.neutro)
    if N.exists():
        sys.exit("%s ya existe" % N)
    N.mkdir(parents=True)
    try:
        copia = N / pol.name
        shutil.copyfile(pol, copia)
        P_["3_falsas_marca_en_ruta_neutra"] = FA.marca(str(copia))
        try:
            pl, usados, informe = CA.carga("C2", [str(copia)], cfg, {}, estricto=False)
            inf = informe[0]
            P_["3_carga_en_ruta_neutra"] = {"carga": True, "clase": type(pl).__name__, "nombre": pl.nombre,
                                            "llm_comun_sha256": inf["llm_comun_sha256"], "k": inf["k"], "n": inf["n"],
                                            "llm_comun_congelado": inf["llm_comun_congelado"],
                                            "decide_igual": all(pl.decide({v: r[v] for v in PO.VARS}, Ctx)["accion"] == esperado[r["id"]]
                                                                for r in filas)}
        except SystemExit as e:
            P_["3_carga_en_ruta_neutra"] = {"carga": False, "motivo": str(e)[:300]}
    finally:
        shutil.rmtree(N)
    P_["3_copia_neutra_borrada"] = not N.exists()
    # 4 · procedencia: una corrida validada con el OTRO llm_comun, con ESTE desplegado
    otro = Path(a.otro_llm)
    so, sm = sha(otro), sha(mio)
    P_["4_llm_de_corrida"] = {
        "desplegado": sm, "otro": so,
        "corrida_validada_con_el_desplegado": PR.llm_de_corrida("C2", sm, str(mio)),
        "C3_validada_con_el_otro": PR.llm_de_corrida("C3", so, str(mio)),
        "C2_validada_con_el_otro": PR.llm_de_corrida("C2", so, str(mio)),
        "parejas_fijadas_hoy": {c: {"validada": p["validada"], "desplegado": p["desplegado"]}
                                for c, p in PR.LLM_COMUN_EQUIVALENTES.items()}}
    hip = {}
    viejo = dict(PR.LLM_COMUN_EQUIVALENTES)
    try:                                                          # SÓLO EN MEMORIA: no se escribe ninguna pareja en ningún fichero
        PR.LLM_COMUN_EQUIVALENTES["C3"] = dict(validada=so, desplegado=sm, raices=RAICES_C3_PROPUESTA, equivalencia_sha256=None)
        eq, malos = PR.equivalencia_llm("C3", str(otro), str(mio))
        hip["C3_validada_con_el_otro_y_este_desplegado"] = {"raices": list(RAICES_C3_PROPUESTA), "n_nombres": eq.get("n"),
                                                            "equivalencia_sha256": eq.get("sha256"), "motivos": malos}
        PR.LLM_COMUN_EQUIVALENTES["C2"] = dict(validada=so, desplegado=sm, raices=PR.LLM_C2_RAICES, equivalencia_sha256=None)
        eq, malos = PR.equivalencia_llm("C2", str(otro), str(mio))
        hip["C2_validada_con_el_otro_y_este_desplegado"] = {"raices": list(PR.LLM_C2_RAICES), "n_nombres": eq.get("n"),
                                                            "equivalencia_sha256": eq.get("sha256"), "motivos": malos}
    finally:
        PR.LLM_COMUN_EQUIVALENTES.clear()
        PR.LLM_COMUN_EQUIVALENTES.update(viejo)
    P_["4_equivalencia_hipotetica_solo_en_memoria"] = hip
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"llm_comun": out["llm_comun"]["sha256"][:16], "decide_igual": P_["1_carga_y_decide"]["iguales_a_decisiones_D3_de_corre_llm"],
                      "recalcula_igual": rec["igual"], "carga_neutra": P_["3_carga_en_ruta_neutra"].get("carga"),
                      "copia_neutra_borrada": P_["3_copia_neutra_borrada"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
