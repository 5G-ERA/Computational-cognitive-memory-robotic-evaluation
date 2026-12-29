#!/usr/bin/env python3
"""Escribe el ACTA DE EVALUACIÓN (lista blanca) · RONDA 6, 26-nov-2026 (REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md).

Se escribe UNA vez, antes de la fase 8, en la máquina (gpuedge), y la revisa Adrián: imprime el acta en texto llano y su
sha256. Ese sha se apunta FUERA de las máquinas (vault, registro DCA, tablón) y es el que se teclea después en
congela.py, el bucle, la prueba previa y analiza_runtime (--acta RUTA --acta-sha SHA). No pisa un acta que ya existe.

No decide nada: qué artefactos, qué rango, qué lotes y qué valores de entorno son los de la evaluación lo dice quien la
escribe, con los argumentos. Lo que sí hace es COMPROBAR, antes de escribir, y negarse si algo no casa:
  · cada fichero que congela.py exigirá (politica_de_trabajo.exigidos: código del runtime, bancos montados, guiones,
    mundo, c25/, comun/, llm_comun.py, configuración, rango, artefactos, corridas, manifiesto del C2.5) entra con su sha;
    además params/MANIFIESTO.json y los params de los candidatos de los lotes, el cyclone de cada banco, la preparación y
    el CCM de C2/C3, los lotes y sus listas, y el setup.bash de ROS (y de teb_ws, si existe);
  · C2/C3 (rt/procedencia.corrida_v6): corrida REAL con su autorización, config_base y configs_por_llamada, modelo que
    coincide en cada llamada válida, la preparación (manifiesto y mensajes) que la produjo, consenso.json con el sha de la
    política, y la política REHECHA desde los llamada_k.txt (llm_comun, sin modelo ni red) con el mismo sha; la carpeta
    ENTERA de la corrida entra por su árbol;
  · C2.5: --c25-sha tecleado = el joblib = su C25_CONGELADO.json; el umbral, la regla y la versión de rasgos del manifiesto;
  · ninguna ruta ni artefacto marcado como falso o sintético (rt/falsas.py, segunda capa);
  · tipo «evaluacion» exige además: el C2.5 v2 (2a7d854c…f5fd), los mensajes v2 (C2 fdb7dd9e…, C3 574ccf37…), el ancla de
    D4 de la recogida v2 si hay trabajos sellados, y PY_RT ejecutable que no sea «python3».
De D4 sólo entran el sha del tar, el ancla y la receta con que el lector único genera las posiciones (tecleados): ningún
fichero de D4 se abre ni se resume.

RONDA 7 (26-nov-2026, REVISION_RONDA6 R1–R4 e I169; runtime_humo/RONDA7.md):
  · el acta dice QUÉ SE CUENTA: muestra.conjunto, cada ensayo una vez (rt/acta.py), con su trial_id (= el nombre del
    trabajo), su lista y su línea de lote, su política, su destino y su máquina (la del nombre del lote). Se niega si un
    trabajo, un trial_id o una lista se repiten en un lote o entre lotes, si una lista abierta no tiene UNA línea, o si su
    trial_id no es el del nombre del trabajo (R2);
  · --tipo prueba sólo con --es-prueba (y --es-prueba sólo con prueba);
  · --tipo evaluacion exige además (R4):
      - --vista-d2a: la vista D2-A de la recogida v2 por su sha (3ad4e5cb…); con ella se REHACEN el rango probado y los
        límites de incertidumbre (rt/config.rangos_desde_vista, p99) y tienen que ser los de --rango y --runtime-config,
        número a número; la configuración tiene que nombrar la vista por su sha;
      - guarda_incertidumbre_aplica_a_B1 = true en la configuración (I169, Renxi 26-nov);
      - el tar de D4 = el de d4/config_d4.json (d8086dfb…) y el ancla de la recogida v2;
      - ninguna lista suelta: las listas de la evaluación salen de D4 con el lector único. Hoy NO se puede comprobar que
        una lista sellada salga del lector sin abrir D4, así que la evaluación exige que las genere el propio bucle con el
        lector en el momento; eso NO está hecho (lo decide quien lleva D4): con lotes de listas, la evaluación se niega;
  · el resumen impreso lleva el sha completo y el contenido del rango y de la configuración (σpos, σθ), el rango rehecho
    desde D2-A, el sha de cada árbol de código y los identificadores de las listas de cada lote.

RONDA 8 (26/27-nov-2026, REVISION_RONDA7 V1, V2 y las listas de D4; runtime_humo/RONDA8.md) · --tipo evaluacion exige,
ANTES de mirar nada más:
  · V1: la configuración revisada por valor (rt/acta.comprueba_config_eval: el sha del fichero, los campos que deciden uno
    a uno y el sha de los valores efectivos) y --holgura-zona cruce (la regla de éxito con que se etiquetaron D2-A y D3 en
    la recogida v2, rt/acta.HOLGURA_ZONA_EVAL);
  · V2: las cuatro políticas (--politica B1, C2.5, C2 y C3);
  · D4: --d4-generado (ningún --lote: las listas, los lotes y el conjunto los genera el bucle con lector_d4.py listas desde
    el tar sellado) con --d4-tar-sha d8086dfb…, --d4-ancla 49bc51cb… y --d4-ensayos 202; el acta lleva el sha de la receta
    (lector_d4.py, plan_lazo.py, config_d4.json), del tar y del ancla y el número de ensayos, y nada de D4.
  · El acta lleva «config_efectiva» (rt/config.valores) y su sha, y el resumen imprime todos sus campos.
  Con --tipo prueba: --d4-generado vale con un tar FALSO (…SINTETICA….tar, --d4-tar-prueba y --d4-registro-prueba); con
  --lote, --exige-diseno exige el producto completo (cada ensayo en cada política del acta una vez).

RONDA 9 (27-nov-2026, REVISION_RONDA8 y la C3 real FALLIDA; runtime_humo/RONDA9.md):
  · --fallida COND=ESCALERA_<COND>.json (C2, C2.5 o C3; nunca B1): la condición no se construyó. Sólo PROBADA
    (rt/acta.veredicto_fallida): el ESCALERA tiene que ser EL de la corrida real (sha fijado por valor en
    rt/acta.FALLIDAS_REVISADAS; una copia byte a byte vale), decir FALLIDA o NO_CONSTRUIBLE de esa condición y no ser una
    prueba sintética. El acta lo apunta en «fallidas» (sha, veredicto, motivo, corrida real) y el ESCALERA entra en la lista
    blanca. En una evaluación, las cuatro = las --politica + las --fallida, y el diseño (y las listas que genera el bucle)
    son las construidas. Sin su veredicto, una política que falta sigue sin valer;
  · --tipo evaluacion: la receta de D4 (lector_d4.py, plan_lazo.py, config_d4.json) tiene que ser rt/acta.RECETA_EVAL.

RONDA 11 (27-nov-2026, REVISION_RONDA10 G1 y G2; runtime_humo/RONDA11.md):
  · la receta lleva también d4/evalua_131.py (el único conductor del §13.1);
  · LA ETIQUETA DE D4, en el acta («etiquetado_d4»): --d4-etiqueta-guiones DIR (la carpeta con los seis guiones de la
    recogida: analiza_rc, analiza_v3, salud_rc, vista_politica, sella_rc y huella_b1; en gpuedge, rv_guiones), --d4-etiqueta-mapas
    MAPAS.json ({máquina: {"MUNDO_B1": yaml, "MAPA_NAV": yaml}}) y --d4-etiqueta-python PY (el python con que se etiqueta; en
    la recogida, el python3 del sistema). Los seis guiones, cada yaml y la imagen que nombra ENTRAN EN LA LISTA BLANCA: es
    una ampliación DECLARADA (no son código del runtime ni los exige congela.py; los congela el manifiesto del lector). Del
    intérprete se apuntan la ruta, el binario real y su sha, y Python, numpy, yaml y PIL (preguntados con -I y el entorno
    vacío del lector). Con --tipo evaluacion es obligatoria y tiene que ser la fijada por valor en rt/acta.py.

RONDA 12 (27-nov-2026, REVISION_RONDA11 §2.3; runtime_humo/RONDA12.md):
  · «entorno» lleva py_rt_sha256, el sha del binario real del PY_RT (además de py_rt_real): d4/evalua_131.py, el conductor
    del §13.1, exige correr con ese PY_RT (la ruta del acta, su binario real y ese sha) antes de gastar la evaluación.

RONDA 13 (27-nov-2026, REVISION_RONDA12 §4.4; runtime_humo/RONDA13.md):
  · «revisados» {fichero, sha256}: el FICHERO DE REVISADOS (por defecto runtime/revisados.json, al lado de este programa;
    --revisados RUTA para otro), esquema «revisados/1», fijado por su sha y en la lista blanca. Sustituye a la constante
    REVISADOS_RONDA9 de rt/acta.py (un fichero no puede llevar su propio sha). Con --tipo evaluacion es obligatorio.

RONDA 14 (27-nov-2026, decisiones de Adrián de las 11:20; runtime_humo/RONDA14.md):
  · «decisiones»: las cinco decisiones de Adrián del 27-nov-2026 a las 11:20 (2: «una vez» = una evaluación por registro, que no se
    borra ni se mueve; 3: revisados.json lo escribe el revisor y lo firma Adrián; 4: Python 3.10 frente al 3.11 del C2.5, se apunta
    y no para; 5: el fallo de la política cuenta como «no cruza»; 6: X6, denominador común con línea SECUNDARIA), copiadas POR
    VALOR de rt/acta.DECISIONES_EVAL en TODA acta (evaluación y prueba). No hay argumento para cambiarlas: las fija el código.
  · El orden del procedimiento real (quién escribe qué, y la apertura del §13.1 antes del §13.2) está en
    runtime/PROCEDIMIENTO_ACTA.md.

RONDA 15 (27-nov-2026, REVISION_RONDA14 G1–G4 y la C3 de la regla A; runtime_humo/RONDA15.md):
  · C3 es POLÍTICA (--politica C3=…, --prep C3=…, --ccm C3=…, --mensajes-sha C3=…). La C3 FALLIDA de las 00:43 (regla anterior) va
    con --historica C3=ESCALERA_C3.json (el de escalera_C3_E1, sha 141ace07…): registro histórico declarado, no condición. En una
    evaluación, --fallida de una condición sustituida (FALLIDAS_REVISADAS[..]["sustituida"]) se niega, y sin --historica también;
  · --documento-c3 RUTA (×3): DESVIACION_RECORTE_C3.md, INFORME_C3_RECORTE.md y el ESCALERA_C3.json de la regla A, por su sha
    (rt/acta.DOCUMENTOS_C3_REGLA_A), a la lista blanca; obligatorios en una evaluación con C3;
  · --llm-comun-validada COND=RUTA: si la corrida de COND se validó con OTRO llm_comun que el desplegado, RUTA es ESE fichero (en
    gpuedge, llm/llm_comun.py.antes_20261127g). Sólo vale la pareja fijada en rt/procedencia.LLM_COMUN_EQUIVALENTES (hoy C2:
    155d9fc0… → fcd36798…) y si rt/procedencia.equivalencia_llm demuestra que el código de C2 es idéntico byte a byte. El acta
    lo apunta en «llm_comun_validacion» y el fichero entra en la lista blanca. Cada corrida lleva «llm_comun_sha256»;
  · en una evaluación, la C2 y la C3 son las de sus escaleras reales (rt/acta.POLITICAS_LLM_EVAL);
  · «aclaraciones» (rt/acta.ACLARACIONES_EVAL, del agente, no de Adrián) y «procedimiento» (--procedimiento RUTA, por defecto
    runtime/PROCEDIMIENTO_ACTA.md al lado de este programa: G3, m4), los dos en toda acta.

RONDA 16 (27-nov-2026, REVISION_RONDA15 y las decisiones posteriores del ancla; runtime_humo/RONDA16.md):
  · «decisiones» con el texto literal de runtime/DECISIONES_LITERAL_ANCLA.md (comillas angulares), y «decisiones_posteriores»
    (rt/acta.POSTERIORES_EVAL: la regla A de Adrián de las 12:48, I174 de Renxi de las 12:54 —acepta Holm; la familia, desde la
    RONDA 18, la del §21 del protocolo del 24-nov— y la
    lectura del §13.1, propuesta del agente sin respuesta en contra), por valor, en toda acta. No hay argumento para cambiarlas.

RONDA 17 (27-nov-2026, REVISION_RONDA16; runtime_humo/RONDA17.md):
  · «por_defecto» (rt/acta.POR_DEFECTO_EVAL: los cuatro valores por defecto del agente principal que Adrián dejó en pie —las
    comillas de código de la decisión 3, C3 en el §13.1, el rango de D2-A 6134b7f6…5a51 con n 318 y la fuente de las decisiones
    sin la frase escrita para una prueba—; NO son palabra de Adrián), por valor, en toda acta. No hay argumento para cambiarlos.

RONDA 18 (27-nov-2026, m4 de REVISION_RONDA17; runtime_humo/RONDA18.md):
  · RONDA 19 (m3, m4 de REVISION_RONDA18): en «revisados» van CUATRO (rt/acta.py, informe_fase8.py, d4/lector_d4.py y
    rt/metricas.py); con --tipo evaluacion, si el sha de ahora de uno de los cuatro no es el del fichero, PARA antes de escribir.
  · el fichero de revisados puede llevar el conductor del §13.1 APARTE, en «tambien_revisado» {"d4/evalua_131.py": sha}, nunca en
    «revisados»; si lo lleva, tiene que ser el de rt/acta.RECETA_EVAL (rt/acta.comprueba_tambien_revisado), o PARA.

RONDA 21 (28-nov-2026, D3′ de Adrián, 28-nov 11:25; runtime_humo/RONDA21.md):
  · «fase8_maquinas» (rt/acta.FASE8_MAQUINAS_EVAL: gpuedge 4 bancos en el anfitrión; la A6000 8 contenedores --cpus 2 de la imagen del
    banco POR SU ID, montaje y usuario), por valor, en toda acta. En una evaluación, los --banco son los DOCE: rvg_1…rvg_4 y
    rva_1…rva_8, éstos como carpetas de gpuedge con el código de cada banco de la A6000 (lo que se despliega allí byte a byte y adonde
    vuelven sus sellados). No hay argumento para cambiarla.

RONDA 23 (28-nov-2026, G1 de REVISION_RONDA22; runtime_humo/RONDA23.md):
  · ANTES de escribir, el acta que va a salir pasa por lo mismo que mira la puerta de lectura (rt/acta.comprueba_cargada, la que usa
    rt/acta.lee): si ninguna puerta la leería (en una evaluación, por ejemplo, con --banco que no son los doce), NO se escribe y PARA.
    Si después de escribirla lee la rechaza igual, se BORRA y PARA. Nunca queda en disco un acta que no se lee. Se escribe con «x»:
    nunca se pisa un fichero.

RONDA 24 (28-nov-2026, cambio de modelo externo y regla B de C2; runtime_humo/RONDA24.md):
  · el modelo externo de C2 y C3 es Kimi K2.5 de Amazon Bedrock (moonshotai.kimi-k2.5, bedrock-mantle), las dos con la configuración
    «pleno» (a3b62a18…): «modelo_externo» (rt/acta.MODELO_EXTERNO_EVAL) va por valor en TODA acta, y en una evaluación la puerta de
    lectura exige que todas las tandas de C2 y de C3 sean de ese modelo y de esa configuración. gpt-oss, sólo como historia:
    «politicas_sustituidas» (rt/acta.POLITICAS_SUSTITUIDAS_EVAL), por valor, en toda acta. No hay argumento para cambiarlos;
  · --documento-modelo RUTA (×6): DESVIACION_MANTLE.md, INFORME_K25.md, DESVIACION_REGLA_B.md, AUTORIZACION_ADRIAN_2026-11-28_regla_B.md
    y las dos escaleras nuevas (la ESCALERA_C2.json de la regla B y la ESCALERA_C3.json de Kimi K2.5), por su sha
    (rt/acta.DOCUMENTOS_MODELO_EVAL), a la lista blanca; obligatorios en una evaluación con C2 o C3;
  · --historica C2=ESCALERA_C2.json (el de escalera_C2_E1, sha ced7f602…): la C2 de Kimi K2.5 FALLIDA con la regla de antes, registro
    histórico, como la C3 fallida de gpt-oss (--historica C3=…, sha 141ace07…). En una evaluación hacen falta las dos;
  · en una evaluación el llm_comun desplegado es el de la regla B (rt/acta.LLM_COMUN_EVAL, 91ef27af…). La pareja de hoy es la de C3:
    --llm-comun-validada C3=<el llm_comun de antes, fcd36798…; en gpuedge, llm/llm_comun.py.antes_20261128r>. La C2 se validó con el
    desplegado: no lleva --llm-comun-validada (y no se admite);
  · los tres --documento-c3 de la regla A siguen (la desviación, vigente; el informe y la escalera de entonces, sólo históricos).

Ejemplo (la orden ENTERA, con las rutas de gpuedge, está en runtime/PROCEDIMIENTO_ACTA.md, paso 5; ésta es su forma; $K =
$V/c2c3_mantle/kimi-k2.5/real, $L = $V/c2c3_local):
  $A/venv_c25/bin/python -B $A/rt_runtime/escribe_acta.py --salida $S/actas/acta_evaluacion.json --tipo evaluacion \
      --nota "…" --rt $A/rt_runtime --runtime-config $A/rt_runtime/config_runtime_p99_D2A.json --rango RANGO.json \
      --rango-origen "D2-A p99" --vista-d2a VISTA_D2A.jsonl --banco $A/rvg_1 … --guiones $A/rv_guiones --holgura-zona cruce \
      --py-rt $A/venv_c25/bin/python --politica B1 --politica C2.5=$A/c25/congelado_E0/c25_congelado.joblib --c25-sha SHA \
      --politica C2=$K/C2/corridas/C2_E0/politica_consenso_C2.json --prep C2=PREP_C2 --mensajes-sha C2=fdb7dd9e… \
      --historica C2=$K/C2/escalera_C2_E1/ESCALERA_C2.json \
      --politica C3=$K/C3/corridas/C3_E0/politica_consenso_C3.json --prep C3=PREP_C3_RECORTE --ccm C3=CCM \
      --mensajes-sha C3=574ccf37… --llm-comun-validada C3=$A/llm/llm_comun.py.antes_20261128r \
      --historica C3=$L/real/C3/escalera_C3_E1/ESCALERA_C3.json \
      --documento-c3 … (×3) --documento-modelo … (×6) --llm-comun-sha 91ef27af… --d4-generado --d4-tar-sha d8086dfb… \
      --d4-ancla 49bc51cb… --d4-ensayos 202 --d4-etiqueta-guiones $A/rv_guiones --d4-etiqueta-mapas MAPAS.json \
      --d4-etiqueta-python /usr/bin/python3 --revisados $A/rt_runtime/revisados.json --procedimiento $A/rt_runtime/PROCEDIMIENTO_ACTA.md
"""
import argparse, json, os, re, socket, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import politica_de_trabajo as PT          # noqa: E402  (exigidos, falsas)
from rt import acta as AC, procedencia as PR, falsas as FA   # noqa: E402


