#!/usr/bin/env python3
"""La escalera de «si algo no sale» (O-5), tal como la fija arreglos/SI_ALGO_NO_SALE.md · 25-nov-2026.

Escrita antes de ver datos y antes de ninguna llamada a un modelo. La hoja manda; esto la ejecuta y deja rastro en
ESCALERA_<X>.json (hora de `date`, escalón, condición leída, ficheros con sha256, sha de este programa y de la hoja).

  escalera.py c25  --d2a VISTA_D2-A --d3 VISTA_D3 --salida DIR                       (E0 → E1 → fallido)
  escalera.py ccm  --escalera-c25 DIR_C25/ESCALERA_C25.json --c25 MOD.py --c25-congelado RUTA --vista-d2a V --vista-d3 V
                   (--holguras T | --geometria-analitica G) --contexto CTX --salida DIR  (r 2,795 → 1,96 → 1 → fallida)
  escalera.py llm  --cond C2|C3 --prep PREP --tanda1 CORR [CORR_rep ...] [--tanda2 CORR [CORR_rep ...]] --salida DIR
  escalera.py llm-tanda2 --cond C2|C3 --prep PREP --escalera DIR/ESCALERA_C2.json --salida CORR2 --modo seco|prueba|real
                   [--respuestas D | --config CFG [--sha256-config H --autorizacion F]]

`llm` no llama a ningún modelo: lee lo que dejó corre_llm.py (llama → valida → consenso) y dice qué toca. `llm-tanda2`
sí llama (en modo real): es corre_llm.llama con las semillas base+6…10, y se niega si la escalera no está en E1.
Nada de aquí lee D4, humo ni nada vetado.
"""
import argparse, hashlib, importlib, json, os, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
C25 = RAIZ / "c25"
CCM = RAIZ / "ccm"
LLM = RAIZ / "llm"
HOJA = RAIZ / "arreglos" / "SI_ALGO_NO_SALE.md"
PY_C25 = C25 / ".venv" / "bin" / "python"
PY_STD = "/usr/bin/python3"
VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb",
        "sin_abrir", "etiquetas", "historia", "referencia", "humo", "d4", "/datos/", "/vistas/")
HILOS = {v: "1" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
                          "NUMEXPR_NUM_THREADS")}

# --- C2.5 (hoja §3)
UMBRALES_E0 = [round(0.50 + 0.01 * i, 2) for i in range(50)]                 # 0,50 … 0,99 (los de construye_c25)
UMBRALES_E1 = UMBRALES_E0 + [round(0.991 + 0.001 * i, 3) for i in range(9)]  # + 0,991 … 0,999
ERRORES_FINALES_C25 = ("una sola clase", "Ningún candidato acepta")
# --- CCM (hoja §2)
R_ESCALERA = (1.959963984540054, 1.0)                                          # E1, E2 (E0 = el r del contexto)
# --- C2/C3 (hoja §1)
K_E1, N_E1 = 8, 10
REPETICIONES_TRANSPORTE = 2


class ErrorPrograma(Exception):
    """Un error de programa o de formato: NO sube la escalera (hoja §0.6)."""


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def veta(*rutas):
    for r in rutas:
        if r and any(v in str(Path(r).resolve()).lower() for v in VETO):
            sys.exit("escalera: ruta vetada (D4, reserva, humo, sellado…): %s" % r)


def escribe_json(ruta, obj):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return sha(ruta)


class Libro:
    """ESCALERA_<X>.json: un paso por escalón, el veredicto y lo vigente."""

    def __init__(self, condicion, salida, prueba=False):
        self.ruta = Path(salida) / ("ESCALERA_%s.json" % condicion.replace(".", ""))
        self.d = {"condicion": condicion, "hecho": hora(),
                  "hoja": {"ruta": str(HOJA), "sha256": sha(HOJA) if HOJA.exists() else None},
                  "escalera_py_sha256": sha(__file__), "prueba_sintetica": bool(prueba),
                  "pasos": [], "veredicto": None, "motivo": None, "vigente": None}

    def paso(self, **kw):
        kw.setdefault("hora", hora())
        self.d["pasos"].append(kw)

    def cierra(self, veredicto, motivo, vigente=None, **extra):
        self.d.update(veredicto=veredicto, motivo=motivo, vigente=vigente, cerrado=hora(), **extra)
        escribe_json(self.ruta, self.d)
        return self.d


