#!/usr/bin/env python3
"""ACTA DE EVALUACIÓN en lista blanca · RONDA 6, 26-nov-2026 (REVISION_RONDA5 §4 «convergencia»; runtime_humo/RONDA6_ACTA.md).

Una sola regla, que usan congela.py, politica_de_trabajo.py, rt/carga.py, prueba_carga.py, bucle_rt.py (prueba previa,
lotes, entorno de las colas), entorno_acta.py (corre_rt.sh) y analiza_runtime.py, para que no diverjan.

Las rondas 1–5 rechazaban lo que reconocían como malo (marca FALSO, modo seco, sha retirado, SINC=0) y aceptaban todo lo
demás. El acta da la vuelta: un fichero corto, escrito UNA vez antes de la fase 8 con escribe_acta.py, que dice el sha de
CADA cosa que define el experimento. Lo revisa Adrián y su sha se apunta FUERA de las máquinas. Cada puerta recibe la ruta
del acta y el sha TECLEADO (--acta RUTA --acta-sha SHA) y sólo acepta lo que esté en ella con ese sha. Lo de prueba no
pasa porque no está en el acta de evaluación, no porque lleve una marca (las marcas de rt/falsas.py siguen, como segunda
capa).

Esquema «acta_evaluacion/1» (rutas relativas a la carpeta del acta; lo escribe escribe_acta.py; ver RONDA6_ACTA.md §1):
  esquema, tipo («evaluacion» | «prueba»), nota, escrito, maquina, escritor {fichero, sha256}
  rt                carpeta del runtime (donde va congelado.json)
  politicas         {"B1": [], "C2.5": [joblib], "C2": [politica_consenso_C2.json], "C3": [...]}
  runtime_config, rango, rango_origen ("D2-A p99" o lo que diga quien la escribe), bancos [..], guiones, mundo_b1
  c25               {sha256, umbral, regla_umbral, features_version, manifiesto, manifiesto_sha256, registros_entrenamiento}
  llm_comun         {fichero, sha256}
  corridas          {"C2"/"C3": {politica, politica_sha256, carpeta, arbol {sha256, n}, consenso_json_sha256,
                     recalculo {sha256, igual}, n, k, prep {carpeta, ficheros {...}, ccm {fichero, sha256}},
                     tandas [{carpeta, modo, autorizacion_sha256, config_base_sha256, configs_por_llamada, validas,
                              modelos_devueltos, prep_manifiesto_sha256, mensajes_sha256}]}}
  muestra           {"lotes": {LOTE: {fichero, sha256, trabajos, por_destino, listas {nombre: sha256}}},
                     "d4": null | {tar_sha256, ancla_sha256, receta}}     (de D4, NADA de su contenido)
  entorno           {"valores": {VAR: valor o null = sin poner}, "de_la_sesion": [...], "fijadas_por_corre_rt": [...],
                     "ros": {setup.bash: sha256 o null}}
  ficheros          {ruta: sha256}   LA LISTA BLANCA: todo fichero suelto que define el experimento
  arboles           {carpeta: {sha256, n}}   carpetas enteras (las de las corridas C2/C3)
No abre nada más que lo que nombra el acta; no llama a ningún modelo ni ejecuta código de llm/.

RONDA 7 (26-nov-2026, REVISION_RONDA6 R1–R4; runtime_humo/RONDA7.md) · esquema «acta_evaluacion/2»: el acta dice también
QUÉ SE VA A CONTAR.
  muestra.conjunto  [{trabajo, trial_id (= el nombre del trabajo, único en TODA el acta), trial_id_lista (lo que va tras
                     «__»), politica, lote, linea (línea del fichero del lote, desde 1), lista, lista_sha256 (null si es
                     sellado: D4 no se abre), destino, maquina (del nombre del lote), cand}]
                    escribe_acta se niega si un trabajo, un trial_id o una lista se repiten (en un lote o entre lotes), o si
                    el trial_id de una lista abierta no es el del nombre. El bucle, la cola, corre_rt.sh y analiza_runtime
                    sólo cuentan lo que está aquí, cada cosa una vez.
  muestra.d4        además {tar_sha256, ancla_sha256, receta, receta_sha256 {lector_d4.py, plan_lazo.py, config_d4.json}}
  rango_d2a         {vista, vista_sha256, procedimiento, n, sigma_pos_max, sigma_yaw_max, rango, comprobado}: el rango y los
                    límites de incertidumbre REHECHOS desde la vista D2-A (rt/config.rangos_desde_vista) y comparados con
                    el rango y la configuración del acta (obligatorio con tipo «evaluacion»)
  codigo            {raíz: {sha256, n}}: un sha por árbol de código (rt_runtime, cada banco, rv_guiones, c25, comun, llm),
                    sacado de la lista blanca (rt/acta.codigo), para compararlo con el que dejó apuntado la ronda revisada
  El sello de cada trabajo (<trabajo>.sello, corre_rt.sh) = «congelado acta trabajo lote:línea lista» (sello()).

RONDA 8 (26/27-nov-2026, REVISION_RONDA7 V1–V3; runtime_humo/RONDA8.md) · esquema «acta_evaluacion/3»: el acta de
EVALUACIÓN fija POR VALOR lo que define la regla y el DISEÑO, y su conjunto lo GENERA el bucle con el lector de D4:
  · V1: la configuración tiene que ser exactamente la revisada (CONFIG_EVAL_SHA, el fichero; CONFIG_EVAL_EFECTIVA_SHA y
    CONFIG_EVAL_VALORES, los valores efectivos de rt/config.valores, así que tampoco vale retocar rt/config.DEFECTO) y
    HOLGURA_ZONA la de la recogida v2 («cruce», HOLGURA_ZONA_EVAL). El acta lleva «config_efectiva» y su sha, y el resumen
    imprime TODOS los campos;
  · V2: las cuatro políticas (B1, C2, C2.5, C3) sobre CADA ensayo de D4, una vez (comprueba_diseno);
  · D4: en la evaluación no hay listas sueltas ni lotes en el acta. muestra.conjunto = null y muestra.d4 = {tar_sha256,
    ancla_sha256, ensayos_esperados (202), politicas, receta_sha256 {lector_d4.py, plan_lazo.py, config_d4.json},
    generado (= <carpeta del runtime>/../rt_D4_sellado)}. El bucle llama a «lector_d4.py listas», que comprueba el tar y
    el ancla, saca de cada episodio de D4 SÓLO su «sorteo» (la lista con que se corrió: pose pedida, molestias, semilla) y
    escribe en el destino sellado las listas, los lotes, conjunto.json y GENERADO.json, y lo apunta en su registro. El
    conjunto se lee de ahí (conjunto_generado), comprobando GENERADO.json contra el acta, el registro del lector, el sha
    de conjunto.json, de cada lote y de cada lista, y el diseño;
  · lee() comprueba en un acta de tipo «evaluacion» todo lo anterior (comprueba_evaluacion): un acta de evaluación
    escrita a mano con otra configuración, otra HOLGURA_ZONA o sin una política no la acepta ninguna puerta.

RONDA 9 (27-nov-2026, REVISION_RONDA8 y la C3 real FALLIDA; runtime_humo/RONDA9.md) · mismo esquema /3, dos campos más:
  fallidas          {cond: {escalera, sha256, veredicto, condicion, motivo, corrida_real}}: una condición (C2, C2.5 o C3;
                    B1 nunca) que NO se construyó porque su escalera dio FALLIDA. Sólo PROBADA: el ESCALERA_<X>.json tiene
                    que estar en disco con el sha del acta, decir FALLIDA (o NO_CONSTRUIBLE) de esa condición, no ser una
                    prueba sintética y ser EL de la corrida real declarada: su sha está fijado por valor en
                    FALLIDAS_REVISADAS (hoy sólo C3, la de c2c3_local/real/C3/escalera_C3_E1). lee() lo comprueba en
                    TODAS las puertas, en cualquier acta que declare una fallida (comprueba_fallidas). Una política que
                    falta SIN ese veredicto sigue sin valer (comprueba_evaluacion);
  · el diseño de la evaluación son entonces las OTRAS (B1, C2, C2.5 con la C3 fallida) sobre cada ensayo, emparejadas, y
    ninguna fila de la fallida (politicas_del_diseno, informe_fase8);
  · RECETA_EVAL: la receta de D4 (lector_d4.py, plan_lazo.py, config_d4.json) fijada por valor (REVISION_RONDA8 §4.5);
  · comprueba_manifiesto_d4: el manifiesto del lector con que analiza_runtime abre los sellados tiene que ser el DE ESTA
    ACTA (sus artefactos, su fallida con el mismo veredicto, el tar del acta, y el acta y el congelado del runtime
    congelados en él), no sólo llevar la marca (REVISION_RONDA8 X3).

RONDA 10 (27-nov-2026, REVISION_RONDA9 G1, M3, M4; runtime_humo/RONDA10.md): mismo esquema /3, sin campos nuevos en el acta.
  · RECETA_EVAL: el lector de D4 nuevo (abre, congela y es_salida_autorizada exigen el acta: G1). Lo fijé yo;
  · FALLIDAS_REVISADAS[C3]["invalidas"]: el código de cada llamada no válida (de INFORME_C3.md), y invalidas_de_fallida, que
    lo cruza con las «validas» del ESCALERA: el reparto de motivos que imprimen el resumen y el informe (M3);
  · REVISADOS_RONDA9 y lineas_codigo_clave: el sha completo de rt/acta.py, informe_fase8.py y d4/lector_d4.py frente al
    revisado en REVISION_RONDA9 §M4, en el resumen del acta y en el informe (M4).

RONDA 11 (27-nov-2026, REVISION_RONDA10 G1, G2, M1; runtime_humo/RONDA11.md): mismo esquema /3, un campo más.
  etiquetado_d4     {guiones (carpeta), guiones_sha256 {los seis guiones de la etiqueta}, mapas {máquina: {MUNDO_B1 y
                    MAPA_NAV: {yaml, yaml_sha256, imagen, imagen_sha256}}}, python {ruta, real, sha256, python, numpy, yaml,
                    PIL}}: las entradas con que d4/lector_d4.py abre ETIQUETA D4 (analiza_rc de la recogida). Lo escribe
                    escribe_acta (--d4-etiqueta-guiones, --d4-etiqueta-mapas, --d4-etiqueta-python), y los guiones y los
                    mapas entran en la lista blanca (ampliación DECLARADA: no son código del runtime). comprueba_etiquetado
                    lo mira; en una evaluación es obligatorio y POR VALOR (GUIONES_D4_EVAL, MAPAS_D4_EVAL,
                    INTERPRETE_D4_EVAL);
  · RECETA_EVAL lleva también d4/evalua_131.py, el único conductor del §13.1 (G1); comprueba_manifiesto_d4 lo admite con
    el sha de la receta del acta;
  · shas_contenido_d4 / veta_contenido_d4: el veto POR CONTENIDO (M1) de lo que una apertura sacó de D4, para analiza_runtime
    y informe_fase8.

RONDA 12 (27-nov-2026, REVISION_RONDA11 §2.2, §2.3 y D1; runtime_humo/RONDA12.md): mismo esquema /3; «entorno» lleva además
  py_rt_sha256 (escribe_acta: el sha del binario real del PY_RT), que exige d4/evalua_131.py. RECETA_EVAL cambia el lector
  (denominador en APERTURA.json, veto de la D4 de los bancos) y el conductor (PY_RT y denominador); plan_lazo.py y
  config_d4.json, iguales. Lo fijé yo: lo tiene que mirar el revisor.

RONDA 13 (27-nov-2026, REVISION_RONDA12 §2.1, m2.1, m5.1 y §4.4; runtime_humo/RONDA13.md): mismo esquema /3, un campo más.
  revisados         {fichero, sha256}: el FICHERO DE REVISADOS (runtime/revisados.json, esquema «revisados/1»: los sha
                    revisados de rt/acta.py, informe_fase8.py y d4/lector_d4.py), en la lista blanca. REVISADOS_RONDA9 sale
                    de aquí: un fichero no puede llevar su propio sha. revisados(A) lo lee y lo comprueba; codigo_clave y
                    lineas_codigo_clave comparan con él; una evaluación sin él no la acepta comprueba_evaluacion.
  · RECETA_EVAL cambia el lector (raíz del acta; es_d4_recogida sin la condición del padre) y el conductor (raíz del acta;
    librerías = las del C2.5 congelado). plan_lazo.py y config_d4.json, iguales. Lo fijé yo: lo tiene que mirar el revisor.

RONDA 14 (27-nov-2026, decisiones de Adrián de las 11:20 y REVISION_RONDA13 m1.1, m3.1; runtime_humo/RONDA14.md): mismo esquema
/3, un campo más.
  decisiones        [{id, fecha, autor, tema, texto, en_el_codigo, fuente}]: las CINCO decisiones de Adrián del 27-nov-2026 a las
                    11:20 (2: «una vez»; 3: revisados.json; 4: Python 3.10; 5: el fallo de la política; 6: X6), DECLARADAS y
                    fijadas POR VALOR en DECISIONES_EVAL. Las escribe escribe_acta (siempre); en una evaluación son obligatorias
                    e iguales a DECISIONES_EVAL (comprueba_evaluacion); en una prueba, si están, también iguales (lee()). No
                    cambian el comportamiento: lo DECLARAN, y el informe y el resumen las imprimen. Lo que está pendiente de Renxi
                    (la a6000, Holm, la lectura del §13.1, los subconjuntos) NO entra aquí.
  · RECETA_EVAL cambia el lector (sólo el docstring de raiz_del_acta, m1.1); el conductor, plan_lazo.py y config_d4.json,
    iguales. Lo fijé yo: revísese.
  · el resumen imprime el sha COMPLETO del fichero de revisados (m3.1).

RONDA 15 (27-nov-2026, REVISION_RONDA14 G1–G4 y la C3 de la regla A; runtime_humo/RONDA15.md): mismo esquema /3, campos nuevos.
  · C3 es POLÍTICA (regla A, «A» de Adrián del 27-nov-2026 11:23:53; política 006f391d…2735). La C3 FALLIDA de las 00:43 (regla
    anterior) ya NO es condición: FALLIDAS_REVISADAS["C3"] lleva «sustituida» y, en una evaluación, no se puede declarar fallida;
    va en «historicas» {cond: lo mismo que una fallida + sustituida}: registro histórico DECLARADO, probado por sha igual que
    una fallida (comprueba_historicas), y la condición tiene que estar construida. El diseño son las cuatro × cada ensayo.
  · POLITICAS_LLM_EVAL: en una evaluación, la C2 y la C3 son las de las escaleras reales, por sha.
  · documentos_c3 {nombre: {fichero, sha256}}: la desviación, el informe y la escalera de la regla A, en la lista blanca y por
    valor (DOCUMENTOS_C3_REGLA_A); la escalera tiene que decir OK y señalar la política C3 del acta.
  · llm_comun_validacion {cond: {fichero, sha256, equivalencia_sha256}}: DOS llm_comun. El runtime carga el desplegado (el de
    «llm_comun»); una condición validada con OTRO sólo vale con la pareja fijada en rt/procedencia.LLM_COMUN_EQUIVALENTES (hoy sólo
    C2: 155d9fc0… → fcd36798…) y si equivalencia_llm demuestra AHORA que el código de C2 es idéntico byte a byte (comprobada en
    lee(), en todas las puertas). rt/carga.py, congela.py y politica_de_trabajo.py usan la misma regla (procedencia.llm_de_corrida).
  · DECISIONES_EVAL con el texto LITERAL del ancla del vault (G1), y ACLARACIONES_EVAL: dos aclaraciones del agente, por defecto, no
    contestadas en contra por Adrián (NO son palabras suyas), en «aclaraciones», por valor como las decisiones.
  · procedimiento {fichero, sha256}: runtime/PROCEDIMIENTO_ACTA.md, en la lista blanca (G3, m4).

RONDA 16 (27-nov-2026, REVISION_RONDA15 G1/G2/m1–m6 y las decisiones posteriores; runtime_humo/RONDA16.md): mismo esquema /3, un campo más.
  · DECISIONES_EVAL: el texto de las cinco es el de runtime/DECISIONES_LITERAL_ANCLA.md (sha fijado en DECISIONES_LITERAL), el
    fichero que copió del ancla el agente principal: comillas angulares («una vez», «no cruza») y `revisados.json`. A1 y la 5 ya
    escriben «no cruza» igual (m1).
  decisiones_posteriores [{id, fecha, autor, tema, texto, en_el_codigo, fuente}]: POSTERIORES_EVAL, por valor como las decisiones
                    (obligatorias en una evaluación; en una prueba, si están, iguales): RA (la regla A la decide Adrián, 12:48), I174
                    (Renxi, 12:54: Holm; la familia de 3 de entonces la corrige la RONDA 18) y L131 (la lectura del §13.1: «politica»
                    principal, «runtime» secundaria; propuesta del agente sin respuesta en contra, y lo dice su autor).
  · RECETA_EVAL cambia el conductor (el §13.1 con C3 y la lectura decidida); el lector, plan_lazo.py y config_d4.json, iguales.

RONDA 17 (27-nov-2026, REVISION_RONDA16; runtime_humo/RONDA17.md): mismo esquema /3, un campo más.
  por_defecto [{id, de, autor, tema, texto, en_el_codigo, fuente}]: POR_DEFECTO_EVAL, los cuatro valores por defecto del agente
                    principal que Adrián dejó en pie (no los contestó en contra; NO son palabra de Adrián): (a) la decisión 3 con
                    las comillas de código del fichero literal, (b) C3 dentro del §13.1, (c) el rango de rangos_desde_vista sobre
                    D2-A (sha 6134b7f6…5a51, n 318) y (d) la fuente de las decisiones sin la frase escrita para una prueba.
                    Obligatorios en una evaluación; en una prueba, si están, iguales. Por valor, como las aclaraciones.
  · _FUENTE_DEC ya no lleva la frase «Hasta la ronda 15 … pegó el encargo …» (m3 de la revisión 16): DEC.0 de pruebas/ensayo15.py
    compara ahora con runtime/DECISIONES_LITERAL_ANCLA.md por sha y por texto.
  · I174: «una familia por despliegue» es lectura del agente, y lo dice (m1). L131: B1 va como LÍNEA BASE SECUNDARIA (m4).
  · RECETA_EVAL cambia el conductor (sólo el rótulo de B1 en su texto); el lector, plan_lazo.py y config_d4.json, iguales.

RONDA 18 (27-nov-2026, corrección del agente principal de las 19:54 y REVISION_RONDA17; runtime_humo/RONDA18.md): mismo esquema /3,
  sin campos nuevos en el acta (la I174 lleva uno más dentro, «correccion»).
  · I174: se cita como aceptación de usar Holm; la familia es la del §21 del protocolo del 24-nov (6 secundarias en la simulación,
    la primaria C3-A vs C2.5-A para la fase real), y la corrección del agente va en «correccion», PENDIENTE de que Renxi la
    confirme. El «texto» sigue siendo el literal del fichero.
  · PDb (G1 de la revisión 17): la cita va al §13 y al §13.1 del protocolo del 24-nov, literal; fuera la frase que no era suya.
  · L131: las configuraciones del §13.1 y B1 citan el protocolo del 24-nov (§2.1, §2.2), no el v0.1.
  · revisados (m4 de la revisión 17): el conductor del §13.1 va APARTE, en «tambien_revisado» {"d4/evalua_131.py": sha}, nunca en
    «revisados» (REVISADOS_CLAVES sigue con los tres); comprueba_tambien_revisado lo mira (= RECETA_EVAL), y escribe_acta y
    revisados(A) lo usan.
  · RECETA_EVAL cambia el conductor (sólo el texto de B1 en «decision» y el docstring); el lector, plan_lazo.py y config_d4.json, iguales.

RONDA 19 (28-nov-2026, decisiones D1–D3 del agente principal POR DELEGACIÓN de Adrián, 28-nov 09:31, y REVISION_RONDA18 m1–m4;
  runtime_humo/RONDA19.md): mismo esquema /3, sin campos nuevos en el acta.
  · DECISIONES_LITERAL: runtime/DECISIONES_LITERAL_ANCLA.md tiene ahora D1–D3 (sha b7b47361…35b2; lo escribió el agente principal).
  · POSTERIORES_EVAL: + D1 (Holm: 6 secundarias, sin primaria en la simulación), D2 (subconjuntos del §8, descriptivos) y D3 (toda
    la fase 8 en gpuedge, las cuatro políticas de un ensayo en la misma máquina, D4 abierta una vez allí), con autor «agente
    principal por delegación de Adrián, 28-nov 09:31» (no Renxi). La «correccion» de la I174 ya no está PENDIENTE: la SUSTITUYE D1.
  · m3: rt/metricas.py entra en REVISADOS_CLAVES (son cuatro) y en codigo_clave.
  · m4: en una EVALUACIÓN, un código clave ≠ el revisado PARA (comprueba_evaluacion → todas las puertas, y escribe_acta antes de
    escribir); antes sólo se imprimía «CAMBIADO DESPUÉS».
  · RECETA_EVAL cambia plan_lazo.py (D3) y el conductor (D2: el §13.1 por subconjunto, descriptivo); lector y config_d4.json, iguales.
RONDA 20 (28-nov-2026, m1 de REVISION_RONDA19; runtime_humo/RONDA20.md): sólo RECETA_EVAL, que cambia el conductor (en una
  evaluación, un subconjunto del §8 vacío o una celda que no casa PARA); el lector, plan_lazo.py y config_d4.json, iguales. Nada más.
RONDA 21 (28-nov-2026, decisión D3′ de Adrián, 28-nov 11:25 «dale», que sustituye a D3; runtime_humo/RONDA21.md): mismo esquema /3,
  un campo más.
  · DECISIONES_LITERAL: runtime/DECISIONES_LITERAL_ANCLA.md lleva ahora D3′ (sha 2f037b80…1a5a; lo escribió el agente principal).
  · POSTERIORES_EVAL: + D3′ (autor Adrián, 28-nov 11:25); D3 se queda con su texto literal y su «en_el_codigo» dice SUSTITUIDA por D3′.
  · fase8_maquinas  {gpuedge: {bancos, donde}, a6000: {bancos, donde, cpus, imagen {nombre, id}, montaje {anfitrion, contenedor},
                    usuario}}: DÓNDE corre la fase 8, por valor (FASE8_MAQUINAS_EVAL). En una evaluación, obligatorio e igual, y los
                    bancos del acta son exactamente rvg_1…rvg_4 y rva_1…rva_8. La imagen va por su ID (medido en la A6000).
  · la A6000 NO genera listas ni abre D4 (MAQUINA_D4 = gpuedge): recibe un PAQUETE (EXPORTADO.json, lotes/ y listas/ de SUS
    ensayos) que escribe en gpuedge «lector_d4.py exporta» y apunta en el registro de gpuedge («listas_exportadas»). En la A6000,
    conjunto(A) es el de ese paquete (conjunto_importado), comprobado por sha; en gpuedge, el generado entero, como siempre.
  · RECETA_EVAL cambia plan_lazo.py (D3′: reparto por celdas entre las dos máquinas) y el lector (exporta; listas y abre sólo en la
    máquina de D4); el conductor y config_d4.json, iguales.
RONDA 22 (28-nov-2026; REVISION_RONDA21 G1 y menores; runtime_humo/RONDA22.md): mismo esquema /3.
  · D3′ «en_el_codigo»: el motivo de la 3070 es que la prueba rápida del contenedor del banco no se ha hecho (tiene una imagen con ese
    nombre y otro ID, 3ffab90c…), no que le falte la imagen (G1). Su «fuente» ya no repite las 09:32 de D1–D3 (m-10).
  · fase8_maquinas.a6000.anfitrion_python: el python del anfitrión de la A6000, por su ruta, su sha y -I (m-6; comprueba_python_anfitrion).
  · conjunto_importado: el «lista_sha256» de cada entrada tiene que ser el de su lista en el paquete (m-3).
  · ENSAYO GENERAL: LANG_FASE8 = C.UTF-8 (escribe_acta lo fija y una evaluación lo exige: con en_US.UTF-8 los 32 trabajos de la A6000
    pararon en el contenedor por la coerción de locale de PEP 538) y anfitrion_python.venv_del_py_rt (el bucle de la A6000 necesita
    numpy: corre con el venv del PY_RT desplegado allí).
RONDA 23 (28-nov-2026; REVISION_RONDA22 G1 y menores; runtime_humo/RONDA23.md): mismo esquema /3, sin campos nuevos en el acta.
  · comprueba_cargada(A, ruta): lo que lee() comprueba de un acta ya cargada, sacado a una función que lee() llama igual. escribe_acta la
    llama ANTES de escribir, sobre el acta que va a escribir (G1: un acta que ninguna puerta lee no se deja en disco).
  · DECISIONES_LITERAL: el agente principal arregló m-10 en el fichero literal (la viñeta de D3′ dice ahora la hora en que se añadió,
    11:28 CET, y que no es la de la cabecera); sha c92927b7…48a3. El «texto» de D3′ es su viñeta nueva, letra por letra, y su
    «fuente» lo dice. El texto de las demás no cambia.
RONDA 24 (28-nov-2026; cambio de MODELO EXTERNO y regla B de C2; runtime_humo/RONDA24.md): mismo esquema /3, campos nuevos.
  · EL MODELO EXTERNO. gpt-oss se abandona (Renxi, 28-nov 14:28:32: «same external LLM»; Adrián, 14:28:58 y 19:38). C2 y C3 se han
    construido con Kimi K2.5 de Amazon Bedrock (moonshotai.kimi-k2.5, punto bedrock-mantle, us-east-1), las dos con la MISMA
    configuración «pleno» (a3b62a18…fa27) y los mismos prompts de antes. C2.5 y B1 no usan modelo externo.
  modelo_externo    MODELO_EXTERNO_EVAL, por valor, en toda acta. En una evaluación, además, TODAS las tandas de C2 y de C3 tienen esa
                    config_base y devolvieron ese modelo y ningún otro (comprueba_modelo_externo): el mismo en las dos.
  · POLITICAS_LLM_EVAL: la C2 de Kimi K2.5 con la regla B (c120050e…1f62) y la C3 de Kimi K2.5 con la regla A (a0ad764a…dd04).
  · LLM_COMUN_EVAL: el validador DESPLEGADO, por valor: 91ef27af…dcb6 (la regla B de C2: en relationships[*].variables se admiten los
    doce nombres del diccionario de datos del prompt; decisión de Adrián del 28-nov a las 22:33). La C2 nueva se validó con él. La C3
    nueva se validó con el de antes (fcd36798…): es la ÚNICA pareja de rt/procedencia.LLM_COMUN_EQUIVALENTES (la de C3). La pareja de la
    C2 de gpt-oss (155d9fc0… → fcd36798…) ya no aplica: queda sólo como historia en rt/procedencia.
  · FALLIDAS_REVISADAS["C2"]: la C2 de Kimi K2.5 con la regla de antes fue FALLIDA (ced7f602…: 3 válidas de 10) y la SUSTITUYE la de
    la regla B: registro histórico («historicas», escribe_acta --historica C2=…), igual que la C3 fallida de gpt-oss. Cada «sustituida»
    dice ahora de qué modelo era la fallida.
  politicas_sustituidas  POLITICAS_SUSTITUIDAS_EVAL, por valor, en toda acta: las dos políticas que SÍ se construyeron con gpt-oss (la C2,
                    12d98421…; la C3 con la regla A, 006f391d…) y dejan de ser las de la evaluación por el cambio de modelo. Historia
                    declarada: no son condición ni entran en ninguna cuenta.
  documentos_modelo {nombre: {fichero, sha256}}: DOCUMENTOS_MODELO_EVAL (DESVIACION_MANTLE.md, INFORME_K25.md, DESVIACION_REGLA_B.md,
                    AUTORIZACION_ADRIAN_2026-11-28_regla_B.md y las dos escaleras nuevas, ESCALERA_C2.json y ESCALERA_C3.json), en la
                    lista blanca y por valor; cada escalera dice OK de su condición, no es sintética y señala la política de esa
                    condición en el acta (comprueba_documentos_modelo). Obligatorios en una evaluación (escribe_acta --documento-modelo).
  · documentos_c3 (los tres papeles de la regla A, del 27-nov) siguen por valor y en la lista blanca. La DESVIACIÓN es la que define
    la regla y sigue vigente. El INFORME y la ESCALERA de entonces son de la corrida de gpt-oss: SÓLO HISTÓRICOS
    (DOCUMENTOS_C3_SOLO_HISTORICOS); esa escalera señala la política de gpt-oss (006f391d…), no la del acta, y queda atada por su sha.
  · POSTERIORES_EVAL: + K1…K6 y RB, las siete viñetas nuevas del fichero literal (sha 5d85a41f…9c74), que añadió a ese fichero el
    agente de la ronda 24 con el texto que su encargo le dio como literal (no abrió el ancla ni WhatsApp).
  · El esquema descriptivo llm/esquemas/c2_politica.schema.json NO se ha actualizado con la regla B (sigue con nueve nombres). No lo
    valida nadie; se dice aquí, en MODELO_EXTERNO_EVAL["reglas"]["C2"] y en la decisión RB.
"""
import hashlib, json, os, re, sys

