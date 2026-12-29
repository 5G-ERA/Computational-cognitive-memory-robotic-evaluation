#!/usr/bin/env python3
"""C2 y C3 (fases 4 y 6; §9, §11.4–11.6, §22): preparar, llamar 5 + 5, validar, consensuar y registrar · 25-nov-2026.

LLAMAR AL MODELO de verdad (subcomando `llama --modo real`) espera el sí de Adrián EN EL MOMENTO, con él delante,
y el modelo que él elija. Este guion no se ha corrido en modo real. Lo probado es `--modo seco` (respuestas sintéticas,
sin red) y `--modo prueba` (el arnés de verdad contra un servidor falso en 127.0.0.1, sin modelo).

  corre_llm.py prepara-c2 --vista VISTA_D2-A.jsonl --validacion VISTA_D3.jsonl --salida PREP_C2 [--contexto 131072 --salida-max 65536]
  corre_llm.py prepara-c3 --ccm CCM.json --salida PREP_C3
  corre_llm.py llama --cond C2|C3 --prep PREP --salida CORRIDA --modo seco    --respuestas DIR
  corre_llm.py llama --cond C2|C3 --prep PREP --salida CORRIDA --modo prueba  --config CONFIG_PRUEBA.json
  corre_llm.py config-bedrock --modelo ID_EN_BEDROCK --region REGION --salida CONFIG.json   (proveedor por defecto)
  corre_llm.py llama --cond C2|C3 --prep PREP --salida CORRIDA --modo real    --config CONFIG.json \
                     --sha256-config HASH --autorizacion FICHERO_CON_EL_SI_DE_ADRIAN
  corre_llm.py valida    --cond C2|C3 --prep PREP --corrida CORRIDA
  corre_llm.py consenso  --cond C2|C3 --prep PREP --corrida CORRIDA
  corre_llm.py controles --cond C2|C3 --prep PREP --corrida CORRIDA

Una condición por proceso y una carpeta de corrida por condición (§22 «separate fresh sessions for C2 and C3»). Cada
llamada es una petición HTTP sin estado (sin historial, sin herramientas, sin memoria: lo impone arnes_api.py).
Salidas inválidas: no se sustituyen ni se repregunta (sólo reintentos de transporte del arnés).
"""
import argparse, datetime, hashlib, importlib.util, json, os, platform, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import llm_comun as L  # noqa: E402

RAIZ = AQUI.parents[1]                    # summit-sim-c123-2026-10-03
ARNES = RAIZ / "arnes" / "arnes_api.py"
N_LLAMADAS = 5
SEMILLA_MUESTREO = 20261125   # §9.2 «random seed» (nuestro)
SEMILLA_LLAMADAS = 2026112590  # semilla de decodificación de la llamada k = base + k (nuestro)
# Regla A de C3 (27-nov-2026 11:23, Adrián): la escalera nueva de C3 va con llamadas NUEVAS, con otra semilla base que las
# 10 viejas (2026112591…600). Sólo C3: con LLM_SEMILLA_BASE_C3=B en el entorno, la base es B (aquí y en escalera.py, que
# lee este mismo SEMILLA_LLAMADAS), `llama` se niega con --cond C2 y, salvo en seco, la configuración anclada tiene que
# declarar «_llm_semilla_base»: B (y al revés: una configuración que la declara no se usa sin la variable). Sin la
# variable, todo como antes.
ENV_SEMILLA_C3 = "LLM_SEMILLA_BASE_C3"
SEMILLA_LLAMADAS_DEFECTO = SEMILLA_LLAMADAS
if os.environ.get(ENV_SEMILLA_C3):
    try:
        SEMILLA_LLAMADAS = int(os.environ[ENV_SEMILLA_C3])
    except ValueError:
        sys.exit("%s=%r no es un entero" % (ENV_SEMILLA_C3, os.environ[ENV_SEMILLA_C3]))
    if abs(SEMILLA_LLAMADAS - SEMILLA_LLAMADAS_DEFECTO) < 2 * N_LLAMADAS:
        sys.exit("%s=%d se solapa con las semillas viejas %d…%d" % (ENV_SEMILLA_C3, SEMILLA_LLAMADAS,
                                                                    SEMILLA_LLAMADAS_DEFECTO + 1,
                                                                    SEMILLA_LLAMADAS_DEFECTO + 2 * N_LLAMADAS))
CUOTAS_92 = {"exito_claro": 100, "fallo_claro": 100, "exito_frontera": 50, "fallo_frontera": 50}  # ilustrativo §9.2
K_VECINOS = 5                 # «frontera» = algún vecino de los K más cercanos con la otra etiqueta (nuestro)
CHARS_POR_TOKEN = 2.5         # estimación conservadora para números en CSV [H]; se sustituye por el recuento real
MARGEN_TOKENS = 4096
VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb",
        "sin_abrir", "etiquetas", "historia", "referencia", "humo", "d4", "/vistas/")
# Arreglo del 26-nov (sesion_2026-11-26_recogida_v2/c2_preparado/ARREGLOS_ESCALERA.md): hasta hoy aquí no se vetaba
# «/vistas/» y se podía preparar C2 con cualquier vista (D2-B, la recogida del 25-nov…). Ahora «/vistas/» se veta salvo
# estos ficheros EXACTOS de la recogida v2, cada uno sólo para su uso: la entrada de C2 es sólo D2-A; D3 sólo entra
# como validación (no va al prompt: cuenta filas, comprueba que no comparte ids y es donde se evalúa la política).
VISTAS_V2 = RAIZ / "sesion_2026-11-26_recogida_v2" / "vistas"
VISTAS_ADMITIDAS = {"entrada_C2": ("vista_D2-A.jsonl",), "validacion_C2": ("vista_D3.jsonl",)}
# Arreglo del 26-nov por la tarde (c2_preparado/ARREGLOS_MENORES.md, punto 1): con un uso declarado, la ruta RESUELTA
# tiene que ser EXACTAMENTE la admitida, venga de donde venga (antes una copia plana «…/plano/vista_D2-A.jsonl», fuera
# de «/vistas/», pasaba). SÓLO PRUEBAS: C2_VISTAS_SINTETICAS=DIR añade DIR/<mismo nombre> (DIR se llama «…sint…», fuera
# de toda recogida y sin vetos); la preparación lo apunta en el manifiesto y `llama --modo real` se niega a usarla.
ENV_SINTETICAS = "C2_VISTAS_SINTETICAS"


def dir_sintetico():
    d = os.environ.get(ENV_SINTETICAS)
    if not d:
        return None
    p = Path(d).resolve()
    s = str(p).lower() + "/"
    if "sint" not in p.name.lower() or "recogida" in s or any(v in s for v in VETO):
        sys.exit("%s no vale (tiene que llamarse «…sint…», fuera de toda recogida y sin vetos): %s" % (ENV_SINTETICAS, d))
    return p


def vistas_admitidas(uso):
    nombres = VISTAS_ADMITIDAS.get(uso, ())
    out = {(VISTAS_V2 / n).resolve() for n in nombres}
    ds = dir_sintetico()
    if ds is not None:
        out |= {(ds / n).resolve() for n in nombres}
    return out

