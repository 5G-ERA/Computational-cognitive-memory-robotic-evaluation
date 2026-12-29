#!/usr/bin/env python3
"""¿De dónde sale cada artefacto? · RONDA 5, 26-nov-2026 (REVISION_RONDA4 §1.1 G-A y §1.4 G-D; runtime_humo/RONDA5.md).

Una sola regla, que usan congela.py, politica_de_trabajo.py, rt/carga.py y prueba_carga.py (para que no diverjan, como
rt/falsas.py). No abre nada más que lo que nombra; no llama a ningún modelo ni ejecuta código de llm/.

C2/C3 · corrida(ruta_politica): la política tiene que salir de una corrida REAL de llm/corre_llm.py, y eso se lee de los
ficheros que corre_llm.py deja en la MISMA carpeta (no se cambia nada de llm/):
  · E0 (n = 5): junto a politica_consenso_<C>.json, corrida.json, validacion.json y llamada_<k>.txt de cada llamada
    válida;
  · E1 (n = 10, escalera.py llm): junto a la política, tanda_1/ y tanda_2/, cada una con esos mismos ficheros de su
    corrida (la llamada k de la tanda 2 es la k + 5 de la política, como en escalera.consenso_conjunto).
  Por cada corrida se exige:
    - corrida.json: cond = la de la política, modo = «real» (NO «seco» ni «prueba»), «autorizacion» con ruta y sha256
      (corre_llm.py sólo la escribe en modo real), sin «respuestas_sinteticas» (sólo la escribe en modo seco), en_curso
      falso; y ni corrida.json ni validacion.json marcados como falsos (rt/falsas.py);
    - validacion.json: cond = la de la política; «validas» = las k con codigo OK de «resultados»; el texto_sha256 de cada
      una = el sha256 de su llamada_<k>.txt, que tiene que estar;
    - las llamadas válidas de la política («llamadas_validas») = las válidas de las corridas (E1: tanda 2 con +5);
    - un solo llm_comun_sha256 en todas las validacion.json.
  Devuelve los ficheros que tienen que entrar en «ficheros» del congelado (corrida.json, validacion.json, llamada_k.txt).

C2.5 · c25(ruta_joblib): el C2.5 bueno es el de la recogida v2 (construccion/c25/congelado_E0/, sha 2a7d854c…f5fd,
umbral 0,72; C25_V2.md). Se exige C25_CONGELADO.json al lado, con congelado.sha256 = el sha del joblib, y se niega
EXPLÍCITAMENTE el del 25-nov (recogida v1 retirada por el sesgo de láser, sha b849b6de…, umbral 0,85). Devuelve sha,
umbral y registros_entrenamiento (fichero, sha256, n, exitos; los ids no) del manifiesto.
"""
import hashlib, json, os, re

from . import falsas as FA

C25_RETIRADOS = {
    "b849b6de0cf25be5a6daf73240235ef59effd0cb96e195b451ee4bbcdfce6703":
        "C2.5 del 25-nov (umbral 0,85; en el Mac, c25/RETIRADO_recogida_v1_congelado_real/): de la recogida v1, retirada por "
        "el sesgo de láser (I165). NO vale",
}
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class Rechazo(Exception):
    pass


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _json(ruta, que):
    if not os.path.isfile(ruta):
        raise Rechazo("falta %s junto a la política (%s)" % (ruta, que))
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except ValueError as e:
        raise Rechazo("%s no se puede leer como JSON (%s)" % (ruta, e))


def una_corrida(T, cond, desplaza=0):
    """(válidas de la política que da esta corrida, ficheros, llm_comun_sha256, resumen). T = carpeta de la corrida."""
    cj, vj = os.path.join(T, "corrida.json"), os.path.join(T, "validacion.json")
    C = _json(cj, "la escribe corre_llm.py llama"); V = _json(vj, "la escribe corre_llm.py valida")
    for f in (cj, vj):
        m = FA.marca(f)
        if m:
            raise Rechazo("%s marcado como FALSO o sintético: %s" % (f, m))
    if C.get("cond") != cond or V.get("cond") != cond:
        raise Rechazo("%s: cond %r / %r y la política es %s" % (T, C.get("cond"), V.get("cond"), cond))
    if C.get("modo") != "real":
        raise Rechazo("%s: corrida en modo %r, no «real» (una corrida seca o de prueba de corre_llm.py no es una política "
                      "de verdad)" % (cj, C.get("modo")))
    au = C.get("autorizacion")
    if not (isinstance(au, dict) and au.get("ruta") and HEX64.match(str(au.get("sha256") or ""))):
        raise Rechazo("%s: modo real sin «autorizacion» con ruta y sha256 (corre_llm.py la exige y la apunta en modo real)" % cj)
    if "respuestas_sinteticas" in C:
        raise Rechazo("%s: trae «respuestas_sinteticas» (sólo las pone corre_llm.py en modo seco)" % cj)
    if C.get("en_curso") is not False:
        raise Rechazo("%s: en_curso = %r (corrida sin terminar)" % (cj, C.get("en_curso")))
    ok = [r for r in V.get("resultados") or [] if r.get("codigo") == "OK"]
    if sorted(int(r["k"]) for r in ok) != sorted(int(k) for k in V.get("validas") or []):
        raise Rechazo("%s: «validas» %s no son las k con codigo OK de «resultados» %s" % (vj, V.get("validas"), [r["k"] for r in ok]))
    fich = [cj, vj]
    for r in ok:
        f = os.path.join(T, "llamada_%d.txt" % int(r["k"]))
        if not os.path.isfile(f):
            raise Rechazo("falta %s (llamada válida %s de validacion.json)" % (f, r["k"]))
        if sha(f) != r.get("texto_sha256"):
            raise Rechazo("%s: sha256 %s ≠ texto_sha256 de validacion.json %s" % (f, sha(f)[:16], str(r.get("texto_sha256"))[:16]))
        fich.append(f)
    ll = V.get("llm_comun_sha256")
    if not HEX64.match(str(ll or "")):
        raise Rechazo("%s sin llm_comun_sha256" % vj)
    res = dict(carpeta=T, modo=C["modo"], autorizacion_sha256=au["sha256"], corrida_json_sha256=sha(cj),
               validacion_json_sha256=sha(vj), validas=sorted(int(r["k"]) for r in ok))
    return [int(r["k"]) + desplaza for r in ok], fich, ll, res


