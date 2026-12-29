#!/usr/bin/env python3
"""¿Qué incertidumbre de localización tiene el G1 REAL? Lo que dicen sus travesías guardadas (30-nov-2026).

Corre en gpuedge, en SÓLO LECTURA sobre ~/Documents/G1_UNITREE_ROBOT_META_REASONING/dataset, y escribe únicamente agregados (ningún
dato crudo de pose) en la carpeta que se le dé. Lo pidió Adrián el 30-nov: «que dicen los cientos de datos q tenemos guardados?».

QUÉ SE COGE (por NOMBRE antes de abrir nada): travesías «AAAAMMDD_HHMMSS_ours_X.json». Se EXCLUYEN por fecha, sin abrirlas:
  20261117 y 20261118 (ese día hay bloques GUARDADOS del Experimento 2 que no se abren), 20261123 (sesión del Summit XL, que
  escribe con el mismo esquema) y 20261130 (hoy: G1 simulado). Después, de las abiertas, sólo las del G1 REAL: env == "real" y
  telemetría con campos de piernas («legtau» o «gait»), que el Summit no tiene.

QUÉ SE MIDE, por travesía:
  1. pose_cov: si el G1 manda alguna vez una covarianza distinta de cero (el código dice que la manda a 0, g1_goto.py:1460).
  2. saltos de relocalización (eventos «reloc_jump», con su distancia, g1_goto.py:2097).
  3. temblor de la pose con el robot PARADO: tramos de ≥ 2 s seguidos con la orden a cero y la velocidad medida < 0,03 m/s; en cada
     tramo, la desviación típica de x, y (σpos = √(σx²+σy²)) y del rumbo (σθ). Mezcla el ruido de la localización con el balanceo
     del cuerpo de pie: es una medida de la pose que ve el robot, no de su error frente a la verdad, que no hay.
  4. loc_match (fracción del láser que casa con el mapa de referencia) y loc_conf, por muestra.

    /usr/bin/python3 incertidumbre_g1.py DATASET SALIDA
"""
import json
import math
import os
import re
import statistics
import sys

EXCLUIR = ("20261117", "20261118", "20261123", "20261130")
PAT = re.compile(r"^(\d{8})_(\d{6})_ours_([A-Z]+)\.json$")


def cuantiles(v, ps=(0.5, 0.9, 0.99)):
    v = sorted(x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x)))
    if not v:
        return None
    out = dict(n=len(v), min=round(v[0], 5), max=round(v[-1], 5))
    for p in ps:
        k = min(len(v) - 1, max(0, int(round(p * (len(v) - 1)))))
        out["p%d" % int(p * 100)] = round(v[k], 5)
    return out


def sd_circ_deg(a):
    s = sum(math.sin(math.radians(x)) for x in a) / len(a); c = sum(math.cos(math.radians(x)) for x in a) / len(a)
    R = min(1.0, math.hypot(s, c))
    return math.degrees(math.sqrt(max(0.0, -2.0 * math.log(R)))) if R > 0 else 180.0


def tramos_parado(S, vmax=0.03, dur=2.0):
    seg, out = [], []
    for s in S:
        cmd = s.get("cmd") or []
        quieto = (isinstance(cmd, list) and all(abs(float(c or 0)) < 1e-9 for c in cmd)
                  and s.get("spd") is not None and abs(float(s["spd"])) < vmax)
        if quieto:
            seg.append(s)
        else:
            if seg and seg[-1]["t"] - seg[0]["t"] >= dur:
                out.append(seg)
            seg = []
    if seg and seg[-1]["t"] - seg[0]["t"] >= dur:
        out.append(seg)
    return out


