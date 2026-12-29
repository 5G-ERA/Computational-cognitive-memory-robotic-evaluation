#!/usr/bin/env python3
r"""Sustituciones de la RONDA 9 (27-nov-2026) para bucle_rt.py; las aplica genera_corre_rt.py DESPUÉS de las de la ronda 8
(y de comprobar las suyas). (texto que tiene que aparecer, texto nuevo, veces). Ver REVISION_RONDA8.md (X1) y
runtime_humo/RONDA9.md.

bucle_rt.py (X1):
  · prepara_acta comprueba el congelado ANTES de nada que toque D4, y entero (rt/acta.comprueba_congelado), y ya NO genera
    las listas: si el acta es de D4 generado y aún no están, lo deja «pendiente»;
  · main las genera DESPUÉS de tomar el cerrojo del bucle (y de comprobar que no hay restos vivos de otro) y de una
    prueba de carga de las políticas del congelado (prueba_carga.py, sin listas): si una política no carga, PARA 6 sin
    haber extraído nada de D4. Después resuelve los lotes (--lotes D4 = los generados de esta máquina) y sigue con la
    prueba previa de siempre;
  · si algo PARA después de generar (los lotes, la prueba previa), el motivo lo dice: las listas están generadas para ESTA
    acta y el próximo bucle con ella las reutiliza; si hay que rehacer el acta, no se borra rt_D4_sellado a mano (es otra
    apertura de D4, la decide Adrián) y da la orden exacta: «lector_d4.py retira … --autoriza …».
"""

# ------------------------------------------------------------------------------------------------ bucle_rt.py
PREPARA = ('''    gen = None
    if AC.generado(A):                                                # RONDA 8: las listas de D4, en el momento, con el lector
        gen = genera_listas_d4(a, A, V, para)
        try:
            AC.conjunto(A)
        except AC.Rechazo as e:
            para("acta: %s" % e, 6)
        mias = sorted(n for n, L in AC.lotes_de(A).items() if L.get("maquina") == a.maquina)
        if a.lotes == ["D4"]:
            a.lotes = mias
        if not a.lotes:
            para("el conjunto generado no tiene lotes de %s" % a.maquina, 6)
    elif a.lotes == ["D4"]:
        para("--lotes D4 sólo con un acta de D4 generado", 6)
    for nom in a.lotes:
        try:
            AC.lote_en_acta(A, G, nom, maquina=a.maquina)              # RONDA 7: y de ESTA máquina
        except AC.Rechazo as e:
            para("lote %s: %s" % (nom, e), 6)
    cong = os.path.join(V.get("RT") or "", "congelado.json")
    if not os.path.isfile(cong):
        para("no existe el congelado %s" % cong, 6)
    try:
        M = json.load(open(cong))
    except ValueError as e:
        para("el congelado %s no se lee (%s)" % (cong, e), 6)
    if (M.get("acta") or {}).get("sha256") != A["_sha"]:
        para("el congelado %s se escribió con el acta %s, no con la tecleada %s" % (cong, str((M.get("acta") or {}).get("sha256"))[:16], A["_sha"][:16]), 6)
    cs = hashlib.sha256(open(cong, "rb").read()).hexdigest()
''', '''    # RONDA 9 (REVISION_RONDA8 X1): el congelado ANTES de nada que toque D4, y entero (rt/acta.comprueba_congelado)
    cong = os.path.join(V.get("RT") or "", "congelado.json")
    if not os.path.isfile(cong):
        para("no existe el congelado %s" % cong, 6)
    try:
        M = json.load(open(cong))
    except ValueError as e:
        para("el congelado %s no se lee (%s)" % (cong, e), 6)
    if (M.get("acta") or {}).get("sha256") != A["_sha"]:
        para("el congelado %s se escribió con el acta %s, no con la tecleada %s" % (cong, str((M.get("acta") or {}).get("sha256"))[:16], A["_sha"][:16]), 6)
    mc = AC.comprueba_congelado(A, M, os.path.dirname(os.path.abspath(cong)))
    if mc:
        para("el congelado %s no es el del acta: %s" % (cong, "; ".join(mc[:3])), 6)
    cs = hashlib.sha256(open(cong, "rb").read()).hexdigest()
    gen = None
    if AC.generado(A):                # RONDA 9 (X1): NO se genera aquí, sino en main, DENTRO del cerrojo y tras la prueba de carga
        gen = dict(pendiente=True, ya_estaban=os.path.exists(os.path.join(AC.dir_gen(A), "GENERADO.json")))
        if gen["ya_estaban"]:
            resuelve_lotes(a, A, G, lambda m, rc, **kw: para(m + aviso_generado(A), rc, **kw))
    else:
        if a.lotes == ["D4"]:
            para("--lotes D4 sólo con un acta de D4 generado", 6)
        resuelve_lotes(a, A, G, para)
''', 1)

