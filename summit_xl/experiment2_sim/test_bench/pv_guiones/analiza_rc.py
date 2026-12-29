#!/usr/bin/env python3
"""Registro mínimo de §7.5 para la recogida principal (25-nov-2026). NUNCA sobre D4 (se niega si la ruta lo es).

Etiqueta y categoría: analiza_v3.analiza() SIN tocar (HOLGURA_ZONA=cruce: éxito seguro v3 de CRITERIOS_V3 §2, que es la
regla de cruce congelada con B1). Encima añade, sin cambiar la etiqueta:
  · door_width / door_position / door_orientation de la puerta real fija (0,742 m jamba a jamba; paso libre 0,725 m)
  · left_clearance / right_clearance ESTIMADAS (entrada de política): distancia exacta de la huella sin padding, en la pose
    estimada del instante de clasificación, a las celdas ocupadas del MAPA de Nav2 (mapa_robot, 5 cm) a la izquierda
    (y_robot > 0) y a la derecha (y_robot < 0) del robot, a ≤ 1,2 m del centro. Y las mismas con la verdad y el mundo
    (no son entrada: diagnóstico).
  · success_label_sin_holgura (informativa): la de v3 sin la condición de 1 cm en el cruce.
  · salud del banco (salud_rc.py) y qué campos son entrada de política.
  · versión FINAL: los ensayos que bucle_rc.py dejó en excluidos_sistema.txt (señal de sistema dos veces) salen como
    cat. 10 excluidos; «barrido_en_clasificacion» pasa como entrada CANDIDATA (no entra en la vista de política);
    máquina, host, celda, partición y trial_id son no-entrada. La vista para C2/C2.5 la hace vista_politica.py.
  · V2 (26-nov-2026, Renxi I165): pasa «laser_v2» (sha del simulador, ajuste enviado, eco y sesgo de la lista) como
    no-entrada; sesgo_rango debe salir 0 en todas las filas.
  MUNDO_B1=… MAPA_NAV=… python3 analiza_rc.py SALIDA.jsonl DIR_BANCO:TRABAJO [...]
"""
import json, math, os, sys
import numpy as np, yaml
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analiza_v3 as AV
import salud_rc
from huella_b1 import HL, HW, esquinas, de_puerta

VETO = ("reserva", "sellad")
ENTRADA_POLITICA = ("robot_estimated_position_values", "localisation_covariance", "left_clearance", "right_clearance",
                    "approach_velocity", "angular_velocity")
NO_ENTRADA = ("commanded_position_values", "achieved_ground_truth_values", "random_seed", "ruido", "door_width", "door_position",
              "door_orientation", "success_label", "failure_category", "crossing_time", "minimum_clearance", "path_length",
              "recovery_count", "replanning_count", "oscillation_count", "system_failure_flag", "clearance_truth",
              "trial_id", "celda", "particion", "subconjunto", "maquina", "host", "region_sesgo", "sesgo_rango",
              "classification_timestamp", "success_label_sin_holgura", "laser_v2")
ENTRADA_CANDIDATA = ("barrido_en_clasificacion",)


class Celdas:
    def __init__(self, ruta):
        y = yaml.safe_load(open(ruta))
        img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=np.float32)
        sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
        self.res = float(y["resolution"]); ox, oy = y["origin"][:2]
        ii, jj = np.nonzero(sol); self.c = np.c_[ox + (jj + 0.5) * self.res, oy + (ii + 0.5) * self.res]

    def lados(self, x, y, yaw, radio=1.2):
        h = self.res / 2; C = self.c[np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < radio]
        if len(C) == 0:
            return None, None
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        lyc = -(C[:, 0] - x) * sy + (C[:, 1] - y) * cy
        E = esquinas(x, y, yaw); res = []
        for lado in (lyc > 0, lyc < 0):
            S = C[lado]
            if len(S) == 0:
                res.append(None); continue
            V = np.concatenate([S + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
            dx, dy = V[:, 0] - x, V[:, 1] - y; lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
            d1 = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)).min()
            d2 = min(np.hypot(np.maximum(np.abs(e[0] - S[:, 0]) - h, 0), np.maximum(np.abs(e[1] - S[:, 1]) - h, 0)).min() for e in E)
            res.append(round(float(min(d1, d2)), 4))
        return res[0], res[1]


