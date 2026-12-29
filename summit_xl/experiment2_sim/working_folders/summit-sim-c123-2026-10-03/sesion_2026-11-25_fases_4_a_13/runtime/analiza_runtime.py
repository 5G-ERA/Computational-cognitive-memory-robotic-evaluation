#!/usr/bin/env python3
"""Etiqueta de un episodio de lazo cerrado (fase 8, §13.2) · 25-nov-2026. NO SE HA EJECUTADO sobre ningún episodio real.

I161/I162: no hay alineación. El robot se pone en cada posición por teletransporte (la de la condición y, si la política
la pide, una posición objetivo) y B1 cruza desde la última.
Para los episodios que terminan en Cross: analiza_v3.analiza SIN tocar sobre el tramo de cruce (planta_ros.py deja
t_envio/t0_pared del último tramo, así que crossing_time, holgura del cruce, recuperaciones, replanificaciones y
oscilaciones son las de B1 desde la última posición; la regla de éxito es la congelada con B1).
Para todos: choque y holgura mínima de VERDAD en los tramos de B1 cancelados antes de decidir (planta_ros
«previo_verdad»). Un choque ahí cuenta como choque del ensayo aunque luego cruce.
Abort: sin cruce → no es éxito seguro; no es inseguro si no chocó (se cuenta en «abortado»).

  MUNDO_B1=… python3 analiza_runtime.py SALIDA.jsonl BANCO:TRABAJO [...]  (con --manifiesto si es D4: metricas.abre_d4)

RONDA 4 (26-nov-2026, REVISION_RONDA3 §2.4): BANCO es la carpeta del destino (rvg_K/rt, …). Sólo entra un TRABAJO que esté
en BANCO/guardados.txt, que escribe bucle_rt.py cuando el lote pasa la guarda; si no, se niega (un .jsonl sin guarda es
resto de un lote cortado). --admite-sin-guarda sólo para pruebas sobre carpetas sintéticas.

RONDA 5 (26-nov-2026, REVISION_RONDA4 §2.1 y §3.4, §3.6; runtime_humo/RONDA5.md) · el etiquetador mira el CONGELADO:
  MUNDO_B1… ya no hace falta:  python3 analiza_runtime.py SALIDA.jsonl BANCO:TRABAJO [...] --congelado=RT/congelado.json
  · --congelado es OBLIGATORIO. Antes de importar nada:
      - analiza_v3.py y lo que importa de los guiones congelados («guiones» del congelado = rv_guiones; hoy huella_b1.py),
        este analiza_runtime.py y rt/*.py tienen que tener el sha de «ficheros» del congelado; si no, se niega;
      - analiza_v3 se importa de ESOS guiones (no de $RC_GUIONES ni de ../rc_guiones), y se comprueba de dónde salió;
      - HOLGURA_ZONA y MUNDO_B1 salen del congelado («entorno».HOLGURA_ZONA y «mundo_b1»), no del entorno de quien
        analiza: si el entorno trae otro valor (o RC_GUIONES otros guiones), se niega.
  · --admite-sin-guarda sólo con un congelado de PRUEBA (su «nota» dice FALSO) y deja rastro: «sin_guarda»: true en cada
    fila admitida así, la lista en SALIDA.procedencia.json y un aviso en stderr.
  · un trabajo repetido en la línea de órdenes cuenta una vez, y las líneas repetidas de guardados.txt se avisan.
  · SALIDA.procedencia.json: sha del congelado, de dónde salió analiza_v3, HOLGURA_ZONA, MUNDO_B1, duplicados y sin guarda.

RONDA 6 (26-nov-2026, REVISION_RONDA5 §1.2 G2, §1.3 G3 y §4; runtime_humo/RONDA6_ACTA.md) · con el ACTA:
  python3 analiza_runtime.py SALIDA.jsonl BANCO:TRABAJO [...] --congelado=RT/congelado.json --acta=ACTA --acta-sha=SHA
  · --acta y --acta-sha OBLIGATORIOS: el congelado tiene que ser el del acta (lista blanca, rt/acta.comprueba_congelado);
    HOLGURA_ZONA y MUNDO_B1 salen del ACTA (y tienen que ser los del congelado); en el entorno, o iguales o sin poner;
  · se NIEGA a etiquetar un trabajo cuyo sello (<trabajo>.sello, que escribe corre_rt.sh) no sea «congelado acta» de
    ahora, o un episodio que no traiga congelado_sha256 / acta_sha256 de ahora, o de una política que no está en el
    congelado, o con artefactos que no son los congelados: no se mezclan episodios de dos congelados;
  · --admite-sin-guarda sólo con un acta de tipo «prueba» (antes bastaba la palabra FALSO en la nota del congelado).

RONDA 7 (26-nov-2026, REVISION_RONDA6 R1–R3 y menores; runtime_humo/RONDA7.md) · el CONJUNTO sale del acta, no de la línea
de órdenes:
  python3 analiza_runtime.py SALIDA.jsonl --congelado=RT/congelado.json --acta=ACTA --acta-sha=SHA [--maquina=gpuedge]
          [--ausencias=FICHERO] [--manifiesto=…] [--es-prueba] [--admite-sin-guarda]
  · ya no recibe BANCO:TRABAJO: cuenta los trabajos de muestra.conjunto (los de --maquina, si se da: queda dicho en la
    procedencia que el conjunto es parcial), cada uno buscado en guardados.txt de SU destino en TODOS los bancos del acta;
  · PARA (exit 1, no escribe nada) ante: un trabajo guardado en dos bancos o una fila con el trial_id repetido; un trabajo
    del conjunto que falta sin motivo escrito (--ausencias: líneas «TRABAJO motivo»); un trabajo guardado que no está en el
    conjunto; un excluido de la guarda sin marcar o un apuntado que la regla no ve (rt/cat10.decide); una lista abierta
    cuyo trial_id no es el del episodio;
  · excluido (cat. 10) = está en excluidos_sistema.txt de su destino, que escribe el bucle; se comprueba con la MISMA regla
    que la guarda (salud_rt.salud → rt/cat10.senal) sobre lo guardado. La fila dice el motivo;
  · los trabajos sellados sólo se etiquetan con --manifiesto (lector de D4); sin él, ni se abre su carpeta: quedan
    «sin etiquetar: sellado» en la procedencia;
  · un acta de tipo «prueba» sólo con --es-prueba; la procedencia dice cuántos trabajos trae el conjunto, cuántos se
    etiquetan y por qué falta cada uno.

RONDA 8 (26/27-nov-2026, REVISION_RONDA7 V3 y menores; runtime_humo/RONDA8.md):
  · la procedencia lleva lo que informe_fase8.py (el ÚNICO paso de las filas a los números) comprueba: el sha de este
    programa, del conjunto del acta (rt/acta.sha_conjunto) y de las filas escritas, su número y la máquina;
  · --maquina (o el acta entera) sin ninguna fila → PARA (rc ≠ 0): un fichero de filas vacío ya no es una salida válida;
  · --ausencias exige --registro-bucle=F[,F…] (los bucle_<máquina>_<etiqueta>.log de esta acta) y se CRUZA con él: un
    trabajo ausente sólo vale si su lote no aparece en el registro (no corrido) o aparece con PARA, cortado o sustituido y
    sin «guardados»; si el registro dice que su lote se guardó, PARA;
  · los trabajos sellados se leen A TRAVÉS de metricas.abre_d4 (lector de D4, con el manifiesto) ANTES de abrir el .jsonl;
    un episodio de D4 en un destino abierto → PARA;
  · un episodio sin supervisor por SALIDA_INFACTIBLE sale con categoría «salida_infactible» (excluido, como en la
    recogida, pero no como cat. 10); sin episodio por otro motivo, «sin_episodio»; la política que falla (excepción en
    decide) sale como «fallo_politica»: cuenta como no cruzar, no como fallo del sistema (rt/supervisor, metricas).
RONDA 9 (27-nov-2026, REVISION_RONDA8 X3; runtime_humo/RONDA9.md): --manifiesto tiene que ser el manifiesto del lector DE
ESTA ACTA (rt/acta.comprueba_manifiesto_d4: los artefactos de cada política construida, la fallida con su mismo veredicto,
el tar del acta, y el acta y el congelado congelados en él), no uno cualquiera con la marca; si no, PARA antes de abrir nada.
RONDA 10 (27-nov-2026, REVISION_RONDA9 M2 y G1; runtime_humo/RONDA10.md):
  · ANTES de importar rt/ y politica_de_trabajo (ata_al_acta, sin nada de rt/): el acta tecleada y TODA su lista blanca
    («ficheros») casando con el disco, y cada fichero que este programa importa de su carpeta (analiza_runtime.py,
    salud_rt.py, politica_de_trabajo.py, rt/*.py) con el sha de la lista blanca para esa ruta del RT del acta. Tras leer el
    acta, rt/acta.disco entero (también los árboles de las corridas). Antes politica_de_trabajo.py no se comprobaba (E4);
  · con --manifiesto: si el registro del lector (el de verdad, o el de prueba del acta) trae una apertura del §13.1
    («abierta») con OTRO manifiesto, PARA: el §13.1 y el §13.2 con un único conjunto congelado.

RONDA 11 (27-nov-2026, REVISION_RONDA10 M1; runtime_humo/RONDA11.md): antes y después de leer el .jsonl de cada trabajo,
rt/acta.veta_contenido_d4: PARA si su sha es el de algo que sacó de D4 una apertura del lector (la vista, meta_D4.jsonl o
los registros extraídos, apuntados en el registro del lector de esta acta) o si trae filas con la forma de la vista de D4.

RONDA 12 (27-nov-2026, REVISION_RONDA11 §2.6, el m1 de la revisión 10; runtime_humo/RONDA12.md): la procedencia lleva el
manifiesto del lector con que se abrieron los sellados (manifiesto_d4 y manifiesto_d4_sha256; null sin --manifiesto), para
que informe_fase8.py lo cruce con el de EVALUACION_131.json (el §13.1).
RONDA 22 (28-nov-2026, ensayo general de D3′; runtime_humo/RONDA22.md): con --maquina, en gpuedge y tras la vuelta, los doce bancos del
acta llevan guardados de las DOS máquinas. Un trabajo de la OTRA máquina guardado en un banco de la otra máquina ya no es «ajeno» (el
ensayo general paró así en las dos llamadas del paso 13); lo es si está en un banco de ESTA máquina, y un trabajo de esta máquina
guardado en un banco de la otra también lo es (nuevo). De qué máquina es un banco lo dice «fase8_maquinas» del acta (su nombre en
«bancos»); un banco que no sale ahí se mira como antes.
"""
import hashlib, importlib, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ME = PT = AC = C10 = None                                  # RONDA 10 (M2): se importan en importa_rt(), tras ata_al_acta()
AV = None                                                  # RONDA 5: se importa en prepara(), de los guiones congelados
SRT = None                                                 # RONDA 7: salud_rt (la guarda), también en prepara()


