#!/usr/bin/python3 -I
"""Constructor B · construye parche_decision.diff (30-nov-2026). Sin ROS, sin red. NO importa ni ejecuta la pila.

Lee fuentes_gpuedge/pila_parada/src/g1_goto.py (sólo lectura), inserta cuatro bloques en puntos que se buscan por su
TEXTO EXACTO (cada ancla tiene que aparecer una sola vez; si no, se para) y escribe el diff unificado contra el original.
No quita ni cambia ni un renglón del original: sólo añade.

    /usr/bin/python3 -I -B construye_parche.py
"""
import sys
sys.dont_write_bytecode = True
import difflib, hashlib, os

AQUI = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(AQUI)
ORIG = os.path.join(os.path.dirname(B), "fuentes_gpuedge", "pila_parada", "src", "g1_goto.py")
SHA_ORIG = "cf0e3051ce28cad6fb226743118cfd1d9e8399af6143eb2d6807e7dbd198389e"      # PROCEDENCIA.txt y huellas_fuentes.txt

# ---------------------------------------------------------------------------------------------- A · cabecera (módulo)
ANCLA_A = ('if DOOR_HOLD_REF not in ("cam", "map", "tape"):\n'
           '    raise SystemExit("G1_DOOR_HOLD_REF debe ser cam, map o cintas, no %r" % DOOR_HOLD_REF)\n')
BLOQUE_A = '''# --- ESPERA DE DECISION EN LA PARADA (G1_DOOR_DECIDE, 30-nov-2026). BORRADOR: apagada por defecto. -----------------------
# Hoy, al congelar (door_frozen), la pila cruza en el tic siguiente. Con G1_DOOR_DECIDE=<carpeta> y G1_DOOR_HOLD_S > 0:
#   1. al congelar escribe <carpeta>/estado.json de una vez (temporal + os.replace): la pose del tic congelado, el instante
#      y el evento door_frozen tal cual; antes borra un decision.json viejo;
#   2. se queda con orden CERO (fase ENG-DEC) y en cada tic mira <carpeta>/decision.json:
#        {"accion": "cross"}  -> cruza (la rutina sigue como siempre desde FROZEN);
#        {"accion": "abort"}  -> STOP y fin de la travesia: resultado aborted_door_decision, con el motivo escrito;
#      si el fichero trae "id", tiene que ser el de estado.json (una decision de otra parada no se obedece);
#   3. sin decision en G1_DOOR_DECIDE_MAX segundos (20) -> como abort (origen "tiempo");
#   4. si la rutina de puerta se rinde ANTES de la parada (GOTO bloqueado, ALIGN o HOLD sin conseguirlo), la travesia
#      acaba igual: sin decision no se cruza (hoy seguiria con la logica normal y podria cruzar sin pasar por la parada).
# Solo pregunta la PRIMERA parada de la travesia: tras un "cross" la rutina sigue sola, reenganches incluidos.
# Deja ademas <carpeta>/acuse.json con lo que hizo. Sin la variable no cambia nada: todo lo nuevo cuelga de `if DOOR_DECIDE`.
DOOR_DECIDE = os.environ.get("G1_DOOR_DECIDE", "").strip()
DOOR_DECIDE_MAX = float(os.environ.get("G1_DOOR_DECIDE_MAX", "20")) if DOOR_DECIDE else 20.0
if DOOR_DECIDE and DOOR_HOLD_S <= 0:
    raise SystemExit("G1_DOOR_DECIDE exige G1_DOOR_HOLD_S > 0: sin parada no hay door_frozen ni donde esperar la decision")
'''

