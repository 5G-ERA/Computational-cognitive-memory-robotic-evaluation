#!/usr/bin/env python3
"""Piezas comunes del constructor A («marco y estados») · 30-nov-2026.

Se usa con «/usr/bin/python3 -I». En modo aislado (-I) este Python no ve numpy ni PIL, porque están en la carpeta de
usuario (~/Library/Python/3.9/...), que -I excluye. Se añade ESA carpeta a mano y nada más: el directorio de trabajo
sigue fuera de sys.path y las variables PYTHON* siguen sin leerse.

Aquí no hay nada que dependa del cuerpo del G1. La única huella que aparece en este encargo es la del Summit, dentro
de rt/geometria.py (librería congelada), y sólo en a5/a6.
"""
import json, math, os, re, sys
sys.dont_write_bytecode = True

USER_SITE = "/Users/adrianlendinezibanez/Library/Python/3.9/lib/python/site-packages"
if sys.version_info[:2] == (3, 9) and USER_SITE not in sys.path and os.path.isdir(USER_SITE):
    sys.path.append(USER_SITE)

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30"
A = AQUI + "/a_marco"
SAL = A + "/salidas"
FUE = AQUI + "/fuentes_gpuedge"
MUNDO = FUE + "/gemelo_g1_sim/lab.world"
REFMAP = FUE + "/pila_parada/summit/ref_map_g1.json"
BASE = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
SES = BASE + "/sesion_2026-11-25_fases_4_a_13"
RT = SES + "/runtime"
NAV = BASE + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml"
CAL = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
ESTADOS = CAL + "/salidas/estados_g1_calibrados.jsonl"
RELLENOS = CAL + "/salidas/esc_central/rellenos.json"
CORTES = BASE + "/sesion_2026-11-17/gemelo_parada/cortes"
NOMBRES_CORTE = ("HOLD0_g01", "HOLD0_g02", "HOLD2cam_g03", "HOLD2cam_g04", "HOLD2map_g05", "HOLD2map_g06")
RANGO = dict(d=[0.4765, 0.7999], l=[-0.1876, 0.1953], th=[-17.62, 17.26])   # el del encargo (= rango_D2A_p99 del acta)
DOOR_C = (-3.90, 1.25)        # [C] g1_goto.py:234-235 (valor por defecto de G1_DOOR_X / G1_DOOR_Y)
DOOR_AXIS = 135.0             # [C] g1_goto.py:337
DOOR_ENG_D = 0.85             # [C] g1_goto.py:338

sys.path.insert(0, AQUI + "/guiones")
import marco_g1 as MG          # noqa: E402  (la pieza ya probada: no se reescribe)


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def lee_cajas(ruta=MUNDO):
    """Cajas de colisión de lab.world: lista de dict(nombre, cx, cy, cz, yaw, sx, sy, sz). [C] una <collision> por línea."""
    pat = re.compile(r'<collision name="([^"]+)">\s*<pose>([^<]+)</pose>\s*<geometry>\s*<box>\s*<size>([^<]+)</size>')
    out = []
    txt = open(ruta, encoding="utf-8").read()
    for m in pat.finditer(txt):
        p = [float(v) for v in m.group(2).split()]; s = [float(v) for v in m.group(3).split()]
        assert len(p) == 6 and len(s) == 3, m.group(0)
        out.append(dict(nombre=m.group(1), cx=p[0], cy=p[1], cz=p[2], roll=p[3], pitch=p[4], yaw=p[5], sx=s[0], sy=s[1], sz=s[2]))
    return out, txt.count("<collision"), txt.count("<plugin")


def dist_punto_caja(px, py, c):
    """Distancia de un punto al rectángulo de una caja (0 si está dentro). Sólo cajas sin giro (se comprueba al leer)."""
    dx = max(abs(px - c["cx"]) - c["sx"] / 2.0, 0.0); dy = max(abs(py - c["cy"]) - c["sy"] / 2.0, 0.0)
    return math.hypot(dx, dy)


def caja_mas_cercana(px, py, cajas):
    mejor = min(cajas, key=lambda c: dist_punto_caja(px, py, c))
    return dist_punto_caja(px, py, mejor), mejor


def marco_real(sentido="AB"):
    return MG.marco(sentido)


def lee_jsonl(ruta):
    return [json.loads(x) for x in open(ruta, encoding="utf-8") if x.strip()]


def ahora():
    import datetime
    return datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def guarda(nombre, obj):
    ruta = os.path.join(SAL, nombre)
    json.dump(obj, open(ruta, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return ruta
