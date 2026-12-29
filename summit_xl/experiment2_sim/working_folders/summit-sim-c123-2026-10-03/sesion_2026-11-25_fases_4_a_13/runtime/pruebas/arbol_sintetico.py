#!/usr/bin/env python3
"""Árbol de prueba para politica_de_trabajo.py y congela.py · RONDA 4, 26-nov-2026. Todo inventado, en un temporal:
  td/rt_runtime/{a.json, cfg.json, rango.json, planta.py, rt/m.py}, td/c25/c25_modelo.py, td/comun/categorias.py,
  td/rvg_1 y td/rvg_2 (banco.sh, corre_rt.sh, cola_rt.sh, ensayo.py → celda, ensayo_rc.py → ensayo_v2, celda.py, sim2d.py,
  ensayo_v2.py, otro.py que nadie importa, mapa_fino/mapa_25mm_vano.{yaml,png}, mapa_robot/rbk_….{yaml,png}),
  td/rv_guiones (salud_rc.py → analiza_v3 → huella_b1).
No es ningún banco de verdad: los .py no hacen nada.
RONDA 5 (26-nov): el C2.5 del árbol es td/c25/congelado_E0/c25_congelado.joblib (bytes inventados) con su C25_CONGELADO.json
(congelado.sha256, umbral 0,72, registros_entrenamiento), y corrida() escribe una corrida de corre_llm.py INVENTADA (modo
real, seco o prueba) con su política, para las pruebas de G-A. Nada de esto sale de ningún modelo."""
import hashlib, json, os

PY_BANCO = {"ensayo.py": "import json\nfrom celda import x\n", "ensayo_rc.py": "import ensayo, ensayo_v2\n",
            "celda.py": "x = 1\n", "sim2d.py": "import numpy\n", "ensayo_v2.py": "y = 2\n", "otro.py": "z = 3\n"}
MAPAS = ("mapa_fino/mapa_25mm_vano", "mapa_robot/rbk_2026_09_17_16_23_20")


C25 = "../c25/congelado_E0/c25_congelado.joblib"


def escribe(r, c):
    os.makedirs(os.path.dirname(r), exist_ok=True); open(r, "w").write(c)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def c25(td, umbral=0.72, contenido="joblib inventado del árbol\n", sha_manifiesto=None):
    """El C2.5 del árbol: joblib inventado y su manifiesto (como construccion/c25/congelado_E0/)."""
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); escribe(j, contenido)
    escribe(os.path.join(os.path.dirname(j), "C25_CONGELADO.json"), json.dumps(dict(
        umbral=dict(valor=umbral, regla="SEL_C25_V1"), congelado=dict(fichero="c25_congelado.joblib", sha256=sha_manifiesto or sha(j)),
        rasgos=dict(version="F_C25_V1"),                              # RONDA 6: escribe_acta lee la versión de rasgos
        registros_entrenamiento=dict(fichero="vista_D2-A.jsonl", sha256="e" * 64, n=318, exitos=176))))
    return j


def corrida(C, cond="C2", validas=(1, 2, 3, 4, 5), llm="0" * 64, modo="real", autorizacion=True):
    """Una corrida INVENTADA (5 llamadas) como las que deja llm/corre_llm.py (llama → valida) en la carpeta C."""
    os.makedirs(C, exist_ok=True); res = []
    for i in range(1, 6):
        f = os.path.join(C, "llamada_%d.txt" % i); escribe(f, "salida %d de la llamada (inventada)\n" % i)
        res.append(dict(k=i, texto_sha256=sha(f), codigo="OK" if i in validas else "NO_JSON"))
    info = dict(cond=cond, modo=modo, en_curso=False, n_llamadas=5)
    if modo == "seco":
        info["respuestas_sinteticas"] = os.path.join(C, "sint")
    if modo == "real" and autorizacion:
        info["autorizacion"] = dict(ruta="/x/autorizacion.txt", sha256="a" * 64)
    escribe(os.path.join(C, "corrida.json"), json.dumps(info))
    escribe(os.path.join(C, "validacion.json"), json.dumps(dict(cond=cond, llm_comun_sha256=llm, resultados=res,
                                                                validas=[r["k"] for r in res if r["codigo"] == "OK"])))