from . import procedencia as PR

ESQUEMA = "acta_evaluacion/3"        # RONDA 8: /3 = configuración por valor, diseño y D4 generado (las /2 ya no valen)
TIPOS = ("evaluacion", "prueba")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
# lo que el acta de EVALUACIÓN tiene que llevar (hechos, no decisiones: RONDA5 §4, LISTO_C2_V2, LISTO_C3_V2, C25_V2)
C25_V2_SHA = "2a7d854c970f293d284064cecdca606118cb6202efa2a7cac289cde8b289f5fd"
PREP_V2_MENSAJES = {"C2": "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1",   # c2_preparado/prep_C2_v2
                    "C3": "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548"}   # c3_preparado/prep_C3
# RONDA 24: los mismos mensajes con Kimi K2.5 (medido el 28-nov-2026: prep_C2_v2/mensajes.json fdb7dd9e…; el de la preparación de la
# regla A, c2c3_local/recorte_C3/prep_C3_recorte/mensajes.json, 574ccf37…, el mismo que prep_C3)
D4_ANCLA = "49bc51cb31a8fadd140d0e4afb5ba23e4203e830982790f7cc8c7a8de762c447"   # RECOGIDA_V2.md, sello de la carpeta D4
# RONDA 7: el tar de D4, de d4/config_d4.json «sha256_tar_esperado» (sólo ese campo; config_d4.json sha d4cd6608…). Su
# «sha256_arbol_esperado» es D4_ANCLA.
D4_TAR = "d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36"
# RONDA 7 (R4): la vista D2-A de la recogida v2 de la que salen el rango probado y los límites de incertidumbre (p99) de
# config_runtime_p99_D2A.json («guarda_incertidumbre_origen»); n = 318
VISTA_D2A_SHA = "3ad4e5cb7edc388d61ed5b6c20b78ca70c68ffe5c07408cd7a1b64946246dab9"
MAQUINAS = ("gpuedge", "a6000")
SUBDESTINO = {"abierto": "rt", "sellado": "rt_D4_sellado", "prueba_ruta": "rt_prueba"}   # = bucle_rt.SUB
DESTINOS = ("abierto", "sellado", "prueba_ruta")
# variables que pone la sesión (bucle_rt.py → cola_rt.sh → corre_rt.sh) y no el acta, y las que pone bash solo
DE_LA_SESION = ("ACTA", "ACTA_SHA", "CONGELADO_SHA", "CERROJO_FD", "RT_LIMPIO", "RT_ENTORNO_MAL")
BASH_AUTO = ("PWD", "SHLVL", "_", "OLDPWD", "__CF_USER_TEXT_ENCODING")   # la última la pone macOS a todo proceso (baterías)
# las que el acta tiene que fijar (valor o null), y ninguna más
VALORES = ("SINC", "HOLGURA_ZONA", "MUNDO_B1", "RT_MEMO", "PY_RT", "RT", "HOME", "PATH", "LANG", "USER", "LOGNAME",
           "PYTHONDONTWRITEBYTECODE")   # la última = "1": nada de __pycache__ en las carpetas congeladas (env -i la quitaba)
# las que deciden el experimento: si quien lanza las trae con OTRO valor, no se tapan con env -i, se para (G3)
DE_EXPERIMENTO = ("SINC", "HOLGURA_ZONA", "MUNDO_B1", "RT_MEMO", "PY_RT", "RT")
SIN_PONER_EXPERIMENTO = ("RC_GUIONES", "PAD_CERRADO")
FIJADAS_POR_CORRE_RT = ("ROS_DOMAIN_ID", "RMW_IMPLEMENTATION", "CYCLONEDDS_URI", "BANCO_ID", "SIM_EXTRA", "LOGDIR",
                        "ROS_LOG_DIR", "SIM2D_SHA", "RC_GUIONES (sólo a planta_ros, = el banco)")

# ---------------------------------------------------------------- RONDA 8 (REVISION_RONDA7 V1, V2 y las listas de D4)
# V1 · la configuración de la evaluación, POR VALOR: config_runtime_p99_D2A.json tal como la dejó la ronda 7 (I169) y la
# revisó REVISION_RONDA7 (0d9af2a1…, igual en el Mac y en gpuedge), y sus valores EFECTIVOS (rt/config.valores: DEFECTO
# con lo del fichero encima, que es lo que usa planta_ros.py).
CONFIG_EVAL_SHA = "0d9af2a103ff45675a4726008783536e5ad8aba036103235c67a4ee67feeb6e6"
CONFIG_EVAL_VALORES = dict(          # los campos que deciden qué cuenta como cruce, aborto o éxito, uno a uno
    max_recolocaciones=2, holgura_min=0.01, sigma_pos_max=0.11154918217895692, sigma_yaw_max=5.7514314146889625,
    guarda_incertidumbre_aplica_a_B1=True, fuera_de_rango_no_cruza=True, no_cruzar="parar", c25_busqueda=False,
    busqueda_paso_d=0.15, busqueda_paso_l=0.04, busqueda_paso_th=4.0, busqueda_radio_pasos=[1, 2, 2],
    consenso_k_de_n=[[4, 5], [8, 10]], rejilla_objetivo=dict(d=[0.4, 1.2, 0.02], l=[-0.2, 0.2, 0.01], th=[-20.0, 20.0, 1.0]))
# sha_config_efectiva(rt/config.valores(config_runtime_p99_D2A.json)) con rt/config.py 6a17cf67… (calculado en el Mac,
# jueves 26-nov-2026 23:5x CET): cambia si cambia un valor del fichero o de rt/config.DEFECTO
CONFIG_EVAL_EFECTIVA_SHA = "3ea31e28f6002b9a0f06983d5897e0f367954462af3bb7c5334e4f361deab6cc"
# V1 · la regla de éxito: la MISMA con que se etiquetaron D2-A, D2-B y D3 en la recogida v2. Evidencia [C]: RECOGIDA_V2.md
# §1 (L25) «analiza_rc.py → analiza_v3, éxito seguro v3, HOLGURA_ZONA=cruce»; REGISTRO_V2.md L49 «HOLGURA_ZONA=cruce por
# defecto»; post/analiza_maquina.sh (el guion que etiquetó) no pone HOLGURA_ZONA y guiones_v2/analiza_v3.py L20 toma
# «cruce» por defecto; d4/lector_d4.analiza_real etiqueta D4 con HOLGURA_ZONA="cruce" (I158).
HOLGURA_ZONA_EVAL = "cruce"
# V2 · el diseño de la evaluación: las cuatro políticas sobre cada ensayo de D4 (I169: B1 se corre otra vez)
POLITICAS_EVAL = ("B1", "C2", "C2.5", "C3")
# D4 · número de ensayos, sin abrir D4: RECOGIDA_V2.md §0 y §2 («202 de D4, sellados»; «Escritos 202 (esperados 202)»)
# y RUNTIME_LISTO §8 (101 celdas × 2). El lector lo vuelve a comprobar contra el manifiesto público del tar.
D4_ENSAYOS = 202
GENERADO = "rt_D4_sellado"           # carpeta (al lado de la del runtime) donde el lector escribe listas, lotes y conjunto

# ---------------------------------------------------------------- RONDA 9 (REVISION_RONDA8 y la C3 real FALLIDA)
# Una condición FALLIDA sólo PROBADA: los veredictos que valen y de qué condición es cada escalera (= d4/lector_d4.py)
VEREDICTOS_FALLIDA = ("FALLIDA", "NO_CONSTRUIBLE")
ESCALERA_DE = {"C2": ("C2",), "C2.5": ("C2.5",), "C3": ("C3", "CCM")}
# el ESCALERA_<X>.json de la corrida REAL de cada condición que fracasó, por valor. C3: c2c3_local/real/C3/escalera_C3_E1/
# ESCALERA_C3.json (cerrado 2026-11-27 00:42:29 CET; leído en el Mac el viernes 27-nov-2026 hacia las 00:55 CET para su sha,
# su veredicto y su motivo). Si un día fallara C2.5 (o C2), su sha entra aquí tras revisarlo, igual.
FALLIDAS_REVISADAS = {
    "C3": dict(sha256="141ace075fe289d5e3430dfa5ae344b391c935e10b2a0ff2b757bbb77a483105",
               corrida_real="sesion_2026-11-26_recogida_v2/c2c3_local/real/C3/escalera_C3_E1/ESCALERA_C3.json",
               motivo="C3 se informa como fallida: sin consenso 8 de 10 (6 salidas válidas < 8); no se reconstruye",
               # RONDA 10 (REVISION_RONDA9 M3): el código de validación de cada llamada NO válida, por valor. Fuente: los
               # códigos que imprimió la orden «valida» en c2c3_local/real/C3/INFORME_C3.md (órdenes 5 y 11 y el recuento
               # final: «tres son EXPANSION_NO_SOPORTADA y una es ESQUEMA»), numeradas como el ESCALERA (E0 = 1–5, E1 =
               # 6–10). No sale de ninguna respuesta ni de validacion.json (no se abren). invalidas_de_fallida lo cruza con
               # las «validas» del ESCALERA. Lo fijé yo en la ronda 10: lo tiene que mirar el revisor.
               invalidas=dict(por_llamada={"1": "EXPANSION_NO_SOPORTADA", "2": "EXPANSION_NO_SOPORTADA",
                                           "9": "EXPANSION_NO_SOPORTADA", "10": "ESQUEMA"},
                              fuente="c2c3_local/real/C3/INFORME_C3.md (órdenes 5 y 11; «Lo raro, y lo que queda abierto»)",
                              pregunta="por qué el modelo propone expansiones que el validador no admite: pregunta abierta "
                                       "para Adrián o para Renxi (INFORME_C3.md)"),
               # RONDA 15: la regla A la sustituye. Ya no es condición: en una evaluación va como registro HISTÓRICO («historicas»)
               # RONDA 24: esta fallida es de la C3 de GPT-OSS. La regla A sigue siendo la regla; la política de hoy con esa regla es la
               # de Kimi K2.5 (a0ad764a…dd04). La primera con la regla A, la de gpt-oss (006f391d…2735), está en POLITICAS_SUSTITUIDAS_EVAL
               sustituida=dict(por="C3 con la regla A (región recortada al mapa): hoy la política a0ad764a…dd04, de Kimi K2.5 (RONDA 24); la "
                                   "primera con esa regla fue la de gpt-oss, 006f391d…2735, que ya no es la de la evaluación",
                               autorizacion="«A» de Adrián, 27-nov-2026 11:23:53 CET (c2c3_local/AUTORIZACION_ADRIAN_2026-11-27_recorte_C3.md, "
                                            "sha256 98ab0fefc702557ec55ed53f30af4522a20a6216db325b1a16e07053737e6fd0)",
                               regla_anterior="tolerancia 0 celdas: región ⊆ componentes seleccionados del mapa (§11.5 «may not expand»)",
                               modelo="gpt-oss (el modelo externo de entonces, hoy abandonado)")),
    # RONDA 24 (28-nov-2026): la C2 de KIMI K2.5 con la regla de antes (en relationships[*].variables, sólo los nueve nombres de VARS_C2;
    # validador llm_comun fcd36798…). Su escalera dijo FALLIDA (cerrada 2026-11-28 22:04:33 CET): 3 válidas de 10. La sustituye la C2 de
    # la regla B (decisión de Adrián de las 22:33). sha, veredicto y motivo medidos en el Mac el 28-nov-2026 hacia las 23:50 CET con
    # veredicto_fallida (no se abrió ninguna respuesta). Sus corridas están apartadas enteras en
    # c2c3_mantle/kimi-k2.5/real/C2/corridas_antes_reglaB/ (registro de sha: c2c3_mantle/regla_B/REGISTRO_corridas_C2_antes_reglaB.json,
    # sha256 ac177c68…71bd); el ESCALERA cita la ruta real/C2/corridas/…, que hoy ocupa la corrida nueva (INFORME_K25.md).
    "C2": dict(sha256="ced7f602a4c5acc884bc18255737e7ea8ea7a686b4c3a624d142d6f89aedbb35",
               corrida_real="sesion_2026-11-26_recogida_v2/c2c3_mantle/kimi-k2.5/real/C2/escalera_C2_E1/ESCALERA_C2.json",
               motivo="C2 se informa como fallida: sin consenso 8 de 10 (3 salidas válidas < 8); no se reconstruye",
               # el código de cada llamada NO válida, por valor, numeradas como el ESCALERA (E0 = 1–5, E1 = 6–10). Fuente:
               # c2c3_mantle/kimi-k2.5/real/INFORME_K25.md (sha256 1c7ed7ae…62a6), órdenes «C2·5 valida» («válidas [2, 4, 5]; la 1 y la 3
               # VARIABLE_NO_ADMITIDA») y «C2·11 valida» («válidas []; las cinco VARIABLE_NO_ADMITIDA»). No sale de ninguna respuesta
               # ni de validacion.json (no se abren). Lo fijó la ronda 24 con el dato de su encargo: lo tiene que mirar el revisor.
               invalidas=dict(por_llamada={"1": "VARIABLE_NO_ADMITIDA", "3": "VARIABLE_NO_ADMITIDA", "6": "VARIABLE_NO_ADMITIDA",
                                           "7": "VARIABLE_NO_ADMITIDA", "8": "VARIABLE_NO_ADMITIDA", "9": "VARIABLE_NO_ADMITIDA",
                                           "10": "VARIABLE_NO_ADMITIDA"},
                              fuente="c2c3_mantle/kimi-k2.5/real/INFORME_K25.md (órdenes «C2·5 valida» y «C2·11 valida»)",
                              pregunta="cerrada por la regla B (Adrián, 28-nov-2026 22:33): el prompt de C2 da al modelo doce nombres en "
                                       "su diccionario de datos y el validador sólo admitía nueve en relationships[*].variables "
                                       "(c2c3_mantle/regla_B/DESVIACION_REGLA_B.md)"),
               sustituida=dict(por="C2 con la regla B (en relationships[*].variables se admiten los doce nombres del diccionario de datos "
                                   "del prompt; las condiciones no cambian), política c120050e…1f62, de Kimi K2.5",
                               autorizacion="«admito tu propuesta, pero el tope son 40 $, no mas,» de Adrián, 28-nov-2026 22:33 CET "
                                            "(c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md, sha256 "
                                            "d27f5836edda1007c68a31950d86d0288f98087ca11b4c11c3b9ee936ccbbd30)",
                               regla_anterior="en relationships[*].variables sólo se admitían las nueve variables de estado (VARS_C2; "
                                              "validador llm_comun fcd36798…e9f8)",
                               modelo="Kimi K2.5 (moonshotai.kimi-k2.5, Amazon Bedrock por bedrock-mantle): el mismo modelo que la C2 de hoy")),
}
# RONDA 15: en una evaluación, la C2 y la C3 son las de las escaleras reales, por sha.
# RONDA 24 (cambio de modelo externo): las de KIMI K2.5. C2: c2c3_mantle/kimi-k2.5/real/C2/corridas/C2_E0/politica_consenso_C2.json, la de
# la regla B (su escalera, escalera_C2_reglaB/ESCALERA_C2.json d1ad49da…, OK en E0). C3: …/real/C3/corridas/C3_E0/politica_consenso_C3.json,
# la de la regla A (su escalera, escalera_C3/ESCALERA_C3.json 51740d4f…, OK en E0). shasum en el Mac, 28-nov-2026 23:39 CET. Las de
# gpt-oss que había aquí (12d98421…, 006f391d…) están en POLITICAS_SUSTITUIDAS_EVAL.
POLITICAS_LLM_EVAL = {"C2": "c120050e57cf4a5cdebad71ae98f9f991994efd8e633fc6458d1dac571c51f62",
                      "C3": "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04"}
# RONDA 15: los papeles de la regla A de C3, por valor (shasum en el Mac, 27-nov-2026; sesion_2026-11-26_recogida_v2/c2c3_local/…)
# RONDA 24 (medidos otra vez en el Mac el 28-nov-2026 hacia las 23:55 CET: los tres iguales): siguen en el acta. La DESVIACIÓN define la
# regla A y sigue VIGENTE (la C3 de Kimi K2.5 se validó con esa regla). El INFORME y la ESCALERA de entonces son de la corrida de
# gpt-oss: SÓLO HISTÓRICOS; esa escalera señala la política 006f391d…, que ya no es la del acta (queda atada por su sha).
DOCUMENTOS_C3_REGLA_A = {
    "DESVIACION_RECORTE_C3.md": "72e479b60bb32b2caa96c3287da1bce4a1e2d5454c7b1c03dafd48953d7db3e7",      # recorte_C3/
    "INFORME_C3_RECORTE.md": "b2dd22ca2149f179a97ab5c692acbc827a293a47a2a373ecf3159710aea94b06",         # recorte_C3/real/
    "ESCALERA_C3.json": "ef3ec202501606fc4cfc65eb91e01df02aa3af4a01fd564f6fc6a58cbdb89d4e"}              # recorte_C3/real/C3/escalera_C3/
DOCUMENTOS_C3_SOLO_HISTORICOS = ("INFORME_C3_RECORTE.md", "ESCALERA_C3.json")                            # RONDA 24: los de la corrida de gpt-oss
AUTORIZACION_C3_REGLA_A = "98ab0fefc702557ec55ed53f30af4522a20a6216db325b1a16e07053737e6fd0"   # sólo su sha (no entra en el acta)

# ---------------------------------------------------------------- RONDA 24 (28-nov-2026): el MODELO EXTERNO y la regla B de C2
# El modelo externo de C2 y C3, por valor. Medido el 28-nov-2026 a las 23:48 CET en el Mac con rt/procedencia.corrida_v6 sobre las dos
# políticas (sin abrir ninguna respuesta): cada una, una tanda (E0, n = 5, k = 4, las cinco válidas), config_base a3b62a18…fa27 y modelo
# devuelto «moonshotai.kimi-k2.5» en las dos. El resto de lo que dice el bloque (proveedor, punto, región, qué es «pleno») es de los
# papeles (DESVIACION_MANTLE.md, INFORME_K25.md: 65 536 de salida, razonamiento high, temperatura 1,0, top_p 1,0, sin semilla,
# 0 reintentos), no medido aquí.
MODELO_EXTERNO_EVAL = dict(
    nombre="Kimi K2.5 (Bedrock)", modelo="moonshotai.kimi-k2.5", proveedor="Amazon Bedrock", punto="bedrock-mantle", region="us-east-1",
    configuracion="pleno", config_base_sha256="a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27",
    condiciones=["C2", "C3"], sin_modelo_externo=["B1", "C2.5"],
    reglas={"C2": "regla B (Adrián, 28-nov-2026 22:33): en relationships[*].variables se admiten los doce nombres del diccionario de datos "
                  "del prompt; las condiciones no cambian. Validada con llm_comun 91ef27af…dcb6, el desplegado. El esquema descriptivo "
                  "llm/esquemas/c2_politica.schema.json NO se ha actualizado (sigue con nueve nombres) y no lo valida nadie",
            "C3": "regla A (Adrián, 27-nov-2026): la región se recorta al mapa. Validada con llm_comun fcd36798…e9f8; el código de C3 es "
                  "idéntico en el desplegado (rt/procedencia.LLM_COMUN_EQUIVALENTES, la pareja de C3)"},
    anterior="gpt-oss: se abandona (decisiones posteriores K2, K3 y K4); sus políticas quedan como historia en «politicas_sustituidas»",
    nota="los mismos prompts que con gpt-oss (prep_C2_v2 y prep_C3_recorte, por el sha de sus mensajes). «same external LLM» (Renxi, "
         "28-nov 14:28:32) se aplica a C2 y C3: C2.5 no usa modelo externo (nota del encargo de la ronda 24, no es cita de Renxi)")
# el validador desplegado, por valor: llm/llm_comun.py con la regla B (shasum en el Mac, 28-nov-2026 23:39 CET; el de antes,
# fcd36798…e9f8, está en llm/llm_comun.py.antes_20261128r)
LLM_COMUN_EVAL = "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6"
# los papeles del cambio de modelo y de la regla B, por valor (shasum en el Mac, 28-nov-2026 23:39 CET;
# sesion_2026-11-26_recogida_v2/c2c3_mantle/…). Las dos escaleras dicen OK en E0 y señalan las políticas de POLITICAS_LLM_EVAL
# (leídos sólo su veredicto, su condición y su «vigente»).
DOCUMENTOS_MODELO_EVAL = {
    "DESVIACION_MANTLE.md": "a374f57bc464995b7b9ad35476a8065c1d2d2b3714a933a9d4dc1cd01a115f64",                       # c2c3_mantle/
    "INFORME_K25.md": "1c7ed7aef8d7e5e0ef765c16eb6d7f9809f4db635998e727cb06b526050d62a6",                             # kimi-k2.5/real/
    "DESVIACION_REGLA_B.md": "085b3266897f6feda269d26b6335c843c4241243b937db5559ce113c717bd273",                      # regla_B/
    "AUTORIZACION_ADRIAN_2026-11-28_regla_B.md": "d27f5836edda1007c68a31950d86d0288f98087ca11b4c11c3b9ee936ccbbd30",  # c2c3_mantle/
    "ESCALERA_C2.json": "d1ad49dac62b34660d030088430c4ff20037f4ae0f18fa982442cdda68daea73",      # kimi-k2.5/real/C2/escalera_C2_reglaB/
    "ESCALERA_C3.json": "51740d4f61a3f4a71bb737a81d8a36f05db8e6db80a8b70e384767244fad0c07"}      # kimi-k2.5/real/C3/escalera_C3/
