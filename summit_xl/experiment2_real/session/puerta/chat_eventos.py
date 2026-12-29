#!/usr/bin/env python3
# chat_eventos.py · 23-dic-2026 · reduce el chat de Natan a EVENTOS y dice si CONSTA que el robot está en A.
#
# Por qué: el 23-dic, en T60 y T62, pasé una orden de parada con el robot en la primera parada y no en A
# (violación 220d02426f9d). La plantilla del conductor pide «el robot QUIETO en A». La regla que aplica esto:
# sólo consta EN_A si Natan lo ha escrito DESPUÉS de mi último GO, hace poco, y sin que después él avise de
# otra cosa, ni yo le pida moverlo a otro sitio ni le avise de un cruce. Entre dos GO tiene que haber un
# «robot in a» suyo. La ventana de Natan junta las líneas de un mensaje con « / »: aquí cuentan como líneas.
#
# Ceguera: de los mensajes de CLAUDE sólo salen etiquetas (GO, MUEVE, CRUCE, OTRO) y el número de travesía; su texto no
# se imprime (el GO lleva la orden, que puede llevar la posición pedida por el modelo). Con --claude, sólo el
# arranque de su primera línea y con los dígitos tapados. De Natan, sólo con --natan y con TODOS los dígitos tapados.
#
#   python3 chat_eventos.py CHAT [--ahora HH:MM] [--max-min 30] [--desde-linea N] [--eventos 12]
#                                [--natan] [--claude] [--retro] [--cuenta]
#   --desde-linea N   sólo cuenta un «robot in a» escrito en una línea posterior a N (mi primera mirada del día)
#   --max-min 0       sin límite de antigüedad
#   --cuenta          sólo dice cuántas líneas tiene el chat («LINEAS n»)
#   --retro           qué habría dicho la regla en cada GO ya dado (por días: un día nuevo es una hora que retrocede)
#
# Última línea: «VEREDICTO EN_A …» o «VEREDICTO NO_CONSTA motivo=…».  rc 0 EN_A · 3 NO_CONSTA · 5 no pude leer.
# Corre igual en la máquina del laboratorio (por ssh: «python3 - CHAT … < este fichero») y en el Mac con un chat de pega.
import re
import sys
import time

CAB = re.compile(r"^(\d{1,2}):(\d{2})\s+(NATAN|CLAUDE|ADRIAN)\s*:\s?(.*)$")
PERSONAS = ("NATAN", "ADRIAN")

# Coletillas que confirman y no avisan de nada: se quitan antes de mirar.
BENIGNO = re.compile(
    r"\b(?:no\s+problem|no\s+worries|"
    r"(?:and\s+)?(?:(?:it\s+is|it's|its|is|robot\s+is|robot)\s+)?(?:not\s+moving|isn't\s+moving|isnt\s+moving|"
    r"standing\s+still|stationary)|"
    r"hands\s+off(?:\s+the\s+(?:gamepad|controller|joystick))?|"
    r"(?:(?:i\s+am|i'm|im|me)\s+)?at\s+the\s+(?:emergency\s+stop|e-?stop)|"
    r"ready(?:\s+when\s+you\s+are)?)\b"
)
# La frase entera de un trozo: «robot in a», «yes robot in A», «the robot is back in A», «in a», «at point a».
EN_A = re.compile(
    r"^(?:(?:ok|okay|yes|yep|yeah|yup|done|now|and|so|right|alright)\s+)*(?:the\s+)?(?:(?:robot'?s?|summit|it)\s+)?"
    r"(?:(?:is|its|it's)\s+)?(?:(?:back|now|again|still|already)\s+)*(?:in|at|on)\s+(?:(?:position|point|pose|spot)\s+)?a"
    r"(?:\s+(?:now|again|already|still|sir|mate|boss))*$"
)
CASI = re.compile(r"\b(?:in|at|on|to)\s+(?:(?:position|point|pose|spot)\s+)?a\b")
AVISO = re.compile(
    r"\b(?:not|no|dont|don't|didnt|didn't|isnt|isn't|cant|can't|cannot|wait|stop|stopped|stuck|moved|moving|move|"
    r"drive|driving|going|off|charging|problem|error|wrong|confusing|confused|lost|hold|sorry|break|lunch|leaving|"
    r"home|but|except|almost|nearly|soon|minute|minutes|sec|second|door|corridor|crashed|hit|touched|fell|dead|"
    r"battery|emergency|finito|finished|bye|toilet|brb|afk|away|unplug|unplugged|cable|cables)\b"
)
# Yo le pido llevar el robot a otro sitio: verbo + «it / the robot», salvo «back to A» y salvo negado («do not move it»).
# (La primera versión saltaba con «not moving, hands off the gamepad»: 8 de sus 9 negativas en el chat real eran falsas.)
MUEVE = re.compile(
    r"\b(?:drive|bring|move|push|carry)\s+(?:it|the\s+robot|robot|the\s+summit)\b"
    r"(?!\s+(?:back\s+)?(?:to|in|at)\s+a\b)"
)
NEGADO = re.compile(r"(?:\bnot|n't|\bdont|\bnever)\s+(?:to\s+)?$")
# «at the stop», a secas o con «I'm», es Natan diciendo que está en la seta (contesta al «you at the emergency stop» del GO);
# «robot at the stop» no es esto y sigue siendo un aviso.
EN_LA_SETA = re.compile(r"^(?:(?:i\s+am|i'm|im|me)\s+)?at\s+the\s+stop$")
CRUCE = re.compile(r"\bdecided\s+cross\b|sesion\.sh\s+cruza\b")


