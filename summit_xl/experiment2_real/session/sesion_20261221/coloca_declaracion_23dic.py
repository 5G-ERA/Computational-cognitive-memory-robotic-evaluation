#!/usr/bin/env python3
# coloca_declaracion_23dic.py · 23-dic-2026 · pone en su sitio la declaración de HOY a partir del borrador de la mañana.
# No cambia ninguna clave con valor respecto a la del 22-dic (lo comprueba y para si no es así): sólo la fecha y las notas.
#   python3 coloca_declaracion_23dic.py "TEXTO DEL BANCO T52" "TEXTO DEL BANCO T54" [--seco]
# --seco: no escribe; enseña qué claves cambian. Sin --seco se niega a pisar una declaración que ya exista.
import json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BORR = os.path.join(AQUI, "DECLARACION_20261223_BORRADOR.json")
AYER = os.path.join(AQUI, "DECLARACION_20261222.json")
HOY = os.path.join(AQUI, "DECLARACION_20261223.json")


def cambia(texto, viejo, nuevo):
    if texto.count(viejo) != 1:
        sys.exit("PARO: en la nota de la enmienda no aparece exactamente una vez: «%s»" % viejo[:60])
    return texto.replace(viejo, nuevo)


def main():
    args = [a for a in sys.argv[1:] if a != "--seco"]
    seco = "--seco" in sys.argv[1:]
    if len(args) != 2 or not args[0].strip() or not args[1].strip():
        sys.exit("uso: coloca_declaracion_23dic.py \"TEXTO DEL BANCO T52\" \"TEXTO DEL BANCO T54\" [--seco]")
    banco = args[0].strip()
    banco53 = args[1].strip()
    d = json.load(open(BORR, encoding="utf-8"))
    a = json.load(open(AYER, encoding="utf-8"))

    n = d["_nota_enmienda_23dic"]
    n = cambia(n, "BORRADOR de la enmienda del 23-dic", "ENMIENDA del 23-dic")
    n = cambia(n, "(guion B; sube con sesion.sh prepara; HUELLA A CONFIRMAR con la salida de prepara antes de poner esta "
                  "declaración en su sitio)",
               "(guion B; subido con sesion.sh prepara el 23-dic entre las 14:49 y las 14:51; huella leída en el robot: "
               "caf3ed1ceede4a3d «igual»)")
    n = cambia(n, "(4) Si Adrián lo aprueba: el contenedor del filtro se reinicia tras poner el reloj en hora, con el robot quieto y "
                  "antes de la pose en A (prueba aislada del 23-dic: un salto de reloj rompe la pose del filtro sin dar error; no "
                  "medido en el robot).",
               "(4) HECHO con el sí de Adrián (23-dic ~14:05): el contenedor del filtro se reinició tras poner el reloj en hora, con "
               "el robot quieto y antes de la pose en A; ver _nota_arranque_23dic.")
    d["_nota_enmienda_23dic"] = n

    d["_nota_arranque_23dic"] = (
        "Arranque del 23-dic, antes de cualquier episodio (el robot no se movió): Natan puso el reloj (~14:31 CET). MEDIDO EN EL "
        "ROBOT, un arranque: tras el salto del reloj el filtro seguía vivo con la pose rota (a cientos de km de su origen y "
        "moviéndose con el robot quieto) → reiniciado SÓLO su contenedor a las 14:32:48 CET (sí de Adrián) y sonda bien (0,00 m). "
        "AMCL había muerto en el segundo del cambio de reloj (aserción pf_kdtree_cluster, código -6) → reiniciado SÓLO el "
        "contenedor nav-loc-localization-1 a las 14:41:53 CET (dicho a Adrián en el momento; no estaba en su sí); después "
        "summit_listo.sh de Natan (Nav2 9 de 9, afinado de AMCL 0,08 · 0,2 · 180), sonda del filtro bien, pose en A (14:48), un "
        "solo padre por marco, prepara (14:49–14:51) y UNA lectura de la variante de llegada (14:52: la declarada). Las dos "
        "cámaras paradas y las comprobaciones de salud quitadas en los 13 contenedores (sí de Adrián ~14:05), como el 22-dic. El "
        "controlador de la base no se tocó. La causa de la muerte de AMCL (¿la pose rota del filtro?) es lectura del agente, no "
        "probada.")
    d["_nota_orden_23dic"] = (
        "23-dic, Adrián (chat ~14:36): «se me ha acabado la cuota de codex, usa opus primero si funciona ya usaremos kimi». Hoy NO "
        "corre gpt-luna-codex (su sonda de hoy dio CLI_LIMITE a las 14:34 y no se repite); sus episodios quedan pendientes. Orden "
        "de hoy por decisión de Adrián: primero claude-opus-cc y después kimi; «orden_episodios» no se reescribe y cada episodio "
        "lleva su ronda e intento de siempre. PRIMER EPISODIO DE HOY: claude-opus-cc C2 S1_A intento 1 REPETIDO (Adrián, chat "
        "~15:03: «si» a «¿empiezo con Opus repitiendo su episodio C2 cortado ayer, con su relevo de 3 llamadas y 1 hora?»): el del "
        "22-dic quedó cortado por el cierre del día tras la primera decisión del modelo (fila 12, que no se toca y se lista aparte "
        "como cortado por nosotros). Renxi no lo ha visto.")
    d["_nota_banco_T52"] = (
        "Banco sin modelo antes del primer episodio puntuado con el filtro y con el guion B (sí de Adrián ~15:03; ENTER de Natan; "
        "no puntúa; nunca «cruza»). Regla escrita antes: llega a la parada · alineación ≤ 5,7° · acuse · registro válido · FIN: "
        "DECISION_NO_CRUZA. RESULTADO: " + banco)
    d["_nota_localizacion_23dic"] = (
        "23-dic, cambio en el localizador ENTRE el banco T52 y el banco T54, con el robot quieto en A (sí de Adrián en el chat, "
        "~15:39, a la pregunta del agente; Renxi no lo ha visto): robot_model_type de AMCL pasa de "
        "nav2_amcl::DifferentialMotionModel (fábrica) a nav2_amcl::OmniMotionModel, puesto en caliente a las 15:40 CET con "
        "amcl_modelo.sh (no se reinició nada; la nube se conserva; filtro, alphas 0,2, afinado 0,08 · 0,2 · 180, guarda, "
        "controlador y guion del kit, sin tocar). MOTIVO: en los dos bancos sin modelo con el filtro como odometría (T51 y T52) "
        "la dispersión de AMCL en la parada quedó unas 3 veces más ancha que en los dos sin filtro (T43, T46) y fuera de la "
        "guarda del conductor (0,1115 m · 5,75°). LECTURA DEL AGENTE, no probada: el modelo diferencial supone desplazamiento "
        "en la dirección del rumbo; la odometría del filtro lleva además el desplazamiento de lado que ve el láser cuando la "
        "base patina al girar, y con ese modelo cada actualización mete mucho más ruido (leído en el código de nav2_amcl). El "
        "cambio se pierde si se recrea el contenedor del localizador: si eso pasa se vuelve a poner y se apunta aquí.")
    d["_nota_banco_T54"] = (
        "Banco sin modelo tras el cambio del localizador (sí de Adrián ~15:39; ENTER de Natan; no puntúa; nunca «cruza»). El primer "
        "intento, T53, NO ARRANCÓ: el kit paró a los 10 s en su comprobación de motores (FIN DRIVES_NO_LISTOS: el motor 2 "
        "parpadea entre 0x0637 y 0x0237, como en T39 el 21-dic) y el robot no se movió; relanzado como T54 con el sí de Adrián "
        "(~15:46), que además permite relanzar sin preguntar ese caso concreto (negativa del kit en la comprobación de motores, "
        "sin movimiento). Regla "
        "escrita antes: la de T52 y ADEMÁS la dispersión de AMCL en la parada dentro de la guarda del conductor (raíz de la suma "
        "≤ 0,1115 m y rumbo ≤ 5,75°). RESULTADO: " + banco53)
    d["fecha"] = time.strftime("%Y-%m-%d %H:%M CET")

    distintas = [k for k in d if not k.startswith("_") and k != "fecha" and d.get(k) != a.get(k)]
    faltan = [k for k in a if not k.startswith("_") and k not in d]
    if distintas or faltan:
        sys.exit("PARO: claves con valor distintas de la declaración del 22-dic: %s · faltan: %s" % (distintas, faltan))
    notas = [k for k in d if k.startswith("_") and d.get(k) != a.get(k)]
    print("claves con valor: iguales a las del 22-dic (salvo fecha = %s)" % d["fecha"])
    print("notas nuevas o cambiadas:", ", ".join(notas))
    if seco:
        print("(en seco: no escribo)")
        return
    if os.path.exists(HOY):
        sys.exit("PARO: ya existe %s; no la piso" % HOY)
    with open(HOY, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("escrita:", HOY)


if __name__ == "__main__":
    main()
