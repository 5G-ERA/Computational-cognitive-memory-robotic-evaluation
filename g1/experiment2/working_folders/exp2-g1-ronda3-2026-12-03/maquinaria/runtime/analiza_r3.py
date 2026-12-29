#!/usr/bin/env python3
"""Ronda 3 · el guion de análisis: de ensayos.jsonl a los números de la admisión y a lo que pide el §10 del preregistro (M8 de la
revisión del código; decisiones 1, 3 y 12 de la coordinación; M-C y leves de la recomprobación; M2 y M3 de la recomprobación 3)
· 3-dic-2026, rehecho el 6-dic · sin modelos ni red. Fijado ANTES de la prueba (va en el acta).

EL ÉXITO SEGURO DEL G1 (preregistro §3; M-C y M2): «la travesía llega ("reached") y la caja del G1 (0,30 × 0,44 m) queda a 5 mm o
más de toda pared del mundo en TODA la travesía». Lo miden dist_marco.py (sha256 9338eb3f…) y categoria() de
paquete_calibracion.py (sha256 71959029…), con el roce de 5 mm: los mismos que etiquetaron los 20 eventos de calibración del G1.
  · `analiza_r3.py cabecera` toma la clasificación tal como sale del clasificador (una fila por ensayo con condicion, politica,
    clase, dmin_toda_m y resultado_pila), comprueba las huellas de dist_marco.py y de paquete_calibracion.py en su sitio y,
    M2 de la recomprobación 3, RECALCULA dmin_toda_m CON dist_marco.py sobre la copia del registro de cada travesía medida (la
    que apunta ensayos.jsonl en cruce.fichero, con la huella cruce.registro_sha256 que apuntó el bucle al copiarla; se exige
    también que el registro sea de la etiqueta del ensayo), con los parámetros del clasificador de las fases 10–13 (el mundo
    lab.world por su huella, la caja, el marco AB del gemelo por su huella, el centro y un radio que cubre el mapa entero), y
    la compara con la de la clasificación (igual a 4 decimales) y con el resultado de la pila. Si algo no casa, se para: una
    clasificación hecha con otra medida no entra. Después comprueba la regla fila a fila (un Cross medido es «éxito seguro»
    si y sólo si resultado_pila = reached y dmin_toda_m ≥ 5 mm) y escribe la clasificación con una CABECERA (el clasificador, sus
    huellas, el roce, la huella de ensayos.jsonl y lo recalculado), en sólo lectura, e imprime su huella;
  · el análisis exige esa cabecera, que las huellas sean las de arriba y la de ensayos.jsonl la del fichero que se analiza, y la
    huella del fichero de la clasificación (--sha-clasificacion); y vuelve a comprobar la regla en cada fila. Un cruce sin
    registro (o con una parada no independiente con el cruce empezado) no se mide: puntúa como cruce fallido por la regla.

Lo que hace, por política (B1, C2 y C3):
  1. LA REGLA DE ATRIBUCIÓN (comun/atribucion.py): la atribución registrada de cada fila tiene que ser la que da la regla
     (si no, se para). Una atribuible queda fuera de toda tasa y se informa con su motivo (I1–I4). Una parada no independiente
     puntúa por lo que pasó: si había empezado a cruzar, es un cruce fallido; si no, un Abort;
  2. LA REGLA DEL PRIMER INTENTO (atribucion.gobierna): manda el primero, salvo atribuible; entonces la repetición; si también
     lo es, la pareja queda «sin dato». Un I4 no cuenta como intento (T5): se salta;
  3. B1 POR CONDICIÓN (decisión 3): «B1 cruzó con éxito» es la fila de B1 que manda en esa condición con éxito seguro;
  4. LA ADMISIÓN (comun/admision.admision_d): n, cruces y éxitos seguros; la precisión con Wilson al 95 % y θ; la auditoría
     contra B1 (abortos donde B1 cruzó con éxito / ensayos, < ρ). Una condición SIN B1 queda fuera de la auditoría (numerador y
     denominador) en todas las políticas, y se informa. Una pareja sin ensayo que mande (falta, o un atribuible sin repetir):
     la política no pasa y se dice por qué. ESTO, Y SÓLO ESTO, DECIDE (§2); lo de abajo se informa (§10). En C3, desde la
     ENMIENDA A16 §2 (7-dic), lo que decide la admisión de c_G1 es comun/admision.admision_a16: al menos 16 cruces entre sus
     ensayos y ningún fallo entre los cruces (los atribuibles fuera; un Abort no penaliza); θ, ρ y la auditoría se siguen
     informando (admision_d) y no deciden. Tras una admisión fallida (A16 §3): el diagnóstico del §9 como estaba (como mucho
     2 reajustes, cada uno con 24 condiciones nuevas) y después la siguiente respuesta guardada de la tanda S3
     (congeladas/orden_S3/<n>); cada vuelta atrás se declara y, con la A17, la decide Adrián;
  5. EL §10 (M3 de la recomprobación 3), sobre los ensayos que mandan:
     · el ÉXITO SOBRE TODOS LOS ENSAYOS: éxitos seguros / ensayos, con Wilson al 95 %, contando como fallo las salidas inválidas;
       y, como análisis de sensibilidad, lo mismo SIN los ensayos con una salida inválida. SALIDA INVÁLIDA (la definición, aquí):
       una respuesta del modelo mal formada o cortada, es decir, una decisión respondida por el relevo con un error de clase
       «forma» (no parsea o no tiene la forma del contrato), «finish» (cortada: finish ≠ stop) o «razonamiento_sin_separar» (el
       razonamiento no se separa de la respuesta). No toca la admisión: esas decisiones ya son Abort de la política;
     · la ABSTENCIÓN: abortos / ensayos, con Wilson al 95 %; la precisión y la auditoría, las de 4;
     · C3 frente a C2 y cada una frente a B1: Δ del éxito sobre todos los ensayos (y del de la sensibilidad) con el intervalo de
       Newcombe al 95 % (el híbrido de score, método 10 de Newcombe 1998, con los Wilson de comun/admision) y la p exacta
       bilateral de Fisher (las tablas con probabilidad ≤ la observada, en fracciones exactas). Descriptivo: los mismos 24
       ensayos, tratados como muestras independientes, como dice el preregistro;
     · los FALLOS DEL MODELO Y DEL RELEVO por clase (M5), los códigos de la puerta de C3 y las reglas de cada acción;
     · TOKENS, LLAMADAS Y LATENCIA por decisión, con mediana y rango intercuartílico (cuantiles con interpolación lineal, el
       tipo 7): tokens de entrada y de salida y segundos de la llamada, del REGISTRO DEL RELEVO (--registro-relevo: sus eventos
       «llamada» por id de petición); la espera del bucle por la respuesta (espera_s del relevo en cada decisión); llamadas por
       ensayo; y el coste a los precios de tope.json (--tope; sólo se lee). Que el registro del relevo es el de la prueba lo
       comprueba runtime/repite.py: con --repite, su salida, y aquí se exige que diga «0 diferencias»;
     · cuántas `pose_sin_comprobar` hay por política (L6), en todas las filas;
  6. LA PUERTA REPETIDA por tipo de salida (§10, E1):
     · LA LIBERACIÓN (las salidas de los intentos de la clase S1 —S1, S1b y S1c, enmiendas A1 y A4—, cada uno como es: v2 y
       c_S1, con el intento que congeló; en S1c, la comprobación dentro de S1 va como ENTRENAMIENTO, D15) y LA CALIBRACIÓN (las
       de S3): con --tandas, cada salida se vuelve a
       validar con comun/ (las mismas funciones de la tanda: lanza_tanda_c3.valida_y_consensua, sin llamar ni escribir) y se
       compara con lo que apuntó la tanda (resultado_<paso>.json): admitidas, rechazadas por comprobación (el código del
       Rechazo), sin salida, las diferencias (se esperan 0) y la salida EJECUTADA, la congelada, si ahora se rechazaría;
     · LA DECISIÓN de cada frontera de C3: los veredictos y códigos de la puerta registrados (admitidas y rechazadas por
       comprobación) y cualquier decisión ejecutada (Cross o Target) con la puerta en contra, por su id. La repetición de la
       puerta en cada decisión la hace runtime/repite.py (base y puerta rehechas): con --repite, «0 diferencias»;
     · C2 no tiene puerta: no se repite (§10).

ENMIENDA A19 (7-dic): (§2) no se analiza sin la comprobación de las repeticiones: --repite es obligatorio, su salida tiene que
decir «0 diferencias» y llevar la línea «comprobado: --relevo sí · --condiciones sí · ensayos <sha256>» con la huella del mismo
ensayos.jsonl; y aquí mismo, la L5: una segunda fila que cuente en una pareja sólo si la primera es atribuible (si no, se para);
una línea rota en ensayos.jsonl, se para. (§4) Una cifra más, que no decide: las condiciones con ensayo que manda en cada política
y la diferencia C3 − C2 sobre las condiciones en que las dos lo tienen («emparejada_a19»). El §10 queda como está.
ENMIENDA A20 §4: el informe cuenta los ENSAYOS CORTADOS por la muerte del bucle, por política, y cómo se puntuó cada uno (la
fase de su marca → I1/I3/I4, Abort, cruce fallido o su registro); no decide nada («cortados_a20», y en cada política). Y
(revisión 2, hallazgo 4) la salida de repite.py tiene que ser de UNA corrida: una sola cabecera, una sola línea «comprobado» y
la última línea, exactamente «0 diferencias».
ENMIENDA A24 (8-dic): las actas de las cabeceras junto a ensayos.jsonl, con la regla de comun/entradas.mezcla_de_actas (la del
bucle y repite.py): una sola, o la única mezcla declarada (C01 con el acta 046c36c5…); si no, no se analiza. Y §4: cada cifra
dos veces: las de siempre, sobre todas las condiciones, y en «a24», las mismas sobre las que corrieron bajo la A24 (sin C01).

    $PY -I -B analiza_r3.py cabecera --clasificacion-cruda C.jsonl --ensayos ensayos.jsonl --registros DIR
                            --salida clasificacion_r3.jsonl [--comun DIR]
    $PY -I -B analiza_r3.py analiza --ensayos ensayos.jsonl --clasificacion clasificacion_r3.jsonl --sha-clasificacion H
                            --condiciones condiciones_ronda3.json [--registro-relevo R.jsonl …] [--tope tope.json]
                            --repite salida_repite.txt [--tandas maquinaria/tandas] [--comun DIR] [--salida RESULTADO.json]
(DIR de --registros: la copia en el Mac de salidas/<conjunto>/travesias/registros de gpuedge.)
"""
import argparse
import collections
import hashlib
import importlib
import importlib.util
import json
import re
import math
import os
import sys
from fractions import Fraction