# ---------------------------------------------------------------------------------------------- B · funciones de apoyo
ANCLA_B = 'def navigate_to(cdp, lg, wx, wy, label, vshare=None, lock=None, stop_event=None):\n'
BLOQUE_B = '''def _decide_escribe(nombre, obj):
    """G1_DOOR_DECIDE: escritura ATOMICA en la carpeta de decision (temporal en la misma carpeta + os.replace)."""
    tmp = os.path.join(DOOR_DECIDE, ".%s.%d.tmp" % (nombre, os.getpid()))
    with open(tmp, "w") as fh:
        json.dump(obj, fh)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, os.path.join(DOOR_DECIDE, nombre))


def _decide_estado(ident, t_pared, t_run, x, y, yaw, sentido, label, wx, wy, run, ncol, pose_cov, evento):
    """G1_DOOR_DECIDE: lo que queda escrito al congelar. La pose es la del tic congelado, SIN redondear; `evento` es el
    door_frozen tal cual se grabo. No lleva nada que dependa de quien decide."""
    return {"esquema": "g1_door_decide/v1", "id": ident, "t_pared": t_pared, "t": round(t_run, 2),
            "pose": {"x": x, "y": y, "yaw": yaw}, "sentido": sentido,
            "destino": {"label": label, "x": wx, "y": wy}, "run": run, "env": RUN_ENV, "ncol": ncol,
            "pose_cov": pose_cov, "max_s": DOOR_DECIDE_MAX, "evento": evento}


def _decide_lee(ident):
    """G1_DOOR_DECIDE: (accion, motivo) de decision.json, o None si aun no hay decision para ESTA parada."""
    try:
        with open(os.path.join(DOOR_DECIDE, "decision.json")) as fh:
            d = json.load(fh)
    except Exception:
        return None                                  # no existe todavia, o a medio escribir: se mira en el tic siguiente
    if not isinstance(d, dict) or d.get("id") not in (None, ident):
        return None                                  # no es una decision, o es la de otra parada
    a = str(d.get("accion", "")).strip().lower()
    if a in ("cross", "abort"):
        return a, str(d.get("motivo") or "")[:200]
    return "abort", "accion no reconocida en decision.json: %r" % (d.get("accion"),)


def _decide_acusa(ident, accion, origen, motivo, espera_s):
    """G1_DOOR_DECIDE: deja dicho lo que la pila hizo con la decision. Si no se puede escribir, no rompe nada."""
    try:
        _decide_escribe("acuse.json", {"id": ident, "accion": accion, "origen": origen, "motivo": motivo,
                                       "espera_s": espera_s, "t_pared": time.time()})
    except Exception:
        pass


'''

# ---------------------------------------------------------------------------------------------- C · la espera (cada tic)
ANCLA_C = '            # --- ESCAPE inicial (HANDOFF 8.8): si NACE encajonado (B con la nariz en el sofa), retrocede\n'
BLOQUE_C = '''            # --- ESPERA DE DECISION EN LA PARADA (G1_DOOR_DECIDE; ver cabecera). Va ANTES de escape, recuperacion,
            #     desatasco y plan: mientras espera, el robot esta parado A PROPOSITO y nada de eso debe moverlo.
            if DOOR_DECIDE:
                _dfin = None                               # (origen, motivo) si la travesia tiene que acabar aqui
                if eng.get("dec") == "espera":
                    dhist = []; stk_hist = []; rt_col_ts = []; best_d_t = now; esc_done = True   # ni atasco, ni retirada, ni agresivo, ni escape
                    _dd = None if eng.get("dec_err") else _decide_lee(eng.get("dec_id"))
                    _desp = round(now - eng["dec_t0"], 2)
                    if eng.get("dec_err"):
                        _dfin = ("escritura", "no se pudo escribir estado.json: %s" % eng["dec_err"])
                    elif _dd is not None and _dd[0] == "cross":
                        eng["dec"] = "cross"               # la rutina sigue como siempre: FROZEN -> CROSS, mas abajo
                        lg.write(f"DOOR-ENG decision CROSS t={now-t0:.0f}s espera={_desp:.1f}s id={eng.get('dec_id')}\\n")
                        rd.event("door_decision", now - t0, x, y, {"accion": "cross", "origen": "fichero", "motivo": _dd[1],
                                                                   "espera_s": _desp, "id": eng.get("dec_id")})
                        _decide_acusa(eng.get("dec_id"), "cross", "fichero", _dd[1], _desp)
                    elif _dd is not None:
                        _dfin = ("fichero", _dd[1] or "decision abort")
                    elif now - eng["dec_t0"] > DOOR_DECIDE_MAX:
                        _dfin = ("tiempo", "sin decision en %.0f s" % DOOR_DECIDE_MAX)
                    else:
                        cmd = (0, 0, 0, 0); ph = "ENG-DEC"   # orden cero; con cmd puesto, este tic ni planifica ni engancha
                elif eng.get("dec") is None and eng["state"] is None and "c0n" in eng and now < eng["cool"]:
                    _dfin = ("rutina", "la rutina de puerta se rindio antes de la parada: sin decision no se cruza")
                if _dfin is not None:
                    cdp.eval(g.STOP_JS); time.sleep(0.2); cdp.eval(g.STOP_JS)
                    _desp = round(now - eng["dec_t0"], 2) if eng.get("dec_t0") else None
                    print(f"\\n  >>> DECISION DE PUERTA: no se cruza ({_dfin[0]}): {_dfin[1]}. STOP y fin de la travesia.")
                    lg.write(f"DOOR-ENG decision ABORT ({_dfin[0]}) t={now-t0:.0f}s pos=({x:+.2f},{y:+.2f}) "
                             f"{_dfin[1]} {time.strftime('%Y-%m-%d %H:%M:%S')}\\n"); lg.flush()
                    rd.event("door_decision", now - t0, x, y, {"accion": "abort", "origen": _dfin[0], "motivo": _dfin[1],
                                                               "espera_s": _desp, "id": eng.get("dec_id")})
                    eng["dec"] = "abort"
                    _decide_acusa(eng.get("dec_id"), "abort", _dfin[0], _dfin[1], _desp)
                    rd.finish("aborted_door_decision",
                              {"time_s": round(now - t0, 2), "path_m": round(_path_len(trail), 2),
                               "collisions": ncol, "c0min": round(minc0, 2),
                               "door_decision": {"accion": "abort", "origen": _dfin[0], "motivo": _dfin[1], "espera_s": _desp},
                               **diag_summary()})
                    return False

'''

