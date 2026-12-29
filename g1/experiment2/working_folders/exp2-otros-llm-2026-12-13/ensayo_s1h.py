#!/usr/bin/env python3
"""Ensayo EN SECO de la tanda S1h (la repetición de S1g por FALLO DE TRANSPORTE, declarada) · exp2-otros-llm · 14-dic.

Copia adaptada de ensayo_s1g.py. Sólo para el árbol de qwen3-235b (S1h sólo existe ahí). Contra el servidor falso de la ronda 3
(127.0.0.1, en un puerto libre que da el sistema) y la COPIA de con_bedrock.sh sin Llavero (su tope y su libro de PRUEBA, dentro
de la carpeta del ensayo), sin red, sin Bedrock, sin ssh. Todo lo de las tandas va a <carpeta del ensayo>/ensayo_tandas*/tandas/
(MANTLE_ENSAYO): el árbol auténtico (tandas/real/, tandas/congeladas) no recibe nada.
  00 las entradas de prepara: las de S1g en real (suficiencia de S1e y conflicto de S1, por su huella; sólo se leen).
  0  EN REAL Y SÓLO LEYENDO (sin MANTLE_ENSAYO; no se toma el cerrojo, no se reserva, no se escribe): S1h en TANDAS, detrás de
     S1g, y en qué difiere de S1g; que S1e, S1g y las demás tandas son las de antes del cambio (contra la copia
     tmp/lanza_tanda_c3_qwen3-235b_antes_S1h.py); sus anclas; su carpeta y su clave; A4 §5 hoy; el «estado» de
     real/S1g/resultado_E0.json (sólo ese campo); el mensaje de S1h montado en memoria (b702ccc9…); la configuración.
  1  el escenario de hoy, en el ensayo: S1e E0 sin ninguna que pase (PENDIENTE_E1); S1g E0 con un episodio que no pasa y
     CUATRO caídas de conexión (PENDIENTE_E1, como la real); antes de S1h, autoriza S1g E1 (la regla de la ronda lo da).
  2  prepara S1h: mensaje b702ccc9…, byte a byte el de real/S1g/preparacion/mensaje_c3_s1.json del árbol auténtico (y el de
     S1g del ensayo); el manifiesto, igual al de la S1g real salvo «tanda», «cuando» y «ensayo_en_seco».
  3  las negativas de S1g y S1e tras preparar S1h (A4 §5): autoriza E0/E1, llama E1 (con su autorización válida), revalida;
     sin reservar ni escribir.
  4  S1h E0 → CONGELADA (el cuerpo de la variante sin_reasoning_effort), en tandas/congeladas con «tanda»: S1h; su E1 negado.
  5  S3 sobre lo congelado por S1h: prepara, autoriza y llama → CONGELADA_S3.
  6  otro escenario: S1h E0 sin acuerdo → PENDIENTE_E1; autoriza S1h E1 (no se llama).
  Z  el árbol auténtico: real/S1e y real/S1g iguales fichero a fichero (sha256, tamaño, mtime y modo) a las huellas de antes
     del cambio; sin real/S1h ni tandas/congeladas; el libro real igual (líneas y sha256, sin imprimirlo); procesos parados.
Las salidas del «modelo» son SINTÉTICAS (pruebas/relevo/ensayo_relevo.py). Sólo se imprimen estados, recuentos, huellas, campos
de control y nuestros textos; ninguna respuesta del modelo real se abre.

    PY_RT -I -B ensayo_s1h.py qwen3-235b
(PY_RT, el python del venv de c25, como ensayo_s1g.py: las respuestas sintéticas de ensayo_relevo.salida_s1 usan numpy. Las
órdenes del lanzador van con /usr/bin/python3 -I -B.)
"""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent
ALIAS = sys.argv[1]
if ALIAS != "qwen3-235b":
    raise SystemExit("ensayo_s1h.py: S1h sólo existe en el árbol de qwen3-235b")
T = N / ALIAS / "maquinaria"
LZ = N / "lanzadores_ensayo" / ALIAS
G = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/guiones")
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
LIBRO_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27/gasto.jsonl")
PY_SIS = "/usr/bin/python3"
SHA_S1E_E0 = "aa2611abd15a5f5fde7a3664bf4a1fe64806c7f2461c9032ea695a55af8db428"
SHA_S1G = "b702ccc9fbf12cc1e19254acedb8197bbb0a543463dc33c77727fd49d791097f"
CFG_DADA = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/"
            "qwen3-235b/config/config_mantle_qwen3-235b.sin_reasoning_effort.json",
            "5d6beecdc4c2d360fa3b9765a1d846ca3fc70d8fe73f11b2f1200888251d6a5a")
REAL = T / "tandas" / "real"
SUF = (REAL / "entradas_S1e" / "suficiencia_S1e.json", "4fd78a47d988a4be696974ada10d3c9c4d0907bb9c1108485b8b05046c206ef5")
CONF = (REAL / "entradas_S1" / "conflicto_S1.json", "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9")
ARGS = ["--suficiencia", str(SUF[0]), "--sha-suficiencia", SUF[1], "--conflicto", str(CONF[0]), "--sha-conflicto", CONF[1]]
ANTES_S1H = N / "tmp" / "huellas_real_qwen3_ANTES_S1h.json"         # tomadas antes de tocar el código (15:29:46)
COPIA_ANTES = N / "tmp" / "lanza_tanda_c3_qwen3-235b_antes_S1h.py"
SELLO = subprocess.run(["date", "+%Y%m%d_%H%M%S"], capture_output=True, text=True).stdout.strip()
W = N / ALIAS / ("ensayo_s1h_" + SELLO)
W.mkdir(parents=True)
(W / "logs").mkdir()
ORDENES, RES = [], []


def sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def di(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(W / "SALIDA.txt", "a", encoding="utf-8") as f:
        f.write(s + "\n")


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond)))
    di("[%s] %s" % ("PASA" if cond else "NO PASA", nombre))
    for l in (str(detalle).splitlines() if detalle not in (None, "") else [])[:(3 if cond else 14)]:
        di("        " + l[:500])


