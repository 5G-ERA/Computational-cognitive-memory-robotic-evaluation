#!/usr/bin/env python3
"""Escribe c2c3_terra/ordenes_C2_terra.txt y ordenes_C3_terra.txt: C2 y C3 con GPT-5.6 Terra en Bedrock · 28-nov-2026.

Calcadas de las del 26–27 nov (c2c3_local/ordenes_C2_local.txt y recorte_C3/ordenes_C3_recorte.txt): mismos pasos, mismas
preparaciones (mismos prompts: prep_C2_v2 y prep_C3_recorte), mismo validador, consenso y escalera. Cambia el modelo y,
con él, sólo esto:
  · las órdenes que llaman (2, 4, 8T2, 10 y 13T2) van por guiones/corre_terra.py, que lo comprueba todo en seco y luego
    llama a con_bedrock.sh --llamadas N (sonda N=1, tanda N=5): reserva el peor caso del tope y genera la clave;
  · cada AUTORIZACION_*.txt lleva una línea «Clave: terra·<cond>·<paso>» y el modelo de Bedrock con el sha de la
    configuración; la plantilla (PALABRAS_DE_ADRIAN) se rechaza, y una autorización ya usada (su sha en gasto.jsonl), también;
  · sin semilla (Bedrock): ni LLM_SEMILLA_BASE_C3 ni semillas en las autorizaciones;
  · UNA sonda para las dos condiciones (la misma configuración): la orden 2 de C3 comprueba la de C2, sin red;
  · órdenes nuevas sin red: 0 y 14 (presupuesto), 2b, 4b y 10b (tokens reales, de los metadatos de transporte);
  · la 6 (consenso) va entera a logs/ con noclobber también en C2 (en C2 imprime cuántos estados de D3 acepta);
  · sin tablón (Bedrock no es una máquina compartida).
Arreglos del 28-nov por la tarde (ARREGLOS_TERRA.md; copia de antes: escribe_ordenes_terra.py.antes_20261128t):
  · configuración con «reintentos» 0 (sha nuevo): un TIMEOUT o un error va a REPETIR_TANDA_TRANSPORTE, y las órdenes de la
    repetición están escritas (8T1–8T6 para E0, 13T1–13T5 para E1, y la 13 tras una repetición de E0), con su propio sí
    y su propia reserva;
  · las autorizaciones (1, 3, 9, 8T1 y 13T1) las escribe guiones/escribe_autorizacion.py, con las palabras de Adrián en
    un heredoc ENTRECOMILLADO: no pasan por el shell (antes iban en las comillas dobles de un printf);
  · la 2c (sin red), entre la sonda y E0: compara el precio pesimista de tope.json con su fuente (compara_precio.py).
28-nov 17:3x (MANTLE_TERRA.md; copia de antes: escribe_ordenes_terra.py.antes_20261128u; las órdenes de antes:
ordenes_C?_terra.txt.antes_20261128u):
  · la configuración es la del punto bedrock-mantle (https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions, id
    openai.gpt-5.6-terra), sha nuevo; la sonda de las 17:06 al punto bedrock-runtime con el perfil global dio HTTP 400
    y queda en real/C2/sonda_fallida_1 con su autorización;
  · el texto dice que bajar el precio pesimista de tope.json también necesita el sí de Adrián.
No llama a nada. Las órdenes las prueba en seco ensayo_seco_terra.py.
  escribe_ordenes_terra.py      (se niega si ya existen: una lista de órdenes no se pisa)"""
