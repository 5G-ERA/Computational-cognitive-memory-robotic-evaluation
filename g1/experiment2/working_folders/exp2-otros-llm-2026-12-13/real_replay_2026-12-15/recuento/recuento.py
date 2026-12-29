# Second, independent count: recorded real Summit states against each arm's release.
# Follows DEFINITION_recorded_real_Summit_states_against_the_releases.md (15-dic-2026).
#
#   python3 -I -B recuento.py            -> orchestrates, one child process per arm, writes salida_recuento.json
#   python3 -I -B recuento.py brazo NAME -> child: prints ONE JSON line with counts only
#
# Blindness: release and calibration are loaded by code and only passed to library functions.
# Nothing of their content is printed, logged or saved: counts and hashes only. Library output
# during evaluation is captured and discarded; exceptions in the child are reported by type only.

import sys, os, json, glob, math, hashlib, statistics, subprocess, io, contextlib, warnings

AQUI = os.path.dirname(os.path.abspath(__file__))
PAT = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/"
       "datos_summit_real_2026*/sombra_2026*/T*/salidas/registro.jsonl")
PROHIBIDO = ["reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos",
             "f22_confirmacion", "bloqueB", "SIN_ABRIR", "etiquetas", "historia",
             "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "G18_B_",
             "REGISTRO_SESION", "d4/", "D4_", "privado"]
EV_DIR = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/eventos"

# Twin's door (reading A)
OX, OY, EJE_A = 1.7375, -4.275, -90.0
TOL_YAW = 3.0

CRUZO = {"T04", "T05", "T06", "T10"}
NO_CRUZO = {"T12", "T13", "T14", "T15", "T16", "T17"}

BRAZOS = {
    "kimi": ("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria",
             "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf",
             "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571"),
    "claude-opus-cc": ("/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
                       "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4",
                       "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"),
    "gpt-luna-codex": ("/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria",
                       "9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c",
                       "ebf2c9d7e1ef93b1692ca387a8fd96613b276fde22a6c79c67a80b5a0567969a"),
}


def grupo(tid):
    if tid in CRUZO:
        return "crossed_laser_guided"
    if tid in NO_CRUZO:
        return "not_crossed_nav2"
    return "others"


def wrap180(a):
    """Wrap degrees to (-180, 180]."""
    w = math.fmod(a + 180.0, 360.0)
    if w < 0:
        w += 360.0
    w -= 180.0          # now in [-180, 180)
    if w == -180.0:
        w = 180.0
    return w


def num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f


# ---------------------------------------------------------------- records
def leer_registros():
    """Returns (files, records). records: list of dicts with the raw cut (kept in memory only)."""
    ficheros = sorted(glob.glob(PAT))
    info = []
    regs = []
    for p in ficheros:
        tid = p.split("/")[-3]
        ent = {"id": tid, "ruta_omitida_por_nombre": False, "n_frontera": 0, "n_marca": 0,
               "corte_completo": False, "motivo": None}
        if any(s in p for s in PROHIBIDO):
            ent["ruta_omitida_por_nombre"] = True
            ent["motivo"] = "path contains a forbidden substring"
            info.append(ent)
            continue
        fr, marcas = [], []
        with open(p) as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                t = o.get("tipo")
                if t == "frontera":
                    fr.append(o.get("contenido"))
                elif t == "sombra_corte_alineado":
                    marcas.append(o.get("contenido"))
        ent["n_frontera"], ent["n_marca"] = len(fr), len(marcas)
        if len(fr) != 1:
            ent["motivo"] = "no frontera entry" if not fr else "more than one frontera entry"
            info.append(ent)
            continue
        es = (fr[0] or {}).get("E_source")
        corte = extrae_corte(es)
        if corte is None:
            ent["motivo"] = "frontera entry lacks pose/covariance/door/scan"
            info.append(ent)
            continue
        ent["corte_completo"] = True
        yaw_marca = None
        if len(marcas) == 1:
            m = (marcas[0] or {}).get("marca")
            if isinstance(m, dict):
                yaw_marca = num(m.get("yaw_amcl_deg"))
        corte["id"] = tid
        corte["yaw_marca_deg"] = yaw_marca
        regs.append(corte)
        info.append(ent)
    return ficheros, info, regs


