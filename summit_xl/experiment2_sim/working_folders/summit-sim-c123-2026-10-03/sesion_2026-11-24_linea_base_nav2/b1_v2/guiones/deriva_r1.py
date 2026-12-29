#!/usr/bin/env python3
"""Candidatos de la ronda 1 de B1 v2 (24-nov-2026), derivados por script del canónico de B1 v1 y con SÓLO los cambios
escritos aquí. Necesita PyYAML (corre en gpuedge o en el contenedor de la A6000; el Mac no lo tiene).

  python3 deriva_r1.py V1.canon.yaml DIR_PARAMS DIR_DIFFS

Comprueba que leer y volver a escribir el v1 da el mismo sha256 (2dd3222e…15b1): así el diff de cada candidato sólo
lleva sus cambios. Escribe DIR_PARAMS/<id>.yaml, DIR_DIFFS/<id>.diff (frente a v1 y frente a su base) y
DIR_PARAMS/MANIFIESTO.json (id, base, sha256, cambios y su porqué general).

Escalera: primero se quitan los ajustes que dejan entrar el ruido del láser en la respuesta (A1–A3); después, sobre
A3, se atacan las paradas antes del umbral («Failed to make progress») (P1–P6). Nada de AMCL cambia en ningún
candidato. Nada depende de la geometría de esta puerta: ni mapa, ni waypoints, ni zonas.
"""
import copy, difflib, hashlib, io, json, os, sys
import yaml

SHA_V1 = "2dd3222e0be0597d837719cd01a3bfb6ba19f35e75680307d6837366f38b15b1"
LC = ("local_costmap", "local_costmap", "ros__parameters")
GC = ("global_costmap", "global_costmap", "ros__parameters")
CS = ("controller_server", "ros__parameters")
FP = CS + ("FollowPath",)
PS = ("planner_server", "ros__parameters")
LATTICE = "/opt/ros/humble/share/nav2_smac_planner/sample_primitives/5cm_resolution/0.5m_turning_radius/diff/output.json"


def pon(p, ruta, valor):
    d = p
    for k in ruta[:-1]:
        d = d[k]
    assert ruta[-1] in d, ("no existe", ruta)          # sólo se cambian claves que ya existen (salvo bloques enteros)
    d[ruta[-1]] = valor


def quita(p, ruta):
    d = p
    for k in ruta[:-1]:
        d = d[k]
    del d[ruta[-1]]


def persistencia0(p):
    pon(p, LC + ("top_laser_obstacle_layer", "front_right_scan", "observation_persistence"), 0.0)
    pon(p, GC + ("obstacle_layer", "top_laser_scan", "observation_persistence"), 0.0)


def global_estatico(p):
    pon(p, GC + ("plugins",), ["static_layer", "inflation_layer"])


def tolerancia_fallo(p):
    pon(p, CS + ("failure_tolerance",), 1.0)


def sin_goalalign(p):
    c = [x for x in p[FP[0]][FP[1]][FP[2]]["critics"] if x != "GoalAlign"]
    pon(p, FP + ("critics",), c)
    quita(p, FP + ("GoalAlign.scale",)); quita(p, FP + ("GoalAlign.forward_point_distance",))


def inflacion025(p):
    pon(p, GC + ("inflation_layer", "inflation_radius"), 0.25)


def smac_lattice(p):
    pon(p, PS + ("GridBased",), dict(
        plugin="nav2_smac_planner/SmacPlannerLattice", allow_unknown=True, tolerance=0.5, max_iterations=1000000,
        max_on_approach_iterations=1000, max_planning_time=5.0, analytic_expansion_ratio=3.5,
        analytic_expansion_max_length=3.0, reverse_penalty=2.0, change_penalty=0.05, non_straight_penalty=1.05,
        cost_penalty=2.0, rotation_penalty=5.0, retrospective_penalty=0.015, lattice_filepath=LATTICE,
        lookup_table_size=20.0, cache_obstacle_heuristic=False, allow_reverse_expansion=False, smooth_path=True,
        smoother=dict(max_iterations=1000, w_smooth=0.3, w_data=0.2, tolerance=1.0e-10, do_refinement=True, refinement_num=2)))


def progreso_025(p):
    pon(p, CS + ("progress_checker", "required_movement_radius"), 0.25)


# id: (base, [(cambio, texto del cambio, porqué general)])
C_A1 = (persistencia0, "observation_persistence 1,0 → 0,0 s en la capa de obstáculos del costmap local y del global",
        "Un retorno espurio del láser no debe seguir marcando el costmap más allá de su propio barrido. Con 1,0 s se "
        "vuelven a marcar los ~3 últimos barridos (láser a 3 Hz) y un atípico dura un segundo. 0,0 es el valor de serie de "
        "Nav2: marca sólo el último barrido y el trazado de rayos del siguiente limpia la marca falsa.")
C_A2 = (global_estatico, "costmap global con plugins [static_layer, inflation_layer] (sin obstacle_layer)",
        "El plan global se calcula sobre el mapa conocido; lo que ve el láser lo gestionan el costmap local y el "
        "controlador. Así replanificar cada segundo da el mismo plan para la misma pose y el ruido del láser deja de mover "
        "el plan. Coste general: el plan no rodea obstáculos que no estén en el mapa; los ve y los veta el controlador.")