def corrida(ruta_politica):
    """G-A: comprueba que la política C2/C3 sale de una corrida REAL (ver arriba). Devuelve
    dict(cond, n, ficheros=[rutas], llm_comun_sha256, corridas=[resumen…]); si no, Rechazo."""
    d = _json(ruta_politica, "política")
    cond, n = d.get("cond"), d.get("n")
    if cond not in ("C2", "C3"):
        raise Rechazo("%s: cond %r (se esperaba C2 o C3)" % (ruta_politica, cond))
    P = os.path.dirname(os.path.abspath(ruta_politica))
    if n == 5:
        tandas = [(P, 0)]
    elif n == 10:
        tandas = [(os.path.join(P, "tanda_1"), 0), (os.path.join(P, "tanda_2"), 5)]
        for T, _ in tandas:
            if not os.path.isdir(T):
                raise Rechazo("%s: política E1 (n = 10) y falta %s (las dos corridas de escalera.py van al lado, en tanda_1/ "
                              "y tanda_2/)" % (ruta_politica, T))
    else:
        raise Rechazo("%s: n = %r; sólo se conocen E0 (5) y E1 (10)" % (ruta_politica, n))
    validas, fich, lls, res = [], [], set(), []
    for T, des in tandas:
        v, f, ll, r = una_corrida(T, cond, des)
        validas += v; fich += f; lls.add(ll); res.append(r)
    pol = sorted(int(k) for k in d.get("llamadas_validas") or [])
    if pol != sorted(validas):
        raise Rechazo("%s: llamadas_validas %s ≠ las válidas de su corrida %s" % (ruta_politica, pol, sorted(validas)))
    if len(lls) != 1:
        raise Rechazo("%s: las corridas dicen llm_comun distintos %s" % (ruta_politica, sorted(x[:16] for x in lls)))
    return dict(cond=cond, n=n, ficheros=fich, llm_comun_sha256=lls.pop(), corridas=res)


# ------------------------------------------------------------------ RONDA 6 (26-nov-2026, REVISION_RONDA5 §1.1 G1 y §4)
# La política tiene que SALIR de ESAS llamadas: se rehace el consenso desde los llamada_k.txt de su corrida con la MISMA
# clase de llm_comun (ConsensoC2/ConsensoC3, como corre_llm.py consenso y escalera.consenso_conjunto) y la preparación
# que vio el modelo, sin modelo y sin red, y el texto tiene que dar el MISMO sha que el fichero de la política. Además, la
# carpeta entera de la corrida se ata por su árbol (arbol()), y la corrida a su preparación, su configuración y su modelo.
ESCALON_E1 = "E1 · dos tandas, %d de %d (arreglos/SI_ALGO_NO_SALE.md §1)"   # el texto que escalera.py pone en la C2 E1


def arbol(carpeta):
    """sha256 del árbol ENTERO de una carpeta: líneas «ruta_relativa<TAB>sha256» ordenadas, sin __pycache__ ni .pyc. Un
    fichero de más, de menos, renombrado o cambiado cambia el árbol. No sigue enlaces de carpeta."""
    lin = []
    for raiz, dirs, fs in os.walk(carpeta):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(fs):
            if f.endswith(".pyc"):
                continue
            r = os.path.join(raiz, f)
            lin.append("%s\t%s" % (os.path.relpath(r, carpeta), sha(r) if os.path.isfile(r) else "NO_ES_FICHERO"))
    lin.sort()
    return dict(sha256=hashlib.sha256(("\n".join(lin) + "\n").encode("utf-8")).hexdigest(), n=len(lin))


def _tandas(ruta_politica, n):
    P = os.path.dirname(os.path.abspath(ruta_politica))
    return [(P, 0)] if n == 5 else [(os.path.join(P, "tanda_1"), 0), (os.path.join(P, "tanda_2"), 5)]


def _objs(L, T, desplaza):
    V = _json(os.path.join(T, "validacion.json"), "la escribe corre_llm.py valida")
    out = {}
    for r in V.get("resultados") or []:
        if r.get("codigo") == "OK":
            f = os.path.join(T, "llamada_%d.txt" % int(r["k"]))
            if not os.path.isfile(f) or sha(f) != r.get("texto_sha256"):
                raise Rechazo("%s cambió tras validar (o falta)" % f)
            out[int(r["k"]) + desplaza] = L.parsea(open(f, encoding="utf-8").read())[0]
    return out


