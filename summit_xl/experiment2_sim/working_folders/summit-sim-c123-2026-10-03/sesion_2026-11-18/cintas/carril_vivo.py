#!/usr/bin/env python3
"""Lee EN VIVO, con el robot PARADO, que giro y que descentrado saca el detector del carril de cintas
(detecta_carril.py) de lo que ve la camara ahora mismo. Solo lectura: no mueve el robot ni toca window.__cmd.

    cd ~/Documents/g1_pila_parada && source ~/g1env/bin/activate
    PYTHONPATH=src:tools python3 tools/carril_vivo.py "recto y centrado, a 1 m de la puerta" [--n 5] [--abre]

El texto es lo que dice la PERSONA sobre como esta colocado el robot: es la referencia contra la que se compara
el numero. Guarda la foto, la foto con las rectas dibujadas y una linea por lectura en
calib_luz/<fecha>/carril.jsonl.

PROTOTIPO del 18-nov-2026, sin calibrar: focal nominal (1200 px a 1280), separacion entre cintas 0,78 m (tomada
con la metrica el 18-nov), sin correccion de sesgo. No esta conectado a la parada ni a ningun control.
"""
import base64
import io
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "tools"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = 1
    if "--n" in sys.argv:
        n = max(1, int(sys.argv[sys.argv.index("--n") + 1])); args = [a for a in args if a != str(n)]
    if not args:
        sys.exit(__doc__)
    etiqueta = " ".join(args)
    W = float(os.environ.get("CARRIL_W", "0.78")); f = float(os.environ.get("CARRIL_F", "1200"))

    import vision_sample as V            # trae la guarda del semaforo del G1 y el JS del fotograma en alta
    import g1_nav_v2 as g
    import detecta_carril as D
    from PIL import Image

    print("[aviso] solo lectura. Robot PARADO: no lo lances con una travesia en marcha.")
    _ws = os.environ.get("G1_WS")
    cdp = g.CDP(_ws) if _ws else g.CDP(g.discover_ws())
    try:
        cdp.call("Runtime.enable")
    except Exception:
        pass
    dia = time.strftime("%Y-%m-%d"); dst = os.path.join(RAIZ, "calib_luz", dia); os.makedirs(dst, exist_ok=True)
    ultimo = None
    for i in range(n):
        o = None
        for _ in range(12):
            try:
                hq = cdp.eval(V.CAM_HQ_JS)
                o = json.loads(hq) if hq else None
            except Exception:
                o = None
            if o and str(o.get("d", "")).startswith("data:image"):
                break
            o = None; time.sleep(0.4)
        if not o:
            print("  [%d/%d] sin fotograma" % (i + 1, n)); continue
        raw = base64.b64decode(o["d"].split(",", 1)[1])
        nom = "carril_%s_%03d.jpg" % (time.strftime("%H%M%S"), i + 1)
        open(os.path.join(dst, nom), "wb").write(raw)
        r = D.analiza(nom, f, W, dst, im=Image.open(io.BytesIO(raw)))
        fila = {"hora": time.strftime("%Y-%m-%d %H:%M:%S"), "etiqueta": etiqueta, "fichero": nom,
                "W": W, "f": f, "resultado": {k: v for k, v in r.items() if k != "foto"}}
        with open(os.path.join(dst, "carril.jsonl"), "a") as w:
            w.write(json.dumps(fila, ensure_ascii=False) + "\n")
        if not r["ok"]:
            print("  [%d/%d] %s  NO veo el carril: %s" % (i + 1, n, nom, r["motivo"]))
        else:
            psi, c = r["eje_respecto_camara_deg"], r["centro_carril_m"]
            giro = "recto (%.1f)" % abs(psi) if abs(psi) < 1 else "girado %.1f grados a la %s" % (abs(psi), "IZQUIERDA" if psi > 0 else "DERECHA")
            lat = "centrado (%.0f cm)" % abs(c * 100) if abs(c) < 0.02 else "%.0f cm a la %s" % (abs(c) * 100, "IZQUIERDA" if c > 0 else "DERECHA")
            print("  [%d/%d] %s  %s | %s | altura camara %.2f m" % (i + 1, n, nom, giro, lat, r["altura_camara_m"]))
            ultimo = os.path.join(dst, nom.replace(".jpg", "_carril.jpg"))
        if n > 1 and i < n - 1:
            time.sleep(1.0)
    print("«%s» -> calib_luz/%s/carril.jsonl" % (etiqueta, dia))
    if "--abre" in sys.argv and ultimo and os.path.exists(ultimo):
        subprocess.Popen(["eog", ultimo], env=dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0")),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
