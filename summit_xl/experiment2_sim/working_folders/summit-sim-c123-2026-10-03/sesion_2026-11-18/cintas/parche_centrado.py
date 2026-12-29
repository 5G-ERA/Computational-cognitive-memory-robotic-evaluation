#!/usr/bin/env python3
"""Parche (18-nov-2026): CENTRADO lateral en el carril de cintas durante la parada (G1_DOOR_TAPE_CEN > 0).
Sobre src/g1_goto.py (commit f3036b4) y tools/pila_parada.sh de g1_pila_parada. Apagado por defecto."""
import os
def rep(s, viejo, nuevo):
    assert s.count(viejo) == 1, "ancla no unica (%d): %r" % (s.count(viejo), viejo[:70])
    return s.replace(viejo, nuevo)
f = "src/g1_goto.py"; s = open(f).read()
assert "DOOR_TAPE_CEN" not in s, "ya aplicado"
s = rep(s, '''DOOR_TAPE_FAILS = 3                                                 # fotogramas sin carril antes de rendirse''',
'''DOOR_TAPE_FAILS = 3                                                 # fotogramas sin carril antes de rendirse
# --- CENTRADO en el carril (G1_DOOR_TAPE_CEN, 18-nov-2026). Con el giro ya dentro de tolerancia, si las cintas
# dicen que el robot esta descentrado mas de G1_DOOR_TAPE_CEN metros, da pasos de lado hacia el centro (lazo
# cerrado con la pose del SLAM, proyectada sobre la normal al eje del carril), vuelve a alinear y lee otra vez.
# Motivo: G18_cin_02/04 congelaron rectos pero 25-49 cm a la izquierda; recto y descentrado va a la jamba.
DOOR_TAPE_CEN = float(os.environ.get("G1_DOOR_TAPE_CEN", "0"))      # m: 0 = no centra (solo apunta el descentrado)
DOOR_TAPE_CEN_N = int(os.environ.get("G1_DOOR_TAPE_CEN_N", "2"))    # centrados como mucho por enganche
DOOR_TAPE_CEN_MAX = 0.40                                            # m: desplazamiento maximo pedido de una vez
DOOR_TAPE_CEN_GAIN = 0.85                                           # se queda corto a proposito
DOOR_TAPE_CEN_T = 6.0                                               # s maximos dando pasos de lado
# SOLO GEMELO (G1_ENV=sim): alli no hay cintas. "giro,lateral" finge un carril girado `giro` grados y desplazado
# `lateral` metros respecto al eje del mapa, para poder ejercitar la logica. En el robot real se ignora.
DOOR_TAPE_FAKE = os.environ.get("G1_DOOR_TAPE_FAKE", "").strip() if RUN_ENV.startswith("sim") else ""''')
s = rep(s, '''def tape_measure(cdp):''', '''def tape_measure(cdp, pose=None):''')
s = rep(s, '''    lateral + = robot a la IZQUIERDA del centro del carril. Nunca lanza: un fallo es None."""
    try:
''', '''    lateral + = robot a la IZQUIERDA del centro del carril. Nunca lanza: un fallo es None."""
    if DOOR_TAPE_FAKE and pose is not None:                 # solo gemelo: carril fingido sobre el eje del mapa
        try:
            _fa, _fc = [float(v) for v in DOOR_TAPE_FAKE.split(",")[:2]]
            _x, _y, _yaw, _sgn = pose
            _ux = math.cos(math.radians(DOOR_AXIS)); _uy = math.sin(math.radians(DOOR_AXIS))
            _hm = DOOR_AXIS if _sgn > 0 else ((DOOR_AXIS + 360) % 360 - 180)
            _psi = (_yaw - (_hm + _fa) + 180) % 360 - 180
            _lat = (-(_x - DOOR_CX) * _uy + (_y - DOOR_CY) * _ux) * _sgn + _fc
            return _psi, _lat, 1.45
        except Exception:
            return None
    try:
''')
s = rep(s, '''                                        _tp = tape_measure(cdp)               # bloquea ~1 s; la orden es cero''',
           '''                                        _tp = tape_measure(cdp, (x, y, yaw, sgn))   # bloquea ~1 s; la orden es cero''')
