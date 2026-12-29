#!/usr/bin/env python3
"""Ronda 3 · las entradas de personas y los parámetros fijados, como datos · 3-dic-2026.

De dónde sale cada cosa:
  · ENTRADAS_PERSONAS.md (sha256 139738bf…, aprobado por Adrián): v1 (A), qué variables tiene cada clase (B),
    capacidades (C), la calibración de la TurtleBot (D), θ y la atribución (E);
  · ENTRADAS_ENMIENDA_DOMINIO.md (aprobada por Adrián el 3-dic): el dominio del objetivo de «Target», en
    comun/dominio_objetivo.json;
  · maquinaria/CONTRATO_INTERFACES.md: nombres, dominios, el paso de la rejilla y el margen de la puerta (§5), el mínimo de
    D2-B (§10) y la escalera del consenso (§9);
  · las decisiones de la coordinación del 3-dic-2026 tras la revisión del código (ARREGLOS_REVISION_CODIGO.md): los
    sentidos de los umbrales (M4), el margen frente a TOL_COLOCA (L3), el paquete de la TurtleBot v2 y el ancla del
    preregistro.

Este fichero no importa nada de comun/: sólo guarda datos. Las demás piezas los leen de aquí, para que ningún número
esté copiado en dos sitios. No lleva ningún número de un cuerpo salvo los de la TurtleBot, que son de su calibración (D),
y la tolerancia de colocación del runtime del G1 (TOL_COLOCA_G1), que se comprueba contra la del bucle.
"""
from fractions import Fraction

FUENTE_ENTRADAS = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/ENTRADAS_PERSONAS.md"
SHA_ENTRADAS = "139738bff0545554479d7258fabc37ca3ac4b4e0579853ba5c9d595cec023d5b"

# ------------------------------------------------------------------ nombres (contrato §1; eventos/LEEME_EVENTOS.md)
LECTURAS = ("d", "l", "theta_deg", "laser_min_m")
CANALES = ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")
VARIABLES = LECTURAS + CANALES

VALORES_Z = ("yes", "no", "na")          # el dominio de todo meta-parámetro (contrato §1 y §2)
PUESTO_POR = ("people", "model")
PARTICIPANTES = ("navigation",)          # contrato §2 y §5: el único participante
MODOS = ("act",)                         # contrato §2 y §5: el único modo
ROL_CRUCE = "crossing"                   # el rol de v1; el runtime lo lleva a Cross (contrato §5)
CLASES = ("TB", "S1", "S3")

