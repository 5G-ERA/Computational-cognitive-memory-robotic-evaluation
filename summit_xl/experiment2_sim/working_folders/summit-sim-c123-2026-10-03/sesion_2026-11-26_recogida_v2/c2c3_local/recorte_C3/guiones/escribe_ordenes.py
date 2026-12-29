#!/usr/bin/env python3
"""Escribe recorte_C3/ordenes_C3_recorte.txt: la escalera NUEVA de C3 con la regla A (región recortada al mapa) · 27-nov-2026.
Calcada de c2c3_local/guiones/escribe_ordenes.py (sonda 1 → E0 5 → E1 5 sólo si hace falta), con estos cambios y ninguno más:
  · sólo C3; preparación nueva recorte_C3/prep_C3_recorte (hecha con llm_comun nuevo; mensajes.json IGUAL byte a byte que
    el de c3_preparado/prep_C3: 574ccf37…8548); configuración nueva recorte_C3/config/config_local_gptoss120b_C3_recorte.json
    (los mismos ajustes, «_llm_semilla_base» 2026112790);
  · semillas NUEVAS: LLM_SEMILLA_BASE_C3=2026112790 en cada orden de Python (corre_local.sh la exporta él mismo);
  · todo sale en recorte_C3/real/C3; los guiones y los logs, en recorte_C3/.
Revisión del 27-nov ~12:10 (copia de antes: escribe_ordenes.py.antes_20261127h):
  · la orden 6 (consenso de E0) va redirigida ENTERA (stdout y stderr) a recorte_C3/logs/consenso_E0_salida.txt, con
    noclobber (set -C: no pisa una salida anterior), y en pantalla sólo sale su rc. corre_llm.py consenso imprime el
    resumen de consenso.json (recuentos de celdas, Jaccard, celdas por llamada) y eso queda fuera de lo autorizado. El
    fichero no se abre. Es la única orden que imprime eso: valida imprime códigos, motivos y recorte; controles, un
    sha; la escalera, veredicto, motivo y vigente;
  · la orden final del tablón PROLONGA el uso #724 hasta las 18:00 en vez de soltarlo (suelta --mias soltaba el #724);
  · cada AUTORIZACION_*.txt (1, 3, 9) lleva además la línea «Autorización escrita: <AUTORIZACION_ADRIAN_2026-11-27_
    recorte_C3.md> (sha256 …)»: el «A» de las 11:23 cubre la escalera completa, sonda incluida (lo declara el agente
    principal; ver DESVIACION_RECORTE_C3.md). PALABRAS_DE_ADRIAN = A.
No llama a nada. Las órdenes las prueba en seco prueba_ordenes_seco.py.
  escribe_ordenes.py            (se niega si ya existe: una lista de órdenes no se pisa)"""
import hashlib, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RECORTE = AQUI.parent                                         # c2c3_local/recorte_C3
LOCAL = RECORTE.parent                                        # c2c3_local
V2 = LOCAL.parent                                             # sesion_2026-11-26_recogida_v2
RAIZ = V2.parent
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CORRE_LLM, ESC = F / "llm" / "corre_llm.py", F / "escalera" / "escalera.py"
LANZA, SONDA = AQUI / "corre_local.sh", AQUI / "sonda_local.py"
T = "/Users/adrianlendinezibanez/Documents/notion-wiki/scripts/tablon.py"
SEMILLA_BASE = 2026112790
ENV = "env LLM_SEMILLA_BASE_C3=%d" % SEMILLA_BASE
CONDS = {"C3": {"prep": RECORTE / "prep_C3_recorte",
                "config": RECORTE / "config" / "config_local_gptoss120b_C3_recorte.json",
                "mensajes": "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548"}}
