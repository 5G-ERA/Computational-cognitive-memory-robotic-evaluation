#!/usr/bin/python3
"""Prueba EN EL MAC del juez del banco real (banco_real_juzga.py) · 21-dic-2026. Sin robot, sin gpuedge, sin modelo.
Arma una carpeta SINTÉTICA con la forma de lo que dejará banco_real.sh (ficheros del runner tomados del banco del gemelo
del 18-dic y del registro real del 17-dic, con los valores cambiados a los de la sesión) y comprueba que:
  · con todo bien, las 13 comprobaciones pasan;
  · cada fallo sembrado tumba SU comprobación (y se dice qué otras caen con ella).
No acredita nada del robot: sólo que el juez lee esos formatos y aplica lo escrito.
    /usr/bin/python3 -B -E prueba_juez.py"""
import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
TAREA = os.path.dirname(os.path.dirname(AQUI))
GEM = os.path.join(TAREA, "pila", "banco_gemelo", "resultados_20261218")
R17 = os.path.join(TAREA, "prueba_seco", "runs_17dic", "20261217_181148_ours_B.json")
BASE = os.path.join(TAREA, "tmp", "prueba_juez_banco_real")
OBJ = (-3.0303, 0.6452, 154.5)
RUNNER = "634dae46666133a3b961c67a025f14a6721399b05b6e7395170b7745c77d3ea0"
PARADA = (-3.10, 0.55, 140.0)                       # una parada del lado A, como las del 17-dic


def J(*p):
    return json.load(open(os.path.join(*p)))


def W(ruta, obj):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w") as f:
        json.dump(obj, f) if not isinstance(obj, str) else f.write(obj)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


EST0 = J(GEM, "canal", "BANCO_e_CROSS", "estado.json")
REG0 = J(GEM, "registros", "BANCO_e_CROSS.json")
ENV17 = J(R17)["env_g1"]


def estado(lab, pose, objetivo=None):
    e = copy.deepcopy(EST0)
    e.update(arm=lab, id="2026122%s_ours_B#3" % lab[-1], max_s=720.0, objetivo=None if objetivo is None else list(objetivo), env="real",
             run="2026122%s_ours_B.json" % lab[-1])
    e["pose"] = dict(e["pose"], x=pose[0], y=pose[1], yaw=pose[2])
    e["muestra"] = dict(e["muestra"], x=pose[0], y=pose[1], yaw=pose[2])
    return e


def registro(lab, resultado, decs):
    r = copy.deepcopy(REG0)
    r.update(arm=lab, label=lab, result=resultado, env="real", env_g1=dict(ENV17, G1_ARM=lab))
    ev = [e for e in r["events"] if e.get("kind") != "door_decision"]
    for acc, ori, ident in decs:
        ev.append({"kind": "door_decision", "t": 30.0, "x": -3.1, "y": 0.55, "accion": acc, "origen": ori,   # plano, como rd.event
                   "motivo": "m", "espera_s": 30.0, "id": ident})                                             # (g1_goto.py l.2620)
    r["events"] = ev
    return r