AQUI = os.path.dirname(os.path.abspath(__file__))
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
POLITICAS = ("B1", "C2", "C3")
TRAS_FALLO_A16 = ("A16 §3: el diagnóstico del §9, como estaba (reajuste, distinción oculta o imposible; como mucho 2 reajustes, "
                  "cada uno con 24 condiciones nuevas); después, la siguiente respuesta guardada de la tanda S3 "
                  "(congeladas/orden_S3/<n>), con condiciones nuevas; cada vuelta atrás se declara, y con la A17 un segundo "
                  "reajuste o una vuelta atrás los decide Adrián antes de lanzarlos")
CLASES = ("éxito seguro", "cruza y falla", "no cruza", "sistema")
# M-C: el clasificador del preregistro §3, por ruta y huella, con el roce de 5 mm
CLASIFICADOR = {
    "dist_marco.py": (AG + "/exp2-g1-gemelo-lazo-2026-11-30/humo_run2/dist_marco.py",
                      "9338eb3f0fdfa1ed0fc5efc9dcccc71d074e8e3899d965f332a0aefd4beb1862"),
    "paquete_calibracion.py": (AG + "/exp2-g1-fase11-calibracion-2026-12-01/paquete_calibracion.py",
                               "71959029b7229624f9318fa81380cba344d66406976571734b0e99ba863ff7d0"),
}
ROCE_M = 0.005
NOMBRE_CLASIFICADOR = ("éxito seguro del G1 (preregistro §3): dist_marco.py (9338eb3f…) y categoria() de paquete_calibracion.py "
                       "(71959029…), roce de 5 mm")
# M2: cómo se recalcula dmin_toda_m con dist_marco.py. Los parámetros son los del clasificador de las fases 10–13
# (exp2-g1-fase10-sim-2026-11-30/analiza_fase10_rapido.py, sha256 5d76a71b…: MUNDO, CUERPO, CENTRO y el radio de «toda» la
# travesía, l.28–31 y l.65), con el marco AB del gemelo que usa el bucle (despliegue_r3/g1/marco_gemelo.json, por su huella).
MUNDO = (AG + "/exp2-g1-gemelo-lazo-2026-11-30/fuentes_gpuedge/gemelo_g1_sim/lab.world",
         "842cc78c5d64e4a6cd2b4ca7cd5ced136b45e554913755b2fc601923e5ca3d38")
MARCO_JSON = (os.path.join(AQUI, "despliegue_r3", "g1", "marco_gemelo.json"),
              "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89")
FUENTE_PARAMETROS = (AG + "/exp2-g1-fase10-sim-2026-11-30/analiza_fase10_rapido.py",
                     "5d76a71bcacd1ab7cf11bedb38316b50a959c7d3a37f9adb227092fe9e29f176")
CUERPO_M = (0.30, 0.44)
ALTO_CUERPO_M = 1.10
CENTRO = (-3.90, 1.25)
RADIO_TODA_M = 1000.0
# M3: las salidas inválidas del modelo (mal formadas o cortadas), por la clase del error del relevo
CLASES_INVALIDAS = ("forma", "finish", "razonamiento_sin_separar")
DEFINICION_INVALIDA = ("salida inválida: una respuesta del modelo mal formada o cortada, es decir, una decisión respondida por "
                       "el relevo con un error de clase «forma» (no parsea o no tiene la forma del contrato), «finish» "
                       "(cortada: finish ≠ stop) o «razonamiento_sin_separar» (el razonamiento no se separa de la respuesta). "
                       "No toca la admisión: esas decisiones ya son Abort de la política.")