def recalcula(ruta_politica, prep, ccm=None):
    """El consenso rehecho desde los llamada_k.txt (E0: la carpeta de la política; E1: tanda_1/ y tanda_2/) con la caja
    probada de la preparación (C2) o la rejilla del mapa de conceptos (C3). Devuelve dict(sha256, igual, politica_sha256).
    No llama a ningún modelo: sólo parsea textos y cuenta votos con llm_comun."""
    import sys                                                        # llm_comun es Python puro (sin numpy), como en rt/politicas
    LLM_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "llm"))
    if LLM_DIR not in sys.path:
        sys.path.insert(0, LLM_DIR)
    import llm_comun as L
    d = _json(ruta_politica, "política")
    cond, n, k = d.get("cond"), d.get("n"), d.get("k")
    esc = {int(nn): int(kk) for kk, nn in L.ESCALONES_CONSENSO}
    if n not in esc or esc[n] != k:
        raise Rechazo("%s: (k %r, n %r) no es un escalón de llm_comun %s" % (ruta_politica, k, n, list(L.ESCALONES_CONSENSO)))
    objs = {}
    for T, des in _tandas(ruta_politica, n):
        objs.update(_objs(L, T, des))
    try:
        if cond == "C2":
            caja = _json(os.path.join(prep, "caja_probada.json"), "caja probada de la preparación de C2")
            pj = L.ConsensoC2(objs, caja, k, n).a_json()
            if n == 10:
                pj["escalon"] = ESCALON_E1 % (k, n)
        elif cond == "C3":
            if not ccm or not os.path.isfile(ccm):
                raise Rechazo("C3: hace falta el mapa de conceptos (CCM) de la preparación para recalcular")
            pj = L.ConsensoC3(objs, L.carga_ccm(ccm)["rejilla_obj"], k, n).a_json()
        else:
            raise Rechazo("%s: cond %r" % (ruta_politica, cond))
    except L.SinConsenso as e:
        raise Rechazo("%s: sus llamadas no dan consenso (%s)" % (ruta_politica, e))
    s = hashlib.sha256((json.dumps(pj, indent=1, ensure_ascii=False) + "\n").encode("utf-8")).hexdigest()
    return dict(sha256=s, politica_sha256=sha(ruta_politica), igual=s == sha(ruta_politica), n_llamadas=len(objs))


def corrida_v6(ruta_politica, prep, ccm=None, mensajes_sha=None):
    """corrida() y además (RONDA 6, G1): (1) la preparación: corrida.json dice prep_manifiesto_sha256 y mensajes_sha256 =
    los de `prep` (y mensajes = `mensajes_sha` si se da); (2) la configuración: config_base y configs_por_llamada (una por
    llamada) con sha; (3) el modelo: cada llamada válida con llamada_k.json, modelo_coincide true y el mismo texto_sha256;
    (4) consenso.json al lado, estado OK, con el sha de ESTA política; (5) la política se rehace desde las llamadas
    (recalcula) con el mismo sha; (6) el árbol entero de la carpeta. Rechazo si algo no casa."""
    c = corrida(ruta_politica)
    d = _json(ruta_politica, "política"); cond = c["cond"]
    mf, msg = os.path.join(prep, "manifiesto.json"), os.path.join(prep, "mensajes.json")
    man = _json(mf, "manifiesto de la preparación")
    if man.get("cond") != cond:
        raise Rechazo("la preparación %s es de %r y la política de %s" % (prep, man.get("cond"), cond))
    if not os.path.isfile(msg) or sha(msg) != (man.get("ficheros") or {}).get("mensajes.json"):
        raise Rechazo("%s no casa con su manifiesto" % msg)
    if mensajes_sha and sha(msg) != mensajes_sha:
        raise Rechazo("los mensajes de la preparación %s son %s, no %s" % (prep, sha(msg)[:16], mensajes_sha[:16]))
    prep_f = {"manifiesto.json": sha(mf), "mensajes.json": sha(msg)}
    if cond == "C2":
        cj = os.path.join(prep, "caja_probada.json")
        if not os.path.isfile(cj) or sha(cj) != (man.get("ficheros") or {}).get("caja_probada.json"):
            raise Rechazo("caja_probada.json de %s falta o no casa con su manifiesto" % prep)
        prep_f["caja_probada.json"] = sha(cj)
    ccm_d = None
    if cond == "C3":
        if not ccm or not os.path.isfile(ccm) or sha(ccm) != (man.get("ccm") or {}).get("sha256"):
            raise Rechazo("el mapa de conceptos %s no es el de la preparación (%s)" % (ccm, str((man.get("ccm") or {}).get("sha256"))[:16]))
        ccm_d = dict(fichero=ccm, sha256=sha(ccm))
    tandas = []
    for (T, des), res in zip(_tandas(ruta_politica, c["n"]), c["corridas"]):
        C = _json(os.path.join(T, "corrida.json"), "la escribe corre_llm.py llama")
        if C.get("prep_manifiesto_sha256") != sha(mf) or C.get("mensajes_sha256") != sha(msg):
            raise Rechazo("%s: la corrida se hizo con la preparación %s / mensajes %s, no con %s (%s / %s)" % (
                T, str(C.get("prep_manifiesto_sha256"))[:16], str(C.get("mensajes_sha256"))[:16], prep, sha(mf)[:16], sha(msg)[:16]))
        cb, cpl = C.get("config_base") or {}, C.get("configs_por_llamada") or {}
        if not HEX64.match(str(cb.get("sha256") or "")):
            raise Rechazo("%s: corrida.json sin config_base con sha256 (una corrida real siempre la escribe)" % T)
        if len(cpl) != int(C.get("n_llamadas") or 5) or not all(HEX64.match(str(v)) for v in cpl.values()):
            raise Rechazo("%s: corrida.json sin configs_por_llamada (una por llamada, con sha256)" % T)
        V = _json(os.path.join(T, "validacion.json"), "validación")
        modelos = set()
        for r in V.get("resultados") or []:
            if r.get("codigo") != "OK":
                continue
            lj = _json(os.path.join(T, "llamada_%d.json" % int(r["k"])), "registro de la llamada")
            if lj.get("modelo_coincide") is not True:
                raise Rechazo("%s/llamada_%s.json: modelo_coincide %r (el proveedor contestó con otro modelo)" % (T, r["k"], lj.get("modelo_coincide")))
            if lj.get("texto_sha256") != r.get("texto_sha256"):
                raise Rechazo("%s/llamada_%s.json: texto_sha256 ≠ el de validacion.json" % (T, r["k"]))
            modelos.add(str(lj.get("modelo_devuelto")))
        tandas.append(dict(carpeta=T, modo=C.get("modo"), autorizacion_sha256=res["autorizacion_sha256"], config_base_sha256=cb["sha256"],
                           configs_por_llamada=dict(sorted(cpl.items())), validas=res["validas"], modelos_devueltos=sorted(modelos),
                           prep_manifiesto_sha256=C["prep_manifiesto_sha256"], mensajes_sha256=C["mensajes_sha256"],
                           corrida_json_sha256=res["corrida_json_sha256"], validacion_json_sha256=res["validacion_json_sha256"]))
    P = os.path.dirname(os.path.abspath(ruta_politica)); cs = os.path.join(P, "consenso.json")
    con = _json(cs, "la escribe corre_llm.py consenso (o escalera.py)")
    if con.get("estado") != "OK" or con.get("sha256") != sha(ruta_politica) or con.get("politica") != os.path.basename(ruta_politica):
        raise Rechazo("%s: consenso.json dice estado %r, política %r con sha %s, y la política es %s con sha %s: no es la que "
                      "salió de esta corrida" % (P, con.get("estado"), con.get("politica"), str(con.get("sha256"))[:16],
                                                 os.path.basename(ruta_politica), sha(ruta_politica)[:16]))
    rec = recalcula(ruta_politica, prep, ccm)
    if not rec["igual"]:
        raise Rechazo("%s: rehecha desde sus llamada_k.txt da sha %s y el fichero es %s: la política no sale de ESTAS llamadas"
                      % (ruta_politica, rec["sha256"][:16], rec["politica_sha256"][:16]))
    return dict(cond=cond, n=c["n"], k=d.get("k"), carpeta=P, politica_sha256=sha(ruta_politica), consenso_json_sha256=sha(cs),
                recalculo=rec, tandas=tandas, prep=dict(carpeta=prep, ficheros=prep_f, ccm=ccm_d), arbol=arbol(P),
                llm_comun_sha256=c["llm_comun_sha256"])


