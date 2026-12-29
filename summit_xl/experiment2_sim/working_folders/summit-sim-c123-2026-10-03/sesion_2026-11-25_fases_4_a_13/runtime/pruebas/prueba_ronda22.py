#!/usr/bin/env python3
"""Batería de la RONDA 22 (28-nov-2026; runtime_humo/RONDA22.md) en el Mac y en gpuedge, sin ROS, sin red, sin docker y sin modelos de
lenguaje. Todo inventado, en temporales que se borran. Lo nuevo es lo de REVISION_RONDA21 (G1 y los menores m-1 … m-6, m-10, m-11, m-f)
y los HUECOS del procedimiento:
  G22   · el motivo de la 3070 (D3′ «en_el_codigo» y el procedimiento): la prueba rápida del contenedor no se ha hecho y la 3070 tiene una
          imagen con ese nombre y otro ID (3ffab90c…); ya no «sin la imagen»; m-10: la fuente de D3′ dice 11:25 y no repite las 09:32;
  E22   · m-1: despliega_a6000.enlace_malo / comprueba: un enlace que sale de la raíz, uno absoluto que no es el python del sistema o uno de
          D4 no casan; los del venv, sí; lista PARA con un enlace malo del venv;
  W22   · m-4: despliega_a6000.lista veta una vista_D4/meta_D4 suelta por su nombre y un fichero con el sha de lo que sacó de D4 una
          apertura (rt/acta.shas_contenido_d4), con un AC inventado;
  I22   · m-3: rt/acta.conjunto_importado PARA si el «lista_sha256» de una entrada no es el de su lista en el paquete (aunque
          «conjunto_maquina_sha256» se rehaga a juego), sobre un paquete inventado mínimo;
  V22   · m-2: devuelve_a6000: la vuelta trae el EXPORTADO.json; recibe lo cruza con lo generado aquí (sha, cada lista, cada lote y las
          entradas); una DEVOLUCION.json que miente en el sha del paquete, un EXPORTADO.json con una lista cambiada o sin EXPORTADO → PARA;
  P22   · m-6: rt/acta.comprueba_python_anfitrion (el python del anfitrión del acta: ruta, sha y -I) y que bucle_rt y devuelve la llaman;
  C22   · m-11: orden_contenedor con montajes_banco: el árbol en :ro y, en escritura, sólo los destinos, params/ y bucle.lock del banco (los
          crea en el anfitrión); la prueba previa, todo :ro;
  F22   · m-f: Bucle.mueve dos veces con la misma etiqueta no pisa lo primero;
  A22   · (ensayo general, intento 2) analiza_runtime con --maquina y los doce bancos: es_ajeno / maquina_del_banco;
  PROC22 · el procedimiento: AX, $PA con -I en 9c y 9d, comprueba con la copia de actas/ y su sha (m-5), los rva_K hechos (receta),
          scan_latido.py y (ensayo general) el lanzamiento de 9c entre llaves.
  python3 -B pruebas/prueba_ronda22.py [RUNTIME]
"""
import copy, hashlib, io, json, os, shutil, subprocess, sys, tarfile, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
RES = []
DEC_SHA = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B (antes c92927b7…48a3)


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:700] if det and not cond else ""), flush=True)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def shab(b):
    return hashlib.sha256(b).hexdigest()


def mod(n, r):
    import importlib.util
    s = importlib.util.spec_from_file_location(n, r); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


