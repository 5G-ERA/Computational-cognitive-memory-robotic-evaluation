#!/usr/bin/env python3
"""Parche (18-nov-2026, tras la sesion): MODO CARRIL (G1_DOOR_TAPE_LANE=1, con G1_DOOR_HOLD_REF=cintas).
Lee las cintas ANTES de llegar al punto previo, fija con esa lectura la RECTA del carril en el mapa y la sigue
corrigiendo giro y descentrado MIENTRAS avanza; la parada y el cruce usan esa misma recta.
Sobre src/g1_goto.py y src/g1_sim_adapter.py (commit 15a27db) y tools/pila_parada.sh. Apagado por defecto."""
import os
def rep(s, viejo, nuevo):
    assert s.count(viejo) == 1, "ancla no unica (%d): %r" % (s.count(viejo), viejo[:80])
    return s.replace(viejo, nuevo)
f = "src/g1_goto.py"; s = open(f).read()
assert "DOOR_TAPE_LANE" not in s, "ya aplicado"
s = rep(s, '''DOOR_TAPE_FAKE = os.environ.get("G1_DOOR_TAPE_FAKE", "").strip() if RUN_ENV.startswith("sim") else ""''',
'''DOOR_TAPE_FAKE = os.environ.get("G1_DOOR_TAPE_FAKE", "").strip() if RUN_ENV.startswith("sim") else ""
#   formato: "giro,lateral[,dmin[,eje]]": dmin = distancia al vano por debajo de la cual el carril YA NO SE VE
#   (queda bajo los pies, como en el robot); eje = eje VERDADERO de la puerta en grados, para fingir que el eje
#   que usa la pila (G1_DOOR_AXIS) esta mal y el carril esta bien.
# --- MODO CARRIL (G1_DOOR_TAPE_LANE=1). Lo aprendido el 18-nov-2026 en el robot: (1) a 0,85 m el carril queda
# bajo los pies; (2) el robot llega 21-30 cm descentrado; (3) girar en el sitio lo desplaza y los pasos de lado lo
# giran, asi que corregir parado y por separado alarga la parada hasta 34 s. Aqui se lee el carril al empezar el
# enganche (a ~1,8 m, donde se ve entero), se guarda su RECTA en el mapa, y se avanza hacia el punto previo
# corrigiendo giro y descentrado a la vez, con la pose del SLAM como realimentacion. Parada y cruce usan esa recta.
DOOR_TAPE_LANE = os.environ.get("G1_DOOR_TAPE_LANE", "") == "1"
DOOR_TAPE_PRE_MIN = 1.25          # m al centro del vano: mas cerca ya no se intenta la lectura previa
DOOR_TAPE_PRE_YAW = 35.0          # deg: mas girado que esto respecto al eje del mapa, primero se encara
DOOR_TAPE_PRE_T = 10.0            # s maximos para conseguir la lectura previa
DOOR_TAPE_MAXDH = 25.0            # deg: un carril mas girado que esto respecto al eje del mapa no se cree
DOOR_TAPE_REALIGN = float(os.environ.get("G1_DOOR_TAPE_REALIGN", "10.0"))   # deg: deriva tolerada en el cruce
LN_LAT_ON, LN_LAT_OFF = 0.06, 0.03   # m: histeresis del paso de lado
LN_HE_ON, LN_HE_OFF = 6.0, 2.5       # deg: histeresis del giro
LN_LAT_STOP, LN_HE_STOP = 0.20, 15.0  # por encima, corrige sin avanzar''')
s = rep(s, '''            _fa, _fc = [float(v) for v in DOOR_TAPE_FAKE.split(",")[:2]]
            _x, _y, _yaw, _sgn = pose
            _ux = math.cos(math.radians(DOOR_AXIS)); _uy = math.sin(math.radians(DOOR_AXIS))
            _hm = DOOR_AXIS if _sgn > 0 else ((DOOR_AXIS + 360) % 360 - 180)''',
'''            _fv = [float(v) for v in DOOR_TAPE_FAKE.split(",")]
            _fa, _fc = _fv[0], _fv[1]
            _x, _y, _yaw, _sgn = pose
            if len(_fv) > 2 and math.hypot(_x - DOOR_CX, _y - DOOR_CY) < _fv[2]:
                return None                                 # demasiado cerca: el carril queda bajo los pies
            _eje = _fv[3] if len(_fv) > 3 else DOOR_AXIS
            _ux = math.cos(math.radians(_eje)); _uy = math.sin(math.radians(_eje))
            _hm = _eje if _sgn > 0 else ((_eje + 360) % 360 - 180)''')
