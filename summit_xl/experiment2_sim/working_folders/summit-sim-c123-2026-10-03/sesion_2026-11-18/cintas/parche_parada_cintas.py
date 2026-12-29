#!/usr/bin/env python3
"""Parche (18-nov-2026): referencia de rumbo por CINTAS en la parada del punto previo (G1_DOOR_HOLD_REF=cintas).
Se aplica una vez sobre src/g1_goto.py y tools/pila_parada.sh de g1_pila_parada. Todo lo nuevo va tras
`DOOR_HOLD_REF == "tape"`: sin esa variable el comportamiento es el de antes."""
import sys
def rep(s, viejo, nuevo, n=1):
    assert s.count(viejo) == n, "ancla no unica (%d): %r" % (s.count(viejo), viejo[:70])
    return s.replace(viejo, nuevo)
f = "src/g1_goto.py"; s = open(f).read()
assert "DOOR_TAPE_TOL" not in s, "ya aplicado"
s = rep(s, '''if DOOR_HOLD_REF not in ("cam", "map"):
    raise SystemExit("G1_DOOR_HOLD_REF debe ser cam o map, no %r" % DOOR_HOLD_REF)''',
'''if DOOR_HOLD_REF in ("cintas", "tape"):
    DOOR_HOLD_REF = "tape"
if DOOR_HOLD_REF not in ("cam", "map", "tape"):
    raise SystemExit("G1_DOOR_HOLD_REF debe ser cam, map o cintas, no %r" % DOOR_HOLD_REF)
# --- RUMBO POR CINTAS (G1_DOOR_HOLD_REF=cintas, 18-nov-2026). Dos cintas blancas en el suelo, una desde el pie de
# cada jamba, forman un carril. Con el robot YA PARADO en la parada, se toma un fotograma, tools/detecta_carril.py
# saca cuanto esta girado el robot respecto al eje del carril, y la parada exige ese giro dentro de
# G1_DOOR_TAPE_TOL antes de congelar: si no, vuelve a alinear (girando sobre si mismo, con el rumbo del SLAM
# como realimentacion) y mide otra vez. Si no ve las cintas tres veces, lo apunta y sigue como con la camara.
# SOLO corrige el giro; el descentrado lateral se mide y se apunta, no se corrige. PROTOTIPO sin calibrar.
DOOR_TAPE_TOL = float(os.environ.get("G1_DOOR_TAPE_TOL", "3.0"))    # deg: giro maximo respecto al eje del carril
DOOR_TAPE_W = float(os.environ.get("G1_DOOR_TAPE_W", "0.78"))       # m entre cintas (metrica, 18-nov-2026)
DOOR_TAPE_F = float(os.environ.get("G1_DOOR_TAPE_F", "1200"))       # focal nominal en px a 1280 de ancho
DOOR_TAPE_SETTLE = 0.6                                              # s quieto antes de tomar el fotograma
DOOR_TAPE_FAILS = 3                                                 # fotogramas sin carril antes de rendirse''')
s = rep(s, '''def cam_floor_clear(cam):''',
'''_TAPE_JS = ("(function(){var v=document.querySelector('video');if(!v||!v.videoWidth)return '';"
            "var c=window.__camhq||(window.__camhq=document.createElement('canvas'));"
            "c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0);"
            "try{return c.toDataURL('image/jpeg',0.85);}catch(e){return '';}})()")


def tape_measure(cdp):
    """Giro del robot respecto al eje del carril de cintas, con un fotograma de AHORA (robot parado).
    Devuelve (giro_deg, lateral_m, altura_camara_m) o None. giro + = robot girado a la IZQUIERDA del eje;
    lateral + = robot a la IZQUIERDA del centro del carril. Nunca lanza: un fallo es None."""
    try:
        j = cdp.eval(_TAPE_JS)
        if not (j and isinstance(j, str) and j.startswith("data:image")):
            return None
        import base64, io
        from PIL import Image
        _td = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
        if _td not in sys.path:
            sys.path.insert(0, _td)
        import detecta_carril as _dc
        r = _dc.analiza("vivo", DOOR_TAPE_F, DOOR_TAPE_W, "",
                        im=Image.open(io.BytesIO(base64.b64decode(j.split(",", 1)[1]))))
        if not r.get("ok"):
            return None
        psi = float(r["eje_respecto_camara_deg"]); lat = float(r["centro_carril_m"]); hc = float(r["altura_camara_m"])
        if not (abs(psi) < 60.0 and 1.0 < hc < 2.0):       # deteccion incoherente: no se usa
            return None
        return psi, lat, hc
    except Exception:
        return None


def cam_floor_clear(cam):''')
s = rep(s, '''                            if eng["state"] == "FROZEN":                  # el tic congelado ya quedo grabado: ahora cruza''',
'''                            if (DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "tape" and eng["state"] in ("ALIGN", "HOLD")
                                    and eng.get("tape_head") is not None):
                                he = (eng["tape_head"] - yaw + 180) % 360 - 180     # rumbo respecto al eje del carril
                                _atol = DOOR_TAPE_TOL
                            if eng["state"] == "FROZEN":                  # el tic congelado ya quedo grabado: ahora cruza''')