ESCALERAS_MODELO = {"ESCALERA_C2.json": "C2", "ESCALERA_C3.json": "C3"}     # de qué condición es cada escalera nueva
# las políticas que SÍ se construyeron con gpt-oss y dejan de ser las de la evaluación por el cambio de modelo: HISTORIA, por valor.
# No son fallidas (sus escaleras dijeron OK) ni condición. sha medidos en el Mac el 28-nov-2026 hacia las 23:55 CET (shasum de los
# ficheros por su nombre, sin abrirlos): c2c3_local/real/C2/corridas/C2_E0/politica_consenso_C2.json y
# c2c3_local/recorte_C3/real/C3/corridas/C3_E0/politica_consenso_C3.json.
POLITICAS_SUSTITUIDAS_EVAL = [
    dict(id="C2 de gpt-oss", cond="C2", modelo="gpt-oss", politica_sha256="12d984210764d94919e13c7a1f0be90b4d55a5611fecc3f1be5572e0652d67cf",
         regla="la de entonces (validada con llm_comun 155d9fc0…6646)", construida="2026-11-26, con su escalera real (OK)",
         motivo="deja de ser la política de la evaluación por el cambio de modelo externo: gpt-oss se abandona (decisiones posteriores K2, "
                "K3 y K4)",
         sustituida_por="la C2 de Kimi K2.5 con la regla B, política c120050e…1f62 (POLITICAS_LLM_EVAL)"),
    dict(id="C3 de gpt-oss con la regla A", cond="C3", modelo="gpt-oss",
         politica_sha256="006f391dc24fb25c4ffb91ec2600f1edfa273e177eb24c8b06e10bb2e4942735",
         regla="regla A (recorte de la región al mapa; decisión posterior RA)", construida="2026-11-27, con su escalera real (OK): "
         "ESCALERA_C3.json ef3ec202…9d4e, que sigue en «documentos_c3» como papel sólo histórico",
         motivo="deja de ser la política de la evaluación por el cambio de modelo externo: gpt-oss se abandona (decisiones posteriores K2, "
                "K3 y K4)",
         sustituida_por="la C3 de Kimi K2.5 con la misma regla A, política a0ad764a…dd04 (POLITICAS_LLM_EVAL)"),
]
# RONDA 10 (REVISION_RONDA9 M4): los sha COMPLETOS revisados del código clave (rt/acta.py, informe_fase8.py, d4/lector_d4.py).
# RONDA 13 (REVISION_RONDA12 §4.4): ya NO viven aquí (un fichero no puede llevar su propio sha). Están en un fichero aparte,
# runtime/revisados.json (esquema REVISADOS_ESQUEMA), que el acta fija por su sha («revisados»: {fichero, sha256}) y lleva en
# su lista blanca; lo lee revisados(A). Los valores no han cambiado (los de REVISION_RONDA9.md §M4).
REVISADOS_ESQUEMA = "revisados/1"
REVISADOS_CLAVES = ("rt/acta.py", "informe_fase8.py", "d4/lector_d4.py", "rt/metricas.py")   # RONDA 19 (m3): y rt/metricas.py
# la receta de D4, por valor (REVISION_RONDA8 §4.5): el lector que genera las listas, su configuración y plan_lazo.py
# RONDA 11: y d4/evalua_131.py (G1). El lector y config_d4.json cambian (G1, G2, M1). Los tres sha nuevos los fijé yo.
# RONDA 12: el lector (7d296047… → denominador en APERTURA.json y D4 de los bancos vetada) y el conductor (3c0d0646… → PY_RT
# del acta y denominador) cambian; plan_lazo.py y config_d4.json, iguales. Los dos sha nuevos los fijé yo.
# RONDA 13: el lector (e5808236… → raíz del acta en congela, abre y listas; es_d4_recogida sin la condición del padre) y el
# conductor (4fecef91… → raíz del acta; librerías = las del C2.5 congelado, scipy incluido) cambian; plan_lazo.py y
# config_d4.json, iguales. Los dos sha nuevos los fijé yo (shasum en el Mac, 27-nov-2026 hacia las 04:45 CET): revísense.
# RONDA 14: el lector (57340353… → sólo el docstring de raiz_del_acta, m1.1: «una por registro», no «una por máquina»); el
# conductor, plan_lazo.py y config_d4.json, iguales. El sha nuevo lo fijé yo (shasum en el Mac, 27-nov-2026 hacia las 11:30 CET): revísese.
# RONDA 15: el lector (2d771ae6… → abre PARA con el MISMO manifiesto, aclaración A2; retira con la guarda de la raíz, m1.2) y el
# conductor (0e3b12a7… → sólo el texto de «una por registro», m6) cambian; plan_lazo.py y config_d4.json, iguales. Los fijé yo
# (shasum en el Mac, 27-nov-2026, 13:02 CET por date): revísense.
# RONDA 16: el conductor (86f9fcb2… → C3 en el §13.1; la lectura «politica» principal y «runtime» secundaria, L131; B1 referencia
# secundaria) cambia; el lector, plan_lazo.py y config_d4.json, iguales. Lo fijé yo (shasum en el Mac, 27-nov-2026, 14:27:55 CET
# por date): revísese.
# RONDA 17: el conductor (1fa543d1… → sólo el rótulo de B1 en su texto, «línea base secundaria», m4) cambia; el lector, plan_lazo.py
# y config_d4.json, iguales. Lo fijé yo (shasum en el Mac, 27-nov-2026, 19:11:56 CET por date): revísese.
# RONDA 18: el conductor (18992728… → sólo el texto de B1 en «decision», que cita el protocolo del 24-nov, y el docstring) cambia;
# el lector, plan_lazo.py y config_d4.json, iguales. Lo fijé yo (shasum en el Mac, 27-nov-2026, 20:03:42 CET por date): revísese.
# RONDA 19: plan_lazo.py (413ec526… → D3: todos los lotes en gpuedge, ensayos enteros por lote) y el conductor (d03e67f2… → D2: el
# §13.1 de los subconjuntos del §8, descriptivo, aparte) cambian; el lector y config_d4.json, iguales. Los fijé yo (shasum en el Mac,
# 28-nov-2026, 09:44:40 CET por date): revísense.
# RONDA 20 (m1 de REVISION_RONDA19): el conductor (bbd58eb2… → en una evaluación, un subconjunto del §8 vacío o una celda que no casa
# PARA; «celdas_no_casan» en la salida) cambia; el lector, plan_lazo.py y config_d4.json, iguales. Lo fijé yo (shasum en el Mac,
# 28-nov-2026, 10:39:59 CET por date): revísese.
# RONDA 21 (D3′): plan_lazo.py (3eab9994… → reparto por celdas entre gpuedge y la A6000; duracion) y el lector (f6d08ac2… → exporta;
# listas y abre sólo en la máquina de D4) cambian; el conductor y config_d4.json, iguales. Los fijé yo (shasum en el Mac, 28-nov-2026,
# por date en RONDA21.md): revísense.
RECETA_EVAL = {"lector_d4.py": "f74defbb980837b4f4882feaeb0a8eafe7b527c44211b5e02a7fcf6b15f48843",       # RONDA 21 (D3′)
               "plan_lazo.py": "70673dda7f7b2bd4f63343d1725f411365bfb9ea05eba8f069fc9cf4deadf06e",       # RONDA 21 (D3′)
               "config_d4.json": "b91b52f4db28a09351a5706d503ce90d49307cd624a6d4f3c7e34f58c9f988bf",
               "evalua_131.py": "289b89652d98124b5116388056c5dfb15e987e89d197adb4cc6787763c1c0868"}   # RONDA 20 (m1)
RECETA_CLAVES = ("lector_d4.py", "plan_lazo.py", "config_d4.json", "evalua_131.py")
# RONDA 18 (m4 de REVISION_RONDA17): el conductor del §13.1 (d4/evalua_131.py) NO va en «revisados» (REVISADOS_CLAVES son tres y
# escribe_acta para con otra cosa). Si la revisión lo apunta, va APARTE, en «tambien_revisado» {"d4/evalua_131.py": sha}. Ya queda
# atado por valor en RECETA_EVAL (dentro de este fichero): si está, tiene que ser ese mismo sha.
TAMBIEN_REVISADO_CLAVES = ("d4/evalua_131.py",)


def comprueba_tambien_revisado(J):
    """RONDA 18 (m4): [motivo] vacío si el JSON del fichero de revisados no trae «tambien_revisado», o lo trae con exactamente
    {"d4/evalua_131.py": sha de 64} y ese sha es RECETA_EVAL["evalua_131.py"]."""
    if not isinstance(J, dict) or "tambien_revisado" not in J:
        return []
    T = J["tambien_revisado"]
    if not isinstance(T, dict) or sorted(T) != sorted(TAMBIEN_REVISADO_CLAVES) or not all(HEX64.match(str(v)) for v in T.values()):
        return ["«tambien_revisado» del fichero de revisados no es {%s: sha de 64}" % ", ".join(TAMBIEN_REVISADO_CLAVES)]
    if T["d4/evalua_131.py"] != RECETA_EVAL["evalua_131.py"]:
        return ["«tambien_revisado» d4/evalua_131.py (%s…) no es el conductor de RECETA_EVAL (%s…)" % (
            T["d4/evalua_131.py"][:16], RECETA_EVAL["evalua_131.py"][:16])]
    return []
# RONDA 11 (REVISION_RONDA10 G2): la ETIQUETA de D4, por valor. Los seis guiones de la recogida que entran en ella (sha completo,
# iguales en el Mac, guiones_v2, y en gpuedge, rv_guiones; medidos el 27-nov-2026 hacia las 02:50 CET y 01:53 GMT)
GUIONES_ETIQUETA = ("analiza_rc.py", "analiza_v3.py", "salud_rc.py", "vista_politica.py", "sella_rc.py", "huella_b1.py")
GUIONES_D4_EVAL = {"analiza_rc.py": "f36900e077a26a31bcfa313d95842222ae0110d9a58194c97065099f477fff28",
                   "analiza_v3.py": "970825f057079cd000e93fd8f45889f90a8f0ff77d59649c49dbdb862f629ad8",
                   "salud_rc.py": "4cb0a12cb598b44798feea40a7e1de990c9645173f6c5ad531eaaff3df44a31b",
                   "vista_politica.py": "a8e43babb1674c32c28980727b70fc4cfd08cb02f96054d75a95a240137746e0",
                   "sella_rc.py": "163b24b4dba4447dff38d4165ec1e44767709727bb4f240250517564702a40e0",
                   "huella_b1.py": "30d8139047eb2fdd52c6a1a823541cb5c4a887b4002b7438358c1861d37c275c"}
# los mapas con que se etiquetaron D2-A, D2-B y D3 en gpuedge: post/analiza_maquina.sh de la recogida v2 pone
# MUNDO_B1=../rvg_1/mapa_fino/mapa_25mm_vano.yaml y MAPA_NAV=../rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml [C]; sha256sum de
# rvg_1..rvg_4 en gpuedge el 27-nov-2026 01:53 GMT [M]: los cuatro bancos iguales. En la a6000, rva_1 medido el 27-nov-2026 a las
# 03:43:25 GMT (runtime_humo/RONDA13.md §6, sha256sum de las cuatro rutas en sólo lectura) [M]: los cuatro iguales a estos.
# rva_2…rva_8 y lo de dentro del contenedor, sin medir.
MAPAS_D4_EVAL = {"MUNDO_B1": dict(yaml_sha256="63d5fb26f40ba371c0e7cb6fffceb857ab2c4a92548999b9012c3d8fc72c3697",
                                  imagen_sha256="657bbd361c9944fdc5e7cd428f617b7511811c228addfbfcb94b799d5e9bd564"),
                 "MAPA_NAV": dict(yaml_sha256="1d54473c97b1da3da73196a2ebfe7e2e35055090a6bacf00f4a4ccd070f38e00",
                                  imagen_sha256="adebafe79c64514aca39e419615e0b94e489f0daabd9489a9fede421911f1587")}
# el intérprete con que se etiquetaron: analiza_maquina.sh lanza «python3» (el del sistema, no el venv de C2.5) [C]. En
# gpuedge, /usr/bin/python3 → /usr/bin/python3.10 (el venv_c25 tiene el MISMO binario y otro numpy, 1.26.4) [M, 01:53 GMT]
INTERPRETE_D4_EVAL = dict(sha256="a2f33a6e006989270f4340528eb61f8f97366e00a5d1b602ac8672ea44fc56ae", python="3.10.12",
                          numpy="1.21.5", yaml="5.4.1", PIL="9.0.1")

# RONDA 21 (D3′) · DÓNDE CORRE LA FASE 8, por valor. La máquina de D4 (la única donde se abre y se generan las listas) y las dos de la
# fase 8. La A6000: 8 bancos rva_1…rva_8, cada uno en un contenedor de la imagen del banco de la recogida, por su ID, con --cpus 2 (como
# en la recogida, bucle_rc), y el árbol del anfitrión (~/summit_banco_a6) montado en /home/ros/summit_sesiones, la MISMA ruta que en
# gpuedge, así que las rutas absolutas del acta (RT, PY_RT, HOME…) son las mismas dentro del contenedor. Medido en la A6000 el
# 28-nov-2026 a las 10:31 GMT, sólo lectura (runtime_humo/ronda21/a6000_contenedor.out): la imagen summit-banco:humble-20261014 tiene el
# ID de abajo, sin RepoDigests (hecha en local, 2026-10-14); dentro, usuario ros (uid 1000, el mismo que icra en el anfitrión), HOME
# /home/ros, /usr/bin/python3 → python3.10 con el MISMO binario que gpuedge (a2f33a6e…), Python 3.10.12, numpy 1.21.5, yaml 5.4.1, PIL
# 9.0.1 (= INTERPRETE_D4_EVAL), scipy 1.8.0, sin sklearn ni joblib (el C2.5 va con el venv_c25 del árbol, desplegado); y
# /opt/ros/humble/setup.bash y /home/ros/summit_sim2d_v2/teb_ws/install/setup.bash con el MISMO sha que en gpuedge [M].
MAQUINA_D4 = "gpuedge"
FASE8_MAQUINAS_EVAL = {
    "gpuedge": dict(bancos=["rvg_1", "rvg_2", "rvg_3", "rvg_4"], donde="anfitrion"),
    "a6000": dict(bancos=["rva_%d" % k for k in range(1, 9)], donde="contenedor", cpus=2,
                  imagen=dict(nombre="summit-banco:humble-20261014",
                              id="sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301"),
                  montaje=dict(anfitrion="~/summit_banco_a6", contenedor="/home/ros/summit_sesiones"), usuario="1000:1000",
                  # RONDA 22 (m-6): el python del ANFITRIÓN de la A6000 (bucle_rt, devuelve_a6000), fijado: el MISMO binario que gpuedge
                  # (medido el 28-nov 12:05 CET en las dos: /usr/bin/python3.10 a2f33a6e…, 3.10.12), y lanzado con -I
                  # y DENTRO DEL VENV DEL PY_RT, desplegado (venv_del_py_rt): bucle_rt importa salud_rt → salud_rc → analiza_v3 → numpy, y
                  # el /usr/bin/python3.10 de la A6000 con -I no tiene numpy (el suyo, 1.24.4, está en ~/.local); el venv trae el MISMO
                  # numpy 1.26.4 que gpuedge (ensayo general de la ronda 22)
                  anfitrion_python=dict(ruta="/usr/bin/python3.10",
                                        sha256="a2f33a6e006989270f4340528eb61f8f97366e00a5d1b602ac8672ea44fc56ae", aislado=True,
                                        venv_del_py_rt=True)),
}


def comprueba_python_anfitrion(A, maquina="a6000"):
    """RONDA 22 (m-6): [motivo] vacío si ESTE proceso corre con el python del anfitrión que fija el acta («anfitrion_python» de su
    máquina en fase8_maquinas: el binario por su ruta real y su sha, y -I). Un acta de prueba sin el campo no lo pide; una evaluación sí."""
    P = fase8(A, maquina).get("anfitrion_python")
    if not P:
        return [] if A.get("tipo") != "evaluacion" else ["el acta no fija el python del anfitrión de %s (fase8_maquinas)" % maquina]
    ex = os.path.realpath(sys.executable or ""); malos = []
    if ex != os.path.realpath(P.get("ruta") or "") or not os.path.isfile(ex) or sha(ex) != P.get("sha256"):
        malos.append("el python de este proceso (%s) no es el del acta (%s, %s…)" % (ex, P.get("ruta"), str(P.get("sha256"))[:16]))
    if P.get("aislado") and not sys.flags.isolated:
        malos.append("el python del anfitrión se lanza con -I (aislado) y éste no")
    if P.get("venv_del_py_rt"):                                       # RONDA 22: el venv del PY_RT, desplegado en este anfitrión
        py = valores(A).get("PY_RT") or ""
        venv = en_anfitrion(A, os.path.dirname(os.path.dirname(py)), maquina) if py.endswith("/bin/python") else None
        if not venv or sys.prefix == sys.base_prefix or os.path.realpath(sys.prefix) != os.path.realpath(venv):
            malos.append("el python del anfitrión corre dentro del venv del PY_RT del acta, desplegado aquí (%s), y éste en %s" % (venv, sys.prefix))
    return malos


def en_anfitrion(A, p, maquina="a6000"):
    """RONDA 22: una ruta del acta (las de gpuedge, = las de dentro del contenedor) en el anfitrión de `maquina` (= bucle_rt.al_anfitrion)."""
    mo = fase8(A, maquina).get("montaje") or {}
    h, c = os.path.expanduser(mo.get("anfitrion") or "~/summit_banco_a6"), mo.get("contenedor") or "/home/ros/summit_sesiones"
    return h + p[len(c):] if p and (p == c or p.startswith(c.rstrip("/") + "/")) else p
# RONDA 22 (ensayo general, 28-nov 12:24 GMT): el LANG con que corren los trabajos (corre_rt.sh: env -i con los valores del acta). La
# imagen del banco de la A6000 sólo trae los locales C, C.utf8 y POSIX (medido: «locale -a» dentro); con el LANG de gpuedge
# (en_US.UTF-8) el python de dentro aplica la coerción de PEP 538, pone LC_CTYPE=C.UTF-8 en su entorno, y «entorno_acta.py comprueba»
# (estricto) PARA cada trabajo: «variables fuera del acta en el entorno: ['LC_CTYPE']» (en el ensayo general, los 32 trabajos de la
# A6000 salieron así, sin correr). Con C.UTF-8 en las dos máquinas no hay coerción y el locale es el mismo: escribe_acta lo fija por
# valor y una evaluación lo exige.
# RONDA 23: que los trabajos de gpuedge pasen de en_US.UTF-8 a C.UTF-8 es una decisión de Adrián que el agente principal deja en pie POR
# DEFECTO (no es palabra de Adrián; PROCEDIMIENTO_ACTA.md, «[PDP]»).
LANG_FASE8 = "C.UTF-8"
CONTENEDOR_A6000_MEDIDO = dict(python="3.10.12", python_sha256="a2f33a6e006989270f4340528eb61f8f97366e00a5d1b602ac8672ea44fc56ae",
                               numpy="1.21.5", yaml="5.4.1", PIL="9.0.1", scipy="1.8.0", sklearn=None, joblib=None,
                               ros_setup_sha256="12556a2725a823c3841f8fbab50892c8b8c69df9654d2a74761407226ecca4df",
                               teb_setup_sha256="2ee4dd4476d986a18711877bdee8c77dc87b58d882943c00a94c84f566c29781",
                               medido="2026-11-28 10:31 GMT, A6000, sólo lectura (runtime_humo/RONDA21.md §5)")
PAQUETE_ESQUEMA = "listas_d4_exporta/1"


def comprueba_fase8_maquinas(A):
    """RONDA 21 (D3′): [motivo] vacío si «fase8_maquinas» es la de FASE8_MAQUINAS_EVAL (en una evaluación, obligatoria) y los bancos
    del acta son exactamente los de las dos máquinas. En una prueba, si la trae, tiene que tener la misma forma (otros valores valen)."""
    F = A.get("fase8_maquinas")
    if A.get("tipo") == "evaluacion":
        if F != FASE8_MAQUINAS_EVAL:
            return ["«fase8_maquinas» no es la fijada por valor (rt/acta.FASE8_MAQUINAS_EVAL: gpuedge 4 bancos en el anfitrión; la A6000 8 "
                    "contenedores --cpus 2 de la imagen %s…)" % FASE8_MAQUINAS_EVAL["a6000"]["imagen"]["id"][7:23]]
        bs = sorted(os.path.basename(os.path.normpath(b)) for b in A.get("bancos") or [])
        esp = sorted(FASE8_MAQUINAS_EVAL["gpuedge"]["bancos"] + FASE8_MAQUINAS_EVAL["a6000"]["bancos"])
        if bs != esp:
            return ["los bancos del acta %s no son los de las dos máquinas de la fase 8 %s" % (bs, esp)]
        return []
    if F is None:
        return []
    if not isinstance(F, dict) or sorted(F) != sorted(FASE8_MAQUINAS_EVAL) or any(
            sorted(F[m]) != sorted(FASE8_MAQUINAS_EVAL[m]) for m in F if isinstance(F[m], dict)) or not all(isinstance(F[m], dict) for m in F):
        return ["«fase8_maquinas» no tiene la forma de rt/acta.FASE8_MAQUINAS_EVAL"]
    return []


def fase8(A, m):
    """RONDA 21: lo de la máquina m en «fase8_maquinas» del acta (o el valor fijado si el acta no lo trae: actas de prueba antiguas)."""
    return dict((A.get("fase8_maquinas") or FASE8_MAQUINAS_EVAL).get(m) or {})


# RONDA 14 · LAS DECISIONES DE ADRIÁN del 27-nov-2026 a las 11:20, DECLARADAS y fijadas por valor. «en_el_codigo» dice dónde casa
# el comportamiento. Una evaluación las lleva iguales; el informe y el resumen las imprimen.
# RONDA 15 (REVISION_RONDA14 G1): el «texto» es ahora LETRA POR LETRA el que el encargo de la ronda 15 pegó como literal del ancla
# del vault (el ancla no se abrió en la ronda 15). Lo que la ronda 14 había añadido al texto («se apunta, no para», «X6», «una
# evaluación») está ahora en «en_el_codigo», que es lectura del agente, no palabra de Adrián.
# RONDA 16 (REVISION_RONDA15 §3 y m2): la FUENTE es un fichero que NO escribe el agente que construye este código:
# runtime/DECISIONES_LITERAL_ANCLA.md, copiado del ancla del vault por el agente principal (sesión e4489200) el 27-nov-2026 a las
# 13:50 CET, con su sha fijado aquí. El «texto» de las cinco es letra por letra el de sus cinco líneas (comillas angulares, y las
# comillas invertidas de `revisados.json`, que el fichero trae «tal cual»); DEC.0 de pruebas/ensayo16.py lo compara con el fichero
# por sha y por texto.
# RONDA 19: el fichero lleva ahora también D1–D3 (por delegación de Adrián, 28-nov 09:31), que añadió el agente principal el 28-nov
# a las 09:32 CET; el texto de las cinco y de RA, I174 y L131 no cambia. sha medido en el Mac el 28-nov-2026 09:33 CET.
# RONDA 21: y D3′ (Adrián, 28-nov 11:25, «dale»; sustituye a D3), que añadió el agente principal; sha 2f037b80…1a5a medido en el Mac el
# 28-nov-2026 11:29 CET (el del encargo). El texto de lo demás no cambia.
# RONDA 23: el agente principal arregló m-10 en el fichero (la viñeta de D3′ dice ahora «añadida aquí por el agente principal hacia las
# 11:28 CET, no a las 09:32 de la cabecera de esta sección»); sha c92927b7…48a3, el del encargo de la ronda 23, medido en el Mac el
# 28-nov-2026 a las 16:03 CET. Sólo cambia esa viñeta (diff contra DECISIONES_LITERAL_ANCLA.md.antes_20261128g, 2f037b80…1a5a).
# RONDA 24: el fichero lleva además la sección «Decisiones del cambio de modelo externo y de la regla B de C2 (28-nov-2026)», con siete
# viñetas (K1–K6 y RB) y una nota. La añadió el agente de la ronda 24 el 28-nov-2026 a las 23:52 CET, con el texto de su encargo; lo de
# antes no cambia ni una letra (diff contra DECISIONES_LITERAL_ANCLA.md.antes_ronda24, c92927b7…48a3: sólo líneas añadidas al final).
# sha 5d85a41f…9c74, medido en el Mac a las 23:52 CET.
DECISIONES_LITERAL = dict(fichero="DECISIONES_LITERAL_ANCLA.md",
                          sha256="5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74")
DECISIONES_AUTOR = "Adrián 2026-11-27 11:20"
_FUENTE_DEC = ("decisión de Adrián del 27-nov-2026 a las 11:20, punto (2) del ancla del vault; texto literal de "
               "runtime/DECISIONES_LITERAL_ANCLA.md (sha256 5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74), que "
               "copió del ancla el agente principal (sesión e4489200) el 27-nov-2026 a las 13:50 CET; el agente que escribe este "
               "código no abre el ancla")
DECISIONES_EVAL = [
    dict(id="2", fecha="2026-11-27 11:20", autor=DECISIONES_AUTOR, tema="una vez",
         texto="«una vez» = una por registro, y el registro no se borra ni se mueve",
         en_el_codigo="«una» se lee como una apertura y una evaluación: d4/evalua_131.py (paso 4: PARA si el registro ya trae una "
                      "«evaluacion_131_inicio» de esta acta) y d4/lector_d4.py abre (PARA si el registro ya trae una apertura, con este "
                      "manifiesto o con otro: aclaración A2): una por registro, el <raíz>/d4/registro_aperturas_D4.jsonl; que no se borre "
                      "ni se mueva lo sostiene el procedimiento (runtime/PROCEDIMIENTO_ACTA.md), no el código", fuente=_FUENTE_DEC),
    dict(id="3", fecha="2026-11-27 11:20", autor=DECISIONES_AUTOR, tema="revisados.json",
         texto="`revisados.json` lo escribe el revisor y lo firma Adrián (sha al vault)",
         en_el_codigo="escribe_acta --revisados fija su sha en el acta y lo mete en la lista blanca; rt/acta.revisados lo comprueba; "
                      "el resumen y informe_fase8 imprimen su sha COMPLETO para compararlo con el apuntado en el vault",
         fuente=_FUENTE_DEC),
    dict(id="4", fecha="2026-11-27 11:20", autor=DECISIONES_AUTOR, tema="Python del conductor",
         texto="se acepta Python 3.10 en gpuedge frente al 3.11 de C2.5",
         en_el_codigo="d4/evalua_131.librerias_del_c25 e informe_fase8.interprete_131: numpy, scipy, sklearn y joblib PARAN si no "
                      "son las del C2.5 congelado; Python se apunta (python_igual) y no para", fuente=_FUENTE_DEC),
    dict(id="5", fecha="2026-11-27 11:20", autor=DECISIONES_AUTOR, tema="fallo de la política",
         texto="un fallo de la política cuenta como «no cruza»",
         en_el_codigo="rt/supervisor.episodio: una excepción en decide es Abort con «fallo_politica»; rt/metricas.fila_lazo: "
                      "abortado, éxito seguro 0 y NO excluido; informe_fase8 la cuenta en n. Un fallo al CARGAR la política no es "
                      "esto (aclaración A1)", fuente=_FUENTE_DEC),
    dict(id="6", fecha="2026-11-27 11:20", autor=DECISIONES_AUTOR, tema="denominador común",
         texto="una exclusión en una política quita el ensayo de todas (denominador común), con línea secundaria que la cuenta "
               "como no éxito",
         en_el_codigo="informe_fase8.cuenta: ensayos comunes = los no excluidos en NINGUNA política (tasas y pareadas sobre ellos); "
                      "«secundaria_exclusion_como_no_exito»: sobre todos los ensayos del diseño, cada exclusión de esa política "
                      "como no éxito", fuente=_FUENTE_DEC),
]
DECISIONES_IDS = tuple(d["id"] for d in DECISIONES_EVAL)

# RONDA 15 · DOS ACLARACIONES DEL AGENTE PRINCIPAL que Adrián NO ha contestado en contra. NO son palabras de Adrián: van aparte, con su
# autor, y el informe y el resumen las imprimen como tales. Fijadas por valor igual que las decisiones.
ACLARACIONES_AUTOR = "agente, por defecto, 27-nov"
_FUENTE_ACL = ("aclaración del agente principal en el encargo de la ronda 15; Adrián no la ha contestado en contra; NO es palabra de "
               "Adrián (runtime_humo/RONDA15.md)")
ACLARACIONES_EVAL = [
    dict(id="A1", de="5", autor=ACLARACIONES_AUTOR, tema="fallo al cargar la política",
         texto="un fallo al CARGAR la política es fallo del sistema, no «no cruza»",
         en_el_codigo="runtime/planta_ros.py: rt/carga.carga se niega (sys.exit) y el trabajo se cae sin episodio: fallo del sistema, "
                      "no una fila «no cruza»; sólo la excepción en decide cuenta como no cruzar (decisión 5)", fuente=_FUENTE_ACL),
    dict(id="A2", de="2", autor=ACLARACIONES_AUTOR, tema="segunda apertura",
         texto="una segunda apertura con el mismo manifiesto en el mismo registro PARA",
         en_el_codigo="d4/lector_d4.py abre: PARA si el registro ya trae una «abierta» o un «fallo_tras_autorizar» con ESTE manifiesto "
                      "(antes sólo paraba con otro); retira, con la guarda de la raíz del acta (m1.2)", fuente=_FUENTE_ACL),
]
ACLARACIONES_IDS = tuple(d["id"] for d in ACLARACIONES_EVAL)

