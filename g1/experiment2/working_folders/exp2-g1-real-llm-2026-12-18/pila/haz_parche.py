#!/usr/bin/python3
"""Escribe el PARCHE de la pila del G1 para «parar en el punto alineado y esperar la decisión» e «ir a un objetivo»
· 18-dic-2026 · BORRADOR: no se aplica en gpuedge, no se ha probado ni en el robot ni en el gemelo.

Parte de src/g1_goto.py del commit d880bab (copia en d880bab/, sha256 cf0e3051…, la misma huella que tiene hoy gpuedge) y
hace dos cosas, las dos con sustituciones EXACTAS y contadas (si una no casa las veces dichas, para):
  1. aplica, sin cambiarlo, el parche de la espera de decisión del 30-nov (b_lazo/parche_decision.diff, sha256 99fdc82b…:
     G1_DOOR_DECIDE, estado.json / decision.json / acuse.json), el que pide la planta congelada
     g1/planta_g1_gemelo.PlantaG1ParadaPropia con su CanalCarpeta;
  2. le añade lo que falta para el robot real con el modelo en línea (ver AMPLIACION en la cabecera del parche):
     a) estado.json con la MUESTRA del tic congelado (lo que lee la puerta del 17-dic); b) latido.json mientras espera;
     c) G1_DOOR_TARGET="x,y,yaw": ir a ese punto y a ese rumbo antes de la parada;
     d–k) lo que pidió la revisión en contra del 18-dic (ver la cabecera del parche): arranque que se niega (espera no finita,
     rutina de puerta apagada, objetivo con cintas), SIGHUP/SIGTERM, freno por el plano del vano, id obligatorio, tiempo antes
     que «cross», acuse al cortar en la espera, y ENG-DEC como parada comandada para META2.
Todo cuelga de G1_DOOR_DECIDE: sin esa variable ninguna rama nueva se ejecuta. Además el fichero parcheado NO sustituye
al de la pila: se despliega aparte (src_decide/g1_goto.py), y src/g1_goto.py queda byte a byte como está.

    /usr/bin/python3 -I -B haz_parche.py        → parcheada/src/g1_goto.py · parche_g1_real_llm.diff · SHA256_PARCHE.txt
"""
import hashlib
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
ORIGEN = AQUI / "d880bab" / "src" / "g1_goto.py"
ORIGEN_SHA = "cf0e3051ce28cad6fb226743118cfd1d9e8399af6143eb2d6807e7dbd198389e"
PARCHE_30NOV = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/b_lazo/parche_decision.diff")
PARCHE_30NOV_SHA = "99fdc82bd241ac59df0882a1482ae297d898d547e823a1812161b205cf691ebf"
TRAS_30NOV_SHA = "68bb43a930923908986f8eaefb8e9b759276eed2e6f45c582aced76be85d2692"
DESTINO = AQUI / "parcheada" / "src" / "g1_goto.py"