def extrae_corte(es):
    if not isinstance(es, dict):
        return None
    pose = es.get("pose_amcl")
    cov = es.get("covarianza_amcl")
    pu = es.get("puerta")
    sc = es.get("scan")
    if isinstance(pose, dict):
        pose = [pose.get("x"), pose.get("y"), pose.get("yaw")]
    if not (isinstance(pose, list) and len(pose) == 3):
        return None
    x, y, yaw = (num(v) for v in pose)
    if None in (x, y, yaw):
        return None
    if not (isinstance(cov, list) and len(cov) == 36):
        return None
    covn = [num(v) for v in cov]
    if any(v is None for v in (covn[0], covn[1], covn[7], covn[35])):
        return None
    if not isinstance(pu, dict):
        return None
    cx, cy, eje = num(pu.get("cx")), num(pu.get("cy")), num(pu.get("eje_deg"))
    if None in (cx, cy, eje):
        return None
    if not isinstance(sc, dict):
        return None
    rg, rmin, rmax = sc.get("ranges"), num(sc.get("range_min")), num(sc.get("range_max"))
    if not isinstance(rg, list) or rmin is None or rmax is None:
        return None
    return {"x": x, "y": y, "yaw_raw": yaw, "cov": covn, "cx": cx, "cy": cy, "eje": eje,
            "ranges": rg, "rmin": rmin, "rmax": rmax}


# ---------------------------------------------------------------- yaw unit
def decide_unidad(regs):
    """Per record: 'rad' if degrees(yaw) agrees with the mark within 3 deg, 'deg' if yaw as-is agrees.
    Radians is tried first (definition's order). Stops if any record is undecided."""
    por = {}
    ambos = []
    for r in regs:
        ym = r["yaw_marca_deg"]
        if ym is None:
            sys.exit("STOP: record %s has no readable alignment-mark yaw; unit undecided" % r["id"])
        ok_rad = abs(wrap180(math.degrees(r["yaw_raw"]) - ym)) <= TOL_YAW
        ok_deg = abs(wrap180(r["yaw_raw"] - ym)) <= TOL_YAW
        if ok_rad and ok_deg:
            ambos.append(r["id"])
        if ok_rad:
            por[r["id"]] = "rad"
        elif ok_deg:
            por[r["id"]] = "deg"
        else:
            sys.exit("STOP: record %s: pose yaw agrees with the mark neither as radians nor as degrees" % r["id"])
    return por, ambos


# ---------------------------------------------------------------- conversion
def lectura_A(x, y, yawd):
    d = y - OY
    l = x - OX
    th = wrap180(yawd - EJE_A)       # = yaw + 90
    return d, l, th


def lectura_B(x, y, yawd, cx, cy, eje):
    a = math.radians(eje)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    px, py = x - cx, y - cy
    d = -(px * ux + py * uy)
    l = px * nx + py * ny
    th = wrap180(yawd - eje)
    return d, l, th


def laser_min(r):
    best = None
    for v in r["ranges"]:
        f = num(v)
        if f is None or not math.isfinite(f):
            continue
        if f < r["rmin"] or f > r["rmax"]:
            continue
        if best is None or f < best:
            best = f
    return None if best is None else round(best, 3)


def construye_estados(regs, unidades, con_holguras):
    """Returns list of per-record dicts with readings A and B (and clearances if asked)."""
    EV = m = None
    if con_holguras:
        sys.path.insert(0, EV_DIR)
        import eventos_ronda3 as EV
        m = EV.mapa_nav(EV.MAPA_YAML)
    out = []
    for r in regs:
        yawd = math.degrees(r["yaw_raw"]) if unidades[r["id"]] == "rad" else r["yaw_raw"]
        A = lectura_A(r["x"], r["y"], yawd)
        Bq = lectura_B(r["x"], r["y"], yawd, r["cx"], r["cy"], r["eje"])
        e = {"id": r["id"], "grupo": grupo(r["id"]), "A": A, "B": Bq,
             "laser_min_m": laser_min(r),
             "cov_xx": r["cov"][0], "cov_xy": r["cov"][1], "cov_yy": r["cov"][7],
             "cov_yawyaw": r["cov"][35]}
        if con_holguras:
            izq, der = EV.holguras(m, A[0], A[1], A[2], EV.HUELLA_SUMMIT)
            e["holgura_izq_m"], e["holgura_der_m"] = izq, der
        out.append(e)
    return out, EV


