#!/usr/bin/env python3
"""Lo común de C2 y C3 con un modelo de Amazon Bedrock por el punto bedrock-mantle · 28-nov-2026.

Sale de c2c3_terra/guiones (el intento con GPT-5.6 Terra, que queda como registro y no se toca). Terra no está
disponible para esta cuenta (HTTP 401 por mantle; cuotas 0 por bedrock-runtime). Aquí todo va PARAMETRIZADO por un
alias de modelo: cada alias tiene su carpeta c2c3_mantle/<alias>/ (configuraciones, órdenes, plantilla, manifiesto y un
lanzador con los sha fijados), que escribe prepara_modelo.py. Este módulo no llama a nada ni lee credenciales.

Qué fija:
  · los modelos conocidos y el alias por defecto (kimi-k2.5);
  · el punto (url de mantle) y lo que NO cambia entre variantes: 65 536 de salida en max_completion_tokens, 0
    reintentos, 1800 s, sin semilla;
  · las VARIANTES de la decodificación, en dos niveles declarados y los pasos entre ellos:
      «pleno»   temperature 1.0 + top_p 1.0 + reasoning_effort high (lo de la corrida de gpt-oss);
      «minimo»  nada: sólo max_completion_tokens (los valores por defecto del servidor, que no se conocen [H]);
      «sin_X…»  el pleno sin uno o dos campos, para quitar SÓLO lo que el punto rechace;
  · el SELLO de un solo uso de una autorización: sha256 del instante «AAAA-MM-DD HH:MM:SS» y nada más (sin zona, sin
    Clave, sin palabras; dígitos ASCII). Dos autorizaciones con el mismo instante son, para el libro, la misma;
  · las autorizaciones ya gastadas del libro real antes de este sello (GASTADAS_LIBRO_REAL), reconocidas por su instante;
  · las preparaciones (los MISMOS prompts de gpt-oss, por sha) y los mensajes de la sonda.
"""
import hashlib, json, os, re, subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MANTLE = AQUI.parent                                           # c2c3_mantle
V2 = MANTLE.parent                                             # sesion_2026-11-26_recogida_v2
RAIZ = V2.parent                                               # summit-sim-c123-2026-10-03
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CORRE_LLM, LLM_COMUN, ESC = F / "llm" / "corre_llm.py", F / "llm" / "llm_comun.py", F / "escalera" / "escalera.py"
ARNES = RAIZ / "arnes" / "arnes_api.py"
PLANTILLA_BEDROCK = F / "llm" / "config" / "config_bedrock_PLANTILLA.json"
TERRA = V2 / "c2c3_terra"                                      # el intento con Terra: registro, sólo se lee
CB_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
PY = "/usr/bin/python3"

REGION = "us-east-1"
URL_MANTLE = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
URL_RUNTIME = "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1/chat/completions"   # la de la plantilla
RUTA_MANTLE = "/v1/chat/completions"
LIMITE_TOKENS = 65536
SONDAS_DISPONIBILIDAD = TERRA / "real" / "sondas_modelos" / "resultado_1.json"      # 28-nov 19:33, tres HTTP 200

# Los modelos preparados. El id es el que devolvió el propio punto el 28-nov a las 19:33 (resultado_1.json) [R].
MODELOS = {
    "kimi-k2.5": {"id": "moonshotai.kimi-k2.5", "nombre": "Kimi K2.5 (Moonshot AI)"},
    "deepseek-v3.2": {"id": "deepseek.v3.2", "nombre": "DeepSeek V3.2"},
    "qwen3-235b": {"id": "qwen.qwen3-235b-a22b-2507", "nombre": "Qwen3 235B A22B (2507)"},
}
ALIAS_POR_DEFECTO = "kimi-k2.5"
RX_ALIAS = re.compile(r"[a-z0-9][a-z0-9.-]{1,30}")
RX_R15 = re.compile(r"claude|anthropic|codex", re.I)           # el R15 del arnés: nunca esos modelos
VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb",
        "sin_abrir", "etiquetas", "historia", "referencia", "humo", "d4", "/vistas/", "/datos/")   # los de llm y escalera

