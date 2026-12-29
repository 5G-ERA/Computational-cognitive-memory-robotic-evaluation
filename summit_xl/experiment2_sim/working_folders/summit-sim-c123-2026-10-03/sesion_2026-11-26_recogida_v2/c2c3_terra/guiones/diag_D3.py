#!/usr/bin/env python3
"""Diagnóstico de C2 y C3 sobre D3: SÓLO agregados, sin imprimir ni guardar ninguna fila · 28-nov-2026.

Para cada política congelada (C2 y/o C3, cada una anclada por su sha256) y cada registro de D3: la decisión en el PRIMER
estado (el instante de decisión que trae la vista; una posición objetivo cuenta como «no cruza», igual que en
corre_llm.consenso_c2) frente a la etiqueta de D3 (success_label, abierta: D3 es la partición de validación y selección).
Decide la MISMA clase que carga el runtime (llm_comun.ConsensoC2 / ConsensoC3 .desde_json, sha fcd36798… de llm_comun en
esta fecha); D3 se lee con corre_llm.lee_vista(uso="validacion_C2"): la ruta tiene que ser EXACTAMENTE
sesion_2026-11-26_recogida_v2/vistas/vista_D3.jsonl (o, sólo en pruebas, C2_VISTAS_SINTETICAS=DIR_…sint…/vista_D3.jsonl),
y los registros sin valor se cuentan y se dejan fuera, como en el consenso.

Agregados (nuestro): positivo = éxito seguro (success_label true); predicho positivo = la política cruza («cross»).
  aceptados = VP + FP · precisión = VP/(VP+FP) · sensibilidad = VP/(VP+FN) · especificidad = VN/(VN+FP) ·
  exactitud equilibrada = (sensibilidad + especificidad)/2; y el reparto de acciones (cross / target / abort).
Principal: sin los fallos de categoría 10 (fuera del denominador, §5.2 del protocolo, como en C2); también con todos.

  diag_D3.py --vista VISTA_D3.jsonl [--sha256-vista H] [--c2 POL_C2.json --sha256-c2 H] [--c3 POL_C3.json --sha256-c3 H]
             [--salida DIAG.json]
  diag_D3.py --vista VISTA_D3.jsonl --sha256-vista H --escalera-c2 ESCALERA_C2.json --escalera-c3 ESCALERA_C3.json …
             (la política VIGENTE de cada escalera en OK, con el sha que apunta la escalera)
Imprime y guarda (sin pisar) el mismo JSON de agregados. No llama a nada.
"""
import argparse, hashlib, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
LLM = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "llm"
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def razon(a, b):
    return None if b == 0 else round(a / b, 4)


def agregados(pares):
    """pares: [(acepta, exito, accion)] → recuentos y medidas. Sin filas."""
    vp = sum(1 for a, e, _ in pares if a and e)
    fp = sum(1 for a, e, _ in pares if a and not e)
    fn = sum(1 for a, e, _ in pares if not a and e)
    vn = sum(1 for a, e, _ in pares if not a and not e)
    sens, esp = razon(vp, vp + fn), razon(vn, vn + fp)
    acc = {}
    for _, _, x in pares:
        acc[x] = acc.get(x, 0) + 1
    return {"n": len(pares), "exitos": vp + fn, "fallos": fp + vn, "aceptados": vp + fp,
            "vp": vp, "fp": fp, "fn": fn, "vn": vn,
            "precision": razon(vp, vp + fp), "sensibilidad": sens, "especificidad": esp,
            "exactitud_equilibrada": None if sens is None or esp is None else round((sens + esp) / 2, 4),
            "acciones": dict(sorted(acc.items()))}


def carga(cond, ruta, h):
    if not h:
        sys.exit("--sha256-%s es obligatorio: la política se ancla por su sha" % cond.lower())
    if sha(ruta) != h:
        sys.exit("la política %s no tiene el sha256 dado (%s)" % (cond, h))
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    pol = L.ConsensoC2.desde_json(d) if cond == "C2" else L.ConsensoC3.desde_json(d, verifica=True)
    return pol, {"ruta": str(Path(ruta).resolve()), "sha256": h, "k": d.get("k"), "n": d.get("n"),
                 "llamadas_validas": d.get("llamadas_validas")}