DICC_EN = {
    "id": "opaque record identifier (salted hash; encodes neither the condition nor the order)",
    "est_d": "estimated longitudinal distance from the doorway threshold, m (positive before the doorway; 0 at the threshold)",
    "est_l": "estimated lateral displacement from the doorway centreline, m (positive towards the robot's left when it faces the doorway)",
    "est_theta": "estimated heading relative to the doorway normal, degrees (0 = facing straight through the doorway)",
    "cov_xx": "localisation covariance, x variance, m^2",
    "cov_xy": "localisation covariance, x-y covariance, m^2",
    "cov_yy": "localisation covariance, y variance, m^2",
    "cov_yawyaw": "localisation covariance, heading variance, rad^2",
    "left_clearance": "estimated clearance on the left: distance from the robot footprint (without padding), at the estimated pose, to the nearest occupied cell of the navigation map on the left, m",
    "right_clearance": "the same on the right, m",
    "success": "true if the trial ended in a safe success (definition in the instructions), false otherwise",
    "failure_category": "primary failure category number (see list); empty for successes",
}
INSTANTE_EN = ("Decision instant: the first sample (every 0.05 s after the navigation goal is sent) at which est_d is "
               "at most 0.80 m; for trials that start closer than 0.80 m, the first sample after the goal is sent.")
COLUMNAS = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
            "right_clearance", "success", "failure_category")
# O5: sin approach_velocity ni angular_velocity (L.FUERA_DE_C2). O3: la categoría 4 (alignment timeout) no puede darse
# sin alineación y no se le enseña a C2, igual que la 10 (fuera del denominador).
CATEGORIAS_FUERA_C2 = (4, 10)
CLAVES_ENTRADA_C2 = ("id",) + L.VARS_C2 + ("success_label", "failure_category")


def ahora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def veta(*rutas, uso=None):
    """Sale si alguna ruta casa con el VETO, en el texto de la ruta O en la ruta resuelta (arreglo del 26-nov por la
    tarde: antes sólo «/vistas/» se miraba resuelta, y un enlace de nombre neutro hacia «reserva» pasaba). Con `uso`, la
    ruta resuelta tiene que ser EXACTAMENTE uno de los ficheros admitidos para ese uso (la v2: entrada de C2 = sólo
    vista_D2-A.jsonl; validación = sólo vista_D3.jsonl), y no puede casar con ningún veto salvo «/vistas/»."""
    if uso is not None and uso not in VISTAS_ADMITIDAS:
        sys.exit("uso de vista desconocido: %r" % uso)
    admitidas = vistas_admitidas(uso) if uso is not None else set()
    for r in rutas:
        if not r:
            continue
        res = Path(r).resolve()
        casan = [v for v in VETO if v in str(r).lower() or v in str(res).lower()]
        if uso is not None:
            if res in admitidas and res.is_file() and casan in ([], ["/vistas/"]):
                continue
            sys.exit("ruta vetada: no admitida para %s (tiene que ser exactamente %s): %s"
                     % (uso, " o ".join(sorted(str(x) for x in vistas_admitidas(uso))), r))
        if casan:
            sys.exit("ruta vetada (reserva, D4, humo, sellado, vista no admitida…): %s" % r)


def escribe(ruta, texto):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    return L.sha256_fichero(ruta)


