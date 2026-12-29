#!/usr/bin/env python3
"""RONDA 2 (fase 12b): el validador de la fase 12 con el paquete de 20 registros y las preparaciones de la ronda 2.
Fase 12 · valida y junta las cinco salidas de una tanda de la adaptación (DISENO_ADAPTACION.md 8, 16 y 19, y ADENDA_ADAPTACION.md)
· 1-dic-2026, rehecho tras la revisión en contra.

  PY=…/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3        (numpy y scipy: los pide adaptacion.py)
  $PY -I -B valida_adaptacion.py C2A CORRIDA SALIDA_DIR   → validacion_C2A.json y, si vale, politica_consenso_C2A.json
  $PY -I -B valida_adaptacion.py C3A CORRIDA SALIDA_DIR   → validacion_C3A.json y, si vale, politica_consenso_C3A.json

NO imprime las políticas ni las salidas del modelo: sólo códigos, motivos cortos, recuentos y huellas.
  · Antes de nada: la corrida se hizo con los mensajes fijados (corrida.json → mensajes_sha256).
  · Cada llamada (§22): su llamada_k.json tiene que decir estado OK, el modelo devuelto moonshotai.kimi-k2.5 (modelo_coincide),
    finish_reason «stop», y el sha256 de llamada_k.txt tiene que ser su texto_sha256. Si no, no es válida (no se sustituye).
  · C2-A: llm_comun.parsea + valida_c2 con la CAJA UNIÓN (la de la construcción y la de los 10 registros; decisión de Adrián, 1-dic
    13:25) y el relleno sobre los registros de la construcción MÁS los de calibración → las válidas → ConsensoC2(válidas, caja unión,
    k = 4). Si ese acuerdo no cruza en ningún punto de la rejilla fija (la densa de llm_comun, con el mismo relleno), sale FALLIDA:
    es la regla que el propio sistema de C2 le da al modelo («no policy» sin segunda ronda).
  · C3-A: el tope del acople (decisión de Adrián): |coupling_deg_per_m| ≤ el del manifiesto de la preparación, recalculado aquí; luego
    adaptacion_c3.aplica_c3a con los registros traducidos (d, l, t, exito, failure_category, excluido = False) → consenso_c3a
    (ConsensoC3.de_mascaras) → a_json y verifica (ida y vuelta).
  · Con menos de 4 válidas, sin acuerdo, o con un acuerdo que no cruza, la adaptada sale FALLIDA y no se escribe ninguna política.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
RAIZ = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03")
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
V2 = RAIZ / "sesion_2026-11-26_recogida_v2"
KR = V2 / "c2c3_mantle" / "kimi-k2.5" / "real"
sys.path.insert(0, str(F / "llm"))
sys.path.insert(0, str(F / "real" / "adaptacion"))
import corre_llm as CL                    # noqa: E402
import adaptacion_c3 as A3                # noqa: E402
L = CL.L

CAL = (Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/calibracion/resultados/paquete_20/calibracion_g1_vista_20.jsonl"),   # RONDA 2
       "9d759d1bc4896fe40ed793f4923608c5829f9ffdbdbd1aa96bebd7242daa6c9f")
PREP_C2 = (V2 / "c2_preparado" / "prep_C2_v2", "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1")
C2_CONGELADA = (KR / "C2/corridas/C2_E0/politica_consenso_C2.json", "c120050e57cf4a5cdebad71ae98f9f991994efd8e633fc6458d1dac571c51f62")
C3_CONGELADA = (KR / "C3/corridas/C3_E0/politica_consenso_C3.json", "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04")
PREPS = {"C2A": (AQUI / "preparaciones_r2" / "prep_C2A", "5cadaa4147430be70245a0d8d70976c8705f901ddff8adb8e0ec390c79287360"),   # RONDA 2
         "C3A": (AQUI / "preparaciones_r2" / "prep_C3A", "c418b02cd65fc2ab82d174c71e06159b13c50f47bf7f63ecbc1b493aa825f975")}
MODELO = "moonshotai.kimi-k2.5"
N = 5


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fijo(par, que):
    if sha(par[0]) != par[1]:
        sys.exit("%s no es el fijado: %s" % (que, par[0]))
    return par[0]


def manifiesto(cond):
    prep, h = PREPS[cond]
    if sha(prep / "mensajes.json") != h:
        sys.exit("la preparación de %s no es la fijada" % cond)
    return json.loads((prep / "manifiesto.json").read_text())


def comprueba_corrida(cond, corrida):
    c = Path(corrida) / "corrida.json"
    if not c.is_file():
        sys.exit("no hay corrida.json en %s" % corrida)
    if json.loads(c.read_text()).get("mensajes_sha256") != PREPS[cond][1]:
        sys.exit("la corrida no se hizo con los mensajes fijados de %s" % cond)


def llamadas(corrida):
    """→ {k: (texto | None, codigo | None, meta)}. Un código no nulo = la llamada no es válida, se diga lo que se diga."""
    out = {}
    for k in range(1, N + 1):
        ft, fj = Path(corrida) / ("llamada_%d.txt" % k), Path(corrida) / ("llamada_%d.json" % k)
        texto = ft.read_text(encoding="utf-8") if ft.is_file() and ft.stat().st_size > 0 else None
        try:
            m = json.loads(fj.read_text())
        except (OSError, ValueError):
            m = None
        meta = None if m is None else {x: m.get(x) for x in ("estado", "modelo_devuelto", "modelo_coincide", "finish_reason", "uso",
                                                               "inicio", "fin", "id_llamada")}
        if texto is None:
            cod = "SIN_TEXTO"
        elif m is None:
            cod = "SIN_METADATOS"
        elif m.get("estado") != "OK":
            cod = "ESTADO_%s" % m.get("estado")
        elif m.get("modelo_devuelto") != MODELO or m.get("modelo_coincide") is not True:
            cod = "OTRO_MODELO"
        elif m.get("finish_reason") != "stop":
            cod = "FINISH_%s" % m.get("finish_reason")
        elif m.get("texto_sha256") != hashlib.sha256(ft.read_bytes()).hexdigest():
            cod = "TEXTO_NO_CASA"
        else:
            cod = None
        out[str(k)] = (texto, cod, meta)
    return out


def calibracion():
    return [json.loads(l) for l in open(fijo(CAL, "la calibración")) if l.strip()]


def escribe_politica(dir_salida, nombre, d):
    ruta = Path(dir_salida) / nombre
    if ruta.exists():
        sys.exit("%s ya existe: una política adaptada no se sobrescribe" % ruta)
    ruta.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(ruta, 0o444)
    return sha(ruta)


def c2a(corrida, dir_salida):
    man = manifiesto("C2A")
    comprueba_corrida("C2A", corrida)
    prep = PREP_C2[0]
    if sha(prep / "mensajes.json") != PREP_C2[1]:
        sys.exit("prep_C2_v2 no es la de la construcción")
    fijo(C2_CONGELADA, "la C2 congelada")
    ctx0 = CL.contexto_c2(prep)
    cal = calibracion()
    caja = {v: [min(ctx0["caja"][v][0], min(r[v] for r in cal)), max(ctx0["caja"][v][1], max(r[v] for r in cal))] for v in L.POSE}
    if caja != man["caja_union"]:
        sys.exit("la caja unión no es la que se le dijo al modelo")
    registros = list(ctx0["entrada"]) + [{k: r[k] for k in CL.CLAVES_ENTRADA_C2} for r in cal]
    ctx = {"caja": caja, "relleno": L.Relleno(registros, caja), "ids": [r["id"] for r in registros], "entrada": registros}
    inf, validas = {}, {}
    for k, (texto, cod, meta) in llamadas(corrida).items():
        if cod:
            inf[k] = {"codigo": cod, "motivo": None, "meta": meta}
            continue
        res, obj = CL.valida_uno("C2", texto, ctx)
        inf[k] = {"codigo": res["codigo"], "motivo": (res["motivo"] or "")[:200] or None, "meta": meta,
                  "ids_evidencia_desconocidos": len((res.get("detalle") or {}).get("ids_evidencia_desconocidos") or [])}
        if res["codigo"] == "OK":
            validas[k] = obj
    out = {"cond": "C2A", "corrida": str(corrida), "validas": sorted(validas, key=int), "por_llamada": inf, "k": L.K_CONSENSO,
           "caja_union": caja}
    try:
        P = L.ConsensoC2(validas, caja, k=L.K_CONSENSO)
    except L.SinConsenso as e:
        out.update(estado="FALLIDA", motivo=str(e))
        return out
    rej = L.Rejilla()
    cruza = sum(1 for c in rej.celdas() if P.decide(ctx["relleno"].completa(rej.estado(c)))["accion"] == "cross")
    out["cruces_en_la_rejilla_fija"] = cruza
    if cruza == 0:
        out.update(estado="FALLIDA", motivo="el acuerdo no cruza en ningún punto de la rejilla fija (sin segunda ronda)")
        return out
    d = P.a_json()
    d["adaptacion"] = {"de": "C2 congelada", "de_sha256": C2_CONGELADA[1], "calibracion_sha256": CAL[1], "caja": "unión (Adrián, 1-dic)",
                       "mensajes_sha256": PREPS["C2A"][1], "corrida": str(corrida),
                       "metodo": "valida_c2 + ConsensoC2 (k = 4) con caja y relleno unión, fase 12"}
    L.ConsensoC2.desde_json(d)
    out.update(estado="OK", politica="politica_consenso_C2A.json", sha256=escribe_politica(dir_salida, "politica_consenso_C2A.json", d))
    return out


def tope_acople(d_sim):
    P = L.ConsensoC3.desde_json(d_sim, verifica=False)
    E = [P.rej.estado(q) for q in P.region]
    cl = sum(e["est_l"] for e in E) / len(E)
    return 10.0 / max(abs(e["est_l"] - cl) for e in E)


def c3a(corrida, dir_salida):
    man = manifiesto("C3A")
    comprueba_corrida("C3A", corrida)
    d_sim = json.loads(fijo(C3_CONGELADA, "la C3 congelada").read_text(encoding="utf-8"))
    P_sim = L.ConsensoC3.desde_json(d_sim, verifica=False)
    kmax = tope_acople(d_sim)
    if abs(kmax - man["kappa_max_deg_por_m"]) > 1e-9:
        sys.exit("el tope del acople no es el que se le dijo al modelo")
    cal = [{"d": r["est_d"], "l": r["est_l"], "t": r["est_theta"], "exito": bool(r["success_label"]),
            "failure_category": r["failure_category"], "excluido": False} for r in calibracion()]
    inf, validas = {}, {}
    for k, (texto, cod, meta) in llamadas(corrida).items():
        if cod:
            inf[k] = {"codigo": cod, "motivo": None, "meta": meta}
            continue
        try:
            obj = L.parsea(texto)[0]
            kap = obj.get("coupling_deg_per_m") if isinstance(obj, dict) else None
        except L.Rechazo:
            kap = None
        if L.es_num(kap) and abs(kap) > kmax + 1e-9:
            inf[k] = {"codigo": "RECHAZADA", "motivo": "acople %.3g deg/m fuera del tope ±%.1f" % (kap, kmax), "meta": meta}
            continue
        acepta, motivos, _, info = A3.aplica_c3a(P_sim, texto, cal)
        inf[k] = {"codigo": "OK" if acepta else "RECHAZADA", "motivo": ("; ".join(motivos))[:300] or None, "meta": meta,
                  "celdas": {x: info.get(x) for x in ("n_region", "n_robusta", "n_acepta", "n_aborta", "n_expandidas")}}
        if acepta:
            validas[k] = texto
    out = {"cond": "C3A", "corrida": str(corrida), "validas": sorted(validas, key=int), "por_llamada": inf, "k": L.K_CONSENSO,
           "tope_acople_deg_por_m": kmax}
    P, inf_c, motivo = A3.consenso_c3a(P_sim, validas, cal)
    if P is None:
        out.update(estado="FALLIDA", motivo=motivo)
        return out
    d = A3.a_json(P, d_sim, validas)
    d["adaptacion"].update(calibracion_sha256=CAL[1], mensajes_sha256=PREPS["C3A"][1], corrida=str(corrida), fase="12, G1 simulado",
                           tope_acople_deg_por_m=kmax)
    if not A3.verifica(d, d_sim, cal):
        out.update(estado="FALLIDA", motivo="la ida y vuelta (verifica) no casa")
        return out
    L.ConsensoC3.desde_json(d, verifica=False)
    out.update(estado="OK", celdas={"region": len(P.region), "robusta": len(P.robusta), "acepta": len(P.acepta),
                                     "aborta": len(P.aborta), "con_objetivo": P.objetivo is not None},
               politica="politica_consenso_C3A.json", sha256=escribe_politica(dir_salida, "politica_consenso_C3A.json", d))
    return out


def main():
    cond, corrida, dir_salida = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    CL.veta(str(corrida), str(dir_salida))
    dir_salida.mkdir(parents=True, exist_ok=True)
    out = {"C2A": c2a, "C3A": c3a}[cond](corrida, dir_salida)
    out["valida_adaptacion_sha256"] = sha(__file__)
    ruta = dir_salida / ("validacion_%s.json" % cond)
    if ruta.exists():
        sys.exit("%s ya existe" % ruta)
    ruta.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(ruta, 0o444)
    resumen = {k: out[k] for k in out if k not in ("por_llamada", "caja_union")}
    resumen["codigos"] = {k: v["codigo"] for k, v in out["por_llamada"].items()}
    print(json.dumps(resumen, ensure_ascii=False))
    return 0 if out.get("estado") == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
