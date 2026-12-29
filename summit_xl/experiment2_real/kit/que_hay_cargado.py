#!/usr/bin/env python3
"""¿Qué hay cargado en el Nav2 del robot: el B1 congelado, una variante de llegada o ninguno? 18-dic-2026. SÓLO LEE.

  prueba_b1.sh mira lo usa:   … | que_hay_cargado.py B1.yaml [VARIANTE.yaml …]

Por la entrada estándar, las líneas «clave: … value is: V» que da `ros2 param get` (las imprime `prueba_b1.sh mira`).
Compara las tres tolerancias de llegada, la traza de DWB y el plazo de acuse con los ficheros dados (el primero es el
B1 congelado). No escribe nada, no habla con el robot. Sólo compara esas 5 claves: no demuestra el resto del nav.yaml."""
import sys, re, hashlib, yaml
CL = (("general_goal_checker.xy_goal_tolerance", ("controller_server", "general_goal_checker", "xy_goal_tolerance")),
      ("general_goal_checker.yaw_goal_tolerance", ("controller_server", "general_goal_checker", "yaw_goal_tolerance")),
      ("FollowPath.xy_goal_tolerance", ("controller_server", "FollowPath", "xy_goal_tolerance")),
      ("FollowPath.debug_trajectory_details", ("controller_server", "FollowPath", "debug_trajectory_details")),
      ("default_server_timeout", ("bt_navigator", "default_server_timeout")))
leido = {}
for l in sys.stdin:
    m = re.match(r"\s*([\w.]+): .*\bvalue is: (\S+)\s*$", l)
    if m: leido[m.group(1)] = m.group(2)
def norma(x):
    t = str(x).strip().lower()
    if t in ("true", "false"): return t
    try: return "%.6g" % float(t)
    except ValueError: return t
def de(fich):
    d = yaml.safe_load(open(fich)); o = {}
    for k, r in CL:
        x = d[r[0]]["ros__parameters"]
        for q in r[1:]: x = x[q]
        o[k] = norma(x)
    return o
plugin = leido.get("FollowPath.plugin", "")
faltan = [k for k, _ in CL if k not in leido]
if faltan:
    print(">>> CARGADO AHORA: no se sabe (sin lectura de: %s)" % ", ".join(faltan)); sys.exit(0)
L = {k: norma(leido[k]) for k, _ in CL}
print("--- leído del robot: llegada %s m / %s rad (comprobador) · %s m (FollowPath) · traza %s · acuse %s ms"
      % (L[CL[0][0]], L[CL[1][0]], L[CL[2][0]], L[CL[3][0]], L[CL[4][0]]))
if "dwb" not in plugin.lower():
    print(">>> CARGADO AHORA: NO es B1 ni una variante suya (el controlador leído es «%s», no DWB)" % plugin); sys.exit(0)
casan = []
for i, fich in enumerate(sys.argv[1:]):
    try:
        if de(fich) == L: casan.append(("B1 CONGELADO" if i == 0 else "la VARIANTE DE LLEGADA") + " %s (sha %s…)" % (fich.split("/")[-1], hashlib.sha256(open(fich, "rb").read()).hexdigest()[:16]))
    except Exception as e:
        print("    (no pude leer %s: %s)" % (fich.split("/")[-1], e))
print(">>> CARGADO AHORA, por las claves de llegada y el acuse leídos del robot: %s"
      % (" · ".join(casan) if casan else "NINGUNO de los ficheros de este kit (ni el B1 congelado ni sus variantes)"))
print("    (sólo compara esas 5 claves con controlador DWB: no demuestra que el resto del nav.yaml sea el de B1)")
sys.exit(0)
