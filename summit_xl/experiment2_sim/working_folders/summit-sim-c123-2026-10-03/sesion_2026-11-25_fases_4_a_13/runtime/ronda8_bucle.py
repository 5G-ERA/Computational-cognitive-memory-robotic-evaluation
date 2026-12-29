#!/usr/bin/env python3
r"""Sustituciones de la RONDA 8 (26/27-nov-2026) para bucle_rt.py y cola_rt.sh; las aplica genera_corre_rt.py DESPUÉS de
las de la ronda 7 (y de comprobar las suyas). (texto que tiene que aparecer, texto nuevo, veces). Ver REVISION_RONDA7.md
(V1–V3 y menores) y runtime_humo/RONDA8.md.

bucle_rt.py:
  · (listas de D4) con un acta cuyo conjunto es GENERADO (muestra.d4.generado), prepara_acta llama, antes del cerrojo y
    del primer lote, a «lector_d4.py listas» con el PY_RT del acta (si las listas no están ya generadas): el lector
    comprueba tar y ancla, saca de D4 sólo los sorteos y escribe listas, lotes y conjunto en el destino sellado
    (<runtime>/../rt_D4_sellado). Después el conjunto se lee de ahí (rt/acta.conjunto_generado, comprobado). «--lotes D4»
    = todos los lotes generados de ESTA máquina. El evento «empieza» apunta lo generado y el sha del conjunto.
  · los lotes se leen de donde diga el acta (rt/acta.fichero_lote): rv_guiones/lotes o rt_D4_sellado/lotes.
  · (menor 1) la repetición de los ensayos con señal tiene que pasar la guarda de ritmo y de sincronía (r2 ok_ritmo y
    ok_sinc). No se usa r2["pasa"] tal cual: «pasa» incluye que no haya ≥ 2 señales, y en una repetición de dos ensayos
    que vuelven a dar señal eso es justo el caso de excluirlos (cat. 10), no un fallo de la guarda. Si no pasa: PARA 4 y
    el lote entero se aparta (aparta_cortado), nada se guarda ni se cuenta.
cola_rt.sh:
  · la lista de cada trabajo la da el acta (entorno_acta.py trabajo → LISTA_RUTA): rv_guiones/listas o, si es generada,
    rt_D4_sellado/listas. A entorno_acta.py se le pasa el NOMBRE de la lista, tal como viene en el lote.
"""

# ------------------------------------------------------------------------------------------------ bucle_rt.py
CONJ = ('''    try:
        AC.conjunto(A)                                                # RONDA 7: el acta dice qué se cuenta
    except AC.Rechazo as e:
        para("acta: %s" % e, 6)
''', '''    try:
        if not AC.generado(A):                                        # RONDA 8: el generado se comprueba tras generarlo
            AC.conjunto(A)                                            # RONDA 7: el acta dice qué se cuenta
    except AC.Rechazo as e:
        para("acta: %s" % e, 6)
''', 1)

GENERA = ('''    for nom in a.lotes:
        try:
            AC.lote_en_acta(A, G, nom, maquina=a.maquina)              # RONDA 7: y de ESTA máquina
''', '''    gen = None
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
''', 1)

DEVUELVE = ('''    return dict(A=A, cong_sha=cs, env=AC.entorno_para_hijos(A, ACTA=A["_ruta"], ACTA_SHA=A["_sha"], CONGELADO_SHA=cs))
''', '''    return dict(A=A, cong_sha=cs, generado=gen, env=AC.entorno_para_hijos(A, ACTA=A["_ruta"], ACTA_SHA=A["_sha"], CONGELADO_SHA=cs))


def genera_listas_d4(a, A, V, para):
    """RONDA 8 (REVISION_RONDA7, listas de D4): «lector_d4.py listas» con el PY_RT del acta (plan_lazo usa numpy), si las
    listas no están ya generadas en <runtime>/../rt_D4_sellado. El lector comprueba el acta, la receta, el tar (sha y
    manifiesto), el número de ensayos y el árbol (ancla), escribe listas, lotes y conjunto y lo apunta en su registro.
    De lo que imprime sólo se apunta aquí lo que da: recuentos y sha. Si se niega: PARA 6 con su motivo."""
    G = AC.dir_gen(A)
    if os.path.exists(os.path.join(G, "GENERADO.json")):
        return dict(ya_estaban=True, generado=G)
    LD = os.path.normpath(os.path.join(V.get("RT") or "", "..", "d4", "lector_d4.py")); PY = V.get("PY_RT")
    if not (PY and os.access(PY, os.X_OK)) or not os.path.isfile(LD):
        para("no se pueden generar las listas de D4: falta el lector %s o PY_RT %r no es un python ejecutable" % (LD, PY), 6)
    c = [PY, "-I", "-B", LD, "listas", "--acta", A["_ruta"], "--acta-sha", A["_sha"]] + (["--prueba"] if A["tipo"] == "prueba" else [])
    try:
        o = subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1800, env=AC.entorno_para_hijos(A))
    except subprocess.TimeoutExpired:
        para("lector_d4.py listas no acabó en 1800 s", 6)
    if o.returncode != 0:
        para("lector_d4.py listas se negó (rc %d): %s" % (o.returncode, (o.stdout + o.stderr).strip()[-400:]), 6)
    try:
        r = json.loads(o.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        para("lector_d4.py listas no dio su resumen", 6)
    with open(os.path.join(raiz(a.maquina), "bucle_%s_%s.log" % (a.maquina, a.etiqueta)), "a") as f:
        f.write(json.dumps(dict(hora=time.strftime("%F %T %Z"), evento="listas_d4_generadas", **r), ensure_ascii=False) + "\\n")
    return r
''', 1)