MODELO = "gpt-oss-120b local (A6000 de la uni, llama.cpp b10318-768d2a481, MXFP4 sha 582bd40f…0c622d)"
SALIDA = RECORTE / "ordenes_C3_recorte.txt"
LOGS = RECORTE / "logs"
SALIDA_CONSENSO_E0 = "consenso_E0_salida.txt"     # lo que imprime la orden 6; NO se abre (fuera de lo autorizado)
TABLON_USO, TABLON_HASTA = 724, "18:00"           # el uso #724 de la A6000 es nuestro: se prolonga, no se suelta
AUT_ADRIAN = LOCAL / "AUTORIZACION_ADRIAN_2026-11-27_recorte_C3.md"   # el «A» de las 11:23; cada AUTORIZACION_*.txt lo cita
AUT_ADRIAN_SHA = ("98ab0fef", "6fd0")


def a_fichero(cmd, fichero, n):
    """La orden `cmd` con stdout y stderr enteros a `fichero` (noclobber: si ya existe, no se pisa y no se corre), y en
    pantalla sólo «orden n · rc=N». La línea sale con el mismo rc que la orden (sin `exit`: no cierra la terminal)."""
    return ("mkdir -p %s && ( set -C; %s > %s 2>&1 ); rc=$?; echo \"orden %s · rc=$rc · salida en %s (no se abre)\"; "
            "( exit $rc )" % (Path(fichero).parent, cmd, fichero, n, Path(fichero).name))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ordenes(cond="C3", base=None, prep=None, logs=None):
    """prep: sólo para la prueba en seco con un mapa SINTÉTICO (las órdenes reales usan CONDS). logs: sólo para la prueba
    en seco (cada recorrido escribe la salida de la orden 6 en su carpeta; las órdenes reales, en recorte_C3/logs)."""
    c = CONDS[cond]
    base = Path(base or (RECORTE / "real" / cond))
    logs = Path(logs or LOGS)
    prep, cfg, h = Path(prep or c["prep"]), c["config"], sha(c["config"])
    if prep == c["prep"] and sha(prep / "mensajes.json") != c["mensajes"]:
        sys.exit("%s: mensajes.json no es el esperado" % cond)
    aut = lambda n: base / ("AUTORIZACION_%s.txt" % n)
    cor = lambda n: base / "corridas" / ("%s_%s" % (cond, n))

    h_aut = sha(AUT_ADRIAN)
    if not (h_aut.startswith(AUT_ADRIAN_SHA[0]) and h_aut.endswith(AUT_ADRIAN_SHA[1])):
        sys.exit("%s: sha256 %s, no el de la autorización (%s…%s)" % (AUT_ADRIAN, h_aut, *AUT_ADRIAN_SHA))

    def autoriza(n, paso):
        return ("mkdir -p %s && printf 'Sí de Adrián: «%%s»\\nHora: %%s\\nPaso: %s\\nModelo: %s · config sha256 %s\\n"
                "Autorización escrita: %s (sha256 %s)\\n' "
                "\"PALABRAS_DE_ADRIAN\" \"$(date '+%%Y-%%m-%%d %%H:%%M:%%S %%Z')\" > %s"
                % (base, paso, MODELO, h, AUT_ADRIAN, h_aut, aut(n)))
    pasos_llm = [("valida", "corre_llm.py valida (sin red)"), ("consenso", "consenso 4 de 5 (sin red)"),
                 ("controles", "registro §22 (sin red)")]
    L = []
    L.append(("0a", "tablón y GPU de la A6000 antes de llamar (sin red al modelo; el uso #724 es nuestro)",
              "python3 %s libre a6000 --recurso gpu ; ssh a6000-torre 'nvidia-smi --query-compute-apps=pid,process_name,"
              "used_memory --format=csv'" % T, "comprobacion"))
    L.append(("0b", "salud del canal por el túnel: /health y /v1/models (no genera)", "/bin/bash %s salud" % LANZA,
              "salud"))
    L.append(("1", "autorización de la sonda (sin red)", autoriza("sonda", "sonda de %s, escalera nueva con la regla A "
                                                                   "(1 llamada, sin datos del experimento)" % cond),
              "autoriza"))
    L.append(("2", "sonda: /props del arnés (no genera) y 1 llamada → sale 0 = pasa; si no, PARAR y decírselo a Adrián",
              "/bin/bash %s sonda %s %s %s %s" % (LANZA, cfg, h, aut("sonda"), base / "sonda"), "sonda"))
    L.append(("3", "autorización de E0 (sin red)", autoriza("E0", "E0 de %s con la regla A (5 llamadas nuevas, semillas "
                                                            "%d…%d, mensajes sha256 %s)"
                                                            % (cond, SEMILLA_BASE + 1, SEMILLA_BASE + 5, c["mensajes"])),
              "autoriza"))
    L.append(("4", "E0: 5 llamadas (semillas %d…%d)" % (SEMILLA_BASE + 1, SEMILLA_BASE + 5),
              "/bin/bash %s llama %s %s %s %s %s %s" % (LANZA, cond, prep, cor("E0"), cfg, h, aut("E0")), "llama"))
    for i, (p, t) in enumerate(pasos_llm, 5):
        cmd = "%s nice -n 15 /usr/bin/python3 %s %s --cond %s --prep %s --corrida %s" % (ENV, CORRE_LLM, p, cond, prep,
                                                                                       cor("E0"))
        t = "%s de E0" % t
        if p == "consenso":       # imprime el resumen de consenso.json: a fichero, y en pantalla sólo el rc
            t += " · salida entera a logs/%s, que no se abre; en pantalla sólo el rc" % SALIDA_CONSENSO_E0
            cmd = a_fichero(cmd, logs / SALIDA_CONSENSO_E0, i)
        L.append((str(i), t, cmd, "sin_red"))
    L.append(("8", "escalera tras E0 (sin red) → OK (fin) | PENDIENTE_E1 (9–13) | REPETIR_TANDA_TRANSPORTE",
              "%s nice -n 15 /usr/bin/python3 %s llm --cond %s --prep %s --tanda1 %s --salida %s"
              % (ENV, ESC, cond, prep, cor("E0"), base / ("escalera_%s" % cond)), "escalera"))
    L.append(("9", "(sólo con PENDIENTE_E1) autorización de E1 (sin red)",
              autoriza("E1", "E1 de %s con la regla A (5 llamadas nuevas, semillas %d…%d, mismo prompt y misma "
                             "configuración)" % (cond, SEMILLA_BASE + 6, SEMILLA_BASE + 10)), "autoriza"))
    L.append(("10", "(sólo con PENDIENTE_E1) E1: 5 llamadas nuevas (semillas %d…%d)" % (SEMILLA_BASE + 6, SEMILLA_BASE + 10),
              "/bin/bash %s tanda2 %s %s %s %s %s %s %s" % (LANZA, cond, prep, base / ("escalera_%s" % cond) /
                                                           ("ESCALERA_%s.json" % cond), cor("E1"), cfg, h, aut("E1")),
              "tanda2"))
    L.append(("11", "(sólo con PENDIENTE_E1) validar E1 (sin red)",
              "%s nice -n 15 /usr/bin/python3 %s valida --cond %s --prep %s --corrida %s"
              % (ENV, CORRE_LLM, cond, prep, cor("E1")), "sin_red"))
    L.append(("12", "(sólo con PENDIENTE_E1) registro §22 de E1 (sin red)",
              "%s nice -n 15 /usr/bin/python3 %s controles --cond %s --prep %s --corrida %s"
              % (ENV, CORRE_LLM, cond, prep, cor("E1")), "sin_red"))
    L.append(("13", "(sólo con PENDIENTE_E1) escalera con las dos tandas: 8 de 10 (sin red) → OK | FALLIDA",
              "%s nice -n 15 /usr/bin/python3 %s llm --cond %s --prep %s --tanda1 %s --tanda2 %s --salida %s"
              % (ENV, ESC, cond, prep, cor("E0"), cor("E1"), base / ("escalera_%s_E1" % cond)), "escalera"))
    L.append(("14", "al terminar (sin red): el uso #%d de la A6000 en el tablón se PROLONGA hasta las %s (no se suelta)"
              % (TABLON_USO, TABLON_HASTA), "python3 %s prolonga %d --hasta %s" % (T, TABLON_USO, TABLON_HASTA),
              "comprobacion"))
    return L, h


