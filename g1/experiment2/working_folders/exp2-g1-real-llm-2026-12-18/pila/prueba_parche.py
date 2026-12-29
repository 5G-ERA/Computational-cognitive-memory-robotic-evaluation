#!/usr/bin/python3
"""Pruebas del parche SIN ejecutar la pila (no se importa g1_goto.py: sólo se lee, se compila y se sacan por AST las funciones
auxiliares `_decide_*`, que no tocan el robot) · 18-dic-2026.
    /usr/bin/python3 -I -B prueba_parche.py        salida 0 = todo pasa
Lo que NO prueba (no se puede sin robot o gemelo): el bucle de la pila con G1_DOOR_DECIDE y G1_DOOR_TARGET puestos.
Tras la revisión en contra del 18-dic se añaden tres cosas que SÍ se ejecutan, siempre fuera del bucle: (a) el bloque de
arranque del módulo (de «DOOR_DECIDE = …» al final de la ampliación), en un proceso aparte con variables de entorno de mentira;
(b) el trozo del freno por el plano del vano, sacado tal cual del fichero y ejecutado con poses inventadas; (c) las señales
SIGHUP y SIGTERM contra ese mismo bloque. Nada de eso prueba que el robot pare: sólo que el texto hace lo que dice."""
import ast
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import g1_estado as GE                                                   # noqa: E402

ORIG, PARCH, DIFF = AQUI + "/d880bab/src/g1_goto.py", AQUI + "/parcheada/src/g1_goto.py", AQUI + "/parche_g1_real_llm.diff"
RUNS = sorted(glob.glob(os.path.dirname(AQUI) + "/prueba_seco/runs_17dic/*.json"))
mal, n = [], 0


def ve(nombre, ok):
    global n
    n += 1
    print("  %-4s %s" % ("ok" if ok else "MAL", nombre))
    if not ok:
        mal.append(nombre)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def canal_previo(tmp):
    os.makedirs(tmp + "/canal_arranque", exist_ok=True)
    return tmp + "/canal_arranque"


