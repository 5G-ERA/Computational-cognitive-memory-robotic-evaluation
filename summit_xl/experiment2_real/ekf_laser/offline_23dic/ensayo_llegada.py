#!/usr/bin/env python3
"""18-dic-2026 · Arnés de la prueba «llegada» (b1_llegada_20261218). ensayo.py y ensayo_v2.py SIN TOCAR (los de la
confirmación de B1 v4 y de la recogida del 25-nov; mismos sha), con OTRO objetivo de Nav2, como celda_obj.py:

  OBJ="x,y,yaw_grados[;x,y,yaw_grados…]" TOPE_S=segundos python3 ensayo_llegada.py …los argumentos de ensayo_v2.py…

Sin OBJ es exactamente ensayo_v2.py (objetivo B, tope 45 s): así corre la pregunta P2 (cruce, pares).
Con OBJ el objetivo es esa pose (P1: una parada antes de la puerta; P3: la parada desde A). Con varias poses separadas
por «;» se mandan en orden, cada una como un NavigateToPose aparte (P3 con punto de paso); si una no acaba SUCCEEDED,
no se manda la siguiente. TOPE_S es obligatorio con OBJ (tope por objetivo; no tiene valor por defecto).
No cambia nada de lo que el banco simula ni de cómo se siembra el ruido. Por ensayo añade «tramos»: por objetivo, estado,
tiempo, pose final de VERDAD y pose final que ve Nav2 (TF), para medir a cuánto queda del punto pedido."""
import os
import celda, ensayo, ensayo_v2

OBJ = os.environ.get("OBJ", "").strip()
if OBJ:
    METAS = [tuple(float(v) for v in m.split(",")) for m in OBJ.split(";") if m.strip()]
    assert METAS and all(len(m) == 3 for m in METAS), "OBJ: x,y,yaw[;x,y,yaw…]"
    ensayo.TOPE = float(os.environ["TOPE_S"])

    class EnsayoLlegada(ensayo_v2.EnsayoV2):
        def plan(self):
            celda.B_XY, celda.B_YAW = METAS[0][:2], METAS[0][2]
            return super().plan()

        def navega_b1(self):
            tramos = []; trazas = []; d = None
            for i, (x, y, yaw) in enumerate(METAS):
                ensayo.B_XY, ensayo.B_YAW = (x, y), yaw
                d = super().navega_b1(); tr = d.pop("_trazas", None); tf = self.tf_pose()
                tramos.append(dict(n=i, objetivo=[x, y, yaw], estado=d.get("estado"), t_s=d.get("t_s"), fin_verdad=d.get("fin_verdad"),
                                   fin_tf=[round(v, 4) for v in tf] if tf else None, t_envio=d.get("t_envio"), t_fin_pared=d.get("t_fin_pared")))
                trazas.append(tr)
                if d.get("estado") != "SUCCEEDED":
                    break
            d["tramos"] = tramos; d["objetivos_pedidos"] = [list(m) for m in METAS]; d["tope_s"] = ensayo.TOPE
            d["_trazas"] = dict(por_tramo=trazas)
            return d

    ensayo.Ensayo = EnsayoLlegada

if __name__ == "__main__":
    ensayo.main()