# ------------------------------------------------------------------ RONDA 15 (27-nov-2026; runtime_humo/RONDA15.md)
# DOS llm_comun.py. El runtime carga el NUEVO (fcd36798…: la regla A de C3, autorizada por Adrián el 27-nov-2026 a las 11:23).
# La C2 OK del 26-nov (politica_consenso_C2.json 12d98421…) se VALIDÓ con el de antes (155d9fc0…). Eso se admite SÓLO para la
# pareja fijada aquí por valor: los DOS sha de los ficheros y el sha de la equivalencia revisada (que lleva dentro los dos sha).
# RONDA 16 (REVISION_RONDA15 G1), lo que es verdad: LA PAREJA LA SOSTIENE EL SHA FIJADO. Cualquier byte distinto en cualquiera de
# los dos ficheros para por el sha, sin que el AST tenga que ver nada. La comparación por AST de equivalencia_llm (cierre por
# nombres, texto byte a byte de cada sentencia del cierre) es la REVISIÓN DE UNA VEZ que justificó fijar ESTE par. RONDA 17 (m2 de
# la revisión 16): la razón entera de que valga para este par NO es sólo «sin construcciones dinámicas», porque tres de las ocho
# formas de abajo (H3 X[…][…] =, H4 un alias que muta, H8 __ior__) no lo son. Son cinco cosas, medidas en los dos ficheros de la
# pareja (155d9fc0… y fcd36798…; REVISION_RONDA15 X.EQ.4 y REVISION_RONDA16 §3, rv16_fuera_del_cierre.out y rv16_alias.out):
#   1. ninguna construcción dinámica (globals(, setattr(, exec(, eval(, sys.modules, builtins, import *, __dict__; los únicos
#      compile son re.compile, dentro del cierre);
#   2. fuera del cierre (31 y 34 sentencias) ninguna escritura cuya base sea un nombre del cierre, directa o con base indirecta;
#   3. fuera del cierre ninguna llamada que mute un objeto que salga de un nombre del cierre;
#   4. ninguna «:=»;
#   5. los alias de nombres del cierre son sólo de cosas inmutables (VARS_C3 = POSE y los «for v in POSE»: una tupla;
#      self.n = N_CONSENSO: un entero; Rejilla COPIA DEFECTOS["rejilla_densa"]["valor"] a tuplas: éste se miró a mano, porque el
#      detector de la revisión 16 no ve un alias dentro de un «or»).
# NO demuestra por sí sola que nada de fuera del
# cierre cambie C2: ocho formas corrientes (H1–H8 de la revisión 15: globals()[…] =, setattr(sys.modules[…]), X[…][…] =, un alias
# que muta, «:=» en una comprensión, builtins, exec, __ior__) pasan el AST y SÓLO las para el sha (pruebas/ensayo16.py, Q16.H*).
# Por eso, antes de fijar OTRA pareja no basta con el AST: hay que revisar los dos ficheros enteros (o endurecer _contamina).
# Lo usan rt/acta.py, escribe_acta.py, congela.py, politica_de_trabajo.py y rt/carga.py (una sola regla).
# RONDA 24: todo lo de arriba (rondas 15 a 17) es la historia de la pareja de la C2 de gpt-oss, que ya no aplica; la de hoy es la de C3
# y está más abajo, con su propia revisión de los dos ficheros.
LLM_C2_RAICES = ("valida_c2", "decide_c2", "ConsensoC2", "REGLA_C2", "CODIGOS_C2", "C2_CLAVES",      # las del encargo
                 "parsea", "comprueba_escalon", "ESCALONES_CONSENSO", "VARS_C2", "SinConsenso",     # y lo que usa el runtime
                 "VERSION_SEMANTICA", "caja_probada", "objetivo_c2")                                 # para C2 (carga, recalcula)
