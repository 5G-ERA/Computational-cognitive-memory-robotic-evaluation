#!/usr/bin/env python3
"""RONDA 19 (28-nov-2026): sólo cambian CONDICIONES ESPERADAS, no lo que hace el ensayo: H18.1, H18.2, H18.5, PROC18.5, E18.0 y E18.2
piden la familia de 3 SUSTITUIDA por D1 (por delegación de Adrián, 28-nov 09:31) en vez de PENDIENTE de Renxi; PROC18.4 «sólo esos
cuatro» y RV18.0 cuatro REVISADOS_CLAVES (m3). Las comprobaciones nuevas, en ensayo19.py.
RONDA 18 (27-nov-2026; runtime_humo/RONDA18.md) · la corrección de Holm del agente principal (19:54; manda el protocolo de Renxi
del 24-nov) y lo de REVISION_RONDA17 (G1, m1–m4), sobre código y mundos INVENTADOS. Lo usan pruebas/prueba_ronda18.py (Mac) y el
humo de gpuedge. Sin ROS, sin red, sin modelos de lenguaje.

  H18   · §21 del protocolo del 24-nov: en la simulación no hay primaria; las 6 por parejas entre B1, C2, C2.5 y C3 son SECUNDARIAS,
          una familia de Holm (m = 6, α 0,05); la primaria C3-A vs C2.5-A, declarada para la fase real y no calculada; la I174 como
          aceptación de usar Holm y la corrección del agente (de 3 principales a 6 secundarias) PENDIENTE de Renxi, en metricas y
          en la I174 del acta (con su «texto» literal intacto); m8: en una evaluación, una de la familia no hecha (también una con
          B1) PARA.
  PD18  · G1 de la revisión 17: PDb cita el §13 y el §13.1 del protocolo del 24-nov, literal; la frase «… will be evaluated
          offline» no sale en el código ni en el procedimiento; B1 y la L131 citan el 24-nov (§2.1, §2.2), no el v0.1.
  PROC18· m1: el paso 1 al día (material y tar ya en gpuedge, sólo se comprueba); la orden 1b, sacada del .md, corrida DOS veces en
          un mundo inventado (rt/ de mentira, vista de mentira): la primera genera, la segunda NO reescribe ni para (antes
          FileExistsError); 1d con el sha del tar y del manifiesto y el «stat»; m2: las 8 órdenes de programa (congela incluida);
          m4: el paso 2 pone el conductor en «tambien_revisado».
  RV18  · m4 en el código: rt/acta.comprueba_tambien_revisado (sin el campo, bueno, con otro sha, con otra clave); rt/acta.revisados
          con un fichero que lo trae (lo devuelve y el resumen lo imprime aparte); REVISADOS_CLAVES sigue con los tres.
  E18   · sobre la salida del E16 (acta de PRUEBA con C3 construida, D4 FALSA): el JSON y el texto del informe con la familia de 6.
F = la de ensayo16 (con DEC)."""
import copy, json, os, re, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402
import ensayo15 as E15   # noqa: E402

sha = E13.sha
FAM = ["C2 vs B1", "C2.5 vs B1", "C3 vs B1", "C2.5 vs C2", "C3 vs C2.5", "C3 vs C2"]
# literales del protocolo del 24-nov (texto sacado del .docx 56a875eb…78fe con zipfile por el agente de la ronda 18)
CITA_21 = "«Declare C3-A versus C2.5-A as the primary comparison. Apply Holm correction to secondary pairwise comparisons.»"
CITA_13 = "«Evaluate B1, C2, C2.5, and C3 on D4.»"
CITA_131 = "«C2 and C3 agreement with C2.5»"
TAR_SHA = "d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36"
MAN_SHA = "f4af5b7e4d23dbb0b51d46d6cf8a22e43297d3f8453ff79bed8c8bb70c46d6ba"


def _lee(r):
    return open(r, encoding="utf-8").read()