# ------------------------------------------------------------------ A. liberación v1 (personas)
# El texto en inglés es el de ENTRADAS A, porque entra en los mensajes al modelo. Las reglas sólo usan Z.
LIBERACION_V1 = {
    "version": "v1",
    "meta_parametros": [
        {"nombre": "speed_controlled",
         "significado": "The body moves at a speed it can control while crossing. Each class grounds it through its "
                        "calibration, from its speed channel.",
         "dominio": ["yes", "no", "na"], "puesto_por": "people"},
        {"nombre": "clearance_sufficient",
         "significado": "The body's edges keep a safe distance from the door and the walls. Each class grounds it "
                        "through its calibration, from its clearance channels.",
         "dominio": ["yes", "no", "na"], "puesto_por": "people"},
    ],
    "roles": [
        {"nombre": "crossing",
         "significado": "Composite role: speed control and clearance control.",
         "aplicable_si": {"all": [{"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]}]},
         "completo_si": None},
    ],
    "relaciones": [],
    "envolventes": [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}],
}

# ------------------------------------------------------------------ B. qué variables tiene cada clase
# Una variable que no está aquí es «null en su declaración» y una calibración de esa clase no la puede usar.
#   TB: velocidad lineal de la odometría y rango mínimo del láser; sin pose, sin holguras por lado, sin covarianza y
#       sin velocidad angular (LEEME_EVENTOS, «Lo que no se pudo»).
#   S1: todo.
#   S3: todo menos el láser («No laser reading at decision time»). La velocidad angular se queda: el formato de
#       eventos la trae (0, el robot parte parado) aunque ENTRADAS B sólo nombre la lineal.
VARIABLES_CLASE = {
    "TB": ("laser_min_m", "v_lineal"),
    "S1": VARIABLES,
    "S3": ("d", "l", "theta_deg", "v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m",
           "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"),
}

# ------------------------------------------------------------------ (a) de la calibración: canales de los hechos de personas
# Un hecho de PERSONAS se ancla sólo con sus canales declarados (ENTRADAS A: «from its speed channel», «from its clearance
# channels»; ENTRADAS B: los canales de cada clase; la holgura de la TurtleBot es su rango mínimo de láser). Así la pose
# no entra en ellos POR NOMBRE (ni d, ni l, ni theta_deg) ni por una forma no monótona (M4: sólo umbrales de un canal en su
# sentido; los canales con signo, sólo en magnitud). Pero NO es cierto que no lleven nada de la pose: las holguras de cada lado
# y el láser dependen de la pose lateral, y un umbral monótono sobre ellos la deja entrar de forma monótona (lo dicen la
# recomprobación del 3-dic y el preregistro; el R0 lo mide). El hecho que añade el modelo puede usar cualquier lectura
# registrada de la clase. Un hecho de personas que no esté aquí no se puede anclar (canal_no_declarado). Orden de la
# coordinación, 3-dic-2026.
CANALES_DECLARADOS = {
    "speed_controlled": ("v_lineal", "v_angular"),
    "clearance_sufficient": ("holgura_izq_m", "holgura_der_m", "laser_min_m"),
}
# La «validez» de una calibración sólo puede usar canales y su fiabilidad, NUNCA la pose (d, l, theta_deg): por el
# Teorema 3(iii), una condición de validez se libera como distinción, y una validez sobre la pose metería una distinción
# por la pose sin declararla como hecho (validez_con_pose). Orden de la coordinación, 3-dic-2026.
VARIABLES_VALIDEZ = ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "laser_min_m",
                     "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")
# M4 (revisión del código; decisión 14 de la coordinación, 3-dic-2026): los hechos de PERSONAS y la validez sólo admiten
# UMBRALES DE UN SOLO CANAL EN SU SENTIDO: un «cmp», o varios dentro de un «all»; sin lin, box, any, not ni diferencias
# entre canales. El sentido de cada canal es el de lo que significa: holgura y láser, «≥ t» (más es mejor, o más fiable);
# velocidad, «≤ u» (menos es más controlada); covarianza, «≤ u» (menos es más fiable). Además, el «no_si» de un hecho de
# personas es null: dentro de validez, lo que no es «yes» es «no». La validez puede ser también {"const": true}. El hecho
# que añade el modelo puede usar cualquier COND_LECT sobre las lecturas de su clase.
SENTIDO = {"holgura_izq_m": (">=", ">"), "holgura_der_m": (">=", ">"), "laser_min_m": (">=", ">"),
           "v_lineal": ("<=", "<"), "v_angular": ("<=", "<"),
           "cov_xx": ("<=", "<"), "cov_xy": ("<=", "<"), "cov_yy": ("<=", "<"), "cov_yawyaw": ("<=", "<")}
# CANALES CON SIGNO (coordinación, 3-dic-2026 por la tarde; cierra un hueco de M4): v_angular y cov_xy pueden ser negativos. Un
# umbral de un solo lado («v_angular ≤ c») deja girar a un lado y no al otro: una pista de la pose dentro de un hecho de
# personas (en S1, con él, la mejor precisión de v1 con auditoría subía de 0,7952 a 0,8137). Así que, en un hecho de personas
# y en la validez, un canal con signo va SÓLO EN MAGNITUD: dos umbrales en el mismo «all», {X <= c} y {X >= -c} (o {X < c} y
# {X > -c}), con el mismo c > 0. De un solo lado, con dos c distintos o con c ≤ 0, se rechaza con «signo_de_un_lado».
CON_SIGNO = ("v_angular", "cov_xy")
MAGNITUD = {"<=": ">=", "<": ">"}                   # el lado de arriba → el de abajo, con el mismo c

# ------------------------------------------------------------------ C. capacidades (de aquí sale A_K; nunca se ensancha)
# Por tipo de rol: «prepararse» (moverse a una pose pedida en el marco de la puerta) y «cruzar». Un rol de prepararse
# es el que tiene completo_si y precede a otro (contrato §5); el de cruzar es `crossing`.
CAPACIDADES = {
    "S1": {"prepararse": {"navigation": ("act",)}, "cruzar": {"navigation": ("act",)}},
    "S3": {"prepararse": {"navigation": ("act",)}, "cruzar": {"navigation": ("act",)}},
    "TB": {"cruzar": {"navigation": ("act",)}},          # la TurtleBot no se prepara
}

# ------------------------------------------------------------------ D. calibración de la TurtleBot (personas; c1_waffle.py)
# Lo que se añada después vale «yes» por declaración en la TurtleBot, que cruza sin prepararse (acuerdo.calibracion_tb).
UMBRALES_TB = {
    "clearance_sufficient": {"var": "laser_min_m", "op": ">=", "value": 0.22},   # radio del robot
    "speed_controlled": {"var": "v_lineal", "op": "<=", "value": 0.20},          # m/s
}
A_TB = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]

# ------------------------------------------------------------------ E. admisión
THETA = Fraction(85, 100)      # nuestro, para que Renxi lo confirme (PLAN v3 §B); se congela antes de la primera llamada
# Enmienda A7 §1 y D18 (6-dic, 18:59; decidido por Adrián): el LISTÓN DE ENTRENAMIENTO de S1d, 0,90, sólo DENTRO DE LA
# MUESTRA (la herramienta y la comprobación de la respuesta final sobre los 318 eventos de S1). Es otra constante a propósito:
# desde la A4 (D15) lo de dentro de la muestra es entrenamiento, y con un ajuste a 0,85 justos D2-B pasaría por azar sólo la
# mitad de las veces (revision/S1_liston_entrenamiento_y_D2B.txt). La ADMISIÓN sigue en θ = THETA = 0,85: D2-B (20 de 90), la
# de S3 y el preregistro. S1, S1b y S1c se quedan con θ dentro de la muestra, lo que tenían.
LISTON_ENTRENAMIENTO_S1 = Fraction(90, 100)
RHO = 1 - THETA                # ρ = 1 − θ; con fracciones, para que «< ρ» no dependa de la coma flotante
N_ENSAYOS = 24