def escribe_json(ruta, obj):
    return escribe(ruta, json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def plantilla(nombre, **kw):
    t = (AQUI / "prompts" / nombre).read_text(encoding="utf-8")
    for k, v in kw.items():
        t = t.replace("{{%s}}" % k, v)
    if "{{" in t:
        sys.exit("plantilla %s con huecos sin rellenar" % nombre)
    return t


# ------------------------------------------------------------------ vista de política
def lee_vista(ruta, uso=None):
    veta(ruta, uso=uso)
    filas, sin_valor = [], 0
    for r in L.lee_jsonl(ruta):
        extra = set(r) - set(L.CLAVES_VISTA) - {"grupo"}
        falta = set(L.CLAVES_VISTA) - set(r)
        if extra or falta:
            sys.exit("%s: la fila no tiene el esquema de vista_politica.py (sobran %s, faltan %s)"
                     % (ruta, sorted(extra), sorted(falta)))
        if any(r[v] is None for v in L.VARS_C2) or r["success_label"] is None:
            sin_valor += 1          # se cuentan y no se dan (declarado en LLM_LISTO §3)
            continue
        filas.append(r)
    return filas, sin_valor


def fmt(x, nd):
    return "" if x is None else ("%.*f" % (nd, x))


def fmt_cov(x):
    return "%.3e" % x


def linea_csv(r):
    cat = r["failure_category"]
    cat = "" if cat is None else (str(cat) if isinstance(cat, int) else "uncategorised")
    return ",".join([r["id"], fmt(r["est_d"], 3), fmt(r["est_l"], 3), fmt(r["est_theta"], 2), fmt_cov(r["cov_xx"]),
                     fmt_cov(r["cov_xy"]), fmt_cov(r["cov_yy"]), fmt_cov(r["cov_yawyaw"]), fmt(r["left_clearance"], 3),
                     fmt(r["right_clearance"], 3), "true" if r["success_label"] else "false", cat])


def clave_orden(semilla, etiqueta, rid):
    return hashlib.sha256(("%d:%s:%s" % (semilla, etiqueta, rid)).encode()).hexdigest()


def estratifica(filas):
    """§9.2: clara / frontera sin ningún clasificador (C2 no recibe nada de C2.5): un registro es de frontera si entre
    sus K vecinos más cercanos en (d, l, θ), normalizados por el rango de cada eje, hay alguno con la otra etiqueta."""
    caja = L.caja_probada(filas)
    esc = {v: (caja[v][1] - caja[v][0]) or 1.0 for v in L.POSE}
    out = {}
    for r in filas:
        ds = sorted((sum(((r[v] - o[v]) / esc[v]) ** 2 for v in L.POSE), o["id"], o["success_label"])
                    for o in filas if o["id"] != r["id"])[:K_VECINOS]
        frontera = any(lab != r["success_label"] for _, _, lab in ds)
        out[r["id"]] = ("exito_" if r["success_label"] else "fallo_") + ("frontera" if frontera else "claro")
    return out


def muestrea(filas, cabe):
    if cabe:
        sel = sorted(filas, key=lambda r: r["id"])        # el orden de la vista (id opaco)
        return sel, {"algoritmo": "conjunto completo de D2-A (§9.2: cabe sin truncar); orden = id opaco ascendente",
                     "semilla": None, "estratos": None}
    est = estratifica(filas)
    sel, cuenta = [], {}
    for e, q in CUOTAS_92.items():
        cand = sorted((r for r in filas if est[r["id"]] == e), key=lambda r: clave_orden(SEMILLA_MUESTREO, e, r["id"]))
        cuenta[e] = {"disponibles": len(cand), "cuota": q, "tomados": min(q, len(cand))}
        sel += cand[:q]
    sel.sort(key=lambda r: clave_orden(SEMILLA_MUESTREO, "orden", r["id"]))
    return sel, {"algoritmo": ("§9.2 muestreo estratificado determinista: estrato = etiqueta × {claro, frontera}; "
                               "frontera = alguno de los %d vecinos más cercanos en (est_d, est_l, est_theta) "
                               "normalizados por su rango tiene la otra etiqueta; en cada estrato se ordena por "
                               "sha256('semilla:estrato:id') y se toman los primeros (cuota); si falta, no se rellena "
                               "con otro estrato; orden de entrada = sha256('semilla:orden:id')") % K_VECINOS,
                 "semilla": SEMILLA_MUESTREO, "estratos": cuenta}


def prepara_c2(a):
    veta(a.vista, uso="entrada_C2")
    veta(a.validacion, uso="validacion_C2")
    veta(a.salida)
    if "d2-a" not in Path(a.vista).name.lower():
        sys.exit("--vista tiene que ser la vista de D2-A (vista_D2-A.jsonl)")
    if "d3" not in Path(a.validacion).name.lower():
        sys.exit("--validacion tiene que ser la vista de D3")
    filas, sin_valor = lee_vista(a.vista, uso="entrada_C2")
    val, sin_valor_val = lee_vista(a.validacion, uso="validacion_C2")
    if set(r["id"] for r in filas) & set(r["id"] for r in val):
        sys.exit("D2-A y D3 comparten ids")
    sistema = plantilla("c2_sistema.txt", GRAMATICA=L.GRAMATICA)
    dicc = "\n".join("- %s: %s" % (k, v) for k, v in DICC_EN.items()) + "\n" + INSTANTE_EN
    cats = "\n".join("- %d: %s" % (k, v) for k, v in L.CATEGORIAS.items() if k not in CATEGORIAS_FUERA_C2) + \
        "\n- uncategorised: a failure that matched no category rule"

    def usuario(sel):
        return plantilla("c2_usuario.txt", DICCIONARIO=dicc, CATEGORIAS=cats, N=str(len(sel)),
                         REGISTROS="\n".join([",".join(COLUMNAS)] + [linea_csv(r) for r in sel]))
    completo = usuario(sorted(filas, key=lambda r: r["id"]))
    est_tokens = int((len(sistema) + len(completo)) / CHARS_POR_TOKEN) + 64
    presupuesto = a.contexto - a.salida_max - MARGEN_TOKENS
    cabe = est_tokens <= presupuesto
    sel, alg = muestrea(filas, cabe)
    texto_usuario = usuario(sel)
    caja = L.caja_probada(sel)
    out = Path(a.salida)
    if out.exists():
        sys.exit("%s ya existe: una preparación no se sobrescribe" % out)
    shas = {"sistema.txt": escribe(out / "sistema.txt", sistema), "usuario.txt": escribe(out / "usuario.txt", texto_usuario)}
    msgs = [{"role": "system", "content": sistema}, {"role": "user", "content": texto_usuario}]
    shas["mensajes.json"] = escribe_json(out / "mensajes.json", msgs)
    # entrada.jsonl = lo que ve C2 (O5: sin velocidades), en el orden del prompt
    shas["entrada.jsonl"] = escribe(out / "entrada.jsonl", "".join(json.dumps({k: r[k] for k in CLAVES_ENTRADA_C2}) + "\n"
                                                                    for r in sel))
    pub = dict(alg, ids_en_orden=[r["id"] for r in sel], n=len(sel), n_d2a_con_valor=len(filas),
               n_d2a_sin_valor=sin_valor, tokens_estimados_completo=est_tokens, presupuesto_tokens=presupuesto,
               cabe_completo=cabe, nota_tokens="estimación por caracteres (%.1f c/token) [H]; el recuento real lo "
                                              "devuelve el servidor en «uso» de cada llamada" % CHARS_POR_TOKEN)
    shas["entrada_publicada.json"] = escribe_json(out / "entrada_publicada.json", pub)
    shas["caja_probada.json"] = escribe_json(out / "caja_probada.json", caja)
    man = {"cond": "C2", "hecho": ahora(), "vista_D2A": {"ruta": os.path.abspath(a.vista), "sha256": L.sha256_fichero(a.vista)},
           "vista_D3": {"ruta": os.path.abspath(a.validacion), "sha256": L.sha256_fichero(a.validacion),
                        "filas": len(val), "sin_valor": sin_valor_val},
           "ficheros": shas, "llm_comun_sha256": L.sha256_fichero(AQUI / "llm_comun.py"),
           "corre_llm_sha256": L.sha256_fichero(__file__), "defectos": L.DEFECTOS,
           "plantillas_sha256": {p: L.sha256_fichero(AQUI / "prompts" / p) for p in ("c2_sistema.txt", "c2_usuario.txt")}}
    ds = dir_sintetico()        # SÓLO PRUEBAS: queda apuntado y `llama --modo real` no usa esta preparación
    if ds is not None and any(Path(p).resolve().parent == ds for p in (a.vista, a.validacion)):
        man["vistas_sinteticas"] = str(ds)
    escribe_json(out / "manifiesto.json", man)
    print(json.dumps({"n_entrada": len(sel), "cabe_completo": cabe, "tokens_estimados": est_tokens,
                      "caja": caja, "mensajes_sha256": shas["mensajes.json"]}, ensure_ascii=False))


# ------------------------------------------------------------------ C3: el mapa en texto
SUB_D, SUB_T = 2, 2        # tabla de fronteras: una fila cada 2 pasos de d y de θ (nuestro; para Renxi)


def intervalos(js, rej):
    js = sorted(js)
    out, ini, prev = [], None, None
    for j in js:
        if ini is None:
            ini = prev = j
        elif j == prev + 1:
            prev = j
        else:
            out.append((ini, prev)); ini = prev = j
    if ini is not None:
        out.append((ini, prev))
    return ["[%+.2f, %+.2f]" % (rej.valor("est_l", a), rej.valor("est_l", b)) for a, b in out]


def mapa_texto(ccm):
    m, rej = ccm["raw"], ccm["rejilla_obj"]
    g = m["grid"]
    L_ = []
    L_.append("Grid of estimated poses: est_d %.2f to %.2f m step %.2f; est_l %.2f to %.2f m step %.2f; "
              "est_theta %g to %g deg step %g." % tuple(g["est_d"] + g["est_l"] + g["est_theta"]))
    src = m.get("source", {})
    if src.get("threshold_rule"):
        L_.append("High-success classification rule: %s" % src["threshold_rule"])
    e = L.ENCARNACION
    L_.append("Robot embodiment: rectangular footprint %.3f m long x %.3f m wide (pose reference at its centre); "
              "footprint padding %.2f m; maximum linear velocity %.2f m/s forward, %.2f m/s reverse; maximum angular "
              "velocity %.1f rad/s." % (e["footprint_m"]["length"], e["footprint_m"]["width"], e["footprint_padding_m"],
                                        e["max_linear_velocity_m_s"], e["max_reverse_velocity_m_s"],
                                        e["max_angular_velocity_rad_s"]))
    p = L.PUERTA
    L_.append("Door geometry: door width %.3f m, free passage %.3f m, wall thickness %.2f m; frame origin at the centre "
              "of the doorway threshold (middle of the wall thickness)." % (p["door_width_m"], p["free_passage_m"],
                                                                            p["wall_thickness_m"]))
    L_.append("Safety constraints: minimum clearance while crossing %.3f m; a safe success requires the complete footprint "
              "to pass 0.30 m beyond the threshold within 30 s, the goal to be reached within 45 s, and no collision, "
              "safety stop or human intervention." % L.HOLG_MIN)
    for c in sorted([c for c in m["components"] if c.get("selected")], key=lambda c: c.get("rank", 99)):
        L_.append("")
        L_.append("Component %s (rank %s among selected components): %d grid cells." % (c["id"], c.get("rank"), len(c["cells"])))
        etiquetas = (("centre", "centre"),
                     ("robust_pose_farthest_from_classifier_boundary", "robust pose farthest from the classifier boundary"),
                     ("extent", "extent"),
                     ("covariance", "covariance (est_d m, est_l m, est_theta deg)"),
                     ("principal_directions", "principal directions"), ("coupling", "position-orientation coupling"),
                     ("predicted_success", "classifier-predicted success"),
                     ("support", "supporting simulation samples"), ("boundary_distance", "distance from the classifier boundary"),
                     ("clearance", "clearance constraints"), ("reachability", "reachability constraints"),
                     ("robust_subregion", "robust subregion"), ("eligibility", "eligibility"))
        fijas = {"id", "selected", "rank", "cells", "nearest_successes", "nearest_failures"}
        resto = [(k, k.replace("_", " ")) for k in c if k not in fijas and k not in dict(etiquetas)]
        for k, etq in list(etiquetas) + resto:          # todo lo que trae el componente, sin reescribir valores
            if k in c and c[k] is not None:
                L_.append("  %s: %s" % (etq, json.dumps(c[k], ensure_ascii=False)))
        for k, etq in (("nearest_successes", "nearest successful observations"),
                       ("nearest_failures", "nearest unsuccessful observations")):
            if c.get(k):
                L_.append("  %s:" % etq)
                for o in c[k]:
                    L_.append("    %s" % json.dumps(o, ensure_ascii=False))
        L_.append("  boundary (est_l intervals inside the component, for est_d and est_theta every %d grid steps):" % SUB_D)
        por = {}
        for i, j, k in c["cells"]:
            por.setdefault((i, k), []).append(j)
        for i in range(0, rej.n["est_d"], SUB_D):
            for k in range(0, rej.n["est_theta"], SUB_T):
                if (i, k) in por:
                    L_.append("    est_d %.2f, est_theta %+g: est_l in %s" % (rej.valor("est_d", i), rej.valor("est_theta", k),
                                                                         " U ".join(intervalos(por[(i, k)], rej))))
    for n in m.get("notes", []):
        L_.append("Note: %s" % n)
    return "\n".join(L_)


def prepara_c3(a):
    veta(a.ccm, a.salida)
    ccm = L.carga_ccm(a.ccm)
    sistema = plantilla("c3_sistema.txt", GRAMATICA=L.GRAMATICA)
    usuario = plantilla("c3_usuario.txt", INSTANTE=INSTANTE_EN, MAPA=mapa_texto(ccm))   # O1: el mismo texto que C2
    out = Path(a.salida)
    if out.exists():
        sys.exit("%s ya existe: una preparación no se sobrescribe" % out)
    shas = {"sistema.txt": escribe(out / "sistema.txt", sistema), "usuario.txt": escribe(out / "usuario.txt", usuario)}
    shas["mensajes.json"] = escribe_json(out / "mensajes.json", [{"role": "system", "content": sistema},
                                                                 {"role": "user", "content": usuario}])
    man = {"cond": "C3", "hecho": ahora(), "ccm": {"ruta": os.path.abspath(a.ccm), "sha256": ccm["sha256"]},
           "ficheros": shas, "llm_comun_sha256": L.sha256_fichero(AQUI / "llm_comun.py"),
           "corre_llm_sha256": L.sha256_fichero(__file__), "defectos": L.DEFECTOS,
           "tabla_fronteras": {"cada_pasos_d": SUB_D, "cada_pasos_theta": SUB_T},
           "tokens_estimados": int((len(sistema) + len(usuario)) / CHARS_POR_TOKEN) + 64,
           "plantillas_sha256": {p: L.sha256_fichero(AQUI / "prompts" / p) for p in ("c3_sistema.txt", "c3_usuario.txt")}}
    escribe_json(out / "manifiesto.json", man)
    print(json.dumps({"componentes_seleccionados": sorted(ccm["por_id"]), "tokens_estimados": man["tokens_estimados"],
                      "mensajes_sha256": shas["mensajes.json"]}, ensure_ascii=False))


# ------------------------------------------------------------------ razonamiento aparte de la respuesta
# Cambio declarado por Adrián el 26-nov-2026 a las 21:55, ANTES de ver ninguna respuesta (c2c3_local/LISTO_LOCAL.md):
# el razonamiento del modelo se separa de la respuesta ANTES de leerla. El lector (validación, consenso) sólo ve la
# respuesta final, en llamada_k.txt; el razonamiento se guarda íntegro aparte, en razonamiento/, y no lo lee nadie del
# programa. Formas admitidas, las únicas:
#   (a) un campo aparte del mensaje: «reasoning_content» (llama.cpp con --jinja: así vinieron las 44 respuestas del
#       21-oct y las 60 de F41 del 16/17-nov [M]) o «reasoning»; el contenido no lleva ninguna marca;
#   (b) UN bloque <reasoning>…</reasoning> al PRINCIPIO del contenido (sólo espacios antes); la respuesta es lo de detrás;
#   (c) harmony en crudo: <|channel|>analysis<|message|>R<|end|><|start|>assistant<|channel|>final<|message|>A
#       [<|return|>]; la respuesta es A.
# Cualquier otra cosa con marcas de razonamiento (texto ANTES del bloque, dos bloques, un bloque sin cerrar, marcas
# detrás del bloque, harmony incompleto) se RECHAZA: llamada_k.txt queda vacío (el lector no ve nada → NO_PARSEABLE,
# salida inválida; no se repregunta) y el contenido entero va a razonamiento/ sin separar. Lo que queda tras separar
# pasa por el parser congelado tal cual (llm_comun.parsea: JSON entero o un único bloque cercado, nada fuera).
VERSION_SEPARACION = "separa_razonamiento v1 · 26-nov-2026"
CAMPOS_RAZONAMIENTO = ("reasoning_content", "reasoning")
RX_MARCAS_RAZ = re.compile(r"<\s*/?\s*reasoning\s*>|<\|(?:channel|start|message|end|return|call|constrain)\|>", re.I)
RX_BLOQUE_RAZ = re.compile(r"\A\s*<reasoning>(.*?)</reasoning>(.*)\Z", re.S)
RX_HARMONY = re.compile(r"\A\s*<\|channel\|>analysis<\|message\|>(.*?)<\|end\|>\s*<\|start\|>assistant<\|channel\|>"
                        r"final<\|message\|>(.*?)(?:<\|return\|>)?\s*\Z", re.S)


def _razonamiento_del_cuerpo(cuerpo):
    """[(campo, texto)] de choices[0].message.<campo> en el sobre crudo del servidor (no se lee nada más)."""
    if not cuerpo:
        return []
    try:
        sobre = json.loads(cuerpo.decode("utf-8") if isinstance(cuerpo, (bytes, bytearray)) else cuerpo)
        m = sobre["choices"][0]["message"]
    except (ValueError, KeyError, IndexError, TypeError, UnicodeDecodeError, AttributeError):
        return []
    return [(c, m[c]) for c in CAMPOS_RAZONAMIENTO if isinstance(m, dict) and isinstance(m.get(c), str) and m[c]]


def separa_razonamiento(texto, cuerpo=None):
    """→ {"respuesta": str|None, "razonamiento": [(fuente, texto)], "estado": OK|RECHAZADA|SIN_TEXTO, "forma", "motivo"}."""
    raz = _razonamiento_del_cuerpo(cuerpo)
    if texto is None:
        return {"respuesta": None, "razonamiento": raz, "estado": "SIN_TEXTO", "forma": None, "motivo": None}
    if not RX_MARCAS_RAZ.search(texto):
        return {"respuesta": texto, "razonamiento": raz, "estado": "OK",
                "forma": "campo_aparte" if raz else "sin_razonamiento", "motivo": None}

    def rechaza(motivo):
        return {"respuesta": "", "razonamiento": raz + [("contenido_sin_separar", texto)], "estado": "RECHAZADA",
                "forma": None, "motivo": motivo}
    m = RX_BLOQUE_RAZ.match(texto)
    if m:
        if len(re.findall(r"<\s*reasoning\s*>", texto, re.I)) != 1 or len(re.findall(r"<\s*/\s*reasoning\s*>", texto, re.I)) != 1:
            return rechaza("más de un bloque <reasoning>")
        if RX_MARCAS_RAZ.search(m.group(2)):
            return rechaza("marcas de razonamiento detrás del bloque <reasoning>")
        return {"respuesta": m.group(2).strip(), "razonamiento": raz + [("bloque_reasoning", m.group(1))],
                "estado": "OK", "forma": "bloque_reasoning_al_principio", "motivo": None}
    m = RX_HARMONY.match(texto)
    if m:
        if RX_MARCAS_RAZ.search(m.group(1)) or RX_MARCAS_RAZ.search(m.group(2)):
            return rechaza("harmony con marcas de más dentro de un canal")
        return {"respuesta": m.group(2).strip(), "razonamiento": raz + [("harmony_analysis", m.group(1))],
                "estado": "OK", "forma": "harmony_analysis_final", "motivo": None}
    if re.search(r"<\s*reasoning\s*>", texto, re.I) and not RX_BLOQUE_RAZ.match(texto):
        if not re.search(r"<\s*/\s*reasoning\s*>", texto, re.I):
            return rechaza("bloque <reasoning> sin cerrar")
        return rechaza("texto fuera del bloque <reasoning> (antes de él)")
    return rechaza("marcas de razonamiento fuera de las formas admitidas")


def guarda_separacion(corr, k, sep, texto_modelo):
    """Escribe llamada_k.txt (sólo la respuesta) y razonamiento/llamada_k.<fuente>.txt (íntegro). → registro."""
    raz = []
    for fuente, t in sep["razonamiento"]:
        f = Path(corr) / "razonamiento" / ("llamada_%d.%s.txt" % (k, fuente))
        raz.append({"fuente": fuente, "fichero": "razonamiento/" + f.name, "sha256": escribe(f, t), "caracteres": len(t)})
    if sep["respuesta"] is not None:
        escribe(Path(corr) / ("llamada_%d.txt" % k), sep["respuesta"])
    return {"version": VERSION_SEPARACION, "estado": sep["estado"], "forma": sep["forma"], "motivo": sep["motivo"],
            "contenido_modelo_sha256": None if texto_modelo is None else L.sha256_bytes(texto_modelo.encode()),
            "razonamiento": raz}


# ------------------------------------------------------------------ transporte
class TransporteSeco:
    """Sin red: devuelve llamada_k.txt de un directorio de respuestas sintéticas, con la forma del arnés. Si hay
    llamada_k.cuerpo.json (un sobre chat_completions sintético), el texto es su message.content y el sobre va en
    «cuerpo», como lo devuelve el arnés (para probar la separación del razonamiento)."""

    def __init__(self, directorio):
        veta(directorio)
        self.d = Path(directorio)

    def llama(self, k, mensajes, config_k):
        f, fc = self.d / ("llamada_%d.txt" % k), self.d / ("llamada_%d.cuerpo.json" % k)
        cuerpo = fc.read_bytes() if fc.exists() else None
        if cuerpo is not None:
            texto = json.loads(cuerpo.decode("utf-8"))["choices"][0]["message"].get("content")
        else:
            texto = f.read_text(encoding="utf-8") if f.exists() else None
        est = "OK" if (texto is not None or cuerpo is not None) else "ERROR_CONEXION"
        return {"id_llamada": "seco-%d" % k, "estado": est, "intentos": 1, "texto": texto, "cuerpo": cuerpo,
                "derivado": {"modelo_configurado": "SECO", "modelo_devuelto": "SECO", "finish_reason": "stop",
                             "uso": {"prompt_tokens": None, "completion_tokens": None}, "modelo_coincide": True}}


class TransporteArnes:
    def __init__(self, modo, registro, sha_base, base):
        spec = importlib.util.spec_from_file_location("arnes_api_llm", str(ARNES))
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.modo, self.registro, self.sha_base, self.base = modo, registro, sha_base, base

    def llama(self, k, mensajes, config_k):
        A = self.mod.Arnes(str(config_k), str(self.registro), modo=self.modo,
                           sha256_config_esperado=L.sha256_fichero(config_k))
        return A.llama(mensajes=mensajes)


def configs_por_llamada(base, corrida):
    """Una configuración por llamada: la base + decodificacion.seed = SEMILLA_LLAMADAS + k (mismos ajustes, §9.4)."""
    c = json.loads(Path(base).read_text(encoding="utf-8"))
    out = []
    for k in range(1, N_LLAMADAS + 1):
        ck = json.loads(json.dumps(c))
        ck.setdefault("decodificacion", {})
        if c.get("_llm_semilla", True):            # Bedrock: _llm_semilla false (no consta que acepte «seed») [H]
            ck["decodificacion"] = dict(ck["decodificacion"] or {}, seed=SEMILLA_LLAMADAS + k)
            ck["_llm_llamada"] = "C2/C3 llamada %d; copia de %s (sha %s) con seed %d" % (
                k, base, L.sha256_fichero(base), SEMILLA_LLAMADAS + k)
        else:
            ck["_llm_llamada"] = "C2/C3 llamada %d; copia de %s (sha %s) sin semilla: las 5 peticiones son idénticas" % (
                k, base, L.sha256_fichero(base))
        f = Path(corrida) / "config" / ("config_llamada_%d.json" % k)
        escribe_json(f, ck)
        out.append(f)
    return out


PLANTILLA_BEDROCK = AQUI / "config" / "config_bedrock_PLANTILLA.json"
RX_REGION_AWS = r"[a-z]{2}(-gov)?-[a-z]+-\d"
RX_PROHIBIDO = r"claude|anthropic|codex"        # el mismo R15 del arnés: nunca Claude (Renxi)


def config_bedrock(a):
    """Proveedor por defecto (Adrián, 25-nov): Amazon Bedrock. El id del modelo es OBLIGATORIO y no tiene valor por
    defecto (no está comprobado cuál es). Escribe una configuración del arnés completa; no llama a nada."""
    import re
    if not (a.modelo and a.modelo.strip()):
        sys.exit("config-bedrock: --modelo es obligatorio (id exacto del modelo en Bedrock; no hay valor por defecto)")
    if re.search(RX_PROHIBIDO, a.modelo, re.I):
        sys.exit("config-bedrock: «%s» casa con claude|anthropic|codex (R15 del arnés; «nunca Claude», Renxi)" % a.modelo)
    if not re.fullmatch(RX_REGION_AWS, a.region or ""):
        sys.exit("config-bedrock: --region tiene que ser una región de AWS (p. ej. eu-west-2): %r" % a.region)
    out = Path(a.salida)
    veta(out)
    if out.exists():
        sys.exit("%s ya existe: una configuración no se sobrescribe (se ancla por su sha256)" % out)
    c = json.loads(PLANTILLA_BEDROCK.read_text(encoding="utf-8"))
    c["modelo"] = a.modelo.strip()
    c["url"] = c["_url_plantilla"].format(region=a.region)
    if a.limite_tokens:
        c["limite_tokens"] = a.limite_tokens
    c["_hecho"] = {"cuando": ahora(), "plantilla_sha256": L.sha256_fichero(PLANTILLA_BEDROCK), "region": a.region}
    sha = escribe_json(out, c)
    print(json.dumps({"config": str(out), "sha256": sha, "modelo": c["modelo"], "url": c["url"]}, ensure_ascii=False))


def llama(a):
    veta(a.prep, a.salida, a.respuestas, a.config)
    prep, corr = Path(a.prep), Path(a.salida)
    man = json.loads((prep / "manifiesto.json").read_text())
    if man["cond"] != a.cond:
        sys.exit("la preparación es de %s, no de %s" % (man["cond"], a.cond))
    if a.modo == "real" and man.get("vistas_sinteticas"):
        sys.exit("modo real: esta preparación se hizo con vistas SINTÉTICAS (%s): no se llama" % ENV_SINTETICAS)
    if L.sha256_fichero(prep / "mensajes.json") != man["ficheros"]["mensajes.json"]:
        sys.exit("mensajes.json no casa con el manifiesto")
    if corr.exists():
        sys.exit("%s ya existe: una corrida no se reanuda ni se sobrescribe" % corr)
    otras = [p for p in corr.parent.glob("*") if p.is_dir() and (p / "corrida.json").exists() and
             json.loads((p / "corrida.json").read_text()).get("en_curso")]
    if otras:
        sys.exit("hay otra corrida en curso (%s): C2 y C3 van en sesiones separadas, de una en una" % otras[0])
    mensajes = json.loads((prep / "mensajes.json").read_text())
    # 26-nov 22:25: las puertas del modo real se miran ANTES de crear la carpeta (antes quedaba vacía y la orden,
    # repetida con la autorización buena, se negaba por «ya existe»). Las mismas comprobaciones siguen abajo.
    if a.modo != "seco" and not a.config:
        sys.exit("--config obligatorio en modo %s" % a.modo)
    if a.modo == "real" and not (a.autorizacion and Path(a.autorizacion).exists()):
        sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el modelo)")
    if a.modo == "real" and a.sha256_config != L.sha256_fichero(a.config):
        sys.exit("modo real: --sha256-config no casa con la configuración (ancla PH-23)")
    base_env = os.environ.get(ENV_SEMILLA_C3)                    # regla A de C3 (27-nov): semilla base nueva, sólo C3
    if base_env and a.cond != "C3":
        sys.exit("%s sólo vale para C3 (la escalera nueva del recorte); C2 no cambia" % ENV_SEMILLA_C3)
    if a.modo != "seco":
        base_cfg = json.loads(Path(a.config).read_text(encoding="utf-8")).get("_llm_semilla_base")
        if base_env and base_cfg != int(base_env):
            sys.exit("%s=%s y la configuración declara _llm_semilla_base %r: tienen que coincidir"
                     % (ENV_SEMILLA_C3, base_env, base_cfg))
        if base_cfg is not None and not base_env:
            sys.exit("la configuración declara _llm_semilla_base %r: lánzala con %s=%r" % (base_cfg, ENV_SEMILLA_C3, base_cfg))
    corr.mkdir(parents=True)
    info = {"cond": a.cond, "modo": a.modo, "inicio": ahora(), "en_curso": True, "pid": os.getpid(),
            "python": platform.python_version(), "prep_manifiesto_sha256": L.sha256_fichero(prep / "manifiesto.json"),
            "mensajes_sha256": man["ficheros"]["mensajes.json"], "n_llamadas": N_LLAMADAS,
            "semillas": [SEMILLA_LLAMADAS + k for k in range(1, N_LLAMADAS + 1)],
            "separacion_razonamiento": {"version": VERSION_SEPARACION, "respuesta": "llamada_k.txt (lo único que lee "
                                        "la validación)", "razonamiento": "razonamiento/ (íntegro; no lo lee el programa)"}}
    if base_env:
        info["semilla_base_C3"] = {"variable": ENV_SEMILLA_C3, "valor": int(base_env),
                                   "regla": "regla A de C3, 27-nov-2026 (recorte al mapa): llamadas nuevas"}
    if a.modo == "seco":
        T, cfgs = TransporteSeco(a.respuestas), [None] * N_LLAMADAS
        info["respuestas_sinteticas"] = os.path.abspath(a.respuestas)
    else:
        if not a.config:
            sys.exit("--config obligatorio en modo %s" % a.modo)
        if a.modo == "real":
            if not (a.autorizacion and Path(a.autorizacion).exists()):
                sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el modelo)")
            if a.sha256_config != L.sha256_fichero(a.config):
                sys.exit("modo real: --sha256-config no casa con la configuración (ancla PH-23)")
            info["autorizacion"] = {"ruta": os.path.abspath(a.autorizacion), "sha256": L.sha256_fichero(a.autorizacion)}
        info["config_base"] = {"ruta": os.path.abspath(a.config), "sha256": L.sha256_fichero(a.config)}
        cfgs = configs_por_llamada(a.config, corr)
        info["configs_por_llamada"] = {f.name: L.sha256_fichero(f) for f in cfgs}
        info["semillas"] = [json.loads(f.read_text()).get("decodificacion", {}).get("seed") for f in cfgs]
        T = TransporteArnes(a.modo, corr / ("transporte_%s.jsonl" % a.cond), a.sha256_config, a.config)
    escribe_json(corr / "corrida.json", info)
    llamadas = []
    for k in range(1, N_LLAMADAS + 1):
        t0 = ahora()
        try:
            r = T.llama(k, mensajes, cfgs[k - 1])
        except Exception as e:                                  # la configuración o el transporte se niegan
            r = {"estado": "ERROR_ARNES", "texto": None, "derivado": {}, "error": "%s: %s" % (type(e).__name__, e)}
        t1 = ahora()
        # Razonamiento aparte ANTES de que nadie lea la respuesta (cambio del 26-nov 21:55): llamada_k.txt lleva sólo
        # la respuesta final; el razonamiento, íntegro, en razonamiento/. Sólo con estado OK (un error no es salida).
        sep = separa_razonamiento(r.get("texto"), r.get("cuerpo")) if r.get("estado") == "OK" else \
            {"respuesta": r.get("texto"), "razonamiento": [], "estado": "NO_APLICA", "forma": None, "motivo": None}
        separacion = guarda_separacion(corr, k, sep, r.get("texto"))
        respuesta = sep["respuesta"]
        d = r.get("derivado") or {}
        reg = {"k": k, "inicio": t0, "fin": t1, "estado": r.get("estado"), "id_llamada": r.get("id_llamada"),
               "intentos": r.get("intentos"), "modelo_devuelto": d.get("modelo_devuelto"),
               "modelo_coincide": d.get("modelo_coincide"), "finish_reason": d.get("finish_reason"),
               "uso": d.get("uso"), "huella_sistema": d.get("huella_sistema"), "error": r.get("error"),
               "texto_sha256": L.sha256_bytes(respuesta.encode()) if respuesta is not None else None,
               "separacion": separacion}
        escribe_json(corr / ("llamada_%d.json" % k), reg)
        llamadas.append(reg)
        print(json.dumps({"k": k, "estado": reg["estado"], "finish_reason": reg["finish_reason"],
                          "separacion": separacion["estado"], "forma": separacion["forma"]}))
    info.update(en_curso=False, fin=ahora(), estados=[x["estado"] for x in llamadas])
    escribe_json(corr / "corrida.json", info)