# RONDA 16 · LAS DECISIONES POSTERIORES, también del ancla (runtime/DECISIONES_LITERAL_ANCLA.md, «Decisiones posteriores, también del
# ancla»). «texto» = la línea del fichero tal cual (sin el «- » y con sus dos renglones unidos por un espacio); quién decide cada una va
# en «autor», y la tercera NO es de Adrián ni de Renxi: es una propuesta del agente sin respuesta en contra, y lo dice. Van en el acta
# («decisiones_posteriores»), por valor como las otras; el informe y el resumen las imprimen y las citan.
_FUENTE_POST = ("runtime/DECISIONES_LITERAL_ANCLA.md (sha256 5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74), "
                "«Decisiones posteriores, también del ancla», copiado del ancla del vault por el agente principal el 27-nov-2026 13:50 CET")
# RONDA 19: D1–D3, la sección «Decisiones por delegación de Adrián» del mismo fichero, que añadió el agente principal el 28-nov 09:32 CET
AUTOR_DELEGACION = "agente principal por delegación de Adrián, 28-nov 09:31"
_FUENTE_DELEG = ("runtime/DECISIONES_LITERAL_ANCLA.md (sha256 5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74), «Decisiones por delegación de Adrián (ancla, 28-nov 09:31: «lanza y "
                 "el mensaje para renxi lo respondes tu, creo q puedes perfectamente. Sabes lo qe renxi quiere, tenemos el foco»)», "
                 "añadidas por el agente principal el 28-nov-2026 09:32 CET; NO son palabra de Renxi")
# RONDA 22 (m-10 de REVISION_RONDA21): D3′ va en la misma sección del fichero, pero NO es de las 09:32 ni por delegación: es de Adrián,
# 28-nov 11:25 («dale»), y el agente principal la añadió al fichero hacia las 11:25–11:28 CET. Su fuente lo dice así (la cabecera de la
# sección del fichero sigue diciendo 09:32: el fichero lo mantiene el agente principal; RONDA22.md)
# RONDA 23: el agente principal lo arregló en el fichero: la viñeta de D3′ dice ahora, ella misma, cuándo se añadió (hacia las 11:28 CET)
# y que no es la hora de la cabecera. La fuente lo dice con las palabras del fichero.
_FUENTE_D3P = ("runtime/DECISIONES_LITERAL_ANCLA.md (sha256 5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74), viñeta «D3′» "
               "de la sección «Decisiones por delegación de Adrián» (la cabecera de la sección dice 09:32: es la de D1–D3); D3′ es de "
               "Adrián, 28-nov 11:25 («dale»), y la propia viñeta dice que la añadió el agente principal «hacia las 11:28 CET, no a las "
               "09:32 de la cabecera de esta sección»; NO es palabra de Renxi")
# RONDA 24: las siete decisiones del cambio de modelo externo y de la regla B de C2 (28-nov-2026). La sección del fichero NO la copió del
# ancla el agente principal: la añadió el agente de la ronda 24 con el texto que su encargo (del agente principal) le dio como literal,
# y lo dice la propia sección. La de las 22:33 casa letra por letra con c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md; las de
# las 19:38 y las 19:39:46, con INFORME_K25.md («Autorizaciones de Adrián (chat)»); las tres de WhatsApp y la de las 21:53 no se han
# cotejado con su origen en la ronda 24.
_FUENTE_K = ("runtime/DECISIONES_LITERAL_ANCLA.md (sha256 %s), sección «Decisiones del cambio de modelo externo y de la regla B de C2 "
             "(28-nov-2026)», añadida al fichero por el agente de la ronda 24 del runtime con el texto que su encargo (agente principal, "
             "sesión e4489200) le dio como literal; ese agente no abrió el ancla ni WhatsApp" % DECISIONES_LITERAL["sha256"])
POSTERIORES_EVAL = [
    dict(id="RA", fecha="2026-11-27 12:48", autor="Adrián 2026-11-27 12:48", tema="regla A de C3",
         texto="Adrián, 27-nov 12:48: «1 esta bien como esta» → la regla A (recorte de C3 al mapa) la decide Adrián; no se pregunta a "
               "Renxi.",
         en_el_codigo="C3 es POLÍTICA con la regla A (POLITICAS_LLM_EVAL[\"C3\"], DOCUMENTOS_C3_REGLA_A por valor, FALLIDAS_REVISADAS"
                      "[\"C3\"][\"sustituida\"]); la C3 de la regla anterior va como registro histórico. Frente al §11.5 «may not "
                      "expand»: la decide Adrián (esta entrada); el acta ya no la da por «sin decidir». RONDA 24: la C3 de hoy es la de "
                      "Kimi K2.5 con esta misma regla (a0ad764a…dd04); la de gpt-oss con la regla A (006f391d…2735), historia",
         fuente=_FUENTE_POST),
    dict(id="I174", fecha="2026-11-27 12:54", autor="Renxi 2026-11-27 12:54", tema="familia de Holm",
         texto="Renxi, 27-nov 12:54 (I174): «i trust AI in data analysis, so let follow» → Holm sobre las 3 comparaciones principales "
               "de su protocolo v0.1 §16 (C2.5−C2, C3−C2.5, C3−C2), α = 0,05; las comparaciones con B1, secundarias.",
         en_el_codigo="RONDA 19: la I174 se cita como ACEPTACIÓN DE USAR HOLM. La familia la fija la decisión D1 (agente principal "
                      "por delegación de Adrián, 28-nov 09:31): en la simulación no hay primaria y las 6 por parejas entre B1, C2, C2.5 "
                      "y C3 son secundarias, rt/metricas.PARES_SECUNDARIOS, Holm sobre las 6, ALFA_HOLM = 0,05. El §21 del protocolo "
                      "del 24-nov dice, literal: «Declare C3-A versus C2.5-A as the primary comparison. Apply Holm correction to "
                      "secondary pairwise comparisons.» Que esa primaria (rt/metricas.PRIMARIA_REAL) sea de la fase real y aquí sólo se "
                      "declare, y una familia por cada cálculo del §13.2 (aquí uno: la simulación), es lectura del agente y no lo dice "
                      "la I174 (ni D1). informe_fase8 lo imprime así",
         correccion=dict(autor="agente principal, corrección del 27-nov-2026 19:54 (NO es palabra de Renxi)",
                         estado="SUSTITUIDA por la decisión D1 (agente principal por delegación de Adrián, 28-nov 09:31)",
                         texto="la familia de 3 comparaciones principales que se le explicó a Renxi (el literal de la I174 la atribuye a "
                               "«su protocolo v0.1 §16»; ningún documento v0.1 con Holm en su §16 se ha encontrado: m2 de la revisión "
                               "18) la corrigió el agente al §21 del protocolo del 24-nov, y la fija D1: en la simulación, 6 "
                               "secundarias con Holm sobre las 6; la primaria C3-A vs C2.5-A, declarada para la fase real"),
         fuente=_FUENTE_POST),
    dict(id="L131", fecha="2026-11-27", autor="agente, propuesta sin respuesta en contra (NO es palabra de Adrián ni de Renxi)",
         tema="lectura del §13.1",
         texto="Lectura del §13.1 sin robot (propuesta del agente tras el §9 del protocolo y I169, sin respuesta en contra): principal "
               "= la decisión de cada configuración frente a la referencia («policy alone»); con guardas, secundaria.",
         en_el_codigo="d4/evalua_131.py: lectura «politica» PRINCIPAL, «runtime» (guardas comunes y después la política) SECUNDARIA; "
                      "las configuraciones del §13.1 son C2, C2.5 y C3 (las «evaluated conditions» del §2.2 del protocolo del "
                      "24-nov); B1 (cruza siempre) es la línea base del §2.1 («Navigation baselines») y va como LÍNEA BASE "
                      "SECUNDARIA (que no sea configuración del §13.1 es lectura del agente). informe_fase8 lo rotula así",
         fuente=_FUENTE_POST),
    # RONDA 19 · D1–D3 (por delegación de Adrián, 28-nov 09:31): «texto» = la viñeta del fichero tal cual (sin el «- »)
    dict(id="D1", fecha="2026-11-28 09:31", autor=AUTOR_DELEGACION, tema="familia de Holm en la simulación",
         texto="D1 · En simulación no hay comparación primaria; las 6 comparaciones por parejas entre B1, C2, C2.5 y C3 son secundarias "
               "con Holm sobre las 6 (protocolo del 24-nov §13, §18, §21; I168, I103).",
         en_el_codigo="rt/metricas.PARES_SECUNDARIOS (las 6), pareadas con Holm sobre las 6 (m = 6, ALFA_HOLM 0,05; una no hecha entra "
                      "con p = 1 y, en una evaluación, informe_fase8.familia_incompleta PARA); familia_holm: «primaria» None, "
                      "«decision» = D1; la «correccion» de la I174 queda SUSTITUIDA por D1",
         fuente=_FUENTE_DELEG),
    dict(id="D2", fecha="2026-11-28 09:31", autor=AUTOR_DELEGACION, tema="subconjuntos del §8",
         texto="D2 · Los subconjuntos del §8 se dan como descriptivos: posición no vista (80 celdas), sesgo de localización no visto "
               "(11), rumbo no visto (10); la anchura de puerta no varía y se declara.",
         en_el_codigo="rt/metricas.SUBCONJUNTOS_8 (las celdas de las listas públicas de la partición, por valor y por el sha de su "
                      "fichero; comprueba_subconjuntos_8) y ANCHURA_PUERTA_8 (no variada, declarada); d4/evalua_131.py calcula el "
                      "§13.1 de cada subconjunto (rt/metricas.descriptivo_131) y informe_fase8 el §13.2 (rt/metricas.lazo sobre los "
                      "ensayos comunes de cada subconjunto); el informe los imprime APARTE, rotulados «DESCRIPTIVO, §8», con n de "
                      "celdas y de ensayos, SIN PRUEBAS NI HOLM",
         fuente=_FUENTE_DELEG),
    dict(id="D3", fecha="2026-11-28 09:31", autor=AUTOR_DELEGACION, tema="dónde corre la fase 8",
         texto="D3 · Toda la fase 8 en lazo cerrado corre en gpuedge, las cuatro políticas de cada ensayo en la misma máquina, y D4 "
               "se abre una sola vez en gpuedge.",
         en_el_codigo="runtime/plan_lazo.planifica: TODOS los trabajos en lotes de gpuedge, cada ensayo entero (sus cuatro políticas) "
                      "en el mismo lote; runtime/bucle_rt.py: las cuatro políticas de un ensayo, en el mismo banco (y una repetición, en "
                      "el banco donde corrió). Se RETIRA la regla de «mismo banco (máquina) que el ensayo original»: un ensayo de D4 "
                      "recogido en la A6000 se corre en gpuedge (la lista lleva «maquina» de la recogida y «maquina_fase8»). Las listas "
                      "las genera lector_d4.py listas dentro del bucle, en gpuedge, una vez por registro (decisión 2). RONDA 21: "
                      "SUSTITUIDA por D3′ (Adrián, 28-nov 11:25): ya no manda; su texto se queda, literal, como historia",
         fuente=_FUENTE_DELEG),
    # RONDA 21 · D3′ (Adrián, 28-nov 11:25, «dale»; sustituye a D3): «texto» = la viñeta del fichero tal cual (sin el «- »)
    dict(id="D3′", fecha="2026-11-28 11:25", autor="Adrián 2026-11-28 11:25", tema="dónde corre la fase 8 (sustituye a D3)",
         texto="D3′ · (Adrián, 28-nov 11:25: «dale»; sustituye a D3; añadida aquí por el agente principal hacia las 11:28 CET, no a las "
               "09:32 de la cabecera de esta sección) D4 se abre sólo en gpuedge, que genera las listas con su sha; la A6000 "
               "corre ensayos enteros (las cuatro políticas de un ensayo en el mismo banco) desde esas listas, sin tener nunca el tar de D4, "
               "y devuelve los resultados sellados a gpuedge, donde se analizan; la máquina entra como bloque. La 3070 sólo si una prueba "
               "rápida del contenedor del banco sale bien.",
         en_el_codigo="runtime/plan_lazo.planifica: las celdas enteras (sus dos ensayos, cada uno con sus cuatro políticas) se reparten en un "
                      "orden sembrado entre gpuedge (4 bancos) y la A6000 (8 contenedores --cpus 2), REPARTO_FASE8; cada lista lleva "
                      "«maquina_fase8». d4/lector_d4.py: listas y abre sólo en la máquina de D4 (MAQUINA_D4 = gpuedge); «exporta» "
                      "escribe en gpuedge el paquete de la A6000 (sus lotes y sus listas, con su sha) y lo apunta en el registro de gpuedge "
                      "(«listas_exportadas»). rt/acta.conjunto_importado: en la A6000 el conjunto es el del paquete, por sha. "
                      "runtime/bucle_rt.py: en la A6000 no llama al lector; cada banco en un contenedor de la imagen del acta por su ID "
                      "(fase8_maquinas), con el árbol montado en la misma ruta que en gpuedge. runtime/devuelve_a6000.py: los resultados "
                      "sellados de la A6000 vuelven a gpuedge en un tar con su sha, sin abrirse; analiza_runtime e informe_fase8, sólo en "
                      "gpuedge. La máquina como bloque: bootstrap por celdas estratificado por máquina (rt/metricas.bootstrap_celdas) y "
                      "el §13.2 también por máquina, DESCRIPTIVO (informe_fase8). La 3070: no entra: la prueba rápida del contenedor del "
                      "banco no se ha hecho (tiene una imagen summit-banco:humble-20261014 con otro ID, 3ffab90c…; RONDA 21 §8, RONDA 22)",
         fuente=_FUENTE_D3P),
    # RONDA 24 · K1–K6 y RB (el cambio de modelo externo y la regla B de C2, 28-nov-2026): «texto» = la viñeta del fichero tal cual (sin el
    # «- »), las siete de su sección nueva, en su orden. Los textos de abajo se generaron LEYENDO el fichero, no tecleándolos.
    dict(id="K1", fecha="2026-11-28 14:27:35", autor="Renxi 2026-11-28 14:27:35 (WhatsApp)", tema="qué espera Renxi de C2, C2.5 y C3 frente a B1",
         texto="Renxi, WhatsApp, 28-nov-2026 14:27:35: «the C2, C2.5 and C3 are expected to be better than B1. If C2 behave like "
               "B1, it means the external LLM of C2 is useless. While C2.5 and C3 are both expected to be close to 100% success, "
               "because they remember how to repeat the success in their own respective way. In case we are far less than 100%, "
               "it means that the crossing success is not stable.»",
         en_el_codigo="NO cambia el código: es lo que Renxi espera de los resultados y cómo leerlos (si C2 se porta como B1, el modelo "
                      "externo de C2 no aporta; si C2.5 y C3 quedan lejos del 100 %, el éxito del cruce no es estable). informe_fase8 "
                      "la imprime con las demás decisiones posteriores, junto a las tasas del §13.2; no calcula nada con ella: no es un "
                      "criterio de aceptación ni una prueba (eso es lectura del agente)",
         fuente=_FUENTE_K),
    dict(id="K2", fecha="2026-11-28 14:28:32", autor="Renxi 2026-11-28 14:28:32 (WhatsApp)", tema="el mismo modelo externo",
         texto="Renxi, WhatsApp, 28-nov-2026 14:28:32: «yes, we need use same external LLM for C2, C2.5 and C3 for fair»",
         en_el_codigo="rt/acta.MODELO_EXTERNO_EVAL y comprueba_modelo_externo: en una evaluación, todas las tandas de C2 y de C3 llevan "
                      "la misma config_base (a3b62a18…fa27, «pleno») y devolvieron el mismo modelo (moonshotai.kimi-k2.5), y ningún "
                      "otro. C2.5 no usa modelo externo: «same external LLM» se aplica a C2 y C3 (nota del encargo de la ronda 24, no "
                      "es cita de Renxi)",
         fuente=_FUENTE_K),
    dict(id="K3", fecha="2026-11-28 14:28:58", autor="Adrián 2026-11-28 14:28:58 (WhatsApp, a Renxi)", tema="se abandona gpt-oss",
         texto="Adrián a Renxi, WhatsApp, 28-nov-2026 14:28:58: «i will ditch gpt oss and try something better»",
         en_el_codigo="las políticas de gpt-oss (la C2, 12d98421…; la C3 con la regla A, 006f391d…) dejan de ser las de la evaluación: "
                      "rt/acta.POLITICAS_SUSTITUIDAS_EVAL («politicas_sustituidas»), sólo historia; POLITICAS_LLM_EVAL son las de Kimi "
                      "K2.5",
         fuente=_FUENTE_K),
    dict(id="K4", fecha="2026-11-28 19:38", autor="Adrián 2026-11-28 19:38 (chat)", tema="el modelo externo es Kimi K2.5",
         texto="Adrián, chat, 28-nov-2026 19:38: «probamos con k2.5»",
         en_el_codigo="el modelo externo es Kimi K2.5 de Amazon Bedrock (moonshotai.kimi-k2.5, punto bedrock-mantle, us-east-1): "
                      "MODELO_EXTERNO_EVAL; sus papeles, DESVIACION_MANTLE.md e INFORME_K25.md (DOCUMENTOS_MODELO_EVAL). Aquí «k2.5» es "
                      "ese modelo, no el clasificador C2.5",
         fuente=_FUENTE_K),
    dict(id="K5", fecha="2026-11-28 19:39:46", autor="Adrián 2026-11-28 19:39:46 (chat)", tema="primera tanda de C2 y de C3 con Kimi K2.5",
         texto="Adrián, chat, 28-nov-2026 19:39:46: «Sí: si la sonda de K2.5 pasa, lanza la primera tanda de C2 y la de C3.»",
         en_el_codigo="autoriza llamadas (no cambia el código). De esa primera tanda sale la C3 de la evaluación (E0, las cinco "
                      "válidas; política a0ad764a…dd04; ESCALERA_C3.json 51740d4f…0c07, OK). La C2 de esa tanda no llegó a consenso "
                      "(válidas 2, 4 y 5)",
         fuente=_FUENTE_K),
    dict(id="K6", fecha="2026-11-28 21:53", autor="Adrián 2026-11-28 21:53 (chat)", tema="segunda tanda de C2",
         texto="Adrián, chat, 28-nov-2026 21:53: «Sí: sube el tope a 30 $, lanza la segunda tanda de C2 y mira sólo los motivos "
               "de los dos rechazos.»",
         en_el_codigo="autoriza la segunda tanda de C2 (no cambia el código). Con ella la C2 se quedó en 3 válidas de 10 y su escalera "
                      "dijo FALLIDA (ced7f602…bb35): registro histórico, FALLIDAS_REVISADAS[\"C2\"], con el código de cada llamada no "
                      "válida (VARIABLE_NO_ADMITIDA las siete)",
         fuente=_FUENTE_K),
    dict(id="RB", fecha="2026-11-28 22:33", autor="Adrián 2026-11-28 22:33 (chat)", tema="regla B de C2",
         texto="Adrián, chat, 28-nov-2026 22:33: «admito tu propuesta, pero el tope son 40 $, no mas,» (la propuesta: regla B, "
               "C2 con llamadas nuevas, recuento de las diez viejas, tope 40 $).",
         en_el_codigo="C2 es POLÍTICA con la regla B (POLITICAS_LLM_EVAL[\"C2\"] c120050e…1f62; llm/llm_comun.py 91ef27af…dcb6 = "
                      "LLM_COMUN_EVAL; DOCUMENTOS_MODELO_EVAL: DESVIACION_REGLA_B.md, la autorización y ESCALERA_C2.json d1ad49da…ea73, "
                      "OK en E0, con llamadas nuevas); la C2 de la regla anterior va como registro histórico "
                      "(FALLIDAS_REVISADAS[\"C2\"][\"sustituida\"]). El recuento de las diez salidas viejas con la regla nueva está en "
                      "INFORME_K25.md y no entra en la política. El tope de 40 $ es de las llamadas, no del runtime. El esquema "
                      "descriptivo llm/esquemas/c2_politica.schema.json no se ha actualizado (nueve nombres): no lo valida nadie",
         fuente=_FUENTE_K),
]
POSTERIORES_IDS = tuple(d["id"] for d in POSTERIORES_EVAL)

# RONDA 17 · LOS CUATRO VALORES POR DEFECTO del agente principal (REVISION_RONDA16 §8, a–d / f) que Adrián DEJÓ EN PIE: no los
# contestó en contra. NO son palabra de Adrián: van aparte, con su autor, como las aclaraciones; el resumen y el informe los
# imprimen como tales. Fijados por valor.
POR_DEFECTO_AUTOR = "agente principal, valor por defecto; Adrián lo dejó en pie (no lo contestó en contra), 27-nov"
_FUENTE_PD = ("valor por defecto del agente principal en el encargo de la ronda 17 (REVISION_RONDA16 §8); Adrián no lo ha contestado "
              "en contra; NO es palabra de Adrián (runtime_humo/RONDA17.md)")
RANGO_D2A_PROPUESTO = dict(sha256="6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51", n=318,
                           procedimiento="rt/config.rangos_desde_vista(filas, pct=99.0) sobre la vista D2-A (sha 3ad4e5cb…dab9)")
POR_DEFECTO_EVAL = [
    dict(id="PDa", de="3", autor=POR_DEFECTO_AUTOR, tema="comillas de la decisión 3",
         texto="la decisión 3 lleva las comillas de código (`revisados.json`) del fichero literal",
         en_el_codigo="rt/acta.DECISIONES_EVAL «3»: el texto letra por letra de runtime/DECISIONES_LITERAL_ANCLA.md, con las dos "
                      "comillas invertidas", fuente=_FUENTE_PD),
    dict(id="PDb", de="L131", autor=POR_DEFECTO_AUTOR, tema="C3 en el §13.1",
         texto="C3 entra en el §13.1: el protocolo de Renxi del 24-nov dice en el §13 «Evaluate B1, C2, C2.5, and C3 on D4.» y en "
               "el §13.1, «Offline classification evaluation», «C2 and C3 agreement with C2.5»",
         en_el_codigo="d4/evalua_131.py: con C3 construida en el acta, su decisión (llm_comun.ConsensoC3 de la C3 del acta) entra en "
                      "las dos lecturas y su acuerdo con C2.5; configuraciones del §13.1: C2, C2.5 y C3", fuente=_FUENTE_PD),
    dict(id="PDc", de="rango", autor=POR_DEFECTO_AUTOR, tema="el rango de D2-A",
         texto="el rango de la evaluación es el que da rangos_desde_vista sobre D2-A: sha256 %s, n %d" % (
             RANGO_D2A_PROPUESTO["sha256"], RANGO_D2A_PROPUESTO["n"]),
         en_el_codigo="escribe_acta --vista-d2a rehace el rango desde la vista (sha fijado en VISTA_D2A_SHA) y lo compara número a "
                      "número con --rango; el sha del FICHERO (%s…) lo comprueba el paso 1b del procedimiento, no el código" % (
                          RANGO_D2A_PROPUESTO["sha256"][:16]), fuente=_FUENTE_PD),
    dict(id="PDd", de="fuente", autor=POR_DEFECTO_AUTOR, tema="la fuente de las decisiones",
         texto="la fuente de las decisiones no lleva la frase escrita para que pase DEC.0 de ensayo15; esa prueba compara ahora "
               "con runtime/DECISIONES_LITERAL_ANCLA.md",
         en_el_codigo="rt/acta._FUENTE_DEC sin «Hasta la ronda 15 …»; pruebas/ensayo15.py DEC.0: el sha del fichero, la fuente "
                      "que lo nombra con su sha y el texto de las cinco igual a sus cinco líneas", fuente=_FUENTE_PD),
]
POR_DEFECTO_IDS = tuple(d["id"] for d in POR_DEFECTO_EVAL)


def comprueba_decisiones(A):
    """RONDA 14: [motivo] vacío si el acta lleva el bloque «decisiones» IGUAL, por valor, a DECISIONES_EVAL (las cinco de Adrián del
    27-nov-2026 11:20: id, fecha, autor, tema, texto, en_el_codigo y fuente)."""
    D = A.get("decisiones")
    if D is None:
        return ["el acta no lleva «decisiones» (las cinco de %s; escribe_acta de la ronda 14)" % DECISIONES_AUTOR]
    if not isinstance(D, list) or [x.get("id") if isinstance(x, dict) else None for x in D] != list(DECISIONES_IDS):
        return ["«decisiones» no son las %s (ids %s) en ese orden" % (len(DECISIONES_IDS), ", ".join(DECISIONES_IDS))]
    dif = [x["id"] for x, y in zip(D, DECISIONES_EVAL) if x != y]
    if dif:
        return ["las decisiones %s del acta no son las fijadas por valor (rt/acta.DECISIONES_EVAL, %s)" % (", ".join(dif), DECISIONES_AUTOR)]
    return []


def decisiones(A):
    """RONDA 14: {id: decisión} del acta, sólo si casan con DECISIONES_EVAL; {} si no las lleva o no casan."""
    return {} if comprueba_decisiones(A) else {d["id"]: d for d in A["decisiones"]}


def comprueba_aclaraciones(A):
    """RONDA 15: [motivo] vacío si el acta lleva «aclaraciones» IGUALES, por valor, a ACLARACIONES_EVAL."""
    D = A.get("aclaraciones")
    if D is None:
        return ["el acta no lleva «aclaraciones» (las dos del agente, %s; escribe_acta de la ronda 15)" % ACLARACIONES_AUTOR]
    if not isinstance(D, list) or [x.get("id") if isinstance(x, dict) else None for x in D] != list(ACLARACIONES_IDS):
        return ["«aclaraciones» no son las %d (ids %s) en ese orden" % (len(ACLARACIONES_IDS), ", ".join(ACLARACIONES_IDS))]
    dif = [x["id"] for x, y in zip(D, ACLARACIONES_EVAL) if x != y]
    if dif:
        return ["las aclaraciones %s del acta no son las fijadas por valor (rt/acta.ACLARACIONES_EVAL)" % ", ".join(dif)]
    return []


def aclaraciones(A):
    """RONDA 15: {id: aclaración} del acta, sólo si casan con ACLARACIONES_EVAL; {} si no."""
    return {} if comprueba_aclaraciones(A) else {d["id"]: d for d in A["aclaraciones"]}


def comprueba_posteriores(A):
    """RONDA 16: [motivo] vacío si el acta lleva «decisiones_posteriores» IGUALES, por valor, a POSTERIORES_EVAL."""
    D = A.get("decisiones_posteriores")
    if D is None:
        return ["el acta no lleva «decisiones_posteriores» (regla A, I174 y la lectura del §13.1; escribe_acta de la ronda 16; desde la "
                "ronda 24, también el modelo externo y la regla B)"]
    if not isinstance(D, list) or [x.get("id") if isinstance(x, dict) else None for x in D] != list(POSTERIORES_IDS):
        return ["«decisiones_posteriores» no son las %d (ids %s) en ese orden" % (len(POSTERIORES_IDS), ", ".join(POSTERIORES_IDS))]
    dif = [x["id"] for x, y in zip(D, POSTERIORES_EVAL) if x != y]
    if dif:
        return ["las decisiones posteriores %s del acta no son las fijadas por valor (rt/acta.POSTERIORES_EVAL)" % ", ".join(dif)]
    return []