# ------------------------------------------------------------------ del contrato
# §5: el paso de la rejilla de la clase (d en m, l en m, θ en grados). Es el de la rejilla de diseño de D2 (la del Summit);
# el G1 no declara uno propio (ENTRADAS B no lo trae), así que S3 lleva el de S1, y se dice.
PASOS_REJILLA = {
    "S1": {"d": 0.02, "l": 0.01, "theta_deg": 1.0},
    "S3": {"d": 0.02, "l": 0.01, "theta_deg": 1.0},
}
# L3 y decisión 15 (coordinación, 3-dic-2026): el MARGEN de χ en la puerta (contrato §5) no puede ser menor que la tolerancia
# de colocación del runtime: si lo fuera, el robot podría quedar, al colocarlo en el objetivo, fuera de la zona que la puerta
# comprobó. TOL_COLOCA del bucle (fase13c_g1sim.py) es 0,02 m de error de posición y 2° de giro; el margen de cada eje es el
# mayor entre el paso de la rejilla y esa tolerancia: d 0,02 m, l 0,02 m, θ 2°. El bucle comprueba al arrancar que su
# TOL_COLOCA es TOL_COLOCA_G1 y que el margen no es menor.
TOL_COLOCA_G1 = (0.02, 2.0)                  # (m, grados) = fase13c_g1sim.TOL_COLOCA
MARGEN_PUERTA = {c: {"d": max(p["d"], TOL_COLOCA_G1[0]), "l": max(p["l"], TOL_COLOCA_G1[0]),
                     "theta_deg": max(p["theta_deg"], TOL_COLOCA_G1[1])} for c, p in PASOS_REJILLA.items()}
