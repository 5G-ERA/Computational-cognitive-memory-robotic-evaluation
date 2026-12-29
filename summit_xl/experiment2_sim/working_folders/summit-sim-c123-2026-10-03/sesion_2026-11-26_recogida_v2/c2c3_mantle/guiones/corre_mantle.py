#!/usr/bin/env python3
"""La lógica del lanzador de C2/C3 con un modelo de Amazon Bedrock por el punto bedrock-mantle · 28-nov-2026.
Sale de c2c3_terra/guiones/corre_terra.py (dafc617c…). NO se ejecuta directamente: lo llama el lanzador de cada alias,
c2c3_mantle/<alias>/lanza_<alias>.py, que escribe prepara_modelo.py con los sha FIJADOS dentro (las configuraciones de
todas las variantes, estos guiones y el código de llm, escalera, arnés y con_bedrock.sh con el que se preparó y se
ensayó). LAS ÚNICAS ÓRDENES QUE LLAMAN AL MODELO pasan por aquí.

Cada orden que llama:
  1. lo comprueba TODO en seco, antes de gastar nada:
     · las anclas del lanzador: que la carpeta sea la del alias, que los guiones y el código sean los del sha fijado y
       que VARIANTES.json diga lo mismo que el lanzador;
     · que no haya otra orden de un lanzador de mantle en marcha (cerrojo en c2c3_mantle/: de una en una, sea del alias
       que sea, porque el libro es uno);
     · la configuración: tiene que ser UNA de las variantes ancladas del alias, por su ruta y su sha, y pasar
       arnes_api.py comprueba-config en modo real;
     · el paso: sonda; E0 (carpeta C?_E0); la repetición de E0 por transporte («repite», carpeta C?_E0_rep1|2, sólo con
       la escalera en REPETIR_TANDA_TRANSPORTE de la tanda 1 y detrás de las tandas que esa escalera anuló); E1 (carpeta
       C?_E1, escalera en PENDIENTE_E1) o su repetición (C?_E1_rep1|2, escalera en REPETIR_TANDA_TRANSPORTE de la tanda 2);
     · la autorización (comprueba_autorizacion.py: el sí de Adrián, en el momento, para ESTE alias, ESTE paso y ESTA
       variante; una plantilla vacía o una hora imposible se rechazan) y que NO se haya usado ya: su SELLO es el sha256
       de su instante «AAAA-MM-DD HH:MM:SS» y de nada más, así que cualquier copia de una autorización gastada que
       conserve el instante —con otra zona, otra clave, otro paso, otras palabras— se rechaza; también se busca su
       sha256, los sellos con la forma que apuntaba corre_terra.py, y las tres autorizaciones que el libro real ya tenía
       gastadas el 28-nov (mantle_comun.GASTADAS_LIBRO_REAL);
     · la preparación (cond, sha de mensajes.json; en real, la de gpt-oss: los MISMOS prompts);
     · en E0, E1 y sus repeticiones, que la sonda (…/real/C2/sonda/sonda.json) haya pasado con ESTA variante;
     · la carpeta de salida: dentro de la carpeta real del alias, que no exista y sin otra corrida en curso;
     · el precio: que el pesimista de tope.json no sea menor que el de su fuente (compara_precio.py);
     · que la reserva del peor caso quepa en el tope (la misma cuenta que con_bedrock.sh).
     Si algo falla: no se reserva, no se genera clave, no se crea la carpeta de salida, sale 3 (y nunca con una traza);
  2. sólo entonces llama a con_bedrock.sh --llamadas N --motivo "…" ORDEN (sonda N=1, tanda N=5): reserva el peor caso en
     gasto.jsonl (el motivo lleva el alias, el modelo, la variante, el sha256 ENTERO de la autorización, su sello y su
     instante), genera la clave de Bedrock (dura N+1 h, como mucho 12 h) en el entorno de ORDEN y la ejecuta;
  3. ORDEN es la de siempre: sonda_mantle.py, corre_llm.py llama o escalera.py llm-tanda2, en modo real. La salida se
     filtra (fuera toda línea con «bearer») y se apunta en <alias>/logs/.
Con «reintentos» 0 en la configuración, cada llamada hace UNA petición HTTP: la reserva por llamada es exacta, y un
TIMEOUT o un error de conexión no se reintenta dentro de la llamada sino que lleva a REPETIR_TANDA_TRANSPORTE, que es otra
orden con su propio sí y su propia reserva.

  lanza_<alias>.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                       (1 llamada)
  lanza_<alias>.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION                  (5 llamadas · E0 → …/C?_E0)
  lanza_<alias>.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION         (5 llamadas · E0 otra vez → …/C?_E0_repK)
  lanza_<alias>.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION         (5 llamadas nuevas · E1 → …/C?_E1, o su
                                                                                     repetición → …/C?_E1_repK)

SÓLO EL ENSAYO EN SECO (ensayo_seco_mantle.py): con MANTLE_ENSAYO=DIR («…ensayo…», con DIR/con_bedrock_copia/ y
DIR/config_prueba/) todo es igual salvo tres cosas: con_bedrock.sh es la COPIA de DIR (su propio tope.json y su libro;
sin Llavero: un token falso), la configuración que se usa es DIR/config_prueba/<mismo nombre> (la anclada con url
127.0.0.1 y marca_prueba; se comprueba campo a campo) y el modo es «prueba» (el arnés sólo habla con 127.0.0.1); las
salidas, los registros y la sonda van bajo DIR. En real, una autorización con la marca del ensayo se rechaza.
"""
import datetime, fcntl, json, os, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402
import presupuesto_mantle as PT  # noqa: E402
import compara_precio as CP  # noqa: E402

