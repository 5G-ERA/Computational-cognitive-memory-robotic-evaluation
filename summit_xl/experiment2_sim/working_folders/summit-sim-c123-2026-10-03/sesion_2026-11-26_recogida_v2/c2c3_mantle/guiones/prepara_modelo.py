#!/usr/bin/env python3
"""Prepara C2 y C3 para UN modelo de Amazon Bedrock por el punto bedrock-mantle: todo lo que hace falta para lanzar, bajo
c2c3_mantle/<alias>/ · 28-nov-2026. Hace el papel de c2c3_terra/guiones/ajusta_config_terra.py (be1a17a0…), para
cualquier modelo. No llama a nada, no lee credenciales.

  prepara_modelo.py                                   (el modelo por defecto: moonshotai.kimi-k2.5 → kimi-k2.5)
  prepara_modelo.py --modelo deepseek.v3.2            (un modelo conocido: su alias y su nombre salen de mantle_comun)
  prepara_modelo.py --modelo ID --alias A --nombre N  (un modelo nuevo)
  prepara_modelo.py --modelo ID --limite-tokens 32768 (otro límite de salida: cambia TODAS las configuraciones)
  prepara_modelo.py --modelo ID --modelo-devuelto X --evidencia "…"   (declara que el punto devuelve X como «model»)

Qué escribe en c2c3_mantle/<alias>/:
  config/config_mantle_<alias>_base.json     la salida de `corre_llm.py config-bedrock --modelo ID --region us-east-1`
                                             (el programa de siempre, sin tocar; lleva su hora; sólo es el origen)
  config/config_mantle_<alias>.json          la variante «pleno»: la base con la url de mantle, max_completion_tokens
                                             65 536, 0 reintentos, temperature 1.0, top_p 1.0 y reasoning_effort high
  config/config_mantle_<alias>.<variante>.json   las otras siete: el pleno sin uno o dos de esos tres campos, y «minimo»
                                             (sin los tres: sólo max_completion_tokens)
  config/VARIANTES.json                      la tabla variante → fichero → sha256
  lanza_<alias>.py                           el lanzador, con los sha FIJADOS dentro: las ocho configuraciones, los
                                             guiones que toman parte en una llamada y el código de llm, escalera, arnés
                                             y con_bedrock.sh tal como están hoy
  ordenes_C2_<alias>.txt, ordenes_C3_<alias>.txt             las órdenes de la variante «pleno» (las de defecto)
  variantes/<variante>/ordenes_C?_<alias>.<variante>.txt     las de cada una de las otras
  AUTORIZACION_PLANTILLA.txt, MANIFIESTO_<alias>.json
Las configuraciones NO llevan fecha: con el mismo modelo, el mismo límite y la misma plantilla salen byte a byte iguales
(mismo sha), así que preparar dos veces no cambia nada. Si algo cambia y ya hay algo hecho en <alias>/real o
<alias>/logs, lo de antes se conserva en <alias>/antes_<fecha>/ y, si lo que cambia es una configuración, hace falta
--motivo (una sonda hecha con la de antes deja de valer). Sin nada hecho, se reescribe sin más.
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402
import corre_mantle as CM  # noqa: E402
import escribe_ordenes_mantle as EO  # noqa: E402
import escribe_manifiesto_mantle as EM  # noqa: E402


def vuelca(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def disponibilidad(modelo):
    """Lo que dio la sonda de disponibilidad del 28-nov a las 19:33 para este id, si la hubo (resultado_1.json)."""
    f = MC.SONDAS_DISPONIBILIDAD
    if not f.is_file():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        r = [x for x in d.get("resultados", []) if x.get("modelo") == modelo]
    except (ValueError, AttributeError):
        return None
    if len(r) != 1:
        return None
    r = r[0]
    texto = str(r.get("texto") or "").strip()
    return {"cuando": d.get("cuando"), "http": r.get("http"), "modelo_devuelto": r.get("modelo_devuelto"),
            "finish_reason": r.get("finish_reason"), "uso": r.get("uso"), "segundos": r.get("segundos"),
            "forma_del_texto": "el JSON dentro de un bloque cercado (```json … ```)" if texto.startswith("```")
            else "el JSON solo" if texto.startswith("{") else "otra",
            "cuerpo_enviado": "model, messages (los de la sonda) y max_completion_tokens 512; ningún otro parámetro [C: "
                              "sonda_modelos.py]",
            "fuente": str(f), "sha256": MC.sha(f),
            "quien": "la lanzó el agente principal con el sí de Adrián de las 19:33, fuera del arnés [R]"}


def config_de(plantilla, sha_plantilla, alias, modelo, nombre, variante, limite, declarado, disp):
    """La configuración del arnés para una variante. Sin fechas: el mismo sha siempre que nada de esto cambie."""
    decod, quitados = MC.variantes()[variante]
    c = dict(plantilla)
    c["modelo"] = modelo
    c["url"] = MC.URL_MANTLE
    c["campo_limite_tokens"] = "max_completion_tokens"
    c["limite_tokens"] = limite
    c["decodificacion"] = decod
    c["reintentos"] = 0
    c["_cond"] = "C2 y C3 (la misma configuración; cada condición en su proceso y su carpeta)"
    c["_que_mantle"] = (
        "C2 y C3 del Experimento 2 con %s en Amazon Bedrock, por el punto bedrock-mantle de %s (id «%s», alias %s). "
        "GPT-5.6 Terra no está disponible para esta cuenta (28-nov-2026: HTTP 400 por bedrock-runtime a las 17:06 y HTTP "
        "401 por mantle a las 19:08); con el sí de Adrián de las 19:33 («la 4, en el pasado a funcionado perfectamente.») "
        "se probó la disponibilidad de otros modelos de la cuenta por mantle. Los mismos ajustes que la corrida local de "
        "gpt-oss-120b (26-nov: razonamiento «high», 65 536 de salida, temperatura 1, top_p 1) hasta donde el punto los "
        "acepte, y eso no se sabe hasta la sonda [H]: por eso hay una configuración por variante. Sin semilla. Sin "
        "versión fijable salvo la que lleve el propio id. Se ancla por su sha256 antes de la primera llamada."
        % (nombre, MC.REGION, modelo, alias))
    c["_punto_mantle"] = ("«_url_plantilla» es la de la plantilla de corre_llm.py config-bedrock (bedrock-runtime) y NO es la "
                          "url de esta configuración: la url es la del punto bedrock-mantle. El precio de este modelo por "
                          "este punto NO está comprobado.")
    c["_variante"] = {
        "nombre": variante, "nivel": MC.nivel(variante), "campos_quitados_del_pleno": list(quitados),
        "pleno": dict(MC.PLENO),
        "que": ("el nivel pleno: lo de la corrida de gpt-oss" if variante == "pleno" else
                "el nivel mínimo: sólo max_completion_tokens; la temperatura, el top_p y el razonamiento quedan en los "
                "valores por defecto del servidor, que no se conocen [H]" if variante == "minimo" else
                "el nivel pleno sin %s (para quitar sólo lo que el punto rechace); lo que no se envía queda en el valor "
                "por defecto del servidor, que no se conoce [H]" % ", ".join(quitados)),
        "cuando_se_usa": ("la sonda la prueba primero" if variante == "pleno" else
                          "sólo si la sonda de otra variante da un HTTP 400 por un parámetro, que_quitar.py dice ésta y "
                          "Adrián da otro sí")}
    c["_modelo_devuelto_declarado"] = declarado
    c["_ajustes_mantle"] = {
        "plantilla": {"ruta": str(MC.PLANTILLA_BEDROCK), "sha256": sha_plantilla},
        "base": "config_mantle_%s_base.json: lo que escribe `corre_llm.py config-bedrock --modelo %s --region %s`. Esta "
                "configuración es esa base (sin su hora) con los cambios de abajo" % (alias, modelo, MC.REGION),
        "cambios": [
            {"campo": "url", "plantilla": MC.URL_RUNTIME, "ahora": MC.URL_MANTLE,
             "motivo": "el punto bedrock-mantle, el de las sondas de disponibilidad del 28-nov a las 19:33 (HTTP 200). "
                       "corre_llm.py config-bedrock sólo escribe la url de bedrock-runtime: se cambia aquí, sin tocar ese "
                       "programa. El arnés no restringe el host en modo real: sólo exige https [C]"},
            {"campo": "campo_limite_tokens", "plantilla": "max_tokens", "ahora": "max_completion_tokens",
             "motivo": "el campo que llevaron las sondas de disponibilidad (HTTP 200) [C: sonda_modelos.py]"},
            {"campo": "limite_tokens", "plantilla": 32768, "ahora": limite,
             "motivo": "65 536 es el de la corrida local de gpt-oss (26-nov). Que este modelo lo admita por mantle es [H] "
                       "hasta la sonda: las de disponibilidad pidieron 512"},
            {"campo": "decodificacion", "plantilla": {"temperature": 1.0, "top_p": 1.0}, "ahora": decod,
             "motivo": "variante «%s»: %s. Qué acepta el punto para este modelo no se sabe [H]: la sonda prueba el pleno "
                       "y, si da HTTP 400 por un parámetro, se quita sólo ése" % (variante, MC.descripcion_variante(decod, limite))},
            {"campo": "reintentos", "plantilla": 1, "ahora": 0,
             "motivo": "con_bedrock.sh reserva por llamada; con 1 reintento de transporte una llamada podía hacer 2 "
                       "peticiones HTTP con una sola reserva. Con 0, una llamada = una petición; un TIMEOUT o un error de "
                       "conexión deja la llamada sin texto → la escalera pide REPETIR_TANDA_TRANSPORTE (hoja §1.T) y la "
                       "repetición va con su propio sí y su propia reserva"}],
        "sin_cambiar": "sin semilla (_llm_semilla false); tiempo_espera_s 1800; pausa_reintento_s 5 (sin efecto con 0 "
                       "reintentos); sin estados HTTP reintentables; url_propiedades NO_OBSERVABLE; cabecera bearer con "
                       "AWS_BEARER_TOKEN_BEDROCK (la clave de con_bedrock.sh)",
        "hipotesis_hasta_la_sonda": [
            "que el punto acepte los campos que envía esta variante (%s)" % (", ".join(["max_completion_tokens %d" % limite]
                                                                                 + ["%s %s" % kv for kv in decod.items()])),
            "que los honre: en el Exp. 1 (ago-2026, por bedrock-runtime) temperature, top_p y seed se aceptaban y NO se "
            "respetaban en ningún modelo [R: ficha «Brazos Bedrock» del vault]",
            "qué devuelve como «model»: la sonda exige el id configurado letra a letra (o un valor declarado aquí)",
            "si devuelve el razonamiento, y dónde (un campo aparte se separa; marcas dentro del contenido que no sean las "
            "admitidas dejan la respuesta inválida)",
            "cuánto tarda con 65 536 de salida (el plazo es de 1800 s por llamada, sin reintento)",
            "el precio por este punto: no está comprobado (tope.json reserva con el de Terra del Exp. 1 + 25 %)"],
        "sonda_de_disponibilidad_del_28_nov": disp}
    return c


LANZADOR = '''#!/usr/bin/env python3
"""Lanzador de C2 y C3 con %(nombre)s (%(modelo)s) en Amazon Bedrock por el punto bedrock-mantle · alias %(alias)s.