def main():
    D, OUT = sys.argv[1], sys.argv[2]
    os.makedirs(OUT, exist_ok=True)
    nombres = sorted(n for n in os.listdir(D) if PAT.match(n))
    vistos = dict(por_nombre=len(nombres), excluidos_por_fecha=0, abiertos=0, no_real=0, no_g1=0, vacias=0, ilegibles=0, usados=0)
    filas, sig_pos, sig_yaw, excur, saltos, n_saltos, lm, lc, covnz, fechas = [], [], [], [], [], [], [], [], 0, []
    sig1, sy1 = [], []
    for n in nombres:
        m = PAT.match(n)
        if m.group(1) in EXCLUIR and os.environ.get("INCERT_CARPETA_ABIERTA") != "1":   # =1 sólo para una carpeta de travesías ABIERTAS nombrada a mano
            vistos["excluidos_por_fecha"] += 1
            continue
        vistos["abiertos"] += 1
        try:
            r = json.load(open(os.path.join(D, n)))
        except Exception:                                   # noqa: BLE001
            vistos["ilegibles"] += 1
            continue
        if r.get("env") != "real":
            vistos["no_real"] += 1
            continue
        T = r.get("telemetry") or []
        if not (r.get("env_g1") or {}).get("G1_SETUP") and not any(isinstance(h, dict) and ("legtau" in h or "gait" in h) for h in T[:20]):
            vistos["no_g1"] += 1                            # ni variables de la pila del G1 ni telemetría de piernas
            continue
        if not (r.get("samples") or []):
            vistos["vacias"] += 1                           # travesía sin muestras (no llegó a arrancar)
            continue
        vistos["usados"] += 1
        fechas.append(m.group(1))
        S = r.get("samples") or []
        nz = sum(1 for h in T if isinstance(h, dict) and isinstance(h.get("pose_cov"), list) and any(abs(float(c or 0)) > 0 for c in h["pose_cov"]))
        covnz += nz
        js = [float(e.get("dist")) for e in (r.get("events") or []) if e.get("kind") == "reloc_jump" and e.get("dist") is not None]
        saltos += js; n_saltos.append(len(js))
        lm += [float(s["loc_match"]) for s in S if s.get("loc_match") is not None]
        lc += [float(s["loc_conf"]) for s in S if s.get("loc_conf") is not None]
        for dur in (1.0,):                                  # tramos de 1 s o más (el G1 casi nunca para 2 s en marcha)
            for seg in tramos_parado(S, dur=dur):
                xs = [s["x"] for s in seg]; ys = [s["y"] for s in seg]
                sig1.append(math.sqrt(statistics.pvariance(xs) + statistics.pvariance(ys))); sy1.append(sd_circ_deg([s["yaw"] for s in seg]))
        sp, sy, ex = [], [], []
        for seg in tramos_parado(S):
            xs = [s["x"] for s in seg]; ys = [s["y"] for s in seg]
            mx, my = statistics.fmean(xs), statistics.fmean(ys)
            sp.append(math.sqrt(statistics.pvariance(xs) + statistics.pvariance(ys)))
            sy.append(sd_circ_deg([s["yaw"] for s in seg]))
            ex.append(max(math.hypot(x - mx, y - my) for x, y in zip(xs, ys)))
        sig_pos += sp; sig_yaw += sy; excur += ex
        filas.append(dict(fichero=n, fecha=m.group(1), muestras=len(S), tramos_parado=len(sp),
                          sigma_pos_mediana=None if not sp else round(statistics.median(sp), 4),
                          sigma_yaw_mediana=None if not sy else round(statistics.median(sy), 3),
                          saltos_reloc=len(js), salto_max_m=None if not js else round(max(js), 3),
                          pose_cov_no_cero=nz, resultado=r.get("result")))
    res = dict(vistos=vistos, fechas=dict(primera=min(fechas) if fechas else None, ultima=max(fechas) if fechas else None,
                                          dias=len(set(fechas))),
               pose_cov_filas_no_cero=covnz,
               temblor_parado=dict(tramos=len(sig_pos), sigma_pos_m=cuantiles(sig_pos), sigma_yaw_deg=cuantiles(sig_yaw),
                                   excursion_max_m=cuantiles(excur)),
               temblor_parado_1s=dict(tramos=len(sig1), sigma_pos_m=cuantiles(sig1), sigma_yaw_deg=cuantiles(sy1)),
               saltos_reloc=dict(travesias_con_alguno=sum(1 for k in n_saltos if k), total=len(saltos), dist_m=cuantiles(saltos),
                                 por_travesia=cuantiles([float(k) for k in n_saltos])),
               loc_match=cuantiles(lm, (0.01, 0.1, 0.5)), loc_conf=cuantiles(lc, (0.01, 0.1, 0.5)),
               guarda_del_supervisor=dict(sigma_pos_max_m=0.11154918217895692, sigma_yaw_max_deg=5.7514314146889625,
                                          fuente="config_runtime_p99_D2A.json: p99 de la recogida v2 del Summit simulado"))
    json.dump(res, open(os.path.join(OUT, "incertidumbre_g1.json"), "w"), indent=1, ensure_ascii=False)
    with open(os.path.join(OUT, "incertidumbre_g1_por_travesia.jsonl"), "w") as f:
        for x in filas:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
