#!/usr/bin/env python3
"""Escribe regla_B/ORDENES_REGLA_B.txt: las órdenes para repetir C2 con Kimi K2.5 tras la regla B · 28-nov-2026.

Las órdenes de siempre (autorización, lanzador, tokens, valida, consenso, controles, escalera) salen de las MISMAS
plantillas que guiones/escribe_ordenes_mantle.py: antes de escribir nada se comprueba que, con los nombres de la casa,
este programa da letra a letra las órdenes que da escribe_ordenes_mantle.ordenes() (AUTOCOMPROBACIÓN); después se
generan con los nombres de la regla B (sufijo _reglaB en autorizaciones, tokens, escaleras y registros). Las carpetas de
corrida NO llevan sufijo: el lanzador sólo admite …/real/C2/corridas/C2_E0, C2_E1 y sus _repK.
No llama a nada. Sólo lee guiones/, VARIANTES.json y el sha de prep_C2_v2/mensajes.json. Escribe un fichero.

  /usr/bin/python3 -B genera_ordenes_regla_B.py [--salida FICHERO]
"""
import argparse, hashlib, sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
RB = AQUI.parent
MANTLE = RB.parent
GUIONES = MANTLE / "guiones"
sys.path.insert(0, str(GUIONES))
import mantle_comun as MC  # noqa: E402
import escribe_ordenes_mantle as EO  # noqa: E402
import presupuesto_mantle as PT  # noqa: E402

ALIAS, ALIAS2 = "kimi-k2.5", "kimi-k2.5-rb"
PY, PY_LANZA = EO.PY, EO.PY_LANZA
H = AQUI / "regla_B_camino.py"
SHA_ANTES = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8"
SHA_POL_C3 = "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04"
SHA_D3 = "b65b534ce4a1c7613e1638b2404d5003f0463d9e357e70e62beffb90dd704a12"
D = MC.dir_alias(ALIAS)
V = MC.lee_variantes(D)
CFG, HCFG = D / "config" / V["variantes"]["pleno"]["fichero"], V["variantes"]["pleno"]["sha256"]
BASE, LOGS = D / "real" / "C2", D / "logs"
PREP = MC.PREPS["C2"][0]
LANZA = EO.lanzador(D, ALIAS)
VISTA_D3 = MC.V2 / "vistas" / "vista_D3.jsonl"
ESC_C3 = D / "real" / "C3" / "escalera_C3" / "ESCALERA_C3.json"
VIEJAS = BASE / "corridas_antes_reglaB"