SONDA = AQUI / "sonda_mantle.py"
CARPETA_BEDROCK_REAL = MC.CB_REAL                 # con_bedrock.sh, tope.json y gasto.jsonl de verdad
REPETICIONES = 2                                  # las de la hoja §1.T (escalera.REPETICIONES_TRANSPORTE)
DIFERENCIAS_ENSAYO = {"url", "marca_prueba", "_ensayo"}      # lo único en que una config de prueba puede diferir
GUIONES_ANCLADOS = ("mantle_comun.py", "corre_mantle.py", "comprueba_autorizacion.py", "compara_precio.py",
                    "presupuesto_mantle.py", "sonda_mantle.py")
CODIGO_ANCLADO = {"corre_llm.py": MC.CORRE_LLM, "llm_comun.py": MC.LLM_COMUN, "escalera.py": MC.ESC,
                  "arnes_api.py": MC.ARNES, "con_bedrock.sh": MC.CB_REAL / "con_bedrock.sh"}
USADA = "Una autorización = una orden que llama: hace falta un sí nuevo de Adrián, en un fichero nuevo"
PY = MC.PY
_QUIEN = ["lanzador de mantle"]


def para(motivo):
    print("%s: NO se lanza (nada reservado, ninguna clave, ninguna carpeta de salida): %s" % (_QUIEN[0], motivo),
          file=sys.stderr)
    sys.exit(3)


