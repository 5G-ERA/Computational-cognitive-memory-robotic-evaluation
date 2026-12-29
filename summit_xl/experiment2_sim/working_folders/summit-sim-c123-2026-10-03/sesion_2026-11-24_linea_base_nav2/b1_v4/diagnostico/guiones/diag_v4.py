#!/usr/bin/env python3
"""Diagnóstico b1_v4 (25-nov-2026): una fila por ensayo con lo que hace falta para ver la parada. Lee las trazas de
ensayo_v4.py (.json + .npz) y los registros de Nav2 del trabajo. No decide el desenlace (eso es analiza_v3.py, sin tocar).

  python3 diag_v4.py SALIDA.jsonl BANCO:TRABAJO [...]      (MUNDO_B1 = ruta del mundo si no es la de «principal»)
  FIGURAS=DIR  dibuja el costmap local y la huella en el último ciclo de cada ensayo que no llega (y de los que se pidan
               con FIGURAS_TODOS=1)

Campos (todos medidos en las trazas; el progreso es una RECONSTRUCCIÓN del SimpleProgressChecker con la pose de AMCL):
  l_umbral_cm, th_umbral, t_umbral     lateral (x − 1,7375) y rumbo (+90) de la VERDAD cuando el centro pasa y −4,275
  s_max                                 avance máximo del centro pasado el umbral (m)
  ev_n, ev_sin_validas                  ciclos de DWB registrados y cuántos con 0 trayectorias válidas
  vmax_legal_med_post                   mediana, pasado el umbral, de la vx máxima entre las trayectorias legales
  lento_s                               segundos con cmd_vel_nav |v| < 0,03 m/s pasado el umbral y antes de llegar
  prog_hueco_max_s, prog_aborto_t       mayor tiempo sin moverse 0,5 m desde la referencia (reconstruido) y, si pasa de
                                        10 s, cuándo (desde el envío)
  t_log_progreso                        «Failed to make progress» del controller_server (desde el envío), si lo hay
  eamcl_*                               error de AMCL (TF que usa Nav2 − verdad) en el umbral y en el aborto (cm, grados)
  aborto_*                              en el último costmap antes del fin: celdas letales a < 6 cm de la huella CON
                                        padding (0,762 × 0,653) puesta en la pose de AMCL, por lado (delante, detrás,
                                        izquierda, derecha del robot), y la distancia mínima
"""
import glob, json, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from huella_b1 import Mundo, esquinas

O = (1.7375, -4.275)
PAD = 0.02; HLp, HWp = 0.361 + PAD, 0.3065 + PAD
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
FIG = os.environ.get("FIGURAS"); FIG_TODOS = os.environ.get("FIGURAS_TODOS") == "1"
M = Mundo(os.environ.get("MUNDO_B1") or None)


def lee_logs(d):
    ev = []
    for f in glob.glob(d + "/*.log"):
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), m.group(3), m.group(4)))
    return sorted(ev)


def en(S, t, i):
    ts = S[:, 0]; k = int(np.clip(np.searchsorted(ts, t), 0, len(S) - 1)); return S[k, i]


