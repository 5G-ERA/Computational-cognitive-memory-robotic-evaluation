#!/usr/bin/env python3
"""Adaptador: salida de ../ccm/ccm.py (esquema «ccm/1») → entrada de C3 (`ccm_entrada_v1`, esquemas/ccm_entrada.md).
25-nov-2026. No cambia ningún valor: traduce nombres al inglés (lo que ve el modelo), descomprime las máscaras RLE a
índices (i_d, i_l, i_θ) y marca qué componentes llegan al modelo.

  adapta_ccm.py CCM_1.json SALIDA.json [--todos-elegibles]

Selección (§11.3 → §11.4): por defecto sólo `seleccion.elegido` (el primero del orden R8). Con --todos-elegibles,
todos los de `seleccion.orden`, con su rango. [nuestro; para Renxi]
Máscaras de holgura y alcance por celda: ccm/1 no las exporta hoy; si aparecen como `mascara_holgura_rle` /
`mascara_alcance_rle` (en el componente o arriba) se usan; si no, van a null y valida_c3 no puede comprobar §11.6
«clearance compliance» ni «physical reachability» celda a celda (queda dicho en `notes_internas`).
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm_comun as L  # noqa: E402


CRITERIOS_EN = {"soporte_adecuado": "adequate_simulation_support", "alcanzable": "physically_reachable",
                "holgura": "meets_clearance_requirement", "no_artefacto": "not_an_isolated_classifier_artefact",
                "margen_suficiente": "sufficient_margin_from_classified_failures",
                "apto_alineacion": "has_cells_whose_pose_tolerance_box_lies_in_robust_subregion"}
# §11.3 «suitable for controlled alignment» = R7 de ccm.py: la subregión robusta, erosionada por la caja de tolerancia de
# pose de §6.1, no queda vacía. R1 de REVISION_I161_I162 (25-nov, 17:31–17:50): los nombres que ve C3 describen lo que se
# calcula y no sugieren una acción (antes «suitable_for_controlled_placement», «robust_centre», «steps_to_robust_centre»,
# «cells_robust_to_placement_tolerance»: inclinaban hacia dar una posición objetivo). Los VALORES no cambian.


def des_rle(tramos, n_l, n_t):
    out = []
    for a, n in tramos:
        for f in range(a, a + n):
            i, r = divmod(f, n_l * n_t)
            j, k = divmod(r, n_t)
            out.append([i, j, k])
    return out


def pose(x):
    return None if x is None else {"est_d": x["d"], "est_l": x["l"], "est_theta": x["theta"]}


def obs(o):
    return {"id": o["id"], "est_d": o["d"], "est_l": o["l"], "est_theta": o["theta"], "failure_category": o.get("categoria"),
            "distance_in_localisation_sigma": o.get("dist_sigma")}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ccm"); ap.add_argument("salida"); ap.add_argument("--todos-elegibles", action="store_true")
    a = ap.parse_args()
    m = json.loads(Path(a.ccm).read_text())
    if m.get("esquema") != "ccm/1":
        sys.exit("no es ccm/1")
    sel = m["seleccion"]
    if not sel.get("elegido"):
        sys.exit("el mapa no tiene componente elegido (§11.3): no hay región para C3 — %s" % sel.get("motivo"))
    rango = {cid: r + 1 for r, cid in enumerate(sel["orden"])}
    elegidos = set(sel["orden"]) if a.todos_elegibles else {sel["elegido"]}
    sp = m["rejilla"]["spec"]
    n_l = int(round((sp["l"][1] - sp["l"][0]) / sp["l"][2])) + 1
    n_t = int(round((sp["t"][1] - sp["t"][0]) / sp["t"][2])) + 1
    comps, avisos = [], []
    hol_top, alc_top = m.get("mascara_holgura_rle"), m.get("mascara_alcance_rle")
    mh, ma = set(), set()
    for c in m["componentes"]:
        s = c["id"] in elegidos
        e = {"id": c["id"], "selected": s, "rank": rango.get(c["id"]) if s else None,
             "cells": des_rle(c["mascara_rle"], n_l, n_t)}
        if s:
            e.update({
                "centre": pose(c["centroide"]),
                # ccm.py: la celda de la subregión robusta con más margen a la frontera del clasificador (desempate: la
                # más cercana al centroide). Antes «robust_centre» (R1)
                "robust_pose_farthest_from_classifier_boundary": pose(c.get("centro_robusto")),
                "extent": {"est_d": c["extension"]["d"], "est_l": c["extension"]["l"], "est_theta": c["extension"]["theta"]},
                "covariance": c["covarianza_fisica"]["matriz"],
                "principal_directions": [{"unit_vector_est_d_est_l_est_theta": x["vector_fisico_unitario"],
                                          "variance_in_localisation_sigma2": x["autovalor_sigma2"],
                                          "half_extent_in_localisation_sigma": x["semieje_sigma"]}
                                         for x in c["direcciones_principales"]],
                "coupling": {"corr_l_theta": c["acoplamiento"]["corr_l_theta"], "corr_d_theta": c["acoplamiento"]["corr_d_theta"],
                             "corr_d_l": c["acoplamiento"]["corr_d_l"],
                             "slope_theta_over_l_deg_per_m": c["acoplamiento"]["pendiente_theta_sobre_l_grados_por_m"],
                             "slope_theta_over_d_deg_per_m": c["acoplamiento"]["pendiente_theta_sobre_d_grados_por_m"],
                             "heading_by_lateral": [{"est_l": x["l"], "mean_theta": x["theta_medio"], "min_theta": x["theta_min"],
                                                     "max_theta": x["theta_max"], "cells": x["n"]}
                                                    for x in c["acoplamiento"]["rumbo_por_lateral"]]},
                "predicted_success": {"mean": c["prediccion"]["p_media"], "min": c["prediccion"]["p_min"],
                                      "max": c["prediccion"]["p_max"], "mean_robust": c["prediccion"]["p_media_robusta"]},
                "support": {"n_observations_inside": c["soporte"]["n_obs"], "successes_inside": c["soporte"]["exitos"],
                            "failures_inside": c["soporte"]["fracasos"], "failure_categories_inside": c["soporte"]["categorias_fallo"],
                            "density_per_design_cell": c["soporte"]["densidad_por_celda_de_diseno"],
                            "observed_success_rate": c["soporte"]["tasa_exito_obs"],
                            "ci95_clopper_pearson": c["soporte"]["ic95_clopper_pearson"]},
                "boundary_distance": {"unit": "localisation sigma", "max": c["distancia_frontera_clasificador"]["max"],
                                      "mean": c["distancia_frontera_clasificador"]["media"],
                                      "median": c["distancia_frontera_clasificador"]["mediana"]},
                "nearest_successes": [obs(o) for o in c["observaciones_cercanas"]["exitos"]],
                "nearest_failures": [obs(o) for o in c["observaciones_cercanas"]["fracasos"]],
                "clearance": {"min_m": c["holgura"]["min_m"], "median_m": c["holgura"]["mediana_m"],
                              "min_in_robust_subregion_m": c["holgura"]["min_robusta_m"],
                              "fraction_of_cells_meeting_minimum": c["holgura"]["fraccion_celdas_con_c_min"]},
                "reachability": {"fraction_reachable": c["alcance"]["fraccion_alcanzable"],
                                 "grid_steps_from_approach_face_to_robust_pose_farthest_from_classifier_boundary":
                                     c["alcance"]["pasos_al_centro_robusto"]},
                "robust_subregion": {"cells": c["subregion_robusta"]["n_celdas"],
                                     "cells_whose_pose_tolerance_box_lies_in_robust_subregion":
                                         c["subregion_robusta"]["n_celdas_alineables"]},
                "eligibility": {CRITERIOS_EN.get(k, k): v["pasa"] for k, v in c["criterios"].items()},
            })
            f = c["observaciones_cercanas"].get("fallo_mas_cercano_al_componente")
            if f:
                e["nearest_failures"] = e["nearest_failures"] + [dict(obs(f), note="nearest failure to the component")]
            if c.get("mascara_holgura_rle") is not None:
                mh |= {tuple(x) for x in des_rle(c["mascara_holgura_rle"], n_l, n_t)}
            if c.get("mascara_alcance_rle") is not None:
                ma |= {tuple(x) for x in des_rle(c["mascara_alcance_rle"], n_l, n_t)}
        comps.append(e)
    if hol_top is not None:
        mh |= {tuple(x) for x in des_rle(hol_top, n_l, n_t)}
    if alc_top is not None:
        ma |= {tuple(x) for x in des_rle(alc_top, n_l, n_t)}
    if not mh:
        avisos.append("sin máscara de holgura por celda: valida_c3 no comprueba HOLGURA celda a celda")
    if not ma:
        avisos.append("sin máscara de alcance por celda: valida_c3 no comprueba NO_ALCANZABLE celda a celda")
    r1 = m["reglas"]["R1_alto_exito"]
    # O-1 a (25-nov): por defecto H usa EL MISMO τ que la decisión de C2.5 (docx Step 11.1, H_τ = {z : f(z) ≥ τ}).
    # La regla t* + ECE sólo vale si el mapa declara la alternativa R1_TSTAR_MAS_ECE (decisión de Renxi).
    regla_r1 = r1.get("regla", "R1_TSTAR_MAS_ECE" if r1["tau_alto_exito"] != r1["t_estrella"] else "R1_TAU_C25")
    if regla_r1 == "R1_TAU_C25":
        if r1["tau_alto_exito"] != r1["t_estrella"]:
            sys.exit("adapta_ccm: el mapa dice R1_TAU_C25 pero τ (%r) ≠ t* (%r)" % (r1["tau_alto_exito"], r1["t_estrella"]))
        texto_r1 = ("a grid pose is high-success when the calibrated classifier probability of safe success is at least "
                    "%.4f, which is the classifier's own decision threshold (the classifier decides to cross exactly when "
                    "its probability is at least this value)" % r1["tau_alto_exito"])
    elif regla_r1 == "R1_TSTAR_MAS_ECE":
        texto_r1 = ("a grid pose is high-success when the calibrated classifier probability of safe success is at least "
                    "%.4f (the classifier decision threshold %.4f plus its expected calibration error %.4f on validation "
                    "data)" % (r1["tau_alto_exito"], r1["t_estrella"], r1["ece_d3"]))
        avisos.append("R1 ALTERNATIVA (t* + ECE): no es la H_τ del docx; sólo si Renxi la pidió")
    else:
        sys.exit("adapta_ccm: regla R1 desconocida %r" % regla_r1)
    out = {"format": "ccm_entrada_v1",
           "source": {"ccm1_sha256": L.sha256_fichero(a.ccm), "c25_model_sha256": m["procedencia"].get("c25_sha256"),
                      "d2a_view_sha256": m["procedencia"].get("vista_d2a_sha256"), "threshold": r1["tau_alto_exito"],
                      "classifier_decision_threshold": r1["t_estrella"], "threshold_rule_id": regla_r1,
                      "threshold_rule": texto_r1},
           "grid": {"est_d": sp["d"], "est_l": sp["l"], "est_theta": sp["t"]},
           "components": comps,
           "masks": {"reachable": sorted(list(x) for x in ma) if ma else None,
                     "clearance_ok": sorted(list(x) for x in mh) if mh else None},
           "notes": ["Distances in 'localisation sigma' are normalised by the localisation uncertainty used to build the map.",
                     "Positive est_l points to the robot's left when it faces the doorway."],
           "notes_internas": avisos,
           "seleccion_usada": {"todos_elegibles": a.todos_elegibles, "elegido": sel["elegido"], "orden": sel["orden"]}}
    Path(a.salida).write_text(json.dumps(out))
    print(json.dumps({"salida": a.salida, "seleccionados": sorted(elegidos), "avisos": avisos}, ensure_ascii=False))


if __name__ == "__main__":
    main()