# ---------------------------------------------------------------------------------------------- D · al congelar
ANCLA_D = '                                        eng.update(state="FROZEN", fz=now, h0=None)\n'
BLOQUE_D = '''                                        if DOOR_DECIDE and eng.get("dec") is None:   # G1_DOOR_DECIDE: solo la PRIMERA parada pregunta
                                            eng.update(dec="espera", dec_t0=now, dec_err=None,
                                                       dec_id="%s#%d" % (os.path.basename(rd.fname)[:-5], len(rd.rec["events"])))
                                            try:
                                                os.makedirs(DOOR_DECIDE, exist_ok=True)
                                                for _dn in ("decision.json", "acuse.json"):          # lo de otra parada no vale
                                                    if os.path.exists(os.path.join(DOOR_DECIDE, _dn)):
                                                        os.remove(os.path.join(DOOR_DECIDE, _dn))
                                                _decide_escribe("estado.json", _decide_estado(
                                                    eng["dec_id"], now, now - t0, x, y, yaw, "AB" if sgn > 0 else "BA", label, wx, wy,
                                                    os.path.basename(rd.fname), ncol, (hh or {}).get("cov"),
                                                    dict(next(e for e in reversed(rd.rec["events"]) if e.get("kind") == "door_frozen"))))
                                            except Exception as _e_dec:
                                                eng["dec_err"] = repr(_e_dec)
'''


def inserta(t, ancla, bloque, donde):
    n = t.count(ancla)
    if n != 1:
        raise SystemExit("ancla %r: aparece %d veces (tiene que ser 1)" % (ancla[:60], n))
    i = t.index(ancla)
    return t[:i] + bloque + t[i:] if donde == "antes" else t[:i + len(ancla)] + bloque + t[i + len(ancla):]


def main():
    b = open(ORIG, "rb").read()
    h = hashlib.sha256(b).hexdigest()
    if h != SHA_ORIG:
        raise SystemExit("el original no es el de PROCEDENCIA.txt: %s" % h)
    orig = b.decode("utf-8")
    t = inserta(orig, ANCLA_A, BLOQUE_A, "despues")
    t = inserta(t, ANCLA_B, BLOQUE_B, "antes")
    t = inserta(t, ANCLA_C, BLOQUE_C, "antes")
    t = inserta(t, ANCLA_D, BLOQUE_D, "antes")
    a = orig.splitlines(keepends=True); n = t.splitlines(keepends=True)
    d = list(difflib.unified_diff(a, n, "a/src/g1_goto.py", "b/src/g1_goto.py", n=3))
    quita = [l for l in d if l.startswith("-") and not l.startswith("---")]
    pone = [l for l in d if l.startswith("+") and not l.startswith("+++")]
    if quita:
        raise SystemExit("el diff quita renglones: no debe")
    open(os.path.join(B, "parche_decision.diff"), "w", encoding="utf-8").write("".join(d))
    open(os.path.join(B, "salidas", "g1_goto_esperado.py"), "w", encoding="utf-8").write(t)
    print("original sha256 %s · %d renglones" % (h, len(a)))
    print("diff: %d trozos · +%d renglones · -%d renglones" % (sum(1 for l in d if l.startswith("@@")), len(pone), len(quita)))
    print("esperado sha256 %s · %d renglones" % (hashlib.sha256(t.encode("utf-8")).hexdigest(), len(n)))


if __name__ == "__main__":
    main()
