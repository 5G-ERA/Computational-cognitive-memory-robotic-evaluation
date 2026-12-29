#!/usr/bin/env python3
"""RONDA 2 (fase 12b, DISENO_RONDA2.md 6): el preparador de la fase 12 con el paquete de 20 registros, sin más cambios.
Fase 12 · monta A CIEGAS las dos preparaciones de la adaptación, prep_C2A y prep_C3A (DISENO_ADAPTACION.md, 12–18) · 1-dic-2026.

NO imprime nunca el contenido de las políticas congeladas, de sus tablas ni de los mensajes: sólo tamaños, huellas y tokens
estimados (I7: el agente no ve las políticas). Cada preparación lleva sistema.txt, usuario.txt, mensajes.json ([system, user], como
corre_llm.py) y manifiesto.json (cond C2 o C3, que es lo que corre_llm.py llama necesita). Antes de usar cada fuente comprueba su
huella; no sobrescribe una preparación que ya exista; pasa las rutas por el veto de corre_llm.py.

Cambios frente a la plantilla del 25-nov (PROMPTS_ADAPTACION.md), declarados en DISENO_ADAPTACION.md y en ADENDA_ADAPTACION.md
(la adenda recoge los que pidió la revisión en contra del 1-dic y las tres decisiones de Adrián de las 13:25):
  · C2-A pide UNA política en el formato de salida del sistema (sin «changes»; lo que cambia va en «evidence»).
  · «the real robot» / «real calibration» → «the target system» / «calibration»: aquí el destino es el G1 simulado.
  · C3-A: el párrafo de la tarea va detrás del sistema de C3, encabezado por una frase que dice que sustituye a la tarea y al
    formato de salida de arriba; y dice qué es la envolvente de holgura aprobada y qué categorías son fallo inseguro (son las
    que comprueba el validador; sin ellas la condición no se puede cumplir a sabiendas).

    /usr/bin/python3 -I -B prepara_adaptacion.py SALIDA_DIR
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03")
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
V2 = RAIZ / "sesion_2026-11-26_recogida_v2"
KR = V2 / "c2c3_mantle" / "kimi-k2.5" / "real"
CAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/calibracion/resultados/paquete_20/calibracion_g1_vista_20.jsonl")   # RONDA 2: el paquete de 20 (DISENO_RONDA2.md 6)
sys.path.insert(0, str(F / "llm"))
sys.path.insert(0, str(F / "comun"))
import corre_llm as CL                                          # noqa: E402  (al importarse sólo define cosas)
import categorias as CAT                                        # noqa: E402  (la tabla única: INSEGURAS = CAT_INSEGURAS)
L = CL.L

FUENTES = {
    "sistema_C2": (V2 / "c2_preparado/prep_C2_v2/sistema.txt", "f6398b2567e669d5970263d5cafa32e6a34c19ea9fbe91c99070e7b5a4337bfe"),
    "usuario_C2": (V2 / "c2_preparado/prep_C2_v2/usuario.txt", "598789bfc149c1a019449918f1784ac763d84edff20f009ea0d8d3df4cdb5065"),
    "sistema_C3": (V2 / "c2c3_local/recorte_C3/prep_C3_recorte/sistema.txt",
                   "3ef2a3dd83541a993b02e4cf99565da192ad361e03a2ac3f499dfef9c9ba6777"),
    "politica_C2": (KR / "C2/corridas/C2_E0/politica_consenso_C2.json",
                    "c120050e57cf4a5cdebad71ae98f9f991994efd8e633fc6458d1dac571c51f62"),
    "politica_C3": (KR / "C3/corridas/C3_E0/politica_consenso_C3.json",
                    "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04"),
    "ccm": (V2 / "c3_preparado/ccm_entrada_v2.json", "e671d54e863e3350e1a0f8d516adbae0d6732adc8e6d34c9c813f527861b0b71"),
    "calibracion": (CAL, "9d759d1bc4896fe40ed793f4923608c5829f9ffdbdbd1aa96bebd7242daa6c9f"),
    "caja_C2": (V2 / "c2_preparado/prep_C2_v2/caja_probada.json", "125004250a81ddf7efee3604a5cd03f7574578a5addd59e58e578a7c4e7ff241"),
    "plantillas": (F / "real/adaptacion/PROMPTS_ADAPTACION.md", "559a14a8221c8c7a5b23efe55931c9a4325c645d520219dd795061097e7f4c73"),
    "llm_comun": (F / "llm/llm_comun.py", "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6"),
    "corre_llm": (F / "llm/corre_llm.py", "98bed5d6a5a45e443c3246071fd06e006edc5fb64cdb9474f24dbb64848765d9"),
    "adaptacion_c3": (F / "real/adaptacion/adaptacion_c3.py", "91870713ea49b6b274c910ba2fc8bdcd0a540991118dd107f9271aac0580e748"),
    "adaptacion": (F / "real/adaptacion/adaptacion.py", "d9ac0fd634f971f41d36bc0707cf7ac4327fedfdbd14d38e64c92b10b9f0ca23"),
    "categorias": (F / "comun/categorias.py", "dc4db3d0cb48027ba2a0e3fcd497c9ab933e75a702ae2b7e5fa239bc2abf8d71"),
}
# Lo que comprueba el validador de C3-A (adaptacion.py): su envolvente y sus categorías inseguras. adaptacion.py necesita numpy y
# scipy para importarse; aquí se toma su línea literal (se comprueba que está) y la tabla única de categorías.
ENVOLVENTE_LINEA = "ENVOLVENTE = dict(d=(0.45, 1.20), l=(-0.18, 0.18), t=(-18.0, 18.0))"
ENVOLVENTE = dict(d=(0.45, 1.20), l=(-0.18, 0.18), t=(-18.0, 18.0))
INSEGURAS = CAT.CAT_INSEGURAS

INTRO_C2 = ("Current policy (frozen). The JSON object below is the policy built from the simulation records. Under \"politicas\" it "
            "holds the five policies returned by five independent constructions; the system acts on their consensus (fields "
            "\"regla\", \"k\" and \"n\"): in a state it crosses only if at least 4 of the 5 policies cross there, and it moves to a "
            "target position only if at least 4 of them propose one (their median); otherwise it does not cross.")
REGISTROS = ("Calibration records: {n} labelled trials collected on the target system with the fixed navigation baseline B1 (no "
             "policy active), one per line, comma-separated, in collection order. The first line is the header. For these "
             "records: the decision instant is when the robot stands still at its start pose, before the navigation goal is sent "
             "(every start pose has est_d at most 0.80 m); est_d, est_l and est_theta are the exact pose; the clearances are "
             "computed exactly as in the simulation records (same function, same footprint and same navigation map); and the "
             "localisation covariance is a fixed value (standard deviations 0.01 m and 0.5 degrees). Success is judged on the "
             "target system with its own outcome measure: the robot reached its navigation goal behind the doorway within 150 s, "
             "without collision, and its body never came within 5 mm of any wall during the trial. This outcome measure is not the "
             "simulation one, and it does not change the safety requirements for the policy's own conditions (at least 0.010 m of "
             "clearance).")
CAJA_C2A = ("Tested range for this revision (rule 2 of the runtime semantics, and the range of target values): the union of the "
            "range of the simulation records (stored in the current policy as \"caja_probada\") and the range of the calibration "
            "records above: est_d from {d0:.4f} to {d1:.4f} m, est_l from {l0:.4f} to {l1:.4f} m, est_theta from {t0:.2f} to {t1:.2f} "
            "degrees. At a target position, the variables other than est_d, est_l and est_theta are taken from the nearest record "
            "among the simulation records and these calibration records. There is no second round in this revision: if the five "
            "outputs give no policy, or give a combined policy that says \"cross\" at no point of the fixed grid, no adapted policy "
            "is used.")
TAREA_C2 = ("Revise the policy using these records. You may revise target positions, target-position rules, numerical acceptance "
            "conditions, position-variable relationships, and crossing conditions. You may not change the navigation baseline, "
            "the robot footprint, collision monitoring, velocity limits, minimum clearance, or any other safety limit. Return one "
            "revised policy as one JSON object in exactly the output format specified in the instructions (the same keys as each "
            "of the five policies above). In \"evidence\", state what you changed and the calibration records (by id) that support "
            "each change; in \"limitations\", state what these records cannot tell.")
CABECERA_C3A = ("ADAPTATION TASK. In this conversation you do not construct a new policy from the map: you adapt the frozen policy "
                "with calibration records collected on the target system. Your task and your output format are the ones in this "
                "paragraph, and they replace the task and the output format above. Do not apply the rules above about building the "
                "region from one selected component without expanding beyond it, about not receiving trial data, or about a second "
                "round of five more outputs (there is none in this adaptation): the limits and conditions of this paragraph apply "
                "instead.")
CIERRE_C3A = "Return one JSON object and nothing else, as specified in the instructions."


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def comprueba_fuentes():
    for k, (p, h) in FUENTES.items():
        if sha(p) != h:
            sys.exit("la fuente %s no es la fijada: %s" % (k, p))


def cabecera_registros():
    """El diccionario, el instante de decisión y las categorías de la construcción de C2, con sus MISMOS bytes."""
    u = FUENTES["usuario_C2"][0].read_text(encoding="utf-8")
    cab = u[:u.index("\n\nRecords: ")]
    dicc = "\n".join("- %s: %s" % (k, v) for k, v in CL.DICC_EN.items()) + "\n" + CL.INSTANTE_EN
    cats = "\n".join("- %d: %s" % (k, v) for k, v in L.CATEGORIAS.items() if k not in CL.CATEGORIAS_FUERA_C2) + \
        "\n- uncategorised: a failure that matched no category rule"
    if dicc not in cab or cats not in cab or not cab.startswith("Data dictionary") or not cab.endswith(cats):
        sys.exit("la cabecera del usuario de C2 no es la que da corre_llm.py: no se usa")
    return cab


def registros():
    filas = [json.loads(l) for l in open(FUENTES["calibracion"][0]) if l.strip()]
    for r in filas:
        if set(r) != set(L.CLAVES_VISTA):
            sys.exit("un registro de calibración no tiene los campos de la vista")
    def sin_menos_cero(r):
        return {k: (0.0 if isinstance(v, float) and v == 0.0 else v) for k, v in r.items()}
    return filas, "\n".join([REGISTROS.format(n=len(filas)), ",".join(CL.COLUMNAS)] + [CL.linea_csv(sin_menos_cero(r)) for r in filas])


def caja_union(filas):
    """La caja de la construcción de C2 unida con la de los registros de calibración (decisión de Adrián, 1-dic 13:25)."""
    c = json.loads(FUENTES["caja_C2"][0].read_text())
    return {v: [min(c[v][0], min(r[v] for r in filas)), max(c[v][1], max(r[v] for r in filas))] for v in L.POSE}


def kappa_max(d3):
    """El tope del acople (decisión de Adrián): |κ| · máx |est_l − c_l| en la región congelada ≤ 10°, con c el centroide que usa
    adaptacion_c3 (media de los estados de sus celdas). Sólo devuelve dos números; no imprime la región."""
    P = L.ConsensoC3.desde_json(d3, verifica=False)
    E = [P.rej.estado(q) for q in P.region]
    cl = sum(e["est_l"] for e in E) / len(E)
    m = max(abs(e["est_l"] - cl) for e in E)
    return 10.0 / m, m


def tarea_c3a(kmax, ul_max):
    t = FUENTES["plantillas"][0].read_text(encoding="utf-8")
    i = t.index("«Propose one bounded transformation")
    par = " ".join(x.strip() for x in t[i + 1:t.index("»", i)].splitlines())
    if ENVOLVENTE_LINEA not in FUENTES["adaptacion"][0].read_text(encoding="utf-8"):
        sys.exit("la envolvente de adaptacion.py no es la que se dice en el texto")
    env = ENVOLVENTE
    cambios = [
        ("from simulation to the real robot.", "from simulation to the target system."),
        ("at least one real calibration success lies in them",
         "at least one calibration success lies in them"),
        ("within the approved physical clearance envelope;",
         "within the approved physical clearance envelope (est_d %.2f to %.2f m, est_l %+.2f to %+.2f m, est_theta %+g to %+g deg);"
         % (env["d"][0], env["d"][1], env["l"][0], env["l"][1], env["t"][0], env["t"][1])),
        ("linear_scale and angular_scale within 0.60–1.20.",
         "linear_scale and angular_scale within 0.60–1.20; the coupling must not change est_theta by more than 10° at any grid "
         "pose of the frozen region, that is |coupling_deg_per_m| × %.4f m ≤ 10° (%.4f m is the largest |est_l − c_l| over the "
         "frozen region), so |coupling_deg_per_m| ≤ %.1f deg/m." % (ul_max, ul_max, kmax)),
        ("no real unsafe failure may lie anywhere in the adapted region.",
         "no unsafe calibration failure (failure_category %s) may lie anywhere in the adapted region."
         % ", ".join(sorted(str(c) if isinstance(c, int) else "uncategorised" for c in INSEGURAS))),
    ]
    for v, n in cambios:
        if par.count(v) != 1:
            sys.exit("la plantilla de C3-A no tiene el texto esperado: %r" % v)
        par = par.replace(v, n)
    return CABECERA_C3A + "\n" + par


def tablas_c3(d):
    P = L.ConsensoC3.desde_json(d, verifica=False)
    rej = P.rej
    g = rej.spec
    out = ["Frozen pre-crossing region: the consensus of the frozen policy, as grid cells on the grid of the map below "
           "(est_d %g to %g m step %g; est_l %g to %g m step %g; est_theta %g to %g deg step %g). For each est_d and est_theta "
           "that has cells, the est_l intervals:" % (tuple(g["est_d"]) + tuple(g["est_l"]) + tuple(g["est_theta"]))]
    for nombre, celdas in (("Region", P.region), ("Robust subregion", P.robusta), ("Crossing poses", P.acepta),
                           ("Abort poses", P.aborta)):
        out.append("")
        out.append("%s (%d grid cells):" % (nombre, len(celdas)))
        por = {}
        for i, j, k in sorted(celdas):
            por.setdefault((i, k), []).append(j)
        if not por:
            out.append("  none")
        for (i, k) in sorted(por):
            out.append("  est_d %.2f, est_theta %+g: est_l in %s" % (rej.valor("est_d", i), rej.valor("est_theta", k),
                                                                   " U ".join(CL.intervalos(por[(i, k)], rej))))
    out.append("")
    t = P.objetivo
    out.append("Target pose: none" if t is None else
               "Target pose: est_d %.3f m, est_l %+.3f m, est_theta %+.1f deg" % (t["est_d"], t["est_l"], t["est_theta"]))
    return "\n".join(out)


def escribe_prep(dir_prep, cond, adaptacion, sistema, usuario, fuentes, extra=None):
    dir_prep = Path(dir_prep)
    CL.veta(str(dir_prep))
    if dir_prep.exists():
        sys.exit("%s ya existe: una preparación no se sobrescribe" % dir_prep)
    shas = {"sistema.txt": CL.escribe(dir_prep / "sistema.txt", sistema), "usuario.txt": CL.escribe(dir_prep / "usuario.txt", usuario)}
    shas["mensajes.json"] = CL.escribe_json(dir_prep / "mensajes.json", [{"role": "system", "content": sistema},
                                                                        {"role": "user", "content": usuario}])
    tokens = int((len(sistema) + len(usuario)) / CL.CHARS_POR_TOKEN) + 64
    man = {"cond": cond, "adaptacion": adaptacion, "hecho": CL.ahora(), "ficheros": shas,
           "fuentes": {k: {"ruta": str(FUENTES[k][0]), "sha256": FUENTES[k][1]} for k in fuentes},
           "llm_comun_sha256": FUENTES["llm_comun"][1], "corre_llm_sha256": FUENTES["corre_llm"][1],
           "prepara_adaptacion_sha256": sha(__file__), "tokens_estimados": tokens,
           "nota_tokens": "estimación por caracteres (%.1f c/token), como corre_llm.py; la reserva del libro supone 24 000" % CL.CHARS_POR_TOKEN}
    man.update(extra or {})
    CL.escribe_json(dir_prep / "manifiesto.json", man)
    for f in dir_prep.iterdir():
        os.chmod(f, 0o444)
    return dict(prep=str(dir_prep), bytes_sistema=len(sistema.encode()), bytes_usuario=len(usuario.encode()),
                tokens_estimados=tokens, mensajes_sha256=shas["mensajes.json"], sistema_sha256=shas["sistema.txt"],
                usuario_sha256=shas["usuario.txt"])


def main():
    out = Path(sys.argv[1])
    comprueba_fuentes()
    cab = cabecera_registros()
    filas, bloque = registros()
    pol_c2 = FUENTES["politica_C2"][0].read_text(encoding="utf-8").rstrip("\n")
    sis_c2 = FUENTES["sistema_C2"][0].read_text(encoding="utf-8")
    caja = caja_union(filas)
    texto_caja = CAJA_C2A.format(d0=caja["est_d"][0], d1=caja["est_d"][1], l0=caja["est_l"][0], l1=caja["est_l"][1],
                                 t0=caja["est_theta"][0], t1=caja["est_theta"][1])
    usu_c2 = "\n\n".join([INTRO_C2, pol_c2, cab, bloque, texto_caja, TAREA_C2])
    r2 = escribe_prep(out / "prep_C2A", "C2", "C2A", sis_c2, usu_c2,
                      ("sistema_C2", "usuario_C2", "politica_C2", "calibracion", "plantillas", "caja_C2"), extra={"caja_union": caja})
    d3 = json.loads(FUENTES["politica_C3"][0].read_text(encoding="utf-8"))
    ccm = L.carga_ccm(str(FUENTES["ccm"][0]))
    if ccm["sha256"] != FUENTES["ccm"][1]:
        sys.exit("el mapa no es el fijado")
    kmax, ul_max = kappa_max(d3)
    sis_c3 = FUENTES["sistema_C3"][0].read_text(encoding="utf-8").rstrip("\n") + "\n\n" + tarea_c3a(kmax, ul_max) + "\n"
    usu_c3 = "\n\n".join([tablas_c3(d3), "Classifier-derived connected region map (the one the frozen policy was built from).",
                          CL.mapa_texto(ccm), cab, bloque, CIERRE_C3A])
    r3 = escribe_prep(out / "prep_C3A", "C3", "C3A", sis_c3, usu_c3,
                      ("sistema_C3", "politica_C3", "ccm", "calibracion", "plantillas", "adaptacion_c3"),
                      extra={"kappa_max_deg_por_m": kmax, "max_abs_ul_region_m": ul_max})
    print(json.dumps(dict(registros_de_calibracion=len(filas), caja_union=caja, kappa_max_deg_por_m=round(kmax, 2),
                          C2A=r2, C3A=r3), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