# =============================================================================================== C2.5 (hoja §3)
def corre_construye(escalon, d2a, d3, salida, solo_familias=None):
    """construye_c25.py con su propio entorno; en E1 sólo cambian UMBRALES (ampliados) y el nombre de la regla."""
    umb = UMBRALES_E0 if escalon == "E0" else UMBRALES_E1
    args = ["construye_c25.py", "--d2a", str(d2a), "--d3", str(d3), "--salida", str(salida)]
    if solo_familias:
        args += ["--solo-familias", solo_familias]
    codigo = ("import sys; sys.path.insert(0, %r)\n"
              "import _hilos, numpy as np, construye_c25 as C\n"
              "assert hasattr(C, 'UMBRALES') and hasattr(C, 'REGLA'), 'construye_c25 cambió: revisar escalera.py'\n"
              "assert [round(float(x), 2) for x in C.UMBRALES] == %r, 'los umbrales de E0 ya no son los de la hoja'\n"
              "if %r == 'E1':\n"
              "    C.UMBRALES = np.array(%r); C.REGLA = C.REGLA + '·E1'\n"
              "sys.argv = %r\n"
              "C.main()\n") % (str(C25), UMBRALES_E0, escalon, umb, args)
    env = dict(os.environ, **HILOS)
    r = subprocess.run(["nice", "-n", "15", str(PY_C25), "-c", codigo], capture_output=True, text=True, cwd=str(C25), env=env)
    man = Path(salida) / "C25_CONGELADO.json"
    return {"rc": r.returncode, "stderr": r.stderr[-600:], "stdout": r.stdout[-600:],
            "manifiesto": json.loads(man.read_text()) if (r.returncode == 0 and man.exists()) else None}


def _marca_no_valido(dir_, motivo):
    escribe_json(Path(dir_) / "NO_VALIDO.json", {"hora": hora(), "motivo": motivo,
                                                 "hoja": "arreglos/SI_ALGO_NO_SALE.md §3",
                                                 "uso": "prueba de lo que se hizo; no se evalúa en D4 ni alimenta el mapa"})


def escalera_c25(d2a, d3, salida, solo_familias=None, corre=corre_construye):
    veta(d2a, d3, salida)
    salida = Path(salida)
    L = Libro("C2.5", salida, prueba=bool(solo_familias))
    L.d["entradas"] = {"d2a": {"ruta": str(Path(d2a).resolve()), "sha256": sha(d2a)},
                       "d3": {"ruta": str(Path(d3).resolve()), "sha256": sha(d3)}, "solo_familias": solo_familias}
    for esc in ("E0", "E1"):
        dir_ = salida / ("congelado_%s" % esc)
        if dir_.exists():
            raise ErrorPrograma("%s ya existe: una escalera no se reanuda; carpeta nueva" % dir_)
        r = corre(esc, d2a, d3, dir_, solo_familias)
        if r["rc"] != 0:
            if any(e in r["stderr"] for e in ERRORES_FINALES_C25):
                L.paso(escalon=esc, accion="construye_c25", resultado="salida directa al final", stderr=r["stderr"][-300:])
                return L.cierra("FALLIDA", "C2.5 se informa como fallido (%s); no se reconstruye"
                                % next(e for e in ERRORES_FINALES_C25 if e in r["stderr"]))
            L.paso(escalon=esc, accion="construye_c25", resultado="error de programa", stderr=r["stderr"][-300:])
            L.cierra("ERROR", "error de programa en %s: no sube la escalera (hoja §0.6); arreglar y repetir" % esc)
            raise ErrorPrograma(r["stderr"][-300:])
        m = r["manifiesto"]
        try:
            alfa_no = bool(m["umbral"]["alfa_no_alcanzado"])
        except (KeyError, TypeError):
            L.cierra("ERROR", "C25_CONGELADO.json sin umbral.alfa_no_alcanzado")
            raise ErrorPrograma("formato de C25_CONGELADO.json desconocido")
        joblib = dir_ / "c25_congelado.joblib"
        L.paso(escalon=esc, accion="construye_c25 (%s)" % m["umbral"].get("regla"), alfa_no_alcanzado=alfa_no,
               umbral=m["umbral"].get("valor"), umbrales=("0,50…0,99" if esc == "E0" else "0,50…0,99 + 0,991…0,999"),
               congelado={"ruta": str(joblib), "sha256": sha(joblib) if joblib.exists() else None},
               manifiesto_sha256=sha(dir_ / "C25_CONGELADO.json"))
        if not alfa_no:
            return L.cierra("OK", "C2.5 congelado en %s con α alcanzado" % esc,
                            vigente={"escalon": esc, "dir": str(dir_), "congelado": str(joblib), "sha256": sha(joblib),
                                     "manifiesto_sha256": sha(dir_ / "C25_CONGELADO.json")})
        _marca_no_valido(dir_, "alfa_no_alcanzado en %s" % esc)
    return L.cierra("FALLIDA", "C2.5 se informa como fallido: α no alcanzado en D3 con t ≤ 0,999; no se reconstruye",
                    consecuencia="sin mapa ni C3 (no construible: depende de C2.5); C2 sigue (hoja §3)")