s = rep(s, '''def tape_measure(cdp, pose=None):''',
'''def tape_axis(x, y, yaw, psi, lat, sgn):
    """De una lectura del carril (giro psi, descentrado lat) tomada en la pose (x, y, yaw), la RECTA del carril en
    el mapa. Devuelve (H, p0x, p0y, c_u, dh): H = rumbo del eje en sentido de marcha (deg); p0 = un punto del eje;
    c_u = donde corta el eje al plano de la puerta, en el mismo convenio que door_c_meas (+ = izquierda del eje
    A->B del mapa); dh = cuanto difiere H del eje del mapa. None si no tiene sentido."""
    H = yaw - psi
    Hr = math.radians(H); ax, ay = math.cos(Hr), math.sin(Hr)
    nlx, nly = -ay, ax                                       # izquierda del eje, en sentido de marcha
    p0x, p0y = x - lat * nlx, y - lat * nly                  # el robot esta `lat` a la izquierda del eje
    ux = math.cos(math.radians(DOOR_AXIS)); uy = math.sin(math.radians(DOOR_AXIS))
    au = ax * ux + ay * uy
    if abs(au) < 0.5:
        return None
    t = -((p0x - DOOR_CX) * ux + (p0y - DOOR_CY) * uy) / au
    qx, qy = p0x + t * ax, p0y + t * ay
    c_u = -(qx - DOOR_CX) * uy + (qy - DOOR_CY) * ux
    hm = DOOR_AXIS if sgn > 0 else ((DOOR_AXIS + 360) % 360 - 180)
    return H, p0x, p0y, c_u, (H - hm + 180) % 360 - 180


def tape_measure(cdp, pose=None):''')
s = rep(s, '''                            # EXTENSION A (rama analogy-profiles): la variante de puerta del bridge''',
'''                            if DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape" and eng.get("lane"):
                                door_c_meas = eng["lane"]["c_u"]              # el centro lo da el carril, no el laser
                            # EXTENSION A (rama analogy-profiles): la variante de puerta del bridge''')
s = rep(s, '''                            if DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape" and eng.get("tape_head") is not None:''',
'''                            _lane_lat = None                              # descentrado respecto a la recta del carril (+ = izq en marcha)
                            if DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape" and eng.get("lane"):
                                _lH = math.radians(eng["lane"]["H"])
                                _lane_lat = (-(x - eng["lane"]["p0"][0]) * math.sin(_lH)
                                             + (y - eng["lane"]["p0"][1]) * math.cos(_lH))
                            if DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape" and eng.get("tape_head") is not None:''')