AYUDAS = ('''def genera_listas_d4(a, A, V, para):
''', '''def _para(a, motivo, rc, **kw):
    """RONDA 9: un PARA del bucle fuera de prepara_acta (el mismo formato: registro del bucle y salida)."""
    kw = dict(hora=time.strftime("%F %T %Z"), evento="PARA", motivo=motivo, **kw)
    with open(os.path.join(raiz(a.maquina), "bucle_%s_%s.log" % (a.maquina, a.etiqueta)), "a") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\\n")
    print(json.dumps(kw, ensure_ascii=False), flush=True); sys.exit(rc)


def aviso_generado(A):
    """RONDA 9 (REVISION_RONDA8 X1): lo que se añade a un PARA posterior a la generación de las listas de D4: que siguen
    valiendo para ESTA acta y, si hay que rehacerla, la orden exacta para apartarlas (sin borrar nada a mano)."""
    if not AC.generado(A):
        return ""
    g = os.path.join(AC.dir_gen(A), "GENERADO.json")
    if not os.path.exists(g):
        return ""
    V = AC.valores(A); LD = os.path.normpath(os.path.join(V.get("RT") or "", "..", "d4", "lector_d4.py"))
    try:
        de = json.load(open(g)).get("acta_sha256")
    except ValueError:
        de = None
    if de != A["_sha"]:
        return (" · OJO: en %s hay listas de D4 generadas para OTRA acta (%s…): no valen para ésta y no se borran a mano. "
                "Apartarlas es otra apertura de D4 y la decide Adrián: %s -I -B %s retira --acta <el acta de sha %s> --acta-sha %s "
                "--autoriza \\"Adrián, <hora>, <motivo>\\"%s" % (AC.dir_gen(A), str(de)[:16], V.get("PY_RT"), LD, str(de)[:16], de,
                                                         " --prueba" if A["tipo"] == "prueba" else ""))
    return (" · OJO: las listas de D4 YA ESTÁN GENERADAS para esta acta (GENERADO.json sha %s…, en %s) y el próximo bucle con "
            "ella las reutiliza. Si hay que REHACER el acta, NO se borra %s a mano: es otra apertura de D4 y la decide Adrián. "
            "La orden es: %s -I -B %s retira --acta %s --acta-sha %s --autoriza \\"Adrián, <hora>, <motivo>\\"%s" % (
                hashlib.sha256(open(g, "rb").read()).hexdigest()[:16], AC.dir_gen(A), AC.GENERADO, V.get("PY_RT"), LD,
                A["_ruta"], A["_sha"], " --prueba" if A["tipo"] == "prueba" else ""))


def resuelve_lotes(a, A, G, para):
    """RONDA 9: los lotes que corre este bucle, del acta o de los generados (--lotes D4 = los de esta máquina), comprobados."""
    if AC.generado(A):
        try:
            AC.conjunto(A)
        except AC.Rechazo as e:
            para("acta: %s" % e, 6)
        mias = sorted(n for n, L in AC.lotes_de(A).items() if L.get("maquina") == a.maquina)
        if a.lotes == ["D4"]:
            a.lotes = mias
        if not a.lotes:
            para("el conjunto generado no tiene lotes de %s" % a.maquina, 6)
    for nom in a.lotes:
        try:
            AC.lote_en_acta(A, G, nom, maquina=a.maquina)              # RONDA 7: y de ESTA máquina
        except AC.Rechazo as e:
            para("lote %s: %s" % (nom, e), 6)


def genera_listas_d4(a, A, V, para):
''', 1)