s = rep(s, '''                                                      "yaw": round(yaw, 1)})
''', '''                                                      "yaw": round(yaw, 1)})
                                            if (DOOR_TAPE_CEN > 0 and eng["tape_ok"] and abs(_tp[1]) > DOOR_TAPE_CEN
                                                    and eng.get("cen_n", 0) < DOOR_TAPE_CEN_N):
                                                eng["cen_n"] = eng.get("cen_n", 0) + 1
                                                _cg = max(-DOOR_TAPE_CEN_MAX, min(DOOR_TAPE_CEN_MAX, _tp[1]))
                                                eng.update(state="TCEN", tape_ok=False, cen_t0=now, cen_p0=(x, y), cen_goal=_cg)
                                                lg.write(f"DOOR-TAPE centrado#{eng['cen_n']} t={now-t0:.0f}s lateral={_tp[1]:+.2f}m > {DOOR_TAPE_CEN:.2f} "
                                                         f"-> pasos de lado {abs(_cg) * DOOR_TAPE_CEN_GAIN:.2f}m a la {'derecha' if _cg > 0 else 'izquierda'}\\n")
                                                rd.event("door_tape_center", now - t0, x, y,
                                                         {"n": eng["cen_n"], "lateral": round(_tp[1], 3), "pedido": round(-_cg * DOOR_TAPE_CEN_GAIN, 3)})
''')
s = rep(s, '''                            if eng["state"] == "CROSS":
                                if srob * sgn > DOOR_EXIT_D:                  # cruzado: control normal otra vez''',
'''                            if eng["state"] == "TCEN":                    # centrado lateral en el carril (G1_DOOR_TAPE_CEN)
                                _tH = math.radians(eng["tape_head"])
                                _tnx, _tny = -math.sin(_tH), math.cos(_tH)   # IZQUIERDA del eje del carril, en sentido de marcha
                                _tdl = (x - eng["cen_p0"][0]) * _tnx + (y - eng["cen_p0"][1]) * _tny   # + = movido a la izquierda
                                _tobj = -DOOR_TAPE_CEN_GAIN * eng["cen_goal"]                          # desplazamiento pedido
                                _trest = _tobj - _tdl
                                _tfin = None
                                if abs(_trest) <= 0.04:
                                    _tfin = "hecho"
                                elif now - eng["cen_t0"] > DOOR_TAPE_CEN_T:
                                    _tfin = "tiempo"
                                elif _tdl * _tobj < 0 and abs(_tdl) > 0.08:   # se mueve al lado contrario: no insistir
                                    _tfin = "sentido_contrario"; eng["cen_n"] = DOOR_TAPE_CEN_N
                                elif abs(he) > 20.0:
                                    _tfin = "girado"
                                if _tfin:
                                    lg.write(f"DOOR-TAPE centrado fin ({_tfin}) t={now-t0:.0f}s movido={_tdl:+.2f}m de {_tobj:+.2f}m "
                                             f"en {now - eng['cen_t0']:.1f}s he={he:+.1f}\\n")
                                    rd.event("door_tape_centered", now - t0, x, y,
                                             {"fin": _tfin, "movido": round(_tdl, 3), "pedido": round(_tobj, 3),
                                              "s": round(now - eng["cen_t0"], 1)})
                                    eng.update(state="ALIGN", ok=0, ts=now); engcmd = ((0, 0, 0, 0), "ENG-RE")
                                else:                                      # mismo convenio de signo que el strafe del cruce
                                    engcmd = ((DOOR_STRAFE_SIGN * (DOOR_STRAFE if _trest > 0 else -DOOR_STRAFE), 0, 0, 0), "ENG-TC")
                            if eng["state"] == "CROSS":
                                if srob * sgn > DOOR_EXIT_D:                  # cruzado: control normal otra vez''')
s = rep(s, '''                                       tape_psi=None, tape_lat=None)        # cintas: cada enganche empieza de cero''',
           '''                                       tape_psi=None, tape_lat=None, cen_n=0)   # cintas: cada enganche empieza de cero''')
s = rep(s, '''"cintas_lecturas": eng.get("tape_n", 0), "cintas_sin_ver": bool(eng.get("tape_off"))})''',
           '''"cintas_lecturas": eng.get("tape_n", 0), "cintas_sin_ver": bool(eng.get("tape_off")),
                                                  "cintas_centrados": eng.get("cen_n", 0)})''')
open(f + ".tmp", "w").write(s); os.replace(f + ".tmp", f)
f = "tools/pila_parada.sh"; s = open(f).read()
s = rep(s, '''  [ -n "$PARADA_D" ] && export G1_DOOR_ENG_D="$PARADA_D"            # m from the door centre to the pre-entry point
''', '''  [ -n "$PARADA_D" ] && export G1_DOOR_ENG_D="$PARADA_D"            # m from the door centre to the pre-entry point
  [ -n "$PARADA_CEN" ] && export G1_DOOR_TAPE_CEN="$PARADA_CEN"     # only with cintas: centre in the lane beyond this (m)
''')
s = rep(s, '''${PARADA_D:+ dist=${PARADA_D}m}"; }''', '''${PARADA_D:+ dist=${PARADA_D}m}${PARADA_CEN:+ centra>${PARADA_CEN}m}"; }''')
s = rep(s, '''#   PARADA_D    distance (m) from the door centre to the pre-entry point (default: the stack value, 0.85).
''', '''#   PARADA_CEN  only with cintas: if the lane reading says the robot is further than this (m) from the lane centre,
#               it side-steps towards the centre before freezing (default: off). DEVELOPMENT, prototype.
#   PARADA_D    distance (m) from the door centre to the pre-entry point (default: the stack value, 0.85).
''')
s = rep(s, '''e.get("cintas_lecturas"), e.get("cintas_sin_ver"), e.get("tol_deg")))''',
           '''e.get("cintas_lecturas"), e.get("cintas_sin_ver"), e.get("tol_deg")) + " centrados=%s" % e.get("cintas_centrados"))''')
open(f + ".tmp", "w").write(s); os.replace(f + ".tmp", f)
print("parche de centrado aplicado")