def juego(suf, pref):
    """Las órdenes de C2 (variante «pleno») con las plantillas de escribe_ordenes_mantle.ordenes(). suf: sufijo de los
    nombres que se pueden elegir; pref: lo que se antepone al número en el eco de las órdenes que van a fichero."""
    aut = lambda p: BASE / ("AUTORIZACION_%s%s.txt" % (p.replace("·", "_"), suf))
    cor = lambda n: BASE / "corridas" / ("C2_%s" % n)                       # fijo: lo impone el lanzador
    tok = lambda n: BASE / "tokens" / ("tokens_%s%s.json" % (n, suf))
    esc0, esc1 = BASE / ("escalera_C2%s" % suf), BASE / ("escalera_C2%s_E1" % suf)
    libro = lambda d: d / "ESCALERA_C2.json"

    def autoriza(paso):
        return ("%s %s --alias %s --variante %s --cond %s --paso %s --salida %s <<'%s'\n%s\n%s"
                % (PY_LANZA, EO.ESCRIBE_AUT, ALIAS, "pleno", "C2", paso, aut(paso), EO.FIN_SI, EO.PLANTILLA, EO.FIN_SI))

    def corre_llm(p, n):
        return "%s %s %s --cond %s --prep %s --corrida %s" % (PY, MC.CORRE_LLM, p, "C2", PREP, cor(n))

    def escalera(t1, t2, salida):
        s2 = (" --tanda2 " + " ".join(str(cor(z)) for z in t2)) if t2 else ""
        return "%s %s llm --cond %s --prep %s --tanda1 %s%s --salida %s" % (
            PY, MC.ESC, "C2", PREP, " ".join(str(cor(z)) for z in t1), s2, salida)

    def tokens(n):
        return "%s %s %s --config %s --salida %s" % (PY, EO.TOKENS, cor(n) / "transporte_C2.jsonl", CFG, tok(n))

    def lanza(orden, *resto):
        return "%s %s %s %s" % (PY_LANZA, LANZA, orden, " ".join(str(x) for x in resto))

    f6 = LOGS / ("consenso_C2_E0%s_salida.txt" % suf)
    f6r = LOGS / ("consenso_C2_E0_rep1%s_salida.txt" % suf)
    O = {"0": "%s %s" % (PY, EO.PRESUP), "2c": "%s %s --config %s" % (PY, EO.PRECIO, CFG),
         "3": autoriza("E0"), "4": lanza("llama", "C2", PREP, cor("E0"), CFG, HCFG, aut("E0")), "4b": tokens("E0"),
         "5": corre_llm("valida", "E0"), "6": EO.a_fichero(corre_llm("consenso", "E0"), f6, pref + "6"),
         "7": corre_llm("controles", "E0"), "8": escalera(["E0"], None, esc0),
         "8T1": autoriza("E0·rep1"),
         "8T2": lanza("repite", "C2", PREP, libro(esc0), cor("E0_rep1"), CFG, HCFG, aut("E0·rep1")),
         "8T2b": tokens("E0_rep1"), "8T3": corre_llm("valida", "E0_rep1"),
         "8T4": EO.a_fichero(corre_llm("consenso", "E0_rep1"), f6r, pref + "8T4"),
         "8T5": corre_llm("controles", "E0_rep1"), "8T6": escalera(["E0", "E0_rep1"], None, esc0),
         "9": autoriza("E1"), "10": lanza("tanda2", "C2", PREP, libro(esc0), cor("E1"), CFG, HCFG, aut("E1")),
         "10b": tokens("E1"), "11": corre_llm("valida", "E1"), "12": corre_llm("controles", "E1"),
         "13": escalera(["E0"], ["E1"], esc1), "13tras8T": escalera(["E0", "E0_rep1"], ["E1"], esc1),
         "13T1": autoriza("E1·rep1"),
         "13T2": lanza("tanda2", "C2", PREP, libro(esc1), cor("E1_rep1"), CFG, HCFG, aut("E1·rep1")),
         "13T2b": tokens("E1_rep1"), "13T3": corre_llm("valida", "E1_rep1"), "13T4": corre_llm("controles", "E1_rep1"),
         "13T5": escalera(["E0"], ["E1", "E1_rep1"], esc1), "14": "%s %s" % (PY, EO.PRESUP)}
    return O, {"aut": aut, "cor": cor, "tok": tok, "esc0": esc0, "esc1": esc1, "f6": f6, "f6r": f6r}


def con_registro(cmd, registro, n):
    """Una orden que LLAMA, con su salida (estado y finish_reason de cada llamada: nada de las respuestas) a un registro
    que no se pisa; al acabar se enseña entero, con su rc."""
    return ("mkdir -p %s && ( set -C; %s > %s 2>&1 ); rc=$?; echo \"orden %s · rc=$rc · salida en %s\"; /bin/cat %s; "
            "( exit $rc )" % (Path(registro).parent, cmd, registro, n, Path(registro).name, registro))


def autocomprueba():
    L, h = EO.ordenes(ALIAS, "pleno", "C2")
    oficial = {n: cmd for n, _, cmd, _ in L}
    mias, _ = juego("", "")
    malas = [k for k in mias if mias[k] != oficial.get(k)]
    faltan = sorted(set(oficial) - set(mias) - {"1", "2", "2F1", "2F2", "2b"})      # las de la sonda no se repiten aquí
    if malas or faltan or h != HCFG:
        sys.exit("AUTOCOMPROBACIÓN: NO. Órdenes que no salen igual que en escribe_ordenes_mantle.ordenes(): %s; sin "
                 "plantilla aquí: %s" % (malas, faltan))
    return len(mias)


def diag(escalera_c2, etiqueta):
    return ("%s %s --vista %s --sha256-vista %s --escalera-c2 %s --escalera-c3 %s --salida %s"
            % (PY, GUIONES / "diag_D3.py", VISTA_D3, SHA_D3, escalera_c2, ESC_C3,
               D / "real" / ("DIAG_D3_%s_C2reglaB%s_C3.json" % (ALIAS, etiqueta))))


def presupuesto():
    """La cuenta del lanzador (presupuesto_mantle.cabe) con el libro y el tope de AHORA; sólo lee."""
    _, hecho, _, tope, u = PT.cabe(MC.CB_REAL, 1)
    cabe = lambda x: "cabe" if x <= tope + 1e-9 else "NO CABE"
    d = {"tope": tope, "hecho": hecho, "u": u}
    for k, n in (("a1", 5), ("a2", 10), ("a3", 15), ("a4", 20), ("b0", 1), ("b1", 6), ("b2", 11), ("b3", 16), ("b4", 21)):
        d[k] = hecho + n * u
        d["c" + k] = cabe(hecho + n * u)
    return d