s = rep(s, '''                            if eng["state"] == "GOTO":
                                de = math.hypot(exp[0] - x, exp[1] - y)
                                if de <= DOOR_ENG_TOL:''',
'''                            _tp_busy = False                              # lectura PREVIA del carril (modo carril)
                            if (eng["state"] == "GOTO" and DOOR_TAPE_LANE and DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape"
                                    and not eng.get("lane") and not eng.get("tape_pre") and not eng.get("tape_off")):
                                if eng.get("tp0") is None:
                                    eng["tp0"] = now
                                if ddc < DOOR_TAPE_PRE_MIN:
                                    eng["tape_pre"] = "tarde"
                                    lg.write(f"DOOR-TAPE lectura previa: demasiado cerca ({ddc:.2f} m), se sigue sin carril\\n")
                                elif now - eng["tp0"] > DOOR_TAPE_PRE_T:
                                    eng["tape_pre"] = "tiempo"
                                    lg.write("DOOR-TAPE lectura previa: sin conseguirla a tiempo, se sigue sin carril\\n")
                                elif abs(he_map) > DOOR_TAPE_PRE_YAW:        # encarar la puerta antes de mirar
                                    _tp_busy = True; eng["tpq"] = None; eng["tpp"] = None
                                    engcmd = ((0, 0, -g.AV_TURN if he_map > 0 else g.AV_TURN, 0), "ENG-TT")
                                else:
                                    _tp_busy = True; engcmd = ((0, 0, 0, 0), "ENG-TP")
                                    _pp = eng.get("tpp") or (now, x, y, yaw); _pdt = now - _pp[0]
                                    _pv = (math.hypot(x - _pp[1], y - _pp[2]) / _pdt) if _pdt > 1e-3 else 9.9
                                    _pw = (abs((yaw - _pp[3] + 180.0) % 360.0 - 180.0) / _pdt) if _pdt > 1e-3 else 99.0
                                    eng["tpp"] = (now, x, y, yaw)
                                    if _pv <= DOOR_HOLD_V and _pw <= DOOR_HOLD_YR:
                                        if eng.get("tpq") is None:
                                            eng["tpq"] = now
                                        if now - eng["tpq"] >= DOOR_TAPE_SETTLE:
                                            _tp = tape_measure(cdp, (x, y, yaw, sgn))
                                            _tx = tape_axis(x, y, yaw, _tp[0], _tp[1], sgn) if _tp else None
                                            if _tx is None or abs(_tx[4]) > DOOR_TAPE_MAXDH or abs(_tx[3]) > 0.45:
                                                eng["tape_fail"] = eng.get("tape_fail", 0) + 1; eng["tpq"] = None
                                                lg.write(f"DOOR-TAPE lectura previa fallida ({eng['tape_fail']}/{DOOR_TAPE_FAILS}) t={now-t0:.0f}s "
                                                         f"{'sin carril' if _tp is None else 'carril no creible'}\\n")
                                                if eng["tape_fail"] >= DOOR_TAPE_FAILS:
                                                    eng["tape_pre"] = "sin_carril"; eng["tape_fail"] = 0
                                            else:
                                                eng["lane"] = {"H": _tx[0], "p0": (_tx[1], _tx[2]), "c_u": _tx[3]}
                                                eng["tape_head"] = _tx[0]; eng["tape_pre"] = "ok"
                                                eng["tape_n"] = eng.get("tape_n", 0) + 1
                                                eng["tape_psi"] = round(_tp[0], 1); eng["tape_lat"] = round(_tp[1], 3)
                                                lg.write(f"DOOR-TAPE lectura previa t={now-t0:.0f}s a {ddc:.2f} m: giro={_tp[0]:+.1f} lateral={_tp[1]:+.2f}m "
                                                         f"eje_carril={_tx[0]:+.1f} (mapa {_tx[4]:+.1f}) centro_en_puerta={_tx[3]:+.2f}m\\n")
                                                rd.event("door_tape", now - t0, x, y,
                                                         {"n": eng["tape_n"], "fase": "previa", "giro": eng["tape_psi"], "lateral": eng["tape_lat"],
                                                          "eje": round(_tx[0], 1), "eje_vs_mapa": round(_tx[4], 1), "centro_u": round(_tx[3], 3),
                                                          "dist": round(ddc, 2), "yaw": round(yaw, 1)})
                                    else:
                                        eng["tpq"] = None
                            if eng["state"] == "GOTO" and not _tp_busy:
                                de = math.hypot(exp[0] - x, exp[1] - y)
                                if DOOR_TAPE_LANE and _lane_lat is not None:   # SEGUIR EL CARRIL corrigiendo mientras avanza
                                    _aH = math.radians(eng["lane"]["H"])
                                    _srem = (exp[0] - x) * math.cos(_aH) + (exp[1] - y) * math.sin(_aH)   # lo que falta, sobre el eje
                                    if _srem <= 0.06:
                                        eng.update(state="ALIGN", ok=0, ts=now)
                                        lg.write(f"DOOR-ENG at-position (carril) t={now-t0:.0f}s lateral={_lane_lat:+.2f}m he={he:+.1f}\\n")
                                    else:
                                        if abs(_lane_lat) > LN_LAT_ON:
                                            eng["ln_c"] = True
                                        elif abs(_lane_lat) < LN_LAT_OFF:
                                            eng["ln_c"] = False
                                        if abs(he) > LN_HE_ON:
                                            eng["ln_y"] = True
                                        elif abs(he) < LN_HE_OFF:
                                            eng["ln_y"] = False
                                        _nlx = (DOOR_STRAFE_SIGN * (DOOR_STRAFE if _lane_lat < 0 else -DOOR_STRAFE)) if eng.get("ln_c") else 0
                                        _nrx = (-g.AV_TURN if he > 0 else g.AV_TURN) if eng.get("ln_y") else 0
                                        _nfw = 0.28 if (abs(_lane_lat) <= LN_LAT_STOP and abs(he) <= LN_HE_STOP and c0 > 0.35) else 0.0
                                        if _nfw == 0.0 and _nlx == 0 and _nrx == 0:      # nada que corregir y sin paso libre
                                            eng["wt"] += 1
                                            if eng["wt"] > 12:
                                                eng.update(state=None, cool=now + 8.0)
                                                lg.write("DOOR-ENG abort (carril bloqueado) -> logica normal 8s\\n")
                                        else:
                                            eng["wt"] = 0
                                        engcmd = ((_nlx, _nfw, _nrx, 0), "ENG-LN")
                                elif de <= DOOR_ENG_TOL:''')
