#!/usr/bin/env python3
"""Integración con la pieza del mapa: ccm/1 SINTÉTICO de ../ccm/prueba_sintetica → adapta_ccm.py → prepara-c3 →
valida_c3 con una respuesta construida (caja alrededor del centro robusto, dentro del componente) y con una expandida
(desde la regla A del 27-nov: la expandida se recorta al mapa y la juzgan las demás comprobaciones).
Sin modelo, sin datos de la recogida · 25-nov-2026.   /usr/bin/python3 prueba_adaptador.py"""
import json, subprocess, sys, time
from pathlib import Path

P = Path(__file__).resolve().parent
LLM = P.parent
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402

RES = []


def ok(n, c, d=""):
    RES.append({"prueba": n, "pasa": bool(c), "detalle": str(d)})
    print(("PASA   " if c else "NO PASA") + "  " + n + ("  · " + str(d) if d else ""))


def caja_maxima(ccm, cid, centro):
    """Mayor caja ±h pasos (igual en los tres ejes) alrededor del centro que cabe entera en el componente."""
    rej, cs = ccm["rejilla_obj"], ccm["por_id"][cid]
    c0 = rej.indice(centro)
    h = 0
    while True:
        h2 = h + 1
        cubo = {(c0[0] + a, c0[1] + b, c0[2] + c) for a in range(-h2, h2 + 1) for b in range(-h2, h2 + 1) for c in range(-h2, h2 + 1)}
        if not cubo <= cs:
            break
        h = h2
    lo = rej.estado((c0[0] - h, c0[1] - h, c0[2] - h)); hi = rej.estado((c0[0] + h, c0[1] + h, c0[2] + h))
    return {v: [lo[v] - 1e-9, hi[v] + 1e-9] for v in L.POSE}, h