def texto(n_auto):
    O, N = juego("_reglaB", "R")
    C3 = {n: cmd for n, _, cmd, _ in EO.ordenes(ALIAS, "pleno", "C3")[0]}
    cor = N["cor"]
    hp = "%s %s" % (PY_LANZA, H)
    ens_out = RB / "ensayo_seco" / "ensayo_de_la_casa_tras_reglaB.out"
    D2 = MANTLE / ALIAS2
    cfg2 = D2 / "config" / MC.nombre_config(ALIAS2, "pleno")
    S = []

    def o(n, titulo, cmd):
        S.extend(["", "## %s · %s" % (n, titulo), cmd])

    cab = """# Órdenes para REPETIR C2 con Kimi K2.5 (moonshotai.kimi-k2.5, bedrock-mantle) tras la REGLA B del validador · NINGUNA lanzada
# Escritas el %(hora)s por genera_ordenes_regla_B.py (encargo B · camino de lanzamiento). El porqué de cada cosa, con
# fichero y línea, está en CAMINO_LANZAMIENTO.md; la desviación, en DESVIACION_REGLA_B.md (los dos, en esta carpeta).
# Alias %(alias)s · variante «pleno» · config %(cfg)s
#   sha256 %(hcfg)s · preparación %(prep)s (mensajes.json fdb7dd9e…d8c1)
# AUTOCOMPROBACIÓN: con los nombres de la casa, las %(n)d plantillas de aquí dan LETRA A LETRA las órdenes de
# escribe_ordenes_mantle.ordenes() (las de %(ordenes)s). Aquí sólo cambian nombres.
#
# ANTES DE NADA: TRES COSAS QUE IMPONE EL CÓDIGO Y QUE EL ENCARGO NO PREVEÍA (CAMINO_LANZAMIENTO.md §0)
#  H1 · El lanzador lleva FIJADO el sha de llm_comun.py (lanza_kimi-k2.5.py l.69; corre_mantle.py l.101–105). En cuanto
#       se aplique la regla B (R1), el lanzador de hoy SE NIEGA (rc 3) a todo. Hay que PREPARAR OTRA VEZ (R2a): eso
#       reescribe kimi-k2.5/lanza_kimi-k2.5.py y MANIFIESTO_kimi-k2.5.json (los de antes se guardan en antes_<fecha>/).
#  H2 · La carpeta de salida NO se elige: E0 sólo puede ir a kimi-k2.5/real/C2/corridas/C2_E0 y E1 a …/C2_E1
#       (corre_mantle.py l.188–195 y l.245–259), y las dos YA EXISTEN (las de antes). Una carpeta como
#       real/C2_reglaB/corridas/C2_E0 se rechaza. Hay dos vías, y ELEGIR ES DE ADRIÁN:
#         VÍA 1 (la de estas órdenes R…): mismo alias; la carpeta corridas/ de antes se renombra ENTERA a
#               corridas_antes_reglaB/ (R2e, con el sha256 de cada fichero antes y después) y las llamadas nuevas van
#               a la corridas/ nueva. Sin sonda nueva, misma configuración (mismo sha) que C3. TOCA la carpeta kimi-k2.5.
#         VÍA 2 (al final, RA…): alias nuevo «%(alias2)s» en su carpeta nueva; de kimi-k2.5 no se toca nada. Cuesta UNA
#               sonda más (1 llamada, con su sí) y su configuración tiene otro sha (mismos parámetros; cambian dos apuntes).
#  H3 · «Repetir el ensayo en seco» (LISTO_MANTLE.md §2) HOY NO PUEDE SALIR EN VERDE: ensayo_seco_mantle.py lleva
#       escrito el tope de 20 $ (l.494–497, l.1401–1405 y l.1424) y copia el tope.json de verdad, que ya no es de
#       20 $ (30 $ desde las 21:53; ahora, %(tope).2f $). Fallarían comprobaciones de presupuesto y el recorrido REAL, por el
#       tope y no por la regla B. Ver R2c. Qué se hace con eso lo decide Adrián.
#
# PRESUPUESTO (calculado al escribir esto, %(hora)s, con la cuenta de presupuesto_mantle.py sobre tope.json y gasto.jsonl:
#   tope %(tope).2f $, reservados %(hecho).2f $, %(u).4f $ por llamada; entre corchetes, si cabe en ESE tope):
#   vía 1 → primera tanda %(a1).2f $ [%(ca1)s] · segunda %(a2).2f $ [%(ca2)s] · con UNA repetición por transporte %(a3).2f $ [%(ca3)s]
#   vía 2 → sonda %(b0).2f $ [%(cb0)s] · primera %(b1).2f $ [%(cb1)s] · segunda %(b2).2f $ [%(cb2)s] · con UNA repetición %(b3).2f $ [%(cb3)s]
#   Adrián ha fijado el tope en 40 $ y no más («admito tu propuesta, pero el tope son 40 $, no mas,», según lo apuntó el
#   agente principal en c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md): con 40 $ caben, en cualquiera de las dos
#   vías, las dos tandas y UNA repetición por transporte, y nada más (una segunda repetición ya no: %(a4).2f $ / %(b4).2f $).
#   tope.json lo edita el agente principal, apuntando la frase de Adrián; estas órdenes no lo tocan.
#
# LLAMAN A BEDROCK sólo la R4, la R10 y, si hay que repetir por transporte, la R8T2 y la R13T2 (5 llamadas cada una),
# y sólo por lanza_kimi-k2.5.py. Cada una necesita el sí de Adrián EN EL MOMENTO en su AUTORIZACION_*.txt (R3, R9,
# R8T1, R13T1): sus palabras, literales, en lugar de PALABRAS_DE_ADRIAN, entre las dos líneas %(fin)s.
# La clave «mantle·kimi-k2.5·C2·E0» puede volver a usarse: lo que es de un solo uso es el INSTANTE de la autorización
# (su sello) y su sha; por eso las autorizaciones nuevas van en ficheros nuevos (…_reglaB.txt) y las de antes no se tocan.
# De lo nuevo sólo se lee lo que imprimen las órdenes. Nunca llamada_*.json/txt, razonamiento/, validacion.json,
# consenso.json, decisiones_*.jsonl ni logs/consenso_*.
# Si una orden PARA: no se busca otra vía; se le dice a Adrián.""" % {
        "hora": MC.hora(), "alias": ALIAS, "cfg": CFG, "hcfg": HCFG, "prep": PREP, "n": n_auto,
        "ordenes": MC.ordenes_de(D, ALIAS, "pleno", "C2").name, "alias2": ALIAS2, "fin": EO.FIN_SI, **presupuesto()}
    S.append(cab)

    S += ["", "", "# ============================== PARTE COMÚN A LAS DOS VÍAS =============================="]
    o("R0", "presupuesto antes de empezar (sin red): cuánto queda del tope y qué cabe. PARAR si «caben … ahora» es "
            "menos de 5", O["0"])
    o("Q1", "SÓLO CON EL SÍ DE ADRIÁN (consta en c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md, punto 3: «cuento "
            "cuántas de las diez viejas pasarían con la regla nueva. Sólo el recuento») · recuento de las diez salidas "
            "VIEJAS con el validador nuevo: en pantalla sólo códigos y recuentos; no entran en la política. Va ANTES de "
            "la R2e (después, las viejas están en corridas_antes_reglaB/: cambiar ahí las dos rutas). que_pasaria.py es del "
            "otro encargo: sus argumentos están LEÍDOS en su cabecera y en su argparse (--prep, --corrida repetido, "
            "--salida), no ejecutados aquí; su cabecera dice que sólo se ha probado con una corrida sintética. No abre "
            "ni guarda motivos ni textos; --salida guarda lo mismo que imprime y no se pisa a mano",
      "%s -B %s --prep %s --corrida %s --corrida %s --salida %s" % (
          PY, RB / "que_pasaria.py", PREP, cor("E0"), cor("E1"), RB / "QUE_PASARIA_C2_antes_reglaB.json"))
    o("R1", "aplicar la regla B EN VIVO (sin red): comprueba que el llm_comun.py vivo tiene el sha de antes "
            "(fcd36798…), LEE «llm_comun_despues» de huellas_regla_B.json, comprueba que el de staging tiene ese sha y "
            "compila, guarda la copia de seguridad llm_comun.py.antes_20261128r (no la pisa), copia el de staging encima "
            "y comprueba el sha final. Sale 3 (PARAR) sin copiar nada si algo no cuadra. OJO: a partir de aquí los "
            "lanzadores de kimi-k2.5, deepseek-v3.2 y qwen3-235b se niegan hasta que se preparen otra vez (H1)",
      "%s aplica" % hp)
    o("R1-DESHACER", "(sólo si hay que volver atrás: R2 no sale, o Adrián lo dice) vuelve a poner el llm_comun.py de "
                     "antes desde la copia de seguridad y comprueba que queda con fcd36798…; la copia se queda",
      "%s deshace" % hp)
    o("R2", "equivalencia de C3 con el validador nuevo, SIN tocar la corrida original (sin red): copia "
            "kimi-k2.5/real/C3/corridas/C3_E0 a regla_B/equivalencia_C3/C3_E0 y, sobre la copia, valida y consenso con "
            "el llm_comun.py ya aplicado (exige que el vivo sea el de huellas). Las salidas de valida y de consenso van a "
            "regla_B/equivalencia_C3/*_salida.txt, que NO se abren. En pantalla sólo: validas, codigos y el sha256 de "
            "politica_consenso_C3.json (copia, original y esperado %s…). Si MISMA_POLITICA no es true sale 3: PARAR, "
            "R1-DESHACER y decírselo a Adrián" % SHA_POL_C3[:8],
      "%s equivalencia-c3" % hp)

    S += ["", "", "# ============================== VÍA 1 · mismo alias (kimi-k2.5), apartando las corridas de antes ==============================",
          "# TOCA la carpeta kimi-k2.5: R2a reescribe el lanzador y el manifiesto (los de antes, a antes_<fecha>/), R2c añade",
          "# ensayo_seco_<fecha>/ y R2e renombra real/C2/corridas/. Nada de eso es una llamada. Lo decide Adrián."]
    o("R2a", "PREPARAR OTRA VEZ el alias (sin red; obligado por H1): prepara_modelo.py vuelve a escribir "
             "lanza_kimi-k2.5.py con los sha de HOY (el llm_comun.py nuevo) y el manifiesto; como ya hay algo real, los "
             "de antes se guardan en kimi-k2.5/antes_<fecha>/. Tiene que salir con rc 0, «cambiados» = "
             "[\"lanza_kimi-k2.5.py\"] y «pleno» = %s… (la configuración de la sonda). PARAR si dice «cambiarían N "
             "configuraciones» (la sonda dejaría de valer) o si cambia algo más" % HCFG[:8],
      "%s %s --modelo %s" % (PY_LANZA, GUIONES / "prepara_modelo.py", V["modelo"]))
    o("R2b", "comprobar el lanzador nuevo (sin red, sólo lee): fija el llm_comun.py vivo, que es el de huellas; sus anclas "
             "casan; y su «pleno» sigue siendo %s…. Sale 3 → PARAR" % HCFG[:8], "%s lanzador" % hp)
    o("R2c", "ENSAYO EN SECO de la casa (sin red: servidor falso en 127.0.0.1; unos 3 min; escribe en "
             "kimi-k2.5/ensayo_seco_<fecha>/ y en ~/Documents/_agentes/mantle_c2c3_sint_2026-11-28/). AVISO (H3): tal como "
             "está NO puede dar «N de N», porque lleva escrito el tope de 20 $ y tope.json ya no lo es; además, desde que "
             "falle el recorrido REAL (C3 E1 «NO CABE») el resto de fallos van en cadena. NO ES UN FALLO DE LA REGLA B. "
             "Tres salidas, y decide Adrián: (a) arreglar antes ensayo_seco_mantle.py para que sus escenarios fijen 20 $ "
             "en SU copia (no está entre los guiones anclados: el lanzador no se entera; cambia el manifiesto); (b) no "
             "repetir el ensayo y declararlo (lo que cambia es sólo valida_c2, que el lanzador no usa: "
             "CAMINO_LANZAMIENTO.md §b); (c) lanzarlo así y leer qué falla, sabiendo que no saldrá verde. En pantalla: el "
             "rc, cuántas PASA, TODAS las FALLA y la última línea",
      "( set -C; %s -B %s --alias %s > %s 2>&1 ); rc=$?; echo \"R2c · rc=$rc\"; /usr/bin/grep -c '^PASA' %s; "
      "/usr/bin/grep '^FALLA' %s; /usr/bin/tail -n 1 %s" % (PY, GUIONES / "ensayo_seco_mantle.py", ALIAS, ens_out, ens_out,
                                                         ens_out, ens_out))
    o("R2d", "(sólo si la R2c acabó y dejó RESULTADO.json) manifiesto con el ensayo (sin red), como pide "
             "escribe_manifiesto_mantle.py; el manifiesto de antes se guarda en antes_<fecha>/",
      "E=$(/bin/ls -d %s/ensayo_seco_* | /usr/bin/tail -n 1) && %s %s --alias %s --ensayo \"$E\""
      % (D, PY_LANZA, GUIONES / "escribe_manifiesto_mantle.py", ALIAS))
    o("R2e", "APARTAR las corridas de antes (sin red; obligado por H2; no abre ningún fichero): calcula el sha256 de cada "
             "fichero de kimi-k2.5/real/C2/corridas/ (C2_E0 y C2_E1), lo apunta en "
             "regla_B/REGISTRO_corridas_C2_antes_reglaB.json, renombra la carpeta ENTERA a corridas_antes_reglaB/, vuelve "
             "a calcular los sha (si no son los mismos, deshace el renombrado) y deja un LEEME al lado. Se niega si hay "
             "una orden del lanzador en marcha o si en corridas/ hay algo más. Las diez salidas viejas QUEDAN COMO "
             "REGISTRO; lo que cambia es su ruta (los ficheros de antes que citan …/corridas/C2_E0 hablan de ellas)",
      "%s aparta-c2" % hp)
    o("R2f", "la sonda (sin red; no es una llamada): comprobar que la sonda de las 21:27 pasó con ESTA configuración "
             "(variante «pleno», %s…). Vale para esta escalera porque el lanzador pide justo eso (corre_mantle.py "
             "l.308–317) y la configuración no ha cambiado. Si no → PARAR" % HCFG[:8], C3["2"])
    o("R2g", "precio (sin red): el pesimista de tope.json no puede ser menor que el de su fuente. Sale 1 → PARAR", O["2c"])

    o("R3", "autorización de la PRIMERA TANDA (E0) de la escalera nueva (sin red) · las palabras de Adrián, literales, en "
            "lugar de %s entre las dos líneas %s (no pasan por el shell). Fichero nuevo: la de antes no se toca. Vale 2 h "
            "y para una sola orden" % (EO.PLANTILLA, EO.FIN_SI), O["3"])
    o("R4", "PRIMERA TANDA · E0: 5 llamadas NUEVAS a Bedrock (N=5) → kimi-k2.5/real/C2/corridas/C2_E0 (carpeta nueva; las de "
            "antes están en corridas_antes_reglaB/). El lanzador lo comprueba todo en seco antes de reservar; si sale 3 "
            "no ha gastado nada: PARAR y leer el motivo. Su salida (estado y finish_reason de cada llamada) va a "
            "kimi-k2.5/logs/%s, que no se pisa, y se enseña al acabar" % ("ordenR4_C2_E0_reglaB.out"),
      con_registro(O["4"], LOGS / "ordenR4_C2_E0_reglaB.out", "R4"))
    o("R4b", "tokens reales de E0 (sin red; metadatos de transporte); sale 1 si el «model» devuelto no es el configurado → "
             "PARAR. Si alguna llamada trae un error HTTP 4xx, NO repetir la tanda sin decírselo a Adrián", O["4b"])
    o("R5", "corre_llm.py valida (sin red) de E0, con el validador de la regla B: en pantalla, validas y codigos. Con "
            "menos de 4 válidas no hay consenso en E0 (la R6 lo dirá y la R8 dará PENDIENTE_E1)", O["5"])
    o("R6", "consenso 4 de 5 (sin red) de E0 · salida entera a logs/%s, que NO se abre; en pantalla sólo el rc" % N["f6"].name,
      O["6"])
    o("R7", "registro §22 (sin red) de E0", O["7"])
    o("R8", "escalera tras E0 (sin red), en carpeta nueva (%s) → OK (fin: R14a y R15) | PENDIENTE_E1 (R9–R13) | "
            "REPETIR_TANDA_TRANSPORTE (R8T1–R8T6)" % N["esc0"].name, O["8"])
    rT = "(sólo si la R8 dio REPETIR_TANDA_TRANSPORTE) "
    o("R8T1", rT + "autorización de la repetición 1 de E0 (sin red) · palabras de Adrián en lugar de %s" % EO.PLANTILLA, O["8T1"])
    o("R8T2", rT + "repetición 1 de E0: 5 llamadas NUEVAS (N=5), en carpeta nueva y con su propia reserva (5,22 $)",
      con_registro(O["8T2"], LOGS / "ordenR8T2_C2_E0_rep1_reglaB.out", "R8T2"))
    o("R8T2b", rT + "tokens reales de la repetición (sin red); sale 1 → PARAR", O["8T2b"])
    o("R8T3", rT + "valida (sin red) de la repetición", O["8T3"])
    o("R8T4", rT + "consenso 4 de 5 (sin red) de la repetición · salida a logs/%s, que NO se abre" % N["f6r"].name, O["8T4"])
    o("R8T5", rT + "registro §22 (sin red) de la repetición", O["8T5"])
    o("R8T6", rT + "escalera con E0 anulada y su repetición (sin red; el libro de la R8 queda como "
                   "ESCALERA_C2_previo_1.json) → OK | PENDIENTE_E1 (R9–R12 y «R13tras8T») | otra vez "
                   "REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián", O["8T6"])
    pe = "(sólo con PENDIENTE_E1) "
    o("R9", pe + "ANTES: R0 otra vez; la segunda tanda sólo cabe si el tope es de 32,34 $ o más (con 40 $ cabe; con 30 $ el "
                 "lanzador se niega con «no cabe en el tope» sin gastar). Autorización de la SEGUNDA TANDA (E1) (sin red) · "
                 "palabras de Adrián en lugar de %s" % EO.PLANTILLA, O["9"])
    o("R10", pe + "SEGUNDA TANDA · E1: 5 llamadas NUEVAS a Bedrock (N=5) → …/corridas/C2_E1. Pide la ESCALERA_C2.json de "
                  "ESTA escalera (%s) en PENDIENTE_E1 y con el mismo mensajes.json" % N["esc0"].name,
      con_registro(O["10"], LOGS / "ordenR10_C2_E1_reglaB.out", "R10"))
    o("R10b", pe + "tokens reales de E1 (sin red); sale 1 → PARAR", O["10b"])
    o("R11", pe + "validar E1 (sin red): validas y codigos", O["11"])
    o("R12", pe + "registro §22 de E1 (sin red)", O["12"])
    o("R13", pe + "escalera con las dos tandas: 8 de 10 (sin red), en carpeta nueva (%s) → OK (R14b y R15) | FALLIDA (fin: "
                  "decírselo a Adrián; no se reconstruye) | REPETIR_TANDA_TRANSPORTE (R13T1–R13T5) · si hubo repetición "
                  "de E0 (R8T), NO ésta: la «R13tras8T»" % N["esc1"].name, O["13"])
    o("R13tras8T", "(sólo si hubo R8T y la R8T6 dio PENDIENTE_E1, en lugar de la R13) escalera con las dos tandas, la 1 con "
                   "su repetición → OK | FALLIDA | REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián", O["13tras8T"])
    r1 = "(sólo si la R13 dio REPETIR_TANDA_TRANSPORTE) "
    o("R13T1", r1 + "autorización de la repetición 1 de E1 (sin red) · palabras de Adrián en lugar de %s" % EO.PLANTILLA, O["13T1"])
    o("R13T2", r1 + "repetición 1 de E1: 5 llamadas NUEVAS (N=5), con su propia reserva (5,22 $)",
      con_registro(O["13T2"], LOGS / "ordenR13T2_C2_E1_rep1_reglaB.out", "R13T2"))
    o("R13T2b", r1 + "tokens reales de la repetición de E1 (sin red); sale 1 → PARAR", O["13T2b"])
    o("R13T3", r1 + "validar la repetición de E1 (sin red)", O["13T3"])
    o("R13T4", r1 + "registro §22 de la repetición de E1 (sin red)", O["13T4"])
    o("R13T5", r1 + "escalera con E0 y E1 anulada + su repetición (sin red) → OK | FALLIDA | otra vez "
                    "REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián", O["13T5"])
    o("R14a", "(sólo si la R8 —o la R8T6— dio OK) diagnóstico sobre D3 de la C2 nueva y de la C3 de Kimi K2.5 (sin red; "
              "sólo agregados; son cifras de SELECCIÓN, no de confirmación). Lee la política vigente de cada escalera por "
              "su sha; no pisa su salida", diag(N["esc0"] / "ESCALERA_C2.json", ""))
    o("R14b", "(sólo si la R13 —o R13tras8T, o R13T5— dio OK, en lugar de la R14a) lo mismo, con la escalera de las dos "
              "tandas", diag(N["esc1"] / "ESCALERA_C2.json", "_E1"))
    o("R15", "al terminar (sin red): presupuesto (lo reservado en gasto.jsonl y lo que queda)", O["14"])

    S += ["", "", "# ============================== VÍA 2 · alias nuevo «%s» (de kimi-k2.5 no se toca nada) ==============================" % ALIAS2,
          "# Después de R0, (Q1), R1 y R2. NO se hacen R2a–R2g ni R3–R15: las órdenes de la sonda, las tandas y la escalera las",
          "# ESCRIBE prepara_modelo.py en %s/ordenes_C2_%s.txt, con la numeración de siempre (0–14)." % (D2, ALIAS2),
          "# Cuesta UNA llamada más (la sonda del alias nuevo, con su propio sí de Adrián). NADA de esto se ha ejecutado ni",
          "# ensayado: prepara_modelo.py lee c2c3_terra/…/resultado_1.json y este encargo no podía pasarlo por ningún programa."]
    o("RA1", "preparar el alias nuevo (sin red): crea %s/ con sus ocho configuraciones, su lanzador (con los sha de HOY: el "
             "llm_comun.py de la regla B), sus órdenes y su manifiesto. De kimi-k2.5 no toca nada" % D2,
      "%s %s --modelo %s --alias %s --nombre \"%s\"" % (PY_LANZA, GUIONES / "prepara_modelo.py", V["modelo"], ALIAS2, V["nombre"]))
    o("RA2", "comprobar su lanzador (sin red, sólo lee): fija el llm_comun.py vivo, que es el de huellas, y sus anclas casan",
      "%s lanzador --alias %s --sha-config no-comparar" % (hp, ALIAS2))
    o("RA3", "comprobar que su configuración «pleno» pide LO MISMO al modelo que la de kimi-k2.5 (la de la sonda de las "
             "21:27 y la de C3): sólo pueden diferir apuntes (claves que empiezan por «_»: se espera _que_mantle y "
             "_ajustes_mantle.base, donde va escrito el alias). MISMA_PETICION tiene que ser true; si no, sale 3 → PARAR",
      "%s compara-config --a %s --b %s" % (hp, CFG, cfg2))
    o("RA4", "ensayo en seco del alias nuevo (sin red). AVISO DOBLE: el de H3 (tope de 20 $ escrito dentro) y que su bloque "
             "PREPARACIÓN supone que el alias es el del modelo por defecto (ensayo_seco_mantle.py l.346–351, l.358–375 y "
             "l.1477–1487: prepara_modelo.py --modelo ID sin --alias vuelve a «kimi-k2.5»): tampoco puede dar «N de N». "
             "Mismas tres salidas que en la R2c; decide Adrián",
      "( set -C; %s -B %s --alias %s > %s 2>&1 ); rc=$?; echo \"RA4 · rc=$rc\"; /usr/bin/grep -c '^PASA' %s; "
      "/usr/bin/grep '^FALLA' %s; /usr/bin/tail -n 1 %s" % (
          PY, GUIONES / "ensayo_seco_mantle.py", ALIAS2, RB / "ensayo_seco" / "ensayo_de_la_casa_alias_nuevo.out",
          RB / "ensayo_seco" / "ensayo_de_la_casa_alias_nuevo.out", RB / "ensayo_seco" / "ensayo_de_la_casa_alias_nuevo.out",
          RB / "ensayo_seco" / "ensayo_de_la_casa_alias_nuevo.out"))
    o("RA5", "seguir, una a una, las órdenes 0–14 que prepara_modelo.py ha escrito para el alias nuevo: 1–2 (autorización "
             "y SONDA: 1 llamada), 2b, 2c, 3–8 (primera tanda y escalera) y, con PENDIENTE_E1, 9–13. Todo queda en "
             "%s/real/C2/ (carpeta nueva)" % D2, "/bin/cat %s" % (D2 / ("ordenes_C2_%s.txt" % ALIAS2)))
    o("RA6", "(con la escalera del alias nuevo en OK) diagnóstico sobre D3 de la C2 nueva (alias nuevo) y de la C3 de "
             "kimi-k2.5 · con OK tras E1, cambiar escalera_C2 por escalera_C2_E1",
      "%s %s --vista %s --sha256-vista %s --escalera-c2 %s --escalera-c3 %s --salida %s"
      % (PY, GUIONES / "diag_D3.py", VISTA_D3, SHA_D3, D2 / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json", ESC_C3,
         D2 / "real" / ("DIAG_D3_%s_C2_y_C3_de_%s.json" % (ALIAS2, ALIAS))))
    return "\n".join(S) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=str(RB / "ORDENES_REGLA_B.txt"))
    a = ap.parse_args()
    n = autocomprueba()
    t = texto(n)
    Path(a.salida).write_text(t, encoding="utf-8")
    print("AUTOCOMPROBACIÓN: %d órdenes idénticas a las de escribe_ordenes_mantle.ordenes() · escrito %s · sha256 %s · %d líneas"
          % (n, a.salida, hashlib.sha256(t.encode("utf-8")).hexdigest(), t.count("\n")))


if __name__ == "__main__":
    main()