def para(m):
    sys.exit("NO se escribe el acta: %s" % m)


def pares(lista, que):
    out = {}
    for x in lista or []:
        k, _, v = x.partition("=")
        if not v:
            para("%s %r: tiene que ser COND=VALOR" % (que, x))
        out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True); ap.add_argument("--tipo", choices=AC.TIPOS, required=True)
    ap.add_argument("--nota", required=True); ap.add_argument("--rt", required=True)
    ap.add_argument("--runtime-config", required=True); ap.add_argument("--rango", required=True)
    ap.add_argument("--rango-origen", required=True)
    ap.add_argument("--banco", action="append", required=True); ap.add_argument("--guiones", required=True)
    ap.add_argument("--mundo-b1"); ap.add_argument("--politica", action="append", required=True)
    ap.add_argument("--c25-sha"); ap.add_argument("--prep", action="append"); ap.add_argument("--ccm", action="append")
    ap.add_argument("--mensajes-sha", action="append"); ap.add_argument("--llm-comun-sha")
    ap.add_argument("--lote", action="append")                               # RONDA 8: no en una evaluación
    ap.add_argument("--d4-tar-sha"); ap.add_argument("--d4-ancla"); ap.add_argument("--d4-receta")
    ap.add_argument("--holgura-zona", choices=("cruce", "todo"), required=True)
    ap.add_argument("--py-rt", required=True); ap.add_argument("--rt-memo")
    ap.add_argument("--es-prueba", action="store_true"); ap.add_argument("--vista-d2a")        # RONDA 7
    ap.add_argument("--d4-generado", action="store_true"); ap.add_argument("--d4-ensayos", type=int)   # RONDA 8
    ap.add_argument("--d4-tar-prueba"); ap.add_argument("--d4-registro-prueba"); ap.add_argument("--exige-diseno", action="store_true")
    ap.add_argument("--fallida", action="append")                            # RONDA 9: COND=ESCALERA_<COND>.json
    ap.add_argument("--d4-etiqueta-guiones"); ap.add_argument("--d4-etiqueta-mapas"); ap.add_argument("--d4-etiqueta-python")   # RONDA 11
    ap.add_argument("--revisados")                                            # RONDA 13: el fichero de revisados
    ap.add_argument("--historica", action="append")                           # RONDA 15: COND=ESCALERA de la regla anterior
    ap.add_argument("--llm-comun-validada", action="append")                  # RONDA 15: COND=llm_comun con que se validó
    ap.add_argument("--documento-c3", action="append")                        # RONDA 15: los papeles de la regla A de C3
    ap.add_argument("--documento-modelo", action="append")                    # RONDA 24: los papeles del modelo externo y de la regla B
    ap.add_argument("--procedimiento")                                        # RONDA 15: PROCEDIMIENTO_ACTA.md
    a = ap.parse_args()
    if os.path.exists(a.salida):
        para("%s ya existe: un acta no se pisa" % a.salida)
    ev = a.tipo == "evaluacion"
    if (a.tipo == "prueba") != bool(a.es_prueba):                    # RONDA 7 (menor 1)
        para("un acta de tipo «prueba» sólo con --es-prueba, y --es-prueba sólo con --tipo prueba")
    # ---------------------------------------------------------------- RONDA 8: lo de la evaluación POR VALOR, lo primero
    pols_pedidas = [p.partition("=")[0] for p in a.politica]
    fall = pares(a.fallida, "--fallida")                               # RONDA 9: la condición fallida, sólo probada
    fall_info = {}
    for c, r in sorted(fall.items()):
        if c in pols_pedidas:
            para("%s está en --politica y en --fallida: o se construye o es fallida" % c)
        info, m = AC.veredicto_fallida(c, os.path.abspath(r))
        if m:
            para("--fallida %s=%s: no está probada (RONDA 9): %s" % (c, r, "; ".join(m)))
        fall_info[c] = (os.path.abspath(r), info)
    hist = pares(a.historica, "--historica"); hist_info = {}            # RONDA 15: el registro histórico
    for c, r in sorted(hist.items()):
        rev = AC.FALLIDAS_REVISADAS.get(c) or {}
        if not rev.get("sustituida"):
            para("--historica %s: su veredicto revisado no está sustituido (rt/acta.FALLIDAS_REVISADAS): si no se construye, es --fallida" % c)
        if c not in pols_pedidas or c in fall:
            para("--historica %s: la condición tiene que ir como --politica (la regla nueva), no fallida" % c)
        info, m = AC.veredicto_fallida(c, os.path.abspath(r))
        if m:
            para("--historica %s=%s: no está probada: %s" % (c, r, "; ".join(m)))
        hist_info[c] = (os.path.abspath(r), info)
    if ev:
        m = AC.comprueba_config_eval(a.runtime_config)
        if m:
            para("acta de evaluación: la configuración %s no es la revisada (V1, fijada por valor en rt/acta.py): %s" % (
                a.runtime_config, "; ".join(m)))
        if a.holgura_zona != AC.HOLGURA_ZONA_EVAL:
            para("acta de evaluación: --holgura-zona %s y la regla de éxito con que se etiquetaron D2-A y D3 en la recogida v2 "
                 "es «%s» (V1)" % (a.holgura_zona, AC.HOLGURA_ZONA_EVAL))
        if sorted(pols_pedidas + list(fall)) != sorted(AC.POLITICAS_EVAL) or len(set(pols_pedidas)) != len(pols_pedidas) \
                or "B1" not in pols_pedidas:
            para("acta de evaluación: el diseño exige las cuatro políticas %s sobre cada ensayo de D4, B1 incluido (V2, I169), "
                 "cada una construida (--politica) o FALLIDA con su veredicto (--fallida, RONDA 9); se piden %s%s" % (
                     list(AC.POLITICAS_EVAL), pols_pedidas, " y fallidas %s" % sorted(fall) if fall else ""))
        if a.lote or not a.d4_generado:
            para("acta de evaluación: ningún --lote (nunca listas sueltas): --d4-generado, y el bucle genera listas, lotes y "
                 "conjunto con lector_d4.py listas desde el tar sellado")
        if a.d4_tar_sha != AC.D4_TAR or a.d4_ancla != AC.D4_ANCLA or a.d4_ensayos != AC.D4_ENSAYOS:
            para("acta de evaluación: --d4-tar-sha, --d4-ancla y --d4-ensayos tienen que ser los de la recogida v2 (%s…, %s…, "
                 "%d)" % (AC.D4_TAR[:16], AC.D4_ANCLA[:16], AC.D4_ENSAYOS))
        if a.d4_tar_prueba or a.d4_registro_prueba or a.exige_diseno:
            para("acta de evaluación: --d4-tar-prueba, --d4-registro-prueba y --exige-diseno son sólo de prueba")
    if a.d4_generado and a.lote:
        para("--d4-generado y --lote no van juntos: con --d4-generado el conjunto lo genera el bucle")
    if not a.d4_generado and not a.lote:
        para("hace falta --lote (o, para D4, --d4-generado)")
    if a.d4_generado and not ev and not (a.d4_tar_prueba and a.d4_registro_prueba and "sintetic" in os.path.basename(a.d4_tar_prueba).lower()):
        para("--d4-generado en un acta de prueba: hacen falta --d4-tar-prueba (un tar …SINTETICA….tar, FALSO) y --d4-registro-prueba")
    D = os.path.dirname(os.path.abspath(a.salida)); RT = os.path.abspath(a.rt)
    # ---------------------------------------------------------------- RONDA 7 (R4, I169): el rango y la configuración de D2-A
    # RONDA 8: antes de las políticas (sólo usa la configuración, el rango y la vista), para que se compruebe también
    # cuando una evaluación se para después por las corridas
    cfg = json.load(open(a.runtime_config)); rg = json.load(open(a.rango))
    if ev and cfg.get("guarda_incertidumbre_aplica_a_B1") is not True:
        para("acta de evaluación: la configuración tiene que traer guarda_incertidumbre_aplica_a_B1 = true (I169, Renxi 26-nov)")
    if ev and not a.vista_d2a:
        para("acta de evaluación: hace falta --vista-d2a (la vista D2-A de la recogida v2, sha %s…) para rehacer el rango" % AC.VISTA_D2A_SHA[:16])
    d2 = None
    if a.vista_d2a:
        vs = PR.sha(a.vista_d2a)
        if vs != AC.VISTA_D2A_SHA:
            para("--vista-d2a %s tiene sha %s y la vista D2-A de la recogida v2 es %s" % (a.vista_d2a, vs[:16], AC.VISTA_D2A_SHA[:16]))
        from rt import config as CF
        rh = CF.rangos_desde_vista([json.loads(l) for l in open(a.vista_d2a) if l.strip()], pct=99.0)
        malos = []
        if cfg.get("sigma_pos_max") != rh["sigma_pos_max"] or cfg.get("sigma_yaw_max") != rh["sigma_yaw_max"]:
            malos.append("la configuración dice σpos %r σθ %r y desde la vista salen %r y %r" % (
                cfg.get("sigma_pos_max"), cfg.get("sigma_yaw_max"), rh["sigma_pos_max"], rh["sigma_yaw_max"]))
        if AC.VISTA_D2A_SHA not in str(cfg.get("guarda_incertidumbre_origen")):
            malos.append("la configuración no nombra la vista D2-A por su sha en guarda_incertidumbre_origen")
        if (rg.get("rango") if isinstance(rg, dict) else None) != rh["rango"]:
            malos.append("el rango %s dice %s y desde la vista sale %s" % (a.rango, json.dumps((rg or {}).get("rango")), json.dumps(rh["rango"])))
        if malos and ev:
            para("acta de evaluación: el rango o la configuración no son los de D2-A: %s" % "; ".join(malos))
        d2 = dict(vista=os.path.relpath(os.path.abspath(a.vista_d2a), D), vista_sha256=vs, procedimiento=rh["procedimiento"], n=rh["n"],
                  sigma_pos_max=rh["sigma_pos_max"], sigma_yaw_max=rh["sigma_yaw_max"], rango=rh["rango"], comprobado=not malos,
                  no_casa=malos or None)
    relA = lambda r: os.path.relpath(os.path.abspath(r), D)
    relR = lambda r: os.path.relpath(os.path.abspath(r), RT)
    if os.path.realpath(D) == os.path.realpath(RT) or os.path.realpath(D).startswith(os.path.realpath(RT) + os.sep):
        para("el acta no va dentro del runtime (%s): entraría en su propio código" % RT)
    pols = {}
    for p in a.politica:
        nom, _, rutas = p.partition("=")
        if nom not in ("B1", "C2.5", "C2", "C3"):
            para("política %r desconocida" % nom)
        pols[nom] = [os.path.abspath(r) for r in rutas.split(",") if r]
    preps, ccms, msgs = pares(a.prep, "--prep"), pares(a.ccm, "--ccm"), pares(a.mensajes_sha, "--mensajes-sha")
    mundo = os.path.abspath(a.mundo_b1 or os.path.join(a.banco[0], "mapa_fino", "mapa_25mm_vano.yaml"))
    M = dict(politicas={p: [relR(r) for r in v] for p, v in pols.items()}, runtime_config=relR(a.runtime_config), rango=relR(a.rango),
             bancos=[relR(b) for b in a.banco], guiones=relR(a.guiones), mundo_b1=relR(mundo))
    fa = PT.falsas(M, RT)
    if fa:
        para("artefacto o rango marcado como FALSO o sintético: %s" % fa)
    try:
        ex = PT.exigidos(M, RT)
    except PT.NoCasa as e:
        para(str(e))
    fich = {os.path.normpath(f): m for f, m in ex.items()}
    if a.vista_d2a:
        fich[os.path.normpath(os.path.abspath(a.vista_d2a))] = "vista D2-A (origen del rango y de los límites; sólo su sha)"
    A = dict(esquema=AC.ESQUEMA, tipo=a.tipo, nota=a.nota, escrito=time.strftime("%F %T %Z"), maquina=socket.gethostname(),
             escritor=dict(fichero="escribe_acta.py", sha256=PR.sha(os.path.abspath(__file__))), rt=relA(RT),
             politicas={p: [relA(r) for r in v] for p, v in pols.items()}, runtime_config=relA(a.runtime_config), rango=relA(a.rango),
             rango_origen=a.rango_origen, bancos=[relA(b) for b in a.banco], guiones=relA(a.guiones), mundo_b1=relA(mundo))
    A["rango_d2a"] = d2
    if fall_info:                                                     # RONDA 9: la fallida, con su veredicto (y a la lista blanca)
        A["fallidas"] = {}
        for c, (r, info) in sorted(fall_info.items()):
            A["fallidas"][c] = dict(escalera=relA(r), **info)
            fich[os.path.normpath(r)] = "veredicto de la escalera de %s (FALLIDA, no construida)" % c
    if hist_info:                                                     # RONDA 15: el registro histórico (a la lista blanca)
        A["historicas"] = {}
        for c, (r, info) in sorted(hist_info.items()):
            A["historicas"][c] = dict(escalera=relA(r), sustituida=json.loads(json.dumps(AC.FALLIDAS_REVISADAS[c]["sustituida"])),
                                      nota="REGISTRO HISTÓRICO: la %s FALLIDA de la regla anterior; NO es condición" % c, **info)
            fich[os.path.normpath(r)] = "registro histórico de %s (la fallida de la regla anterior, sustituida; RONDA 15; RONDA 24: también la C2 de Kimi K2.5)" % c
    # ---------------------------------------------------------------- C2.5
    if "C2.5" in pols:
        if len(pols["C2.5"]) != 1:
            para("C2.5 lleva UN artefacto (el joblib)")
        if not a.c25_sha or not AC.HEX64.match(a.c25_sha):
            para("con C2.5 hace falta --c25-sha con los 64 caracteres, tecleado")
        try:
            c = PR.c25(pols["C2.5"][0])
        except PR.Rechazo as e:
            para("C2.5: %s" % e)
        if c["sha256"] != a.c25_sha:
            para("--c25-sha %s y el joblib es %s" % (a.c25_sha[:16], c["sha256"][:16]))
        if ev and c["sha256"] != AC.C25_V2_SHA:
            para("acta de evaluación con un C2.5 que no es el v2 de la recogida v2 (%s…)" % AC.C25_V2_SHA[:16])
        mf = json.load(open(c["manifiesto"]))
        fv = (mf.get("rasgos") or {}).get("version")
        if fv != "F_C25_V1":
            para("C2.5: el manifiesto dice rasgos %r (se espera F_C25_V1)" % fv)
        A["c25"] = dict(sha256=c["sha256"], umbral=c["umbral"], regla_umbral=c["regla_umbral"], features_version=fv,
                        manifiesto=relA(c["manifiesto"]), manifiesto_sha256=c["manifiesto_sha256"],
                        registros_entrenamiento=c["registros_entrenamiento"])
    # ---------------------------------------------------------------- C2 / C3
    arboles = {}
    llv = pares(a.llm_comun_validada, "--llm-comun-validada")         # RONDA 15: dos llm_comun
    if set(llv) - (set(pols) & {"C2", "C3"}):
        para("--llm-comun-validada de una condición sin --politica: %s" % sorted(set(llv) - set(pols)))
    if set(pols) & {"C2", "C3"}:
        f = os.path.normpath(os.path.join(RT, "../llm/llm_comun.py"))
        hay = PR.sha(f) if os.path.isfile(f) else None
        if not a.llm_comun_sha or a.llm_comun_sha != hay:
            para("--llm-comun-sha %r y el llm_comun.py desplegado es %s" % (a.llm_comun_sha, hay))
        A["llm_comun"] = dict(fichero=relA(f), sha256=hay); A["corridas"] = {}
        for p in ("C2", "C3"):
            if p not in pols:
                continue
            if len(pols[p]) != 1:
                para("%s lleva UN fichero de política" % p)
            if p not in preps or p not in msgs or (p == "C3" and p not in ccms):
                para("%s: hacen falta --prep %s=DIR, --mensajes-sha %s=SHA%s" % (p, p, p, " y --ccm C3=FICHERO" if p == "C3" else ""))
            if not AC.HEX64.match(msgs[p]):
                para("--mensajes-sha %s: los 64 caracteres" % p)
            if ev and msgs[p] != AC.PREP_V2_MENSAJES[p]:
                para("acta de evaluación: los mensajes de %s tienen que ser los v2 (%s…), no %s…" % (p, AC.PREP_V2_MENSAJES[p][:16], msgs[p][:16]))
            try:
                c = PR.corrida_v6(pols[p][0], os.path.abspath(preps[p]), os.path.abspath(ccms[p]) if p in ccms else None, msgs[p])
            except PR.Rechazo as e:
                para("%s: %s" % (p, e))
            if ev and c["politica_sha256"] != AC.POLITICAS_LLM_EVAL[p]:      # RONDA 15
                para("acta de evaluación: la política %s (%s…) no es la de su escalera real (rt/acta.POLITICAS_LLM_EVAL %s…)" % (
                    p, c["politica_sha256"][:16], AC.POLITICAS_LLM_EVAL[p][:16]))
            if c["llm_comun_sha256"] != hay:                              # RONDA 15: sólo con la pareja declarada y demostrada
                if p not in llv:
                    para("%s: su corrida se validó con llm_comun %s ≠ el desplegado %s: hace falta --llm-comun-validada %s=<ese fichero> "
                         "y que el código de %s sea idéntico (rt/procedencia.equivalencia_llm)" % (p, c["llm_comun_sha256"][:16], hay[:16], p, p))
                rv_ = os.path.abspath(llv[p])
                if not os.path.isfile(rv_) or PR.sha(rv_) != c["llm_comun_sha256"]:
                    para("--llm-comun-validada %s=%s: no es el llm_comun con que se validó la corrida (%s…)" % (p, llv[p], c["llm_comun_sha256"][:16]))
                eq, m = PR.equivalencia_llm(p, rv_, f)
                if m:
                    para("%s: dos llm_comun y el código de %s NO es idéntico: %s" % (p, p, "; ".join(m)))
                A.setdefault("llm_comun_validacion", {})[p] = dict(
                    fichero=relA(rv_), sha256=c["llm_comun_sha256"], equivalencia_sha256=eq["sha256"], nombres=eq["n"],
                    nota="la corrida de %s se validó con este llm_comun; el runtime carga el desplegado (%s…); el código de %s (%d nombres de "
                         "llm_comun, por AST) es idéntico byte a byte en los dos (rt/procedencia.equivalencia_llm)%s" % (
                             p, hay[:16], p, eq["n"], "; de %s sólo se leen %s, iguales" % (
                                 ", ".join(sorted(eq["por_clave"])), "; ".join("%s: %s" % (k, ", ".join(sorted(x for x in v if not x.startswith("_"))))
                                                                             for k, v in sorted(eq["por_clave"].items()))) if eq["por_clave"] else ""))
                fich[os.path.normpath(rv_)] = "llm_comun con que se validó la corrida de %s (RONDA 15: dos llm_comun, equivalencia demostrada)" % p
            elif p in llv:
                para("--llm-comun-validada %s: su corrida se validó con el desplegado: no hace falta (y no se admite)" % p)
            for x in ("manifiesto.json", "mensajes.json", "caja_probada.json"):
                g = os.path.join(os.path.abspath(preps[p]), x)
                if x in c["prep"]["ficheros"]:
                    fich[os.path.normpath(g)] = "preparación de %s" % p
            if c["prep"]["ccm"]:
                fich[os.path.normpath(c["prep"]["ccm"]["fichero"])] = "mapa de conceptos (CCM) de C3"
            arboles[relA(c["carpeta"])] = c["arbol"]
            for raiz, dirs, fs in os.walk(c["carpeta"]):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for x in fs:
                    if not x.endswith(".pyc"):
                        fich[os.path.normpath(os.path.join(raiz, x))] = "corrida de %s (árbol entero)" % p
            A["corridas"][p] = dict(politica=relA(pols[p][0]), politica_sha256=c["politica_sha256"], carpeta=relA(c["carpeta"]),
                                    arbol=c["arbol"], consenso_json_sha256=c["consenso_json_sha256"], recalculo=c["recalculo"],
                                    n=c["n"], k=c["k"], tandas=[dict(t, carpeta=relA(t["carpeta"])) for t in c["tandas"]],
                                    llm_comun_sha256=c["llm_comun_sha256"],                                  # RONDA 15
                                    prep=dict(carpeta=relA(c["prep"]["carpeta"]), ficheros=c["prep"]["ficheros"],
                                              ccm=None if not c["prep"]["ccm"] else dict(fichero=relA(c["prep"]["ccm"]["fichero"]),
                                                                                       sha256=c["prep"]["ccm"]["sha256"])))
    # ---------------------------------------------------------------- RONDA 15: la fallida sustituida y su registro histórico
    # (después de V1, V2, D4, D2-A y las corridas, para que lo de antes pare con su motivo de siempre)
    if ev:
        for c, rev in sorted(AC.FALLIDAS_REVISADAS.items()):
            if not rev.get("sustituida"):
                continue
            if c in fall:
                para("--fallida %s: la fallida de la regla anterior está SUSTITUIDA (%s): en una evaluación %s va como --politica y "
                     "su fallida como --historica" % (c, rev["sustituida"]["por"], c))
            if c in pols_pedidas and c not in hist:
                para("acta de evaluación: %s va como política y hace falta --historica %s=<ESCALERA de la regla anterior> (%s…): el "
                     "registro histórico se declara en el acta (RONDA 15)" % (c, c, rev["sha256"][:16]))
    # ---------------------------------------------------------------- muestra: lotes y listas (G4) y el CONJUNTO (RONDA 7)
    G = os.path.abspath(a.guiones); lotes = {}; hay_sellado = False; cands = set(); conj = []; vistos = {}; listas_vistas = {}
    if len(set(a.lote or [])) != len(a.lote or []):
        para("un lote está dos veces en --lote")
    for nombre in a.lote or []:
        f = os.path.join(G, "lotes", nombre + ".txt")
        if not os.path.isfile(f):
            para("no existe el lote %s" % f)
        try:
            maq = AC.maquina_de_lote(nombre)
        except AC.Rechazo as e:
            para(str(e))
        lin = [x for x in AC.lineas_de_lote(f)]
        listas, por = {}, {}
        for i, t in lin:
            if len(t) != 4:
                para("lote %s: línea %r (NOMBRE CAND LISTA DEST)" % (nombre, " ".join(t)))
            nom, cand, lista, dest = t
            if nom in vistos:                                         # RONDA 7 (R2): un ensayo, una vez en TODA el acta
                para("el trabajo %s está en %s:%d y en %s:%d: un ensayo se cuenta una vez (trial_id repetido)" % (
                    nom, vistos[nom][0], vistos[nom][1], nombre, i))
            if lista in listas_vistas:
                para("la lista %s es de %s y de %s: cada ensayo tiene su lista" % (lista, listas_vistas[lista], nom))
            vistos[nom] = (nombre, i); listas_vistas[lista] = nom
            try:
                pol = PT.politica_del_nombre(nom)
            except PT.NoCasa as e:
                para("lote %s: %s" % (nombre, e))
            if pol not in pols:
                para("lote %s: %s es de %s, que no está en las políticas del acta" % (nombre, nom, pol))
            if dest not in ("abierto", "sellado", "prueba_ruta"):
                para("lote %s: destino %r" % (nombre, dest))
            if lista.startswith("/") or ".." in lista.split("/") or "\\" in lista:
                para("lote %s: la lista %r tiene que ser un nombre dentro de rv_guiones/listas/ (sin «..» ni ruta absoluta)" % (nombre, lista))
            por[dest] = por.get(dest, 0) + 1; cands.add(cand)
            suf = nom.split("__", 1)[1]
            ent = dict(trabajo=nom, trial_id=nom, trial_id_lista=suf, politica=pol, lote=nombre, linea=i, lista=lista,
                       lista_sha256=None, destino=dest, maquina=maq, cand=cand)
            conj.append(ent)
            r = os.path.join(G, "listas", lista)
            if dest == "sellado":
                hay_sellado = True; continue                          # D4: ni se abre ni se le saca el sha
            if ev:                                                    # RONDA 7 (R4): nada de listas sueltas en la evaluación
                para("lote %s: %s lleva la lista abierta %s: en una evaluación las listas salen de D4 con el lector único, "
                     "nunca listas sueltas" % (nombre, nom, lista))
            if os.path.dirname(os.path.realpath(r)) != os.path.realpath(os.path.join(G, "listas")) or not os.path.isfile(r):
                para("lote %s: la lista %s no existe o resuelve fuera de rv_guiones/listas/" % (nombre, lista))
            if FA.marca(r) and ev:
                para("lote %s: la lista %s está marcada como falsa o sintética" % (nombre, lista))
            ls = [l for l in open(r) if l.strip()]                    # RONDA 7 (R2): una lista = UN ensayo, el del nombre
            if len(ls) != 1:
                para("lote %s: la lista %s tiene %d líneas: cada trabajo es UN ensayo (una línea)" % (nombre, lista, len(ls)))
            try:
                e1 = json.loads(ls[0])
            except ValueError as e:
                para("lote %s: la lista %s no se lee (%s)" % (nombre, lista, e))
            tid = e1.get("trial_id")
            if not (tid == suf or (tid == nom and e1.get("trial_id_d4") == suf)):
                para("lote %s: %s lleva la lista %s con trial_id %r (trial_id_d4 %r): el del nombre es %r" % (
                    nombre, nom, lista, tid, e1.get("trial_id_d4"), suf))
            if e1.get("politica") is not None and e1["politica"] != pol:
                para("lote %s: la lista %s es de la política %r y el trabajo %s de %r" % (nombre, lista, e1["politica"], nom, pol))
            listas[lista] = ent["lista_sha256"] = PR.sha(r); fich[os.path.normpath(r)] = "lista del lote %s" % nombre
        fich[os.path.normpath(f)] = "lote"
        lotes[nombre] = dict(fichero=relA(f), sha256=PR.sha(f), trabajos=len(lin), por_destino=por, listas=listas, maquina=maq)
    if a.exige_diseno and not a.d4_generado:                          # RONDA 8 (V2): el producto completo
        dm = AC.comprueba_diseno({e["trabajo"]: e for e in conj}, sorted(pols))
        if dm:
            para("--exige-diseno: el conjunto no es el diseño (cada ensayo en cada política del acta, una vez): %s" % "; ".join(dm))
    d4 = None
    if a.d4_generado and not a.d4_receta:
        a.d4_receta = "lector_d4.py listas (el bucle, en el momento) + plan_lazo.planifica: un trabajo por política y ensayo de D4"
    if hay_sellado or a.d4_tar_sha or a.d4_ancla or a.d4_receta:
        if not (a.d4_tar_sha and a.d4_ancla and a.d4_receta) or not (AC.HEX64.match(a.d4_tar_sha) and AC.HEX64.match(a.d4_ancla)):
            para("con trabajos sellados hacen falta --d4-tar-sha y --d4-ancla (64 caracteres, tecleados) y --d4-receta")
        if ev and a.d4_ancla != AC.D4_ANCLA:
            para("acta de evaluación: el ancla de D4 tiene que ser la de la recogida v2 (%s…)" % AC.D4_ANCLA[:16])
        if ev and a.d4_tar_sha != AC.D4_TAR:                          # RONDA 7 (R4)
            para("acta de evaluación: el tar de D4 tiene que ser el de d4/config_d4.json (%s…)" % AC.D4_TAR[:16])
        rec = {}                                                      # RONDA 7: la receta, por el sha de su código
        for x in (os.path.join(RT, "plan_lazo.py"), os.path.join(RT, "..", "d4", "lector_d4.py"), os.path.join(RT, "..", "d4", "config_d4.json"),
                  os.path.join(RT, "..", "d4", "evalua_131.py")):         # RONDA 11 (G1): y el conductor del §13.1
            rec[os.path.basename(x)] = PR.sha(x) if os.path.isfile(x) else None
        if ev and rec != AC.RECETA_EVAL:                              # RONDA 9 (REVISION_RONDA8 §4.5): por valor
            para("acta de evaluación: la receta de D4 en disco %s no es la revisada (rt/acta.RECETA_EVAL)" % (
                {k: str(v)[:16] for k, v in sorted(rec.items())}))
        d4 = dict(tar_sha256=a.d4_tar_sha, ancla_sha256=a.d4_ancla, receta=a.d4_receta, receta_sha256=rec,
                  nota="de D4 sólo esto: ningún fichero de D4 se abre, se lista ni se resume")
        if a.d4_generado:                                             # RONDA 8: el bucle genera el conjunto con el lector
            if not all(rec.values()):
                para("--d4-generado: falta la receta al lado del runtime: %s" % sorted(k for k, v in rec.items() if not v))
            if not a.d4_ensayos or a.d4_ensayos <= 0:
                para("--d4-generado: hace falta --d4-ensayos (el número de ensayos de D4, sin abrirla)")
            GEN = os.path.join(os.path.dirname(RT), AC.GENERADO)
            if os.path.exists(os.path.join(GEN, "GENERADO.json")) or (os.path.isdir(GEN) and os.listdir(GEN)):
                para("%s ya tiene listas generadas: no se pisan (son de otra acta)" % GEN)
            d4.update(generado=relA(GEN), ensayos_esperados=a.d4_ensayos, politicas=[p for p in AC.POLITICAS_EVAL if p in pols])
            if not ev:
                d4.update(tar_prueba=relA(a.d4_tar_prueba), registro_prueba=relA(a.d4_registro_prueba),
                          nota="PRUEBA: tar FALSO (…SINTETICA….tar), registro propio; no vale para la fase 8")
            hay_sellado = True; cands.add("A1")                       # plan_lazo: candidato A1 (B1)
    if ev and hay_sellado and not a.d4_generado:                      # RONDA 7 (R4) · RONDA 8: sólo generadas
        para("acta de evaluación con trabajos sellados en --lote: en una evaluación las listas las genera el propio bucle con el "
             "lector único (--d4-generado), nunca listas sueltas (tar %s…, ancla %s…)" % (AC.D4_TAR[:16], AC.D4_ANCLA[:16]))
    A["muestra"] = dict(lotes=lotes, d4=d4, conjunto=None if a.d4_generado else conj)
    cfg_ef = AC.config_efectiva(a.runtime_config)                      # RONDA 8 (V1): los valores efectivos, en el acta
    A["config_efectiva"] = cfg_ef; A["config_efectiva_sha256"] = AC.sha_config_efectiva(cfg_ef)
    # ---------------------------------------------------------------- lo que corre_rt.sh comprueba y no estaba congelado
    for cand in sorted(cands):
        for x in (os.path.join(G, "params", "MANIFIESTO.json"), os.path.join(G, "params", cand + ".yaml")):
            if not os.path.isfile(x):
                para("falta %s" % x)
            fich[os.path.normpath(x)] = "parámetros de Nav2 (corre_rt.sh los compara con el MANIFIESTO)"
    for b in a.banco:
        t = open(os.path.join(b, "corre_rt.sh")).read()
        m = re.search(r"^K=(\d+); D=(\d+); COPIA=(\S+)$", t, re.M)
        if not m:
            para("el corre_rt.sh de %s no está montado (K=…; D=…; COPIA=…)" % b)
        cy = os.path.join(b, "cyclone_b%s.xml" % m.group(2))
        if not os.path.isfile(cy):
            para("falta %s" % cy)
        fich[os.path.normpath(cy)] = "cyclone del banco"
    # ---------------------------------------------------------------- entorno (G3 y la clase 3 de REVISION_RONDA5 §4)
    py = os.path.abspath(a.py_rt)
    if a.py_rt.strip() in ("python3", "python") or not os.access(py, os.X_OK):
        para("--py-rt %r: tiene que ser la ruta de un python ejecutable (el venv de C2.5), no «python3»" % a.py_rt)
    memo = os.path.abspath(a.rt_memo or os.path.join(RT, "memo_holguras_nav.json"))
    if os.path.normpath(memo) not in fich:
        para("RT_MEMO %s no es un fichero congelado (tiene que ir dentro del runtime)" % memo)
    env = os.environ
    for k in ("HOME", "PATH", "USER", "LOGNAME"):
        if not env.get(k):
            para("falta %s en el entorno de quien escribe el acta" % k)
    # RONDA 22 (ensayo general): LANG por valor, C.UTF-8 (rt/acta.LANG_FASE8): el mismo locale en gpuedge y en el contenedor de la A6000,
    # que no trae otro (con el de gpuedge, en_US.UTF-8, los trabajos de la A6000 paraban por la coerción de locale del python de dentro)
    V = dict(SINC="1", HOLGURA_ZONA=a.holgura_zona, MUNDO_B1=mundo, RT_MEMO=memo, PY_RT=py, RT=RT, HOME=env["HOME"],
             PATH=env["PATH"], LANG=AC.LANG_FASE8, USER=env["USER"], LOGNAME=env["LOGNAME"],
             PYTHONDONTWRITEBYTECODE="1")                     # sin __pycache__ en lo congelado
    ros = {}
    for x in ("/opt/ros/humble/setup.bash", os.path.join(env["HOME"], "summit_sim2d_v2", "teb_ws", "install", "setup.bash")):
        ros[x] = PR.sha(x) if os.path.isfile(x) else None
    A["entorno"] = dict(valores=V, de_la_sesion=list(AC.DE_LA_SESION), fijadas_por_corre_rt=list(AC.FIJADAS_POR_CORRE_RT), ros=ros,
                        py_rt_real=os.path.realpath(py),
                        py_rt_sha256=PR.sha(os.path.realpath(py)),     # RONDA 12: el binario del PY_RT (lo exige d4/evalua_131.py)
                        nota="corre_rt.sh corre con env -i y SÓLO estas variables (más las de la sesión); null = sin poner")
    for x, s in ros.items():
        if s:
            fich[x] = "setup de ROS (corre_rt.sh lo carga)"
    # ---------------------------------------------------------------- RONDA 11 (G2): la etiqueta de D4, ampliación declarada
    if ev and not (a.d4_etiqueta_guiones and a.d4_etiqueta_mapas and a.d4_etiqueta_python):   # (después de V1, V2, D4 y D2-A)
        para("acta de evaluación: hace falta la etiqueta de D4 (--d4-etiqueta-guiones, --d4-etiqueta-mapas y "
             "--d4-etiqueta-python): los guiones, los mapas y el intérprete con que el lector etiqueta D4")
    if a.d4_etiqueta_guiones or a.d4_etiqueta_mapas or a.d4_etiqueta_python:
        if not (a.d4_etiqueta_guiones and a.d4_etiqueta_mapas and a.d4_etiqueta_python):
            para("la etiqueta de D4 va entera: --d4-etiqueta-guiones, --d4-etiqueta-mapas y --d4-etiqueta-python")
        if not a.d4_generado:
            para("la etiqueta de D4 sólo con --d4-generado")
        GE = os.path.abspath(a.d4_etiqueta_guiones); gs = {}
        for n in AC.GUIONES_ETIQUETA:
            x = os.path.join(GE, n)
            if not os.path.isfile(x):
                para("--d4-etiqueta-guiones: falta %s" % x)
            gs[n] = PR.sha(x); fich[os.path.normpath(x)] = "guion de la etiqueta de D4 (RONDA 11: ampliación declarada de la lista blanca)"
        try:
            MJ = json.load(open(a.d4_etiqueta_mapas, encoding="utf-8"))
        except (OSError, ValueError) as e:
            para("--d4-etiqueta-mapas %s no se lee (%s)" % (a.d4_etiqueta_mapas, e))
        mp = {}
        for maq, mm in sorted((MJ or {}).items()):
            if maq not in AC.MAQUINAS or not isinstance(mm, dict) or sorted(mm) != ["MAPA_NAV", "MUNDO_B1"]:
                para("--d4-etiqueta-mapas: {máquina de %s: {MUNDO_B1, MAPA_NAV}} (trae %r)" % (list(AC.MAQUINAS), maq))
            mp[maq] = {}
            for k in ("MUNDO_B1", "MAPA_NAV"):
                y = os.path.abspath(mm[k] if os.path.isabs(mm[k]) else os.path.join(os.path.dirname(os.path.abspath(a.d4_etiqueta_mapas)), mm[k]))
                im = None
                for l in open(y, encoding="utf-8", errors="replace"):
                    if l.strip().startswith("image:"):
                        v = l.split(":", 1)[1].strip().strip("'\"")
                        im = os.path.normpath(v if os.path.isabs(v) else os.path.join(os.path.dirname(y), v)); break
                if not im or not os.path.isfile(im):
                    para("--d4-etiqueta-mapas: %s no nombra una imagen que exista" % y)
                for x in (y, im):
                    fich[os.path.normpath(x)] = "mapa %s de %s para la etiqueta de D4 (RONDA 11: ampliación declarada)" % (k, maq)
                mp[maq][k] = dict(yaml=relA(y), yaml_sha256=PR.sha(y), imagen=relA(im), imagen_sha256=PR.sha(im))
        py_e = os.path.abspath(a.d4_etiqueta_python)
        if not os.access(py_e, os.X_OK):
            para("--d4-etiqueta-python %s no es ejecutable" % py_e)
        import subprocess
        son = ("import json, sys\nr = dict(python=sys.version.split()[0])\nfor m in ('numpy', 'yaml', 'PIL'):\n    try:\n"
               "        r[m] = __import__(m).__version__\n    except Exception:\n        r[m] = None\nprint(json.dumps(r))\n")
        o = subprocess.run([py_e, "-I", "-B", "-c", son], capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "OMP_NUM_THREADS": "1",
                                "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"})
        if o.returncode != 0:
            para("--d4-etiqueta-python %s no contesta con -I (rc %d)" % (py_e, o.returncode))
        ver = json.loads(o.stdout.strip().splitlines()[-1])
        A["etiquetado_d4"] = dict(guiones=relA(GE), guiones_sha256=gs, mapas=mp,
                                  python=dict(ruta=py_e, real=os.path.realpath(py_e), sha256=PR.sha(os.path.realpath(py_e)), **ver),
                                  nota="RONDA 11 (G2): con esto, y sólo con esto, etiqueta d4/lector_d4.py abre la D4 (analiza_rc de la "
                                       "recogida, entorno vacío, -I -B, sin .pyc). Los guiones y los mapas están en la lista blanca "
                                       "(ampliación declarada).")
    # ---------------------------------------------------------------- RONDA 13 (REVISION_RONDA12 §4.4): el fichero de revisados
    rvf = os.path.abspath(a.revisados or os.path.join(AQUI, "revisados.json"))
    if not os.path.isfile(rvf):
        if ev or a.revisados:
            para("no existe el fichero de revisados %s (RONDA 13: lo fija el acta por su sha)" % rvf)
        print("AVISO: sin fichero de revisados (%s): el acta de prueba no lo fija" % rvf, file=sys.stderr)
    else:
        try:
            RJ = json.load(open(rvf, encoding="utf-8"))
        except ValueError as e:
            para("el fichero de revisados %s no se lee (%s)" % (rvf, e))
        rv = RJ.get("revisados") if isinstance(RJ, dict) else None
        if RJ.get("esquema") != AC.REVISADOS_ESQUEMA or not isinstance(rv, dict) or sorted(rv) != sorted(AC.REVISADOS_CLAVES) \
                or not all(AC.HEX64.match(str(v)) for v in rv.values()):
            para("el fichero de revisados %s no es del esquema %s con %s" % (rvf, AC.REVISADOS_ESQUEMA, ", ".join(AC.REVISADOS_CLAVES)))
        mt = AC.comprueba_tambien_revisado(RJ)                       # RONDA 18 (m4): el conductor del §13.1 va aparte
        if mt:
            para("el fichero de revisados %s: %s" % (rvf, mt[0]))
        if ev:                                                       # RONDA 19 (m4 de REVISION_RONDA18): ≠ el revisado PARA
            cc = AC.codigo_distinto(dict(_dir=D, rt=RT, revisados=dict(fichero=rvf, sha256=PR.sha(rvf)), ficheros={rvf: PR.sha(rvf)}))
            if cc:
                para("acta de evaluación con código clave ≠ el del fichero de revisados %s (m4: PARA): %s" % (rvf, "; ".join(cc)))
        A["revisados"] = dict(fichero=relA(rvf), sha256=PR.sha(rvf),
                              nota="RONDA 13: los sha revisados del código clave (rt/acta.revisados); lo cambia el revisor, no rt/acta.py")
        fich[os.path.normpath(rvf)] = "fichero de revisados (RONDA 13)"
    # ---------------------------------------------------------------- RONDA 15: los papeles de la regla A de C3
    docs = {}
    for r in a.documento_c3 or []:
        n_ = os.path.basename(r)
        if n_ not in AC.DOCUMENTOS_C3_REGLA_A or n_ in docs:
            para("--documento-c3 %s: tiene que ser uno de %s, una vez" % (r, sorted(AC.DOCUMENTOS_C3_REGLA_A)))
        if not os.path.isfile(r) or PR.sha(r) != AC.DOCUMENTOS_C3_REGLA_A[n_]:
            para("--documento-c3 %s: no existe o no tiene el sha fijado (%s…)" % (r, AC.DOCUMENTOS_C3_REGLA_A[n_][:16]))
        docs[n_] = dict(fichero=relA(r), sha256=PR.sha(r)); fich[os.path.normpath(os.path.abspath(r))] = "regla A de C3: %s (RONDA 15)" % n_
    if docs and "C3" not in pols:
        para("--documento-c3 sin --politica C3")
    if ev and "C3" in pols and sorted(docs) != sorted(AC.DOCUMENTOS_C3_REGLA_A):
        para("acta de evaluación con C3: hacen falta --documento-c3 de %s (la regla A)" % ", ".join(sorted(AC.DOCUMENTOS_C3_REGLA_A)))
    if docs:
        A["documentos_c3"] = docs
    # ---------------------------------------------------------------- RONDA 24: los papeles del modelo externo y de la regla B de C2
    # (después de los de la regla A, para que lo de antes pare con su motivo de siempre)
    docs_m = {}
    for r in a.documento_modelo or []:
        n_ = os.path.basename(r)
        if n_ not in AC.DOCUMENTOS_MODELO_EVAL or n_ in docs_m:
            para("--documento-modelo %s: tiene que ser uno de %s, una vez" % (r, sorted(AC.DOCUMENTOS_MODELO_EVAL)))
        if not os.path.isfile(r) or PR.sha(r) != AC.DOCUMENTOS_MODELO_EVAL[n_]:
            para("--documento-modelo %s: no existe o no tiene el sha fijado (%s…)" % (r, AC.DOCUMENTOS_MODELO_EVAL[n_][:16]))
        docs_m[n_] = dict(fichero=relA(r), sha256=PR.sha(r))
        fich[os.path.normpath(os.path.abspath(r))] = "modelo externo y regla B de C2: %s (RONDA 24)" % n_
    if docs_m and not set(pols) & {"C2", "C3"}:
        para("--documento-modelo sin --politica C2 ni C3")
    if ev and set(pols) & {"C2", "C3"} and sorted(docs_m) != sorted(AC.DOCUMENTOS_MODELO_EVAL):
        para("acta de evaluación con C2 o C3: hacen falta --documento-modelo de %s (el cambio de modelo externo y la regla B)" % ", ".join(
            sorted(AC.DOCUMENTOS_MODELO_EVAL)))
    if docs_m:
        A["documentos_modelo"] = docs_m
    if ev and set(pols) & {"C2", "C3"} and (A.get("llm_comun") or {}).get("sha256") != AC.LLM_COMUN_EVAL:
        para("acta de evaluación: el llm_comun desplegado (%s…) no es el de la regla B fijado por valor (rt/acta.LLM_COMUN_EVAL %s…)" % (
            str((A.get("llm_comun") or {}).get("sha256"))[:16], AC.LLM_COMUN_EVAL[:16]))
    # el modelo externo y las políticas de gpt-oss que dejan de serlo, por valor, en toda acta (no hay argumento para cambiarlos)
    A["modelo_externo"] = json.loads(json.dumps(AC.MODELO_EXTERNO_EVAL))
    A["politicas_sustituidas"] = json.loads(json.dumps(AC.POLITICAS_SUSTITUIDAS_EVAL))
    # ---------------------------------------------------------------- RONDA 15 (G3, m4): el procedimiento, atado por sha
    prf = os.path.abspath(a.procedimiento or os.path.join(AQUI, "PROCEDIMIENTO_ACTA.md"))
    if not os.path.isfile(prf):
        if ev or a.procedimiento:
            para("no existe el procedimiento %s (RONDA 15: lo fija el acta por su sha)" % prf)
    else:
        A["procedimiento"] = dict(fichero=relA(prf), sha256=PR.sha(prf), nota="RONDA 15: las órdenes de la evaluación, atadas al acta")
        fich[os.path.normpath(prf)] = "procedimiento del acta (RONDA 15)"
    # ---------------------------------------------------------------- RONDA 14: las decisiones de Adrián (27-nov-2026 11:20), por valor
    A["decisiones"] = json.loads(json.dumps(AC.DECISIONES_EVAL))
    A["aclaraciones"] = json.loads(json.dumps(AC.ACLARACIONES_EVAL))   # RONDA 15: las del agente, aparte
    A["decisiones_posteriores"] = json.loads(json.dumps(AC.POSTERIORES_EVAL))   # RONDA 16: regla A, I174 y la lectura del §13.1 (RONDA 24: y K1–K6, RB)
    A["por_defecto"] = json.loads(json.dumps(AC.POR_DEFECTO_EVAL))     # RONDA 17: lo que Adrián dejó en pie (no es palabra suya)
    A["fase8_maquinas"] = json.loads(json.dumps(AC.FASE8_MAQUINAS_EVAL))   # RONDA 21 (D3′): dónde corre la fase 8, por valor
    A["ficheros"] = {relA(f): PR.sha(f) for f in sorted(fich)}
    A["arboles"] = arboles
    A["_dir"] = D; A["codigo"] = AC.codigo(A); A.pop("_dir")            # RONDA 7 (R4): un sha por árbol de código
    # RONDA 23 (G1 de REVISION_RONDA22): ANTES de escribir, lo que mirará la puerta de lectura (rt/acta.lee → AC.comprueba_cargada), sobre
    # el acta tal como saldrá del disco (rehecha desde su JSON). Si ninguna puerta la leería, NO se escribe: por ejemplo, en una evaluación
    # con --banco que no son los doce de la fase 8 (D3′, comprueba_fase8_maquinas). Hasta la ronda 22 se escribía, lee la rechazaba y el
    # acta se quedaba en disco, y el intento bueno paraba por «ya existe».
    A_ = json.loads(json.dumps(A, ensure_ascii=False))
    A_.update(_ruta=os.path.abspath(a.salida), _dir=D, _sha=None)
    try:
        AC.comprueba_cargada(A_, a.salida)
    except AC.Rechazo as e:
        para("la puerta de lectura (rt/acta.lee) la rechazaría, así que no se escribe nada (RONDA 23): %s" % e)
    json.dump(A, open(a.salida, "x"), indent=1, ensure_ascii=False)     # RONDA 23: «x», nunca pisa un fichero que aparezca mientras
    open(a.salida, "a").write("\n")
    s = PR.sha(a.salida)
    try:
        A2 = AC.lee(a.salida, s)                                     # el que sale tiene que leerse y casar con el disco
    except AC.Rechazo as e:                                          # RONDA 23 (G1): si aun así la rechaza, se BORRA y PARA
        os.remove(a.salida)
        para("recién escrita, la puerta de lectura la rechaza: se ha BORRADO y no queda acta en %s (RONDA 23): %s" % (a.salida, e))
    malos = AC.disco(A2)
    if malos:
        os.remove(a.salida); para("recién escrita no casa con el disco (¿algo cambió mientras?): %s" % malos[:5])
    print(AC.resumen(A2))
    print("\nescrita %s · sha256 %s" % (a.salida, s))
    print("ESTE sha es el que Adrián apunta fuera de las máquinas y el que se teclea en --acta-sha.")


if __name__ == "__main__":
    main()
