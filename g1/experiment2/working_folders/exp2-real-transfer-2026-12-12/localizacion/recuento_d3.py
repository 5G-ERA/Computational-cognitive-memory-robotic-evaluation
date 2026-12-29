#!/usr/bin/env python3
"""Recuento independiente D3: dispersion de localizacion en reposo.

Parte 1: Summit XL fisico, MANIFIESTO_CORTE.json -> validez_percepcion.sigma_xy_m / sigma_yaw_rad
Parte 2: Unitree G1, dataset/*_noise.json -> dispersion de x, y, yaw en las filas.

Solo imprime agregados y la tabla por fichero de la parte 2 (sin filas crudas).
Escribe el resultado en recuento_d3.json junto a este script.
"""
import glob
import json
import math
import os
import sys

import numpy as np

HOME = os.path.expanduser("~")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(OUT_DIR, "recuento_d3.json")

PROHIBIDO = ["reserva", "held", "sellad", "etiquetas", "historia", "referencia",
             "privado", "SIN_ABRIR", "D4_", "d4/"]

PAT1 = os.path.join(HOME, "Documents/_agentes/summit-sim-c123-2026-10-03",
                    "datos_summit_real_2026*", "sombra_2026*", "T*", "MANIFIESTO_CORTE.json")
PAT2 = os.path.join(HOME, "Documents/Computational-cognitive-memory-robotic-evaluation",
                    "dataset", "*_noise.json")


def permitido(p):
    return not any(s in p for s in PROHIBIDO)


def es_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def r(v, n):
    return None if v is None else round(float(v), n)


def mmm(vals, n=4):
    if not vals:
        return {"min": None, "median": None, "max": None}
    a = np.asarray(vals, dtype=float)
    return {"min": r(a.min(), n), "median": r(np.median(a), n), "max": r(a.max(), n)}


# ---------------------------------------------------------------- Parte 1
def parte1():
    todos = sorted(glob.glob(PAT1))
    excl = [p for p in todos if not permitido(p)]
    files = [p for p in todos if permitido(p)]
    fallos = []
    sxy, syaw, tnames, parciales = [], [], [], []
    for p in files:
        tname = os.path.basename(os.path.dirname(p))
        try:
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception as e:  # noqa: BLE001
            fallos.append({"T": tname, "error": type(e).__name__})
            continue
        vp = d.get("validez_percepcion") if isinstance(d, dict) else None
        a = vp.get("sigma_xy_m") if isinstance(vp, dict) else None
        b = vp.get("sigma_yaw_rad") if isinstance(vp, dict) else None
        if es_num(a) and es_num(b):
            sxy.append(float(a))
            syaw.append(float(b))
            tnames.append(tname)
        else:
            parciales.append({"T": tname,
                              "tiene_validez_percepcion": isinstance(vp, dict),
                              "sigma_xy_m_tipo": type(a).__name__,
                              "sigma_yaw_rad_tipo": type(b).__name__})
    res = {
        "patron": PAT1.replace(HOME, "~"),
        "n_ficheros": len(files),
        "n_excluidos_por_ruta_prohibida": len(excl),
        "n_ambos_numericos": len(sxy),
        "T_ambos_numericos": tnames,
        "sin_ambos_numericos": parciales,
        "fallos_lectura": fallos,
        "sigma_xy_m": mmm(sxy, 4),
        "sigma_xy_cm": mmm([v * 100 for v in sxy], 2),
        "sigma_yaw_rad": mmm(syaw, 4),
        "sigma_yaw_deg": mmm([math.degrees(v) for v in syaw], 2),
    }
    return res