import hashlib, json, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TERRA = AQUI.parent                                            # c2c3_terra
V2 = TERRA.parent
RAIZ = V2.parent
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CORRE_LLM, ESC = F / "llm" / "corre_llm.py", F / "escalera" / "escalera.py"
LANZA = AQUI / "corre_terra.py"
TOKENS, PRESUP, CSONDA = AQUI / "tokens_transporte.py", AQUI / "presupuesto_terra.py", AQUI / "comprueba_sonda.py"
ESCRIBE_AUT, PRECIO = AQUI / "escribe_autorizacion.py", AQUI / "compara_precio.py"
CONFIG = TERRA / "config" / "config_bedrock_terra.json"
SHA_CONFIG = "8862b6a2b3df5a39b7a7c71f9c86db3dfafb8446c748d5f65a33c4a059e93ee4"   # punto bedrock-mantle (28-nov 17:31)
SHA_CONFIG_ANTES = ("dc2edb3dc1ce256585e5f603a41538d4631ea029c6d510f1dac31a469e5cac33",    # perfil global, bedrock-runtime
                    "a609c0af03651046717331114f9a9c3d052b90fa20aed9409333eacddaf4e7d4")    # ídem con 1 reintento
CONDS = {"C2": {"prep": V2 / "c2_preparado" / "prep_C2_v2",
                "mensajes": "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1",
                "calcada_de": "c2c3_local/ordenes_C2_local.txt (26-nov)"},
         "C3": {"prep": V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte",
                "mensajes": "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548",
                "calcada_de": "c2c3_local/recorte_C3/ordenes_C3_recorte.txt (27-nov, regla A)"}}
MODELO = ("GPT-5.6 Terra en Amazon Bedrock por el punto bedrock-mantle (openai.gpt-5.6-terra, us-east-1; "
          "razonamiento high, 65536 de salida, temperatura 1, top_p 1, sin semilla)")
PY = "nice -n 15 /usr/bin/python3"
PY_LANZA = "/usr/bin/python3 -B"
SALIDA = {c: TERRA / ("ordenes_%s_terra.txt" % c) for c in CONDS}
LOGS = TERRA / "logs"
PLANTILLA = "PALABRAS_DE_ADRIAN"
FIN_SI = "FIN_DEL_SI_DE_ADRIAN_TERRA"                          # el delimitador del heredoc entrecomillado


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def a_fichero(cmd, fichero, n):
    """La orden `cmd` con stdout y stderr enteros a `fichero` (noclobber: si ya existe, no se pisa y no se corre), y en
    pantalla sólo «orden n · rc=N». La línea sale con el mismo rc que la orden. Igual que en recorte_C3."""
    return ("mkdir -p %s && ( set -C; %s > %s 2>&1 ); rc=$?; echo \"orden %s · rc=$rc · salida en %s (no se abre)\"; "
            "( exit $rc )" % (Path(fichero).parent, cmd, fichero, n, Path(fichero).name))