GENERADO por guiones/prepara_modelo.py: NO SE EDITA A MANO. Lleva FIJADOS (ANCLA) los sha256 de las ocho configuraciones
del alias (una por variante), de los guiones que toman parte en una llamada y del código de llm, escalera, arnés y
con_bedrock.sh con el que se preparó y se ensayó. Si cualquiera de ellos cambia, este lanzador se niega (sale 3) hasta
que se prepare otra vez y se repita el ensayo en seco. Toda la lógica está en guiones/corre_mantle.py:

  lanza_%(alias)s.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                 (1 llamada)
  lanza_%(alias)s.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION            (5 llamadas · E0)
  lanza_%(alias)s.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E0 otra vez)
  lanza_%(alias)s.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E1 o su repetición)
Cada orden que llama necesita el sí de Adrián EN EL MOMENTO, en su AUTORIZACION_*.txt.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANCLA = %(ancla)s
sys.path.insert(0, %(guiones)s)
import corre_mantle  # noqa: E402

if __name__ == "__main__":
    corre_mantle.main(ANCLA, AQUI)
'''

PLANTILLA_AUT = """Sí de Adrián: «PALABRAS_DE_ADRIAN»
Hora: AAAA-MM-DD HH:MM:SS CET
Clave: mantle·%(alias)s·C?·<sonda|E0|E1|E0·rep1|E1·rep1>
Paso: <lo escribe guiones/escribe_autorizacion.py desde la orden 1, 3, 9, 8T1 o 13T1 de las órdenes de la variante; las palabras van por un heredoc entrecomillado, sin pasar por el shell>
Modelo: %(nombre)s en Amazon Bedrock por el punto bedrock-mantle (%(modelo)s, %(region)s; variante «<variante>»: …) · config sha256 <el de ESA variante; el de «pleno» es %(sha_pleno)s>
Tope: <tope> $ (bedrock_exp2_2026-11-27/tope.json); esta orden reserva N llamada(s) en el peor caso
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default=MC.MODELOS[MC.ALIAS_POR_DEFECTO]["id"])
    ap.add_argument("--alias"); ap.add_argument("--nombre")
    ap.add_argument("--limite-tokens", type=int, default=MC.LIMITE_TOKENS)
    ap.add_argument("--modelo-devuelto", action="append", default=[],
                    help="un valor de «model» que el punto devuelve y se DECLARA admitido (tras verlo en una sonda)")
    ap.add_argument("--evidencia", help="con --modelo-devuelto: dónde se vio (la sonda, su fichero, su hora)")
    ap.add_argument("--destino", help="carpeta madre (por defecto, c2c3_mantle); otra sólo para pruebas")
    ap.add_argument("--motivo", help="obligatorio si cambia una configuración y ya hay algo hecho con la de antes")
    a = ap.parse_args()
    modelo = a.modelo.strip()
    por_id = {v["id"]: k for k, v in MC.MODELOS.items()}
    alias = a.alias or por_id.get(modelo)
    if not alias:
        sys.exit("modelo no conocido (%s): da --alias y --nombre" % modelo)
    if alias in MC.MODELOS and MC.MODELOS[alias]["id"] != modelo:
        sys.exit("el alias %s es de %s, no de %s" % (alias, MC.MODELOS[alias]["id"], modelo))
    nombre = a.nombre or MC.MODELOS.get(alias, {}).get("nombre")
    if not nombre:
        sys.exit("falta --nombre para el modelo %s" % modelo)
    try:
        MC.comprueba_alias(alias)
    except ValueError as e:
        sys.exit(str(e))
    if any(MC.RX_R15.search(x) for x in (modelo, alias, nombre) + tuple(a.modelo_devuelto) + (a.evidencia or "",)):
        sys.exit("R15 del arnés: ese modelo no se usa aquí")
    if not (0 < a.limite_tokens <= MC.LIMITE_TOKENS):
        sys.exit("--limite-tokens tiene que estar entre 1 y %d (lo que reserva tope.json por llamada)" % MC.LIMITE_TOKENS)
    declarado = None
    if a.modelo_devuelto:
        if not a.evidencia:
            sys.exit("--modelo-devuelto necesita --evidencia (dónde se vio ese valor: la sonda y su hora)")
        declarado = {"valores": sorted(set(a.modelo_devuelto)), "evidencia": a.evidencia,
                     "regla": "la sonda y las lecturas de tokens admiten estos valores de «model», letra a letra, además "
                              "del id configurado. Se declaran después de ver una sonda; no son una regla de parecido"}
    madre = Path(a.destino).resolve() if a.destino else MC.MANTLE
    D = madre / alias
    (D / "config").mkdir(parents=True, exist_ok=True)
    # --- la base, con el programa de siempre
    sha_pl = MC.sha(MC.PLANTILLA_BEDROCK)
    plantilla = json.loads(MC.PLANTILLA_BEDROCK.read_text(encoding="utf-8"))
    esperada = dict(plantilla, modelo=modelo, url=plantilla["_url_plantilla"].format(region=MC.REGION))
    if esperada["url"] != MC.URL_RUNTIME:
        sys.exit("la plantilla de corre_llm.py config-bedrock ya no es la esperada (url %s)" % esperada["url"])
    base = D / "config" / ("config_mantle_%s_base.json" % alias)
    if not base.exists():
        r = subprocess.run([MC.PY, "-B", str(MC.CORRE_LLM), "config-bedrock", "--modelo", modelo, "--region", MC.REGION,
                            "--salida", str(base)], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("corre_llm.py config-bedrock se niega: %s" % (r.stderr or r.stdout).strip()[-300:])
    b = json.loads(base.read_text(encoding="utf-8"))
    hecho = b.pop("_hecho", {})
    if b != esperada or hecho.get("plantilla_sha256") != sha_pl or hecho.get("region") != MC.REGION:
        sys.exit("%s no es lo que escribe hoy `corre_llm.py config-bedrock --modelo %s --region %s` con la plantilla %s…: "
                 "apártala a mano si hay que rehacerla" % (base, modelo, MC.REGION, sha_pl[:8]))
    # --- las ocho configuraciones, en memoria
    disp = disponibilidad(modelo)
    textos = {MC.nombre_config(alias, n): vuelca(config_de(esperada, sha_pl, alias, modelo, nombre, n, a.limite_tokens,
                                                           declarado, disp)) for n in MC.variantes()}
    cambian = [f for f, t in textos.items() if (D / "config" / f).exists() and (D / "config" / f).read_text(encoding="utf-8") != t]
    real = EM.hay_real(D)
    if cambian and real and not a.motivo:
        sys.exit("cambiarían %d configuraciones de %s y ya hay algo hecho en %s/real o /logs: una sonda hecha con las de "
                 "antes dejaría de valer. Si es lo que se quiere, repite con --motivo \"…\" (lo de antes se conserva en "
                 "%s/antes_<fecha>/)" % (len(cambian), alias, D, D))
    antes = D / ("antes_" + MC.hora("+%Y%m%d_%H%M%S"))
    resumen = {"nuevo": [], "igual": [], "cambiado": []}

    def pon(ruta, texto):
        ruta = Path(ruta)
        if ruta.exists():
            if ruta.read_text(encoding="utf-8") == texto:
                resumen["igual"].append(str(ruta.relative_to(D)))
                return
            if real:                                     # lo de antes es un registro: se conserva
                dest = antes / ruta.relative_to(D)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(ruta), str(dest))
            resumen["cambiado"].append(str(ruta.relative_to(D)))
        else:
            resumen["nuevo"].append(str(ruta.relative_to(D)))
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")

    for f, t in textos.items():
        pon(D / "config" / f, t)
    for f in textos:
        r = subprocess.run([MC.PY, "-B", str(MC.ARNES), "comprueba-config", str(D / "config" / f), "--modo", "real"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("arnes_api.py comprueba-config (real) se niega con %s: %s" % (f, (r.stderr or r.stdout).strip()[-300:]))
    variantes = {n: {"fichero": MC.nombre_config(alias, n), "sha256": MC.sha(D / "config" / MC.nombre_config(alias, n)),
                     "decodificacion": dec, "campos_quitados_del_pleno": list(q), "nivel": MC.nivel(n)}
                 for n, (dec, q) in MC.variantes().items()}
    pon(D / "config" / "VARIANTES.json", vuelca({
        "alias": alias, "modelo": modelo, "nombre": nombre, "url": MC.URL_MANTLE, "region": MC.REGION,
        "limite_tokens": a.limite_tokens, "modelo_devuelto_declarado": declarado, "variantes": variantes,
        "nota": "lo escribe prepara_modelo.py; el lanzador del alias lleva estos mismos sha fijados y se niega si no casan"}))
    # --- el lanzador, con los sha fijados
    ancla = {"alias": alias, "modelo": modelo, "nombre": nombre, "url": MC.URL_MANTLE, "limite_tokens": a.limite_tokens,
             "configs": {n: [x["fichero"], x["sha256"]] for n, x in variantes.items()},
             "guiones": {g: MC.sha(AQUI / g) for g in CM.GUIONES_ANCLADOS},
             "codigo": {n: MC.sha(p) for n, p in CM.CODIGO_ANCLADO.items()}}
    guiones = 'str(AQUI.parent / "guiones")' if madre == MC.MANTLE else repr(str(AQUI))
    pon(D / ("lanza_%s.py" % alias), LANZADOR % {"nombre": nombre, "modelo": modelo, "alias": alias,
                                                 "ancla": json.dumps(ancla, indent=4, ensure_ascii=False), "guiones": guiones})
    # --- las órdenes de cada variante y la plantilla de autorización
    for n in variantes:
        for cond in MC.CONDS:
            pon(MC.ordenes_de(D, alias, n, cond), EO.texto(alias, n, cond, D))
    pon(D / "AUTORIZACION_PLANTILLA.txt", PLANTILLA_AUT % {"alias": alias, "nombre": nombre, "modelo": modelo,
                                                           "region": MC.REGION, "sha_pleno": variantes["pleno"]["sha256"]})
    if a.motivo and cambian:
        (D / ("CAMBIO_DE_CONFIGURACION_%s.txt" % antes.name[6:])).write_text(
            "%s · prepara_modelo.py cambió %d configuraciones de %s. Motivo: %s\nLas de antes: %s\n"
            % (MC.hora(), len(cambian), alias, a.motivo, antes), encoding="utf-8")
    out, h_man, _ = EM.escribe(alias, D, antes=antes)
    print(vuelca({"alias": alias, "modelo": modelo, "carpeta": str(D), "limite_tokens": a.limite_tokens,
                  "modelo_devuelto_declarado": declarado,
                  "variantes": {n: x["sha256"] for n, x in variantes.items()},
                  "lanzador": {"ruta": str(D / ("lanza_%s.py" % alias)), "sha256": MC.sha(D / ("lanza_%s.py" % alias))},
                  "manifiesto": {"ruta": str(out), "sha256": h_man},
                  "escritos": {k: len(x) for k, x in resumen.items()}, "cambiados": resumen["cambiado"],
                  "habia_algo_real": real, "lo_de_antes": str(antes) if antes.exists() else None}).rstrip())


if __name__ == "__main__":
    main()