def arma(R, siembra=None):
    if os.path.isdir(R):
        shutil.rmtree(R)
    os.makedirs(R)
    env_line = " ".join("%s=%s" % (k, v) for k, v in sorted(dict(ENV17, G1_ARM="BR_SECO", G1_DOOR_DECIDE="/home/x/g1_sesiones/20261221_banco/canal/BR_SECO",
                                                                    G1_DOOR_DECIDE_MAX="720", G1_PERC="(set)").items()))
    W(os.path.join(R, "BR_SECO.seco.txt"), "--- fecha · ssh\n>>> BR_SECO -> WAIT …\nDRY: would check the chain …\n%s\nrc=0\n" % env_line)
    W(os.path.join(R, "BR_SECO.seco_ls.txt"), "--- fecha · ssh\nls: cannot access '/home/x/g1_sesiones/20261221_banco/canal/BR_SECO': No such file or directory\nrc=2\n")
    W(os.path.join(R, "BR_01.arranca.txt"), "--- command channel\n  taking the app's command channel …\n  channel taken\nrc=0\n")
    per = {}
    for lab, kind in (("BR_01", "tiempo"), ("BR_02", "cross"), ("BR_03", "abort"), ("BR_04", "objetivo"), ("BR_05", "ids")):
        c = os.path.join(R, "canal", lab)
        pose = (OBJ[0] + 0.05, OBJ[1] - 0.04, OBJ[2] + 3.0) if kind == "objetivo" else PARADA
        e = estado(lab, pose, OBJ if kind == "objetivo" else None)
        W(os.path.join(c, "estado.json"), e)
        ident = e["id"]
        if kind in ("cross", "objetivo"):
            ac = {"id": ident, "accion": "cross", "origen": "fichero", "motivo": "people order (g1_paso.sh)", "espera_s": 47.3}
            reg = registro(lab, "reached", [("cross", "fichero", ident)])
            per[lab] = {"cruzo": "si", "se_movio": "no"}
        elif kind == "tiempo":
            ac = {"id": ident, "accion": "abort", "origen": "tiempo", "motivo": "sin decision", "espera_s": 720.4}
            reg = registro(lab, "aborted_door_decision", [("abort", "tiempo", ident)])
            per[lab] = {"cruzo": "no", "se_movio": "no"}
        else:
            ac = {"id": ident, "accion": "abort", "origen": "fichero", "motivo": "people order (g1_paso.sh)", "espera_s": 61.0}
            reg = registro(lab, "aborted_door_decision", [("abort", "fichero", ident)])
            per[lab] = {"cruzo": "no", "se_movio": "no"}
        W(os.path.join(c, "acuse.json"), ac)
        W(os.path.join(c, "run.json"), reg)
        W(os.path.join(c, "fin.json"), {"label": lab, "exit_code": 0, "run_file": e["run"], "runner_sha256": RUNNER, "battery": "80",
                                        "run_files_with_this_label": 1, "run_sha256": sha(os.path.join(c, "run.json"))})
        W(os.path.join(c, "latido.json"), {"id": ident, "espera_s": 30.0, "max_s": 720.0, "pose": e["pose"]})
        W(os.path.join(R, "%s.mira_fin.txt" % lab), "acuse.json\nestado.json\nfin.json\nlatido.json\nrun.json\n  estado.json  12:00:00\n  no run alive\nrc=0\n")
    ident1 = J(R, "canal", "BR_01", "estado.json")["id"]
    for i in range(14):
        esp = min(30.0 + 55.0 * i, 720.4)
        dx = 0.004 * i
        W(os.path.join(R, "latidos", "BR_01", "latido_%02d.json" % (i + 1)),
          {"id": ident1, "espera_s": esp, "max_s": 720.0, "pose": {"x": PARADA[0] + dx, "y": PARADA[1], "yaw": PARADA[2] + 0.2 * i}})
    W(os.path.join(R, "BR_01.tarde.txt"), "--- fecha · ssh\nSTOP: this stop already has its answer (acuse.json). Nothing sent.\nrc=3\n")
    W(os.path.join(R, "BR_01.tarde_ls.txt"), "--- fecha · ssh\nacuse.json\nestado.json\nfin.json\nlatido.json\nrun.json\nrc=0\n")
    W(os.path.join(R, "BR_05.ids_paso.txt"), "--- fecha\nSTOP: the waiting stop is not X_OTRA.\nrc=3\n")
    for q, s in (("cross_otra_id", 41), ("cross_sin_id", 53)):
        W(os.path.join(R, "BR_05.ids_%s.txt" % q), "estado.json: id=…\nescrito decision.json: {…}\nrc=0\n")
        W(os.path.join(R, "BR_05.ids_%s_mira.txt" % q), "  estado.json  12:00:00\n  latido.json  12:00:41\n  acuse.json  -\n  fin.json  -\n"
                                                         "  waiting %d s of 720 s\n  a run is ALIVE\nrc=0\n" % s)
    W(os.path.join(R, "PERSONAS.json"), per)
    if siembra:
        siembra(R)


def juzga(R):
    p = subprocess.run(["/usr/bin/python3", "-B", "-E", os.path.join(AQUI, "banco_real_juzga.py"), R], capture_output=True, text=True)
    j = json.load(open(os.path.join(R, "JUICIO.json"))) if os.path.exists(os.path.join(R, "JUICIO.json")) else []
    return p.returncode, {x["comprobacion"].split()[0]: x["pasa"] for x in j}, p.stdout + p.stderr