# ------------------------------------------------------------------------------------------------ H18
def holm(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC, metricas as ME   # noqa: E402
    FH = ME.familia_holm({})
    ok("H18.0 · rt/metricas: la familia son las 6 por parejas (PARES_SECUNDARIOS), sin PARES_PRINCIPALES; PRIMARIA_REAL = C3-A vs C2.5-A; "
       "el §21 literal", [ME.nombre_par(a, b) for a, b in ME.PARES_SECUNDARIOS] == FAM and not hasattr(ME, "PARES_PRINCIPALES")
       and ME.PRIMARIA_REAL == ("C3-A", "C2.5-A") and ME.ALFA_HOLM == 0.05 and ME.CITA_21 == CITA_21, (ME.PARES_SECUNDARIOS, ME.CITA_21))
    ok("H18.1 · familia_holm: m 6, la familia, sin primaria («primaria» None), la primaria real declarada, la fuente con el §21 y el "
       "protocolo del 24-nov (sha), la I174 como aceptación de Holm y la corrección del agente PENDIENTE de Renxi (y que venía del v0.1)",
       FH["m"] == 6 and FH["familia"] == FAM and FH["primaria"] is None and FH["primaria_real"] == "C3-A vs C2.5-A"
       and CITA_21 in FH["fuente"] and "56a875eb58a6a016a96cc81600926dddd6f905ec7fd9b53a8489ef167b1a78fe" in FH["fuente"]
       and "I174" in FH["aceptacion_holm"] and "acepta usar Holm" in FH["aceptacion_holm"]
       and "SUSTITUIDA por la decisión D1" in FH["correccion_del_agente"] and "v0.1 §16" in FH["correccion_del_agente"]   # RONDA 19 (D1)
       and FH["no_hechas"] == FAM and FH["hechas"] == [], FH)
    i = next(d for d in AC.POSTERIORES_EVAL if d["id"] == "I174")
    c = i.get("correccion") or {}
    ok("H18.2 · la I174 del acta: el «texto» sigue siendo el literal (las 3 del v0.1, como se le explicó), su autor Renxi; «en_el_codigo» "
       "la cita como ACEPTACIÓN DE USAR HOLM con el §21; «correccion» del agente, PENDIENTE de que Renxi la confirme",
       "Holm sobre las 3 comparaciones principales de su protocolo v0.1 §16" in i["texto"] and i["autor"].startswith("Renxi")
       and "ACEPTACIÓN DE USAR HOLM" in i["en_el_codigo"] and CITA_21 in i["en_el_codigo"] and "PARES_SECUNDARIOS" in i["en_el_codigo"]
       and "PARES_PRINCIPALES" not in i["en_el_codigo"] and c.get("estado", "").startswith("SUSTITUIDA por la decisión D1")   # RONDA 19
       and c.get("autor", "").startswith("agente principal") and "NO es palabra de Renxi" in c.get("autor", "")
       and "v0.1 §16" in c.get("texto", "") and "§21" in c.get("texto", ""), (i.get("en_el_codigo", "")[:200], c))
    A = dict(decisiones_posteriores=copy.deepcopy(AC.POSTERIORES_EVAL))
    B = copy.deepcopy(A); B["decisiones_posteriores"][1]["correccion"]["estado"] = "confirmada por Renxi"
    ok("H18.3 · comprueba_posteriores mira también la corrección por valor: «confirmada por Renxi» en vez de PENDIENTE → lo dice (I174)",
       AC.comprueba_posteriores(A) == [] and AC.comprueba_posteriores(B) and "I174" in AC.comprueba_posteriores(B)[0], AC.comprueba_posteriores(B))
    IF = E15._mod("informe_fase8_r18", os.path.join(F["RT"], "informe_fase8.py"))
    m1 = IF.familia_incompleta("evaluacion", dict(m=6, no_hechas=["C2 vs B1"]))
    ok("H18.4 · (m8) en una EVALUACIÓN, una de la familia no hecha PARA, también una con B1 (C2 vs B1, que antes iba fuera de la "
       "familia); con todas hechas → None; en una prueba → None",
       m1 and "C2 vs B1" in m1 and "6 por parejas" in m1 and IF.familia_incompleta("evaluacion", dict(m=6, no_hechas=[])) is None
       and IF.familia_incompleta("prueba", dict(m=6, no_hechas=FAM)) is None, m1)
    inf = _lee(os.path.join(F["RT"], "informe_fase8.py"))
    ok("H18.5 · informe_fase8: imprime «SIN PRIMARIA en la simulación», el §21, la I174 y la CORRECCIÓN DEL AGENTE PENDIENTE; ya no "
       "imprime «comparaciones PRINCIPALES» ni «FUERA de la familia de Holm: p de McNemar sin ajustar)» de B1",
       "SIN PRIMARIA en la simulación" in inf and 'H.get("cita_21")' in inf and "DECISIÓN D1 (" in inf and "SUSTITUIDA por D1" in inf   # RONDA 19
       and "comparaciones PRINCIPALES %s" not in inf and "secundarias (con B1; FUERA" not in inf, "")


# ------------------------------------------------------------------------------------------------ PD18
def cita_pdb(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    P = {d["id"]: d for d in AC.POR_DEFECTO_EVAL}
    ok("PD18.0 · (G1 de la revisión 17) PDb cita el §13 y el §13.1 del protocolo del 24-nov, literal, y no la frase de la nota del G1",
       CITA_13 in P["PDb"]["texto"] and CITA_131 in P["PDb"]["texto"] and "«Offline classification evaluation»" in P["PDb"]["texto"]
       and "24-nov" in P["PDb"]["texto"] and "evaluated offline" not in P["PDb"]["texto"], P["PDb"]["texto"])
    fuentes = {"rt/acta.py": os.path.join(F["RT"], "rt", "acta.py"), "informe_fase8.py": os.path.join(F["RT"], "informe_fase8.py"),
               "d4/evalua_131.py": os.path.join(F["D4"], "evalua_131.py"), "PROCEDIMIENTO_ACTA.md": F["PROC"]}
    con = [k for k, r in fuentes.items() if "evaluated offline" in _lee(r)]
    ok("PD18.1 · «… will be evaluated offline» no sale en rt/acta.py, informe_fase8.py, el conductor ni el procedimiento", not con, con)
    l131 = next(d for d in AC.POSTERIORES_EVAL if d["id"] == "L131")["en_el_codigo"]
    ev, inf = _lee(fuentes["d4/evalua_131.py"]), _lee(fuentes["informe_fase8.py"])
    ok("PD18.2 · B1 y la L131 citan el protocolo del 24-nov (§2.1 «Navigation baselines», §2.2 «The evaluated conditions»), no el v0.1: "
       "en la L131, en el rótulo del informe y en la «decision» del conductor (que sigue acabando en «va como línea base secundaria»)",
       "protocolo del 24-nov" in l131 and "v0.1" not in l131 and "«Navigation baselines»" in inf and "§13.1 del protocolo v0.1)\" if p" not in inf
       and "«Navigation baselines»), va como línea base secundaria\")" in ev and "no es configuración del §13.1 del protocolo v0.1 y va" not in ev, l131[:200])


# ------------------------------------------------------------------------------------------------ PROC18
def _orden_1b(P):
    bl = re.findall(r"```bash\n(.*?)```", P, re.S)
    for b in bl:
        for l in b.splitlines():
            if l.startswith("$PY -I -B -c ") and "rangos_desde_vista" in l:
                return l
    return None


def procedimiento(F, ok, py):
    P = _lee(F["PROC"])
    ok("PROC18.0 · (m1) el paso 1 está al día: todo el material y el tar YA están en gpuedge, el paso se queda en comprobar; ya no dice "
       "«la ronda 16 no lo llevó» ni remite a RONDA16 §6 para saber si falta",
       "Al día a la ronda 18 (m1 de la revisión 17): todo el material del paso 1 YA ESTÁ en gpuedge" in P
       and "el paso 1 se queda en COMPROBAR" in P and "la ronda 16 no lo llevó" not in P and "Si la ronda 16 llevó el resto" not in P, "")
    o1b = _orden_1b(P)
    res = None
    with tempfile.TemporaryDirectory(prefix="r18p_") as T:
        RT = os.path.join(T, "RT"); os.makedirs(os.path.join(RT, "rt"))
        vista = os.path.join(T, "vista.jsonl"); open(vista, "w").write('{"x": 1}\n{"x": 2}\n')
        open(os.path.join(RT, "rt", "__init__.py"), "w").write("")
        open(os.path.join(RT, "rt", "procedencia.py"), "w").write(
            "import hashlib\ndef sha(r):\n    return hashlib.sha256(open(r, 'rb').read()).hexdigest()\n")
        open(os.path.join(RT, "rt", "acta.py"), "w").write("VISTA_D2A_SHA = %r\n" % sha(vista))
        open(os.path.join(RT, "rt", "config.py"), "w").write(
            "def rangos_desde_vista(filas, pct=99.0):\n    return dict(rango={'d': [0, len(filas)]}, procedimiento='MENTIRA', n=len(filas))\n")
        sal = os.path.join(T, "rango.json")
        if o1b:
            cmd = o1b.replace("$PY", py).replace("$RT", RT).replace("$V/vistas/vista_D2-A.jsonl", vista).replace("$RT/rango_D2A_p99.json", sal)
            cmd = cmd.replace(RT + "/rango_D2A_p99.json", sal)
            env = dict(E13.ENV)
            r1 = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, env=env, cwd=T)
            s1 = sha(sal) if os.path.exists(sal) else None
            m1 = oct(os.stat(sal).st_mode & 0o777) if os.path.exists(sal) else None
            r2 = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, env=env, cwd=T)
            s2 = sha(sal) if os.path.exists(sal) else None
            res = dict(rc1=r1.returncode, o1=r1.stdout.strip(), e1=r1.stderr[-300:], rc2=r2.returncode, o2=r2.stdout.strip(), e2=r2.stderr[-300:],
                       s1=s1, s2=s2, m1=m1)
    ok("PROC18.1 · (m1) la orden 1b, sacada TAL CUAL del .md y corrida dos veces en un mundo inventado: la 1.ª genera (rc 0, sha y n, "
       "«generado», -r--r--r--); la 2.ª no reescribe ni para (rc 0, el MISMO sha, «ya estaba: no se reescribe»; antes FileExistsError)",
       res and res["rc1"] == 0 and res["o1"] == "%s 2 generado" % res["s1"] and res["m1"] == "0o444"
       and res["rc2"] == 0 and res["s2"] == res["s1"] and res["o2"] == "%s 2 ya estaba: no se reescribe" % res["s1"]
       and "FileExistsError" not in (res["e2"] or ""), res or o1b)
    ok("PROC18.2 · 1d: el tar ya llevado (19:53, con el sí de Adrián); sólo se comprueba con «stat» y «sha256sum» (el tar y el manifiesto "
       "por sha) sin abrirlo; el bloque de llevarlo queda para «si hubiera que volver a llevarlo»; la tabla lo dice",
       "**Ya está llevado** (el agente principal, con el sí de Adrián, 27-nov-2026 19:53 CET)" in P
       and "stat -c '%A %n' $V/*.tar $V/*.tar.sha256-manifiesto $V" in P and "f4af5b7e…46d6ba" in P and "d8086dfb…2c36" in P
       and "Sólo si hubiera que volver a llevarlo (hoy no)" in P and "**ya llevados**, 27-nov 19:53, con el sí de Adrián" in P, "")
    progs = sorted(set(re.findall(r"\$PY (?:-I )?-B \$(?:RT|A)/(?:d4/)?([a-z_0-9]+\.py)(?: (congela|abre))?", P)))
    nombres = [a + (" " + b if b else "") for a, b in progs]
    ok("PROC18.3 · (m2) las órdenes de programa con $PY son 8, congela.py incluida (la del paso 8 va en la prosa): %s" % ", ".join(nombres),
       sorted(nombres) == sorted(["escribe_acta.py", "congela.py", "bucle_rt.py", "lector_d4.py congela", "lector_d4.py abre",
                                  "evalua_131.py", "analiza_runtime.py", "informe_fase8.py",
                                  "lector_d4.py", "despliega_a6000.py", "devuelve_a6000.py"]), nombres)   # RONDA 21 (D3′): exporta, despliegue y vuelta
    ok("PROC18.4 · (m4) el paso 2: en «revisados» sólo los tres; el conductor del §13.1, si se apunta, APARTE en «tambien_revisado», = RECETA_EVAL",
       "**sólo esos cuatro**" in P and "`tambien_revisado` `{\"d4/evalua_131.py\": sha}`" in P and "rt/acta.RECETA_EVAL" in P, "")
    ok("PROC18.5 · el procedimiento dice el §21 literal, «SIN PRIMARIA en la simulación», m = 6, la corrección PENDIENTE de Renxi, y PARA "
       "si una de la familia no se hizo", CITA_21.strip("«»") in P and "SIN PRIMARIA en la simulación" in P and "m = 6" in P
       and "SUSTITUIDA por D1" in P and "si una comparación de la familia no se pudo hacer, el informe" in P, "")   # RONDA 19 (D1)


