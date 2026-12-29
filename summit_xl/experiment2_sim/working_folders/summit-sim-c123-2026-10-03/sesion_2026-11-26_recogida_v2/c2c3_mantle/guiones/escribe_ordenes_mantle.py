#!/usr/bin/env python3
"""Las órdenes de C2 y C3 con un modelo de Amazon Bedrock por el punto bedrock-mantle, para un alias y una variante ·
28-nov-2026. Sale de c2c3_terra/guiones/escribe_ordenes_terra.py (626d10be…).

Calcadas de las del 26–27 nov (c2c3_local/ordenes_C2_local.txt y recorte_C3/ordenes_C3_recorte.txt), como las de Terra:
mismos pasos, mismas preparaciones (mismos prompts: prep_C2_v2 y prep_C3_recorte), mismo validador, consenso y escalera.
Cambia el modelo y, con él, sólo esto:
  · las órdenes que llaman (2, 4, 8T2, 10 y 13T2) van por el lanzador del alias, <alias>/lanza_<alias>.py, que lo
    comprueba todo en seco y luego llama a con_bedrock.sh --llamadas N (sonda N=1, tanda N=5);
  · cada AUTORIZACION_*.txt (órdenes 1, 3, 9, 8T1 y 13T1) la escribe escribe_autorizacion.py con las palabras de Adrián
    en un heredoc ENTRECOMILLADO, para ESTE alias, ESTE paso y ESTA variante; vale para una sola orden que llama;
  · hay una lista de órdenes POR VARIANTE de la decodificación (el nivel «pleno», el «minimo» y los pasos entre los
    dos): todas las órdenes de una lista llevan la configuración y el sha de SU variante;
  · tras la sonda, dos órdenes nuevas sólo para cuando NO pasa: 2F1 (qué dijo el punto y qué variante toca) y 2F2
    (apartar la sonda fallida); el siguiente intento son la 1 y la 2 de la lista de la variante que toque, con otro sí;
  · las de tokens (2b, 4b, 8T2b, 10b, 13T2b) reciben la configuración y salen 1 si el «model» devuelto no es el
    configurado, letra a letra (o uno declarado);
  · sin semilla, sin tablón (Bedrock no es una máquina compartida) y sin fecha en el fichero (la pone el manifiesto).
No llama a nada ni escribe nada: las listas las escribe prepara_modelo.py con texto(); aquí sólo se imprimen.
  escribe_ordenes_mantle.py --alias A [--variante V] [--cond C2|C3]
"""
import argparse, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402

TOKENS, PRESUP, CSONDA = AQUI / "tokens_transporte.py", AQUI / "presupuesto_mantle.py", AQUI / "comprueba_sonda.py"
ESCRIBE_AUT, PRECIO = AQUI / "escribe_autorizacion.py", AQUI / "compara_precio.py"
QUE_QUITAR, APARTA = AQUI / "que_quitar.py", AQUI / "aparta_sonda.py"
PY = "nice -n 15 /usr/bin/python3"
PY_LANZA = "/usr/bin/python3 -B"
PLANTILLA, FIN_SI = MC.PLANTILLA_SI, MC.FIN_SI
NOTA_QWEN = ("# OJO con este modelo [R]: en el Exp. 1 (19-ago-2026) OTRO Qwen3 (qwen.qwen3-next-80b-a3b, por bedrock-runtime) "
             "no respondió con reasoning_effort high\n# en los 180 s del plazo de su sonda. Aquí el plazo es de 1800 s y no "
             "hay reintento: una sonda del nivel «pleno» que se quede colgada\n# tarda media hora en acabar en TIMEOUT. "
             "Empezar por la lista de «sin_reasoning_effort» lo decide Adrián.")


def lanzador(D, alias):
    return Path(D) / ("lanza_%s.py" % alias)


def a_fichero(cmd, fichero, n):
    """La orden `cmd` con stdout y stderr enteros a `fichero` (noclobber: si ya existe, no se pisa y no se corre), y en
    pantalla sólo «orden n · rc=N». La línea sale con el mismo rc que la orden. Igual que en recorte_C3."""
    return ("mkdir -p %s && ( set -C; %s > %s 2>&1 ); rc=$?; echo \"orden %s · rc=$rc · salida en %s (no se abre)\"; "
            "( exit $rc )" % (Path(fichero).parent, cmd, fichero, n, Path(fichero).name))