def ordenes(cond, base=None, prep=None, logs=None, base_c2=None):
    """base, prep, logs y base_c2 (dónde está la sonda de C2): sólo para el ensayo en seco; las reales, por defecto."""
    c = CONDS[cond]
    base = Path(base or (TERRA / "real" / cond))
    base_c2 = Path(base_c2 or (TERRA / "real" / "C2"))
    logs = Path(logs or LOGS)
    prep = Path(prep or c["prep"])
    if sha(CONFIG) != SHA_CONFIG:
        sys.exit("la configuración %s no tiene el sha anclado %s" % (CONFIG, SHA_CONFIG))
    if prep == c["prep"] and sha(prep / "mensajes.json") != c["mensajes"]:
        sys.exit("%s: mensajes.json no es el esperado" % cond)
    h = SHA_CONFIG
    aut = lambda p: base / ("AUTORIZACION_%s.txt" % p.replace("·", "_"))
    cor = lambda n: base / "corridas" / ("%s_%s" % (cond, n))
    tok = lambda n: base / "tokens" / ("tokens_%s.json" % n)
    esc0 = base / ("escalera_%s" % cond)
    esc1 = base / ("escalera_%s_E1" % cond)
    libro = lambda d: d / ("ESCALERA_%s.json" % cond)

    def autoriza(paso):
        """Las palabras de Adrián van ENTRE las dos líneas del heredoc entrecomillado: el shell no las toca."""
        return ("%s %s --cond %s --paso %s --salida %s <<'%s'\n%s\n%s"
                % (PY_LANZA, ESCRIBE_AUT, cond, paso, aut(paso), FIN_SI, PLANTILLA, FIN_SI))

    def corre_llm(p, n):
        return "%s %s %s --cond %s --prep %s --corrida %s" % (PY, CORRE_LLM, p, cond, prep, cor(n))

    def escalera(tanda1, tanda2, salida):
        t2 = (" --tanda2 " + " ".join(str(cor(x)) for x in tanda2)) if tanda2 else ""
        return "%s %s llm --cond %s --prep %s --tanda1 %s%s --salida %s" % (
            PY, ESC, cond, prep, " ".join(str(cor(x)) for x in tanda1), t2, salida)

    def tokens(n):
        return "%s %s %s --salida %s" % (PY, TOKENS, cor(n) / ("transporte_%s.jsonl" % cond), tok(n))

    nota_aut = " · las palabras de Adrián, literales, en lugar de %s entre las dos líneas %s (no pasan por el shell)" % (
        PLANTILLA, FIN_SI)
    L = [("0", "presupuesto antes de empezar (sin red): cuánto queda del tope y qué cabe", "%s %s" % (PY, PRESUP),
          "sin_red")]
    if cond == "C2":
        L.append(("1", "autorización de la sonda (sin red)" + nota_aut, autoriza("sonda"), "autoriza"))
        L.append(("2", "sonda: 1 llamada a Bedrock por el punto mantle (N=1) → sale 0 = pasa; si no, PARAR y decírselo a "
                       "Adrián",
                  "%s %s sonda C2 %s %s %s %s" % (PY_LANZA, LANZA, CONFIG, h, aut("sonda"), base / "sonda"), "sonda"))
        L.append(("2b", "tokens reales de la sonda, de sus metadatos de transporte (sin red; ni respuesta ni razonamiento)",
                  "%s %s %s --salida %s" % (PY, TOKENS, base / "sonda" / "transporte_sonda.jsonl", tok("sonda")),
                  "tokens"))
    else:
        L.append(("1", "(no hay sonda nueva: la de C2 vale para C3, misma configuración) — nada que escribir", ":",
                  "nada"))
        L.append(("2", "comprobar, sin red, que la sonda de C2 pasó con ESTA configuración (si no, PARAR)",
                  "%s %s --sonda %s --sha-config %s" % (PY, CSONDA, base_c2 / "sonda" / "sonda.json", h), "sin_red"))
        L.append(("2b", "(los tokens de la sonda ya están en %s)" % (base_c2 / "tokens" / "tokens_sonda.json"), ":",
                  "nada"))
    L.append(("2c", "precio (sin red): el pesimista de tope.json no puede ser menor que el de su fuente (Exp. 1, tramo "
                    "short_272k); el precio de HOY, y por el punto mantle, no está comprobado. Sale 1 → PARAR y decírselo "
                    "a Adrián",
              "%s %s" % (PY, PRECIO), "precio"))
    L.append(("3", "autorización de E0 (sin red)" + nota_aut, autoriza("E0"), "autoriza"))
    L.append(("4", "E0: 5 llamadas a Bedrock (N=5)",
              "%s %s llama %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, cor("E0"), CONFIG, h, aut("E0")), "llama"))
    L.append(("4b", "tokens reales de E0 (sin red; metadatos de transporte)", tokens("E0"), "tokens"))
    L.append(("5", "corre_llm.py valida (sin red) de E0", corre_llm("valida", "E0"), "sin_red"))
    f6 = logs / ("consenso_%s_E0_salida.txt" % cond)
    L.append(("6", "consenso 4 de 5 (sin red) de E0 · salida entera a logs/%s, que no se abre; en pantalla sólo el rc"
              % f6.name, a_fichero(corre_llm("consenso", "E0"), f6, "6"), "sin_red"))
    L.append(("7", "registro §22 (sin red) de E0", corre_llm("controles", "E0"), "sin_red"))
    L.append(("8", "escalera tras E0 (sin red) → OK (fin) | PENDIENTE_E1 (9–13) | REPETIR_TANDA_TRANSPORTE (8T1–8T6)",
              escalera(["E0"], None, esc0), "escalera"))
    # --- repetición 1 de E0 por transporte (hoja §1.T)
    rT = "(sólo si la 8 dio REPETIR_TANDA_TRANSPORTE) "
    L.append(("8T1", rT + "autorización de la repetición 1 de E0 (sin red)" + nota_aut, autoriza("E0·rep1"), "autoriza"))
    L.append(("8T2", rT + "repetición 1 de E0: 5 llamadas NUEVAS a Bedrock (N=5), en carpeta nueva y con su propia reserva",
              "%s %s repite %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc0), cor("E0_rep1"), CONFIG, h,
                                                     aut("E0·rep1")), "repite"))
    L.append(("8T2b", rT + "tokens reales de la repetición (sin red)", tokens("E0_rep1"), "tokens"))
    L.append(("8T3", rT + "corre_llm.py valida (sin red) de la repetición", corre_llm("valida", "E0_rep1"), "sin_red"))
    f6r = logs / ("consenso_%s_E0_rep1_salida.txt" % cond)
    L.append(("8T4", rT + "consenso 4 de 5 (sin red) de la repetición · salida entera a logs/%s, que no se abre; en "
              "pantalla sólo el rc" % f6r.name, a_fichero(corre_llm("consenso", "E0_rep1"), f6r, "8T4"), "sin_red"))
    L.append(("8T5", rT + "registro §22 (sin red) de la repetición", corre_llm("controles", "E0_rep1"), "sin_red"))
    L.append(("8T6", rT + "escalera con E0 anulada y su repetición (sin red; el libro de la 8 queda como "
              "ESCALERA_%s_previo_1.json) → OK (fin) | PENDIENTE_E1 (9–12 y «13 tras 8T») | otra vez "
              "REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián (la segunda repetición no está escrita ni cabe en el "
              "tope)" % cond, escalera(["E0", "E0_rep1"], None, esc0), "escalera"))
    pe = "(sólo con PENDIENTE_E1) "
    L.append(("9", pe + "autorización de E1 (sin red)" + nota_aut, autoriza("E1"), "autoriza"))
    L.append(("10", pe + "E1: 5 llamadas nuevas a Bedrock (N=5)",
              "%s %s tanda2 %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc0), cor("E1"), CONFIG, h,
                                                     aut("E1")), "tanda2"))
    L.append(("10b", pe + "tokens reales de E1 (sin red)", tokens("E1"), "tokens"))
    L.append(("11", pe + "validar E1 (sin red)", corre_llm("valida", "E1"), "sin_red"))
    L.append(("12", pe + "registro §22 de E1 (sin red)", corre_llm("controles", "E1"), "sin_red"))
    L.append(("13", pe + "escalera con las dos tandas: 8 de 10 (sin red) → OK | FALLIDA | REPETIR_TANDA_TRANSPORTE "
              "(13T1–13T5) · si hubo repetición de E0 (8T), NO ésta: la «13 tras 8T»",
              escalera(["E0"], ["E1"], esc1), "escalera"))
    L.append(("13tras8T", "(sólo si hubo 8T y la 8T6 dio PENDIENTE_E1, en lugar de la 13) escalera con las dos tandas, la 1 "
              "con su repetición: 8 de 10 (sin red) → OK | FALLIDA | REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián",
              escalera(["E0", "E0_rep1"], ["E1"], esc1), "escalera"))
    # --- repetición 1 de E1 por transporte
    r1 = "(sólo si la 13 dio REPETIR_TANDA_TRANSPORTE) "
    L.append(("13T1", r1 + "autorización de la repetición 1 de E1 (sin red)" + nota_aut, autoriza("E1·rep1"), "autoriza"))
    L.append(("13T2", r1 + "repetición 1 de E1: 5 llamadas NUEVAS a Bedrock (N=5), en carpeta nueva y con su propia reserva",
              "%s %s tanda2 %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc1), cor("E1_rep1"), CONFIG, h,
                                                     aut("E1·rep1")), "tanda2"))
    L.append(("13T2b", r1 + "tokens reales de la repetición de E1 (sin red)", tokens("E1_rep1"), "tokens"))
    L.append(("13T3", r1 + "validar la repetición de E1 (sin red)", corre_llm("valida", "E1_rep1"), "sin_red"))
    L.append(("13T4", r1 + "registro §22 de la repetición de E1 (sin red)", corre_llm("controles", "E1_rep1"), "sin_red"))
    L.append(("13T5", r1 + "escalera con E0 y E1 anulada + su repetición: 8 de 10 (sin red; el libro de la 13 queda como "
              "ESCALERA_%s_previo_1.json) → OK | FALLIDA | otra vez REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián"
              % cond, escalera(["E0"], ["E1", "E1_rep1"], esc1), "escalera"))
    L.append(("14", "al terminar (sin red): presupuesto (lo reservado en gasto.jsonl y lo que queda)", "%s %s" % (PY, PRESUP),
              "sin_red"))
    return L, h