def posteriores(A):
    """RONDA 16: {id: decisión posterior} del acta, sólo si casan con POSTERIORES_EVAL; {} si no las lleva o no casan."""
    return {} if comprueba_posteriores(A) else {d["id"]: d for d in A["decisiones_posteriores"]}


def comprueba_por_defecto(A):
    """RONDA 17: [motivo] vacío si el acta lleva «por_defecto» IGUALES, por valor, a POR_DEFECTO_EVAL."""
    D = A.get("por_defecto")
    if D is None:
        return ["el acta no lleva «por_defecto» (los cuatro valores por defecto que Adrián dejó en pie; escribe_acta de la ronda 17)"]
    if not isinstance(D, list) or [x.get("id") if isinstance(x, dict) else None for x in D] != list(POR_DEFECTO_IDS):
        return ["«por_defecto» no son los %d (ids %s) en ese orden" % (len(POR_DEFECTO_IDS), ", ".join(POR_DEFECTO_IDS))]
    dif = [x["id"] for x, y in zip(D, POR_DEFECTO_EVAL) if x != y]
    if dif:
        return ["los valores por defecto %s del acta no son los fijados por valor (rt/acta.POR_DEFECTO_EVAL)" % ", ".join(dif)]
    return []


def por_defecto(A):
    """RONDA 17: {id: valor por defecto} del acta, sólo si casan con POR_DEFECTO_EVAL; {} si no los lleva o no casan."""
    return {} if comprueba_por_defecto(A) else {d["id"]: d for d in A["por_defecto"]}


class Rechazo(Exception):
    pass


sha = PR.sha
arbol = PR.arbol


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def config_efectiva(ruta):
    """Los valores con que corre planta_ros.py: rt/config.valores(fichero)."""
    from . import config as CF
    return CF.valores(json.load(open(ruta, encoding="utf-8")))


def sha_config_efectiva(v):
    return hashlib.sha256(_canon(v).encode()).hexdigest()


def comprueba_config_eval(ruta):
    """RONDA 8 (V1): [motivo] vacío si `ruta` es la configuración revisada: el fichero (sha), los campos que deciden
    (CONFIG_EVAL_VALORES, uno a uno) y los valores efectivos enteros (sha)."""
    malos = []
    s = sha(ruta)
    if s != CONFIG_EVAL_SHA:
        malos.append("el fichero tiene sha %s y la configuración revisada es %s" % (s[:16], CONFIG_EVAL_SHA[:16]))
    try:
        v = config_efectiva(ruta)
    except (OSError, ValueError, TypeError) as e:
        return malos + ["no se lee (%s)" % e]
    dif = ["%s=%r (fijado %r)" % (k, v.get(k), x) for k, x in sorted(CONFIG_EVAL_VALORES.items()) if v.get(k) != x]
    if dif:
        malos.append("campos que no son los fijados: %s" % ", ".join(dif))
    se = sha_config_efectiva(v)
    if se != CONFIG_EVAL_EFECTIVA_SHA:
        malos.append("los valores efectivos (rt/config.valores) tienen sha %s y los revisados %s (¿rt/config.DEFECTO "
                     "retocado?)" % (se[:16], CONFIG_EVAL_EFECTIVA_SHA[:16]))
    return malos


def comprueba_diseno(C, politicas, ensayos=None):
    """RONDA 8 (V2): [motivo] vacío si el conjunto C ({trabajo: entrada}) es el producto COMPLETO de `politicas` por sus
    ensayos: cada trial_id_lista exactamente una vez en cada política, ninguna política de más y, si se da, `ensayos`
    ensayos distintos."""
    malos = []
    pols = set(politicas); por = {}
    for e in C.values():
        por.setdefault(e["politica"], []).append(e["trial_id_lista"])
    de_mas = sorted(set(por) - pols)
    if de_mas:
        malos.append("políticas que no son las del diseño: %s" % de_mas)
    sin = sorted(pols - set(por))
    if sin:
        malos.append("políticas del diseño sin ningún ensayo: %s" % sin)
    todos = set(x for v in por.values() for x in v)
    for p in sorted(pols & set(por)):
        rep = sorted({x for x in por[p] if por[p].count(x) > 1})
        if rep:
            malos.append("%s: ensayos repetidos %s" % (p, rep[:5]))
        falta = sorted(todos - set(por[p]))
        if falta:
            malos.append("%s: le faltan %d ensayos que sí tienen otras políticas (desemparejado), p. ej. %s" % (p, len(falta), falta[:3]))
    if ensayos is not None and len(todos) != ensayos:
        malos.append("%d ensayos distintos y el diseño dice %d" % (len(todos), ensayos))
    return malos


def veredicto_fallida(cond, ruta):
    """RONDA 9: (lo que el acta apunta de la fallida, [motivo]) para el ESCALERA_<X>.json `ruta` de la condición `cond`.
    [motivo] vacío sólo si es EL veredicto revisado de la corrida real (FALLIDAS_REVISADAS, por sha), dice FALLIDA (o
    NO_CONSTRUIBLE) de esa condición y no es una prueba sintética. Una copia byte a byte vale (su sha es el mismo)."""
    malos = []
    if cond not in ESCALERA_DE:
        return None, ["%r no puede declararse fallida (sólo C2, C2.5 o C3; B1 se corre siempre)" % cond]
    if not ruta or not os.path.isfile(ruta):
        return None, ["%s fallida: su ESCALERA %s no existe" % (cond, ruta)]
    s = sha(ruta)
    try:
        J = json.load(open(ruta, encoding="utf-8"))
    except ValueError as e:
        return None, ["%s fallida: su ESCALERA %s no se lee (%s)" % (cond, ruta, e)]
    if not isinstance(J, dict):
        return None, ["%s fallida: su ESCALERA no es un objeto" % cond]
    rev = FALLIDAS_REVISADAS.get(cond)
    if not rev:
        malos.append("no hay veredicto revisado de %s fijado por valor (FALLIDAS_REVISADAS): una condición fallida sólo vale PROBADA" % cond)
    elif s != rev["sha256"]:
        malos.append("%s fallida: el ESCALERA %s tiene sha %s y el de la corrida real declarada (%s) es %s: no es ese fichero" % (
            cond, ruta, s[:16], rev["corrida_real"], rev["sha256"][:16]))
    if J.get("veredicto") not in VEREDICTOS_FALLIDA:
        malos.append("%s fallida: el ESCALERA dice veredicto %r (sólo %s)" % (cond, J.get("veredicto"), "/".join(VEREDICTOS_FALLIDA)))
    if J.get("condicion") not in ESCALERA_DE[cond]:
        malos.append("%s fallida: el ESCALERA es de %r" % (cond, J.get("condicion")))
    if J.get("prueba_sintetica") is not False:
        malos.append("%s fallida: el ESCALERA no dice prueba_sintetica = false" % cond)
    info = dict(sha256=s, veredicto=J.get("veredicto"), condicion=J.get("condicion"), motivo=J.get("motivo"),
                cerrado=J.get("cerrado"), corrida_real=(rev or {}).get("corrida_real"))
    return info, malos


def fallidas(A):
    """RONDA 9: {cond: lo que el acta apunta} de las condiciones declaradas fallidas (comprobadas en lee())."""
    return dict(A.get("fallidas") or {})


def comprueba_fallidas(A):
    """RONDA 9: [motivo] vacío si cada fallida del acta es su veredicto PROBADO (veredicto_fallida) con lo que el acta
    apunta (sha, veredicto, motivo, corrida real), y ninguna está a la vez entre las políticas construidas."""
    F = A.get("fallidas")
    if F is None:
        return []
    if not isinstance(F, dict) or not F:
        return ["«fallidas» tiene que ser {cond: …} con al menos una (o no estar)"]
    malos = []
    for c, x in sorted(F.items()):
        if c in (A.get("politicas") or {}):
            malos.append("%s está a la vez entre las políticas construidas y entre las fallidas" % c); continue
        if not isinstance(x, dict):
            malos.append("%s fallida: sin escalera" % c); continue
        info, m = veredicto_fallida(c, ab(A, x.get("escalera")))
        malos += m
        if info is None:
            continue
        for k in ("sha256", "veredicto", "motivo", "corrida_real"):
            if x.get(k) != info.get(k):
                malos.append("%s fallida: el acta apunta %s=%r y el ESCALERA en disco %r" % (c, k, str(x.get(k))[:60], str(info.get(k))[:60]))
    return malos


def historicas(A):
    """RONDA 15: {cond: lo que el acta apunta} de los registros históricos (una fallida de una regla anterior, sustituida)."""
    return dict(A.get("historicas") or {})


def comprueba_historicas(A):
    """RONDA 15: [motivo] vacío si cada registro histórico del acta es una fallida PROBADA (veredicto_fallida, por sha) cuya
    FALLIDAS_REVISADAS lleva «sustituida» (igual por valor), con lo que el acta apunta, y su condición está CONSTRUIDA (y no fallida)."""
    H = A.get("historicas")
    if H is None:
        return []
    if not isinstance(H, dict) or not H:
        return ["«historicas» tiene que ser {cond: …} con al menos una (o no estar)"]
    malos = []
    for c, x in sorted(H.items()):
        rev = FALLIDAS_REVISADAS.get(c) or {}
        if not rev.get("sustituida"):
            malos.append("%s histórica: su veredicto revisado no está sustituido (FALLIDAS_REVISADAS): es fallida, no histórica" % c); continue
        if c not in (A.get("politicas") or {}) or c in fallidas(A):
            malos.append("%s histórica: la condición tiene que estar construida (la regla nueva) y no fallida" % c)
        if not isinstance(x, dict):
            malos.append("%s histórica: sin escalera" % c); continue
        info, m = veredicto_fallida(c, ab(A, x.get("escalera")))
        malos += ["%s histórica: %s" % (c, y) for y in m]
        if info is None:
            continue
        for k in ("sha256", "veredicto", "motivo", "corrida_real"):
            if x.get(k) != info.get(k):
                malos.append("%s histórica: el acta apunta %s=%r y el ESCALERA en disco %r" % (c, k, str(x.get(k))[:60], str(info.get(k))[:60]))
        if x.get("sustituida") != rev["sustituida"]:
            malos.append("%s histórica: «sustituida» no es la fijada por valor (FALLIDAS_REVISADAS)" % c)
        if ab(A, x.get("escalera")) not in blanca(A):
            malos.append("%s histórica: su ESCALERA no está en la lista blanca" % c)
    return malos


def comprueba_documentos_c3(A):
    """RONDA 15: [motivo] vacío si «documentos_c3» trae los tres papeles de la regla A (DOCUMENTOS_C3_REGLA_A), cada uno con su sha en
    disco y en la lista blanca, y la escalera de la regla A dice OK de C3 y no es sintética.
    RONDA 24: esa escalera es la de la corrida de GPT-OSS (sólo histórica, DOCUMENTOS_C3_SOLO_HISTORICOS): su «vigente» es la política de
    gpt-oss (006f391d…), que ya NO es la del acta, así que ya no se le pide que señale la C3 del acta. Queda atada por su sha, fijado
    por valor. La escalera que tiene que señalar la política C3 del acta es la nueva: comprueba_documentos_modelo."""
    D = A.get("documentos_c3")
    if not isinstance(D, dict) or sorted(D) != sorted(DOCUMENTOS_C3_REGLA_A):
        return ["«documentos_c3» tiene que traer %s (la regla A de C3)" % ", ".join(sorted(DOCUMENTOS_C3_REGLA_A))]
    malos = []; b = blanca(A)
    for n, x in sorted(D.items()):
        f = ab(A, (x or {}).get("fichero"))
        if (x or {}).get("sha256") != DOCUMENTOS_C3_REGLA_A[n]:
            malos.append("%s: el acta dice sha %s… y el fijado es %s…" % (n, str((x or {}).get("sha256"))[:16], DOCUMENTOS_C3_REGLA_A[n][:16]))
        elif not f or os.path.basename(f) != n or not os.path.isfile(f) or sha(f) != x["sha256"] or b.get(f) != x["sha256"]:
            malos.append("%s: %s no está en disco y en la lista blanca con su sha" % (n, f))
    if malos:
        return malos
    try:
        J = json.load(open(ab(A, D["ESCALERA_C3.json"]["fichero"]), encoding="utf-8"))
    except (OSError, ValueError) as e:
        return ["la escalera de la regla A no se lee (%s)" % e]
    if J.get("veredicto") != "OK" or J.get("condicion") != "C3" or J.get("prueba_sintetica") is not False:
        malos.append("la escalera de la regla A no dice OK de C3 (o no dice prueba_sintetica false)")
    return malos


# ---------------------------------------------------------------- RONDA 24: el modelo externo, sus papeles y las políticas sustituidas
def comprueba_modelo_bloque(A):
    """RONDA 24: [motivo] vacío si el acta lleva «modelo_externo» IGUAL, por valor, a MODELO_EXTERNO_EVAL."""
    M = A.get("modelo_externo")
    if M is None:
        return ["el acta no lleva «modelo_externo» (escribe_acta de la ronda 24)"]
    if M != MODELO_EXTERNO_EVAL:
        return ["«modelo_externo» no es el fijado por valor (rt/acta.MODELO_EXTERNO_EVAL: %s, %s por %s, configuración «%s» %s…)" % (
            MODELO_EXTERNO_EVAL["nombre"], MODELO_EXTERNO_EVAL["modelo"], MODELO_EXTERNO_EVAL["punto"],
            MODELO_EXTERNO_EVAL["configuracion"], MODELO_EXTERNO_EVAL["config_base_sha256"][:16])]
    return []


def modelo_de_corridas(A):
    """RONDA 24: {cond: [motivo]} de cada condición con modelo externo (MODELO_EXTERNO_EVAL["condiciones"]) que el acta construye: vacío
    si TODAS las tandas de su corrida llevan la config_base fijada (por su sha) y devolvieron el modelo fijado y ningún otro. Sale de lo
    que el acta apunta en «corridas» (de corrida.json y de cada llamada_k.json, que escribe_acta leyó con rt/procedencia.corrida_v6)."""
    out = {}
    for c in MODELO_EXTERNO_EVAL["condiciones"]:
        if c not in (A.get("politicas") or {}):
            continue
        ts = (((A.get("corridas") or {}).get(c) or {}).get("tandas")) or []; m = []
        if not ts:
            m.append("el acta no apunta las tandas de su corrida")
        for i, t in enumerate(ts, 1):
            if t.get("config_base_sha256") != MODELO_EXTERNO_EVAL["config_base_sha256"]:
                m.append("la tanda %d se hizo con la configuración %s… y la fijada es «%s» %s…" % (
                    i, str(t.get("config_base_sha256"))[:16], MODELO_EXTERNO_EVAL["configuracion"], MODELO_EXTERNO_EVAL["config_base_sha256"][:16]))
            if list(t.get("modelos_devueltos") or []) != [MODELO_EXTERNO_EVAL["modelo"]]:
                m.append("la tanda %d devolvió los modelos %s y el fijado es %s" % (i, t.get("modelos_devueltos"), MODELO_EXTERNO_EVAL["modelo"]))
        out[c] = m
    return out


def comprueba_modelo_externo(A):
    """RONDA 24 (Renxi, 28-nov 14:28:32: «same external LLM»): [motivo] vacío si el bloque «modelo_externo» es el fijado por valor y C2
    y C3 (las que el acta construya) se hicieron las dos con ESE modelo y ESA configuración (modelo_de_corridas)."""
    malos = comprueba_modelo_bloque(A)
    for c, m in sorted(modelo_de_corridas(A).items()):
        malos += ["%s: %s" % (c, x) for x in m]
    return malos


def comprueba_politicas_sustituidas(A):
    """RONDA 24: [motivo] vacío si el acta lleva «politicas_sustituidas» IGUALES, por valor, a POLITICAS_SUSTITUIDAS_EVAL (las políticas
    de gpt-oss que se construyeron bien y dejan de ser las de la evaluación), y ninguna es una política del acta."""
    P = A.get("politicas_sustituidas")
    if P is None:
        return ["el acta no lleva «politicas_sustituidas» (las de gpt-oss, como historia; escribe_acta de la ronda 24)"]
    if P != POLITICAS_SUSTITUIDAS_EVAL:
        return ["«politicas_sustituidas» no son las fijadas por valor (rt/acta.POLITICAS_SUSTITUIDAS_EVAL)"]
    usadas = {(x or {}).get("politica_sha256") for x in (A.get("corridas") or {}).values()}
    return ["%s (%s…) está entre las sustituidas y es una política de este acta" % (x["id"], x["politica_sha256"][:16])
            for x in P if x["politica_sha256"] in usadas]


def comprueba_documentos_modelo(A):
    """RONDA 24: [motivo] vacío si «documentos_modelo» trae los papeles del cambio de modelo y de la regla B (DOCUMENTOS_MODELO_EVAL),
    cada uno con su sha en disco y en la lista blanca, y cada escalera nueva (ESCALERAS_MODELO) dice OK de su condición, no es sintética
    y su «vigente» es la política de esa condición en el acta (por sha y por nombre)."""
    D = A.get("documentos_modelo")
    if not isinstance(D, dict) or sorted(D) != sorted(DOCUMENTOS_MODELO_EVAL):
        return ["«documentos_modelo» tiene que traer %s (el cambio de modelo externo y la regla B de C2; escribe_acta --documento-modelo)"
                % ", ".join(sorted(DOCUMENTOS_MODELO_EVAL))]
    malos = []; b = blanca(A)
    for n, x in sorted(D.items()):
        f = ab(A, (x or {}).get("fichero"))
        if (x or {}).get("sha256") != DOCUMENTOS_MODELO_EVAL[n]:
            malos.append("%s: el acta dice sha %s… y el fijado es %s…" % (n, str((x or {}).get("sha256"))[:16], DOCUMENTOS_MODELO_EVAL[n][:16]))
        elif not f or os.path.basename(f) != n or not os.path.isfile(f) or sha(f) != x["sha256"] or b.get(f) != x["sha256"]:
            malos.append("%s: %s no está en disco y en la lista blanca con su sha" % (n, f))
    if malos:
        return malos
    for n, c in sorted(ESCALERAS_MODELO.items()):
        try:
            J = json.load(open(ab(A, D[n]["fichero"]), encoding="utf-8"))
        except (OSError, ValueError) as e:
            malos.append("la escalera nueva de %s no se lee (%s)" % (c, e)); continue
        v = (J.get("vigente") or {}) if isinstance(J, dict) else {}; co = (A.get("corridas") or {}).get(c) or {}
        if not isinstance(J, dict) or J.get("veredicto") != "OK" or J.get("condicion") not in ESCALERA_DE[c] or J.get("prueba_sintetica") is not False:
            malos.append("la escalera nueva de %s no dice OK de %s (o no dice prueba_sintetica false)" % (c, c))
        elif c not in (A.get("politicas") or {}):
            malos.append("la escalera nueva de %s dice OK y el acta no construye %s" % (c, c))
        elif v.get("sha256") != co.get("politica_sha256") or v.get("politica") != os.path.basename(str(co.get("politica"))):
            malos.append("la escalera nueva de %s señala la política %s… y la %s del acta es %s…" % (
                c, str(v.get("sha256"))[:16], c, str(co.get("politica_sha256"))[:16]))
    return malos


def llm_de_corrida(A, cond, sha_corrida):
    """RONDA 15: [motivo] vacío si la corrida de `cond` (validada con llm_comun `sha_corrida`) se carga con el llm_comun del acta: el
    mismo sha, o la pareja DECLARADA en «llm_comun_validacion» y comprobada ahora (rt/procedencia.llm_de_corrida). Nada más."""
    f = ab(A, (A.get("llm_comun") or {}).get("fichero"))
    return PR.llm_de_corrida(cond, sha_corrida, f, (A.get("llm_comun_validacion") or {}).get(cond), base=A["_dir"])


def comprueba_llm_validacion(A):
    """RONDA 15: [motivo] vacío si «llm_comun_validacion» (si está) es coherente: cada condición construida, con su llm_comun validado en
    la lista blanca con su sha y la equivalencia con el desplegado del acta (el de «llm_comun», también en la lista blanca) demostrada
    ahora y con el sha que apunta el acta."""
    V = A.get("llm_comun_validacion")
    if V is None:
        return []
    if not isinstance(V, dict) or not V:
        return ["«llm_comun_validacion» tiene que ser {cond: …} con al menos una (o no estar)"]
    malos = []; b = blanca(A); L = A.get("llm_comun") or {}
    fd = ab(A, L.get("fichero"))
    if not fd or b.get(fd) != L.get("sha256"):
        malos.append("el llm_comun desplegado del acta no está en su lista blanca con su sha")
    for c, x in sorted(V.items()):
        if c not in (A.get("corridas") or {}):
            malos.append("%s: llm_comun_validacion de una condición sin corrida en el acta" % c); continue
        fv = ab(A, (x or {}).get("fichero"))
        if not fv or b.get(fv) != (x or {}).get("sha256"):
            malos.append("%s: el llm_comun con que se validó (%s) no está en la lista blanca con su sha" % (c, fv)); continue
        eq, m = PR.equivalencia_llm(c, fv, fd)
        malos += m
        if not m and eq.get("sha256") != x.get("equivalencia_sha256"):
            malos.append("%s: la equivalencia de hoy no es la apuntada en el acta" % c)
    return malos


def procedimiento(A):
    """RONDA 15 (G3, m4): (info, [motivo]) del PROCEDIMIENTO_ACTA.md que fija el acta: {fichero, sha256}, en disco y en la lista blanca."""
    P = A.get("procedimiento")
    if not isinstance(P, dict) or not P.get("fichero") or not HEX64.match(str(P.get("sha256") or "")):
        return {}, ["el acta no fija el procedimiento («procedimiento»: {fichero, sha256}; escribe_acta de la ronda 15)"]
    f = ab(A, P["fichero"])
    if not os.path.isfile(f) or sha(f) != P["sha256"] or blanca(A).get(f) != P["sha256"]:
        return {}, ["el procedimiento %s no está en disco y en la lista blanca con el sha del acta" % f]
    return dict(fichero=f, sha256=P["sha256"]), []


def invalidas_de_fallida(A, cond):
    """RONDA 10 (REVISION_RONDA9 M3): el reparto de motivos de invalidez de la escalera de una fallida, por RECUENTO DE
    CÓDIGOS, sin abrir respuestas: las llamadas no válidas salen del ESCALERA del acta (su último escalón: 1..n menos
    «validas»; el sha ya lo comprobó lee()) y su código de FALLIDAS_REVISADAS[cond]["invalidas"] (por valor). {} si no hay
    códigos fijados para esa condición; «casa» dice si las llamadas no válidas del ESCALERA son exactamente las fijadas."""
    x = fallidas(A).get(cond) or historicas(A).get(cond) or {}; rev = (FALLIDAS_REVISADAS.get(cond) or {}).get("invalidas")   # RONDA 15
    if not x or not rev:
        return {}
    r = ab(A, x.get("escalera")); out = dict(fuente=rev.get("fuente"), pregunta=rev.get("pregunta"))
    try:
        J = json.load(open(r, encoding="utf-8"))
        if sha(r) != x.get("sha256"):
            raise ValueError("el ESCALERA no tiene el sha del acta")
        esc = [p for p in J.get("pasos") or [] if isinstance(p, dict) and p.get("escalon")]
        ult = esc[-1]; n = int(ult.get("n") or 0); val = sorted(int(v) for v in ult.get("validas") or [])
        if n <= 0:
            raise ValueError("el último escalón no dice n")
    except (OSError, ValueError, TypeError, IndexError) as e:
        return dict(out, casa=False, error=str(e))
    inval = sorted(set(range(1, n + 1)) - set(val)); pl = {int(k): v for k, v in (rev.get("por_llamada") or {}).items()}
    por = {}
    for k in inval:
        c = pl.get(k, "SIN_CÓDIGO_FIJADO"); por[c] = por.get(c, 0) + 1
    return dict(out, n=n, validas=len(val), invalidas=inval, por_codigo=dict(sorted(por.items(), key=lambda kv: (-kv[1], kv[0]))),
                casa=inval == sorted(pl))


def revisados(A):
    """RONDA 13 (REVISION_RONDA12 §4.4): el fichero de REVISADOS que fija el acta, comprobado. Devuelve (info, [motivo]); info =
    {fichero, sha256, ronda, fuente, revisados {nombre: sha}} si casa, o {} con el motivo si no: el acta no trae «revisados»
    ({fichero, sha256}), el fichero no está, no tiene el sha del acta, no está en su lista blanca con ese sha, o no es del
    esquema REVISADOS_ESQUEMA con los tres del código clave."""
    R = A.get("revisados")
    if not isinstance(R, dict) or not R.get("fichero") or not HEX64.match(str(R.get("sha256") or "")):
        return {}, ["el acta no fija su fichero de revisados («revisados»: {fichero, sha256}; escribe_acta de la ronda 13)"]
    f = ab(A, R["fichero"])
    if not os.path.isfile(f) or sha(f) != R["sha256"]:
        return {}, ["el fichero de revisados %s no está o no tiene el sha del acta (%s…)" % (f, R["sha256"][:16])]
    b = blanca(A); s = b.get(f, {os.path.realpath(x): v for x, v in b.items()}.get(os.path.realpath(f)))
    if s != R["sha256"]:
        return {}, ["el fichero de revisados %s no está en la lista blanca del acta con su sha" % f]
    try:
        J = json.load(open(f, encoding="utf-8"))
    except ValueError as e:
        return {}, ["el fichero de revisados %s no se lee (%s)" % (f, e)]
    rv = J.get("revisados") if isinstance(J, dict) else None
    if J.get("esquema") != REVISADOS_ESQUEMA or not isinstance(rv, dict) or sorted(rv) != sorted(REVISADOS_CLAVES) \
            or not all(HEX64.match(str(v)) for v in rv.values()):
        return {}, ["el fichero de revisados %s no es del esquema %s con %s" % (f, REVISADOS_ESQUEMA, ", ".join(REVISADOS_CLAVES))]
    mt = comprueba_tambien_revisado(J)                               # RONDA 18 (m4): el conductor, aparte
    if mt:
        return {}, ["el fichero de revisados %s: %s" % (f, mt[0])]
    info = dict(fichero=f, sha256=R["sha256"], ronda=str(J.get("ronda") or "?"), fuente=J.get("fuente"), revisados=dict(rv))
    if "tambien_revisado" in J:
        info["tambien_revisado"] = dict(J["tambien_revisado"])
    return info, []