s = rep(s, '''eng.update(state="HOLD", ts=now, h0=eng.get("h0") or now, hq=None, hp=(now, x, y, yaw))''',
           '''eng.update(state="HOLD", ts=now, h0=eng.get("h0") or now, hq=None, hp=(now, x, y, yaw), tape_ok=False)''')
s = rep(s, '''                                    if now - eng["hq"] >= DOOR_HOLD_S:
''',
'''                                    if (DOOR_HOLD_REF == "tape" and not eng.get("tape_ok") and not eng.get("tape_off")
                                            and now - eng["hq"] >= DOOR_TAPE_SETTLE):
                                        _tp = tape_measure(cdp)               # bloquea ~1 s; la orden es cero
                                        if _tp is None:
                                            eng["tape_fail"] = eng.get("tape_fail", 0) + 1
                                            lg.write(f"DOOR-TAPE sin carril en el fotograma ({eng['tape_fail']}/{DOOR_TAPE_FAILS}) t={now-t0:.0f}s\\n")
                                            if eng["tape_fail"] >= DOOR_TAPE_FAILS:
                                                eng["tape_off"] = True; eng["tape_head"] = None
                                                lg.write("DOOR-TAPE se rinde: la parada sigue con la referencia de camara\\n")
                                                rd.event("door_tape_off", now - t0, x, y, {"fallos": eng["tape_fail"]})
                                        else:
                                            eng["tape_n"] = eng.get("tape_n", 0) + 1
                                            eng["tape_psi"] = round(_tp[0], 1); eng["tape_lat"] = round(_tp[1], 3)
                                            eng["tape_head"] = yaw - _tp[0]   # he = tape_head - yaw = -giro
                                            eng["tape_ok"] = abs(_tp[0]) <= DOOR_TAPE_TOL
                                            lg.write(f"DOOR-TAPE lectura#{eng['tape_n']} t={now-t0:.0f}s giro={_tp[0]:+.1f} lateral={_tp[1]:+.2f}m "
                                                     f"h_cam={_tp[2]:.2f} tol={DOOR_TAPE_TOL:.1f} -> {'dentro' if eng['tape_ok'] else 'fuera: re-alinea'}\\n")
                                            rd.event("door_tape", now - t0, x, y,
                                                     {"n": eng["tape_n"], "giro": eng["tape_psi"], "lateral": eng["tape_lat"],
                                                      "h_cam": round(_tp[2], 2), "tol": DOOR_TAPE_TOL, "dentro": bool(eng["tape_ok"]),
                                                      "yaw": round(yaw, 1)})
                                    if (now - eng["hq"] >= DOOR_HOLD_S
                                            and (DOOR_HOLD_REF != "tape" or eng.get("tape_ok") or eng.get("tape_off"))):
''')
s = rep(s, '''"umbral_v": DOOR_HOLD_V, "umbral_yr": DOOR_HOLD_YR, "pedido_s": DOOR_HOLD_S})''',
           '''"umbral_v": DOOR_HOLD_V, "umbral_yr": DOOR_HOLD_YR, "pedido_s": DOOR_HOLD_S,
                                                  "cintas_giro": eng.get("tape_psi"), "cintas_lateral": eng.get("tape_lat"),
                                                  "cintas_lecturas": eng.get("tape_n", 0), "cintas_sin_ver": bool(eng.get("tape_off"))})''')
open(f, "w").write(s)
f = "tools/pila_parada.sh"; s = open(f).read()
s = rep(s, '''  [ -n "$PARADA_MAP" ] && export G1_DOOR_HOLD_MAP="$PARADA_MAP"
''', '''  [ -n "$PARADA_MAP" ] && export G1_DOOR_HOLD_MAP="$PARADA_MAP"
  [ -n "$PARADA_TOL" ] && export G1_DOOR_TAPE_TOL="$PARADA_TOL"     # only with PARADA_REF=cintas
''')
s = rep(s, '''${PARADA_MAP:+ map<=$PARADA_MAP}"; }''', '''${PARADA_MAP:+ map<=$PARADA_MAP}${PARADA_TOL:+ tol_cintas<=$PARADA_TOL}"; }''')
s = rep(s, '''#   PARADA_REF  heading reference during align + hold: cam (default) | map
''', '''#   PARADA_REF  heading reference during align + hold: cam (default) | map | cintas (floor tape lane, prototype)
#   PARADA_TOL  only with cintas: max turn (deg) relative to the lane axis before freezing (default 3.0)
''')
s = rep(s, '''                 e.get("ref"), e.get("camara_gobierna"), e.get("umbral_v"), e.get("umbral_yr")))''',
'''                 e.get("ref"), e.get("camara_gobierna"), e.get("umbral_v"), e.get("umbral_yr")))
        if e.get("cintas_lecturas") or e.get("cintas_sin_ver"):
            print("  CINTAS giro=%s lateral=%s m lecturas=%s sin_ver=%s tol=%s" % (e.get("cintas_giro"), e.get("cintas_lateral"),
                  e.get("cintas_lecturas"), e.get("cintas_sin_ver"), e.get("tol_deg")))''')
s = rep(s, '''if "HOLD timeout" in l or "DOOR-ENG frozen" in l or l.startswith("REACHED"):''',
           '''if "HOLD timeout" in l or "ALIGN timeout" in l or "DOOR-ENG frozen" in l or "DOOR-TAPE" in l or l.startswith("REACHED"):''')
open(f, "w").write(s)
print("parche aplicado")