# =============================================================================================== CCM (hoja §2)
def corre_ccm(ctx_ruta, salida_json, args_ccm):
    r = subprocess.run(["nice", "-n", "15", PY_STD, str(CCM / "ccm.py")] + args_ccm +
                       ["--contexto", str(ctx_ruta), "--salida", str(salida_json)],
                       capture_output=True, text=True, cwd=str(CCM), env=dict(os.environ, **HILOS))
    return {"rc": r.returncode, "stderr": r.stderr[-600:],
            "ccm": json.loads(Path(salida_json).read_text()) if r.returncode == 0 and Path(salida_json).exists() else None}


def escalera_ccm(escalera_c25, c25_congelado, contexto, salida, args_ccm, corre=corre_ccm):
    veta(escalera_c25, c25_congelado, contexto, salida, *[a for a in args_ccm if not a.startswith("--")])
    salida = Path(salida)
    L = Libro("CCM", salida)
    e25 = json.loads(Path(escalera_c25).read_text())
    L.d["escalera_c25"] = {"ruta": str(Path(escalera_c25).resolve()), "sha256": sha(escalera_c25),
                           "veredicto": e25.get("veredicto")}
    if e25.get("veredicto") != "OK":
        return L.cierra("NO_CONSTRUIBLE", "C2.5 no es válido (%s): sin mapa, C3 no construible (hoja §2 y §3)"
                        % e25.get("veredicto"))
    if sha(c25_congelado) != (e25.get("vigente") or {}).get("sha256"):
        L.cierra("ERROR", "el C2.5 que se pasa no es el vigente de la escalera de C2.5")
        raise ErrorPrograma("--c25-congelado no casa con el vigente de ESCALERA_C25.json")
    ctx = json.loads(Path(contexto).read_text())
    r0 = ctx["chi2_3gl_095"] ** 0.5
    escalones = [("E0", r0)] + [("E%d" % (i + 1), r) for i, r in enumerate(x for x in R_ESCALERA if x < r0 - 1e-9)]
    for esc, r in escalones:
        c = dict(ctx, chi2_3gl_095=r * r, _escalon="%s · r = %.4f σ (arreglos/SI_ALGO_NO_SALE.md §2)" % (esc, r))
        cr = salida / ("contexto_%s.json" % esc)
        if cr.exists():
            raise ErrorPrograma("%s ya existe: una escalera no se reanuda" % cr)
        escribe_json(cr, c)
        sj = salida / ("ccm_%s.json" % esc)
        res = corre(cr, sj, ["--c25-congelado", str(c25_congelado)] + list(args_ccm))
        if res["rc"] != 0 or res["ccm"] is None:
            L.paso(escalon=esc, r_sigma=r, resultado="error de programa", stderr=res["stderr"][-300:])
            L.cierra("ERROR", "error de programa en %s: no sube la escalera (hoja §0.6)" % esc)
            raise ErrorPrograma(res["stderr"][-300:])
        sel = res["ccm"]["seleccion"]
        L.paso(escalon=esc, r_sigma=r, contexto_sha256=sha(cr), ccm={"ruta": str(sj), "sha256": sha(sj)},
               elegibles=sel.get("elegibles"), elegido=sel.get("elegido"),
               criterios_que_fallan={c["id"]: [k for k, v in c["criterios"].items() if not v["pasa"]]
                                     for c in res["ccm"]["componentes"] if not c.get("elegible")})
        if sel.get("elegido") is not None:
            return L.cierra("OK", "mapa con componente elegido en %s (r = %.4f σ)" % (esc, r),
                            vigente={"escalon": esc, "r_sigma": r, "ccm": str(sj), "sha256": sha(sj),
                                     "elegido": sel["elegido"]})
    return L.cierra("FALLIDA", "C3 se informa como fallida: el mapa no tiene ningún componente elegible ni con r = %.2f σ; "
                    "no se reconstruye" % escalones[-1][1])