# §10: D2-B se usa una vez y exige al menos 20 eventos permitidos (de sus 90). La comprobación dentro de la muestra de S1
# (decisión 4) usó el mismo mínimo, 20, en S1 y S1b; desde la enmienda A5, en S1c, 71 (abajo).
MIN_PERMITIDOS_D2B = 20
# Enmienda A5 §1 y D16 (6-dic, 16:07; congelada antes de cualquier llamada de S1c): el mínimo de permitidos ESCALA CON EL
# CONJUNTO, 20 por cada 90 eventos. Sale de la regla de §10 por proporción, no de los datos:
#   · dentro de la muestra de S1, en los 318 eventos de extracción: ⌈20 × 318 / 90⌉ = 71, en la herramienta y en la puerta;
#   · en D2-B, 20 de 90, sin cambio (MIN_PERMITIDOS_D2B).
# S1 y S1b no se tocan: se quedan con la regla de entonces, 20 (MIN_PERMITIDOS_S1_ANTES_A5).
PERMITIDOS_POR_EVENTOS = (20, 90)
N_EVENTOS_S1 = 318
MIN_PERMITIDOS_S1 = 71
MIN_PERMITIDOS_S1_ANTES_A5 = MIN_PERMITIDOS_D2B
assert MIN_PERMITIDOS_S1 == -(-PERMITIDOS_POR_EVENTOS[0] * N_EVENTOS_S1 // PERMITIDOS_POR_EVENTOS[1])     # ⌈6360 / 90⌉
assert MIN_PERMITIDOS_D2B == -(-PERMITIDOS_POR_EVENTOS[0] * 90 // PERMITIDOS_POR_EVENTOS[1])
# §9: E0 = 4 de 5; E1 = 8 de 10
CONSENSO_E0 = (4, 5)
CONSENSO_E1 = (8, 10)
# §9, DECISIÓN NUESTRA (coordinación, 3-dic-2026): la partición del consenso pasa si al menos el 90 % de los eventos de
# la clase tienen mayoría k de n en su vector de Z (4 de 5 en E0, 8 de 10 en E1). La estructura sigue siendo k de n,
# estricto. Antes se pedía mayoría en TODOS los eventos, y un solo evento de frontera tumbaba el consenso.
FRACCION_CON_MAYORIA = Fraction(9, 10)
# §11, DECISIÓN NUESTRA (coordinación, 3-dic-2026): la prueba de conflicto agrupa por TODOS los canales declarados de los
# hechos de personas (CANALES_DECLARADOS), cada uno con su tolerancia, fijada antes de correrla:
#   holguras y láser, 0,01 m (el paso lateral de la rejilla de la clase); v_lineal, 0,01 m/s; v_angular, 0,01 rad/s.
TOLERANCIA_CONFLICTO = {"v_lineal": 0.01, "v_angular": 0.01, "holgura_izq_m": 0.01, "holgura_der_m": 0.01,
                        "laser_min_m": 0.01}

# ------------------------------------------------------------------ los paquetes de eventos que lee la maquinaria
# Los de S1 y S3, con las huellas del MANIFIESTO_EVENTOS. El de la TurtleBot es eventos_TB_v2.jsonl (coordinación, 3-dic-2026,
# 15:51): el mismo paquete con el evento 2 (cancelado por el guion del viaje a los 180 s) como NO atribuible, por la regla
# escrita de atribución (comun/atribucion.py; condición 4 de Renxi del 3-dic, 15:45). No está en MANIFIESTO_EVENTOS.txt
# (esa carpeta es de sólo lectura y no se toca): se fija aquí por su huella. eventos_TB.jsonl ya no lo lee nadie.
EVENTOS = {
    "S1": ("eventos_S1.jsonl", "fd5bdfd336b3cd8ae1fafe2a5f6a61bfc60f4871889eaff39e1a98b6c8b0305b"),
    "S3": ("eventos_S3.jsonl", "42788c6d12a22c7fbde9bb15c66a2ee760a1c1e7171197ec95572ed56a8650e7"),
    "TB": ("eventos_TB_v2.jsonl", "592b62b74f4d1f10834ed35b9ca469196274f1721cf0c48bdb50ac2fafd03f31"),
}
EVENTOS_TB_SUSTITUIDO = ("eventos_TB.jsonl", "55a53deb9e989072af007e51137b071f3c4a5f77163dc7239e154ff9e845990c")

# ------------------------------------------------------------------ el ancla del preregistro (decisión 16)
# lanza_tanda_c3.py, relevo_mac.py y fase13c_g1sim.py se niegan a correr DE VERDAD si el preregistro no existe, no está en
# sólo lectura o su sha256 no es PREREGISTRO_SHA. None = no congelado: en real se niegan siempre. En seco no se exige. Lo
# congela quien coordina (escribe el fichero, lo pone en sólo lectura y fija aquí su sha); esta maquinaria no lo escribe.
# CONGELADO por la coordinación el 6-dic-2026 (R3/PREREGISTRO_RONDA3.md, en sólo lectura; la copia del despliegue, igual).
PREREGISTRO_NOMBRE = "PREREGISTRO_RONDA3.md"          # en la carpeta de la ronda (R3/) y, para el bucle, en su despliegue
PREREGISTRO_SHA = "e4db30b284edd8dcddb0deb5e1351ed801f47862799c4d6b30255e49cd8cabcb"

# ------------------------------------------------------------------ S1b: el segundo intento de S1 (enmiendas A1, A2 y A3, 6-dic)
# La A1 abre un segundo intento de S1, «S1b», tras el primero (S1 E0: 0 de 5 válidas, todas por desacuerdo_s1), con una
# instrucción de Renxi en el mensaje; la A2 sustituyó esa instrucción y la A3 sustituye la de las dos, con su texto literal, en
# el mismo sitio («Your task», antes de «Then give the calibration of class S1»). Nada más cambia: ni θ ni nada del §2, ni
# ningún resultado del primer intento. En real, S1b exige las TRES enmiendas en sólo lectura y con su sha256
# (relevo/mantle_r3.comprueba_enmiendas_s1b); el preregistro v1 sigue anclado como está. INSTRUCCION_S1B es la cita de la A3,
# tal cual (construye.py comprueba que la A3, por su huella, la trae literal; el escáner, que no nombra lecturas ni posiciones).
ENMIENDAS_S1B = (("PREREGISTRO_RONDA3_ENMIENDA_A1.md", "580daace7139f3b71d5cdb3843bbef6c4fe4a37fb056725824f8016fce7e434b"),
                 ("PREREGISTRO_RONDA3_ENMIENDA_A2.md", "ebd0610f461872b75d3def41788007ac96d4429b5000946336b89d20b3f700f8"),
                 ("PREREGISTRO_RONDA3_ENMIENDA_A3.md", "d39cff4a862fd91c67434752053e3f4ff64b951f706c0948974496d318ca16c7"))
INSTRUCCION_S1B = ('The goal is to find a common factor, shared by the crossings that work, under which crossing works. Be '
                   'conservative in how you ground it from the data: let the meta-parameter that you add be "yes" only for the '
                   'states from which crossing works reliably in the recorded events. This caution is about reading the data, '
                   'not about the task: the robot can bring itself into the states that its capabilities allow, so a narrow '
                   '"yes" region does not limit what it can do. An event that is left out, because a role that comes before '
                   'crossing is not complete there, counts neither for nor against the calibration.')

# ------------------------------------------------------------------ S1c: la herramienta de evaluación (enmienda A4, 6-dic)
# Tras S1 E0 y S1b E0 (0 de 5 cada uno), un tercer intento, «S1c»: cada respuesta es un EPISODIO en el que el modelo puede probar
# candidatos con una herramienta que aplica las comprobaciones de la puerta (comun/herramienta_s1.py) antes de dar su respuesta
# final. Como mucho 8 evaluaciones y, después, una vez más para pedir la final: 9 llamadas por episodio, 45 por tanda. El
# mensaje es el de S1b (con la instrucción de la A3) más la descripción de la herramienta. En real exige el preregistro v1 y
# las enmiendas A1–A4. D15: con la herramienta, pasar la comprobación dentro de S1 es entrenamiento, no evidencia.
ENMIENDA_A4 = ("PREREGISTRO_RONDA3_ENMIENDA_A4.md", "f984cb12dbb1f5c90c84ce30ae90523c893dcfb07ea4ec8bed361d61dad77bb4")
ENMIENDA_A5 = ("PREREGISTRO_RONDA3_ENMIENDA_A5.md", "9b122ef0e2fa2ebbcf00b2d65042797b933e0c4d8b55ace5f59bd50380a6cc06")
ENMIENDAS_S1C = ENMIENDAS_S1B + (ENMIENDA_A4, ENMIENDA_A5)      # S1c exige A1–A5 (la A5: el mínimo de 71 y los límites)
# Enmienda A6 (6-dic, 17:53; D17): S1c E0 no vale (la herramienta rechazaba con «esquema» todo candidato con claves de más) y
# se repite UNA vez, con la herramienta arreglada, como «S1d». S1d exige A1–A6.
ENMIENDA_A6 = ("PREREGISTRO_RONDA3_ENMIENDA_A6.md", "12c9b94182d0e881e171cd5b97112a64b19e8f8f8e332fc934fc95402a46d041")
# Enmienda A7 (6-dic, 18:59): en S1d, el listón de entrenamiento de 0,90 (LISTON_ENTRENAMIENTO_S1, D18) y UNA respuesta
# congelada por una regla fijada antes en vez del voto de 4 de 5 (consenso.escalera_una_s1, D19). S1d exige A1–A7.
ENMIENDA_A7 = ("PREREGISTRO_RONDA3_ENMIENDA_A7.md", "6b00ef0df0ec19faf23f921b298db5f1b0e6d9cb4bf921e2524463b4bb34a9d8")
ENMIENDAS_S1D = ENMIENDAS_S1C + (ENMIENDA_A6, ENMIENDA_A7)
# Enmiendas A8 y A9 (7-dic, 10:37 y 10:41; la corrección de Renxi: el paso S1 examina la ESTABILIDAD del rol, no la
# cobertura de los eventos). En S1e, dentro de la muestra, pasa si, entre los eventos que la calibración deja cruzar,
# NINGUNO es un fallo (ningún falso positivo) y son al menos MIN_PERMITIDOS_S1E (A9 §1; D25: 22 es el menor número de eventos
# sin fallo cuya cota inferior de Wilson al 95 % llega a θ = 0,85: 21 de 21 da 0,845 y 22 de 22, 0,851; no lo eligió nadie).
# Sin el mínimo de 71, sin el listón de 0,90 y sin auditoría: los eventos fuera o detenidos no cuentan (un falso negativo no
# se penaliza). Con enteros (admision.pasa_estabilidad). La regla de Wilson de la A8 la sustituye la A9. S1e exige A1–A9.
ENMIENDA_A8 = ("PREREGISTRO_RONDA3_ENMIENDA_A8.md", "f71a1731a5a4f669fea048d59e5210916401b89071d19d92c14a250d69314191")
ENMIENDA_A9 = ("PREREGISTRO_RONDA3_ENMIENDA_A9.md", "f306b1979180784348d3604ccc60d65fe778c1b6fb35c8c02a738d794facc065")
# Enmienda A10 (7-dic, 10:44; D27; Renxi: «cognition vs optimisation»): en S1e se usa la PRIMERA respuesta que pasa todas las
# comprobaciones, en el orden de las llamadas; las demás que pasan se guardan en ese orden; ninguna comparación entre las
# válidas decide nada (se informa, como descripción). S1e exige A1–A10.
ENMIENDA_A10 = ("PREREGISTRO_RONDA3_ENMIENDA_A10.md", "43ba9f8fe595c8ee66c263fdf704bab53420b13835506008f5ee3c1c6765244e")
# Enmienda A11 (7-dic, 11:12; tras la revisión en contra de S1e): la estabilidad es la del rol que añade el modelo (la zona:
# los eventos donde todo lo añadido vale «yes»; ningún fallo en la zona; todo permitido, en la zona; al menos 22), un error
# del modelo nunca para la tanda, el lector tolerante y D2-B cerrado en toda la ronda. S1e exige A1–A11.
ENMIENDA_A11 = ("PREREGISTRO_RONDA3_ENMIENDA_A11.md", "5a9b65d2997c1a0213f4b73463e531f2f7059b75b88236cc9a20ee0adcf71762")
# Enmienda A12 (7-dic, 11:39; tras la segunda pasada de la revisión): de ella quedan el §2 (toda entrada del modelo con
# código) y el §3 (el lector tolerante SÓLO en S1e). Su §1 y su §4 los retira la A13 (D32) antes de ninguna llamada.
ENMIENDA_A12 = ("PREREGISTRO_RONDA3_ENMIENDA_A12.md", "bf50f01e6d177f1feb3dff4fe4762893e1202f80b4e1f5b01b0b395b02a5a0e1")
# Enmienda A13 (7-dic, 12:08): la regla de la A11 §1 con tres añadidos que no nombran la distinción: exactamente un
# meta-parámetro añadido; su calibración no usa las variables de las que se anclan los hechos de personas
# (VARIABLES_DE_PERSONAS); la zona, los eventos que cumplen su yes_si, diga lo que diga la validez; y la NECESIDAD: con el
# meta-parámetro añadido «yes» en todos los eventos, algún fallo tendría que dejarse cruzar (si no, se rechaza). S1e exige
# A1–A13.
ENMIENDA_A13 = ("PREREGISTRO_RONDA3_ENMIENDA_A13.md", "156b14ea29aa7dc07f4255ee831b14acc27ecbcf46ecd623376a822d904a10fe")
# Enmienda A14 (7-dic, 12:29; tras la tercera pasada de la revisión, G3): la condición del meta-parámetro añadido describe UNA
# región: su yes_si es un «cmp», un «lin» o un «box», o varios de ellos dentro de un solo «all» (sin «any», sin «not», sin
# «all» anidados); su no_si es nulo (CONDICIONES_DE_REGION). S1e exige A1–A14.
ENMIENDA_A14 = ("PREREGISTRO_RONDA3_ENMIENDA_A14.md", "b46e2de517c6b82b7b9cf4d967b489b61cb78cea26a1ddcba9de4ec6cb87c4ed")
# Enmienda A15 (7-dic, 15:51; tras S1e E0; el número de Renxi): la zona del meta-parámetro añadido tiene al menos 16 eventos
# y ningún fallo; todo permitido está en la zona y hay al menos uno; el mínimo de 22 PERMITIDOS de la A9 desaparece. Las cinco
# respuestas de S1e E0 se vuelven a comprobar por código, sin llamar al modelo. S1e (y su revalidación) exige A1–A15.
ENMIENDA_A15 = ("PREREGISTRO_RONDA3_ENMIENDA_A15.md", "791ad55cd5585f27b460de5217ad087cd38dc6a5cb8b7cb2b440074ac80f0b15")
ENMIENDAS_S1E = ENMIENDAS_S1D + (ENMIENDA_A8, ENMIENDA_A9, ENMIENDA_A10, ENMIENDA_A11, ENMIENDA_A12, ENMIENDA_A13,
                                 ENMIENDA_A14, ENMIENDA_A15)
# Enmiendas A16 (7-dic, 15:57: el paso S3; la tanda de calibración del G1 usa la primera respuesta que pasa, con la zona del
# meta-parámetro añadido sin fallos y con al menos un éxito seguro; c_G1 se admite con al menos 16 cruces de C3 en los 24
# ensayos y ningún fallo entre ellos) y A17 (7-dic, 16:02: el tope de gasto, 110 $). La tanda S3 exige A1–A17.
ENMIENDA_A16 = ("PREREGISTRO_RONDA3_ENMIENDA_A16.md", "6746b175addfae223e533dc46d2b2ae7b23e783a47dba0a13a6d6b6fc27d1b12")
ENMIENDA_A17 = ("PREREGISTRO_RONDA3_ENMIENDA_A17.md", "6d86ee37f0c53d69fbdf303135655e140ea4221b81f6972052c1436939de1aa3")
# Enmienda A18 (7-dic, 21:44): sólo declara (D43–D45); no cambia ninguna regla ni ningún mensaje. La tanda S3 exige A1–A18.
ENMIENDA_A18 = ("PREREGISTRO_RONDA3_ENMIENDA_A18.md", "15af1246c2710663209a5b52a8a251420ba57a5fcd885e1e60cea8cbe5d5d3dd")
ENMIENDAS_S3 = ENMIENDAS_S1E + (ENMIENDA_A16, ENMIENDA_A17, ENMIENDA_A18)
# Enmienda A19 (7-dic, 23:10): un ensayo cortado por la muerte del bucle se puntúa por el §5, nunca se repite en silencio;
# el análisis exige la comprobación de las repeticiones; un solo bucle a la vez; una cifra más (no decide); los rechazos del
# relevo sin texto del modelo. La prueba por episodio (el relevo, al autorizar y al lanzar) exige A1–A19.
ENMIENDA_A19 = ("PREREGISTRO_RONDA3_ENMIENDA_A19.md", "64a85639a091c372b23b0e6070fc7e34ca73fbc71770f721ab0224c86a91cdf7")
# Enmienda A20 (7-dic, 23:52): afina la A19 §1: un cruce terminado se puntúa por su registro; un ensayo que un motivo del §5
# (I3 o I4) ya había parado conserva ese motivo; el informe cuenta los cortados; un ensayo en seco exige su propia carpeta del
# relevo. La prueba por episodio (el relevo, al autorizar y al lanzar) exige A1–A20.
ENMIENDA_A20 = ("PREREGISTRO_RONDA3_ENMIENDA_A20.md", "553899df2a9b53080c66e9ddc4490f6f76436c2f43881726a501ff7da11e160c")
ENMIENDAS_PRUEBA = ENMIENDAS_S3 + (ENMIENDA_A19, ENMIENDA_A20)
# Enmienda A21 (8-dic, 12:01; Renxi: la puerta calculada con el error de localización): un intento nuevo del paso S1, «S1f»,
# con la estabilidad de la A15 §1 sustituida: ninguna falsa positiva en la región, al menos 12 eventos en ella, y un MARGEN
# exacto: ningún fallo grabado entra en el «yes_si» del meta-parámetro añadido con un mismo movimiento de sus lecturas con
# error medido de hasta 2 errores (comun/margen.py). El error, al modelo como dato. S1f exige A1–A21 y el fichero del error.
ENMIENDA_A21 = ("PREREGISTRO_RONDA3_ENMIENDA_A21.md", "7336d455bd89f9656edb180e1af559b85da268e1ec30173b6ca6261e0c4abe01")
# LAS ENMIENDAS VIGENTES, UNA SOLA LISTA (revisión del código de S1f, L2): todo lo que se lance desde ahora (S1f, «S3b» y
# la prueba por episodio, en el relevo al autorizar y al lanzar) exige TODAS. Una enmienda nueva se añade aquí y nada más.
# Enmienda A22 (8-dic, 14:01): la región de S1f con al menos 16 eventos (Renxi, 7-dic; Adrián, 8-dic), UNA región convexa,
# como mucho 16 condiciones en el «yes_si» añadido, el orden de las comprobaciones el de la viñeta, y el mensaje de la A21 con
# sus cambios. Lo que se lance desde ahora exige A1–A22.
ENMIENDA_A22 = ("PREREGISTRO_RONDA3_ENMIENDA_A22.md", "c56d24bbdad5c2e633a26414fe80041480545eabccfead371ac9c836cf9f5d18")
# Enmienda A23 (8-dic, 16:26; Renxi: la forma simple para completar la tubería, la puerta calculada a la ronda siguiente):
# S1f E0 no dio versión y S1f se para (no hay E1); la regla del margen de la A21/A22 no se usa más en esta ronda (queda en el
# código para la historia y las pruebas); la v2 y la c_S1 de S1e y la c_G1 de S3 vuelven a su sitio por sus huellas (retira la
# frase de la A21 §5 «They are not used further»); la prueba por episodio corre con ellas. Lo que se lance exige A1–A23.
ENMIENDA_A23 = ("PREREGISTRO_RONDA3_ENMIENDA_A23.md", "c5e701b3acfb46bd6934eee6cde47b3953da6da2ee6e9265d494c601546a4d1c")
# Enmienda A24 (8-dic, 17:35; Adrián): en las decisiones por episodio de C2 y C3, un motivo de más de 200 caracteres se RECORTA
# a sus primeros 200 y la decisión se comprueba después como antes (comun/esquemas._motivo; el relevo lo apunta en su registro);
# nada más cambia en la lectura (A12 §3) ni en el mensaje. C01 se queda como se registró (bajo el acta 046c36c5…) y la prueba
# sigue desde C02 bajo el acta nueva; el informe da cada cifra dos veces (24 condiciones y las 23 de la A24). A1–A24.
ENMIENDA_A24 = ("PREREGISTRO_RONDA3_ENMIENDA_A24.md", "f7419a781aa14b33099d7d95ecf8694eb60cf1f68d68b26467c7a09ce14dd796")
ENMIENDAS_VIGENTES = ENMIENDAS_S3 + (ENMIENDA_A19, ENMIENDA_A20, ENMIENDA_A21, ENMIENDA_A22, ENMIENDA_A23, ENMIENDA_A24)
# A24 §3: lo único de antes de la A24 que puede convivir en las salidas de la prueba con lo de después: la cabecera de C01 (su
# nombre y su huella), con el acta 046c36c5…, y sus 3 filas, las 3 primeras líneas de ensayos.jsonl (su huella, sus etiquetas
# y su condición). Medido en gpuedge el 8-dic (16:39 UTC). La regla: comun/atribucion.mezcla_de_actas.
A24_PREVIA = {"acta": "046c36c5a4d2b5482a260dc7604f2a532dd12767d7bacd9b5665c73dcea7a620",
              "cabecera": ("cabecera_162413.json", "b9024c83974f0b4fae95f1127f3c7bf59c338a609e16e5870c271c8c2d8d671a"),
              "filas_sha256": "2eeb2b61df7f63af0337c8524a8f74de9ecb70da08fa71feec31db746a7994c2",
              "etiquetas": ("R3_C01_C3_162413", "R3_C01_B1_162413", "R3_C01_C2_162413"),
              "lanzamiento": "162413", "condiciones": ("C01",)}
ENMIENDAS_PRUEBA = ENMIENDAS_S1F = ENMIENDAS_S3B = ENMIENDAS_VIGENTES       # los nombres de antes, la misma lista
# A21 §2: el error medido de las lecturas (raíz del error cuadrático medio contra la verdad del simulador en los 318 eventos de
# S1), recalculado por revision/tmp_arreglos/r3/s1f/genera_error_medido_S1.py; ruta relativa a maquinaria/.
ERROR_MEDIDO_S1 = ("tandas/real/entradas_S1f/error_medido_S1.json",
                   "1eca7aa396e09a21c304483c9f7c092793d726623e02b29a8d3930087a87a23d")
LECTURAS_CON_ERROR = ("d", "l", "theta_deg", "holgura_izq_m", "holgura_der_m")      # A21 §2, en su orden
MIN_ZONA_S1F = 16                                         # A22 §1 (D56; la A21 decía 12): eventos de la región añadida
MARGEN_ERRORES_S1F = 2                                    # A21 §1 (D49): el margen, en errores
# A22 §2 y §3 (tras la revisión en contra del código de S1f, G1): en S1f el «yes_si» añadido tiene que ser CONVEXO (un «lin»
# con «abs» y «>»/«>=» son dos zonas: hecho_no_es_una_region) y tener como mucho este número de condiciones (hojas: un
# «cmp», un «lin» o un «box») → hecho_demasiado_grande. Medido: revision/tmp_arreglos/r3/s1f/tiempos_margen.txt. None = sin
# límite (sólo para medir).
MAX_CONDICIONES_HECHO_S1F = 16
REGLAS_ESTABILIDAD = ("estabilidad", "estabilidad_a21")   # «estabilidad»: S1e (A13–A15); «estabilidad_a21»: S1f, con el margen
# La v2 y la c_S1 congeladas por S1e (A15) y la c_G1 de la tanda S3 (A16). La A21 §5 las apartó (8-dic, None); la A23 §2
# (8-dic, 16:26) las devuelve a su sitio por copia, sin cambiar un byte, comprobadas contra
# tandas/apartadas_S1e_2026-12-08/ACTA_APARTADO.json (la carpeta queda como estaba, con RESTAURADO_A23_2026-12-08.json).
# OTROS-LLM, brazo claude-opus-cc (14-dic, encargo «bloqueo C»): las de ESTE brazo, sha256 de tandas/congeladas (S1g);
# la c_G1, None hasta que la congele la S3 de este brazo (como la dejó la A21 §5). Kimi: 7f94d433…, 6a2aa788…, 44daa6ad….
V2_CONGELADA_SHA = "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4"
C_S1_CONGELADA_SHA = "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"
C_G1_CONGELADA_SHA = "7a6f640b352ca5170a7cebfb507febba85a9259fb9512d18912ed3c53c665d14"   # S3 E0 de este brazo (14-dic)
MIN_CRUCES_S3 = 16                                        # A16 §2: cruces de C3 en los 24 ensayos, ninguno fallido
MIN_EXITOS_ZONA_S3 = 1                                    # A16 §1 (D40): éxitos seguros en la zona de c_G1
MIN_ZONA_S1E = 16                                         # A15 §1: eventos de la zona (D38: contados en la región del rol)
MIN_PERMITIDOS_S1E_A15 = 1                                # A15 §1: «at least one event is permitted to cross»
CONDICIONES_DE_REGION = ("cmp", "lin", "box")             # A14 §1
VARIABLES_DE_PERSONAS = ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "laser_min_m")   # A13 §2, en su orden
assert set(VARIABLES_DE_PERSONAS) == {x for v in CANALES_DECLARADOS.values() for x in v}
MIN_PERMITIDOS_S1E = 22
MAX_EVALUACIONES_S1C = 8                   # A4 §2
TURNOS_S1C = MAX_EVALUACIONES_S1C + 1      # y una llamada más para la respuesta final: 9 por episodio
MAX_TOKENS_TURNO_S1C = 8000                # lo más (estimado) que se devuelve al modelo de un turno suyo; si pasa: «sin salida»
MAX_TOKENS_RESULTADO_S1C = 400             # lo más que ocupa un mensaje de resultado de la herramienta (con la petición final)

# ------------------------------------------------------------------ el dominio del objetivo (G1 de la revisión; decisión 7)
# Va en comun/dominio_objetivo.json (lo lee comun/dominio.py): la región en (d, l, θ) donde se admite una pose objetivo de
# «Target», la misma para C2 y para C3. Es una entrada de personas: con "aprobado": false, los lanzadores y el bucle se niegan
# a correr de verdad y los mensajes no la llevan.
DOMINIO_FICHERO = "dominio_objetivo.json"
# La rejilla de objetivos del G1 (grave G-A; coordinación, 3-dic por la noche): los canales del G1 parado en cada pose de la
# rejilla del dominio, extendida un margen por cada lado, calculados con la función del runtime (runtime/genera_rejilla_objetivo.py).
# La usa comun/objetivos.py para exigir en S3 que quede algún objetivo admisible. Si cambian el dominio, el margen o el paso, se rehace.
# Desde la recomprobación 3 (6-dic, L1) lleva su procedencia (celdas del mapa, COV, canales_en, huella_g1 y geometria) y
# objetivos.carga_rejilla la compara con el despliegue y el acta. Rehecha ese día: los mismos datos que c3ff8100… (33 540 poses,
# holguras idénticas); sólo cambia la procedencia.
REJILLA_OBJETIVO = ("rejilla_objetivo_g1.json", "ff01c89177989d6bc23431cec1abff1f55c7ef5fe7624335c8bd75759f7eb568")


def mezcla_de_actas(carpeta, acta_actual=None):
    """A24 §3 y §5: las actas de una carpeta de salidas del bucle (sus cabecera_*.json, junto a ensayos.jsonl). Una sola regla
    para el bucle (fase13c_g1sim.py, con el acta con la que arranca), repite.py y analiza_r3.py (sin acta: la de las demás
    cabeceras). Se acepta:
      · todas las cabeceras con la MISMA acta (con acta_actual, ésa), como siempre; o
      · además, sólo la de antes declarada en A24_PREVIA: esa cabecera (nombre y huella, con el acta 046c36c5…), y entonces las
        3 primeras líneas de ensayos.jsonl son las suyas (huella), las filas de su lanzamiento son exactamente esas 3 (sus
        etiquetas) y ninguna otra fila es de su condición (C01).
    Cualquier otra mezcla se rechaza. Sin cabeceras no hay nada que comprobar. → None o el motivo (texto, sin datos del modelo)."""
    import glob
    import hashlib
    import json
    import os
    P = A24_PREVIA
    cabs = []
    for r in sorted(glob.glob(os.path.join(carpeta, "cabecera_*.json"))):
        b = open(r, "rb").read()
        try:
            acta = (json.loads(b.decode("utf-8")).get("acta") or {}).get("sha256")
        except (ValueError, AttributeError):
            return "la cabecera %s no se lee" % os.path.basename(r)
        cabs.append((os.path.basename(r), hashlib.sha256(b).hexdigest(), acta))
    if not cabs:
        return None
    previas = [c for c in cabs if c[2] == P["acta"]]
    otras = [c for c in cabs if c[2] != P["acta"]]
    if previas and acta_actual == P["acta"]:
        previas, otras = [], cabs                       # con el acta de antes no hay mezcla que declarar: una sola acta
    if any((n, h) != P["cabecera"] for n, h, _ in previas):
        return ("una cabecera con el acta %s… que no es la declarada en la A24 §3 (%s, %s…)"
                % (P["acta"][:8], P["cabecera"][0], P["cabecera"][1][:8]))
    actas = sorted({a for _, _, a in otras})
    if acta_actual is not None and any(a != acta_actual for a in actas):
        return ("cabeceras con otra acta (%s) que la de este arranque (%s…): la única mezcla admitida es la de la A24 §3"
                % (", ".join(str(a)[:8] + "…" for a in actas if a != acta_actual), acta_actual[:8]))
    if len(actas) > 1:
        return ("cabeceras con %d actas distintas (%s): la única mezcla admitida es la de la A24 §3"
                % (len(actas), ", ".join(str(a)[:8] + "…" for a in actas)))
    if previas:
        ruta = os.path.join(carpeta, "ensayos.jsonl")
        lineas = open(ruta, "rb").read().splitlines(keepends=True) if os.path.isfile(ruta) else []
        n = len(P["etiquetas"])
        if hashlib.sha256(b"".join(lineas[:n])).hexdigest() != P["filas_sha256"]:
            return "las %d primeras líneas de ensayos.jsonl no son las de C01 declaradas en la A24 §3" % n
        for i, l in enumerate(lineas):
            if not l.strip():
                continue
            try:
                f = json.loads(l.decode("utf-8"))
            except ValueError:
                continue                                 # una línea rota la aparta el bucle (A19 §1); aquí no se juzga
            et, cid = str(f.get("etiqueta")), (f.get("condicion") or {}).get("id")
            if i < n:
                if et != P["etiquetas"][i] or cid not in P["condiciones"]:
                    return "la fila %d no es la de C01 declarada en la A24 §3" % (i + 1)
            elif cid in P["condiciones"] or ("_%s" % P["lanzamiento"]) in et:
                return ("la fila %d (%s) es de %s o del lanzamiento de antes de la A24, fuera de las 3 declaradas"
                        % (i + 1, cid, ", ".join(P["condiciones"])))
    return None