def main():
    out = sys.argv[1]; args = sys.argv[2:]
    if any(v in out.lower() or any(v in a.lower() for a in args) for v in VETO):
        sys.exit("analiza_rc.py no se corre sobre D4 ni sobre nada sellado")
    pral = os.path.expanduser("~/summit_sesiones/prep_20261124_ajuste/principal")
    mapa = Celdas(os.environ.get("MAPA_NAV") or pral + "/mapa_robot/rbk_2026_09_17_16_23_20.yaml")
    mundo = Celdas(os.environ.get("MUNDO_B1") or pral + "/mapa_fino/mapa_25mm_vano.yaml")
    todos = []
    for arg in args:
        banco, trabajo = arg.split(":")
        S = {s["trial_id"]: s for s in salud_rc.salud(os.path.join(banco, "corridas"), os.path.join(banco, "log"), trabajo)}
        crudo = {json.loads(l)["trial_id"]: json.loads(l) for l in open(os.path.join(banco, "corridas", trabajo + ".jsonl"))}
        fx = os.path.join(banco, "excluidos_sistema.txt")
        excl = {l.split()[0] for l in open(fx) if l.strip()} if os.path.exists(fx) else set()
        for rec in AV.analiza(banco, trabajo):
            r = crudo[rec["trial_id"]]; s = r["sorteo"]
            rec.update(B1_version=s.get("B1_version", rec["B1_version"]), door_width=0.742, door_free_width=0.725,
                       door_nota="puerta real fija (cinta 0,742 m jamba a jamba; paso libre del mundo 0,725 m); no se varía (PLAN §2)",
                       particion=s.get("particion"), subconjunto=s.get("subconjunto"), celda=s.get("celda"), maquina=s.get("maquina"),
                       host=r.get("host"), sesgo_rango=s.get("sesgo_rango"), region_sesgo=s.get("region_sesgo"), salud=S.get(rec["trial_id"]))
            est = rec.get("robot_estimated_position_values"); ver = rec.get("verdad_en_clasificacion")
            if est:
                rec["left_clearance"], rec["right_clearance"] = mapa.lados(*de_puerta(est["d"], est["l"], est["t"]))
            if ver:
                lt, rt = mundo.lados(*de_puerta(ver["d"], ver["l"], ver["t"])); rec["clearance_truth"] = dict(left=lt, right=rt)
            if not rec.get("excluido"):
                rec["success_label_sin_holgura"] = bool(rec["huella_pasada"] and rec["crossing_time"] is not None and rec["crossing_time"] <= AV.T_PASA
                                                         and rec["llega_B"] and not rec["choque"])
            rec["barrido_en_clasificacion"] = r.get("barrido_en_clasificacion")
            rec["laser_v2"] = r.get("laser_v2")
            if rec["trial_id"] in excl and not rec.get("excluido"):
                rec.update(failure_category=10, system_failure_flag=True, excluido=True,
                           motivo_sistema="señal de sistema dos veces (salud_rc): %s" % (S.get(rec["trial_id"]) or {}).get("senal_sistema"))
            rec["entrada_politica"] = list(ENTRADA_POLITICA); rec["no_entrada"] = list(NO_ENTRADA)
            rec["entrada_candidata"] = list(ENTRADA_CANDIDATA)
            todos.append(rec)
    with open(out, "w") as f:
        for r in todos:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("escrito %s · %d registros" % (out, len(todos)))


if __name__ == "__main__":
    main()