# =============================================================================================== C2 y C3 (hoja §1)
def _llm():
    sys.path.insert(0, str(LLM))
    C = importlib.import_module("corre_llm")
    return C, C.L


def fallos_transporte(corrida):
    """Llamadas sin texto cuyo estado del arnés no es OK. Se decide sin abrir ningún texto (hoja §1.T)."""
    corrida = Path(corrida)
    info = json.loads((corrida / "corrida.json").read_text())
    if info.get("en_curso"):
        raise ErrorPrograma("%s está en curso" % corrida)
    malas = []
    for k in range(1, int(info.get("n_llamadas", 5)) + 1):
        reg = json.loads((corrida / ("llamada_%d.json" % k)).read_text())
        if not (corrida / ("llamada_%d.txt" % k)).exists() and reg.get("estado") != "OK":
            malas.append({"k": k, "estado": reg.get("estado")})
    return malas


def con_consenso(cond, con):
    """(True, None) si hay consenso según la hoja §1; si no, (False, motivo). Formato desconocido → ErrorPrograma."""
    est = con.get("estado")
    if est == "SIN_CONSENSO":
        return False, con.get("motivo")
    if est != "OK":
        raise ErrorPrograma("consenso.json con estado %r" % est)
    try:
        if cond == "C2" and con["rejillas"]["densa"]["aceptados_consenso"] == 0:
            return False, "ninguna celda de la rejilla densa con ≥ k votos de aceptar (hoja §1, regla nueva)"
        if cond == "C3" and con["n_acepta"] == 0:
            return False, "ninguna celda con ≥ k votos de cruce"
    except KeyError as e:
        raise ErrorPrograma("formato de consenso.json desconocido (%s): revisar escalera.py" % e)
    return True, None


def _tanda(L, nombre, corridas):
    """De la lista de corridas de una tanda (anuladas primero, la buena al final) → ('ok', corrida) | ('repetir', n) |
    ('no_ejecutada', None)."""
    for i, c in enumerate(corridas):
        veta(c)
        malas = fallos_transporte(c)
        L.paso(tanda=nombre, corrida=str(Path(c).resolve()), intento=i + 1, fallos_transporte=malas,
               anulada=bool(malas), corrida_json_sha256=sha(Path(c) / "corrida.json"))
        if malas and i < len(corridas) - 1:
            continue
        if not malas and i < len(corridas) - 1:
            raise ErrorPrograma("%s no tuvo fallos de transporte y tiene repetición detrás: una tanda válida no se "
                                "repite (hoja §1.T)" % c)
        if malas:
            return ("repetir", i + 1) if i < REPETICIONES_TRANSPORTE else ("no_ejecutada", None)
        return "ok", Path(c)


def consenso_conjunto(cond, prep, c1, c2, out):
    """Consenso 8 de 10 sobre las dos tandas juntas, con las MISMAS clases de consenso que usa corre_llm (y el runtime)."""
    C, LL = _llm()
    ctx = C.contexto_c2(prep) if cond == "C2" else C.ccm_de(prep)
    o1 = C.validas_de(cond, prep, c1, ctx)
    o2 = C.validas_de(cond, prep, c2, ctx)
    objs = dict(o1)
    objs.update({int(k) + 5: o for k, o in o2.items()})
    out = Path(out)
    if out.exists():
        raise ErrorPrograma("%s ya existe" % out)
    out.mkdir(parents=True)
    if (K_E1, N_E1) != tuple(LL.ESCALONES_CONSENSO[1]):     # una sola escalera: la de llm_comun (y la del runtime)
        raise ErrorPrograma("E1 = %d de %d aquí y %s en llm_comun" % (K_E1, N_E1, LL.ESCALONES_CONSENSO))
    viejo = (LL.N_CONSENSO, C.N_LLAMADAS)
    LL.N_CONSENSO = C.N_LLAMADAS = N_E1
    try:
        if cond == "C2":
            try:
                pol = LL.ConsensoC2(objs, json.loads((Path(prep) / "caja_probada.json").read_text()), K_E1)
            except LL.SinConsenso as e:
                res = {"estado": "SIN_CONSENSO", "motivo": str(e)}
            else:
                res = dict(estado="OK", rejillas=C.consenso_c2(Path(prep), out, pol))
                pj = pol.a_json()
                pj["escalon"] = "E1 · dos tandas, %d de %d (arreglos/SI_ALGO_NO_SALE.md §1)" % (K_E1, N_E1)
                res["politica"] = "politica_consenso_C2.json"
                res["sha256"] = C.escribe_json(out / "politica_consenso_C2.json", pj)
        else:
            res = C.consenso_c3(Path(prep), out, objs, K_E1)
    except TypeError as e:
        raise ErrorPrograma("la API de consenso de llm/ cambió (%s): ajustar escalera.consenso_conjunto" % e)
    finally:
        LL.N_CONSENSO, C.N_LLAMADAS = viejo
    res.update(cond=cond, hecho=hora(), validas=sorted(objs), k_min=K_E1, n=N_E1,
               tandas={"1": str(Path(c1).resolve()), "2": str(Path(c2).resolve())})
    escribe_json(out / "consenso.json", res)
    return res


