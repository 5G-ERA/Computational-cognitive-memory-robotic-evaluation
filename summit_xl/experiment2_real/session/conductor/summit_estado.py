#!/usr/bin/env python3
"""Estado de clase S1 de UNA parada del Summit XL real, leído de salidas/registro.jsonl de la sombra · 17-dic-2026.

NUEVO (no es de la maquinaria congelada). Las fórmulas son, línea a línea, las de
gate/puerta_summit_brazo.py (sesión del 17-dic; su sha256 lo apunta el conductor en cada fila):
  · un solo registro «frontera» con E_source.pose_amcl (3), covarianza_amcl (36), puerta {cx, cy, eje_deg} y scan;
  · unidad del rumbo: la decide la marca del registro (sombra_corte_alineado.contenido.marca.yaw_amcl_deg); sin marca, «rad»;
  · lectura A = rt/geometria.a_puerta (la puerta del gemelo); lectura B = la misma fórmula con la puerta del registro;
  · laser_min_m = el menor rayo válido, a 3 decimales; holguras = caja del Summit en el mapa de Nav2 en la pose del mapa;
  · canales: velocidades 0 (robot parado), holguras, cov_xx = c[0], cov_xy = c[1], cov_yy = c[7], cov_yawyaw = c[35].
No es tolerante: un registro sin corte completo, con dos fronteras o con la unidad del rumbo sin decidir NO da estado
(RegistroNoVale con un código cerrado). No imprime nada.

El estado sale con los nombres que usa la planta del bucle (rt/politicas.REGISTRO), para que el supervisor y las políticas
congeladas lo lean sin cambios: est_d, est_l, est_theta (en la lectura pedida, A o B), cov_*, left/right_clearance,
approach_velocity, angular_velocity; más laser_min_m y, en «_summit», las dos lecturas, la pose del mapa y las huellas.
"""
import hashlib
import json
import math

UNIDAD_15DIC = "rad"          # = puerta_summit_brazo.UNIDAD_15DIC: sólo si el registro no trae marca
CODIGOS = ("sin_corte_completo", "unidad_del_rumbo_sin_decidir", "puerta_distinta_de_la_del_kit")


class RegistroNoVale(Exception):
    def __init__(self, codigo, registro_sha=None):
        assert codigo in CODIGOS
        super().__init__(codigo)
        self.codigo, self.registro_sha = codigo, registro_sha


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def lectura_con_puerta(x, y, yaw_deg, cx, cy, eje_deg):
    """(d, l, θ) de la pose del mapa respecto a una puerta (centro y eje A→B). = puerta_summit_brazo.lectura."""
    e = math.radians(eje_deg)
    u, n = (math.cos(e), math.sin(e)), (-math.sin(e), math.cos(e))
    return (-((x - cx) * u[0] + (y - cy) * u[1]), (x - cx) * n[0] + (y - cy) * n[1], env(yaw_deg - eje_deg))


def pose_con_puerta(d, l, th, cx, cy, eje_deg):
    """La inversa de lectura_con_puerta: (d, l, θ) → pose del mapa (x, y, yaw en grados)."""
    e = math.radians(eje_deg)
    u, n = (math.cos(e), math.sin(e)), (-math.sin(e), math.cos(e))
    return cx - d * u[0] + l * n[0], cy - d * u[1] + l * n[1], eje_deg + th


def lee(ruta, EV, mapa_nav, lectura, puerta_kit=None):
    """ruta: salidas/registro.jsonl. EV: eventos_ronda3 (su G es rt/geometria). mapa_nav: EV.mapa_nav(EV.MAPA_YAML).
    lectura: "A" o "B" (sin valor por defecto: lo declaran las personas). puerta_kit: (cx, cy, eje) del kit; si se da, la
    puerta del registro tiene que ser ésa. → el estado (dict)."""
    if lectura not in ("A", "B"):
        raise ValueError("lectura A o B")
    G = EV.G
    EV.comprueba_ruta(ruta)
    raw = open(ruta, "rb").read()
    rsha = hashlib.sha256(raw).hexdigest()
    fr, marca = [], None
    for linea in raw.decode("utf-8").splitlines():
        if not linea.strip():
            continue
        d = json.loads(linea)
        if d.get("tipo") == "frontera":
            fr.append(d)
        if d.get("tipo") == "sombra_corte_alineado":
            marca = ((d.get("contenido") or {}).get("marca") or {}).get("yaw_amcl_deg")
    E = ((fr[0].get("contenido") or {}).get("E_source") or {}) if len(fr) == 1 else {}
    ok = (len(fr) == 1 and isinstance(E.get("pose_amcl"), list) and len(E["pose_amcl"]) == 3
          and isinstance(E.get("covarianza_amcl"), list) and len(E["covarianza_amcl"]) == 36
          and isinstance(E.get("puerta"), dict) and isinstance((E.get("scan") or {}).get("ranges"), list))
    if not ok:
        raise RegistroNoVale("sin_corte_completo", rsha)
    x, y, yaw = (float(v) for v in E["pose_amcl"])
    if marca not in (None, ""):
        mk = float(marca)
        rad, deg = abs(env(math.degrees(yaw) - mk)) < 3.0, abs(env(yaw - mk)) < 3.0
        if rad == deg:
            raise RegistroNoVale("unidad_del_rumbo_sin_decidir", rsha)
        unidad, de = ("rad" if rad else "grados"), "marca del registro"
    else:
        unidad, de = UNIDAD_15DIC, "sin marca: la del 15-dic"
    yaw = math.degrees(yaw) if unidad == "rad" else yaw
    dA, lA, tA = G.a_puerta(x, y, yaw)
    ctl = lectura_con_puerta(x, y, yaw, G.O[0], G.O[1], -90.0)
    assert max(abs(a - b) for a, b in zip(ctl, (dA, lA, tA))) < 1e-9
    p = E["puerta"]
    pr = (float(p["cx"]), float(p["cy"]), float(p["eje_deg"]))
    if puerta_kit is not None and max(abs(a - b) for a, b in zip(pr, puerta_kit)) > 1e-9:
        raise RegistroNoVale("puerta_distinta_de_la_del_kit", rsha)
    dB, lB, tB = lectura_con_puerta(x, y, yaw, *pr)
    s = E["scan"]
    val = [float(r) for r in s["ranges"]
           if isinstance(r, (int, float)) and math.isfinite(r) and s["range_min"] <= r <= s["range_max"]]
    lmin = round(min(val), 3) if val else None
    hi, hd = EV.holguras(mapa_nav, dA, lA, tA, EV.HUELLA_SUMMIT)
    c = E["covarianza_amcl"]
    d_, l_, t_ = (dA, lA, tA) if lectura == "A" else (dB, lB, tB)
    return {
        "est_d": d_, "est_l": l_, "est_theta": t_,
        "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[7], "cov_yawyaw": c[35],
        "left_clearance": hi, "right_clearance": hd, "approach_velocity": 0.0, "angular_velocity": 0.0,
        "laser_min_m": lmin,
        "_summit": {"registro_sha": rsha, "lectura": lectura, "lect_A": [dA, lA, tA], "lect_B": [dB, lB, tB],
                    "pose_mapa": [x, y, yaw], "puerta_registro": list(pr), "rumbo_en": unidad, "rumbo_de": de,
                    "rayos_validos": len(val)},
    }