CABECERA = '''# --- AMPLIACION PARA EL G1 REAL CON EL MODELO EN LINEA (18-dic-2026). BORRADOR: SIN PROBAR EN ROBOT NI EN GEMELO. --------
# Todo cuelga de G1_DOOR_DECIDE; sin ella no cambia nada.
#   a) estado.json se escribe en el PRIMER tic de la espera (no en el del congelado), para que lleve tambien "muestra":
#      la ultima muestra grabada con t <= t del door_frozen (la del tic congelado), que es la que lee la puerta del 17-dic
#      (spd, clearL_m, clearR_m, luma, illum_b). Lleva ademas "arm" (la etiqueta) y "objetivo". Esquema g1_door_decide/v2.
#   b) mientras espera, <carpeta>/latido.json cada G1_DOOR_DECIDE_LATIDO s (1.0): la pose de AHORA y lo esperado, para
#      releer la pose antes de ejecutar la decision y para saber que la pila sigue viva.
#   c) G1_DOOR_TARGET="x,y,yaw" (mapa del G1; grados): hasta la decision, la rutina va a ESE punto y se alinea a ESE rumbo
#      (por el mapa: la camara no manda) en vez de a su punto previo y a su eje. Llega con G1_DOOR_TARGET_TOL (por defecto
#      la de la pila, DOOR_ENG_TOL) y la tolerancia de rumbo de siempre. Tras un "cross" la rutina cruza como siempre (su
#      eje, su centrado). Un objetivo al otro lado del plano del vano, o a mas de 1.8 m de su centro, no se ejecuta: fin
#      de la travesia (aborted_door_decision, origen "objetivo").
DOOR_DECIDE_LATIDO = float(os.environ.get("G1_DOOR_DECIDE_LATIDO", "1.0")) if DOOR_DECIDE else 1.0
DOOR_TARGET = None
if os.environ.get("G1_DOOR_TARGET", "").strip():
    if not DOOR_DECIDE:
        raise SystemExit("G1_DOOR_TARGET exige G1_DOOR_DECIDE: sin espera de decision no hay objetivo")
    try:
        DOOR_TARGET = tuple(float(_v) for _v in os.environ["G1_DOOR_TARGET"].split(","))
        if len(DOOR_TARGET) != 3 or not all(math.isfinite(_v) for _v in DOOR_TARGET):
            raise ValueError
    except Exception:
        raise SystemExit("G1_DOOR_TARGET debe ser x,y,yaw (tres numeros), no %r" % os.environ.get("G1_DOOR_TARGET"))
DOOR_TARGET_TOL = float(os.environ.get("G1_DOOR_TARGET_TOL", str(DOOR_ENG_TOL))) if DOOR_TARGET else DOOR_ENG_TOL
# --- TRAS LA REVISION EN CONTRA DEL 18-dic. Todo bajo G1_DOOR_DECIDE; sin ella nada de esto se ejecuta. SIN PROBAR. ------
#   d) G1_DOOR_DECIDE_MAX y G1_DOOR_DECIDE_LATIDO: numeros finitos > 0, o no arranca (con nan o inf la espera no acababa).
#   e) G1_DOOR_DECIDE exige la rutina de puerta (G1_DOOR_ENGAGE=1): sin ella no hay parada ni pregunta.
#   f) G1_DOOR_TARGET con G1_DOOR_HOLD_REF=cintas no arranca: el carril y el rumbo de las cintas pisan el objetivo. Cual de
#      los dos manda no se elige aqui: lo deciden las personas.
#   g) SIGHUP y SIGTERM (un corte de ssh, un kill) se tratan como un Ctrl+C: STOP, registro y acuse.
#   h) sin un "cross" obedecido el robot no cambia de lado del plano del vano: STOP y fin (origen "plano"). Mismo radio
#      (1.4 m) y misma cuenta que el evento pasivo door_crossed_geom de la pila. Frena DESPUES de pasar el plano, no antes.
#   i) decision.json sin "id", o con otro, no se obedece; y el tiempo agotado se mira ANTES que el "cross".
#   j) una travesia cortada en plena espera deja acuse.json (abort, origen "interrumpida").
#   k) la fase de la espera (ENG-DEC) cuenta como parada comandada para el puente META2, como las demas paradas de la rutina.
if DOOR_DECIDE:
    for _n, _v in (("G1_DOOR_DECIDE_MAX", DOOR_DECIDE_MAX), ("G1_DOOR_DECIDE_LATIDO", DOOR_DECIDE_LATIDO)):
        if not (math.isfinite(_v) and _v > 0):
            raise SystemExit("%s debe ser un numero finito > 0, no %r" % (_n, os.environ.get(_n)))
    if not DOOR_ENGAGE:
        raise SystemExit("G1_DOOR_DECIDE exige la rutina de puerta (G1_DOOR_ENGAGE=1): sin ella no hay parada ni decision")
    if DOOR_TARGET is not None and DOOR_HOLD_REF == "tape":
        raise SystemExit("G1_DOOR_TARGET con G1_DOOR_HOLD_REF=cintas no se ejecuta: el carril y el rumbo de las cintas "
                         "pisan el objetivo. Lo deciden las personas")
    import signal as _signal

    def _decide_senal(signum, frame):
        if signum == _signal.SIGHUP:                 # la terminal ya no esta: que un print no rompa la limpieza
            try:
                sys.stdout = sys.stderr = open(os.devnull, "w")
            except Exception:
                pass
        raise KeyboardInterrupt("senal %d" % signum)
    try:
        _signal.signal(_signal.SIGHUP, _decide_senal)
        _signal.signal(_signal.SIGTERM, _decide_senal)
    except ValueError:                               # el modulo no se cargo en el hilo principal: no se pueden instalar
        print("  [AVISO] G1_DOOR_DECIDE: SIGHUP/SIGTERM sin manejar (el modulo no se cargo en el hilo principal)")
'''

