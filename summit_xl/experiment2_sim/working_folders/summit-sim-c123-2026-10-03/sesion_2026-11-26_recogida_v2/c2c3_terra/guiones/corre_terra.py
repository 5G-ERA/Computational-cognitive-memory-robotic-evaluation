#!/usr/bin/env python3
"""Lanzador de C2/C3 con GPT-5.6 Terra en Amazon Bedrock (punto bedrock-mantle) · 28-nov-2026. LAS ÚNICAS ÓRDENES QUE
LLAMAN AL MODELO.

Papel de c2c3_local/guiones/corre_local.sh (gpt-oss local) para Bedrock. Cada orden que llama:
  1. lo comprueba TODO en seco, antes de gastar nada:
     · que no haya otra orden de corre_terra.py en marcha (cerrojo en logs/: de una en una);
     · la configuración (ruta y sha anclados, arnes_api.py comprueba-config en modo real);
     · el paso: sonda; E0 (carpeta C?_E0); la repetición de E0 por transporte («repite», carpeta C?_E0_rep1|2, sólo con
       la escalera en REPETIR_TANDA_TRANSPORTE de la tanda 1 y detrás de las tandas que esa escalera anuló); E1 (carpeta
       C?_E1, escalera en PENDIENTE_E1) o su repetición (C?_E1_rep1|2, escalera en REPETIR_TANDA_TRANSPORTE de la tanda 2);
     · la autorización (comprueba_autorizacion.py: el sí de Adrián, en el momento, para ESTE paso y ESTA configuración;
       una plantilla vacía se rechaza) y que NO se haya usado ya: si su sha256, su huella (las líneas Sí + Hora + Clave
       sin espacios) o su sello (Hora + Clave) están en alguna fila de gasto.jsonl, se rechaza (una autorización = una
       orden que llama; una copia con un byte cambiado, también);
     · la preparación (cond, sha de mensajes.json; en real, la de gpt-oss) y, en real, que la sonda haya pasado;
     · que la carpeta de salida no exista y no haya otra corrida en curso;
     · el precio: que el pesimista de tope.json no sea menor que el de su fuente (compara_precio.py);
     · que la reserva del peor caso quepa en el tope (la misma cuenta que con_bedrock.sh).
     Si algo falla: no se reserva, no se genera clave, no se crea la carpeta de salida, sale 3;
  2. sólo entonces llama a con_bedrock.sh --llamadas N --motivo "…" ORDEN (sonda N=1, tanda N=5): reserva el peor caso en
     gasto.jsonl (el motivo lleva el sha256 ENTERO de la autorización, su huella y su sello), genera la clave de Bedrock
     (dura N+1 h, como mucho 12 h) en el entorno de ORDEN y en ningún otro sitio, y la ejecuta;
  3. ORDEN es la de siempre: sonda_terra.py, corre_llm.py llama o escalera.py llm-tanda2, en modo real. La salida se
     filtra (fuera toda línea con «bearer») y se apunta en logs/.
Con «reintentos» 0 en la configuración, cada llamada hace UNA petición HTTP: la reserva por llamada es exacta, y un
TIMEOUT o un error de conexión no se reintenta dentro de la llamada sino que lleva a REPETIR_TANDA_TRANSPORTE, que es otra
orden con su propio sí y su propia reserva.

  corre_terra.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                       (1 llamada)
  corre_terra.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION                  (5 llamadas · E0 → …/C?_E0)
  corre_terra.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION         (5 llamadas · E0 otra vez → …/C?_E0_repK)
  corre_terra.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION         (5 llamadas nuevas · E1 → …/C?_E1, o su
                                                                                   repetición → …/C?_E1_repK)

SÓLO EL ENSAYO EN SECO (ensayo_seco_terra.py): con TERRA_ENSAYO=DIR («…ensayo…», con DIR/con_bedrock_copia/ y
DIR/config_prueba.json) todo es igual salvo tres cosas: con_bedrock.sh es la COPIA de DIR (su propio tope.json y su libro;
sin Llavero: un token falso), la configuración que se usa es DIR/config_prueba.json (la anclada con url 127.0.0.1 y
marca_prueba; se comprueba campo a campo) y el modo es «prueba» (el arnés sólo habla con 127.0.0.1). corrida.json dice
entonces «prueba», que no pasa por real. En real, una autorización con la marca del ensayo se rechaza.
Copia de antes de los arreglos del 28-nov por la tarde (ARREGLOS_TERRA.md): corre_terra.py.antes_20261128t.
28-nov 17:3x (MANTLE_TERRA.md; copia de antes: corre_terra.py.antes_20261128u): la configuración anclada es la del punto
bedrock-mantle (sha 8862b6a2…; la del perfil global por bedrock-runtime, dc2edb3d…, ya no se acepta: su sonda dio HTTP
400), y la autorización de un solo uso se busca además por sus huellas.
"""
import datetime, fcntl, hashlib, json, os, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TERRA = AQUI.parent                                           # c2c3_terra
V2 = TERRA.parent                                             # sesion_2026-11-26_recogida_v2
RAIZ = V2.parent                                              # summit-sim-c123-2026-10-03
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CORRE_LLM, ESC = F / "llm" / "corre_llm.py", F / "escalera" / "escalera.py"
ARNES = RAIZ / "arnes" / "arnes_api.py"
SONDA = AQUI / "sonda_terra.py"
MENSAJES_SONDA = V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json"
CON_BEDROCK_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27/con_bedrock.sh")
CONFIG = TERRA / "config" / "config_bedrock_terra.json"
SONDA_REAL = TERRA / "real" / "C2" / "sonda" / "sonda.json"   # la sonda única (C2, orden 2): E0 y E1 sólo si pasó
SHA_CONFIG = "8862b6a2b3df5a39b7a7c71f9c86db3dfafb8446c748d5f65a33c4a059e93ee4"   # punto bedrock-mantle (28-nov 17:31)
# Autorizaciones gastadas ANTES de que el motivo llevara huellas (28-nov 17:3x): su fila de gasto.jsonl sólo tiene el
# sha256 del fichero. {sha256 del fichero: (huella, sello)}, medidas el 28-nov sobre real/C2/AUTORIZACION_sonda_fallida_1.txt
# (la sonda de las 17:06, rechazada con HTTP 400). Sólo cuentan si esa fila está en el libro que se mira.
GASTADAS_SIN_HUELLA = {
    "e016d11ccb8ff12558e06bef39fc34e77226a75f4f02119f49ce5e0c38351c19": (
        "e3e6807bdd7f83886816b98c5648e5238c8cc7475e8a18cd17f4e173376180d2",
        "b53909fdda36fc5b519b2db8d6da1dee79b8398010c95258c8146a653bf76899")}
