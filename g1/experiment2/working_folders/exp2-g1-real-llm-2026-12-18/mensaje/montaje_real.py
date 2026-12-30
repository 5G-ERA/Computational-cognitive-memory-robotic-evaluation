#!/usr/bin/python3
"""21-dic-2026 · Por brazo, el montaje ENTERO que imprimirá «relevo_g1real_<brazo>.py autoriza» en real, si se autoriza con la
v2 y la c_S3 congeladas del brazo (las que usa prueba_carga_brazos.py). Carga el brazo como su LANZADOR (Opus con el cliente
guardado, Luna con la configuración sin image_generation) y llama a R.montaje(v2, c_S3). Sólo huellas: no autoriza, no lanza,
no llama a ningún modelo, no abre el contenido de la v2 ni de la c_S3 (sólo su sha256).
Lo que vale es lo que imprima «autoriza» el día: esto sirve para rellenar la declaración y comprobarla contra eso.
    /usr/bin/python3 -B -E montaje_real.py kimi|claude-opus-cc|gpt-luna-codex"""
import importlib.util
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.pop("MANTLE_ENSAYO", None)
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import relevo_g1real                                  # noqa: E402

brazo = sys.argv[1]
_sp = importlib.util.spec_from_file_location("lanzador_del_brazo", str(AQUI / relevo_g1real.LANZADOR[brazo]))
_sp.loader.exec_module(importlib.util.module_from_spec(_sp))
RM, R = relevo_g1real.carga(brazo)
d = R.congeladas_dir()
hl, hc = R.sha(d / "liberacion_v2.json"), R.sha(d / "calibracion_S3.json")
m, h = R.montaje(hl, hc)
print("brazo %s · v2 %s… · c_S3 %s… · relevo_g1real.py %s… · lanzador %s %s… · montaje %s"
      % (brazo, hl[:12], hc[:12], R.sha(AQUI / "relevo_g1real.py")[:12], relevo_g1real.LANZADOR[brazo],
         R.sha(AQUI / relevo_g1real.LANZADOR[brazo])[:12], h))