def comprueba_anclas(ancla, D, ens):
    """El lanzador de un alias lleva fijado con qué se preparó; si algo ha cambiado, no se lanza."""
    try:
        alias = MC.comprueba_alias(ancla["alias"])
        configs = ancla["configs"]
        if not (isinstance(ancla["modelo"], str) and ancla["modelo"] and set(configs) == set(MC.variantes())
                and ancla["url"] == MC.URL_MANTLE and isinstance(ancla["limite_tokens"], int)
                and isinstance(ancla["guiones"], dict) and isinstance(ancla["codigo"], dict)):
            raise ValueError("faltan el modelo, las ocho variantes, la url de mantle, el límite o los sha")
    except (KeyError, ValueError, TypeError) as e:
        para("el lanzador no trae un ancla completa (%s: %s): se escribe con prepara_modelo.py" % (type(e).__name__, e))
    if D.name != alias or (ens is None and D.resolve() != (MC.MANTLE / alias).resolve()):
        para("este lanzador es del alias %s y no está en su carpeta (%s)" % (alias, MC.MANTLE / alias))
    for nombre, h in ancla["guiones"].items():
        if MC.sha(AQUI / nombre) != h:
            para("guiones/%s ha cambiado desde que se preparó %s (ya no tiene el sha fijado en su lanzador): hay que "
                 "preparar otra vez (prepara_modelo.py --modelo %s) y repetir el ensayo en seco" % (nombre, alias,
                                                                                                     ancla["modelo"]))
    if set(ancla["guiones"]) != set(GUIONES_ANCLADOS) or set(ancla["codigo"]) != set(CODIGO_ANCLADO):
        para("el lanzador fija otros ficheros que los de hoy: hay que preparar otra vez (prepara_modelo.py)")
    for nombre, h in ancla["codigo"].items():
        if MC.sha(CODIGO_ANCLADO[nombre]) != h:
            para("%s ha cambiado desde que se preparó %s (ya no tiene el sha fijado en su lanzador): PARAR y decírselo a "
                 "Adrián; si el cambio es bueno, preparar otra vez y repetir el ensayo en seco" % (CODIGO_ANCLADO[nombre],
                                                                                                    alias))
    try:
        v = MC.lee_variantes(D)
    except (OSError, ValueError, KeyError) as e:
        para("VARIANTES.json de %s no se lee o no casa con sus configuraciones: %s" % (alias, e))
    if (v.get("modelo") != ancla["modelo"] or v.get("limite_tokens") != ancla["limite_tokens"]
            or {n: (x["fichero"], x["sha256"]) for n, x in v["variantes"].items()}
            != {n: tuple(x) for n, x in configs.items()}):
        para("VARIANTES.json de %s no dice lo mismo que su lanzador: hay que preparar otra vez (prepara_modelo.py)" % alias)
    return alias