def _misma_preparacion(c1, c2):
    i1 = json.loads((Path(c1) / "corrida.json").read_text())
    i2 = json.loads((Path(c2) / "corrida.json").read_text())
    C, _ = _llm()
    malas = [k for k in ("cond", "prep_manifiesto_sha256", "mensajes_sha256", "modo") if i1.get(k) != i2.get(k)]
    if (i1.get("config_base") or {}).get("sha256") != (i2.get("config_base") or {}).get("sha256"):
        malas.append("config_base")
    base = C.SEMILLA_LLAMADAS
    if i1.get("semillas") != [base + k for k in range(1, 6)]:
        malas.append("semillas de la tanda 1")
    if i2.get("semillas") != [base + 5 + k for k in range(1, 6)]:
        malas.append("semillas de la tanda 2 (tienen que ser base+6…10: 5 llamadas NUEVAS)")
    return malas


def escalera_llm(cond, prep, tanda1, tanda2, salida):
    veta(prep, salida)
    prep, salida = Path(prep), Path(salida)
    L = Libro(cond, salida)
    L.d["prep"] = {"ruta": str(prep.resolve()), "manifiesto_sha256": sha(prep / "manifiesto.json"),
                   "mensajes_sha256": sha(prep / "mensajes.json")}
    est, c1 = _tanda(L, "1", tanda1)
    if est == "repetir":
        return L.cierra("REPETIR_TANDA_TRANSPORTE", "tanda 1 anulada por transporte: repetir con la misma configuración "
                        "y carpeta nueva (repetición %d de %d; hoja §1.T)" % (c1, REPETICIONES_TRANSPORTE), tanda=1)
    if est == "no_ejecutada":
        return L.cierra("NO_EJECUTADA_TRANSPORTE", "tanda 1 anulada por transporte tres veces: decírselo a Adrián; no "
                        "es «fallida» ni sube escalón (hoja §1.T)")
    for f in ("validacion.json", "consenso.json"):
        if not (c1 / f).exists():
            raise ErrorPrograma("falta %s en %s: corre_llm.py valida y consenso primero" % (f, c1))
    con1 = json.loads((c1 / "consenso.json").read_text())
    ok1, mot1 = con_consenso(cond, con1)
    L.paso(escalon="E0", corrida=str(c1), consenso_sha256=sha(c1 / "consenso.json"), k=con1.get("k_min"),
           validas=con1.get("validas"), con_consenso=ok1, motivo=mot1)
    if ok1:
        return L.cierra("OK", "%s con consenso en E0 (4 de 5)" % cond,
                        vigente={"escalon": "E0", "corrida": str(c1), "politica": con1.get("politica"),
                                 "sha256": con1.get("sha256")})
    if not tanda2:
        return L.cierra("PENDIENTE_E1", "sin consenso en E0 (%s): toca la tanda 2, 5 llamadas nuevas con el sí de Adrián "
                        "en el momento: escalera.py llm-tanda2 … (hoja §1)" % mot1, tanda=2)
    est, c2 = _tanda(L, "2", tanda2)
    if est == "repetir":
        return L.cierra("REPETIR_TANDA_TRANSPORTE", "tanda 2 anulada por transporte: repetir (repetición %d de %d)"
                        % (c2, REPETICIONES_TRANSPORTE), tanda=2)
    if est == "no_ejecutada":
        return L.cierra("NO_EJECUTADA_TRANSPORTE", "tanda 2 anulada por transporte tres veces (hoja §1.T)")
    malas = _misma_preparacion(c1, c2)
    if malas:
        L.cierra("ERROR", "la tanda 2 no es la misma preparación que la 1: %s" % malas)
        raise ErrorPrograma("tanda 2 distinta de la 1: %s" % malas)
    if not (c2 / "validacion.json").exists():
        raise ErrorPrograma("falta validacion.json en %s: corre_llm.py valida primero" % c2)
    con = consenso_conjunto(cond, prep, c1, c2, salida / "conjunto_E1")
    ok2, mot2 = con_consenso(cond, con)
    L.paso(escalon="E1", corrida=str(c2), consenso={"ruta": str(salida / "conjunto_E1" / "consenso.json"),
                                                     "sha256": sha(salida / "conjunto_E1" / "consenso.json")},
           k=K_E1, n=N_E1, validas=con.get("validas"), con_consenso=ok2, motivo=mot2)
    if ok2:
        return L.cierra("OK", "%s con consenso en E1 (8 de 10)" % cond,
                        vigente={"escalon": "E1", "dir": str(salida / "conjunto_E1"), "politica": con.get("politica"),
                                 "sha256": con.get("sha256")})
    return L.cierra("FALLIDA", "%s se informa como fallida: sin consenso 8 de 10 (%s); no se reconstruye" % (cond, mot2))