C_A3 = (tolerancia_fallo, "controller_server.failure_tolerance 0,3 → 1,0 s",
        "Abortar sólo si el controlador se queda sin trayectoria válida durante unos 3 periodos del sensor más lento que "
        "alimenta el costmap (láser a 3 Hz = 0,33 s), no por un único barrido malo. Mientras tanto Nav2 manda velocidad 0.")
C_P1 = (sin_goalalign, "crítico GoalAlign fuera de FollowPath.critics (y sus dos parámetros)",
        "GoalAlign tira del morro hacia la meta antes de que la huella haya salido de un paso estrecho; seguir el plan "
        "(PathAlign, PathDist) y acercarse a la meta (GoalDist) bastan. Hipótesis general: un robot rectangular que gira "
        "antes de despejar un paso estrecho se encaja.")
C_P2 = (inflacion025, "inflation_radius global 0,15 → 0,25 m (factor 10 sin cambiar)",
        "Con radio menor que el inscrito no hay coste graduado: el plan de NavFn va pegado a la frontera inflada, a "
        "«radio» de la pared. El mayor radio de la banda aceptada (0,15–0,25) deja el plan lo más lejos posible de las "
        "paredes en cualquier paso estrecho.")
C_P3 = (smac_lattice, "planificador GridBased NavFn → Smac Lattice (primitivas diff de serie, 5 cm, 0,5 m) con la huella",
        "Un planificador que comprueba la huella rectangular entera (con su padding) sólo da planes por los que el robot "
        "cabe, en vez de un plan de punto que el controlador tiene que corregir. Es el planificador de Nav2 para robots "
        "diferenciales no circulares. Riesgo: con la huella con padding (0,653 m) puede no caber en pasos de ~0,65 m del "
        "mapa de 5 cm; la consulta de plan lo dice antes de cribar.")
C_P4 = (progreso_025, "progress_checker.required_movement_radius 0,5 → 0,25 m (10 s sin cambiar)",
        "El comprobador de progreso debe cortar a un robot atascado, no a uno que avanza despacio por un paso estrecho. "
        "0,25 m en 10 s sigue cortando a un robot parado (≥ 2,5 cm/s de media).")
CANDS = {
    "v1": (None, []),
    "A1": ("v1", [C_A1]),
    "A2": ("A1", [C_A2]),
    "A3": ("A2", [C_A3]),
    "P1": ("A3", [C_P1]),
    "P2": ("A3", [C_P2]),
    "P3": ("A3", [C_P3]),
    "P4": ("A3", [C_P4]),
    "P5": ("A3", [C_P1, C_P2]),
    "P6": ("P5", [C_P4]),
}


def volcado(p):
    s = io.StringIO(); yaml.safe_dump(p, s, sort_keys=False, allow_unicode=True); return s.getvalue()


def main():
    v1_ruta, dp, dd = sys.argv[1:4]
    os.makedirs(dp, exist_ok=True); os.makedirs(dd, exist_ok=True)
    v1 = yaml.safe_load(open(v1_ruta)); t1 = volcado(v1)
    assert hashlib.sha256(t1.encode()).hexdigest() == SHA_V1, "leer y escribir el v1 no da su sha"
    hechos = {"v1": v1}; textos = {"v1": t1}; man = []
    for cid, (base, cambios) in CANDS.items():
        if cid != "v1":
            p = copy.deepcopy(hechos[base])
            for f, _, _ in cambios:
                f(p)
            hechos[cid] = p; textos[cid] = volcado(p)
        t = textos[cid]
        open(os.path.join(dp, cid + ".yaml"), "w").write(t)
        cadena = []; b = base
        while b:
            cadena.append(b); b = CANDS[b][0]
        acumulado = []
        for c in reversed([cid] + cadena):
            acumulado += [dict(cambio=x[1], porque=x[2], desde=c) for x in CANDS[c][1]]
        man.append(dict(id=cid, base=base, sha256=hashlib.sha256(t.encode()).hexdigest(),
                        cambios_sobre_base=[x[1] for x in cambios], cambios_sobre_v1=acumulado))
        with open(os.path.join(dd, cid + ".diff"), "w") as f:
            f.writelines(difflib.unified_diff(t1.splitlines(True), t.splitlines(True), "v1.yaml", cid + ".yaml"))
            if base and base != "v1":
                f.write("\n# ---- frente a su base %s ----\n" % base)
                f.writelines(difflib.unified_diff(textos[base].splitlines(True), t.splitlines(True), base + ".yaml", cid + ".yaml"))
    json.dump(man, open(os.path.join(dp, "MANIFIESTO.json"), "w"), ensure_ascii=False, indent=1)
    for m in man:
        print("%-3s base %-4s sha %s… · %d cambios sobre v1" % (m["id"], m["base"], m["sha256"][:12], len(m["cambios_sobre_v1"])))


if __name__ == "__main__":
    main()
