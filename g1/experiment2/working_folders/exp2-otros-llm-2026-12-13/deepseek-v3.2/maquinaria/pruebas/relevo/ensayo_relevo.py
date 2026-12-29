#!/usr/bin/env python3
"""Ensayo EN SECO de las tandas de C3 y del relevo de la ronda 3 · 3-dic-2026 · sin red, sin Bedrock y sin gpuedge.

Todo corre contra servidor_falso_relevo.py (127.0.0.1) con MANTLE_ENSAYO: la copia de con_bedrock.sh sin Llavero (su tope y
su libro), config_prueba/ y la sonda plantada, como en la ronda 2 (ensayo_seco_mantle.escenario). Las salidas del «modelo» son
SINTÉTICAS, escritas aquí; no se abre ninguna respuesta, política ni mensaje de rondas anteriores.

Desde la revisión del código (3-dic-2026, ARREGLOS_REVISION_CODIGO.md):
  · la salida sintética de S1 tiene que pasar la (d) DENTRO DE LA MUESTRA con los eventos de verdad (decisión 4). Su hecho del
    modelo MEMORIZA 30 éxitos de eventos_S1.jsonl (cajas diminutas alrededor de su pose): es un artificio del ensayo, sólo para
    recorrer el camino de congelar; los valores van a la copia del ensayo (seco/) y no se imprimen;
  · el relevo va SÓLO con la «pleno» (65 536 de salida, decisión 8); la derivada con techo 16 384 se rechaza;
  · tope.json manda en los precios (M1, decisión 9): la reserva por llamada sale de sus precios con el límite de salida
    completo; el tope y el libro reales sólo se leen, y lo que se prueba por los dos lados va sobre COPIAS;
  · el complemento de las tandas y el crédito del anticipo del relevo cuentan lo que apunta con_bedrock.sh en su fila (a la
    diezmilésima), no N × u: lo reservado nunca queda por debajo de la cuenta;
  · L6 (una base de C3 que no casa con comun/base.py: no se llama), L7 (una llamada cuyos tokens pasan de lo reservado:
    complemento, y si no cabe, se para), las clases de error del relevo (I3: 429, 5xx, conexión) y el preregistro (decisión
    16: en real, sin él no se lanza; en el ensayo no se exige);
  · escribe RESULTADO.txt y seco/ JUNTO A SÍ MISMO (antes, con rutas fijas, una copia del ensayo escribía en el original).

(a) LAS TANDAS (tandas/lanza_tanda_c3.py):
    A1 S1 E0, 5 salidas válidas e iguales → acuerdo → liberacion_v2.json y calibracion_S1.json congeladas;
    A2 S3 E0 sobre esa v2 → acuerdo → calibracion_S3.json;
    A3 sin acuerdo: S1 E0 → PENDIENTE_E1 → E1 → FALLIDA; y S3 igual, con una caída de conexión en E1;
    A4 una salida que el validador rechaza (una regla de rol con la pose) y otra de otro modelo; las demás se ponen de acuerdo;
    A5 las puertas: fuera de con_bedrock.sh, autorización gastada (copia con otra clave), mensaje_sha que no es, autorización
       de hace más de 2 h, tope que no llega; y en REAL, sin lanzar: anclas, configuración, sonda, precio y que una
       autorización de ensayo no vale.
(b) EL RELEVO EN MODO LOCAL de punta a punta: el bucle del gemelo en seco (fase13c_g1sim.py --seco) con el relevo en la
    carpeta y el servidor falso decidiendo; después, runtime/repite.py: 0 diferencias.
(c) LOS CORTES: autorización agotada (llamadas y horas), tope de gasto, dos errores de transporte seguidos y los dos ficheros
    de parada; lo que no se llama (repetida, ya llamada, mal formada, id distinto, 0 candidatos, mensaje que no se monta);
    lo que no vale (forma, otro modelo, finish); y las puertas del lanzador del relevo.
(d) EXTRA, sin red y sin gpuedge: el modo ssh con un ssh FALSO local: las órdenes, la publicación atómica sin pisar y que a
    ssh no le llega ninguna variable AWS_*.
Al final, el libro, el tope y con_bedrock.sh reales con el mismo sha que al empezar. Escribe RESULTADO.txt y, si todo pasa,
tandas/MANIFIESTO.txt y relevo/MANIFIESTO.txt.

    PY=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3
    $PY -I -B ensayo_relevo.py [a] [b] [c] [d]        (sin letras: todo)
"""
import copy
import glob
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
AG = Path("/Users/adrianlendinezibanez/Documents/_agentes")
P = Path(__file__).resolve().parent                       # maquinaria/pruebas/relevo: el ensayo escribe junto a sí mismo
MAQ = P.parent.parent
R3 = MAQ.parent
SECO = P / "seco"
TANDAS_PY = MAQ / "tandas" / "lanza_tanda_c3.py"
RELEVO_PY = MAQ / "relevo" / "relevo_mac.py"
SERVIDOR = P / "servidor_falso_relevo.py"
DESP = MAQ / "runtime" / "despliegue_r3"
REPITE = MAQ / "runtime" / "repite.py"
PY_SIS = "/usr/bin/python3"
PY_RT = str(AG / "summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3")
sys.path.insert(0, str(MAQ / "relevo"))
import mantle_r3 as R                                                     # noqa: E402
sys.path.insert(0, str(R.G))
import ensayo_seco_mantle as ES                                           # noqa: E402
from comun import admision as CAD, atribucion as CAT_, base as CB, condiciones as CC, entradas as CE, esquemas as SQ  # noqa

MC, CM, CA = R.MC, R.CM, R.CA
CFG_PLENO, SHA_PLENO = R.CONFIG_PLENO
CFG_TECHO = MAQ / "relevo" / "config" / "config_mantle_kimi-k2.5.techo16384.json"
QUITAR = ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3", "MANTLE_ENSAYO", "TERRA_ENSAYO", "C2_VISTAS_SINTETICAS",
          "RELEVO_SSH_BIN")
PALABRAS = "PRUEBA EN SECO del relevo y las tandas de la ronda 3: no es un sí de Adrián\n"
MARCA = "RAZONAMIENTO_SINTETICO_NO_SE_LEE"
EVENTOS_S1 = R3 / "eventos" / "eventos_S1.jsonl"
OUT, RES = [], []
N_COLA = [0]


# ------------------------------------------------------------------ utilidades
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def di(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond)))
    di("[%s] %s" % ("PASA" if cond else "NO PASA", nombre))
    lineas = str(detalle).splitlines() if detalle not in (None, "") else []
    for l in lineas[:(1 if cond else 14)]:
        di("        " + l[:400])


def entorno(E=None, **extra):
    env = {k: v for k, v in os.environ.items() if k not in QUITAR}
    if E is not None:
        env["MANTLE_ENSAYO"] = str(E)
    env.update({k: str(v) for k, v in extra.items()})
    return env


def corre(cmd, env, entrada=None, tope=900):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, env=env, input=entrada, timeout=tope)
    return r.returncode, r.stdout, r.stderr


def lee_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def puerto_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Servidor:
    def __init__(self, D, puerto, relevo=None):
        self.D = Path(D)
        self.D.mkdir(parents=True)
        cmd = [PY_SIS, "-I", "-B", str(SERVIDOR), str(self.D), str(puerto)] + (["--relevo", str(relevo)] if relevo else [])
        self.p = subprocess.Popen(cmd)
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", puerto), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)

    def encola(self, items):
        (self.D / "cola").mkdir(exist_ok=True)
        for it in items:
            N_COLA[0] += 1
            (self.D / "cola" / ("%06d.json" % N_COLA[0])).write_text(json.dumps(it))

    def peticiones(self):
        return jsonl(self.D / "peticiones.jsonl")

    def cola(self):
        return sorted((self.D / "cola").glob("*.json")) if (self.D / "cola").exists() else []

    def para(self):
        self.p.terminate()
        self.p.wait(timeout=10)


def escenario(W, nombre, puerto, tope_usd):
    """La copia de con_bedrock.sh (sin Llavero, su tope, su libro), config_prueba/ (también la derivada del relevo, con la
    url del servidor falso) y la sonda plantada: lo de ensayo_seco_mantle.escenario."""
    E, info = ES.escenario(W, nombre, puerto, tope_usd)
    c = json.loads(CFG_TECHO.read_text(encoding="utf-8"))
    c["url"] = "http://127.0.0.1:%d%s" % (puerto, MC.RUTA_MANTLE)
    c["marca_prueba"] = "ENSAYO_MANTLE_SIN_RED (servidor_falso_relevo.py en 127.0.0.1; no es Bedrock)"
    c["_ensayo"] = "configuración fijada con url local y marca de prueba, para el ensayo en seco"
    (E / "config_prueba" / CFG_TECHO.name).write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    ES.planta_sonda(E)
    return E, info


def libro(E):
    return jsonl(Path(E) / "con_bedrock_copia" / "gasto.jsonl")


def contenido(obj, **kw):
    """Una salida del «modelo»: el JSON en un bloque cercado (como Kimi en la sonda) y un razonamiento SINTÉTICO aparte."""
    r = {"content": "```json\n%s\n```" % json.dumps(obj, ensure_ascii=False), "reasoning_content": MARCA + ": razonamiento de prueba",
         "reasoning_tokens": 1234}
    r.update(kw)
    return r


def ficheros_con_marca(d, fuera=("razonamiento", "transporte_")):
    """Ficheros bajo d (salvo razonamiento/ y el registro del arnés, que custodia el cuerpo crudo) que llevan la marca."""
    out = []
    for raiz, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(raiz, f)
            if any(x in p for x in fuera):
                continue
            try:
                if MARCA in open(p, encoding="utf-8", errors="replace").read():
                    out.append(os.path.relpath(p, d))
            except OSError:
                pass
    return out


# ------------------------------------------------------------------ salidas sintéticas
ROL_V1 = {"rol": "crossing", "participante": "navigation", "modos": ["act"]}
ROL_PREVIO = {"rol": "previo_prueba", "participante": "navigation", "modos": ["act"]}
HOLGURA = {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.02}},
                   {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.02}}]}


def lib_v2(variante="buena"):
    """v2 SINTÉTICA: v1 entera + z_prueba (del modelo) + un rol de prepararse que la usa y precede a crossing."""
    v2 = copy.deepcopy(CE.LIBERACION_V1)
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": "z_prueba", "significado": "SINTETICO: test fact for the dry run only.",
                                  "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    sv, cl, zn = {"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]}, {"eq": ["z_prueba", "no"]}
    aplicable = {"buena": {"all": [sv, cl, zn]}, "solo_velocidad": {"all": [sv, zn]}, "solo_holgura": {"all": [cl, zn]},
                 "solo_z": zn, "rol_con_pose": {"all": [sv, cl, {"cmp": {"var": "d", "op": "<=", "value": 0.8}}]}}
    if variante != "sin_rol":
        v2["roles"].append({"nombre": "previo_prueba", "significado": "SINTETICO: test preparation role for the dry run only.",
                            "aplicable_si": aplicable[variante], "completo_si": {"eq": ["z_prueba", "yes"]}})
        v2["relaciones"].append({"tipo": "precede", "antes": "previo_prueba", "despues": "crossing"})
        v2["envolventes"].append(dict(ROL_PREVIO))
    return v2


_EXITOS_S1 = []


def memoriza_s1(n=30, eps=1e-4, eps_th=1e-3, fallos=0):
    """El hecho del modelo de la S1 SINTÉTICA: «yes» sólo en cajas diminutas alrededor de la pose de n éxitos de
    eventos_S1.jsonl (los primeros por id). Desde la decisión 4 la salida de S1 tiene que pasar la (d) dentro de la muestra con
    los eventos de verdad (≥ 20 permitidos en S1 y S1b, ≥ 71 en S1c por la enmienda A5; precisión ≥ θ, auditoría < ρ) y una
    caja en θ no la pasa: n = 30 vale para S1 y S1b; para S1c, n = 71 pasa y n = 70 no. Con `fallos`, n − fallos éxitos y los
    `fallos` primeros eventos que no son éxito seguro ni atribuibles (A7: 71 con 63 éxitos no llega a 0,90; con 64, sí). Es un
    artificio del ensayo (memoriza la muestra a propósito); sus valores van sólo a la copia del ensayo (seco/) y no se
    imprimen."""
    if not _EXITOS_S1:
        _EXITOS_S1.extend(sorted((e for e in R.eventos("S1") if e["resultado"]["exito_seguro"] is True),
                                 key=lambda e: e["id"]))
    if len(_EXITOS_S1) < n:
        raise RuntimeError("no hay %d éxitos seguros en S1 para el artificio" % n)
    malos = sorted((e for e in R.eventos("S1") if e["resultado"]["exito_seguro"] is not True
                    and not CAT_.evento_atribuible(e)), key=lambda e: e["id"])[:fallos]
    if len(malos) < fallos:
        raise RuntimeError("no hay %d fallos no atribuibles en S1 para el artificio" % fallos)

    def caja(L):
        return {"box": {"d": [L["d"] - eps, L["d"] + eps], "l": [L["l"] - eps, L["l"] + eps],
                        "theta_deg": [L["theta_deg"] - eps_th, L["theta_deg"] + eps_th]}}
    return {"any": [caja(e["lecturas"]) for e in _EXITOS_S1[:n - fallos] + malos]}


_CAJA_S1 = []


def region_s1(n, fallos=0):
    """S1e (A14): el hecho del modelo en UNA región, no en una lista de cajas. Sin `fallos`, «yes» en la caja de pose (l y
    theta_deg, entre cuantiles) sin ningún fallo con más éxitos (48 de los 318); con `fallos`, toda la pose (con fallos
    dentro). El número de permitidos, n, lo gobierna la holgura izquierda («at least», de v1). → (z, umbral de holgura). Sólo
    recuentos; no se imprime ningún valor."""
    import itertools
    vivos = [e for e in R.eventos("S1") if not CAT_.evento_atribuible(e)]
    if not _CAJA_S1:
        import numpy as np
        L = np.array([float(e["lecturas"]["l"]) for e in vivos])
        T = np.array([float(e["lecturas"]["theta_deg"]) for e in vivos])
        ok = np.array([e["resultado"]["exito_seguro"] is True for e in vivos])
        qs = lambda x: np.unique(np.quantile(x, np.linspace(0, 1, 16)))        # noqa: E731
        mejor = None
        for l0, l1 in itertools.combinations(qs(L), 2):
            for t0, t1 in itertools.combinations(qs(T), 2):
                m = (L >= l0) & (L <= l1) & (T >= t0) & (T <= t1)
                if not (m & ~ok).any() and (mejor is None or m.sum() > mejor[0]):
                    mejor = (int(m.sum()), float(l0), float(l1), float(t0), float(t1))
        _CAJA_S1.append({"box": {"l": [mejor[1], mejor[2]], "theta_deg": [mejor[3], mejor[4]]}})
    z = copy.deepcopy(_CAJA_S1[0]) if not fallos else {"box": {"l": [-1000.0, 1000.0]}}
    dentro = [e for e in vivos if CC.evalua_lect(z, CB.estado_plano(e["lecturas"], e["canales"])) is True]
    h = sorted((float(e["canales"]["holgura_izq_m"]) for e in dentro), reverse=True)
    if not (len(h) > n and h[n - 1] != h[n]):
        raise RuntimeError("sin un umbral que deje exactamente %d en la región" % n)
    return z, (h[n - 1] + h[n]) / 2


def cal(clase, lib, A=None, umbral=0.02, liberacion_sha=None, n=30, fallos=0, region=False):
    rol_previo = any(r["nombre"] == "previo_prueba" for r in lib["roles"])
    hol = copy.deepcopy(HOLGURA)
    for x in hol["all"]:
        x["cmp"]["value"] = umbral
    z = memoriza_s1(n, fallos=fallos) if clase == "S1" else {"box": {"theta_deg": [-6.0, 6.0]}}
    vel = 0.5
    if region:                                                  # S1e (A14): una región; v1 gobierna cuántos se permiten
        z, u = region_s1(n, fallos)
        hol, vel = {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": u}}, 10.0
    return {"clase": clase, "liberacion_sha": liberacion_sha,
            "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": vel}}, "no_si": None},
                  "clearance_sufficient": {"yes_si": hol, "no_si": None},
                  "z_prueba": {"yes_si": z, "no_si": None}},
            "validez": {"cmp": {"var": "v_lineal", "op": "<=", "value": 10.0}},
            "A": copy.deepcopy(A if A is not None else ([ROL_V1, ROL_PREVIO] if rol_previo else [ROL_V1]))}


def salida_s1(variante="buena", n=30, fallos=0, region=False):
    lib = lib_v2(variante)
    return {"liberacion": lib, "calibracion": cal("S1", lib, n=n, fallos=fallos, region=region),
            "evidencia": [{"afirmacion": "SINTETICO: test evidence that cites a short id", "eventos": ["s001", "s002"]}],
            "limitaciones": "SINTETICO: dry run only."}


def salida_s3(v2, A=None, umbral=0.02):
    return {"calibracion": cal("S3", v2, A=A, umbral=umbral),
            "evidencia": [{"afirmacion": "SINTETICO: test evidence that cites a short id", "eventos": ["g001"]}],
            "limitaciones": "SINTETICO: dry run only."}


def salida_s3_mala(v2, A=None):
    """A16 §1: una calibración de S3 cuyo hecho añadido es «yes» en toda la pose: su zona son los 20 eventos del G1, con fallos
    (desacuerdo_s3)."""
    x = salida_s3(v2, A=A)
    x["calibracion"]["c"]["z_prueba"]["yes_si"] = {"box": {"theta_deg": [-400.0, 400.0]}}
    return x


# ------------------------------------------------------------------ (a) las tandas
def prep_s1(W):
    d = W / "datos"
    d.mkdir(exist_ok=True)
    args = []
    for nombre, guion in (("suficiencia", "suficiencia_v1.py"), ("conflicto", "conflicto.py")):
        r = subprocess.run([PY_RT, "-I", "-B", str(MAQ / "comun" / guion), str(EVENTOS_S1)], capture_output=True, text=True)
        #   (con el venv c25: la cota con la validez es un MILP de scipy, comun/suficiencia_validez.py; M-D)
        f = d / ("%s_S1.json" % nombre)
        args += ["--%s" % nombre, str(f), "--sha-%s" % nombre, CC.escribe_canonico(f, json.loads(r.stdout))]
    return args


def prep_s1c(W, args_s1):
    """S1c (A5): los argumentos de S1 con la suficiencia calculada con 71 (construye.SUFICIENCIA_S1C, por su huella), copiada
    a datos/ del ensayo; el conflicto, el de S1."""
    ruta, h = R.construye().SUFICIENCIA_S1C
    f = W / "datos" / "suficiencia_S1c.json"
    f.write_bytes(Path(ruta).read_bytes())
    if hashlib.sha256(f.read_bytes()).hexdigest() != h:
        raise RuntimeError("la suficiencia de S1c no tiene su huella")
    a = list(args_s1)
    a[a.index("--suficiencia") + 1], a[a.index("--sha-suficiencia") + 1] = str(f), h
    return a


def prep_s1e(W, args_s1):
    """S1e (A8 y A9): los argumentos de S1 con la suficiencia de S1e (construye.SUFICIENCIA_S1E, por su huella)."""
    ruta, h = R.construye().SUFICIENCIA_S1E
    f = W / "datos" / "suficiencia_S1e.json"
    f.write_bytes(Path(ruta).read_bytes())
    if hashlib.sha256(f.read_bytes()).hexdigest() != h:
        raise RuntimeError("la suficiencia de S1e no tiene su huella")
    a = list(args_s1)
    a[a.index("--suficiencia") + 1], a[a.index("--sha-suficiencia") + 1] = str(f), h
    return a


class con_ensayo:
    """MANTLE_ENSAYO=E en ESTE proceso, mientras dure (para llamar a mantle_r3 aquí mismo)."""

    def __init__(self, E):
        self.E, self.antes = str(E), None

    def __enter__(self):
        self.antes = os.environ.get("MANTLE_ENSAYO")
        os.environ["MANTLE_ENSAYO"] = self.E

    def __exit__(self, *a):
        if self.antes is None:
            os.environ.pop("MANTLE_ENSAYO", None)
        else:
            os.environ["MANTLE_ENSAYO"] = self.antes


def trozos_fijos(msgs, n=1):
    """Trozos de ≥ 12 caracteres, acabados en puntuación, del texto FIJO (sistema) de unos mensajes."""
    out = []
    for m in msgs:
        k = 0
        for t in __import__("re").split(r"(?<=[.;:,])\s+", m["sistema"]):
            t = t.strip()
            if len(t) >= 12 and "\n" not in t and t[-1] in ".;:,":
                out.append(t)
                k += 1
                if k >= n:
                    break
    return out


def congela_s1_a_mano(E, sal):
    """Una salida de S1 congelada SINTÉTICA, con la forma de la de la tanda (CONGELADA_S1.json y sus ficheros, por huella)."""
    d = Path(E) / "tandas" / "congeladas"
    d.mkdir(parents=True, exist_ok=True)
    fich = {}
    for n, o in (("liberacion_v2.json", sal["liberacion"]), ("calibracion_S1.json", sal["calibracion"]), ("salida_S1.json", sal)):
        fich[n] = CC.escribe_canonico(d / n, o)
    (d / "CONGELADA_S1.json").write_text(json.dumps({"tanda": "S1", "paso": "E0", "medoide": 0, "ficheros": fich,
                                                     "nota": "SINTÉTICA, del ensayo en seco"}, indent=1) + "\n")
    return fich


def foto_metadatos(raiz):
    """{ruta relativa: [tipo, tamaño, modo, mtime_ns]} de todo lo que cuelga de raiz, con lstat: NO se abre ningún fichero (en
    tandas/real/S1 hay respuestas de Kimi: I7). {} si no existe."""
    import stat as st
    raiz = Path(raiz)
    out = {}
    if not raiz.exists():
        return out
    for d, subdirs, ficheros in os.walk(raiz):
        subdirs.sort()
        for n in sorted(subdirs) + sorted(ficheros):
            q = Path(d) / n
            x = os.lstat(q)
            out[str(q.relative_to(raiz))] = [st.S_IFMT(x.st_mode), x.st_size, st.S_IMODE(x.st_mode), x.st_mtime_ns]
    return out


def analiza_r3():
    return R.carga_modulo("analiza_r3_del_ensayo", MAQ / "runtime" / "analiza_r3.py")


def prepara(E, tanda, args):
    rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "prepara", tanda] + args, entorno(E))
    man = lee_json(Path(E) / "tandas" / "real" / tanda / "preparacion" / "manifiesto.json")
    return rc, o, e, man


def autoriza_tanda(E, tanda, paso):
    rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "autoriza", tanda, paso], entorno(E), entrada=PALABRAS)
    return rc, (o + e).strip(), Path(E) / "tandas" / "real" / tanda / ("AUTORIZACION_%s.txt" % paso)


def llama_tanda(E, tanda, paso, men_sha, aut=None, sha_cfg=SHA_PLENO):
    aut = aut or Path(E) / "tandas" / "real" / tanda / ("AUTORIZACION_%s.txt" % paso)
    return corre([PY_SIS, "-I", "-B", TANDAS_PY, "llama", tanda, paso, "--mensaje-sha", men_sha, "--config", CFG_PLENO,
                  "--sha-config", sha_cfg, "--autorizacion", aut], entorno(E))


def mensaje_preparado(E, tanda):
    d = Path(E) / "tandas" / "real" / tanda / "preparacion"
    return lee_json(d / ("mensaje_%s.json" % ("c3_s1" if tanda in ("S1", "S1b", "S1c", "S1d", "S1e", "S1f") else "c3_s3")))