def politica(C, cond="C2", validas=(1, 2, 3, 4, 5), n=5, k=4):
    p = os.path.join(C, "politica_consenso_%s.json" % cond)
    escribe(p, json.dumps(dict(cond=cond, n=n, k=k, llamadas_validas=[str(v) for v in validas], esquema="prueba")))
    return p


def arbol(td, bancos=("rvg_1", "rvg_2")):
    D = os.path.join(td, "rt_runtime")
    for f, c in (("a.json", "{}"), ("cfg.json", "{}"), ("rango.json", '{"rango": {}}'), ("planta.py", "# x"), ("rt/m.py", "# y"),
                 ("../c25/c25_modelo.py", "# z"), ("../comun/categorias.py", "# w")):
        escribe(os.path.normpath(os.path.join(D, f)), c)
    c25(td)
    for b in bancos:
        B = os.path.join(td, b)
        for f in ("banco.sh", "corre_rt.sh", "cola_rt.sh"):
            escribe(os.path.join(B, f), "# %s de %s\n" % (f, b))
        for f, c in PY_BANCO.items():
            escribe(os.path.join(B, f), c)
        for m in MAPAS:
            escribe(os.path.join(B, m + ".yaml"), "image: %s.png\nresolution: 0.025\n" % os.path.basename(m))
            escribe(os.path.join(B, m + ".png"), "png de %s\n" % b)
    G = os.path.join(td, "rv_guiones")
    for f, c in (("salud_rc.py", "import analiza_v3 as AV\n"), ("analiza_v3.py", "from huella_b1 import Mundo\n"),
                 ("huella_b1.py", "class Mundo: pass\n"), ("no_usado.py", "#\n")):
        escribe(os.path.join(G, f), c)
    return D


def todos(td, bancos=("rvg_1", "rvg_2")):
    """Lo que el congelado tiene que llevar, relativo a rt_runtime/ (a mano, para comprobar exigidos por fuera)."""
    out = ["a.json", "cfg.json", "rango.json", "planta.py", "rt/m.py", "../c25/c25_modelo.py", "../comun/categorias.py",
           C25, "../c25/congelado_E0/C25_CONGELADO.json"]
    for b in bancos:
        out += ["../%s/%s" % (b, f) for f in ("banco.sh", "corre_rt.sh", "cola_rt.sh", "ensayo.py", "ensayo_rc.py", "celda.py",
                                               "sim2d.py", "ensayo_v2.py")]
        out += ["../%s/%s.%s" % (b, m, x) for m in MAPAS for x in ("yaml", "png")]
    out += ["../rv_guiones/%s" % f for f in ("salud_rc.py", "analiza_v3.py", "huella_b1.py")]
    return out


def congelado(td, fich, bancos=("rvg_1", "rvg_2"), **extra):
    D = os.path.join(td, "rt_runtime")
    sh = lambda f: hashlib.sha256(open(os.path.join(D, f), "rb").read()).hexdigest()
    j = os.path.normpath(os.path.join(D, C25))
    M = dict(politicas={"C2.5": [C25], "B1": []}, runtime_config="cfg.json", rango="rango.json",
             c25=dict(sha256=sha(j), umbral=json.load(open(os.path.join(os.path.dirname(j), "C25_CONGELADO.json")))["umbral"]["valor"]),
             bancos=["../%s" % b for b in bancos], guiones="../rv_guiones", mundo_b1="../%s/mapa_fino/mapa_25mm_vano.yaml" % bancos[0],
             entorno={"HOLGURA_ZONA": None}, ficheros={f: sh(f) for f in fich})
    M.update(extra)
    json.dump(M, open(os.path.join(D, "congelado.json"), "w"))
    return M


