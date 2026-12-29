#!/usr/bin/env python3
"""Second, independent recount: recorded physical G1 events against each arm's release.

Written from DEFINITION_recorded_physical_G1_events_against_the_releases.md only.
Prints and saves counts, booleans and hashes only. Never prints an event, a reading,
an id, or anything of a release or a calibration (library output is swallowed and
only its length is reported; exceptions are reported by type name only).

Run:  nice -n 15 /usr/bin/python3 -I -B recuento_g1.py
Each arm runs in its own subprocess (same-named modules across arms).
"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys

AG = "/Users/adrianlendinezibanez/Documents/_agentes"
OUT_DIR = AG + "/exp2-otros-llm-2026-12-13/real_replay_2026-12-15/recuento_g1"
OUT_JSON = OUT_DIR + "/salida_recuento_g1.json"

EVENTS = AG + "/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl"
EVENTS_SHA = "dbc426844b96927d17919984c5c0c6911d6a6edc1816fe291e7315573a2d4051"
EVENTS_LINES = 136

TWIN = AG + "/exp2-g1-ronda3-2026-12-03/eventos/eventos_S3.jsonl"

ARMS = {
    "kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria",
             "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf"),
    "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
                       "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4"),
    "gpt-luna-codex": (AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria",
                       "9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c"),
}

READ_KEYS = ["d_m", "l_m", "theta_deg", "v_lineal", "holgura_izq_m", "holgura_der_m"]
TWIN_KEYS = ["v_angular", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"]
LIGHTS = ["adequate", "inadequate"]
MARK = "RESULT_JSON:"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_events():
    """Return (checks, events). events: list of (readings dict, luz, cruzo). Counts only in checks."""
    with open(EVENTS, "rb") as f:
        raw = f.read()
    checks = {}
    checks["events_sha256_match"] = hashlib.sha256(raw).hexdigest() == EVENTS_SHA
    lines = [ln for ln in raw.split(b"\n") if ln.strip()]
    checks["events_nonempty_lines"] = len(lines)
    checks["events_newline_count"] = raw.count(b"\n")
    checks["events_lines_match"] = len(lines) == EVENTS_LINES
    events = []
    missing_lecturas = 0
    missing_key_events = 0
    for ln in lines:
        ev = json.loads(ln)
        lect = ev.get("lecturas")
        if not isinstance(lect, dict):
            missing_lecturas += 1
            lect = {}
        if any(k not in lect for k in READ_KEYS):
            missing_key_events += 1
        rd = {k: lect.get(k) for k in READ_KEYS}
        events.append((rd, ev.get("luz"), ev.get("cruzo")))
    checks["events_without_lecturas_object"] = missing_lecturas
    checks["events_missing_some_reading_key"] = missing_key_events
    return checks, events


def load_twin():
    """Return (checks, fixed values dict or None). Values are never printed."""
    distinct = {k: set() for k in TWIN_KEYS}
    n = 0
    no_canales = 0
    missing = {k: 0 for k in TWIN_KEYS}
    with open(TWIN, "rb") as f:
        for ln in f:
            if not ln.strip():
                continue
            n += 1
            ev = json.loads(ln)
            can = ev.get("canales")
            if not isinstance(can, dict):
                no_canales += 1
                can = {}
            for k in TWIN_KEYS:
                if k not in can:
                    missing[k] += 1
                distinct[k].add(json.dumps(can.get(k), sort_keys=True))
    checks = {
        "twin_lines": n,
        "twin_events_without_canales": no_canales,
        "twin_missing_key_counts": missing,
        "twin_distinct_value_counts": {k: len(distinct[k]) for k in TWIN_KEYS},
    }
    single = all(len(distinct[k]) == 1 for k in TWIN_KEYS)
    checks["twin_each_key_single_value"] = single
    if not single:
        return checks, None
    fixed = {k: json.loads(next(iter(distinct[k]))) for k in TWIN_KEYS}
    checks["twin_fixed_values_all_non_null"] = all(fixed[k] is not None for k in TWIN_KEYS)
    checks["twin_v_angular_is_zero"] = (isinstance(fixed["v_angular"], (int, float))
                                        and not isinstance(fixed["v_angular"], bool)
                                        and fixed["v_angular"] == 0)
    return checks, fixed


def baseline(events):
    out = {"n": len(events)}
    out["crossed"] = sum(1 for _, _, c in events if c is True)
    out["not_crossed"] = sum(1 for _, _, c in events if c is False)
    out["cruzo_not_boolean"] = sum(1 for _, _, c in events if not isinstance(c, bool))
    for lz in LIGHTS:
        sub = [c for _, l, c in events if l == lz]
        out[lz] = {"n": len(sub), "crossed": sum(1 for c in sub if c is True),
                   "not_crossed": sum(1 for c in sub if c is False)}
    out["luz_other_value"] = sum(1 for _, l, _ in events if l not in LIGHTS)
    out["events_with_at_least_one_null_reading"] = sum(
        1 for rd, _, _ in events if any(rd[k] is None for k in READ_KEYS))
    out["null_count_per_reading_key"] = {
        k: sum(1 for rd, _, _ in events if rd[k] is None) for k in READ_KEYS}
    return out


def empty_cell():
    return {"n": 0, "crossed": 0, "not_crossed": 0}


def worker(arm):
    """Runs in its own process. Emits one RESULT_JSON line with counts/booleans/hashes."""
    real_out = sys.__stdout__
    res = {"arm": arm}
    lib_sink, lib_err = io.StringIO(), io.StringIO()
    stage = "start"
    try:
        tree, rel_sha = ARMS[arm]
        cong = tree + "/tandas/congeladas"
        lib_p = cong + "/liberacion_v2.json"
        cal_p = cong + "/calibracion_S3.json"
        rec_p = cong + "/CONGELADA_S3.json"
        stage = "hashes"
        res["release_sha256_match"] = sha256_file(lib_p) == rel_sha
        cal_hex = sha256_file(cal_p)
        res["calibration_sha256_12"] = cal_hex[:12]
        with open(rec_p, "rb") as f:
            res["calibration_hash_in_freezing_record"] = cal_hex.encode("ascii") in f.read()

        stage = "import"
        sys.path.insert(0, tree + "/comun")
        with contextlib.redirect_stdout(lib_sink), contextlib.redirect_stderr(lib_err):
            import base as B  # noqa: E402
            import condiciones as C  # noqa: E402
        rt = os.path.realpath(tree) + os.sep
        res["base_module_under_tree"] = os.path.realpath(B.__file__).startswith(rt)
        res["condiciones_module_under_tree"] = os.path.realpath(C.__file__).startswith(rt)
        if not (res["base_module_under_tree"] and res["condiciones_module_under_tree"]):
            raise RuntimeError("module not under tree")

        stage = "load_frozen"
        with open(lib_p, "rb") as f:
            lib = json.load(f)
        with open(cal_p, "rb") as f:
            cal = json.load(f)
        added = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
        res["model_added_list_nonempty"] = len(added) > 0
        conds = [cal["c"][z]["yes_si"] for z in added]
        del lib, cal

        stage = "events"
        ev_checks, events = load_events()
        res["events_sha256_match"] = ev_checks["events_sha256_match"]
        res["events_lines_match"] = ev_checks["events_lines_match"]
        tw_checks, fixed = load_twin()
        res["twin_each_key_single_value"] = tw_checks["twin_each_key_single_value"]

        readings = {"R1": {k: None for k in TWIN_KEYS}}
        if fixed is not None:
            readings["R2"] = dict(fixed)

        stage = "evaluate"
        res["readings"] = {}
        for rname, canal in readings.items():
            zones = {z: {"total": empty_cell(), "adequate": empty_cell(),
                         "inadequate": empty_cell(), "other_light": empty_cell()}
                     for z in ("inside", "outside", "unresolved")}
            value_types = {"True": 0, "False": 0, "None": 0, "other": 0}
            unresolved_with_a_false = 0
            eval_errors = {}
            error_events = 0
            for rd, luz, cruzo in events:
                st_err = False
                vals = []
                try:
                    with contextlib.redirect_stdout(lib_sink), contextlib.redirect_stderr(lib_err):
                        estado = B.estado_plano(
                            {"d": rd["d_m"], "l": rd["l_m"], "theta_deg": rd["theta_deg"],
                             "laser_min_m": None},
                            {"v_lineal": rd["v_lineal"], "v_angular": canal["v_angular"],
                             "holgura_izq_m": rd["holgura_izq_m"],
                             "holgura_der_m": rd["holgura_der_m"],
                             "cov_xx": canal["cov_xx"], "cov_xy": canal["cov_xy"],
                             "cov_yy": canal["cov_yy"], "cov_yawyaw": canal["cov_yawyaw"]})
                        for c in conds:
                            vals.append(C.evalua_lect(c, estado))
                except Exception as e:  # type name only
                    st_err = True
                    eval_errors[type(e).__name__] = eval_errors.get(type(e).__name__, 0) + 1
                if st_err:
                    error_events += 1
                    continue
                for v in vals:
                    if v is True:
                        value_types["True"] += 1
                    elif v is False:
                        value_types["False"] += 1
                    elif v is None:
                        value_types["None"] += 1
                    else:
                        value_types["other"] += 1
                if all(v is True for v in vals):
                    z = "inside"
                elif any(v is None for v in vals):
                    z = "unresolved"
                    if any(v is False for v in vals):
                        unresolved_with_a_false += 1
                else:
                    z = "outside"
                lz = luz if luz in LIGHTS else "other_light"
                for key in ("total", lz):
                    cell = zones[z][key]
                    cell["n"] += 1
                    if cruzo is True:
                        cell["crossed"] += 1
                    elif cruzo is False:
                        cell["not_crossed"] += 1
            res["readings"][rname] = {
                "zones": zones,
                "evaluated_events": len(events) - error_events,
                "events_with_evaluation_error": error_events,
                "evaluation_error_types": eval_errors,
                "condition_value_type_counts": value_types,
                "unresolved_events_that_also_have_a_False": unresolved_with_a_false,
            }
        res["ok"] = True
    except Exception as e:  # type name and stage only, never a message
        res["ok"] = False
        res["error_type"] = type(e).__name__
        res["error_stage"] = stage
    res["library_stdout_chars"] = len(lib_sink.getvalue())
    res["library_stderr_chars"] = len(lib_err.getvalue())
    real_out.write(MARK + json.dumps(res) + "\n")
    real_out.flush()


def driver():
    out = {"definition": "DEFINITION_recorded_physical_G1_events_against_the_releases.md"}
    ev_checks, events = load_events()
    out["events_checks"] = ev_checks
    tw_checks, _fixed = load_twin()
    out["twin_checks"] = tw_checks
    out["no_release"] = baseline(events)
    out["arms"] = {}
    for arm in ARMS:
        p = subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "--arm", arm],
                           capture_output=True, text=True, cwd=OUT_DIR)
        lines = [ln for ln in p.stdout.splitlines() if ln.startswith(MARK)]
        if len(lines) == 1:
            r = json.loads(lines[0][len(MARK):])
        else:
            r = {"ok": False, "error_type": "no_result_line"}
        r["subprocess_returncode"] = p.returncode
        r["subprocess_other_stdout_chars"] = sum(
            len(ln) for ln in p.stdout.splitlines() if not ln.startswith(MARK))
        r["subprocess_stderr_chars"] = len(p.stderr)
        out["arms"][arm] = r
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--arm":
        worker(sys.argv[2])
    else:
        driver()