s = rep(s, '''                                        _tp = tape_measure(cdp, (x, y, yaw, sgn))   # bloquea ~1 s; la orden es cero
''', '''                                        _tp = tape_measure(cdp, (x, y, yaw, sgn))   # bloquea ~1 s; la orden es cero
                                        _tprev = False
                                        if _tp is None and _lane_lat is not None:   # carril bajo los pies: vale la recta ya leida
                                            _tp = (-he, _lane_lat, 0.0); _tprev = True
                                        elif _tp is not None and DOOR_TAPE_LANE:    # lo ve desde aqui: actualiza la recta
                                            _tx = tape_axis(x, y, yaw, _tp[0], _tp[1], sgn)
                                            if _tx is not None and abs(_tx[4]) <= DOOR_TAPE_MAXDH and abs(_tx[3]) <= 0.45:
                                                eng["lane"] = {"H": _tx[0], "p0": (_tx[1], _tx[2]), "c_u": _tx[3]}
''')
s = rep(s, '''                                elif abs(he) > DOOR_REALIGN:                  # deriva del bipedo: NO avanzar torcido''',
           '''                                elif abs(he) > (DOOR_TAPE_REALIGN if _lane_lat is not None else DOOR_REALIGN):   # deriva del bipedo: NO avanzar torcido''')
s = rep(s, '''                                    if (DOOR_YAW2 and abs(_lr) < DOOR_YAW_LAT''',
           '''                                    if _lane_lat is not None:
                                        _lr = _lane_lat                       # modo carril: el descentrado es el de la recta
                                    if (DOOR_YAW2 and abs(_lr) < DOOR_YAW_LAT''')
s = rep(s, '''                                    latL = _latrob * sgn                       # + = IZQ del eje''',
           '''                                    latL = _latrob * sgn                       # + = IZQ del eje
                                    if _lane_lat is not None:
                                        latL = _lane_lat                      # modo carril: servo a la recta del carril''')
