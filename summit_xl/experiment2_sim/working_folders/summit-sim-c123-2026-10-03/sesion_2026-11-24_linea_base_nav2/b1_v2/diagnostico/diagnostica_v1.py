#!/usr/bin/env python3
"""Diagnóstico del candidato B1 v1 con ruido (encargo b1_v2, ronda 1, 24-nov-2026).

Lee SOLO los registros ya escritos de b1_v1 (D0 r0,15/r0,20, D1, A0) y de verifica_b1v1 (V), sus trazas de verdad, TF y
cmd_vel, y los registros de Nav2. No corre nada. Por ensayo saca:
  · el momento del aborto (literal «Failed to make progress» / «Controller patience exceeded» / fin) y, en los 10 s
    anteriores (la ventana del comprobador de progreso): desplazamiento de la verdad, recorrido, |v| media mandada,
    fracción de muestras de cmd_vel paradas, cambios de signo de ω y de v, y los «No valid trajectories» de DWB con el
    reparto de rechazos por crítico.
  · la pose final en el marco de la puerta, la holgura exacta final contra el mundo y el lado del obstáculo más cercano.
  · el error TF − verdad (lateral, longitudinal, rumbo) al abortar y cuando el centro pasa d = 0,40 m.
  python: ~/golenv/bin/python3 (numpy + PIL; el yaml del mundo se lee a mano)
"""
import glob, json, math, os, re, sys
from collections import Counter, defaultdict
import numpy as np
from PIL import Image

S = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2"
O = (1.7375, -4.275); HL, HW = 0.361, 0.3065
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
RXC = re.compile(r"^(\d\.\d\d): (\w+)/")


class Mundo:
    def __init__(self, d=S + "/verifica_b1v1/mundo"):
        txt = open(d + "/mapa_25mm_vano.yaml").read()
        res = float(re.search(r"resolution: ([\d.]+)", txt).group(1))
        org = [float(v) for v in re.findall(r"^- (-?[\d.]+)", txt, re.M)[:2]]
        img = np.array(Image.open(d + "/mapa_25mm_vano.png").convert("L"), dtype=np.float32)
        sol = np.flipud((255.0 - img) / 255.0 > 0.65)
        ii, jj = np.nonzero(sol); c = np.c_[org[0] + (jj + 0.5) * res, org[1] + (ii + 0.5) * res]
        self.c = c[(c[:, 0] > -1.5) & (c[:, 0] < 4.0) & (c[:, 1] > -8.0) & (c[:, 1] < -2.0)]; self.h = res / 2

    def holgura(self, x, y, yaw):
        """Holgura exacta (como huella_b1) y, del obstáculo más cercano, su posición en el marco del robot."""
        h = self.h; C = self.c[np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < 1.2]
        if len(C) == 0:
            return 9.0, None
        V = np.concatenate([C + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        dx, dy = V[:, 0] - x, V[:, 1] - y; lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
        dd = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)); i = int(dd.argmin())
        return float(dd[i]), (float(lx[i]), float(ly[i]))


def a_puerta(x, y, yaw):
    return y - O[1], x - O[0], (yaw + 90.0 + 180.0) % 360.0 - 180.0


def lee_logs(dirlog):
    ev = []
    for f in sorted(glob.glob(dirlog + "/*.log")):
        nodo = os.path.basename(f)[:-4]; ult = None
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                t = float(m.group(2)); msg = m.group(4)
                mc = RXC.match(msg)
                if mc and m.group(3) == "DWBLocalPlanner":
                    ev.append((t, nodo, "RECHAZO", mc.group(2), float(mc.group(1))))
                else:
                    ev.append((t, nodo, "MSG", msg, None))
    ev.sort(key=lambda e: e[0]); return ev


def fuentes():
    """(registro analizado, carpeta de crudo de su banco)."""
    out = []
    for r in map(json.loads, open(S + "/b1_v1/D0_D1/D0_registros.jsonl")):
        if r["config"].startswith(("r015", "r020")):
            out.append((r, S + "/b1_v1/D0_D1/crudo/" + r["banco"], "D0"))
    for r in map(json.loads, open(S + "/b1_v1/D0_D1/D1_registros.jsonl")):
        if "banco" in r:
            out.append((r, S + "/b1_v1/D0_D1/crudo/" + r["banco"], "D1"))
    for r in map(json.loads, open(S + "/b1_v1/A0_ablacion/A0_registros.jsonl")):
        out.append((r, S + "/b1_v1/A0_ablacion/crudo/" + r["banco"], "A0"))
    for r in map(json.loads, open(S + "/verifica_b1v1/crudo/V_suyo.jsonl")):
        out.append((r, S + "/verifica_b1v1/crudo/" + r["banco"], "V"))
    return out


def cerca(T, t):
    j = int(np.argmin(np.abs(T[:, 0] - t))); return T[j] if abs(T[j, 0] - t) < 0.15 else None


