#!/usr/bin/env python3
"""23-dic-2026 · como ensayo_llegada.py (18-dic, sin tocar), con UNA diferencia: si un objetivo no acaba SUCCEEDED pero
la pose que ve Nav2 (TF) queda a menos de SIGUE_CERCA metros, se manda el siguiente (lo que hace el kit con
«no dio SUCCEEDED, pero está a d m: lo doy por llegado»). Por tramo apunta además la distancia y el error de rumbo
finales, con la verdad y con la TF. Obligatorios OBJ y TOPE_S."""
import math, os
import celda, ensayo, ensayo_v2

OBJ = os.environ["OBJ"].strip(); CERCA = float(os.environ.get("SIGUE_CERCA", "0"))
METAS = [tuple(float(v) for v in m.split(",")) for m in OBJ.split(";") if m.strip()]
assert METAS and all(len(m) == 3 for m in METAS), "OBJ: x,y,yaw[;x,y,yaw…]"
ensayo.TOPE = float(os.environ["TOPE_S"])


def _err(p, x, y, yaw):
    if not p:
        return None, None
    d = math.hypot(p[0] - x, p[1] - y); e = (p[2] - yaw + 180.0) % 360.0 - 180.0
    return round(d, 3), round(e, 1)


class EnsayoLlegadaZM(ensayo_v2.EnsayoV2):
    def plan(self):
        celda.B_XY, celda.B_YAW = METAS[0][:2], METAS[0][2]
        return super().plan()

    def navega_b1(self):
        tramos = []; trazas = []; d = None
        for i, (x, y, yaw) in enumerate(METAS):
            ensayo.B_XY, ensayo.B_YAW = (x, y), yaw
            d = super().navega_b1(); tr = d.pop("_trazas", None); tf = self.tf_pose()
            dv, ev = _err(d.get("fin_verdad"), x, y, yaw); dt, et = _err(tf, x, y, yaw)
            tramos.append(dict(n=i, objetivo=[x, y, yaw], estado=d.get("estado"), t_s=d.get("t_s"), fin_verdad=d.get("fin_verdad"),
                               fin_tf=[round(v, 4) for v in tf] if tf else None, d_verdad=dv, e_rumbo_verdad=ev, d_tf=dt, e_rumbo_tf=et))
            trazas.append(tr)
            if d.get("estado") != "SUCCEEDED" and not (dt is not None and dt <= CERCA):
                break
        d["tramos"] = tramos; d["objetivos_pedidos"] = [list(m) for m in METAS]; d["tope_s"] = ensayo.TOPE; d["sigue_cerca"] = CERCA
        d["_trazas"] = dict(por_tramo=trazas)
        return d


ensayo.Ensayo = EnsayoLlegadaZM

if __name__ == "__main__":
    ensayo.main()
