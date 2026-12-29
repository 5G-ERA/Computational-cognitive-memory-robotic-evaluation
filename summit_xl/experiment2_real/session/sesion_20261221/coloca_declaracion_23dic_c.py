#!/usr/bin/env python3
# coloca_declaracion_23dic_c.py · 23-dic-2026 (tarde) · TERCERA enmienda de hoy: parte de DECLARACION_20261223_b.json (la de
# las 17:02, que no se toca) y escribe DECLARACION_20261223_c.json con la nota del INCIDENTE de las filas 14 y 15 (la
# recolocación se lanzó desde la primera parada y no desde A, por una instrucción equivocada del agente a Natan) y la del
# procedimiento que rige (el de la plantilla: vuelta a A). No cambia ninguna clave con valor (lo comprueba y para si no).
#   python3 coloca_declaracion_23dic_c.py [--seco]
import json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(AQUI, "DECLARACION_20261223_b.json")
NUEVA = os.path.join(AQUI, "DECLARACION_20261223_c.json")


def main():
    seco = "--seco" in sys.argv[1:]
    a = json.load(open(BASE, encoding="utf-8"))
    d = json.loads(json.dumps(a))
    for k in ("_nota_incidente_filas_14_15", "_nota_procedimiento_recolocacion_23dic"):
        if k in d:
            sys.exit("PARO: la declaración de partida ya lleva %s" % k)
    d["_nota_incidente_filas_14_15"] = (
        "Con la enmienda _b (17:02) se puntuaron DOS episodios: claude-opus-cc C3 S1_A intento 2 (fila 14 de ensayos.jsonl; "
        "travesías T59 y T60) y claude-opus-cc C2 S1_A intento 2 (fila 15; T61 y T62). INCIDENTE, ERROR DEL AGENTE: en los dos, la "
        "recolocación pedida por el modelo (T60, T62) se lanzó DESDE LA PRIMERA PARADA y no desde A, porque el agente le escribió a "
        "Natan «Do NOT drive back to A. Leave the robot where it is» (chat de la máquina del laboratorio, 16:14 y 16:40 GMT). Eso va "
        "contra la plantilla de órdenes del conductor, que dice en la orden «parada»: «ANTES: el robot QUIETO en A (tras una parada "
        "sin cruzar, vuelta a A con el mando)», y contra lo hecho el 21 y el 22-dic y en T56 (todas las recolocaciones salieron de A, "
        "pasando por el punto de paso). Natan lo señaló a las 16:15 GMT («you told me not to drive to a / and now you say robot still "
        "in A») y el agente lo resolvió mal las dos veces. En T60 y T62 Nav2 abortó tres veces con «Failed to make progress» (sin "
        "tramo de punto de paso), el guion los dio por llegados y la alineación no se logró ninguna vez (el error creció entre "
        "intentos; Natan: «only spins left», «perpendicular to the doorframe»). Las filas 14 y 15 NO se tocan. Con las reglas "
        "declaradas quedan como están (fila 14: aparte, «abandono por nuestra colocación»; fila 15: Abort de C2, que cuenta como "
        "fallo), pero su causa es un error de procedimiento nuestro y no del modelo ni del robot: si se anulan y se repiten con el "
        "mismo número de intento lo deciden las personas (Adrián; Renxi no lo ha visto). El agente no las repite por su cuenta. "
        "Visto por el agente el 23-dic al releer la plantilla y el chat, justo antes de escribir esta enmienda (ver su fecha).")
    d["_nota_procedimiento_recolocacion_23dic"] = (
        "Desde esta enmienda rige, como antes del incidente, lo que dice la plantilla: tras una parada sin cruzar, Natan lleva el "
        "robot a A con el mando, se fija la pose en A y la orden de la parada nueva se lanza desde A (pasa por el punto de paso). "
        "No cambia ninguna clave con valor: localizador (omni, alpha5 0,05), filtro, guarda, tolerancias, compensación y topes "
        "siguen como en la enmienda _b.")
    d["fecha"] = time.strftime("%Y-%m-%d %H:%M CET")

    distintas = [k for k in d if not k.startswith("_") and k != "fecha" and d.get(k) != a.get(k)]
    faltan = [k for k in a if k not in d]
    cambiadas = [k for k in a if k.startswith("_") and d.get(k) != a.get(k)]
    if distintas or faltan or cambiadas:
        sys.exit("PARO: claves distintas de la enmienda _b: %s · faltan: %s · notas viejas cambiadas: %s"
                 % (distintas, faltan, cambiadas))
    nuevas = [k for k in d if k not in a]
    print("claves con valor: iguales a las de la enmienda _b (salvo fecha = %s); %d claves con valor"
          % (d["fecha"], len([k for k in d if not k.startswith("_")])))
    print("notas nuevas:", ", ".join(nuevas))
    tbd = [k for k, v in d.items() if not k.startswith("_") and "TBD" in json.dumps(v, ensure_ascii=False)]
    if tbd:
        sys.exit("PARO: queda algún TBD en una clave con valor: %s" % tbd)
    if seco:
        print("(en seco: no escribo)")
        return
    if os.path.exists(NUEVA):
        sys.exit("PARO: ya existe %s; no la piso" % NUEVA)
    with open(NUEVA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("escrita:", NUEVA)


if __name__ == "__main__":
    main()