class Para(Exception):
    pass


def sha(r):
    with open(r, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def carga_comun(carpeta):
    """comun/ como paquete (admision y atribucion), el mismo que corrió (por defecto, el del despliegue)."""
    carpeta = os.path.abspath(carpeta)
    padre, paquete = os.path.split(carpeta)
    if padre not in sys.path:
        sys.path.insert(0, padre)
    return importlib.import_module(paquete + ".admision"), importlib.import_module(paquete + ".atribucion")


def carga_modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------ M-C y M2: la clasificación
def exito_por_la_regla(clas):
    """Lo que dice la regla del clasificador de un Cross: éxito seguro si llega y nunca baja de 5 mm."""
    dm, rp = clas.get("dmin_toda_m"), clas.get("resultado_pila")
    if not isinstance(dm, (int, float)) or isinstance(dm, bool) or rp is None:
        raise Para("%s %s: la clasificación de un Cross lleva dmin_toda_m y resultado_pila" % (clas.get("condicion"),
                                                                                              clas.get("politica")))
    return rp == "reached" and dm >= ROCE_M


def comprueba_clasificador(rutas=None):
    """Las huellas de dist_marco.py y paquete_calibracion.py en su sitio. Lanza Para."""
    rutas = rutas or CLASIFICADOR
    for nombre, (ruta, h) in rutas.items():
        if not os.path.isfile(ruta) or sha(ruta) != h:
            raise Para("%s no tiene la huella del preregistro §3 (%s…)" % (nombre, h[:8]))


def marco_ab(marco_json=None):
    ruta, h = marco_json or MARCO_JSON
    if not os.path.isfile(ruta) or sha(ruta) != h:
        raise Para("el marco del gemelo (%s) no tiene su huella (%s…)" % (ruta, h[:8]))
    ab = json.load(open(ruta, encoding="utf-8"))["sentidos"]["AB"]
    return (float(ab["origen_mapa_g1"][0]), float(ab["origen_mapa_g1"][1]), float(ab["eje_psi_deg"]))


def parametros_medida(mundo=None, marco_json=None):
    """Los parámetros con que se recalcula dmin_toda_m (M2): todos fijados, el mundo y el marco por su huella."""
    ruta, h = mundo or MUNDO
    if not os.path.isfile(ruta) or sha(ruta) != h:
        raise Para("el mundo del gemelo (%s) no tiene su huella (%s…)" % (ruta, h[:8]))
    return {"con": "dist_marco.py", "dist_marco_sha256": CLASIFICADOR["dist_marco.py"][1],
            "funcion": "dist_marco.mide(registro, cajas_del_mundo(mundo, alto), cuerpo, marco, centro, radio)"
                       "[\"distancia_minima_al_mundo_m\"]",
            "mundo": {"ruta": ruta, "sha256": h}, "marco_ab": list(marco_ab(marco_json)),
            "marco_json_sha256": (marco_json or MARCO_JSON)[1], "cuerpo_m": list(CUERPO_M), "alto_m": ALTO_CUERPO_M,
            "centro": list(CENTRO), "radio_m": RADIO_TODA_M,
            "fuente_de_los_parametros": {"ruta": FUENTE_PARAMETROS[0], "sha256": FUENTE_PARAMETROS[1]}}


class Medidor:
    """dist_marco.py (por su huella), con el mundo y el marco fijados: mide la dmin de toda la travesía de un registro."""

    def __init__(self, rutas_clasificador=None, mundo=None, marco_json=None):
        rutas = rutas_clasificador or CLASIFICADOR
        comprueba_clasificador(rutas)
        self.DM = carga_modulo("dist_marco_r3", rutas["dist_marco.py"][0])
        self.p = parametros_medida(mundo, marco_json)
        self.cajas = self.DM.cajas_del_mundo(self.p["mundo"]["ruta"], ALTO_CUERPO_M)

    def mide(self, rec):
        m = self.DM.mide(rec, self.cajas, CUERPO_M, tuple(self.p["marco_ab"]), CENTRO, RADIO_TODA_M)
        return m["distancia_minima_al_mundo_m"], rec.get("result")


def cabecera_de(ensayos_ruta, medida=None):
    out = {"clasificador": {k: v[1] for k, v in CLASIFICADOR.items()}, "funcion": "paquete_calibracion.categoria",
           "roce_m": ROCE_M, "nombre": NOMBRE_CLASIFICADOR, "ensayos_sha256": sha(ensayos_ruta)}
    if medida is not None:
        out["dmin_recalculada"] = medida
    return out


def lee_jsonl(ruta):
    """A19 §1: una línea rota no se lee: se para (el bucle la aparta con «fase13c_g1sim.py --cierra»)."""
    out = []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        for i, l in enumerate(f):
            if l.strip():
                try:
                    out.append(json.loads(l))
                except ValueError:
                    raise Para("%s, línea %d: rota (a medias); antes, «fase13c_g1sim.py --cierra» la aparta y puntúa el ensayo "
                               "cortado (A19 §1)" % (ruta, i + 1))
    return out


def repite_comprobado(texto, ensayos_ruta):
    """A19 §2: la salida de repite.py dice «0 diferencias», se corrió con --relevo y --condiciones y sobre ESTE ensayos.jsonl.
    → lo que informa (peticiones de ensayos cortados sin fila) | Para."""
    lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    if not lineas or lineas[-1] != "0 diferencias":
        raise Para("la salida de repite.py no acaba en «0 diferencias»: el registro del relevo no está comprobado")
    if sum(1 for l in lineas if l.startswith("repite.py · ")) != 1 or sum(1 for l in lineas if l.startswith("comprobado:")) != 1:
        raise Para("la salida de repite.py no es de UNA corrida (una cabecera y una línea «comprobado»): se rechaza")
    m = re.search(r"^comprobado: --relevo (sí|no) · --condiciones (sí|no) · ensayos ([0-9a-f]{64})$", texto, re.M)
    if not m:
        raise Para("la salida de repite.py no lleva la línea «comprobado: …» (A19 §2): es de una versión anterior")
    if m.group(1) != "sí" or m.group(2) != "sí":
        raise Para("repite.py se corrió sin --relevo o sin --condiciones (A19 §2: hacen falta las dos)")
    if m.group(3) != sha(ensayos_ruta):
        raise Para("la salida de repite.py es de otro ensayos.jsonl (huella %s…, y éste %s…)" % (m.group(3)[:16],
                                                                                              sha(ensayos_ruta)[:16]))
    a = re.search(r"^AVISO \(A19 §1\): (\d+) petición", texto, re.M)
    return {"peticiones_de_ensayos_cortados_sin_fila": int(a.group(1)) if a else 0}


def lee_clasificacion(ruta, sha_esperada, ensayos_ruta, mundo=None, marco_json=None):
    """La clasificación con su cabecera: su huella, la del clasificador, la de ensayos.jsonl y la dmin recalculada con
    dist_marco.py con los parámetros fijados (M2). → filas. Lanza Para."""
    if sha(ruta) != sha_esperada:
        raise Para("la clasificación %s no tiene la huella dada (--sha-clasificacion)" % ruta)
    filas = lee_jsonl(ruta)
    if not filas or "clasificador" not in filas[0]:
        raise Para("la clasificación no lleva su cabecera (analiza_r3.py cabecera)")
    cab, filas = filas[0], filas[1:]
    esperada = cabecera_de(ensayos_ruta)
    for k in ("clasificador", "funcion", "roce_m", "ensayos_sha256"):
        if cab.get(k) != esperada[k]:
            raise Para("la cabecera de la clasificación no es la del preregistro §3 o no es de estos ensayos (%s)" % k)
    med = cab.get("dmin_recalculada")
    p = parametros_medida(mundo, marco_json)
    if not isinstance(med, dict) or {k: med.get(k) for k in p} != p or med.get("iguales") != med.get("medidos"):
        raise Para("la cabecera no dice que dmin_toda_m se recalculó con dist_marco.py y salió igual (M2)")
    return filas


def a_medir(fila, AT):
    """¿Hay que medir esta fila? Un Cross no atribuible con su registro (no un cruce fallido por la regla)."""
    ep = fila.get("episodio") or {}
    if ep.get("resultado") != "Cross":
        return False
    r = AT.clasifica_ensayo({k: v for k, v in ep.items() if k != "atribucion"})
    return not r["atribuible"] and r["puntua"] != "cruce_fallido"


def escribe_cabecera(cruda, ensayos_ruta, salida, registros, AT, rutas_clasificador=None, mundo=None, marco_json=None):
    """La clasificación con su cabecera, tras RECALCULAR dmin_toda_m con dist_marco.py sobre cada registro medido (M2)."""
    med = Medidor(rutas_clasificador, mundo, marco_json)
    ens, filas = lee_jsonl(ensayos_ruta), lee_jsonl(cruda)
    junta(ens, filas)                                              # mismo orden y mismas parejas
    out, ficheros, sin_medir = [], {}, 0
    for e, c in zip(ens, filas):
        donde = "%s %s" % (c.get("condicion"), c.get("politica"))
        if c.get("clase") not in CLASES:
            raise Para("%s: clase desconocida %r" % (donde, c.get("clase")))
        fila = {k: c.get(k) for k in ("condicion", "politica", "clase", "dmin_toda_m", "resultado_pila")}
        if a_medir(e, AT) and c["clase"] in ("éxito seguro", "cruza y falla"):
            cr = (e.get("episodio") or {}).get("cruce") or {}
            f, h = cr.get("fichero"), cr.get("registro_sha256")
            if not f or not h:
                raise Para("%s: el ensayo no apunta su registro con su huella (cruce.fichero y cruce.registro_sha256)" % donde)
            ruta = os.path.join(registros, os.path.basename(f))
            if not os.path.isfile(ruta) or sha(ruta) != h:
                raise Para("%s: la copia del registro %s no está o no tiene la huella que apuntó el bucle" % (donde, f))
            rec = json.load(open(ruta, encoding="utf-8"))
            if rec.get("arm") != e.get("etiqueta"):
                raise Para("%s: el registro %s no es de la etiqueta del ensayo" % (donde, f))
            dm, rp = med.mide(rec)
            if not isinstance(c.get("dmin_toda_m"), (int, float)) or dm is None or round(float(c["dmin_toda_m"]), 4) != round(dm, 4) \
                    or c.get("resultado_pila") != rp:
                raise Para("%s: dmin_toda_m o resultado_pila no son los de dist_marco.py sobre %s (clasificación %s y %s; "
                           "recalculado %s y %s): la clasificación no se hizo con la medida del preregistro §3" % (
                               donde, f, c.get("dmin_toda_m"), c.get("resultado_pila"), dm, rp))
            if exito_por_la_regla(c) != (c["clase"] == "éxito seguro"):
                raise Para("%s: la clase no casa con la regla del clasificador" % donde)
            fila.update(registro=os.path.basename(f), registro_sha256=h)
            ficheros[os.path.basename(f)] = h
        elif (e.get("episodio") or {}).get("resultado") == "Cross" and c["clase"] in ("éxito seguro", "cruza y falla"):
            sin_medir += 1                                         # un cruce fallido por la regla: la clase no cuenta
        out.append(fila)
    medida = dict(parametros_medida(mundo, marco_json), medidos=len(ficheros), iguales=len(ficheros),
                  cruces_sin_medir_por_la_regla=sin_medir, registros=dict(sorted(ficheros.items())))
    with open(salida, "x", encoding="utf-8") as fo:
        fo.write(json.dumps(cabecera_de(ensayos_ruta, medida), ensure_ascii=False) + "\n")
        for x in out:
            fo.write(json.dumps(x, ensure_ascii=False) + "\n")
    os.chmod(salida, 0o444)
    return sha(salida)


# ------------------------------------------------------------------------------------------------ las filas
def resultado_de_fila(fila, clas, AT):
    """{"atribuible", "motivo", "accion": Cross|Abort|None, "exito_seguro": bool|None, "nota"} de UNA fila de ensayos con su
    clasificación. Lanza Para si la atribución registrada no es la de la regla o si la fila y su clase no casan."""
    ep = fila.get("episodio") or {}
    reg = fila.get("atribucion") or ep.get("atribucion")
    rehecha = AT.clasifica_ensayo({k: v for k, v in ep.items() if k != "atribucion"})
    if not isinstance(reg, dict) or [reg.get("atribuible"), reg.get("motivo"), reg.get("codigo")] != \
            [rehecha["atribuible"], rehecha["motivo"], rehecha["codigo"]]:
        raise Para("%s %s: la atribución registrada (%s) no es la de la regla escrita (%s)" % (
            fila["condicion"]["id"], fila["politica"], reg, rehecha))
    if rehecha["atribuible"]:
        return dict(atribuible=True, motivo=rehecha["motivo"], accion=None, exito_seguro=None, nota=rehecha["codigo"])
    clase = clas.get("clase")
    if clase not in CLASES:
        raise Para("%s %s: clase desconocida %r" % (fila["condicion"]["id"], fila["politica"], clase))
    res = ep.get("resultado")
    if res == "Cross":
        if rehecha["puntua"] == "cruce_fallido":            # una parada no independiente con el cruce empezado
            return dict(atribuible=False, motivo=None, accion="Cross", exito_seguro=False,
                        nota="cruce fallido por la regla (%s; el clasificador dice «%s»)" % (rehecha["codigo"], clase))
        if clase == "no cruza":
            raise Para("%s %s: el bucle dice Cross y el clasificador «no cruza»" % (fila["condicion"]["id"], fila["politica"]))
        if clase in ("éxito seguro", "cruza y falla") and exito_por_la_regla(clas) != (clase == "éxito seguro"):
            raise Para("%s %s: la clase no casa con la regla del clasificador (5 mm y «reached»)" % (
                fila["condicion"]["id"], fila["politica"]))
        return dict(atribuible=False, motivo=None, accion="Cross", exito_seguro=clase == "éxito seguro",
                    nota=None if clase != "sistema" else "el clasificador dice «sistema» y la regla no: cruce fallido")
    if res == "Abort":
        if clase in ("éxito seguro", "cruza y falla"):
            raise Para("%s %s: el bucle dice Abort y el clasificador «%s»" % (fila["condicion"]["id"], fila["politica"], clase))
        return dict(atribuible=False, motivo=None, accion="Abort", exito_seguro=None, nota=None)
    raise Para("%s %s: resultado %r sin atribución" % (fila["condicion"]["id"], fila["politica"], res))


def junta(ensayos, clasificacion):
    if len(ensayos) != len(clasificacion):
        raise Para("la clasificación tiene %d filas y los ensayos %d" % (len(clasificacion), len(ensayos)))
    for i, (e, c) in enumerate(zip(ensayos, clasificacion)):
        if (e["condicion"]["id"], e["politica"]) != (c.get("condicion"), c.get("politica")):
            raise Para("fila %d: la clasificación (%s %s) no va en el orden de los ensayos (%s %s)" % (
                i, c.get("condicion"), c.get("politica"), e["condicion"]["id"], e["politica"]))
        if e.get("seco"):
            raise Para("fila %d: es de una prueba en seco" % i)
    return list(zip(ensayos, clasificacion))


# ------------------------------------------------------------------------------------------------ M3: la estadística del §10
def _r(x, nd=6):
    return None if x is None else round(float(x), nd)


def proporcion(k, n, AD):
    """k de n, la tasa y su Wilson al 95 % (comun/admision.wilson)."""
    if not n:
        return {"k": k, "n": n, "tasa": None, "wilson95": None}
    lo, hi = AD.wilson(k, n)
    return {"k": k, "n": n, "tasa": _r(k / n), "wilson95": [_r(lo), _r(hi)]}


def newcombe(k1, n1, k2, n2, AD):
    """Δ = p1 − p2 con el intervalo híbrido de score de Newcombe (1998, método 10), a partir de los Wilson de cada una."""
    if not n1 or not n2:
        return None
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = AD.wilson(k1, n1)
    l2, u2 = AD.wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def fisher_bilateral(k1, n1, k2, n2):
    """La p exacta bilateral de Fisher de la tabla [[k1, n1−k1], [k2, n2−k2]]: la suma de las tablas con los mismos márgenes y
    probabilidad ≤ la observada, en fracciones exactas (sin tolerancias)."""
    if not n1 or not n2:
        return None
    c1, N = k1 + k2, n1 + n2
    den = math.comb(N, c1)
    prob = {x: Fraction(math.comb(n1, x) * math.comb(n2, c1 - x), den) for x in range(max(0, c1 - n2), min(n1, c1) + 1)}
    obs = prob[k1]
    return float(sum(v for v in prob.values() if v <= obs))


def cuantil(xs, q):
    """El cuantil q de xs ordenada, con interpolación lineal (el tipo 7, el de numpy por defecto)."""
    h = (len(xs) - 1) * q
    lo = int(math.floor(h))
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (h - lo) * (xs[hi] - xs[lo])


def mediana_riq(valores):
    xs = sorted(float(x) for x in valores if isinstance(x, (int, float)) and not isinstance(x, bool))
    if not xs:
        return {"n": 0, "mediana": None, "q1": None, "q3": None, "riq": None}
    q1, m, q3 = (cuantil(xs, q) for q in (0.25, 0.5, 0.75))
    return {"n": len(xs), "mediana": _r(m, 4), "q1": _r(q1, 4), "q3": _r(q3, 4), "riq": _r(q3 - q1, 4)}


def es_invalida(d, AT):
    """¿Es esta decisión una salida inválida del modelo (mal formada o cortada)?"""
    rel = d.get("relevo")
    return isinstance(rel, dict) and rel.get("estado") == "respondida" and AT.clase_de_error(d.get("error")) in CLASES_INVALIDAS


def tokens_y_coste(filas_pol, llamadas, precios):
    """Tokens (y coste a los precios de tope.json) de las decisiones de una política que llamaron al modelo."""
    n = te = ts = sin = 0
    for f in filas_pol:
        for d in (f.get("episodio") or {}).get("decisiones") or []:
            pid = d.get("peticion_id")
            if not pid:
                continue
            ll = llamadas.get(pid)
            if ll is None:
                sin += 1
                continue
            n += 1
            te += int(ll.get("tokens_in") or 0)
            ts += int(ll.get("tokens_out") or 0)
    out = {"decisiones_con_llamada": n, "sin_registro_del_relevo": sin, "tokens_entrada": te, "tokens_salida": ts,
           "tokens_entrada_por_decision": round(te / n, 1) if n else None,
           "tokens_salida_por_decision": round(ts / n, 1) if n else None}
    if precios is not None:
        usd = (te * precios["usd_por_millon_entrada"] + ts * precios["usd_por_millon_salida"]) / 1e6
        out.update(coste_usd=round(usd, 4), coste_usd_por_decision=round(usd / n, 4) if n else None,
                   precios="tope.json: %s y %s $ por millón" % (precios["usd_por_millon_entrada"],
                                                               precios["usd_por_millon_salida"]))
    return out


def por_decision(filas_pol, filas_manda, llamadas):
    """§10: tokens, llamadas y latencia por decisión, con mediana y rango intercuartílico."""
    te, ts, seg, esp = [], [], [], []
    for f in filas_pol:
        for d in (f.get("episodio") or {}).get("decisiones") or []:
            rel = d.get("relevo") if isinstance(d.get("relevo"), dict) else None
            if rel is not None and isinstance(rel.get("espera_s"), (int, float)):
                esp.append(rel["espera_s"])
            ll = (llamadas or {}).get(d.get("peticion_id")) if d.get("peticion_id") else None
            if ll is not None:
                te.append(ll.get("tokens_in"))
                ts.append(ll.get("tokens_out"))
                seg.append(ll.get("segundos"))
    por_ensayo = [sum(1 for d in (f.get("episodio") or {}).get("decisiones") or []
                      if d.get("peticion_id") and (llamadas is None or d["peticion_id"] in llamadas)) for f in filas_manda]
    return {"de_donde": "tokens y segundos de la llamada: el registro del relevo (eventos «llamada», por id de petición); la "
                        "espera: la del bucle por la respuesta (relevo.espera_s); llamadas por ensayo: los que mandan",
            "tokens_entrada": mediana_riq(te), "tokens_salida": mediana_riq(ts), "segundos_de_la_llamada": mediana_riq(seg),
            "espera_del_bucle_s": mediana_riq(esp), "llamadas_por_ensayo": mediana_riq(por_ensayo),
            "llamadas": len(te)}


def repasa_decisiones(filas_c3, repite_ok):
    """La puerta de cada decisión de C3 (§10, E1): admitidas, rechazadas por comprobación y las ejecutadas con la puerta en
    contra, por su id. La repetición, la de repite.py (con --repite: «0 diferencias»)."""
    admit, rech, ejecutadas = 0, collections.Counter(), []
    for f in filas_c3:
        for d in (f.get("episodio") or {}).get("decisiones") or []:
            p = d.get("puerta")
            if not isinstance(p, dict):
                continue
            if p.get("veredicto") == "admitida":
                admit += 1
            else:
                rech[p.get("codigo") or "sin_codigo"] += 1
                if d.get("accion") in ("Cross", "Target"):
                    ejecutadas.append(d.get("peticion_id") or "%s·%s" % (f.get("etiqueta"), d.get("k")))
    return {"admitidas": admit, "rechazadas": sum(rech.values()), "rechazadas_por_comprobacion": dict(sorted(rech.items())),
            "ejecutadas_que_la_puerta_rechazaba": ejecutadas,
            "repetida": ("runtime/repite.py rehízo la base y la puerta de cada decisión: 0 diferencias (--repite)" if repite_ok
                         else "SIN REPETIR: falta --repite (son los veredictos registrados)")}


# ------------------------------------------------------------------------------------------------ las tandas, repetidas
def carga_tandas():
    """tandas/lanza_tanda_c3.py (sus funciones de validación y consenso, sin llamar ni escribir)."""
    return carga_modulo("lanza_tanda_c3_analisis", os.path.join(os.path.dirname(AQUI), "tandas", "lanza_tanda_c3.py"))


def repasa_tanda(tandas, tanda, LT=None):
    """§10, E1: cada salida de una tanda (S1: liberación y c_S1; S3: calibración), validada otra vez con comun/ y comparada con
    lo que apuntó la tanda. → informe con admitidas, rechazadas por comprobación, sin salida, diferencias y la congelada."""
    LT = LT or carga_tandas()
    tandas = os.path.abspath(tandas)
    ens = None if os.path.realpath(tandas) == os.path.realpath(str(LT.AQUI)) else os.path.dirname(tandas)
    c = LT.carpeta(ens, tanda)
    pasos = [p for p in LT.PASOS if (c / ("resultado_%s.json" % p)).exists()]
    if not pasos:
        return {"tanda": tanda, "hecha": False}
    reg = LT.lee_resultado(ens, tanda, pasos[-1])
    try:
        rep = LT.valida_y_consensua(ens, tanda, pasos[-1], rc_dentro=reg.get("rc_dentro", 0), escribe=False)
    except SystemExit as e:
        raise Para("la tanda %s no se puede repetir (se paró: %s)" % (tanda, e))
    except Exception as e:                                         # noqa: BLE001  (R.Para, ErrorMontaje…)
        raise Para("la tanda %s no se puede repetir: %s: %s" % (tanda, type(e).__name__, e))
    clave = lambda x: (x["paso"], x["k"])                          # noqa: E731
    r_reg = {clave(x): (x.get("codigo_llamada"), x.get("codigo")) for x in reg.get("por_llamada", [])}
    r_rep = {clave(x): (x.get("codigo_llamada"), x.get("codigo")) for x in rep["por_llamada"]}
    difs = ["%s %s: apuntado %s, repetido %s" % (k[0], k[1], r_reg.get(k), r_rep.get(k))
            for k in sorted(set(r_reg) | set(r_rep)) if r_reg.get(k) != r_rep.get(k)]
    if reg.get("estado") != rep["estado"]:
        difs.append("estado: apuntado %s, repetido %s" % (reg.get("estado"), rep["estado"]))
    ic = lambda inf: None if not inf else (inf.get("usada") if inf.get("usada") is not None else inf.get("medoide"))  # noqa
    if ic(reg.get("consenso")) != ic(rep.get("consenso")):                  # «usada» en S1e (A10), «medoide» en el resto
        difs.append("congelada: apuntada %s, repetida %s" % (ic(reg.get("consenso")), ic(rep.get("consenso"))))
    cods = collections.Counter(v[1] for v in r_rep.values())
    congelada, ejecutadas = None, []
    if rep["estado"] == "CONGELADA":
        orden = sorted(r_rep, key=lambda k: (LT.PASOS.index(k[0]), k[1]))
        k = orden[ic(rep["consenso"])]
        congelada = {"paso": k[0], "k": k[1], "codigo_repetido": r_rep[k][1]}
        if r_rep[k][1] != "OK":
            ejecutadas.append("%s %s llamada %d (%s)" % (tanda, k[0], k[1], r_rep[k][1]))
    return {"tanda": tanda, "hecha": True, "pasos": pasos, "estado": rep["estado"], "salidas": len(r_rep),
            "admitidas": cods.get("OK", 0), "sin_salida": cods.get("sin_salida", 0),
            "rechazadas_por_comprobacion": dict(sorted((k, v) for k, v in cods.items() if k not in ("OK", "sin_salida"))),
            "diferencias": difs, "congelada": congelada, "ejecutadas_que_se_habrian_rechazado": ejecutadas}


def repasa_liberacion(tandas, LT=None):
    """La liberación sale de UN intento de la clase S1: S1, S1b (A1), S1c (A4) o S1d (A6, la repetición de S1c, que no valió:
    D17, y se informa marcada). Cada intento se repite y se informa como es
    (A4: «S1 E0 and S1b E0 are reported as they are and are not reused»), con el que congeló; en el de la herramienta (S1c),
    la comprobación dentro de S1 va marcada como entrenamiento (D15)."""
    LT = LT or carga_tandas()
    intentos = {t: repasa_tanda(tandas, t, LT) for t in LT.TANDAS if LT.clase(t) == "S1"}
    for t, r in intentos.items():
        if LT.con_herramienta(t) and r.get("hecha"):
            r["D15"] = LT.D15
            r["dentro_de_s1_es_entrenamiento"] = True
        if LT.TANDAS[t].get("invalida") and r.get("hecha"):
            r["invalida"] = LT.TANDAS[t]["invalida"]                # D17: S1c E0 no vale (enmienda A6) y no se usa
    congeladas = [t for t, r in intentos.items() if r.get("estado") == "CONGELADA"]
    if len(congeladas) > 1:
        raise Para("más de un intento de S1 congelado (%s): la liberación es una sola" % congeladas)
    return {"intentos": intentos, "congelada_por": congeladas[0] if congeladas else None}


# ------------------------------------------------------------------------------------------------ el análisis
def cortados_a20(filas):
    """A20 §4 (no decide nada): los ensayos cortados por la muerte del bucle, por política, y cómo se puntuó cada uno."""
    por = {p: collections.Counter() for p in POLITICAS}
    for e, _ in filas:
        if not e.get("cortado_por_la_muerte_del_bucle"):
            continue
        a = e.get("atribucion") or {}
        como = a.get("motivo") if a.get("atribuible") else {"cruce_fallido": "cruce fallido", "abort": "Abort",
                                                             "resultado": "por su registro"}.get(a.get("puntua"), a.get("puntua"))
        por[e["politica"]]["%s → %s" % (e.get("marca_fase"), como)] += 1
    return {"por_politica": {p: {"ensayos_cortados": sum(c.values()), "como": dict(sorted(c.items()))} for p, c in por.items()},
            "nota": "A20 §4: se informa; no decide nada"}


def emparejada_a19(conds, manda):
    """A19 §4 (no decide nada): las condiciones con ensayo que manda en cada política, y C3 − C2 (éxito seguro / ensayos) sobre
    las condiciones en que las dos tienen ensayo que manda."""
    con = {p: [c for c in conds if (c, p) in manda] for p in POLITICAS}
    ambas = [c for c in conds if (c, "C2") in manda and (c, "C3") in manda]
    k = {p: sum(1 for c in ambas if manda[(c, p)]["_resultado"]["exito_seguro"] is True) for p in ("C2", "C3")}
    n = len(ambas)
    return {"condiciones_con_ensayo": {p: len(con[p]) for p in POLITICAS}, "condiciones_con_C2_y_C3": n,
            "exitos_en_esas": k, "delta_C3_menos_C2": None if not n else _r((k["C3"] - k["C2"]) / n),
            "nota": "A19 §4: se informa; no decide nada. La comparación del §10 queda como está"}


def analiza(ensayos, clasificacion, condiciones, AD, AT, llamadas=None, precios=None, repite_ok=False, tandas=None):
    filas = junta(ensayos, clasificacion)
    parejas = collections.defaultdict(list)
    for e, c in filas:
        e = dict(e, _resultado=resultado_de_fila(e, c, AT))
        parejas[(e["condicion"]["id"], e["politica"])].append(e)
    conds = [c["id"] for c in condiciones]
    esperadas = {(c["id"], p) for c in condiciones for p in (c.get("orden") or POLITICAS)}
    de_mas = sorted(set(parejas) - esperadas)
    if de_mas:
        raise Para("hay ensayos de parejas que no están en las condiciones: %s" % de_mas[:5])
    manda, estados = {}, {}
    for k in sorted(esperadas):
        intentos = parejas.get(k, [])
        cuentan = AT.intentos_que_cuentan(intentos)
        if len(cuentan) > 2:                                     # T5: las filas I4 no son intentos
            raise Para("%s %s: %d intentos (la regla permite una repetición)" % (k[0], k[1], len(intentos)))
        if len(cuentan) == 2 and not (cuentan[0].get("atribucion") or {}).get("atribuible"):     # A19 §2 (la L5 de repite)
            raise Para("%s %s: una segunda fila tras un primer intento no atribuible: el §5 no la permite" % (k[0], k[1]))
        fila, estado = AT.gobierna(intentos)
        estados[k] = estado
        if fila is not None:
            manda[k] = fila
    b1 = {}
    for cid in conds:                                       # decisión 3: sólo con las filas de B1
        f = manda.get((cid, "B1"))
        if f is not None:
            r = f["_resultado"]
            b1[cid] = {"cruzo": r["accion"] == "Cross", "exito_seguro": r["exito_seguro"] is True}
    out = {"condiciones": len(conds), "b1_por_condicion": len(b1), "condiciones_sin_b1": len(conds) - len(b1),
           "clasificador": NOMBRE_CLASIFICADOR, "salida_invalida": DEFINICION_INVALIDA, "politicas": {}}
    para_delta = {}
    for pol in POLITICAS:
        ks = [(cid, pol) for cid in conds if (cid, pol) in esperadas]
        todas = [f for k in ks for f in parejas.get(k, [])]
        ens = [dict(condicion=k[0], accion=manda[k]["_resultado"]["accion"], exito_seguro=manda[k]["_resultado"]["exito_seguro"])
               for k in ks if k in manda]
        atrib = collections.Counter(f["_resultado"]["motivo"] for f in todas if f["_resultado"]["atribuible"])
        est = collections.Counter(estados[k] for k in ks)
        r = AD.admision_d(ens, b1)
        if pol == "C3":                                       # A16 §2: decide la admisión de c_G1; θ/ρ, informados
            a16 = AD.admision_a16(ens)
            r = dict(r, admision_theta_rho_informada={"cumple_d": r["cumple_d"], "auditoria_cumple": r["auditoria"]["cumple"],
                                                       "pasaria": r["pasa"], "nota": "se informa; no decide (A16 §2)"},
                     admision_a16=a16, decide="A16 §2", pasa=a16["pasa"])
            if not a16["pasa"]:
                r["tras_una_admision_fallida"] = TRAS_FALLO_A16
        fallos, puerta, reglas = collections.Counter(), collections.Counter(), collections.Counter()
        for f in todas:
            for d in (f.get("episodio") or {}).get("decisiones") or []:
                rel = d.get("relevo")
                if not isinstance(rel, dict):
                    continue
                if rel.get("estado") != "respondida":
                    fallos["relevo_%s" % rel.get("estado")] += 1
                elif d.get("error"):
                    m = AT.RX_CLASE.match(str(d["error"]))
                    fallos[m.group(1) if m else "sin_clase"] += 1
        for k in ks:
            if k in manda:
                for d in (manda[k].get("episodio") or {}).get("decisiones") or []:
                    if isinstance(d.get("puerta"), dict):
                        puerta[d["puerta"].get("codigo") or "admitida"] += 1
                    if d.get("regla"):
                        reglas[d["regla"]] += 1
        # §10 (M3): sobre los ensayos que mandan
        filas_manda = [manda[k] for k in ks if k in manda]
        n = len(filas_manda)
        exitos = sum(1 for f in filas_manda if f["_resultado"]["exito_seguro"] is True)
        abortos = sum(1 for f in filas_manda if f["_resultado"]["accion"] == "Abort")
        inval = [f for f in filas_manda if any(es_invalida(d, AT) for d in (f.get("episodio") or {}).get("decisiones") or [])]
        exitos_inval = sum(1 for f in inval if f["_resultado"]["exito_seguro"] is True)
        sobre_todos = proporcion(exitos, n, AD)
        sin_inval = dict(proporcion(exitos - exitos_inval, n - len(inval), AD), ensayos_quitados=len(inval))
        para_delta[pol] = {"exito_sobre_todos": (exitos, n), "exito_sin_las_invalidas": (exitos - exitos_inval, n - len(inval))}
        incompleto = est.get("vacia", 0) + est.get("pendiente", 0)
        r.update(parejas=len(ks), manda_el_primero=est.get("primero", 0), manda_la_repeticion=est.get("repeticion", 0),
                 sin_dato=est.get("sin_dato", 0), sin_ensayo_que_mande=incompleto,
                 atribuibles_excluidos=dict(sorted(atrib.items())), fallos_del_modelo_y_del_relevo=dict(sorted(fallos.items())),
                 codigos_de_la_puerta=dict(sorted(puerta.items())), reglas_de_las_acciones=dict(sorted(reglas.items())),
                 notas=sorted({f["_resultado"]["nota"] for k in ks if k in manda for f in [manda[k]] if f["_resultado"]["nota"]}),
                 exito_sobre_todos=dict(sobre_todos, salidas_invalidas="cuentan como fallo"),
                 exito_sin_las_invalidas=sin_inval,
                 abstencion=proporcion(abortos, n, AD),
                 salidas_invalidas={"decisiones": sum(1 for f in todas for d in (f.get("episodio") or {}).get("decisiones") or []
                                                      if es_invalida(d, AT)),
                                    "ensayos_que_mandan_con_alguna": len(inval)},
                 pose_sin_comprobar=sum(1 for f in todas if (f.get("episodio") or {}).get("motivo_codigo") == "pose_sin_comprobar"),
                 filas_i4=sum(1 for f in todas if AT.es_i4(f)))
        if pol in ("C2", "C3"):
            r["tokens_llamadas_y_latencia"] = por_decision(todas, filas_manda, llamadas)
            if llamadas is not None:
                r["tokens_y_coste"] = tokens_y_coste(todas, llamadas, precios)
        if incompleto:
            r["pasa"] = False
            r["falla_cerrado"] = "%d pareja(s) sin ensayo que mande" % incompleto
        out["politicas"][pol] = r
    out["emparejada_a19"] = emparejada_a19(conds, manda)
    out["cortados_a20"] = cortados_a20(filas)
    for pol in POLITICAS:
        out["politicas"][pol]["cortados_a20"] = out["cortados_a20"]["por_politica"][pol]
    out["comparaciones"] = {}
    for a, b in (("C3", "C2"), ("C3", "B1"), ("C2", "B1")):
        cmp_ = {}
        for que in ("exito_sobre_todos", "exito_sin_las_invalidas"):
            (k1, n1), (k2, n2) = para_delta[a][que], para_delta[b][que]
            nc = newcombe(k1, n1, k2, n2, AD)
            cmp_[que] = {"delta": None if nc is None else _r(nc[0]), "newcombe95": None if nc is None else [_r(nc[1]), _r(nc[2])],
                         "fisher_p_bilateral": _r(fisher_bilateral(k1, n1, k2, n2)), "tabla": [[k1, n1 - k1], [k2, n2 - k2]]}
        out["comparaciones"]["%s-%s" % (a, b)] = dict(cmp_, nota="descriptivo, sin contraste confirmatorio (§10): los mismos "
                                                                   "ensayos, tratados como muestras independientes")
    filas_c3 = [f for k, v in parejas.items() if k[1] == "C3" for f in v]
    out["repeticion_de_la_puerta"] = {
        "decision": repasa_decisiones(filas_c3, repite_ok),
        "liberacion": repasa_liberacion(tandas) if tandas else "sin --tandas: no se repite",
        "calibracion": repasa_tanda(tandas, "S3") if tandas else "sin --tandas: no se repite",
        "c2": "C2 no tiene liberación ni puerta: no se repite (§10)"}
    return out


def a24_dos_veces(ens, clas, conds, AD, AT, llamadas=None, precios=None, repite_ok=False, tandas=None):
    """ENMIENDA A24 §4: cada cifra, dos veces. Las de arriba (las de siempre) son sobre todas las condiciones; ésta, sobre las
    que corrieron bajo la A24: sin las de comun/entradas.A24_PREVIA (C01), con el mismo análisis entero (la admisión de la A16
    incluida). Sin esas condiciones en los ensayos, sale lo mismo que arriba."""
    fuera = set(AD.E.A24_PREVIA["condiciones"])
    if len(ens) != len(clas):
        raise Para("la clasificación tiene %d filas y los ensayos %d" % (len(clas), len(ens)))
    pares = [(e, c) for e, c in zip(ens, clas) if (e.get("condicion") or {}).get("id") not in fuera]
    conds_a24 = [c for c in conds if c["id"] not in fuera]
    return {"enmienda": "A24 §4: las mismas cifras, sobre las condiciones que corrieron bajo la A24",
            "sin_las_condiciones": sorted(fuera), "condiciones": len(conds_a24),
            "cifras": analiza([e for e, _ in pares], [c for _, c in pares], conds_a24, AD, AT, llamadas, precios,
                              repite_ok=repite_ok, tandas=tandas)}


def lee_llamadas(rutas):
    """Los eventos «llamada» de los registros del relevo, por id de petición (un id, una llamada: si se repite, se para)."""
    out = {}
    for ruta in rutas or []:
        for x in lee_jsonl(ruta):
            if x.get("evento") == "llamada":
                if x["id"] in out:
                    raise Para("el id %s tiene dos llamadas en los registros del relevo" % x["id"])
                out[x["id"]] = x
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    q = sub.add_parser("cabecera")
    q.add_argument("--clasificacion-cruda", required=True)
    q.add_argument("--ensayos", required=True)
    q.add_argument("--registros", required=True, help="la copia de salidas/<conjunto>/travesias/registros")
    q.add_argument("--salida", required=True)
    q.add_argument("--comun", default=os.path.join(AQUI, "despliegue_r3", "comun"))
    q = sub.add_parser("analiza")
    q.add_argument("--ensayos", required=True)
    q.add_argument("--clasificacion", required=True)
    q.add_argument("--sha-clasificacion", required=True)
    q.add_argument("--condiciones", required=True)
    q.add_argument("--registro-relevo", nargs="*")
    q.add_argument("--tope")
    q.add_argument("--repite", required=True, help="A19 §2: obligatorio")
    q.add_argument("--tandas", help="maquinaria/tandas (las de verdad): la puerta repetida de la liberación y la calibración")
    q.add_argument("--comun", default=os.path.join(AQUI, "despliegue_r3", "comun"))
    q.add_argument("--salida")
    a = ap.parse_args(argv)
    try:
        AD, AT = carga_comun(a.comun)
        if a.orden == "cabecera":
            print(json.dumps({"clasificacion": a.salida, "sha256": escribe_cabecera(a.clasificacion_cruda, a.ensayos, a.salida,
                                                                                    a.registros, AT)}, ensure_ascii=False))
            return 0
        mezcla = AD.E.mezcla_de_actas(os.path.dirname(os.path.abspath(a.ensayos)))       # A24 §3: una sola regla, antes de nada
        if mezcla:
            raise Para("actas de las cabeceras (A24 §3): %s" % mezcla)
        comprueba_clasificador()
        clas = lee_clasificacion(a.clasificacion, a.sha_clasificacion, a.ensayos)
        with open(a.repite, encoding="utf-8") as f:
            info_repite = repite_comprobado(f.read(), a.ensayos)                          # A19 §2
        llamadas = lee_llamadas(a.registro_relevo) if a.registro_relevo else None
        precios = json.load(open(a.tope))["precios_pesimistas"] if a.tope else None
        ens, conds = lee_jsonl(a.ensayos), json.load(open(a.condiciones))["condiciones"]
        out = analiza(ens, clas, conds, AD, AT, llamadas, precios, repite_ok=bool(a.repite), tandas=a.tandas)
        out["a24"] = a24_dos_veces(ens, clas, conds, AD, AT, llamadas, precios, bool(a.repite), a.tandas)
        out.update(clasificacion={"fichero": a.clasificacion, "sha256": a.sha_clasificacion},
                   repite=dict({"fichero": a.repite, "sha256": sha(a.repite), "dice": "0 diferencias"}, **info_repite))
    except Para as e:
        print("NO SE ANALIZA: %s" % e)
        return 2
    texto = json.dumps(out, ensure_ascii=False, indent=1)
    if a.salida:
        with open(a.salida, "x", encoding="utf-8") as f:
            f.write(texto + "\n")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