def pide_mover(texto):
    t = re.sub(r"\s+", " ", texto.lower().replace("’", "'"))
    return any(not NEGADO.search(t[max(0, m.start() - 16):m.start()]) for m in MUEVE.finditer(t))
TRAV = re.compile(r"\bT(\d{2,3})\b")
SALTO_MIN = 5  # en --retro, una hora que retrocede más que esto respecto al mensaje anterior abre otro día


def trozos(texto):
    """[(frase corta en minúsculas y sin coletillas benignas, ¿venía en una pregunta?)]"""
    t = BENIGNO.sub(" ", texto.lower().replace("’", "'").replace(" / ", "\n"))
    salida = []
    for frase in re.split(r"(?<=[.!?\n])", t):
        es_pregunta = frase.strip().endswith("?")
        for p in re.split(r"[.,;:!?·\n()\[\]]+|\s+-\s+|\s+and\s+then\s+|\s+and\s+(?=i\b)", frase):
            q = re.sub(r"\s+", " ", p).strip(" '\"-")
            if q:
                salida.append((q, es_pregunta))
    return salida


def lee(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            lineas = f.read().split("\n")
    except OSError as e:
        print(f"VEREDICTO ERROR no_pude_leer={type(e).__name__}")
        sys.exit(5)
    if lineas and lineas[-1] == "":
        lineas.pop()
    mensajes = []
    for n, linea in enumerate(lineas, 1):
        m = CAB.match(linea)
        if m:
            mensajes.append({"linea": n, "min": int(m.group(1)) * 60 + int(m.group(2)),
                             "hora": f"{int(m.group(1)):02d}:{m.group(2)}", "quien": m.group(3), "texto": m.group(4)})
        elif mensajes and linea.strip():
            mensajes[-1]["texto"] += "\n" + linea.strip()
    for x in mensajes:
        x["tag"], x["aviso"], x["trav"] = "OTRO", False, "-"
        primera = x["texto"].split("\n", 1)[0].strip()
        if x["quien"] == "CLAUDE":
            if re.match(r"^GO\b", primera):
                x["tag"] = "GO"
                t = TRAV.findall(x["texto"])
                x["trav"] = "T" + t[-1] if t else "-"
            elif CRUCE.search(x["texto"].lower()):
                x["tag"] = "CRUCE"
            elif pide_mover(x["texto"]):
                x["tag"] = "MUEVE"
        elif x["quien"] in PERSONAS:
            ts = [(q, preg) for q, preg in trozos(x["texto"]) if not EN_LA_SETA.match(q)]
            dentro = [q for q, preg in ts if EN_A.match(q) and not preg]
            resto = [q for q, preg in ts if not (EN_A.match(q) and not preg)]
            if dentro:
                x["tag"] = "EN_A"
                x["aviso"] = any(AVISO.search(q) or CASI.search(q) for q in resto)
            else:
                x["tag"] = "CASI" if any(CASI.search(q) for q in resto) else "OTRO"
                x["aviso"] = any(AVISO.search(q) for q in resto)
    return mensajes, len(lineas)


def veredicto(mensajes, ahora_min, max_min, desde_linea=0):
    """(código, texto) con los mensajes dados (una lista o un tramo de ella) y la hora dada."""
    todos = [k for k, x in enumerate(mensajes) if x["tag"] == "EN_A"]
    cand = [k for k in todos if mensajes[k]["linea"] > desde_linea]
    if not cand:
        if todos and desde_linea:
            return 3, f"NO_CONSTA motivo=solo_lo_escribio_antes_de_mi_primera_mirada_de_hoy desde_linea={desde_linea}"
        return 3, "NO_CONSTA motivo=natan_no_lo_ha_escrito"
    a = mensajes[cand[-1]]
    despues = mensajes[cand[-1] + 1:]
    gos = [x for x in mensajes if x["tag"] == "GO"]
    base = f"linea={a['linea']} hora={a['hora']} ultimo_go_linea={gos[-1]['linea'] if gos else '-'}"
    for x in despues:
        if x["tag"] == "GO":
            return 3, f"NO_CONSTA motivo=hay_un_GO_mio_despues {base} go_trav={x['trav']}"
    if a["aviso"]:
        return 3, f"NO_CONSTA motivo=natan_avisa_en_el_mismo_mensaje {base}"
    for x in despues:
        if x["quien"] in PERSONAS and (x["aviso"] or x["tag"] == "CASI"):
            return 3, f"NO_CONSTA motivo=natan_escribe_otra_cosa_despues {base} linea_aviso={x['linea']}"
        if x["tag"] == "MUEVE":
            return 3, f"NO_CONSTA motivo=yo_le_pedi_moverlo_despues {base} linea_mia={x['linea']}"
        if x["tag"] == "CRUCE":
            return 3, f"NO_CONSTA motivo=avise_de_un_cruce_despues {base} linea_mia={x['linea']}"
    hace = ahora_min - a["min"]
    if hace < -2:
        return 3, f"NO_CONSTA motivo=la_hora_del_mensaje_va_por_delante_del_reloj {base} hace_min={hace}"
    if max_min and hace > max_min:
        return 3, f"NO_CONSTA motivo=lo_escribio_hace_demasiado {base} hace_min={hace} max_min={max_min}"
    return 0, f"EN_A {base} hace_min={max(hace, 0)}"


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"):
        print("VEREDICTO ERROR falta_el_chat")
        return 5
    ruta, op = args[0], args[1:]

    def valor(nombre, defecto):
        return op[op.index(nombre) + 1] if nombre in op and op.index(nombre) + 1 < len(op) else defecto

    try:
        ahora = valor("--ahora", time.strftime("%H:%M"))
        h, m = ahora.split(":")
        ahora_min = int(h) * 60 + int(m)
        max_min = int(valor("--max-min", "30"))
        cuantos = int(valor("--eventos", "12"))
        desde = int(valor("--desde-linea", "0"))
    except ValueError:
        print("VEREDICTO ERROR argumentos")
        return 5
    mensajes, n_lineas = lee(ruta)
    if "--cuenta" in op:
        print(f"LINEAS {n_lineas}")
        return 0
    if not mensajes:
        print(f"VEREDICTO ERROR chat_sin_mensajes lineas={n_lineas}")
        return 5
    if desde > n_lineas:
        print(f"VEREDICTO NO_CONSTA motivo=el_chat_tiene_menos_lineas_que_mi_marca lineas={n_lineas} desde_linea={desde}")
        return 3
    ver_natan, ver_claude = "--natan" in op, "--claude" in op

    def pinta(x):
        extra = ""
        if x["quien"] == "CLAUDE":
            if x["tag"] == "GO":
                extra = " " + x["trav"]
            if ver_claude:
                extra += " | " + re.sub(r"\d", "#", x["texto"].split("\n", 1)[0])[:34]
        else:
            extra = " AVISO" if x["aviso"] else ""
            if ver_natan:
                extra += " | " + re.sub(r"\d", "#", x["texto"].replace("\n", " / "))[:90]
        return f"EV {x['linea']} {x['hora']} {x['quien']} {x['tag']}{extra}"

    if "--retro" in op:
        # Qué habría dicho la regla en el momento de cada GO mío, con lo escrito ESE DÍA hasta entonces
        # (como si mi primera mirada del día hubiera sido antes de su primer mensaje).
        previo, inicio, n_go, n_pasa = None, 0, 0, 0
        for k, x in enumerate(mensajes):
            if previo is not None and x["min"] < previo - SALTO_MIN:
                print(f"DIA (la hora retrocede en la línea {x['linea']})")
                inicio = k
            previo = x["min"]
            if x["quien"] in PERSONAS and (x["tag"] in ("EN_A", "CASI") or ver_natan):
                print(pinta(x))
            elif x["quien"] == "CLAUDE" and x["tag"] != "GO" and ver_claude:
                print(pinta(x))
            if x["tag"] == "GO":
                codigo, v = veredicto(mensajes[inicio:k], x["min"], max_min)
                n_go += 1
                n_pasa += codigo == 0
                print(f"RETRO linea={x['linea']} hora={x['hora']} {x['trav']} → {v}")
        print(f"RETRO_TOTAL gos={n_go} habria_pasado={n_pasa} habria_negado={n_go - n_pasa}")
    else:
        for x in mensajes[-cuantos:]:
            print(pinta(x))
    codigo, v = veredicto(mensajes, ahora_min, max_min, desde)
    print(f"VEREDICTO {v} ahora={ahora} mensajes={len(mensajes)} lineas={n_lineas}")
    return codigo


if __name__ == "__main__":
    sys.exit(main())