def cerrojo(carpeta):
    """Una sola orden de un lanzador de mantle a la vez (el cerrojo dura lo que dura el proceso). Sin esto, dos órdenes
    lanzadas a la vez con la misma autorización pasarían las dos la comprobación de gasto.jsonl antes de que ninguna
    apuntara; y dos de alias distintos mirarían el mismo presupuesto a la vez."""
    carpeta.mkdir(parents=True, exist_ok=True)
    f = open(carpeta / MC.CERROJO, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        para("hay otra orden de un lanzador de mantle en marcha (cerrojo %s): de una en una" % (carpeta / MC.CERROJO))
    return f


def comprueba_config(ancla, D, cfg, h, ens):
    """→ (config que se usa, su sha, modo, variante). La de la orden tiene que ser una variante anclada del alias."""
    cfg = Path(cfg)
    cual = [n for n, (f, _) in ancla["configs"].items() if (D / "config" / f).resolve() == cfg.resolve()]
    if len(cual) != 1:
        para("la configuración tiene que ser una de las variantes de %s (%s/config/config_mantle_%s[.<variante>].json)"
             % (ancla["alias"], D, ancla["alias"]))
    variante = cual[0]
    f, s = ancla["configs"][variante]
    if h != s or not cfg.is_file() or MC.sha(cfg) != s:
        para("el sha256 de la configuración no es el anclado para la variante «%s» (%s)" % (variante, s))
    r = subprocess.run([PY, "-B", str(MC.ARNES), "comprueba-config", str(cfg), "--modo", "real"], capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (real) se niega: %s" % (r.stderr or r.stdout).strip()[-300:])
    c = json.loads(cfg.read_text(encoding="utf-8"))
    if (c.get("url") != ancla["url"] or c.get("modelo") != ancla["modelo"] or c.get("reintentos") != 0
            or c.get("limite_tokens") != ancla["limite_tokens"] or c.get("campo_limite_tokens") != "max_completion_tokens"
            or c.get("decodificacion") != MC.variantes()[variante][0] or c.get("_llm_semilla") is not False):
        para("la configuración de la variante «%s» no es lo que declara su nombre (url, modelo, límite, reintentos o "
             "decodificación): hay que preparar otra vez" % variante)
    if ens is None:
        return cfg, h, "real", variante
    cp = ens / "config_prueba" / f
    try:
        b = json.loads(cp.read_text())
    except (OSError, ValueError) as e:
        para("no se lee la configuración de prueba %s: %s" % (cp, e))
    distintas = sorted(k for k in set(c) | set(b) if c.get(k) != b.get(k))
    if set(distintas) - DIFERENCIAS_ENSAYO:
        para("config_prueba/%s difiere de la anclada en algo más que url/marca: %s" % (f, distintas))
    r = subprocess.run([PY, "-B", str(MC.ARNES), "comprueba-config", str(cp), "--modo", "prueba"], capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (prueba) se niega con config_prueba/%s: %s" % (f, (r.stderr or r.stdout)[-300:]))
    return cp, MC.sha(cp), "prueba", variante


def comprueba_prep(cond, prep, ens):
    prep = Path(prep)
    try:
        man = json.loads((prep / "manifiesto.json").read_text())
    except (OSError, ValueError) as e:
        para("la preparación no tiene manifiesto legible: %s" % e)
    if man.get("cond") != cond:
        para("la preparación es de %s, no de %s" % (man.get("cond"), cond))
    try:
        if MC.sha(prep / "mensajes.json") != man["ficheros"]["mensajes.json"]:
            para("mensajes.json no casa con el manifiesto de la preparación")
    except (OSError, KeyError, TypeError) as e:
        para("la preparación no tiene mensajes.json o su manifiesto no lo nombra: %s" % e)
    if ens is None:
        p0, h0 = MC.PREPS[cond]
        if prep.resolve() != p0.resolve() or man["ficheros"]["mensajes.json"] != h0:
            para("en real, %s va con la preparación de gpt-oss (%s, mensajes %s…): los MISMOS prompts" % (cond, p0, h0[:8]))
        if man.get("vistas_sinteticas"):
            para("la preparación se hizo con vistas sintéticas")
    return man


def comprueba_salida(orden, cond, salida, base):
    """La carpeta de salida: en su sitio bajo `base` (…/real), sin existir y sin otra corrida en curso."""
    s = Path(salida)
    sitio = (base / "C2" / "sonda") if orden == "sonda" else (base / cond / "corridas" / s.name)
    if s.resolve() != sitio.resolve():
        para("la salida de «%s» de %s va a %s (no a %s)" % (orden, cond, sitio if orden == "sonda" else sitio.parent, s))
    if s.exists():
        para("%s ya existe: una corrida (o sonda) no se reanuda ni se sobrescribe" % s)
    if orden != "sonda" and s.parent.exists():
        for p in s.parent.iterdir():
            c = p / "corrida.json"
            try:
                en_curso = p.is_dir() and c.exists() and json.loads(c.read_text()).get("en_curso")
            except (OSError, ValueError):
                para("no se lee %s: no se sabe si hay otra corrida en curso" % c)
            if en_curso:
                para("hay otra corrida en curso (%s): de una en una" % p)


def lee_escalera(cond, prep, escalera):
    try:
        e = json.loads(Path(escalera).read_text())
        if e.get("condicion") != cond:
            para("la escalera es de %s" % e.get("condicion"))
        if e["prep"]["mensajes_sha256"] != MC.sha(Path(prep) / "mensajes.json"):
            para("mensajes.json no es el de la tanda 1")
    except (OSError, ValueError, KeyError, TypeError) as x:
        para("no se lee la escalera %s: %s" % (escalera, x))
    return e


def repeticion(cond, tanda, clave_tanda, e, salida):
    """K de una repetición por transporte (…/C?_<tanda>_repK), comprobada contra la escalera: la escalera tiene que haber
    juzgado justo las tandas anteriores (…_<tanda>, …_rep1, …, …_rep(K-1)), en la misma carpeta, y anulado la última."""
    s = Path(salida)
    m = re.fullmatch(r"%s_%s_rep([1-9])" % (cond, tanda), s.name)
    if not m or not 1 <= int(m.group(1)) <= REPETICIONES:
        para("la repetición de %s de %s va a una carpeta %s_%s_rep1 (o _rep2, hoja §1.T): no a %s"
             % (tanda, cond, cond, tanda, s.name))
    k = int(m.group(1))
    previas = [str((s.parent / ("%s_%s%s" % (cond, tanda, "" if j == 0 else "_rep%d" % j))).resolve()) for j in range(k)]
    pasos = [p for p in e.get("pasos", []) if p.get("tanda") == clave_tanda]
    if [p.get("corrida") for p in pasos] != previas:
        para("la escalera no juzgó las tandas que van antes de la repetición %d (%s); juzgó %s"
             % (k, [Path(x).name for x in previas], [Path(str(p.get("corrida"))).name for p in pasos]))
    if not pasos[-1].get("anulada"):
        para("la última tanda que juzgó la escalera no está anulada por transporte: no hay nada que repetir")
    return k


def paso_de(orden, cond, prep, escalera, salida):
    """El paso de la autorización (sonda, E0, E0·repK, E1, E1·repK), comprobado contra la carpeta y la escalera."""
    nombre = Path(salida).name
    if orden == "sonda":
        if cond != "C2":
            para("la sonda es una sola, la de C2 (vale para C3: misma configuración)")
        return "sonda"
    if orden == "llama":
        if nombre != "%s_E0" % cond:
            para("E0 va a una carpeta %s_E0 (es %s); su repetición por transporte va con «repite»" % (cond, nombre))
        return "E0"
    e = lee_escalera(cond, prep, escalera)
    v, t = e.get("veredicto"), e.get("tanda")
    if orden == "repite":
        if not (v == "REPETIR_TANDA_TRANSPORTE" and t == 1):
            para("la escalera de %s está en %r (tanda %r): «repite» sólo con REPETIR_TANDA_TRANSPORTE de la tanda 1 "
                 "(hoja §1.T)" % (cond, v, t))
        return "E0·rep%d" % repeticion(cond, "E0", "1", e, salida)
    if v == "PENDIENTE_E1":
        if nombre != "%s_E1" % cond:
            para("E1 va a una carpeta %s_E1 (es %s)" % (cond, nombre))
        return "E1"
    if v == "REPETIR_TANDA_TRANSPORTE" and t == 2:
        return "E1·rep%d" % repeticion(cond, "E1", "2", e, salida)
    para("la escalera de %s está en %r (tanda %r): E1 sólo con PENDIENTE_E1, y su repetición sólo con "
         "REPETIR_TANDA_TRANSPORTE de la tanda 2 (hoja §1)" % (cond, v, t))


def uso(datos, filas, an=None):
    """¿Está ya gastada esta autorización (sus bytes) según las filas del libro? → (motivo | None, sha256, sello,
    instante). Pura: no lee ficheros ni sale. Se busca, por este orden:
      · su instante entre las autorizaciones que el libro real ya tenía gastadas el 28-nov (siempre, esté o no la fila);
      · su sha256 entero en alguna fila, o como principio de un «sha256 <12 o más caracteres>…» (las formas de antes);
      · su SELLO (sha256 del instante) en alguna fila: la misma autorización o una copia suya, editada como sea, que
        conserve el instante;
      · los sellos con la forma de corre_terra.py (Hora + Clave de Terra) para ese instante."""
    h = MC.sha_bytes(datos)
    an = an or CA.analiza(datos)
    if an["motivo"]:
        return "la autorización no tiene forma de autorización (%s): no se le puede sacar el sello" % an["motivo"], h, None, None
    se, inst = an["sello"], an["instante"]
    g = MC.SELLOS_GASTADOS.get(se)
    if g:
        return ("autorización YA USADA: su instante (%s) es el de la que gastó la fila %d del libro real el 28-nov (%s). %s"
                % (inst, g["fila"], g["que"], USADA)), h, se, inst
    viejos = MC.sellos_forma_terra(inst, an["zona"])
    for i, x in enumerate(filas, 1):
        if h in x or any(h.startswith(m.group(1)) for m in re.finditer(r"sha256 ([0-9a-f]{12,63})…", x)):
            return "autorización YA USADA: su sha256 (%s…) está en la fila %d de gasto.jsonl. %s" % (h[:12], i, USADA), h, se, inst
        if se in x:
            return ("autorización YA USADA: su sello (el sha256 de su instante, %s) está en la fila %d de gasto.jsonl: es "
                    "la misma autorización o una copia suya, cambiada, con el mismo instante. %s" % (inst, i, USADA)), h, se, inst
        if any(v in x for v in viejos):
            return ("autorización YA USADA: la fila %d de gasto.jsonl lleva el sello que corre_terra.py apuntaba para una "
                    "autorización de ese mismo instante (%s). %s" % (i, inst, USADA)), h, se, inst
    return None, h, se, inst


def no_usada(datos, carpeta):
    """La autorización (sus bytes) no puede estar ya en gasto.jsonl. → (sha256, sello, instante), o no se lanza."""
    try:
        filas = MC.filas_libro(carpeta)
    except (OSError, UnicodeDecodeError) as e:
        para("gasto.jsonl no se lee (%s): sin el libro no se sabe si esta autorización ya se usó" % e)
    motivo, h, se, inst = uso(datos, filas)
    if motivo:
        para(motivo)
    return h, se, inst


def comprueba_sonda_previa(base, h_uso, modo, variante):
    """E0, E1 y sus repeticiones sólo tras una sonda que PASÓ con esta misma variante."""
    f = base / "C2" / "sonda" / "sonda.json"
    try:
        s = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        para("no hay sonda que haya pasado (%s): la orden 2 de C2 va antes" % f)
    if not (s.get("pasa") is True and s.get("modo") == modo and (s.get("config") or {}).get("sha256") == h_uso):
        para("la sonda de %s no pasó con ESTA configuración (variante «%s»): si pasó con otra variante, las órdenes que "
             "tocan son las de esa variante; si no pasó, PARAR y decírselo a Adrián" % (f, variante))


def _prepara(ancla, D, args):
    """Todas las comprobaciones en seco. → lo que hace falta para lanzar. Cualquier fallo: para() (sale 3)."""
    orden = args[0]
    ens = MC.ensayo_dir()
    alias = comprueba_anclas(ancla, D, ens)
    cond = args[1]
    if cond not in MC.CONDS:
        para("COND tiene que ser C2 o C3")
    prep = escalera = None
    if orden == "sonda":
        cfg, h, aut, salida = args[2:6]
    elif orden == "llama":
        prep, salida, cfg, h, aut = args[2:7]
    else:
        prep, escalera, salida, cfg, h, aut = args[2:8]
    raiz = ens if ens else D
    logs, base = raiz / "logs", raiz / "real"
    candado = cerrojo(ens if ens else MC.MANTLE)
    carpeta_cb = MC.carpeta_bedrock(ens) if ens else CARPETA_BEDROCK_REAL
    con_bedrock = carpeta_cb / "con_bedrock.sh"
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno: aquí no hay semilla y corre_llm se negaría DESPUÉS de reservar")
    cfg_uso, h_uso, modo, variante = comprueba_config(ancla, D, cfg, h, ens)
    paso = paso_de(orden, cond, prep, escalera, salida)
    datos_aut, mot = CA.lee(aut)                  # se lee UNA vez: lo que se comprueba es lo que se busca en el libro
    if datos_aut is None:
        para("autorización: %s" % mot)
    ok, mot = CA.comprueba_datos(datos_aut, alias, ancla["modelo"], cond, paso, h, ensayo=ens is not None)
    if not ok:
        para("autorización: %s" % mot)
    h_aut, se_aut, inst_aut = no_usada(datos_aut, carpeta_cb)
    if orden != "sonda":
        comprueba_prep(cond, prep, ens)
        comprueba_sonda_previa(base, h_uso, modo, variante)
    comprueba_salida(orden, cond, salida, base)
    pasa_p, _, mot_p = CP.compara(carpeta_cb / "tope.json", CP.FUENTE, cfg)
    if not pasa_p:
        para("precio: %s (compara_precio.py; PARAR y decírselo a Adrián)" % "; ".join(mot_p))
    n = MC.N_LLAMADAS[orden]
    cabe, hecho, nuevo, tope, u = PT.cabe(carpeta_cb, n)
    if not cabe:
        para("no cabe en el tope: reservado %.2f $ + esta orden %.2f $ (%d × %.4f $) > %.2f $. Subir el tope lo aprueba "
             "Adrián en el momento; bajar el precio pesimista de tope.json también necesita su sí en el momento, y su "
             "fuente" % (hecho, nuevo, n, u, tope))
    if orden == "sonda":
        cmd = [PY, "-B", str(SONDA), "--config", str(cfg_uso), "--mensajes", str(MC.MENSAJES_SONDA[0]), "--salida", salida,
               "--modo", modo, "--sha256-config", h_uso, "--autorizacion", aut]
        if MC.sha(MC.MENSAJES_SONDA[0]) != MC.MENSAJES_SONDA[1]:
            para("los mensajes de la sonda (%s) no son los anclados" % MC.MENSAJES_SONDA[0])
    elif orden in ("llama", "repite"):
        cmd = [PY, "-B", str(MC.CORRE_LLM), "llama", "--cond", cond, "--prep", prep, "--salida", salida, "--modo", modo,
               "--config", str(cfg_uso), "--sha256-config", h_uso, "--autorizacion", aut]
    else:
        cmd = [PY, "-B", str(MC.ESC), "llm-tanda2", "--cond", cond, "--prep", prep, "--escalera", escalera, "--salida",
               salida, "--modo", modo, "--config", str(cfg_uso), "--sha256-config", h_uso, "--autorizacion", aut]
    motivo = ("Mantle · %s (%s) · %s · %s · %d llamada(s) · variante %s · autorización sha256 %s · sello %s · instante %s "
              "· %s%s" % (alias, ancla["modelo"], cond, paso, n, variante, h_aut, se_aut, inst_aut, MC.hora(),
                          " · ENSAYO EN SECO" if ens else ""))
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / ("lanza_%s_%s_%s_%s.log" % (alias, orden, cond, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    cabecera = "inicio %s · %s · %s %s · paso %s · variante %s · %s · %s · reserva %d × %.4f $ (llevamos %.2f de %.2f $)" % (
        MC.hora(), alias, orden, cond, paso, variante,
        "ENSAYO (modo prueba, copia de con_bedrock)" if ens else "REAL (Bedrock, punto mantle)", con_bedrock, n, u, hecho, tope)
    todo = [str(con_bedrock), "--llamadas", str(n), "--motivo", motivo, "/usr/bin/nice", "-n", "15"] + cmd
    return candado, todo, log, cabecera


def main(ancla, dir_alias):
    args = sys.argv[1:]
    orden = args[0] if args else ""
    forma = {"sonda": 6, "llama": 7, "repite": 8, "tanda2": 8}
    nombre = Path(sys.argv[0]).name
    _QUIEN[0] = nombre
    if orden not in forma or len(args) != forma[orden]:
        print("uso:\n  %s sonda  COND CONFIG SHA AUTORIZACION SALIDA\n"
              "  %s llama  COND PREP SALIDA CONFIG SHA AUTORIZACION\n"
              "  %s repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION\n"
              "  %s tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION" % ((nombre,) * 4), file=sys.stderr)
        sys.exit(2)
    try:
        _candado, todo, log, cabecera = _prepara(ancla, Path(dir_alias).resolve(), args)   # noqa: F841 (el cerrojo se suelta al salir)
    except SystemExit:
        raise
    except Exception as e:                       # nada reservado todavía: ni traza ni rc ambiguo
        para("error inesperado antes de reservar (%s: %s)" % (type(e).__name__, str(e)[:300]))
    env = {k: v for k, v in os.environ.items() if k not in ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3")}
    with open(log, "a", encoding="utf-8") as L:
        def di(t):
            print(t, flush=True)
            L.write(t + "\n"); L.flush()
        di(cabecera)
        p = subprocess.Popen(todo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        for linea in p.stdout:
            if "bearer" in linea.lower():
                continue
            di(linea.rstrip("\n"))
        rc = p.wait()
        di("fin %s rc=%d" % (MC.hora(), rc))
    sys.exit(rc)


if __name__ == "__main__":
    sys.exit("corre_mantle.py no se ejecuta directamente: se lanza con c2c3_mantle/<alias>/lanza_<alias>.py")