LEE_LOTE = ('''        return [tuple(l.split()) for l in open(os.path.join(self.G, "lotes", nom + ".txt")) if l.strip() and not l.startswith("#")]
''', '''        f = AC.fichero_lote(self.acta["A"], self.G, nom) if getattr(self, "acta", None) else os.path.join(self.G, "lotes", nom + ".txt")
        return [tuple(l.split()) for l in open(f) if l.strip() and not l.startswith("#")]   # RONDA 8: o los generados
''', 1)

OKS = ('''                 pasa=bool(ok_r and ok_s and ok_e and not forz), forzada=forz, sha_b1_mal=sha_mal,
''', '''                 pasa=bool(ok_r and ok_s and ok_e and not forz), forzada=forz, sha_b1_mal=sha_mal,
                 ok_ritmo=bool(ok_r), ok_sinc=bool(ok_s), ok_senal=bool(ok_e),                          # RONDA 8
''', 1)

REPE = ('''            for t in r2["senales_ids"]:
''', '''            if not (r2.get("ok_ritmo") and r2.get("ok_sinc")):         # RONDA 8 (menor 1): la repetición, con guarda
                self.log(evento="PARA", motivo="la repetición de los ensayos con señal no pasa la guarda (ritmo o sincronía): "
                         "no se guarda ni se cuenta nada del lote; se aparta entero", lote=nom,
                         hz_mediana=r2.get("hz_mediana"), sinc_fallida=r2.get("sinc_fallida")); sys.exit(4)
            for t in r2["senales_ids"]:
''', 1)

EMPIEZA = ('''          n_conjunto=len(AC.conjunto(acta_["A"])))
''', '''          n_conjunto=len(AC.conjunto(acta_["A"])), conjunto_sha256=AC.sha_conjunto(acta_["A"]), generado=acta_.get("generado"))   # RONDA 8
''', 1)

CABECERA = ('''prueba sólo con --es-prueba; --prueba-senal-doble TRABAJO (sólo prueba) fuerza la señal en el lote y en la repetición.
"""''', '''prueba sólo con --es-prueba; --prueba-senal-doble TRABAJO (sólo prueba) fuerza la señal en el lote y en la repetición.

RONDA 8 (26/27-nov-2026, REVISION_RONDA7; runtime_humo/RONDA8.md): con un acta de D4 GENERADO, el bucle genera las listas,
los lotes y el conjunto con «lector_d4.py listas» desde el tar sellado (en <runtime>/../rt_D4_sellado, antes del primer
lote) y los lee de ahí; «--lotes D4» = todos los generados de esta máquina. La repetición de los ensayos con señal tiene
que pasar la guarda de ritmo y de sincronía (si no, PARA 4).
  python3 bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta ET --lotes D4 --acta ACTA --acta-sha SHA
"""''', 1)

RONDA8_BUCLE = (CONJ, GENERA, DEVUELVE, LEE_LOTE, OKS, REPE, EMPIEZA, CABECERA)
EXIGIDO_R8 = ("def genera_listas_d4(", "gen = genera_listas_d4(a, A, V, para)", "AC.fichero_lote(self.acta", "ok_ritmo=bool(ok_r)",
              'r2.get("ok_ritmo") and r2.get("ok_sinc")', "conjunto_sha256=AC.sha_conjunto(", "if not AC.generado(A):")

# ------------------------------------------------------------------------------------------------ cola_rt.sh
COLA_LISTA = ('''$B $NOMBRE $G/listas/$LISTA $DEST < /dev/null); RS=$?''', '''$B $NOMBRE $LISTA $DEST < /dev/null); RS=$?''', 2)
COLA_CORRE = ('''bash $B/corre_rt.sh $NOMBRE $CAND $G/listas/$LISTA $DEST''', '''bash $B/corre_rt.sh $NOMBRE $CAND $LISTA_RUTA $DEST''', 2)
COLA_CAB = ('''RT=${RT:-$A/rt_runtime}
''', '''RT=${RT:-$A/rt_runtime}
# RONDA 8: la ruta de la lista la da el acta (entorno_acta.py trabajo → LISTA_RUTA): rv_guiones/listas o rt_D4_sellado/listas
''', 1)
RONDA8_COLA = (COLA_LISTA, COLA_CORRE, COLA_CAB)
EXIGIDO_R8_COLA = ("$LISTA_RUTA $DEST", "$B $NOMBRE $LISTA $DEST < /dev/null")