def texto(cond):
    L, h = ordenes(cond)
    c = CONDS[cond]
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M %Z"], capture_output=True, text=True).stdout.strip()
    llaman = ("la 2 (1 llamada), la 4, la 10 y, sólo si hay que repetir por transporte, la 8T2 y la 13T2 (5 cada una)"
              if cond == "C2" else "la 4, la 10 y, sólo si hay que repetir por transporte, la 8T2 y la 13T2 (5 cada una)")
    cab = ["# Órdenes de %s con %s · escritas el %s · NINGUNA lanzada" % (cond, MODELO, hora),
           "# Encargo de Adrián (28-nov 14:31): «Terra, si prepara todo. Tope 20 $». Renxi (I179): el mismo LLM externo para C2 y C3.",
           "# Calcadas de %s: los mismos prompts (%s, mensajes.json sha256 %s), el mismo" % (c["calcada_de"], c["prep"].name,
                                                                                         c["mensajes"]),
           "# validador, el mismo consenso y la misma escalera. Cambia el modelo. Por qué y qué más cambia: DESVIACION_TERRA.md.",
           "# Config %s · sha256 %s (reintentos 0)" % (CONFIG, h),
           "# Punto: https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions, id openai.gpt-5.6-terra (28-nov 17:31). La",
           "# sonda de las 17:06 al punto bedrock-runtime con el perfil global dio HTTP 400 «Operation not allowed»: está en",
           "# real/C2/sonda_fallida_1, con su autorización (gastada) y su fila de 1,04 $ en gasto.jsonl. Por qué: MANTLE_TERRA.md.",
           "# LLAMAN A BEDROCK sólo %s," % llaman,
           "# y sólo por guiones/corre_terra.py. Antes de nada comprueba en seco la autorización (y que no se haya usado ya:",
           "# su sha256 en gasto.jsonl), la configuración, la preparación, la carpeta, el precio y el presupuesto; si algo",
           "# falla, sale 3 sin reservar nada. Luego llama a con_bedrock.sh --llamadas N: reserva el peor caso en gasto.jsonl",
           "# (tope en tope.json) y genera la clave de Bedrock (dura N+1 h, como mucho 12 h) sólo en el entorno de esa orden.",
           "# Con «reintentos» 0, cada llamada hace UNA petición HTTP: un TIMEOUT o un error de conexión no se reintenta; la",
           "# escalera da REPETIR_TANDA_TRANSPORTE y la repetición (8T o 13T) es otra orden, con OTRO sí y otras 5 de reserva.",
           "# Cada orden que llama espera el sí de Adrián EN EL MOMENTO: la 1, la 3, la 9, la 8T1 y la 13T1 escriben su",
           "# AUTORIZACION_*.txt con escribe_autorizacion.py. Sus palabras, literales, van en lugar de PALABRAS_DE_ADRIAN, entre",
           "# las dos líneas %s del heredoc ENTRECOMILLADO: el shell no las toca ($, comillas y acento grave" % FIN_SI,
           "# incluidos). También valen desde un fichero escrito sin shell: --palabras-de F. Una autorización no se pisa:",
           "# para repetir la sonda, se renombran antes real/C2/sonda y real/C2/AUTORIZACION_sonda.txt (…_fallida_2: la _1 ya",
           "# existe, es la de las 17:06). Si se deja la plantilla, o está vacía, o es de otro paso o de hace más de 2 h, o ya",
           "# se usó (su sha256, su huella o su sello en gasto.jsonl: una copia con un byte cambiado también), corre_terra.py se niega.",
           "# Sin tablón: Bedrock no es una máquina compartida. Sin semilla: el punto no la respeta (Exp. 1); no hay LLM_SEMILLA_BASE_C3.",
           "# De lo nuevo sólo se lee lo que imprimen las órdenes (códigos y motivos de valida, veredictos de la escalera,",
           "# estado y finish_reason de cada llamada, tokens de los metadatos de transporte), los INFORME_*.md y los manifiestos.",
           "# Nunca llamada_*.json/txt, razonamiento/, validacion.json, consenso.json, decisiones_*.jsonl ni logs/consenso_*.",
           "# La 6 (consenso de E0) imprime el resumen de consenso.json%s: va ENTERA (stdout y stderr) a" % (
               " (en C2, cuántos estados de D3 y de la rejilla acepta)" if cond == "C2" else
               " (recuentos de celdas, Jaccard, celdas por llamada)"),
           "# %s, con noclobber, y en pantalla sólo su rc. Ese fichero NO se abre (ni el de la 8T4)." % (
               LOGS / ("consenso_%s_E0_salida.txt" % cond)),
           "# Orden de gasto: sonda (C2, 2) → C2 E0 → C3 E0 → E1 de cada una sólo si su escalera da PENDIENTE_E1. Con los precios",
           "# pesimistas de tope.json (1,043 $ por llamada) caben 19 en 20 $, y la sonda rechazada de las 17:06 ya reservó 1:",
           "# quedan 18. Sonda nueva + dos E0 = 11 (12 con la rechazada, 12,52 $). Sin ninguna repetición por transporte cabe UN",
           "# E1 (17, 17,73 $); con una repetición (17 antes de E1) NO cabe ningún E1. Para más, o Adrián sube el tope o se baja",
           "# el precio pesimista de tope.json con su fuente (2b y 4b dan los tokens reales): las DOS cosas necesitan el sí de",
           "# Adrián en el momento. La orden 0 da la cuenta con el libro de ese momento.",
           "# La 2c compara el precio pesimista con su fuente (Exp. 1, perfil global por bedrock-runtime); el precio de HOY, y",
           "# el del punto mantle, no está comprobado."]
    cuerpo = []
    for n, t, cmd, _ in L:
        cuerpo += ["", "## %s · %s" % (n, t), cmd]
    return "\n".join(cab + cuerpo) + "\n"


def main():
    for cond in CONDS:
        if SALIDA[cond].exists():
            sys.exit("%s ya existe: no se pisa" % SALIDA[cond])
    for cond in CONDS:
        SALIDA[cond].write_text(texto(cond), encoding="utf-8")
        print(SALIDA[cond], sha(SALIDA[cond]))


if __name__ == "__main__":
    main()