def main():
    M = Mundo(); cache = {}; filas = []
    for r, banco, fase in fuentes():
        if r.get("excluido") or r.get("failure_category") == "salida_infactible":
            continue
        crudo = json.loads(next(l for l in open(banco + "/corridas/" + r["trabajo"] + ".jsonl") if json.loads(l)["trial_id"] == r["trial_id"]))
        tr = json.load(open(banco + "/corridas/" + r["trabajo"] + ".trazas/" + r["trial_id"] + ".json"))
        k = (banco, r["trabajo"])
        if k not in cache:
            cache[k] = lee_logs(banco + "/log/" + r["trabajo"])
        t_env, t0, tfin = crudo["t_envio"], crudo["t0_pared"], crudo["t0_pared"] + crudo["t_s"]
        W = [e for e in cache[k] if t_env - 0.2 <= e[0] <= tfin + 0.3]
        lit = None; t_ab = tfin
        for e in W:
            if e[2] == "MSG" and e[1] == "controller_server" and ("Failed to make progress" in e[3] or "Controller patience exceeded" in e[3]):
                lit = "progreso" if "progress" in e[3] else "paciencia"; t_ab = e[0]
        V = np.array([v[:4] for v in tr["verdad"] if v[0] >= t0 - 0.05]) if tr["verdad"] else np.zeros((0, 4))
        TF = np.array(tr["tf"]) if tr["tf"] else np.zeros((0, 4)); CM = np.array(tr["cmd"]) if tr["cmd"] else np.zeros((0, 3))
        if len(V) < 5:
            continue
        a = t_ab - 10.0
        Vw = V[(V[:, 0] >= a) & (V[:, 0] <= t_ab)]; Cw = CM[(CM[:, 0] >= a) & (CM[:, 0] <= t_ab)] if len(CM) else CM
        desp = float(np.hypot(*(Vw[:, 1:3] - Vw[0, 1:3]).T).max()) if len(Vw) else None
        reco = float(np.hypot(*np.diff(Vw[:, 1:3], axis=0).T).sum()) if len(Vw) > 1 else 0.0
        giro = float(np.abs(((np.diff(Vw[:, 3]) + 180) % 360) - 180).sum()) if len(Vw) > 1 else 0.0
        vmed = float(np.abs(Cw[:, 1]).mean()) if len(Cw) else 0.0
        parado = float(((np.abs(Cw[:, 1]) < 0.01) & (np.abs(Cw[:, 2]) < 0.05)).mean()) if len(Cw) else 1.0
        def cambios(x, umbral):
            s = np.sign(x[np.abs(x) >= umbral]); return int((np.diff(s) != 0).sum()) if len(s) > 1 else 0
        cw = cambios(Cw[:, 2], 0.10) if len(Cw) else 0; cv = cambios(Cw[:, 1], 0.02) if len(Cw) else 0
        nv = [e for e in W if e[2] == "MSG" and e[1] == "controller_server" and "No valid trajectories" in e[3] and a <= e[0] <= t_ab]
        nv_tot = [e for e in W if e[2] == "MSG" and e[1] == "controller_server" and "No valid trajectories" in e[3]]
        rech = defaultdict(float)
        for e in W:
            if e[2] == "RECHAZO" and a <= e[0] <= t_ab:
                rech[e[3]] += e[4]
        # pose al abortar
        vf = V[V[:, 0] <= t_ab][-1]; dF, lF, thF = a_puerta(*vf[1:4]); hF, obs = M.holgura(*vf[1:4])
        tfa = cerca(TF, t_ab) if len(TF) else None
        eF = None
        if tfa is not None:
            eF = (round(tfa[1] - vf[1], 4), round(tfa[2] - vf[2], 4), round(((tfa[3] - vf[3] + 180) % 360) - 180, 2))  # (lateral=x, long=y, rumbo)
        # error TF-verdad cuando la verdad pasa d = 0,40 (aproximación)
        e40 = None
        idx = np.nonzero(V[:, 2] - O[1] <= 0.40)[0]
        if len(idx) and len(TF):
            v40 = V[idx[0]]; t40 = cerca(TF, v40[0])
            if t40 is not None:
                e40 = (round(t40[1] - v40[1], 4), round(t40[2] - v40[2], 4), round(((t40[3] - v40[3] + 180) % 360) - 180, 2))
        # momento en que deja de avanzar: último instante con avance del centro > 2 cm sobre el máximo previo
        sV = -(V[:, 2] - O[1]); smax = np.maximum.accumulate(sV)
        filas.append(dict(trial_id=r["trial_id"], fase=fase, config=r["config"], exito=r["success_label"], cat=r["failure_category"],
                          estado=r["estado"], lit=lit, t_ab=round(t_ab - t0, 2), ruido=r["ruido"], cmd=r["commanded_position_values"],
                          desp10=round(desp, 3) if desp is not None else None, reco10=round(reco, 3), giro10=round(giro, 1), vmed10=round(vmed, 4),
                          parado10=round(parado, 3), cambios_w10=cw, cambios_v10=cv, novalid10=len(nv), novalid_tot=len(nv_tot),
                          rechazo10={k2: round(v2, 2) for k2, v2 in rech.items()},
                          fin=dict(d=round(dF, 3), l=round(lF, 3), th=round(thF, 1), s=round(-dF, 3)), holg_fin=round(hF, 4),
                          obs_fin=[round(obs[0], 3), round(obs[1], 3)] if obs else None, err_tf_fin=eF, err_tf_d40=e40,
                          s_max=r.get("s_max"), holg_min=r.get("minimum_clearance"), err_loc_max=r.get("err_loc_max"), osc=r.get("oscillation_count")))
    out = S + "/b1_v2/diagnostico/diag_v1.jsonl"
    with open(out, "w") as f:
        for x in filas:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print("escrito", out, len(filas))


if __name__ == "__main__":
    main()