def texto(cond="C3"):
    L, h = ordenes(cond)
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M %Z"], capture_output=True, text=True).stdout.strip()
    cab = ["# Órdenes de %s · escalera NUEVA con la regla A (región recortada al mapa) · %s · escritas el %s · NINGUNA lanzada"
           % (cond, MODELO, hora),
           "# Autorización de Adrián del 27-nov 11:23 («A»; c2c3_local/AUTORIZACION_ADRIAN_2026-11-27_recorte_C3.md, sha",
           "# 98ab0fef…6fd0): UNA escalera; si sale FALLIDA otra vez, no se repite sin un sí nuevo. Nada en Bedrock.",
           "# Las mismas desviaciones del 26-nov 21:55: razonamiento «high» y 65 536 de salida; razonamiento separado de la",
           "# respuesta; sin la regla de ERROR_ARNES. La regla y el porqué: recorte_C3/DESVIACION_RECORTE_C3.md.",
           "# Config %s · sha256 %s" % (CONDS[cond]["config"], h),
           "# Semillas NUEVAS: base %d (E0 %d…%d, E1 %d…%d); las 10 viejas fueron 2026112591…2026112600." % (
               SEMILLA_BASE, SEMILLA_BASE + 1, SEMILLA_BASE + 5, SEMILLA_BASE + 6, SEMILLA_BASE + 10),
           "# Una orden por paso; cada una hace sólo ese paso y lleva sus rutas enteras. Las que llaman al modelo son la 2 (1),",
           "# la 4 (5) y la 10 (5): con «reintentos» 1, cada llamada puede hacer hasta 2 peticiones HTTP. La 2 hace además un",
           "# GET de /props (no genera). Cada orden que llama espera el sí de Adrián, escrito en la autorización anterior.",
           "# PALABRAS_DE_ADRIAN = lo que él escribió en el chat al decir sí, literal: aquí «A» (27-nov 11:23:53 CET), que cubre",
           "# la escalera completa, sonda incluida; cada autorización cita además el fichero del «A» con su sha (el acta de",
           "# la fase 8 exige corrida.json con modo real y autorización: corre_llm.py la ancla con su sha en corrida.json).",
           "# De lo nuevo sólo se leen códigos, motivos del validador, veredictos de la escalera y metadatos de transporte:",
           "# nunca llamada_*.json/txt, razonamiento/, validacion.json ni consenso.json.",
           "# La 6 (consenso de E0) imprime el resumen de consenso.json (recuentos de celdas, Jaccard, celdas por llamada):",
           "# va ENTERA (stdout y stderr) a %s, con noclobber, y en pantalla sólo sale su rc." % (LOGS / SALIDA_CONSENSO_E0),
           "# Ese fichero NO se abre. La escalera (8) no lo lee.",
           "# La 14 PROLONGA el uso #%d del tablón hasta las %s: no se suelta." % (TABLON_USO, TABLON_HASTA),
           "# REPETIR_TANDA_TRANSPORTE (hoja §1.T): la misma tanda otra vez en carpeta nueva (C3_E0_rep1…), con OTRO sí;",
           "# en la 8, --tanda1 …_E0 …_E0_rep1. Como mucho 2 repeticiones. En la 6 de la repetición, la salida va a",
           "# consenso_E0_rep1_salida.txt (la de antes no se pisa: noclobber)."]
    cuerpo = []
    for n, t, cmd, _ in L:
        cuerpo += ["", "## %s · %s" % (n, t), cmd]
    return "\n".join(cab + cuerpo) + "\n"


def main():
    if SALIDA.exists():
        sys.exit("%s ya existe: no se pisa" % SALIDA)
    SALIDA.write_text(texto(), encoding="utf-8")
    print(SALIDA, sha(SALIDA))


if __name__ == "__main__":
    main()