# RONDA 24 (28-nov-2026, cambio de modelo externo y regla B de C2; runtime_humo/RONDA24.md). El llm_comun DESPLEGADO es ahora
# 91ef27af…dcb6: la regla B de C2 (decisión de Adrián del 28-nov-2026 a las 22:33), que sólo añade la tupla DICC_C2 y cambia UNA línea
# de valida_c2 (en relationships[*].variables se admiten los doce nombres del diccionario de datos del prompt; antes, los nueve de
# VARS_C2). La C2 nueva (Kimi K2.5, política c120050e…1f62) se validó con ESE fichero: no necesita pareja. La C3 nueva (Kimi K2.5, regla
# A, política a0ad764a…dd04) se validó con el de ANTES (fcd36798…e9f8, en llm/llm_comun.py.antes_20261128r): es la pareja de hoy, la de
# C3. La de C2 (155d9fc0… → fcd36798…) era de la C2 de gpt-oss, que ya no es la política de la evaluación: NO APLICA y queda sólo como
# historia en LLM_COMUN_EQUIVALENTES_HISTORICAS, que no consulta ninguna puerta.
# Antes de fijar ESTA pareja se revisaron los dos ficheros ENTEROS respecto al cierre de C3, las cinco cosas de arriba, medidas con
# runtime_humo/ronda24/r24_cinco_cosas.py (salida en r24_cinco_cosas.out): (1) ninguna construcción dinámica (hay un
# getattr(self, "seleccionadas", None) dentro de ConsensoC3: una lectura con el nombre literal; los tres compile son re.compile, dentro
# del cierre); (2) fuera del cierre de C3 (27 y 28 sentencias) ningún «global» ni escritura con base, directa o indirecta, en un nombre
# del cierre; (3) fuera del cierre ninguna llamada que mute un nombre del cierre; (4) ninguna «:=»; (5) los alias de nombres del cierre
# que hay fuera son sólo de cosas inmutables (POSE y VARS_C2, tuplas que se recorren; K_CONSENSO y N_CONSENSO, enteros;
# ESCALONES_CONSENSO, una tupla de tuplas que lee un assert; RX_MOTOR, una expresión regular compilada de la que sólo se llama a
# .search; es_num, una función). Y el diff entre los dos ficheros son SÓLO DICC_C2 (nombre nuevo, una tupla literal) y esa línea de
# valida_c2, los dos FUERA del cierre de C3 (50 nombres, los mismos en los dos; cada sentencia del cierre, idéntica byte a byte).
# Como con la pareja anterior: LA PAREJA LA SOSTIENE EL SHA FIJADO; el AST es la revisión de una vez de ESTE par.
LLM_C3_RAICES = ("valida_c3", "decide_c3", "ConsensoC3", "REGLA_C3", "CODIGOS_C3", "C3_CLAVES",      # las de C3, como las de C2
                 "parsea", "comprueba_escalon", "ESCALONES_CONSENSO", "VARS_C3", "SinConsenso",     # y lo que usa el runtime
                 "VERSION_SEMANTICA", "carga_ccm", "celdas_c3",                                      # para C3 (carga, recalcula)
                 "VARS_C2")                                    # rt/politicas.llm_comun() la compara con sus 9 variables al cargar