# ------------------------------------------------------------------ validación (§9.5, §11.6)
def contexto_c2(prep):
    entrada = L.lee_jsonl(prep / "entrada.jsonl")
    caja = json.loads((prep / "caja_probada.json").read_text())
    return {"caja": caja, "relleno": L.Relleno(entrada, caja), "ids": [r["id"] for r in entrada], "entrada": entrada}


def ccm_de(prep):
    man = json.loads((prep / "manifiesto.json").read_text())
    ccm = L.carga_ccm(man["ccm"]["ruta"])
    if ccm["sha256"] != man["ccm"]["sha256"]:
        sys.exit("el mapa cambió desde la preparación")
    return ccm


def valida_uno(cond, texto, ctx):
    try:
        obj, via = L.parsea(texto)
        det = L.valida_c2(obj, ctx) if cond == "C2" else L.valida_c3(obj, ctx)
        det = {k: v for k, v in det.items() if not k.startswith("celdas_")}
        return {"codigo": "OK", "motivo": None, "via": via, "detalle": det}, obj
    except L.Rechazo as e:
        return {"codigo": e.codigo, "motivo": e.motivo, "via": None, "detalle": None}, None


def valida(a):
    prep, corr = Path(a.prep), Path(a.corrida)
    ctx = contexto_c2(prep) if a.cond == "C2" else ccm_de(prep)
    res = []
    for k in range(1, N_LLAMADAS + 1):
        f = corr / ("llamada_%d.txt" % k)
        if not f.exists():
            res.append({"k": k, "codigo": "SIN_SALIDA", "motivo": "la llamada no devolvió texto"})
            continue
        v, _ = valida_uno(a.cond, f.read_text(encoding="utf-8"), ctx)
        res.append(dict(k=k, texto_sha256=L.sha256_fichero(f), **v))
    out = {"cond": a.cond, "hecho": ahora(), "llm_comun_sha256": L.sha256_fichero(AQUI / "llm_comun.py"),
           "validas": [r["k"] for r in res if r["codigo"] == "OK"], "resultados": res}
    escribe_json(corr / "validacion.json", out)
    impreso = {"validas": out["validas"], "codigos": [r["codigo"] for r in res]}
    if a.cond == "C3":                     # regla A (27-nov): motivos del validador y recorte, sin nada de la respuesta
        impreso["motivos"] = [r.get("motivo") for r in res]
        impreso["recorte"] = [(r.get("detalle") or {}).get("recorte") for r in res]
    print(json.dumps(impreso, ensure_ascii=False))