# ---------------------------------------------------------------- RONDA 6 (26-nov-2026): el ACTA de las baterías
def acta(td, tipo="prueba", nota="acta de prueba de las baterías (RONDA 6)", conjunto=None, lotes=None):
    """Un ACTA (rt/acta.py, esquema acta_evaluacion/1) que dice exactamente lo que ya dice el congelado de td/rt_runtime:
    sus políticas, configuración, rango, bancos, guiones, mundo, C2.5, llm_comun y HOLGURA_ZONA, y su «ficheros» como lista
    blanca. La escribe en td/acta_<tipo>.json, apunta «acta» en el congelado y devuelve (ruta, sha). Es de prueba: no pasa
    por escribe_acta.py (que exigiría corridas reales y la preparación), y no vale fuera del temporal.
    RONDA 7: esquema acta_evaluacion/2, con muestra.conjunto (conjunto = [entrada(...)], por defecto vacío)."""
    D = os.path.join(td, "rt_runtime"); cj = os.path.join(D, "congelado.json")
    M = json.load(open(cj)); M.pop("acta", None)
    ab = lambda r: os.path.normpath(os.path.join(D, r)); rel = lambda r: os.path.relpath(r, td)
    pols = M.get("politicas") or {}
    A = dict(esquema="acta_evaluacion/3",  # RONDA 8: /3
              tipo=tipo, nota=nota, escrito="(batería)", maquina="(batería)",
             escritor=dict(fichero="arbol_sintetico.acta", sha256=None), rt="rt_runtime",
             politicas={p: [rel(ab(r)) for r in v] for p, v in pols.items()}, runtime_config=rel(ab(M["runtime_config"])),
             rango=rel(ab(M["rango"])), rango_origen="batería", bancos=[rel(ab(b)) for b in M.get("bancos") or []],
             guiones=rel(ab(M["guiones"])), mundo_b1=rel(ab(M["mundo_b1"])), c25=M.get("c25"),
             llm_comun=dict(sha256=(M.get("llm_comun") or {}).get("sha256_politicas")), corridas={},
             muestra=dict(lotes=lotes or {}, d4=None, conjunto=list(conjunto or [])),
             entorno=dict(valores=dict(SINC=None, HOLGURA_ZONA=(M.get("entorno") or {}).get("HOLGURA_ZONA"),
                                       MUNDO_B1=ab(M["mundo_b1"]), RT_MEMO=None, PY_RT=None, RT=D, HOME=None, PATH=None,
                                       LANG=None, USER=None, LOGNAME=None, PYTHONDONTWRITEBYTECODE=None)),
             ficheros={rel(ab(r)): s for r, s in (M.get("ficheros") or {}).items()}, arboles={})
    f = os.path.join(td, "acta_%s.json" % tipo); json.dump(A, open(f, "w"), indent=1, ensure_ascii=False)
    s = sha(f)
    M["acta"] = dict(ruta=os.path.relpath(f, D), sha256=s, tipo=tipo); json.dump(M, open(cj, "w"))
    return f, s


def registro_bucle(td, acta_sha, eventos=()):
    """RONDA 8: un registro del bucle sintético que empieza con esa acta (analiza_runtime cruza --ausencias con él)."""
    f = os.path.join(td, "bucle_gpuedge_BAT.log")
    with open(f, "w") as g:
        for d in [dict(evento="empieza", acta_sha256=acta_sha)] + list(eventos):
            g.write(json.dumps(d) + "\n")
    return f


def entrada(trabajo, lote="L_gpuedge", linea=1, lista=None, destino="abierto", maquina="gpuedge", cand="A1", lista_sha256=None):
    """RONDA 7: una entrada de muestra.conjunto (rt/acta.py), como la escribe escribe_acta.py."""
    pol = trabajo.split("__")[0][3:].replace("C25", "C2.5")
    return dict(trabajo=trabajo, trial_id=trabajo, trial_id_lista=trabajo.split("__", 1)[1], politica=pol, lote=lote, linea=linea,
                lista=lista or trabajo.split("__", 1)[1] + ".jsonl", lista_sha256=lista_sha256, destino=destino, maquina=maquina, cand=cand)