LLM_COMUN_EQUIVALENTES = {
    "C3": dict(validada="fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8",
               desplegado="91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6",
               raices=LLM_C3_RAICES,
               # el sha de la equivalencia que da equivalencia_llm sobre esos dos ficheros (calculado en el Mac con Python 3.9.6 y
               # 3.11, el sábado 28-nov-2026 a las 23:53 CET (date): el mismo; sólo sha de TEXTO, no de ast.dump): 50 nombres
               equivalencia_sha256="642539c0d2f23784f7bb57965ec5e33f3d075f7757fcad09da72619b41def24f",
               motivo="la C3 OK del 28-nov (Kimi K2.5, regla A; política a0ad764a…dd04) se validó con llm_comun fcd36798…; el desplegado "
                      "es 91ef27af… (regla B de C2, 28-nov-2026 22:33, en vivo a las 23:17:53); el código de C3 es el mismo "
                      "(equivalencia_llm)",
               fuente="c2c3_mantle/regla_B/DESVIACION_REGLA_B.md (sha256 085b3266…d273: el antes y el después de llm_comun.py) e "
                      "INFORME_K25.md («C3 rehecha con ese validador: mismo sha»); la revisión, runtime_humo/RONDA24.md"),
}
# RONDA 24: la pareja de la C2 de gpt-oss, SÓLO COMO HISTORIA (ninguna puerta la consulta; equivalencia_llm("C2", …) dice «no hay pareja»)
LLM_COMUN_EQUIVALENTES_HISTORICAS = {
    "C2": dict(validada="155d9fc078e4edc31c97dae18e41f9dfbe72e4566cdb72d5d2c8479326c16646",
               desplegado="fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8",
               raices=LLM_C2_RAICES,
               # el sha de la equivalencia que da equivalencia_llm sobre esos dos ficheros (calculado en el Mac con Python 3.9.6 y
               # 3.14, el viernes 27-nov-2026, 12:57 CET (date): el mismo; sólo sha de TEXTO, no de ast.dump): 42 nombres
               equivalencia_sha256="5b4ed90f05258853f215373a60e60e09676866dacecd445ff9e0f3d631970044",
               motivo="la C2 OK del 26-nov (12d98421…52d67cf) se validó con llm_comun 155d9fc0…; el desplegado es fcd36798… (regla A "
                      "de C3, 27-nov-2026 11:23); el código de C2 es el mismo (equivalencia_llm)",
               fuente="DESVIACION_RECORTE_C3.md (sha256 de antes y después de llm_comun.py) y la revisión del recorte",
               retirada="RONDA 24 (28-nov-2026): la C2 de gpt-oss (12d98421…) deja de ser la política de la evaluación por el cambio de "
                        "modelo externo; la C2 de Kimi K2.5 con la regla B se validó con el desplegado (91ef27af…) y no necesita pareja"),
}
_DINAMICO = ("globals", "locals", "vars", "eval", "exec", "__import__", "importlib", "setattr", "delattr")
_MUTA = ("append", "extend", "insert", "update", "setdefault", "pop", "popitem", "clear", "remove", "add", "discard",
         "sort", "reverse", "__setitem__", "__delitem__")


def _nombres_definidos(st):
    """Los nombres que una sentencia de primer nivel define (sin entrar en funciones, lambdas ni comprensiones)."""
    import ast
    if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return {st.name}
    out = set()
    if isinstance(st, (ast.Import, ast.ImportFrom)):
        return {(a.asname or a.name).split(".")[0] for a in st.names}

    def mira(n):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name); return
        if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in n.names)
        for h in ast.iter_child_nodes(n):
            mira(h)
    mira(st)
    return out


def _fuente(src, st):
    """El texto EXACTO de una sentencia de primer nivel, con sus decoradores."""
    import ast
    t = ast.get_source_segment(src, st)
    dec = getattr(st, "decorator_list", None) or []
    return "".join("@" + ast.get_source_segment(src, d) + "\n" for d in dec) + t


def _modulo(src):
    import ast
    T = ast.parse(src); top = {}
    for i, st in enumerate(T.body):
        for x in _nombres_definidos(st):
            top.setdefault(x, []).append(i)
    return T, top


def _cierre(T, top, raices):
    import ast
    C = set(); cola = [r for r in raices]
    while cola:
        x = cola.pop()
        if x in C or x not in top:
            continue
        C.add(x)
        for i in top[x]:
            for n in ast.walk(T.body[i]):
                if isinstance(n, ast.Name) and n.id in top and n.id not in C:
                    cola.append(n.id)
    return C


def _usos_por_clave(T, top, C, nombre):
    """Si TODOS los usos de `nombre` en las sentencias del cierre (menos la suya) son nombre["literal"] (lectura), las claves;
    si no, None."""
    import ast
    claves = set(); propias = set(top.get(nombre, []))
    for i in sorted({j for x in C for j in top.get(x, [])} - propias):
        padres = {}
        for n in ast.walk(T.body[i]):
            for h in ast.iter_child_nodes(n):
                padres[id(h)] = n
        for n in ast.walk(T.body[i]):
            if isinstance(n, ast.Name) and n.id == nombre:
                p = padres.get(id(n))
                if not (isinstance(p, ast.Subscript) and p.value is n and isinstance(n.ctx, ast.Load)):
                    return None
                k = p.slice.value if hasattr(p.slice, "value") and not isinstance(p.slice, ast.Constant) else p.slice
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                    return None
                claves.add(k.value)
    return claves


def _entradas_dict(src, T, i):
    """{clave: texto exacto de «clave: valor»} si la sentencia i es NOMBRE = {literal con claves str}; si no, None."""
    import ast
    st = T.body[i]
    if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and isinstance(st.value, ast.Dict)):
        return None
    out = {}
    for k, v in zip(st.value.keys, st.value.values):
        if not (isinstance(k, ast.Constant) and isinstance(k.value, str)) or k.value in out:
            return None
        out[k.value] = ast.get_source_segment(src, k) + ": " + ast.get_source_segment(src, v)
    return out