# ------------------------------------------------------------------ consenso (§9.4)
def validas_de(cond, prep, corr, ctx):
    v = json.loads((corr / "validacion.json").read_text())
    objs = {}
    for r in v["resultados"]:
        if r["codigo"] == "OK":
            f = corr / ("llamada_%d.txt" % r["k"])
            if L.sha256_fichero(f) != r["texto_sha256"]:
                sys.exit("llamada_%d.txt cambió tras validar" % r["k"])
            objs[r["k"]] = L.parsea(f.read_text(encoding="utf-8"))[0]
    return objs


def jaccard(a, b):
    return round(len(a & b) / len(a | b), 4) if (a | b) else None


def consenso_c2(prep, corr, pol):
    """Decisiones de la política congelada `pol` (L.ConsensoC2: la MISMA que carga el runtime) sobre D3 y la densa."""
    ctx = contexto_c2(prep)
    man = json.loads((prep / "manifiesto.json").read_text())
    vd3 = man["vista_D3"]
    if L.sha256_fichero(vd3["ruta"]) != vd3["sha256"]:
        sys.exit("la vista de D3 cambió desde la preparación")
    d3, _ = lee_vista(vd3["ruta"], uso="validacion_C2")
    rej = L.Rejilla()
    estados_densa = [(c, ctx["relleno"].completa(rej.estado(c))) for c in rej.celdas()]
    res, acept = {}, {}
    for nombre, estados, clave in (("D3", [(r["id"], {v: r[v] for v in L.VARS_C2}) for r in d3], "id"),
                                   ("densa", estados_densa, "celda")):
        filas, n_acc, por_k = [], 0, {k: set() for k in pol.P}
        for ident, s in estados:
            cs = pol.decide(s)
            for k, a in cs["por_llamada"].items():
                if a == "cross":
                    por_k[k].add(ident if nombre == "D3" else tuple(ident))
            n_acc += cs["acepta"]
            filas.append({clave: ident, "votos_acepta": cs["votos_acepta"], "votos_abort": cs["votos_abort"],
                          "accion": cs["accion"], "objetivo": cs["objetivo"], "por_llamada": cs["por_llamada"]})
        f = corr / ("decisiones_%s.jsonl" % nombre)
        sha = escribe(f, "".join(json.dumps(x) + "\n" for x in filas))
        ks = sorted(por_k, key=int)
        res[nombre] = {"estados": len(filas), "aceptados_consenso": n_acc, "fichero": f.name, "sha256": sha,
                       "aceptados_por_llamada": {str(k): len(por_k[k]) for k in ks},
                       "jaccard_por_pares": {"%s-%s" % (x, y): jaccard(por_k[x], por_k[y])
                                             for i, x in enumerate(ks) for y in ks[i + 1:]}}
        acept[nombre] = por_k
    return res


