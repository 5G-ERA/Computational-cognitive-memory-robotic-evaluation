#!/usr/bin/env python3
"""Recuento de D4 SIN desenlaces (25-nov-2026). Lo corre sólo quien escribe la recogida; imprime sólo recuentos.

Lee los trabajos de una carpeta sellada (D4_reserva_sellada/ o, en el humo, ruta_prueba/) con salud_rc.salud(), que no
calcula desenlace, e imprime:
  · ensayos escritos, salidas infactibles, con señal de sistema (→ se repiten una vez), válidos
  · guarda del banco: cuántos con ritmo del controlador < 19,5 Hz y cuántos con la sincronía fallida
  · la lista de trial_id con señal de sistema, para la cola de repetición (un trial_id no dice nada del desenlace)
  · V2: cuántos traen laser_v2_ok verdadero y cuántos falso (simulador del banco de B1 y ajuste sin sesgo)
Nunca imprime estado de Nav2, choque, avance, holgura, éxito ni categoría.
  python3 valida_d4.py DIR_SELLADO [--repite FICHERO]
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
d = sys.argv[1]
_m = os.path.join(os.path.dirname(os.path.abspath(d)), "mapa_fino", "mapa_25mm_vano.yaml")   # versión FINAL: el mundo del
if os.path.exists(_m):                                                                     # banco de esa carpeta
    os.environ.setdefault("MUNDO_B1", _m)
import salud_rc

C = os.path.join(d, "corridas"); L = os.path.join(d, "log")
S = []
for f in sorted(glob.glob(os.path.join(C, "*.jsonl"))):
    S += salud_rc.salud(C, L, os.path.basename(f)[:-6])
n = len(S); inf = sum(s["infactible"] for s in S); sis = [s["trial_id"] for s in S if s["senal_sistema"]]
lento = sum(1 for s in S if s["hz_ctl"] is not None and s["hz_ctl"] < 19.5); sinc = sum(1 for s in S if s["sinc_ok"] is False)
print(json.dumps(dict(escritos=n, infactibles=inf, con_senal_sistema=len(sis), validos=n - inf - len(sis),
                      ritmo_bajo_19_5=lento, sinc_fallida=sinc,
                      laser_v2_ok=sum(1 for s in S if s.get("laser_v2_ok") is True),
                      laser_v2_mal=sum(1 for s in S if s.get("laser_v2_ok") is False)), ensure_ascii=False))
if len(sys.argv) > 3 and sys.argv[2] == "--repite":
    open(sys.argv[3], "w").write("\n".join(sis) + ("\n" if sis else ""))