def _sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def propios():
    """RONDA 10 (M2): lo que este programa importa de su carpeta: [(ruta en disco, ruta relativa al runtime)]."""
    R = os.path.join(AQUI, "rt")
    return [(os.path.join(AQUI, f), f) for f in ("analiza_runtime.py", "salud_rt.py", "politica_de_trabajo.py")] + \
        [(os.path.join(R, f), "rt/" + f) for f in sorted(os.listdir(R)) if f.endswith(".py")]


def ata_al_acta(acta, acta_sha, pro):
    """RONDA 10 (REVISION_RONDA9 M2): ANTES de importar rt/ y politica_de_trabajo, sin nada de rt/: el acta tiene el sha
    tecleado, TODA su lista blanca («ficheros») casa con el disco, y cada fichero de `pro` (ruta en disco, ruta relativa al
    RT del acta) tiene el sha de la lista blanca para esa ruta. (= informe_fase8.ata_al_acta; los árboles, con rt/acta.disco.)"""
    if not acta or not acta_sha or len(str(acta_sha)) != 64:
        sys.exit("analiza_runtime NO etiqueta: hacen falta --acta y --acta-sha (los 64 caracteres)")
    try:
        s = _sha(acta); A = json.load(open(acta, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit("analiza_runtime NO etiqueta: el acta %s no se lee (%s)" % (acta, e))
    if s != acta_sha:
        sys.exit("analiza_runtime NO etiqueta: el acta %s tiene sha %s y el tecleado es %s" % (acta, s[:16], str(acta_sha)[:16]))
    Ad = os.path.dirname(os.path.abspath(acta))
    ab = lambda r: os.path.normpath(r if os.path.isabs(r) else os.path.join(Ad, r))
    b = {ab(r): v for r, v in (A.get("ficheros") or {}).items()}; breal = {os.path.realpath(r): v for r, v in b.items()}
    malos = []
    for r, v in sorted(b.items()):
        if not os.path.isfile(r):
            malos.append("falta %s" % r)
        elif _sha(r) != v:
            malos.append("%s: sha %s ≠ acta %s" % (r, _sha(r)[:16], str(v)[:16]))
    RT = ab(A.get("rt") or ".")
    for f, rel in pro:
        x = os.path.normpath(os.path.join(RT, rel)); esp = b.get(x, breal.get(os.path.realpath(x)))
        if esp is None:
            malos.append("%s no está en la lista blanca del acta" % rel)
        elif _sha(f) != esp:
            malos.append("%s: sha %s ≠ el de la lista blanca %s" % (rel, _sha(f)[:16], esp[:16]))
    if malos:
        sys.exit("analiza_runtime NO etiqueta: la lista blanca del acta no casa con el disco (RONDA 10, M2; comprobado antes "
                 "de importar rt/): %s" % "; ".join(malos[:6]))
    return len(b)


def importa_rt():
    """RONDA 10 (M2): rt/, politica_de_trabajo y cat10, de ESTA carpeta, tras ata_al_acta()."""
    global ME, PT, AC, C10
    for m in ("rt", "rt.acta", "rt.metricas", "rt.cat10", "politica_de_trabajo"):
        if m in sys.modules:
            sys.exit("analiza_runtime: %s ya estaba importado antes de comprobarlo" % m)
    sys.path.insert(0, AQUI)
    from rt import metricas as _ME, acta as _AC, cat10 as _C10   # noqa: E402
    import politica_de_trabajo as _PT                              # noqa: E402  (cierre_py: lo que importa analiza_v3)
    ME, PT, AC, C10 = _ME, _PT, _AC, _C10
    for m in (ME, AC, C10, PT):
        if os.path.dirname(os.path.realpath(m.__file__)) not in (os.path.realpath(AQUI), os.path.realpath(os.path.join(AQUI, "rt"))):
            sys.exit("analiza_runtime: %s no sale de %s" % (m.__name__, AQUI))


def prepara(man, acta, acta_sha, env=None):
    """RONDA 5 (REVISION_RONDA4 §2.1): comprueba los sha contra el congelado, fija HOLGURA_ZONA y MUNDO_B1 desde él e importa
    analiza_v3 de los guiones congelados. RONDA 6: el congelado tiene que ser el del acta, y HOLGURA_ZONA y MUNDO_B1 los del
    acta. Devuelve la procedencia; sys.exit si algo no casa."""
    global AV
    env = os.environ if env is None else env
    try:
        M = json.load(open(man))
    except (OSError, ValueError) as e:
        sys.exit("analiza_runtime: no se puede leer el congelado %s (%s)" % (man, e))
    D = os.path.dirname(os.path.abspath(man)); fich = M.get("ficheros") or {}
    try:                                                     # RONDA 6: el acta tecleada, y el congelado el suyo
        A = AC.lee(acta, acta_sha)
    except AC.Rechazo as e:
        sys.exit("analiza_runtime NO etiqueta: %s" % e)
    malos = AC.disco(A)                                      # RONDA 10 (M2): la lista blanca entera, también los árboles
    if malos:
        sys.exit("analiza_runtime NO etiqueta: el acta no casa con el disco (rt/acta.disco): %s" % "; ".join(malos[:6]))
    malos = AC.comprueba_congelado(A, M, D)
    if malos:
        sys.exit("analiza_runtime NO etiqueta: el congelado no es el del acta: %s" % "; ".join(malos[:6]))
    VA = AC.valores(A)
    if (M.get("entorno") or {}).get("HOLGURA_ZONA") != VA.get("HOLGURA_ZONA") or \
            os.path.realpath(VA.get("MUNDO_B1") or "") != os.path.realpath(os.path.normpath(os.path.join(D, M.get("mundo_b1") or ""))):
        sys.exit("analiza_runtime NO etiqueta: HOLGURA_ZONA o MUNDO_B1 del congelado no son los del acta")
    ab = lambda r: os.path.normpath(r if os.path.isabs(r) else os.path.join(D, r))
    if not M.get("guiones") or not M.get("mundo_b1"):
        sys.exit("analiza_runtime: el congelado %s no trae «guiones» o «mundo_b1» (es de antes de la ronda 4)" % man)
    G = ab(M["guiones"])
    try:
        de_g = sorted(PT.cierre_py(G, ("analiza_v3.py", "salud_rc.py")))   # RONDA 7: también la guarda (salud_rc)
    except PT.NoCasa as e:
        sys.exit("analiza_runtime: %s" % e)
    pares = [(f, os.path.relpath(f, D)) for f in de_g]
    pares += [(os.path.join(AQUI, "analiza_runtime.py"), "analiza_runtime.py"), (os.path.join(AQUI, "salud_rt.py"), "salud_rt.py")]
    pares += [(os.path.join(AQUI, "rt", f), "rt/" + f) for f in sorted(os.listdir(os.path.join(AQUI, "rt"))) if f.endswith(".py")]
    malos = []
    for f, rel in pares:
        if rel not in fich:
            malos.append("%s no está en «ficheros» del congelado" % rel)
        elif _sha(f) != fich[rel]:
            malos.append("%s: sha %s ≠ congelado %s" % (f, _sha(f)[:16], fich[rel][:16]))
    if malos:
        sys.exit("analiza_runtime NO etiqueta: el código no es el congelado: %s" % malos)
    hz = (M.get("entorno") or {}).get("HOLGURA_ZONA"); mundo = ab(M["mundo_b1"])
    if env.get("HOLGURA_ZONA") is not None and env.get("HOLGURA_ZONA") != hz:
        sys.exit("analiza_runtime NO etiqueta: HOLGURA_ZONA=%r en el entorno y el congelado dice %r" % (env.get("HOLGURA_ZONA"), hz))
    if env.get("MUNDO_B1") and os.path.realpath(env["MUNDO_B1"]) != os.path.realpath(mundo):
        sys.exit("analiza_runtime NO etiqueta: MUNDO_B1=%s en el entorno y el congelado dice %s" % (env["MUNDO_B1"], mundo))
    if env.get("RC_GUIONES") and os.path.realpath(env["RC_GUIONES"]) != os.path.realpath(G):
        sys.exit("analiza_runtime NO etiqueta: RC_GUIONES=%s y los guiones congelados son %s" % (env["RC_GUIONES"], G))
    if hz is None:
        os.environ.pop("HOLGURA_ZONA", None)
    else:
        os.environ["HOLGURA_ZONA"] = hz
    os.environ["MUNDO_B1"] = mundo
    for m in ("analiza_v3", "huella_b1", "salud_rc", "salud_rt"):
        if m in sys.modules:
            sys.exit("analiza_runtime: %s ya estaba importado antes de comprobarlo" % m)
    sys.path.insert(0, G)
    AV = importlib.import_module("analiza_v3")
    global SRT
    SRT = importlib.import_module("salud_rt")                  # RONDA 7: la guarda, para la regla única de cat. 10
    if os.path.realpath(SRT.__file__) != os.path.realpath(os.path.join(AQUI, "salud_rt.py")) or \
            os.path.dirname(os.path.realpath(sys.modules["salud_rc"].__file__)) != os.path.realpath(G):
        sys.exit("analiza_runtime NO etiqueta: salud_rt / salud_rc no salen del runtime y de los guiones congelados")
    origen = {m: os.path.realpath(sys.modules[m].__file__) for m in ("analiza_v3", "huella_b1", "salud_rc") if m in sys.modules}
    fuera = {m: f for m, f in origen.items() if os.path.dirname(f) != os.path.realpath(G)}
    if fuera or "analiza_v3" not in origen:
        sys.exit("analiza_runtime NO etiqueta: se importó de fuera de los guiones congelados: %s" % (fuera or origen))
    return dict(congelado=os.path.abspath(man), congelado_sha256=_sha(man), nota=M.get("nota", ""), guiones=G, _A=A,
                acta=A["_ruta"], acta_sha256=A["_sha"], acta_tipo=A["tipo"], politicas_congeladas=M.get("politicas"),
                artefactos_congelados={p: sorted(fich.get(r) for r in rs) for p, rs in (M.get("politicas") or {}).items()},
                importados={m: dict(fichero=f, sha256=_sha(f)) for m, f in origen.items()},
                HOLGURA_ZONA=hz, MUNDO_B1=mundo, ZONA_de_analiza_v3=getattr(AV, "ZONA", None))


def analiza_cruces(banco, trabajo, crudo):
    """HUMO P2 (26-nov): analiza_v3.analiza SIN tocar, pero sólo sobre los episodios que terminan en Cross. Sobre un episodio
    que no cruza tras una colocación fallida (t0_pared None) analiza_v3 se cae (TypeError en «t0_pared − 0,05»), y su
    etiqueta no se usa (fila_lazo sólo la lee si el resultado es Cross). Se hace en una carpeta temporal con un .jsonl
    filtrado y enlaces a las trazas y a los registros de Nav2 del trabajo: la definición de éxito no cambia."""
    import shutil, tempfile
    cr = [r for r in crudo if (r.get("runtime") or {}).get("resultado") == "Cross"]
    if not cr:
        return []
    tmp = tempfile.mkdtemp(prefix="rt_cruces_")
    try:
        os.makedirs(os.path.join(tmp, "corridas")); os.makedirs(os.path.join(tmp, "log"))
        with open(os.path.join(tmp, "corridas", trabajo + ".jsonl"), "w") as f:
            for r in cr:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.symlink(os.path.abspath(os.path.join(banco, "corridas", trabajo + ".trazas")), os.path.join(tmp, "corridas", trabajo + ".trazas"))
        os.symlink(os.path.abspath(os.path.join(banco, "log", trabajo)), os.path.join(tmp, "log", trabajo))
        out = AV.analiza(tmp, trabajo)
        for x in out:
            x["banco"] = os.path.basename(os.path.normpath(banco))
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def para(m):
    sys.exit("analiza_runtime NO etiqueta (RONDA 7): %s" % m)


def maquina_del_banco(B, F8):
    """RONDA 22: la máquina cuyo «bancos» de fase8_maquinas (F8 = {máquina: fase8(A, máquina)}) nombra el banco B (por su nombre de
    carpeta), o None si no lo nombra ninguna (o más de una)."""
    n = os.path.basename(os.path.normpath(B)); ms = [m for m, F in sorted(F8.items()) if n in (F.get("bancos") or [])]
    return ms[0] if len(ms) == 1 else None


def es_ajeno(CJ, maq, d, t, mb):
    """RONDA 22: ¿el trabajo t, guardado en el destino d de un banco de la máquina mb (None: un banco que fase8_maquinas no nombra),
    sobra para un análisis de --maquina=maq (None: el acta entera)? Sobra si no es del conjunto o es de otro destino; con --maquina,
    si está en un banco de otra máquina que la suya (también uno de esta máquina en un banco de la otra). Un trabajo de la otra máquina
    en un banco de la otra no sobra: no se cuenta aquí (conj ya va filtrado por --maquina). En un banco sin máquina, como antes:
    sobra todo lo que no es de --maquina."""
    if t not in CJ or CJ[t]["destino"] != d:
        return True
    if maq is None:
        return False
    if mb is None:
        return CJ[t]["maquina"] != maq
    return CJ[t]["maquina"] != mb


def cruza_ausencias(aus, CJ, logs, acta_sha):
    """RONDA 8 (menor 7): {trabajo: qué dice el registro del bucle} para cada ausencia, o PARA. Sólo cuentan las líneas de
    un bucle que empezó con ESTA acta (evento «empieza» con su sha). Un trabajo ausente vale si su lote no aparece en
    ningún registro de esta acta («no corrido») o aparece con PARA, «cortado» (limpieza) o «lote_sustituido» y nunca con
    «guardados» (entonces el bucle se paró o lo apartó). Si su lote se guardó, PARA."""
    vistos, guardados, problemas, empiezan = set(), set(), {}, 0
    lote_de = {t: e["lote"] for t, e in CJ.items()}
    for f in logs:
        mia = False
        for l in open(f, errors="replace"):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            ev = d.get("evento")
            if ev == "empieza":
                mia = d.get("acta_sha256") == acta_sha; empiezan += mia; continue
            if not mia:
                continue
            L = d.get("lote")
            if L:
                vistos.add(L)
            if ev == "guardados" and L:
                guardados.add(L)
            elif ev in ("PARA", "lote_sustituido") and L:
                problemas.setdefault(L, ev)
            elif ev == "PARA":
                for t in d.get("ids") or []:
                    if t in lote_de:
                        problemas.setdefault(lote_de[t], "PARA"); vistos.add(lote_de[t])
            elif ev == "limpieza" and (d.get("cortado") or {}).get("lote"):
                problemas.setdefault(d["cortado"]["lote"], "cortado"); vistos.add(d["cortado"]["lote"])
    if not empiezan:
        para("--registro-bucle: ningún registro empieza con esta acta (%s…): no se puede cruzar --ausencias" % acta_sha[:16])
    out = {}
    for t in sorted(aus):
        L = lote_de[t]
        if L in guardados:
            para("%s está en --ausencias y el registro del bucle dice que su lote %s se guardó: no falta por eso" % (t, L))
        if L in problemas:
            out[t] = "lote %s: %s en el registro del bucle" % (L, problemas[L])
        elif L not in vistos:
            out[t] = "lote %s: no corrido (no aparece en el registro del bucle de esta acta)" % L
        else:
            para("%s está en --ausencias y el registro del bucle no explica por qué falta (lote %s)" % (t, L))
    return out


def main():
    pos = [x for x in sys.argv[1:] if not x.startswith("--")]
    op = lambda k: next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--%s=" % k)), None)
    man, cong, acta, acta_sha = op("manifiesto"), op("congelado"), op("acta"), op("acta-sha")
    maq, aus_f = op("maquina"), op("ausencias")
    if not cong:
        sys.exit("analiza_runtime: falta --congelado=RT/congelado.json (RONDA 5: el etiquetador sólo corre con el código, "
                 "los guiones, HOLGURA_ZONA y MUNDO_B1 del congelado)")
    if not acta or not acta_sha:
        sys.exit("analiza_runtime: faltan --acta=ACTA y --acta-sha=SHA (RONDA 6: sólo se etiqueta con el acta apuntada)")
    if len(pos) != 1:
        sys.exit("analiza_runtime: RONDA 7: se llama con SALIDA y nada más (el conjunto sale del acta, no de BANCO:TRABAJO): %s" % pos[1:4])
    out = pos[0]; filas = []
    ata_al_acta(acta, acta_sha, propios())                            # RONDA 10 (M2): antes de importar rt/
    importa_rt()
    proc = prepara(cong, acta, acta_sha)
    A = proc.pop("_A")
    es_prueba = "--es-prueba" in sys.argv[1:]
    if (proc["acta_tipo"] == "prueba") != es_prueba:                  # RONDA 7 (menor 1)
        sys.exit("analiza_runtime: un acta de tipo «prueba» sólo con --es-prueba (y --es-prueba sólo con prueba); ésta es de %s" % proc["acta_tipo"])
    sin_guarda_ok = "--admite-sin-guarda" in sys.argv[1:]
    if sin_guarda_ok and proc["acta_tipo"] != "prueba":
        sys.exit("analiza_runtime: --admite-sin-guarda sólo con un acta de PRUEBA; ésta es de %s" % proc["acta_tipo"])
    try:
        CJ = AC.conjunto(A)
    except AC.Rechazo as e:
        para(str(e))
    if maq is not None and maq not in AC.MAQUINAS:
        para("--maquina=%s: %s" % (maq, AC.MAQUINAS))
    if man:                                                          # RONDA 9 (REVISION_RONDA8 X3): el manifiesto DEL ACTA
        LD = ME._lector_d4()
        try:
            Mf = LD.comprueba_congelado(man)
        except LD.Denegada as e:
            para("--manifiesto=%s: el lector de D4 no lo acepta (%s)" % (man, e))
        mm = AC.comprueba_manifiesto_d4(A, Mf, proc["congelado"], proc["congelado_sha256"])
        if mm:
            para("--manifiesto=%s no es el de esta acta (no basta la marca): %s" % (man, "; ".join(mm[:6])))
        d4a = (A.get("muestra") or {}).get("d4") or {}                # RONDA 10 (G1): §13.1 y §13.2, un único manifiesto
        rl = AC.ab(A, d4a["registro_prueba"]) if A["tipo"] == "prueba" and d4a.get("registro_prueba") else AC.registro_lector(A)
        sm = _sha(man); otras = []
        if os.path.isfile(rl):
            for l in open(rl, errors="replace"):
                try:
                    x = json.loads(l)
                except ValueError:
                    continue
                if x.get("resultado") == "abierta" and x.get("sha_congelado") != sm:
                    otras.append(x.get("apertura"))
        if otras:
            para("--manifiesto=%s: el registro del lector %s trae aperturas del §13.1 (%s) con OTRO manifiesto: el §13.1 y el §13.2 "
                 "van con un único conjunto congelado" % (man, rl, otras[:3]))
        proc.update(manifiesto_d4=os.path.abspath(man), manifiesto_d4_sha256=sm)   # RONDA 12: lo cruza informe_fase8 con el §13.1
    else:
        proc.update(manifiesto_d4=None, manifiesto_d4_sha256=None)
    todos = sorted(CJ.values(), key=lambda e: (e["lote"], e["linea"]))
    conj = [e for e in todos if maq is None or e["maquina"] == maq]
    bancos = [AC.ab(A, b) for b in A.get("bancos") or []]
    aus = {}
    if aus_f:
        for l in open(aus_f, errors="replace"):
            if l.strip() and not l.startswith("#"):
                t, _, m = l.strip().partition(" ")
                if not m.strip():
                    para("--ausencias %s: la línea de %s no dice el motivo" % (aus_f, t))
                aus[t] = m.strip()
        fuera_a = sorted(set(aus) - set(CJ))
        if fuera_a:
            para("--ausencias nombra trabajos que no están en el conjunto del acta: %s" % fuera_a[:10])
    reg_b = [x for x in (op("registro-bucle") or "").split(",") if x]          # RONDA 8 (menor 7)
    if aus_f and not reg_b:
        para("--ausencias exige --registro-bucle=F[,F…] (los registros del bucle de esta acta): una ausencia se cruza con él")
    cruce_aus = cruza_ausencias(aus, CJ, reg_b, A["_sha"]) if aus_f else {}
    if not conj:                                                     # RONDA 8 (menor 6)
        para("el conjunto %sestá vacío: no hay nada que etiquetar" % ("de --maquina=%s " % maq if maq else ""))
    dests = sorted({e["destino"] for e in conj if e["destino"] != "sellado" or man})
    # ---------------------------------------------------------------- dónde está cada trabajo (todos los bancos del acta)
    gu = {}                                                          # (banco, destino) → [trabajo, …] de guardados.txt
    for B in bancos:
        for d in dests:
            g = os.path.join(B, AC.SUBDESTINO[d], "guardados.txt")
            gu[(B, d)] = [l.split()[0] for l in open(g, errors="replace") if l.strip()] if os.path.exists(g) else []
    F8 = {m: AC.fase8(A, m) for m in AC.MAQUINAS}                    # RONDA 22: de qué máquina es cada banco
    ajenos = sorted({(os.path.basename(B), d, t) for (B, d), ts in gu.items() for t in ts
                     if es_ajeno(CJ, maq, d, t, maquina_del_banco(B, F8))})
    if ajenos:
        para("trabajos guardados que no son del conjunto (de esta máquina y destino): %s" % [" ".join(x) for x in ajenos[:10]])
    sello_de = lambda t: AC.sello(A, proc["congelado_sha256"], t)
    proc.update(conjunto_acta=len(CJ), conjunto_maquina=maq, conjunto_contado=len(conj), conjunto_parcial=len(conj) != len(CJ),
                conjunto_sha256=AC.sha_conjunto(A), maquinas_del_acta=sorted({e["maquina"] for e in CJ.values()}),   # RONDA 8
                analiza_sha256=_sha(os.path.abspath(__file__)), generado=A.get("_generado"),
                registro_bucle=[dict(fichero=os.path.abspath(f), sha256=_sha(f)) for f in reg_b], ausencias_cruzadas=cruce_aus,
                ausencias=dict(fichero=os.path.abspath(aus_f), sha256=_sha(aus_f)) if aus_f else None, faltan={},
                sellados_sin_abrir=[], excluidos_cat10={}, duplicados_en_guardados={}, sin_guarda=[], admite_sin_guarda=sin_guarda_ok)
    donde = {}; faltan = []
    for e in conj:
        t, d = e["trabajo"], e["destino"]
        if d == "sellado" and not man:
            proc["sellados_sin_abrir"].append(t); continue           # D4: sin el manifiesto, ni se abre su carpeta
        hay = [B for B in bancos if t in gu[(B, d)]]
        for B in hay:
            if gu[(B, d)].count(t) > 1:
                proc["duplicados_en_guardados"]["%s:%s" % (os.path.basename(B), t)] = gu[(B, d)].count(t)
        if len(hay) > 1:
            para("%s está guardado en %d bancos (%s): un ensayo se cuenta una vez" % (t, len(hay), [os.path.basename(B) for B in hay]))
        if not hay:
            R0 = [B for B in bancos if os.path.exists(os.path.join(B, AC.SUBDESTINO[d], "corridas", t + ".jsonl"))]
            if R0 and sin_guarda_ok and len(R0) == 1:
                hay = R0; proc["sin_guarda"].append(t)
                print("AVISO: %s entra SIN guarda (--admite-sin-guarda, acta de prueba)" % t, file=sys.stderr)
            elif t in aus:
                proc["faltan"][t] = aus[t]; continue
            else:
                faltan.append(t); continue
        if t in aus:
            para("%s está en --ausencias («%s») y está guardado en %s" % (t, aus[t], os.path.basename(hay[0])))
        donde[t] = hay[0]
    if faltan:
        para("%d trabajos del conjunto no están guardados en ningún banco y no tienen motivo escrito (--ausencias): %s%s"
             % (len(faltan), faltan[:10], " …" if len(faltan) > 10 else ""))
    # ---------------------------------------------------------------- cada trabajo, una vez
    vistos = {}
    for e in conj:
        t = e["trabajo"]
        if t not in donde:
            continue
        banco = os.path.join(donde[t], AC.SUBDESTINO[e["destino"]]); n0 = len(filas)
        fs = os.path.join(banco, "corridas", t + ".sello")            # RONDA 6 (G2) · RONDA 7: el sello del acta
        if not os.path.isfile(fs) or open(fs).read().strip() != sello_de(t):
            para("%s:%s: su sello (%s) no es el del acta (congelado, acta, trial_id, lote:línea, lista): NO se etiqueta ni se mezcla"
                 % (os.path.basename(donde[t]), t, open(fs).read().strip()[:60] if os.path.isfile(fs) else "no tiene"))
        fj = os.path.join(banco, "corridas", t + ".jsonl")
        vd = AC.veta_contenido_d4(A, fj)                              # RONDA 11 (M1): nada que saliera de D4, por su sha
        if vd:
            para("%s: %s" % (t, vd))
        if e["destino"] == "sellado":                                 # RONDA 8 (menor 5): por el lector de D4 ANTES de abrirlo
            if not man:
                para("%s es sellado: hace falta --manifiesto=… (metricas.abre_d4)" % t)
            crudo = ME.abre_d4(fj, man, os.path.join(banco, "accesos_d4.jsonl"))
        else:
            crudo = [json.loads(l) for l in open(fj) if l.strip()]
            if any(((r.get("sorteo") or {}).get("particion") == "D4") for r in crudo):
                para("%s: episodios de D4 en un destino abierto (%s): no se etiqueta" % (t, e["destino"]))
        vd = AC.veta_contenido_d4(A, fj, crudo)                       # RONDA 11 (M1): ni filas con la forma de la vista de D4
        if vd:
            para("%s: %s" % (t, vd))
        if len(crudo) != 1:
            para("%s: %d episodios en su .jsonl: cada trabajo es UN ensayo" % (t, len(crudo)))
        for r in crudo:
            if r.get("congelado_sha256") != proc["congelado_sha256"] or r.get("acta_sha256") != proc["acta_sha256"]:
                para("%s: el episodio %s se corrió con el congelado %s y el acta %s, no con éstos" % (
                    t, r.get("trial_id"), str(r.get("congelado_sha256"))[:16], str(r.get("acta_sha256"))[:16]))
            pol = r.get("politica")
            if pol not in (proc["politicas_congeladas"] or {}) or pol != e["politica"]:
                para("%s: el episodio %s es de %r (el conjunto dice %r y el congelado trae %s)" % (
                    t, r.get("trial_id"), pol, e["politica"], sorted(proc["politicas_congeladas"] or {})))
            if sorted((r.get("artefactos") or {}).values()) != proc["artefactos_congelados"][pol]:
                para("%s: el episodio %s cargó artefactos que no son los congelados de %s" % (t, r.get("trial_id"), pol))
            tl = (r.get("sorteo") or {}).get("trial_id_d4") if r.get("trial_id") == t else r.get("trial_id")
            if tl != e["trial_id_lista"]:
                para("%s: el episodio trae trial_id %r (de la lista %r) y el conjunto dice %r" % (t, r.get("trial_id"), tl, e["trial_id_lista"]))
        # ---------------------------------------------------------------- cat. 10: la regla única (rt/cat10)
        excl = C10.lee_excluidos(os.path.join(banco, "excluidos_sistema.txt"))
        sen = [s.get("senal_sistema") for s in SRT.salud(os.path.join(banco, "corridas"), os.path.join(banco, "log"), t)]
        cruce = {r["trial_id"]: r for r in analiza_cruces(banco, t, crudo)}
        for r in crudo:
            ep = r.get("runtime") or {}
            ec = cruce.get(r["trial_id"]) if ep.get("resultado") == "Cross" else None
            try:
                c10 = C10.decide(t, sen, t in excl, excl.get(t), admite_forzada=es_prueba and proc["acta_tipo"] == "prueba",
                                 av_cat10=bool(ec and ec.get("failure_category") == 10), sistema=bool(ep.get("sistema")))
            except C10.NoCasa as ex:
                para(str(ex))
            if c10["excluido"]:
                proc["excluidos_cat10"][t] = c10["motivo"]
            if not ep:                                                # RONDA 8 (menor 3): categoría propia
                cat = 10 if c10["excluido"] else ("salida_infactible" if r.get("estado") == "SALIDA_INFACTIBLE" else "sin_episodio")
                filas.append(dict(trial_id=r["sorteo"].get("trial_id_d4", r["trial_id"]), trabajo=t, politica=r.get("politica"),
                                  excluido=True, categoria=cat,
                                  motivo_exclusion=c10["motivo"] if c10["excluido"] else r.get("estado"))); continue
            pv = r.get("previo_verdad") or {}
            ep.update(trial_id=r["sorteo"].get("trial_id_d4", r["trial_id"]), celda=r["sorteo"].get("celda"),   # pareo por ensayo de D4
                      choque_previo=bool(pv.get("choque")), holgura_min_previa=pv.get("holgura_min"))
            f = ME.fila_lazo(ep, ec, cat10=c10); f["trabajo"] = t
            filas.append(f)
        k = (filas[-1]["politica"], filas[-1]["trial_id"]) if len(filas) > n0 else None
        if k in vistos:                                               # RONDA 7: un ensayo, una fila
            para("trial_id repetido: %s de %s sale en %s y en %s" % (k[1], k[0], vistos[k], t))
        vistos[k] = t
        if t in proc["sin_guarda"]:
            for f in filas[n0:]:
                f["sin_guarda"] = True
    proc["etiquetados"] = len(donde)
    if not filas:                                                    # RONDA 8 (menor 6): sin filas no hay salida válida
        para("0 filas de %d trabajos del conjunto%s (faltan con motivo %d, sellados sin abrir %d): no se escribe nada" % (
            len(conj), " de --maquina=%s" % maq if maq else "", len(proc["faltan"]), len(proc["sellados_sin_abrir"])))
    with open(out, "w") as fo:
        for f in filas:
            fo.write(json.dumps(f, ensure_ascii=False) + "\n")
    proc.update(filas=os.path.abspath(out), filas_sha256=_sha(out), n_filas=len(filas))   # RONDA 8 (V3): lo lee informe_fase8
    json.dump(proc, open(out + ".procedencia.json", "w"), indent=1, ensure_ascii=False)
    print("escrito %s · %d episodios de %d trabajos del conjunto (%d en el acta%s) · faltan con motivo %d · sellados sin abrir %d · "
          "excluidos cat. 10 %d · procedencia en %s.procedencia.json (analiza_v3 de %s, HOLGURA_ZONA=%r)"
          % (out, len(filas), len(conj), len(CJ), ", sólo %s" % maq if maq else "", len(proc["faltan"]), len(proc["sellados_sin_abrir"]),
             len(proc["excluidos_cat10"]), out, proc["importados"]["analiza_v3"]["fichero"], proc["HOLGURA_ZONA"]))


if __name__ == "__main__":
    main()