def consenso_c3(prep, corr, objs, k_min):
    """Celdas de consenso con L.ConsensoC3 (la MISMA clase que carga el runtime) y comprobaciones contra el mapa."""
    ccm = ccm_de(prep)
    rej = ccm["rejilla_obj"]
    try:
        pol = L.ConsensoC3(objs, rej, k_min)
    except L.SinConsenso as e:
        return {"estado": "SIN_CONSENSO", "motivo": str(e)}
    ks = sorted(pol.mascaras, key=int)
    diag = {"jaccard_region": {"%s-%s" % (x, y): jaccard(pol.mascaras[x][0], pol.mascaras[y][0])
                               for i, x in enumerate(ks) for y in ks[i + 1:]},
            "celdas_region_por_llamada": {k: len(pol.mascaras[k][0]) for k in ks}}
    sha = escribe_json(corr / "politica_consenso_C3.json", pol.a_json())
    sel, Rc = ccm["celdas_seleccionadas"], pol.region
    chk = {"conexa": len(L.componentes(Rc, rej)) == 1, "dentro_de_seleccionados": Rc <= sel,
           "alcanzable": None if ccm["alcanzable"] is None else Rc <= ccm["alcanzable"],
           "holgura": None if ccm["holgura_ok"] is None else Rc <= ccm["holgura_ok"]}
    return dict(diag, estado="OK", n_region=len(Rc), n_robusta=len(pol.robusta), n_acepta=len(pol.acepta),
                n_aborta=len(pol.aborta), componentes_antes=pol.componentes_antes, nota=pol.nota,
                comprobaciones=chk, politica="politica_consenso_C3.json", sha256=sha)