# ---------------------------------------------------------------- Parte 2
def parte2():
    todos = sorted(glob.glob(PAT2))
    excl = [p for p in todos if not permitido(p)]
    files = [p for p in todos if permitido(p) and os.path.isfile(p)]
    tabla, fallos = [], []
    for p in files:
        name = os.path.basename(p)
        try:
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception as e:  # noqa: BLE001
            fallos.append({"fichero": name, "error": type(e).__name__})
            continue
        summ = d.get("summary", {}) if isinstance(d, dict) else {}
        rows = d.get("rows", []) if isinstance(d, dict) else []
        if not isinstance(summ, dict):
            summ = {}
        if not isinstance(rows, list):
            rows = []
        ok = [rw for rw in rows if isinstance(rw, dict)
              and es_num(rw.get("x")) and es_num(rw.get("y")) and es_num(rw.get("yaw"))]
        n_desc = len(rows) - len(ok)
        ent = {"fichero": name, "dia": name[:8], "n_filas": len(rows),
               "n_filas_descartadas": n_desc,
               "pose_drift_cm": summ.get("pose_drift_cm") if es_num(summ.get("pose_drift_cm")) else None,
               "loc_mean": summ.get("loc_mean") if es_num(summ.get("loc_mean")) else None,
               "loc_std": summ.get("loc_std") if es_num(summ.get("loc_std")) else None,
               "falta_en_summary": [k for k in ("pose_drift_cm", "loc_mean", "loc_std")
                                    if not es_num(summ.get(k))]}
        n = len(ok)
        if n >= 2:
            x = np.array([rw["x"] for rw in ok], dtype=float)
            y = np.array([rw["y"] for rw in ok], dtype=float)
            yaw = np.rad2deg(np.unwrap(np.deg2rad(np.array([rw["yaw"] for rw in ok], dtype=float))))
            ent.update({
                "n_validas": n,
                "_var_x": float(np.var(x, ddof=1)),
                "_var_y": float(np.var(y, ddof=1)),
                "_var_yaw": float(np.var(yaw, ddof=1)),
                "sd_x_cm": round(float(np.std(x, ddof=1)) * 100, 2),
                "sd_y_cm": round(float(np.std(y, ddof=1)) * 100, 2),
                "sd_yaw_deg": round(float(np.std(yaw, ddof=1)), 2),
                "max_dist_primera_cm": round(float(np.max(np.hypot(x - x[0], y - y[0]))) * 100, 2),
                "rango_yaw_deg": round(float(yaw.max() - yaw.min()), 2),
                # cero exacto = un solo valor distinto en x y en y (np.std de un vector
                # constante puede dar ~2e-16 por redondeo de la media)
                "cero_xy": bool(np.unique(x).size == 1 and np.unique(y).size == 1),
                "n_distintos_x": int(np.unique(x).size),
                "n_distintos_y": int(np.unique(y).size),
                "n_distintos_yaw": int(np.unique(yaw).size),
            })
        else:
            ent.update({"n_validas": n, "_var_x": None, "_var_y": None, "_var_yaw": None,
                        "sd_x_cm": None, "sd_y_cm": None, "sd_yaw_deg": None,
                        "max_dist_primera_cm": None, "rango_yaw_deg": None, "cero_xy": None})
        tabla.append(ent)

    def agregados(sub):
        dias = {}
        for e in sub:
            dias[e["dia"]] = dias.get(e["dia"], 0) + 1
        conv = [e for e in sub if e["_var_x"] is not None]
        dof = sum(e["n_validas"] - 1 for e in conv)

        def pooled(k, escala):
            if dof <= 0:
                return None
            return round(math.sqrt(sum(e[k] * (e["n_validas"] - 1) for e in conv) / dof) * escala, 2)

        md = [e["max_dist_primera_cm"] for e in conv]
        ry = [e["rango_yaw_deg"] for e in conv]
        drift = [e["pose_drift_cm"] for e in sub if e["pose_drift_cm"] is not None]
        lm = [e["loc_mean"] for e in sub if e["loc_mean"] is not None]
        return {
            "n_ficheros": len(sub),
            "por_dia": dict(sorted(dias.items())),
            "pose_drift_cm": mmm(drift, 2),
            "pooled_sd_x_cm": pooled("_var_x", 100),
            "pooled_sd_y_cm": pooled("_var_y", 100),
            "pooled_sd_yaw_deg": pooled("_var_yaw", 1),
            "grados_libertad_pooled": dof,
            "max_dist_primera_cm": {"median": r(np.median(md), 2) if md else None,
                                    "max": r(max(md), 2) if md else None},
            "rango_yaw_deg": {"median": r(np.median(ry), 2) if ry else None,
                              "max": r(max(ry), 2) if ry else None},
            "loc_mean": mmm(lm, 4),
        }

    todos_ag = agregados(tabla)
    cero = [e for e in tabla if e["cero_xy"]]
    sin_cero = [e for e in tabla if not e["cero_xy"]]
    res = {
        "patron": PAT2.replace(HOME, "~"),
        "n_excluidos_por_ruta_prohibida": len(excl),
        "fallos_lectura": fallos,
        "todos": todos_ag,
        "n_ficheros_cero_xy": len(cero),
        "ficheros_cero_xy": [e["fichero"] for e in cero],
        "sin_cero_xy": agregados(sin_cero),
        "tabla": [{k: v for k, v in e.items() if not k.startswith("_")} for e in tabla],
    }
    return res


def main():
    out = {"generado_por": "recuento_d3.py", "parte1_summit_xl": parte1(), "parte2_g1": parte2()}
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    p1 = out["parte1_summit_xl"]
    print("== PARTE 1 ==")
    print(json.dumps(p1, ensure_ascii=False, indent=1))
    p2 = out["parte2_g1"]
    print("== PARTE 2: tabla por fichero ==")
    cols = ["fichero", "n_filas", "n_filas_descartadas", "sd_x_cm", "sd_y_cm", "sd_yaw_deg",
            "max_dist_primera_cm", "rango_yaw_deg", "pose_drift_cm", "loc_mean", "cero_xy",
            "n_distintos_x", "n_distintos_y", "n_distintos_yaw", "falta_en_summary"]
    print("\t".join(cols))
    for e in p2["tabla"]:
        print("\t".join(str(e.get(c)) for c in cols))
    print("== PARTE 2: agregados ==")
    print(json.dumps({k: v for k, v in p2.items() if k != "tabla"}, ensure_ascii=False, indent=1))
    print("escrito:", OUT_JSON.replace(HOME, "~"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