def sella(banco_dest, trabajo, cong, acta_sha, e=None):
    """Como corre_rt.sh y planta_ros.py: cada episodio con los dos sha y <trabajo>.sello = «congelado acta» (RONDA 6) o, con
    la entrada del conjunto `e` (RONDA 7), «congelado acta trial_id lote:línea lista» (rt/acta.sello)."""
    C = os.path.join(banco_dest, "corridas"); cs = sha(cong)
    f = os.path.join(C, trabajo + ".jsonl")
    lin = [dict(json.loads(l), congelado_sha256=cs, acta_sha256=acta_sha) for l in open(f) if l.strip()]
    open(f, "w").write("".join(json.dumps(x) + "\n" for x in lin))
    s = "%s %s" % (cs, acta_sha) if e is None else "%s %s %s %s:%d %s" % (cs, acta_sha, e["trial_id"], e["lote"], e["linea"], e["lista"])
    open(os.path.join(C, trabajo + ".sello"), "w").write(s + "\n")


# ---------------------------------------------------------------- RONDA 7 (26-nov-2026): un mundo para analiza_runtime
# analiza_v3 y salud_rc SINTÉTICOS (con lo que usan salud_rt y rt/cat10: lee_logs, LIT_SIS, SIS_ESTADOS, N_SETTING_POSE,
# setting_pose), para que analiza_runtime corra de verdad su regla de cat. 10 sobre episodios inventados. Nada es de un banco.
AV_STUB = r'''import glob, os, re
from huella_b1 import Mundo
ZONA = os.environ.get('HOLGURA_ZONA', 'cruce')
MUNDO = os.environ.get('MUNDO_B1')
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
LIT_SIS = ("Segmentation fault", "process has died", "terminate called", "Timed out while waiting for action server")
def lee_logs(dirlog):
    ev = []
    for f in glob.glob(dirlog + "/*.log"):
        nodo = os.path.basename(f)[:-4]
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), nodo, m.group(4)))
            elif any(s in l for s in LIT_SIS):
                ev.append((None, nodo, l.strip()))
    ev.sort(key=lambda e: (e[0] is None, e[0] or 0))
    return ev
def analiza(banco, trabajo):
    return []
'''
SALUD_RC_STUB = r'''import glob, os
import analiza_v3 as AV
SIS_ESTADOS = ("SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO", None)
N_SETTING_POSE = 2
SIM2D_B1 = "c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2"
def setting_pose(dir_log, trabajo):
    fs = glob.glob(os.path.join(dir_log, trabajo, "amcl.log"))
    if not fs:
        return None
    return sum(1 for l in open(fs[0], errors="replace") if "Setting pose" in l)
'''


def mundo_analiza(td, R, nota=None):
    """El árbol de arbol() con el código de VERDAD de analiza_runtime (analiza_runtime.py, salud_rt.py, rt/*.py, copiados de R)
    y rv_guiones con analiza_v3 / salud_rc sintéticos; escribe el congelado. Devuelve td/rt_runtime.
    RONDA 10 (M2): también politica_de_trabajo.py, que analiza_runtime importa y ahora comprueba contra la lista blanca."""
    D = arbol(td); T = todos(td)
    for f in ["analiza_runtime.py", "salud_rt.py", "politica_de_trabajo.py"] + ["rt/" + x for x in sorted(os.listdir(os.path.join(R, "rt"))) if x.endswith(".py")]:
        escribe(os.path.join(D, f), open(os.path.join(R, f)).read()); T.append(f)
    escribe(os.path.join(td, "rv_guiones", "analiza_v3.py"), AV_STUB); escribe(os.path.join(td, "rv_guiones", "salud_rc.py"), SALUD_RC_STUB)
    congelado(td, T, **({"nota": nota} if nota else {}))
    return D