PREPS = {"C2": (V2 / "c2_preparado" / "prep_C2_v2", "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1"),
         "C3": (V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte",
                "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548")}
N_LLAMADAS = {"sonda": 1, "llama": 5, "repite": 5, "tanda2": 5}
REPETICIONES = 2                                              # las de la hoja §1.T (escalera.REPETICIONES_TRANSPORTE)
DIFERENCIAS_ENSAYO = {"url", "marca_prueba", "_ensayo"}      # lo único en que config_prueba.json puede diferir
CERROJO = ".corre_terra.cerrojo"
PY = "/usr/bin/python3"
sys.path.insert(0, str(AQUI))
import comprueba_autorizacion as CA  # noqa: E402
import presupuesto_terra as PT  # noqa: E402
import compara_precio as CP  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def para(motivo):
    print("corre_terra: NO se lanza (nada reservado, ninguna clave, ninguna carpeta de salida): %s" % motivo,
          file=sys.stderr)
    sys.exit(3)


def modo_ensayo():
    d = os.environ.get("TERRA_ENSAYO")
    if not d:
        return None
    d = Path(d).resolve()
    cb = d / "con_bedrock_copia" / "con_bedrock.sh"
    if "ensayo" not in d.name or not cb.is_file() or not (d / "config_prueba.json").is_file():
        para("TERRA_ENSAYO=%s no es una carpeta de ensayo (…ensayo…, con con_bedrock_copia/ y config_prueba.json)" % d)
    txt = cb.read_text()
    if cb.resolve() == CON_BEDROCK_REAL.resolve() or "find-generic-password" in txt or "provide_token" in txt:
        para("la copia de con_bedrock.sh del ensayo lee el Llavero o genera claves: no es una copia de ensayo")
    return d