from rt import acta as AC       # noqa: E402
DS = mod("despliega_a6000_r22", os.path.join(R, "despliega_a6000.py"))
DV = mod("devuelve_a6000_r22", os.path.join(R, "devuelve_a6000.py"))
BU = mod("bucle_rt_r22", os.path.join(R, "bucle_rt.py"))
PR_ = open(os.path.join(R, "PROCEDIMIENTO_ACTA.md"), encoding="utf-8").read()
T = tempfile.mkdtemp(prefix="r22_")
try:
    # ------------------------------------------------------------------------------------------------ G22
    P = {d["id"]: d for d in AC.POSTERIORES_EVAL}; d3 = P["D3′"]
    ok("G22.0 · D3′ «en_el_codigo»: la 3070 no entra porque la prueba rápida del contenedor del banco NO SE HA HECHO; tiene una imagen con "
       "ese nombre y otro ID (3ffab90c…); ya no dice «sin la imagen del banco»",
       "la prueba rápida del contenedor del banco no se ha hecho" in d3["en_el_codigo"] and "3ffab90c" in d3["en_el_codigo"]
       and "sin la imagen" not in d3["en_el_codigo"], d3["en_el_codigo"][-200:])
    ok("G22.1 · el procedimiento dice lo mismo en sus dos sitios y ya no «no tiene la imagen del banco»",
       "no tiene la imagen del banco" not in PR_ and PR_.count("la prueba rápida del contenedor del banco no se ha hecho") >= 2
       and PR_.count("3ffab90c") >= 2, "")
    # RONDA 23: el agente principal arregló m-10 en el fichero (la viñeta dice «hacia las 11:28 CET»); la fuente lo cita así, y ya no dice
    # «hacia las 11:25–11:28», que era la lectura de la ronda 22 (la condición de la ronda 22, en prueba_ronda22.py.antes_20261128h)
    ok("G22.2 · (m-10) la fuente de D3′ nombra el fichero literal y su sha, dice 11:25 y «dale», y que la añadió el agente principal hacia "
       "las 11:28 (RONDA 23: lo dice la propia viñeta); ya no repite «añadidas … el 28-nov-2026 09:32 CET»; D1–D3 siguen con la suya",
       DEC_SHA in d3["fuente"] and "DECISIONES_LITERAL_ANCLA.md" in d3["fuente"] and "11:25" in d3["fuente"] and "«dale»" in d3["fuente"]
       and "hacia las 11:28 CET" in d3["fuente"] and "añadidas por el agente principal el 28-nov-2026 09:32 CET" not in d3["fuente"]
       and "NO es palabra de Renxi" in d3["fuente"]
       and all("añadidas por el agente principal el 28-nov-2026 09:32 CET" in P[i]["fuente"] for i in ("D1", "D2", "D3")), d3["fuente"])
    ok("G22.3 · el «texto» de D3′ no cambia (la viñeta del fichero literal, letra por letra)",
       d3["texto"] in [l[2:].strip() for l in open(os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"), encoding="utf-8") if l.startswith("- D3′")], "")

    # ------------------------------------------------------------------------------------------------ E22 (m-1)
    em = DS.enlace_malo
    casos = [("venv_c25/bin/python3", "/usr/bin/python3", None), ("venv_c25/bin/python", "python3", None),
             ("venv_c25/lib64", "lib", None), ("../fuera_etc", "/etc", "malo"), ("venv_c25/bin/x", "/etc/passwd", "malo"),
             ("venv_c25/bin/y", "../../../../etc", "malo"), ("D4_x/y", "z", "malo"), ("venv_c25/z", "../rt_D4_sellado/a", "malo"),
             ("/abs/z", "a", "malo")]
    ok("E22.0 · enlace_malo: los enlaces del venv (python3 → /usr/bin/python3, python → python3, lib64 → lib) valen; uno que sale de la "
       "raíz, uno absoluto que no es el python del sistema, uno de D4 o con destino de D4, no",
       all((em(r, d) is None) == (e is None) for r, d, e in casos), [(r, d, em(r, d)) for r, d, e in casos])
    rz = os.path.join(T, "raiz"); os.makedirs(os.path.join(rz, "v", "bin")); open(os.path.join(rz, "v", "bin", "f.py"), "w").write("x\n")
    os.symlink("/usr/bin/python3", os.path.join(rz, "v", "bin", "python3")); os.symlink("/etc", os.path.join(rz, "fuera_etc"))
    lst = os.path.join(T, "lista.txt")
    open(lst, "w").write("%s  v/bin/f.py\nenlace  v/bin/python3 -> /usr/bin/python3\nenlace  fuera_etc -> /etc\nenlace  ../fuera -> /etc\n"
                         % sha(os.path.join(rz, "v", "bin", "f.py")))
    bien, mal = DS.comprueba(lst, sha(lst), rz)
    ok("E22.1 · comprueba: el fichero y el enlace del venv casan; «fuera_etc -> /etc» y «../fuera -> /etc» NO (m-1: antes casaban)",
       bien == 2 and len(mal) == 2, (bien, mal))
    AS_ = types.SimpleNamespace(blanca=lambda A: [], ab=lambda A, r: r, valores=lambda A: dict(PY_RT=os.path.join(T, "pv", "bin", "python")),
                                shas_contenido_d4=lambda A: {})
    os.makedirs(os.path.join(T, "pv", "bin")); open(os.path.join(T, "pv", "pyvenv.cfg"), "w").write("home = /usr/bin\n")
    os.symlink("/etc/hosts", os.path.join(T, "pv", "bin", "python"))
    viejo = DS.CONTENEDOR; DS.CONTENEDOR = T
    try:
        try:
            DS.lista(dict(_ruta=lst, rt=T, muestra={}), AS_, os.path.join(T, "DESP.txt")); r1 = "no paró"
        except SystemExit as e:
            r1 = str(e)
    finally:
        DS.CONTENEDOR = viejo
    ok("E22.2 · lista PARA si un enlace del venv apunta a un absoluto que no es el python del sistema", "PARA" in r1 and "/etc/hosts" in r1, r1)

    # ------------------------------------------------------------------------------------------------ W22 (m-4)
    W = os.path.join(T, "w"); os.makedirs(os.path.join(W, "x")); fs = {}
    for n_, c in (("x/vista_D4.jsonl", "a\n"), ("x/meta_D4.jsonl", "b\n"), ("x/inocente.json", "c\n"), ("x/copia_de_la_vista.json", "VISTA\n")):
        open(os.path.join(W, n_), "w").write(c); fs[n_] = os.path.join(W, n_)
    sv = sha(fs["x/copia_de_la_vista.json"]); open(os.path.join(W, "congelado.json"), "w").write("{}\n")
    AW = types.SimpleNamespace(blanca=lambda A: sorted(fs.values()), ab=lambda A, r: r, valores=lambda A: {},
                               shas_contenido_d4=lambda A: {sv: "vista de la apertura 1"})
    DS.CONTENEDOR = W
    try:
        try:
            DS.lista(dict(_ruta=fs["x/inocente.json"], rt=W, muestra={}), AW, os.path.join(T, "DESP_W.txt")); r2 = "no paró"
        except SystemExit as e:
            r2 = str(e)
        fs.pop("x/vista_D4.jsonl"); fs.pop("x/meta_D4.jsonl"); fs.pop("x/copia_de_la_vista.json")
        DS.lista(dict(_ruta=fs["x/inocente.json"], rt=W, muestra={}), AW, os.path.join(T, "DESP_W2.txt"))
        r3 = open(os.path.join(T, "DESP_W2.txt")).read()
    finally:
        DS.CONTENEDOR = viejo
    ok("W22.0 · (m-4) lista PARA con una vista_D4.jsonl y una meta_D4.jsonl SUELTAS (por su nombre) y con una copia renombrada de la vista "
       "(por su sha, rt/acta.shas_contenido_d4)",
       "PARA" in r2 and "vista_D4.jsonl es de D4" in r2 and "meta_D4.jsonl es de D4" in r2 and "copia_de_la_vista.json tiene el contenido" in r2, r2)
    ok("W22.1 · … y sin ellas, la lista sale (lo inocente, con su sha)", "x/inocente.json" in r3 and "vista" not in r3, r3)
    ok("W22.2 · el VETO por nombre también para «vista_D4…» y «meta_D4…» en comprueba", bool(DS.VETO.search("a/vista_D4.jsonl"))
       and bool(DS.VETO.search("meta_D4_x/y")) and not DS.VETO.search("a/vista_D2-A.jsonl"), "")

    # ------------------------------------------------------------------------------------------------ I22 (m-3)
    I = os.path.join(T, "imp"); A_dir = os.path.join(I, "actas"); G = os.path.join(I, "rt_D4_sellado")
    for d in (A_dir, os.path.join(G, "lotes"), os.path.join(G, "listas")):
        os.makedirs(d)
    pols = ["B1", "C2", "C2.5", "C3"]; ent = []; lis = {}
    lin = []
    for i, p in enumerate(pols, 1):
        n_ = "RT_%s__E1.jsonl" % p.replace("C2.5", "C25"); f = os.path.join(G, "listas", n_); open(f, "w").write(json.dumps(dict(p=p)) + "\n")
        lis[n_] = sha(f); lin.append("RT_%s__E1 A1 %s sellado\n" % (p.replace("C2.5", "C25"), n_))
        ent.append(dict(trabajo="RT_%s__E1" % p.replace("C2.5", "C25"), trial_id="RT_%s__E1" % p.replace("C2.5", "C25"), trial_id_lista="E1",
                        politica=p, lote="RT_a6000_L01", linea=i, lista=n_, lista_sha256=lis[n_], destino="sellado", maquina="a6000", cand="A1"))
    lf = os.path.join(G, "lotes", "RT_a6000_L01.txt"); open(lf, "w").write("".join(lin))
    d4 = dict(tar_sha256="1" * 64, ancla_sha256="2" * 64, politicas=pols, receta_sha256={"x": "3" * 64}, generado="../rt_D4_sellado")

    def paquete(entradas):
        J = dict(esquema=AC.PAQUETE_ESQUEMA, acta_sha256="a" * 64, tar_sha256=d4["tar_sha256"], ancla_sha256=d4["ancla_sha256"], politicas=pols,
                 receta_sha256=d4["receta_sha256"], generado_sha256="4" * 64, conjunto_sha256="5" * 64, maquina="a6000",
                 lotes={"RT_a6000_L01": dict(sha256=sha(lf), maquina="a6000", trabajos=4)}, listas=lis, conjunto=entradas,
                 conjunto_maquina_sha256=AC.sha_entradas(entradas))
        open(os.path.join(G, "EXPORTADO.json"), "w").write(json.dumps(J) + "\n")

    def importa(k):
        A = dict(_sha=k * 64, _ruta=os.path.join(A_dir, "a.json"), _dir=A_dir, tipo="prueba", muestra=dict(d4=d4))
        A["_sha"] = "a" * 64; AC._GEN.pop(A["_sha"], None)
        try:
            return len(AC.conjunto_importado(A)), None
        except AC.Rechazo as e:
            return None, str(e)
    paquete(ent); r_ok = importa("a")
    e2 = copy.deepcopy(ent); e2[1]["lista_sha256"] = "f" * 64; paquete(e2); r_mal = importa("a")
    ok("I22.0 · (m-3) conjunto_importado: el paquete inventado bien → 4 trabajos; con el «lista_sha256» de una entrada cambiado (y el sha de "
       "las entradas rehecho a juego) → PARA y lo dice", r_ok == (4, None) and r_mal[0] is None and "lista" in (r_mal[1] or "")
       and "ffffffffffffffff" in (r_mal[1] or ""), (r_ok, r_mal))
    paquete(ent)

    # ------------------------------------------------------------------------------------------------ V22 (m-2)
    raiz = os.path.join(T, "vuelta"); B = {"rva_1": os.path.join(raiz, "rva_1")}
    os.makedirs(os.path.join(B["rva_1"], "rt_D4_sellado", "corridas")); open(os.path.join(B["rva_1"], "rt_D4_sellado", "corridas", "x.jsonl"), "w").write("{}\n")
    log = os.path.join(raiz, "bucle_a6000_F8.log"); open(log, "w").write("{}\n")
    exb = open(os.path.join(G, "EXPORTADO.json"), "rb").read(); ps = shab(exb)
    gen_aqui = dict(lotes={"RT_a6000_L01": dict(sha256=sha(lf))}, listas=dict(lis), entradas_a6000_sha256=AC.sha_entradas(ent))
    esp = dict(acta_sha256="a" * 64, generado_sha256="4" * 64)
    fila = [dict(resultado="listas_exportadas", paquete_sha256=ps, acta_sha256="a" * 64, destino="a6000")]

    def tar_de(nombre, meta, exportado):
        s_ = os.path.join(T, nombre)
        return DV.empaqueta_arbol(raiz, B, [log], meta, s_, exportado=exportado)[0], s_

    def recibe(tar, ts, filas, gen):
        dst = os.path.join(T, "dst_" + os.path.basename(tar)); os.makedirs(dst)
        try:
            return DV.recibe_arbol(tar, ts, dst, {"rva_1": os.path.join(dst, "rva_1")}, esp, filas, os.path.join(dst, "dev.jsonl"), generado=gen), None
        except DV.Para as e:
            return None, str(e)
    meta = dict(acta_sha256="a" * 64, paquete_sha256=ps, generado_sha256="4" * 64)
    ef = os.path.join(T, "EXPORTADO_bueno.json"); open(ef, "wb").write(exb)
    ts, tf = tar_de("bueno.tar", meta, ef)
    nombres = [m.name for m in tarfile.open(tf).getmembers()]
    r_b = recibe(tf, ts, fila, gen_aqui)
    ok("V22.0 · empaqueta mete EXPORTADO.json (con su sha en DEVOLUCION.json) y recibe, con lo generado aquí, lo cruza y lo acepta",
       nombres[:2] == ["DEVOLUCION.json", "EXPORTADO.json"] and r_b[0] is not None and r_b[0].get("exportado_cruzado") is True, (nombres, r_b))
    # la A6000 corrió con una lista cambiada y un EXPORTADO.json rehecho a juego; su DEVOLUCION.json MIENTE: dice el sha del paquete bueno
    J2 = json.loads(exb); k0 = sorted(J2["listas"])[0]; J2["listas"][k0] = "e" * 64; e2b = (json.dumps(J2) + "\n").encode()
    ef2 = os.path.join(T, "EXPORTADO_cambiado.json"); open(ef2, "wb").write(e2b)
    ts2, tf2 = tar_de("miente.tar", meta, ef2)
    r_m = recibe(tf2, ts2, fila, gen_aqui)
    ok("V22.1 · (m-2, A1b de la revisión 21) DEVOLUCION.json que miente (dice el sha del paquete bueno) con el EXPORTADO.json con que de verdad "
       "corrió → PARA (el sha del EXPORTADO.json no es el que dice)", r_m[0] is None and "EXPORTADO.json de la vuelta" in (r_m[1] or ""), r_m)
    # … y si además la fila del registro se forjara con el sha del cambiado, la lista cambiada no es la generada aquí
    meta3 = dict(meta, paquete_sha256=shab(e2b)); ts3, tf3 = tar_de("forjado.tar", meta3, ef2)
    r_f = recibe(tf3, ts3, [dict(fila[0], paquete_sha256=shab(e2b))], gen_aqui)
    ok("V22.2 · … con la fila del registro forjada a juego, la lista cambiada no es la del GENERADO.json de aquí → PARA",
       r_f[0] is None and "no es la generada aquí" in (r_f[1] or ""), r_f)
    ts4, tf4 = tar_de("sin.tar", meta, None)
    r_s = recibe(tf4, ts4, fila, gen_aqui)
    ok("V22.3 · una vuelta SIN EXPORTADO.json → PARA (main siempre cruza)", r_s[0] is None and "no trae el EXPORTADO.json" in (r_s[1] or ""), r_s)
    gen_otro = dict(gen_aqui, entradas_a6000_sha256="0" * 64); ts5, tf5 = tar_de("entradas.tar", meta, ef)
    r_e = recibe(tf5, ts5, fila, gen_otro)
    ok("V22.4 · las entradas del EXPORTADO.json que no son las de la A6000 generadas aquí → PARA", r_e[0] is None and "entradas" in (r_e[1] or ""), r_e)
    src = open(os.path.join(R, "devuelve_a6000.py"), encoding="utf-8").read()
    ok("V22.5 · main: empaqueta pasa el EXPORTADO.json con que corrió (comprobado su sha) y recibe pasa SIEMPRE lo generado aquí",
       "exportado=ex)" in src and "generado=gen)" in src and "AC.paquete_de_maquina(A, MAQUINA)" in src, "")

    # ------------------------------------------------------------------------------------------------ P22 (m-6)
    F8 = copy.deepcopy(AC.FASE8_MAQUINAS_EVAL)
    ok("P22.0 · FASE8_MAQUINAS_EVAL fija el python del anfitrión de la A6000: /usr/bin/python3.10, a2f33a6e…, -I, dentro del venv del PY_RT",
       F8["a6000"].get("anfitrion_python") == dict(ruta="/usr/bin/python3.10",
                                                   sha256="a2f33a6e006989270f4340528eb61f8f97366e00a5d1b602ac8672ea44fc56ae", aislado=True,
                                                   venv_del_py_rt=True), F8["a6000"])
    yo = os.path.realpath(sys.executable)
    F8b = copy.deepcopy(F8); F8b["a6000"]["anfitrion_python"] = dict(ruta=yo, sha256=sha(yo), aislado=True)
    cod = ("import sys, json; sys.path.insert(0, %r); from rt import acta as AC; A = json.loads(sys.argv[1]); print(json.dumps(AC.comprueba_python_anfitrion(A)))" % R)

    def mira(F, tipo, aislado):
        o = subprocess.run([sys.executable] + (["-I"] if aislado else []) + ["-B", "-c", cod, json.dumps(dict(tipo=tipo, fase8_maquinas=F))],
                           capture_output=True, text=True)
        return json.loads(o.stdout) if o.returncode == 0 else ["rc %d %s" % (o.returncode, o.stderr[-200:])]
    sin = copy.deepcopy(F8); sin["a6000"].pop("anfitrion_python")
    F8c = copy.deepcopy(F8b); F8c["a6000"]["anfitrion_python"]["sha256"] = "0" * 64
    rr = [mira(F8b, "prueba", True), mira(F8b, "prueba", False), mira(F8c, "prueba", True), mira(sin, "prueba", False), mira(sin, "evaluacion", True)]
    ok("P22.1 · comprueba_python_anfitrion: el python fijado y con -I → nada; sin -I, otro sha o (en una evaluación) sin el campo → lo dice; "
       "una prueba sin el campo, nada", rr[0] == [] and rr[1] and "-I" in rr[1][-1] and rr[2] and "no es el del acta" in rr[2][0]
       and rr[3] == [] and rr[4] and "no fija el python" in rr[4][0], rr)
    # ENSAYO GENERAL: el python del anfitrión, DENTRO del venv del PY_RT desplegado (el bucle de la A6000 importa numpy por la guarda)
    vv = os.path.realpath(sys.prefix)
    Fv = copy.deepcopy(F8b); Fv["a6000"]["anfitrion_python"]["venv_del_py_rt"] = True
    Fv["a6000"]["montaje"] = dict(anfitrion=os.path.dirname(vv), contenedor="/home/ros/summit_sesiones")
    codv = ("import sys, json; sys.path.insert(0, %r); from rt import acta as AC; A = json.loads(sys.argv[1]); print(json.dumps(AC.comprueba_python_anfitrion(A)))" % R)

    def mira_v(py):
        A_ = dict(tipo="prueba", fase8_maquinas=Fv, entorno=dict(valores=dict(PY_RT="/home/ros/summit_sesiones/%s/bin/python" % os.path.basename(vv))))
        o = subprocess.run([py, "-I", "-B", "-c", codv, json.dumps(A_)], capture_output=True, text=True)
        return json.loads(o.stdout) if o.returncode == 0 else ["rc %d %s" % (o.returncode, o.stderr[-200:])]
    base = os.path.realpath(sys.executable)
    en_venv = sys.prefix != sys.base_prefix
    rv_ = mira_v(sys.executable) if en_venv else None; rb_ = mira_v(base)
    ok("P22.3 · (ensayo general) con venv_del_py_rt: dentro del venv del PY_RT (llevado al anfitrión por el montaje) → nada; el MISMO binario "
       "fuera del venv → lo dice; FASE8_MAQUINAS_EVAL lo pide", (not en_venv or rv_ == []) and rb_ and "venv del PY_RT" in rb_[-1]
       and F8["a6000"]["anfitrion_python"].get("venv_del_py_rt") is True, (en_venv, rv_, rb_))
    se = open(os.path.join(R, "escribe_acta.py"), encoding="utf-8").read(); sa = open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read()
    ok("P22.4 · (ensayo general) LANG: escribe_acta lo fija por valor a rt/acta.LANG_FASE8 = C.UTF-8 (el único UTF-8 de la imagen de la "
       "A6000) y una evaluación lo exige", AC.LANG_FASE8 == "C.UTF-8" and "LANG=AC.LANG_FASE8" in se and 'env.get("LANG")' not in se
       and 'if valores(A).get("LANG") != LANG_FASE8:' in sa, "")
    sb = open(os.path.join(R, "bucle_rt.py"), encoding="utf-8").read()
    ok("P22.2 · bucle_rt (en la A6000, en prepara_acta, PARA 6) y devuelve_a6000 empaqueta la llaman",
       "AC.comprueba_python_anfitrion(A, a.maquina)" in sb and "AC.comprueba_python_anfitrion(A, MAQUINA)" in src, "")

    # ------------------------------------------------------------------------------------------------ C22 (m-11)
    h = os.path.join(T, "anf", "summit_banco_a6"); Tb = os.path.join(h, "prep_20261124_ajuste", "rva_3"); os.makedirs(Tb)
    A0 = dict(fase8_maquinas=copy.deepcopy(AC.FASE8_MAQUINAS_EVAL)); A0["fase8_maquinas"]["a6000"]["montaje"]["anfitrion"] = h
    mb = BU.montajes_banco(A0, Tb)
    o = BU.orden_contenedor(A0, {"ACTA": "x"}, "bash X", nombre="rva_L_3", escribe=mb)
    vs = [o[i + 1] for i, x in enumerate(o) if x == "-v"]
    C = "/home/ros/summit_sesiones/prep_20261124_ajuste/rva_3"
    ok("C22.0 · (m-11) el contenedor de un banco: el árbol entero en SÓLO LECTURA y, en escritura, sólo rt/, rt_D4_sellado/, rt_prueba/, "
       "params/ y bucle.lock de SU banco (montados en la misma ruta de dentro)",
       vs == [h + ":/home/ros/summit_sesiones:ro"] + ["%s/%s:%s/%s" % (Tb, d, C, d) for d in ("rt", "rt_D4_sellado", "rt_prueba", "params", "bucle.lock")], vs)
    ok("C22.1 · montajes_banco los crea en el anfitrión antes (carpetas vacías y el cerrojo, un fichero vacío): docker no los crea como root",
       all(os.path.isdir(os.path.join(Tb, d)) for d in ("rt", "rt_D4_sellado", "rt_prueba", "params"))
       and os.path.isfile(os.path.join(Tb, "bucle.lock")) and os.path.getsize(os.path.join(Tb, "bucle.lock")) == 0, sorted(os.listdir(Tb)))
    o2 = BU.orden_contenedor(A0, {"ACTA": "x"}, "bash Y")
    ok("C22.2 · la prueba previa (sin «escribe»): un solo montaje, en sólo lectura", [o2[i + 1] for i, x in enumerate(o2) if x == "-v"]
       == [h + ":/home/ros/summit_sesiones:ro"], o2)
    ok("C22.3 · el bucle lanza cada banco de la A6000 con escribe=montajes_banco(A_, T)", "escribe=montajes_banco(A_, T)" in sb, "")

    # ------------------------------------------------------------------------------------------------ F22 (m-f)
    b = BU.Bucle.__new__(BU.Bucle); b.m = "gpuedge"
    viejo_r = BU.raiz; BU.raiz = lambda m: os.path.join(T, "fraiz")
    try:
        Cd = os.path.join(BU.banco("gpuedge", 1), "rt", "corridas"); os.makedirs(Cd)
        open(os.path.join(Cd, "RT_B1__E1.jsonl"), "w").write("primero\n"); b.mueve("RT_B1__E1", 1, "abierto", "L01_i1")
        open(os.path.join(Cd, "RT_B1__E1.jsonl"), "w").write("segundo\n"); b.mueve("RT_B1__E1", 1, "abierto", "L01_i1")
        Z = os.path.join(BU.banco("gpuedge", 1), "rt", "sustituidos"); ds = sorted(os.listdir(Z))
        c1 = open(os.path.join(Z, "L01_i1", "corridas", "RT_B1__E1.jsonl")).read()
        c2 = open(os.path.join(Z, ds[1], "corridas", "RT_B1__E1.jsonl")).read() if len(ds) > 1 else None
    finally:
        BU.raiz = viejo_r
    ok("F22.0 · (m-f) mover dos veces con la misma etiqueta (un relanzamiento): lo primero se queda en sustituidos/L01_i1/ y lo segundo va a "
       "sustituidos/L01_i1_<hora>/; nada se pisa", len(ds) == 2 and ds[0] == "L01_i1" and ds[1].startswith("L01_i1_") and c1 == "primero\n"
       and c2 == "segundo\n", (ds, c1, c2))

    # ------------------------------------------------------------------------------------------------ A22 (ensayo general)
    AR = mod("analiza_runtime_r22", os.path.join(R, "analiza_runtime.py"))
    F8m = {m: dict(F8[m]) for m in F8}
    mb_ = [AR.maquina_del_banco(x, F8m) for x in ("/h/prep/rvg_2", "/h/prep/rva_7/", "/h/prep/otro_1")]
    CJ_ = {"T_g": dict(maquina="gpuedge", destino="sellado"), "T_a": dict(maquina="a6000", destino="sellado")}
    ea = AR.es_ajeno
    casos_a = [(("gpuedge", "sellado", "T_a", "a6000"), False), (("a6000", "sellado", "T_g", "gpuedge"), False),
               (("gpuedge", "sellado", "T_a", "gpuedge"), True), (("gpuedge", "sellado", "T_g", "a6000"), True),
               (("gpuedge", "sellado", "T_x", "gpuedge"), True), (("gpuedge", "abierto", "T_g", "gpuedge"), True),
               ((None, "sellado", "T_a", "gpuedge"), False), (("gpuedge", "sellado", "T_a", None), True), (("gpuedge", "sellado", "T_g", None), False)]
    ok("A22.0 · (ensayo general) analiza_runtime: el banco de cada máquina sale de fase8_maquinas (rvg_2 → gpuedge, rva_7 → a6000, otro → None)",
       mb_ == ["gpuedge", "a6000", None], mb_)
    ok("A22.1 · (ensayo general) con --maquina, un trabajo de la otra máquina en un banco de la otra NO sobra (el paso 13 paraba así en las "
       "dos llamadas); sí sobra en un banco de esta máquina, y uno de esta en un banco de la otra también; fuera del conjunto o de otro "
       "destino, siempre; sin --maquina o en un banco sin máquina, como antes",
       all(ea(CJ_, *c) is e for c, e in casos_a), [(c, ea(CJ_, *c)) for c, e in casos_a])
    sr = open(os.path.join(R, "analiza_runtime.py"), encoding="utf-8").read()
    ok("A22.2 · main() decide los ajenos con es_ajeno y maquina_del_banco sobre los doce bancos del acta",
       "es_ajeno(CJ, maq, d, t, maquina_del_banco(B, F8))" in sr and "F8 = {m: AC.fase8(A, m) for m in AC.MAQUINAS}" in sr, "")

    # ------------------------------------------------------------------------------------------------ PROC22
    ok("PROC22.5 · (ensayo general) 9c lanza el bucle de la A6000 entre llaves y con < /dev/null (ssh vuelve en el acto); la forma vieja, "
       "que dejaba la sesión ssh abierta hasta el final del bucle, ya no está",
       "bucle_F8.out 2>&1 < /dev/null & } ; echo lanzado" in PR_ and 'bucle_F8.out 2>&1 &"' not in PR_, "")
    ok("PROC22.0 · AX es una variable (icra@<lan-ip>, sin tocar ~/.ssh/config de gpuedge); la clave de anfitrión ya está en el "
       "known_hosts de gpuedge con la huella del Mac, y se mira antes (keyscan y StrictHostKeyChecking=yes, nunca accept-new); la línea de "
       "alias, propuesta aparte; ya no es HUECO",
       "AX=icra@<lan-ip>" in PR_ and "ssh-keyscan -t ed25519 <lan-ip>" in PR_ and "StrictHostKeyChecking=yes $AX hostname" in PR_
       and "SHA256:ClO5KpSGmMcx2w0yDD0s7POBPAlFJWjf5DHI+84u/7M" in PR_ and "accept-new" not in PR_
       and "Host a6000" in PR_ and "HUECO**: el alias" not in PR_, "")
    ok("PROC22.1 · (m-6) el bucle de la A6000 y empaqueta, con $PV -I -B (el venv del PY_RT desplegado allí; PA=/usr/bin/python3.10 sólo para "
       "comprueba) y el porqué (numpy)", "PA=/usr/bin/python3.10" in PR_ and "PV=venv_c25/bin/python" in PR_
       and "$PV -I -B rt_runtime/bucle_rt.py --maquina a6000 --bancos 8" in PR_ and "$PV -I -B rt_runtime/devuelve_a6000.py empaqueta" in PR_
       and "nohup nice -n 15 python3 -B rt_runtime/bucle_rt.py" not in PR_ and "no tiene numpy" in PR_ and "`C.UTF-8`" in PR_, "")
    ok("PROC22.2 · (m-5) comprueba se lanza con la copia de actas/ (y su sha, mirado en las dos máquinas), no con rt_runtime/despliega_a6000.py",
       "$PA -I -B actas/despliega_a6000.py comprueba" in PR_ and "python3 -I -B rt_runtime/despliega_a6000.py comprueba" not in PR_
       and "sha256sum $RT/despliega_a6000.py" in PR_, "")
    ok("PROC22.3 · los rva_K: hechos en la ronda 22, la receta (__K__ = K, __D__ = 190 + K, __COPIA__ = rva_K), sin destinos; scan_latido.py "
       "no se lanza", "**Hechas en la RONDA 22**" in PR_ and "`__D__` = 190 + K" in PR_ and "scan_latido.py" in PR_
       and "no lo lanza nunca" in PR_ and "lo crea `recibe`" in PR_, "")
    rec = {}
    for K in range(1, 9):
        t_ = open(os.path.join(R, "corre_rt.sh"), encoding="utf-8").read().replace("__K__", str(K)).replace("__D__", str(190 + K)).replace("__COPIA__", "rva_%d" % K)
        rec[K] = ("K=%d; D=%d; COPIA=rva_%d" % (K, 190 + K, K)) in t_.splitlines()
    ok("PROC22.4 · la receta sobre la plantilla de corre_rt.sh da la línea «K=…; D=190+K; COPIA=rva_K» que lee escribe_acta, en los ocho",
       all(rec.values()), rec)
finally:
    shutil.rmtree(T, ignore_errors=True)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