s = rep(s, '''                                       tape_psi=None, tape_lat=None, cen_n=0)   # cintas: cada enganche empieza de cero''',
           '''                                       tape_psi=None, tape_lat=None, cen_n=0,   # cintas: cada enganche empieza de cero
                                       lane=None, tape_pre=None, tp0=None, tpq=None, tpp=None, ln_c=False, ln_y=False)''')
s = rep(s, '''"cintas_centrados": eng.get("cen_n", 0)})''',
           '''"cintas_centrados": eng.get("cen_n", 0), "cintas_previa": eng.get("tape_pre"),
                                                  "carril_lateral": (round(_lane_lat, 3) if _lane_lat is not None else None)})''')
open(f + ".tmp", "w").write(s); os.replace(f + ".tmp", f)

f = "src/g1_sim_adapter.py"; s = open(f).read()
s = rep(s, '''K_YAW = float(os.environ.get("G1_SIM_KYAW", "2.0"))      # 2.0*(0.45-0.10)=0.70 rad/s = 40 deg/s ; signo -''',
'''K_YAW = float(os.environ.get("G1_SIM_KYAW", "2.0"))      # 2.0*(0.45-0.10)=0.70 rad/s = 40 deg/s ; signo -
# ACOPLE DE MARCHA (G1_SIM_COUPLE="vy,wz", 18-nov-2026). Visto en el G1 real (G18_cin_07): girando en el sitio se
# desplaza de lado, y dando pasos de lado se gira. "vy,wz": m/s de lado mientras gira, rad/s de giro mientras da
# pasos de lado. Vacio = gemelo rigido de siempre.
try:
    C_GIRO_VY, C_LADO_WZ = [float(v) for v in os.environ.get("G1_SIM_COUPLE", "0,0").split(",")[:2]]
except Exception:
    C_GIRO_VY, C_LADO_WZ = 0.0, 0.0''')
s = rep(s, '''            self.b.publish_cmd(K_FWD * ly, -K_LAT * lx, -K_YAW * rx)''',
'''            _vy = -K_LAT * lx + (C_GIRO_VY if rx != 0.0 else 0.0)
            _wz = -K_YAW * rx + (C_LADO_WZ if lx != 0.0 else 0.0)
            self.b.publish_cmd(K_FWD * ly, _vy, _wz)''')
open(f + ".tmp", "w").write(s); os.replace(f + ".tmp", f)

f = "tools/pila_parada.sh"; s = open(f).read()
s = rep(s, '''  [ -n "$PARADA_CEN" ] && export G1_DOOR_TAPE_CEN="$PARADA_CEN"     # only with cintas: centre in the lane beyond this (m)
''', '''  [ -n "$PARADA_CEN" ] && export G1_DOOR_TAPE_CEN="$PARADA_CEN"     # only with cintas: centre in the lane beyond this (m)
  [ "$PARADA_CARRIL" = "1" ] && export G1_DOOR_TAPE_LANE=1         # only with cintas: read early, follow the lane line
''')
s = rep(s, '''${PARADA_CEN:+ centra>${PARADA_CEN}m}"; }''', '''${PARADA_CEN:+ centra>${PARADA_CEN}m}${PARADA_CARRIL:+ carril=$PARADA_CARRIL}"; }''')
s = rep(s, '''#   PARADA_CEN  only with cintas: if the lane reading says the robot is further than this (m) from the lane centre,
''', '''#   PARADA_CARRIL=1  only with cintas: lane mode. Reads the tapes when the door engagement starts (~1.8 m), keeps the
#               lane LINE in the map and walks to the pre-entry point correcting turn and offset on the way.
#   PARADA_CEN  only with cintas: if the lane reading says the robot is further than this (m) from the lane centre,
''')
open(f + ".tmp", "w").write(s); os.replace(f + ".tmp", f)
print("parche de carril aplicado")
