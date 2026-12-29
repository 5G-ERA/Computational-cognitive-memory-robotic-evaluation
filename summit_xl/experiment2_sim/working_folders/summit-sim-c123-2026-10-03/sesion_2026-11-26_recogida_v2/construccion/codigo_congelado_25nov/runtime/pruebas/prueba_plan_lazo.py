#!/usr/bin/env python3
"""plan_lazo.py y politica_de_trabajo.py con listas SINTÉTICAS (202 ensayos inventados con el formato de plan_rc) · 25-nov-2026."""
import hashlib, json, os, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with tempfile.TemporaryDirectory() as td:
    L = os.path.join(td, "listas"); os.makedirs(L); ids = []
    for i in range(202):
        t = "RC_d065_l+00_t+00_r%d_%03d" % (1 + i % 2, i); ids.append(t)
        json.dump(dict(trial_id=t, particion="D4", maquina="gpuedge" if i % 3 == 0 else "a6000", d=0.65, l=0.0, th=0.0, semilla=i), open(os.path.join(L, t + ".jsonl"), "w"))
    open(os.path.join(td, "ids.txt"), "w").write("\n".join(ids))
    out = subprocess.run([sys.executable, os.path.join(R, "plan_lazo.py"), "--listas", L, "--ids", os.path.join(td, "ids.txt"), "--dir", os.path.join(td, "p")], capture_output=True, text=True)
    res = json.loads(out.stdout); n = sum(res["trabajos"].values())
    lotes = sorted(os.listdir(os.path.join(td, "p", "lotes"))); lin = sum(len(open(os.path.join(td, "p", "lotes", f)).readlines()) for f in lotes)
    print("PASA" if n == 606 == lin else "NO PASA", "plan_lazo: 202 ensayos × 3 políticas = %d trabajos en %d lotes (%d líneas)" % (n, len(lotes), lin), res["lotes"])
    e = json.loads(open(os.path.join(td, "p", "listas", "RT_C25__" + ids[5] + ".jsonl")).readline())
    print("PASA" if e["semilla"] == 5 and e["trial_id_d4"] == ids[5] and e["politica"] == "C2.5" else "NO PASA", "la lista del trabajo conserva semilla y condición del ensayo de D4")
    # politica_de_trabajo
    for f, c in (("a.json", "{}"), ("cfg.json", "{}"), ("rango.json", "{}")):
        open(os.path.join(td, f), "w").write(c)
    sh = lambda f: hashlib.sha256(open(os.path.join(td, f), "rb").read()).hexdigest()
    man = dict(politicas={"C2.5": ["a.json"], "B1": []}, runtime_config="cfg.json", rango="rango.json", ficheros={f: sh(f) for f in ("a.json", "cfg.json", "rango.json")})
    json.dump(man, open(os.path.join(td, "congelado.json"), "w"))
    o = subprocess.run([sys.executable, os.path.join(R, "politica_de_trabajo.py"), "RT_C25__X", os.path.join(td, "congelado.json")], capture_output=True, text=True)
    print("PASA" if o.returncode == 0 and "POLITICA=C2.5" in o.stdout and os.path.join(td, "a.json") in o.stdout else "NO PASA", "politica_de_trabajo: nombre → política y rutas absolutas", o.stdout.strip()[:90])
    open(os.path.join(td, "a.json"), "w").write('{"cambiado": 1}')
    o = subprocess.run([sys.executable, os.path.join(R, "politica_de_trabajo.py"), "RT_C25__X", os.path.join(td, "congelado.json")], capture_output=True, text=True)
    print("PASA" if o.returncode == 3 and "exit 3" in o.stdout else "NO PASA", "politica_de_trabajo: artefacto cambiado tras congelar → exit 3 (no corre)")