def de_escalera(cond, f):
    """(ruta, sha) de la política VIGENTE de un ESCALERA_<cond>.json con veredicto OK (E0: corrida/politica; E1:
    dir/politica), tal como la deja escalera.py."""
    e = json.loads(Path(f).read_text(encoding="utf-8"))
    if e.get("condicion") != cond or e.get("veredicto") != "OK":
        sys.exit("%s: la escalera de %s no está en OK (%r): no hay política vigente" % (f, cond, e.get("veredicto")))
    v = e["vigente"]
    base = v.get("corrida") if v.get("escalon") == "E0" else v.get("dir")
    if not base or not v.get("politica") or not v.get("sha256"):
        sys.exit("%s: «vigente» sin corrida/dir, politica o sha256" % f)
    return str(Path(base) / v["politica"]), v["sha256"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", required=True); ap.add_argument("--sha256-vista")
    ap.add_argument("--c2"); ap.add_argument("--sha256-c2"); ap.add_argument("--c3"); ap.add_argument("--sha256-c3")
    ap.add_argument("--escalera-c2", help="ESCALERA_C2.json en OK: la política vigente y su sha salen de ahí")
    ap.add_argument("--escalera-c3", help="ESCALERA_C3.json en OK: ídem")
    ap.add_argument("--salida")
    a = ap.parse_args()
    if a.escalera_c2:
        if a.c2:
            sys.exit("--c2 o --escalera-c2, no los dos")
        a.c2, a.sha256_c2 = de_escalera("C2", a.escalera_c2)
    if a.escalera_c3:
        if a.c3:
            sys.exit("--c3 o --escalera-c3, no los dos")
        a.c3, a.sha256_c3 = de_escalera("C3", a.escalera_c3)
    if not (a.c2 or a.c3):
        sys.exit("hace falta --c2 y/o --c3 (o --escalera-c2 / --escalera-c3)")
    if a.salida and Path(a.salida).exists():
        sys.exit("%s ya existe: no se pisa" % a.salida)
    if a.sha256_vista and sha(a.vista) != a.sha256_vista:
        sys.exit("la vista de D3 no tiene el sha256 dado")
    filas, sin_valor = C.lee_vista(a.vista, uso="validacion_C2")       # veto y ruta exacta (o sintética en pruebas)
    out = {"que": "C2/C3 sobre D3 · decisión en el primer estado frente a success_label · sólo agregados",
           "hecho": C.ahora(), "vista_D3": {"ruta": str(Path(a.vista).resolve()), "sha256": sha(a.vista),
                                            "registros_con_valor": len(filas), "sin_valor": sin_valor},
           "codigo": {"diag_D3.py": sha(__file__), "llm_comun.py": sha(LLM / "llm_comun.py"),
                      "corre_llm.py": sha(LLM / "corre_llm.py")},
           "definiciones": "positivo = success_label true; predicho positivo = acción «cross» en el primer estado "
                           "(«target» y «abort» = no cruza); principal sin los fallos de categoría 10", "politicas": {}}
    for cond, ruta, h in (("C2", a.c2, a.sha256_c2), ("C3", a.c3, a.sha256_c3)):
        if not ruta:
            continue
        pol, meta = carga(cond, ruta, h)
        vars_ = L.VARS_C2 if cond == "C2" else L.POSE
        pares, pares10 = [], []
        for r in filas:
            dec = pol.decide({v: r[v] for v in vars_})
            x = (bool(dec["acepta"]), bool(r["success_label"]), dec["accion"])
            pares.append(x)
            if not (not r["success_label"] and r.get("failure_category") == 10):
                pares10.append(x)
        out["politicas"][cond] = dict(meta, principal_sin_cat10=agregados(pares10), todos=agregados(pares),
                                      excluidos_cat10=len(pares) - len(pares10))
    txt = json.dumps(out, indent=1, ensure_ascii=False)
    if a.salida:
        Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(a.salida).write_text(txt + "\n", encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
