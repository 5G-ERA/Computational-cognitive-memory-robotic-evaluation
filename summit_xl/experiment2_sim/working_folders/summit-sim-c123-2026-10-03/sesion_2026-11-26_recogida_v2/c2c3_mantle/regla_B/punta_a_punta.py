#!/usr/bin/env python3
"""Regla B (PROPUESTA) · de punta a punta, TODO SINTÉTICO, con la copia de trabajo · 28-nov-2026.

  nice -n 15 /usr/bin/python3 -B punta_a_punta.py --sint DIR_FUERA_DE_LA_RECOGIDA [--salida corrida_sintetica]

Con el código de staging/ (regla B) sobre 5 salidas crudas SINTÉTICAS de C2, 4 de ellas con «success» (y categoría, id)
en relationships:   llama (seco) → valida → consenso → controles → escalera llm (OK en E0) → diag_D3 sobre una D3 sintética
→ carga de esa política con una copia del código del lazo cerrado (runtime/rt).   Y además:
  · el camino E1: tanda 1 con 3 válidas → PENDIENTE_E1 → llm-tanda2 (seco) → 8 de 10 → OK en E1 → diag_D3;
  · las MISMAS cinco salidas con el código de staging_antes/ (sin la regla B): 1 válida, sin consenso, PENDIENTE_E1;
  · que_pasaria.py sobre las dos corridas sintéticas.
La preparación (prep_C2_sint) se hace con el corre_llm de staging_antes, como la real, que es anterior a la regla B.

Las vistas sintéticas viven en --sint (fuera de la recogida: corre_llm.dir_sintetico() no admite «recogida» en la ruta);
todo lo demás, en --salida. Nada de aquí abre una salida real de un modelo, llama a nada ni usa la red.
"""
import argparse, copy, hashlib, importlib.util, json, os, shutil, subprocess, sys, time
from pathlib import Path

RB = Path(__file__).resolve().parent
V2 = RB.parents[1]
VIVO = V2.parent / "sesion_2026-11-25_fases_4_a_13"
DIAG_VIVO = V2 / "c2c3_mantle" / "guiones" / "diag_D3.py"
A, D = RB / "staging_antes", RB / "staging"                     # las dos copias de trabajo
PY = "/usr/bin/python3"
QUITAR = ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3", "MANTLE_ENSAYO", "TERRA_ENSAYO", "C2_VISTAS_SINTETICAS")
DOCE = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
        "right_clearance", "success", "failure_category")
RES, PASOS = [], []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def ok(nombre, cond, detalle=""):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": str(detalle)[:500]})
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("" if cond else "  · %s" % str(detalle)[:400]), flush=True)