MUESTRA = '''


def _decide_muestra(samples, t_ev):
    """G1_DOOR_DECIDE: la ultima muestra grabada con t <= t del door_frozen (la del tic congelado). La MISMA regla que el
    lector de la puerta del 17-dic (gate/puerta_g1_brazo.corte_congelado). None si no hay ninguna."""
    if t_ev is None:
        return None
    for _s in reversed(samples or []):
        if _s.get("t") is not None and _s["t"] <= t_ev + 1e-9:
            return dict(_s)
    return None
'''

ESPERA = '''                    if not eng.get("dec_escrito") and not eng.get("dec_err"):   # primer tic de la espera: estado.json, ya con la muestra congelada
                        try:
                            _dc = eng["dec_ctx"]
                            _decide_escribe("estado.json", _decide_estado(
                                eng["dec_id"], *_dc, muestra=_decide_muestra(rd.rec["samples"], _dc[-1].get("t")),
                                objetivo=DOOR_TARGET, arm=rd.rec.get("arm")))
                            eng["dec_escrito"] = True
                        except Exception as _e_dec:
                            eng["dec_err"] = repr(_e_dec)
                    if eng.get("dec_escrito") and now - eng.get("dec_lat", 0.0) >= DOOR_DECIDE_LATIDO:
                        eng["dec_lat"] = now
                        try:
                            _decide_escribe("latido.json", {"id": eng.get("dec_id"), "t_pared": now, "t": round(now - t0, 2),
                                                            "espera_s": round(now - eng["dec_t0"], 2), "max_s": DOOR_DECIDE_MAX,
                                                            "pose": {"x": x, "y": y, "yaw": yaw}})
                        except Exception:
                            pass
'''

OBJETIVO = '''                            _tgt_on = DOOR_TARGET is not None and eng.get("dec") in (None, "espera")   # G1_DOOR_TARGET: solo hasta la decision
                            if _tgt_on:
                                exp = (DOOR_TARGET[0], DOOR_TARGET[1]); head = DOOR_TARGET[2]
                                _tgs = (DOOR_TARGET[0] - DOOR_CX) * ux + (DOOR_TARGET[1] - DOOR_CY) * uy
                                if not eng.get("tgt_bad") and (_tgs * srob <= 0 or math.hypot(DOOR_TARGET[0] - DOOR_CX, DOOR_TARGET[1] - DOOR_CY) > 1.8):
                                    eng["tgt_bad"] = "objetivo al otro lado del plano del vano o a mas de 1.8 m de su centro"
'''

# (texto que hay tras el parche del 30-nov, texto que queda, veces que tiene que aparecer)
L_HEAD = "                            head = DOOR_AXIS if sgn > 0 else ((DOOR_AXIS + 360) % 360 - 180)           # rumbo de cruce\n"
L_ESP = "                    dhist = []; stk_hist = []; rt_col_ts = []; best_d_t = now; esc_done = True   # ni atasco, ni retirada, ni agresivo, ni escape\n"
L_EXIGE = ('if DOOR_DECIDE and DOOR_HOLD_S <= 0:\n    raise SystemExit("G1_DOOR_DECIDE exige G1_DOOR_HOLD_S > 0: sin parada no hay '
           'door_frozen ni donde esperar la decision")\n')
L_LEE = '    if not isinstance(d, dict) or d.get("id") not in (None, ident):\n'
L_TIEMPO = ('                    elif now - eng["dec_t0"] > DOOR_DECIDE_MAX:\n'
            '                        _dfin = ("tiempo", "sin decision en %.0f s" % DOOR_DECIDE_MAX)\n')