CARGA = ('''    def prueba_previa(self):
''', '''    def prueba_carga_sola(self):
        """RONDA 9 (X1): antes de extraer nada de D4, que cada política del congelado cargue y decida (prueba_carga.py con
        el PY_RT y el entorno del acta, sin listas). En la A6000 no se hace aquí (sin probar allí): lo dice."""
        if self.m != "gpuedge":
            return dict(pasa=True, saltada="a6000: la prueba de carga va dentro del contenedor, con la prueba previa (sin probar allí)")
        V = AC.valores(self.acta["A"]); RT, PY = V.get("RT"), V.get("PY_RT")
        if not (PY and os.access(PY, os.X_OK)):
            return dict(pasa=False, motivo="PY_RT del acta %r no es un python ejecutable" % PY)
        c = [PY, os.path.join(RT, "prueba_carga.py"), os.path.join(RT, "congelado.json"), "--acta", self.acta["A"]["_ruta"],
             "--acta-sha", self.acta["A"]["_sha"]]
        try:
            o = subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900, env=self.acta["env"])
        except subprocess.TimeoutExpired:
            return dict(pasa=False, motivo="prueba_carga.py no acabó en 900 s")
        filas = []
        for l in o.stdout.splitlines():
            try:
                filas.append(json.loads(l))
            except ValueError:
                pass
        cargan = sorted(f["politica"] for f in filas if f.get("carga"))
        pols = AC.politicas_del_diseno(self.acta["A"])
        return dict(pasa=bool(o.returncode == 0 and set(pols) <= set(cargan)), politicas=pols, cargan=cargan, rc=o.returncode,
                    error=None if o.returncode == 0 else (o.stderr or "")[-400:])

    def prueba_previa(self):
''', 1)

MAIN = ('''    b.log(evento="cerrojo", **ce)
    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
    if not pv["pasa"]:
        b.log(evento="PARA", motivo="prueba previa: el congelado no casa o alguna política no carga (ver prueba_previa)")
        sys.exit(6)
''', '''    b.log(evento="cerrojo", **ce)
    gen = acta_.get("generado") or {}
    if gen.get("pendiente") and not gen.get("ya_estaban"):
        # RONDA 9 (REVISION_RONDA8 X1): D4 se extrae AQUÍ, dentro del cerrojo, con el congelado ya comprobado (prepara_acta)
        # y las políticas cargando; si algo para antes, no se ha extraído nada
        pc = b.prueba_carga_sola(); b.log(evento="prueba_carga_antes_de_generar", **pc)
        if not pc["pasa"]:
            b.log(evento="PARA", motivo="prueba de carga antes de generar las listas de D4: alguna política no carga "
                                       "(no se ha extraído nada de D4)", **pc); sys.exit(6)
        pg = lambda m, rc, **kw: _para(a, m + aviso_generado(acta_["A"]), rc, **kw)
        acta_["generado"] = dict(genera_listas_d4(a, acta_["A"], AC.valores(acta_["A"]), pg), dentro_del_cerrojo=True)
        resuelve_lotes(a, acta_["A"], os.path.join(raiz(a.maquina), "rv_guiones"), pg)
    pv = b.prueba_previa(); b.log(evento="prueba_previa", **pv)
    if not pv["pasa"]:
        b.log(evento="PARA", motivo="prueba previa: el congelado no casa o alguna política no carga (ver prueba_previa)"
              + aviso_generado(acta_["A"]))
        sys.exit(6)
''', 1)

CABECERA = ('''  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes D4 --acta ACTA --acta-sha SHA
"""''', '''  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes D4 --acta ACTA --acta-sha SHA

RONDA 9 (27-nov-2026, REVISION_RONDA8 X1; runtime_humo/RONDA9.md): el congelado se comprueba (entero) antes de nada, y las
listas de D4 se generan DESPUÉS, dentro del cerrojo del bucle y tras una prueba de carga de las políticas; si algo para
después de generar, el motivo dice que las listas siguen valiendo para esta acta y da la orden exacta para apartarlas
(lector_d4.py retira, con la autorización de Adrián) si hay que rehacerla.
"""''', 1)

RONDA9_BUCLE = (PREPARA, AYUDAS, CARGA, MAIN, CABECERA)
EXIGIDO_R9 = ("def resuelve_lotes(", "def aviso_generado(", "def prueba_carga_sola(", "dentro_del_cerrojo=True",
              "mc = AC.comprueba_congelado(A, M,", 'gen.get("pendiente") and not gen.get("ya_estaban")')