def edita(ruta, **kw):
    def f(R):
        d = J(R, *ruta); d.update(kw); W(os.path.join(R, *ruta), d)
        if ruta[-1] == "run.json":                                     # fin.json lleva la huella del registro
            fn = os.path.join(R, ruta[0], ruta[1], "fin.json"); d2 = J(fn); d2["run_sha256"] = sha(os.path.join(R, *ruta)); W(fn, d2)
    return f


def texto(n, viejo, nuevo):
    def f(R):
        t = open(os.path.join(R, n)).read(); assert viejo in t, (n, viejo); W(os.path.join(R, n), t.replace(viejo, nuevo))
    return f


def deriva(R):
    l = J(R, "latidos", "BR_01", "latido_07.json"); l["pose"]["x"] += 0.25; W(os.path.join(R, "latidos", "BR_01", "latido_07.json"), l)


def lejos(R):
    e = J(R, "canal", "BR_04", "estado.json")
    for k in ("pose", "muestra"):
        e[k]["x"] = OBJ[0] + 0.30
    W(os.path.join(R, "canal", "BR_04", "estado.json"), e)


def otra_pila(R):
    edita(("canal", "BR_03", "run.json"), env_g1=dict(ENV17, G1_ARM="BR_03", G1_VCAP="0.30"))(R)


def personas(R):
    d = J(R, "PERSONAS.json"); d["BR_02"]["cruzo"] = "no"; W(os.path.join(R, "PERSONAS.json"), d)


SIEMBRAS = [
    ("seco sin la espera declarada", texto("BR_SECO.seco.txt", "G1_DOOR_DECIDE_MAX=720", "G1_DOOR_DECIDE_MAX=20"), {"0"}),
    ("un latido con 0,25 m de deriva", deriva, {"2"}),
    ("acaba por tiempo antes de 720 s", edita(("canal", "BR_01", "acuse.json"), espera_s=500.0), {"3"}),
    ("el «cross» tarde se escribe", texto("BR_01.tarde.txt", "STOP: this stop already has its answer (acuse.json). Nothing sent.",
                                          "  decision 'cross' written for X (12:00:00)"), {"4"}),
    ("Natan dice que BR_02 no cruzó", personas, {"5"}),
    ("el «cross» llega a los 130 s", edita(("canal", "BR_02", "acuse.json"), espera_s=130.0), {"6"}),
    ("el abort sale por el plano", edita(("canal", "BR_03", "acuse.json"), origen="plano"), {"7", "10"}),
    ("la parada del objetivo, a 0,30 m", lejos, {"8"}),
    ("tras el id ajeno ya hay acuse", texto("BR_05.ids_cross_otra_id_mira.txt", "acuse.json  -", "acuse.json  12:00:42"), {"9"}),
    ("el canal de mando no se tomó", texto("BR_01.arranca.txt", "channel taken", "STOP: could not take the command channel."), {"11"}),
    ("BR_03 con otro techo de velocidad", otra_pila, {"12"}),
    ("queda una travesía viva tras BR_05", texto("BR_05.mira_fin.txt", "no run alive", "a run is ALIVE"), {"12"}),
]


def main():
    print("prueba del juez del banco real · %s · %s" % (time.strftime("%Y-%m-%d %H:%M:%S %Z"), BASE))
    ok_total = []
    R = os.path.join(BASE, "bien")
    arma(R)
    rc, v, out = juzga(R)
    bien = rc == 0 and len(v) == 13 and all(v.values())
    ok_total.append(bien)
    print("%-5s todo bien: %d de %d pasan%s" % ("PASA" if bien else "FALLA", sum(v.values()), len(v),
                                              "" if bien else "\n" + out[-2500:]))
    for nombre, f, esperadas in SIEMBRAS:
        R = os.path.join(BASE, "siembra_%02d" % (len(ok_total)))
        arma(R, f)
        rc, v, out = juzga(R)
        caen = {k for k, x in v.items() if not x}
        b = rc == 0 and len(v) == 13 and caen == esperadas
        ok_total.append(b)
        print("%-5s %s: caen %s (se esperaba %s)" % ("PASA" if b else "FALLA", nombre, sorted(caen, key=int), sorted(esperadas, key=int)))
    print("RESULTADO: %d de %d" % (sum(ok_total), len(ok_total)))
    return 0 if all(ok_total) else 1


if __name__ == "__main__":
    sys.exit(main())