def ordenes(alias, variante, cond, D=None, base=None, prep=None, logs=None):
    """→ ([(número, título, orden, clase)], sha de la configuración). D: la carpeta del alias. base, prep y logs: sólo
    para el ensayo en seco; las reales, por defecto. La sonda es la de C2 de la MISMA carpeta real."""
    D = Path(D or MC.dir_alias(alias))
    v = MC.lee_variantes(D)
    x = v["variantes"][variante]
    cfg, h = D / "config" / x["fichero"], x["sha256"]
    base = Path(base or (D / "real" / cond))
    base_c2 = base.parent / "C2"
    logs = Path(logs or (D / "logs"))
    prep0, mensajes = MC.PREPS[cond]
    prep = Path(prep or prep0)
    if prep == prep0 and MC.sha(prep / "mensajes.json") != mensajes:
        raise ValueError("%s: mensajes.json no es el esperado" % cond)
    LANZA = lanzador(D, alias)
    otra = "" if D.resolve() == MC.dir_alias(alias).resolve() else " --dir-alias %s" % D   # sólo en pruebas
    aut = lambda p: base / ("AUTORIZACION_%s.txt" % p.replace("·", "_"))
    cor = lambda n: base / "corridas" / ("%s_%s" % (cond, n))
    tok = lambda n: base / "tokens" / ("tokens_%s.json" % n)
    esc0 = base / ("escalera_%s" % cond)
    esc1 = base / ("escalera_%s_E1" % cond)
    libro = lambda d: d / ("ESCALERA_%s.json" % cond)

    def autoriza(paso):
        """Las palabras de Adrián van ENTRE las dos líneas del heredoc entrecomillado: el shell no las toca."""
        return ("%s %s --alias %s%s --variante %s --cond %s --paso %s --salida %s <<'%s'\n%s\n%s"
                % (PY_LANZA, ESCRIBE_AUT, alias, otra, variante, cond, paso, aut(paso), FIN_SI, PLANTILLA, FIN_SI))

    def corre_llm(p, n):
        return "%s %s %s --cond %s --prep %s --corrida %s" % (PY, MC.CORRE_LLM, p, cond, prep, cor(n))

    def escalera(tanda1, tanda2, salida):
        t2 = (" --tanda2 " + " ".join(str(cor(z)) for z in tanda2)) if tanda2 else ""
        return "%s %s llm --cond %s --prep %s --tanda1 %s%s --salida %s" % (
            PY, MC.ESC, cond, prep, " ".join(str(cor(z)) for z in tanda1), t2, salida)

    def tokens(n):
        return "%s %s %s --config %s --salida %s" % (PY, TOKENS, cor(n) / ("transporte_%s.jsonl" % cond), cfg, tok(n))

    nota_aut = " · las palabras de Adrián, literales, en lugar de %s entre las dos líneas %s (no pasan por el shell)" % (
        PLANTILLA, FIN_SI)
    nota_tok = "; sale 1 si el «model» devuelto no es el configurado → PARAR"
    L = [("0", "presupuesto antes de empezar (sin red): cuánto queda del tope y qué cabe", "%s %s" % (PY, PRESUP),
          "sin_red")]
    if cond == "C2":
        L.append(("1", "autorización de la sonda (sin red)" + nota_aut, autoriza("sonda"), "autoriza"))
        L.append(("2", "sonda: 1 llamada a Bedrock por el punto mantle (N=1), con la variante «%s» → sale 0 = pasa; si no, "
                       "la 2F1 y PARAR: decírselo a Adrián" % variante,
                  "%s %s sonda C2 %s %s %s %s" % (PY_LANZA, LANZA, cfg, h, aut("sonda"), base / "sonda"), "sonda"))
        L.append(("2F1", "(sólo si la 2 NO salió 0; sin red) qué dijo el punto y qué variante toca, con su sha: es una "
                         "propuesta; cada intento necesita OTRO sí de Adrián",
                  "%s %s --alias %s%s --sonda %s" % (PY, QUE_QUITAR, alias, otra, base / "sonda" / "sonda.json"),
                  "que_quitar"))
        L.append(("2F2", "(sólo si la 2 NO salió 0 y Adrián decide otro intento; sin red) apartar la sonda fallida y su "
                         "autorización gastada (…_fallida_N), sin borrar nada; luego, la 1 y la 2 de la lista de la "
                         "variante que toque",
                  "%s %s --alias %s%s --base %s" % (PY_LANZA, APARTA, alias, otra, base), "aparta"))
        L.append(("2b", "tokens reales de la sonda, de sus metadatos de transporte (sin red; ni respuesta ni razonamiento)"
                  + nota_tok,
                  "%s %s %s --config %s --salida %s" % (PY, TOKENS, base / "sonda" / "transporte_sonda.jsonl", cfg,
                                                        tok("sonda")), "tokens"))
    else:
        L.append(("1", "(no hay sonda nueva: la de C2 vale para C3, misma configuración) — nada que escribir", ":",
                  "nada"))
        L.append(("2", "comprobar, sin red, que la sonda de C2 pasó con ESTA configuración (variante «%s»); si no, PARAR"
                  % variante,
                  "%s %s --sonda %s --config %s --sha-config %s" % (PY, CSONDA, base_c2 / "sonda" / "sonda.json", cfg, h),
                  "sin_red"))
        L.append(("2b", "(los tokens de la sonda ya están en %s)" % (base_c2 / "tokens" / "tokens_sonda.json"), ":",
                  "nada"))
    L.append(("2c", "precio (sin red): el pesimista de tope.json (el de Terra + 25 %) no puede ser menor que el de su "
                    "fuente; el precio de HOY de este modelo no está comprobado. Sale 1 → PARAR y decírselo a Adrián",
              "%s %s --config %s" % (PY, PRECIO, cfg), "precio"))
    L.append(("3", "autorización de E0 (sin red)" + nota_aut, autoriza("E0"), "autoriza"))
    L.append(("4", "E0: 5 llamadas a Bedrock (N=5)",
              "%s %s llama %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, cor("E0"), cfg, h, aut("E0")), "llama"))
    L.append(("4b", "tokens reales de E0 (sin red; metadatos de transporte)" + nota_tok + ". Si alguna llamada trae un "
                    "error HTTP 4xx, NO repetir la tanda sin decírselo a Adrián (repetir daría lo mismo)",
              tokens("E0"), "tokens"))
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
              "%s %s repite %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc0), cor("E0_rep1"), cfg, h,
                                                     aut("E0·rep1")), "repite"))
    L.append(("8T2b", rT + "tokens reales de la repetición (sin red)" + nota_tok, tokens("E0_rep1"), "tokens"))
    L.append(("8T3", rT + "corre_llm.py valida (sin red) de la repetición", corre_llm("valida", "E0_rep1"), "sin_red"))
    f6r = logs / ("consenso_%s_E0_rep1_salida.txt" % cond)
    L.append(("8T4", rT + "consenso 4 de 5 (sin red) de la repetición · salida entera a logs/%s, que no se abre; en "
              "pantalla sólo el rc" % f6r.name, a_fichero(corre_llm("consenso", "E0_rep1"), f6r, "8T4"), "sin_red"))
    L.append(("8T5", rT + "registro §22 (sin red) de la repetición", corre_llm("controles", "E0_rep1"), "sin_red"))
    L.append(("8T6", rT + "escalera con E0 anulada y su repetición (sin red; el libro de la 8 queda como "
              "ESCALERA_%s_previo_1.json) → OK (fin) | PENDIENTE_E1 (9–12 y «13 tras 8T») | otra vez "
              "REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián (la segunda repetición no está escrita)" % cond,
              escalera(["E0", "E0_rep1"], None, esc0), "escalera"))
    pe = "(sólo con PENDIENTE_E1) "
    L.append(("9", pe + "autorización de E1 (sin red)" + nota_aut, autoriza("E1"), "autoriza"))
    L.append(("10", pe + "E1: 5 llamadas nuevas a Bedrock (N=5)",
              "%s %s tanda2 %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc0), cor("E1"), cfg, h,
                                                     aut("E1")), "tanda2"))
    L.append(("10b", pe + "tokens reales de E1 (sin red)" + nota_tok, tokens("E1"), "tokens"))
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
              "%s %s tanda2 %s %s %s %s %s %s %s" % (PY_LANZA, LANZA, cond, prep, libro(esc1), cor("E1_rep1"), cfg, h,
                                                     aut("E1·rep1")), "tanda2"))
    L.append(("13T2b", r1 + "tokens reales de la repetición de E1 (sin red)" + nota_tok, tokens("E1_rep1"), "tokens"))
    L.append(("13T3", r1 + "validar la repetición de E1 (sin red)", corre_llm("valida", "E1_rep1"), "sin_red"))
    L.append(("13T4", r1 + "registro §22 de la repetición de E1 (sin red)", corre_llm("controles", "E1_rep1"), "sin_red"))
    L.append(("13T5", r1 + "escalera con E0 y E1 anulada + su repetición: 8 de 10 (sin red; el libro de la 13 queda como "
              "ESCALERA_%s_previo_1.json) → OK | FALLIDA | otra vez REPETIR_TANDA_TRANSPORTE: PARAR y decírselo a Adrián"
              % cond, escalera(["E0"], ["E1", "E1_rep1"], esc1), "escalera"))
    L.append(("14", "al terminar (sin red): presupuesto (lo reservado en gasto.jsonl y lo que queda)", "%s %s" % (PY, PRESUP),
              "sin_red"))
    return L, h