L_CROSS = '                    elif _dd is not None and _dd[0] == "cross":\n'
L_HOLD = '                                             "DOOR-AL", "DOOR-WT", "DOOR-CTR", "DWA-T", "SEEK-T"))\n'
L_FINALLY = '        g.ROBOT_R = locals().get("ROBOT_R0", g.ROBOT_R)    # restaura la holgura normal del DWA\n'
PLANO = '''                if _dfin is None and eng.get("dec") != "cross":   # sin "cross" obedecido no se cambia de lado del plano del vano
                    if math.hypot(x - DOOR_CX, y - DOOR_CY) < 1.4:       # el radio y la cuenta de door_crossed_geom
                        _pl = 1 if ((x - DOOR_CX) * math.cos(math.radians(DOOR_AXIS))
                                    + (y - DOOR_CY) * math.sin(math.radians(DOOR_AXIS))) > 0 else -1
                        if eng.get("dec_lado") is not None and _pl != eng["dec_lado"]:
                            _dfin = ("plano", "cambio de lado del plano del vano sin decision de cruzar")
                        eng["dec_lado"] = _pl
                    else:
                        eng["dec_lado"] = None
'''
CORTADA = '''        if DOOR_DECIDE and eng.get("dec") == "espera":   # cortada en plena espera (Ctrl+C, SIGHUP, SIGTERM, ventana): que quede dicho
            _decide_acusa(eng.get("dec_id"), "abort", "interrumpida", "la travesia se corto mientras esperaba la decision",
                          round(time.time() - eng["dec_t0"], 2) if eng.get("dec_t0") else None)
'''
L_FIN_ESTADO = '            "pose_cov": pose_cov, "max_s": DOOR_DECIDE_MAX, "evento": evento}\n'
CAMBIOS = [
    (L_EXIGE, L_EXIGE + CABECERA, 1),
    ("def _decide_estado(ident, t_pared, t_run, x, y, yaw, sentido, label, wx, wy, run, ncol, pose_cov, evento):\n",
     "def _decide_estado(ident, t_pared, t_run, x, y, yaw, sentido, label, wx, wy, run, ncol, pose_cov, evento,\n"
     "                   muestra=None, objetivo=None, arm=None):\n", 1),
    ('    return {"esquema": "g1_door_decide/v1", "id": ident,', '    return {"esquema": "g1_door_decide/v2", "id": ident,', 1),
    (L_FIN_ESTADO,
     '            "pose_cov": pose_cov, "max_s": DOOR_DECIDE_MAX, "evento": evento,\n'
     '            "muestra": muestra, "objetivo": (list(objetivo) if objetivo else None), "arm": arm}\n' + MUESTRA, 1),
    (L_ESP, L_ESP + ESPERA, 1),
    ('                if _dfin is not None:\n',
     '                if _dfin is None and eng.get("dec") is None and eng.get("tgt_bad"):   # G1_DOOR_TARGET que no se puede ejecutar\n'
     '                    _dfin = ("objetivo", eng["tgt_bad"])\n' + PLANO +
     '                if _dfin is not None:\n', 1),
    (L_HEAD, L_HEAD + OBJETIVO, 1),
    ('                                    if not (DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "map" and eng["state"] in ("ALIGN", "HOLD")):\n',
     '                                    if not _tgt_on and not (DOOR_HOLD_S > 0 and DOOR_HOLD_REF == "map" and eng["state"] in ("ALIGN", "HOLD")):\n', 1),
    ("                                elif de <= DOOR_ENG_TOL:\n",
     "                                elif de <= (DOOR_TARGET_TOL if _tgt_on else DOOR_ENG_TOL):\n", 1),
    ('                                                for _dn in ("decision.json", "acuse.json"):          # lo de otra parada no vale\n',
     '                                                for _dn in ("decision.json", "acuse.json", "estado.json", "latido.json"):   # lo de otra parada no vale\n', 1),
    ('                                                _decide_escribe("estado.json", _decide_estado(\n'
     '                                                    eng["dec_id"], now, now - t0, x, y, yaw, "AB" if sgn > 0 else "BA", label, wx, wy,\n',
     '                                                eng.update(dec_escrito=False, dec_lat=0.0, dec_ctx=(   # estado.json se escribe en el primer tic de la espera\n'
     '                                                    now, now - t0, x, y, yaw, "AB" if sgn > 0 else "BA", label, wx, wy,\n', 1),
    # --- tras la revision en contra del 18-dic
    (L_LEE, '    if not isinstance(d, dict) or ident is None or d.get("id") != ident:   # sin id, o con otro: no es para ESTA parada\n', 1),
    (L_TIEMPO, '', 1),                                # el tiempo se mira ANTES que el "cross" (la linea vuelve justo debajo)
    (L_CROSS, L_TIEMPO + L_CROSS, 1),
    (L_HOLD, '                                             "DOOR-AL", "DOOR-WT", "DOOR-CTR", "DWA-T", "SEEK-T",\n'
             '                                             "ENG-DEC"))   # G1_DOOR_DECIDE: la espera de la decision es una parada comandada\n', 1),
    (L_FINALLY, L_FINALLY + CORTADA, 1),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    o = ORIGEN.read_bytes()
    if sha(o) != ORIGEN_SHA:
        sys.exit("PARA: d880bab/src/g1_goto.py no tiene la huella del commit (%s…)" % ORIGEN_SHA[:12])
    if sha(PARCHE_30NOV.read_bytes()) != PARCHE_30NOV_SHA:
        sys.exit("PARA: parche_decision.diff no es el del 30-nov")
    tmp = AQUI / "parcheada" / "_tmp"
    (tmp / "src").mkdir(parents=True, exist_ok=True)
    (tmp / "src" / "g1_goto.py").write_bytes(o)
    r = subprocess.run(["patch", "-p1", "-s", "-i", str(PARCHE_30NOV)], cwd=str(tmp), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("PARA: el parche del 30-nov no se aplica limpio sobre d880bab")
    b = (tmp / "src" / "g1_goto.py").read_bytes()
    if sha(b) != TRAS_30NOV_SHA:
        sys.exit("PARA: tras el parche del 30-nov la huella no es la apuntada")
    t = b.decode("utf-8")
    for viejo, nuevo, veces in CAMBIOS:
        if t.count(viejo) != veces:
            sys.exit("PARA: %r aparece %d veces y se esperaban %d" % (viejo.strip()[:70], t.count(viejo), veces))
        t = t.replace(viejo, nuevo)
    compile(t, "g1_goto.py (parcheado)", "exec")                       # sintaxis; no se ejecuta nada
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_bytes(t.encode("utf-8"))
    for f in (tmp / "src").glob("*"):
        f.unlink()
    (tmp / "src").rmdir(); tmp.rmdir()
    d = subprocess.run(["diff", "-u", "--label", "a/src/g1_goto.py", "--label", "b/src_decide/g1_goto.py", str(ORIGEN), str(DESTINO)],
                       capture_output=True, text=True)
    if d.returncode != 1:
        sys.exit("PARA: diff no dio diferencias (código %d)" % d.returncode)
    (AQUI / "parche_g1_real_llm.diff").write_text(d.stdout, encoding="utf-8")
    mas = sum(1 for l in d.stdout.splitlines() if l.startswith("+") and not l.startswith("+++"))
    menos = sum(1 for l in d.stdout.splitlines() if l.startswith("-") and not l.startswith("---"))
    filas = [("d880bab/src/g1_goto.py", ORIGEN_SHA), ("parche_decision.diff (30-nov, sin cambiar)", PARCHE_30NOV_SHA),
             ("parcheada/src/g1_goto.py", sha(DESTINO.read_bytes())),
             ("parche_g1_real_llm.diff", sha((AQUI / "parche_g1_real_llm.diff").read_bytes())),
             ("haz_parche.py", sha(Path(__file__).read_bytes()))]
    (AQUI / "SHA256_PARCHE.txt").write_text("".join("%s  %s\n" % (h, n) for n, h in filas), encoding="utf-8")
    for n, h in filas:
        print("%s  %s" % (h[:16], n))
    print("diff respecto a d880bab: +%d −%d líneas · %d sustituciones exactas sobre el parche del 30-nov" % (mas, menos, len(CAMBIOS)))


if __name__ == "__main__":
    main()