def llm_tanda2(a):
    veta(a.prep, a.salida, a.escalera, a.respuestas, a.config)
    e = json.loads(Path(a.escalera).read_text())
    if e.get("condicion") != a.cond:
        sys.exit("la escalera es de %s" % e.get("condicion"))
    if not (e.get("veredicto") == "PENDIENTE_E1" or (e.get("veredicto") == "REPETIR_TANDA_TRANSPORTE" and e.get("tanda") == 2)):
        sys.exit("la escalera de %s está en %r: la tanda 2 sólo se lanza en E1 (hoja §1)" % (a.cond, e.get("veredicto")))
    if e["prep"]["mensajes_sha256"] != sha(Path(a.prep) / "mensajes.json"):
        sys.exit("mensajes.json no es el de la tanda 1: la tanda 2 usa el MISMO prompt")
    C, _ = _llm()
    base = C.SEMILLA_LLAMADAS
    C.SEMILLA_LLAMADAS = base + 5                 # llamadas 6…10: corre_llm numera k = 1…5 → semilla base+5+k
    try:
        C.llama(argparse.Namespace(cond=a.cond, prep=a.prep, salida=a.salida, modo=a.modo, respuestas=a.respuestas,
                                   config=a.config, sha256_config=a.sha256_config, autorizacion=a.autorizacion))
    finally:
        C.SEMILLA_LLAMADAS = base


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="orden", required=True)
    p = sp.add_parser("c25"); p.add_argument("--d2a", required=True); p.add_argument("--d3", required=True)
    p.add_argument("--salida", required=True); p.add_argument("--solo-familias", help="SÓLO PRUEBAS")
    p = sp.add_parser("ccm"); p.add_argument("--escalera-c25", required=True); p.add_argument("--c25-congelado", required=True)
    p.add_argument("--contexto", required=True); p.add_argument("--salida", required=True)
    p = sp.add_parser("llm"); p.add_argument("--cond", choices=("C2", "C3"), required=True); p.add_argument("--prep", required=True)
    p.add_argument("--tanda1", nargs="+", required=True); p.add_argument("--tanda2", nargs="+")
    p.add_argument("--salida", required=True)
    p = sp.add_parser("llm-tanda2"); p.add_argument("--cond", choices=("C2", "C3"), required=True)
    for x in ("--prep", "--escalera", "--salida"):
        p.add_argument(x, required=True)
    p.add_argument("--modo", choices=("seco", "prueba", "real"), required=True)
    for x in ("--respuestas", "--config", "--sha256-config", "--autorizacion"):
        p.add_argument(x)
    a, resto = ap.parse_known_args()
    if a.orden != "ccm" and resto:
        ap.error("argumentos de más: %s" % resto)
    try:
        if a.orden == "c25":
            r = escalera_c25(a.d2a, a.d3, a.salida, a.solo_familias)
        elif a.orden == "ccm":      # el resto de argumentos va tal cual a ccm.py (--c25, --vista-d2a, --holguras…)
            r = escalera_ccm(a.escalera_c25, a.c25_congelado, a.contexto, a.salida, resto)
        elif a.orden == "llm":
            r = escalera_llm(a.cond, a.prep, a.tanda1, a.tanda2, a.salida)
        else:
            return llm_tanda2(a)
    except ErrorPrograma as e:
        sys.exit("escalera: error de programa (no sube escalón): %s" % e)
    print(json.dumps({k: r[k] for k in ("condicion", "veredicto", "motivo", "vigente")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