def main():
    W = P / ("adaptador_" + time.strftime("%Y%m%d_%H%M%S")); W.mkdir()
    fuentes = [LLM.parent / "ccm" / "prueba_sintetica" / f for f in ("ccm_sintetico.json", "ccm_c25_1.json")]
    for src in fuentes:
        if not src.exists():
            ok("existe %s" % src.name, False); continue
        out = W / ("entrada_" + src.name)
        r = subprocess.run([sys.executable, str(LLM / "adapta_ccm.py"), str(src), str(out)], capture_output=True, text=True)
        ok("adapta %s" % src.name, r.returncode == 0, (r.stdout + r.stderr).strip()[-250:])
        if r.returncode:
            continue
        ccm = L.carga_ccm(out)
        m1 = json.loads(src.read_text())
        el = m1["seleccion"]["elegido"]
        n1 = next(c["n_celdas"] for c in m1["componentes"] if c["id"] == el)
        ok("%s: las celdas descomprimidas = n_celdas del elegido" % src.name, len(ccm["por_id"][el]) == n1, n1)
        rc = subprocess.run([sys.executable, str(LLM / "corre_llm.py"), "prepara-c3", "--ccm", str(out), "--salida",
                             str(W / ("prep_" + src.stem))], capture_output=True, text=True)
        ok("%s: prepara-c3" % src.name, rc.returncode == 0, (rc.stdout + rc.stderr).strip()[-200:])
        us = (W / ("prep_" + src.stem) / "usuario.txt").read_text() if rc.returncode == 0 else ""
        ok("%s: el texto para el modelo no lleva claves en castellano" % src.name,
           not any(x in us for x in ("centroide", "soporte", "holgura", "categoria", "pasos_al", "exitos", "margen", "alcanzable", "artefacto", "fracaso", "rumbo", "celdas", "alineaci")))
        # R1 (REVISION_I161_I162, 17:31–17:50): nombres neutros en el mapa de C3, con los mismos valores que ccm/1
        viejos = ("robust centre", "robust_centre", "steps_to_robust_centre", "suitable_for_controlled_placement",
                  "cells_robust_to_placement_tolerance", "placement")
        ce = next(c for c in json.loads(out.read_text())["components"] if c["id"] == el)
        c1 = next(c for c in m1["componentes"] if c["id"] == el)
        cr = c1.get("centro_robusto")
        mismos = (ce["robust_pose_farthest_from_classifier_boundary"] == (None if cr is None else
                  {"est_d": cr["d"], "est_l": cr["l"], "est_theta": cr["theta"]})
                  and ce["reachability"]["grid_steps_from_approach_face_to_robust_pose_farthest_from_classifier_boundary"]
                  == c1["alcance"]["pasos_al_centro_robusto"]
                  and ce["robust_subregion"]["cells_whose_pose_tolerance_box_lies_in_robust_subregion"]
                  == c1["subregion_robusta"]["n_celdas_alineables"]
                  and ce["eligibility"]["has_cells_whose_pose_tolerance_box_lies_in_robust_subregion"]
                  == c1["criterios"]["apto_alineacion"]["pasa"])
        ok("%s: R1 · el texto de C3 no lleva «robust centre», «steps_to_robust_centre», «…placement…»; los nombres nuevos "
           "llevan los mismos valores que ccm/1" % src.name, us and not any(x in us for x in viejos) and mismos
           and "robust pose farthest from the classifier boundary" in us, [x for x in viejos if x in us])
        centro = ce["robust_pose_farthest_from_classifier_boundary"]
        caja, h = caja_maxima(ccm, el, centro)
        resp = {"component_id": el, "region": {"box": caja}, "robust_subregion": {"box": caja},
                "preferred_pose": centro, "position_heading_relationship": {"description": "test", "relation": None},
                "target_pose": centro, "crossing_switch": {"const": True}, "abort_when": {"const": False},
                "evidence": [{"claim": "test", "ccm_refs": [el]}], "limitations": []}
        v, _ = C.valida_uno("C3", json.dumps(resp), ccm)
        ok("%s: caja de ±%d pasos alrededor del centro robusto valida" % (src.name, h), v["codigo"] == "OK", v["motivo"] or v["detalle"])
        grande = json.loads(json.dumps(resp)); grande["region"] = {"box": {"est_d": [0.40, 1.20], "est_l": [-0.2, 0.2], "est_theta": [-20, 20]}}
        v, _ = C.valida_uno("C3", json.dumps(grande), ccm)
        # regla A (27-nov-2026 11:23, Adrián): la rejilla entera ya no se rechaza por expansión; se recorta a las celdas
        # seleccionadas y la juzgan las demás comprobaciones. Lo esperado se calcula aparte, en el orden de valida_c3.
        R0 = L.rasteriza(grande["region"], ccm["rejilla_obj"]); sel = ccm["celdas_seleccionadas"]; Rr = R0 & sel
        rec = "%d de %d" % (len(R0 - sel), len(R0))
        if len(L.componentes(Rr, ccm["rejilla_obj"])) != 1:
            esp = "NO_CONEXA"
        elif not Rr <= ccm["por_id"][el]:
            esp = "DESACUERDO_MAPA"
        elif ccm["alcanzable"] is not None and not Rr <= ccm["alcanzable"]:
            esp = "NO_ALCANZABLE"
        elif ccm["holgura_ok"] is not None and not Rr <= ccm["holgura_ok"]:
            esp = "HOLGURA"
        else:
            esp = "OK"
        visto = v["detalle"]["recorte"] if v["codigo"] == "OK" else (v["motivo"] or "")
        ok("%s: la rejilla entera se recorta al mapa (recorte: %s) y da %s, no EXPANSION_NO_SOPORTADA" % (src.name, rec, esp),
           v["codigo"] == esp and rec in visto and len(R0 - sel) > 0, (v["codigo"], v["motivo"]))
    n = sum(r["pasa"] for r in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": C.ahora(), "pasan": n, "total": len(RES), "pruebas": RES}, indent=1, ensure_ascii=False))
    print("%d de %d pasan · %s" % (n, len(RES), W))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