def codigo_clave(A):
    """RONDA 10 (REVISION_RONDA9 M4): [(nombre, ruta, sha de ahora, sha revisado)] de rt/acta.py (el del runtime del acta),
    informe_fase8.py y d4/lector_d4.py (al lado del runtime). RONDA 13: el revisado sale del fichero de revisados del acta
    (revisados(A)); sin él, None."""
    rt = ab(A, A.get("rt")) or ""
    rv = (revisados(A)[0].get("revisados") or {})
    out = []
    for nom, r in (("rt/acta.py", os.path.join(rt, "rt", "acta.py")), ("informe_fase8.py", os.path.join(rt, "informe_fase8.py")),
                   ("d4/lector_d4.py", os.path.normpath(os.path.join(rt, "..", "d4", "lector_d4.py"))),
                   ("rt/metricas.py", os.path.join(rt, "rt", "metricas.py"))):              # RONDA 19 (m3)
        out.append((nom, r, sha(r) if os.path.isfile(r) else None, rv.get(nom)))
    return out


def codigo_distinto(A):
    """RONDA 19 (m4 de REVISION_RONDA18): [motivo] por cada fichero del código clave que no existe o cuyo sha de ahora no es el del
    fichero de revisados del acta. Vacío si los cuatro casan. En una evaluación, comprueba_evaluacion lo convierte en PARA."""
    return ["%s %s (revisado %s…)" % (nom, "no existe" if not s else "sha %s…" % s[:16], str(rev)[:16])
            for nom, r, s, rev in codigo_clave(A) if not s or s != rev]


def lineas_codigo_clave(A, pre="  "):
    """RONDA 10 (M4): las líneas que imprimen el resumen del acta y el informe. RONDA 13: frente al fichero de revisados del acta."""
    info, m = revisados(A)
    if m:
        out = ["%scódigo clave (sha completo de ahora) · SIN REVISADOS: %s" % (pre, "; ".join(m))]
    else:
        # RONDA 14 (m3.1, decisión 3): el sha COMPLETO del fichero de revisados, para compararlo con el que firmó Adrián (vault)
        out = ["%scódigo clave (sha completo de ahora · el revisado en la ronda %s, %s; fichero de revisados %s, sha %s):" % (
            pre, info["ronda"], info.get("fuente"), info["fichero"], info["sha256"])]
    ronda = info.get("ronda", "?")
    for nom, r, s, rev in codigo_clave(A):
        out.append("%s    %-17s %s  %s" % (pre, nom, s or "(no existe)", "= el revisado en la ronda %s" % ronda if s and s == rev else
                                         "≠ el revisado en la ronda %s (%s…): CAMBIADO DESPUÉS, pendiente de revisión" % (ronda, str(rev)[:16])))
    for nom, v in sorted((info.get("tambien_revisado") or {}).items()):   # RONDA 18 (m4): aparte, ya comprobado = RECETA_EVAL
        out.append("%s    %-17s %s  también revisado en la ronda %s, aparte (= el conductor de RECETA_EVAL)" % (pre, nom, v, ronda))
    return out


def politicas_construidas(A):
    """RONDA 9: las políticas del acta que se corren (las fallidas no)."""
    return sorted(A.get("politicas") or {})


def comprueba_evaluacion(A):
    """RONDA 8: lo que un acta de EVALUACIÓN tiene que traer, por valor (V1, V2 y D4 generado). [motivo] vacío si sí.
    RONDA 9: las cuatro = las construidas + las fallidas PROBADAS (comprueba_fallidas), y la receta de D4 por valor."""
    malos = []
    b = blanca(A); rc = ab(A, A.get("runtime_config"))
    if b.get(rc) != CONFIG_EVAL_SHA:
        malos.append("su configuración (lista blanca) no es la revisada %s…" % CONFIG_EVAL_SHA[:16])
    if A.get("config_efectiva_sha256") != CONFIG_EVAL_EFECTIVA_SHA:
        malos.append("config_efectiva_sha256 %s no es la revisada" % str(A.get("config_efectiva_sha256"))[:16])
    if valores(A).get("HOLGURA_ZONA") != HOLGURA_ZONA_EVAL:
        malos.append("HOLGURA_ZONA=%r y la regla de éxito de la recogida v2 es %r" % (valores(A).get("HOLGURA_ZONA"), HOLGURA_ZONA_EVAL))
    construidas = sorted(A.get("politicas") or {}); fa = sorted(fallidas(A))
    if sorted(construidas + fa) != sorted(POLITICAS_EVAL) or set(construidas) & set(fa):
        malos.append("políticas %s%s y el diseño exige %s: cada una construida o FALLIDA con su veredicto (RONDA 9)" % (
            construidas, " + fallidas %s" % fa if fa else "", list(POLITICAS_EVAL)))
    if "B1" not in construidas:
        malos.append("B1 se corre siempre (I169): no puede faltar ni declararse fallida")
    fm = comprueba_fallidas(A)
    if fm:
        malos.append("fallidas sin probar: %s" % "; ".join(fm))
    for c, rev in sorted(FALLIDAS_REVISADAS.items()):                  # RONDA 15: la fallida sustituida ya no es condición
        if not rev.get("sustituida"):
            continue
        if c in fa:
            malos.append("%s: la fallida de la regla anterior (%s…) está sustituida (%s): ya no es condición; %s va como política y la "
                         "fallida como registro histórico (--historica)" % (c, rev["sha256"][:16], rev["sustituida"]["por"], c))
        if c in construidas and c not in historicas(A):
            malos.append("%s: falta el registro histórico de la fallida de la regla anterior («historicas», escribe_acta --historica %s=…)" % (c, c))
    hm = comprueba_historicas(A)
    if hm:
        malos.append("históricas: %s" % "; ".join(hm))
    for c in ("C2", "C3"):                                             # RONDA 15: las políticas de las escaleras reales, por sha
        if c in construidas and ((A.get("corridas") or {}).get(c) or {}).get("politica_sha256") != POLITICAS_LLM_EVAL[c]:
            malos.append("%s: la política del acta no es la de su escalera real (POLITICAS_LLM_EVAL %s…)" % (c, POLITICAS_LLM_EVAL[c][:16]))
    if "C3" in construidas:
        malos += ["regla A de C3: %s" % x for x in comprueba_documentos_c3(A)]
    # RONDA 24: el modelo externo (el mismo y con la misma configuración en C2 y C3), sus papeles, el validador desplegado y las de gpt-oss
    if set(construidas) & {"C2", "C3"} and (A.get("llm_comun") or {}).get("sha256") != LLM_COMUN_EVAL:
        malos.append("llm_comun: el desplegado del acta (%s…) no es el fijado por valor (LLM_COMUN_EVAL %s…, la regla B de C2)" % (
            str((A.get("llm_comun") or {}).get("sha256"))[:16], LLM_COMUN_EVAL[:16]))
    malos += ["modelo externo: %s" % x for x in comprueba_modelo_externo(A)]
    psm = comprueba_politicas_sustituidas(A)
    if psm:
        malos.append("sustituidas por el cambio de modelo: %s" % "; ".join(psm))
    if set(construidas) & set(ESCALERAS_MODELO.values()):
        malos += ["papeles del modelo externo: %s" % x for x in comprueba_documentos_modelo(A)]
    for c in sorted(set(construidas) & {"C2", "C3"}):                  # RONDA 15: cada corrida con su llm_comun admitido
        lc = (((A.get("corridas") or {}).get(c) or {}).get("llm_comun_sha256"))
        if lc is None:
            malos.append("%s: el acta no apunta con qué llm_comun se validó su corrida (escribe_acta de la ronda 15)" % c)
        else:
            malos += ["llm_comun: %s" % x for x in llm_de_corrida(A, c, lc)]
    lvm = comprueba_llm_validacion(A)
    if lvm:
        malos.append("llm_comun_validacion: %s" % "; ".join(lvm))
    acm = comprueba_aclaraciones(A)
    if acm:
        malos.append("aclaraciones: %s" % "; ".join(acm))
    pom = comprueba_posteriores(A)                                     # RONDA 16
    if pom:
        malos.append("decisiones posteriores: %s" % "; ".join(pom))
    pdm = comprueba_por_defecto(A)                                     # RONDA 17
    if pdm:
        malos.append("por defecto: %s" % "; ".join(pdm))
    pm = procedimiento(A)[1]
    if pm:
        malos.append("procedimiento: %s" % "; ".join(pm))
    malos += ["fase 8 (D3′): %s" % x for x in comprueba_fase8_maquinas(A)]   # RONDA 21
    if valores(A).get("LANG") != LANG_FASE8:                           # RONDA 22: el locale de los trabajos, el mismo en las dos
        malos.append("LANG=%r en el acta y la fase 8 corre con %r en las dos máquinas (la imagen de la A6000 no trae otro: RONDA 22)"
                     % (valores(A).get("LANG"), LANG_FASE8))
    mu = A.get("muestra") or {}; d4 = mu.get("d4") or {}
    if mu.get("conjunto") is not None or mu.get("lotes"):
        malos.append("una evaluación no lleva conjunto ni lotes en el acta: los genera el bucle con el lector de D4")
    if d4.get("tar_sha256") != D4_TAR or d4.get("ancla_sha256") != D4_ANCLA or d4.get("ensayos_esperados") != D4_ENSAYOS:
        malos.append("D4: tar, ancla o número de ensayos no son los de la recogida v2")
    if list(d4.get("politicas") or []) != [p for p in POLITICAS_EVAL if p not in fa]:
        malos.append("D4: el diseño generado no son las políticas construidas %s" % [p for p in POLITICAS_EVAL if p not in fa])
    if not all((d4.get("receta_sha256") or {}).get(x) for x in RECETA_CLAVES):
        malos.append("D4: la receta no lleva el sha de %s" % ", ".join(RECETA_CLAVES))
    elif d4.get("receta_sha256") != RECETA_EVAL:                      # RONDA 9 (REVISION_RONDA8 §4.5): por valor
        malos.append("D4: la receta %s no es la revisada (RECETA_EVAL, fijada por valor en rt/acta.py)" % (
            {k: str(v)[:16] for k, v in sorted((d4.get("receta_sha256") or {}).items())}))
    g = d4.get("generado")
    if not g or os.path.realpath(ab(A, g)) != os.path.realpath(os.path.join(os.path.dirname(ab(A, A.get("rt")) or ""), GENERADO)):
        malos.append("D4: «generado» tiene que ser %s al lado de la carpeta del runtime" % GENERADO)
    rvm = revisados(A)[1]                                              # RONDA 13 (REVISION_RONDA12 §4.4)
    if rvm:
        malos.append("revisados: %s" % "; ".join(rvm))
    else:                                                              # RONDA 19 (m4 de la revisión 18): ≠ el revisado PARA
        cc = codigo_distinto(A)
        if cc:
            malos.append("código clave ≠ el revisado (m4: en una evaluación PARA): %s" % "; ".join(cc))
    dcm = comprueba_decisiones(A)                                      # RONDA 14: las decisiones de Adrián, por valor
    if dcm:
        malos.append("decisiones: %s" % "; ".join(dcm))
    if A.get("etiquetado_d4") is None:                                 # RONDA 11 (G2)
        malos.append("D4: sin «etiquetado_d4» (los guiones, los mapas y el intérprete de la etiqueta de D4; escribe_acta "
                     "--d4-etiqueta-*)")
    else:
        malos += ["etiqueta de D4: %s" % x for x in comprueba_etiquetado(A)]
    return malos


def comprueba_etiquetado(A):
    """RONDA 11 (REVISION_RONDA10 G2): [motivo] vacío si «etiquetado_d4» del acta es coherente: los seis guiones de la etiqueta
    en su carpeta, en la lista blanca con el sha del bloque y en disco; por máquina, MUNDO_B1 y MAPA_NAV (yaml e imagen) en la
    lista blanca con el sha del bloque; el intérprete con ruta absoluta, binario real, sha y versiones. En una evaluación,
    además, POR VALOR: los guiones GUIONES_D4_EVAL, los mapas MAPAS_D4_EVAL para gpuedge y a6000, y el intérprete
    INTERPRETE_D4_EVAL. No ejecuta el intérprete: eso lo hace d4/lector_d4.py al abrir."""
    E = A.get("etiquetado_d4"); malos = []; ev = A.get("tipo") == "evaluacion"
    if not isinstance(E, dict):
        return ["«etiquetado_d4» no es un objeto"]
    b = blanca(A); breal = {os.path.realpath(r): s for r, s in b.items()}
    enb = lambda r: b.get(r, breal.get(os.path.realpath(r)))
    G = ab(A, E.get("guiones")); gs = E.get("guiones_sha256") or {}
    if not G or sorted(gs) != sorted(GUIONES_ETIQUETA):
        malos.append("guiones: hacen falta la carpeta y el sha de %s" % ", ".join(GUIONES_ETIQUETA))
    else:
        for n in GUIONES_ETIQUETA:
            r = os.path.join(G, n)
            if enb(r) != gs[n]:
                malos.append("%s no está en la lista blanca con el sha del bloque" % r)
            elif not os.path.isfile(r) or sha(r) != gs[n]:
                malos.append("%s: en disco no tiene el sha del acta" % r)
        if ev and gs != GUIONES_D4_EVAL:
            malos.append("guiones %s no son los fijados por valor (GUIONES_D4_EVAL)" % sorted(k for k in GUIONES_ETIQUETA if gs.get(k) != GUIONES_D4_EVAL[k]))
    mp = E.get("mapas") or {}
    if not isinstance(mp, dict) or not mp:
        malos.append("mapas: hace falta {máquina: {MUNDO_B1, MAPA_NAV}}")
        mp = {}
    if ev and sorted(mp) != sorted(MAQUINAS):
        malos.append("mapas de %s y las máquinas de D4 son %s" % (sorted(mp), list(MAQUINAS)))
    for maq, mm in sorted(mp.items()):
        if maq not in MAQUINAS:
            malos.append("mapas de una máquina %r que no es de %s" % (maq, list(MAQUINAS))); continue
        for k in ("MUNDO_B1", "MAPA_NAV"):
            x = (mm or {}).get(k) or {}
            for r, s in ((x.get("yaml"), x.get("yaml_sha256")), (x.get("imagen"), x.get("imagen_sha256"))):
                R = ab(A, r)
                if not R or not s or enb(R) != s:
                    malos.append("%s de %s: %s no está en la lista blanca con el sha del bloque" % (k, maq, R))
            if ev and {q: x.get(q) for q in ("yaml_sha256", "imagen_sha256")} != MAPAS_D4_EVAL[k]:
                malos.append("%s de %s no es el mapa con que se etiquetaron D2/D3 (MAPAS_D4_EVAL)" % (k, maq))
        if ev and os.path.realpath(ab(A, ((mm or {}).get("MUNDO_B1") or {}).get("yaml") or ".")) != os.path.realpath(ab(A, A.get("mundo_b1")) or ""):
            malos.append("MUNDO_B1 de %s no es el mundo_b1 del acta" % maq)
    P = E.get("python") or {}
    if not os.path.isabs(str(P.get("ruta") or "")) or not P.get("real") or not HEX64.match(str(P.get("sha256") or "")) \
            or not all(P.get(k) for k in ("python", "numpy", "yaml", "PIL")):
        malos.append("python: hacen falta ruta absoluta, real, sha256, python, numpy, yaml y PIL")
    elif ev and {k: P.get(k) for k in INTERPRETE_D4_EVAL} != INTERPRETE_D4_EVAL:
        malos.append("el intérprete %s no es el que etiquetó D2/D3 (INTERPRETE_D4_EVAL: %s)" % (
            {k: P.get(k) for k in INTERPRETE_D4_EVAL}, INTERPRETE_D4_EVAL))
    return malos


def lee(ruta, sha_tecleado):
    """El acta, si su sha es el TECLEADO (los 64 caracteres) y su esquema el de esta ronda. Si no, Rechazo."""
    if not ruta or not sha_tecleado:
        raise Rechazo("hacen falta --acta RUTA y --acta-sha SHA (el sha que Adrián apuntó fuera de las máquinas)")
    if not HEX64.match(str(sha_tecleado)):
        raise Rechazo("--acta-sha %r: hacen falta los 64 caracteres del sha, tecleados" % sha_tecleado)
    if not os.path.isfile(ruta):
        raise Rechazo("no existe el acta %s" % ruta)
    s = sha(ruta)
    if s != sha_tecleado:
        raise Rechazo("el acta %s tiene sha %s y el tecleado es %s: no es el acta apuntada" % (ruta, s[:16], sha_tecleado[:16]))
    try:
        A = json.load(open(ruta, encoding="utf-8"))
    except ValueError as e:
        raise Rechazo("el acta %s no se lee como JSON (%s)" % (ruta, e))
    if A.get("esquema") != ESQUEMA:
        raise Rechazo("el acta %s es del esquema %r, no %s" % (ruta, A.get("esquema"), ESQUEMA))
    if A.get("tipo") not in TIPOS:
        raise Rechazo("el acta %s es de tipo %r (sólo %s)" % (ruta, A.get("tipo"), TIPOS))
    A["_ruta"] = os.path.abspath(ruta); A["_dir"] = os.path.dirname(os.path.abspath(ruta)); A["_sha"] = s
    comprueba_cargada(A, ruta)                                       # RONDA 23: lo de abajo, en una función (escribe_acta la usa antes)
    return A


def comprueba_cargada(A, ruta):
    """RONDA 23 (G1 de REVISION_RONDA22): lo que lee() comprueba de un acta YA CARGADA (con «_ruta», «_dir» y «_sha» puestos), con los
    mismos motivos: en una evaluación, por valor (comprueba_evaluacion); en una prueba, lo que traiga. Rechazo si no pasa; A si pasa.
    lee() la llama tal cual. escribe_acta la llama ANTES de escribir, sobre el acta que va a escribir (rehecha desde su JSON), para no dejar
    en disco un acta que ninguna puerta leería."""
    if A["tipo"] == "evaluacion":                                     # RONDA 8: por valor, en TODAS las puertas
        malos = comprueba_evaluacion(A)
        if malos:
            raise Rechazo("el acta de evaluación %s no es la que exige el diseño: %s" % (ruta, "; ".join(malos)))
    elif A.get("fallidas") is not None:                               # RONDA 9: una fallida, sólo probada (también en prueba)
        malos = comprueba_fallidas(A)
        if malos:
            raise Rechazo("el acta %s declara una condición fallida sin probarla: %s" % (ruta, "; ".join(malos)))
    if A["tipo"] != "evaluacion" and A.get("decisiones") is not None:  # RONDA 14: si una prueba las trae, también por valor
        malos = comprueba_decisiones(A)
        if malos:
            raise Rechazo("el acta %s trae «decisiones» que no son las fijadas: %s" % (ruta, "; ".join(malos)))
    if A["tipo"] != "evaluacion":                                     # RONDA 15: lo mismo, en una prueba, si lo trae
        for campo, f in (("aclaraciones", comprueba_aclaraciones), ("historicas", comprueba_historicas),
                         ("llm_comun_validacion", comprueba_llm_validacion),
                         ("decisiones_posteriores", comprueba_posteriores),           # RONDA 16
                         ("por_defecto", comprueba_por_defecto),                      # RONDA 17
                         ("fase8_maquinas", comprueba_fase8_maquinas),                # RONDA 21
                         ("modelo_externo", comprueba_modelo_bloque),                 # RONDA 24 (el bloque; las tandas, en una evaluación)
                         ("politicas_sustituidas", comprueba_politicas_sustituidas),  # RONDA 24
                         ("documentos_modelo", comprueba_documentos_modelo)):         # RONDA 24
            if A.get(campo) is not None:
                malos = f(A)
                if malos:
                    raise Rechazo("el acta %s trae «%s» que no casa: %s" % (ruta, campo, "; ".join(malos)))
    return A


def ab(A, r):
    if r is None:
        return None
    return os.path.normpath(r if os.path.isabs(r) else os.path.join(A["_dir"], r))


def blanca(A):
    """{ruta absoluta normalizada: sha256} de la lista blanca."""
    return {ab(A, r): s for r, s in (A.get("ficheros") or {}).items()}


def en_blanca(A, ruta, que="fichero"):
    """Rechazo si `ruta` no está en la lista blanca del acta o su sha en disco no es el del acta."""
    b = blanca(A); r = os.path.normpath(os.path.abspath(ruta))
    if r not in b:
        rr = os.path.realpath(r)
        r = next((x for x in b if os.path.realpath(x) == rr), r)
    if r not in b:
        raise Rechazo("%s %s no está en el acta (lista blanca): no se acepta" % (que, ruta))
    if not os.path.isfile(r) or sha(r) != b[r]:
        raise Rechazo("%s %s: sha en disco %s ≠ el del acta %s" % (que, ruta, sha(r)[:16] if os.path.isfile(r) else "(falta)", b[r][:16]))
    return b[r]


def disco(A, solo=None):
    """Lo del acta que no casa con el disco: [motivo]. solo = conjunto de rutas absolutas a mirar (None = todo)."""
    malos = []
    for r, s in sorted(blanca(A).items()):
        if solo is not None and r not in solo:
            continue
        if not os.path.isfile(r):
            malos.append("falta %s" % r)
        elif sha(r) != s:
            malos.append("%s: sha %s ≠ acta %s" % (r, sha(r)[:16], s[:16]))
    for c, t in sorted((A.get("arboles") or {}).items()):
        C = ab(A, c)
        if solo is not None and C not in solo:
            continue
        if not os.path.isdir(C):
            malos.append("falta la carpeta %s" % C); continue
        a = arbol(C)
        if a["sha256"] != t.get("sha256"):
            malos.append("carpeta %s: árbol %s (%d ficheros) ≠ acta %s (%s)" % (C, a["sha256"][:16], a["n"], str(t.get("sha256"))[:16], t.get("n")))
    return malos


def corrida_en_acta(A, cond, ruta_politica):
    """C2/C3: la política es la del acta (sha) y la carpeta ENTERA de su corrida tiene el árbol del acta."""
    c = (A.get("corridas") or {}).get(cond)
    if not c:
        raise Rechazo("%s: el acta no trae corrida de %s" % (ruta_politica, cond))
    if os.path.realpath(ab(A, c["politica"])) != os.path.realpath(ruta_politica):
        raise Rechazo("%s: la política de %s del acta es %s" % (ruta_politica, cond, ab(A, c["politica"])))
    s = sha(ruta_politica)
    if s != c.get("politica_sha256"):
        raise Rechazo("%s: sha %s ≠ el del acta %s" % (ruta_politica, s[:16], str(c.get("politica_sha256"))[:16]))
    C = ab(A, c["carpeta"]); a = arbol(C)
    if a["sha256"] != (c.get("arbol") or {}).get("sha256"):
        raise Rechazo("%s: la carpeta de la corrida %s tiene árbol %s (%d ficheros) y el acta %s (%s): algo se cambió, se "
                      "añadió o se copió de otra corrida" % (cond, C, a["sha256"][:16], a["n"], str((c.get("arbol") or {}).get("sha256"))[:16],
                                                           (c.get("arbol") or {}).get("n")))
    if not (c.get("recalculo") or {}).get("igual") and A.get("tipo") == "evaluacion":
        raise Rechazo("%s: el acta no dice que la política se reproduzca desde sus llamada_k.txt" % cond)
    return c


def recalcula_desde_acta(A, cond):
    """Vuelve a hacer el consenso desde los llamada_k.txt con la preparación del acta (sin modelo, sin red)."""
    c = (A.get("corridas") or {}).get(cond) or {}
    pr = c.get("prep") or {}
    if not pr.get("carpeta"):
        raise Rechazo("%s: el acta no trae la preparación: no se puede recalcular" % cond)
    for f, s in (pr.get("ficheros") or {}).items():
        en_blanca(A, os.path.join(ab(A, pr["carpeta"]), f), "preparación de %s" % cond)
    ccm = ab(A, (pr.get("ccm") or {}).get("fichero"))
    if ccm:
        en_blanca(A, ccm, "mapa (CCM) de %s" % cond)
    try:
        return PR.recalcula(ab(A, c["politica"]), ab(A, pr["carpeta"]), ccm)
    except PR.Rechazo as e:
        raise Rechazo("%s: %s" % (cond, e))


def _mismo(a, b):
    return a is not None and b is not None and os.path.realpath(a) == os.path.realpath(b)


def comprueba_congelado(A, M, Dm):
    """El congelado M (carpeta Dm) es el que sale del acta A: [motivo] vacío si casa."""
    abm = lambda r: None if r is None else os.path.normpath(r if os.path.isabs(r) else os.path.join(Dm, r))
    malos = []
    q = M.get("acta") or {}
    if q.get("sha256") != A["_sha"]:
        malos.append("el congelado se escribió con el acta %s y la tecleada es %s" % (str(q.get("sha256"))[:16], A["_sha"][:16]))
    pa, pm = A.get("politicas") or {}, M.get("politicas") or {}
    if sorted(pa) != sorted(pm):
        malos.append("políticas del congelado %s ≠ las del acta %s" % (sorted(pm), sorted(pa)))
    for p in set(pa) & set(pm):
        if sorted(os.path.realpath(ab(A, r)) for r in pa[p]) != sorted(os.path.realpath(abm(r)) for r in pm[p]):
            malos.append("artefactos de %s del congelado ≠ los del acta" % p)
    for k in ("runtime_config", "rango", "guiones", "mundo_b1"):
        if not _mismo(ab(A, A.get(k)), abm(M.get(k))):
            malos.append("%s del congelado %s ≠ el del acta %s" % (k, M.get(k), A.get(k)))
    if sorted(os.path.realpath(ab(A, b)) for b in A.get("bancos") or []) != sorted(os.path.realpath(abm(b)) for b in M.get("bancos") or []):
        malos.append("bancos del congelado ≠ los del acta")
    hz = ((A.get("entorno") or {}).get("valores") or {}).get("HOLGURA_ZONA")
    if (M.get("entorno") or {}).get("HOLGURA_ZONA") != hz:
        malos.append("HOLGURA_ZONA del congelado %r ≠ la del acta %r" % ((M.get("entorno") or {}).get("HOLGURA_ZONA"), hz))
    if "C2.5" in pa and (M.get("c25") or {}).get("sha256") != (A.get("c25") or {}).get("sha256"):
        malos.append("C2.5 del congelado ≠ el del acta")
    if set(pa) & {"C2", "C3"} and (M.get("llm_comun") or {}).get("sha256_politicas") != (A.get("llm_comun") or {}).get("sha256"):
        malos.append("llm_comun del congelado ≠ el del acta")
    va = A.get("llm_comun_validacion") or {}; vm = (M.get("llm_comun") or {}).get("validadas") or {}    # RONDA 15
    if sorted(va) != sorted(vm) or any((va[c].get("sha256"), va[c].get("equivalencia_sha256")) != (vm[c].get("sha256"), vm[c].get("equivalencia_sha256"))
                                       or not _mismo(ab(A, va[c].get("fichero")), abm(vm[c].get("fichero"))) for c in set(va) & set(vm)):
        malos.append("llm_comun con que se validó cada corrida: el congelado %s y el acta %s" % (sorted(vm), sorted(va)))
    b = blanca(A); breal = {os.path.realpath(r): s for r, s in b.items()}
    for r, s in sorted((M.get("ficheros") or {}).items()):
        R = abm(r)
        sa = b.get(R, breal.get(os.path.realpath(R)))
        if sa is None:
            malos.append("%s está en el congelado y NO en el acta (lista blanca)" % r)
        elif sa != s:
            malos.append("%s: el congelado dice %s y el acta %s" % (r, s[:16], sa[:16]))
    return malos