def _contamina(T, top, C, cond="C2"):
    """[motivo] si algo FUERA del cierre puede cambiar un nombre del cierre al ejecutarse (global, asignación a un elemento o un
    atributo, una llamada que lo muta), o si el cierre usa acceso dinámico (globals, eval, exec…). RONDA 24: `cond` sólo pone el nombre
    de la condición en los motivos (antes decían «C2» a secas); lo que mira no cambia."""
    import ast
    malos = []
    dentro = {j for x in C for j in top.get(x, [])}
    for i, st in enumerate(T.body):
        for n in ast.walk(st):
            if i in dentro:
                if isinstance(n, ast.Name) and n.id in _DINAMICO:
                    malos.append("el código de %s usa %s (acceso dinámico: no se puede demostrar)" % (cond, n.id))
                continue
            if isinstance(n, ast.Global) and set(n.names) & C:
                malos.append("una función fuera de %s declara global %s" % (cond, sorted(set(n.names) & C)))
            if isinstance(n, (ast.Subscript, ast.Attribute)) and isinstance(n.ctx, (ast.Store, ast.Del)) \
                    and isinstance(n.value, ast.Name) and n.value.id in C:
                malos.append("algo fuera de %s escribe en %s[…] / %s.…" % (cond, n.value.id, n.value.id))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in _MUTA \
                    and isinstance(n.func.value, ast.Name) and n.func.value.id in C:
                malos.append("algo fuera de %s llama a %s.%s (lo muta)" % (cond, n.func.value.id, n.func.attr))
    return sorted(set(malos))