def huella_lado(x, y, yaw, celdas):
    """Celdas (N,2) en el marco del robot: lado y distancia a la huella con padding."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx, dy = celdas[:, 0] - x, celdas[:, 1] - y
    lx, ly = dx * c + dy * s, -dx * s + dy * c
    d = np.hypot(np.maximum(np.abs(lx) - HLp, 0), np.maximum(np.abs(ly) - HWp, 0))
    dentro = (np.abs(lx) <= HLp) & (np.abs(ly) <= HWp)
    lado = np.where(np.abs(lx) - HLp >= np.abs(ly) - HWp, np.where(lx > 0, "delante", "detras"), np.where(ly > 0, "izquierda", "derecha"))
    return d, lado, dentro, lx, ly


def progreso(T, t_envio, t_fin, radio=0.5, plazo=10.0):
    """Reconstrucción del SimpleProgressChecker: referencia en el envío; se renueva cuando la pose se aleja > radio."""
    P = T[(T[:, 0] >= t_envio) & (T[:, 0] <= t_fin)]
    if not len(P):
        return None, None, []
    bt, bx, by = P[0, 0], P[0, 1], P[0, 2]; hueco = 0.0; aborto = None; resets = [(bt - t_envio, bx, by)]
    for t, x, y, _ in P:
        if math.hypot(x - bx, y - by) > radio:
            bt, bx, by = t, x, y; resets.append((t - t_envio, x, y))
        hueco = max(hueco, t - bt)
        if aborto is None and t - bt > plazo:
            aborto = t - t_envio
    return round(hueco, 2), (round(aborto, 2) if aborto else None), resets


def dibuja(ruta, tid, cm, org, xa, ya, yawa, xv, yv, yawv, titulo):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5, 7))
    r = org[2]; H, W = cm.shape
    ext = [org[0], org[0] + W * r, org[1], org[1] + H * r]
    img = np.where(cm == 100, 1.0, np.where(cm < 0, 0.3, 0.0))
    ax.imshow(img, origin="lower", extent=ext, cmap="Greys", vmin=0, vmax=1, interpolation="nearest")
    C = M.c; sel = (C[:, 0] > ext[0]) & (C[:, 0] < ext[1]) & (C[:, 1] > ext[2]) & (C[:, 1] < ext[3])
    ax.plot(C[sel, 0], C[sel, 1], "s", ms=2.0, mfc="none", mec="tab:blue", mew=0.4, label="mundo (verdad)")
    for (x, y, yaw, hl, hw, col, et) in ((xa, ya, yawa, HLp, HWp, "tab:red", "huella+padding en pose AMCL"),
                                         (xv, yv, yawv, 0.361, 0.3065, "tab:green", "huella real (verdad)")):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        P = np.array([(hl, -hw), (hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw)])
        ax.plot(x + P[:, 0] * c - P[:, 1] * s, y + P[:, 0] * s + P[:, 1] * c, color=col, lw=1.2, label=et)
        ax.annotate("", xy=(x + 0.3 * c, y + 0.3 * s), xytext=(x, y), arrowprops=dict(arrowstyle="->", color=col))
    ax.axhline(-4.090, color="tab:orange", lw=0.6, ls="--"); ax.axhline(-4.440, color="tab:orange", lw=0.6, ls="--")
    ax.set_xlim(max(ext[0], xv - 1.0), min(ext[1], xv + 1.0)); ax.set_ylim(max(ext[2], yv - 1.2), min(ext[3], yv + 1.0))
    ax.set_aspect("equal"); ax.set_title(titulo, fontsize=8); ax.legend(fontsize=6, loc="upper right")
    ax.set_xlabel("x (m, robot_map)"); ax.set_ylabel("y (m)")
    fig.tight_layout(); fig.savefig(os.path.join(ruta, tid + ".png"), dpi=130); plt.close(fig)


def analiza(banco, trabajo):
    C = os.path.join(banco, "corridas"); ev = lee_logs(os.path.join(banco, "log", trabajo)); out = []
    for l in open(os.path.join(C, trabajo + ".jsonl")):
        r = json.loads(l); tid = r["trial_id"]
        fj = os.path.join(C, trabajo + ".trazas", tid + ".json"); fz = fj[:-5] + ".npz"
        if not os.path.exists(fj):
            out.append(dict(id=tid, estado=r.get("estado"), sin_traza=True)); continue
        tr = json.load(open(fj)); z = np.load(fz) if os.path.exists(fz) else None
        t0 = r["t_envio"]; tf = r["t_fin_pared"]
        V = np.array([v[:4] for v in tr["verdad"]]); T = np.array(tr["tf"])
        o = dict(id=tid, trabajo=trabajo, banco=os.path.basename(banco), puesto=r["sorteo"].get("puesto"), rep=r["sorteo"].get("rep"),
                 estado=r["estado"], t_s=r["t_s"], ini_amcl=r.get("ini_amcl"), traza4=r.get("traza4"))
        k = next((i for i in range(1, len(V)) if V[i - 1, 2] > O[1] >= V[i, 2]), None)
        if k is not None:
            o.update(t_umbral=round(V[k, 0] - t0, 2), l_umbral_cm=round((V[k, 1] - O[0]) * 100, 2), th_umbral=round(V[k, 3] + 90, 2))
            tu = V[k, 0]
            o["eamcl_umbral"] = [round((en(T, tu, 1) - V[k, 1]) * 100, 2), round((en(T, tu, 2) - V[k, 2]) * 100, 2), round(en(T, tu, 3) - V[k, 3], 2)]
        else:
            tu = None
        o["s_max"] = round(float(-(V[:, 2].min() - O[1])), 3)
        # registros de Nav2 en la ventana del ensayo
        W = [e for e in ev if t0 - 0.2 <= e[0] <= tf + 0.2]
        prog = [e[0] - t0 for e in W if "Failed to make progress" in e[2]]
        o["t_log_progreso"] = round(prog[0], 2) if prog else None
        o["n_log_sin_validas"] = sum(1 for e in W if e[1] == "DWBLocalPlanner" and e[2].startswith("No valid trajectories"))
        o["t_log_sin_validas"] = [round(e[0] - t0, 2) for e in W if e[1] == "DWBLocalPlanner" and e[2].startswith("No valid trajectories")]
        o["log_criticos"] = sorted({e[2].split(":")[1].split("/")[0].strip() for e in W if re.match(r"^\d\.\d\d: ", e[2])})
        hueco, aborto, resets = progreso(T, t0, tf)
        o.update(prog_hueco_max_s=hueco, prog_aborto_t=aborto, prog_resets=[round(x[0], 2) for x in resets])
        if z is not None:
            cmd = z["cmdnav"]
            if tu is not None and len(cmd):
                post = cmd[(cmd[:, 0] >= tu)]
                fin_mov = r["t_fin_pared"]
                o["lento_s"] = round(float(np.sum(np.abs(post[:, 1]) < 0.03)) * 0.05, 2)
            if "ev_t" in z.files and len(z["ev_t"]):
                tot = z["ev_tot"]; vx = z["ev_vx"]; legal = tot >= 0
                nv = legal.sum(1); o["ev_n"] = int(len(nv)); o["ev_sin_validas"] = int((nv == 0).sum())
                vm = np.where(legal, vx, -9).max(1)
                if tu is not None:
                    sel = z["ev_t"] >= tu
                    if sel.any():
                        o["vmax_legal_med_post"] = round(float(np.median(vm[sel])), 3)
                        o["frac_legales_post"] = round(float(np.mean(nv[sel] / legal.shape[1])), 3)
            # último costmap antes del fin: qué letales rodean a la huella con padding en la pose de AMCL
            if "cm_g" in z.files and len(z["cm_t"]):
                tl = r["t_envio"] + (o["t_log_progreso"] if o["t_log_progreso"] else r["t_s"]) - 0.05
                i = int(np.clip(np.searchsorted(z["cm_t"], tl) - 1, 0, len(z["cm_t"]) - 1))
                g = z["cm_g"][i]; org = z["cm_o"][i]; rr = org[2]
                ii, jj = np.nonzero(g == 100); cel = np.c_[org[0] + (jj + 0.5) * rr, org[1] + (ii + 0.5) * rr]
                ta = z["cm_t"][i]; xa, ya, yawa = en(T, ta, 1), en(T, ta, 2), en(T, ta, 3)
                xv, yv, yawv = en(V, ta, 1), en(V, ta, 2), en(V, ta, 3)
                o["aborto_t"] = round(ta - t0, 2); o["aborto_pose_amcl"] = [round(xa, 4), round(ya, 4), round(yawa, 2)]
                o["aborto_pose_verdad"] = [round(xv, 4), round(yv, 4), round(yawv, 2)]
                o["eamcl_aborto"] = [round((xa - xv) * 100, 2), round((ya - yv) * 100, 2), round(yawa - yawv, 2)]
                if len(cel):
                    d, lado, dentro, lx, ly = huella_lado(xa, ya, yawa, cel)
                    cerca = (d < 0.06) & ~dentro
                    o["aborto_letales_cerca"] = {s: [int(((lado == s) & cerca).sum()), round(float(d[(lado == s) & ~dentro].min()) * 100, 2) if ((lado == s) & ~dentro).any() else None]
                                                 for s in ("delante", "detras", "izquierda", "derecha")}
                    o["aborto_letales_dentro"] = int(dentro.sum())
                    # ¿son pared de verdad? cada letal cercana, en el marco del robot (pose AMCL), frente a las celdas del
                    # mundo en el marco del robot (pose de la VERDAD): distancia a la celda del mundo más cercana
                    cw = M.c[np.hypot(M.c[:, 0] - xv, M.c[:, 1] - yv) < 1.5]
                    dw, ladow, dentrow, lxw, lyw = huella_lado(xv, yv, yawv, cw)
                    o["aborto_holgura_pad_mundo_cm"] = round(float(dw[~dentrow].min()) * 100, 2) if (~dentrow).any() else None
                    o["aborto_holgura_pad_costmap_cm"] = round(float(d[~dentro].min()) * 100, 2) if (~dentro).any() else None
                    sel = np.flatnonzero(cerca)
                    if len(sel) and len(cw):
                        dd = np.array([np.hypot(lxw - lx[q], lyw - ly[q]).min() for q in sel])
                        o["aborto_fantasmas"] = int((dd > 0.035).sum()); o["aborto_cerca_n"] = int(len(sel))
                        o["aborto_fantasma_max_cm"] = round(float(dd.max()) * 100, 2)
                o["holgura_verdad_aborto_cm"] = round(M.holgura(xv, yv, yawv) * 100, 2)
                if FIG and (FIG_TODOS or r["estado"] != "SUCCEEDED"):
                    os.makedirs(FIG, exist_ok=True)
                    dibuja(FIG, tid, g, org, xa, ya, yawa, xv, yv, yawv,
                           "%s · %s · t %.1f s tras el envío\nrojo: huella+padding en la pose de AMCL · verde: huella real · gris: costmap local" % (tid, r["estado"], ta - t0))
        out.append(o)
    return out


if __name__ == "__main__":
    todos = []
    for arg in sys.argv[2:]:
        b, t = arg.split(":"); todos += analiza(b, t)
    with open(sys.argv[1], "w") as f:
        for o in todos:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print("escrito %s · %d ensayos" % (sys.argv[1], len(todos)))