def valores(A):
    return dict((A.get("entorno") or {}).get("valores") or {})


def comprueba_entorno(A, env, estricto=False):
    """[motivo] vacío si el entorno trae los valores del acta (null = sin poner) en las variables que deciden el experimento
    (DE_EXPERIMENTO) y ninguna de SIN_PONER_EXPERIMENTO. Con estricto (entorno_acta.py comprueba, en corre_rt.sh justo tras
    el env -i y ANTES de cargar ROS): TODAS las del acta con su valor y ninguna variable fuera de las del acta, las de la
    sesión y las que pone bash. Sin estricto no se miran PATH, HOME… porque el setup de ROS cambia PATH después."""
    malos = []
    V = valores(A)
    for k in VALORES:
        if k not in V:
            malos.append("el acta no fija %s" % k)
    for k in (sorted(V) if estricto else DE_EXPERIMENTO):
        if env.get(k) != V.get(k):
            malos.append("%s=%r en el entorno y el acta dice %r" % (k, env.get(k), V.get(k)))
    for k in SIN_PONER_EXPERIMENTO:
        if k in env:
            malos.append("%s=%r en el entorno y el acta lo quiere sin poner" % (k, env[k]))
    if estricto:
        de_mas = sorted(set(env) - set(V) - set(DE_LA_SESION) - set(BASH_AUTO))
        if de_mas:
            malos.append("variables fuera del acta en el entorno: %s" % de_mas)
    return malos


def entorno_para_hijos(A, **sesion):
    """El entorno con el que se lanzan colas y comprobaciones: los valores del acta (los null, sin poner) y los de la sesión."""
    e = {k: v for k, v in valores(A).items() if v is not None}
    for k, v in sesion.items():
        if k not in DE_LA_SESION:
            raise Rechazo("%s no es una variable de la sesión %s" % (k, DE_LA_SESION))
        if v is not None:
            e[k] = str(v)
    return e


def lineas_de_lote(f):
    """[(número de línea desde 1, (NOMBRE, CAND, LISTA, DEST))] del fichero de un lote, sin vacías ni comentarios."""
    return [(i, tuple(l.split())) for i, l in enumerate(open(f), 1) if l.strip() and not l.startswith("#")]


def maquina_de_lote(nombre):
    """RONDA 7 (R1): la máquina de un lote sale de su nombre (RT_gpuedge_L01, RV7_a6000_L02…): exactamente una."""
    m = [x for x in MAQUINAS if x in nombre.split("_")]
    if len(m) != 1:
        raise Rechazo("el lote %s no dice su máquina en el nombre (%s, separada por «_»)" % (nombre, " o ".join(MAQUINAS)))
    return m[0]


def generado(A):
    """RONDA 8: ¿el conjunto lo genera el bucle con el lector de D4 (muestra.d4.generado)?"""
    return bool(((A.get("muestra") or {}).get("d4") or {}).get("generado"))


def dir_gen(A):
    return ab(A, ((A.get("muestra") or {}).get("d4") or {}).get("generado"))


def dir_listas(A):
    """RONDA 8: donde están las listas de los trabajos: las generadas (GENERADO/listas) o rv_guiones/listas."""
    return os.path.join(dir_gen(A), "listas") if generado(A) else os.path.join(ab(A, A["guiones"]), "listas")


def fichero_lote(A, G, nombre):
    """RONDA 8: el fichero de un lote: de los generados (GENERADO/lotes) o de rv_guiones/lotes (G)."""
    return os.path.join(dir_gen(A) if generado(A) else G, "lotes", nombre + ".txt")


def nombre_lista(A, lista):
    """RONDA 8: el nombre de una lista (relativo a dir_listas) a partir de la ruta que da corre_rt.sh o del nombre."""
    return os.path.relpath(os.path.abspath(lista), dir_listas(A)) if os.path.isabs(lista) else lista


_GEN = {}                                                            # caché por acta (un proceso, una comprobación)


def registro_lector(A):
    """El registro del lector de D4 al lado del runtime (d4/registro_aperturas_D4.jsonl)."""
    return os.path.normpath(os.path.join(ab(A, A["rt"]), "..", "d4", "registro_aperturas_D4.jsonl"))


def registros_lector(A):
    """RONDA 11 (M1): los registros del lector de D4 de esta acta: el de verdad y, en una prueba, el de prueba del acta."""
    out = [registro_lector(A)]
    d4 = (A.get("muestra") or {}).get("d4") or {}
    if A.get("tipo") == "prueba" and d4.get("registro_prueba"):
        out.append(ab(A, d4["registro_prueba"]))
    return out


def shas_contenido_d4(A):
    """RONDA 11 (M1): {sha256: qué es} de lo que sacó de D4 cada apertura («abierta») de los registros del lector de esta acta:
    la vista, meta_D4.jsonl, cada jsonl de registros extraído y todos juntos (los apunta d4/lector_d4.py abre)."""
    out = {}
    for reg in registros_lector(A):
        if not os.path.isfile(reg):
            continue
        for l in open(reg, errors="replace"):
            try:
                x = json.loads(l)
            except ValueError:
                continue
            if x.get("resultado") != "abierta":
                continue
            for k in ("vista_sha256", "meta_sha256", "registros_todos_sha256"):
                if x.get(k):
                    out[x[k]] = "%s de la apertura %s" % (k[:-7], x.get("apertura"))
            for f, s in (x.get("registros_sha256") or {}).items():
                out[s] = "registros %s de la apertura %s" % (f, x.get("apertura"))
    out.pop("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", None)   # el fichero vacío (una vista sin filas) no veta nada
    return out


CLAVES_VISTA_D4 = {"id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
                   "right_clearance", "approach_velocity", "angular_velocity", "success_label", "failure_category", "grupo"}


def veta_contenido_d4(A, ruta, filas=None):
    """RONDA 11 (M1): motivo (texto) si el fichero `ruta` es algo que sacó de D4 una apertura (por su sha) o, si se dan sus
    `filas`, si alguna tiene la forma de la vista de D4 (las 14 claves de la vista y «grupo»). None si no."""
    V = shas_contenido_d4(A)
    if os.path.isfile(ruta) and V:
        s = sha(ruta)
        if s in V:
            return "%s tiene el contenido de %s: lo que sale de D4 sólo se lee por d4/evalua_131.py (RONDA 11, M1)" % (ruta, V[s])
    for f in filas or []:
        if isinstance(f, dict) and CLAVES_VISTA_D4 <= set(f):
            return "%s trae filas con la forma de la vista de D4 (sus 14 claves y «grupo»): no se leen aquí (RONDA 11, M1)" % ruta
    return None


def importado(A):
    """RONDA 21 (D3′): ¿aquí el conjunto es un PAQUETE importado de gpuedge (EXPORTADO.json en la carpeta de las generadas y SIN
    GENERADO.json)? Es lo que hay en la A6000; en gpuedge está GENERADO.json (y el paquete no se deja ahí)."""
    if not generado(A):
        return False
    G = dir_gen(A)
    return os.path.isfile(os.path.join(G, "EXPORTADO.json")) and not os.path.exists(os.path.join(G, "GENERADO.json"))


def sha_entradas(entradas):
    """RONDA 21: el sha de unas entradas del conjunto (ordenadas por trabajo, JSON canónico; = sha_conjunto con todas)."""
    return hashlib.sha256(_canon(sorted(entradas, key=lambda e: e["trabajo"])).encode()).hexdigest()


def paquete_de_maquina(A, maquina):
    """RONDA 21 (D3′), en gpuedge: del conjunto GENERADO (comprobado entero) lo que corre `maquina`: (entradas del conjunto,
    {lote: {sha256, trabajos, maquina}}, {lista: sha256}). Lo usa lector_d4.py exporta. Rechazo si la máquina es la de D4 o no
    tiene nada."""
    if maquina not in MAQUINAS or maquina == MAQUINA_D4:
        raise Rechazo("el paquete es para la otra máquina de la fase 8, no para %r (D4 está en %s)" % (maquina, MAQUINA_D4))
    if importado(A):
        raise Rechazo("aquí el conjunto ya es un paquete importado: se exporta desde la máquina de D4 (%s)" % MAQUINA_D4)
    CJ = conjunto_generado(A)
    ent = sorted((e for e in CJ.values() if e["maquina"] == maquina), key=lambda e: (e["lote"], e["linea"]))
    if not ent:
        raise Rechazo("el conjunto generado no tiene trabajos de %s" % maquina)
    lot = {n: dict(L) for n, L in A["_generado"]["lotes"].items() if L.get("maquina") == maquina}
    lis = {e["lista"]: A["_generado"]["listas"][e["lista"]] for e in ent}
    if sorted({e["lote"] for e in ent}) != sorted(lot):
        raise Rechazo("los lotes de %s del conjunto y los de GENERADO.json no casan" % maquina)
    return ent, lot, lis


def conjunto_importado(A):
    """RONDA 21 (D3′), en la A6000: el conjunto del PAQUETE que exportó gpuedge (EXPORTADO.json, lotes/ y listas/ en la carpeta de las
    generadas), si casa con el acta: su esquema; esta acta, su tar, su ancla, sus políticas y su receta; una máquina que no es la de D4;
    el sha de cada lote y de cada lista, y NADA más en lotes/ ni en listas/; las entradas con su sha («conjunto_maquina_sha256»), todas
    de esa máquina, de un lote y una lista del paquete, selladas y sin repetir; cada ensayo con TODAS las políticas del diseño (ensayos
    enteros); y cada lote con las líneas de sus entradas. No sabe nada de los ensayos de gpuedge: sólo el sha del GENERADO.json de allí
    («generado_sha256»), que se cruza a la vuelta (devuelve_a6000.py recibe) con la fila «listas_exportadas» del registro de gpuedge."""
    if A["_sha"] in _GEN:
        return _GEN[A["_sha"]]
    d4 = (A.get("muestra") or {}).get("d4") or {}; G = dir_gen(A); f = os.path.join(G, "EXPORTADO.json")
    try:
        J = json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Rechazo("el paquete %s no se lee (%s)" % (f, e))
    malos = []
    if J.get("esquema") != PAQUETE_ESQUEMA:
        malos.append("esquema %r (no %s)" % (J.get("esquema"), PAQUETE_ESQUEMA))
    for k, v in (("acta_sha256", A["_sha"]), ("tar_sha256", d4.get("tar_sha256")), ("ancla_sha256", d4.get("ancla_sha256")),
                 ("politicas", list(d4.get("politicas") or [])), ("receta_sha256", d4.get("receta_sha256"))):
        if J.get(k) != v:
            malos.append("%s del paquete %s ≠ el del acta %s" % (k, str(J.get(k))[:40], str(v)[:40]))
    maq = J.get("maquina")
    if maq not in MAQUINAS or maq == MAQUINA_D4:
        malos.append("el paquete es para %r: sólo se importa en la otra máquina, no en la de D4 (%s)" % (maq, MAQUINA_D4))
    if not HEX64.match(str(J.get("generado_sha256"))) or not HEX64.match(str(J.get("conjunto_sha256"))):
        malos.append("el paquete no trae el sha del GENERADO.json y del conjunto entero de %s" % MAQUINA_D4)
    lot, lis = J.get("lotes") or {}, J.get("listas") or {}
    for sub, esp in (("lotes", {n + ".txt" for n in lot}), ("listas", set(lis))):
        d = os.path.join(G, sub)
        hay = set(os.listdir(d)) if os.path.isdir(d) else set()
        if hay != esp:
            malos.append("%s/ del paquete trae %d ficheros y EXPORTADO.json nombra %d (de más: %s; faltan: %s)" % (
                sub, len(hay), len(esp), sorted(hay - esp)[:3], sorted(esp - hay)[:3]))
    for n, L in sorted(lot.items()):
        x = os.path.join(G, "lotes", n + ".txt")
        if not os.path.isfile(x) or sha(x) != L.get("sha256"):
            malos.append("el lote %s no tiene el sha del paquete" % n)
        try:
            if maquina_de_lote(n) != maq or L.get("maquina") != maq:
                malos.append("el lote %s no es de %s" % (n, maq))
        except Rechazo as e:
            malos.append(str(e))
    for n, s in sorted(lis.items()):
        x = os.path.join(G, "listas", n)
        if not os.path.isfile(x) or sha(x) != s:
            malos.append("la lista %s no tiene el sha del paquete" % n); break
    ent = J.get("conjunto") or []
    if not isinstance(ent, list) or not ent or sha_entradas(ent) != J.get("conjunto_maquina_sha256"):
        malos.append("las entradas del paquete no tienen el sha «conjunto_maquina_sha256»")
    if malos:
        raise Rechazo("el paquete de listas de D4 importado no casa: %s" % "; ".join(malos[:6]))
    out = {}; pols = list(d4.get("politicas") or []); por = {}
    for e in ent:
        if e["trabajo"] in out:
            raise Rechazo("el trabajo %s está dos veces en el paquete" % e["trabajo"])
        if e.get("maquina") != maq or e.get("lote") not in lot or e.get("lista") not in lis or e.get("destino") != "sellado":
            raise Rechazo("la entrada %s del paquete no es de %s, de un lote y una lista del paquete, con destino sellado" % (e["trabajo"], maq))
        if e.get("lista_sha256") != lis.get(e["lista"]):                # RONDA 22 (m-3): el sha de la lista de cada entrada
            raise Rechazo("la entrada %s del paquete dice la lista %s con sha %s… y el paquete la trae con %s…" % (
                e["trabajo"], e["lista"], str(e.get("lista_sha256"))[:16], str(lis.get(e["lista"]))[:16]))
        out[e["trabajo"]] = e; por.setdefault(e["trial_id_lista"], []).append(e["politica"])
    rotos = sorted(t for t, ps in por.items() if sorted(ps) != sorted(pols))
    if rotos:
        raise Rechazo("ensayos del paquete sin sus %d políticas (D3′: ensayos enteros): %s" % (len(pols), rotos[:4]))
    for n in sorted(lot):
        lin = [(i, x) for i, x in lineas_de_lote(os.path.join(G, "lotes", n + ".txt"))]
        if sorted((i, x[0]) for i, x in lin) != sorted((e["linea"], e["trabajo"]) for e in ent if e["lote"] == n):
            raise Rechazo("el lote %s no tiene las líneas de sus entradas del paquete" % n)
    _GEN[A["_sha"]] = out
    A["_generado"] = dict(sha256=sha(f), lotes=lot, listas=lis, importado=True, maquina=maq, generado_sha256=J.get("generado_sha256"),
                          conjunto_sha256=J.get("conjunto_sha256"))
    return out


def conjunto_generado(A):
    """RONDA 8: el conjunto que escribió lector_d4.py listas en GENERADO (al lado del runtime), si casa con el acta:
    GENERADO.json dice esta acta, el tar, el ancla, los ensayos, las políticas y la receta del acta; su sha está apuntado como
    «listas_generadas» en el registro del lector (el de verdad, d4/registro_aperturas_D4.jsonl, en una evaluación); y
    conjunto.json, cada lote y cada lista tienen el sha que dice GENERADO.json. Y el diseño es el producto completo."""
    if importado(A):                                                  # RONDA 21 (D3′): en la A6000, el paquete de gpuedge
        return conjunto_importado(A)
    if A["_sha"] in _GEN:
        return _GEN[A["_sha"]]
    d4 = (A.get("muestra") or {}).get("d4") or {}; G = dir_gen(A); f = os.path.join(G, "GENERADO.json")
    if not os.path.isfile(f):
        raise Rechazo("las listas de D4 no están generadas en %s (las genera el bucle con lector_d4.py listas)" % G)
    try:
        J = json.load(open(f, encoding="utf-8"))
    except ValueError as e:
        raise Rechazo("%s no se lee (%s)" % (f, e))
    sg = sha(f); malos = []
    for k, v in (("acta_sha256", A["_sha"]), ("tar_sha256", d4.get("tar_sha256")), ("ancla_sha256", d4.get("ancla_sha256")),
                 ("ensayos", d4.get("ensayos_esperados")), ("politicas", list(d4.get("politicas") or [])),
                 ("receta_sha256", d4.get("receta_sha256"))):
        if J.get(k) != v:
            malos.append("%s de GENERADO.json %s ≠ el del acta %s" % (k, str(J.get(k))[:40], str(v)[:40]))
    reg = J.get("registro") or ""
    if A["tipo"] == "evaluacion" and os.path.realpath(reg) != os.path.realpath(registro_lector(A)):
        malos.append("el registro del lector %s no es el de verdad %s" % (reg, registro_lector(A)))
    ok = False
    if os.path.isfile(reg):
        for l in open(reg, errors="replace"):
            try:
                x = json.loads(l)
            except ValueError:
                continue
            ok = ok or (x.get("resultado") == "listas_generadas" and x.get("generado_sha256") == sg and x.get("acta_sha256") == A["_sha"])
    if not ok:
        malos.append("GENERADO.json (sha %s) no está apuntado como «listas_generadas» de esta acta en el registro del lector %s" % (sg[:16], reg))
    cj = os.path.join(G, "conjunto.json")
    if not os.path.isfile(cj) or sha(cj) != J.get("conjunto_sha256"):
        malos.append("conjunto.json no es el de GENERADO.json")
    for n, L in sorted((J.get("lotes") or {}).items()):
        x = os.path.join(G, "lotes", n + ".txt")
        if not os.path.isfile(x) or sha(x) != L.get("sha256"):
            malos.append("el lote %s no es el de GENERADO.json" % n)
    for n, s in sorted((J.get("listas") or {}).items()):
        x = os.path.join(G, "listas", n)
        if not os.path.isfile(x) or sha(x) != s:
            malos.append("la lista %s no es la de GENERADO.json" % n); break
    if malos:
        raise Rechazo("las listas generadas de D4 no casan: %s" % "; ".join(malos[:6]))
    C = json.load(open(cj, encoding="utf-8")); out = {}
    for e in C:
        if e["trabajo"] in out:
            raise Rechazo("el trabajo %s está dos veces en conjunto.json" % e["trabajo"])
        if e["lista"] not in (J.get("listas") or {}) or e["lote"] not in (J.get("lotes") or {}) or e["destino"] != "sellado":
            raise Rechazo("la entrada %s de conjunto.json no es de una lista y un lote generados, con destino sellado" % e["trabajo"])
        out[e["trabajo"]] = e
    m = comprueba_diseno(out, d4.get("politicas") or [], d4.get("ensayos_esperados"))
    if m:
        raise Rechazo("el conjunto generado no es el diseño: %s" % "; ".join(m))
    _GEN[A["_sha"]] = out; A["_generado"] = dict(sha256=sg, lotes=J.get("lotes") or {}, listas=J.get("listas") or {},   # RONDA 21
                                                 conjunto_sha256=J.get("conjunto_sha256"))
    return out


def lotes_de(A):
    """RONDA 8: {lote: {fichero (relativo), sha256, maquina}} del acta o, si es generado, de GENERADO.json."""
    if generado(A):
        conjunto_generado(A)
        return {n: dict(L, fichero=os.path.join(dir_gen(A), "lotes", n + ".txt")) for n, L in A["_generado"]["lotes"].items()}
    return (A.get("muestra") or {}).get("lotes") or {}


def sha_conjunto(A):
    """RONDA 8 (V3): el sha del conjunto que se cuenta (entradas ordenadas por trabajo, JSON canónico)."""
    return hashlib.sha256(_canon(sorted(conjunto(A).values(), key=lambda e: e["trabajo"])).encode()).hexdigest()


def politicas_del_diseno(A):
    """RONDA 8 (V2): las políticas del diseño: las cuatro en una evaluación; en una prueba, las del acta.
    RONDA 9: las fallidas (probadas en lee()) no: ni se corren ni tienen filas."""
    fa = fallidas(A)
    if A.get("tipo") == "evaluacion":
        return [p for p in POLITICAS_EVAL if p not in fa]
    return sorted(p for p in (A.get("politicas") or {}) if p not in fa)


def comprueba_manifiesto_d4(A, M, congelado, congelado_sha):
    """RONDA 9 (REVISION_RONDA8 X3): [motivo] vacío si el manifiesto del lector de D4 (M, «EVALUACIÓN FINAL CONGELADA», ya
    comprobado por lector_d4.comprueba_congelado) es el DE ESTA ACTA, no uno cualquiera con la marca:
      · el tar de D4 es el del acta;
      · cada política construida está «congelada» con EXACTAMENTE sus artefactos del acta (B1: el params/A1.yaml de los
        guiones del acta), con el sha de la lista blanca;
      · cada fallida del acta está «fallida» con el MISMO veredicto (sha) que el acta; ninguna otra está fallida;
      · el acta (este sha) y el congelado del runtime (ese sha) están congelados en él (runtime o evaluación);
      · todo lo demás que congela es de la lista blanca del acta con su sha, o la receta de D4 (lector_d4.py,
        config_d4.json) con el sha del acta."""
    malos = []
    rr = lambda p: os.path.realpath(p)
    d4 = (A.get("muestra") or {}).get("d4") or {}
    if (M.get("d4") or {}).get("sha256_tar") != d4.get("tar_sha256"):
        malos.append("el manifiesto es del tar %s y el acta del %s" % (str((M.get("d4") or {}).get("sha256_tar"))[:16], str(d4.get("tar_sha256"))[:16]))
    b = {rr(r): s for r, s in blanca(A).items()}
    cond = M.get("condiciones") or {}; fa = fallidas(A)
    for p in ("B1", "C2", "C2.5", "C3"):
        x = cond.get(p) or {}
        if p in fa:
            if x.get("estado") != "fallida" or (x.get("escalera") or {}).get("sha256") != fa[p].get("sha256"):
                malos.append("%s es fallida en el acta (veredicto %s…) y el manifiesto la trae %s" % (
                    p, str(fa[p].get("sha256"))[:16], x.get("estado") if x.get("estado") != "fallida" else "con otro veredicto"))
            continue
        if p not in (A.get("politicas") or {}):
            malos.append("%s no está en el acta (ni construida ni fallida) y el manifiesto la trae %s" % (p, x.get("estado"))); continue
        if x.get("estado") != "congelada":
            malos.append("%s está construida en el acta y el manifiesto la trae %r" % (p, x.get("estado"))); continue
        esp = [ab(A, r) for r in (A.get("politicas") or {}).get(p) or []] or [os.path.join(ab(A, A.get("guiones")), "params", "A1.yaml")]
        esp = {rr(r): b.get(rr(r)) for r in esp}
        tiene = {rr(r): s for r, s in (x.get("ficheros") or {}).items()}
        if tiene != esp or None in esp.values():
            malos.append("%s: el manifiesto congela %s y el acta %s" % (p, sorted(os.path.basename(r) for r in tiene), sorted(os.path.basename(r) for r in esp)))
    resto = {}
    for k in ("runtime", "evaluacion"):
        resto.update({rr(r): s for r, s in ((M.get(k) or {}).get("ficheros") or {}).items()})
    if resto.get(rr(A["_ruta"])) != A["_sha"]:
        malos.append("el manifiesto no congela esta acta (%s, sha %s…)" % (A["_ruta"], A["_sha"][:16]))
    if resto.get(rr(congelado)) != congelado_sha:
        malos.append("el manifiesto no congela el congelado del runtime (%s, sha %s…)" % (congelado, str(congelado_sha)[:16]))
    rec = d4.get("receta_sha256") or {}
    for r, s in sorted(resto.items()):
        if r in (rr(A["_ruta"]), rr(congelado)):
            continue
        if os.path.basename(r) in ("lector_d4.py", "config_d4.json", "evalua_131.py") and rec.get(os.path.basename(r)) == s:
            continue
        if b.get(r) != s:
            malos.append("%s está en el manifiesto y no en la lista blanca del acta con ese sha" % r)
    return malos


def conjunto(A):
    """RONDA 7: el conjunto a contar, {trabajo: entrada}. Un acta sin él (la de la ronda 6) no vale.
    RONDA 8: o el que generó el lector de D4 (generado), comprobado."""
    if generado(A):
        return conjunto_generado(A)
    C = (A.get("muestra") or {}).get("conjunto")
    if not isinstance(C, list):
        raise Rechazo("el acta no trae muestra.conjunto (es de antes de la ronda 7): no se sabe qué se cuenta")
    out = {}
    for e in C:
        if e["trabajo"] in out:
            raise Rechazo("el trabajo %s está dos veces en el conjunto del acta" % e["trabajo"])
        out[e["trabajo"]] = e
    return out


def entrada(A, trabajo):
    e = conjunto(A).get(trabajo)
    if not e:
        raise Rechazo("el trabajo %s no está en el conjunto del acta" % trabajo)
    return e


def sello(A, cong_sha, trabajo):
    """RONDA 7 (R2): el sello de un trabajo = «congelado acta trabajo lote:línea lista»."""
    e = entrada(A, trabajo)
    return "%s %s %s %s:%d %s" % (cong_sha, A["_sha"], e["trial_id"], e["lote"], e["linea"], e["lista"])


def guardado_en_otro_banco(A, banco, trabajo, dest):
    """RONDA 7 (R1): los bancos del acta, distintos de `banco`, donde `trabajo` ya está guardado (guardados.txt de su destino)
    o ya tiene su .jsonl. Sólo se miran rutas con su nombre exacto: nada se lista."""
    out = []
    for b in A.get("bancos") or []:
        B = ab(A, b)
        if banco is not None and os.path.realpath(B) == os.path.realpath(banco):
            continue
        R = os.path.join(B, SUBDESTINO[dest]); g = os.path.join(R, "guardados.txt")
        en_g = os.path.exists(g) and any(l.split()[:1] == [trabajo] for l in open(g, errors="replace"))
        if en_g or os.path.exists(os.path.join(R, "corridas", trabajo + ".jsonl")):
            out.append("%s (%s)" % (os.path.basename(B), "guardados.txt" if en_g else ".jsonl sin guardar"))
    return out