def orden(paso, cmd, env, entrada=None, tope=1200):
    extra = {k: env[k] for k in ("MANTLE_ENSAYO", "EXP2_LANZADOR_ENSAYO") if k in env}
    t0 = time.time()
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, env=env, input=entrada, timeout=tope)
    n = len(ORDENES) + 1
    log = W / "logs" / ("%02d_%s.txt" % (n, paso))
    log.write_text("$ %s\n# entorno añadido: %s\n# rc %d · %.1f s\n--- stdout\n%s\n--- stderr\n%s\n" % (
        " ".join(str(x) for x in cmd), json.dumps(extra), r.returncode, time.time() - t0, r.stdout, r.stderr), encoding="utf-8")
    ORDENES.append({"n": n, "paso": paso, "orden": [str(x) for x in cmd], "entorno": extra, "stdin": bool(entrada),
                    "rc": r.returncode, "segundos": round(time.time() - t0, 1), "log": str(log)})
    with open(W / "ORDENES.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(ORDENES[-1], ensure_ascii=False) + "\n")
    return r.returncode, r.stdout, r.stderr


def puerto_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def ultimo_json(texto):
    for l in reversed(texto.strip().splitlines()):
        l = l.strip()
        if l.startswith("{"):
            try:
                return json.loads(l)
            except ValueError:
                pass
    try:
        return json.loads(texto[texto.index("{"):])
    except ValueError:
        return None


def metadatos(d):
    d = Path(d)
    return {str(p.relative_to(d)): [p.stat().st_size, sha(p)] for p in sorted(d.rglob("*")) if p.is_file()} if d.is_dir() else {}


def huellas_real():
    """real/S1e y real/S1g del árbol AUTÉNTICO: sha256, tamaño, mtime y modo de cada fichero (no se abre su contenido)."""
    out = {}
    for t in ("S1e", "S1g"):
        for d, sub, fs in os.walk(REAL / t):
            sub.sort()
            for n in sorted(fs):
                p = Path(d) / n
                st = p.stat()
                out[str(p.relative_to(REAL))] = [sha(p), st.st_size, st.st_mtime_ns, oct(st.st_mode & 0o777)]
    return out


def libro_real():
    """Número de líneas y sha256 del libro real (no se imprime nada de su contenido)."""
    b = LIBRO_REAL.read_bytes()
    return {"lineas": len(b.decode("utf-8").splitlines()), "sha256": __import__("hashlib").sha256(b).hexdigest()}


# ------------------------------------------------------------------ montaje (como ensayo_s1g.py)
sys.path.insert(0, str(G))
import mantle_comun as MC          # noqa: E402
import ensayo_seco_mantle as ES    # noqa: E402

ES.AL, ES.D = ALIAS, LZ
ES.V = MC.lee_variantes(LZ)
ES.MODELO_ID = ES.V["modelo"]
P_T, P_E1 = puerto_libre(), puerto_libre()
E_T, _ = ES.escenario(W, "tandas", P_T, 1000.0)
E_E1, _ = ES.escenario(W, "tandas_e1", P_E1, 1000.0)
os.environ["MANTLE_ENSAYO"] = str(E_T)
os.environ["EXP2_LANZADOR_ENSAYO"] = str(LZ)
sys.path.insert(0, str(T / "pruebas" / "relevo"))
import ensayo_relevo as ER         # noqa: E402  (importa el mantle_r3 del árbol del alias)
os.environ.pop("MANTLE_ENSAYO")
R, CC = ER.R, ER.CC
ER.EVENTOS_S1 = RONDA / "eventos" / "eventos_S1.jsonl"
VAR = getattr(R, "VARIANTE", "pleno")
for _E in (E_T, E_E1):
    ES.planta_sonda(_E, VAR)
PLENO = {"model": R.MODELO, "max_completion_tokens": 65536, "temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
QUITADOS = tuple(MC.variantes()[VAR][1])
CUERPO = {k: v for k, v in PLENO.items() if k not in QUITADOS}
TXT_CUERPO = "«%s» (65 536 de salida, temperatura 1, top_p 1%s)" % (
    VAR, ", reasoning_effort high" if "reasoning_effort" in CUERPO else ", SIN reasoning_effort")
HUELLAS_INICIO = huellas_real()
LIBRO_INICIO = libro_real()
REAL_TOP_INICIO = sorted(x.name for x in REAL.iterdir())
ANTES = json.loads(ANTES_S1H.read_text(encoding="utf-8"))
TPY = T / "tandas" / "lanza_tanda_c3.py"
LT = R.carga_modulo("lanza_tanda_ensayo_s1h", TPY)
K_ = R.construye()
PIDS = []
REAL_MSG_S1G = REAL / "S1g" / "preparacion" / "mensaje_c3_s1.json"      # NUESTRO texto (el mensaje), no del modelo
REAL_TXT_S1G = REAL / "S1g" / "preparacion" / "mensaje_c3_s1.txt"
REAL_MAN_S1G = REAL / "S1g" / "preparacion" / "manifiesto.json"

di("ENSAYO EN SECO DE S1h · %s · %s · variante %s · %s" % (ALIAS, R.MODELO, VAR, hora()))
di("   árbol %s · carpeta del ensayo %s" % (T, W))
di("   lanza_tanda_c3.py sha256 %s · copia de antes %s (sha256 %s)" % (sha(TPY), COPIA_ANTES.name, sha(COPIA_ANTES)))


def env_sin(*quitar, **poner):
    e = {k: v for k, v in os.environ.items() if k not in ER.QUITAR and k not in quitar}
    e.update({k: str(v) for k, v in poner.items()})
    return e


ok("00 · las entradas de prepara, las de la S1g real (sólo se leen): la suficiencia de S1e 4fd78a47… y el conflicto de S1 "
   "8a835423…; la suficiencia es la fijada en construye.py (SUFICIENCIA_S1E)",
   sha(SUF[0]) == SUF[1] and sha(CONF[0]) == CONF[1] and Path(K_.SUFICIENCIA_S1E[0]) == SUF[0]
   and K_.SUFICIENCIA_S1E[1] == SUF[1], "%s · %s" % (sha(SUF[0])[:16], sha(CONF[0])[:16]))
ok("00b · al empezar el ensayo, el árbol auténtico está como antes del cambio de código (huellas de %s): real/S1e y real/S1g "
   "iguales fichero a fichero (%d), sin real/S1h ni tandas/congeladas, y el libro real con las mismas líneas y sha256"
   % (ANTES.get("cuando"), len(HUELLAS_INICIO)),
   HUELLAS_INICIO == ANTES["ficheros"] and not (REAL / "S1h").exists() and not (T / "tandas" / "congeladas").exists()
   and LIBRO_INICIO == ANTES["libro_real"],
   json.dumps({"libro_real_ahora": LIBRO_INICIO, "libro_real_antes": ANTES["libro_real"],
               "distintos": sum(1 for k in set(HUELLAS_INICIO) | set(ANTES["ficheros"])
                                if HUELLAS_INICIO.get(k) != ANTES["ficheros"].get(k))}, ensure_ascii=False))

# ------------------------------------------------------------------ 0 · en REAL, sólo leyendo
di("\n== 0 · EN REAL, SÓLO LEYENDO (sin MANTLE_ENSAYO; sin cerrojo, sin reserva, sin escribir en el árbol) ==")
PRE = "import sys; sys.dont_write_bytecode=True; sys.path.insert(0, %r); import mantle_r3 as R; " % str(T / "relevo")
codigo_real = PRE + """import json
LT = R.carga_modulo("lanza_tanda_real_s1h", %r)
OLD = R.carga_modulo("lanza_tanda_antes_s1h", %r)
K = R.construye()
suf, hs = K.lee_json_fijado(%r, %r, "suficiencia de S1e")
conf, hc = K.lee_json_fijado(%r, %r, "conflicto")
mg = K.mensaje_c3_s1g(suf, conf, hs, hc)
FUN = ("clase", "regla_s1", "minimo_zona", "minimo_s1", "liston_s1", "lector_a11", "con_herramienta", "una_congelada", "todas")
def perfil(M, t):
    out = {}
    for f in FUN:
        try:
            out[f] = getattr(M, f)(t)
        except Exception as e:
            out[f] = "error " + type(e).__name__
    return out
S1h, S1g = LT.TANDAS["S1h"], LT.TANDAS["S1g"]
clase_s1 = [t for t in OLD.TANDAS if OLD.clase(t) == "S1"]
real_bytes = open(%r, "rb").read()
print(json.dumps({
  "orden_TANDAS": list(LT.TANDAS),
  "orden_clase_S1": [t for t in LT.TANDAS if LT.clase(t) == "S1"],
  "S1h_difiere_de_S1g_en": sorted(k for k in set(S1h) | set(S1g) if S1h.get(k) != S1g.get(k)),
  "perfil_S1h_igual_S1g": perfil(LT, "S1h") == perfil(LT, "S1g"),
  "perfil_S1h": perfil(LT, "S1h"),
  "antes": {"tandas_antes": list(OLD.TANDAS),
            "TANDAS_distintas": [t for t in OLD.TANDAS if OLD.TANDAS[t] != LT.TANDAS[t]],
            "perfiles_distintos": [t for t in OLD.TANDAS if perfil(OLD, t) != perfil(LT, t)],
            "anclas_distintas": [t for t in clase_s1 if OLD.ancla_enmiendas(t, None) != LT.ancla_enmiendas(t, None)],
            "constantes_iguales": [OLD.N == LT.N, OLD.TURNOS == LT.TURNOS, OLD.MAX_EVAL == LT.MAX_EVAL,
                                   OLD.VARIANTE == LT.VARIANTE, OLD.PASOS == LT.PASOS]},
  "preregistro": R.comprueba_preregistro(None), "dominio": R.comprueba_dominio(None),
  "ancla_enmiendas_S1h": LT.ancla_enmiendas("S1h", None), "ancla_enmiendas_S1g": LT.ancla_enmiendas("S1g", None),
  "cerrada_a23_S1h": [LT.cerrada_a23(None, "S1h", p) for p in ("E0", "E1")],
  "carpeta_S1h": str(LT.carpeta(None, "S1h")), "S1h_existe_en_real": LT.carpeta(None, "S1h").exists(),
  "intento_posterior_hoy": {t: LT.intento_posterior(None, t) for t in ("S1e", "S1g", "S1h")},
  "estado_S1g_E0": (LT.lee_resultado(None, "S1g", "E0") or {}).get("estado"),
  "clave_S1h": [LT.clave("S1h", "E0"), LT.clave("S1h", "E1")],
  "congeladas": str(LT.congeladas(None)), "congeladas_existe": LT.congeladas(None).exists(),
  "mensaje": {"S1h_sha": mg["mensaje_sha"], "dice_a15": K.mensaje_dice_a15(mg),
              "tokens": mg["procedencia"]["tokens_estimados"]["total"],
              "en_memoria_igual_a_real_S1g_byte_a_byte": (json.dumps(mg, ensure_ascii=False, indent=1) + "\\n").encode("utf-8") == real_bytes,
              "escaner_S1h": LT.escanea_preparado("S1h", {}, mg), "e1_sin_a15_S1h_E0": LT.e1_sin_a15(None, "S1h", "E0", mg)},
  "config": [str(R.CONFIG_PLENO[0]), R.CONFIG_PLENO[1]], "variante": LT.VARIANTE, "alias": R.ALIAS, "modelo": R.MODELO},
  ensure_ascii=False, indent=1))
""" % (str(TPY), str(COPIA_ANTES), str(SUF[0]), SUF[1], str(CONF[0]), CONF[1], str(REAL_MSG_S1G))
rc, o, e = orden("0_real_solo_lectura", [PY_SIS, "-I", "-B", "-c", codigo_real], env_sin("EXP2_LANZADOR_ENSAYO"))
real = json.loads(o) if rc == 0 else {}
(W / "real_solo_lectura.json").write_text(json.dumps(real, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
ok("0a · en REAL, S1h está en TANDAS justo detrás de S1g (orden de la clase S1: S1 … S1e, S1f, S1g, S1h) y sólo difiere de S1g "
   "en «que»; su perfil (regla «estabilidad», zona 16, mínimo 1, sin listón, lector A11, herramienta, una congelada, todas) "
   "es el de S1g",
   rc == 0 and real["S1h_difiere_de_S1g_en"] == ["que"] and real["perfil_S1h_igual_S1g"]
   and real["orden_clase_S1"] == ["S1", "S1b", "S1c", "S1d", "S1e", "S1f", "S1g", "S1h"]
   and real["orden_TANDAS"][-2:] == ["S1g", "S1h"]
   and real["perfil_S1h"] == {"clase": "S1", "regla_s1": "estabilidad", "minimo_zona": 16, "minimo_s1": 1, "liston_s1": None,
                              "lector_a11": True, "con_herramienta": True, "una_congelada": True, "todas": True}
   and real["variante"] == VAR == "sin_reasoning_effort",
   json.dumps({k: real.get(k) for k in ("S1h_difiere_de_S1g_en", "orden_clase_S1", "perfil_S1h", "variante")},
              ensure_ascii=False) if rc == 0 else (e or o)[-600:])
ok("0b · S1e, S1g y las demás tandas son las de ANTES del cambio (copia tmp/…_antes_S1h.py): sus TANDAS, sus perfiles, las "
   "anclas de la clase S1 y las constantes (N, TURNOS, MAX_EVAL, VARIANTE, PASOS), iguales",
   rc == 0 and real["antes"]["TANDAS_distintas"] == [] and real["antes"]["perfiles_distintos"] == []
   and real["antes"]["anclas_distintas"] == [] and all(real["antes"]["constantes_iguales"])
   and real["antes"]["tandas_antes"] == [t for t in real["orden_TANDAS"] if t != "S1h"],
   json.dumps(real.get("antes"), ensure_ascii=False) if rc == 0 else "")
ok("0c · en REAL, las anclas de S1h son las de S1g y S1e y se encuentran: preregistro, dominio y A1–A15 (None = pasa); S1h no "
   "está cerrada por la A23",
   rc == 0 and real["preregistro"] is None and real["dominio"] is None and real["ancla_enmiendas_S1h"] is None
   and real["ancla_enmiendas_S1g"] is None and real["cerrada_a23_S1h"] == [None, None],
   json.dumps({k: real.get(k) for k in ("preregistro", "dominio", "ancla_enmiendas_S1h", "cerrada_a23_S1h")}, ensure_ascii=False)
   if rc == 0 else "")
ok("0d · en REAL, S1h iría a tandas/real/S1h del árbol (hoy no existe), con la clave mantle·%s·C3S1h·E0/E1, y congelaría en "
   "tandas/congeladas (hoy no existe)" % ALIAS,
   rc == 0 and real["carpeta_S1h"] == str(REAL / "S1h") and real["S1h_existe_en_real"] is False
   and real["clave_S1h"] == ["mantle·%s·C3S1h·E0" % ALIAS, "mantle·%s·C3S1h·E1" % ALIAS]
   and real["congeladas"] == str(T / "tandas" / "congeladas") and real["congeladas_existe"] is False,
   json.dumps({k: real.get(k) for k in ("carpeta_S1h", "S1h_existe_en_real", "clave_S1h", "congeladas_existe")},
              ensure_ascii=False) if rc == 0 else "")
ok("0e · en REAL, HOY (S1h sin preparar): A4 §5 cierra S1e por S1g y todavía no cierra S1g (intento_posterior(S1g) = None); "
   "real/S1g/resultado_E0.json dice «estado» PENDIENTE_E1 (sólo ese campo). S1g se cierra en real cuando se prepare S1h",
   rc == 0 and "(S1g)" in str(real["intento_posterior_hoy"]["S1e"]) and real["intento_posterior_hoy"]["S1g"] is None
   and real["intento_posterior_hoy"]["S1h"] is None and real["estado_S1g_E0"] == "PENDIENTE_E1",
   json.dumps({k: real.get(k) for k in ("intento_posterior_hoy", "estado_S1g_E0")}, ensure_ascii=False) if rc == 0 else "")
ok("0f · en REAL, el mensaje de S1h montado en memoria con las entradas de la S1g real: b702ccc9…, dice la A15, el escáner lo "
   "pasa, la guarda de la A15 lo deja pasar, y su JSON es byte a byte real/S1g/preparacion/mensaje_c3_s1.json",
   rc == 0 and real["mensaje"]["S1h_sha"] == SHA_S1G and real["mensaje"]["dice_a15"] is True
   and real["mensaje"]["escaner_S1h"] is None and real["mensaje"]["e1_sin_a15_S1h_E0"] is None
   and real["mensaje"]["en_memoria_igual_a_real_S1g_byte_a_byte"] is True,
   json.dumps(real.get("mensaje"), ensure_ascii=False) if rc == 0 else "")
ok("0g · la configuración real que usaría «llama» (constante del árbol, sin abrir el fichero) es la dada: %s, sha256 %s…; la "
   "copia del ensayo (lanzadores_ensayo) tiene esa misma huella" % (Path(CFG_DADA[0]).name, CFG_DADA[1][:12]),
   rc == 0 and real["config"] == [CFG_DADA[0], CFG_DADA[1]] and sha(R.CONFIG_PLENO[0]) == CFG_DADA[1]
   and real["alias"] == ALIAS and real["modelo"] == "qwen.qwen3-235b-a22b-2507",
   json.dumps({"config": real.get("config"), "copia_ensayo": [str(R.CONFIG_PLENO[0]), sha(R.CONFIG_PLENO[0])]},
              ensure_ascii=False) if rc == 0 else "")

# ------------------------------------------------------------------ 1 · el escenario de hoy, en el ensayo
di("\n== 1 · EL ESCENARIO DE HOY EN EL ENSAYO (servidor falso 127.0.0.1:%d): S1e E0 y S1g E0 en PENDIENTE_E1 ==" % P_T)
solo = lambda obj: {"content": json.dumps(obj, ensure_ascii=False)}           # noqa: E731  la forma de DeepSeek/Qwen
fin_ = lambda x: solo({"accion": "final", "respuesta": x})                     # noqa: E731
ev_ = lambda c: solo({"accion": "evaluar", "candidato": c})                    # noqa: E731
buena = ER.salida_s1("buena", n=22, region=True)               # la región sin fallos: pasa con la A15
mala = ER.salida_s1("buena", n=22, fallos=1, region=True)      # la región con fallos dentro: desacuerdo_s1
CAIDA = {"cierra": True}                                       # el servidor cierra la conexión sin responder
env_t = env_sin(MANTLE_ENSAYO=E_T)
srv_t = ER.Servidor(W / "servidor_tandas", P_T)
PIDS.append(("servidor_tandas", srv_t.p.pid))
RT = E_T / "tandas" / "real"
try:
    rc, o, e = orden("1a_prepara_S1e", [PY_SIS, "-I", "-B", TPY, "prepara", "S1e"] + ARGS, env_t)
    prep_e = ultimo_json(o) or {}
    rc2, o2, e2 = orden("1b_autoriza_S1e_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_t, entrada=ER.PALABRAS)
    srv_t.encola([fin_(mala)] * 5)
    rc3, o3, e3 = orden("1c_llama_S1e_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E0", "--mensaje-sha", prep_e.get("mensaje_sha"),
                                            "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            RT / "S1e" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res_e = ultimo_json(o3) or {}
    ok("1a · S1e E0 en el ensayo: prepara (aa2611ab…), autoriza y llama (rc 0, 0, 0); 5 respuestas que no pasan → PENDIENTE_E1",
       rc == rc2 == rc3 == 0 and prep_e.get("mensaje_sha") == SHA_S1E_E0 and res_e.get("estado") == "PENDIENTE_E1",
       json.dumps({k: res_e.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res_e else
       "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
    rc, o, e = orden("1d_prepara_S1g", [PY_SIS, "-I", "-B", TPY, "prepara", "S1g"] + ARGS, env_t)
    prep_g = ultimo_json(o) or {}
    rc2, o2, e2 = orden("1e_autoriza_S1g_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E0"], env_t, entrada=ER.PALABRAS)
    srv_t.encola([fin_(mala)] + [CAIDA] * 4)
    rc3, o3, e3 = orden("1f_llama_S1g_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1g", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                            R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            RT / "S1g" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res_g = ultimo_json(o3) or {}
    cods = res_g.get("codigos") or []
    ok("1b · S1g E0 en el ensayo, como la real: prepara (b702ccc9…), autoriza y llama (rc 0, 0, 0); un episodio que no pasa y "
       "CUATRO caídas de conexión (transporte_…/sin_salida) → PENDIENTE_E1; la cola del servidor falso queda vacía",
       rc == rc2 == rc3 == 0 and prep_g.get("mensaje_sha") == SHA_S1G and res_g.get("estado") == "PENDIENTE_E1"
       and len(cods) == 5 and cods[0] == "E01:OK/desacuerdo_s1"
       and all(c.split(":", 1)[1].startswith("transporte_") and c.endswith("/sin_salida") for c in cods[1:])
       and not srv_t.cola(),
       json.dumps({k: res_g.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res_g else
       "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
    rc, o, e = orden("1g_autoriza_S1g_E1_antes_de_S1h", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E1"], env_t,
                     entrada=ER.PALABRAS)
    ok("1c · ANTES de S1h, el E1 de S1g está abierto por la regla de la ronda (E0 en PENDIENTE_E1, comprobado con la zona de 16): "
       "autoriza S1g E1, rc 0, clave mantle·%s·C3S1g·E1 (sólo en el ensayo; NO se llama)" % ALIAS,
       rc == 0 and ("mantle·%s·C3S1g·E1" % ALIAS) in o and (RT / "S1g" / "AUTORIZACION_E1.txt").exists(),
       (o + e).strip()[-300:])
    foto_s1e, foto_s1g = metadatos(RT / "S1e"), metadatos(RT / "S1g")
    filas_antes_s1h = len(ER.libro(E_T))

    # -------------------------------------------------------------- 2 · prepara S1h
    di("\n== 2 · PREPARA S1h ==")
    rc, o, e = orden("2a_prepara_S1h", [PY_SIS, "-I", "-B", TPY, "prepara", "S1h"] + ARGS, env_t)
    prep_h = ultimo_json(o) or {}
    dh = RT / "S1h" / "preparacion"
    man_h = json.loads((dh / "manifiesto.json").read_text(encoding="utf-8")) if (dh / "manifiesto.json").exists() else {}
    msg_h = json.loads((dh / "mensaje_c3_s1.json").read_text(encoding="utf-8")) if (dh / "mensaje_c3_s1.json").exists() else {}
    ok("2a · prepara S1h (rc 0) en el ensayo, con --herramienta-s1g puesto por el lanzador; mensaje_sha b702ccc9… (el de S1g); la "
       "reserva, la de S1g (45 llamadas en el peor caso)",
       rc == 0 and prep_h.get("mensaje_sha") == SHA_S1G and man_h.get("argumentos_de_construye", [])[-1:] == ["--herramienta-s1g"]
       and prep_h.get("con_bedrock_reserva", "").startswith("45 × ")
       and {k: prep_h.get(k) for k in ("tokens_estimados", "con_bedrock_reserva", "complemento_usd", "peor_caso_usd")}
       == {k: prep_g.get(k) for k in ("tokens_estimados", "con_bedrock_reserva", "complemento_usd", "peor_caso_usd")},
       json.dumps({k: prep_h.get(k) for k in ("mensaje_sha", "tokens_estimados", "con_bedrock_reserva", "complemento_usd",
                                             "peor_caso_usd")}, ensure_ascii=False) if rc == 0 else (e or o)[-500:])
    b_h, b_real = (dh / "mensaje_c3_s1.json").read_bytes() if msg_h else b"", REAL_MSG_S1G.read_bytes()
    t_h = (dh / "mensaje_c3_s1.txt").read_bytes() if (dh / "mensaje_c3_s1.txt").exists() else b""
    ok("2b · el mensaje preparado de S1h es BYTE A BYTE el de la S1g real (tandas/real/S1g/preparacion/mensaje_c3_s1.json del "
       "árbol auténtico, %d bytes, sha256 del fichero %s…) y el de S1g del ensayo; también el .txt; dice la A15"
       % (len(b_real), sha(REAL_MSG_S1G)[:12]),
       msg_h and b_h == b_real and sha(dh / "mensaje_c3_s1.json") == sha(REAL_MSG_S1G)
       and b_h == (RT / "S1g" / "preparacion" / "mensaje_c3_s1.json").read_bytes()
       and t_h == REAL_TXT_S1G.read_bytes() and msg_h["mensaje_sha"] == SHA_S1G and K_.mensaje_dice_a15(msg_h),
       "S1h %s · fichero %s" % (msg_h.get("mensaje_sha"), sha(dh / "mensaje_c3_s1.json") if msg_h else None))
    man_real = json.loads(REAL_MAN_S1G.read_text(encoding="utf-8"))
    fuera = {"tanda", "cuando", "ensayo_en_seco"}
    distintas = sorted(k for k in set(man_h) | set(man_real) if k not in fuera and man_h.get(k) != man_real.get(k))
    ok("2c · el manifiesto de S1h es el de la S1g real salvo «tanda» (S1h), «cuando» y «ensayo_en_seco»: los mismos argumentos de "
       "construye.py, la misma huella de construye.py, del mensaje, de los ids cortos y los mismos tokens",
       man_h and not distintas and man_h.get("tanda") == "S1h" and man_real.get("tanda") == "S1g",
       json.dumps({"distintas": distintas, "argumentos": man_h.get("argumentos_de_construye"),
                   "construye_py_sha256": man_h.get("construye_py_sha256")}, ensure_ascii=False))

    # -------------------------------------------------------------- 3 · las negativas de S1g y S1e (A4 §5)
    di("\n== 3 · S1g Y S1e TRAS PREPARAR S1h (A4 §5): no se autoriza, no se llama, no se revalida ==")
    rc1, o1, e1 = orden("3a_autoriza_S1g_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E0"], env_t, entrada=ER.PALABRAS)
    rc2, o2, e2 = orden("3b_autoriza_S1g_E1", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E1"], env_t, entrada=ER.PALABRAS)
    ip_g = LT.intento_posterior(E_T, "S1g")
    ok("3a · autoriza S1g E0 y autoriza S1g E1 se niegan (rc 3) con «intento posterior preparado (S1h)»; intento_posterior(S1g), "
       "la misma comprobación que hace «llama» antes de reservar, da ese motivo",
       rc1 == rc2 == 3 and all("intento posterior preparado (S1h)" in (x + y) for x, y in ((o1, e1), (o2, e2)))
       and ip_g and "(S1h)" in ip_g, (e1 or o1).strip()[-250:])
    rc, o, e = orden("3c_llama_S1g_E1_con_su_autorizacion", [PY_SIS, "-I", "-B", TPY, "llama", "S1g", "E1", "--mensaje-sha", SHA_S1G,
                                                             "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1],
                                                             "--autorizacion", RT / "S1g" / "AUTORIZACION_E1.txt"], env_t)
    ok("3b · llama S1g E1 CON su autorización válida (la de 1c, de antes de S1h) se niega antes de reservar (rc 3, «NO se lanza», "
       "«intento posterior preparado (S1h)»), sin fila nueva en el libro de prueba ni carpeta E1",
       rc == 3 and "NO se lanza" in (o + e) and "intento posterior preparado (S1h)" in (o + e)
       and len(ER.libro(E_T)) == filas_antes_s1h and not (RT / "S1g" / "E1").exists(), (e or o).strip()[-300:])
    rc, o, e = orden("3d_llama_S1g_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1g", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                         R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                         RT / "S1g" / "AUTORIZACION_E0.txt"], env_t)
    ok("3c · llama S1g E0 se niega antes de reservar (rc 3, «NO se lanza»; el motivo que sale primero es su propia guarda: la "
       "autorización ya usada o E0 ya hecho), sin fila nueva en el libro de prueba",
       rc == 3 and "NO se lanza" in (o + e) and len(ER.libro(E_T)) == filas_antes_s1h, (e or o).strip()[-300:])
    rc1, o1, e1 = orden("3e_autoriza_S1e_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_t, entrada=ER.PALABRAS)
    rc2, o2, e2 = orden("3f_autoriza_S1e_E1", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E1"], env_t, entrada=ER.PALABRAS)
    rc3, o3, e3 = orden("3g_revalida_S1e_E0", [PY_SIS, "-I", "-B", TPY, "revalida", "S1e", "E0"], env_t)
    rc4, o4, e4 = orden("3h_llama_S1e_E1", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E1", "--mensaje-sha", SHA_S1E_E0, "--config",
                                            R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            RT / "S1e" / "AUTORIZACION_E1.txt"], env_t)
    ok("3d · S1e sigue cerrada: autoriza S1e E0/E1 y revalida S1e E0 se niegan (rc 3, «intento posterior preparado (S1g)», el "
       "primero posterior que encuentra); llama S1e E1, rc 3 «NO se lanza» (A15 §2), sin fila en el libro de prueba",
       rc1 == rc2 == rc3 == rc4 == 3 and all("intento posterior preparado (S1g)" in (x + y) for x, y in ((o1, e1), (o2, e2), (o3, e3)))
       and "NO se lanza" in (o4 + e4) and len(ER.libro(E_T)) == filas_antes_s1h, (e4 or o4).strip()[-250:])
    rc, o, e = orden("3i_revalida_S1g_E0", [PY_SIS, "-I", "-B", TPY, "revalida", "S1g", "E0"], env_t)
    ok("3e · revalida S1g E0 no existe (rc 2: «revalida» sólo admite S1e E0, como antes del cambio)",
       rc == 2 and "invalid choice" in (o + e), (e or o).strip()[-200:])
    ok("3f · las carpetas de S1e y S1g del ensayo no han cambiado (ningún fichero nuevo ni distinto) tras preparar S1h y las "
       "negativas; el libro de prueba, sin filas nuevas",
       metadatos(RT / "S1e") == foto_s1e and metadatos(RT / "S1g") == foto_s1g and len(ER.libro(E_T)) == filas_antes_s1h,
       "%d y %d ficheros" % (len(foto_s1e), len(foto_s1g)))

    # -------------------------------------------------------------- 4 · S1h E0 → CONGELADA
    di("\n== 4 · S1h E0: autoriza y llama (respuestas sintéticas en JSON solo, sin reasoning_content) ==")
    rc, o, e = orden("4a_autoriza_S1h_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1h", "E0"], env_t, entrada=ER.PALABRAS)
    aut_h = (RT / "S1h" / "AUTORIZACION_E0.txt").read_text(encoding="utf-8") if rc == 0 else ""
    ok("4a · autoriza S1h E0 (palabras de ENSAYO, no un sí de Adrián): clave mantle·%s·C3S1h·E0; la línea «Paso:» lleva el "
       "mensaje_sha entero y dice «REPETICIÓN de S1g por fallo de transporte»" % ALIAS,
       rc == 0 and ("mantle·%s·C3S1h·E0" % ALIAS) in o and ("mensaje_sha %s" % SHA_S1G) in aut_h
       and "REPETICIÓN de S1g por fallo de transporte" in aut_h, (o + e).strip()[-300:])
    srv_t.encola([ev_(buena), fin_(buena)] + [fin_(buena)] * 4)
    n0, f0 = len(srv_t.peticiones()), len(ER.libro(E_T))
    rc, o, e = orden("4b_llama_S1h_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1h", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                         R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                         RT / "S1h" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res_h = ultimo_json(o) or {}
    pet = srv_t.peticiones()[n0:]
    cuerpos = [p.get("cuerpo") or {} for p in pet]
    ok("4b · llama S1h E0 (rc 0): 6 peticiones al servidor falso y la tanda queda CONGELADA (la primera que pasa)",
       rc == 0 and res_h.get("estado") == "CONGELADA" and len(pet) == 6,
       json.dumps({k: res_h.get(k) for k in ("estado", "k_de_n", "validas", "codigos", "usada")}, ensure_ascii=False)
       if res_h else (e or o)[-600:])
    real_msg = json.loads(b_real.decode("utf-8"))
    ok("4c · cada petición lleva model = %s, el cuerpo %s y nada más (sin reasoning_effort); el sistema y el usuario de la "
       "primera son los de la S1g real (b702…)" % (R.MODELO, TXT_CUERPO),
       cuerpos and all({k: c.get(k) for k in CUERPO} == CUERPO and set(c) == set(CUERPO) | {"messages"} for c in cuerpos)
       and "reasoning_effort" not in CUERPO and not any("reasoning_effort" in c for c in cuerpos)
       and cuerpos[0]["messages"][0]["content"] == real_msg["sistema"] and cuerpos[0]["messages"][1]["content"] == real_msg["usuario"],
       json.dumps({"modelos": sorted({c.get("model") for c in cuerpos}), "claves": sorted(set().union(*[set(c) for c in cuerpos]))
                   if cuerpos else []}, ensure_ascii=False))
    herr = None
    try:
        t2 = cuerpos[1]["messages"][-1]["content"]
        herr = json.loads(t2[t2.index("{"):].split("\n")[0])
    except (IndexError, KeyError, ValueError):
        pass
    ok("4d · la herramienta contesta al «evaluar» con los campos de la A15, «minimo_zona» 16 y «minimo_permitidos» 1 (como S1g)",
       herr is not None and list((herr.get("s1") or {}).keys()) == ["permitidos", "exitos_seguros", "fallos", "fuera", "zona",
                                                                     "fallos_en_zona", "fallos_con_yes_siempre", "minimo_zona",
                                                                     "minimo_permitidos", "pasa"]
       and herr["s1"]["minimo_zona"] == 16 and herr["s1"]["minimo_permitidos"] == 1,
       json.dumps({"codigo": (herr or {}).get("codigo"), "s1": (herr or {}).get("s1")}, ensure_ascii=False))
    f4 = ER.libro(E_T)[f0:]
    ok("4e · el libro de PRUEBA: una fila de 45 llamadas «C3 S1h» a nombre del alias y del modelo, «ENSAYO EN SECO», y el "
       "complemento (el mismo importe que en S1g: %s $)" % prep_g.get("complemento_usd"),
       f4 and f4[0]["llamadas"] == 45 and ("Mantle · %s (%s) · C3 S1h" % (ALIAS, R.MODELO)) in f4[0]["motivo"]
       and "ENSAYO EN SECO" in f4[0]["motivo"]
       and (prep_h.get("complemento_usd") in (0, 0.0, None) or any(f["llamadas"] == 0 and abs(f["reserva_usd"] - prep_h["complemento_usd"])
                                                                   < 1e-9 for f in f4[1:])),
       json.dumps([[f["llamadas"], f["reserva_usd"], f["motivo"][:70]] for f in f4], ensure_ascii=False))
    cg = E_T / "tandas" / "congeladas"
    mc = metadatos(cg)
    acta = json.loads((cg / "CONGELADA_S1.json").read_text(encoding="utf-8")) if (cg / "CONGELADA_S1.json").exists() else {}
    r0 = json.loads((RT / "S1h" / "resultado_E0.json").read_text(encoding="utf-8")) if (RT / "S1h" / "resultado_E0.json").exists() else {}
    ok("4f · congelada donde la espera S3 (la misma que S1g): tandas/congeladas/{liberacion_v2, calibracion_S1, salida_S1, "
       "CONGELADA_S1}.json y orden/1…; CONGELADA_S1.json dice «tanda»: S1h, la zona de 16 y el mínimo de 1",
       {"CONGELADA_S1.json", "liberacion_v2.json", "calibracion_S1.json", "salida_S1.json", "orden/1/liberacion_v2.json"} <= set(mc)
       and acta.get("tanda") == "S1h" and acta.get("minimo_zona_s1") == 16 and acta.get("minimo_permitidos_s1") == 1
       and sha(cg / "liberacion_v2.json") == CC.huella(buena["liberacion"]),
       json.dumps({"tanda": acta.get("tanda"), "paso": acta.get("paso"), "usada": acta.get("usada"),
                   "minimo_zona_s1": acta.get("minimo_zona_s1"), "minimo_permitidos_s1": acta.get("minimo_permitidos_s1")},
                  ensure_ascii=False))
    ok("4g · resultado_E0.json de S1h (del ensayo): CONGELADA, con la regla de la A15 §1 (16 y 1) y el mensaje_sha b702…",
       r0.get("estado") == "CONGELADA" and r0.get("minimo_zona_s1") == 16 and r0.get("minimo_permitidos_s1") == 1
       and r0.get("mensaje_sha") == SHA_S1G and r0.get("tanda") == "S1h", (r0.get("regla_s1") or "")[:200])
    rc, o, e = orden("4h_autoriza_S1h_E1_tras_congelar", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1h", "E1"], env_t,
                     entrada=ER.PALABRAS)
    ok("4h · con S1h E0 CONGELADA, S1h E1 se niega (rc 3: E1 sólo tras un E0 sin acuerdo)",
       rc == 3 and "E1 sólo va tras un E0 sin acuerdo" in (o + e), (e or o).strip()[-200:])

    # -------------------------------------------------------------- 5 · S3 sobre lo congelado por S1h
    di("\n== 5 · S3 E0 SOBRE LA v2 CONGELADA POR S1h ==")
    rc, o, e = orden("5a_prepara_S3", [PY_SIS, "-I", "-B", TPY, "prepara", "S3", "--liberacion", cg / "liberacion_v2.json",
                                       "--sha-liberacion", sha(cg / "liberacion_v2.json")], env_t)
    prep3 = ultimo_json(o) or {}
    man3 = json.loads((RT / "S3" / "preparacion" / "manifiesto.json").read_text(encoding="utf-8")) if rc == 0 else {}
    ok("5a · prepara S3 --liberacion tandas/congeladas/liberacion_v2.json (rc 0): el manifiesto apunta la salida de S1 congelada "
       "por S1h (salida_S1.json, con su huella)",
       rc == 0 and ((man3.get("salida_s1") or {}).get("salida_S1") or {}).get("sha256") == sha(cg / "salida_S1.json"),
       json.dumps({k: prep3.get(k) for k in ("mensaje_sha", "tokens_estimados", "reserva_por_llamada_usd", "peor_caso_usd")},
                  ensure_ascii=False) if rc == 0 else (e or o)[-500:])
    rc, o, e = orden("5b_autoriza_S3", [PY_SIS, "-I", "-B", TPY, "autoriza", "S3", "E0"], env_t, entrada=ER.PALABRAS)
    srv_t.encola([solo(ER.salida_s3(buena["liberacion"])) for _ in range(5)])
    n0 = len(srv_t.peticiones())
    rc2, o2, e2 = orden("5c_llama_S3", [PY_SIS, "-I", "-B", TPY, "llama", "S3", "E0", "--mensaje-sha", prep3.get("mensaje_sha"),
                                        "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                        RT / "S3" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res3 = ultimo_json(o2) or {}
    pet3 = [p.get("cuerpo") or {} for p in srv_t.peticiones()[n0:]]
    ok("5b · autoriza y llama S3 E0 (rc 0, 0): 5 peticiones con el cuerpo %s y CONGELADA_S3 en tandas/congeladas" % TXT_CUERPO,
       rc == rc2 == 0 and res3.get("estado") == "CONGELADA" and len(pet3) == 5
       and all({k: c.get(k) for k in CUERPO} == CUERPO and set(c) == set(CUERPO) | {"messages"} for c in pet3)
       and {"CONGELADA_S3.json", "calibracion_S3.json"} <= set(metadatos(cg)),
       json.dumps({k: res3.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res3 else (e2 or o2 or e)[-500:])
finally:
    srv_t.para()
    di("   servidor falso de las tandas (pid %d) parado por su PID" % srv_t.p.pid)

# ------------------------------------------------------------------ 6 · S1h E0 sin ninguna → PENDIENTE_E1 → autoriza E1
di("\n== 6 · OTRO ESCENARIO: S1h E0 sin ninguna que pase → PENDIENTE_E1, y su E1 (la regla de la ronda, como S1g; no se llama) ==")
env_e1 = env_sin(MANTLE_ENSAYO=E_E1)
srv_e1 = ER.Servidor(W / "servidor_e1", P_E1)
PIDS.append(("servidor_e1", srv_e1.p.pid))
RE1 = E_E1 / "tandas" / "real"
try:
    rc, o, e = orden("6a_prepara_S1h", [PY_SIS, "-I", "-B", TPY, "prepara", "S1h"] + ARGS, env_e1)
    rc0, o0, e0 = orden("6b_autoriza_S1h_E1_antes_de_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1h", "E1"], env_e1,
                        entrada=ER.PALABRAS)
    rc2, o2, e2 = orden("6c_autoriza_S1h_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1h", "E0"], env_e1, entrada=ER.PALABRAS)
    srv_e1.encola([fin_(mala)] * 5)
    rc3, o3, e3 = orden("6d_llama_S1h_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1h", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                            R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            RE1 / "S1h" / "AUTORIZACION_E0.txt"], env_e1, tope=1800)
    res6 = ultimo_json(o3) or {}
    r06 = json.loads((RE1 / "S1h" / "resultado_E0.json").read_text(encoding="utf-8")) if rc3 == 0 else {}
    ok("6a · antes de su E0, S1h E1 se niega (rc 3: E1 sólo tras un E0 sin acuerdo)",
       rc0 == 3 and "E1 sólo va tras un E0 sin acuerdo" in (o0 + e0), (e0 or o0).strip()[-200:])
    ok("6b · S1h E0 con 5 respuestas que no pasan: prepara, autoriza y llama (rc 0, 0, 0) → PENDIENTE_E1, comprobado con la zona "
       "de 16 (resultado_E0.json del ensayo)", rc == rc2 == rc3 == 0 and res6.get("estado") == "PENDIENTE_E1"
       and r06.get("minimo_zona_s1") == 16 and r06.get("tanda") == "S1h",
       json.dumps({k: res6.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res6 else
       "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
    rc, o, e = orden("6e_autoriza_S1h_E1", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1h", "E1"], env_e1, entrada=ER.PALABRAS)
    ok("6c · autoriza S1h E1 (rc 0): la regla de la ronda (A10, y la A15 §2–§3 cumplidas por construcción) lo da, como a S1g; "
       "clave mantle·%s·C3S1h·E1. NO se llama" % ALIAS, rc == 0 and ("mantle·%s·C3S1h·E1" % ALIAS) in o
       and not (RE1 / "S1h" / "E1").exists(), (o + e).strip()[-300:])
finally:
    srv_e1.para()
    di("   servidor falso del escenario E1 (pid %d) parado por su PID" % srv_e1.p.pid)

# ------------------------------------------------------------------ cierre: el árbol auténtico, intacto
di("\n== Z · EL ÁRBOL AUTÉNTICO Y EL LIBRO REAL ==")
ahora = huellas_real()
ok("Z1 · real/S1e y real/S1g del árbol auténtico, fichero a fichero (sha256, tamaño, mtime y modo), iguales a las huellas de "
   "antes del cambio de código (%s; %d ficheros) y a las del inicio del ensayo" % (ANTES.get("cuando"), len(ahora)),
   ahora == ANTES["ficheros"] and ahora == HUELLAS_INICIO,
   "distintos: %d" % sum(1 for k in set(ahora) | set(ANTES["ficheros"]) if ahora.get(k) != ANTES["ficheros"].get(k)))
ok("Z2 · en el árbol auténtico no existe tandas/real/S1h ni tandas/congeladas, y tandas/real tiene las mismas entradas que al "
   "empezar (%s)" % ", ".join(REAL_TOP_INICIO),
   not (REAL / "S1h").exists() and not (T / "tandas" / "congeladas").exists()
   and sorted(x.name for x in REAL.iterdir()) == REAL_TOP_INICIO, sorted(x.name for x in REAL.iterdir()))
LIBRO_FIN = libro_real()
ok("Z3 · el libro real (bedrock_exp2_2026-11-27/gasto.jsonl) no ha cambiado: líneas y sha256 iguales al inicio del ensayo y a "
   "las de antes del cambio de código (no se imprime su contenido)",
   LIBRO_FIN == LIBRO_INICIO == ANTES["libro_real"],
   json.dumps({"antes_del_cambio": ANTES["libro_real"], "inicio": LIBRO_INICIO, "fin": LIBRO_FIN}, ensure_ascii=False))
vivos = []
for nombre, pid in PIDS:
    try:
        os.kill(pid, 0)
        vivos.append((nombre, pid))
    except OSError:
        pass
ok("Z4 · no queda vivo ningún proceso de los que lanzó este ensayo (%s)" % ", ".join("%s %d" % x for x in PIDS), not vivos, vivos)
pasan = sum(1 for _, c in RES if c)
di("\nRESUMEN S1h %s: %d de %d comprobaciones pasan · %d órdenes apuntadas en %s · %s" % (
    ALIAS, pasan, len(RES), len(ORDENES), W / "ORDENES.jsonl", hora()))
sys.exit(0 if pasan == len(RES) else 1)