# ------------------------------------------------------------------------------------------------ RV18 (m4)
def revisados(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    ev = AC.RECETA_EVAL["evalua_131.py"]
    ok("RV18.0 · REVISADOS_CLAVES sigue con los tres (sin el conductor); TAMBIEN_REVISADO_CLAVES es el conductor",
       AC.REVISADOS_CLAVES == ("rt/acta.py", "informe_fase8.py", "d4/lector_d4.py", "rt/metricas.py") and AC.TAMBIEN_REVISADO_CLAVES == ("d4/evalua_131.py",), "")
    c = AC.comprueba_tambien_revisado
    ok("RV18.1 · comprueba_tambien_revisado: sin el campo → nada; con el conductor de RECETA_EVAL → nada; con otro sha → lo dice; con otra "
       "clave más → lo dice; con un sha corto → lo dice",
       c({}) == [] and c(dict(tambien_revisado={"d4/evalua_131.py": ev})) == []
       and c(dict(tambien_revisado={"d4/evalua_131.py": "0" * 64})) and c(dict(tambien_revisado={"d4/evalua_131.py": ev, "x.py": ev}))
       and c(dict(tambien_revisado={"d4/evalua_131.py": ev[:20]})), "")
    with tempfile.TemporaryDirectory(prefix="r18r_") as T:
        def acta_con(J):
            f = os.path.join(T, "revisados.json"); json.dump(J, open(f, "w"), sort_keys=True)
            return dict(_dir=T, rt="rt_runtime", revisados=dict(fichero="revisados.json", sha256=sha(f)), ficheros={"revisados.json": sha(f)})
        base = dict(esquema=AC.REVISADOS_ESQUEMA, ronda="18-prueba", fuente="prueba (RONDA 18)",
                    revisados={k: "a" * 64 for k in AC.REVISADOS_CLAVES})
        A1 = acta_con(dict(base, tambien_revisado={"d4/evalua_131.py": ev}))
        i1, m1 = AC.revisados(A1); L1 = AC.lineas_codigo_clave(A1)
        A2 = acta_con(dict(base, tambien_revisado={"d4/evalua_131.py": "0" * 64}))
        i2, m2 = AC.revisados(A2)
        A3 = acta_con(dict(base, revisados=dict(base["revisados"], **{"d4/evalua_131.py": ev})))
        i3, m3 = AC.revisados(A3)
    ok("RV18.2 · rt/acta.revisados con «tambien_revisado» bueno: lo acepta y lo devuelve; el resumen lo imprime APARTE («también revisado "
       "… = el conductor de RECETA_EVAL»); con otro sha, lo rechaza; con el conductor DENTRO de «revisados», lo rechaza (como escribe_acta)",
       not m1 and i1.get("tambien_revisado") == {"d4/evalua_131.py": ev}
       and any("d4/evalua_131.py" in l and ev in l and "aparte (= el conductor de RECETA_EVAL)" in l for l in L1)
       and m2 and not i2 and m3 and not i3, (m1, m2, m3, L1[-2:]))
    ea = _lee(os.path.join(F["RT"], "escribe_acta.py"))
    ok("RV18.3 · escribe_acta llama a comprueba_tambien_revisado y para con su motivo",
       "mt = AC.comprueba_tambien_revisado(RJ)" in ea and 'para("el fichero de revisados %s: %s" % (rvf, mt[0]))' in ea, "")


# ------------------------------------------------------------------------------------------------ E18 (sobre la salida del E16)
def sobre_e16(out, ok):
    I = (out or {}).get("I") or {}; o = (out or {}).get("o") or ""
    H = (I.get("resultado") or {}).get("holm") or {}
    ok("E18.0 · el JSON del informe del E16: familia de 6 (todas hechas, con p de Holm), sin primaria, la primaria real declarada, la "
       "corrección del agente PENDIENTE y la I174 como aceptación de Holm",
       H.get("m") == 6 and H.get("familia") == FAM and H.get("hechas") == FAM and not H.get("no_hechas") and H.get("primaria") is None
       and H.get("primaria_real") == "C3-A vs C2.5-A" and sorted(H.get("p_holm") or {}) == sorted(FAM)
       and "SUSTITUIDA por la decisión D1" in (H.get("correccion_del_agente") or "") and "I174" in (H.get("aceptacion_holm") or ""),   # RONDA 19
       {k: H.get(k) for k in ("m", "hechas", "no_hechas", "primaria", "primaria_real")})
    pa = (I.get("resultado") or {}).get("pareadas") or {}
    ok("E18.1 · las 6 pareadas del E16 son «secundaria» y van con su p de Holm (ninguna con p_holm None)",
       sorted(pa) == sorted(FAM) and all(v.get("familia") == "secundaria" and v.get("p_holm") is not None for v in pa.values()),
       {k: (v.get("familia"), v.get("p_holm")) for k, v in pa.items()})
    ok("E18.2 · el texto: «SIN PRIMARIA en la simulación», la primaria C3-A vs C2.5-A de la fase real, el §21 literal, la I174 (acepta "
       "Holm), la CORRECCIÓN DEL AGENTE PENDIENTE; ni «comparaciones PRINCIPALES» ni «FUERA de la familia»; B1 con el protocolo del 24-nov",
       "SIN PRIMARIA en la simulación" in o and "C3-A vs C2.5-A" in o and CITA_21 in o and "(acepta usar Holm)" in o
       and "SUSTITUIDA por D1" in o and "PENDIENTE DE QUE RENXI" not in o and "comparaciones PRINCIPALES" not in o   # RONDA 19 (D1)
       and "FUERA de la familia" not in o and "LÍNEA BASE SECUNDARIA (§2.1 «Navigation baselines» del protocolo del 24-nov" in o
       and "no es configuración del §13.1 del protocolo v0.1" not in o,
       [l for l in o.splitlines() if "Holm" in l or "PRIMARIA" in l or "B1:" in l][:8])
