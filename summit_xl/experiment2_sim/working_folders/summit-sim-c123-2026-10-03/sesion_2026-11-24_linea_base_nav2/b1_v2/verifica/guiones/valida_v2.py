#!/usr/bin/env python3
"""Comprobación de arranque de un candidato de B1 v2 (24-nov-2026). NO es un ensayo: no manda NavigateToPose.

Con el banco ya arrancado con los parámetros del candidato: pone el robot en la pose de la primera línea de la lista
(ajuste, teletransporte, pose inicial a AMCL y limpieza, como ensayo.py) y pide UNA consulta de plan
(ComputePathToPose) hasta B. Escribe una línea JSON con el estado del plan, su largo y dónde cruza el plano del umbral
(lateral l del plan en y = −4,275 y en y = −4,35, marco de CRITERIOS b1v1 §1). Sirve para saber si el candidato arranca
y tiene plan, y por dónde va el plan, antes de cribar.

  python3 valida_v2.py --lista L.jsonl --salida S.jsonl --config NOMBRE
"""
import argparse, json, math, time
import rclpy
from nav2_msgs.action import ComputePathToPose
import ensayo_v2  # noqa: F401  (sustituye ensayo.Ensayo)
import ensayo
from celda import pose_msg, B_XY, B_YAW

O = ensayo.O


def lateral_en(pts, y0):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if (y1 - y0) * (y2 - y0) <= 0 and y1 != y2:
            u = (y0 - y1) / (y2 - y1); return round(x1 + u * (x2 - x1) - O[0], 4)
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lista", required=True); ap.add_argument("--salida", required=True)
    ap.add_argument("--config", required=True); a = ap.parse_args()
    e = json.loads(open(a.lista).readline())
    rclpy.init(); c = ensayo.Ensayo(); c.gira(2.0)
    r = dict(config=a.config, trial_id=e["trial_id"], hora=time.strftime("%H:%M:%S"), ajuste=c.ajusta(e))
    ok, ch = c.pon(e); c.limpia(); r.update(tele_ok=ok, choque_salida=ch)
    cli = c.cli_plan
    if not cli.wait_for_server(timeout_sec=10):
        r["plan"] = "SIN_SERVIDOR"
    else:
        g = ComputePathToPose.Goal(); g.goal = pose_msg(B_XY[0], B_XY[1], B_YAW, c.get_clock().now().to_msg()); g.use_start = False
        t0 = time.time(); f = cli.send_goal_async(g); rclpy.spin_until_future_complete(c, f, timeout_sec=15); gh = f.result()
        if gh is None or not gh.accepted:
            r["plan"] = "RECHAZADO"
        else:
            res = gh.get_result_async(); rclpy.spin_until_future_complete(c, res, timeout_sec=30)
            if not res.done():
                r["plan"] = "TIEMPO"
            else:
                st = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}.get(res.result().status, str(res.result().status))
                pts = [(q.pose.position.x, q.pose.position.y) for q in res.result().result.path.poses]
                r.update(plan=st, t_plan_s=round(time.time() - t0, 2), plan_puntos=len(pts),
                         plan_largo=round(sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)), 3) if len(pts) > 1 else 0.0,
                         plan_l_umbral=lateral_en(pts, O[1]), plan_l_435=lateral_en(pts, -4.35),
                         plan_l_d040=lateral_en(pts, O[1] + 0.40))
    open(a.salida, "a").write(json.dumps(r, ensure_ascii=False) + "\n"); print(json.dumps(r, ensure_ascii=False), flush=True)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