# --- variantes de la decodificación (lo único que cambia de una configuración a otra de un mismo alias)
PLENO = {"temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
CAMPOS_QUITABLES = ("reasoning_effort", "temperature", "top_p")        # el orden de los nombres de variante


def variantes():
    """{nombre: (decodificacion, campos quitados)} en el orden en que se prueban: pleno, sin uno, sin dos, minimo."""
    out = {"pleno": (dict(PLENO), ())}
    for n in (1, 2):
        for quita in _subconjuntos(n):
            out["sin_" + "_".join(quita)] = ({k: v for k, v in PLENO.items() if k not in quita}, quita)
    out["minimo"] = ({}, CAMPOS_QUITABLES)
    return out


def _subconjuntos(n):
    c = CAMPOS_QUITABLES
    if n == 1:
        return [(x,) for x in c]
    return [(c[i], c[j]) for i in range(len(c)) for j in range(i + 1, len(c))]


def variante_sin(quitados):
    """El nombre de la variante del pleno sin esos campos."""
    q = tuple(x for x in CAMPOS_QUITABLES if x in set(quitados))
    if not q:
        return "pleno"
    return "minimo" if len(q) == len(CAMPOS_QUITABLES) else "sin_" + "_".join(q)


def nivel(variante):
    return {"pleno": "pleno", "minimo": "mínimo"}.get(variante, "intermedio (el pleno sin lo que rechace el punto)")


def nombre_config(alias, variante):
    return "config_mantle_%s.json" % alias if variante == "pleno" else "config_mantle_%s.%s.json" % (alias, variante)


def descripcion_variante(decod, limite=LIMITE_TOKENS):
    partes = ["%d de salida" % limite]
    if "reasoning_effort" in decod:
        partes.append("razonamiento %s" % decod["reasoning_effort"])
    if "temperature" in decod:
        partes.append("temperatura %g" % decod["temperature"])
    if "top_p" in decod:
        partes.append("top_p %g" % decod["top_p"])
    faltan = [k for k in PLENO if k not in decod]
    if faltan:
        partes.append("sin enviar %s" % ", ".join(faltan))
    return ", ".join(partes) + ", sin semilla"


# --- las preparaciones: los MISMOS prompts de la construcción con gpt-oss, anclados por el sha de mensajes.json
PREPS = {"C2": (V2 / "c2_preparado" / "prep_C2_v2", "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1"),
         "C3": (V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte",
                "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548")}
CALCADAS = {"C2": "c2c3_local/ordenes_C2_local.txt (26-nov)",
            "C3": "c2c3_local/recorte_C3/ordenes_C3_recorte.txt (27-nov, regla A)"}
MENSAJES_SONDA = (V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json",
                  "fc3cb03bfcfbdf5522e9a79c991be731267e214721c7adfafba99b114612bef1")

# --- autorizaciones
PASOS = ("sonda", "E0", "E1", "E0·rep1", "E0·rep2", "E1·rep1", "E1·rep2")
CONDS = ("C2", "C3")
N_LLAMADAS = {"sonda": 1, "llama": 5, "repite": 5, "tanda2": 5}
FIN_SI = "FIN_DEL_SI_DE_ADRIAN_MANTLE"                         # el delimitador del heredoc entrecomillado
PLANTILLA_SI = "PALABRAS_DE_ADRIAN"
MARCA_ENSAYO = "PRUEBA EN SECO"
VENTANA_H = 2.0
ENV_ENSAYO = "MANTLE_ENSAYO"
CERROJO = ".corre_mantle.cerrojo"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def hora(fmt="+%Y-%m-%d %H:%M:%S %Z"):
    return subprocess.run(["date", fmt], capture_output=True, text=True).stdout.strip()


def clave(alias, cond, paso):
    return "mantle·%s·%s·%s" % (alias, cond, paso)


def sello_de_instante(instante):
    """El sello de un solo uso: sha256 de «AAAA-MM-DD HH:MM:SS» (19 caracteres ASCII) y nada más."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", instante):
        raise ValueError("instante mal formado: %r" % instante)
    return hashlib.sha256(instante.encode("ascii")).hexdigest()


# Las autorizaciones que el libro real (bedrock_exp2_2026-11-27/gasto.jsonl) ya tenía gastadas el 28-nov a las 19:35,
# antes de que existiera este sello: sus filas no lo llevan. Se reconocen SIEMPRE por su instante (medido en la línea
# «Hora:» de cada fichero), esté o no la fila en el libro que se mire: una copia de cualquiera de ellas, editada como
# sea, con ese mismo instante, está «YA USADA». Son tres ficheros, tres filas y cinco llamadas (1 + 1 + 3).
GASTADAS_LIBRO_REAL = (
    {"instante": "2026-11-28 17:05:54", "fila": 1, "llamadas": 1,
     "fichero": TERRA / "real" / "C2" / "AUTORIZACION_sonda_fallida_1.txt",
     "sha256": "e016d11ccb8ff12558e06bef39fc34e77226a75f4f02119f49ce5e0c38351c19",
     "que": "sonda de Terra por bedrock-runtime (17:06, HTTP 400)"},
    {"instante": "2026-11-28 19:08:03", "fila": 2, "llamadas": 1,
     "fichero": TERRA / "real" / "C2" / "AUTORIZACION_sonda.txt",
     "sha256": "de7c1644c6a2be534dfeaece5a15a6d85006ce34d27bbd032045f768b657250e",
     "que": "sonda de Terra por bedrock-mantle (19:08, HTTP 401)"},
    {"instante": "2026-11-28 19:33:35", "fila": 3, "llamadas": 3,
     "fichero": TERRA / "real" / "sondas_modelos" / "AUTORIZACION_sondas_modelos.txt",
     "sha256": "0689ea521ed54da2495f506393aa6f878ad80edfcc02da6252bb392093f55891",
     "que": "tres sondas de disponibilidad por mantle (19:33: Kimi K2.5, DeepSeek V3.2, Qwen3 235B)"},
)
SELLOS_GASTADOS = {sello_de_instante(g["instante"]): g for g in GASTADAS_LIBRO_REAL}


def sellos_forma_terra(instante, zona):
    """Los sellos que corre_terra.py (28-nov, 17:3x) apuntaba en el libro para una autorización de ESE instante: sha256
    de las líneas «Hora:» + «Clave: terra·<cond>·<paso>» sin espacios. Sirve para que una autorización de Terra ya
    gastada no vuelva a valer reescrita con la forma de aquí. Con la zona que lleve la línea y sin zona."""
    out = set()
    for z in (zona or "", ""):
        h = "Hora:" + re.sub(r"\s+", "", instante) + z
        for cond in CONDS:
            for paso in PASOS:
                out.add(hashlib.sha256(("%s\nClave:terra·%s·%s" % (h, cond, paso)).encode("utf-8")).hexdigest())
    return out


# --- el «modelo devuelto», estricto, y el error del proveedor (los usan la sonda y la lectura de tokens)
CAMPOS_PETICION = ("max_completion_tokens", "reasoning_effort", "temperature", "top_p", "model", "messages")
MAX_ERROR = 300


def admitidos(cfg):
    """Los valores de «model» que se admiten en la respuesta: el id configurado y, si los hay, los que la configuración
    DECLARA en «_modelo_devuelto_declarado» (se declaran después de ver una sonda, con su evidencia)."""
    dec = cfg.get("_modelo_devuelto_declarado") or {}
    extra = [x for x in (dec.get("valores") or []) if isinstance(x, str) and x]
    return [cfg.get("modelo")] + [x for x in extra if x != cfg.get("modelo")]


def modelo_aceptado(cfg, devuelto):
    """→ (acepta, regla): «exacto», «declarado» o el motivo del rechazo. Igualdad letra a letra, sin normalizar: ni
    prefijos, ni sufijos de versión, ni mayúsculas."""
    if not isinstance(devuelto, str) or not devuelto or devuelto == "NO_DEVUELTO":
        return False, "no_devuelto"
    adm = admitidos(cfg)
    if devuelto == adm[0]:
        return True, "exacto"
    if devuelto in adm[1:]:
        return True, "declarado"
    return False, "otro_modelo"


def error_proveedor(cuerpo):
    """Del cuerpo de una respuesta de ERROR HTTP (del proveedor, no del modelo): código, tipo, parámetro, los primeros
    300 caracteres del mensaje y qué campos de la petición nombra. None si no hay cuerpo."""
    if not cuerpo:
        return None
    txt = cuerpo.decode("utf-8", "replace") if isinstance(cuerpo, (bytes, bytearray)) else str(cuerpo)
    e = {"codigo": None, "tipo": None, "parametro": None, "mensaje": None}
    try:
        d = json.loads(txt)
    except ValueError:
        d = None
    if isinstance(d, dict):
        x = d.get("error") if isinstance(d.get("error"), dict) else d
        for k_e, ks in (("codigo", ("code",)), ("tipo", ("type",)), ("parametro", ("param", "parameter")),
                        ("mensaje", ("message", "Message", "detail"))):
            for k in ks:
                if isinstance(x.get(k), (str, int)) and not isinstance(x.get(k), bool):
                    e[k_e] = str(x[k])[:MAX_ERROR]
                    break
    if e["mensaje"] is None:
        e["mensaje"] = txt[:MAX_ERROR]
    donde = " ".join(str(v) for v in e.values() if v)
    e["campos_nombrados"] = [c for c in CAMPOS_PETICION if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % c, donde)]
    return e


# --- carpetas de un alias
def comprueba_alias(alias):
    if not isinstance(alias, str) or not RX_ALIAS.fullmatch(alias):
        raise ValueError("alias no válido (minúsculas, cifras, punto y guion): %r" % alias)
    if alias in ("guiones", "variantes") or any(v.strip("/") in alias for v in VETO) or RX_R15.search(alias):
        raise ValueError("alias reservado o vetado: %r" % alias)
    return alias


def dir_alias(alias, raiz=None):
    return Path(raiz or MANTLE) / comprueba_alias(alias)


def lee_variantes(d):
    """VARIANTES.json de la carpeta de un alias (lo escribe prepara_modelo.py), comprobado contra los ficheros."""
    d = Path(d)
    v = json.loads((d / "config" / "VARIANTES.json").read_text(encoding="utf-8"))
    if v.get("alias") != d.name:
        raise ValueError("VARIANTES.json es del alias %r, no de %r" % (v.get("alias"), d.name))
    for nombre, x in v["variantes"].items():
        f = d / "config" / x["fichero"]
        if x["fichero"] != nombre_config(v["alias"], nombre) or not f.is_file() or sha(f) != x["sha256"]:
            raise ValueError("la configuración de la variante «%s» no está o no tiene el sha de VARIANTES.json" % nombre)
    return v


def ordenes_de(d, alias, variante, cond):
    """Dónde están escritas las órdenes de una variante."""
    d = Path(d)
    if variante == "pleno":
        return d / ("ordenes_%s_%s.txt" % (cond, alias))
    return d / "variantes" / variante / ("ordenes_%s_%s.%s.txt" % (cond, alias, variante))


# --- el ensayo en seco
def ensayo_dir():
    """La carpeta del ensayo en seco (MANTLE_ENSAYO) o None. Tiene que llamarse «…ensayo…», traer la COPIA de
    con_bedrock.sh (sin Llavero ni generación de claves) y las configuraciones de prueba. Si no, ValueError."""
    d = os.environ.get(ENV_ENSAYO)
    if not d:
        return None
    d = Path(d).resolve()
    cb = d / "con_bedrock_copia" / "con_bedrock.sh"
    if "ensayo" not in d.name or not cb.is_file() or not (d / "config_prueba").is_dir():
        raise ValueError("%s=%s no es una carpeta de ensayo (…ensayo…, con con_bedrock_copia/ y config_prueba/)"
                         % (ENV_ENSAYO, d))
    txt = cb.read_text()
    if cb.resolve() == (CB_REAL / "con_bedrock.sh").resolve() or "find-generic-password" in txt or "provide_token" in txt:
        raise ValueError("la copia de con_bedrock.sh del ensayo lee el Llavero o genera claves: no es una copia de ensayo")
    return d


def carpeta_bedrock(ens=None):
    """La carpeta de con_bedrock.sh, tope.json y gasto.jsonl: la copia del ensayo o la real."""
    return (Path(ens) / "con_bedrock_copia") if ens else CB_REAL


def filas_libro(carpeta):
    """Las filas (texto) de gasto.jsonl. OSError/UnicodeDecodeError si no se lee: quien llama decide."""
    libro = Path(carpeta) / "gasto.jsonl"
    if not libro.exists():
        return []
    return [x for x in libro.read_text(encoding="utf-8").splitlines() if x.strip()]
