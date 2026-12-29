#!/usr/bin/env python3
# coloca_declaracion_23dic_b.py · 23-dic-2026 (tarde) · SEGUNDA enmienda de hoy: parte de DECLARACION_20261223.json (la de
# las 15:58, que no se toca) y escribe DECLARACION_20261223_b.json con las notas del cambio de alpha5, del banco T58, del
# episodio que sigue y del relevo de Adrián a Natan. No cambia ninguna clave con valor (lo comprueba y para si no es así).
#   python3 coloca_declaracion_23dic_b.py "TEXTO DEL BANCO T58" [--seco]
import json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(AQUI, "DECLARACION_20261223.json")
NUEVA = os.path.join(AQUI, "DECLARACION_20261223_b.json")


def main():
    args = [a for a in sys.argv[1:] if a != "--seco"]
    seco = "--seco" in sys.argv[1:]
    if len(args) != 1 or not args[0].strip():
        sys.exit("uso: coloca_declaracion_23dic_b.py \"TEXTO DEL BANCO T58\" [--seco]")
    banco = args[0].strip()
    a = json.load(open(BASE, encoding="utf-8"))
    d = json.loads(json.dumps(a))
    for k in ("_nota_alfa5_23dic", "_nota_banco_T58", "_nota_orden_23dic_tarde", "_nota_relevo_natan_23dic", "_nota_episodio_fila13"):
        if k in d:
            sys.exit("PARO: la declaración de partida ya lleva %s" % k)
    d["_nota_episodio_fila13"] = (
        "Con la declaración de las 15:58 se puntuó UN episodio: claude-opus-cc C2 S1_A intento 1 (fila 13 de ensayos.jsonl; "
        "travesías T55 y T56). Esta segunda enmienda rige desde el episodio siguiente; la fila 13 no se toca.")
    d["_nota_alfa5_23dic"] = (
        "23-dic, cambio en el localizador ENTRE el episodio de la fila 13 y el banco T58, con el robot quieto en A (sí de Adrián "
        "en el chat, ~16:29, a la pregunta del agente; Renxi no lo ha visto): alpha5 de AMCL pasa de 0,2 (fábrica) a 0,05, puesto "
        "en caliente a las 16:33 CET con amcl_alfa5.sh (no se reinició nada; modelo omni, alpha1 a alpha4 en 0,2, afinado "
        "0,08 · 0,2 · 180, guarda, filtro, controlador y guion del kit, sin tocar). MOTIVO: en el episodio de la fila 13 la "
        "parada que pidió el modelo (T56) dio en el registro una dispersión de 0,130 m, fuera de la guarda del conductor "
        "(0,1115 m), y la guarda cortó antes de la segunda pregunta; en las tres paradas con el modelo omni (T54, T55, T56) la "
        "parte lateral fue de 0,054 a 0,076 m, frente a 0,03 a 0,05 m en las paradas anteriores. LECTURA DEL AGENTE, no probada: "
        "en el modelo omni de nav2_amcl (código de la rama humble) el ruido lateral es la raíz de (alpha4 por giro al cuadrado "
        "más alpha5 por avance al cuadrado); alpha5 es el término que el modelo diferencial no tenía, y alpha4 NO se ha tocado. "
        "La simulación del banco 2D (sólo simulación) dio una mejora pequeña con 0,05. El cambio se pierde si se recrea o "
        "reinicia el contenedor del localizador: si eso pasa se vuelve a poner y se apunta aquí.")
    d["_nota_banco_T58"] = (
        "Banco sin modelo tras el cambio de alpha5 (sí de Adrián ~16:29; ENTER de Natan; no puntúa; nunca «cruza»), hasta una "
        "parada tecleada por nosotros, la del banco del 17-dic (-0.50 -0.041 0.1326: 0,50 m antes del plano de la puerta; no es "
        "una parada de ningún modelo). El primer intento, T57, NO ARRANCÓ: el kit paró a los 10 s en su comprobación de motores "
        "(FIN DRIVES_NO_LISTOS, 0x0637 0x0237 0x0637 0x0637) y el robot no se movió; relanzado como T58 con el permiso de Adrián "
        "de las 15:46 para ese caso concreto. Regla escrita antes (lista de control, 16:52): llega a la parada · alineación "
        "≤ 5,7° · acuse · registro válido · dispersión del REGISTRO dentro de la guarda del conductor (raíz de la suma "
        "≤ 0,1115 m y rumbo ≤ 5,75°) · FIN: DECISION_NO_CRUZA; si queda fuera no se puntúa nada más sin preguntar. RESULTADO: "
        + banco)
    d["_nota_orden_23dic_tarde"] = (
        "SEGUNDO EPISODIO DE HOY: claude-opus-cc C3 S1_A intento 2 (ronda 2, puesto 1 de «orden_episodios»; el puesto 6 de la "
        "ronda 1 es de gpt-luna-codex, que hoy no corre). Aprobado por Adrián (chat ~16:29: «si» a «…y, sólo si la dispersión "
        "entra en la guarda, sigo con el siguiente episodio de Opus con un relevo nuevo de 3 llamadas y 1 hora»). Kimi, después "
        "y sólo con Adrián delante (Bedrock).")
    d["_nota_relevo_natan_23dic"] = (
        "23-dic ~16:52, Adrián (chat): «escribe a Natan, el toma el relevo porque me voy a casa y conduzco. Tiene autoridad "
        "mientras yo no este.» Desde ese momento los sí y los no de la sesión los da Natan por el chat de la máquina del "
        "laboratorio (dicho a Natan a las 16:53). Lectura del agente, dicha a Adrián: no cubre las llamadas por Bedrock (Adrián "
        "pidió estar delante) ni cambiar la guarda de la calibración.")
    d["fecha"] = time.strftime("%Y-%m-%d %H:%M CET")

    distintas = [k for k in d if not k.startswith("_") and k != "fecha" and d.get(k) != a.get(k)]
    faltan = [k for k in a if k not in d]
    cambiadas = [k for k in a if k.startswith("_") and d.get(k) != a.get(k)]
    if distintas or faltan or cambiadas:
        sys.exit("PARO: claves distintas de la declaración de las 15:58: %s · faltan: %s · notas viejas cambiadas: %s"
                 % (distintas, faltan, cambiadas))
    nuevas = [k for k in d if k not in a]
    print("claves con valor: iguales a las de la declaración de las 15:58 (salvo fecha = %s); %d claves con valor"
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
