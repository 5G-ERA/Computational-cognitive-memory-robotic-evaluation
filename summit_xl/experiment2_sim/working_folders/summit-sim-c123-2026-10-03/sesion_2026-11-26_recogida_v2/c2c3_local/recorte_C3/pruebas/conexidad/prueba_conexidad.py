"""Caso de conexidad de la regla A, con datos SINTÉTICOS (mapa inventado de sintetico.py): una región escrita en dos
trozos, uno dentro del componente seleccionado K1 y otro entero en K2 (no seleccionado, lejos). Viejo vs nuevo."""
import importlib.util, json, sys
from pathlib import Path
F = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/llm")
D = Path(sys.argv[1])
def carga(nombre, ruta):
    import importlib.machinery as M
    sp = importlib.util.spec_from_file_location(nombre, ruta, loader=M.SourceFileLoader(nombre, str(ruta))); m = importlib.util.module_from_spec(sp)
    sys.modules[nombre] = m; sp.loader.exec_module(m); return m
nuevo = carga("llm_comun", F / "llm_comun.py")
sys.path.insert(0, str(F / "pruebas")); import sintetico as S
viejo = carga("llm_comun_viejo", F / "llm_comun.py.antes_20261127g")
b = S.c3_buena(0.0)
x = json.loads(json.dumps(b))
x["region"] = {"any": [b["region"], {"box": {"est_d": [1.10, 1.16], "est_l": [0.15, 0.18], "est_theta": [15, 18]}}]}
out = {}
for nom, L in (("antes", viejo), ("ahora", nuevo)):
    ccm = L.carga_ccm(D / "ccm_sintetico.json")
    for caso, o in (("buena_sola", b), ("buena_mas_trozo_en_K2", x)):
        try:
            d = L.valida_c3(o, ccm); out[(nom, caso)] = ("OK", d.get("recorte"))
        except L.Rechazo as e:
            out[(nom, caso)] = (e.codigo, e.motivo)
for k, v in out.items(): print(k, v)