def corre(nombre, cmd, env):
    r = subprocess.run(["nice", "-n", "15"] + [str(x) for x in cmd], capture_output=True, text=True, env=env)
    PASOS.append({"paso": nombre, "orden": " ".join(str(x) for x in cmd), "rc": r.returncode,
                  "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]})
    return r.returncode, r.stdout, r.stderr


def ultima(out):
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {}


def modulo(alias, fichero, llm=None):
    """Un módulo por su ruta; si es sintetico.py, atado al llm_comun que se le da."""
    viejo = sys.modules.pop("llm_comun", None)
    ruta0 = list(sys.path)
    try:
        if llm is not None:
            sys.modules["llm_comun"] = llm
        spec = importlib.util.spec_from_file_location(alias, str(fichero))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.path[:] = ruta0
        sys.modules.pop("llm_comun", None)
        if viejo is not None:
            sys.modules["llm_comun"] = viejo
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sint", required=True)
    ap.add_argument("--salida", default=str(RB / "corrida_sintetica"))
    a = ap.parse_args()
    OUT = Path(a.salida).resolve()
    if OUT.exists():
        sys.exit("%s ya existe: carpeta nueva" % OUT)
    sello = time.strftime("%Y%m%d_%H%M%S")
    S = Path(a.sint).resolve() / ("punta_a_punta_%s_sint" % sello)
    if "recogida" in str(S).lower():
        sys.exit("--sint tiene que estar fuera de la recogida")
    OUT.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if k not in QUITAR and not k.startswith("AWS_")}
    env.update(PYTHONDONTWRITEBYTECODE="1", C2_VISTAS_SINTETICAS=str(S))
    sha_a, sha_d = sha(A / "llm" / "llm_comun.py"), sha(D / "llm" / "llm_comun.py")
    inicio = hora()

    def cl(copia, nombre, *args):
        return corre(nombre, [PY, "-B", copia / "llm" / "corre_llm.py"] + list(args), env)

    def esc(copia, nombre, *args):
        return corre(nombre, [PY, "-B", copia / "escalera" / "escalera.py"] + list(args), env)

    # ---------------------------------------------------------------- datos y preparación sintéticos
    rc, o, e = corre("sintetico", [PY, "-B", D / "llm" / "pruebas" / "sintetico.py", S], env)
    ok("datos sintéticos (llm/pruebas/sintetico.py de staging) en una carpeta «…sint» fuera de la recogida", rc == 0, e[-300:])
    PREP = OUT / "prep_C2_sint"
    rc, o, e = cl(A, "prepara-c2 (staging_antes)", "prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion",
                  S / "vista_D3.jsonl", "--salida", PREP)
    man = json.loads((PREP / "manifiesto.json").read_text()) if rc == 0 else {}
    ok("prepara-c2 con las vistas sintéticas y el corre_llm de staging_antes: el manifiesto lo apunta (vistas_sinteticas) y "
       "dice el llm_comun de antes", rc == 0 and man.get("vistas_sinteticas") == str(S) and man.get("llm_comun_sha256") == sha_a,
       e[-300:])
    us = (PREP / "usuario.txt").read_text().splitlines() if rc == 0 else [""] * 30
    cab = next((x for x in us if x.startswith("id,")), "")
    ok("el prompt sintético tiene el mismo diccionario de doce nombres y la misma cabecera que el real",
       tuple(cab.split(",")) == DOCE and [x.split(":")[0][2:] for x in us[1:13]] == list(DOCE), cab)

    # ---------------------------------------------------------------- las salidas crudas sintéticas
    LA = modulo("llm_comun_pp", A / "llm" / "llm_comun.py")
    SI = modulo("sintetico_pp", A / "llm" / "pruebas" / "sintetico.py", llm=LA)

    def con_rel(o, *listas):
        o = copy.deepcopy(o)
        o["relationships"] = [{"variables": list(v), "description": "synthetic"} for v in listas]
        return o
    e0 = {1: con_rel(SI.c2_buena(0.0), ["est_l", "est_theta", "success"]),
          2: con_rel(SI.c2_buena(0.004, objetivo_completo=True), ["est_l", "est_theta"], ["success", "failure_category"]),
          3: con_rel(SI.c2_buena(-0.004), ["success"]),
          4: con_rel(SI.c2_buena(0.008), list(DOCE)),
          5: SI.c2_buena(0.002, sin_objetivo=True)}                       # la única sin etiquetas
    R0 = OUT / "respuestas_C2" / "E0"
    R0.mkdir(parents=True)
    for k, o in e0.items():
        txt = json.dumps(o, indent=1)
        (R0 / ("llamada_%d.txt" % k)).write_text("```json\n" + txt + "\n```" if k == 3 else txt, encoding="utf-8")
    fuera = con_rel(SI.c2_buena(0.0), ["est_l", "success"])
    fuera["default_target"] = {"est_d": 0.70, "est_l": 0.5, "est_theta": 0.0}
    R1 = OUT / "respuestas_C2" / "E1_tanda1"
    R1.mkdir(parents=True)
    for k, o in {1: e0[1], 2: e0[2], 3: e0[4], 4: fuera, 5: "Here is the policy: " + json.dumps(e0[1])}.items():
        (R1 / ("llamada_%d.txt" % k)).write_text(o if isinstance(o, str) else json.dumps(o, indent=1), encoding="utf-8")
    con_success = [k for k, o in e0.items() if any("success" in r["variables"] for r in o["relationships"])]
    ok("5 salidas crudas sintéticas de C2: 4 con «success» en relationships (1 a 4) y 1 sin etiquetas (5)", con_success == [1, 2, 3, 4])

    # ---------------------------------------------------------------- CON la regla B: E0
    B = OUT / "con_regla_B"
    B0 = B / "C2_E0"
    rc, o, e = cl(D, "B·llama E0", "llama", "--cond", "C2", "--prep", PREP, "--salida", B0, "--modo", "seco", "--respuestas", R0)
    ok("CON B · llama (seco): 5 llamadas con texto", rc == 0 and o.count('"estado": "OK"') == 5, e[-300:])
    rc, o, e = cl(D, "B·valida E0", "valida", "--cond", "C2", "--prep", PREP, "--corrida", B0)
    v = ultima(o)
    vj = json.loads((B0 / "validacion.json").read_text()) if rc == 0 else {}
    ok("CON B · valida: las 5 válidas (códigos OK), con el llm_comun de staging apuntado en validacion.json",
       rc == 0 and v.get("validas") == [1, 2, 3, 4, 5] and v.get("codigos") == ["OK"] * 5 and vj.get("llm_comun_sha256") == sha_d,
       (v, e[-200:]))
    rc, o, e = cl(D, "B·consenso E0", "consenso", "--cond", "C2", "--prep", PREP, "--corrida", B0)
    con = json.loads((B0 / "consenso.json").read_text()) if rc == 0 else {}
    pol0 = B0 / "politica_consenso_C2.json"
    ok("CON B · consenso: OK con 5 válidas, política escrita con su sha, y acepta celdas de la rejilla densa",
       rc == 0 and con.get("estado") == "OK" and pol0.exists() and con.get("sha256") == sha(pol0)
       and con["rejillas"]["densa"]["aceptados_consenso"] > 0 and con["rejillas"]["D3"]["estados"] == 160,
       (con.get("estado"), e[-300:]))
    pj = json.loads(pol0.read_text()) if pol0.exists() else {"politicas": {}}
    ok("CON B · la política de consenso lleva las cinco salidas enteras, con «success» en relationships",
       sorted(pj["politicas"]) == ["1", "2", "3", "4", "5"] and pj["politicas"]["1"]["relationships"][0]["variables"][-1] == "success"
       and pj["politicas"]["4"]["relationships"][0]["variables"] == list(DOCE))
    rc, o, e = cl(D, "B·controles E0", "controles", "--cond", "C2", "--prep", PREP, "--corrida", B0)
    ctl = json.loads((B0 / "controles_22.json").read_text()) if rc == 0 else {}
    ok("CON B · controles §22: escritos; el validador normativo que apuntan es el llm_comun de staging; el esquema descriptivo, "
       "el fichero de esquemas/ (sin cambiar)", rc == 0 and sha_d in ctl.get("output_schema", {}).get("normativo", "")
       and ctl["output_schema"]["sha256"] == sha(D / "llm" / "esquemas" / "c2_politica.schema.json")
       and ctl["validation_procedure"]["resultado"] == [[k, "OK"] for k in range(1, 6)], e[-300:])
    EB0 = B / "escalera_C2"
    rc, o, e = esc(D, "B·escalera E0", "llm", "--cond", "C2", "--prep", PREP, "--tanda1", B0, "--salida", EB0)
    lib = ultima(o)
    ok("CON B · escalera.py llm: veredicto OK en E0, y la política vigente es ésa (mismo sha)",
       rc == 0 and lib.get("veredicto") == "OK" and (lib.get("vigente") or {}).get("escalon") == "E0"
       and lib["vigente"]["sha256"] == sha(pol0), (lib, e[-300:]))

    # ---------------------------------------------------------------- diag_D3.py (copia sin cambiar, en un espejo)
    ED = OUT / "espejo_diag"
    diag = ED / "sesion_2026-11-26_recogida_v2" / "c2c3_mantle" / "guiones" / "diag_D3.py"
    llm_e = ED / "sesion_2026-11-25_fases_4_a_13" / "llm"
    diag.parent.mkdir(parents=True)
    llm_e.mkdir(parents=True)
    shutil.copyfile(DIAG_VIVO, diag)
    for n in ("llm_comun.py", "corre_llm.py"):
        shutil.copyfile(D / "llm" / n, llm_e / n)
    ok("diag_D3.py: copia SIN CAMBIAR del de guiones (mismo sha), puesta donde su ruta relativa lleva al llm de staging",
       sha(diag) == sha(DIAG_VIVO) and sha(llm_e / "llm_comun.py") == sha_d and sha(llm_e / "corre_llm.py") == sha(D / "llm" / "corre_llm.py"))
    vista = S / "vista_D3.jsonl"
    filas = [json.loads(x) for x in vista.read_text().splitlines() if x.strip()]
    f0 = B / "diag_D3_E0.json"
    rc, o, e = corre("B·diag_D3 E0", [PY, "-B", diag, "--vista", vista, "--sha256-vista", sha(vista), "--escalera-c2",
                                      EB0 / "ESCALERA_C2.json", "--salida", f0], env)
    dg = json.loads(o) if rc == 0 else {}
    q = (dg.get("politicas") or {}).get("C2", {})
    lab = {r["id"]: r["success_label"] for r in filas}
    dec = [json.loads(x) for x in (B0 / "decisiones_D3.jsonl").read_text().splitlines()] if (B0 / "decisiones_D3.jsonl").exists() else []
    cuenta = lambda c, y: sum(1 for x in dec if (x["accion"] == "cross") == c and bool(lab[x["id"]]) == y)      # noqa: E731
    ok("CON B · diag_D3.py sobre la D3 sintética: sale 0, importa el llm_comun de staging, y sus VP/FP/FN/VN son los de "
       "decisiones_D3.jsonl", rc == 0 and dg["codigo"]["llm_comun.py"] == sha_d and q.get("sha256") == sha(pol0)
       and (q["todos"]["vp"], q["todos"]["fp"], q["todos"]["fn"], q["todos"]["vn"]) ==
       (cuenta(True, True), cuenta(True, False), cuenta(False, True), cuenta(False, False))
       and q["todos"]["aceptados"] == con["rejillas"]["D3"]["aceptados_consenso"], (rc, e[-300:]))
    ok("CON B · diag_D3.py no imprime ni guarda ninguna fila (ningún id de la vista en su salida)",
       rc == 0 and not any(r["id"] in o for r in filas) and not any(r["id"] in f0.read_text() for r in filas))

    # ---------------------------------------------------------------- CON la regla B: E1 (3 válidas → tanda 2 → 8 de 10)
    T1, T2, EB1 = B / "C2_E1_tanda1", B / "C2_E1_tanda2", B / "escalera_C2_E1"
    cl(D, "B·llama E1 t1", "llama", "--cond", "C2", "--prep", PREP, "--salida", T1, "--modo", "seco", "--respuestas", R1)
    rc, o, e = cl(D, "B·valida E1 t1", "valida", "--cond", "C2", "--prep", PREP, "--corrida", T1)
    v = ultima(o)
    ok("CON B · tanda 1 de E1: OK, OK, OK, FUERA_DE_RANGO (con «success» en relationships) y NO_PARSEABLE",
       v.get("codigos") == ["OK", "OK", "OK", "FUERA_DE_RANGO", "NO_PARSEABLE"], (v, e[-200:]))
    cl(D, "B·consenso E1 t1", "consenso", "--cond", "C2", "--prep", PREP, "--corrida", T1)
    rc, o, e = esc(D, "B·escalera E1 (tras t1)", "llm", "--cond", "C2", "--prep", PREP, "--tanda1", T1, "--salida", EB1)
    ok("CON B · 3 válidas de 5 → PENDIENTE_E1", rc == 0 and ultima(o).get("veredicto") == "PENDIENTE_E1", (o[-200:], e[-200:]))
    rc, o, e = esc(D, "B·llm-tanda2", "llm-tanda2", "--cond", "C2", "--prep", PREP, "--escalera", EB1 / "ESCALERA_C2.json",
                   "--salida", T2, "--modo", "seco", "--respuestas", R0)
    ok("CON B · llm-tanda2 (seco): 5 llamadas nuevas", rc == 0 and (T2 / "corrida.json").exists(), e[-300:])
    cl(D, "B·valida E1 t2", "valida", "--cond", "C2", "--prep", PREP, "--corrida", T2)
    rc, o, e = esc(D, "B·escalera E1 (fusión)", "llm", "--cond", "C2", "--prep", PREP, "--tanda1", T1, "--tanda2", T2,
                   "--salida", EB1)
    lib = ultima(o)
    cj = EB1 / "conjunto_E1" / "consenso.json"
    con1 = json.loads(cj.read_text()) if cj.exists() else {}
    ok("CON B · E1: 8 válidas de 10 → veredicto OK en E1 (8 de 10), política de conjunto con su sha",
       rc == 0 and lib.get("veredicto") == "OK" and (lib.get("vigente") or {}).get("escalon") == "E1"
       and con1.get("validas") == [1, 2, 3, 6, 7, 8, 9, 10] and con1.get("k_min") == 8
       and lib["vigente"]["sha256"] == sha(EB1 / "conjunto_E1" / "politica_consenso_C2.json"), (lib, e[-300:]))
    rc, o, e = corre("B·diag_D3 E1", [PY, "-B", diag, "--vista", vista, "--sha256-vista", sha(vista), "--escalera-c2",
                                      EB1 / "ESCALERA_C2.json", "--salida", B / "diag_D3_E1.json"], env)
    q = (json.loads(o).get("politicas") or {}).get("C2", {}) if rc == 0 else {}
    ok("CON B · diag_D3.py carga la política de E1 (k 8, n 10) y da sus agregados", rc == 0 and q.get("k") == 8 and q.get("n") == 10
       and "conjunto_E1" in q.get("ruta", "") and q["todos"]["n"] == 160, (rc, e[-300:]))

    # ---------------------------------------------------------------- SIN la regla B: las mismas cinco salidas
    N = OUT / "sin_regla_B"
    N0 = N / "C2_E0"
    cl(A, "sinB·llama E0", "llama", "--cond", "C2", "--prep", PREP, "--salida", N0, "--modo", "seco", "--respuestas", R0)
    rc, o, e = cl(A, "sinB·valida E0", "valida", "--cond", "C2", "--prep", PREP, "--corrida", N0)
    v = ultima(o)
    vjn = json.loads((N0 / "validacion.json").read_text()) if rc == 0 else {}
    mot = [r.get("motivo") for r in vjn.get("resultados", [])]
    ok("SIN B · las mismas cinco salidas: VARIABLE_NO_ADMITIDA ×4 («relationships[n]: «success»» …) y 1 válida, con el "
       "llm_comun de antes (fcd36798…)", v.get("codigos") == ["VARIABLE_NO_ADMITIDA"] * 4 + ["OK"] and v.get("validas") == [5]
       and vjn.get("llm_comun_sha256") == sha_a and mot[:4] == ["relationships[0]: «success»", "relationships[1]: «success»",
                                                               "relationships[0]: «success»", "relationships[0]: «id»"], (v, mot))
    rc, o, e = cl(A, "sinB·consenso E0", "consenso", "--cond", "C2", "--prep", PREP, "--corrida", N0)
    conn = json.loads((N0 / "consenso.json").read_text()) if rc == 0 else {}
    rc, o, e = esc(A, "sinB·escalera E0", "llm", "--cond", "C2", "--prep", PREP, "--tanda1", N0, "--salida", N / "escalera_C2")
    ok("SIN B · sin consenso (1 válida < 4) y la escalera queda en PENDIENTE_E1", conn.get("estado") == "SIN_CONSENSO"
       and ultima(o).get("veredicto") == "PENDIENTE_E1" and not (N0 / "politica_consenso_C2.json").exists(), (conn, o[-200:]))
    ok("las dos corridas E0 parten de los MISMOS textos (mismo sha de cada llamada_k.txt)",
       all(sha(B0 / ("llamada_%d.txt" % k)) == sha(N0 / ("llamada_%d.txt" % k)) for k in range(1, 6)))

    # ---------------------------------------------------------------- que_pasaria.py (sólo con lo sintético)
    for nombre, corridas, esperado in (("la corrida CON B", [B0], (1, 5)), ("la corrida SIN B", [N0], (1, 5)),
                                       ("las dos tandas de E1", [T1, T2], (1, 8))):
        f = OUT / ("que_pasaria_%s.json" % nombre.replace(" ", "_"))
        rc, o, e = corre("que_pasaria · %s" % nombre, [PY, "-B", RB / "que_pasaria.py", "--prep", PREP] +
                         [x for c in corridas for x in ("--corrida", c)] + ["--salida", f], env)
        qp = json.loads(f.read_text()) if rc == 0 and f.exists() else {}
        t = qp.get("total", {})
        ok("que_pasaria.py sobre %s: válidas antes %d, después %d; sólo códigos en su salida" % ((nombre,) + esperado),
           rc == 0 and (t.get("validas_antes"), t.get("validas_despues")) == esperado and "success" not in o
           and "relationships" not in o and "cross_when" not in o and "success" not in f.read_text()
           and "relationships" not in f.read_text(), (rc, t, e[-300:]))
    qb = json.loads((OUT / "que_pasaria_la_corrida_CON_B.json").read_text())["corridas"][0]
    qn = json.loads((OUT / "que_pasaria_la_corrida_SIN_B.json").read_text())["corridas"][0]
    ok("que_pasaria.py reconoce con qué llm_comun se validó cada corrida y que sus códigos apuntados son los de esa versión",
       qb["validacion_json_de_la_corrida"]["es_el_de_despues"] and qb["validacion_json_de_la_corrida"]["codigos_iguales_a_despues"]
       and qn["validacion_json_de_la_corrida"]["es_el_de_antes"] and qn["validacion_json_de_la_corrida"]["codigos_iguales_a_antes"]
       and [x["antes"] for x in qb["por_llamada"]] == ["VARIABLE_NO_ADMITIDA"] * 4 + ["OK"]
       and [x["despues"] for x in qb["por_llamada"]] == ["OK"] * 5)

    # ---------------------------------------------------------------- la carga con el código del lazo cerrado (copia)
    CR = OUT / "carga_rt"
    for nombre, copia in (("despues", D), ("antes", A)):
        rt = CR / nombre / "runtime" / "rt"
        rt.mkdir(parents=True)
        for p in sorted((VIVO / "runtime" / "rt").glob("*.py")):
            shutil.copyfile(p, rt / p.name)
        (CR / nombre / "llm").mkdir()
        shutil.copyfile(copia / "llm" / "llm_comun.py", CR / nombre / "llm" / "llm_comun.py")
    iguales = all(sha(p) == sha(CR / n / "runtime" / "rt" / p.name) for n in ("antes", "despues")
                  for p in (VIVO / "runtime" / "rt").glob("*.py"))
    ok("copia del código del lazo cerrado (runtime/rt, %d ficheros .py) idéntica al vivo, con el llm_comun de cada copia al lado"
       % len(list((VIVO / "runtime" / "rt").glob("*.py"))), iguales and sha(CR / "despues" / "llm" / "llm_comun.py") == sha_d
       and sha(CR / "antes" / "llm" / "llm_comun.py") == sha_a)
    inf = {}
    for nombre, mio, otro in (("despues", sha_d, A), ("antes", sha_a, D)):
        f = CR / ("carga_rt_%s.json" % nombre)
        rc, o, e = corre("carga_rt · llm_comun de %s" % nombre,
                         [PY, "-B", RB / "herramientas" / "carga_rt.py", "--runtime", CR / nombre / "runtime", "--politica", pol0,
                          "--prep", PREP, "--decisiones", B0 / "decisiones_D3.jsonl", "--vista-d3", vista,
                          "--neutro", Path(a.sint).resolve() / ("rb_carga_neutra_%s_%s" % (nombre, sello)),
                          "--otro-llm", otro / "llm" / "llm_comun.py", "--salida", f], env)
        x = json.loads(f.read_text()) if rc == 0 and f.exists() else {}
        inf[nombre] = x
        p = x.get("pasos", {})
        ok("lazo cerrado con el llm_comun de %s: importa ESE llm_comun (%s…), pasa su «assert» de las nueve variables, carga la "
           "política con «success» en relationships (comprueba_escalon + ConsensoC2.desde_json) y decide en los 160 estados lo "
           "mismo que corre_llm" % (nombre, mio[:8]), rc == 0 and x["llm_comun"]["sha256"] == mio and x["llm_comun"]["es_el_de_LLM_DIR"]
           and p["1_carga_y_decide"]["iguales_a_decisiones_D3_de_corre_llm"] and p["1_carga_y_decide"]["estados"] == 160
           and "success" in p["0_politica"]["nombres_en_relationships_que_no_son_de_estado"], (rc, e[-400:]))
        ok("lazo cerrado con el llm_comun de %s: rt.procedencia.recalcula rehace la política desde sus llamada_k.txt con el mismo sha"
           % nombre, rc == 0 and p["2_recalcula"]["igual"] and p["2_recalcula"]["n_llamadas"] == 5, p.get("2_recalcula"))
        ok("lazo cerrado con el llm_comun de %s: rt.carga.carga() se NIEGA con la política en su sitio (marcada sintética por la "
           "ruta) y CARGA una copia en ruta neutra con estricto=False; la copia neutra se borra" % nombre,
           rc == 0 and str(p["3_carga_en_su_sitio"]).startswith("SE NIEGA") and p["3_falsas_marca_en_ruta_neutra"] is None
           and p["3_carga_en_ruta_neutra"].get("carga") is True and p["3_carga_en_ruta_neutra"].get("decide_igual") is True
           and p["3_carga_en_ruta_neutra"]["llm_comun_sha256"] == mio and p["3_copia_neutra_borrada"] is True,
           (p.get("3_carga_en_su_sitio"), p.get("3_carga_en_ruta_neutra")))
    pd = inf.get("despues", {}).get("pasos", {})
    ld = pd.get("4_llm_de_corrida", {})
    hip = pd.get("4_equivalencia_hipotetica_solo_en_memoria", {})
    ok("procedencia (modo estricto) con la regla B desplegada: una corrida validada con ESE llm_comun pasa; la C3 validada con "
       "fcd36798… NO pasa hoy («sin pareja declarada»), ni una C2 validada con fcd36798…",
       ld.get("corrida_validada_con_el_desplegado") == [] and len(ld.get("C3_validada_con_el_otro", [])) == 1
       and "sin pareja declarada" in ld["C3_validada_con_el_otro"][0] and "sin pareja declarada" in ld["C2_validada_con_el_otro"][0], ld)
    h3, h2 = hip.get("C3_validada_con_el_otro_y_este_desplegado", {}), hip.get("C2_validada_con_el_otro_y_este_desplegado", {})
    ok("equivalencia HIPOTÉTICA (sólo en memoria) para C3 (fcd36798… → regla B): rt.procedencia.equivalencia_llm no encuentra "
       "NINGUNA diferencia en el código de C3; lo único que falta es fijar la pareja y su sha",
       len(h3.get("motivos", ["x", "y"])) == 1 and "la equivalencia sale" in h3["motivos"][0] and h3.get("n_nombres", 0) > 20, h3)
    ok("equivalencia HIPOTÉTICA para C2 con LLM_C2_RAICES: SÍ ve la diferencia (valida_c2 no es idéntico; DICC_C2 es un nombre "
       "nuevo): una pareja de C2 a través de la regla B no la sostiene esa comprobación",
       any("valida_c2 no es idéntico" in m for m in h2.get("motivos", [])) and any("no usa los mismos nombres" in m for m in h2.get("motivos", [])),
       h2.get("motivos"))

    # ---------------------------------------------------------------- nada vivo ni las copias de trabajo han cambiado
    cs = json.loads((RB / "copia_staging.json").read_text())["sha256_al_copiar"]
    cambiados = [rel for rel, t in cs.items() if sha(A / rel) != t["vivo"] or (rel != "llm/llm_comun.py" and sha(D / rel) != t["vivo"])]
    ok("staging_antes sigue idéntica al vivo y en staging sólo es distinto llm/llm_comun.py; sin __pycache__ en ninguna",
       not cambiados and sha(D / "llm" / "llm_comun.py") == sha_d != sha_a
       and not list(A.rglob("__pycache__")) and not list(D.rglob("__pycache__")), cambiados)
    vivos = {"llm/llm_comun.py": sha_a, "llm/corre_llm.py": cs["llm/corre_llm.py"]["vivo"], "escalera/escalera.py": cs["escalera/escalera.py"]["vivo"]}
    ok("el código vivo no ha cambiado (llm_comun.py, corre_llm.py, escalera.py, diag_D3.py: mismos sha que al empezar)",
       all(sha(VIVO / rel) == s for rel, s in vivos.items()) and sha(DIAG_VIVO) == sha(diag), vivos)

    n = sum(r["pasa"] for r in RES)
    (OUT / "pasos.json").write_text(json.dumps(PASOS, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "LEEME.txt").write_text(
        "TODO LO DE ESTA CARPETA ES SINTETICO (regla B, prueba de punta a punta, %s).\n"
        "Las «respuestas» de respuestas_C2/ las fabrica punta_a_punta.py; las vistas, llm/pruebas/sintetico.py (semilla fija).\n"
        "Ninguna politica de aqui vale para nada: no es una salida de ningun modelo.\n" % inicio, encoding="utf-8")
    (OUT / "RESULTADO.json").write_text(json.dumps({
        "que": "regla B (PROPUESTA) de punta a punta, todo sintético", "inicio": inicio, "fin": hora(), "pasan": n, "total": len(RES),
        "llm_comun": {"antes": sha_a, "despues": sha_d}, "vistas_sinteticas": str(S), "pruebas": RES}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print("%d de %d pasan · %s" % (n, len(RES), OUT / "RESULTADO.json"))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
