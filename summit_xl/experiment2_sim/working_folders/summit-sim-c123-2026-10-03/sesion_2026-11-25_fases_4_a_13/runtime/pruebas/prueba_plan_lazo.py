#!/usr/bin/env python3
"""plan_lazo.py y politica_de_trabajo.py con listas SINTÉTICAS (202 ensayos inventados con el formato de plan_rc) · 25-nov-2026.
RONDA 3 (26-nov): politica_de_trabajo exige configuración, rango, artefactos y código en «ficheros»; congela.py.
RONDA 4 (26-nov): el árbol de prueba lleva bancos y guiones (pruebas/arbol_sintetico.py) y politica_de_trabajo se llama como
la llama corre_rt.sh (NOMBRE CONGELADO BANCO GUIONES). Las negativas nuevas de la ronda 4 están en pruebas/prueba_ronda4.py.
RONDA 5 (26-nov): el C2.5 del árbol es el joblib inventado con su C25_CONGELADO.json (congela lleva --c25-sha); y la batería
sale con 1 si algo NO PASA (antes salía siempre con 0)."""
import builtins, hashlib, json, os, subprocess, sys, tempfile
RES = []


def print(*a, **k):                                                   # RONDA 5: cuenta PASA / NO PASA para el código de salida
    if a and a[0] in ("PASA", "NO PASA"):
        RES.append(a[0] == "PASA")
    builtins.print(*a, **k)
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arbol_sintetico as AS   # noqa: E402
ENV = {k: v for k, v in os.environ.items() if k not in ("RT_MEMO", "MUNDO_B1", "HOLGURA_ZONA", "RC_GUIONES", "SINC")}
with tempfile.TemporaryDirectory() as td:
    L = os.path.join(td, "listas"); os.makedirs(L); ids = []
    for i in range(202):
        t = "RC_d065_l+00_t+00_r%d_%03d" % (1 + i % 2, i); ids.append(t)
        json.dump(dict(trial_id=t, particion="D4", maquina="gpuedge" if i % 3 == 0 else "a6000", d=0.65, l=0.0, th=0.0, semilla=i), open(os.path.join(L, t + ".jsonl"), "w"))
    open(os.path.join(td, "ids.txt"), "w").write("\n".join(ids))
    out = subprocess.run([sys.executable, os.path.join(R, "plan_lazo.py"), "--listas", L, "--ids", os.path.join(td, "ids.txt"), "--dir", os.path.join(td, "p")], capture_output=True, text=True)
    res = json.loads(out.stdout); n = sum(res["trabajos"].values())
    lotes = sorted(os.listdir(os.path.join(td, "p", "lotes"))); lin = sum(len(open(os.path.join(td, "p", "lotes", f)).readlines()) for f in lotes)
    print("PASA" if n == 808 == lin else "NO PASA", "plan_lazo: 202 ensayos × 4 políticas (RONDA 8: B1 siempre) = %d trabajos en %d lotes (%d líneas)" % (n, len(lotes), lin), res["lotes"])
    e = json.loads(open(os.path.join(td, "p", "listas", "RT_C25__" + ids[5] + ".jsonl")).readline())
    print("PASA" if e["semilla"] == 5 and e["trial_id_d4"] == ids[5] and e["politica"] == "C2.5" else "NO PASA", "la lista del trabajo conserva semilla y condición del ensayo de D4")
    # politica_de_trabajo · RONDA 3 (26-nov, REVISION_FINALES §2.2): el congelado tiene que llevar en «ficheros» la
    # configuración, el rango, los artefactos y el código (carpeta del congelado, rt/, ../c25, ../comun, ../llm); RONDA 4: y
    # lo de los bancos y de rv_guiones
    D = AS.arbol(td); TODOS = AS.todos(td)
    B1, G = os.path.join(td, "rvg_1"), os.path.join(td, "rv_guiones")
    PT = lambda nombre="RT_C25__X": subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "pt_sin_acta.py"), R, nombre, os.path.join(D, "congelado.json"), B1, G], capture_output=True, text=True, env=ENV)
    man = lambda fich: AS.congelado(td, fich)
    man(TODOS); o = PT()
    print("PASA" if o.returncode == 0 and "POLITICA=C2.5" in o.stdout and "c25_congelado.joblib" in o.stdout else "NO PASA", "politica_de_trabajo: nombre → política y rutas absolutas", (o.stdout + o.stderr).strip()[:300])
    o = PT("RT_c25__X")
    print("PASA" if o.returncode == 3 and "desconocida" in o.stdout else "NO PASA", "politica_de_trabajo: política mal escrita → exit 3")
    man(()); o = PT()
    print("PASA" if o.returncode == 3 and "no están congelados" in o.stdout else "NO PASA", "politica_de_trabajo: «ficheros» vacío → exit 3 (antes se corría)")
    man([f for f in TODOS if f != "cfg.json"]); o = PT()
    print("PASA" if o.returncode == 3 and "cfg.json" in o.stdout else "NO PASA", "politica_de_trabajo: la configuración fuera de «ficheros» → exit 3")
    for quita in ("planta.py", "rt/m.py", "../c25/c25_modelo.py", "../comun/categorias.py", "a.json", "rango.json", AS.C25,
                  "../c25/congelado_E0/C25_CONGELADO.json"):
        man([f for f in TODOS if f != quita]); o = PT()
        print("PASA" if o.returncode == 3 else "NO PASA", "politica_de_trabajo: %s fuera de «ficheros» → exit 3" % quita)
    man(TODOS); open(os.path.join(D, "nuevo.sh"), "w").write("echo"); o = PT()
    print("PASA" if o.returncode == 3 and "nuevo.sh" in o.stdout else "NO PASA", "politica_de_trabajo: un fichero de código nuevo en la carpeta, sin congelar → exit 3")
    os.remove(os.path.join(D, "nuevo.sh")); os.remove(os.path.join(D, "congelado.json"))
    base = [sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "congela_sin_acta.py"), R, "--salida", os.path.join(D, "congelado.json"), "--runtime-config", os.path.join(D, "cfg.json"),
            "--rango", os.path.join(D, "rango.json"), "--banco", B1, "--banco", os.path.join(td, "rvg_2"), "--guiones", G]
    J = os.path.normpath(os.path.join(D, AS.C25))
    o = subprocess.run(base + ["--politica", "B1", "--politica", "C2.5=" + J, "--c25-sha", AS.sha(J)], capture_output=True, text=True, env=ENV)
    o2 = PT()
    print("PASA" if o.returncode == 0 and o2.returncode == 0 else "NO PASA", "congela.py escribe un congelado que politica_de_trabajo acepta", (o.stdout + o.stderr + o2.stdout).strip()[:300])
    o3 = subprocess.run(base + ["--politica", "B1"], capture_output=True, text=True, env=ENV)
    print("PASA" if o3.returncode != 0 and "no se pisa" in o3.stderr else "NO PASA", "congela.py no pisa un congelado que ya existe")
    open(J, "a").write("cambiado\n")
    o = PT()
    print("PASA" if o.returncode == 3 and "exit 3" in o.stdout else "NO PASA", "politica_de_trabajo: artefacto cambiado tras congelar → exit 3 (no corre)")
builtins.print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