def mundo_informe(td, R, nota=None):
    """RONDA 9 (REVISION_RONDA8 V4): mundo_analiza más el informe_fase8.py de VERDAD (copiado de R) DENTRO del runtime
    sintético y en su congelado: el informe sólo corre desde el runtime del acta y con el código del congelado."""
    D = arbol(td); T = todos(td)
    for f in ["analiza_runtime.py", "salud_rt.py", "politica_de_trabajo.py", "informe_fase8.py"] + ["rt/" + x for x in sorted(os.listdir(os.path.join(R, "rt"))) if x.endswith(".py")]:
        escribe(os.path.join(D, f), open(os.path.join(R, f)).read()); T.append(f)
    escribe(os.path.join(td, "rv_guiones", "analiza_v3.py"), AV_STUB); escribe(os.path.join(td, "rv_guiones", "salud_rc.py"), SALUD_RC_STUB)
    congelado(td, T, **({"nota": nota} if nota else {}))
    return D


def congelado_de_acta(acta, s):
    """RONDA 9 (X1): un congelado de PRUEBA en el RT de un acta escrita por escribe_acta.py, que rt/acta.comprueba_congelado
    acepta (lo que el lector de D4 exige ahora antes de generar listas): sus políticas, configuración, rango, bancos,
    guiones, mundo, HOLGURA_ZONA, C2.5, llm_comun, y TODA su lista blanca como «ficheros». No pasa por congela.py."""
    A = json.load(open(acta)); Ad = os.path.dirname(os.path.abspath(acta)); RT = os.path.normpath(os.path.join(Ad, A["rt"]))
    rel = lambda r: os.path.relpath(os.path.normpath(os.path.join(Ad, r)), RT)
    M = dict(acta=dict(ruta=os.path.relpath(os.path.abspath(acta), RT), sha256=s, tipo=A["tipo"]),
             politicas={p: [rel(r) for r in v] for p, v in (A.get("politicas") or {}).items()},
             runtime_config=rel(A["runtime_config"]), rango=rel(A["rango"]), guiones=rel(A["guiones"]), mundo_b1=rel(A["mundo_b1"]),
             bancos=[rel(b) for b in A.get("bancos") or []], entorno={"HOLGURA_ZONA": ((A.get("entorno") or {}).get("valores") or {}).get("HOLGURA_ZONA")},
             c25=dict(sha256=(A.get("c25") or {}).get("sha256")), llm_comun=dict(sha256_politicas=(A.get("llm_comun") or {}).get("sha256")),
             ficheros={rel(r): x for r, x in (A.get("ficheros") or {}).items()}, nota="congelado de PRUEBA de la batería (RONDA 9)")
    json.dump(M, open(os.path.join(RT, "congelado.json"), "w"))
    return os.path.join(RT, "congelado.json")


def episodio(banco_dest, trabajo, tid, pol="B1", estado="ABORTADO_POR_POLITICA", n_sp=2, nav=None, runtime=None, particion="D3", artefactos=None):
    """Un episodio INVENTADO del runtime que no cruza (sin traza), en banco_dest/corridas, y sus registros de Nav2 en
    banco_dest/log/<trabajo>/ (amcl.log con n_sp «Setting pose»; nav = líneas sueltas de otro registro)."""
    C = os.path.join(banco_dest, "corridas"); L = os.path.join(banco_dest, "log", trabajo)
    rt = runtime if runtime is not None else dict(politica=pol, decisiones=[], n_recolocaciones=0, colocaciones=[],
                                                  resultado="Abort", motivo_fin="prueba", sistema=False)
    r = dict(trial_id=tid, sorteo=dict(trial_id=tid, particion=particion, celda=1), politica=pol, artefactos=artefactos or {}, estado=estado,
             t_pared_ini=100.0, t0_pared=None, t_envio=None, t_fin_pared=110.0, ini_err_amcl=0.01, runtime=rt,
             previo_verdad=dict(choque=False, holgura_min=None))
    escribe(os.path.join(C, trabajo + ".jsonl"), json.dumps(r) + "\n")
    escribe(os.path.join(L, "amcl.log"), "".join("[INFO] [%.3f] [amcl]: Setting pose\n" % (100.1 + i) for i in range(n_sp)))
    if nav:
        escribe(os.path.join(L, "nav.log"), "".join(x + "\n" for x in nav))
    return r
