"""Parche 3 (17-nov): la referencia de rumbo de la parada es un parametro, G1_DOOR_HOLD_REF = cam | map."""
from pathlib import Path
f = Path.home() / "Documents/g1_pila_parada/src/g1_goto.py"
t = f.read_text()


def rep(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)


rep('''DOOR_HOLD_MAX = float(os.environ.get("G1_DOOR_HOLD_MAX", "25.0"))   # s maximos entre alinear y congelar; despues aborta el enganche
''', '''DOOR_HOLD_MAX = float(os.environ.get("G1_DOOR_HOLD_MAX", "25.0"))   # s maximos entre alinear y congelar; despues aborta el enganche
# Referencia del rumbo en la parada (decision de Adrian, 17-nov: por defecto lo que ve la camara; las dos opciones
# quedan como parametro para probarlas). cam = como hasta ahora: el rumbo al vano que da la camara cuando es fresco y
# sano, y si no el eje del mapa. map = durante la alineacion y la parada manda SIEMPRE el eje del mapa (como en el
# Summit); la camara se sigue registrando pero no gobierna. Durante el cruce no cambia nada en ninguno de los dos.
DOOR_HOLD_REF = os.environ.get("G1_DOOR_HOLD_REF", "cam").strip().lower()
if DOOR_HOLD_REF not in ("cam", "map"):
    raise SystemExit("G1_DOOR_HOLD_REF debe ser cam o map, no %r" % DOOR_HOLD_REF)
''')

rep('''                                    he = _db
''', '''                                    if not (DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "map" and eng["state"] in ("ALIGN", "HOLD")):
                                        he = _db                          # con REF=map, alinear y parar van por el eje del mapa
''')

rep('''                                                 f"quieto={_hqs:.1f}s v={_hv:.3f} yr={_hw:.1f} espera={_hes:.1f}s\\n")
''', '''                                                 f"quieto={_hqs:.1f}s v={_hv:.3f} yr={_hw:.1f} espera={_hes:.1f}s ref={DOOR_HOLD_REF}\\n")
''')

rep('''                                                  "espera_s": round(now - eng["h0"], 1)})
''', '''                                                  "espera_s": round(now - eng["h0"], 1), "ref": DOOR_HOLD_REF,
                                                  "camara_gobierna": bool(he != he_map), "tol_deg": _atol,
                                                  "umbral_v": DOOR_HOLD_V, "umbral_yr": DOOR_HOLD_YR, "pedido_s": DOOR_HOLD_S})
''')
f.write_text(t)
print("parche 3 aplicado")