def lote_en_acta(A, G, nombre, maquina=None):
    """Las líneas del lote, si el lote y cada lista están en el acta. Una LISTA es un nombre dentro de G/listas/ (sin «..»,
    sin «/» al principio). De los trabajos cerrados (sellado) no se abre la lista: el acta tiene que traer «d4».
    RONDA 7: cada línea tiene que ser la entrada del conjunto de ese trabajo (mismo lote, línea, lista, destino) y, si se
    da, el lote tiene que ser de esa máquina."""
    L = lotes_de(A).get(nombre)                                       # RONDA 8: o de los generados (GENERADO.json)
    if not L:
        raise Rechazo("el lote %s no está en el acta" % nombre)
    f = fichero_lote(A, G, nombre)
    if not _mismo(ab(A, L["fichero"]), f):
        raise Rechazo("el lote %s del acta es %s, no %s" % (nombre, L["fichero"], f))
    if generado(A):
        if not os.path.isfile(f) or sha(f) != L.get("sha256"):
            raise Rechazo("el lote generado %s no tiene el sha de GENERADO.json" % nombre)
    else:
        en_blanca(A, f, "lote")
    if maquina is not None and L.get("maquina") != maquina:
        raise Rechazo("el lote %s es de la máquina %s según el acta, no de %s" % (nombre, L.get("maquina"), maquina))
    C = conjunto(A); lin = []
    for i, t in lineas_de_lote(f):
        if len(t) != 4:
            raise Rechazo("lote %s: línea %r (tiene que ser NOMBRE CAND LISTA DEST)" % (nombre, " ".join(t)))
        e = C.get(t[0])
        if not e or (e["lote"], e["linea"], e["lista"], e["destino"], e["cand"]) != (nombre, i, t[2], t[3], t[1]):
            raise Rechazo("lote %s, línea %d (%s): no es la entrada del conjunto del acta (%s)" % (
                nombre, i, " ".join(t), None if not e else "%s:%s %s %s" % (e["lote"], e["linea"], e["lista"], e["destino"])))
        lista_en_acta(A, G, t[2], t[3])
        lin.append(t)
    return lin


def lista_en_acta(A, G, lista, dest):
    if lista.startswith("/") or ".." in lista.split("/") or "\\" in lista:
        raise Rechazo("lista %r: tiene que ser un nombre dentro de rv_guiones/listas/ (sin «..» ni ruta absoluta)" % lista)
    DL = dir_listas(A) if generado(A) else os.path.join(G, "listas")   # RONDA 8: las generadas, en GENERADO/listas
    r = os.path.join(DL, lista)
    if os.path.dirname(os.path.realpath(r)).rstrip("/") != os.path.realpath(DL).rstrip("/") and (dest != "sellado" or generado(A)):
        raise Rechazo("lista %s: resuelve fuera de %s" % (lista, DL))
    if dest == "sellado":
        if not (A.get("muestra") or {}).get("d4"):
            raise Rechazo("trabajo sellado con la lista %s y el acta no trae «d4» (tar, ancla y receta)" % lista)
        if generado(A):                                               # RONDA 8: la generada, con el sha de GENERADO.json
            conjunto_generado(A)
            return None
        return None                                                 # D4 no se abre: ni su sha
    return en_blanca(A, r, "lista")


def codigo(A):
    """RONDA 7 (R4): {raíz: {sha256, n}} de cada árbol de código, sacado de la LISTA BLANCA: el sha de las líneas
    «ruta relativa a la raíz ⇥ sha256» ordenadas de los ficheros de la lista blanca que caen dentro. Raíces: el runtime,
    rv_guiones (sin listas/ ni lotes/, que son la muestra y salen aparte), cada banco, y c25/, comun/ y llm/ al lado del
    runtime. Igual en cualquier máquina con los mismos ficheros."""
    rt = ab(A, A.get("rt")); raices = [("rt_runtime", rt), ("rv_guiones", ab(A, A.get("guiones")))]
    raices += [(os.path.basename(ab(A, b)), ab(A, b)) for b in A.get("bancos") or []]
    raices += [(x, os.path.normpath(os.path.join(rt, "..", x))) for x in ("c25", "comun", "llm")]
    b = blanca(A); out = {}
    for nom, R in raices:
        if not R:
            continue
        fuera = [os.path.join(R, x) + "/" for x in ("listas", "lotes")] if nom == "rv_guiones" else []   # la muestra va aparte
        lin = sorted("%s\t%s" % (os.path.relpath(f, R), s) for f, s in b.items() if f.startswith(R.rstrip("/") + "/")
                     and not any(f.startswith(x) for x in fuera))
        out[nom] = dict(sha256=hashlib.sha256("\n".join(lin).encode()).hexdigest(), n=len(lin))
    return out


def _envuelve(pre, palabras, ancho=118):
    out, l = [], pre
    for p in palabras:
        if len(l) + len(p) + 1 > ancho and l.strip():
            out.append(l); l = " " * len(pre)
        l += (" " if l.strip() else "") + p
    out.append(l)
    return out


def resumen(A):
    """El acta en texto llano, para que la lea Adrián (escribe_acta.py y entorno_acta.py muestra).
    RONDA 7 (R4): con el sha completo y el contenido del rango y de la configuración, el rango rehecho desde D2-A, el sha de
    cada árbol de código y los identificadores de las listas de cada lote."""
    out = []
    w = out.append
    w("ACTA %s · tipo %s%s" % (A.get("esquema"), A.get("tipo"), "   <<< ACTA DE PRUEBA: NO VALE PARA LA FASE 8 >>>" if A.get("tipo") != "evaluacion" else ""))
    w("  escrita %s en %s por %s (sha %s)" % (A.get("escrito"), A.get("maquina"), (A.get("escritor") or {}).get("fichero"),
                                              str((A.get("escritor") or {}).get("sha256"))[:16]))
    w("  nota: %s" % A.get("nota"))
    w("  runtime: %s · congelado en %s" % (A.get("rt"), os.path.join(A.get("rt") or "", "congelado.json")))
    w("  políticas: %s" % ", ".join("%s=%s" % (p, ",".join(v) or "—") for p, v in sorted((A.get("politicas") or {}).items())))
    for c, x in sorted(fallidas(A).items()):                         # RONDA 9: la condición fallida, con su veredicto
        w("  %s: FALLIDA, NO CONSTRUIDA (no se corre ni se cuenta): veredicto %s · ESCALERA %s (sha %s%s) · corrida real %s" % (
            c, x.get("veredicto"), x.get("escalera"), x.get("sha256"),
            " = el revisado" if x.get("sha256") == (FALLIDAS_REVISADAS.get(c) or {}).get("sha256") else " ≠ EL REVISADO",
            x.get("corrida_real")))
        w("      motivo de la escalera: %s" % x.get("motivo"))
        iv = invalidas_de_fallida(A, c)                               # RONDA 10 (M3)
        if iv:
            w("      no válidas: %s de %s (%s; llamadas %s · códigos de %s; %s) · %s" % (
                len(iv.get("invalidas") or []), iv.get("n"), ", ".join("%d %s" % (v, k) for k, v in (iv.get("por_codigo") or {}).items()),
                iv.get("invalidas"), iv.get("fuente"), "casan con el ESCALERA" if iv.get("casa") else "NO CASAN con el ESCALERA",
                iv.get("pregunta")))
    w("  configuración %s · rango %s (%s)" % (A.get("runtime_config"), A.get("rango"), A.get("rango_origen")))
    b = blanca(A); rc = b.get(ab(A, A.get("runtime_config"))); rg = b.get(ab(A, A.get("rango")))
    w("      configuración sha256 %s%s" % (rc, " · ES la revisada (fijada por valor en rt/acta.py)" if rc == CONFIG_EVAL_SHA
                                           else " · NO es la revisada %s…" % CONFIG_EVAL_SHA[:16]))
    try:
        cf = json.load(open(ab(A, A.get("runtime_config")))); w("      σpos máx %r m · σθ máx %r° · guarda_incertidumbre_aplica_a_B1 %r" % (
            cf.get("sigma_pos_max"), cf.get("sigma_yaw_max"), cf.get("guarda_incertidumbre_aplica_a_B1")))
        ve = config_efectiva(ab(A, A.get("runtime_config"))); se = sha_config_efectiva(ve)   # RONDA 8 (V1): TODOS los campos
        w("      valores efectivos (rt/config.valores; los que usa planta_ros.py), sha %s%s · con HOLGURA_ZONA=%s:" % (
            se, "" if se == A.get("config_efectiva_sha256") else " ≠ el del acta %s" % A.get("config_efectiva_sha256"),
            valores(A).get("HOLGURA_ZONA")))
        for k in sorted(ve):
            v = ve[k]; t = json.dumps(v, ensure_ascii=False)
            marca = "" if k not in CONFIG_EVAL_VALORES else ("  = fijado" if v == CONFIG_EVAL_VALORES[k] else "  ≠ FIJADO %r" % (CONFIG_EVAL_VALORES[k],))
            out.extend(_envuelve("        %s: " % k, (t + marca).split(" ")))
    except (OSError, ValueError, TypeError):
        w("      (la configuración no se lee)")
    w("      rango sha256 %s" % rg)
    try:
        w("      rango: %s" % json.dumps(json.load(open(ab(A, A.get("rango")))).get("rango"), ensure_ascii=False))
    except (OSError, ValueError, TypeError, AttributeError):
        w("      (el rango no se lee)")
    d2 = A.get("rango_d2a")
    if d2:
        w("      rehecho desde la vista D2-A %s (sha %s, n %s, %s): σpos %r · σθ %r · rango %s · casa con el acta: %s" % (
            d2.get("vista"), d2.get("vista_sha256"), d2.get("n"), d2.get("procedimiento"), d2.get("sigma_pos_max"),
            d2.get("sigma_yaw_max"), json.dumps(d2.get("rango")), d2.get("comprobado")))
    else:
        w("      SIN comprobar contra la vista D2-A (sólo vale en un acta de prueba)")
    w("  bancos: %s · guiones %s · mundo_b1 %s" % (", ".join(A.get("bancos") or []), A.get("guiones"), A.get("mundo_b1")))
    c = A.get("c25")
    if c:
        w("  C2.5: sha %s · umbral %r (%s) · rasgos %s · entrenado con %s registros (%s éxitos)" % (
            c.get("sha256"), c.get("umbral"), c.get("regla_umbral"), c.get("features_version"),
            (c.get("registros_entrenamiento") or {}).get("n"), (c.get("registros_entrenamiento") or {}).get("exitos")))
    M_ = A.get("modelo_externo")                                     # RONDA 24: el modelo externo de C2 y C3
    if M_ is not None:
        mb = comprueba_modelo_bloque(A)
        w("  MODELO EXTERNO de %s: %s · %s · %s por %s (%s) · configuración «%s», sha %s%s" % (
            " y ".join(M_.get("condiciones") or []), M_.get("nombre"), M_.get("modelo"), M_.get("proveedor"), M_.get("punto"), M_.get("region"),
            M_.get("configuracion"), M_.get("config_base_sha256"), "  = fijado (MODELO_EXTERNO_EVAL)" if not mb else "  ≠ FIJADO: " + "; ".join(mb)))
        for c_, t_ in sorted((M_.get("reglas") or {}).items()):
            out.extend(_envuelve("      %s:" % c_, str(t_).split(" ")))
        out.extend(_envuelve("      sin modelo externo: %s · antes:" % ", ".join(M_.get("sin_modelo_externo") or []), str(M_.get("anterior")).split(" ")))
        out.extend(_envuelve("      nota:", str(M_.get("nota")).split(" ")))
        for c_, m_ in sorted(modelo_de_corridas(A).items()):
            w("      %s: sus tandas %s" % (c_, "se hicieron con ese modelo y esa configuración" if not m_ else "NO: " + "; ".join(m_) + (
                "  (acta de prueba)" if A.get("tipo") != "evaluacion" else "")))
    elif A.get("corridas"):
        w("  MODELO EXTERNO: el acta no lo declara (escribe_acta anterior a la ronda 24)")
    if A.get("politicas_sustituidas") is not None:                    # RONDA 24: las de gpt-oss, historia
        ps = comprueba_politicas_sustituidas(A)
        w("  POLÍTICAS SUSTITUIDAS (se construyeron bien con otro modelo; historia, NO son condición)%s:" % (
            "" if not ps else " · NO CASAN: " + "; ".join(ps)))
        for x in A["politicas_sustituidas"] if isinstance(A["politicas_sustituidas"], list) else []:
            out.extend(_envuelve("      %s · %s · política %s ·" % (x.get("id"), x.get("modelo"), x.get("politica_sha256")),
                                 ("%s · construida %s · %s · la sustituye %s" % (x.get("regla"), x.get("construida"), x.get("motivo"),
                                                                                  x.get("sustituida_por"))).split(" ")))
    for c, x in sorted(historicas(A).items()):                       # RONDA 15: la fallida de la regla anterior, como registro
        w("  %s · REGISTRO HISTÓRICO (regla anterior; NO es condición): veredicto %s · ESCALERA %s (sha %s%s) · sustituida por %s" % (
            c, x.get("veredicto"), x.get("escalera"), x.get("sha256"),
            " = el revisado" if x.get("sha256") == (FALLIDAS_REVISADAS.get(c) or {}).get("sha256") else " ≠ EL REVISADO",
            (x.get("sustituida") or {}).get("por")))
        w("      motivo de aquella escalera: %s · regla anterior: %s" % (x.get("motivo"), (x.get("sustituida") or {}).get("regla_anterior")))
        w("      modelo de aquella corrida: %s" % (x.get("sustituida") or {}).get("modelo"))                       # RONDA 24
        w("      autorización de la regla nueva: %s" % (x.get("sustituida") or {}).get("autorizacion"))
        iv = invalidas_de_fallida(A, c)
        if iv:
            w("      no válidas entonces: %s de %s (%s; llamadas %s) · %s" % (
                len(iv.get("invalidas") or []), iv.get("n"), ", ".join("%d %s" % (v, k) for k, v in (iv.get("por_codigo") or {}).items()),
                iv.get("invalidas"), "casan con el ESCALERA" if iv.get("casa") else "NO CASAN con el ESCALERA"))
    for n_, x in sorted((A.get("documentos_c3") or {}).items()):      # RONDA 15
        w("  regla A de C3 · %s %s sha %s%s%s" % (n_, x.get("fichero"), x.get("sha256"),
                                                  "  = fijado (DOCUMENTOS_C3_REGLA_A)" if DOCUMENTOS_C3_REGLA_A.get(n_) == x.get("sha256") else "  ≠ FIJADO",
                                                  " · SÓLO HISTÓRICO (de la corrida de gpt-oss)" if n_ in DOCUMENTOS_C3_SOLO_HISTORICOS
                                                  else " · VIGENTE (define la regla A)"))                              # RONDA 24
    for n_, x in sorted((A.get("documentos_modelo") or {}).items()):  # RONDA 24
        w("  modelo externo y regla B · %s %s sha %s%s%s" % (
            n_, x.get("fichero"), x.get("sha256"),
            "  = fijado (DOCUMENTOS_MODELO_EVAL)" if DOCUMENTOS_MODELO_EVAL.get(n_) == x.get("sha256") else "  ≠ FIJADO",
            " · la escalera de %s (OK; señala su política del acta)" % ESCALERAS_MODELO[n_] if n_ in ESCALERAS_MODELO else ""))
    if A.get("llm_comun"):
        w("  llm_comun.py: %s (el que carga el runtime)%s" % (A["llm_comun"].get("sha256"),                              # RONDA 24
                                                              "  = fijado (LLM_COMUN_EVAL, la regla B de C2)" if A["llm_comun"].get("sha256") == LLM_COMUN_EVAL
                                                              else "  ≠ LLM_COMUN_EVAL %s…" % LLM_COMUN_EVAL[:16]))
    for c, x in sorted((A.get("llm_comun_validacion") or {}).items()):  # RONDA 15: DOS llm_comun
        w("  %s se validó con OTRO llm_comun: %s (%s) · equivalencia del código de %s demostrada (rt/procedencia.equivalencia_llm), sha %s" % (
            c, x.get("sha256"), x.get("fichero"), c, x.get("equivalencia_sha256")))
        w("      %s" % x.get("nota"))
    for p, c in sorted((A.get("corridas") or {}).items()):
        w("  %s: política %s (sha %s) · carpeta %s · árbol %s (%s ficheros) · consenso.json %s · recalculada desde las llamadas: %s · "
          "validada con llm_comun %s" % (
            p, c.get("politica"), str(c.get("politica_sha256")), c.get("carpeta"), str((c.get("arbol") or {}).get("sha256"))[:16],
            (c.get("arbol") or {}).get("n"), str(c.get("consenso_json_sha256"))[:16], (c.get("recalculo") or {}).get("igual"),
            str(c.get("llm_comun_sha256"))[:16]))
        pr = c.get("prep") or {}
        w("      preparación %s: %s%s" % (pr.get("carpeta"), ", ".join("%s %s" % (f, s[:16]) for f, s in sorted((pr.get("ficheros") or {}).items())),
                                          (" · CCM %s" % str((pr.get("ccm") or {}).get("sha256"))[:16]) if pr.get("ccm") else ""))
        for t in c.get("tandas") or []:
            w("      corrida %s: modo %s · autorización %s · config_base %s · %d configs por llamada · válidas %s · modelos %s" % (
                t.get("carpeta"), t.get("modo"), str(t.get("autorizacion_sha256"))[:16], str(t.get("config_base_sha256"))[:16],
                len(t.get("configs_por_llamada") or {}), t.get("validas"), t.get("modelos_devueltos")))
    mu = A.get("muestra") or {}
    C = mu.get("conjunto") or []
    if generado(A):                                                   # RONDA 8: lo genera el bucle con el lector de D4
        d4 = mu.get("d4") or {}
        w("  conjunto a contar: LO GENERA EL BUCLE con lector_d4.py listas desde el tar sellado (DENTRO del cerrojo y tras "
          "comprobar el congelado, RONDA 9): %s ensayos de D4 × %s = %s "
          "trabajos (diseño completo, cada ensayo en cada política construida una vez), en %s" % (
              d4.get("ensayos_esperados"), "/".join(d4.get("politicas") or []),
              (d4.get("ensayos_esperados") or 0) * len(d4.get("politicas") or []), d4.get("generado")))
    else:
        w("  conjunto a contar: %d ensayos (cada uno una vez) · %s" % (len(C), ", ".join("%s %d" % kv for kv in sorted(
            {x: sum(1 for e in C if e["politica"] == x) for x in {e["politica"] for e in C}}.items()))))
        dm = comprueba_diseno({e["trabajo"]: e for e in C}, sorted(A.get("politicas") or {}))
        w("      diseño (cada ensayo en cada política del acta una vez): %s" % ("completo" if not dm else "INCOMPLETO: " + "; ".join(dm)))
    for n, L in sorted((mu.get("lotes") or {}).items()):
        E = sorted((e for e in C if e["lote"] == n), key=lambda e: e["linea"])
        w("  lote %s (sha %s) · máquina %s: %d trabajos %s · %d listas abiertas con sha · trial_id del primero %s y del último %s" % (
            n, L.get("sha256"), L.get("maquina"), L.get("trabajos", 0), L.get("por_destino"), len(L.get("listas") or {}),
            E[0]["trial_id"] if E else None, E[-1]["trial_id"] if E else None))
        out.extend(_envuelve("      listas:", [e["lista"] for e in E]))
    if mu.get("d4"):
        w("  D4: tar %s · ancla %s · ensayos esperados %s · receta: %s" % (mu["d4"].get("tar_sha256"), mu["d4"].get("ancla_sha256"),
                                                                       mu["d4"].get("ensayos_esperados"), mu["d4"].get("receta")))
        for f, s in sorted((mu["d4"].get("receta_sha256") or {}).items()):
            w("      receta %s %s%s" % (f, s, "  = fijada (RECETA_EVAL)" if RECETA_EVAL.get(f) == s else "  ≠ FIJADA %s" % RECETA_EVAL.get(f)))
    E = A.get("etiquetado_d4")                                        # RONDA 11 (G2): la etiqueta de D4, entera
    if isinstance(E, dict):
        w("  etiqueta de D4 (RONDA 11; guiones y mapas en la lista blanca, ampliación declarada): guiones %s" % E.get("guiones"))
        for n_, s_ in sorted((E.get("guiones_sha256") or {}).items()):
            w("      guion %-18s %s%s" % (n_, s_, "  = fijado (GUIONES_D4_EVAL)" if GUIONES_D4_EVAL.get(n_) == s_ else "  ≠ GUIONES_D4_EVAL"))
        for maq, mm in sorted((E.get("mapas") or {}).items()):
            for k_ in ("MUNDO_B1", "MAPA_NAV"):
                x_ = (mm or {}).get(k_) or {}
                w("      %-8s %-8s %s %s · %s %s%s" % (maq, k_, x_.get("yaml"), x_.get("yaml_sha256"), x_.get("imagen"), x_.get("imagen_sha256"),
                                                 "  = fijado (MAPAS_D4_EVAL)" if {q: x_.get(q) for q in ("yaml_sha256", "imagen_sha256")} == MAPAS_D4_EVAL.get(k_) else "  ≠ MAPAS_D4_EVAL"))
        P_ = E.get("python") or {}
        w("      intérprete %s → %s · sha %s · Python %s · numpy %s · yaml %s · PIL %s%s" % (
            P_.get("ruta"), P_.get("real"), P_.get("sha256"), P_.get("python"), P_.get("numpy"), P_.get("yaml"), P_.get("PIL"),
            "  = fijado (INTERPRETE_D4_EVAL)" if {k_: P_.get(k_) for k_ in INTERPRETE_D4_EVAL} == INTERPRETE_D4_EVAL else "  ≠ INTERPRETE_D4_EVAL"))
    elif mu.get("d4"):
        w("  etiqueta de D4: NO está en el acta (RONDA 11: una evaluación la exige; sin ella el lector no etiqueta con el analizador real)")
    w("  entorno (env -i en corre_rt.sh; null = sin poner):")
    for k, v in sorted(valores(A).items()):
        w("      %s=%s" % (k, "(sin poner)" if v is None else v))
    En_ = A.get("entorno") or {}                                      # RONDA 12: el binario del PY_RT (lo exige el conductor del §13.1)
    w("  PY_RT %s → %s · sha del binario %s" % (valores(A).get("PY_RT"), En_.get("py_rt_real"),
                                                 En_.get("py_rt_sha256") or "(NO ESTÁ: el conductor del §13.1 no corre con esta acta)"))
    w("  ROS: %s" % ", ".join("%s %s" % (f, (s or "(no existe)")[:16]) for f, s in sorted(((A.get("entorno") or {}).get("ros") or {}).items())))
    w("  lista blanca: %d ficheros sueltos · %d carpetas enteras" % (len(A.get("ficheros") or {}), len(A.get("arboles") or {})))
    w("  código (un sha por árbol, de la lista blanca; compáralo con el de la ronda revisada):")
    for k, v in sorted((A.get("codigo") or {}).items()):
        w("      %-12s %s (%d ficheros)" % (k, v.get("sha256"), v.get("n")))
    out.extend(lineas_codigo_clave(A))                               # RONDA 10 (M4)
    pi, pm = procedimiento(A)                                         # RONDA 15 (G3, m4)
    w("  procedimiento: %s" % ("%s · sha %s (apúntese con el del acta)" % (pi["fichero"], pi["sha256"]) if not pm else "; ".join(pm)))
    out.extend(lineas_decisiones(A))                                 # RONDA 14
    out.extend(lineas_aclaraciones(A))                               # RONDA 15
    out.extend(lineas_posteriores(A))                                # RONDA 16
    out.extend(lineas_por_defecto(A))                                # RONDA 17
    return "\n".join(out)


def lineas_por_defecto(A, pre="  "):
    """RONDA 17: los valores por defecto del agente principal que Adrián dejó en pie, aparte de sus decisiones."""
    if A.get("por_defecto") is None:
        return []
    m = comprueba_por_defecto(A)
    if m:
        return ["%sPOR DEFECTO: el acta no los fija por valor (%s)" % (pre, "; ".join(m))]
    out = ["%sVALORES POR DEFECTO DEL AGENTE PRINCIPAL que Adrián dejó en pie (no los contestó en contra; NO son palabra de Adrián):" % pre]
    for d in A["por_defecto"]:
        out.extend(_envuelve("%s    (%s, de %s) %s: " % (pre, d["id"], d["de"], d["tema"]), d["texto"].split(" ")))
        out.extend(_envuelve("%s        en el código: " % pre, d["en_el_codigo"].split(" ")))
    return out


def lineas_posteriores(A, pre="  "):
    """RONDA 16: las decisiones posteriores que fija el acta (regla A, I174, lectura del §13.1), con quién decide cada una.
    RONDA 24: y las del cambio de modelo externo y la regla B de C2 (K1–K6 y RB)."""
    if A.get("decisiones_posteriores") is None:
        return []
    m = comprueba_posteriores(A)
    if m:
        return ["%sDECISIONES POSTERIORES: el acta no las fija por valor (%s)" % (pre, "; ".join(m))]
    out = ["%sDECISIONES POSTERIORES fijadas en el acta por valor (rt/acta.POSTERIORES_EVAL; texto de runtime/DECISIONES_LITERAL_ANCLA.md):" % pre]
    for d in A["decisiones_posteriores"]:
        out.extend(_envuelve("%s    (%s) %s · %s: " % (pre, d["id"], d["autor"], d["tema"]), d["texto"].split(" ")))
        out.extend(_envuelve("%s        en el código: " % pre, d["en_el_codigo"].split(" ")))
    return out


def lineas_aclaraciones(A, pre="  "):
    """RONDA 15: las aclaraciones del agente que fija el acta, aparte de las decisiones de Adrián."""
    if A.get("aclaraciones") is None:
        return []
    m = comprueba_aclaraciones(A)
    if m:
        return ["%sACLARACIONES: el acta no las fija por valor (%s)" % (pre, "; ".join(m))]
    out = ["%sACLARACIONES DEL AGENTE (por defecto; Adrián no las ha contestado en contra; NO son palabras de Adrián):" % pre]
    for d in A["aclaraciones"]:
        out.extend(_envuelve("%s    (%s, de la decisión %s) %s · %s: " % (pre, d["id"], d["de"], d["autor"], d["tema"]), d["texto"].split(" ")))
        out.extend(_envuelve("%s        en el código: " % pre, d["en_el_codigo"].split(" ")))
    return out


def lineas_decisiones(A, pre="  "):
    """RONDA 14: las decisiones de Adrián que fija el acta, una a una, para el resumen y el informe."""
    m = comprueba_decisiones(A)
    if m:
        return ["%sDECISIONES: el acta no las fija por valor (%s)" % (pre, "; ".join(m))]
    out = ["%sDECISIONES fijadas en el acta por valor (rt/acta.DECISIONES_EVAL; comprobadas en rt/acta.lee):" % pre]
    for d in A["decisiones"]:
        out.extend(_envuelve("%s    (%s) %s · %s · %s: " % (pre, d["id"], d["fecha"], d["autor"], d["tema"]), d["texto"].split(" ")))
        out.extend(_envuelve("%s        en el código: " % pre, d["en_el_codigo"].split(" ")))
    return out