def main():
    tmp = AQUI + "/_tmp_prueba"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp + "/a/src")
    shutil.copyfile(ORIG, tmp + "/a/src/g1_goto.py")
    r = subprocess.run(["patch", "-p1", "-s", "src/g1_goto.py", DIFF], cwd=tmp + "/a", capture_output=True, text=True)
    ve("el diff se aplica limpio sobre d880bab", r.returncode == 0 and not glob.glob(tmp + "/a/src/*.rej"))
    ve("y da el fichero parcheado byte a byte", sha(tmp + "/a/src/g1_goto.py") == sha(PARCH))
    t = open(PARCH, encoding="utf-8").read()
    arbol = ast.parse(t)
    ve("el fichero parcheado compila", True)
    lin = t.split("\n")
    o = open(ORIG, encoding="utf-8").read().split("\n")
    quitadas = [l for l in subprocess.run(["diff", ORIG, PARCH], capture_output=True, text=True).stdout.split("\n") if l.startswith("< ")]
    ve("sólo se cambian 3 líneas del original; lo demás son añadidos",
       len(quitadas) == 3 and len(lin) - len(o) == sum(1 for l in open(DIFF) if l.startswith("+") and not l.startswith("+++")) - 3)
    puestas = [l[2:] for l in subprocess.run(["diff", ORIG, PARCH], capture_output=True, text=True).stdout.split("\n") if l.startswith("> ")]
    ve("dos de las tres llevan «_tgt_on» (falso sin G1_DOOR_TARGET) y la tercera es la lista de paradas comandadas, igual más «ENG-DEC»",
       sum(1 for l in quitadas if "DOOR_ENG_TOL" in l or 'DOOR_HOLD_REF == "map"' in l) == 2
       and sum(1 for l in quitadas if l.rstrip().endswith('"DWA-T", "SEEK-T"))')) == 1
       and sum(1 for l in puestas if l.rstrip().endswith('"DWA-T", "SEEK-T",')) == 1)
    # ---- (18-dic, revisión) dónde cuelga cada rama nueva
    nav = next(x for x in arbol.body if isinstance(x, ast.FunctionDef) and x.name == "navigate_to")
    bloques = [(x.lineno, x.end_lineno) for x in ast.walk(nav)
               if isinstance(x, ast.If) and isinstance(x.test, ast.Name) and x.test.id == "DOOR_DECIDE"]

    def dentro(texto):
        ii = [i + 1 for i, l in enumerate(lin) if texto in l and not l.lstrip().startswith("#")]
        return bool(ii) and all(any(a <= i <= b for a, b in bloques) for i in ii)
    ve("«ph = \"ENG-DEC\"» sólo se pone dentro de «if DOOR_DECIDE:» (sin la variable, la lista de paradas no cambia de efecto)",
       dentro('ph = "ENG-DEC"') and "ENG-DEC" not in open(ORIG, encoding="utf-8").read())
    ve("el freno por el plano del vano está dentro de «if DOOR_DECIDE:»", dentro('eng["dec_lado"]') and dentro('("plano",'))
    ve("el acuse de la espera cortada lleva «if DOOR_DECIDE and …» y va en el finally de navigate_to",
       sum(1 for l in lin if l.strip().startswith('if DOOR_DECIDE and eng.get("dec") == "espera":')) == 1
       and any(isinstance(x, ast.Try) and any("interrumpida" in ast.unparse(y) for y in x.finalbody) for x in ast.walk(nav)))
    i_t = [i for i, l in enumerate(lin) if l.strip() == 'elif now - eng["dec_t0"] > DOOR_DECIDE_MAX:']
    i_c = [i for i, l in enumerate(lin) if l.strip() == 'elif _dd is not None and _dd[0] == "cross":']
    ve("el tiempo agotado se mira ANTES que el «cross» (una sola vez cada rama)", len(i_t) == 1 and len(i_c) == 1 and i_t[0] < i_c[0])
    # ---- el bloque de arranque del módulo, ejecutado en un proceso aparte con el entorno de mentira
    i0 = next(i for i, l in enumerate(lin) if l.startswith('DOOR_DECIDE = os.environ.get("G1_DOOR_DECIDE"'))
    i1 = next(i for i, l in enumerate(lin) if "SIGHUP/SIGTERM sin manejar" in l)
    bloque = "\n".join(lin[i0:i1 + 1])
    pre = ("import os, sys, math, signal\nDOOR_HOLD_S = float(os.environ.get('P_HOLD', '2.0'))\n"
           "DOOR_ENGAGE = os.environ.get('G1_DOOR_ENGAGE', '1') == '1'\nDOOR_HOLD_REF = os.environ.get('P_REF', 'cam')\nDOOR_ENG_TOL = 0.22\n")

    def arranca(env, cola="print('ARRANCA')"):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("G1_", "P_"))}
        e.update(env)
        r = subprocess.run([sys.executable, "-I", "-B", "-c", pre + bloque + "\n" + cola], env=e, capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()
    base = {"G1_DOOR_DECIDE": canal_previo(tmp), "G1_DOOR_DECIDE_MAX": "40"}
    ve("con G1_DOOR_DECIDE y valores buenos, el bloque arranca", arranca(base) == (0, "ARRANCA"))
    for malo in ("nan", "inf", "-inf", "0", "-5"):
        rc, sal = arranca(dict(base, G1_DOOR_DECIDE_MAX=malo))
        ve("G1_DOOR_DECIDE_MAX=%s → no arranca" % malo, rc != 0 and "G1_DOOR_DECIDE_MAX debe ser" in sal and "ARRANCA" not in sal)
    rc, sal = arranca(dict(base, G1_DOOR_DECIDE_MAX="veinte"))
    ve("G1_DOOR_DECIDE_MAX que no es un número → no arranca", rc != 0 and "ARRANCA" not in sal)
    rc, sal = arranca(dict(base, G1_DOOR_DECIDE_LATIDO="nan"))
    ve("G1_DOOR_DECIDE_LATIDO=nan → no arranca", rc != 0 and "G1_DOOR_DECIDE_LATIDO debe ser" in sal)
    rc, sal = arranca(dict(base, G1_DOOR_ENGAGE="0"))
    ve("G1_DOOR_DECIDE con la rutina de puerta apagada (G1_DOOR_ENGAGE=0) → no arranca", rc != 0 and "exige la rutina de puerta" in sal)
    rc, sal = arranca(dict(base, G1_DOOR_TARGET="-3.1,0.4,150", P_REF="tape"))
    ve("G1_DOOR_TARGET con la referencia por cintas → no arranca (no se elige quién manda)", rc != 0 and "pisan el objetivo" in sal)
    ve("G1_DOOR_TARGET con la referencia por cámara → arranca", arranca(dict(base, G1_DOOR_TARGET="-3.1,0.4,150")) == (0, "ARRANCA"))
    rc, sal = arranca({"G1_DOOR_DECIDE_MAX": "nan", "G1_DOOR_DECIDE_LATIDO": "inf", "G1_DOOR_ENGAGE": "0", "P_REF": "tape"},
                      "print('ARRANCA', signal.getsignal(signal.SIGHUP) is signal.SIG_DFL, signal.getsignal(signal.SIGTERM) is signal.SIG_DFL)")
    ve("SIN G1_DOOR_DECIDE nada de lo nuevo actúa: arranca con esos mismos valores y no instala manejadores de señal",
       (rc, sal) == (0, "ARRANCA True True"))
    for nombre in ("SIGHUP", "SIGTERM"):
        cola = ("import time\ntry:\n    os.kill(os.getpid(), signal.%s); time.sleep(2); print('SIN_SENAL')\n"
                "except KeyboardInterrupt as ex:\n    sys.__stdout__.write('KI %%s' %% ex)\n" % nombre)
        rc, sal = arranca(base, cola)
        ve("con G1_DOOR_DECIDE, %s llega como un Ctrl+C (KeyboardInterrupt: el «except» y el «finally» de la travesía corren)" % nombre,
           rc == 0 and sal.startswith("KI senal"))
    # ---- el trozo del freno por el plano, tal cual está en el fichero, con poses inventadas (eje 135°, centro en −3,90; 0,90)
    j0 = next(i for i, l in enumerate(lin) if l.strip().startswith('if _dfin is None and eng.get("dec") != "cross":'))
    trozo = lin[j0:j0 + 9]
    sang = len(trozo[0]) - len(trozo[0].lstrip())
    cod = compile("\n".join(l[sang:] for l in trozo), "freno_plano", "exec")
    import math
    ux, uy = math.cos(math.radians(135.0)), math.sin(math.radians(135.0))

    def anda(decs, ss):
        """El robot anda sobre el eje del vano: s (m, con signo) respecto al plano en cada tic; dec en cada tic. → tic del freno | None"""
        eng = {}
        for k, (dec, s) in enumerate(zip(decs, ss)):
            if dec is None:
                eng.pop("dec", None)
            else:
                eng["dec"] = dec
            v = dict(eng=eng, math=math, DOOR_CX=-3.90, DOOR_CY=0.90, DOOR_AXIS=135.0, x=-3.90 + s * ux, y=0.90 + s * uy, _dfin=None)
            exec(cod, v)
            if v["_dfin"] is not None:
                return k, v["_dfin"][0]
        return None
    ss = [-1.0, -0.6, -0.2, 0.1, 0.5]
    ve("freno por el plano: sin decisión, cambia de lado → para en ese tic (origen «plano»)", anda([None] * 5, ss) == (3, "plano"))
    ve("freno por el plano: esperando la decisión, deriva al otro lado → para", anda(["espera"] * 5, ss) == (3, "plano"))
    ve("freno por el plano: con «cross» obedecido antes del plano → no para", anda([None, "espera", "cross", "cross", "cross"], ss) is None)
    ve("freno por el plano: sin cambiar de lado → no para", anda([None] * 5, [-1.0, -0.8, -0.5, -0.3, -0.1]) is None)
    ve("freno por el plano: fuera del radio de la pila (1,4 m) no recuerda el lado (como door_crossed_geom)",
       anda([None] * 3, [-2.0, 2.0, 1.0]) is None)
    i_def = next(i for i, l in enumerate(lin) if l.strip().startswith("_tgt_on = "))
    usos = [i for i, l in enumerate(lin) if "_tgt_on" in l and i != i_def]
    ve("«_tgt_on» se define antes de sus %d usos y a menos sangría (mismo bloque del tic)" % len(usos),
       usos and all(i > i_def and (len(lin[i]) - len(lin[i].lstrip())) >= (len(lin[i_def]) - len(lin[i_def].lstrip())) for i in usos))
    ve("las ramas nuevas de módulo cuelgan de DOOR_DECIDE (G1_DOOR_TARGET sin G1_DOOR_DECIDE no arranca)",
       'raise SystemExit("G1_DOOR_TARGET exige G1_DOOR_DECIDE' in t and "if DOOR_DECIDE else 1.0" in t)
    ve("la muestra se graba en rd.rec[\"samples\"] (de donde la saca el parche)", 'self.rec["samples"].append' in t or 'rec["samples"]' in t)
    # ---- las funciones auxiliares, sacadas por AST y ejecutadas en una carpeta temporal
    nombres = ("_decide_escribe", "_decide_estado", "_decide_muestra", "_decide_lee", "_decide_acusa")
    fu = [x for x in arbol.body if isinstance(x, ast.FunctionDef) and x.name in nombres]
    ve("están las cinco funciones auxiliares", sorted(f.name for f in fu) == sorted(nombres))
    canal = tmp + "/canal"
    os.makedirs(canal)
    ns = dict(os=os, json=json, time=time, DOOR_DECIDE=canal, DOOR_DECIDE_MAX=40.0, RUN_ENV="real")
    exec(compile(ast.Module(body=fu, type_ignores=[]), "auxiliares", "exec"), ns)
    for f in RUNS:
        run = json.load(open(f))
        ev, s = GE.muestra_congelada(run)
        ident = "%s#%d" % (os.path.basename(f)[:-5], 1 + run["events"].index(ev))
        est = ns["_decide_estado"](ident, time.time(), ev["t"], ev["x"], ev["y"], ev["yaw"], "AB", "B", run["goal"]["x"], run["goal"]["y"],
                                   os.path.basename(f), 0, None, dict(ev), muestra=ns["_decide_muestra"](run["samples"], ev["t"]),
                                   objetivo=None, arm=run["arm"])
        ns["_decide_escribe"]("estado.json", est)
        try:
            e = GE.lee_estado_json(canal + "/estado.json", run["arm"])
            ok = e["muestra"] == s and e["id"] == ident
        except GE.ErrorG1 as ex:
            ok = False; print("       ", ex.codigo)
        ve("%s: estado.json del parche → lo lee g1_estado y la muestra es la del lector de la puerta" % os.path.basename(f)[:15], ok)
    ve("_decide_muestra sin muestras → None", ns["_decide_muestra"]([], 3.0) is None and ns["_decide_muestra"]([{"t": 5.0}], 3.0) is None)
    ve("sin decision.json → None", ns["_decide_lee"]("x#1") is None)
    json.dump({"id": "otra#2", "accion": "cross"}, open(canal + "/decision.json", "w"))
    ve("decisión de OTRA parada → None", ns["_decide_lee"]("x#1") is None)
    json.dump({"accion": "cross"}, open(canal + "/decision.json", "w"))
    ve("decisión SIN id → None (antes se obedecía)", ns["_decide_lee"]("x#1") is None)
    json.dump({"id": None, "accion": "cross"}, open(canal + "/decision.json", "w"))
    ve("decisión con id nulo, y parada sin id → None", ns["_decide_lee"]("x#1") is None and ns["_decide_lee"](None) is None)
    json.dump({"id": "x#1", "accion": "cross", "motivo": "m"}, open(canal + "/decision.json", "w"))
    ve("decisión «cross» de esta parada", ns["_decide_lee"]("x#1") == ("cross", "m"))
    json.dump({"id": "x#1", "accion": "target"}, open(canal + "/decision.json", "w"))
    ve("acción desconocida → abort (la pila no cruza)", ns["_decide_lee"]("x#1")[0] == "abort")
    ns["_decide_acusa"]("x#1", "abort", "fichero", "m", 3.2)
    ac = GE.lee_acuse(canal + "/acuse.json")
    ve("acuse.json → lo lee g1_estado", ac and ac["id"] == "x#1" and ac["accion"] == "abort" and ac["origen"] == "fichero")
    shutil.rmtree(tmp, ignore_errors=True)
    print("%d comprobaciones · %s" % (n, "TODAS PASAN" if not mal else "FALLAN %d" % len(mal)))
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
