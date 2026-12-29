#!/usr/bin/env python3
"""Escribe c2c3_local/ordenes_C2_local.txt y ordenes_C3_local.txt (sonda 1 → E0 5 → E1 5 sólo si hace falta) con las
rutas y los sha de ahora · 26-nov-2026. No llama a nada. Las órdenes las prueba en seco prueba_ordenes_seco.py.
  escribe_ordenes.py            (se niega si ya existen: una lista de órdenes no se pisa)"""
import hashlib, json, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LOCAL = AQUI.parent                                           # c2c3_local
V2 = LOCAL.parent                                             # sesion_2026-11-26_recogida_v2
RAIZ = V2.parent
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CORRE_LLM, ESC = F / "llm" / "corre_llm.py", F / "escalera" / "escalera.py"
LANZA, SONDA = AQUI / "corre_local.sh", AQUI / "sonda_local.py"
T = "/Users/adrianlendinezibanez/Documents/notion-wiki/scripts/tablon.py"
CONDS = {"C2": {"prep": V2 / "c2_preparado" / "prep_C2_v2",
                "config": V2 / "c2_preparado" / "config" / "config_local_gptoss120b_C2.json",
                "mensajes": "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1"},
         "C3": {"prep": V2 / "c3_preparado" / "prep_C3",
                "config": V2 / "c3_preparado" / "config" / "config_local_gptoss120b_C3.json",
                "mensajes": "574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548"}}
MODELO = "gpt-oss-120b local (A6000 de la uni, llama.cpp b10318-768d2a481, MXFP4 sha 582bd40f…0c622d)"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ordenes(cond, base=None):
    c = CONDS[cond]
    base = Path(base or (LOCAL / "real" / cond))
    prep, cfg, h = c["prep"], c["config"], sha(c["config"])
    if sha(prep / "mensajes.json") != c["mensajes"]:
        sys.exit("%s: mensajes.json no es el esperado" % cond)
    aut = lambda n: base / ("AUTORIZACION_%s.txt" % n)
    cor = lambda n: base / "corridas" / ("%s_%s" % (cond, n))

    def autoriza(n, paso):
        return ("mkdir -p %s && printf 'Sí de Adrián: «%%s»\\nHora: %%s\\nPaso: %s\\nModelo: %s · config sha256 %s\\n' "
                "\"PALABRAS_DE_ADRIAN\" \"$(date '+%%Y-%%m-%%d %%H:%%M:%%S %%Z')\" > %s" % (base, paso, MODELO, h, aut(n)))
    pasos_llm = lambda corrida: [("valida", "corre_llm.py valida (sin red)"), ("consenso", "consenso 4 de 5 (sin red)"),
                                 ("controles", "registro §22 (sin red)")]
    L = []
    L.append(("0a", "tablón y GPU de la A6000 antes de llamar (sin red al modelo)",
              "python3 %s libre a6000 --recurso gpu ; ssh a6000-torre 'nvidia-smi --query-compute-apps=pid,process_name,"
              "used_memory --format=csv'" % T, "comprobacion"))
    L.append(("0b", "salud del canal por el túnel: /health y /v1/models (no genera)", "/bin/bash %s salud" % LANZA,
              "salud"))
    L.append(("1", "autorización de la sonda (sin red)", autoriza("sonda", "sonda de %s (1 llamada, sin datos del "
                                                                   "experimento)" % cond), "autoriza"))
    L.append(("2", "sonda: /props del arnés (no genera) y 1 llamada → sale 0 = pasa; si no, PARAR y decírselo a Adrián",
              "/bin/bash %s sonda %s %s %s %s" % (LANZA, cfg, h, aut("sonda"), base / "sonda"), "sonda"))
    L.append(("3", "autorización de E0 (sin red)", autoriza("E0", "E0 de %s (5 llamadas, mensajes sha256 %s)"
                                                            % (cond, c["mensajes"])), "autoriza"))
    L.append(("4", "E0: 5 llamadas", "/bin/bash %s llama %s %s %s %s %s %s" % (LANZA, cond, prep, cor("E0"), cfg, h,
                                                                             aut("E0")), "llama"))
    for i, (p, t) in enumerate(pasos_llm(cor("E0")), 5):
        L.append((str(i), "%s de E0" % t, "nice -n 15 /usr/bin/python3 %s %s --cond %s --prep %s --corrida %s"
                  % (CORRE_LLM, p, cond, prep, cor("E0")), "sin_red"))
    L.append(("8", "escalera tras E0 (sin red) → OK (fin) | PENDIENTE_E1 (9–13) | REPETIR_TANDA_TRANSPORTE",
              "nice -n 15 /usr/bin/python3 %s llm --cond %s --prep %s --tanda1 %s --salida %s"
              % (ESC, cond, prep, cor("E0"), base / ("escalera_%s" % cond)), "escalera"))
    L.append(("9", "(sólo con PENDIENTE_E1) autorización de E1 (sin red)",
              autoriza("E1", "E1 de %s (5 llamadas nuevas, mismo prompt y misma configuración)" % cond), "autoriza"))
    L.append(("10", "(sólo con PENDIENTE_E1) E1: 5 llamadas nuevas (semillas base+6…10)",
              "/bin/bash %s tanda2 %s %s %s %s %s %s %s" % (LANZA, cond, prep, base / ("escalera_%s" % cond) /
                                                           ("ESCALERA_%s.json" % cond), cor("E1"), cfg, h, aut("E1")),
              "tanda2"))
    L.append(("11", "(sólo con PENDIENTE_E1) validar E1 (sin red)",
              "nice -n 15 /usr/bin/python3 %s valida --cond %s --prep %s --corrida %s" % (CORRE_LLM, cond, prep, cor("E1")),
              "sin_red"))
    L.append(("12", "(sólo con PENDIENTE_E1) registro §22 de E1 (sin red)",
              "nice -n 15 /usr/bin/python3 %s controles --cond %s --prep %s --corrida %s" % (CORRE_LLM, cond, prep,
                                                                                          cor("E1")), "sin_red"))
    L.append(("13", "(sólo con PENDIENTE_E1) escalera con las dos tandas: 8 de 10 (sin red) → OK | FALLIDA",
              "nice -n 15 /usr/bin/python3 %s llm --cond %s --prep %s --tanda1 %s --tanda2 %s --salida %s"
              % (ESC, cond, prep, cor("E0"), cor("E1"), base / ("escalera_%s_E1" % cond)), "escalera"))
    L.append(("14", "al terminar (sin red): soltar la A6000 en el tablón", "python3 %s suelta --mias" % T, "comprobacion"))
    return L, h


