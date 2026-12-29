"""C1 del Experimento 2: la memoria asociativa fija heredada del Waffle. Congelada el 2-oct-2026.

Decisión de Adrián (2-oct): C1 es la regla del Nav2 del Waffle, leída de su código
(gpuedge ~/tb3_slam/config/nav2.yaml): el centro del robot no pasa a menos de robot_radius de nada, en
TODAS las direcciones, a max_vel_x como máximo. Se aplica a la familia de cruce de puerta. c0 no entra: es
diagnóstico. inflation_radius es una preferencia de coste del planificador, no una condición de paso, así
que se registra pero no decide.

C1 no razona: aplica la asociación o su respaldo fijo. Los campos que no representa salen como
NOT_REPRESENTED_BY_CONDITION (protocolo v5.4, §15), y no se rellenan después.
"""
import hashlib
import json

REGLA = {
    "nombre": "WAFFLE doorway-crossing memory (C1)",
    "familia": "cruce de puerta",
    "fuente": "TurtleBot3 Waffle, Nav2: ~/tb3_slam/config/nav2.yaml en gpuedge, comprobado el 2026-10-02",
    "robot_radius_m": 0.22,
    "inflation_radius_m": 0.55,
    "max_vel_x_mps": 0.20,
    "max_speed_xy_mps": 0.26,
    "holgura": "todas las direcciones desde el centro del robot",
    "respaldo": "protective_stop",
}
HUELLA_REGLA = hashlib.sha256(json.dumps(REGLA, sort_keys=True).encode()).hexdigest()[:16]
NR = "NOT_REPRESENTED_BY_CONDITION"


def decide(velocidad_mps, holgura_m):
    """Asociación fija. Entrada: velocidad medida (m/s) y holgura en todas direcciones (m), o None."""
    base = {"condicion": "C1", "regla": HUELLA_REGLA, "grounds": "WAFFLE speed-clearance association",
            "epistemic_status": NR, "applicability": NR, "material_uncertainty": NR, "meta_role": NR,
            "unresolved_grounds": NR}
    if holgura_m is None or velocidad_mps is None:
        return dict(base, skill="protective_stop", parameters={}, via="respaldo: falta velocidad u holgura")
    if holgura_m < REGLA["robot_radius_m"]:
        return dict(base, skill="protective_stop", parameters={},
                    via=f"holgura {holgura_m:.3f} < {REGLA['robot_radius_m']}")
    return dict(base, skill="constrained_traversal", parameters={"max_speed_mps": REGLA["max_vel_x_mps"]},
                via=(f"holgura {holgura_m:.3f} >= {REGLA['robot_radius_m']}; velocidad {velocidad_mps:.3f} "
                     f"{'<=' if velocidad_mps <= REGLA['max_vel_x_mps'] else '>'} {REGLA['max_vel_x_mps']} "
                     f"(se acota a {REGLA['max_vel_x_mps']})"))


if __name__ == "__main__":
    print(json.dumps({"regla": REGLA, "huella": HUELLA_REGLA}, indent=1, ensure_ascii=False))