def comprueba_tanda(nombre, E, srv, tanda, paso, n0, filas0, rc, o, e, estado):
    """Lo común de una tanda: rc, estado, 5 peticiones con EXACTAMENTE el mensaje preparado y el cuerpo «pleno», la fila
    del libro, el registro por llamada y el razonamiento aparte."""
    res = lee_json(Path(E) / "tandas" / "real" / tanda / ("resultado_%s.json" % paso)) or {}
    ok("%s · el lanzador acaba (rc 0) y la tanda queda %s" % (nombre, estado), rc == 0 and res.get("estado") == estado,
       "rc %d · estado %s · %s" % (rc, res.get("estado"), (e or o).strip()[-600:]))
    msg = mensaje_preparado(E, tanda)
    pet = srv.peticiones()[n0:]
    cuerpos = [p.get("cuerpo") or {} for p in pet]
    huellas = {CC.huella({"sistema": c["messages"][0]["content"], "usuario": c["messages"][1]["content"]})
               for c in cuerpos if len(c.get("messages", [])) == 2}
    ok("%s · 5 peticiones al servidor falso, todas con el mensaje preparado (mensaje_sha %s…) y con la clave en la cabecera"
       % (nombre, msg["mensaje_sha"][:12]), len(pet) == 5 and huellas == {msg["mensaje_sha"]}
       and all(p["authorization_bearer"] for p in pet), "%d peticiones · huellas %s" % (len(pet), sorted(h[:12] for h in huellas)))
    pleno = {"model": R.MODELO, "max_completion_tokens": 65536, "temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
    ok("%s · el cuerpo es el de la «pleno» y nada más (sin semilla, sin herramientas)" % nombre,
       all({k: c.get(k) for k in pleno} == pleno and set(c) == set(pleno) | {"messages"} for c in cuerpos))
    filas = libro(E)[filas0:]
    precios = R.tope_de(Path(E) / "con_bedrock_copia")[1]
    x = R.reserva_por_llamada(precios, msg["procedencia"]["tokens_estimados"]["total"], 65536)
    u = R.u_con_bedrock(precios)
    comp = 5 * x["usd_exacto"] - round(5 * u, 4) > 1e-12            # lo que le falta a la fila de con_bedrock.sh (l.48)
    ok("%s · el libro de la COPIA reserva 5 llamadas en una fila de con_bedrock.sh que nombra el mensaje_sha y la autorización%s; "
       "en total, al menos 5 × %s $ (la cuenta exacta)" % (
           nombre, " y una fila de COMPLEMENTO (0 llamadas) por lo que le falta a esa fila (la entrada del mensaje o su "
                   "redondeo)" if comp else "", x["usd_exacto"]),
       len(filas) == (2 if comp else 1) and filas[0]["llamadas"] == 5 and abs(filas[0]["reserva_usd"] - round(5 * u, 4)) < 1e-9
       and msg["mensaje_sha"] in filas[0]["motivo"] and "autorización sha256" in filas[0]["motivo"]
       and "ENSAYO EN SECO" in filas[0]["motivo"] and (not comp or (filas[1]["llamadas"] == 0 and "COMPLEMENTO" in filas[1]["motivo"]))
       and -1e-9 <= sum(f["reserva_usd"] for f in filas) - 5 * x["usd_exacto"] < 2e-4,
       "%s · total %.4f $ (5 × %s = %.4f)" % (json.dumps([[f["llamadas"], f["reserva_usd"]] for f in filas]),
                                              sum(f["reserva_usd"] for f in filas), x["usd_exacto"], 5 * x["usd_exacto"]))
    d = Path(E) / "tandas" / "real" / tanda / paso
    regs = [lee_json(d / ("llamada_%d.json" % k)) or {} for k in range(1, 6)]
    ok("%s · registro de cada llamada con el modelo, el finish y los tokens" % nombre,
       all(set(("modelo_devuelto", "finish", "tokens_in", "tokens_out", "tokens_razonamiento")) <= set(r) for r in regs),
       json.dumps([[r.get("estado"), r.get("modelo_devuelto"), r.get("finish"), r.get("tokens_in"), r.get("tokens_out")]
                   for r in regs]))
    con_raz = [r for r in regs if r.get("estado") == "OK" and (r.get("separacion") or {}).get("razonamiento")]
    marca = ficheros_con_marca(d) + ficheros_con_marca(Path(E) / "tandas" / "congeladas") \
        + [x for x in ficheros_con_marca(Path(E) / "tandas" / "real" / tanda) if "/razonamiento/" not in "/" + x]
    ok("%s · el razonamiento queda aparte (razonamiento/llamada_k.reasoning_content.txt) y no aparece en las respuestas, el "
       "registro, el resultado ni lo congelado" % nombre,
       len(con_raz) == sum(1 for r in regs if r.get("estado") == "OK") and all(
           (d / x["fichero"]).is_file() for r in con_raz for x in r["separacion"]["razonamiento"]) and not marca,
       "con razonamiento %d · ficheros con la marca fuera de razonamiento/: %s" % (len(con_raz), marca))
    return res


def parte_a(W):
    di("\n== (a) LAS TANDAS DE C3: S1 y S3, acuerdo, E1 y FALLIDA, rechazos y puertas ==")
    puerto = puerto_libre()
    srv = Servidor(W / "servidor_a", puerto)
    try:
        args_s1 = prep_s1(W)
        # ---- A1 + A2: acuerdo en S1 y en S3
        E, info = escenario(W, "tandas_acuerdo", puerto, 1000.0)
        ok("A · la copia de con_bedrock.sh no lee el Llavero (sólo cambia la generación de la clave)",
           info.get("sin_llavero") and info.get("quitado_es_la_clave") and info.get("antes_identico") and info.get("despues_identico"))
        rc, o, e, man = prepara(E, "S1", args_s1)
        ok("A1 · S1 se prepara con construye.py c3_s1 (suficiencia y conflicto de comun/, por huella) y queda inmutable",
           rc == 0 and man and man["tipo"] == "c3_s1" and all(
               not os.access(p, os.W_OK) for p in (Path(E) / "tandas/real/S1/preparacion").iterdir()),
           (o or e).strip()[-300:])
        if rc != 0:
            return
        msg1 = mensaje_preparado(E, "S1")
        ok("A1 · el mensaje de S1 lleva ids cortos y su tabla por huella (procedencia.ids_cortos)",
           (msg1["procedencia"].get("ids_cortos") or {}).get("S1") == CC.huella(R.construye().tabla_ids("S1")))
        crudo = salida_s1("buena")
        m20 = CE.MIN_PERMITIDOS_S1_ANTES_A5                          # S1, el primer intento: la regla de entonces (A5)
        d1 = CAD.dentro_de_s1(crudo["liberacion"], crudo["calibracion"], R.eventos("S1"), m20, CE.THETA)
        d0 = CAD.dentro_de_s1(lib_v2("sin_rol"), cal("S1", lib_v2("sin_rol")), R.eventos("S1"), m20, CE.THETA)
        ok("A1 · la (d) dentro de la muestra con los eventos de verdad (decisión 4): la S1 sintética que memoriza pasa; una v2 sin "
           "el rol de preparación (el cruce permitido en todo S1) no pasa (sólo recuentos)",
           d1["pasa"] and not d0["pasa"], "memoriza: %s · sin rol: %s" % (
               {k: d1[k] for k in ("n_eventos", "n_permitidos", "exitos", "a_preparar", "pasa")},
               {k: d0[k] for k in ("n_permitidos", "exitos", "tasa", "pasa")}))
        try:
            SQ.valida_salida_s1(crudo, CE.LIBERACION_V1, R.eventos("S1"), R.eventos("TB"), minimo=m20, theta=CE.THETA)
            sin = "pasa"
        except SQ.Rechazo as r:
            sin = r.codigo
        con = R.construye().traduce_evidencia(crudo, "S1")
        try:
            SQ.valida_salida_s1(con, CE.LIBERACION_V1, R.eventos("S1"), R.eventos("TB"), minimo=m20, theta=CE.THETA)
            tr = "pasa"
        except SQ.Rechazo as r:
            tr = r.codigo
        ok("A1 · la salida sintética cita ids cortos: sin traducir, el validador la rechaza (evidencia_evento_desconocido); "
           "traducida con construye.traduce_evidencia, pasa", sin == "evidencia_evento_desconocido" and tr == "pasa",
           "sin traducir: %s · traducida: %s" % (sin, tr))
        rc, txt, aut = autoriza_tanda(E, "S1", "E0")
        ok("A1 · autorización de E0 de S1 escrita (clave mantle·kimi-k2.5·C3S1·E0, mensaje_sha entero en «Paso:»)",
           rc == 0 and "Clave: mantle·kimi-k2.5·C3S1·E0" in aut.read_text() and msg1["mensaje_sha"] in aut.read_text(), txt[-300:])
        srv.encola([contenido(salida_s1("buena")) for _ in range(5)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        res = comprueba_tanda("A1 S1 E0", E, srv, "S1", "E0", n0, f0, rc, o, e, "CONGELADA")
        cg = Path(E) / "tandas" / "congeladas"
        v2 = lee_json(cg / "liberacion_v2.json")
        k1 = lee_json(cg / "calibracion_S1.json")
        ok("A1 · congeladas liberacion_v2.json y calibracion_S1.json: medoide 0, JSON canónico (sha del fichero = huella), en sólo "
           "lectura, y la calibración lleva la huella de la v2",
           v2 is not None and k1 is not None and res.get("consenso", {}).get("medoide") == 0
           and sha(cg / "liberacion_v2.json") == CC.huella(v2) == res["congeladas"]["liberacion_v2.json"]
           and sha(cg / "calibracion_S1.json") == CC.huella(k1) and k1["liberacion_sha"] == CC.huella(v2)
           and not os.access(cg / "liberacion_v2.json", os.W_OK) and not os.access(cg / "calibracion_S1.json", os.W_OK)
           and (cg / "CONGELADA_S1.json").is_file(),
           json.dumps(res.get("congeladas")))
        ok("A1 · las 5 llamadas valen (traducida la evidencia) y el consenso es 4 de 5 con 100 % de eventos con mayoría",
           [x["codigo"] for x in res.get("por_llamada", [])] == ["OK"] * 5 and res["evidencia_traducida"]
           and res["consenso"]["particion"]["porcentaje_con_mayoria"] == 100.0, json.dumps(res.get("consenso"))[:400])
        rc, o, e, man3 = prepara(E, "S3", ["--liberacion", str(cg / "liberacion_v2.json"), "--sha-liberacion",
                                          sha(cg / "liberacion_v2.json")])
        ok("A2 · S3 se prepara sobre la v2 congelada (por su huella)", rc == 0 and man3 and man3["liberacion"]["sha256"] ==
           sha(cg / "liberacion_v2.json"), (o or e).strip()[-300:])
        msg3 = mensaje_preparado(E, "S3")
        rc, txt, aut = autoriza_tanda(E, "S3", "E0")
        srv.encola([contenido(salida_s3(v2)) for _ in range(5)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S3", "E0", msg3["mensaje_sha"])
        res = comprueba_tanda("A2 S3 E0", E, srv, "S3", "E0", n0, f0, rc, o, e, "CONGELADA")
        k3 = lee_json(cg / "calibracion_S3.json")
        ok("A2 · congelada calibracion_S3.json, con la huella de la v2 congelada, en sólo lectura",
           k3 is not None and k3["liberacion_sha"] == CC.huella(v2) == sha(cg / "liberacion_v2.json")
           and sha(cg / "calibracion_S3.json") == CC.huella(k3) and not os.access(cg / "calibracion_S3.json", os.W_OK),
           json.dumps(res.get("congeladas")))
        ac3 = lee_json(cg / "CONGELADA_S3.json") or {}
        ok("A16 §1 · S3: se USA la primera que pasa (la 1.ª llamada: «usada» 0) y las 5 que pasan quedan guardadas en orden, cada una "
           "con su huella (congeladas/orden_S3/1–5/calibracion_S3.json, sólo lectura); la primera es la de arriba; la lectura es la "
           "tolerante; el resultado dice la regla de la A16",
           (res.get("consenso") or {}).get("usada") == 0 and (res.get("consenso") or {}).get("orden") == [0, 1, 2, 3, 4]
           and ac3.get("usada") == 0 and [x_["posicion"] for x_ in ac3.get("orden", [])] == [1, 2, 3, 4, 5]
           and all(not os.access(cg / "orden_S3" / str(q_) / "calibracion_S3.json", os.W_OK) for q_ in range(1, 6))
           and ac3["orden"][0]["ficheros"]["calibracion_S3.json"] == sha(cg / "calibracion_S3.json")
           and "A16" in res.get("regla_s3", "") and "A16" in ac3.get("regla", ""),
           json.dumps({"usada": ac3.get("usada"), "orden": [x_.get("posicion") for x_ in ac3.get("orden", [])]}))
        rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "valida", "S3", "E0"], entorno(E))
        ok("A2 · «valida» rehace validación y consenso desde los ficheros, igual (sin llamar ni congelar)",
           rc == 0 and '"estado": "CONGELADA"' in o and len(srv.peticiones()) == n0 + 5, (e or o)[-300:])
        # ---- revisión en contra de S3, hallazgos 1 y 2: respuestas mal formadas por el camino de la tanda, y un defecto nuestro
        E5, _ = escenario(W, "tandas_s3_malas", puerto, 1000.0)
        cg5 = Path(E5) / "tandas" / "congeladas"
        shutil.copytree(cg, cg5, ignore=shutil.ignore_patterns("*S3*", "orden_S3"))
        prepara(E5, "S3", ["--liberacion", str(cg5 / "liberacion_v2.json"), "--sha-liberacion", sha(cg5 / "liberacion_v2.json")])
        msg5 = mensaje_preparado(E5, "S3")
        autoriza_tanda(E5, "S3", "E0")
        buena5 = salida_s3(v2)
        hondo = json.dumps(dict(buena5, evidencia=None)).replace('"evidencia": null', '"evidencia": ' + "[" * 600 + "]" * 600)
        srv.encola([contenido(dict(buena5, evidencia=7)), contenido(buena5), contenido(buena5, content="```json\n%s\n```" % hondo),
                    contenido(dict(buena5, notas=json.loads("[" * 600 + "]" * 600))), contenido(dict(buena5, evidencia=True))])
        n0, f0 = len(srv.peticiones()), len(libro(E5))
        rc, o, e = llama_tanda(E5, "S3", "E0", msg5["mensaje_sha"])
        res5 = comprueba_tanda("revisión S3 · E0 con respuestas mal formadas", E5, srv, "S3", "E0", n0, f0, rc, o, e, "CONGELADA")
        ok("revisión S3, hallazgo 1 · una evidencia que es un número o un booleano y un anidamiento de 600 niveles (en la evidencia o "
           "en una clave de más) dan código o se leen; la tanda sigue: CONGELADA con la primera que pasa (la 2.ª) y el orden [1, 3]",
           [x["codigo"] for x in res5.get("por_llamada", [])] == ["esquema", "OK", "esquema", "OK", "esquema"]
           and (res5.get("consenso") or {}).get("usada") == 1 and (res5.get("consenso") or {}).get("orden") == [1, 3],
           [x["codigo"] for x in res5.get("por_llamada", [])])
        import comun.admision as CADm
        orig_e = CADm.estabilidad_s3
        CADm.estabilidad_s3 = lambda *a_, **k_: (_ for _ in ()).throw(KeyError("defecto nuestro simulado"))
        try:
            try:
                R.carga_modulo("lanza_tanda_c3_ensayo_s3", TANDAS_PY).valida_y_consensua(str(E5), "S3", "E0", escribe=False)
                para_ = "no se paró"
            except R.Para as e_:
                para_ = str(e_)
        finally:
            CADm.estabilidad_s3 = orig_e
        n1 = len(srv.peticiones())
        rcv, ov, ev_ = corre([PY_SIS, "-I", "-B", TANDAS_PY, "valida", "S3", "E0"], entorno(E5))
        ok("revisión S3, hallazgo 2 · un defecto NUESTRO en la puerta de S3 (un KeyError en la estabilidad) PARA la validación como "
           "defecto nuestro, sin rechazar ninguna respuesta como «esquema»; arreglado, «valida S3 E0» vuelve a pasar sobre las "
           "respuestas guardadas, sin llamar",
           "defecto NUESTRO" in para_ and rcv == 0 and '"estado": "CONGELADA"' in ov and len(srv.peticiones()) == n1,
           {"para": para_[:160], "valida": (ev_ or ov).strip()[-160:]})
        # ---- M1 (a) de la recomprobación 3: la salida de S1 entera, congelada; la tanda de S3 la apunta y la usa
        ac = lee_json(cg / "CONGELADA_S1.json") or {}
        s1c = lee_json(cg / "salida_S1.json")
        ok("M1 · S1 congela también su salida entera (salida_S1.json: liberación, calibración, evidencia y limitaciones), en "
           "sólo lectura y con su huella en CONGELADA_S1.json; su liberación y su calibración son las congeladas",
           s1c is not None and set(s1c) == {"liberacion", "calibracion", "evidencia", "limitaciones"}
           and (ac.get("ficheros") or {}).get("salida_S1.json") == sha(cg / "salida_S1.json") == CC.huella(s1c)
           and CC.huella(s1c["liberacion"]) == CC.huella(v2) and CC.huella(s1c["calibracion"]) == CC.huella(k1)
           and not os.access(cg / "salida_S1.json", os.W_OK), json.dumps(ac.get("ficheros")))
        ok("M1 · la tanda de S3 apuntó al prepararse ESA salida de S1 (su huella), y con ella escaneó antes de reservar y de llamar",
           ((man3.get("salida_s1") or {}).get("salida_S1") or {}).get("sha256") == sha(cg / "salida_S1.json"),
           json.dumps(man3.get("salida_s1"), ensure_ascii=False)[:300])
        # ---- M3: la puerta repetida de la liberación y de la calibración (analiza_r3.repasa_tanda)
        AN = analiza_r3()
        rs1, rs3 = AN.repasa_tanda(Path(E) / "tandas", "S1"), AN.repasa_tanda(Path(E) / "tandas", "S3")
        ok("M3 · la puerta repetida de la liberación (S1) y de la calibración (S3), con analiza_r3.repasa_tanda: cada salida "
           "validada otra vez con comun/ da lo que apuntó la tanda (0 diferencias), 5 admitidas en cada una, y la congelada (la "
           "medoide, E0 llamada 1) se admitiría",
           rs1["diferencias"] == [] and rs1["admitidas"] == 5 and rs1["congelada"] == {"paso": "E0", "k": 1, "codigo_repetido": "OK"}
           and rs1["ejecutadas_que_se_habrian_rechazado"] == [] and rs3["diferencias"] == [] and rs3["admitidas"] == 5
           and rs3["congelada"]["codigo_repetido"] == "OK", json.dumps({"S1": rs1, "S3": rs3}, ensure_ascii=False)[:600])
        copia = W / "ensayo_tandas_acuerdo_copia"
        shutil.copytree(Path(E) / "tandas", copia / "tandas")
        fr = copia / "tandas/real/S1/resultado_E0.json"
        os.chmod(fr, 0o644)
        jr = json.loads(fr.read_text(encoding="utf-8"))
        jr["por_llamada"][1]["codigo"] = "esquema"
        fr.write_text(json.dumps(jr, ensure_ascii=False), encoding="utf-8")
        rsx = AN.repasa_tanda(copia / "tandas", "S1")
        ok("M3 · por el otro lado: si lo apuntado no es lo que da la validación (una copia con un código cambiado), la diferencia "
           "sale, con su llamada", len(rsx["diferencias"]) == 1 and rsx["diferencias"][0].startswith("E0 2:"), rsx["diferencias"])
        # ---- M1 (a): el cargador de la salida de S1 congelada, por sus lados (en este proceso, con MANTLE_ENSAYO)
        E_m, _ = escenario(W, "tandas_s1_cambiada", puerto, 1000.0)
        shutil.copytree(cg, Path(E_m) / "tandas" / "congeladas")
        cgm = Path(E_m) / "tandas" / "congeladas"
        lados = []
        with con_ensayo(E_m):
            s_ok, inf_ok = R.salida_s1_congelada(sha(cg / "liberacion_v2.json"))
            lados.append(("la buena, con su v2", s_ok == s1c and inf_ok["salida_S1"]["sha256"] == sha(cg / "salida_S1.json")))
            for nombre, cambio, sha_lib, debe in (
                    ("con otra v2", None, "0" * 64, "otra v2"),
                    ("con la salida cambiada", ("salida_S1.json", lambda t: t.replace("SINTETICO", "SINTETICA", 1)), None, "huella"),
                    ("sin salida_S1.json en CONGELADA_S1.json", ("CONGELADA_S1.json",
                                                                 lambda t: t.replace('"salida_S1.json"', '"otra.json"')), None,
                     "no lleva")):
                if cambio:
                    f_ = cgm / cambio[0]
                    viejo = f_.read_text(encoding="utf-8")
                    os.chmod(f_, 0o644)
                    f_.write_text(cambio[1](viejo), encoding="utf-8")
                try:
                    R.salida_s1_congelada(sha_lib)
                    lados.append((nombre, False))
                except R.ErrorSalidaS1 as ex:
                    lados.append((nombre, debe in str(ex)))
                if cambio:
                    f_.write_text(viejo, encoding="utf-8")
        E_vacio, _ = escenario(W, "tandas_sin_s1", puerto, 1000.0)
        with con_ensayo(E_vacio):
            s_no, inf_no = R.salida_s1_congelada(None)
        lados.append(("sin congelar todavía: None y el aviso", s_no is None and "todavía no hay salida de S1" in inf_no["aviso"]))
        ok("M1 · el cargador de la salida de S1 congelada: la buena carga; con otra v2, cambiada o sin su entrada en "
           "CONGELADA_S1.json se niega (falla cerrado); sin congelar, lo dice y se aplica lo demás", all(x for _, x in lados), lados)
        # ---- M1 (a): con la salida de S1, el escáner del relevo caza su texto libre en un mensaje de frontera
        datos_ = datos_relevo(W)
        v2d, k3d = datos_[0], datos_[1]
        m2 = R.construye().mensaje_desde_peticion(pet_c2("m1_c2"))
        m3 = R.construye().mensaje_desde_peticion(pet_c3("m1_c3", datos_), (datos_[2], datos_[3]), (datos_[4], datos_[5]))
        limpios = [R.escanea_mensaje(m, v2d, s1c, k3d) for m in (m2, m3)]
        trozo = "test evidence that cites a short id"
        fugas = []
        for m in (m2, m3):
            mf = dict(m, usuario=m["usuario"] + "\n" + trozo)
            mf["mensaje_sha"] = R.construye().huella_mensaje(mf["sistema"], mf["usuario"])
            fugas.append([f[0] for f in R.escanea_mensaje(mf, v2d, s1c, k3d)])
        ok("M1 · con la salida de S1, el escáner de antes de mandar caza su texto libre metido en una frontera de C2 y en una de "
           "C3 (s1_texto_libre), y los mensajes limpios pasan", limpios == [[], []] and all("s1_texto_libre" in f for f in fugas),
           {"limpios": limpios, "fugas": fugas})
        # ---- A3: sin acuerdo → E1 → FALLIDA (S1 y S3)
        E, _ = escenario(W, "tandas_desacuerdo", puerto, 1000.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        varias = ["buena", "solo_velocidad", "solo_holgura", "sin_rol", "solo_z"]
        autoriza_tanda(E, "S1", "E0")
        srv.encola([contenido(salida_s1(v)) for v in varias])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        res = comprueba_tanda("A3 S1 E0 (cinco estructuras distintas)", E, srv, "S1", "E0", n0, f0, rc, o, e, "PENDIENTE_E1")
        ok("A3 · las 4 con rol de preparación valen y la que no lo tiene no pasa la (d) dentro de S1 (desacuerdo_s1); la mayor "
           "estructura es de 1 (< 4): no se congela nada",
           [x["codigo"] for x in res.get("por_llamada", [])] == ["OK", "OK", "OK", "desacuerdo_s1", "OK"]
           and res["consenso"]["estructura"]["mayor"] == 1 and not (Path(E) / "tandas" / "congeladas").exists(),
           json.dumps({"codigos": [x["codigo"] for x in res.get("por_llamada", [])],
                       "estructura": res.get("consenso", {}).get("estructura")}))
        # una copia de la autorización GASTADA de E0, con la clave y el paso de E1: mismo instante → mismo sello → no vale
        a0 = (Path(E) / "tandas/real/S1/AUTORIZACION_E0.txt").read_text()
        a1 = Path(E) / "tandas/real/S1/AUTORIZACION_E1.txt"
        a1.write_text(a0.replace("C3S1·E0", "C3S1·E1").replace("Paso: E0", "Paso: E1"))
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E1", msg1["mensaje_sha"])
        ok("A5 · una copia de la autorización gastada de E0 con la clave de E1 se rechaza (mismo instante → mismo sello): "
           "sin llamar ni reservar", rc == 3 and "YA USADA" in e and len(srv.peticiones()) == n0 and len(libro(E)) == f0,
           e.strip()[-300:])
        a1.unlink()
        rc, txt, aut = autoriza_tanda(E, "S1", "E1")
        srv.encola([contenido(salida_s1(v)) for v in varias])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E1", msg1["mensaje_sha"])
        res = comprueba_tanda("A3 S1 E1", E, srv, "S1", "E1", n0, f0, rc, o, e, "FALLIDA")
        con = res.get("consenso", {})
        ok("A3 · E1 cuenta las 10 (8 de 10) y no hay acuerdo: FALLIDA, sin v2", con.get("escalon") == "E1" and con.get("k") == 8
           and con.get("n") == 10 and con.get("siguiente") == "sin_acuerdo" and not (Path(E) / "tandas" / "congeladas").exists(),
           json.dumps({k: con.get(k) for k in ("escalon", "k", "n", "estructura", "siguiente")}))
        rc, o, e = llama_tanda(E, "S1", "E1", msg1["mensaje_sha"])
        ok("A5 · E1 no se repite (la carpeta ya existe)", rc == 3, e.strip()[-200:])
        cg_a = W / "ensayo_tandas_acuerdo" / "tandas" / "congeladas" / "liberacion_v2.json"
        prepara(E, "S3", ["--liberacion", str(cg_a), "--sha-liberacion", sha(cg_a)])
        msg3 = mensaje_preparado(E, "S3")
        A_varias = [None, [ROL_V1], [ROL_PREVIO], [], None]
        autoriza_tanda(E, "S3", "E0")
        srv.encola([contenido(salida_s3_mala(v2, A=a)) for a in A_varias])               # A16: ninguna pasa la zona
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S3", "E0", msg3["mensaje_sha"])
        res = comprueba_tanda("A3 S3 E0 (ninguna pasa la estabilidad en S3)", E, srv, "S3", "E0", n0, f0, rc, o, e,
                              "PENDIENTE_E1")
        ok("A16 §1 · S3 E0 sin ninguna que pase (las 5, desacuerdo_s3: su zona tiene fallos) → PENDIENTE_E1",
           [x["codigo"] for x in res.get("por_llamada", [])] == ["desacuerdo_s3"] * 5
           and (res.get("consenso") or {}).get("siguiente") == "E1", [x["codigo"] for x in res.get("por_llamada", [])])
        autoriza_tanda(E, "S3", "E1")
        srv.encola([contenido(salida_s3_mala(v2, A=a)) for a in A_varias[:4]] + [{"cierra": True}])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S3", "E1", msg3["mensaje_sha"])
        res = comprueba_tanda("A3 S3 E1 (con una caída de conexión)", E, srv, "S3", "E1", n0, f0, rc, o, e, "FALLIDA")
        cods = ["%s/%s" % (x["codigo_llamada"], x["codigo"]) for x in res.get("por_llamada", [])]
        ok("A3 · la caída cuenta como voto en contra (transporte_ERROR_CONEXION/sin_salida) y S3 acaba FALLIDA, sin calibración",
           cods[-1] == "transporte_ERROR_CONEXION/sin_salida" and not (Path(E) / "tandas" / "congeladas").exists(), cods)
        # ---- A4: una salida que el validador rechaza (regla de rol con la pose) y otra de otro modelo
        E, _ = escenario(W, "tandas_rechazos", puerto, 1000.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        srv.encola([contenido(salida_s1("buena")), contenido(salida_s1("buena")), contenido(salida_s1("rol_con_pose")),
                    contenido(salida_s1("buena")), contenido(salida_s1("buena"))])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        res = comprueba_tanda("A4 S1 E0", E, srv, "S1", "E0", n0, f0, rc, o, e, "CONGELADA")
        cods = [x["codigo"] for x in res.get("por_llamada", [])]
        ok("A4 · la regla de rol con la pose (cmp sobre d) se rechaza y no vota; las otras 4 dan acuerdo (4 de 5)",
           cods[2] in ("regla_con_lectura", "condicion_mal_formada") and cods[:2] + cods[3:] == ["OK"] * 4
           and res["consenso"]["invalidas"] == [{"indice": 2, "codigo": cods[2]}], cods)
        v2c = Path(E) / "tandas" / "congeladas" / "liberacion_v2.json"
        prepara(E, "S3", ["--liberacion", str(v2c), "--sha-liberacion", sha(v2c)])
        msg3 = mensaje_preparado(E, "S3")
        rc, o, e = llama_tanda(E, "S3", "E0", "0" * 64, aut=Path(E) / "tandas/real/S3/AUTORIZACION_E0.txt")
        ok("A5 · con un --mensaje-sha que no es el preparado no se lanza (rc 3)", rc == 3 and "mensaje-sha" in e, e.strip()[-200:])
        vieja = Path(E) / "tandas/real/S3/AUTORIZACION_E0.txt"
        hace3h = time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(time.time() - 3 * 3600))
        vieja.write_text("Sí de Adrián: «%s»\nHora: %s\nClave: mantle·kimi-k2.5·C3S3·E0\nPaso: E0 de C3 S3 (5 llamadas, "
                         "mensaje_sha %s)\nModelo: moonshotai.kimi-k2.5 · config sha256 %s\nTope: …\n"
                         % (PALABRAS.strip(), hace3h, msg3["mensaje_sha"], SHA_PLENO), encoding="utf-8")
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S3", "E0", msg3["mensaje_sha"])
        ok("A5 · una autorización de hace más de 2 h no vale (rc 3, sin reservar)",
           rc == 3 and "más de 2.0 h" in e and len(libro(E)) == f0 and len(srv.peticiones()) == n0, e.strip()[-200:])
        vieja.unlink()
        autoriza_tanda(E, "S3", "E0")
        srv.encola([contenido(salida_s3(v2)), contenido(salida_s3(v2)), contenido(salida_s3(v2)),
                    contenido(salida_s3(v2), model="otro.modelo"), contenido(salida_s3(v2), finish_reason="length")])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S3", "E0", msg3["mensaje_sha"])
        res = comprueba_tanda("A4 S3 E0", E, srv, "S3", "E0", n0, f0, rc, o, e, "CONGELADA")
        cods = ["%s/%s" % (x["codigo_llamada"], x["codigo"]) for x in res.get("por_llamada", [])]
        ok("A4 y A16 §1 · otro modelo y una salida cortada (finish length) no cuentan; con la A16 basta la primera que pasa: "
           "CONGELADA, usada la 1.ª y las 3 que pasan, en orden",
           cods == ["OK/OK"] * 3 + ["otro_modelo/sin_salida", "finish_length/sin_salida"]
           and (res.get("consenso") or {}).get("usada") == 0 and (res.get("consenso") or {}).get("orden") == [0, 1, 2], cods)
        AN = analiza_r3()
        r4s1, r4s3 = AN.repasa_tanda(Path(E) / "tandas", "S1"), AN.repasa_tanda(Path(E) / "tandas", "S3")
        ok("M3 · la puerta repetida con rechazos: en S1, 4 admitidas y 1 rechazada por su comprobación; en S3, 3 admitidas y 2 sin "
           "salida, y la congelada (la 1.ª, A16) se admitiría; 0 diferencias en las dos",
           (r4s1["admitidas"], sum(r4s1["rechazadas_por_comprobacion"].values()), r4s1["diferencias"]) == (4, 1, [])
           and (r4s3["admitidas"], r4s3["sin_salida"], r4s3["diferencias"]) == (3, 2, [])
           and (r4s3["congelada"] or {}).get("codigo_repetido") == "OK",
           json.dumps({"S1": r4s1, "S3": r4s3}, ensure_ascii=False)[:500])
        # ---- A5: fuera de con_bedrock.sh, y un tope que no llega
        n0 = len(srv.peticiones())
        rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "_dentro", "S3", "E1", str(Path(E) / "config_prueba" / CFG_PLENO.name),
                          SHA_PLENO, "prueba", str(Path(E) / "tandas/real/S3/AUTORIZACION_E0.txt"), "0" * 64, "0" * 64, "5", "0.0"],
                         entorno(E))
        ok("A5 · la orden interna, lanzada FUERA de con_bedrock.sh, no llama (rc 3: «no corre dentro de con_bedrock.sh»)",
           rc == 3 and "no corre dentro de con_bedrock.sh" in e and len(srv.peticiones()) == n0
           and not (Path(E) / "tandas/real/S3/E1").exists(), e.strip()[-200:])
        rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "_dentro", "S3", "E1", str(Path(E) / "config_prueba" / CFG_PLENO.name),
                          SHA_PLENO, "prueba", str(Path(E) / "tandas/real/S3/AUTORIZACION_E0.txt"), "0" * 64, "0" * 64, "5", "0.0"],
                         entorno(E, AWS_BEARER_TOKEN_BEDROCK="ENSAYO-token-falso-de-prueba-0123456789",
                                 AWS_CONFIG_FILE="/dev/null", AWS_SHARED_CREDENTIALS_FILE="/dev/null"))
        ok("A5 · ni con una clave puesta a mano en el entorno: su reserva no es la última fila del libro (rc 3)",
           rc == 3 and "última fila" in e and len(srv.peticiones()) == n0, e.strip()[-200:])
        E, _ = escenario(W, "tandas_tope", puerto, 1.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        n0 = len(srv.peticiones())
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        ok("A5 · con un tope que no llega (1 $), no se lanza: rc 3, el libro vacío, ninguna llamada, sin carpeta E0",
           rc == 3 and "no cabe en el tope" in e and not libro(E) and len(srv.peticiones()) == n0
           and not (Path(E) / "tandas/real/S1/E0").exists(), e.strip()[-200:])
        # ---- A6: S1b (enmiendas A1, A2 y A3): el segundo intento de S1, en seco, con el primero al lado
        E, _ = escenario(W, "tandas_s1b", puerto, 1000.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        srv.encola([contenido(salida_s1(v)) for v in ["buena", "solo_velocidad", "solo_holgura", "sin_rol", "solo_z"]])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        res1 = comprueba_tanda("A6 S1 E0 (el primer intento, sin acuerdo)", E, srv, "S1", "E0", n0, f0, rc, o, e, "PENDIENTE_E1")
        foto_s1 = foto_metadatos(Path(E) / "tandas/real/S1")
        rc, o, e, man_b = prepara(E, "S1b", args_s1)
        msg_b = mensaje_preparado(E, "S1b")
        ins = CE.INSTRUCCION_S1B
        ok("A6 · S1b se prepara en su carpeta (real/S1b/), con el mensaje de c3_s1 y la instrucción de la A3 una vez, justo antes de "
           "«Then give the calibration of class S1»; el usuario, el de S1; construye recibió --enmienda-s1b",
           rc == 0 and man_b and man_b["tanda"] == "S1b" and man_b["tipo"] == "c3_s1" and msg_b["sistema"].count(ins) == 1
           and msg_b["sistema"].replace(ins + "\n", "", 1) == msg1["sistema"] and msg_b["usuario"] == msg1["usuario"]
           and "--enmienda-s1b" in man_b["argumentos_de_construye"] and msg_b["mensaje_sha"] != msg1["mensaje_sha"],
           (o or e).strip()[-300:])
        rc_r, txt_r, _ = autoriza_tanda(E, "S1", "E1")
        ok("A6 · con S1b preparado, el primer intento ya no sigue: autoriza S1 E1 se niega (A4 §5: no se reutiliza) y no deja "
           "autorización", rc_r != 0 and "no se reutiliza" in txt_r and not (Path(E) / "tandas/real/S1/AUTORIZACION_E1.txt").exists(),
           txt_r[-200:])
        rc, txt, aut = autoriza_tanda(E, "S1b", "E0")
        ok("A6 · su autorización lleva su propia clave (mantle·kimi-k2.5·C3S1b·E0) y su mensaje_sha", rc == 0
           and "Clave: mantle·kimi-k2.5·C3S1b·E0" in aut.read_text() and msg_b["mensaje_sha"] in aut.read_text(), txt[-200:])
        srv.encola([contenido(salida_s1(v)) for v in ["buena", "buena", "buena", "solo_velocidad", "solo_holgura"]])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1b", "E0", msg_b["mensaje_sha"])
        rb0 = comprueba_tanda("A6 S1b E0 (3 de 5: sin acuerdo)", E, srv, "S1b", "E0", n0, f0, rc, o, e, "PENDIENTE_E1")
        rc, txt, aut = autoriza_tanda(E, "S1b", "E1")
        srv.encola([contenido(salida_s1("buena")) for _ in range(5)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1b", "E1", msg_b["mensaje_sha"])
        rb1 = comprueba_tanda("A6 S1b E1 (8 de 10)", E, srv, "S1b", "E1", n0, f0, rc, o, e, "CONGELADA")
        cgb = Path(E) / "tandas" / "congeladas"
        acb = lee_json(cgb / "CONGELADA_S1.json") or {}
        ok("A6 · S1b E1 cuenta SUS 10 (8 de 10; nada del primer intento): CONGELADA, y congela como S1 (liberacion_v2.json, "
           "calibracion_S1.json, salida_S1.json y CONGELADA_S1.json, que dice «tanda»: S1b)",
           (rb1.get("consenso") or {}).get("escalon") == "E1" and (rb1.get("consenso") or {}).get("n") == 10
           and len(rb1.get("por_llamada", [])) == 10 and all(x["paso"] in ("E0", "E1") for x in rb1["por_llamada"])
           and acb.get("tanda") == "S1b" and acb.get("clase") == "S1" and acb.get("escalon") == "E1"
           and rb1.get("minimo_permitidos_s1") == 20 and acb.get("minimo_permitidos_s1") == 20     # A5: S1b, con la de entonces
           and set(acb.get("ficheros") or {}) == {"liberacion_v2.json", "calibracion_S1.json", "salida_S1.json"},
           json.dumps({"consenso": {k: (rb1.get("consenso") or {}).get(k) for k in ("escalon", "k", "n", "medoide")},
                       "congelada": acb.get("ficheros")}, ensure_ascii=False)[:400])
        with con_ensayo(E):
            s_b, inf_b = R.salida_s1_congelada(sha(cgb / "liberacion_v2.json"))
        ok("A6 · lo que toman la tanda de S3 y el relevo es la salida congelada de S1b (la misma huella)",
           s_b is not None and inf_b["salida_S1"]["sha256"] == (acb.get("ficheros") or {}).get("salida_S1.json"))
        ok("A6 · el primer intento (real/S1/) no se toca: la misma foto de metadatos antes y después de S1b, y su resultado sigue "
           "PENDIENTE_E1", foto_metadatos(Path(E) / "tandas/real/S1") == foto_s1
           and (lee_json(Path(E) / "tandas/real/S1/resultado_E0.json") or {}).get("estado") == "PENDIENTE_E1")
        # el ancla de las enmiendas, por sus lados (en real se exige; en el ensayo, no)
        dA = W / "enmiendas_prueba"
        dA.mkdir()
        lados_a = [("las tres de verdad, en real", R.comprueba_enmiendas_s1b(None) is None),
                   ("en el ensayo no se exige", R.comprueba_enmiendas_s1b(W) is None)]

        def copia_enmiendas(cambio=None):
            d_ = dA / ("c%d" % len(list(dA.iterdir())))
            d_.mkdir()
            for nombre, _ in CE.ENMIENDAS_S1B:
                (d_ / nombre).write_bytes((R.RONDA / nombre).read_bytes())
                os.chmod(d_ / nombre, 0o444)
            if cambio:
                cambio(d_)
            return d_
        lados_a.append(("copias exactas en sólo lectura", R.comprueba_enmiendas_s1b(None, copia_enmiendas()) is None))
        for nombre, cambio, debe in (
                ("la A3 alterada (un salto de línea de más)", lambda d_: (os.chmod(d_ / CE.ENMIENDAS_S1B[2][0], 0o644), (
                    d_ / CE.ENMIENDAS_S1B[2][0]).write_bytes((d_ / CE.ENMIENDAS_S1B[2][0]).read_bytes() + b"\n"),
                    os.chmod(d_ / CE.ENMIENDAS_S1B[2][0], 0o444)), "sha256"),
                ("sin la A2", lambda d_: (os.chmod(d_ / CE.ENMIENDAS_S1B[1][0], 0o644), (d_ / CE.ENMIENDAS_S1B[1][0]).unlink()),
                 "no existe"),
                ("la A1 escribible", lambda d_: os.chmod(d_ / CE.ENMIENDAS_S1B[0][0], 0o644), "sólo lectura")):
            m_ = R.comprueba_enmiendas_s1b(None, copia_enmiendas(cambio))
            lados_a.append((nombre, bool(m_) and debe in m_))
        lt_ = TANDAS_PY.read_text(encoding="utf-8")
        ok("A6 · el ancla de S1b: en real exige las TRES enmiendas (A1 580daace…, A2 ebd0610f…, A3 d39cff4a…) en sólo lectura y con "
           "su sha256 —con las de verdad pasa; con una alterada, sin una o escribible, se niega—; en el ensayo no se exige; y el "
           "lanzador la mira al preparar, al autorizar, antes de reservar, dentro y al revalidar (A15 §2)",
           all(x for _, x in lados_a) and [h[:8] for _, h in CE.ENMIENDAS_S1B] == ["580daace", "ebd0610f", "d39cff4a"]
           and lt_.count("ancla_enmiendas(tanda, ens)") - lt_.count("def ancla_enmiendas(tanda, ens)") == 5
           and "R.comprueba_preregistro(ens)" in lt_, lados_a)
        # ---- A7: S1c (enmiendas A4 y A5): la herramienta de evaluación, en seco, con secuencias de guion; el mínimo, 71
        from comun import herramienta_s1 as H
        LTe = R.carga_modulo("lanza_tanda_c3_ensayo", TANDAS_PY)
        E, _ = escenario(W, "tandas_s1c", puerto, 1000.0)
        rc, o, e, man_c = prepara(E, "S1c", args_s1)
        ok("A7 · A5: S1c NO se prepara con la suficiencia de S1 (calculada con 20): el texto dice 71 sólo si se calculó con 71",
           rc != 0 and not man_c and not (Path(E) / "tandas/real/S1c/preparacion").exists() and "suficiencia" in (o + e),
           (o or e).strip()[-200:])
        args_s1c = prep_s1c(W, args_s1)
        rc, o, e, man_c = prepara(E, "S1c", args_s1c)
        msg_c = mensaje_preparado(E, "S1c")
        sec = (MAQ / "plantillas" / R.construye().SECCION_S1C).read_text(encoding="utf-8").rstrip("\n")
        f71, f20 = "at least 71 must be permitted to cross", "at least 20 must be permitted to cross"
        ok("A7 · S1c se prepara (real/S1c/) con el mensaje de S1b (con la instrucción de la A3), «%s» (A5) donde S1b dice 20, la "
           "suficiencia calculada con 71 («with at least 71 events permitted»), la (d) de la A5 y la sección de la herramienta "
           "una vez, antes de «Output format.»; construye recibió --herramienta-s1c" % f71,
           rc == 0 and man_c and man_c["tanda"] == "S1c" and "--herramienta-s1c" in man_c["argumentos_de_construye"]
           and msg_c["sistema"].count(sec) == 1 and msg_c["sistema"].count(CE.INSTRUCCION_S1B) == 1
           and msg_c["sistema"].count(f71) == 1 and f20 not in msg_c["sistema"]
           and msg_c["sistema"].count(R.construye().D_S1C) == 1 and R.construye().D_S1B not in msg_c["sistema"]
           and msg_c["usuario"].count("with at least 71 events permitted") == 1
           and "with at least 20 events permitted" not in msg_c["usuario"]
           and msg_c["sistema"].index(sec) < msg_c["sistema"].index("\nOutput format."), (o or e).strip()[-300:])
        rc, txt, aut = autoriza_tanda(E, "S1c", "E0")
        ok("A7 · su autorización cubre la tanda entera: clave C3S1c·E0, 45 llamadas como mucho (5 episodios × 9 turnos) y el peor "
           "caso con la entrada que crece con los turnos", rc == 0 and "Clave: mantle·kimi-k2.5·C3S1c·E0" in aut.read_text()
           and "45 llamadas como mucho" in aut.read_text() and "la entrada crece" in aut.read_text(), txt[-300:])
        buena = salida_s1("buena", n=CE.MIN_PERMITIDOS_S1)              # 71 permitidos, todos éxitos: pasa con el mínimo de S1c
        corta = salida_s1("buena", n=CE.MIN_PERMITIDOS_S1 - 1)          # 70, todos éxitos: precisión 1 y no llega al mínimo
        cand = {"liberacion": buena["liberacion"], "calibracion": buena["calibracion"]}
        cand70 = {"liberacion": corta["liberacion"], "calibracion": corta["calibracion"]}
        v1c = json.loads(json.dumps(cand))
        v1c["liberacion"]["roles"][0]["significado"] = v1c["liberacion"]["roles"][0]["significado"] + " Changed."
        con_ids = json.loads(json.dumps(cand))
        con_ids["liberacion"]["meta_parametros"][-1]["significado"] += " (as in events s001 and s002)"
        ev = lambda c_: {"accion": "evaluar", "candidato": c_}                     # noqa: E731
        fin = {"accion": "final", "respuesta": buena}
        guion = ([contenido(ev(cand)), contenido(ev(cand70)), contenido(fin)]          # 1: 71 pasa, 70 no, y la final
                 + [contenido(ev(v1c))] + [contenido(ev(cand)) for _ in range(8)]      # 2: 8 evaluaciones (la 1.ª toca v1) y otra
                 + [{"content": "esto no es un objeto JSON", "reasoning_content": MARCA + ": x", "reasoning_tokens": 5}]
                 + [contenido(ev(con_ids)), contenido(fin)]                            # 4: un candidato que cita ids
                 + [contenido(fin)])                                                   # 5: la final, sin evaluar
        srv.encola(guion)
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1c", "E0", msg_c["mensaje_sha"])
        r0c = lee_json(Path(E) / "tandas/real/S1c/resultado_E0.json") or {}
        pet = srv.peticiones()[n0:]
        largos = [len((p_.get("cuerpo") or {}).get("messages", [])) for p_ in pet]
        ok("A7 · E0: 16 llamadas en 5 episodios, multiturno (2, 4, 6… mensajes por turno); los episodios: final, sin final tras 8 "
           "evaluaciones y la 9.ª, forma mala, final y final; PENDIENTE_E1 (3 de 5); el resultado lleva D15 y el mínimo de S1c, 71",
           rc == 0 and largos == [2, 4, 6, 2, 4, 6, 8, 10, 12, 14, 16, 18, 2, 2, 4, 2]
           and [x.get("codigo_llamada") for x in r0c.get("por_llamada", [])] == ["OK", "sin_final", "turno_mal_formado", "OK", "OK"]
           and [x.get("codigo") for x in r0c.get("por_llamada", [])] == ["OK", "sin_salida", "sin_salida", "OK", "OK"]
           and r0c.get("estado") == "PENDIENTE_E1" and r0c.get("dentro_de_s1_es_entrenamiento") is True and "D15" in r0c.get("D15", "")
           and r0c.get("minimo_permitidos_s1") == 71,
           "rc %s · %s · %s · %s" % (rc, largos, [x.get("codigo_llamada") for x in r0c.get("por_llamada", [])],
                                     (e or o).strip()[-200:]))
        asist = [m_ for p_ in pet for m_ in (p_.get("cuerpo") or {}).get("messages", []) if m_["role"] == "assistant"]
        servidas = [g_["content"] for g_ in guion]
        ok("A7 · lo que vuelve al modelo como «assistant» es sólo su contenido final de cada turno, nunca el razonamiento",
           asist and all(m_["content"] in servidas for m_ in asist) and not any(MARCA in m_["content"] for p_ in pet
                                                                                 for m_ in (p_.get("cuerpo") or {}).get("messages", [])))
        nuevos = [(p_.get("cuerpo") or {})["messages"][-1]["content"] for p_ in pet
                  if len((p_.get("cuerpo") or {}).get("messages", [])) >= 4]          # el resultado nuevo de cada turno
        resultados = list(enumerate(nuevos))
        sin_ids = all(not re.search(r"\b[sgt]\d{3}\b", t_) for _, t_ in resultados)
        cazados = [R.escanea_herramienta(t_, int(re.match(r"Tool result for candidate (\d+) of 8", t_).group(1)), 8)
                   for _, t_ in resultados]
        d0 = Path(E) / "tandas/real/S1c/E0"
        hv = [(lee_json(d0 / ("episodio_1_herramienta_%d.json" % i_)) or {}).get("resultado") or {} for i_ in (1, 2)]
        h2 = [(lee_json(d0 / ("episodio_2_herramienta_%d.json" % i_)) or {}).get("resultado") for i_ in range(1, 9)]
        h4 = (lee_json(d0 / "episodio_4_herramienta_1.json") or {}).get("resultado") or {}
        s71, s70 = hv[0].get("s1") or {}, hv[1].get("s1") or {}
        ok("A7 · los resultados de la herramienta que recibe el modelo pasan su escáner y no llevan ningún id (tampoco el del "
           "candidato que los cita); por los dos lados (A5): 71 permitidos con precisión 1, «pasa»; 70, desacuerdo_s1; los dos con "
           "minimo_permitidos 71; el que toca v1, el código del primer fallo y sin «s1»; tras el 8.º, la petición final",
           resultados and not any(cazados) and sin_ids and hv[0].get("codigo") is None and s71.get("pasa") is True
           and s71.get("permitidos") == 71 and s71.get("minimo_permitidos") == 71
           and hv[1].get("codigo") == "desacuerdo_s1" and s70.get("pasa") is False and s70.get("permitidos") == 70
           and s70.get("precision") >= 0.85 and s70.get("minimo_permitidos") == 71
           and all(h2) and h2[0]["codigo"] not in (None, "desacuerdo_s1") and h2[0]["s1"] is None and not H.valida_resultado(h4)
           and len(nuevos) == 11 and nuevos[9].endswith(R.construye().PIDE_FINAL)
           and not any(R.construye().PIDE_FINAL in t_ for i_, t_ in resultados if i_ != 9),
           {"codigos": [hv[0].get("codigo"), hv[1].get("codigo"), (h2[0] or {}).get("codigo"), h4.get("codigo")],
            "permitidos": [s71.get("permitidos"), s70.get("permitidos")], "cazados": [c_ for c_ in cazados if c_]})
        filas = libro(E)[f0:]
        rv = LTe.reserva_tanda_s1c(Path(E) / "con_bedrock_copia", msg_c, 65536)
        turnos_r, u_c, comp_c, n_c = rv
        exacto = 5 * sum(t_["usd_exacto"] for t_ in turnos_r)
        ok("A7 · la reserva antes de la primera llamada: una fila de con_bedrock.sh de 45 llamadas y un COMPLEMENTO hasta el peor "
           "caso exacto, con la entrada que crece de %d a %d tokens por turno (%.4f $ la tanda)" % (
               turnos_r[0]["entrada_reservada"], turnos_r[-1]["entrada_reservada"], exacto),
           n_c == 45 and len(filas) == 2 and filas[0]["llamadas"] == 45 and abs(filas[0]["reserva_usd"] - round(45 * u_c, 4)) < 1e-9
           and filas[1]["llamadas"] == 0 and "COMPLEMENTO" in filas[1]["motivo"] and -1e-9 <= sum(f_["reserva_usd"] for f_ in filas)
           - exacto < 2e-4 and turnos_r[-1]["entrada_reservada"] > turnos_r[0]["entrada_reservada"],
           json.dumps([[f_["llamadas"], f_["reserva_usd"]] for f_ in filas]))
        ok("A7 · el razonamiento de cada turno (16), aparte y sin leer: nada fuera de razonamiento/ lleva la marca",
           not ficheros_con_marca(d0) and len(list((d0 / "razonamiento").glob("episodio_*_turno_*.txt"))) == 16,
           ficheros_con_marca(d0)[:3])
        rc, txt, aut = autoriza_tanda(E, "S1c", "E1")
        srv.encola([contenido(fin) for _ in range(5)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1c", "E1", msg_c["mensaje_sha"])
        r1c = lee_json(Path(E) / "tandas/real/S1c/resultado_E1.json") or {}
        acc_ = lee_json(Path(E) / "tandas/congeladas/CONGELADA_S1.json") or {}
        ok("A7 · E1, con su propio sí: 5 episodios más; el consenso, sobre las 10 finales (8 de 10): CONGELADA, como S1, con «tanda»: "
           "S1c, D15 y el mínimo 71", rc == 0 and r1c.get("estado") == "CONGELADA" and (r1c.get("consenso") or {}).get("n") == 10
           and acc_.get("tanda") == "S1c" and "D15" in acc_ and acc_.get("minimo_permitidos_s1") == 71
           and len(srv.peticiones()) - n0 == 5
           and set(acc_.get("ficheros") or {}) == {"liberacion_v2.json", "calibracion_S1.json", "salida_S1.json"},
           "rc %s · %s · %s" % (rc, r1c.get("estado"), (e or o).strip()[-200:]))
        rl = analiza_r3().repasa_liberacion(Path(E) / "tandas")
        rc_ = rl["intentos"].get("S1c") or {}
        ok("A7 · el análisis (analiza_r3.repasa_liberacion) repite los intentos de la clase S1 (S1, S1b y S1c) y cada uno se informa "
           "como es: aquí sólo S1c, CONGELADA, con 0 diferencias y su comprobación dentro de S1 como entrenamiento (D15)",
           rl["congelada_por"] == "S1c" and rc_.get("estado") == "CONGELADA" and rc_.get("diferencias") == []
           and rc_.get("dentro_de_s1_es_entrenamiento") is True and set(rl["intentos"]) == {"S1", "S1b", "S1c", "S1d", "S1e", "S1f"}
           and "invalida" in rc_ and not rl["intentos"]["S1d"]["hecha"]
           and not rl["intentos"]["S1"]["hecha"] and not rl["intentos"]["S1b"]["hecha"],
           {k_: (v_.get("estado"), v_.get("diferencias")) for k_, v_ in rl["intentos"].items()})
        # la puerta de cada intento, con su mínimo (A5): S1c, 71; S1b (y S1), 20, la regla de entonces
        K_ = R.construye()

        def puerta_de(tanda_, sal_):
            try:
                LTe.valida_una(tanda_, K_.traduce_evidencia(sal_, "S1"), LTe.contexto(tanda_, {}))
                return "OK"
            except SQ.Rechazo as r_:
                return r_.codigo
        lados_p = {"S1c con 71": puerta_de("S1c", buena), "S1c con 70": puerta_de("S1c", corta),
                   "S1b con 70": puerta_de("S1b", corta), "S1 con 70": puerta_de("S1", corta)}
        ok("A7 · la puerta de cada intento lleva su mínimo (TANDAS[...]['minimo_s1']): S1c admite 71 y rechaza 70 (desacuerdo_s1); "
           "S1b y S1, con la regla de entonces (20), admiten los 70",
           lados_p == {"S1c con 71": "OK", "S1c con 70": "desacuerdo_s1", "S1b con 70": "OK", "S1 con 70": "OK"}
           and [LTe.minimo_s1(t_) for t_ in ("S1", "S1b", "S1c")] == [20, 20, 71], lados_p)
        # la herramienta, sola: «pasa» con 71; no con 70; ningún id aunque el candidato los cite
        ctx = H.contexto(R.construye().liberacion_v1()[0], R.eventos("S1"), R.eventos("TB"), CE.THETA)
        r_b, r_70, r_ids = H.evalua(cand, ctx), H.evalua(cand70, ctx), H.evalua(con_ids, ctx)
        r_ev = H.evalua(dict(cand, evidencia=[{"afirmacion": "x", "eventos": ["s001", "s002"]}]), ctx)
        ok("A7 · la herramienta: con el candidato sintético de 71 permitidos dice «pasa», con el de 70 no (los dos con "
           "minimo_permitidos 71); con uno que cita ids (en el texto o en una evidencia de más, que desde la A6 se ignora) no sale "
           "ningún id; sólo «codigo» y «s1» con sus nueve campos", r_b["codigo"] is None and r_b["s1"]["pasa"] is True
           and r_70["codigo"] == "desacuerdo_s1" and r_70["s1"]["minimo_permitidos"] == r_b["s1"]["minimo_permitidos"] == 71
           and not H.valida_resultado(r_b) and not H.valida_resultado(r_ids) and r_ev == r_b
           and not any(re.search(r"\b[sgt]\d{3}\b", json.dumps(x_)) for x_ in (r_b, r_70, r_ids, r_ev)), [r_b, r_70, r_ids, r_ev])
        # el ancla de S1c: las cinco enmiendas
        dC = W / "enmiendas_s1c"
        dC.mkdir()

        def copia_s1c(cambio=None):
            d_ = dC / ("c%d" % len(list(dC.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_S1C:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            if cambio:
                cambio(d_)
            return d_

        def altera(nombre_):
            return lambda d_: (os.chmod(d_ / nombre_, 0o644), (d_ / nombre_).write_bytes((d_ / nombre_).read_bytes() + b"\n"),
                               os.chmod(d_ / nombre_, 0o444))

        def quita(nombre_):
            return lambda d_: (os.chmod(d_ / nombre_, 0o644), (d_ / nombre_).unlink())
        lados_c = [("las cinco de verdad, en real", R.comprueba_enmiendas_s1c(None) is None),
                   ("copias exactas", R.comprueba_enmiendas_s1c(None, copia_s1c()) is None),
                   ("en el ensayo no se exige", R.comprueba_enmiendas_s1c(W) is None)]
        for nombre_ in (CE.ENMIENDA_A4[0], CE.ENMIENDA_A5[0]):
            m_ = R.comprueba_enmiendas_s1c(None, copia_s1c(altera(nombre_)))
            lados_c.append(("%s alterada" % nombre_[-5:-3], bool(m_) and "sha256" in m_ and nombre_ in m_))
            m_ = R.comprueba_enmiendas_s1c(None, copia_s1c(quita(nombre_)))
            lados_c.append(("sin %s" % nombre_[-5:-3], bool(m_) and "no existe" in m_ and nombre_ in m_))
        ok("A7 · el ancla de S1c: en real, las enmiendas A1–A5 (A4 f984cb12…, A5 9b122ef0…) en sólo lectura y con su sha256, además "
           "del preregistro; con la A4 o la A5 alteradas o sin ellas, se niega",
           all(x_ for _, x_ in lados_c) and CE.ENMIENDA_A4[1].startswith("f984cb12") and CE.ENMIENDA_A5[1].startswith("9b122ef0"),
           lados_c)
        # ---- A8: S1d (enmiendas A6 y A7): la repetición de S1c con la herramienta arreglada, con candidatos REALISTAS, el
        # listón de 0,90 dentro de la muestra y UNA respuesta congelada
        def a7_sobre(t_):
            for vieja_, nueva_ in K_.CAMBIOS_S1D_A7:
                t_ = t_.replace(vieja_, nueva_, 1)
            return t_
        E, _ = escenario(W, "tandas_s1d", puerto, 1000.0)
        prepara(E, "S1c", args_s1c)
        rc, o, e, man_d = prepara(E, "S1d", args_s1c)
        msg_d = mensaje_preparado(E, "S1d")
        msg_cc = mensaje_preparado(E, "S1c")
        ok("A8 · S1d se prepara (real/S1d/) con el mensaje de S1c, dos añadidos en la herramienta (A6: las claves de más se "
           "ignoran; qué es «candidato_incompleto») y los cambios de la A7 (el listón de 0.90, la (d) con θ = 0.85, la regla de "
           "una congelada y «umbral_precision»); construye recibió --herramienta-s1d",
           rc == 0 and man_d and man_d["tanda"] == "S1d" and "--herramienta-s1d" in man_d["argumentos_de_construye"]
           and msg_d["usuario"] == msg_cc["usuario"] and msg_d["sistema"] == a7_sobre(msg_cc["sistema"].replace(
               K_.ANCLA_S1D_CLAVES, K_.ANCLA_S1D_CLAVES + K_.FRASE_S1D_CLAVES, 1).replace(
               K_.ANCLA_S1D_CODIGO, K_.ANCLA_S1D_CODIGO + K_.FRASE_S1D_CODIGO, 1))
           and 'Other keys of the candidate, such as "evidencia" or "limitaciones", are ignored.' in msg_d["sistema"],
           (o or e).strip()[-300:])
        rc_r, txt_r, _ = autoriza_tanda(E, "S1c", "E0")
        ok("A8 · con S1d preparado, S1c ya no se autoriza (A4 §5; A6: S1c no se reutiliza)",
           rc_r != 0 and "no se reutiliza" in txt_r and not (Path(E) / "tandas/real/S1c/AUTORIZACION_E0.txt").exists(), txt_r[-200:])
        rc, txt, aut = autoriza_tanda(E, "S1d", "E0")
        ok("A8 · la autorización de S1d: su clave (C3S1d·E0) y la tanda entera (45 llamadas como mucho)",
           rc == 0 and "Clave: mantle·kimi-k2.5·C3S1d·E0" in aut.read_text() and "45 llamadas como mucho" in aut.read_text(),
           txt[-200:])
        entera = salida_s1("buena", n=CE.MIN_PERMITIDOS_S1)              # la RESPUESTA ENTERA, con sus cuatro claves
        entera70 = salida_s1("buena", n=CE.MIN_PERMITIDOS_S1 - 1)
        anidada = {"respuesta": entera}                                   # anidada mal: como en la final
        sin_cal = {k_: v_ for k_, v_ in entera.items() if k_ != "calibracion"}
        v1c4 = json.loads(json.dumps(entera))
        v1c4["liberacion"]["roles"][0]["significado"] += " Changed."
        ids4 = json.loads(json.dumps(entera))
        ids4["liberacion"]["meta_parametros"][-1]["significado"] += " (as in events s001 and s002)"
        fin_d = {"accion": "final", "respuesta": entera}
        guion = ([contenido(ev(entera)), contenido(ev(entera70)), contenido(fin_d)]                 # 1: cifras, cifras, final
                 + [contenido(ev(anidada)), contenido(ev(sin_cal)), contenido(ev(v1c4))]           # 2: 8 evaluaciones y otra
                 + [contenido(ev(entera)) for _ in range(6)]
                 + [{"content": "esto no es un objeto JSON", "reasoning_content": MARCA + ": x", "reasoning_tokens": 5}]
                 + [contenido(ev(ids4)), contenido(fin_d)]                                        # 4
                 + [contenido(fin_d)])                                                            # 5
        srv.encola(guion)
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1d", "E0", msg_d["mensaje_sha"])
        r0d = lee_json(Path(E) / "tandas/real/S1d/resultado_E0.json") or {}
        dd = Path(E) / "tandas/real/S1d/E0"
        res_d = {(k_, i_): (lee_json(dd / ("episodio_%d_herramienta_%d.json" % (k_, i_))) or {}).get("resultado")
                 for k_, i_ in [(1, 1), (1, 2)] + [(2, i_) for i_ in range(1, 9)] + [(4, 1)]}
        cods = {k_: (v_ or {}).get("codigo") for k_, v_ in res_d.items()}
        pet = srv.peticiones()[n0:]
        nuevos = [(p_.get("cuerpo") or {})["messages"][-1]["content"] for p_ in pet
                  if len((p_.get("cuerpo") or {}).get("messages", [])) >= 4]
        ok("A8 · E0 con candidatos realistas: la respuesta entera da cifras (71: pasa; 70: desacuerdo_s1; umbral_precision 0.9); "
           "la anidada bajo «respuesta» y la que no trae «calibracion», «candidato_incompleto»; la que toca v1, v1_cambiado; la que "
           "cita ids, numero_en_texto; NINGÚN «esquema»; los 11 resultados pasan su escáner; y, con 3 válidas, CONGELADA en E0 "
           "(A7: una congelada, sin E1)",
           rc == 0 and r0d.get("estado") == "CONGELADA" and (res_d[(1, 1)] or {}).get("s1", {}).get("umbral_precision") == 0.9
           and cods[(1, 1)] is None and (res_d[(1, 1)] or {}).get("s1", {}).get("permitidos") == 71
           and cods[(1, 2)] == "desacuerdo_s1" and (res_d[(1, 2)] or {}).get("s1", {}).get("permitidos") == 70
           and cods[(2, 1)] == "candidato_incompleto" and cods[(2, 2)] == "candidato_incompleto" and cods[(2, 3)] == "v1_cambiado"
           and all(cods[(2, i_)] is None for i_ in range(4, 9)) and cods[(4, 1)] == "numero_en_texto"
           and "esquema" not in cods.values() and len(nuevos) == 11
           and not any(R.escanea_herramienta(t_, int(re.match(r"Tool result for candidate (\d+) of 8", t_).group(1)), 8)
                       for t_ in nuevos),
           {"estado": r0d.get("estado"), "codigos": {"%d.%d" % k_: v_ for k_, v_ in cods.items()}, "rc": rc,
            "salida": (e or o).strip()[-200:]})
        acd = lee_json(Path(E) / "tandas/congeladas/CONGELADA_S1.json") or {}
        con_d = r0d.get("consenso") or {}
        ok("A8 · lo congelado (A7 §2): la respuesta del episodio 1 (el grupo mayor, 3, y en él el medoide de número menor), "
           "con «tanda»: S1d, D15, el mínimo 71, el listón 0.9 y la regla; el resultado informa de cuántas válidas (3), los grupos "
           "([3]), el acuerdo por parejas (3) y las cifras dentro de la muestra de cada válida",
           acd.get("tanda") == "S1d" and "D15" in acd and acd.get("minimo_permitidos_s1") == 71
           and acd.get("liston_precision_s1") == 0.9 and "A7" in acd.get("regla", "") and con_d.get("medoide") == 0
           and con_d.get("validas") == 3 and con_d.get("grupos") == [3] and len(con_d.get("acuerdo_por_parejas") or []) == 3
           and set((con_d.get("cifras_dentro_de_s1") or {})) == {"0", "3", "4"} and r0d.get("liston_precision_s1") == 0.9
           and not (Path(E) / "tandas/real/S1d/AUTORIZACION_E1.txt").exists(),
           json.dumps({k_: con_d.get(k_) for k_ in ("validas", "grupos", "medoide", "escalon")}))
        # E1 sólo si en E0 no vale NINGUNA: otro escenario, con la misma regla sobre las 10
        E2, _ = escenario(W, "tandas_s1d_e1", puerto, 1000.0)
        prepara(E2, "S1d", args_s1c)
        msg_d2 = mensaje_preparado(E2, "S1d")
        autoriza_tanda(E2, "S1d", "E0")
        corta = {"accion": "final", "respuesta": salida_s1("buena", n=CE.MIN_PERMITIDOS_S1, fallos=8)}   # 63 de 71: 0,887
        srv.encola([contenido(corta) for _ in range(5)])
        rc, o, e = llama_tanda(E2, "S1d", "E0", msg_d2["mensaje_sha"])
        r0e = lee_json(Path(E2) / "tandas/real/S1d/resultado_E0.json") or {}
        autoriza_tanda(E2, "S1d", "E1")
        srv.encola([contenido(corta), contenido(corta), contenido(fin_d), contenido(corta), contenido(corta)])
        rc1, o1, e1_ = llama_tanda(E2, "S1d", "E1", msg_d2["mensaje_sha"])
        r1e = lee_json(Path(E2) / "tandas/real/S1d/resultado_E1.json") or {}
        ac2 = lee_json(Path(E2) / "tandas/congeladas/CONGELADA_S1.json") or {}
        ok("A8 · ninguna válida en E0 (63 de 71, 0,887 < 0,90) → PENDIENTE_E1; E1, con su sí y la misma regla sobre las 10: la "
           "única válida (E1, episodio 3) se congela",
           rc == 0 and r0e.get("estado") == "PENDIENTE_E1" and (r0e.get("consenso") or {}).get("validas") == 0
           and all(x.get("codigo") == "desacuerdo_s1" for x in r0e.get("por_llamada", []))
           and rc1 == 0 and r1e.get("estado") == "CONGELADA" and (r1e.get("consenso") or {}).get("medoide") == 7
           and (r1e.get("consenso") or {}).get("validas") == 1 and ac2.get("tanda") == "S1d" and ac2.get("escalon") == "E1",
           json.dumps({"E0": r0e.get("estado"), "E1": r1e.get("estado"), "medoide": (r1e.get("consenso") or {}).get("medoide"),
                       "salida": (e1_ or o1).strip()[-160:]}))
        # la puerta de cada intento con su listón: 63 de 71 (0,887) no pasa en S1d (0,90) y sí en S1c (θ = 0,85); 64 de 71
        # (0,901) pasa en S1d; 70 de 70, no (el mínimo)
        lados_l = {"S1d 63/71": puerta_de("S1d", salida_s1("buena", n=71, fallos=8)),
                   "S1d 64/71": puerta_de("S1d", salida_s1("buena", n=71, fallos=7)),
                   "S1d 70/70": puerta_de("S1d", salida_s1("buena", n=70)),
                   "S1c 63/71": puerta_de("S1c", salida_s1("buena", n=71, fallos=8))}
        ok("A8 · A7 por los dos lados, en la puerta de cada intento: S1d (0,90) rechaza 63 de 71 y 70 de 70 y admite 64 de 71; S1c "
           "(θ = 0,85) admite 63 de 71",
           lados_l == {"S1d 63/71": "desacuerdo_s1", "S1d 64/71": "OK", "S1d 70/70": "desacuerdo_s1", "S1c 63/71": "OK"}
           and LTe.liston_s1("S1d") == CE.LISTON_ENTRENAMIENTO_S1 and LTe.liston_s1("S1c") == CE.THETA, lados_l)
        # un fallo NUESTRO dentro de la herramienta PARA la tanda: el bucle de los episodios, aquí mismo, con un modelo falso y
        # un fallo inyectado en la puerta (sólo en este proceso)

        class LlamadorFalso:
            def __init__(self, contenidos):
                self.c, self.convs = list(contenidos), []

            def llama(self, conv):
                self.convs.append([dict(m_) for m_ in conv])
                return ({"estado": "OK", "modelo_devuelto": R.MODELO, "modelo_admitido": True, "finish": "stop",
                         "tokens_in": 100, "tokens_out": 50, "tokens_razonamiento": 0},
                        {"respuesta": self.c.pop(0)["content"], "razonamiento": [], "estado": "OK", "forma": "falsa",
                         "motivo": None})

            def guarda(self, carpeta, prefijo, sep, ruta):
                Path(ruta).write_text(sep["respuesta"], encoding="utf-8")
                return {"estado": "OK", "razonamiento": [], "respuesta_sha256": None}
        sal_f = W / "s1d_fallo_nuestro"
        sal_f.mkdir()
        Lf = LlamadorFalso([contenido(ev(entera)), contenido(fin_d)])
        cb_f = Path(E) / "con_bedrock_copia"
        turnos_f = LTe.reserva_tanda_s1c(cb_f, msg_d, 65536)[0]
        guarda_ = SQ.valida_candidato_s1

        def rompe(*a_, **k_):
            raise RuntimeError("texto del modelo s042 que no puede salir")
        SQ.valida_candidato_s1 = rompe
        try:
            est_f, exc_f, par_f, epi_f = LTe.episodios_s1c(Lf, msg_d, sal_f, E, cb_f, R.tope_de(cb_f)[1], turnos_f, "S1d", "E0",
                                                           "x" * 64, "y" * 64)
        finally:
            SQ.valida_candidato_s1 = guarda_
        fallo = lee_json(sal_f / "episodio_1_turno_1_fallo_nuestro.json") or {}
        ok("A8 · un fallo nuestro dentro de la herramienta PARA la tanda: «parada» con la clase y el sitio (sin el mensaje), "
           "apuntado en episodio_1_turno_1_fallo_nuestro.json; no se le manda nada más al modelo (una sola llamada) ni «esquema»",
           est_f == ["parada"] and par_f and "fallo NUESTRO en la herramienta" in par_f and "RuntimeError en " in par_f
           and "s042" not in par_f and len(Lf.convs) == 1 and fallo.get("error", "").startswith("RuntimeError en ")
           and "s042" not in json.dumps(fallo) and not list(sal_f.glob("episodio_*_herramienta_*.json"))
           and not any("esquema" in json.dumps(x_) for x_ in epi_f),
           {"estados": est_f, "parada": (par_f or "")[:160], "llamadas": len(Lf.convs), "fallo": fallo.get("error")})
        # el ancla de S1d: las seis enmiendas
        dD = W / "enmiendas_s1d"
        dD.mkdir()

        def copia_s1d(cambio=None):
            d_ = dD / ("c%d" % len(list(dD.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_S1D:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            if cambio:
                cambio(d_)
            return d_
        lados_d = [("las siete de verdad, en real", R.comprueba_enmiendas_s1d(None) is None),
                   ("copias exactas", R.comprueba_enmiendas_s1d(None, copia_s1d()) is None),
                   ("en el ensayo no se exige", R.comprueba_enmiendas_s1d(W) is None)]
        for an_ in (CE.ENMIENDA_A6[0], CE.ENMIENDA_A7[0]):
            m_ = R.comprueba_enmiendas_s1d(None, copia_s1d(altera(an_)))
            lados_d.append(("%s alterada" % an_[-5:-3], bool(m_) and "sha256" in m_ and an_ in m_))
            m_ = R.comprueba_enmiendas_s1d(None, copia_s1d(quita(an_)))
            lados_d.append(("sin %s" % an_[-5:-3], bool(m_) and "no existe" in m_ and an_ in m_))
        ok("A8 · el ancla de S1d: en real, las enmiendas A1–A7 (A6 12c9b941…, A7 6b00ef0d…) en sólo lectura y con su sha256; con "
           "la A6 o la A7 alteradas o sin ellas, se niega", all(x_ for _, x_ in lados_d) and CE.ENMIENDA_A6[1].startswith(
               "12c9b941") and CE.ENMIENDA_A7[1].startswith("6b00ef0d"), lados_d)
        # ---- A9: S1e (enmiendas A8, A9 y A10): la estabilidad del rol sin falsos positivos, la primera que pasa y todas en orden
        args_s1e = prep_s1e(W, args_s1)
        E, _ = escenario(W, "tandas_s1e", puerto, 1000.0)
        prepara(E, "S1d", args_s1c)
        rc, o, e, man_e = prepara(E, "S1e", args_s1e)
        msg_e = mensaje_preparado(E, "S1e")
        msg_dd = mensaje_preparado(E, "S1d")
        suf_e = json.loads(Path(K_.SUFICIENCIA_S1E[0]).read_text(encoding="utf-8"))
        suf_c = json.loads(Path(K_.SUFICIENCIA_S1C[0]).read_text(encoding="utf-8"))
        esp_e = msg_dd["sistema"]
        for v_, n_ in list(K_.cambios_s1e(msg_dd["sistema"])) + list(K_.CAMBIOS_S1E_A11):
            esp_e = esp_e.replace(v_, n_, 1)
        for v_, n_ in K_.cambios_s1e_a13(esp_e):                                           # A13 §4 (la A12 §4, retirada)
            esp_e = esp_e.replace(v_, n_, 1)
        for v_, n_ in K_.cambios_s1e_a14(esp_e):                                           # A14 §2
            esp_e = esp_e.replace(v_, n_, 1)
        vu_, nu_ = K_.bloque_suficiencia_s1e(suf_e, suf_c)
        ok("A9 · S1e se prepara (real/S1e/) con el mensaje de S1d y sólo los cambios de A8–A11, A13 y A14 (sistema y bloque de la "
           "suficiencia: el mayor conjunto sin fallos, %d); construye recibió --herramienta-s1e"
           % suf_e["mayor_sin_fallos"]["permitidos"],
           rc == 0 and man_e and "--herramienta-s1e" in man_e["argumentos_de_construye"] and msg_e["sistema"] == esp_e
           and msg_e["usuario"] == msg_dd["usuario"].replace(vu_, nu_, 1).replace(*K_.CAMBIO_S1E_A11_USUARIO),
           (o or e).strip()[-300:])
        rc_r, txt_r, _ = autoriza_tanda(E, "S1d", "E0")
        ok("A9 · con S1e preparado, S1d ya no se autoriza (no se reutiliza)",
           rc_r != 0 and "no se reutiliza" in txt_r and not (Path(E) / "tandas/real/S1d/AUTORIZACION_E0.txt").exists(),
           txt_r[-200:])
        rc, txt, aut = autoriza_tanda(E, "S1e", "E0")
        ok("A9 · la autorización de S1e: su clave (C3S1e·E0) y la tanda entera (45 llamadas como mucho)",
           rc == 0 and "Clave: mantle·kimi-k2.5·C3S1e·E0" in aut.read_text() and "45 llamadas como mucho" in aut.read_text(),
           txt[-200:])
        e22, e21 = salida_s1("buena", n=22, region=True), salida_s1("buena", n=21, region=True)      # A14: una región
        e30, e25 = salida_s1("buena", n=30, region=True), salida_s1("buena", n=25, region=True)
        e71f = salida_s1("buena", n=71, fallos=1, region=True)
        memo22 = salida_s1("buena", n=22)                         # la lista de cajas (c16 de la revisión): no es una región
        fin_ = lambda x_: contenido({"accion": "final", "respuesta": x_})          # noqa: E731
        # A11: realistas: un turno con texto alrededor del bloque y una clave de más; una evidencia con un id que no existe; un
        # «op» de otro tipo (M1); y una final con claves de más, en el turno y en la respuesta
        alrededor = dict(contenido(dict(ev(e22), nota="x")))
        alrededor["content"] = "Here is my candidate:\n" + alrededor["content"] + "\nI will check the result."
        mala_ev = dict(e22, evidencia=[{"afirmacion": "SINTETICO: x", "eventos": ["s999"]}])
        op_lista = json.loads(json.dumps(e22))
        op_lista["calibracion"]["c"]["speed_controlled"]["yes_si"] = {"cmp": {"var": "v_lineal", "op": ["<="], "value": 0.5}}
        fin_de_mas = contenido({"accion": "final", "respuesta": dict(e30, nota="x"), "comentario": "y"})
        guion = ([alrededor, contenido(ev(mala_ev)), contenido(ev(op_lista)), contenido(ev(e71f)), fin_(e71f)]   # 1
                 + [fin_de_mas] + [fin_(e22)] + [fin_(e71f)] + [fin_(e25)])              # 2, 3 valen; 4 no; 5 vale
        srv.encola(guion)
        n0 = len(srv.peticiones())
        rc, o, e = llama_tanda(E, "S1e", "E0", msg_e["mensaje_sha"])
        r0e = lee_json(Path(E) / "tandas/real/S1e/resultado_E0.json") or {}
        de_ = Path(E) / "tandas/real/S1e/E0"
        h1 = [(lee_json(de_ / ("episodio_1_herramienta_%d.json" % i_)) or {}).get("resultado") or {} for i_ in (1, 2, 3, 4)]
        con_e = r0e.get("consenso") or {}
        ace = lee_json(Path(E) / "tandas/congeladas/CONGELADA_S1.json") or {}
        ok("A9 y A15 · E0 (A11): las 5 llamadas se hacen; un turno con texto alrededor y una clave de más se lee (22 sin fallo pasa, "
           "con la zona); una evidencia con un id que no existe, evidencia_evento_desconocido; un «op» de otro tipo, "
           "condicion_mal_formada (no para la tanda); una zona con fallos, desacuerdo_s1; una final con claves de más vale; valen las de los "
           "episodios 2, 3 y 5; se USA la primera en el orden de las llamadas (el 2: «usada», no «medoide») y se guardan las "
           "tres en ese orden, congeladas con su huella (congeladas/orden/1–3); CONGELADA en E0",
           rc == 0 and len(srv.peticiones()) - n0 == 9 and r0e.get("estado") == "CONGELADA"
           and tuple(h1[0].get("s1") or ()) == H.CAMPOS_S1E_A15 and h1[0]["codigo"] is None and h1[0]["s1"]["zona"] == 48
           and h1[0]["s1"]["minimo_zona"] == 16 and h1[0]["s1"]["minimo_permitidos"] == 1
           and h1[0]["s1"]["permitidos"] == 22
           and [h_.get("codigo") for h_ in h1[1:]] == ["evidencia_evento_desconocido", "condicion_mal_formada", "desacuerdo_s1"]
           and con_e.get("usada") == 1 and "medoide" not in con_e and con_e.get("orden") == [1, 2, 4]
           and con_e.get("validas") == 3
           and [x_["indice"] for x_ in con_e.get("orden_sha", [])] == [1, 2, 4]
           and [x_["indice"] for x_ in ace.get("orden", [])] == [1, 2, 4] and ace.get("tanda") == "S1e"
           and all((Path(E) / "tandas/congeladas/orden" / str(q_) / "salida_S1.json").is_file() for q_ in (1, 2, 3))
           and ace["orden"][0]["ficheros"]["liberacion_v2.json"] == ace["ficheros"]["liberacion_v2.json"]
           and "A10" in ace.get("regla", "") and "regla_s1" in r0e and ace.get("usada") == 1 and "medoide" not in ace,
           json.dumps({"estado": r0e.get("estado"), "usada": con_e.get("usada"), "orden": con_e.get("orden"),
                       "codigos": [h_.get("codigo") for h_ in h1],
                       "salida": (e or o).strip()[-160:]}))
        E3, _ = escenario(W, "tandas_s1e_e1", puerto, 1000.0)
        prepara(E3, "S1e", args_s1e)
        msg_e3 = mensaje_preparado(E3, "S1e")
        autoriza_tanda(E3, "S1e", "E0")
        srv.encola([fin_(e71f) for _ in range(5)])
        rc, o, e = llama_tanda(E3, "S1e", "E0", msg_e3["mensaje_sha"])
        r0x = lee_json(Path(E3) / "tandas/real/S1e/resultado_E0.json") or {}
        rc1, txt1, _ = autoriza_tanda(E3, "S1e", "E1")
        n_srv, n_libro = len(srv.peticiones()), len(libro(E3))
        rcv, ov, ev_ = corre([PY_SIS, "-I", "-B", TANDAS_PY, "revalida", "S1e", "E0"], entorno(E3))
        r0v = lee_json(Path(E3) / "tandas/real/S1e/resultado_E0.json") or {}
        rc2, txt2, _ = autoriza_tanda(E3, "S1e", "E1")
        ok("A15 §2 y §3 · ninguna válida en E0 → PENDIENTE_E1; un E1 de S1e se niega sin la revalidación (§2); la revalidación (sin "
           "llamadas ni reserva) sigue en PENDIENTE_E1; y el E1 se sigue negando porque el mensaje preparado no dice la regla de la "
           "A15 (§3)",
           rc == 0 and r0x.get("estado") == "PENDIENTE_E1" and rc1 != 0 and "A15 §2" in txt1 and rcv == 0
           and r0v.get("estado") == "PENDIENTE_E1" and (r0v.get("revalidacion") or {}).get("enmienda") == "A15"
           and len(srv.peticiones()) == n_srv and len(libro(E3)) == n_libro and rc2 != 0 and "A15 §3" in txt2
           and not (Path(E3) / "tandas/real/S1e/AUTORIZACION_E1.txt").exists(),
           json.dumps({"E0": r0x.get("estado"), "E1_antes": txt1[-120:], "revalida": (ev_ or ov).strip()[-160:],
                       "E1_despues": txt2[-120:]}))
        # la revalidación que CONGELA: un E0 con la regla de antes (22 permitidos) en PENDIENTE_E1 cuyas respuestas pasan la A15
        E4, _ = escenario(W, "tandas_s1e_revalida", puerto, 1000.0)
        prepara(E4, "S1e", args_s1e)
        msg_e4 = mensaje_preparado(E4, "S1e")
        autoriza_tanda(E4, "S1e", "E0")
        srv.encola([fin_(e71f), fin_(e21), fin_(e71f), fin_(e21), fin_(e71f)])     # 2 y 4: 21 permitidos en una zona de 48
        rc, o, e = llama_tanda(E4, "S1e", "E0", msg_e4["mensaje_sha"])
        c4 = Path(E4) / "tandas/real/S1e"
        directo = lee_json(c4 / "resultado_E0.json") or {}                          # con la A15, ya en el propio E0
        os.chmod(c4 / "resultado_E0.json", 0o644)
        (c4 / "resultado_E0.json").unlink()                                          # se rehace con la regla de ANTES de la A15
        for raiz_, dirs_, fs_ in os.walk(Path(E4) / "tandas/congeladas"):
            os.chmod(raiz_, 0o755)
            for f_ in fs_:
                os.chmod(os.path.join(raiz_, f_), 0o644)
        shutil.rmtree(Path(E4) / "tandas/congeladas")
        viejo_ = dict(LTe.TANDAS["S1e"])
        LTe.TANDAS["S1e"].update(minimo_s1=CE.MIN_PERMITIDOS_S1E, minimo_zona=None)
        try:
            r_antes = LTe.valida_y_consensua(str(E4), "S1e", "E0", escribe=True)
        finally:
            LTe.TANDAS["S1e"].clear()
            LTe.TANDAS["S1e"].update(viejo_)
        sha_antes = R.sha(c4 / "resultado_E0.json")
        n_srv, n_libro, sha_libro = len(srv.peticiones()), len(libro(E4)), R.sha(Path(E4) / "con_bedrock_copia" / "gasto.jsonl")
        rcv, ov, ev_ = corre([PY_SIS, "-I", "-B", TANDAS_PY, "revalida", "S1e", "E0"], entorno(E4))
        r_nuevo = lee_json(c4 / "resultado_E0.json") or {}
        ace4 = lee_json(Path(E4) / "tandas/congeladas/CONGELADA_S1.json") or {}
        guardado = c4 / "resultado_E0_antes_A15.json"
        rcv2, ov2, ev2 = corre([PY_SIS, "-I", "-B", TANDAS_PY, "revalida", "S1e", "E0"], entorno(E4))
        rv = r_nuevo.get("revalidacion") or {}
        ok("A15 §2 · la revalidación en seco: un E0 hecho con la regla de antes (22 permitidos) en PENDIENTE_E1 cuyas respuestas 2 y "
           "4 pasan la A15; «revalida S1e E0» no llama (el servidor falso no recibe nada), no reserva (el libro no cambia), aparta "
           "el resultado de la corrida TAL CUAL como resultado_E0_antes_A15.json (misma huella, sólo lectura), escribe el nuevo "
           "(CONGELADA, la 2.ª usada y el orden [1, 3], «revalidacion»: A15, sin llamadas) y congela como E0; una segunda vez se "
           "niega",
           directo.get("estado") == "CONGELADA" and r_antes.get("estado") == "PENDIENTE_E1" and rcv == 0
           and len(srv.peticiones()) == n_srv and len(libro(E4)) == n_libro
           and R.sha(Path(E4) / "con_bedrock_copia" / "gasto.jsonl") == sha_libro
           and guardado.is_file() and R.sha(guardado) == sha_antes and not os.access(guardado, os.W_OK)
           and r_nuevo.get("estado") == "CONGELADA" and rv.get("enmienda") == "A15" and rv.get("sin_llamadas") is True
           and (rv.get("antes") or {}).get("sha256") == sha_antes and (rv.get("antes") or {}).get("estado") == "PENDIENTE_E1"
           and (r_nuevo.get("consenso") or {}).get("usada") == 1 and (r_nuevo.get("consenso") or {}).get("orden") == [1, 3]
           and r_nuevo.get("minimo_zona_s1") == 16 and r_nuevo.get("minimo_permitidos_s1") == 1
           and ace4.get("usada") == 1 and [x_["indice"] for x_ in ace4.get("orden", [])] == [1, 3]
           and ace4.get("minimo_zona_s1") == 16 and not os.access(c4 / "resultado_E0.json", os.W_OK)
           and rcv2 != 0 and "ya está revalidado" in (ov2 + ev2) and MARCA not in (ov + ev_),
           json.dumps({"directo": directo.get("estado"), "antes": r_antes.get("estado"), "revalida": rcv,
                       "nuevo": r_nuevo.get("estado"), "consenso": {k_: (r_nuevo.get("consenso") or {}).get(k_)
                                                                     for k_ in ("usada", "orden")},
                       "salida": (ev_ or ov).strip()[-200:], "segunda": (ev2 or ov2).strip()[-120:]}))
        rcx, ox, ex = corre([PY_SIS, "-I", "-B", TANDAS_PY, "revalida", "S1e", "E0"], entorno(E))
        ok("A15 §2 · la revalidación sólo va tras un E0 en PENDIENTE_E1: con el E0 de S1e ya CONGELADO se niega, sin tocar nada",
           rcx != 0 and "PENDIENTE_E1" in (ox + ex) and not (Path(E) / "tandas/real/S1e/resultado_E0_antes_A15.json").exists(),
           (ex or ox).strip()[-160:])
        lados_e = {"S1e 22": puerta_de("S1e", e22), "S1e 21": puerta_de("S1e", e21), "S1e 71 con fallos": puerta_de("S1e", e71f),
                   "S1d 22": puerta_de("S1d", e22), "S1e 22 cajas en un any": puerta_de("S1e", memo22)}
        ok("A9, A14 y A15 · la puerta de cada intento: S1e admite 22 y también 21 sin fallo en UNA región de 48 (A15: el mínimo "
           "de 22 permitidos desaparece) y rechaza 71 con fallos y 22 cajas en un «any» (hecho_no_es_una_region); S1d sigue con "
           "su regla (0,90, 71 y auditoría) y rechaza los 22",
           lados_e == {"S1e 22": "OK", "S1e 21": "OK", "S1e 71 con fallos": "desacuerdo_s1",
                       "S1d 22": "desacuerdo_s1", "S1e 22 cajas en un any": "hecho_no_es_una_region"}, lados_e)
        # ---- A21: S1f, de punta a punta en seco (el servidor falso hace de modelo): se prepara tras S1e con el mensaje de S1e y
        # los cambios de la A21; S1e ya no se autoriza; la herramienta da CAMPOS_S1F; una caja con margen pasa, una alargada
        # cae por el margen, la región de S1e (sin margen) también, la zona de 11 no llega; se usa la primera y se guardan las
        # que pasan en orden; CONGELADA en E0 con la regla de la A21
        import fractions as _fr, itertools as _it
        src_ = (MAQ / "pruebas/comun/prueba_comun.py").read_text(encoding="utf-8")
        ns_ = {"E": CE, "AT": __import__("comun.atribucion", fromlist=["x"]), "copy": copy, "itertools": _it,
               "Fraction": _fr.Fraction, "ERR_A21": __import__("comun.margen", fromlist=["x"]).carga_error(), "_CAJA_A21": []}
        exec(src_[src_.index("def _caja_a21("):src_.index('@prueba("A21 §1 y §3')], ns_)
        ev1_ = R.eventos("S1")
        caja_ = ns_["_caja_a21"](ev1_)
        f_buena = ns_["_cand_a21"](caja_)
        vivos_ = [x_ for x_ in ev1_ if not ns_["AT"].evento_atribuible(x_)]
        zona_ = sorted(x_["lecturas"]["d"] for x_ in vivos_ if caja_[0] <= x_["lecturas"]["d"] <= caja_[1]
                       and caja_[2] <= x_["lecturas"]["l"] <= caja_[3] and caja_[4] <= x_["lecturas"]["theta_deg"] <= caja_[5])
        mz_ = CE.MIN_ZONA_S1F                                    # el mínimo de la región, un parámetro (12 hoy)
        f_once = ns_["_cand_a21"]([caja_[0], (zona_[mz_ - 2] + zona_[mz_ - 1]) / 2] + caja_[2:])
        f_doce = ns_["_cand_a21"]([caja_[0], (zona_[mz_ - 1] + zona_[mz_]) / 2] + caja_[2:])
        f_ancha = ns_["_alargada_a21"](caja_, ev1_)            # alargada hasta dejar un fallo a 1,5 errores: en el margen
        E5, _ = escenario(W, "tandas_s1f", puerto, 1000.0)
        prepara(E5, "S1e", args_s1e)
        rc, o, e, man_f = prepara(E5, "S1f", args_s1e)
        msg_f = lee_json(Path(E5) / "tandas/real/S1f/preparacion/mensaje_c3_s1.json") or {}
        msg_e5 = mensaje_preparado(E5, "S1e")
        esp_f = msg_e5["sistema"]
        for v_, n_ in K_.CAMBIOS_S1F_A21 + K_.CAMBIOS_S1F_A22:
            esp_f = esp_f.replace(v_, n_, 1)
        ok("A21 y A22 · S1f se prepara (real/S1f/) con el mensaje de S1e y sólo los cambios de la A21 (la viñeta, la herramienta, "
           "la suficiencia de v1 y la sección «Measurement error» como tramo de datos) y los de la A22; construye recibió "
           "--herramienta-s1f",
           rc == 0 and man_f and "--herramienta-s1f" in man_f["argumentos_de_construye"] and msg_f.get("sistema") == esp_f
           and K_.SECCION_S1F_A21 in msg_f.get("usuario", "")
           and any(t_["que"] == "error_medido" for t_ in msg_f["procedencia"]["tramos_datos_usuario"]),
           (o or e).strip()[-300:])
        rc_r, txt_r, _ = autoriza_tanda(E5, "S1e", "E0")
        rc, txt, aut = autoriza_tanda(E5, "S1f", "E0")
        ok("A21 · con S1f preparado, S1e ya no se autoriza; la autorización de S1f: su clave (C3S1f·E0) y 45 llamadas como mucho",
           rc_r != 0 and "no se reutiliza" in txt_r and rc == 0 and "C3S1f·E0" in aut.read_text()
           and "45 llamadas como mucho" in aut.read_text(), (txt_r[-120:], txt[-120:]))
        fin_ = lambda x_: contenido({"accion": "final", "respuesta": x_})          # noqa: E731
        srv.encola([contenido(ev(f_buena)), contenido(ev(f_ancha)), fin_(f_buena),          # 1: evalúa dos y da la buena
                    fin_(f_ancha), fin_(e22), fin_(f_doce), fin_(f_once)])                # 2 margen, 3 región de S1e, 4 vale, 5 no
        n0 = len(srv.peticiones())
        rc, o, e = llama_tanda(E5, "S1f", "E0", msg_f["mensaje_sha"])
        r0f = lee_json(Path(E5) / "tandas/real/S1f/resultado_E0.json") or {}
        df_ = Path(E5) / "tandas/real/S1f/E0"
        hf = [(lee_json(df_ / ("episodio_1_herramienta_%d.json" % i_)) or {}).get("resultado") or {} for i_ in (1, 2)]
        con_f = r0f.get("consenso") or {}
        acf = lee_json(Path(E5) / "tandas/congeladas/CONGELADA_S1.json") or {}
        cods_f = {x_["indice"]: x_["codigo"] for x_ in con_f.get("invalidas", [])}
        ok("A21 · E0 de S1f en seco: 7 llamadas; la herramienta da CAMPOS_S1F (la caja con margen: pasa, 0 fallos en el margen; la "
           "alargada: fallo_en_el_margen); valen los episodios 1 y 4 (zona mínima, 16 con la A22); la alargada cae por el margen, la región de S1e "
           "sin margen también, la zona de 11 no llega (desacuerdo_s1); se USA la 1.ª y se guardan las dos en orden; CONGELADA, "
           "con la regla de la A21 en su acta",
           rc == 0 and len(srv.peticiones()) - n0 == 7 and r0f.get("estado") == "CONGELADA"
           and tuple(hf[0].get("s1") or ()) == H.CAMPOS_S1F and hf[0]["codigo"] is None and hf[0]["s1"]["fallos_en_el_margen"] == 0
           and hf[1].get("codigo") == "fallo_en_el_margen" and hf[1]["s1"]["fallos_en_el_margen"] >= 1
           and con_f.get("usada") == 0 and con_f.get("orden") == [0, 3]
           and cods_f == {1: "fallo_en_el_margen", 2: "fallo_en_el_margen", 4: "desacuerdo_s1"}
           and acf.get("tanda") == "S1f" and "A21" in acf.get("regla", "") and acf.get("minimo_zona_s1") == CE.MIN_ZONA_S1F == 16,
           json.dumps({"estado": r0f.get("estado"), "usada": con_f.get("usada"), "orden": con_f.get("orden"), "codigos": cods_f,
                       "her": [h_.get("codigo") for h_ in hf], "salida": (e or o).strip()[-200:]}))
        lados_f5 = {"S1f caja con margen": puerta_de("S1f", f_buena), "S1f zona mínima": puerta_de("S1f", f_doce),
                    "S1f zona mínima − 1": puerta_de("S1f", f_once), "S1f región de S1e": puerta_de("S1f", e22),
                    "S1e región de S1e": puerta_de("S1e", e22)}
        ok("A21 · la puerta de cada intento: S1f admite la caja con margen y la zona de 12, y rechaza la zona de 11 y la región de "
           "S1e sin margen (fallo_en_el_margen), que S1e sigue admitiendo con su regla",
           lados_f5 == {"S1f caja con margen": "OK", "S1f zona mínima": "OK", "S1f zona mínima − 1": "desacuerdo_s1",
                        "S1f región de S1e": "fallo_en_el_margen", "S1e región de S1e": "OK"}, lados_f5)
        # A23 §1: S1f se para. Su E1 no se autoriza ni se llama (en el ensayo y en real), y en real tampoco su E0 ni «S3b»; S1f E0
        # se sigue validando como es. En real se mira la función (en un proceso aparte), sin ejecutar `autoriza` ni `llama`.
        rc_a1, txt_a1, aut_a1 = autoriza_tanda(E5, "S1f", "E1")
        rc_l1, o_l1, e_l1 = llama_tanda(E5, "S1f", "E1", msg_f["mensaje_sha"], aut=aut_a1)
        rc_v, o_v, e_v = corre([PY_SIS, "-I", "-B", TANDAS_PY, "valida", "S1f", "E0"], entorno(E5))
        try:
            val_ = json.loads(o_v)
        except ValueError:
            val_ = {}
        rc_c, o_c, e_c = corre([PY_SIS, "-I", "-B", "-c", "import json, sys; sys.path.insert(0, %r); import lanza_tanda_c3 as L; "
                                "print(json.dumps({'%%s %%s %%s' %% (m, t, p): L.cerrada_a23(None if m == 'real' else %r, t, p) "
                                "for m in ('real', 'ensayo') for t in ('S1e', 'S1f', 'S3', 'S3b') for p in ('E0', 'E1')}))"
                                % (str(R.MAQ / "tandas"), str(E5))], entorno())
        try:
            cer_ = json.loads(o_c.strip().splitlines()[-1])
        except (ValueError, IndexError):
            cer_ = {}
        cerradas_ = sorted(k_ for k_, v_ in cer_.items() if v_)
        lados_23 = [("autoriza S1f E1 (ensayo): se niega y cita la A23", rc_a1 != 0 and "A23 §1" in txt_a1 and not aut_a1.exists()),
                    ("llama S1f E1 (ensayo): se niega y cita la A23", rc_l1 != 0 and "A23 §1" in (o_l1 + e_l1)),
                    ("valida S1f E0 sigue (ensayo): rc 0 y su estado", rc_v == 0 and val_.get("estado") == "CONGELADA"),
                    ("cerradas: en real S1f y S3b (E0 y E1); en el ensayo, sólo S1f E1",
                     cerradas_ == ["ensayo S1f E1", "real S1f E0", "real S1f E1", "real S3b E0", "real S3b E1"]),
                    ("el motivo de S1f cita la A23 y dice cómo se informa", "A23 §1" in (cer_.get("real S1f E1") or "")
                     and "valida/informa S1f E0" in (cer_.get("real S1f E1") or ""))]
        ok("A23 §1 · S1f se para: `autoriza` y `llama` de su E1 se niegan citando la A23 (antes de leer el sí ni de reservar); en "
           "real se niegan S1f y «S3b» enteras; S1e, S3 y el E0 de S1f en el ensayo no se tocan; `valida S1f E0` sigue",
           all(x_ for _, x_ in lados_23), {"lados": lados_23, "cerradas": cerradas_, "autoriza": txt_a1[-160:],
                                            "llama": (e_l1 or o_l1).strip()[-160:], "calla": (e_c or "")[-200:]})
        dE = W / "enmiendas_s1e"
        dE.mkdir()

        def copia_s1e(cambio=None):
            d_ = dE / ("c%d" % len(list(dE.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_S1E:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            if cambio:
                cambio(d_)
            return d_
        lados_ae = [("las quince de verdad, en real", R.comprueba_enmiendas_s1e(None) is None),
                    ("copias exactas", R.comprueba_enmiendas_s1e(None, copia_s1e()) is None),
                    ("en el ensayo no se exige", R.comprueba_enmiendas_s1e(W) is None)]
        for an_ in (CE.ENMIENDA_A8[0], CE.ENMIENDA_A9[0], CE.ENMIENDA_A10[0], CE.ENMIENDA_A11[0], CE.ENMIENDA_A12[0],
                    CE.ENMIENDA_A13[0], CE.ENMIENDA_A14[0], CE.ENMIENDA_A15[0]):
            m_ = R.comprueba_enmiendas_s1e(None, copia_s1e(altera(an_)))
            lados_ae.append(("%s alterada" % an_.rsplit("_", 1)[1][:-3], bool(m_) and "sha256" in m_ and an_ in m_))
            m_ = R.comprueba_enmiendas_s1e(None, copia_s1e(quita(an_)))
            lados_ae.append(("sin %s" % an_.rsplit("_", 1)[1][:-3], bool(m_) and "no existe" in m_ and an_ in m_))
        ok("A9 · el ancla de S1e (y de su revalidación): en real, las enmiendas A1–A15 en sólo lectura y con su sha256; con la A8, "
           "la A9, la A10, la A11, la A12, la A13, la A14 o la A15 alteradas o sin ellas, se niega", all(x_ for _, x_ in lados_ae), lados_ae)
        def copia_s3(cambio=None):
            d_ = dE / ("s3_%d" % len(list(dE.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_S3:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            if cambio:
                cambio(d_)
            return d_
        # A23 §2: lo congelado de S1e y la c_G1 de S3, DE VUELTA en tandas/congeladas (por copia: la carpeta de apartadas sigue
        # entera) y sus huellas fijadas en comun/entradas, las de antes. Las comprobaciones de siempre corren sobre lo de verdad.
        APART = R.MAQ / "tandas/apartadas_S1e_2026-12-08"
        CONG = R.MAQ / "tandas/congeladas"
        FIJADAS = {"V2_CONGELADA_SHA": "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf",
                   "C_S1_CONGELADA_SHA": "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571",
                   "C_G1_CONGELADA_SHA": "44daa6adcfa1f8864f8fcd37f4df5f3eabb722f230654e095f3639978928aeab"}
        acta_ap = json.loads((APART / "ACTA_APARTADO.json").read_text(encoding="utf-8"))["ficheros"]
        sha_v2_real = (json.loads((CONG / "CONGELADA_S1.json").read_text(encoding="utf-8")).get("ficheros") or {}).get(
            "liberacion_v2.json")
        sha_cg1_real = R.sha(CONG / "calibracion_S3.json")
        hoy = [("A23 §2 · las congeladas, en tandas/congeladas (la carpeta que lee el relevo en real)",
                R.congeladas_dir() == CONG and (CONG / "CONGELADA_S1.json").is_file() and (CONG / "CONGELADA_S3.json").is_file()),
               ("A23 §2 · las huellas fijadas de la v2, la c_S1 y la c_G1, las de antes",
                all(getattr(CE, k_) == v_ for k_, v_ in FIJADAS.items())),
               ("A23 §2 · los 15 ficheros de lo apartado, en su sitio y en la carpeta de apartadas, con la huella de su acta",
                len(acta_ap) == 15 and all(R.sha(R.MAQ / v_["de"]) == v_["sha256"] == R.sha(APART / k_) for k_, v_ in acta_ap.items())),
               ("A23 §2 · la v2 y la c_G1 congeladas de verdad son las fijadas",
                sha_v2_real == CE.V2_CONGELADA_SHA and sha_cg1_real == CE.C_G1_CONGELADA_SHA),
               ("A23 · la tanda S3 (sus congeladas de S1), en real, pasa", R.comprueba_congeladas_s1(None, sha_v2_real) is None),
               ("A23 · las anclas de la prueba, en real, pasan", R.anclas_prueba(None, sha_v2_real, sha_cg1_real) is None)]
        for k_ in FIJADAS:                       # si alguien volviera a dejarlas sin fijar (como la A21 §5), se niega y lo dice
            setattr(CE, k_, None)
        try:
            m_ = R.comprueba_congeladas_s1(None, sha_v2_real)
            hoy.append(("sin las huellas fijadas, la S3 se niega y cita la A23 §2", bool(m_) and "A23 §2" in m_))
            m_ = R.comprueba_congelada_s3(None, sha_cg1_real)
            hoy.append(("y la c_G1, igual", bool(m_) and "A23 §2" in m_))
        finally:
            for k_, v_ in FIJADAS.items():
                setattr(CE, k_, v_)
        ok("A23 §2 · lo congelado de S1e y la c_G1 de S3, de vuelta sin cambiar un byte (por copia; lo apartado sigue entero): en "
           "real la tanda S3 y la prueba por episodio pasan sus anclas con ello; sin las huellas fijadas, se niegan",
           all(x_ for _, x_ in hoy), hoy)
        lados_s3 = [("las dieciocho de verdad, en real", R.comprueba_enmiendas_s3(None) is None),
                    ("copias exactas", R.comprueba_enmiendas_s3(None, copia_s3()) is None),
                    ("en el ensayo no se exige", R.comprueba_enmiendas_s3(W) is None),
                    ("la v2 y c_S1 congeladas de verdad, por su huella, en real", R.comprueba_congeladas_s1(None, sha_v2_real) is None),
                    ("otra v2, en real: se niega", bool(R.comprueba_congeladas_s1(None, "0" * 64)))]
        viejo_v2 = CE.V2_CONGELADA_SHA
        CE.V2_CONGELADA_SHA = "0" * 64
        try:
            lados_s3.append(("con otra huella fijada de la v2 en comun/entradas, en real: se niega (hallazgo 5)",
                             bool(R.comprueba_congeladas_s1(None, sha_v2_real))))
        finally:
            CE.V2_CONGELADA_SHA = viejo_v2
        viejo_c = CE.C_S1_CONGELADA_SHA
        CE.C_S1_CONGELADA_SHA = "0" * 64
        try:
            lados_s3.append(("con otra huella fijada de la c_S1, en real: se niega", bool(R.comprueba_congeladas_s1(None, sha_v2_real))))
        finally:
            CE.C_S1_CONGELADA_SHA = viejo_c
        for an_ in (CE.ENMIENDA_A16[0], CE.ENMIENDA_A17[0], CE.ENMIENDA_A18[0]):
            m_ = R.comprueba_enmiendas_s3(None, copia_s3(altera(an_)))
            lados_s3.append(("%s alterada" % an_.rsplit("_", 1)[1][:-3], bool(m_) and "sha256" in m_ and an_ in m_))
            m_ = R.comprueba_enmiendas_s3(None, copia_s3(quita(an_)))
            lados_s3.append(("sin %s" % an_.rsplit("_", 1)[1][:-3], bool(m_) and "no existe" in m_ and an_ in m_))

        def copia_prueba(cambio=None):
            d_ = dE / ("prueba_%d" % len(list(dE.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_PRUEBA:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            if cambio:
                cambio(d_)
            return d_
        a19_ = CE.ENMIENDA_A19[0]
        a20_ = CE.ENMIENDA_A20[0]
        a21_ = CE.ENMIENDA_A21[0]
        lados_p = [("las de verdad (preregistro, todas las vigentes —A1–A24—, v2, c_S1 y c_G1), en real",
                    R.anclas_prueba(None, sha_v2_real, sha_cg1_real) is None),
                   ("L2 · todas las vigentes (A1–A24), copias exactas", R.comprueba_enmiendas_prueba(None, copia_prueba()) is None),
                   ("A24 · sin ella: la prueba se niega",
                    "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(CE.ENMIENDA_A24[0]))) or "")),
                   ("A24 · alterada: la prueba se niega",
                    CE.ENMIENDA_A24[0] in (R.comprueba_enmiendas_prueba(None, copia_prueba(altera(CE.ENMIENDA_A24[0]))) or "")),
                   ("A23 · sin ella: la prueba se niega",
                    "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(CE.ENMIENDA_A23[0]))) or "")),
                   ("A23 · alterada: la prueba se niega",
                    CE.ENMIENDA_A23[0] in (R.comprueba_enmiendas_prueba(None, copia_prueba(altera(CE.ENMIENDA_A23[0]))) or "")),
                   ("A22 · sin ella: la prueba se niega",
                    "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(CE.ENMIENDA_A22[0]))) or "")),
                   ("L2 · sin la A21: la prueba se niega", "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(a21_))) or "")),
                   ("A20 · alterada: se niega", a20_ in (R.comprueba_enmiendas_prueba(None, copia_prueba(altera(a20_))) or "")),
                   ("A20 · sin ella: se niega", "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(a20_))) or "")),
                   ("A19 · alterada: se niega", a19_ in (R.comprueba_enmiendas_prueba(None, copia_prueba(altera(a19_))) or "")),
                   ("A19 · sin ella: se niega", "no existe" in (R.comprueba_enmiendas_prueba(None, copia_prueba(quita(a19_))) or "")),
                   ("A19 · con las dieciocho de la S3 en su sitio y sin la A19, la S3 pasa y la prueba no",
                    R.comprueba_enmiendas_s3(None, copia_prueba(quita(a19_))) is None),
                   ("en el ensayo no se exige la c_G1", R.comprueba_congelada_s3(W, "0" * 64) is None),
                   ("otra calibración, en real: se niega", bool(R.anclas_prueba(None, sha_v2_real, "0" * 64))),
                   ("otra v2, en real: se niega", bool(R.anclas_prueba(None, "0" * 64, sha_cg1_real)))]
        viejo_p = CE.ENMIENDAS_VIGENTES
        a22_ = CE.ENMIENDA_A22[0]
        a23_ = CE.ENMIENDA_A23[0]
        a24_ = CE.ENMIENDA_A24[0]
        nuevas_ = (CE.ENMIENDA_A19, CE.ENMIENDA_A20, CE.ENMIENDA_A21, CE.ENMIENDA_A22, CE.ENMIENDA_A23, CE.ENMIENDA_A24)
        for nom_, otra_ in ((x_[0], CE.ENMIENDAS_S3 + tuple((n_, "0" * 64) if n_ == x_[0] else (n_, h_) for n_, h_ in nuevas_))
                            for x_ in nuevas_):
            CE.ENMIENDAS_VIGENTES = otra_
            try:
                m_ = R.anclas_prueba(None, sha_v2_real, sha_cg1_real)
                lados_p.append(("%s · con otra huella fijada (en la lista única de las vigentes), anclas_prueba (autoriza y lanza) "
                                "se niega" % nom_.rsplit("_", 1)[1][:-3], bool(m_) and nom_ in m_))
            finally:
                CE.ENMIENDAS_VIGENTES = viejo_p
        viejo_g = CE.C_G1_CONGELADA_SHA
        CE.C_G1_CONGELADA_SHA = "0" * 64
        try:
            lados_p.append(("con otra huella fijada de la c_G1 en comun/entradas, en real: se niega",
                            bool(R.anclas_prueba(None, sha_v2_real, sha_cg1_real))))
        finally:
            CE.C_G1_CONGELADA_SHA = viejo_g
        g1_era = CE.C_G1_CONGELADA_SHA
        ok("prueba por episodio · las anclas del relevo (al autorizar y al lanzar), con lo de verdad (A23 §2): en real, el "
           "preregistro, TODAS las enmiendas vigentes (A1–A24: L2 de la revisión de S1f, una sola lista) y la v2, la c_S1 y la c_G1 "
           "congeladas por su huella, fijadas en comun/entradas (con otra calibración, otra v2, otra huella fijada o sin la A21, "
           "la A22, la A23 o la A24, se niega)",
           all(x_ for _, x_ in lados_p) and g1_era.startswith("44daa6ad"), lados_p)
        # A21: el ancla de S1f (A1–A21 y el error medido) y la de «S3b» (A1–A21)
        def copia_f(cambio=None):
            d_ = dE / ("s1f_%d" % len(list(dE.iterdir())))
            d_.mkdir()
            for nombre_, _ in CE.ENMIENDAS_S1F:
                (d_ / nombre_).write_bytes((R.RONDA / nombre_).read_bytes())
                os.chmod(d_ / nombre_, 0o444)
            ne_ = Path(CE.ERROR_MEDIDO_S1[0]).name                # L3: con `raiz`, el error medido de la copia
            (d_ / ne_).write_bytes((R.MAQ / CE.ERROR_MEDIDO_S1[0]).read_bytes())
            os.chmod(d_ / ne_, 0o444)
            if cambio:
                cambio(d_)
            return d_
        lados_f = [("S1f · las vigentes (A1–A24) y el error medido de verdad, en real", R.comprueba_enmiendas_s1f(None) is None),
                   ("S1f · copias exactas", R.comprueba_enmiendas_s1f(None, copia_f()) is None),
                   ("S1f · A21 alterada: se niega", a21_ in (R.comprueba_enmiendas_s1f(None, copia_f(altera(a21_))) or "")),
                   ("S1f · sin la A21: se niega", "no existe" in (R.comprueba_enmiendas_s1f(None, copia_f(quita(a21_))) or "")),
                   ("S1f · sin la A22: se niega", "no existe" in (R.comprueba_enmiendas_s1f(None, copia_f(quita(CE.ENMIENDA_A22[0]))) or "")),
                   ("S1f · en el ensayo no se exige", R.comprueba_enmiendas_s1f(W) is None),
                   ("L3 · S1f con una copia SIN el error medido: se niega (mira el de la copia, no el de la maquinaria)",
                    "error medido" in (R.comprueba_enmiendas_s1f(None, copia_f(quita(Path(CE.ERROR_MEDIDO_S1[0]).name))) or "")),
                   ("L3 · S1f con una copia con el error medido tocado: se niega",
                    "error medido" in (R.comprueba_enmiendas_s1f(None, copia_f(altera(Path(CE.ERROR_MEDIDO_S1[0]).name))) or "")),
                   ("S3b · A1–A21 de verdad, en real", R.comprueba_enmiendas_s3b(None) is None),
                   ("S3b · sin la A21: se niega (y la S3 de antes, con A1–A18, pasaría)",
                    "no existe" in (R.comprueba_enmiendas_s3b(None, copia_f(quita(a21_))) or "")
                    and R.comprueba_enmiendas_s3(None, copia_f(quita(a21_))) is None)]
        viejo_e = CE.ERROR_MEDIDO_S1
        CE.ERROR_MEDIDO_S1 = (viejo_e[0], "0" * 64)
        try:
            m_ = R.comprueba_enmiendas_s1f(None)
            lados_f.append(("S1f · con otra huella fijada del error medido, se niega", bool(m_) and "error medido" in m_))
        finally:
            CE.ERROR_MEDIDO_S1 = viejo_e
        ok("A21 · el ancla de S1f: en real, A1–A21 en sólo lectura y con su sha256 y el fichero del error medido por su huella (con la "
           "A21 alterada o sin ella, o con otra huella del error, se niega); y la de «S3b», A1–A21", all(x_ for _, x_ in lados_f), lados_f)
        ok("A16 y A18 · el ancla de la tanda S3: en real, A1–A18 en sólo lectura y con su sha256 (con la A16, la A17 o la A18 "
           "alteradas o sin ellas, se niega) y la v2 y la calibración de S1 congeladas por su huella, fijada también en "
           "comun/entradas (con otra v2 o con otra huella fijada, se niega)",
           all(x_ for _, x_ in lados_s3), lados_s3)
        # ---- M-B: un mensaje preparado que el escáner no pasa no se manda: se para antes de reservar
        E, _ = escenario(W, "tandas_escaner", puerto, 1000.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        n0 = len(srv.peticiones())
        rc, o, e = corre([PY_SIS, "-I", "-B", TANDAS_PY, "llama", "S1", "E0", "--mensaje-sha", msg1["mensaje_sha"], "--config",
                          CFG_PLENO, "--sha-config", SHA_PLENO, "--autorizacion", Path(E) / "tandas/real/S1/AUTORIZACION_E0.txt"],
                         entorno(E, ESCANER_EXTRA_ENSAYO="TurtleBot"))
        ok("M-B · tandas: con una regla de prueba que el mensaje de S1 no pasa, el lanzador no reserva ni manda (rc 3, «el escáner no "
           "pasa»): el libro vacío, ninguna llamada, sin carpeta E0",
           rc == 3 and "el escáner no pasa" in e and not libro(E) and len(srv.peticiones()) == n0
           and not (Path(E) / "tandas/real/S1/E0").exists(), e.strip()[-300:])
        # ---- L7: una llamada cuyos tokens reales pasan de los reservados; el tope deja la reserva y 0,05 $ más
        precios = R.tope_de(CM.CARPETA_BEDROCK_REAL)[1]
        x = R.reserva_por_llamada(precios, msg1["procedencia"]["tokens_estimados"]["total"], 65536)
        u = R.u_con_bedrock(precios)
        falta = 5 * x["usd_exacto"] - round(5 * u, 4)
        comp = R.techo4(falta) if falta > 1e-12 else 0.0
        E, _ = escenario(W, "tandas_exceso", puerto, round(round(5 * u, 4) + comp + 0.05, 4))
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        extra = R.techo4(30000 * precios["usd_por_millon_salida"] / 1e6)
        srv.encola([contenido(salida_s1("buena"), tokens_salida=65536 + 30000)] + [contenido(salida_s1("buena"))
                                                                                   for _ in range(4)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        cor = lee_json(Path(E) / "tandas/real/S1/E0/corrida.json") or {}
        filas = libro(E)[f0:]
        ok("L7 · tandas: la 1.ª llamada declara 30 000 tokens de salida de más (%s $ que no caben en los 0,05 $ que deja el tope): no "
           "se apunta, la orden interna para tras ESA llamada (rc 5) y el libro sólo tiene la reserva" % extra,
           rc == 5 and len(srv.peticiones()) - n0 == 1 and "no cabe en el tope" in (cor.get("parada") or "")
           and cor.get("excesos") == [{"k": 1, "usd": extra, "cabe": False}] and len(filas) == (2 if comp else 1),
           "rc %s · llamadas %d · %s · filas %s" % (rc, len(srv.peticiones()) - n0, cor.get("parada"),
                                                   [[f["llamadas"], f["reserva_usd"]] for f in filas]))
        for f_ in srv.cola():
            f_.unlink()
        E, _ = escenario(W, "tandas_exceso_cabe", puerto, 1000.0)
        prepara(E, "S1", args_s1)
        msg1 = mensaje_preparado(E, "S1")
        autoriza_tanda(E, "S1", "E0")
        srv.encola([contenido(salida_s1("buena"), tokens_salida=65536 + 30000)] + [contenido(salida_s1("buena"))
                                                                                   for _ in range(4)])
        n0, f0 = len(srv.peticiones()), len(libro(E))
        rc, o, e = llama_tanda(E, "S1", "E0", msg1["mensaje_sha"])
        cor = lee_json(Path(E) / "tandas/real/S1/E0/corrida.json") or {}
        filas = libro(E)[f0:]
        ok("L7 · tandas, por el otro lado: si cabe, el exceso se apunta en una fila de COMPLEMENTO de esa llamada (0 llamadas) y "
           "la tanda sigue (5 llamadas, CONGELADA)",
           rc == 0 and len(srv.peticiones()) - n0 == 5 and cor.get("excesos") == [{"k": 1, "usd": extra, "cabe": True}]
           and any(f["llamadas"] == 0 and "COMPLEMENTO de la llamada 1" in f["motivo"] and abs(f["reserva_usd"] - extra) < 1e-9
                   for f in filas), "rc %s · %s" % (rc, [[f["llamadas"], f["reserva_usd"]] for f in filas]))
        # ---- A5 en REAL, sin lanzar nada
        ancla = R.ancla_kimi()
        ok("A5 · real · anclas del lanzador de kimi-k2.5 (guiones, código y con_bedrock.sh por sha)",
           CM.comprueba_anclas(ancla, R.K, None) == "kimi-k2.5")
        cfg_uso, h_uso, modo, variante = CM.comprueba_config(ancla, R.K, str(CFG_PLENO), SHA_PLENO, None)
        ok("A5 · real · la configuración «pleno» congelada (a3b62a18…) y el arnés la acepta en modo real",
           modo == "real" and variante == "pleno" and h_uso == SHA_PLENO)
        CM.comprueba_sonda_previa(R.K / "real", SHA_PLENO, "real", "pleno")
        ok("A5 · real · la sonda del 28-nov pasó con esa configuración", True)
        pasa, info_p, mot = R.precio_de_tope(CM.CARPETA_BEDROCK_REAL / "tope.json", CFG_PLENO)
        t_ = info_p["tope"]
        ok("A5 · real · M1: tope.json manda en los precios (0,6 y 3,0 $/M; la entrada en caché, cobrada) y su salida máxima por "
           "llamada cubre la «pleno» (65 536): la reserva por llamada es %s $ (sólo se lee)" % info_p.get("reserva_por_llamada_usd"),
           pasa and (t_.get("usd_por_millon_entrada"), t_.get("usd_por_millon_salida")) == (0.6, 3.0)
           and t_.get("tokens_salida_max", 0) >= 65536, "; ".join(mot or []) or json.dumps(t_))
        dp = W / "precio_copias"
        dp.mkdir()
        tope_real = json.loads((CM.CARPETA_BEDROCK_REAL / "tope.json").read_text(encoding="utf-8"))
        casos_p = []
        for nombre_p, cambio, espera_p in (("igual", lambda t: None, True),
                                           ("salida máxima 16 384", lambda t: t["precios_pesimistas"].update(
                                               tokens_salida_max_por_llamada=16384), False),
                                           ("sin precio de salida", lambda t: t["precios_pesimistas"].pop("usd_por_millon_salida"),
                                            False),
                                           ("precio 0", lambda t: t["precios_pesimistas"].update(usd_por_millon_entrada=0),
                                            False)):
            t = copy.deepcopy(tope_real)
            cambio(t)
            f_ = dp / ("tope_%d.json" % len(casos_p))
            f_.write_text(json.dumps(t), encoding="utf-8")
            casos_p.append((nombre_p, R.precio_de_tope(f_, CFG_PLENO)[0] == espera_p))
        lt, rm_ = TANDAS_PY.read_text(encoding="utf-8"), RELEVO_PY.read_text(encoding="utf-8")
        ok("M1 · por los dos lados, sobre COPIAS de tope.json: igual pasa; con 16 384 de salida máxima, sin un precio o con un "
           "precio 0, no; y ni el lanzador de las tandas ni el relevo llaman a compara_precio (la fuente de Terra)",
           all(x for _, x in casos_p) and "CP.compara(" not in lt and "CP.compara(" not in rm_
           and "precio_de_tope(" in lt and "R.precio_de_tope(" in rm_, casos_p)
        mot_real = R.comprueba_preregistro(None)
        pr = W / "preregistro_prueba"
        pr.mkdir()
        fpr = pr / "PREREGISTRO_DE_PRUEBA.md"
        fpr.write_text("preregistro de prueba del ensayo en seco\n", encoding="utf-8")
        h_pr = sha(fpr)
        os.chmod(fpr, 0o444)
        lados = [("sólo lectura y su sha", R.motivo_preregistro(fpr, h_pr) is None),
                 ("otro sha", "sha256" in (R.motivo_preregistro(fpr, "0" * 64) or "")),
                 ("sin fijar", "no está congelado" in (R.motivo_preregistro(fpr, None) or "")),
                 ("no existe", "no existe" in (R.motivo_preregistro(pr / "no_hay.md", h_pr) or ""))]
        os.chmod(fpr, 0o644)
        lados.append(("escribible", "sólo lectura" in (R.motivo_preregistro(fpr, h_pr) or "")))
        alt = pr / CE.PREREGISTRO_NOMBRE
        alt.write_bytes(R.PREREGISTRO.read_bytes() + b"\n")
        os.chmod(alt, 0o444)
        lados.append(("una copia alterada del preregistro de verdad", "sha256" in (R.motivo_preregistro(alt, CE.PREREGISTRO_SHA)
                                                                                   or "")))
        ok("decisión 16 · real · CONGELADO (6-dic, e4db30b2…): las tandas y el relevo ya NO se niegan por el preregistro de verdad "
           "(R3/PREREGISTRO_RONDA3.md); con una copia alterada, sin fijar, inexistente o escribible, sí; en el ensayo no se exige; "
           "y los dos lanzadores lo miran", mot_real is None and CE.PREREGISTRO_SHA == "e4db30b284edd8dcddb0deb5e1351ed801f47862799c"
           "4d6b30255e49cd8cabcb" and R.comprueba_preregistro(W) is None and all(x for _, x in lados)
           and "R.comprueba_preregistro(ens)" in lt and "R.comprueba_preregistro(ens)" in rm_, [mot_real] + lados)
        ok("decisión 7 · real · el dominio del objetivo está aprobado (comun/dominio_objetivo.json): no para",
           R.comprueba_dominio(None) is None)
        datos = (W / "ensayo_tandas_acuerdo/tandas/real/S1/AUTORIZACION_E0.txt").read_bytes()
        mot = R.juzga_autorizacion(datos, "mantle·kimi-k2.5·C3S1·E0", SHA_PLENO, [], None)
        ok("A5 · real · una autorización del ensayo en seco no vale en real", bool(mot) and "ensayo" in mot, mot)
    finally:
        srv.para()


# ------------------------------------------------------------------ datos del relevo (v2 y calibración S3 sintéticas)
def datos_relevo(W):
    d = W / "datos"
    d.mkdir(exist_ok=True)
    v2 = lib_v2("buena")
    k3 = cal("S3", v2, liberacion_sha=CC.huella(v2))
    SQ.valida_calibracion(k3, v2, "S3", exige_sha=True, eventos=R.eventos("S3"))
    fv, fk = d / "liberacion_v2_sintetica.json", d / "calibracion_S3_sintetica.json"
    if not fv.exists():
        CC.escribe_canonico(fv, v2)
        CC.escribe_canonico(fk, k3)
    return v2, k3, fv, sha(fv), fk, sha(fk)


def autoriza_relevo(E, n, h, datos, cfg=CFG_PLENO, palabras=PALABRAS):
    _, _, fv, hv, fk, hk = datos
    rc, o, e = corre([PY_SIS, "-I", "-B", RELEVO_PY, "autoriza", "--llamadas", n, "--horas", h, "--config", cfg,
                      "--liberacion", fv, "--sha-liberacion", hv, "--calibracion", fk, "--sha-calibracion", hk],
                     entorno(E), entrada=palabras)
    ruta = None
    if rc == 0 and "escrita: " in o:
        ruta = Path(o.split("escrita: ", 1)[1].split(" · ", 1)[0])
    return rc, (o + e).strip(), ruta


def lanza_relevo(E, lugar, aut, datos, cfg=CFG_PLENO, sha_cfg=None, extra_env=None, log=None):
    _, _, fv, hv, fk, hk = datos
    cmd = [PY_SIS, "-I", "-B", str(RELEVO_PY), "lanza"] + [str(x) for x in lugar] + [
        "--autorizacion", str(aut), "--config", str(cfg), "--sha-config", sha_cfg or sha(cfg), "--liberacion", str(fv),
        "--sha-liberacion", hv, "--calibracion", str(fk), "--sha-calibracion", hk]
    out = open(log, "w") if log else subprocess.DEVNULL
    antes = corridas(E)
    p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, env=entorno(E, **(extra_env or {})))
    p.corridas_antes = antes
    return p


def corridas(E):
    d = Path(E) / "relevo" / "real" / "corridas"
    return sorted(d.iterdir()) if d.is_dir() else []


def espera_arranque(E, p, tope=40, antes=None):
    """La corrida NUEVA de este lanzamiento (no una de antes), cuando ya ha escrito su «arranque»."""
    antes = set(antes if antes is not None else getattr(p, "corridas_antes", ()))
    t0 = time.time()
    while time.time() - t0 < tope:
        nuevas = [c for c in corridas(E) if c not in antes]
        if nuevas and any(x.get("evento") == "arranque" for x in jsonl(nuevas[-1] / "registro.jsonl")):
            return nuevas[-1]
        if p.poll() is not None:
            return nuevas[-1] if nuevas else None
        time.sleep(0.2)
    return None


def espera(p, tope=60):
    try:
        return p.wait(timeout=tope)
    except subprocess.TimeoutExpired:
        p.terminate()
        p.wait(timeout=10)
        return None


def escribe_peticion(Rdir, pet, nombre=None):
    nombre = nombre or "peticion_%s.json" % pet["id"]
    tmp = Path(Rdir) / (".%s.tmp" % nombre)
    tmp.write_bytes((json.dumps(pet, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8"))
    os.replace(tmp, Path(Rdir) / nombre)


LECT = {"d": 0.8, "l": 0.0, "theta_deg": 0.0, "laser_min_m": None}
CAN = {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": 0.1, "holgura_der_m": 0.1, "cov_xx": 5e-05, "cov_xy": 0.0,
       "cov_yy": 5e-05, "cov_yawyaw": 7.615435494667714e-05}


def pet_c2(ident, frontera=0):
    return {"id": ident, "politica": "C2", "condicion": "SECO", "frontera": frontera,
            "estado": {"lecturas": dict(LECT), "canales": dict(CAN)}, "base": None, "creada": time.strftime("%Y-%m-%d %H:%M:%S %Z")}


def pet_c3(ident, datos, frontera=0, canales=None):
    v2, k3 = datos[0], datos[1]
    can = dict(CAN, **(canales or {}))
    base = json.loads(json.dumps(CB.calcula_base(frontera, dict(LECT), can, v2, k3)))
    return {"id": ident, "politica": "C3", "condicion": "SECO", "frontera": frontera,
            "estado": {"lecturas": dict(LECT), "canales": can}, "base": base, "creada": time.strftime("%Y-%m-%d %H:%M:%S %Z")}


def respuesta(Rdir, ident):
    return lee_json(Path(Rdir) / ("respuesta_%s.json" % ident))


def espera_respuesta(Rdir, ident, tope=30):
    t0 = time.time()
    while time.time() - t0 < tope:
        r = respuesta(Rdir, ident)
        if r is not None:
            return r
        time.sleep(0.1)
    return None


def anticipo_cubre(precios, exactos, n_cb=1):
    """Cuántas de las llamadas (sus cuentas exactas, en orden) cubre el anticipo de n_cb llamadas, con la regla de
    relevo_mac._reserva: el crédito es la fila de con_bedrock.sh (round(n_cb × u, 4)) y cubre una llamada si llega para su
    cuenta exacta."""
    credito, k = round(n_cb * R.u_con_bedrock(precios), 4), 0
    for x in exactos:
        if credito + 1e-9 < x:
            break
        credito -= x
        k += 1
    return k


def forma_respuesta(r):
    return (isinstance(r, dict) and set(r) == {"id", "decision", "llamada", "error"} and isinstance(r["llamada"], dict)
            and set(r["llamada"]) == {"estado", "modelo", "finish", "tokens_in", "tokens_out", "mensaje_sha"})


C2_CROSS = {"accion": "Cross", "objetivo": None, "motivo": "seco: Cross"}
C3_CROSS = {"rol": "crossing", "participante": "navigation", "modo": "act", "objetivo": None, "motivo": "seco: crossing"}


# ------------------------------------------------------------------ (b) el relevo de punta a punta con el bucle del gemelo
CONDS = [("C01", 0.8, 0.08, -4.0, ["B1", "C2", "C3"]), ("C02", 0.65, 0.16, 12.0, ["C3", "B1", "C2"]),
         ("C03", 0.65, 0.12, -12.0, ["C2", "C3", "B1"]), ("C04", 0.65, -0.12, 16.0, ["C3", "C2", "B1"]),
         ("C05", 0.8, 0.04, 12.0, ["B1", "C3", "C2"]), ("C06", 0.5, 0.08, -4.0, ["C3", "C2", "B1"]),
         ("C07", 0.8, 0.16, 12.0, ["C2", "C3", "B1"]), ("C08", 1.5, 0.0, 0.0, ["C2", "C3", "B1"]),
         ("C09", 0.8, 0.08, 0.0, ["B1", "C3", "C2"])]   # las poses del ensayo en seco del runtime (prueba_runtime_r3.py)


def despliegue_para_el_ensayo(W):
    """El despliegue del runtime tal cual, si su acta casa; si no, una COPIA con el acta rehecha (no se toca runtime/)."""
    sys.path.insert(0, str(DESP))
    import importlib.util
    spec = importlib.util.spec_from_file_location("acta_r3_ensayo", str(DESP / "acta_r3.py"))
    AR = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(AR)
    try:
        AR.comprueba(str(DESP), str(DESP / AR.NOMBRE), sha(DESP / AR.NOMBRE))
        return DESP, sha(DESP / AR.NOMBRE), "el de maquinaria/runtime/despliegue_r3, con su acta"
    except AR.Rechazo as e:
        motivo = str(e)
    copia = W / "despliegue_copia"
    shutil.copytree(DESP, copia, ignore=shutil.ignore_patterns("salidas", "relevo", "__pycache__"))
    r = subprocess.run([PY_RT, "-I", "-B", str(copia / "acta_r3.py"), "escribe", "--rehaz"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("no se rehace el acta en la copia: %s" % (r.stderr or r.stdout)[-300:])
    return copia, sha(copia / AR.NOMBRE), ("una COPIA del despliegue con el acta rehecha: la de despliegue_r3 no casa hoy con "
                                          "su código (%s)" % motivo[:200])


def parte_b(W, datos):
    di("\n== (b) EL RELEVO EN MODO LOCAL, DE PUNTA A PUNTA: el bucle del gemelo en seco, el servidor falso decidiendo, y repite.py ==")
    D, acta_sha, como = despliegue_para_el_ensayo(W)
    di("   runtime: %s" % como)
    puerto = puerto_libre()
    E, _ = escenario(W, "relevo_e2e", puerto, 100.0)
    Rdir, S = W / "relevo_e2e", W / "salidas_e2e"
    Rdir.mkdir()
    srv = Servidor(W / "servidor_b", puerto, relevo=Rdir)
    cond = W / "datos" / "condiciones_seco.json"
    cond.write_text(json.dumps({"fase": "ronda 3 · ENSAYO EN SECO del relevo: condiciones SINTÉTICAS (poses de prueba)",
                                "condiciones": [dict(id=i, d=d, l=l, th=t, orden=o) for i, d, l, t, o in CONDS]}, indent=1))
    try:
        rc, txt, aut = autoriza_relevo(E, 200, 1, datos)
        ok("B · autorización de la corrida (clave mantle·kimi-k2.5·relevo·R3, «Límites: 200 llamadas · 1 h», montaje por huella)",
           rc == 0 and aut and "Límites: 200 llamadas · 1 h" in aut.read_text() and "montaje sha256 " in aut.read_text(), txt[-300:])
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_e2e.log")
        corr = espera_arranque(E, p)
        ok("B · el relevo arranca dentro de la copia de con_bedrock.sh (registro «arranque»)", corr is not None,
           (W / "relevo_e2e.log").read_text()[-400:] if (W / "relevo_e2e.log").exists() else "")
        if corr is None:
            return
        arr = next(x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "arranque")
        ok("B · con_bedrock.sh pidió la clave para 2 h (anticipo de 1 llamada + 1), más que la hora de la autorización",
           arr.get("horas_clave") == "2" and arr["anticipo"]["llamadas"] == 1 and arr["limites"]["horas"] == 1.0,
           json.dumps({k: arr.get(k) for k in ("horas_clave", "anticipo", "limites")}))
        t0 = time.time()
        rc, o, e = corre([PY_RT, "-I", "-B", D / "fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco",
                          "--relevo", Rdir, "--salidas", S, "--condiciones", cond, "--liberacion", datos[2],
                          "--calibracion", datos[4], "--tope-relevo-s", "120"], entorno(), tope=1200)
        (W / "bucle_e2e.log").write_text(o + e)
        ok("B · el bucle del gemelo en seco termina (código 0, «FIN») en %.0f s" % (time.time() - t0), rc == 0 and "FIN " in o,
           "rc %d · %s" % (rc, (e.strip().splitlines() or o.strip().splitlines() or ["?"])[-1][:300]))
        (E / "relevo" / "real" / "PARAR").write_text("fin del ensayo\n")
        rc_r = espera(p, 60)
        reg = jsonl(corr / "registro.jsonl")
        par = next((x for x in reg if x["evento"] == "parada"), {})
        ok("B · el relevo se para con el fichero de parada del Mac (rc 0) y lo avisa en el registro",
           rc_r == 0 and "fichero de parada" in par.get("motivo", ""), json.dumps(par, ensure_ascii=False)[:300])
        lat = lee_json(Rdir / "latido_relevo.json") or {}
        ok("M-A · el relevo LATE desde un hilo mientras corre: latido_relevo.json en la carpeta del relevo, con su contador, y en la "
           "parada el número de latidos (ninguno fallido)",
           lat.get("n", 0) >= 1 and par.get("latidos", 0) >= 1 and par.get("latidos_fallidos") == 0 and lat.get("n") == par.get("latidos"),
           json.dumps({"latido": lat, "latidos": par.get("latidos"), "fallidos": par.get("latidos_fallidos")}, ensure_ascii=False))
        ens = jsonl(S / "ensayos.jsonl")
        decs = [(f["politica"], d) for f in ens for d in (f.get("episodio") or {}).get("decisiones") or []
                if f["politica"] in ("C2", "C3")]
        con_rel = [d for _, d in decs if isinstance(d.get("relevo"), dict)]
        pets = sorted(n for n in os.listdir(Rdir) if n.startswith("peticion_"))
        resps = {n[len("respuesta_"):-5]: lee_json(Rdir / n) for n in os.listdir(Rdir) if n.startswith("respuesta_")}
        llam = [x for x in reg if x["evento"] == "llamada"]
        ok("B · cada petición del bucle tiene UNA respuesta del relevo, con la forma del contrato §7, y todas con decisión",
           len(pets) == len(resps) == len(con_rel) > 0 and all(forma_respuesta(r) and r["decision"] is not None and r["error"] is None
                                                               for r in resps.values()),
           "%d peticiones · %d respuestas · %d fronteras con relevo" % (len(pets), len(resps), len(con_rel)))
        ok("B · todas respondidas a tiempo y usadas por el bucle (relevo.estado «respondida»)",
           all(d["relevo"]["estado"] == "respondida" for d in con_rel), sorted({d["relevo"]["estado"] for d in con_rel}))
        pet_srv = srv.peticiones()
        dec_para = [x.get("decidido_para") for x in pet_srv]
        ok("B · una llamada al servidor por petición (%d), cada una con el mensaje de SU petición (mensaje_sha de la respuesta = "
           "huella de lo que llegó)" % len(pet_srv),
           len(pet_srv) == len(llam) == len(pets) and sorted(dec_para) == sorted(x["id"] for x in llam) and all(
               CC.huella({"sistema": q["cuerpo"]["messages"][0]["content"], "usuario": q["cuerpo"]["messages"][1]["content"]})
               == resps[q["decidido_para"]]["llamada"]["mensaje_sha"] for q in pet_srv),
           "%d al servidor · %d llamadas en el registro" % (len(pet_srv), len(llam)))
        pleno = {"model": R.MODELO, "max_completion_tokens": 65536, "temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
        ok("B · el cuerpo de cada llamada es el de la «pleno» (65 536 de salida, decisión 8), y nada más",
           all({k: q["cuerpo"].get(k) for k in pleno} == pleno and set(q["cuerpo"]) == set(pleno) | {"messages"} for q in pet_srv))
        reglas = sorted({"%s:%s" % (pol, d.get("regla")) for pol, d in decs})
        ok("B · el bucle usa las decisiones: Cross y Target en C2; crossing y prepararse (admitida por la puerta) en C3",
           {"C2:Cross", "C2:Target", "C3:crossing", "C3:prepararse"} <= set(reglas), reglas)
        filas = libro(E)
        nuevas = [f for f in filas if "RELEVO de la ronda 3 · llamada" in f["motivo"]]
        reservado = sum(x["reserva"]["usd"] for x in llam)
        cubiertas = sum(x["reserva"]["usd"] for x in llam if x["reserva"]["cubierta_por"] == "anticipo")
        ok("B · el gasto: el anticipo es la fila de con_bedrock.sh (1 llamada, a la diezmilésima) y sólo cubre una llamada si "
           "llega para su cuenta exacta; las demás, UNA fila del libro cada una, con la misma cuenta; el libro reserva todo lo "
           "llamado",
           filas[0]["llamadas"] == 1 and "anticipo de 1 llamada" in filas[0]["motivo"] and len(nuevas) == sum(
               1 for x in llam if x["reserva"]["cubierta_por"] == "fila_nueva") and abs(
               sum(f["reserva_usd"] for f in nuevas) + cubiertas - reservado) < 1e-9 and cubiertas <= filas[0]["reserva_usd"] + 1e-9,
           "anticipo %s $ · cubiertas por él %d (%.4f $) · filas nuevas %d (%.4f $) · por llamada %s" % (
               filas[0]["reserva_usd"], sum(1 for x in llam if x["reserva"]["cubierta_por"] == "anticipo"), cubiertas, len(nuevas),
               sum(f["reserva_usd"] for f in nuevas), sorted({x["reserva"]["usd"] for x in llam})))
        ok("B · el razonamiento queda aparte (razonamiento/<id>.reasoning_content.txt), uno por llamada, y no aparece en las "
           "respuestas del relevo, su registro ni las salidas del bucle",
           len(list((corr / "razonamiento").glob("*.txt"))) == len(llam) and not ficheros_con_marca(Rdir)
           and not ficheros_con_marca(corr) and not ficheros_con_marca(S), "%d ficheros de razonamiento" % len(
               list((corr / "razonamiento").glob("*.txt"))))
        ok("B · la base de cada petición de C3 es la que da comun/base.py con la v2 y la calibración fijadas (se informa)",
           all((x.get("base") or {}).get("coincide_con_comun") for x in llam if x["politica"] == "C3"))
        cab = sorted(S.glob("cabecera_*.json"))[-1]
        rc, o, e = corre([PY_RT, "-I", "-B", REPITE, "--ensayos", S / "ensayos.jsonl", "--liberacion", datos[2], "--calibracion",
                          datos[4], "--comun", D / "comun", "--relevo", Rdir, "--cabecera", cab, "--despliegue", D], entorno())
        (W / "repite_e2e.log").write_text(o + e)
        ok("B · runtime/repite.py sobre el registro, la carpeta del relevo y la cabecera: 0 diferencias",
           rc == 0 and "0 diferencias" in o, (o + e).strip()[-600:])
        di("   " + [l for l in o.splitlines() if "comparaciones" in l or "peticiones_comprobadas" in l][-1][:300]
           if any("comparaciones" in l for l in o.splitlines()) else "   (sin recuentos de repite.py)")
    finally:
        srv.para()


# ------------------------------------------------------------------ (c) los cortes y lo que no se llama
def parte_c(W, datos):
    di("\n== (c) LOS CORTES DEL RELEVO Y LO QUE NO SE LLAMA ==")
    puerto = puerto_libre()
    srv = Servidor(W / "servidor_c", puerto)
    try:
        # ---- C1: autorización agotada por llamadas (2 de 2) con 3 peticiones esperando
        E, _ = escenario(W, "relevo_c1", puerto, 100.0)
        Rdir = W / "relevo_c1"
        Rdir.mkdir()
        rc, txt, aut1 = autoriza_relevo(E, 2, 1, datos)
        for i in (1, 2, 3):
            escribe_peticion(Rdir, pet_c2("c1_p%d" % i))
        srv.encola([contenido(C2_CROSS) for _ in range(3)])
        n0 = len(srv.peticiones())
        p = lanza_relevo(E, ["--local", Rdir], aut1, datos, log=W / "relevo_c1.log")
        rc = espera(p, 60)
        corr = espera_arranque(E, p)
        par = next((x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "parada"), {})
        r3 = respuesta(Rdir, "c1_p3")
        ok("C1 · autorización agotada (2 de 2 llamadas): rc 10, 2 llamadas, y la 3.ª petición recibe «relevo parado», sin llamar",
           rc == 10 and len(srv.peticiones()) - n0 == 2 and all((respuesta(Rdir, "c1_p%d" % i) or {}).get("decision") == C2_CROSS
                                                                for i in (1, 2))
           and r3 and r3["decision"] is None and "relevo parado (autorización agotada: 2 de 2 llamadas)" in r3["error"]
           and r3["llamada"]["estado"] == "error" and "autorización agotada" in par.get("motivo", ""),
           "rc %s · llamadas %d · %s" % (rc, len(srv.peticiones()) - n0, json.dumps(r3, ensure_ascii=False)[:300]))
        reg1 = [x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "llamada"]
        k1 = anticipo_cubre(R.tope_de(Path(E) / "con_bedrock_copia")[1], [x["reserva"]["usd_exacto"] for x in reg1])
        ok("C1 · la cuenta del anticipo: la fila de con_bedrock.sh (%s $) cubre %d de las 2 llamadas (cada una cuesta %s $ "
           "exactos); las demás abren su fila: el libro tiene la del anticipo y %d más" % (
               libro(E)[0]["reserva_usd"] if libro(E) else "?", k1, sorted({x["reserva"]["usd_exacto"] for x in reg1}), 2 - k1),
           len(libro(E)) == 1 + (2 - k1) and par.get("filas_nuevas_del_libro") == 2 - k1
           and [x["reserva"]["cubierta_por"] for x in reg1] == ["anticipo"] * k1 + ["fila_nueva"] * (2 - k1),
           json.dumps([[f["llamadas"], f["reserva_usd"]] for f in libro(E)]))
        for x in srv.cola():
            x.unlink()
        # ---- A24 §1: el motivo de más de 200 caracteres, RECORTADO en el relevo (comun/esquemas) y apuntado en su registro; la
        #      respuesta conserva la forma del §7; y la puerta del bucle da sobre lo publicado lo mismo que sobre lo que dijo el modelo
        from comun import puerta as PU_
        E24, _ = escenario(W, "relevo_a24", puerto, 100.0)
        R24 = W / "relevo_a24"
        R24.mkdir()
        rc_a, txt_a, aut24 = autoriza_relevo(E24, 10, 1, datos)
        m200, m201, m204 = "a" * 199 + "z", "b" * 200 + "z", "c" * 203 + "z"
        casos24 = [("a24_c2_201", pet_c2("a24_c2_201"), dict(C2_CROSS, motivo=m201)),
                   ("a24_c3_204", pet_c3("a24_c3_204", datos), dict(C3_CROSS, motivo=m204)),
                   ("a24_c2_200", pet_c2("a24_c2_200"), dict(C2_CROSS, motivo=m200)),
                   ("a24_c3_200", pet_c3("a24_c3_200", datos), dict(C3_CROSS, motivo=m200)),
                   ("a24_c3_noes", pet_c3("a24_c3_noes", datos), dict(C3_CROSS, motivo=7))]
        p24 = lanza_relevo(E24, ["--local", R24], aut24, datos, log=W / "relevo_a24.log")
        resp24 = {}
        for ident, pet, d_ in casos24:                       # de una en una: el servidor falso contesta en orden
            srv.encola([contenido(d_)])
            escribe_peticion(R24, pet)
            resp24[ident] = espera_respuesta(R24, ident, 60)
        (E24 / "relevo" / "real" / "PARAR").write_text("fin del ensayo\n")
        espera(p24, 60)
        corr24 = espera_arranque(E24, p24)
        reg24 = {x["id"]: (x.get("motivo_recortado"), x.get("motivo_caracteres"), x.get("error"))
                 for x in jsonl(corr24 / "registro.jsonl") if x["evento"] == "llamada"} if corr24 else {}
        can_ = lambda pose: dict(CAN)                                              # noqa: E731

        def veredicto(dd, base):
            try:
                return PU_.puerta(dd, base, datos[0], datos[1], can_)
            except Exception as ex_:                                          # noqa: BLE001
                return {"error": type(ex_).__name__}
        dec204 = (resp24.get("a24_c3_204") or {}).get("decision")
        lados24 = [("la autorización", rc_a == 0),
                   ("las cinco respuestas, con la forma del §7", all(forma_respuesta(resp24.get(i)) for i, _, _ in casos24)),
                   ("201 y 204: la decisión publicada, con el motivo en sus primeros 200; sin error",
                    all((resp24.get(i) or {}).get("error") is None and ((resp24.get(i) or {}).get("decision") or {}).get("motivo")
                        == m[:200] for i, m in (("a24_c2_201", m201), ("a24_c3_204", m204)))),
                   ("200 justos: tal cual", all(((resp24.get(i) or {}).get("decision") or {}).get("motivo") == m200
                                                for i in ("a24_c2_200", "a24_c3_200"))),
                   ("un motivo que no es texto: como antes (forma: decision_esquema, sin decisión)",
                    bool(resp24.get("a24_c3_noes")) and resp24["a24_c3_noes"].get("decision") is None
                    and resp24["a24_c3_noes"].get("error") == "forma: decision_esquema: decision_c3.motivo"),
                   ("el registro del relevo: recortado y cuántos caracteres",
                    {k: v[:2] for k, v in reg24.items()} == {"a24_c2_201": (True, 201), "a24_c3_204": (True, 204),
                                                             "a24_c2_200": (False, 200), "a24_c3_200": (False, 200),
                                                             "a24_c3_noes": (None, None)}),
                   ("el relevo y la puerta, de acuerdo: la decisión publicada, la del modelo sin recortar y la de motivo corto dan el "
                    "mismo veredicto; y el motivo que no es texto, rechazado por los dos con el mismo código",
                    veredicto(dec204, casos24[1][1]["base"])
                    == veredicto(casos24[1][2], casos24[1][1]["base"])
                    == veredicto(C3_CROSS, casos24[1][1]["base"])
                    and veredicto(casos24[4][2], casos24[4][1]["base"])["codigo"] == "decision_esquema")]
        ok("A24 §1 · el relevo recorta el motivo de más de 200 caracteres (201 y 204, C2 y C3) a sus primeros 200, no toca 200 justos, "
           "rechaza como antes un motivo que no es texto, lo apunta en su registro (motivo_recortado, motivo_caracteres), publica la "
           "forma del §7, y la puerta del bucle está de acuerdo", all(x for _, x in lados24),
           {"lados": lados24, "registro": {k: v[:2] for k, v in reg24.items()},
            "veredicto": veredicto(dec204, casos24[1][1]["base"])})
        for x in srv.cola():
            x.unlink()
        # ---- C1b: autorización agotada por horas (0,002 h ≈ 7 s), sin peticiones
        rc_a, txt, aut = autoriza_relevo(E, 50, 0.002, datos)
        t0 = time.time()
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c1b.log")
        rc = espera(p, 90)
        par = next((x for x in jsonl(espera_arranque(E, p) / "registro.jsonl") if x["evento"] == "parada"), {})
        ok("C1 · autorización agotada por horas (0,002 h): rc 10 a los %.0f s, sin llamar" % (time.time() - t0),
           rc == 10 and "autorización agotada: 0.002 h" in par.get("motivo", "") and par.get("llamadas") == 0, par.get("motivo"))
        # ---- C5 (en la misma carpeta): lo que no se llama y lo que no vale
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        (Rdir / "respuesta_c1_p1.json").unlink()                     # una respuesta perdida de una petición YA llamada
        escribe_peticion(Rdir, pet_c2("c5_ya"))
        h_ya = "respuesta escrita antes por otro"
        (Rdir / "respuesta_c5_ya.json").write_text(json.dumps({"id": "c5_ya", "nota": h_ya}))
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c5.log")
        corr = espera_arranque(E, p)
        n0 = len(srv.peticiones())
        r = espera_respuesta(Rdir, "c1_p1")
        ok("C5 · una petición ya llamada en una corrida anterior (su respuesta se perdió) no se vuelve a llamar: error, sin llamada",
           r and r["decision"] is None and "ya se llamó" in r["error"] and len(srv.peticiones()) == n0, json.dumps(r)[:300])
        ok("C5 · una petición que ya tiene respuesta no se toca (ni se llama ni se pisa)",
           json.loads((Rdir / "respuesta_c5_ya.json").read_text()).get("nota") == h_ya)
        casos = []
        mala = pet_c2("c5_mal")
        mala["sobra"] = 1
        casos.append(("petición con una clave de más", mala, None, "peticion_mal_formada", False))
        otra = pet_c2("c5_otro_id")
        casos.append(("id de dentro distinto del nombre", dict(otra, id="c5_no_es"), "peticion_c5_otro_id.json",
                      "no es el del nombre", False))
        casos.append(("C3 con 0 candidatos", pet_c3("c5_sin_cand", datos, canales={"holgura_izq_m": 0.0}), None,
                      "sin_candidatos: no se llama", False))
        p3 = pet_c3("c5_base_otra", datos)
        p3["base"] = dict(p3["base"], liberacion_sha="0" * 64)
        casos.append(("C3 cuya base no es de la v2 fijada (el mensaje no se monta)", p3, None, "no se monta el mensaje", False))
        p4 = pet_c3("c5_base_tocada", datos)
        p4["base"]["g"]["z_prueba"] = "no" if p4["base"]["g"]["z_prueba"] == "yes" else "yes"
        casos.append(("L6 · C3 con la base tocada (g de z_prueba al revés; las huellas, bien): no casa con comun/base.py", p4, None,
                      "base_no_casa", False))
        casos.append(("C2 válida", pet_c2("c5_c2_ok"), contenido(C2_CROSS), None, True))
        casos.append(("C3 válida (crossing)", pet_c3("c5_c3_ok", datos), contenido(C3_CROSS), None, True))
        casos.append(("salida con forma mala (Cross con objetivo)", pet_c2("c5_forma"),
                      contenido({"accion": "Cross", "objetivo": {"d": 0.5, "l": 0.0, "theta_deg": 0.0}, "motivo": "x"}),
                      "forma: decision_esquema", True))
        # A12 §2 (M1b): un número que no cabe y un anidamiento hondo son códigos, y el relevo no se cae; A12 §3 (GL): las
        # decisiones de C2 y C3 vuelven al lector estricto (una alternativa en JSON y la elegida en prosa no se toma)
        casos.append(("A12 §2 · C2 Target con un entero de 400 cifras en el objetivo", pet_c2("c5_a12_entero"),
                      contenido({"accion": "Target", "objetivo": {"d": int("9" * 400), "l": 0.0, "theta_deg": 0.0},
                                 "motivo": "x"}), "forma: decision_esquema", True))
        casos.append(("A12 §2 · C3 con un anidamiento de 5000 niveles", pet_c3("c5_a12_hondo", datos),
                      contenido(C3_CROSS, content='{"rol": ' + "[" * 5000 + "]" * 5000 + "}"), "forma: no_parseable", True))
        casos.append(("A12 §3 · C2: una alternativa en JSON («Cross») y la elegida en prosa: el lector estricto no la toma",
                      pet_c2("c5_a12_prosa"), contenido(C2_CROSS, content="Option %s is unsafe here; I abort instead."
                                                       % json.dumps(C2_CROSS)), "forma: no_parseable", True))
        casos.append(("A12 §3 · C3: una alternativa en JSON (crossing) y la abstención en prosa: no se toma",
                      pet_c3("c5_a12_prosa3", datos), contenido(C3_CROSS, content="I considered %s but I abstain (no role)."
                                                               % json.dumps(C3_CROSS)), "forma: no_parseable", True))
        # A19 §5: un rechazo lleva el código y la ruta del campo; nada del texto del modelo (ni el valor ni las claves de más)
        TEXTOS_A19 = ("Cross right now because the left gap is wide", "the robot itself MODELTEXT", "zz_clave_del_modelo")
        casos.append(("A19 §5 · C2 con prosa en «accion»", pet_c2("c5_a19_accion"),
                      contenido(dict(C2_CROSS, accion=TEXTOS_A19[0])), "forma: decision_esquema: decision_c2.accion", True))
        casos.append(("A19 §5 · C3 con prosa en «participante»", pet_c3("c5_a19_part", datos),
                      contenido(dict(C3_CROSS, participante=TEXTOS_A19[1])), "forma: decision_esquema: decision_c3.participante",
                      True))
        casos.append(("A19 §5 · C2 con una clave de más", pet_c2("c5_a19_clave"),
                      contenido(dict(C2_CROSS, **{TEXTOS_A19[2]: 1})), "forma: decision_esquema: decision_c2", True))
        casos.append(("otro modelo devuelto", pet_c2("c5_otro_modelo"), contenido(C2_CROSS, model="otro.modelo"), "otro_modelo",
                      True))
        casos.append(("salida cortada (finish length)", pet_c2("c5_finish"), contenido(C2_CROSS, finish_reason="length"),
                      "finish: length", True))
        casos.append(("L7 · C2 válida que declara 80 000 tokens de salida de más (se usa; el exceso se reserva)",
                      pet_c2("c5_exceso"), contenido(C2_CROSS, tokens_salida=65536 + 80000), None, True))
        for nombre, pet, extra, espera_err, llama_ in casos:
            n0 = len(srv.peticiones())
            if isinstance(extra, dict):
                srv.encola([extra])
            nombre_f = extra if isinstance(extra, str) else None
            escribe_peticion(Rdir, pet, nombre=nombre_f)
            ident = nombre_f[len("peticion_"):-5] if nombre_f else pet["id"]
            r = espera_respuesta(Rdir, ident)
            llamadas = len(srv.peticiones()) - n0
            if espera_err is None:
                bien = r and forma_respuesta(r) and r["error"] is None and r["decision"] is not None and r["llamada"]["estado"] == "OK"
            else:
                bien = r and forma_respuesta(r) and r["decision"] is None and espera_err in (r["error"] or "")
            ok("C5 · %s → %s, %s" % (nombre, "decisión" if espera_err is None else "error «%s»" % espera_err,
                                     "UNA llamada" if llama_ else "sin llamar"), bien and llamadas == (1 if llama_ else 0),
               "llamadas %d · %s" % (llamadas, json.dumps(r, ensure_ascii=False)[:300]))
        errores_a19 = {i_: json.loads((Rdir / ("respuesta_%s.json" % i_)).read_text()).get("error")
                       for i_ in ("c5_a19_accion", "c5_a19_part", "c5_a19_clave")}
        (Rdir / "PARAR_RELEVO").write_text("fin\n")
        rc = espera(p, 30)
        reg = jsonl(corr / "registro.jsonl")
        ll = [x for x in reg if x["evento"] == "llamada"]
        texto_reg = (corr / "registro.jsonl").read_text(encoding="utf-8")
        ok("A19 §5 · el rechazo de una decisión lleva SÓLO el código y la ruta del campo, en la respuesta y en el registro del "
           "relevo: ni la prosa del modelo ni el nombre de su clave de más",
           errores_a19 == {"c5_a19_accion": "forma: decision_esquema: decision_c2.accion",
                           "c5_a19_part": "forma: decision_esquema: decision_c3.participante",
                           "c5_a19_clave": "forma: decision_esquema: decision_c2"}
           and not any(t_ in texto_reg for t_ in TEXTOS_A19)
           and not any(t_ in (Rdir / ("respuesta_%s.json" % i_)).read_text() for i_ in errores_a19 for t_ in TEXTOS_A19),
           errores_a19)
        n_ll = sum(1 for c_ in casos if c_[4])                       # 6, y 4 más de la A12 (todas con error de forma)
        n_err = sum(1 for c_ in casos if c_[4] and c_[3] is not None)
        ok("C5 · los errores de forma, de modelo y de finish NO son de transporte: el relevo sigue; se para con PARAR_RELEVO (rc 0)",
           rc == 0 and "PARAR_RELEVO" in next((x for x in reg if x["evento"] == "parada"), {}).get("motivo", "")
           and len(ll) == n_ll == 13, "rc %s · %d llamadas" % (rc, len(ll)))
        ok("C5 · el registro lleva el modelo, el finish, los tokens y la reserva de cada llamada, y ni el texto ni el razonamiento",
           all({"modelo_devuelto", "finish", "tokens_in", "tokens_out", "reserva", "mensaje_sha"} <= set(x) for x in ll)
           and not ficheros_con_marca(corr) and len(list((corr / "razonamiento").glob("*.txt"))) == n_ll)
        exc = [x for x in reg if x["evento"] == "exceso"]
        extra = R.techo4(80000 * R.tope_de(Path(E) / "con_bedrock_copia")[1]["usd_por_millon_salida"] / 1e6)
        fx = [f for f in libro(E) if "COMPLEMENTO de la llamada" in f["motivo"]]
        ok("L7 · el relevo registra el exceso de c5_exceso (%s $) y, como pasa del crédito del anticipo, lo apunta en una fila de "
           "COMPLEMENTO (0 llamadas)" % extra,
           [(x["id"], x["usd"]) for x in exc] == [("c5_exceso", extra)] and len(fx) == 1 and fx[0]["llamadas"] == 0
           and abs(fx[0]["reserva_usd"] - extra) < 1e-9 and "c5_exceso" in fx[0]["motivo"],
           json.dumps({"excesos": exc, "filas": [[f["llamadas"], f["reserva_usd"]] for f in fx]}, ensure_ascii=False)[:400])
        rc, o, e = corre([PY_SIS, "-I", "-B", RELEVO_PY, "resumen", corr], entorno(E))
        rs = json.loads(o) if rc == 0 else {}
        ok("C5 · «resumen» de la corrida: %d llamadas, %d con error (forma, modelo, finish, los 4 de la A12 y los 3 de la A19), sin "
           "el razonamiento" % (n_ll, n_err), rs.get("llamadas") == n_ll and rs.get("con_error") == n_err == 10 and MARCA not in o,
           (o or e)[-300:])
        (Rdir / "PARAR_RELEVO").unlink()
        # ---- C2: no cabe el gasto (el tope deja el anticipo, las llamadas que cubra y 2 filas más)
        sys.path.insert(0, str(MAQ / "relevo"))
        import relevo_mac as RM
        precios = R.tope_de(CM.CARPETA_BEDROCK_REAL)[1]
        x3 = R.reserva_por_llamada(precios, RM.tokens_de(RM.muestras(datos[2], datos[3], datos[4], datos[5], datos[0],
                                                                     datos[1])["C3"]), 65536)
        k2 = anticipo_cubre(precios, [x3["usd_exacto"]] * 5)
        fila_ant = round(R.u_con_bedrock(precios), 4)
        E, _ = escenario(W, "relevo_c2", puerto, round(fila_ant + 2 * x3["usd"] + 0.1, 4))
        Rdir = W / "relevo_c2"
        Rdir.mkdir()
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        for i in range(1, 6):
            escribe_peticion(Rdir, pet_c3("c2_p%d" % i, datos))
        srv.encola([contenido(C3_CROSS) for _ in range(5)])
        n0 = len(srv.peticiones())
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c2.log")
        rc = espera(p, 60)
        par = next((x for x in jsonl(espera_arranque(E, p) / "registro.jsonl") if x["evento"] == "parada"), {})
        rk = respuesta(Rdir, "c2_p%d" % (k2 + 3))
        ok("C2 · tope de gasto: el anticipo (%s $) cubre %d llamada(s) de %s $ exactos; caben 2 filas de %s $ más; la %d.ª no cabe en "
           "el tope → rc 11, sin llamarla" % (fila_ant, k2, x3["usd_exacto"], x3["usd"], k2 + 3),
           rc == 11 and len(srv.peticiones()) - n0 == k2 + 2 and "no cabe el gasto" in par.get("motivo", "")
           and rk and "relevo parado (no cabe el gasto" in rk["error"] and len(libro(E)) == 3
           and all((respuesta(Rdir, "c2_p%d" % i) or {}).get("decision") is None for i in range(k2 + 3, 6)),
           "rc %s · llamadas %d · %s" % (rc, len(srv.peticiones()) - n0, par.get("motivo")))
        for x in srv.cola():
            x.unlink()
        # ---- C3: dos errores de transporte seguidos
        E, _ = escenario(W, "relevo_c3", puerto, 100.0)
        Rdir = W / "relevo_c3"
        Rdir.mkdir()
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        for i in range(1, 7):
            escribe_peticion(Rdir, pet_c2("c3_p%d" % i))
        srv.encola([contenido(C2_CROSS), {"http": 429, "error": "fallo de prueba"}, contenido(C2_CROSS),
                    {"http": 500, "error": "fallo de prueba"}, {"cierra": True}, contenido(C2_CROSS)])
        n0 = len(srv.peticiones())
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c3.log")
        rc = espera(p, 60)
        rs = {i: respuesta(Rdir, "c3_p%d" % i) or {} for i in range(1, 7)}
        par = next((x for x in jsonl(espera_arranque(E, p) / "registro.jsonl") if x["evento"] == "parada"), {})
        ok("C3 · un error de transporte suelto no para (p2: HTTP 429); dos seguidos (p4: HTTP 500, p5: conexión cerrada) → rc 12; "
           "p6 recibe «relevo parado» sin llamar. Cada error lleva su clase delante (transporte_429, transporte_http_5xx, "
           "transporte_conexion: I3 en la regla de atribución)",
           rc == 12 and len(srv.peticiones()) - n0 == 5 and rs[1].get("decision") == C2_CROSS and rs[3].get("decision") == C2_CROSS
           and (rs[2].get("error") or "").startswith("transporte_429: ERROR_HTTP HTTP 429") and rs[2]["llamada"]["estado"] == "error"
           and (rs[4].get("error") or "").startswith("transporte_http_5xx: ERROR_HTTP HTTP 500")
           and (rs[5].get("error") or "").startswith("transporte_conexion: ERROR_CONEXION")
           and all(CAT_.clasifica_respuesta({"error": rs[i]["error"]}) == "I3" for i in (2, 4, 5))
           and "relevo parado (dos errores de transporte seguidos" in (rs[6].get("error") or "")
           and "dos errores de transporte seguidos" in par.get("motivo", ""),
           "rc %s · llamadas %d · %s" % (rc, len(srv.peticiones()) - n0, [(i, (rs[i].get("error") or "")[:50]) for i in rs]))
        for x in srv.cola():
            x.unlink()
        # ---- C4: los dos ficheros de parada
        for donde in ("carpeta", "mac"):
            E, _ = escenario(W, "relevo_c4_%s" % donde, puerto, 100.0)
            Rdir = W / ("relevo_c4_%s" % donde)
            Rdir.mkdir()
            rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
            p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / ("relevo_c4_%s.log" % donde))
            corr = espera_arranque(E, p)
            (Rdir / "PARAR_RELEVO" if donde == "carpeta" else E / "relevo" / "real" / "PARAR").write_text("para\n")
            t0 = time.time()
            rc = espera(p, 30)
            par = next((x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "parada"), {}) if corr else {}
            ok("C4 · fichero de parada %s → rc 0 en %.1f s, sin llamar, avisado en el registro" % (
                "en la carpeta del relevo (PARAR_RELEVO)" if donde == "carpeta" else "del Mac (<raíz>/PARAR)", time.time() - t0),
               rc == 0 and "fichero de parada" in par.get("motivo", "") and par.get("llamadas") == 0, par.get("motivo"))
            if donde == "mac":
                rc_a, txt, aut2 = autoriza_relevo(E, 50, 1, datos)
                rc, o, e = corre([PY_SIS, "-I", "-B", RELEVO_PY, "lanza", "--local", Rdir, "--autorizacion", aut2, "--config",
                                  CFG_PLENO, "--sha-config", SHA_PLENO, "--liberacion", datos[2], "--sha-liberacion",
                                  datos[3], "--calibracion", datos[4], "--sha-calibracion", datos[5]], entorno(E))
                ok("C6 · con el fichero de parada del Mac puesto, no se lanza (rc 3)", rc == 3 and "fichero de parada" in e,
                   e.strip()[-200:])
        # ---- C6: las puertas del lanzador del relevo (sin reservar)
        E, _ = escenario(W, "relevo_c6", puerto, 100.0)
        Rdir = W / "relevo_c6"
        Rdir.mkdir()
        f0 = len(libro(E))
        n0 = len(srv.peticiones())

        def lanza_y(aut, **kw):
            args = dict(config=CFG_PLENO, sha_cfg=SHA_PLENO, lib=datos[2], hlib=datos[3])
            args.update(kw)
            return corre([PY_SIS, "-I", "-B", RELEVO_PY, "lanza", "--local", Rdir, "--autorizacion", aut, "--config",
                          args["config"], "--sha-config", args["sha_cfg"], "--liberacion", args["lib"], "--sha-liberacion",
                          args["hlib"], "--calibracion", datos[4], "--sha-calibracion", datos[5]], entorno(E))
        rc, o, e = lanza_y(E / "relevo" / "real" / "AUTORIZACION_RELEVO_no_existe.txt")
        ok("C6 · sin autorización no se lanza (rc 3)", rc == 3 and "no existe el fichero de autorización" in e, e.strip()[-160:])
        rc, o, e = lanza_y(aut1)
        ok("C6 · una autorización de otra raíz no vale (rc 3)", rc == 3 and "AUTORIZACION_RELEVO_" in e, e.strip()[-160:])
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        rc, o, e = lanza_y(aut, sha_cfg="0" * 64)
        ok("C6 · con otro sha de la configuración no se lanza (rc 3)", rc == 3 and "sha256 de la configuración" in e,
           e.strip()[-160:])
        otra = W / "datos" / "liberacion_v2_otra.json"
        v2o = copy.deepcopy(datos[0])
        v2o["meta_parametros"][2]["significado"] = "SINTETICO: another test fact for the dry run only."
        CC.escribe_canonico(otra, v2o)
        rc, o, e = lanza_y(aut, lib=otra, hlib=sha(otra))
        ok("C6 · con otra liberación (el montaje cambia) la autorización no vale (rc 3)",
           rc == 3 and ("montaje sha256" in e or "base" in e or "liberación" in e), e.strip()[-200:])
        sin_lim = E / "relevo" / "real" / ("AUTORIZACION_RELEVO_sin_limites.txt")
        sin_lim.write_text("\n".join(l for l in aut.read_text().split("\n") if not l.startswith("Límites:")))
        rc, o, e = lanza_y(sin_lim)
        ok("C6 · sin la línea «Límites:» no se lanza (rc 3)", rc == 3 and "Límites" in e, e.strip()[-160:])
        sin_lim.unlink()
        vieja = E / "relevo" / "real" / "AUTORIZACION_RELEVO_vieja.txt"
        hace3h = time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(time.time() - 3 * 3600))
        vieja.write_text("\n".join(("Hora: %s" % hace3h) if l.startswith("Hora:") else l for l in aut.read_text().split("\n")))
        rc, o, e = lanza_y(vieja)
        ok("C6 · una autorización de hace más de 2 h no vale (rc 3)", rc == 3 and "más de 2.0 h" in e, e.strip()[-160:])
        vieja.unlink()
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c6.log")
        corr = espera_arranque(E, p)
        (Rdir / "PARAR_RELEVO").write_text("para\n")
        espera(p, 30)
        (Rdir / "PARAR_RELEVO").unlink()
        f1 = len(libro(E))
        rc, o, e = lanza_y(aut)
        ok("C6 · la misma autorización no vale dos veces (rc 3, «YA USADA»), y no reserva", rc == 3 and "YA USADA" in e
           and len(libro(E)) == f1, e.strip()[-200:])
        ok("C6 · ninguna de esas puertas reservó ni llamó: el libro sólo tiene el anticipo de la corrida buena",
           f1 == f0 + 1 and len(srv.peticiones()) == n0, "filas %d → %d" % (f0, f1))
        rc, o, e = corre([PY_SIS, "-I", "-B", RELEVO_PY, "_dentro", "--local", Rdir, "--corrida", W / "no_hay", "--autorizacion",
                          aut, "--h-aut", "0" * 64, "--sello", "0" * 64, "--n-cb", "1", "--llamadas-max", "50", "--horas-max", "1",
                          "--config", CFG_PLENO, "--sha-config", SHA_PLENO, "--config-uso",
                          E / "config_prueba" / CFG_PLENO.name, "--sha-uso", "0" * 64, "--modo", "prueba", "--liberacion",
                          datos[2], "--sha-liberacion", datos[3], "--calibracion", datos[4], "--sha-calibracion", datos[5],
                          "--montaje", "0" * 64], entorno(E))
        ok("C6 · la orden interna lanzada FUERA de con_bedrock.sh no arranca (rc 3) y no llama",
           rc == 3 and "no corre dentro de con_bedrock.sh" in e and len(srv.peticiones()) == n0, e.strip()[-200:])
        m_, h_m = R.montaje(datos[3], datos[5])
        ok("L6 · el montaje que fija la autorización del relevo lleva relevo_mac.py, mantle_r3.py y la enmienda del dominio por su "
           "huella (cambiar cualquiera invalida la autorización)",
           m_["relevo"] == {"relevo_mac.py": sha(RELEVO_PY), "mantle_r3.py": sha(MAQ / "relevo" / "mantle_r3.py")}
           and m_["ENTRADAS_ENMIENDA_DOMINIO.md"] == R.ENMIENDA[1], json.dumps({k: m_[k] for k in ("relevo",
                                                                                             "ENTRADAS_ENMIENDA_DOMINIO.md")}))
        os.environ["RELEVO_SSH_BIN"] = "/usr/bin/true"
        try:
            RM.ssh_bin(None)
            mot = None
        except SystemExit:
            mot = "se niega"
        finally:
            del os.environ["RELEVO_SSH_BIN"]
        ok("C6 · real · RELEVO_SSH_BIN (otro ssh) sólo vale en el ensayo", mot == "se niega")
        lados_cfg = []
        for cfg_, h_ in ((CFG_TECHO, sha(CFG_TECHO)), (CFG_PLENO, SHA_PLENO)):
            try:
                RM.comprueba_config(cfg_, h_, None)
                lados_cfg.append("pasa")
            except SystemExit:
                lados_cfg.append("no pasa")
        rc_t, txt_t, aut_t = autoriza_relevo(E, 50, 1, datos, cfg=CFG_TECHO)
        ok("decisión 8 · real · la configuración con techo 16 384 ya no vale para el relevo (ni al autorizar ni al comprobarla); la "
           "«pleno» sí, y el arnés la acepta en modo real",
           lados_cfg == ["no pasa", "pasa"] and rc_t != 0 and aut_t is None and "ya no se admite" in txt_t,
           "%s · %s" % (lados_cfg, txt_t[-200:]))
        # ---- C8: M-B: un mensaje que el escáner no pasa no se manda: «relevo_parado» (I4) y el relevo se para (rc 15)
        E, _ = escenario(W, "relevo_c8", puerto, 100.0)
        Rdir = W / "relevo_c8"
        Rdir.mkdir()
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        escribe_peticion(Rdir, pet_c2("c8_p1"))
        escribe_peticion(Rdir, pet_c2("c8_p2"))
        n0, f0 = len(srv.peticiones()), len(libro(E))
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, extra_env={"ESCANER_EXTRA_ENSAYO": r"\bCross\b"},
                         log=W / "relevo_c8.log")
        rc = espera(p, 60)
        corr = espera_arranque(E, p)
        reg8 = jsonl(corr / "registro.jsonl") if corr else []
        r1, r2 = respuesta(Rdir, "c8_p1") or {}, respuesta(Rdir, "c8_p2") or {}
        esc = [x for x in reg8 if x["evento"] == "escaner"]
        ok("M-B · relevo: con una regla de prueba que el mensaje de C2 no pasa, NO se manda: sin llamar al servidor, la respuesta "
           "dice «relevo_parado: el escáner no pasa…» (I4: el bucle para sin puntuar), queda en el registro y el relevo se para (rc 15)",
           rc == 15 and len(srv.peticiones()) == n0 and (r1.get("error") or "").startswith("relevo_parado: el escáner no pasa")
           and CAT_.clasifica_respuesta(r1) == "I4" and len(esc) == 1 and esc[0]["fallos"][0][0] == "ensayo_extra"
           and (r2.get("error") or "").startswith("relevo_parado") and len(libro(E)) == f0 + 1,
           "rc %s · llamadas %d · %s · %s" % (rc, len(srv.peticiones()) - n0, (r1.get("error") or "")[:90], esc[:1]))
        os.environ["ESCANER_EXTRA_ENSAYO"] = "x"
        try:
            R.escanea_mensaje({"tipo": "c2_frontera", "sistema": "x", "usuario": "x", "mensaje_sha": "0" * 64})
            mot = None
        except SystemExit as e_:
            mot = str(e_)
        finally:
            del os.environ["ESCANER_EXTRA_ENSAYO"]
        ok("M-B · real · la regla de prueba del escáner (ESCANER_EXTRA_ENSAYO) sólo vale en el ensayo en seco",
           mot is not None and "sólo vale en el ensayo" in mot, mot)
        # ---- C9: M1 (a) de la recomprobación 3: el relevo con la salida de S1 congelada carga sus reglas; las que copian el texto
        #      fijo de las fronteras no paran nada (la plantilla); y una salida de S1 de otra v2 no deja autorizar
        v2d, k3d = datos[0], datos[1]
        pl = R.plantillas(v2d, k3d)
        trozos = trozos_fijos([pl["c2_frontera"], pl["c3_frontera"]], n=2)
        sal = {"liberacion": v2d, "calibracion": cal("S1", v2d, liberacion_sha=CC.huella(v2d)),
               "evidencia": [{"afirmacion": trozos[0], "eventos": ["s001"]}],
               "limitaciones": " ".join(trozos[1:]) + " CANARIO_C9 text written in S1, nowhere else."}
        E, _ = escenario(W, "relevo_c9", puerto, 100.0)
        fich = congela_s1_a_mano(E, sal)
        Rdir = W / "relevo_c9"
        Rdir.mkdir()
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        escribe_peticion(Rdir, pet_c2("c9_c2"))
        escribe_peticion(Rdir, pet_c3("c9_c3", datos))
        srv.encola([contenido(C2_CROSS), contenido(C3_CROSS)])
        n0 = len(srv.peticiones())
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c9.log")
        r2, r3 = espera_respuesta(Rdir, "c9_c2"), espera_respuesta(Rdir, "c9_c3")
        (Rdir / "PARAR_RELEVO").write_text("fin\n")
        rc = espera(p, 60)
        corr = espera_arranque(E, p)
        arr = next((x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "arranque"), {}) if corr else {}
        cuenta = arr.get("reglas_del_escaner_que_salen_de_los_datos") or {}
        ok("M1 · relevo con la salida de S1 congelada (con %d trozos copiados del texto fijo de las fronteras): la carga por su "
           "huella al arrancar (y va en el montaje), aplica sus reglas a C2 y a C3, y las dos peticiones se llaman y se responden "
           "(ningún falso positivo); rc 0 al pararlo" % len(trozos),
           rc_a == 0 and rc == 0 and len(srv.peticiones()) - n0 == 2 and (r2 or {}).get("decision") == C2_CROSS
           and (r3 or {}).get("decision") == C3_CROSS and ((arr.get("salida_s1") or {}).get("salida_S1") or {}).get("sha256")
           == fich["salida_S1.json"] and (arr.get("montaje") or {}).get("salida_S1") == fich["salida_S1.json"]
           and cuenta.get("c2_frontera", {}).get("s1_texto_libre", 0) >= 3 and cuenta.get("c3_frontera", {}).get("s1_texto_libre", 0) >= 3,
           "rc %s/%s · llamadas %d · %s · %s" % (rc_a, rc, len(srv.peticiones()) - n0, cuenta, (r2 or {}).get("error")))
        E, _ = escenario(W, "relevo_c9_otra", puerto, 100.0)
        otra_v2 = json.loads(json.dumps(v2d))
        otra_v2["meta_parametros"][-1]["significado"] = otra_v2["meta_parametros"][-1]["significado"] + " (otra)"
        congela_s1_a_mano(E, dict(sal, liberacion=otra_v2, calibracion=cal("S1", otra_v2, liberacion_sha=CC.huella(otra_v2))))
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        ok("M1 · con una salida de S1 congelada de OTRA v2, el relevo no se autoriza (rc 3: la salida de S1 congelada es de otra "
           "v2): falla cerrado", rc_a == 3 and "otra v2" in txt, txt[-200:])
        # ---- C7: L7 sin sitio: el exceso de una llamada no cabe en el tope → se para (rc 11) tras dejar su respuesta
        x2 = R.reserva_por_llamada(precios, RM.tokens_de(RM.muestras(datos[2], datos[3], datos[4], datos[5], datos[0],
                                                                     datos[1])["C2"]), 65536)
        k7 = anticipo_cubre(precios, [x2["usd_exacto"]])
        E, _ = escenario(W, "relevo_c7", puerto, round(fila_ant + (0 if k7 else x2["usd"]) + 0.05, 4))
        Rdir = W / "relevo_c7"
        Rdir.mkdir()
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        escribe_peticion(Rdir, pet_c2("c7_p1"))
        escribe_peticion(Rdir, pet_c2("c7_p2"))
        srv.encola([contenido(C2_CROSS, tokens_salida=65536 + 80000), contenido(C2_CROSS)])
        n0 = len(srv.peticiones())
        p = lanza_relevo(E, ["--local", Rdir], aut, datos, log=W / "relevo_c7.log")
        rc = espera(p, 60)
        corr = espera_arranque(E, p)
        par = next((x for x in jsonl(corr / "registro.jsonl") if x["evento"] == "parada"), {}) if corr else {}
        r1, r2 = respuesta(Rdir, "c7_p1") or {}, respuesta(Rdir, "c7_p2") or {}
        ok("L7 · relevo, sin sitio: el exceso de la 1.ª llamada (80 000 tokens de más) no cabe en el tope → rc 11 tras dejar SU "
           "respuesta (con decisión); la 2.ª recibe «relevo parado» sin llamar, y el exceso no se apunta",
           rc == 11 and len(srv.peticiones()) - n0 == 1 and r1.get("decision") == C2_CROSS and "no cabe el exceso" in
           par.get("motivo", "") and "relevo parado (no cabe el exceso" in (r2.get("error") or "")
           and not [f for f in libro(E) if "COMPLEMENTO" in f["motivo"]],
           "rc %s · llamadas %d · %s · %s" % (rc, len(srv.peticiones()) - n0, par.get("motivo"), (r2.get("error") or "")[:120]))
        for x in srv.cola():
            x.unlink()
    finally:
        srv.para()


# ------------------------------------------------------------------ (d) extra: el modo ssh con un ssh FALSO (sin red)
SSH_FALSO = r'''#!/usr/bin/python3 -I
import json, os, subprocess, sys
casa, registro = os.environ["SSH_FALSO_CASA"], os.environ["SSH_FALSO_REGISTRO"]
a = sys.argv[1:]
opciones, i, control = [], 0, None
while i < len(a) and a[i].startswith("-"):
    if a[i] in ("-o", "-O"):
        opciones.append([a[i], a[i + 1]])
        control = a[i + 1] if a[i] == "-O" else control
        i += 2
    else:
        opciones.append([a[i]])
        i += 1
host, orden = (a[i] if i < len(a) else None), " ".join(a[i + 1:])
with open(registro, "a") as f:
    f.write(json.dumps({"opciones": opciones, "host": host, "orden": orden, "control": control,
                        "entorno_aws": sorted(k for k in os.environ if k.startswith("AWS_"))}) + "\n")
if control:
    sys.exit(0)
falla = os.environ.get("SSH_FALSO_FALLA_LS")                 # «desde:cuántas»: esas órdenes «ls» fallan como una red caída
if falla and "ls -1A" in orden:
    cuenta = registro + ".ls"
    n = int(open(cuenta).read()) if os.path.exists(cuenta) else 0
    open(cuenta, "w").write(str(n + 1))
    desde, cuantas = (int(x) for x in falla.split(":"))
    if desde <= n < desde + cuantas:
        sys.stderr.write("ssh: connect to host gpuedge port 22: Network is unreachable\n")
        sys.exit(255)
sys.exit(subprocess.call(["/bin/sh", "-c", orden], cwd=casa, env={"HOME": casa, "PATH": "/usr/bin:/bin"}))
'''


def parte_d(W, datos):
    di("\n== (d) EXTRA · EL MODO SSH CON UN ssh FALSO Y LOCAL (sin red, nunca gpuedge) ==")
    casa = W / "casa_falsa_de_gpuedge"
    Rdir = casa / "exp2_g1_ronda3_prueba" / "relevo"
    Rdir.mkdir(parents=True)
    falso = W / "ssh_falso"
    falso.write_text(SSH_FALSO)
    os.chmod(falso, 0o755)
    reg_ssh = W / "ssh_falso.jsonl"
    puerto = puerto_libre()
    srv = Servidor(W / "servidor_d", puerto)
    try:
        E, _ = escenario(W, "relevo_ssh", puerto, 100.0)
        rc_a, txt, aut = autoriza_relevo(E, 50, 1, datos)
        escribe_peticion(Rdir, pet_c2("d_p1"))
        escribe_peticion(Rdir, pet_c3("d_p2", datos))
        escribe_peticion(Rdir, pet_c2("d_p3"))
        (Rdir / "respuesta_d_p3.json").write_text('{"id": "d_p3", "nota": "ya estaba"}\n')
        srv.encola([contenido(C2_CROSS), contenido(C3_CROSS)])
        p = lanza_relevo(E, ["--ssh", "gpuedge", "--remoto", "~/exp2_g1_ronda3_prueba/relevo"], aut, datos,
                         extra_env={"RELEVO_SSH_BIN": falso, "SSH_FALSO_CASA": casa, "SSH_FALSO_REGISTRO": reg_ssh,
                                    "SSH_FALSO_FALLA_LS": "1:2", "AWS_REGION": "us-east-1"}, log=W / "relevo_ssh.log")
        r1, r2 = espera_respuesta(Rdir, "d_p1", 40), espera_respuesta(Rdir, "d_p2", 40)
        (Rdir / "PARAR_RELEVO").write_text("para\n")
        rc = espera(p, 40)
        ssh = jsonl(reg_ssh)
        ok("D · por el ssh falso: lista, lee y deja las dos respuestas (C2 y C3) con su decisión y la forma del contrato",
           r1 and r2 and forma_respuesta(r1) and forma_respuesta(r2) and r1["decision"] == C2_CROSS and r2["decision"] == C3_CROSS,
           json.dumps([r1, r2], ensure_ascii=False)[:300])
        ok("D · la respuesta que ya estaba no se pisa, y no quedan temporales en la carpeta remota",
           json.loads((Rdir / "respuesta_d_p3.json").read_text()).get("nota") == "ya estaba"
           and not [n for n in os.listdir(Rdir) if n.startswith(".")], sorted(os.listdir(Rdir)))
        opts = [" ".join(" ".join(o) for o in x["opciones"]) for x in ssh]
        ok("D · cada orden va con BatchMode, ControlMaster (conexión persistente), ControlPath y ControlPersist; al parar, "
           "«-O exit»; y a ssh no le llega NINGUNA variable AWS_* (ni la clave)",
           ssh and all("BatchMode=yes" in o and "ControlMaster=auto" in o and "ControlPersist=" in o for o, x in zip(opts, ssh)
                       if not x["control"]) and any(x["control"] == "exit" for x in ssh)
           and all(not x["entorno_aws"] for x in ssh) and all(x["host"] == "gpuedge" for x in ssh),
           "%d órdenes · entorno AWS visto por ssh: %s" % (len(ssh), sorted({k for x in ssh for k in x["entorno_aws"]})))
        ok("D · el relevo se para con PARAR_RELEVO en la carpeta remota (rc 0)", rc == 0)
        corr = corridas(E)[-1]
        avisos = [x["que"] for x in jsonl(corr / "registro.jsonl") if x["evento"] == "aviso"]
        ok("D · una red caída un momento (2 órdenes «ls» seguidas fallan, ya en marcha) no para el relevo: lo apunta y sigue",
           len(avisos) == 2 and all("no se lista la carpeta del relevo" in x for x in avisos) and r1 and r2, avisos)
    finally:
        srv.para()


# ------------------------------------------------------------------ manifiestos
def manifiesto(carpeta, ficheros, cabecera):
    lineas = cabecera + ["%s  %s" % (sha(carpeta / f), f) for f in ficheros]
    ruta = carpeta / "MANIFIESTO.txt"
    if ruta.exists():
        os.chmod(ruta, 0o644)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.chmod(ruta, 0o444)
    return ruta


def ancladas():
    ancla = R.ancla_kimi()
    return ["Piezas de fuera que se usan por huella (las del lanzador de kimi-k2.5, b89dd5b1…, todas comprobadas al lanzar):"] + \
           ["  %s  %s" % (h, n) for n, h in sorted(ancla["guiones"].items())] + \
           ["  %s  %s" % (h, n) for n, h in sorted(ancla["codigo"].items())] + \
           ["  %s  config_mantle_kimi-k2.5.json (la «pleno» congelada)" % SHA_PLENO,
            "  %s  plantillas/construye.py (en el ensayo; el relevo fija el montaje entero en cada autorización)"
            % sha(R.PLANT / "construye.py")]


def main():
    partes = set(sys.argv[1:]) or {"a", "b", "c", "d"}
    t0 = time.time()
    if SECO.exists():
        assert os.path.realpath(SECO).startswith(os.path.realpath(P) + "/"), SECO
        shutil.rmtree(SECO)
    SECO.mkdir()
    ES.AL, ES.D, ES.V = R.ALIAS, R.K, MC.lee_variantes(R.K)
    ES.MODELO_ID = ES.V["modelo"]
    reales = {n: sha(CM.CARPETA_BEDROCK_REAL / n) for n in ("gasto.jsonl", "tope.json", "con_bedrock.sh")}
    foto_real = {n: foto_metadatos(MAQ / n / "real") for n in ("tandas", "relevo")}   # lo real, ANTES (sólo metadatos)
    di("ENSAYO EN SECO DE LAS TANDAS DE C3 Y DEL RELEVO · RONDA 3 · %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    di("guion %s (sha256 %s) · servidor falso %s… · python del guion %s" % (Path(__file__).resolve(), sha(__file__),
                                                                          sha(SERVIDOR)[:16], sys.version.split()[0]))
    di("lanza_tanda_c3.py %s… · relevo_mac.py %s… · mantle_r3.py %s… · config «pleno» %s… (la única del relevo y de las tandas)" % (
        sha(TANDAS_PY)[:16], sha(RELEVO_PY)[:16], sha(MAQ / "relevo" / "mantle_r3.py")[:16], SHA_PLENO[:16]))
    di("construye.py %s… · comun/esquemas.py %s… · comun/consenso.py %s…" % (
        sha(R.PLANT / "construye.py")[:16], sha(R.COMUN / "esquemas.py")[:16], sha(R.COMUN / "consenso.py")[:16]))
    datos = datos_relevo(SECO)
    precios = R.tope_de(CM.CARPETA_BEDROCK_REAL)[1]
    sys.path.insert(0, str(MAQ / "relevo"))
    import relevo_mac as RM
    msgs = RM.muestras(datos[2], datos[3], datos[4], datos[5], datos[0], datos[1])
    di("reserva por llamada con tope.json (%s / %s $/M; entrada mínima %d):" % (
        precios["usd_por_millon_entrada"], precios["usd_por_millon_salida"], precios["tokens_entrada_max_por_llamada"]))
    for pol, m in sorted(msgs.items()):
        for lim in (65536,):
            x = R.reserva_por_llamada(precios, RM.tokens_de(m), lim)
            di("   frontera %s · salida %d · %d tokens estimados (+10 %% = %d) → %s $  (%s)" % (
                pol, lim, x["tokens_estimados"], x["entrada_con_margen"], x["usd"], x["cuenta"]))
    try:
        if "a" in partes:
            parte_a(SECO)
            for t in ("S1", "S3"):
                m = mensaje_preparado(SECO / "ensayo_tandas_acuerdo", t)
                if m:
                    x = R.reserva_por_llamada(precios, m["procedencia"]["tokens_estimados"]["total"], 65536)
                    di("   tanda %s · salida 65536 · %d tokens estimados (+10 %% = %d) → %s $ por llamada; 5 llamadas" % (
                        t, x["tokens_estimados"], x["entrada_con_margen"], x["usd"]))
        if "b" in partes:
            parte_b(SECO, datos)
        if "c" in partes:
            parte_c(SECO, datos)
        if "d" in partes:
            parte_d(SECO, datos)
    except Exception as e:                                           # noqa: BLE001
        import traceback
        ok("el ensayo corre entero sin excepciones", False, traceback.format_exc()[-1500:])
        di(repr(e))
    despues = {n: foto_metadatos(MAQ / n / "real") for n in foto_real}
    ok("el libro, el tope y con_bedrock.sh REALES no han cambiado; y tandas/real y relevo/real están igual que al empezar "
       "(foto de metadatos antes y después, sin abrir nada: ni se crean ni se tocan; hoy tandas/real tiene %d rutas, entre "
       "ellas el primer intento de S1 y su E0)" % len(foto_real["tandas"]),
       {n: sha(CM.CARPETA_BEDROCK_REAL / n) for n in reales} == reales and despues == foto_real,
       {n: sorted(k for k in set(despues[n]) | set(foto_real[n]) if despues[n].get(k) != foto_real[n].get(k))[:10]
        for n in foto_real})
    n_ok = sum(1 for _, x in RES if x)
    di("\nRESUMEN: %d de %d comprobaciones pasan · partes %s · %.0f s" % (n_ok, len(RES), "".join(sorted(partes)),
                                                                          time.time() - t0))
    for n, x in RES:
        if not x:
            di("  NO PASA: " + n)
    if n_ok == len(RES) and partes == {"a", "b", "c", "d"}:
        cab = ["# Ronda 3 · %s · %s" % ("%s", time.strftime("%Y-%m-%d %H:%M:%S %Z")), "sha256 y fichero; el ensayo en seco que lo "
               "prueba: maquinaria/pruebas/relevo/RESULTADO.txt (%d de %d comprobaciones)" % (n_ok, len(RES))]
        mt = manifiesto(MAQ / "tandas", ["lanza_tanda_c3.py", "../relevo/mantle_r3.py"],
                        [cab[0] % "tandas/ (el lanzador de las tandas de C3)", cab[1]] + ancladas())
        mr = manifiesto(MAQ / "relevo", ["relevo_mac.py", "mantle_r3.py", "AUTORIZACION_RELEVO_PLANTILLA.txt",
                                         "../pruebas/relevo/ensayo_relevo.py", "../pruebas/relevo/servidor_falso_relevo.py"],
                        [cab[0] % "relevo/ (el relevo del Mac)", cab[1]] + ancladas())
        for ruta in (mt, mr):
            di("\nMANIFIESTO %s (sha256 %s):" % (ruta, sha(ruta)))
            for l in ruta.read_text(encoding="utf-8").splitlines():
                di("   " + l)
    else:
        di("\nsin MANIFIESTOS: alguna comprobación no pasa o no se corrió todo")
    (P / "RESULTADO.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