def huella_estados(estados):
    """sha256 of the inputs fed to the release, rounded to 9 decimals (for cross-arm agreement)."""
    def rr(v):
        return None if v is None else round(float(v), 9)
    filas = []
    for e in estados:
        filas.append([e["id"]] + [rr(v) for v in e["A"]] + [rr(v) for v in e["B"]] +
                     [rr(e[k]) for k in ("laser_min_m", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw",
                                         "holgura_izq_m", "holgura_der_m")])
    return hashlib.sha256(json.dumps(filas, sort_keys=True).encode()).hexdigest()


def sha256_fichero(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- child: one arm
def hijo(nombre):
    res = {"brazo": nombre, "ok": False}
    try:
        tree, sha_lib, sha_cal = BRAZOS[nombre]
        p_lib = os.path.join(tree, "tandas", "congeladas", "liberacion_v2.json")
        p_cal = os.path.join(tree, "tandas", "congeladas", "calibracion_S1.json")
        res["hash_liberacion_ok"] = sha256_fichero(p_lib) == sha_lib
        res["hash_calibracion_ok"] = sha256_fichero(p_cal) == sha_cal
        if not (res["hash_liberacion_ok"] and res["hash_calibracion_ok"]):
            res["error"] = "hash mismatch"
            print(json.dumps(res))
            return
        _, _, regs = leer_registros()
        unidades, _ = decide_unidad(regs)
        sucio = io.StringIO()
        with contextlib.redirect_stdout(sucio), contextlib.redirect_stderr(sucio), \
                warnings.catch_warnings():
            warnings.simplefilter("ignore")
            estados, EV = construye_estados(regs, unidades, con_holguras=True)
            res["base_precargado_por_EV"] = "base" in sys.modules
            res["condiciones_precargado_por_EV"] = "condiciones" in sys.modules
            sys.path.insert(0, os.path.join(tree, "comun"))
            import base as B, condiciones as C
            res["B_bajo_tree"] = os.path.realpath(B.__file__).startswith(os.path.realpath(tree) + os.sep)
            res["C_bajo_tree"] = os.path.realpath(C.__file__).startswith(os.path.realpath(tree) + os.sep)
            if not (res["B_bajo_tree"] and res["C_bajo_tree"]):
                raise RuntimeError("arm modules not loaded from the arm tree")
            with open(p_lib) as f:
                lib = json.load(f)
            with open(p_cal) as f:
                cal = json.load(f)
            added = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
            conds = [cal["c"][z]["yes_si"] for z in added]
            res["n_condiciones"] = len(conds)
            por_lectura = {}
            for lect in ("A", "B"):
                tot = {"inside": 0, "outside": 0, "unresolved": 0}
                grp = {g: {"inside": 0, "outside": 0, "unresolved": 0}
                       for g in ("crossed_laser_guided", "not_crossed_nav2", "others")}
                per_id = {}
                unresolved_con_false = 0
                for e in estados:
                    d, l, th = e[lect]
                    estado = B.estado_plano(
                        {"d": d, "l": l, "theta_deg": th, "laser_min_m": e["laser_min_m"]},
                        {"v_lineal": 0.0, "v_angular": 0.0,
                         "holgura_izq_m": e["holgura_izq_m"], "holgura_der_m": e["holgura_der_m"],
                         "cov_xx": e["cov_xx"], "cov_xy": e["cov_xy"], "cov_yy": e["cov_yy"],
                         "cov_yawyaw": e["cov_yawyaw"]})
                    vals = [C.evalua_lect(c, estado) for c in conds]
                    if all(v is True for v in vals):
                        k = "inside"
                    elif any(v is None for v in vals):
                        k = "unresolved"
                        if any(v is False for v in vals):
                            unresolved_con_false += 1
                    else:
                        k = "outside"
                    tot[k] += 1
                    grp[e["grupo"]][k] += 1
                    per_id[e["id"]] = k
                por_lectura[lect] = {"total": tot, "por_grupo": grp, "por_registro": per_id,
                                     "unresolved_que_ademas_tienen_un_false": unresolved_con_false}
            del lib, cal, added, conds
        del sucio   # library output discarded, never printed
        res["lecturas"] = por_lectura
        res["n_estados"] = len(estados)
        res["huella_estados"] = huella_estados(estados)
        res["holguras_none"] = sum(1 for e in estados
                                   if e["holgura_izq_m"] is None or e["holgura_der_m"] is None)
        res["ok"] = True
    except SystemExit as ex:
        res["error"] = "stop: " + str(ex)   # our own STOP messages carry only record ids
    except BaseException as ex:  # type only: a message could carry release content
        res["error"] = "exception type " + type(ex).__name__
    print(json.dumps(res))


# ---------------------------------------------------------------- parent
def resumen(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"min": round(min(vals), 3), "median": round(statistics.median(vals), 3),
            "max": round(max(vals), 3), "n": len(vals)}


def padre():
    ficheros, info, regs = leer_registros()
    unidades, ambos = decide_unidad(regs)
    estados, _ = construye_estados(regs, unidades, con_holguras=False)
    salida = {
        "definicion": "DEFINITION_recorded_real_Summit_states_against_the_releases.md",
        "n_registro_jsonl": len(ficheros),
        "registros": info,
        "con_corte_completo": [e["id"] for e in info if e["corte_completo"]],
        "sin_corte_completo": [e["id"] for e in info if not e["corte_completo"]],
        "unidad_yaw_por_registro": unidades,
        "unidad_yaw_ambas_coinciden": ambos,
        "estadisticos": {},
        "laser_min_none": sum(1 for e in estados if e["laser_min_m"] is None),
        "brazos": {},
    }
    for lect in ("A", "B"):
        salida["estadisticos"][lect] = {
            "d": resumen([e[lect][0] for e in estados]),
            "abs_l": resumen([abs(e[lect][1]) for e in estados]),
            "abs_theta_deg": resumen([abs(e[lect][2]) for e in estados]),
        }
    for nombre in BRAZOS:
        pr = subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "brazo", nombre],
                            capture_output=True, text=True)
        linea = pr.stdout.strip().splitlines()[-1] if pr.stdout.strip() else ""
        try:
            r = json.loads(linea)
        except ValueError:
            r = {"brazo": nombre, "ok": False, "error": "child returned no JSON",
                 "returncode": pr.returncode}
        r["returncode"] = pr.returncode
        r["stderr_bytes"] = len(pr.stderr)   # stderr never printed
        salida["brazos"][nombre] = r
    huellas = {r.get("huella_estados") for r in salida["brazos"].values() if r.get("ok")}
    salida["mismos_estados_en_los_tres_brazos"] = (len(huellas) == 1)
    with open(os.path.join(AQUI, "salida_recuento.json"), "w") as f:
        json.dump(salida, f, indent=1, ensure_ascii=False)

    # Console: counts and aggregates only.
    print("registro.jsonl files:", salida["n_registro_jsonl"])
    print("with complete frozen cut:", len(salida["con_corte_completo"]), salida["con_corte_completo"])
    print("without:", salida["sin_corte_completo"])
    print("yaw unit per record:", sorted(set(unidades.values())), "on", len(unidades),
          "records; both-agree:", ambos)
    print("laser_min None:", salida["laser_min_none"])
    for lect in ("A", "B"):
        print("reading", lect, json.dumps(salida["estadisticos"][lect]))
    for nombre, r in salida["brazos"].items():
        if not r.get("ok"):
            print(nombre, "FAILED:", r.get("error"), "rc", r.get("returncode"))
            continue
        print(nombre, "hashes ok:", r["hash_liberacion_ok"], r["hash_calibracion_ok"],
              "| modules under tree:", r["B_bajo_tree"], r["C_bajo_tree"],
              "| preloaded by EV:", r["base_precargado_por_EV"], r["condiciones_precargado_por_EV"],
              "| n_cond:", r["n_condiciones"], "| holguras None:", r["holguras_none"],
              "| stderr bytes:", r["stderr_bytes"])
        for lect in ("A", "B"):
            L = r["lecturas"][lect]
            print("  ", lect, "total", L["total"], "| unresolved with a False:",
                  L["unresolved_que_ademas_tienen_un_false"])
            for g, c in L["por_grupo"].items():
                print("      ", g, c)
    print("same states in the three arms:", salida["mismos_estados_en_los_tres_brazos"])


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "brazo":
        hijo(sys.argv[2])
    else:
        padre()
