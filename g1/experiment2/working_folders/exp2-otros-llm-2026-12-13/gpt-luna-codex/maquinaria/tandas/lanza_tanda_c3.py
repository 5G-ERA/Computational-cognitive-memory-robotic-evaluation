#!/usr/bin/env python3
"""Ronda 3 · el lanzador de las DOS tandas de C3 (PLAN_RONDA3_v3.md §A, §D y §E; CONTRATO_INTERFACES.md §9) · 3-dic-2026.

  S1   la revisión v1 → v2, con la calibración de S1 (Summit simulado);
  S1b  el SEGUNDO intento de S1 (enmiendas A1, A2 y A3 del preregistro, 6-dic): el mismo mensaje con la instrucción de la A3, sus
       propias carpetas (real/S1b/, E0 y, si hace falta, E1 con 8 de 10) y su propia clave (mantle·kimi-k2.5·C3S1b·E0/E1); las
       mismas comprobaciones, el mismo consenso y la misma congelación que S1 (liberacion_v2.json, calibracion_S1.json,
       salida_S1.json y CONGELADA_S1.json, que dice de qué tanda sale). Lo del primer intento (real/S1/) no se toca ni entra en su
       consenso. EN REAL, S1b exige las tres enmiendas en sólo lectura y con su sha256 (mantle_r3.comprueba_enmiendas_s1b), al
       preparar, al autorizar, antes de reservar y otra vez dentro;
  S1c  el TERCER intento de S1 (enmienda A4, 6-dic): el mensaje de S1b con la HERRAMIENTA DE EVALUACIÓN. Cada una de las 5
       respuestas es un EPISODIO por turnos (multiturno: los mensajes del modelo vuelven como «assistant», sólo su contenido
       final, nunca el razonamiento): en cada turno el modelo devuelve {"accion": "evaluar", "candidato": …} o {"accion":
       "final", "respuesta": …}; tras un «evaluar», el código contesta con el resultado de comun/herramienta_s1.evalua (las
       comprobaciones de la puerta; sólo el código del primer fallo y los recuentos de S1), escaneado antes de mandarlo. Como
       mucho 8 evaluaciones y una llamada más para la final: 9 por episodio, 45 por tanda, reservadas en el peor caso antes de
       la primera llamada, con la entrada que crece con los turnos (reserva_tanda_s1c). Un episodio sin una final válida es
       «sin salida». El consenso, la puerta y la congelación, los de S1, sobre las 5 respuestas finales (CONGELADA_S1.json con
       «tanda»: S1c); D15: la comprobación dentro de S1 es entrenamiento. En real exige el preregistro v1 y las enmiendas A1–A5;
       la A5 sube el mínimo de permitidos dentro de S1 a 71 de 318 (20 por cada 90 eventos) en S1c, en la herramienta y en la
       puerta; S1 y S1b se quedan con el de entonces, 20 (TANDAS[...]["minimo_s1"]);
  S1d  la repetición de S1c (enmienda A6, 6-dic, 17:53; D17): S1c E0 no valió porque la herramienta contestaba «esquema» a
       todo candidato con claves de más. Mismo diseño que S1c (A4 y A5), con la herramienta arreglada: toma «liberacion» y
       «calibracion», ignora lo demás, «candidato_incompleto» si falta alguna, y un fallo nuestro dentro PARA la tanda (nunca
       va al modelo). El mensaje, el de S1c con dos añadidos en la descripción de la herramienta. En real exige A1–A7. S1c
       queda como está y no se reutiliza (A4 §5). Y la ENMIENDA A7 (decidida por Adrián, antes de llamar): dentro de la
       muestra, el listón de entrenamiento de 0,90 (D18), en la herramienta y en la comprobación de la respuesta final; y UNA
       respuesta congelada en vez del voto de 4 de 5 (D19: consenso.escalera_una_s1): entre las que pasan todo, el mayor
       grupo de la misma estructura (en empate, el del número menor) y, dentro, el medoide por partición (en empate, el de
       número menor); E1 sólo si en E0 no vale ninguna;
  S1e  el quinto intento (enmiendas A8–A15, 7-dic; la corrección de Renxi: el paso S1 examina la ESTABILIDAD del rol, no la
       cobertura). La herramienta de la A6 (con la evidencia, A11 §5), sin la regla de selección de la A7 §2 (A10). Dentro de
       la muestra (A9, A11 §1, A13 §2 y A14 §1; la A12 §1 y §4, retiradas): UN meta-parámetro añadido, cuya calibración no usa
       las variables de personas y cuyo yes_si describe UNA región (cmp, lin o box, o varios en un solo all; no_si nulo); la ZONA son los eventos que cumplen su yes_si, diga lo que diga la validez; ningún fallo en la
       zona, todo permitido en la zona y la necesidad (con el añadido «yes» en todos los eventos, algún fallo se dejaría
       cruzar); desde la A15, la zona con al menos 16 eventos y al menos un permitido (el mínimo de 22 permitidos de la A9
       desaparece) (sin el mínimo de 71, sin el listón de 0,90 y sin auditoría). E0 se revalida por código con la A15, sin
       llamadas («revalida S1e E0»); un E1 sólo tras esa revalidación y con un mensaje que diga la regla de la A15 (A15 §3). Un error del modelo nunca para la
       tanda (A11 §3, A12 §2); el lector tolerante y las claves de más ignoradas, sólo aquí (A12 §3). Se USA la PRIMERA que pasa en el orden de las llamadas y se
       GUARDAN todas las que pasan, en ese orden (A8 §4 y A10: sin grupos ni medoide que decidan; se informan), congeladas con
       su huella. Las 5 llamadas de E0 se hacen todas. D2-B no se abre en la ronda (A8 §5 y A11 §7: admision.bloqueo_a8). En
       real exige A1–A15. S1–S1d no se reutilizan;
  S1g  (ADAPTACIÓN OTROS-LLM, 14-dic) la repetición de S1e, UNA por modelo y declarada (Renxi vía Adrián: «una repetición por
       modelo con el mensaje que dice 16, declarada»; ENMIENDA_BRAZOS_OTROS_LLM_BORRADOR.md, añadido de las 11:59): el primer
       S1e E0 de DeepSeek V3.2 y de Qwen3 235B salió con el mensaje de E0 de Kimi (aa2611ab…, «at least 22») y la comprobación
       de la A15 (zona de 16): se informa como es y no se reutiliza (A4 §5: preparada S1g, S1e ya no se autoriza, no se llama
       ni se revalida). S1g es S1e en todo (TANDAS["S1g"] = copia de TANDAS["S1e"]) salvo el mensaje, el de S1e con los
       cambios de la A15 §3 y ninguno más (construye.py --herramienta-s1g → mensaje_c3_s1g = aplica_a15(mensaje_c3_s1e)), y
       su carpeta (real/S1g/). Su mensaje tiene que decir la regla de la A15 (mensaje_dice_a15) al preparar, al autorizar y al
       llamar, E0 y E1; su E1, el de la regla de la ronda (A10: si ninguna de las cinco pasa) y sólo tras un E0 comprobado
       con la zona de 16 (A15 §2). Congela donde S1e (tandas/congeladas, CONGELADA_S1.json con «tanda»: S1g). En real exige
       A1–A15, las de S1e;
  S1h  (ADAPTACIÓN OTROS-LLM, 14-dic, 19:14; brazo EXPLORATORIO por CLI, I297) la repetición de S1g por FALLO DE FORMATO,
       declarada: la S1g E0 real de este árbol acabó con los cinco episodios «turno_mal_formado». Adrián decidió (I300) UNA
       repetición con el MISMO mensaje byte a byte, la misma regla y la misma configuración. S1h es S1g en todo
       (TANDAS["S1h"] = copia de TANDAS["S1g"]: el mismo mensaje, b702ccc9…, con construye.py --herramienta-s1g y las mismas
       entradas; la misma regla y validación, los mismos 5 episodios y turnos, su E1 como el de S1g, y congela donde S1g)
       salvo su nombre (su clave, cli·<alias>·C3S1h·E0/E1, y su «que») y su carpeta (real/S1h/). Por el brazo CLI, como S1g:
       sin reserva, con el libro propio y la autoprueba del encierro. Va detrás de S1g en TANDAS: preparada S1h, S1g ya no
       se autoriza ni se llama, E0 ni E1, y S1e sigue cerrada (A4 §5, intento_posterior; ninguna regla nueva). En real exige
       A1–A15, las de S1e y S1g;
  S3   la calibración del G1 simulado, sobre la v2 congelada. Desde la A16: la PRIMERA respuesta que pasa, en el orden de las
       llamadas, y las demás que pasan guardadas en orden (congeladas/orden_S3/<n>), en vez del consenso; c_G1 pasa (a)–(c), el
       objetivo admisible y la zona del meta-parámetro que añadió la v2 (por su yes_si, diga lo que diga la validez) sin fallos y
       con al menos un éxito seguro; la lectura tolerante (A11 §4); E1 sólo si no pasa ninguna. En real exige A1–A17 y la v2 y
       la calibración de S1 congeladas por su huella (mantle_r3.comprueba_congeladas_s1).

UNA TANDA. E0 son 5 llamadas a Kimi K2.5 con el mensaje de plantillas/construye.py, fijado por su huella (mensaje_sha). Cada
salida se valida con comun/esquemas.py (valida_salida_s1 o valida_salida_s3, con los eventos de la clase, y en S1 también los
de la TurtleBot) y el consenso lo da comun/consenso.py (escalera_s1 / escalera_s3). Si E0 no da acuerdo (4 de 5), E1 son 5
llamadas más con el MISMO mensaje, con su propio sí y su propia reserva, y el consenso va sobre las 10 (8 de 10). Sin acuerdo
en E1 la tanda acaba FALLIDA: no hay v2 (o no hay calibración). Con acuerdo se congela la salida MEDOIDE, en JSON canónico
(la huella del fichero es la de comun/condiciones.huella) y en sólo lectura: liberacion_v2.json y calibracion_S1.json, o
calibracion_S3.json, con CONGELADA_<tanda>.json al lado (huellas, medoide y de dónde sale). En S1, también la salida medoide
entera, salida_S1.json (liberación, calibración, evidencia y limitaciones; M1 de la recomprobación 3): de ella salen las reglas
del escáner del texto libre de S1 y de los números de c_S1, que la tanda de S3 y el relevo aplican antes de mandar.

S3, ANTES DE RESERVAR (recomprobación 3): carga la rejilla de objetivos con su procedencia (L1; comun/objetivos.carga_rejilla)
y la salida de S1 congelada, que se apunta en el manifiesto de la preparación (si no la hay todavía, se dice y se aplica lo
demás).

ANTES DE VALIDAR, la evidencia pasa por construye.traduce_evidencia: los mensajes llevan ids cortos (s001…, g001…) y el
validador exige el id de verdad (nota de la coordinación, 3-dic). Se comprueba que la tabla de ids cortos es la del mensaje
(procedencia.ids_cortos). Una salida cuenta como voto sólo si la llamada acabó bien: estado OK, el modelo devuelto es el
configurado (letra a letra), finish «stop» y el razonamiento separado; si no, va como «sin salida» (voto en contra, como dice
consenso.py) con su código.

LO MISMO QUE EL LANZADOR DE LA RONDA 2 (exp2-g1-ronda2-2026-12-01/adaptacion/lanza_adaptacion.py), con las MISMAS piezas de
c2c3_mantle/guiones, por huella (mantle_r3.py):
  · las anclas del lanzador de kimi-k2.5 (guiones, corre_llm, llm_comun, escalera, arnés y con_bedrock.sh, por sha);
  · el cerrojo de mantle: una orden a la vez (el libro es uno);
  · la configuración «pleno» anclada (a3b62a18…, la COMPLETA: 65 536 de salida), y nada más; la sonda que pasó con ella;
  · EL PRECIO DE tope.json (M1, decisión 9): tope.json manda en los precios (hoy los de factura, 0,60 y 3,00 $ por millón,
    con la entrada en caché contada como cobrada) y en la reserva por llamada, con el límite de salida completo. Ya no se
    compara con la fuente de Terra (compara_precio.compara), que paraba todo desde la revaloración del 3-dic;
  · EN REAL, el preregistro congelado (decisión 16: R3/PREREGISTRO_RONDA3.md en sólo lectura y con el sha de
    comun/entradas.PREREGISTRO_SHA; hoy None, así que en real se niega) y el dominio del objetivo aprobado (decisión 7);
  · si los tokens reales de una llamada pasan de los reservados, la orden interna reserva la diferencia en el libro (una
    fila de complemento de 0 llamadas) y, si no cabe en el tope, no hace más llamadas (L7);
  · la AUTORIZACIÓN con las palabras de Adrián: ventana de 2 h, sello de un solo uso (sha256 del instante), sin la marca del
    ensayo en real, su clave (mantle·kimi-k2.5·C3S1·E0, …·C3S1·E1, …·C3S3·E0, …·C3S3·E1) y una línea «Paso:» con el
    mensaje_sha ENTERO;
  · la RESERVA del peor caso antes de llamar, en el libro de con_bedrock.sh, y no se lanza si no cabe en el tope. Por llamada,
    la cuenta de con_bedrock.sh con la entrada del mensaje (mantle_r3.reserva_por_llamada: la de tope.json, 24 000, o la
    estimada más un 10 % si pasa de ahí) y la salida de la configuración (65 536). con_bedrock.sh reserva las 5 llamadas a
    su precio, que lleva una entrada de 24 000, y apunta en su fila round(5 × u, 4) (a la diezmilésima, también hacia
    abajo). Si a esa fila le falta algo para la cuenta exacta de las 5 llamadas de ESTE mensaje (su entrada pasa de 24 000,
    hoy la de S1, o sólo por ese redondeo), la orden interna, ya dentro de con_bedrock.sh y antes de la primera llamada,
    apunta en el mismo libro una fila de COMPLEMENTO (0 llamadas) con lo que falta, hacia arriba, si cabe en el tope; si no
    cabe, no llama. Así el libro nunca reserva menos que 5 × la cuenta exacta por llamada (y como mucho 0,0001 $ más);
  · SÓLO LLAMA DENTRO DE con_bedrock.sh: la orden interna (_dentro) se niega si no tiene la clave en el entorno, ~/.aws
    anulado y su reserva como última fila del libro;
  · el razonamiento se guarda aparte, SIN LEERLO: razonamiento/llamada_k.<fuente>.txt; la respuesta final, en llamada_k.txt;
  · un registro por llamada (llamada_k.json) con el modelo devuelto, el finish y los tokens; el del arnés, entero y
    encadenado, en transporte_<tanda>_<paso>.jsonl. La salida del proceso se filtra (fuera toda línea con «bearer») y se
    apunta en <tanda>/logs/.
Si algo falla antes de reservar: sale 3, sin reservar, sin clave y sin carpeta de salida.

LO QUE CAMBIA (y por qué): el mensaje no es una «preparación» de corre_llm.py sino el de construye.py (contrato §9), que se
prepara aquí y queda inmutable; las llamadas no las hace corre_llm.py llama, que valida con el esquema de la ronda 2, sino la
orden interna _dentro, con el MISMO arnés y la MISMA separación del razonamiento; E1 lo da comun/consenso.py y no escalera.py.
Sin repetición por transporte: una llamada que no llega cuenta como voto en contra (consenso.py); si una tanda se pierde por
transporte, decide Adrián.

ENSAYO EN SECO: con MANTLE_ENSAYO=DIR, como en la ronda 2 (la copia de con_bedrock.sh sin Llavero, su propio tope y su propio
libro, config_prueba/ con el servidor falso de 127.0.0.1, la sonda plantada). Todo lo de la tanda va entonces a DIR/tandas/.

Órdenes (todas con /usr/bin/python3 -I -B):
  lanza_tanda_c3.py prepara S1 <los argumentos de construye.py c3_s1, sin --salida>
  lanza_tanda_c3.py prepara S3 --liberacion V2.json --sha-liberacion H
  lanza_tanda_c3.py autoriza S1|S1b|S1c|S1d|S1e|S1g|S1h|S3 E0|E1 [--palabras-de F] (si no, las palabras por <<'FIN_DEL_SI_DE_ADRIAN_MANTLE')
  lanza_tanda_c3.py llama S1|S1b|S1c|S1d|S1e|S1g|S1h|S3 E0|E1 --mensaje-sha H --config CFG --sha-config SHA --autorizacion F
  lanza_tanda_c3.py valida S1|S1b|S1c|S1d|S1e|S1g|S1h|S3 E0|E1                 (rehace validación y consenso desde los ficheros; no llama
                                                                ni congela; escribe sólo en pantalla)
  lanza_tanda_c3.py revalida S1e E0                                (A15 §2: las cinco respuestas guardadas de S1e E0 con la regla
                                                                de la A15, SIN ninguna llamada ni reserva; aparta
                                                                resultado_E0.json como resultado_E0_antes_A15.json, escribe el
                                                                nuevo y, si alguna pasa, congela como en E0)
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent              # maquinaria/tandas
sys.path.insert(0, str(AQUI.parent / "relevo"))
import mantle_r3 as R                               # noqa: E402
from comun import consenso as CS, esquemas as SQ, objetivos as OB     # noqa: E402

MC, CM, CA, CP, CC = R.MC, R.CM, R.CA, R.CP, R.CC
TANDAS = {"S1": {"tipo": "c3_s1", "clase": "S1", "minimo_s1": R.CE.MIN_PERMITIDOS_S1_ANTES_A5, "que": "revisión v1 → v2 y calibración de S1 (Summit simulado)"},
          "S1b": {"tipo": "c3_s1", "clase": "S1", "minimo_s1": R.CE.MIN_PERMITIDOS_S1_ANTES_A5, "que": "SEGUNDO intento de S1, revisión v1 → v2 y calibración de S1, con la "
                                                         "instrucción de la enmienda A3 (enmiendas A1, A2 y A3 del preregistro)"},
          "S1c": {"tipo": "c3_s1", "clase": "S1", "herramienta": True, "minimo_s1": R.CE.MIN_PERMITIDOS_S1,
                  "que": "TERCER intento de S1, revisión v1 → v2 y calibración de S1, con la herramienta de evaluación (enmienda "
                         "A4) y la instrucción de la A3"},
          "S1d": {"tipo": "c3_s1", "clase": "S1", "herramienta": True, "minimo_s1": R.CE.MIN_PERMITIDOS_S1,
                  "theta_s1": R.CE.LISTON_ENTRENAMIENTO_S1, "una_congelada": True,
                  "que": "REPETICIÓN de S1c (enmienda A6), revisión v1 → v2 y calibración de S1, con la herramienta de evaluación "
                         "arreglada"},
          "S1e": {"tipo": "c3_s1", "clase": "S1", "herramienta": True, "minimo_s1": R.CE.MIN_PERMITIDOS_S1E_A15,
                  "minimo_zona": R.CE.MIN_ZONA_S1E, "theta_s1": None, "lector_a11": True,
                  "una_congelada": True, "regla_s1": "estabilidad", "todas": True, "primera": True,
                  "que": "QUINTO intento de S1 (enmiendas A8 y A9): la estabilidad del rol, sin falsos positivos, con la "
                         "herramienta de evaluación"},
          "S1f": {"tipo": "c3_s1", "clase": "S1", "herramienta": True, "minimo_s1": R.CE.MIN_PERMITIDOS_S1E_A15,
                  "minimo_zona": R.CE.MIN_ZONA_S1F, "theta_s1": None, "lector_a11": True,
                  "una_congelada": True, "regla_s1": "estabilidad_a21", "todas": True, "primera": True,
                  "que": "SEXTO intento de S1 (enmienda A21): la estabilidad del rol con el margen de 2 errores de localización "
                         "medidos y la zona de al menos 12, con la herramienta de evaluación"},
          "S3": {"tipo": "c3_s3", "clase": "S3", "primera": True, "todas": True,
                 "que": "calibración de S3 (G1 simulado) sobre la v2 congelada (enmienda A16: la primera que pasa, con la zona "
                        "del meta-parámetro añadido sin fallos y con un éxito seguro)"},
          "S3b": {"tipo": "c3_s3", "clase": "S3", "primera": True, "todas": True,
                  "que": "SEGUNDA tanda de S3 (enmienda A21 §5: la de después de S1f, sobre su v2 congelada; la regla de la A16 "
                         "sin cambios)"}}
for _t in ("S1", "S1b", "S1c"):
    TANDAS[_t]["theta_s1"] = R.CE.THETA                      # dentro de la muestra, θ: lo que tenían (A7: no se tocan)
TANDAS["S1c"]["invalida"] = ("D17 (enmienda A6): S1c E0 no vale; la herramienta contestaba «esquema» a todo candidato con claves "
                             "de más y el modelo no vio ninguna cifra. Se repite una vez como S1d")
# ADAPTACIÓN OTROS-LLM (14-dic): S1g, la repetición de S1e con el mensaje de la A15 §3. Una COPIA de TANDAS["S1e"] (la regla
# «estabilidad», la zona de 16, el mínimo de 1, el lector de la A11, la herramienta, los turnos, una congelada, la primera que
# pasa y todas en orden): sólo cambian el mensaje («mensaje_a15») y la carpeta (la de su nombre). Va detrás de S1f en TANDAS,
# así que intento_posterior la ve como el intento posterior de S1e (A4 §5).
TANDAS["S1g"] = dict(TANDAS["S1e"], mensaje_a15=True,
                     que="REPETICIÓN de S1e con el mensaje de la A15 §3 (una por modelo, declarada; 14-dic): la estabilidad del "
                         "rol, la zona de al menos 16 y al menos 1 permitido, con la herramienta de evaluación")
# ADAPTACIÓN OTROS-LLM (14-dic, 19:14): S1h, la repetición de S1g por FALLO DE FORMATO, declarada (decisión de Adrián, I300;
# brazo exploratorio por CLI, I297). La S1g E0 real de este árbol acabó con los cinco episodios «turno_mal_formado». Una COPIA de
# TANDAS["S1g"] (y, con ella, de S1e con «mensaje_a15»): el mismo mensaje (prepara pone --herramienta-s1g, como en S1g: con las
# mismas entradas, b702ccc9… byte a byte), la misma regla y validación, los mismos 5 episodios y turnos, el mismo E1
# (e1_sin_a15, por «mensaje_a15») y el mismo sitio si congela. Las ramas del brazo CLI (R.CLI_T) no miran el nombre de la tanda:
# S1h va por ellas como S1g (clave cli·<alias>·C3S1h·<paso>, sin reserva, libro propio, autoprueba del encierro). Sólo cambian
# el nombre (su clave y su «que») y la carpeta (real/S1h/). Va detrás de S1g en TANDAS, así que intento_posterior la ve como
# el intento posterior de S1g y de S1e (A4 §5): preparada S1h, S1g no se autoriza ni se llama. Ninguna regla nueva.
TANDAS["S1h"] = dict(TANDAS["S1g"],
                     que="REPETICIÓN de S1g por fallo de formato (declarada; decisión de Adrián del 14-dic, I300; brazo "
                         "exploratorio): el mismo mensaje de la A15 §3, la estabilidad del rol, la zona de al menos 16 y al "
                         "menos 1 permitido, con la herramienta de evaluación")
MARGEN_A21 = ("estabilidad con margen (A21 §1): la zona del meta-parámetro añadido con al menos %d eventos y ningún fallo; "
              "ningún fallo grabado entra en su «yes_si» con un mismo movimiento de sus lecturas con error medido de hasta %d "
              "errores (exacto); todo permitido en la zona y al menos 1 permitido; un hecho nuevo, una región y necesario (A13 y "
              "A14); se usa la primera que pasa, en el orden de las llamadas, y se guardan todas las que pasan en ese orden (A10); "
              "D2-B no se abre (A8 §5)")
TURNOS = R.CE.TURNOS_S1C                            # S1c: 8 evaluaciones y la final, como mucho, por episodio
MAX_EVAL = R.CE.MAX_EVALUACIONES_S1C
D15 = ("con la herramienta, pasar la comprobación dentro de S1 es ENTRENAMIENTO, no evidencia (D15 de la enmienda A4): la "
       "evidencia de v2 en S1 es la admisión fuera de muestra en D2-B (§7.4) y, después, las pruebas de S3")


def con_herramienta(tanda):
    return bool(TANDAS[tanda].get("herramienta"))


def liston_s1(tanda):
    """El listón de la precisión dentro de S1 de un intento: 0,90 en S1d (enmienda A7, D18) y θ = 0,85 en S1, S1b y S1c."""
    return TANDAS[tanda]["theta_s1"]


def lector_a11(tanda):
    """A11 §4, acotada por la A12 §3 (D31) y ampliada por la A16 §1: el lector tolerante (un único objeto JSON en un bloque
    de código o con texto alrededor) y las claves de más ignoradas, en los turnos de un episodio de S1e y su respuesta final y
    en las respuestas de la tanda S3 (la puerta comprueba su contenido). Las decisiones de C2 y C3 por episodio y la repetición
    de S1–S1d, con el lector estricto de la ronda, el de antes de la A11. S1g (14-dic), como S1e; S1h, como S1g."""
    return tanda in ("S1e", "S1f", "S1g", "S1h", "S3", "S3b")


def regla_s1(tanda):
    """La comprobación dentro de S1 de un intento: «estabilidad» en S1e (A8 y A9: ningún fallo entre los permitidos y al menos
    22) y «cobertura» en S1–S1d (el mínimo, el listón y la auditoría de entonces)."""
    return TANDAS[tanda].get("regla_s1", "cobertura")


def todas(tanda):
    """S1e (A8 §4): se guardan todas las respuestas que pasan, en orden."""
    return bool(TANDAS[tanda].get("todas"))


def una_congelada(tanda):
    """S1d (A7 §2, D19): una respuesta congelada por regla en vez del voto de 4 de 5."""
    return bool(TANDAS[tanda].get("una_congelada"))


def minimo_zona(tanda):
    """A15 §1 (S1e): la zona del meta-parámetro añadido tiene al menos 16 eventos (y entonces el mínimo de permitidos es 1,
    no los 22 de la A9). None en los demás intentos."""
    return TANDAS[tanda].get("minimo_zona")


def minimo_s1(tanda):
    """Los permitidos mínimos de la comprobación dentro de S1 de un intento: 71 de 318 en S1c (enmienda A5, 20 por cada 90
    eventos) y 20 en S1 y S1b, la regla de entonces (A5: no se tocan)."""
    return TANDAS[tanda]["minimo_s1"]


def clase(tanda):
    """La clase de eventos de una tanda: S1b es otro intento de S1 (mismos eventos, validación, consenso y congelación)."""
    return TANDAS[tanda]["clase"]


def intento_posterior(ens, tanda):
    """A4 §5: «S1 E0 and S1b E0 are reported as they are and are not reused». Un intento de la clase S1 ya no se autoriza ni se
    llama (ni su E1) si hay otro posterior preparado (S1 → S1b → S1c, el orden de TANDAS; … S1e → S1g → S1h). → None o el
    motivo."""
    if clase(tanda) != "S1":
        return None
    orden = [t for t in TANDAS if clase(t) == "S1"]
    for t in orden[orden.index(tanda) + 1:]:
        if (carpeta(ens, t) / "preparacion").exists():
            return ("%s ya tiene un intento posterior preparado (%s): no se reutiliza, se informa como es (enmienda A4 §5)"
                    % (tanda, t))
    return None


def e1_sin_a15(ens, tanda, paso, msg):
    """A15 §3: si hiciera falta un E1 de S1e, su mensaje dice la regla de la A15 en lugar del mínimo de 22; el mensaje
    preparado de S1e (el de E0) no la dice, así que un E1 con él no se autoriza ni se llama. Y no hay E1 sin la revalidación de
    E0 por la A15 (A15 §2). S1g (14-dic): su mensaje dice la regla de la A15 en E0 y en E1 (A15 §3), y su E1 sólo va tras
    un E0 comprobado con la zona de la A15 (§2: S1g E0 ya se comprueba así; no hay revalidación). S1h, como S1g (lleva
    «mensaje_a15» por ser copia de S1g): su E1 sólo tras su propio E0. → None o el motivo."""
    if TANDAS[tanda].get("mensaje_a15"):
        if not R.construye().mensaje_dice_a15(msg):
            return ("A15 §3: el mensaje preparado de %s no dice la regla de la A15: no se autoriza ni se llama (se prepara con "
                    "construye.py --herramienta-s1g)" % tanda)
        if paso == "E1" and (lee_resultado(ens, tanda, "E0") or {}).get("minimo_zona_s1") != R.CE.MIN_ZONA_S1E:
            return ("A15 §2: E1 de %s sólo tras un E0 comprobado con la regla de la A15 (la zona de al menos %d)"
                    % (tanda, R.CE.MIN_ZONA_S1E))
        return None
    if tanda != "S1e" or paso != "E1":
        return None
    r0 = lee_resultado(ens, tanda, "E0") or {}
    if (r0.get("revalidacion") or {}).get("enmienda") != "A15":
        return "A15 §2: E1 de S1e sólo tras revalidar E0 por la A15 (lanza_tanda_c3.py revalida S1e E0)"
    if not R.construye().mensaje_dice_a15(msg):
        return ("A15 §3: el mensaje preparado de S1e no dice la regla de la A15 (dice el mínimo de 22): un E1 con él no se "
                "autoriza ni se llama; su mensaje se monta con construye.aplica_a15 y está sin preparar")
    return None


def cerrada_a23(ens, tanda, paso):
    """A23 §1 (8-dic, 16:26): S1f se para tras E0 (PENDIENTE_E1, sin versión): su E1 no se pide y la regla del margen de la
    A21/A22 no se usa más en esta ronda. La tanda «S3b» (A21 §5) era la de S3 sobre la v2 de S1f: sin ella no hay S3b, y la
    A23 §2 sigue con la c_G1 de S3. → None o el motivo. En real se niegan S1f y S3b, cualquier paso; en el ensayo en seco
    sólo el E1 de S1f (el E0 de S1f y S3b quedan para las pruebas de la maquinaria, sin modelo). `valida`, `revalida` e
    `informa` no pasan por aquí: S1f E0 se sigue validando y leyendo como es."""
    if tanda == "S1f" and (paso == "E1" or not ens):
        return ("A23 §1: S1f se para aquí (E0 sin versión); su E1 no se pide y la regla del margen no se usa más en esta "
                "ronda. S1f se informa como es (lanza_tanda_c3.py valida/informa S1f E0)")
    if tanda == "S3b" and not ens:
        return ("A23 §1–§2: sin versión de S1f no hay «S3b»; la ronda sigue con la c_G1 congelada de S3 (44daa6ad…)")
    return None


def ancla_enmiendas(tanda, ens):
    """En real, S1b exige las enmiendas A1–A3, S1c las A1–A5 y S1d las A1–A6 (en sólo lectura y con su sha256). → None o el
    motivo."""
    if tanda == "S1b":
        return R.comprueba_enmiendas_s1b(ens)
    if tanda == "S1c":
        return R.comprueba_enmiendas_s1c(ens)
    if tanda == "S1d":
        return R.comprueba_enmiendas_s1d(ens)                    # A1–A7
    if tanda in ("S1e", "S1g", "S1h"):
        return R.comprueba_enmiendas_s1e(ens)                    # A1–A15 (S1g y S1h, 14-dic: las de S1e)
    if tanda == "S1f":
        return R.comprueba_enmiendas_s1f(ens)                    # A1–A21 y el error medido (A21 §2)
    if tanda in ("S3", "S3b"):                                   # A1–A17 (S3b: A1–A21), y la v2 y c_S1 congeladas (A16)
        man = lee_json(carpeta(ens, tanda) / "preparacion" / "manifiesto.json") or {}
        enm = R.comprueba_enmiendas_s3(ens) if tanda == "S3" else R.comprueba_enmiendas_s3b(ens)
        return enm or R.comprueba_congeladas_s1(ens, (man.get("liberacion") or {}).get("sha256"))
    return None
N = 5
PASOS = ("E0", "E1")
VARIANTE = "pleno"
CM._QUIEN[0] = "lanza_tanda_c3.py"
para = CM.para                                       # sale 3 con «NO se lanza (nada reservado, ninguna clave…)»


# ------------------------------------------------------------------ carpetas
def raiz(ens):
    return (Path(ens) / "tandas") if ens else AQUI


def carpeta(ens, tanda):
    return raiz(ens) / "real" / tanda


def congeladas(ens):
    return raiz(ens) / "congeladas"


def clave(tanda, paso):
    if R.CLI_T:                                                       # brazo CLI (I297): «cli·<alias>·C3<tanda>·<paso>»
        return R.clave_cli("C3" + tanda, paso)
    return MC.clave(R.ALIAS, "C3" + tanda, paso)


def lee_json(ruta):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def lee_resultado(ens, tanda, paso):
    return lee_json(carpeta(ens, tanda) / ("resultado_%s.json" % paso))


# ------------------------------------------------------------------ preparación (el mensaje, fijado por huella)
def comprueba_mensaje(msg, tipo):
    if not isinstance(msg, dict) or not {"tipo", "sistema", "usuario", "mensaje_sha", "procedencia"} <= set(msg):
        para("el mensaje no tiene la forma de construye.py (tipo, sistema, usuario, mensaje_sha, procedencia)")
    if msg["tipo"] != tipo:
        para("el mensaje es de %r, no de %s" % (msg["tipo"], tipo))
    if CC.huella({"sistema": msg["sistema"], "usuario": msg["usuario"]}) != msg["mensaje_sha"]:
        para("el mensaje_sha no es la huella de su sistema y su usuario")


def tokens_de(msg):
    t = (msg.get("procedencia") or {}).get("tokens_estimados") or {}
    if isinstance(t.get("total"), int):
        return t["total"]
    K_ = R.construye()
    return K_.estima_tokens(msg["sistema"]) + K_.estima_tokens(msg["usuario"])


def prepara(tanda, extra, lib=None, sha_lib=None):
    ens = MC.ensayo_dir()
    tipo = TANDAS[tanda]["tipo"]
    d = carpeta(ens, tanda) / "preparacion"
    if d.exists():
        para("%s ya existe: una preparación no se rehace encima (si hay que rehacerla, se aparta a mano)" % d)
    args = list(extra)
    if any(a == "--salida" or a.startswith("--salida=") for a in args):
        para("--salida la pone este lanzador")
    if any(a.startswith(("--enmienda-s1b", "--herramienta-s1c", "--herramienta-s1d", "--herramienta-s1e", "--herramienta-s1f",
                         "--herramienta-s1g")) for a in args):
        para("--enmienda-s1b y --herramienta-s1c/d/e/f/g los pone este lanzador (sólo en S1b, S1c, S1d, S1e, S1f, S1g y S1h)")
    mot = ancla_enmiendas(tanda, ens)
    if mot:
        para(mot)
    if tanda == "S1b":
        args = args + ["--enmienda-s1b"]
    elif tanda == "S1c":
        args = args + ["--herramienta-s1c"]
    elif tanda == "S1d":
        args = args + ["--herramienta-s1d"]
    elif tanda == "S1e":
        args = args + ["--herramienta-s1e"]
    elif tanda == "S1f":
        args = args + ["--herramienta-s1f"]
    elif tanda in ("S1g", "S1h"):                                # S1h (14-dic): el mismo mensaje que S1g
        args = args + ["--herramienta-s1g"]
    liberacion = info_s1 = None
    if clase(tanda) == "S3":
        if not (lib and sha_lib):
            para("S3 se prepara con --liberacion y --sha-liberacion (la v2 congelada por la tanda S1)")
        liberacion = {"ruta": str(Path(lib).resolve()), "sha256": sha_lib}
        args = ["--liberacion", liberacion["ruta"], "--sha-liberacion", sha_lib] + args
        info_s1 = salida_s1_de(sha_lib)
        if info_s1.get("aviso"):
            print("aviso: %s" % info_s1["aviso"])
        mot = rejilla_o_motivo()
        if mot:
            para(mot)
    elif lib or sha_lib:
        para("S1 no lleva liberación: sale de v1")
    tmp = d.parent / (".preparacion.%d.tmp" % os.getpid())
    tmp.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([R.PY, "-I", "-B", str(R.PLANT / "construye.py"), tipo] + args + ["--salida", str(tmp)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        para("construye.py %s no monta el mensaje: %s" % (tipo, (r.stderr or r.stdout).strip()[-500:]))
    f = tmp / ("mensaje_%s.json" % tipo)
    msg = lee_json(f)
    comprueba_mensaje(msg, tipo)
    if TANDAS[tanda].get("mensaje_a15") and not R.construye().mensaje_dice_a15(msg):     # S1g (14-dic): A15 §3
        shutil.rmtree(tmp, ignore_errors=True)
        para("el mensaje montado para %s no dice la regla de la A15 (A15 §3): no se prepara" % tanda)
    proc = msg["procedencia"]
    man = {"tanda": tanda, "tipo": tipo, "mensaje_sha": msg["mensaje_sha"],
           "mensaje_json": {"fichero": f.name, "sha256": R.sha(f)},
           "construye_py_sha256": proc.get("construye_py_sha256"), "argumentos_de_construye": args,
           "liberacion": liberacion, "salida_s1": info_s1, "tokens_estimados": tokens_de(msg), "ids_cortos": proc.get("ids_cortos"),
           "cuando": MC.hora(), "ensayo_en_seco": ens is not None}
    (tmp / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p in tmp.iterdir():
        os.chmod(p, 0o444)
    os.rename(tmp, d)
    if R.CLI_T:                                                       # brazo CLI (I297): sin reserva; la cuenta en tokens
        print(json.dumps(dict({"preparada": str(d), "tanda": tanda, "mensaje_sha": msg["mensaje_sha"],
                               "tokens_estimados": man["tokens_estimados"],
                               "brazo": "CLI exploratorio (I297, %s): sin Bedrock, sin con_bedrock.sh y sin reserva" % R.ALIAS},
                              **estimacion_cli(tanda, msg)), ensure_ascii=False))
        return
    v = MC.lee_variantes(R.K)
    rv = reserva(tanda, MC.carpeta_bedrock(ens), msg, v["limite_tokens"])
    print(json.dumps({"preparada": str(d), "tanda": tanda, "mensaje_sha": msg["mensaje_sha"],
                      "tokens_estimados": man["tokens_estimados"],
                      "reserva_por_llamada_usd": (rv["por_llamada"] or {}).get("usd"),
                      "reserva": rv["texto"], "con_bedrock_reserva": "%d × %.4f $" % (rv["n"], rv["u"]),
                      "complemento_usd": rv["comp"], "peor_caso_usd": rv["peor_caso_usd"]}, ensure_ascii=False))


def lee_preparacion(ens, tanda):
    d = carpeta(ens, tanda) / "preparacion"
    man = lee_json(d / "manifiesto.json")
    if not isinstance(man, dict):
        para("no hay preparación de %s (%s): primero «prepara»" % (tanda, d))
    f = d / ("mensaje_%s.json" % TANDAS[tanda]["tipo"])
    try:
        if R.sha(f) != man["mensaje_json"]["sha256"]:
            para("el mensaje preparado no casa con su manifiesto")
    except (OSError, KeyError, TypeError) as e:
        para("la preparación de %s no se lee: %s" % (tanda, e))
    msg = lee_json(f)
    comprueba_mensaje(msg, TANDAS[tanda]["tipo"])
    if msg["mensaje_sha"] != man.get("mensaje_sha"):
        para("el mensaje_sha del manifiesto no es el del mensaje")
    return man, msg


def salida_s1_de(sha_lib):
    """La salida de S1 congelada para S3 (M1 a de la recomprobación 3): el info que se apunta en el manifiesto ({"salida_S1":
    {ruta, sha256}, …} o {"salida_S1": None, "aviso": …}). Si existe y no casa con la v2, para."""
    try:
        return R.salida_s1_congelada(sha_lib)[1]
    except R.ErrorSalidaS1 as e:
        para("la salida de S1 congelada: %s" % e)


def rejilla_o_motivo():
    """L1 de la recomprobación 3: la rejilla de objetivos carga con su procedencia (el despliegue y el acta), o el motivo."""
    try:
        OB.carga_rejilla()
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        return "la rejilla de objetivos no carga (L1; no se reserva ni se manda): %s" % e
    return None


def escanea_preparado(tanda, man, msg):
    """M-B: el escáner (plantillas/comprueba_mensajes) sobre el mensaje preparado, antes de mandarlo. → texto de los fallos, o
    None si pasa. En S3, con los nombres de la v2 congelada y, desde la recomprobación 3 (M1 a), con las reglas de la salida
    de S1 congelada: la MISMA que se apuntó al preparar (si no, se para)."""
    v2 = s1 = None
    if clase(tanda) == "S3":
        v2 = contexto(tanda, man).get("v2")
        try:
            s1, info = R.salida_s1_congelada((man.get("liberacion") or {}).get("sha256"))
        except R.ErrorSalidaS1 as e:
            return "la salida de S1 congelada: %s" % e
        if info.get("salida_S1") != (man.get("salida_s1") or {}).get("salida_S1"):
            return ("la salida de S1 congelada no es la que se apuntó al preparar S3 (%s y %s): hay que rehacer la preparación"
                    % (info.get("salida_S1"), (man.get("salida_s1") or {}).get("salida_S1")))
    fallos = R.escanea_mensaje(msg, v2, s1)
    if not fallos:
        return None
    return "; ".join("%s (%s): %s" % (f[0], f[1], f[3]) for f in fallos[:8])


def reserva_tanda(carpeta_cb, msg, limite_salida):
    """(reserva por llamada, lo que con_bedrock.sh reserva por llamada, el complemento). con_bedrock.sh apunta en su fila
    round(N × u, 4) (con_bedrock.sh l.48: redondea a la diezmilésima, también hacia abajo). El complemento es lo que les falta
    a esa fila para la cuenta exacta de las N llamadas de ESTE mensaje (porque su entrada estimada pasa de la de tope.json, o
    sólo por ese redondeo), hacia arriba a la diezmilésima; si no falta nada, 0. Así lo reservado nunca queda por debajo de
    la cuenta (antes se restaba N × u y el redondeo de con_bedrock.sh podía dejarlo hasta 0,00005 $ corto)."""
    _, precios = R.tope_de(carpeta_cb)
    res = R.reserva_por_llamada(precios, tokens_de(msg), limite_salida)
    u = R.u_con_bedrock(precios)
    falta = N * res["usd_exacto"] - round(N * u, 4)
    return res, u, (R.techo4(falta) if falta > 1e-12 else 0.0)


def reserva_tanda_s1c(carpeta_cb, msg, limite_salida):
    """S1c: el PEOR CASO de la tanda, por turnos. Cada episodio hace como mucho TURNOS llamadas; la entrada del turno j es la
    del mensaje más (j − 1) × (lo más que vuelve de un turno del modelo + lo más que ocupa un resultado de la herramienta),
    con el margen del 10 % de reserva_por_llamada, y la salida, la completa de la configuración. → (las reservas de los
    turnos, lo que con_bedrock.sh reserva por llamada, el complemento hasta la cuenta exacta, las llamadas: N × TURNOS)."""
    _, precios = R.tope_de(carpeta_cb)
    base = tokens_de(msg)
    crece = R.CE.MAX_TOKENS_TURNO_S1C + R.CE.MAX_TOKENS_RESULTADO_S1C
    turnos = [R.reserva_por_llamada(precios, base + (j - 1) * crece, limite_salida) for j in range(1, TURNOS + 1)]
    n = N * TURNOS
    u = R.u_con_bedrock(precios)
    falta = N * sum(t["usd_exacto"] for t in turnos) - round(n * u, 4)
    return turnos, u, (R.techo4(falta) if falta > 1e-12 else 0.0), n


def reserva(tanda, carpeta_cb, msg, limite_salida):
    """La reserva de una tanda: {"n": llamadas, "u", "comp", "por_llamada" (S1, S1b, S3) o "turnos" (S1c), "peor_caso_usd",
    "texto"}."""
    if con_herramienta(tanda):
        turnos, u, comp, n = reserva_tanda_s1c(carpeta_cb, msg, limite_salida)
        total = N * sum(t["usd_exacto"] for t in turnos)
        texto = ("el peor caso de la tanda: %d episodios × %d turnos = %d llamadas; la entrada crece de %d a %d tokens por turno "
                 "(el mensaje y, por turno, hasta %d de vuelta del modelo y %d del resultado), con la salida completa (%d): %.4f "
                 "$ por episodio, %.4f $ la tanda" % (N, TURNOS, n, turnos[0]["entrada_reservada"],
                                                      turnos[-1]["entrada_reservada"], R.CE.MAX_TOKENS_TURNO_S1C,
                                                      R.CE.MAX_TOKENS_RESULTADO_S1C, turnos[0]["salida_reservada"],
                                                      total / N, total))
        return {"n": n, "u": u, "comp": comp, "por_llamada": None, "turnos": turnos, "peor_caso_usd": round(total, 6),
                "texto": texto}
    res, u, comp = reserva_tanda(carpeta_cb, msg, limite_salida)
    return {"n": N, "u": u, "comp": comp, "por_llamada": res, "turnos": None, "peor_caso_usd": round(N * res["usd_exacto"], 6),
            "texto": "%s $ por llamada (%s)" % (res["usd"], res["cuenta"])}


def estimacion_cli(tanda, msg):
    """Brazo CLI (I297): la cuenta de la tanda en TOKENS (no hay reserva en dólares). En las unidades de construye.py
    (TOKENS.md; ni Claude ni GPT tienen aquí su tokenizador: orientativo). Con herramienta: N episodios × TURNOS turnos; la
    entrada del turno j es la del mensaje más (j − 1) × (lo más que vuelve un turno + lo más que ocupa un resultado), como en
    reserva_tanda_s1c pero sin el 10 % de margen; el peor caso es que todos los episodios lleguen al último turno."""
    base = tokens_de(msg)
    if con_herramienta(tanda):
        crece = R.CE.MAX_TOKENS_TURNO_S1C + R.CE.MAX_TOKENS_RESULTADO_S1C
        por_ep = [base + (j - 1) * crece for j in range(1, TURNOS + 1)]
        n = N * TURNOS
        peor = N * sum(por_ep)
        tipico = N * sum(por_ep[:3])
        texto = ("como mucho %d llamadas (%d episodios × %d turnos, una sesión de la CLI por episodio); la entrada de un turno "
                 "crece de %d a %d tokens; peor caso de entrada de la tanda ≈ %d tokens (todos los episodios hasta el turno "
                 "%d); con 3 turnos por episodio ≈ %d" % (n, N, TURNOS, por_ep[0], por_ep[-1], peor, TURNOS, tipico))
        return {"llamadas_como_mucho": n, "entrada_peor_caso_tokens": peor, "entrada_3_turnos_tokens": tipico,
                "entrada_primer_turno_tokens": por_ep[0], "entrada_ultimo_turno_tokens": por_ep[-1], "cuenta": texto}
    return {"llamadas_como_mucho": N, "entrada_peor_caso_tokens": N * base,
            "cuenta": "%d llamadas, una sesión cada una; entrada ≈ %d tokens" % (N, N * base)}


def config_cli(ens):
    """La configuración del brazo CLI: en real, la del árbol (relevo/cli/, con su huella fijada en mantle_r3.MODELOS_CLI);
    en el ensayo, <ensayo>/config_prueba/config_cli_<alias>.json. → (ruta, sha256)."""
    if not ens:
        return R.CONFIG_PLENO
    f = Path(ens) / "config_prueba" / ("config_cli_%s.json" % R.ALIAS)
    if not f.is_file():
        para("el ensayo no tiene %s" % f)
    return f, R.sha(f)


# ------------------------------------------------------------------ autorización
def autoriza(tanda, paso, palabras_de):
    ens = MC.ensayo_dir()
    mot = cerrada_a23(ens, tanda, paso) or ancla_enmiendas(tanda, ens) or intento_posterior(ens, tanda)
    if mot:
        para(mot)
    _, msg = lee_preparacion(ens, tanda)
    c = carpeta(ens, tanda)
    salida = c / ("AUTORIZACION_%s.txt" % paso)
    r0 = lee_resultado(ens, tanda, "E0")
    if paso == "E0" and r0 is not None:
        para("E0 de %s ya está hecho (resultado_E0.json)" % tanda)
    if paso == "E1" and (not r0 or r0.get("estado") != "PENDIENTE_E1"):
        para("E1 sólo va tras un E0 sin acuerdo (resultado_E0.json en PENDIENTE_E1)")
    mot = e1_sin_a15(ens, tanda, paso, msg)
    if mot:
        para(mot)
    if R.CLI_T:                                                       # brazo CLI (I297): sin reserva ni tope en dólares
        f_cfg, h_cfg = config_cli(ens)
        try:
            cfg_d = R.CLI.comprueba_config(f_cfg, h_cfg, ens, R.CONFIG_PLENO)[0]
        except R.CLI.ErrorCLI as e:
            para(str(e))
        est = estimacion_cli(tanda, msg)
        n = est["llamadas_como_mucho"]
        try:
            info = R.escribe_autorizacion(
                salida, clave(tanda, paso),
                "%s de C3 %s: %s, RONDA 3, BRAZO EXPLORATORIO POR CLI (I297) (%d llamadas como mucho%s, mensaje_sha %s)" % (
                    paso, tanda, TANDAS[tanda]["que"], n, "" if not con_herramienta(tanda) else
                    ": %d episodios × %d turnos, una sesión por episodio, con la herramienta de evaluación" % (N, TURNOS),
                    msg["mensaje_sha"]),
                R.linea_modelo_cli(cfg_d, h_cfg),
                ["Transporte: %s; sin Bedrock, sin con_bedrock.sh y sin reserva; libro propio %s" % (
                    "CLI de Claude Code (claude -p), el binario de ~/.local/bin/claude sin el lanzador claude-empresa, con "
                    "CLAUDE_CONFIG_DIR fijado y la cuenta comprobada antes de cada llamada" if R.CLI_T == "claude" else
                    "CLI de Codex (codex exec) con su CODEX_HOME propio, DENTRO del encierro de sandbox-exec (perfil "
                    "relevo/cli/codex_encierro.sb con su huella; autoprueba sin modelo antes de la sonda y al arrancar la "
                    "tanda)", R.libro_cli(ens))],
                None, R.palabras(palabras_de), ens, [carpeta(ens, t) for t in TANDAS], tope_linea=R.tope_linea_cli(n))
        except R.Para as e:
            sys.exit("lanza_tanda_c3.py autoriza: %s" % e)
        print("autorización escrita: %s · sha256 %s · sello %s · instante %s · %s%s" % (
            info["ruta"], info["sha256"], info["sello"], info["instante"], info["clave"],
            " · el sí tenía %d líneas: unidas con « / »" % info["lineas_del_si"] if info["lineas_del_si"] > 1 else ""))
        return
    v = MC.lee_variantes(R.K)
    x = v["variantes"][VARIANTE]
    rv = reserva(tanda, MC.carpeta_bedrock(ens), msg, v["limite_tokens"])
    n, u, comp = rv["n"], rv["u"], rv["comp"]
    try:
        crudo = R.palabras(palabras_de)
        info = R.escribe_autorizacion(
            salida, clave(tanda, paso),
            "%s de C3 %s: %s, RONDA 3 (%d llamadas%s, mensaje_sha %s)" % (
                paso, tanda, TANDAS[tanda]["que"], n, "" if not con_herramienta(tanda) else
                " como mucho: %d episodios × %d turnos, con la herramienta de evaluación" % (N, TURNOS), msg["mensaje_sha"]),
            R.linea_modelo("variante «%s»: %s" % (VARIANTE, MC.descripcion_variante(x["decodificacion"], v["limite_tokens"])),
                           x["sha256"]),
            ["Reserva: %s (precios pesimistas de tope.json): con_bedrock.sh reserva %d × %.4f $%s"
             % (rv["texto"], n, u, "" if not comp else " y la orden interna, un complemento de %s $" % comp)],
            "%d llamada(s) en el peor caso%s" % (n, "" if not comp else " (más un complemento de %s $ por la entrada)" % comp),
            crudo, ens, [carpeta(ens, t) for t in TANDAS])
    except R.Para as e:
        sys.exit("lanza_tanda_c3.py autoriza: %s" % e)
    print("autorización escrita: %s · sha256 %s · sello %s · instante %s · %s%s" % (
        info["ruta"], info["sha256"], info["sello"], info["instante"], info["clave"],
        " · el sí tenía %d líneas: unidas con « / »" % info["lineas_del_si"] if info["lineas_del_si"] > 1 else ""))


# ------------------------------------------------------------------ llamar (fuera de con_bedrock.sh: comprobar y lanzar)
def _prepara_llamada(tanda, paso, men_sha, cfg, h, aut):
    ens = MC.ensayo_dir()
    mot = cerrada_a23(ens, tanda, paso)                                               # A23 §1: antes de nada
    if mot:
        para(mot)
    ancla = R.ancla_modelo()                                                          # ADAPTACIÓN OTROS-LLM: antes ancla_kimi
    alias = CM.comprueba_anclas(ancla, R.K, ens)
    if alias != R.ALIAS:
        para("el ancla no es la de %s" % R.ALIAS)                                     # ADAPTACIÓN OTROS-LLM: antes «kimi-k2.5»
    candado = CM.cerrojo(ens if ens else MC.MANTLE)
    carpeta_cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
    con_bedrock = carpeta_cb / "con_bedrock.sh"
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno")
    cfg_uso, h_uso, modo, variante = CM.comprueba_config(ancla, R.K, cfg, h, ens)
    if variante != VARIANTE:
        para("las tandas de C3 van con la variante «%s» (es «%s»)" % (VARIANTE, variante))
    man, msg = lee_preparacion(ens, tanda)
    if men_sha != msg["mensaje_sha"]:
        para("--mensaje-sha no es el del mensaje preparado (%s…)" % msg["mensaje_sha"][:16])
    mot = e1_sin_a15(ens, tanda, paso, msg)
    if mot:
        para(mot)
    mot = escanea_preparado(tanda, man, msg)                                          # M-B: antes de reservar y de mandar
    if mot:
        para("el escáner no pasa el mensaje preparado de %s (no se reserva ni se manda; es un fallo nuestro): %s" % (tanda, mot))
    if clase(tanda) == "S3":                                                          # L1: la rejilla, antes de reservar
        mot = rejilla_o_motivo()
        if mot:
            para(mot)
    c = carpeta(ens, tanda)
    if Path(aut).resolve() != (c / ("AUTORIZACION_%s.txt" % paso)).resolve():
        para("la autorización de %s %s es %s" % (tanda, paso, c / ("AUTORIZACION_%s.txt" % paso)))
    datos, mot = CA.lee(aut)
    if datos is None:
        para("autorización: %s" % mot)
    mot = R.juzga_autorizacion(datos, clave(tanda, paso), h, ["mensaje_sha %s" % msg["mensaje_sha"]], ens)
    if mot:
        para("autorización: %s" % mot)
    h_aut, se_aut, inst_aut = CM.no_usada(datos, carpeta_cb)
    CM.comprueba_sonda_previa((ens / "real") if ens else (R.K / "real"), h_uso, modo, variante)
    salida = c / paso
    if salida.exists():
        para("%s ya existe: una tanda no se reanuda ni se sobrescribe" % salida)
    r0 = lee_resultado(ens, tanda, "E0")
    if paso == "E0" and r0 is not None:
        para("E0 de %s ya está hecho" % tanda)
    if paso == "E1" and (not r0 or r0.get("estado") != "PENDIENTE_E1" or r0.get("mensaje_sha") != msg["mensaje_sha"]):
        para("E1 sólo va tras un E0 sin acuerdo con este mismo mensaje (resultado_E0.json en PENDIENTE_E1)")
    pasa_p, _, mot_p = R.precio_de_tope(carpeta_cb / "tope.json", cfg)           # M1: tope.json manda en los precios
    if not pasa_p:
        para("precio: %s (tope.json manda; PARAR y decírselo a Adrián)" % "; ".join(mot_p))
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens), ancla_enmiendas(tanda, ens),   # 16, 7, las enmiendas
                intento_posterior(ens, tanda)):                                                  # y A4 §5
        if mot:
            para(mot)
    limite = json.loads(Path(cfg).read_text(encoding="utf-8"))["limite_tokens"]
    rv = reserva(tanda, carpeta_cb, msg, limite)
    n_cb, u, comp = rv["n"], rv["u"], rv["comp"]
    tope, _ = R.tope_de(carpeta_cb)
    hecho, _ = R.reservado(carpeta_cb)
    if hecho + n_cb * u + comp > tope + 1e-9:
        para("no cabe en el tope: reservado %.2f $ + esta orden %.2f $ (%d × %.4f $ + complemento %.4f $) > %.2f $. Subir el "
             "tope lo aprueba Adrián en el momento" % (hecho, n_cb * u + comp, n_cb, u, comp, tope))
    motivo = ("Mantle · %s (%s) · C3 %s (RONDA 3: %s) · %s · %d llamada(s)%s · variante %s · mensaje_sha %s · autorización "
              "sha256 %s · sello %s · instante %s · %s%s" % (
                  alias, ancla["modelo"], tanda, TANDAS[tanda]["que"], paso, n_cb,
                  "" if not comp else " (y un complemento de %s $ que apunta la orden interna: lo que le falta a esta fila "
                                      "para la cuenta exacta)" % comp,
                  variante, msg["mensaje_sha"], h_aut, se_aut, inst_aut, MC.hora(), " · ENSAYO EN SECO" if ens else ""))
    logs = c / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / ("lanza_%s_%s_%s.log" % (tanda, paso, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    cabecera = ("inicio %s · %s · C3 %s %s · %s · %s · reserva %d × %.4f $ + complemento %s $ (por llamada, con este mensaje: %s $) "
                "· llevamos %.2f de %.2f $" % (MC.hora(), alias, tanda, paso, "ENSAYO (modo prueba, copia de con_bedrock)" if ens
                                              else "REAL (Bedrock, punto mantle)", con_bedrock, n_cb, u, comp,
                                              (rv["por_llamada"] or (rv["turnos"] or [{}])[-1]).get("usd"), hecho, tope))
    dentro = [R.PY, "-I", "-B", str(Path(__file__).resolve()), "_dentro", tanda, paso, str(cfg_uso), h_uso, modo,
              str(Path(aut).resolve()), h_aut, se_aut, str(n_cb), repr(comp)]
    todo = [str(con_bedrock), "--llamadas", str(n_cb), "--motivo", motivo, "/usr/bin/nice", "-n", "15"] + dentro
    return candado, todo, log, cabecera, ens


def _prepara_llamada_cli(tanda, paso, men_sha, cfg, h, aut):
    """Brazo CLI (I297): las mismas comprobaciones que _prepara_llamada sin nada de Bedrock (ni ancla de mantle, ni tope, ni
    reserva, ni con_bedrock.sh). El cerrojo es el de tandas/real del árbol (nunca c2c3_mantle). La autorización se marca
    usada con una fila «inicio» del libro propio, apuntada al final, tras todas las comprobaciones; la orden interna sólo
    corre si esa es la última fila de inicio. → (cerrojo, orden interna, log, cabecera, ens)."""
    ens = MC.ensayo_dir()
    mot = cerrada_a23(ens, tanda, paso)
    if mot:
        para(mot)
    candado = CM.cerrojo(raiz(ens) / "real")
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno")
    try:
        cfg_d, cfg_uso, h_uso, modo = R.CLI.comprueba_config(cfg, h, ens, R.CONFIG_PLENO)
        aut_enc = R.CLI.autoprueba_encierro(cfg_d, ens)          # Codex: el encierro, sin modelo, antes de nada
    except R.CLI.ErrorCLI as e:
        para(str(e))
    man, msg = lee_preparacion(ens, tanda)
    if men_sha != msg["mensaje_sha"]:
        para("--mensaje-sha no es el del mensaje preparado (%s…)" % msg["mensaje_sha"][:16])
    mot = e1_sin_a15(ens, tanda, paso, msg)
    if mot:
        para(mot)
    mot = escanea_preparado(tanda, man, msg)
    if mot:
        para("el escáner no pasa el mensaje preparado de %s (no se manda; es un fallo nuestro): %s" % (tanda, mot))
    if clase(tanda) == "S3":
        mot = rejilla_o_motivo()
        if mot:
            para(mot)
    c = carpeta(ens, tanda)
    if Path(aut).resolve() != (c / ("AUTORIZACION_%s.txt" % paso)).resolve():
        para("la autorización de %s %s es %s" % (tanda, paso, c / ("AUTORIZACION_%s.txt" % paso)))
    datos, mot = CA.lee(aut)
    if datos is None:
        para("autorización: %s" % mot)
    mot = R.juzga_autorizacion(datos, clave(tanda, paso), h_uso, ["mensaje_sha %s" % msg["mensaje_sha"]], ens)
    if mot:
        para("autorización: %s" % mot)
    try:
        h_aut, se_aut, inst_aut = R.no_usada_cli(datos, ens)
        ancla = R.sonda_vigente(ens, h_uso, cfg_d)
    except R.Para as e:
        para(str(e))
    salida = c / paso
    if salida.exists():
        para("%s ya existe: una tanda no se reanuda ni se sobrescribe" % salida)
    r0 = lee_resultado(ens, tanda, "E0")
    if paso == "E0" and r0 is not None:
        para("E0 de %s ya está hecho" % tanda)
    if paso == "E1" and (not r0 or r0.get("estado") != "PENDIENTE_E1" or r0.get("mensaje_sha") != msg["mensaje_sha"]):
        para("E1 sólo va tras un E0 sin acuerdo con este mismo mensaje (resultado_E0.json en PENDIENTE_E1)")
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens), ancla_enmiendas(tanda, ens),
                intento_posterior(ens, tanda)):
        if mot:
            para(mot)
    n = estimacion_cli(tanda, msg)["llamadas_como_mucho"]
    logs = c / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / ("lanza_%s_%s_%s.log" % (tanda, paso, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    cabecera = ("inicio %s · %s · C3 %s %s · %s · BRAZO CLI EXPLORATORIO (I297): %s, modelo pedido %s, ancla de la sonda %s · "
                "sin Bedrock ni reserva · como mucho %d llamadas" % (
                    MC.hora(), R.ALIAS, tanda, paso, "ENSAYO (CLI falsa)" if ens else "REAL", cfg_d["ejecutable"],
                    cfg_d["modelo"], ancla or "(la CLI no lo dice)", n))
    R.CLI.apunta(R.libro_cli(ens), {"tipo": "inicio", "tanda": tanda, "paso": paso, "autorizacion_sha256": h_aut,
                                    "sello": se_aut, "instante": inst_aut, "config_sha256": h_uso,
                                    "modelo_pedido": cfg_d["modelo"], "modelo_ancla": ancla, "mensaje_sha": msg["mensaje_sha"],
                                    "llamadas_como_mucho": n, "ensayo_en_seco": ens is not None,
                                    "autoprueba_encierro": aut_enc})
    dentro = ["/usr/bin/nice", "-n", "15", R.PY, "-I", "-B", str(Path(__file__).resolve()), "_dentro_cli", tanda, paso,
              str(cfg_uso), h_uso, modo, str(Path(aut).resolve()), h_aut, se_aut, ancla or "-"]
    return candado, dentro, log, cabecera, ens


def llama(tanda, paso, men_sha, cfg, h, aut):
    try:
        _candado, todo, log, cabecera, ens = (_prepara_llamada_cli if R.CLI_T else _prepara_llamada)(   # noqa: F841
            tanda, paso, men_sha, cfg, h, aut)
    except SystemExit:
        raise
    except R.Para as e:
        para(str(e))
    except Exception as e:                                         # noqa: BLE001  (nada reservado todavía)
        para("error inesperado antes de reservar (%s: %s)" % (type(e).__name__, str(e)[:300]))
    env = {k: v for k, v in os.environ.items() if k not in R.QUITAR_ENTORNO}
    with open(log, "a", encoding="utf-8") as L:
        def di(t):
            print(t, flush=True)
            L.write(t + "\n")
            L.flush()
        di(cabecera)
        p = subprocess.Popen(todo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        try:
            for linea in p.stdout:
                if "bearer" in linea.lower():
                    continue
                di(linea.rstrip("\n"))
        except KeyboardInterrupt:
            di("Ctrl-C: se espera a que acabe la orden interna")
        rc = p.wait()
        di("fin de las llamadas %s rc=%d" % (MC.hora(), rc))
        if not (carpeta(ens, tanda) / paso / "corrida.json").exists():
            di("no se llamó (con_bedrock.sh se negó o la orden interna no arrancó): no hay nada que validar")
            sys.exit(rc or 3)
        try:
            res = valida_y_consensua(ens, tanda, paso, rc_dentro=rc, escribe=True)
        except R.Para as e:
            di("NO se pudo validar: %s" % e)
            sys.exit(4)
        di(json.dumps(resumen(res), ensure_ascii=False))
    sys.exit(0 if rc == 0 and res["estado"] in ("CONGELADA", "PENDIENTE_E1", "FALLIDA") else (rc or 4))


# ------------------------------------------------------------------ dentro de con_bedrock.sh: las 5 llamadas
def dentro(tanda, paso, cfg_uso, h_uso, modo, aut, h_aut, se_aut, n_cb, comp):
    global para
    quien = "lanza_tanda_c3.py (dentro de con_bedrock.sh)"
    CM._QUIEN[0] = quien
    para = lambda m: R.para_dentro(quien, m)                       # noqa: E731  (dentro ya hay reserva: no «NO se lanza»)
    ens = MC.ensayo_dir()
    carpeta_cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
    mot = R.comprueba_dentro(carpeta_cb, h_aut, se_aut, int(n_cb), ens)
    if mot:
        R.para_dentro(quien, mot)
    if R.sha(aut) != h_aut or R.sha(cfg_uso) != h_uso or modo != ("prueba" if ens else "real"):
        R.para_dentro(quien, "la autorización, la configuración o el modo no son los que comprobó el lanzador")
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens), ancla_enmiendas(tanda, ens)):
        if mot:
            R.para_dentro(quien, mot)
    man, msg = lee_preparacion(ens, tanda)
    mot = escanea_preparado(tanda, man, msg)                                          # M-B: otra vez, ya dentro, antes de llamar
    if mot:
        R.para_dentro(quien, "el escáner no pasa el mensaje de %s: no se manda (%s)" % (tanda, mot))
    if clase(tanda) == "S3":
        mot = rejilla_o_motivo()
        if mot:
            R.para_dentro(quien, mot)
    salida = carpeta(ens, tanda) / paso
    if salida.exists():
        R.para_dentro(quien, "%s ya existe" % salida)
    limite = json.loads(Path(cfg_uso).read_text(encoding="utf-8"))["limite_tokens"]
    rv = reserva(tanda, carpeta_cb, msg, limite)
    comp_aqui = rv["comp"]
    if rv["n"] != int(n_cb):
        R.para_dentro(quien, "las llamadas reservadas (%s) no son las de esta tanda (%d)" % (n_cb, rv["n"]))
    if abs(comp_aqui - float(comp)) > 1e-9:
        R.para_dentro(quien, "el complemento de la reserva no es el que calculó el lanzador (%s y %s $)" % (comp, comp_aqui))
    if comp_aqui > 0:
        cabe, hecho, tope = R.apunta_fila(carpeta_cb, comp_aqui, (
            "Mantle · %s (%s) · C3 %s · %s · COMPLEMENTO de la reserva: lo que le falta a la fila de con_bedrock.sh para la "
            "cuenta exacta (%s; la entrada estimada del mensaje, la que crece con los turnos o el redondeo de esa fila) · "
            "mensaje_sha %s · autorización sha256 %s · sello %s · %s%s" % (R.ALIAS, R.MODELO, tanda, paso, rv["texto"],
                                                                          msg["mensaje_sha"], h_aut, se_aut, MC.hora(),
                                                                          " · ENSAYO EN SECO" if ens else "")), llamadas=0)
        if not cabe:
            R.para_dentro(quien, "el complemento de %s $ no cabe en el tope (reservado %.4f de %.2f $): no se llama" %
                          (comp_aqui, hecho, tope))
    try:
        salida.mkdir()                                              # si ya existe, no se pisa
    except FileExistsError:
        R.para_dentro(quien, "%s ya existe" % salida)
    info = {"tanda": tanda, "paso": paso, "en_curso": True, "inicio": MC.hora(), "pid": os.getpid(), "n_llamadas": rv["n"],
            "mensaje_sha": msg["mensaje_sha"], "preparacion_manifiesto_sha256": R.sha(carpeta(ens, tanda) / "preparacion" /
                                                                                      "manifiesto.json"),
            "config": {"ruta": str(cfg_uso), "sha256": h_uso, "modo": modo},
            "autorizacion": {"ruta": str(aut), "sha256": h_aut, "sello": se_aut},
            "llamadas_reservadas_en_con_bedrock": int(n_cb), "complemento_usd": comp_aqui,
            "separacion_razonamiento": "llamada_k.txt lleva sólo la respuesta final; el razonamiento, íntegro y sin leer, en "
                                       "razonamiento/"}
    R.escribe_json(salida / "corrida.json", info)
    L = R.Llamador(cfg_uso, h_uso, modo, salida / ("transporte_%s_%s.jsonl" % (tanda, paso)))
    mensajes = R.construye().mensajes_api(msg)
    precios = R.tope_de(carpeta_cb)[1]
    if con_herramienta(tanda):                                   # S1c: los episodios con la herramienta (enmienda A4)
        info["herramienta"] = {"max_evaluaciones": MAX_EVAL, "turnos_por_episodio": TURNOS, "reserva": rv["texto"],
                               "multiturno": "los mensajes del modelo vuelven como «assistant» (sólo su contenido final)"}
        R.escribe_json(salida / "corrida.json", info)
        estados, excesos, parada, episodios = episodios_s1c(L, msg, salida, ens, carpeta_cb, precios, rv["turnos"], tanda,
                                                             paso, h_aut, se_aut)
        info.update(en_curso=False, fin=MC.hora(), estados=estados, excesos=excesos, parada=parada, episodios=episodios)
        R.escribe_json(salida / "corrida.json", info)
        if parada:
            sys.exit(5)
        return
    res_ll = rv["por_llamada"]
    estados, excesos, parada = [], [], None
    for k in range(1, N + 1):
        t0 = MC.hora()
        reg, sep = L.llama(mensajes)
        t1 = MC.hora()
        g = L.guarda(salida / "razonamiento", "llamada_%d" % k, sep, salida / ("llamada_%d.txt" % k))
        reg.update(k=k, inicio=t0, fin=t1, mensaje_sha=msg["mensaje_sha"], separacion=g)
        R.escribe_json(salida / ("llamada_%d.json" % k), reg)
        estados.append(reg["estado"])
        print(json.dumps({"k": k, "estado": reg["estado"], "modelo": reg["modelo_devuelto"], "finish": reg["finish"],
                          "tokens_in": reg["tokens_in"], "tokens_out": reg["tokens_out"], "separacion": g["estado"]},
                         ensure_ascii=False), flush=True)
        extra = R.exceso_de_tokens(precios, res_ll, reg["tokens_in"], reg["tokens_out"])     # L7
        if extra > 0:
            cabe, hecho, tope = R.apunta_fila(carpeta_cb, extra, (
                "Mantle · %s (%s) · C3 %s · %s · COMPLEMENTO de la llamada %d: los tokens reales pasan de los reservados · "
                "mensaje_sha %s · autorización sha256 %s · sello %s · %s%s" % (R.ALIAS, R.MODELO, tanda, paso, k,
                                                                             msg["mensaje_sha"], h_aut, se_aut, MC.hora(),
                                                                             " · ENSAYO EN SECO" if ens else "")), llamadas=0)
            excesos.append({"k": k, "usd": extra, "cabe": cabe})
            if not cabe:
                parada = "el exceso de la llamada %d (%.4f $) no cabe en el tope (reservado %.4f de %.2f $): no se llama más" % (
                    k, extra, hecho, tope)
                print(json.dumps({"parada": parada}, ensure_ascii=False), flush=True)
                break
    info.update(en_curso=False, fin=MC.hora(), estados=estados, excesos=excesos, parada=parada)
    R.escribe_json(salida / "corrida.json", info)
    if parada:
        sys.exit(5)


def dentro_cli(tanda, paso, cfg_uso, h_uso, modo, aut, h_aut, se_aut, ancla):
    """Brazo CLI (I297): la orden interna. Las mismas comprobaciones que dentro() menos las de Bedrock; en su lugar, que la
    última fila de inicio del libro propio sea la de esta autorización. Después, la tanda con el Llamador de la CLI."""
    global para
    quien = "lanza_tanda_c3.py (_dentro_cli, brazo CLI)"
    CM._QUIEN[0] = quien

    def para_cli(m):
        print("%s: NO arranca (no se ha llamado a nada): %s" % (quien, m), file=sys.stderr)
        sys.exit(3)
    para = para_cli
    if not R.CLI_T:
        para_cli("_dentro_cli es del brazo CLI y este árbol (%s) es de mantle" % R.ALIAS)
    ens = MC.ensayo_dir()
    mot = R.comprueba_dentro_cli(ens, h_aut, se_aut)
    if mot:
        para_cli(mot)
    try:
        cfg_d, _, h2, modo2 = R.CLI.comprueba_config(cfg_uso, h_uso, ens, R.CONFIG_PLENO)
        aut_enc = R.CLI.autoprueba_encierro(cfg_d, ens)          # Codex: el encierro otra vez, al arrancar la tanda
    except R.CLI.ErrorCLI as e:
        para_cli(str(e))
    if R.sha(aut) != h_aut or modo2 != modo or modo != ("prueba" if ens else "real"):
        para_cli("la autorización, la configuración o el modo no son los que comprobó el lanzador")
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens), ancla_enmiendas(tanda, ens)):
        if mot:
            para_cli(mot)
    man, msg = lee_preparacion(ens, tanda)
    mot = escanea_preparado(tanda, man, msg)
    if mot:
        para_cli("el escáner no pasa el mensaje de %s: no se manda (%s)" % (tanda, mot))
    if clase(tanda) == "S3":
        mot = rejilla_o_motivo()
        if mot:
            para_cli(mot)
    salida = carpeta(ens, tanda) / paso
    try:
        salida.mkdir()
    except FileExistsError:
        para_cli("%s ya existe" % salida)
    est = estimacion_cli(tanda, msg)
    info = {"tanda": tanda, "paso": paso, "en_curso": True, "inicio": MC.hora(), "pid": os.getpid(),
            "n_llamadas": est["llamadas_como_mucho"], "mensaje_sha": msg["mensaje_sha"],
            "preparacion_manifiesto_sha256": R.sha(carpeta(ens, tanda) / "preparacion" / "manifiesto.json"),
            "config": {"ruta": str(cfg_uso), "sha256": h_uso, "modo": modo},
            "autorizacion": {"ruta": str(aut), "sha256": h_aut, "sello": se_aut},
            "brazo_cli": {"que": "EXPLORATORIO (I297): sin Bedrock, sin con_bedrock.sh, sin reserva", "transporte": R.CLI_T,
                          "ejecutable": cfg_d["ejecutable"], "modelo_pedido": cfg_d["modelo"],
                          "modelo_ancla_de_la_sonda": None if ancla == "-" else ancla, "libro": str(R.libro_cli(ens)),
                          "directorio_trabajo": cfg_d["directorio_trabajo"],
                          "encierro": cfg_d.get("encierro"), "autoprueba_encierro": aut_enc,
                          "historia": "una sesión de la CLI por episodio: el turno 1 la abre y los siguientes la continúan"},
            "separacion_razonamiento": "llamada_k.txt lleva sólo la respuesta final; lo crudo de cada invocación de la CLI, "
                                       "sin leer, en razonamiento/cli_NNN.*"}
    R.escribe_json(salida / "corrida.json", info)
    try:
        L = R.CLI.Llamador(cfg_d, ens, salida / "razonamiento", R.libro_cli(ens), "%s %s" % (tanda, paso),
                           modelo_ancla=None if ancla == "-" else ancla, autoprueba=aut_enc)
    except R.CLI.ErrorCLI as e:
        info.update(en_curso=False, fin=MC.hora(), parada="no arranca el Llamador de la CLI: %s" % e)
        R.escribe_json(salida / "corrida.json", info)
        sys.exit(5)
    if con_herramienta(tanda):
        info["herramienta"] = {"max_evaluaciones": MAX_EVAL, "turnos_por_episodio": TURNOS, "cuenta": est["cuenta"],
                               "multiturno": "los mensajes del modelo vuelven como «assistant» (sólo su contenido final), "
                                             "dentro de la misma sesión de la CLI"}
        R.escribe_json(salida / "corrida.json", info)
        try:
            estados, excesos, parada, episodios = episodios_s1c(L, msg, salida, ens, None, None, None, tanda, paso, h_aut,
                                                                se_aut)
        except R.CLI.ErrorCLI as e:
            estados, excesos, parada, episodios = [], [], "fallo NUESTRO del Llamador de la CLI: %s" % e, []
        info.update(en_curso=False, fin=MC.hora(), estados=estados, excesos=excesos, parada=parada, episodios=episodios)
        R.escribe_json(salida / "corrida.json", info)
        if parada:
            sys.exit(5)
        return
    mensajes = R.construye().mensajes_api(msg)
    estados, parada = [], None
    for k in range(1, N + 1):
        t0 = MC.hora()
        try:                                    # I299 (14-dic): la guarda y el encierro, otra vez antes de CADA llamada; si
            reg, sep = L.llama(mensajes)        # se niegan, no se llama y la tanda para (como en los episodios), sin traza
        except R.CLI.ErrorCLI as e:
            parada = "la llamada %d: la guarda del brazo CLI no deja llamar (%s): no se llama y la tanda para" % (k, str(e)[:200])
            print(json.dumps({"parada": parada}, ensure_ascii=False), flush=True)
            break
        t1 = MC.hora()
        g = L.guarda(salida / "razonamiento", "llamada_%d" % k, sep, salida / ("llamada_%d.txt" % k))
        reg.update(k=k, inicio=t0, fin=t1, mensaje_sha=msg["mensaje_sha"], separacion=g)
        R.escribe_json(salida / ("llamada_%d.json" % k), reg)
        estados.append(reg["estado"])
        print(json.dumps({"k": k, "estado": reg["estado"], "modelo": reg["modelo_devuelto"], "finish": reg["finish"],
                          "tokens_in": reg["tokens_in"], "tokens_out": reg["tokens_out"], "separacion": g["estado"]},
                         ensure_ascii=False), flush=True)
        if reg.get("parar"):
            parada = "la llamada %d: %s (brazo CLI): la tanda para" % (k, reg["parar"])
            break
    info.update(en_curso=False, fin=MC.hora(), estados=estados, excesos=[], parada=parada)
    R.escribe_json(salida / "corrida.json", info)
    if parada:
        sys.exit(5)


def fallo_nuestro(salida, k, j, n, donde, error):
    """A6: un fallo de la maquinaria durante un episodio (no del modelo). Se apunta (la clase y el sitio, nunca el mensaje) y la
    tanda se para: no se manda nada más al modelo. → el motivo de la parada."""
    R.escribe_json(salida / ("episodio_%d_turno_%d_fallo_nuestro.json" % (k, j)),
                   {"k": k, "turno": j, "evaluacion": n, "donde": donde, "error": error, "cuando": MC.hora()})
    return ("fallo NUESTRO %s en el episodio %d, turno %d (%s): no se manda nada al modelo y se para la tanda (enmienda A6)"
            % (donde, k, j, error))


def episodios_s1c(L, msg, salida, ens, carpeta_cb, precios, turnos_res, tanda, paso, h_aut, se_aut):
    """S1c y S1d (enmiendas A4 y A6): las N respuestas, cada una un EPISODIO por turnos con la herramienta de evaluación. Un
    fallo NUESTRO (una excepción inesperada al leer el turno o dentro de la herramienta: A6) para la tanda con «parada» y no se
    le manda nada al modelo; queda apuntado en episodio_k_turno_j_fallo_nuestro.json (la clase y el sitio). Por episodio k:
    turno j, una llamada con la conversación (el sistema, el usuario y, por turno anterior, el contenido FINAL del modelo como
    «assistant» y el resultado de la herramienta como «user»); el razonamiento de cada turno, aparte y sin leer. El modelo
    devuelve {"accion": "evaluar", "candidato"} o {"accion": "final", "respuesta"}. Como mucho MAX_EVAL evaluaciones; el turno
    TURNOS sólo vale si es la final. Un episodio sin final válida es «sin salida», con su código: transporte_*, otro_modelo,
    finish_*, razonamiento_sin_separar, turno_mal_formado, turno_largo (lo que vuelve de un turno pasa de lo reservado) o
    sin_final. Deja por episodio llamada_k.json (su resumen) y, si hay final, llamada_k.txt (la respuesta final): lo que lee
    salidas_de, como en S1. → (estados, excesos, parada, episodios)."""
    from comun import herramienta_s1 as H
    K_ = R.construye()
    ctx = H.contexto(K_.liberacion_v1()[0], R.eventos("S1"), R.eventos("TB"), liston_s1(tanda), regla=regla_s1(tanda),
                     tabla_ids=K_.tabla_ids("S1") if (msg["procedencia"].get("ids_cortos") or {}).get("S1") else None,
                     minimo_zona=minimo_zona(tanda))                  # A15: la herramienta, con la misma regla
    mensajes0 = K_.mensajes_api(msg)
    estados, excesos, parada, episodios = [], [], None, []
    for k in range(1, N + 1):
        conv, evals, codigo, final_txt, ultimo, tin, tout, ficheros = list(mensajes0), 0, None, None, {}, 0, 0, []
        j = 0
        for j in range(1, TURNOS + 1):
            pref = "episodio_%d_turno_%d" % (k, j)
            t0 = MC.hora()
            reg, sep = L.llama(conv)
            t1 = MC.hora()
            g = L.guarda(salida / "razonamiento", pref, sep, salida / (pref + ".txt"))
            reg.update(k=k, turno=j, inicio=t0, fin=t1, mensaje_sha=msg["mensaje_sha"], separacion=g,
                       mensajes_enviados=len(conv), roles=[m["role"] for m in conv])
            R.escribe_json(salida / (pref + ".json"), reg)
            ficheros.append(pref + ".json")
            ultimo = reg
            tin += reg["tokens_in"] or 0
            tout += reg["tokens_out"] or 0
            print(json.dumps({"k": k, "turno": j, "estado": reg["estado"], "modelo": reg["modelo_devuelto"],
                              "finish": reg["finish"], "tokens_in": reg["tokens_in"], "tokens_out": reg["tokens_out"],
                              "separacion": g["estado"]}, ensure_ascii=False), flush=True)
            if reg.get("parar"):                                 # brazo CLI (I297): pidió una herramienta o cambió el modelo
                codigo = reg["parar"]
                parada = ("el episodio %d, turno %d: %s (brazo CLI): no se manda nada más y la tanda para"
                          % (k, j, reg["parar"]))
                break
            extra = (R.exceso_de_tokens(precios, turnos_res[j - 1], reg["tokens_in"], reg["tokens_out"])   # L7, por turno
                     if precios is not None else 0)                          # brazo CLI: sin reserva, sin complemento
            if extra > 0:
                cabe, hecho, tope = R.apunta_fila(carpeta_cb, extra, (
                    "Mantle · %s (%s) · C3 %s · %s · COMPLEMENTO del episodio %d, turno %d: los tokens reales pasan de los "
                    "reservados · mensaje_sha %s · autorización sha256 %s · sello %s · %s%s" % (
                        R.ALIAS, R.MODELO, tanda, paso, k, j, msg["mensaje_sha"], h_aut, se_aut, MC.hora(),
                        " · ENSAYO EN SECO" if ens else "")), llamadas=0)
                excesos.append({"k": k, "turno": j, "usd": extra, "cabe": cabe})
                if not cabe:
                    parada = "el exceso del episodio %d, turno %d (%.4f $) no cabe en el tope (reservado %.4f de %.2f $): no se " \
                             "llama más" % (k, j, extra, hecho, tope)
                    codigo = codigo or "parada"
                    break
            if reg["estado"] != "OK":
                codigo = "transporte_%s" % reg["estado"]
            elif not reg["modelo_admitido"]:
                codigo = "otro_modelo"
            elif reg["finish"] != "stop":
                codigo = "finish_%s" % reg["finish"]
            elif g["estado"] != "OK" or sep["respuesta"] is None:
                codigo = "razonamiento_sin_separar"
            if codigo:
                break
            contenido = sep["respuesta"]
            try:
                obj = CC.parsea_objeto(contenido, tolerante=lector_a11(tanda))
            except (SQ.Rechazo, ValueError, TypeError):
                obj = None
            except Exception as e:                                # noqa: BLE001  (A6: un fallo nuestro para la tanda)
                parada = fallo_nuestro(salida, k, j, None, "al leer el turno", H.describe_error(e))
                codigo = "parada"
                break
            accion = obj.get("accion") if isinstance(obj, dict) else None
            if lector_a11(tanda) and accion in ("final", "evaluar"):      # A11 §4: las claves de más se ignoran
                obj = {k_: obj[k_] for k_ in ("accion", "respuesta" if accion == "final" else "candidato") if k_ in obj}
            if accion == "final" and set(obj) == {"accion", "respuesta"}:
                final_txt, codigo = json.dumps(obj["respuesta"], ensure_ascii=False), "OK"
                break
            if accion != "evaluar" or set(obj) != {"accion", "candidato"}:
                codigo = "turno_mal_formado"
                break
            if j == TURNOS:                                          # tras la 8.ª evaluación sólo vale la final
                codigo = "sin_final"
                break
            if K_.estima_tokens(contenido) > R.CE.MAX_TOKENS_TURNO_S1C:
                codigo = "turno_largo"
                break
            evals += 1
            try:
                res = H.evalua(obj["candidato"], ctx)
                texto = K_.mensaje_resultado_herramienta(res, evals, MAX_EVAL)
                fallos = R.escanea_herramienta(texto, evals, MAX_EVAL)   # A4 §2: también los resultados, antes de mandarlos
            except Exception as e:                                # noqa: BLE001  (A6: un fallo NUESTRO dentro de la herramienta
                parada = fallo_nuestro(salida, k, j, evals, "en la herramienta", H.describe_error(e))   # para la tanda y
                codigo = "parada"                                 # nunca va al modelo como «esquema»
                break
            if fallos:
                parada = ("el escáner no pasa el resultado de la herramienta del episodio %d, evaluación %d (es un fallo nuestro, "
                          "no del modelo): no se manda y se para la tanda (%s)" % (k, evals, fallos[:3]))
                codigo = "parada"
                break
            R.escribe_json(salida / ("episodio_%d_herramienta_%d.json" % (k, evals)),
                           {"k": k, "evaluacion": evals, "turno": j, "resultado": res,
                            "mensaje_sha256": R.sha_bytes(texto.encode("utf-8"))})
            conv = conv + [{"role": "assistant", "content": contenido}, {"role": "user", "content": texto}]
        meta = {"k": k, "estado": "OK" if codigo == "OK" else "EPISODIO", "modelo_devuelto": ultimo.get("modelo_devuelto"),
                "modelo_admitido": ultimo.get("modelo_admitido"), "finish": ultimo.get("finish"), "tokens_in": tin,
                "tokens_out": tout, "separacion": {"estado": "OK" if final_txt is not None else "NO_APLICA",
                                                   "respuesta_sha256": None},
                "episodio": {"codigo": codigo or "sin_final", "turnos": j, "evaluaciones": evals, "ficheros": ficheros}}
        if final_txt is not None:
            meta["separacion"]["respuesta_sha256"] = R.escribe_exclusivo(salida / ("llamada_%d.txt" % k),
                                                                        final_txt.encode("utf-8"))
        R.escribe_json(salida / ("llamada_%d.json" % k), meta)
        estados.append(meta["episodio"]["codigo"])
        episodios.append(meta["episodio"])
        print(json.dumps({"episodio": k, "codigo": meta["episodio"]["codigo"], "turnos": j, "evaluaciones": evals},
                         ensure_ascii=False), flush=True)
        if parada:
            print(json.dumps({"parada": parada}, ensure_ascii=False), flush=True)
            break
    return estados, excesos, parada, episodios


# ------------------------------------------------------------------ validación, consenso y congelación
def contexto(tanda, man):
    K_ = R.construye()
    if clase(tanda) == "S1":
        ev = R.eventos("S1")
        if minimo_s1(tanda) == R.CE.MIN_PERMITIDOS_S1 and len(ev) != R.CE.N_EVENTOS_S1:
            raise R.Para("el mínimo de %d es el de los %d eventos de S1 (enmienda A5) y aquí hay %d"
                         % (R.CE.MIN_PERMITIDOS_S1, R.CE.N_EVENTOS_S1, len(ev)))
        return {"v1": K_.liberacion_v1()[0], "S1": ev, "TB": R.eventos("TB"), "minimo": minimo_s1(tanda),
                "theta": liston_s1(tanda), "regla": regla_s1(tanda), "minimo_zona": minimo_zona(tanda)}
    lib = man.get("liberacion") or {}
    try:
        v2, _ = K_.lee_json_fijado(lib.get("ruta"), lib.get("sha256"), "liberación v2")
    except K_.ErrorMontaje as e:
        raise R.Para(str(e))
    return {"v2": v2, "S3": R.eventos("S3"), "v2_sha": lib.get("sha256")}


def valida_una(tanda, obj, ctx):
    if clase(tanda) == "S1":
        return SQ.valida_salida_s1(obj, ctx["v1"], ctx["S1"], ctx["TB"], minimo=ctx["minimo"], theta=ctx["theta"],
                                   regla=ctx["regla"], ignora_claves_de_mas=lector_a11(tanda),
                                   minimo_zona=ctx.get("minimo_zona"))
    return SQ.valida_salida_s3(obj, ctx["v2"], ctx["S3"], ignora_claves_de_mas=lector_a11(tanda))


def salidas_de(ens, tanda, paso, msg, ctx):
    """Las 5 salidas de un paso, para el consenso, con un código por llamada. Sólo lee llamada_k.json y llamada_k.txt."""
    d = carpeta(ens, tanda) / paso
    ids = (msg["procedencia"].get("ids_cortos") or {}).get(clase(tanda))
    K_ = R.construye()
    if ids is not None and CC.huella(K_.tabla_ids(clase(tanda))) != ids:
        raise R.Para("la tabla de ids cortos de %s ya no es la del mensaje: no se puede traducir la evidencia" % tanda)
    out = []
    for k in range(1, N + 1):
        meta = lee_json(d / ("llamada_%d.json" % k))
        fila = {"paso": paso, "k": k, "codigo_llamada": None, "codigo": None, "salida": None, "modelo": None, "finish": None,
                "tokens_in": None, "tokens_out": None, "respuesta_sha256": None}
        out.append(fila)
        if not isinstance(meta, dict):
            fila.update(codigo_llamada="sin_registro", codigo="sin_salida")
            continue
        fila.update(modelo=meta.get("modelo_devuelto"), finish=meta.get("finish"), tokens_in=meta.get("tokens_in"),
                    tokens_out=meta.get("tokens_out"), respuesta_sha256=(meta.get("separacion") or {}).get("respuesta_sha256"))
        ep = meta.get("episodio")
        if isinstance(ep, dict):                                     # S1c: el episodio decide (su código, o OK con su final)
            fila["episodio"] = {k_: ep.get(k_) for k_ in ("codigo", "turnos", "evaluaciones")}
            cl = "OK" if ep.get("codigo") == "OK" and meta.get("estado") == "OK" else str(ep.get("codigo"))
        elif meta.get("estado") != "OK":
            cl = "transporte_%s" % meta.get("estado")
        elif not meta.get("modelo_admitido"):
            cl = "otro_modelo"
        elif meta.get("finish") != "stop":
            cl = "finish_%s" % meta.get("finish")
        elif (meta.get("separacion") or {}).get("estado") != "OK":
            cl = "razonamiento_sin_separar"
        else:
            cl = "OK"
        fila["codigo_llamada"] = cl
        if cl != "OK":
            fila["codigo"] = "sin_salida"
            continue
        try:
            txt = (d / ("llamada_%d.txt" % k)).read_text(encoding="utf-8")
        except OSError:
            fila.update(codigo_llamada="sin_respuesta", codigo="sin_salida")
            continue
        if R.sha_bytes(txt.encode("utf-8")) != fila["respuesta_sha256"]:
            fila.update(codigo_llamada="respuesta_cambiada", codigo="sin_salida")
            continue
        try:
            obj = CC.parsea_objeto(txt, tolerante=lector_a11(tanda))
        except SQ.Rechazo as r:
            fila.update(codigo=r.codigo, salida=txt)
            continue
        if ids is not None:                                   # revisión en contra de S3, hallazgo 1: dentro del try. Lo
            try:                                              # que venga del CONTENIDO (tipo, forma, hondura) da código
                obj = K_.traduce_evidencia(obj, clase(tanda))
            except SQ.FORMA_INESPERADA as e:
                fila.update(codigo="esquema", salida=txt, detalle="la evidencia no se traduce (%s)" % type(e).__name__)
                continue
        fila["salida"] = obj
        try:
            valida_una(tanda, obj, ctx)
            fila["codigo"] = "OK"
        except SQ.Rechazo as r:
            fila["codigo"] = r.codigo
        except Exception as e:                                # noqa: BLE001  A11 §3 (hallazgo 2): lo que no es un Rechazo
            raise R.Para("defecto NUESTRO al validar la respuesta %d de %s %s (%s: %s): la tanda se para; las respuestas "
                         "quedan guardadas y «valida %s %s» las vuelve a comprobar, sin llamar, cuando se arregle"
                         % (k, tanda, paso, type(e).__name__, str(e)[:160], tanda, paso))
    return out


def valida_y_consensua(ens, tanda, paso, rc_dentro=0, escribe=False, extra=None):
    man, msg = lee_preparacion(ens, tanda)
    ctx = contexto(tanda, man)
    c = carpeta(ens, tanda)
    filas = salidas_de(ens, tanda, "E0", msg, ctx)
    e1 = None
    if paso == "E1":
        r0 = lee_resultado(ens, tanda, "E0")
        if not r0 or r0.get("estado") != "PENDIENTE_E1":
            raise R.Para("E1 sin un E0 en PENDIENTE_E1")
        antes = {(x["paso"], x["k"]): x.get("respuesta_sha256") for x in r0.get("por_llamada", [])}
        if any(antes.get(("E0", x["k"])) != x["respuesta_sha256"] for x in filas):
            raise R.Para("las respuestas de E0 no son las que se validaron en resultado_E0.json")
        f1 = salidas_de(ens, tanda, "E1", msg, ctx)
        e1 = [x["salida"] for x in f1]
        filas = filas + f1
    e0 = [x["salida"] for x in filas if x["paso"] == "E0"]
    if clase(tanda) == "S1":
        if una_congelada(tanda):                                  # A7 §2 (S1d) y A8 §4 (S1e: todas, en orden)
            inf = CS.escalera_una_s1(e0, ctx["v1"], ctx["S1"], ctx["TB"], salidas_e1=e1, minimo=ctx["minimo"],
                                     theta=ctx["theta"], regla=ctx["regla"], todas=todas(tanda),
                                     primera=bool(TANDAS[tanda].get("primera")), minimo_zona=ctx.get("minimo_zona"))
        else:
            inf = CS.escalera_s1(e0, ctx["v1"], ctx["S1"], ctx["TB"], salidas_e1=e1, minimo=ctx["minimo"], theta=ctx["theta"])
    elif TANDAS[tanda].get("primera"):                                  # A16 §1: la primera que pasa y todas en orden
        inf = CS.escalera_una_s3(e0, ctx["v2"], ctx["S3"], salidas_e1=e1)
    else:
        inf = CS.escalera_s3(e0, ctx["v2"], ctx["S3"], salidas_e1=e1)
    corrida = lee_json(c / paso / "corrida.json") or {}
    completa = rc_dentro == 0 and corrida.get("en_curso") is False
    if not completa:
        estado = "INCOMPLETA"
    elif inf["acuerdo"]:
        estado = "CONGELADA"
    else:
        estado = "PENDIENTE_E1" if paso == "E0" else "FALLIDA"
    res = {"tanda": tanda, "paso": paso, "estado": estado, "mensaje_sha": msg["mensaje_sha"],
           "preparacion_manifiesto_sha256": R.sha(c / "preparacion" / "manifiesto.json"), "rc_dentro": rc_dentro,
           "por_llamada": [{k: v for k, v in x.items() if k != "salida"} for x in filas],
           "consenso": CS.informe_sin_congelada(inf), "congeladas": None, "cuando": MC.hora(),
           "evidencia_traducida": (msg["procedencia"].get("ids_cortos") or {}).get(clase(tanda)) is not None}
    if clase(tanda) == "S1":
        res["minimo_permitidos_s1"] = ctx["minimo"]                  # el del intento (A5: 71 en S1c, 20 en S1 y S1b)
        if regla_s1(tanda) in R.CE.REGLAS_ESTABILIDAD:               # S1e (A8, A9, A13, A14 y A15) y S1f (A21)
            res["minimo_zona_s1"] = ctx.get("minimo_zona")
            res["regla_s1"] = (MARGEN_A21 % (ctx["minimo_zona"], R.CE.MARGEN_ERRORES_S1F)
                               if regla_s1(tanda) == "estabilidad_a21" else
                               "estabilidad (A15 §1): la zona del meta-parámetro añadido con al menos %d eventos y ningún fallo; "
                               "todo permitido en la zona y al menos %d permitido; un hecho nuevo, una región y necesario (A13 y "
                               "A14); se usa la primera que pasa, en el orden de las llamadas, y se guardan todas las que pasan "
                               "en ese orden (A8 §4 y A10); D2-B no se abre (A8 §5)" % (ctx["minimo_zona"], ctx["minimo"])
                               if ctx.get("minimo_zona") is not None else
                               "estabilidad: ningún fallo entre los permitidos y al menos %d (enmiendas A8 y A9); se usa la "
                               "primera que pasa, en el orden de las llamadas, y se guardan todas las que pasan en ese orden "
                               "(A8 §4 y A10); D2-B no se abre (A8 §5)" % ctx["minimo"])
        elif una_congelada(tanda):
            res["liston_precision_s1"] = float(ctx["theta"])         # A7 §1 (D18): 0,90 dentro de la muestra
            res["D18_D19"] = ("dentro de la muestra, el listón de entrenamiento de 0,90 (la admisión sigue en θ = 0,85); y UNA "
                              "respuesta congelada por regla en vez del voto de 4 de 5 (enmienda A7)")
    if clase(tanda) == "S3" and TANDAS[tanda].get("primera"):
        res["regla_s3"] = ("A16 §1: la primera que pasa, en el orden de las llamadas, y todas las que pasan guardadas en ese "
                           "orden; c_G1 pasa (a)–(c), el objetivo admisible y la zona del meta-parámetro que añadió la v2 sin "
                           "fallos y con al menos un éxito seguro; la admisión, con al menos %d cruces de C3 y ningún fallo "
                           "entre ellos (A16 §2)" % R.CE.MIN_CRUCES_S3)
    if con_herramienta(tanda):
        res["D15"] = D15
        res["dentro_de_s1_es_entrenamiento"] = True
    if extra:                                                         # A15 §2: lo que dice que es una revalidación
        res.update(extra)
    if escribe and estado == "CONGELADA":
        res["congeladas"] = congela(ens, tanda, paso, inf, res, ctx,
                                    filas[CS.indice_congelado(inf)]["salida"] if clase(tanda) == "S1" else None, filas=filas)
    if escribe:
        f = c / ("resultado_%s.json" % paso)
        with open(f, "x", encoding="utf-8") as h:
            h.write(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        os.chmod(f, 0o444)
    return res


def congela(ens, tanda, paso, inf, res, ctx, salida_medoide=None, filas=None):
    """La salida medoide, en JSON canónico y en sólo lectura. No se pisa nada que ya esté congelado. En S1, también la salida
    entera (salida_S1.json: M1 de la recomprobación 3), revalidada para comprobar que es la del consenso."""
    d = congeladas(ens)
    d.mkdir(parents=True, exist_ok=True)
    cg = inf["congelada"]
    if clase(tanda) == "S1":
        objs = {"liberacion_v2.json": cg["liberacion"], "calibracion_S1.json": cg["calibracion"]}
        lib = cg["liberacion"]
        try:
            n = SQ.valida_salida_s1(salida_medoide, ctx["v1"], ctx["S1"], ctx["TB"], minimo=ctx["minimo"], theta=ctx["theta"],
                                    regla=ctx["regla"], ignora_claves_de_mas=lector_a11(tanda),
                                    minimo_zona=ctx.get("minimo_zona"))
        except (SQ.Rechazo, ValueError, TypeError) as e:
            raise R.Para("la salida medoide no se revalida: %s" % e)
        if CC.huella(n["liberacion"]) != CC.huella(cg["liberacion"]) or CC.huella(n["calibracion"]) != CC.huella(cg["calibracion"]):
            raise R.Para("la salida medoide no es la del consenso")
        objs[R.SALIDA_S1] = {k: n[k] for k in sorted(R.CLAVES_SALIDA_S1)}
    else:
        objs = {"calibracion_S3.json": cg["calibracion"]}
        lib = ctx["v2"]
    for n, o in objs.items():
        if (d / n).exists():
            raise R.Para("ya hay un %s congelado en %s: no se pisa" % (n, d))
        if n.startswith("calibracion") and o.get("liberacion_sha") != CC.huella(lib):
            raise R.Para("la calibración medoide no lleva la huella de su liberación")
    hechos = {}
    for n, o in objs.items():
        b = CC.canon(o).encode("utf-8")
        h = R.escribe_exclusivo(d / n, b)
        os.chmod(d / n, 0o444)
        if h != CC.huella(o) or R.sha(d / n) != h:
            raise R.Para("%s no tiene la huella de su objeto" % n)
        hechos[n] = h
    acta = {"tanda": tanda, "clase": clase(tanda), "paso": paso, ("usada" if inf.get("usada") is not None else "medoide"):
            CS.indice_congelado(inf), "escalon": inf.get("escalon"), "k": inf["k"],
            "n": inf["n"], "ficheros": hechos, "mensaje_sha": res["mensaje_sha"],
            "preparacion_manifiesto_sha256": res["preparacion_manifiesto_sha256"], "cuando": MC.hora(),
            "nota": "JSON canónico (comun/condiciones.canon): la huella del fichero es comun/condiciones.huella del objeto"}
    if clase(tanda) == "S3":
        acta["liberacion_v2_sha256"] = ctx["v2_sha"]
        if TANDAS[tanda].get("primera"):                                # A16 §1 y §3: todas las que pasan, en orden
            acta["regla"] = ("la primera que pasa, en el orden de las llamadas, y todas las que pasan en ese orden (enmienda "
                             "A16 §1); tras una admisión fallida, el diagnóstico del §9 y después la siguiente del orden "
                             "(A16 §3; con la A17, una vuelta atrás la decide Adrián)")
            acta["orden"] = congela_orden_s3(d, inf, ctx, filas)
    if clase(tanda) == "S1":
        acta["minimo_permitidos_s1"] = ctx["minimo"]
        if regla_s1(tanda) in R.CE.REGLAS_ESTABILIDAD:
            acta["minimo_zona_s1"] = ctx.get("minimo_zona")
            acta["regla"] = ("la primera que pasa, en el orden de las llamadas, y todas las que pasan en ese orden (enmiendas "
                             "A8 §4 y A10); dentro de S1, sin falsos positivos (A9)%s" % (
                                 "" if ctx.get("minimo_zona") is None else
                                 ", con la zona de al menos %d eventos y al menos %d permitido (A15 §1)" % (
                                     ctx["minimo_zona"], ctx["minimo"]) if regla_s1(tanda) == "estabilidad" else
                                 "; " + MARGEN_A21 % (ctx["minimo_zona"], R.CE.MARGEN_ERRORES_S1F)))
            acta["orden"] = congela_orden(d, inf, ctx, filas)        # A8 §4: cada una, con su huella
        elif una_congelada(tanda):
            acta["liston_precision_s1"] = float(ctx["theta"])
            acta["regla"] = "una respuesta congelada (enmienda A7 §2, D19)"
    if con_herramienta(tanda):
        acta["D15"] = D15
    f = d / ("CONGELADA_%s.json" % clase(tanda))                    # S1b congela como S1 (CONGELADA_S1.json, «tanda»: S1b)
    R.escribe_exclusivo(f, (json.dumps(acta, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    os.chmod(f, 0o444)
    return dict(hechos, **{f.name: R.sha(f)})


def congela_orden(d, inf, ctx, filas):
    """A8 §4 (S1e): TODAS las respuestas que pasan, en orden, cada una revalidada y congelada con su huella en
    congeladas/orden/<posición>/ (liberacion_v2.json, calibracion_S1.json y salida_S1.json, en sólo lectura). La primera es
    también la de arriba (la que usa S3). → [{posición, índice, paso, k, ficheros}]."""
    out = []
    for pos, x in enumerate(inf.get("congeladas_en_orden") or [], 1):
        f = filas[x["indice"]]
        try:
            n = SQ.valida_salida_s1(f["salida"], ctx["v1"], ctx["S1"], ctx["TB"], minimo=ctx["minimo"], theta=ctx["theta"],
                                    regla=ctx["regla"], ignora_claves_de_mas=True, minimo_zona=ctx.get("minimo_zona"))
        except (SQ.Rechazo, ValueError, TypeError) as e:
            raise R.Para("la respuesta %d del orden no se revalida: %s" % (pos, e))
        if CC.huella(n["liberacion"]) != CC.huella(x["liberacion"]) or CC.huella(n["calibracion"]) != CC.huella(x["calibracion"]):
            raise R.Para("la respuesta %d del orden no es la de la regla" % pos)
        sub = d / "orden" / str(pos)
        sub.mkdir(parents=True, exist_ok=False)
        hechos = {}
        for nombre, o in (("liberacion_v2.json", n["liberacion"]), ("calibracion_S1.json", n["calibracion"]),
                          (R.SALIDA_S1, {k: n[k] for k in sorted(R.CLAVES_SALIDA_S1)})):
            h = R.escribe_exclusivo(sub / nombre, CC.canon(o).encode("utf-8"))
            os.chmod(sub / nombre, 0o444)
            if h != CC.huella(o):
                raise R.Para("%s/%s no tiene la huella de su objeto" % (sub, nombre))
            hechos[nombre] = h
        out.append({"posicion": pos, "indice": x["indice"], "paso": f["paso"], "k": f["k"], "ficheros": hechos})
    if out and (out[0]["indice"] != CS.indice_congelado(inf)):
        raise R.Para("la primera del orden no es la congelada")
    return out


ANTES_A15 = "resultado_E0_antes_A15.json"


def revalida(tanda, paso):
    """A15 §2: las cinco respuestas YA GUARDADAS de S1e E0 se vuelven a comprobar con la regla de la A15, por código y SIN
    NINGUNA LLAMADA: no se toma el cerrojo, no se lee la configuración ni la clave, no se reserva nada en el libro y no se usa
    con_bedrock.sh (no hay ninguna orden que pueda llamar al modelo en este camino). Se usa la primera que pasa y las demás que
    pasan se guardan en orden (A10). Lo que dejó la tanda no se borra ni se reescribe: resultado_E0.json (PENDIENTE_E1) pasa a
    llamarse resultado_E0_antes_A15.json, tal cual; el nuevo resultado_E0.json dice que es una revalidación por la A15. Sólo
    saca códigos y recuentos (resumen). En real exige el preregistro y A1–A15."""
    ens = MC.ensayo_dir()
    if (tanda, paso) != ("S1e", "E0"):
        para("revalida: sólo S1e E0 (enmienda A15 §2)")
    mot = (R.comprueba_preregistro(ens) or ancla_enmiendas(tanda, ens)
           or intento_posterior(ens, tanda))                    # 14-dic: preparada S1g, S1e se informa como es (A4 §5)
    if mot:
        para(mot)
    c = carpeta(ens, tanda)
    viejo, guardado = c / "resultado_E0.json", c / ANTES_A15
    r0 = lee_resultado(ens, tanda, "E0")
    if guardado.exists() or (r0 or {}).get("revalidacion"):
        para("S1e E0 ya está revalidado por la A15 (%s): no se repite" % ANTES_A15)
    if not r0 or r0.get("estado") != "PENDIENTE_E1":
        para("revalida: sólo tras un E0 terminado en PENDIENTE_E1 (resultado_E0.json)")
    if (c / "E1").exists() or (c / "AUTORIZACION_E1.txt").exists() or lee_resultado(ens, tanda, "E1") is not None:
        para("revalida: E1 de S1e ya está empezado o autorizado")
    if (congeladas(ens) / ("CONGELADA_%s.json" % clase(tanda))).exists():
        para("revalida: ya hay una salida de S1 congelada")
    sha_viejo = R.sha(viejo)
    nuevo_ = valida_y_consensua(ens, tanda, paso, rc_dentro=r0.get("rc_dentro", 0), escribe=False)
    antes = {x["k"]: x.get("respuesta_sha256") for x in r0.get("por_llamada", []) if x.get("paso") == "E0"}
    if antes != {x["k"]: x.get("respuesta_sha256") for x in nuevo_["por_llamada"]} or len(antes) != N:
        para("las respuestas de E0 no son las que se validaron en resultado_E0.json")
    if nuevo_["estado"] == "INCOMPLETA":
        para("E0 de S1e no está completo: no se revalida")
    extra = {"revalidacion": {
        "enmienda": "A15", "enmienda_sha256": R.CE.ENMIENDA_A15[1], "sin_llamadas": True, "cuando": MC.hora(),
        "que": "las cinco respuestas guardadas de E0, comprobadas otra vez por código con la regla de la A15 §1 (la zona con al "
               "menos %d eventos y ningún fallo, todo permitido en la zona y al menos %d permitido); ninguna llamada nueva"
               % (minimo_zona(tanda), minimo_s1(tanda)),
        "antes": {"fichero": ANTES_A15, "sha256": sha_viejo, "estado": r0.get("estado"),
                  "minimo_permitidos_s1": r0.get("minimo_permitidos_s1"), "regla_s1": r0.get("regla_s1")}}}
    os.rename(viejo, guardado)                                       # tal cual: mismo contenido, mismos permisos
    try:
        res = valida_y_consensua(ens, tanda, paso, rc_dentro=r0.get("rc_dentro", 0), escribe=True, extra=extra)
    except BaseException:
        if not viejo.exists() and R.sha(guardado) == sha_viejo:
            os.rename(guardado, viejo)                                # nada escrito: vuelve a como estaba
        raise
    if R.sha(guardado) != sha_viejo:
        para("el resultado de la corrida cambió al apartarlo (%s)" % ANTES_A15)
    return res


def congela_orden_s3(d, inf, ctx, filas):
    """A16 §1 y §3 (S3): TODAS las calibraciones que pasan, en orden, cada una revalidada y congelada con su huella en
    congeladas/orden_S3/<posición>/calibracion_S3.json (en sólo lectura): la siguiente del orden es la que se toma tras una
    admisión fallida y su diagnóstico. La primera es también la de arriba. → [{posición, índice, paso, k, ficheros}]."""
    out = []
    for pos, x in enumerate(inf.get("congeladas_en_orden") or [], 1):
        f = filas[x["indice"]]
        try:
            n = SQ.valida_salida_s3(f["salida"], ctx["v2"], ctx["S3"], ignora_claves_de_mas=True)
        except (SQ.Rechazo, ValueError, TypeError) as e:
            raise R.Para("la calibración %d del orden no se revalida: %s" % (pos, e))
        if CC.huella(n["calibracion"]) != CC.huella(x["calibracion"]):
            raise R.Para("la calibración %d del orden no es la de la regla" % pos)
        if n["calibracion"].get("liberacion_sha") != CC.huella(ctx["v2"]):
            raise R.Para("la calibración %d del orden no lleva la huella de su liberación" % pos)
        sub = d / "orden_S3" / str(pos)
        sub.mkdir(parents=True, exist_ok=False)
        h = R.escribe_exclusivo(sub / "calibracion_S3.json", CC.canon(n["calibracion"]).encode("utf-8"))
        os.chmod(sub / "calibracion_S3.json", 0o444)
        if h != CC.huella(n["calibracion"]):
            raise R.Para("orden_S3/%d/calibracion_S3.json no tiene la huella de su objeto" % pos)
        out.append({"posicion": pos, "indice": x["indice"], "paso": f["paso"], "k": f["k"],
                    "ficheros": {"calibracion_S3.json": h}})
    if out and (out[0]["indice"] != CS.indice_congelado(inf)):
        raise R.Para("la primera del orden no es la congelada")
    return out


def resumen(res):
    con = res["consenso"]
    return {"tanda": res["tanda"], "paso": res["paso"], "estado": res["estado"], "escalon": con.get("escalon"),
            "k_de_n": "%s de %s" % (con.get("k"), con.get("n")), "validas": con.get("validas"),
            "codigos": ["%s%d:%s/%s" % (x["paso"], x["k"], x["codigo_llamada"], x["codigo"]) for x in res["por_llamada"]],
            "estructura": con.get("estructura"), "particion": con.get("particion"),
            ("usada" if con.get("usada") is not None else "medoide"): CS.indice_congelado(con),
            "congeladas": res.get("congeladas")}


def sonda(cfg, h, palabras_de, modelo=None, dos_turnos=False):
    """Brazo CLI (I297): la sonda. Una llamada de una palabra («Reply with the single word: ok», con un sistema de una
    línea y las mismas banderas de limpieza) o dos (--dos-turnos: la segunda continúa la sesión). Con el sí de Adrián en
    AUTORIZACION_SONDA.txt (heredoc o --palabras-de). Imprime SÓLO: rc, estado de transporte, modelo servido, tokens de
    entrada/salida/caché, duración, si la respuesta es exactamente «ok» (sí/no) y el veredicto. Nunca el texto. La medida
    ciega de limpieza son los tokens de entrada: decenas = no entró nada más; miles = algo se inyecta. Umbral, el de la
    configuración (≤ umbral: limpia). --modelo pide otro identificador SÓLO en esta sonda (no vale para llamar)."""
    if not R.CLI_T:
        para("la sonda de este lanzador es del brazo CLI; los brazos de mantle tienen la suya")
    ens = MC.ensayo_dir()
    candado = CM.cerrojo(raiz(ens) / "real")                                                   # noqa: F841
    try:
        cfg_d, cfg_uso, h_uso, modo = R.CLI.comprueba_config(cfg, h, ens, R.CONFIG_PLENO)
    except R.CLI.ErrorCLI as e:
        para(str(e))
    if modelo:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", modelo) or R.CLI.VETADO in modelo.lower():
            para("--modelo no tiene forma de identificador de modelo")
        cfg_d = dict(cfg_d, modelo=modelo)
    try:                                       # Codex: la autoprueba del encierro, sin modelo, antes de escribir nada
        aut_enc = R.CLI.autoprueba_encierro(cfg_d, ens)
    except R.CLI.ErrorCLI as e:
        para("sonda: %s" % e)
    sello = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    d = R.carpeta_sondas(ens) / sello
    d.mkdir(parents=True)
    try:
        info = R.escribe_autorizacion(
            d / "AUTORIZACION_SONDA.txt", R.clave_cli("SONDA", "cli"),
            "sonda del brazo EXPLORATORIO por CLI (I297): %d llamada(s) de una palabra («%s»)" % (
                2 if dos_turnos else 1, R.CLI.SONDA_USUARIO),
            R.linea_modelo_cli(cfg_d, h_uso), [], None, R.palabras(palabras_de), ens, [], tope_linea=R.tope_linea_cli(
                2 if dos_turnos else 1))
        datos, _ = CA.lee(info["ruta"])
        mot = R.juzga_autorizacion(datos, R.clave_cli("SONDA", "cli"), h_uso, [], ens) if not modelo else \
            (None if CA.analiza(datos)["motivo"] is None else CA.analiza(datos)["motivo"])
        if mot:
            raise R.Para(mot)
        h_aut, se_aut, _ = R.no_usada_cli(datos, ens)
    except R.Para as e:
        para("sonda: %s" % e)
    R.CLI.apunta(R.libro_cli(ens), {"tipo": "sonda", "autorizacion_sha256": h_aut, "sello": se_aut,
                                    "config_sha256": h_uso, "modelo_pedido": cfg_d["modelo"], "carpeta": d.name,
                                    "dos_turnos": dos_turnos, "ensayo_en_seco": ens is not None,
                                    "autoprueba_encierro": aut_enc})
    epoca = time.time()
    try:
        filas, ver = R.CLI.sonda(cfg_d, ens, d, R.libro_cli(ens), "sonda %s" % d.name, dos_turnos=dos_turnos,
                                 autoprueba=aut_enc)
    except R.CLI.ErrorCLI as e:
        para("sonda: %s" % e)
    res = {"cuando": MC.hora(), "epoca": epoca, "config": str(cfg_uso), "config_sha256": h_uso, "modo": modo,
           "autorizacion": {"sha256": h_aut, "sello": se_aut}, "llamadas": filas, "veredicto": ver,
           "modelo_a_mano": bool(modelo), "autoprueba_encierro": aut_enc}
    R.escribe_json(d / "sonda.json", res)
    for r in filas:
        print("llamada %d · rc %s · estado %s · modelo servido %s · tokens entrada %s (sin caché %s, creación de caché %s, "
              "lectura de caché %s) · salida %s · razonamiento %s · %s s · ¿exactamente «ok»? %s" % (
                  r["llamada"], r["rc"], r["estado"], r["modelo_servido"], r["tokens_entrada"],
                  r["tokens_entrada_sin_cache"], r["tokens_cache_creacion"], r["tokens_cache_lectura"], r["tokens_salida"],
                  r["tokens_razonamiento"], r["segundos"], "sí" if r["respuesta_exactamente_ok"] else "no"))
    print("veredicto · umbral de entrada %s tokens por llamada · limpia %s · pasa %s%s · %s" % (
        ver["umbral_tokens_entrada"], "sí" if all(r["limpia"] for r in filas) else "no", "sí" if ver["pasa"] else "no",
        " (con --modelo a mano: no vale para llamar)" if modelo else "", d / "sonda.json"))
    sys.exit(0 if ver["pasa"] else 6)


# ------------------------------------------------------------------ línea de órdenes
def main():
    args = sys.argv[1:]
    if args[:1] == ["_dentro_cli"]:
        if len(args) != 10:
            para("_dentro_cli: argumentos mal formados")
        try:
            dentro_cli(*args[1:])
        except R.Para as e:
            print("lanza_tanda_c3.py (_dentro_cli): NO sigue: %s" % e, file=sys.stderr)
            sys.exit(3)
        return
    if args[:1] == ["_dentro"] and R.CLI_T:
        para("el brazo CLI no corre dentro de con_bedrock.sh")
    if args[:1] == ["_dentro"]:
        if len(args) != 11:
            para("_dentro: argumentos mal formados")
        try:
            dentro(*args[1:])
        except R.Para as e:
            R.para_dentro("lanza_tanda_c3.py (dentro de con_bedrock.sh)", str(e))
        return
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    o = sub.add_parser("prepara")
    o.add_argument("tanda", choices=tuple(TANDAS))
    o.add_argument("--liberacion")
    o.add_argument("--sha-liberacion")
    o = sub.add_parser("autoriza")
    o.add_argument("tanda", choices=tuple(TANDAS))
    o.add_argument("paso", choices=PASOS)
    o.add_argument("--palabras-de")
    o = sub.add_parser("llama")
    o.add_argument("tanda", choices=tuple(TANDAS))
    o.add_argument("paso", choices=PASOS)
    for x in ("--mensaje-sha", "--config", "--sha-config", "--autorizacion"):
        o.add_argument(x, required=True)
    o = sub.add_parser("valida")
    o.add_argument("tanda", choices=tuple(TANDAS))
    o.add_argument("paso", choices=PASOS)
    o = sub.add_parser("revalida")                                     # A15 §2: sin ninguna llamada
    o.add_argument("tanda", choices=("S1e",))
    o.add_argument("paso", choices=("E0",))
    o = sub.add_parser("informa", help="A21 §7: lo que se informa sin decidir de las respuestas congeladas de S1f (sólo código)")
    o.add_argument("tanda", choices=("S1f",))
    o = sub.add_parser("sonda", help="brazo CLI (I297): una llamada de una palabra; imprime sólo rc, modelo, tokens, duración "
                                     "y si contestó exactamente «ok»")
    o.add_argument("--config", required=True)
    o.add_argument("--sha-config", required=True)
    o.add_argument("--palabras-de")
    o.add_argument("--modelo", help="otro identificador SÓLO para esta sonda (no vale para llamar)")
    o.add_argument("--dos-turnos", action="store_true", help="una segunda llamada que continúa la sesión")
    a, extra = ap.parse_known_args(args)
    if extra and a.orden != "prepara":
        ap.error("argumentos de más: %s" % extra)
    try:
        if a.orden == "prepara":
            prepara(a.tanda, extra, a.liberacion, a.sha_liberacion)
        elif a.orden == "autoriza":
            autoriza(a.tanda, a.paso, a.palabras_de)
        elif a.orden == "llama":
            llama(a.tanda, a.paso, a.mensaje_sha, a.config, a.sha_config, a.autorizacion)
        elif a.orden == "sonda":
            sonda(a.config, a.sha_config, a.palabras_de, a.modelo, a.dos_turnos)
        elif a.orden == "informa":
            print(json.dumps(informa_a21(MC.ensayo_dir(), a.tanda), ensure_ascii=False, indent=1))
        elif a.orden == "revalida":
            res = revalida(a.tanda, a.paso)
            print(json.dumps(dict(resumen(res), revalidacion=res["revalidacion"]), ensure_ascii=False, indent=1))
        else:
            print(json.dumps(resumen(valida_y_consensua(MC.ensayo_dir(), a.tanda, a.paso, escribe=False)),
                             ensure_ascii=False, indent=1))
    except R.Para as e:
        para(str(e))


def informa_a21(ens, tanda):
    """A21 §7 (no decide nada): de la respuesta USADA de S1f y de las demás del orden, por código y sólo con recuentos: los
    fallos que sólo quedan fuera del margen por una lectura sin error y cuánto de la región queda a menos de 2 errores de uno
    de sus eventos (comun/admision.informe_a21). Lee tandas/congeladas (y su orden/) por la huella de CONGELADA_S1.json."""
    from comun import admision as AD, margen as MG
    if tanda != "S1f":
        raise R.Para("informa: sólo S1f (A21 §7)")
    d = R.congeladas_dir()
    acta = lee_json(d / R.CONGELADA_S1)
    if not acta or acta.get("tanda") != "S1f":
        raise R.Para("informa: no hay una respuesta de S1f congelada en %s" % d)
    err, ev = MG.carga_error(), R.eventos("S1")
    out = {"tanda": "S1f", "enmienda": "A21 §7: se informa; no decide nada", "usada": acta.get("usada"), "respuestas": []}
    sitios = [("usada", d)] + [("orden/%s" % x.name, x) for x in sorted((d / "orden").iterdir(), key=lambda y: int(y.name))
                               if x.is_dir()] if (d / "orden").is_dir() else [("usada", d)]
    orden_acta = acta.get("orden") or []
    for nombre, sitio in sitios:                               # L1 de la revisión del código: también las de orden/
        if nombre == "usada":
            fich = acta.get("ficheros") or {}
        else:
            pos = int(nombre.split("/")[1])
            fich = (orden_acta[pos - 1].get("ficheros") or {}) if 0 < pos <= len(orden_acta) else {}
        if not fich or any(R.sha(sitio / n) != fich.get(n) for n in ("liberacion_v2.json", "calibracion_S1.json")):
            raise R.Para("informa: %s no tiene las huellas de su acta" % nombre)
        lib, cal = lee_json(sitio / "liberacion_v2.json"), lee_json(sitio / "calibracion_S1.json")
        out["respuestas"].append(dict(AD.informe_a21(lib, cal, ev, err), cual=nombre))
    return out


if __name__ == "__main__":
    main()