def consenso(a):
    prep, corr = Path(a.prep), Path(a.corrida)
    k_min = L.K_CONSENSO
    ctx = contexto_c2(prep) if a.cond == "C2" else ccm_de(prep)
    objs = validas_de(a.cond, prep, corr, ctx)
    if a.cond == "C2":
        try:
            pol = L.ConsensoC2(objs, json.loads((prep / "caja_probada.json").read_text()), k_min)
        except L.SinConsenso as e:
            res = {"estado": "SIN_CONSENSO", "motivo": str(e)}
        else:
            res = dict(estado="OK", rejillas=consenso_c2(prep, corr, pol))
            res["politica"] = "politica_consenso_C2.json"
            res["sha256"] = escribe_json(corr / "politica_consenso_C2.json", pol.a_json())
    else:
        res = consenso_c3(prep, corr, objs, k_min)
    res.update(cond=a.cond, hecho=ahora(), validas=sorted(objs), k_min=k_min, n=N_LLAMADAS)
    escribe_json(corr / "consenso.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "rejillas"}, ensure_ascii=False))
    if a.cond == "C2" and res["estado"] == "OK":
        print(json.dumps({g: {"estados": r["estados"], "aceptados": r["aceptados_consenso"]}
                          for g, r in res["rejillas"].items()}))


# ------------------------------------------------------------------ registro de controles (§22)
def controles(a):
    prep, corr = Path(a.prep), Path(a.corrida)
    man = json.loads((prep / "manifiesto.json").read_text())
    info = json.loads((corr / "corrida.json").read_text())
    ll = [json.loads((corr / ("llamada_%d.json" % k)).read_text()) for k in range(1, N_LLAMADAS + 1)]
    cfg = None
    if info.get("config_base"):
        cfg = json.loads(Path(info["config_base"]["ruta"]).read_text())
    val = json.loads((corr / "validacion.json").read_text()) if (corr / "validacion.json").exists() else None
    con = json.loads((corr / "consenso.json").read_text()) if (corr / "consenso.json").exists() else None
    esquema = AQUI / "esquemas" / ("%s_politica.schema.json" % a.cond.lower())
    generados = {p.name: L.sha256_fichero(p) for p in sorted(corr.glob("politica_consenso_*.json"))}
    generados.update({p.name: L.sha256_fichero(p) for p in sorted(corr.glob("llamada_*.txt"))})
    reg = {
        "cond": a.cond, "modo": info["modo"], "hecho": ahora(),
        "provider_and_model_name": {"proveedor": (cfg or {}).get("_proveedor"), "url": (cfg or {}).get("url"),
                                    "modelo_configurado": (cfg or {}).get("modelo"),
                                    "modelos_devueltos": sorted({str(x["modelo_devuelto"]) for x in ll})},
        "model_version": {"propiedades_esperadas": (cfg or {}).get("propiedades_esperadas"),
                          "huellas_sistema": sorted({str(x.get("huella_sistema")) for x in ll})},
        "execution_date": {"inicio": info.get("inicio"), "fin": info.get("fin"),
                           "por_llamada": [[x["inicio"], x["fin"]] for x in ll]},
        "system_and_user_prompts": {"sistema.txt": man["ficheros"]["sistema.txt"], "usuario.txt": man["ficheros"]["usuario.txt"],
                                    "mensajes.json": man["ficheros"]["mensajes.json"], "plantillas": man["plantillas_sha256"]},
        "temperature_and_sampling": {"decodificacion_base": (cfg or {}).get("decodificacion"), "semillas": info.get("semillas"),
                                     "configs_por_llamada": info.get("configs_por_llamada")},
        "token_limits": {"limite_tokens": (cfg or {}).get("limite_tokens"), "campo": (cfg or {}).get("campo_limite_tokens"),
                         "uso_por_llamada": [x.get("uso") for x in ll],
                         "finish_reason": [x.get("finish_reason") for x in ll]},
        "data_order": ({"entrada_publicada.json": man["ficheros"].get("entrada_publicada.json"),
                        "vista_D2A_sha256": man["vista_D2A"]["sha256"]} if a.cond == "C2"
                       else {"ccm_sha256": man["ccm"]["sha256"], "tabla_fronteras": man.get("tabla_fronteras")}),
        "number_of_calls": {"previstas": N_LLAMADAS, "hechas": len(ll), "estados": [x["estado"] for x in ll]},
        "reasoning_separation": {"version": (info.get("separacion_razonamiento") or {}).get("version"),
                                 "por_llamada": [[x["k"], (x.get("separacion") or {}).get("estado"),
                                                  (x.get("separacion") or {}).get("forma")] for x in ll]},
        "output_schema": {"fichero": esquema.name, "sha256": L.sha256_fichero(esquema) if esquema.exists() else None,
                          "normativo": "llm_comun.valida_%s (sha %s)" % (a.cond.lower(), L.sha256_fichero(AQUI / "llm_comun.py"))},
        "validation_procedure": {"codigos": L.CODIGOS_C2 if a.cond == "C2" else L.CODIGOS_C3,
                                 "resultado": None if val is None else [[r["k"], r["codigo"]] for r in val["resultados"]]},
        "invalid_output_handling": L.DEFECTOS["salidas_invalidas"],
        "consensus_procedure": {"regla": L.DEFECTOS["consenso_k_de_n"], "no_cruzar": L.DEFECTOS["consenso_no_cruzar"],
                                "objetivo": L.DEFECTOS["consenso_objetivo"],
                                "semantica_ejecutada": {"version": L.VERSION_SEMANTICA,
                                                        "regla": L.REGLA_C2 if a.cond == "C2" else L.REGLA_C3},
                                "resultado": None if con is None else con.get("estado")},
        "generated_policy_files": generados,
        "sesiones": {"una_peticion_sin_estado_por_llamada": True, "proceso_pid": info.get("pid"),
                     "carpeta_de_corrida_propia": str(corr), "registro_transporte": "transporte_%s.jsonl" % a.cond
                     if info["modo"] != "seco" else None,
                     "nota": "C2 y C3 se corren en procesos y carpetas distintos; llama() se niega con otra corrida en curso"},
        "autorizacion": info.get("autorizacion"),
        "defectos_declarados": man["defectos"],
    }
    sha = escribe_json(corr / "controles_22.json", reg)
    print(json.dumps({"controles_22.json": sha}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="orden", required=True)
    p = sp.add_parser("prepara-c2"); p.add_argument("--vista", required=True); p.add_argument("--validacion", required=True)
    p.add_argument("--salida", required=True); p.add_argument("--contexto", type=int, default=131072)
    p.add_argument("--salida-max", type=int, default=65536)
    p = sp.add_parser("prepara-c3"); p.add_argument("--ccm", required=True); p.add_argument("--salida", required=True)
    p = sp.add_parser("config-bedrock", help="configuración del arnés para Amazon Bedrock (proveedor por defecto)")
    p.add_argument("--modelo", required=True, help="id exacto del modelo en Bedrock (obligatorio, sin valor por defecto)")
    p.add_argument("--region", required=True); p.add_argument("--salida", required=True)
    p.add_argument("--limite-tokens", type=int)
    p = sp.add_parser("llama")
    for x in ("--cond", "--prep", "--salida"):
        p.add_argument(x, required=True)
    p.add_argument("--modo", choices=("seco", "prueba", "real"), required=True)
    p.add_argument("--respuestas"); p.add_argument("--config"); p.add_argument("--sha256-config"); p.add_argument("--autorizacion")
    for n in ("valida", "consenso", "controles"):
        p = sp.add_parser(n)
        for x in ("--cond", "--prep", "--corrida"):
            p.add_argument(x, required=True)
    a = ap.parse_args()
    if getattr(a, "cond", None) not in (None, "C2", "C3"):
        sys.exit("--cond C2 o C3")
    {"prepara-c2": prepara_c2, "prepara-c3": prepara_c3, "config-bedrock": config_bedrock, "llama": llama, "valida": valida, "consenso": consenso,
     "controles": controles}[a.orden](a)


if __name__ == "__main__":
    main()