def cerrojo(logs):
    """Una sola orden de corre_terra.py a la vez (el cerrojo dura lo que dura el proceso). Sin esto, dos órdenes lanzadas
    a la vez con la misma autorización pasarían las dos la comprobación de gasto.jsonl antes de que ninguna apuntara."""
    logs.mkdir(parents=True, exist_ok=True)
    f = open(logs / CERROJO, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        para("hay otra orden de corre_terra.py en marcha (cerrojo %s): de una en una" % (logs / CERROJO))
    return f


def comprueba_config(cfg, h, ens):
    if Path(cfg).resolve() != CONFIG.resolve():
        para("la configuración tiene que ser %s" % CONFIG)
    if h != SHA_CONFIG or sha(cfg) != SHA_CONFIG:
        para("el sha256 de la configuración no es el anclado (%s)" % SHA_CONFIG)
    r = subprocess.run([PY, "-B", str(ARNES), "comprueba-config", str(cfg), "--modo", "real"], capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (real) se niega: %s" % (r.stderr or r.stdout).strip()[-300:])
    if ens is None:
        return Path(cfg), h, "real"
    cp = ens / "config_prueba.json"
    a, b = json.loads(Path(cfg).read_text()), json.loads(cp.read_text())
    distintas = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    if set(distintas) - DIFERENCIAS_ENSAYO:
        para("config_prueba.json difiere de la anclada en algo más que url/marca: %s" % distintas)
    r = subprocess.run([PY, "-B", str(ARNES), "comprueba-config", str(cp), "--modo", "prueba"], capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (prueba) se niega con config_prueba.json: %s" % (r.stderr or r.stdout)[-300:])
    return cp, sha(cp), "prueba"


def comprueba_prep(cond, prep, ens):
    prep = Path(prep)
    try:
        man = json.loads((prep / "manifiesto.json").read_text())
    except (OSError, ValueError) as e:
        para("la preparación no tiene manifiesto legible: %s" % e)
    if man.get("cond") != cond:
        para("la preparación es de %s, no de %s" % (man.get("cond"), cond))
    if sha(prep / "mensajes.json") != man["ficheros"]["mensajes.json"]:
        para("mensajes.json no casa con el manifiesto de la preparación")
    if ens is None:
        p0, h0 = PREPS[cond]
        if prep.resolve() != p0.resolve() or man["ficheros"]["mensajes.json"] != h0:
            para("en real, %s va con la preparación de gpt-oss (%s, mensajes %s…): los MISMOS prompts" % (cond, p0, h0[:8]))
        if man.get("vistas_sinteticas"):
            para("la preparación se hizo con vistas sintéticas")
    return man


def comprueba_salida(salida, corrida=True):
    s = Path(salida)
    if s.exists():
        para("%s ya existe: una corrida (o sonda) no se reanuda ni se sobrescribe" % s)
    if corrida and s.parent.exists():
        for p in s.parent.iterdir():
            c = p / "corrida.json"
            if p.is_dir() and c.exists() and json.loads(c.read_text()).get("en_curso"):
                para("hay otra corrida en curso (%s): de una en una" % p)


def lee_escalera(cond, prep, escalera):
    try:
        e = json.loads(Path(escalera).read_text())
    except (OSError, ValueError) as x:
        para("no se lee la escalera %s: %s" % (escalera, x))
    if e.get("condicion") != cond:
        para("la escalera es de %s" % e.get("condicion"))
    if e["prep"]["mensajes_sha256"] != sha(Path(prep) / "mensajes.json"):
        para("mensajes.json no es el de la tanda 1")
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


def no_usada(aut, carpeta):
    """La autorización no puede estar ya en gasto.jsonl: con_bedrock.sh apunta en cada fila el motivo, y el motivo lleva
    su sha256 entero (antes del 28-nov por la tarde, sus 12 primeros caracteres y «…»: también se buscan) y, desde el
    28-nov a las 17:3x, su huella y su sello (comprueba_autorizacion.huellas): una copia de una autorización ya usada con
    un byte cambiado tiene otro sha256, pero la misma huella (si el cambio está fuera de las líneas Sí, Hora y Clave, o es
    de espacios) o el mismo sello (si está en las palabras del sí). → (sha256, huella, sello)."""
    h = sha(aut)
    hu, se = CA.huellas(aut)
    if not hu or not se:
        para("la autorización no tiene una línea de sí, una de hora y una de clave: no se le puede sacar la huella")
    libro = Path(carpeta) / "gasto.jsonl"
    try:
        filas = [x for x in libro.read_text(encoding="utf-8").splitlines() if x.strip()] if libro.exists() else []
    except (OSError, UnicodeDecodeError) as e:
        para("gasto.jsonl no se lee (%s): sin el libro no se sabe si esta autorización ya se usó" % e)
    usada = "Una autorización = una orden que llama: hace falta un sí nuevo de Adrián, en un fichero nuevo"
    for i, x in enumerate(filas, 1):
        if h in x or ("sha256 %s…" % h[:12]) in x:
            para("autorización YA USADA: su sha256 (%s…) está en la fila %d de gasto.jsonl. %s" % (h[:12], i, usada))
        if hu in x:
            para("autorización YA USADA: su huella (%s…: las líneas Sí + Hora + Clave sin espacios) está en la fila %d de "
                 "gasto.jsonl: es una copia, con algún byte cambiado, de una que ya se usó. %s" % (hu[:12], i, usada))
        if se in x:
            para("autorización YA USADA: su sello (%s…: las líneas Hora + Clave) está en la fila %d de gasto.jsonl: es una "
                 "copia, con las palabras cambiadas, de una que ya se usó. %s" % (se[:12], i, usada))
        for h0, (hu0, se0) in GASTADAS_SIN_HUELLA.items():
            if h0 in x and (hu == hu0 or se == se0):
                para("autorización YA USADA: es una copia cambiada de la que gastó la fila %d de gasto.jsonl (sha256 %s…, "
                     "de antes de las huellas). %s" % (i, h0[:12], usada))
    return h, hu, se


def main():
    args = sys.argv[1:]
    orden = args[0] if args else ""
    forma = {"sonda": 6, "llama": 7, "repite": 8, "tanda2": 8}
    if orden not in forma or len(args) != forma[orden]:
        print("uso:\n  corre_terra.py sonda  COND CONFIG SHA AUTORIZACION SALIDA\n"
              "  corre_terra.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION\n"
              "  corre_terra.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION\n"
              "  corre_terra.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION", file=sys.stderr)
        sys.exit(2)
    ens = modo_ensayo()
    cond = args[1]
    if cond not in ("C2", "C3"):
        para("COND tiene que ser C2 o C3")
    prep = escalera = None
    if orden == "sonda":
        cfg, h, aut, salida = args[2:6]
    elif orden == "llama":
        prep, salida, cfg, h, aut = args[2:7]
    else:
        prep, escalera, salida, cfg, h, aut = args[2:8]
    logs = (ens / "logs") if ens else (TERRA / "logs")
    _cerrojo = cerrojo(logs)                 # noqa: F841 (se suelta al salir el proceso)
    con_bedrock = (ens / "con_bedrock_copia" / "con_bedrock.sh") if ens else CON_BEDROCK_REAL
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno: con Terra no hay semilla y corre_llm se negaría DESPUÉS de reservar")
    cfg_uso, h_uso, modo = comprueba_config(cfg, h, ens)
    paso = paso_de(orden, cond, prep, escalera, salida)
    ok, mot = CA.comprueba(aut, cond, paso, SHA_CONFIG, ensayo=ens is not None)
    if not ok:
        para("autorización: %s" % mot)
    h_aut, hu_aut, se_aut = no_usada(aut, con_bedrock.parent)
    if orden != "sonda":
        comprueba_prep(cond, prep, ens)
        if ens is None:                       # en real, E0 y E1 sólo tras una sonda que pasó con esta configuración
            try:
                s = json.loads(SONDA_REAL.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                para("no hay sonda que haya pasado (%s): la orden 2 de C2 va antes" % SONDA_REAL)
            if not (s.get("pasa") is True and s.get("modo") == "real" and (s.get("config") or {}).get("sha256") == SHA_CONFIG):
                para("la sonda de %s no pasó en real con esta configuración: PARAR y decírselo a Adrián" % SONDA_REAL)
    comprueba_salida(salida, corrida=orden != "sonda")
    pasa_p, _, mot_p = CP.compara(con_bedrock.parent / "tope.json", CP.FUENTE, CONFIG)
    if not pasa_p:
        para("precio: %s (compara_precio.py; PARAR y decírselo a Adrián)" % "; ".join(mot_p))
    n = N_LLAMADAS[orden]
    cabe, hecho, nuevo, tope, u = PT.cabe(con_bedrock.parent, n)
    if not cabe:
        para("no cabe en el tope: reservado %.2f $ + esta orden %.2f $ (%d × %.4f $) > %.2f $. Subir el tope lo aprueba "
             "Adrián en el momento; bajar el precio pesimista de tope.json también necesita su sí en el momento, y su "
             "fuente" % (hecho, nuevo, n, u, tope))
    if orden == "sonda":
        cmd = [PY, "-B", str(SONDA), "--config", str(cfg_uso), "--mensajes", str(MENSAJES_SONDA), "--salida", salida,
               "--modo", modo, "--sha256-config", h_uso, "--autorizacion", aut]
    elif orden in ("llama", "repite"):
        cmd = [PY, "-B", str(CORRE_LLM), "llama", "--cond", cond, "--prep", prep, "--salida", salida, "--modo", modo,
               "--config", str(cfg_uso), "--sha256-config", h_uso, "--autorizacion", aut]
    else:
        cmd = [PY, "-B", str(ESC), "llm-tanda2", "--cond", cond, "--prep", prep, "--escalera", escalera, "--salida",
               salida, "--modo", modo, "--config", str(cfg_uso), "--sha256-config", h_uso, "--autorizacion", aut]
    motivo = "Terra · %s · %s · %d llamada(s) · autorización sha256 %s · huella %s · sello %s · %s%s" % (
        cond, paso, n, h_aut, hu_aut, se_aut, hora(), " · ENSAYO EN SECO" if ens else "")
    log = logs / ("corre_terra_%s_%s_%s.log" % (orden, cond, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    env = {k: v for k, v in os.environ.items() if k not in ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3")}
    todo = [str(con_bedrock), "--llamadas", str(n), "--motivo", motivo, "/usr/bin/nice", "-n", "15"] + cmd
    with open(log, "a", encoding="utf-8") as L:
        def di(t):
            print(t, flush=True)
            L.write(t + "\n"); L.flush()
        di("inicio %s · %s %s · paso %s · %s · %s · reserva %d × %.4f $ (llevamos %.2f de %.2f $)" % (
            hora(), orden, cond, paso, "ENSAYO (modo prueba, copia de con_bedrock)" if ens else "REAL (Bedrock, punto mantle)",
            con_bedrock, n, u, hecho, tope))
        p = subprocess.Popen(todo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        for linea in p.stdout:
            if "bearer" in linea.lower():
                continue
            di(linea.rstrip("\n"))
        rc = p.wait()
        di("fin %s rc=%d" % (hora(), rc))
    sys.exit(rc)


if __name__ == "__main__":
    main()