def texto(alias, variante, cond, D=None):
    D = Path(D or MC.dir_alias(alias))
    L, h = ordenes(alias, variante, cond, D)
    v = MC.lee_variantes(D)
    x = v["variantes"][variante]
    cfg = D / "config" / x["fichero"]
    prep0, mensajes = MC.PREPS[cond]
    llaman = ("la 2 (1 llamada), la 4, la 10 y, sólo si hay que repetir por transporte, la 8T2 y la 13T2 (5 cada una)"
              if cond == "C2" else "la 4, la 10 y, sólo si hay que repetir por transporte, la 8T2 y la 13T2 (5 cada una)")
    cab = ["# Órdenes de %s con %s en Amazon Bedrock por el punto bedrock-mantle (%s, %s) · alias %s · variante «%s» · "
           "NINGUNA lanzada" % (cond, v["nombre"], v["modelo"], MC.REGION, alias, variante),
           "# Variante «%s» (%s): %s." % (variante, MC.nivel(variante),
                                          MC.descripcion_variante(x["decodificacion"], v["limite_tokens"])),
           "# Config %s" % cfg,
           "#   sha256 %s (reintentos 0, 1800 s; url %s)" % (h, v["url"]),
           "# Por qué este modelo: Terra no está disponible para esta cuenta (28-nov: HTTP 400 por bedrock-runtime a las 17:06 y",
           "# HTTP 401 por mantle a las 19:08). A las 19:33, con el sí de Adrián («la 4, en el pasado a funcionado perfectamente.»),",
           "# tres sondas de disponibilidad por mantle dieron HTTP 200 (Kimi K2.5, DeepSeek V3.2, Qwen3 235B). DESVIACION_MANTLE.md.",
           "# Calcadas de %s: los mismos prompts (%s, mensajes.json sha256" % (MC.CALCADAS[cond], prep0.name),
           "# %s), el mismo validador, el mismo consenso y la misma escalera. Cambia el modelo." % mensajes]
    if variante == "pleno":
        cab += ["# ÉSTA ES LA LISTA POR DEFECTO: la sonda prueba el nivel «pleno». No se sabe qué parámetros acepta el punto para este",
                "# modelo [H]. Si la sonda (2) no sale 0: la 2F1 dice qué respondió el punto y qué variante toca (si un HTTP 400",
                "# nombra reasoning_effort, temperature o top_p, la variante sin ESOS campos; si habla de parámetros sin nombrar",
                "# ninguno, el nivel «minimo»; en cualquier otro caso, PARAR). Cada intento es otra orden que llama: OTRO sí de",
                "# Adrián y 1 llamada más de reserva. Con otra variante NO se siguen estas órdenes sino las de su lista (misma",
                "# numeración):"]
    else:
        cab += ["# ESTA LISTA NO ES LA DE DEFECTO: se usa sólo si la sonda del nivel «pleno» (u otra variante) no pasó, la 2F1 dijo",
                "# «%s» y Adrián dio otro sí. Antes de su orden 1, la sonda fallida se aparta con la 2F2 de la lista en la que" % variante,
                "# falló. Las variantes de %s y sus sha (todas con %d de salida, 0 reintentos, sin semilla):" % (
                    alias, v["limite_tokens"])]
    for n, y in v["variantes"].items():
        cab.append("#   %-34s %s  %s" % ("«%s»%s" % (n, " ← ésta" if n == variante else ""), y["sha256"],
                                         MC.ordenes_de(D, alias, n, "C2").relative_to(D)))
    if alias == "qwen3-235b":
        cab += NOTA_QWEN.split("\n")
    cab += [
        "# LLAMAN A BEDROCK sólo %s," % llaman,
        "# y sólo por %s. Antes de nada comprueba en seco sus anclas (guiones y código con el sha con" % lanzador(D, alias).name,
        "# el que se preparó), la autorización (y que no se haya usado ya), la configuración, la preparación, la sonda, la",
        "# carpeta, el precio y el presupuesto; si algo falla, sale 3 sin reservar nada. Luego llama a con_bedrock.sh",
        "# --llamadas N: reserva el peor caso en gasto.jsonl (tope en tope.json) y genera la clave de Bedrock (dura N+1 h, como",
        "# mucho 12 h) sólo en el entorno de esa orden.",
        "# Con «reintentos» 0, cada llamada hace UNA petición HTTP: un TIMEOUT o un error de conexión no se reintenta; la",
        "# escalera da REPETIR_TANDA_TRANSPORTE y la repetición (8T o 13T) es otra orden, con OTRO sí y otras 5 de reserva.",
        "# Cada orden que llama espera el sí de Adrián EN EL MOMENTO: la 1, la 3, la 9, la 8T1 y la 13T1 escriben su",
        "# AUTORIZACION_*.txt con escribe_autorizacion.py. Sus palabras, literales, van en lugar de PALABRAS_DE_ADRIAN, entre",
        "# las dos líneas %s del heredoc ENTRECOMILLADO: el shell no las toca ($, comillas y acento grave" % FIN_SI,
        "# incluidos). También valen desde un fichero escrito sin shell: --palabras-de F. Una autorización no se pisa.",
        "# UNA AUTORIZACIÓN = UNA ORDEN QUE LLAMA. Su sello es el sha256 de su instante (AAAA-MM-DD HH:MM:SS) y de nada más:",
        "# el lanzador lo apunta en gasto.jsonl y, antes de reservar, lo busca. Si se deja la plantilla, o está vacía, o es de",
        "# otro alias, otro paso u otra variante, o de hace más de 2 h, o su hora es imposible, o ya se usó (ella o cualquier",
        "# copia suya con el mismo instante, se edite lo que se edite), el lanzador se niega.",
        "# Sin tablón: Bedrock no es una máquina compartida. Sin semilla: no hay LLM_SEMILLA_BASE_C3.",
        "# De lo nuevo sólo se lee lo que imprimen las órdenes (códigos y motivos de valida, veredictos de la escalera,",
        "# estado y finish_reason de cada llamada, tokens de los metadatos de transporte), los INFORME_*.md y los manifiestos.",
        "# Nunca llamada_*.json/txt, razonamiento/, validacion.json, consenso.json, decisiones_*.jsonl ni logs/consenso_*.",
        "# La 6 (consenso de E0) imprime el resumen de consenso.json%s: va ENTERA (stdout y stderr) a" % (
            " (en C2, cuántos estados de D3 y de la rejilla acepta)" if cond == "C2" else
            " (recuentos de celdas, Jaccard, celdas por llamada)"),
        "# %s, con noclobber, y en pantalla sólo su rc. Ese fichero NO se abre (ni el de la 8T4)." % (
            D / "logs" / ("consenso_%s_E0_salida.txt" % cond)),
        "# Orden de gasto: sonda (C2, 2) → C2 E0 → C3 E0 → E1 de cada una sólo si su escalera da PENDIENTE_E1. El libro es",
        "# uno para todos los modelos y tope.json reserva con el precio pesimista de TERRA (2,5 / 15,0 $/M: 1,043 $ por",
        "# llamada), que para este modelo es muy holgado según el encargo [R]; el precio real de este modelo no está",
        "# comprobado [H]. La orden 0 da la cuenta con el libro de ese momento. Subir el tope o bajar el precio pesimista de",
        "# tope.json: las DOS cosas necesitan el sí de Adrián en el momento (y la segunda, su fuente)."]
    cuerpo = []
    for n, t, cmd, _ in L:
        cuerpo += ["", "## %s · %s" % (n, t), cmd]
    return "\n".join(cab + cuerpo) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", default=MC.ALIAS_POR_DEFECTO); ap.add_argument("--variante", default="pleno")
    ap.add_argument("--cond", choices=MC.CONDS)
    a = ap.parse_args()
    for cond in ([a.cond] if a.cond else MC.CONDS):
        sys.stdout.write(texto(a.alias, a.variante, cond))


if __name__ == "__main__":
    main()