def texto(cond):
    L, h = ordenes(cond)
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M %Z"], capture_output=True, text=True).stdout.strip()
    cab = ["# Órdenes de %s v2 con %s · escritas el %s · NINGUNA lanzada" % (cond, MODELO, hora),
           "# Decisión de Adrián del 26-nov 21:55: gpt-oss-120b en la infraestructura de la uni, NO Bedrock por ahora;",
           "# razonamiento «high» y 65 536 de salida; razonamiento separado de la respuesta; sin la regla de ERROR_ARNES.",
           "# Config %s · sha256 %s" % (CONDS[cond]["config"], h),
           "# Una orden por paso; cada una hace sólo ese paso y lleva sus rutas enteras. Las que llaman al modelo son la 2 (1),",
           "# la 4 (5) y la 10 (5): con «reintentos» 1, cada llamada puede hacer hasta 2 peticiones HTTP. La 2 hace además un",
           "# GET de /props (no genera). Cada orden que llama espera el sí de Adrián, escrito en la autorización anterior.",
           "# PALABRAS_DE_ADRIAN = lo que él escriba en el chat al decir sí, literal (el acta de la fase 8 exige corrida.json",
           "# con modo real y autorización: corre_llm.py la ancla con su sha en corrida.json).",
           "# C2 y C3 van en procesos y carpetas distintos, de uno en uno (corre_llm se niega con otra corrida en curso).",
           "# REPETIR_TANDA_TRANSPORTE (hoja §1.T): la misma tanda otra vez en carpeta nueva (C?_E0_rep1…), con OTRO sí;",
           "# en la 8, --tanda1 …_E0 …_E0_rep1. Como mucho 2 repeticiones."]
    cuerpo = []
    for n, t, cmd, _ in L:
        cuerpo += ["", "## %s · %s" % (n, t), cmd]
    return "\n".join(cab + cuerpo) + "\n"


def main():
    for cond in ("C2", "C3"):
        f = LOCAL / ("ordenes_%s_local.txt" % cond)
        if f.exists():
            sys.exit("%s ya existe: no se pisa" % f)
        f.write_text(texto(cond), encoding="utf-8")
        print(f, sha(f))


if __name__ == "__main__":
    main()