def equivalencia_llm(cond, ruta_validada, ruta_desplegada):
    """RONDA 15: (info, [motivo]). [motivo] vacío SÓLO si (1) `cond` tiene pareja en LLM_COMUN_EQUIVALENTES; (2) los dos ficheros
    existen y tienen los sha de esa pareja; (3) el cierre de las raíces (los nombres de primer nivel que usan, por AST, hasta el
    punto fijo) es el MISMO conjunto en los dos; (4) cada sentencia de primer nivel del cierre tiene el MISMO texto byte a byte
    (y el mismo AST) en los dos, salvo un diccionario literal que el cierre sólo lee como NOMBRE["clave"]: entonces sus entradas
    LEÍDAS tienen que ser idénticas byte a byte (las demás pueden cambiar: no son código de C2); (5) _contamina no ve, FUERA del
    cierre, un «global», una escritura X[…] = / X.… = con X un nombre del cierre ni una llamada X.append/update/… que lo mute, y el
    cierre no usa acceso dinámico (globals, eval…); (6) la equivalencia sale con el sha revisado de la pareja.
    RONDA 16 (REVISION_RONDA15 G1): lo que esto demuestra y lo que no. (2) y (6) fijan los dos ficheros por sha: ESO es lo que sostiene
    la pareja (un byte cambiado en cualquiera de los dos para ahí). (3)–(5) son la revisión por AST que se hizo UNA VEZ para fijar este
    par, y valen para él porque no tiene construcciones dinámicas (medido en la revisión 15). (5) NO cubre el acceso dinámico fuera
    del cierre, una escritura con la base indirecta (X[…][…] =, un alias), una «:=» dentro de una comprensión, los métodos «dunder» de
    mutación ni builtins: quitado el sha, esas formas pasan (pruebas/ensayo16.py, Q16.H1–H8). info lleva el sha de cada nombre y el
    sha de la equivalencia entera (canónico).
    RONDA 24: la única pareja fijada es la de C3 (validada fcd36798…, desplegada 91ef27af…, la regla B de C2); «el código de C2» de las
    líneas de arriba se lee «el código de la condición de la pareja» (los motivos ya dicen cuál). La de C2 es historia."""
    import ast
    par = LLM_COMUN_EQUIVALENTES.get(cond)
    if not par:
        return {}, ["%s: no hay pareja de llm_comun fijada por valor (rt/procedencia.LLM_COMUN_EQUIVALENTES)" % cond]
    malos = []
    for r, q, que in ((ruta_validada, par["validada"], "con que se validó"), (ruta_desplegada, par["desplegado"], "desplegado")):
        if not r or not os.path.isfile(r):
            return {}, ["%s: falta el llm_comun %s (%s)" % (cond, que, r)]
        if sha(r) != q:
            malos.append("%s: el llm_comun %s %s tiene sha %s y la pareja fijada dice %s" % (cond, que, r, sha(r)[:16], q[:16]))
    if malos:
        return {}, malos
    sv, sd = (open(r, encoding="utf-8").read() for r in (ruta_validada, ruta_desplegada))
    Tv, topv = _modulo(sv); Td, topd = _modulo(sd)
    Cv, Cd = _cierre(Tv, topv, par["raices"]), _cierre(Td, topd, par["raices"])
    falta = [x for x in par["raices"] if x not in topv or x not in topd]
    if falta:
        malos.append("%s: raíces que no están en los dos llm_comun: %s" % (cond, falta))
    if Cv != Cd:
        malos.append("%s: el código de %s no usa los mismos nombres (sólo en el validado %s; sólo en el desplegado %s)" % (
            cond, cond, sorted(Cv - Cd)[:6], sorted(Cd - Cv)[:6]))
    por_nombre, por_clave = {}, {}
    for x in sorted(Cv & Cd):
        tv = [_fuente(sv, Tv.body[i]) for i in topv[x]]; td = [_fuente(sd, Td.body[i]) for i in topd[x]]
        if tv == td and [ast.dump(Tv.body[i]) for i in topv[x]] == [ast.dump(Td.body[i]) for i in topd[x]]:
            por_nombre[x] = hashlib.sha256("\n".join(tv).encode("utf-8")).hexdigest(); continue
        kv, kd = _usos_por_clave(Tv, topv, Cv, x), _usos_por_clave(Td, topd, Cd, x)
        ev_ = _entradas_dict(sv, Tv, topv[x][0]) if len(topv[x]) == 1 else None
        ed = _entradas_dict(sd, Td, topd[x][0]) if len(topd[x]) == 1 else None
        if kv is not None and kv == kd and ev_ is not None and ed is not None and kv <= set(ev_) and kv <= set(ed) \
                and all(ev_[k] == ed[k] for k in kv):
            por_clave[x] = {k: hashlib.sha256(ev_[k].encode("utf-8")).hexdigest() for k in sorted(kv)}
            por_clave[x]["_otras_que_cambian"] = sorted(k for k in set(ev_) | set(ed) if ev_.get(k) != ed.get(k))
            continue
        malos.append("%s: %s no es idéntico byte a byte entre los dos llm_comun%s" % (
            cond, x, " (y no es un diccionario leído sólo por clave literal con esas entradas iguales)" if kv is None or ev_ is None else ""))
    malos += ["%s: %s" % (cond, m) for m in _contamina(Tv, topv, Cv, cond) + _contamina(Td, topd, Cd, cond)]
    eq = dict(cond=cond, validada=par["validada"], desplegado=par["desplegado"], raices=list(par["raices"]), nombres=sorted(Cv & Cd),
              por_nombre=por_nombre, por_clave=por_clave)
    eq["sha256"] = hashlib.sha256(json.dumps(eq, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    eq["n"] = len(eq["nombres"])
    if not malos and eq["sha256"] != par.get("equivalencia_sha256"):
        malos.append("%s: la equivalencia sale %s… y la revisada (LLM_COMUN_EQUIVALENTES) es %s…" % (
            cond, eq["sha256"][:16], str(par.get("equivalencia_sha256"))[:16]))
    return eq, sorted(set(malos))


def llm_de_corrida(cond, sha_corrida, ruta_desplegada, declarada=None, base=None):
    """RONDA 15: [motivo] vacío si la corrida de `cond`, validada con llm_comun `sha_corrida`, se puede cargar con el llm_comun
    DESPLEGADO (`ruta_desplegada`): o es el mismo sha, o lo DECLARA el acta (o el congelado): declarada = {sha256 (el de la
    corrida), fichero (esa versión, relativo a `base`), equivalencia_sha256}, la pareja está fijada por valor y equivalencia_llm
    pasa AHORA sobre los dos ficheros con el mismo sha de equivalencia. Nada más se admite."""
    if not ruta_desplegada or not os.path.isfile(ruta_desplegada):
        return ["%s: falta el llm_comun desplegado %s" % (cond, ruta_desplegada)]
    hay = sha(ruta_desplegada)
    if sha_corrida == hay:
        return []
    if not declarada:
        return ["%s: su corrida se validó con llm_comun %s y el desplegado es %s (sin pareja declarada en el acta)" % (
            cond, str(sha_corrida)[:16], hay[:16])]
    if declarada.get("sha256") != sha_corrida:
        return ["%s: el acta declara la validación con llm_comun %s y la corrida dice %s" % (
            cond, str(declarada.get("sha256"))[:16], str(sha_corrida)[:16])]
    f = declarada.get("fichero")
    f = f if not f or os.path.isabs(f) else os.path.normpath(os.path.join(base or ".", f))
    eq, m = equivalencia_llm(cond, f, ruta_desplegada)
    if m:
        return m
    if eq.get("sha256") != declarada.get("equivalencia_sha256"):
        return ["%s: la equivalencia de hoy (%s…) no es la del acta (%s…)" % (cond, eq["sha256"][:16], str(declarada.get("equivalencia_sha256"))[:16])]
    return []


def c25(ruta_joblib):
    """G-D: sha, umbral y registros_entrenamiento del C2.5; Rechazo si es el retirado o si su manifiesto no casa."""
    if not os.path.isfile(ruta_joblib):
        raise Rechazo("no existe el artefacto de C2.5 %s" % ruta_joblib)
    s = sha(ruta_joblib)
    if s in C25_RETIRADOS:
        raise Rechazo("C2.5 %s (sha %s): %s" % (ruta_joblib, s[:16], C25_RETIRADOS[s]))
    mf = os.path.join(os.path.dirname(os.path.abspath(ruta_joblib)), "C25_CONGELADO.json")
    M = _json(mf, "manifiesto del C2.5")
    if (M.get("congelado") or {}).get("sha256") != s:
        raise Rechazo("%s dice congelado.sha256 %s y el joblib es %s" % (mf, str((M.get("congelado") or {}).get("sha256"))[:16], s[:16]))
    u = (M.get("umbral") or {}).get("valor")
    if not isinstance(u, (int, float)):
        raise Rechazo("%s sin umbral.valor" % mf)
    re_ = M.get("registros_entrenamiento") or {}
    return dict(sha256=s, manifiesto=mf, manifiesto_sha256=sha(mf), umbral=u, regla_umbral=(M.get("umbral") or {}).get("regla"),
                registros_entrenamiento={k: re_.get(k) for k in ("fichero", "sha256", "n", "exitos")},
                construido=M.get("construido"))
