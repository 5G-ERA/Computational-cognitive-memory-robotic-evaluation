#!/usr/bin/env python3
"""Ensayo EN SECO de la maquinaria de la ronda 3 adaptada a otro modelo · exp2-otros-llm-2026-12-13.

Por alias (deepseek-v3.2 | qwen3-235b), contra el servidor falso de la ronda 3 (127.0.0.1) y la COPIA de con_bedrock.sh sin
Llavero (su tope y su libro de PRUEBA), sin red, sin Bedrock, sin gpuedge y sin ssh:
  0  las negativas: el lanzador del alias que hay hoy en c2c3_mantle se rechaza (ancla vieja de llm_comun.py); la variable del
     lanzador de ensayo no vale fuera del ensayo ni con una carpeta de otro alias; y, en real y SÓLO LEYENDO, qué anclas de la
     ronda encuentra (preregistro, dominio, enmiendas) y qué rutas de salida usaría.
  1  S1e E0: prepara (con las entradas de suficiencia REGENERADAS en el árbol del alias), autoriza, 6 peticiones al servidor
     falso (un episodio que evalúa y luego da su final, cuatro que dan la final directa) → CONGELADA en tandas/congeladas.
  2  S3 E0 sobre esa v2 sintética congelada: prepara (rejilla del despliegue del alias), autoriza, 5 peticiones → CONGELADA_S3.
  3  el relevo en modo local con el bucle del gemelo en seco (fase13c_g1sim.py --seco del despliegue del alias, con su acta),
     el servidor falso decidiendo, la parada y runtime/repite.py; y el modo ssh con un ssh FALSO (un guion local) para ver la
     carpeta remota por defecto.
  4  S1e y el relevo (ssh falso) otra vez, en escenarios aparte, con la forma de respuesta que dieron DeepSeek V3.2 y Qwen3 235B
     en las sondas del 28-nov (JSON solo, sin reasoning_content); en 1 y 3 la forma es la de Kimi, en 2 (S3) ya la de ellos.
Las salidas del «modelo» son SINTÉTICAS (las de pruebas/relevo/ensayo_relevo.py). El guion sólo imprime estados, recuentos,
huellas, el campo «model» de las peticiones y cantidades del libro de prueba; ningún texto de mensajes ni de salidas.

    PY_RT -I -B ensayo_alias.py ALIAS
"""
import datetime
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
T = N / ALIAS / "maquinaria"
LZ = N / "lanzadores_ensayo" / ALIAS
G = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/guiones")
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
CB_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
PY_SIS = "/usr/bin/python3"
OTRO = {"deepseek-v3.2": "qwen3-235b", "qwen3-235b": "deepseek-v3.2"}[ALIAS]
SELLO = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
W = N / ALIAS / ("ensayo_seco_" + SELLO)
W.mkdir(parents=True)
(W / "logs").mkdir()
ORDENES, RES = [], []


def sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def di(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(W / "SALIDA.txt", "a", encoding="utf-8") as f:
        f.write(s + "\n")


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond)))
    di("[%s] %s" % ("PASA" if cond else "NO PASA", nombre))
    for l in (str(detalle).splitlines() if detalle not in (None, "") else [])[:(2 if cond else 14)]:
        di("        " + l[:400])


def orden(paso, cmd, env, entrada=None, tope=1200):
    """Corre una orden, apunta la orden, el entorno que se añade, el rc y el tiempo, y deja su salida en logs/."""
    extra = {k: env[k] for k in ("MANTLE_ENSAYO", "EXP2_LANZADOR_ENSAYO", "RELEVO_SSH_BIN") if k in env}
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


def apunta_popen(paso, cmd, env, rc, segundos, log):
    extra = {k: env[k] for k in ("MANTLE_ENSAYO", "EXP2_LANZADOR_ENSAYO", "RELEVO_SSH_BIN") if k in env}
    ORDENES.append({"n": len(ORDENES) + 1, "paso": paso, "orden": [str(x) for x in cmd], "entorno": extra, "stdin": False,
                    "rc": rc, "segundos": round(segundos, 1), "log": str(log), "en_segundo_plano": True})
    with open(W / "ORDENES.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(ORDENES[-1], ensure_ascii=False) + "\n")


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
    return None


def metadatos(d):
    """{ruta relativa: [tamaño, sha256]} de una carpeta DEL ENSAYO (no se imprime contenido)."""
    d = Path(d)
    return {str(p.relative_to(d)): [p.stat().st_size, sha(p)] for p in sorted(d.rglob("*")) if p.is_file()} if d.is_dir() else {}


# ------------------------------------------------------------------ montaje: los escenarios ANTES de importar mantle_r3
sys.path.insert(0, str(G))
import mantle_comun as MC          # noqa: E402
import ensayo_seco_mantle as ES    # noqa: E402

ES.AL, ES.D = ALIAS, LZ
ES.V = MC.lee_variantes(LZ)
ES.MODELO_ID = ES.V["modelo"]
P_T, P_R, P_S = puerto_libre(), puerto_libre(), puerto_libre()
E_T, _ = ES.escenario(W, "tandas", P_T, 1000.0)
E_R, _ = ES.escenario(W, "relevo", P_R, 100.0)
E_S, _ = ES.escenario(W, "relevo_ssh", P_S, 100.0)
# 4 · la forma de DeepSeek/Qwen del 28-nov (JSON solo, sin reasoning_content) en S1e y en el relevo: escenarios aparte
P_F, P_SF = puerto_libre(), puerto_libre()
E_F, _ = ES.escenario(W, "tandas_forma", P_F, 1000.0)
E_SF, _ = ES.escenario(W, "relevo_ssh_forma", P_SF, 100.0)

os.environ["MANTLE_ENSAYO"] = str(E_T)
os.environ["EXP2_LANZADOR_ENSAYO"] = str(LZ)
sys.path.insert(0, str(T / "pruebas" / "relevo"))
import ensayo_relevo as ER         # noqa: E402  (importa el mantle_r3 del árbol del alias)
os.environ.pop("MANTLE_ENSAYO")
R, CC = ER.R, ER.CC
ER.EVENTOS_S1 = RONDA / "eventos" / "eventos_S1.jsonl"
# 14-dic: la variante del alias la declara SÓLO mantle_r3.MODELOS_R3 (árbol de qwen3-235b); un árbol sin R.VARIANTE (el de
# deepseek-v3.2, del 13-dic) es la «pleno». La sonda plantada en cada escenario es la de ESA variante, y el cuerpo esperado de
# cada petición es la pleno sin los campos que quita la variante (MC.variantes()[VAR][1]).
VAR = getattr(R, "VARIANTE", "pleno")
for _E in (E_T, E_R, E_S, E_F, E_SF):
    ES.planta_sonda(_E, VAR)
PLENO = {"model": R.MODELO, "max_completion_tokens": 65536, "temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
QUITADOS = tuple(MC.variantes()[VAR][1])
CUERPO = {k: v for k, v in PLENO.items() if k not in QUITADOS}
TXT_CUERPO = "«%s» (65 536 de salida, temperatura 1, top_p 1%s)" % (
    VAR, ", reasoning_effort high" if "reasoning_effort" in CUERPO else ", SIN reasoning_effort")
CB_REAL_FILAS_ANTES = len((CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines())
LIBRO_REAL_ANTES = {n: sha(CB_REAL / n) for n in ("tope.json", "con_bedrock.sh")}

di("ENSAYO EN SECO · %s · %s · variante %s · %s" % (ALIAS, R.MODELO, VAR,
                                                    datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")))
di("   árbol %s · lanzador de ensayo %s · carpeta del ensayo %s" % (T, LZ, W))
ok("0 · el árbol arranca con el alias de su carpeta: R.ALIAS %s, R.MODELO %s, variante %s, R.K = el lanzador de ensayo, clave "
   "de tanda %s" % (R.ALIAS, R.MODELO, VAR, MC.clave(R.ALIAS, "C3S1e", "E0")),
   R.ALIAS == ALIAS and R.MODELO == ES.MODELO_ID and Path(R.K) == LZ and R.LANZADOR_MODELO[0] == LZ / ("lanza_%s.py" % ALIAS)
   and sha(R.LANZADOR_MODELO[0]) == R.LANZADOR_MODELO[1] and sha(R.CONFIG_PLENO[0]) == R.CONFIG_PLENO[1]
   and R.CONFIG_PLENO[0].name == MC.nombre_config(ALIAS, VAR))
_cv = json.loads(R.CONFIG_PLENO[0].read_text(encoding="utf-8"))
_cp = json.loads((LZ / "config" / MC.nombre_config(ALIAS, "pleno")).read_text(encoding="utf-8"))
_dif = sorted(k for k in set(_cv) | set(_cp) if _cv.get(k) != _cp.get(k))
ok("0g · la configuración del alias (%s, sha256 %s…) es la de la variante «%s» de VARIANTES.json y, frente a la pleno, sólo "
   "difiere en la decodificación (sin %s) y en sus notas (_variante, _ajustes_mantle); mismo límite (65 536) y misma espera"
   % (R.CONFIG_PLENO[0].name, R.CONFIG_PLENO[1][:12], VAR, ", ".join(QUITADOS) or "nada"),
   ES.V["variantes"][VAR]["sha256"] == R.CONFIG_PLENO[1] and ES.V["variantes"][VAR]["fichero"] == R.CONFIG_PLENO[0].name
   and _cv.get("decodificacion") == MC.variantes()[VAR][0] and set(_dif) <= {"decodificacion", "_variante", "_ajustes_mantle"}
   and (VAR == "pleno") == (_dif == []) and _cv.get("limite_tokens") == 65536
   and _cv.get("tiempo_espera_s") == _cp.get("tiempo_espera_s"),
   json.dumps({"difiere_de_la_pleno_en": _dif, "decodificacion": _cv.get("decodificacion"),
               "tiempo_espera_s": _cv.get("tiempo_espera_s")}, ensure_ascii=False))


# ------------------------------------------------------------------ 0 · las negativas y lo que haría en real (sólo leyendo)
def env_sin(*quitar, **poner):
    e = {k: v for k, v in os.environ.items() if k not in ER.QUITAR and k not in quitar}
    e.update({k: str(v) for k, v in poner.items()})
    return e


PRE = "import sys; sys.dont_write_bytecode=True; sys.path.insert(0, %r); import mantle_r3 as R; " % str(T / "relevo")
rc, o, e = orden("0a_real_lanzador_de_hoy", [PY_SIS, "-I", "-B", "-c", PRE + "a = R.ancla_modelo(); print('ancla', a['alias'], "
                                              "a['modelo'])"], env_sin("EXP2_LANZADOR_ENSAYO"))
# 14-dic: el lanzador de c2c3_mantle/<alias> ya está regenerado en su sitio (P0); si su sha es el fijado en MODELOS_R3, en REAL
# se acepta; si no, se rechaza con «no es el fijado» (lo que pasaba el 13-dic, bloqueo A).
_lz_real = R.V2 / "c2c3_mantle" / ALIAS / ("lanza_%s.py" % ALIAS)
_lz_hoy = sha(_lz_real) if _lz_real.is_file() else None
if _lz_hoy == R.LANZADOR_MODELO[1]:
    ok("0a · en REAL (sin MANTLE_ENSAYO ni la variable del lanzador de ensayo) el lanzador de hoy de c2c3_mantle/%s (sha256 "
       "%s…, regenerado en su sitio) casa con el fijado y su ancla se carga (rc 0): el bloqueo A está levantado" % (
           ALIAS, _lz_hoy[:12]), rc == 0 and ("ancla %s %s" % (ALIAS, R.MODELO)) in o, (o or e).strip()[-300:])
else:
    ok("0a · en REAL el lanzador de hoy de c2c3_mantle/%s (sha256 %s) no es el fijado y se rechaza (bloqueo A)" % (
        ALIAS, (_lz_hoy or "falta")[:12]), rc == 3 and "no es el fijado" in e, (e or o).strip()[-300:])
rc, o, e = orden("0b_variable_fuera_del_ensayo", [PY_SIS, "-I", "-B", "-c", PRE + "print(R.K)"], env_sin(EXP2_LANZADOR_ENSAYO=LZ))
ok("0b · EXP2_LANZADOR_ENSAYO fuera del ensayo en seco: se niega al importar", rc != 0 and "sólo vale en el ensayo en seco" in
   (o + e), (e or o).strip()[-200:])
rc, o, e = orden("0c_variable_de_otro_alias", [PY_SIS, "-I", "-B", "-c", PRE + "print(R.K)"],
                 env_sin(MANTLE_ENSAYO=E_T, EXP2_LANZADOR_ENSAYO=N / "lanzadores_ensayo" / OTRO))
ok("0c · EXP2_LANZADOR_ENSAYO con la carpeta de OTRO alias (%s): se niega" % OTRO, rc != 0 and "no es la carpeta del alias" in
   (o + e), (e or o).strip()[-200:])
codigo_real = PRE + """import json
LT = R.carga_modulo("lanza_tanda_real", %r)
RM = R.carga_modulo("relevo_mac_real", %r)
print(json.dumps({"ALIAS": R.ALIAS, "MODELO": R.MODELO, "K": str(R.K), "lanzador": [str(R.LANZADOR_MODELO[0]), R.LANZADOR_MODELO[1]],
  "config_pleno": [str(R.CONFIG_PLENO[0]), R.CONFIG_PLENO[1]], "RONDA": str(R.RONDA),
  "preregistro": R.comprueba_preregistro(None), "dominio": R.comprueba_dominio(None),
  "enmiendas_S1e_A1_A15": R.comprueba_enmiendas_s1e(None), "enmiendas_S3_A1_A18": R.comprueba_enmiendas_s3(None),
  "enmiendas_prueba_A1_A24": R.comprueba_enmiendas_prueba(None),
  "congeladas_S1_A16": R.comprueba_congeladas_s1(None, None), "congelada_S3": R.comprueba_congelada_s3(None, None),
  "tandas_raiz": str(LT.raiz(None)), "tanda_S1e": str(LT.carpeta(None, "S1e")), "tanda_S3": str(LT.carpeta(None, "S3")),
  "congeladas": str(LT.congeladas(None)), "congeladas_dir": str(R.congeladas_dir()),
  "clave_S1e_E0": LT.clave("S1e", "E0"), "clave_S3_E0": LT.clave("S3", "E0"),
  "relevo_raiz": str(RM.raiz(None)), "relevo_remoto": RM.REMOTO, "relevo_host": RM.HOST, "relevo_clave": RM.CLAVE,
  "config_techo": [str(RM.CONFIG_TECHO[0]), RM.CONFIG_TECHO[1]],
  "libro": str(R.MC.CB_REAL), "fijadas_en_comun_entradas": {"V2": R.CE.V2_CONGELADA_SHA[:12], "C_S1": R.CE.C_S1_CONGELADA_SHA[:12],
  "C_G1": R.CE.C_G1_CONGELADA_SHA[:12]}}, ensure_ascii=False, indent=1))
""" % (str(T / "tandas" / "lanza_tanda_c3.py"), str(T / "relevo" / "relevo_mac.py"))
rc, o, e = orden("0d_real_solo_lectura", [PY_SIS, "-I", "-B", "-c", codigo_real], env_sin("EXP2_LANZADOR_ENSAYO"))
real = json.loads(o) if rc == 0 else {}
(W / "real_solo_lectura.json").write_text(json.dumps(real, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
ok("0d · en REAL, sólo leyendo: preregistro, dominio y enmiendas A1–A15 (S1e), A1–A18 (S3) y A1–A24 (prueba) de la ronda 3 "
   "ORIGINAL se encuentran (en sólo lectura y con su sha256)",
   rc == 0 and all(real.get(k) is None for k in ("preregistro", "dominio", "enmiendas_S1e_A1_A15", "enmiendas_S3_A1_A18",
                                                 "enmiendas_prueba_A1_A24")),
   json.dumps({k: real.get(k) for k in ("preregistro", "dominio", "enmiendas_S1e_A1_A15", "enmiendas_S3_A1_A18",
                                         "enmiendas_prueba_A1_A24")}, ensure_ascii=False) if rc == 0 else (e or o)[-400:])
ok("0e · en REAL las salidas irían al árbol del alias (tandas/real, tandas/congeladas, relevo/real) y la carpeta remota del "
   "relevo sería la del alias; la clave es «mantle·%s·…»" % ALIAS,
   rc == 0 and all(str(T) in real[k] for k in ("tandas_raiz", "tanda_S1e", "tanda_S3", "congeladas", "congeladas_dir", "relevo_raiz"))
   and real["relevo_remoto"] == "~/exp2_g1_r3_%s/relevo" % ALIAS and real["clave_S1e_E0"] == "mantle·%s·C3S1e·E0" % ALIAS
   and real["relevo_clave"] == "mantle·%s·relevo·R3" % ALIAS and str(RONDA / "maquinaria") not in json.dumps(
       {k: real[k] for k in ("tandas_raiz", "congeladas", "relevo_raiz")}),
   json.dumps({k: real.get(k) for k in ("tandas_raiz", "congeladas", "relevo_raiz", "relevo_remoto", "clave_S1e_E0",
                                         "relevo_clave")}, ensure_ascii=False))
ok("0f · en REAL, la v2/c_S1 y la c_G1 congeladas no existen en el árbol del alias y las huellas fijadas en comun/entradas.py "
   "son las de Kimi: S3 y la prueba por episodio se niegan hasta que una persona fije las del alias (bloqueo C)",
   rc == 0 and real.get("congeladas_S1_A16") and real.get("congelada_S3"),
   json.dumps({k: real.get(k) for k in ("congeladas_S1_A16", "congelada_S3", "fijadas_en_comun_entradas")}, ensure_ascii=False))

# 0h (14-dic) · en REAL y SÓLO LEYENDO: la sonda que exigen las tandas y el relevo (c2c3_mantle/<alias>/real/C2/sonda/sonda.json;
# el código lee sus campos pasa/modo/config.sha256 y no se imprime nada de ella) y la configuración de la variante, por las dos
# comprobaciones de configuración que hacen las tandas (corre_mantle.comprueba_config) y el relevo (relevo_mac.comprueba_config,
# con arnes_api.py comprueba-config --modo real, que no llama a nada). Nada de esto toma el cerrojo ni reserva.
_cod_sonda = PRE + "R.CM.comprueba_sonda_previa(R.K / 'real', R.CONFIG_PLENO[1], 'real', %r); print('sonda previa: pasa')" % VAR
rc, o, e = orden("0h_real_sonda_de_la_variante", [PY_SIS, "-I", "-B", "-c", _cod_sonda], env_sin("EXP2_LANZADOR_ENSAYO"))
ok("0h · en REAL, la sonda de c2c3_mantle/%s/real/C2/sonda/ pasó con ESTA configuración (variante «%s», sha256 %s…): las "
   "tandas y el relevo la aceptan como sonda previa" % (ALIAS, VAR, R.CONFIG_PLENO[1][:12]),
   rc == 0 and "sonda previa: pasa" in o, (o or e).strip()[-300:])
if VAR != "pleno":
    _sha_pleno = ES.V["variantes"]["pleno"]["sha256"]
    _cod_pleno = PRE + "R.CM.comprueba_sonda_previa(R.K / 'real', %r, 'real', 'pleno'); print('sonda previa: pasa')" % _sha_pleno
    rc, o, e = orden("0h2_real_sonda_con_la_pleno", [PY_SIS, "-I", "-B", "-c", _cod_pleno], env_sin("EXP2_LANZADOR_ENSAYO"))
    ok("0h2 · en REAL, esa sonda NO vale para la pleno (sha256 %s…): con la pleno se niega (rc 3)" % _sha_pleno[:12],
       rc == 3 and "no pasó con ESTA configuración" in (o + e), (e or o).strip()[-300:])
_cod_cfg = PRE + """import json
RM = R.carga_modulo("relevo_mac_real_cfg", %r)
cfg, h, modo, nombre, lim = RM.comprueba_config(R.CONFIG_PLENO[0], R.CONFIG_PLENO[1], None)
_, _, modo_t, var_t = R.CM.comprueba_config(R.ancla_modelo(), R.K, R.CONFIG_PLENO[0], R.CONFIG_PLENO[1], None)
print(json.dumps({"relevo": [str(cfg), h, modo, nombre, lim], "tandas": [modo_t, var_t], "configs_del_relevo": sorted(RM.configs())}))
""" % str(T / "relevo" / "relevo_mac.py")
rc, o, e = orden("0i_real_config_de_la_variante", [PY_SIS, "-I", "-B", "-c", _cod_cfg], env_sin("EXP2_LANZADOR_ENSAYO"))
_ci = ultimo_json(o) or {}
ok("0i · en REAL, la configuración de c2c3_mantle/%s/config/%s la aceptan el relevo (variante «%s», 65 536, modo real; la "
   "única que admite) y las tandas (corre_mantle: variante «%s»), con arnes_api.py comprueba-config --modo real"
   % (ALIAS, R.CONFIG_PLENO[0].name, VAR, VAR),
   rc == 0 and _ci.get("relevo", [None] * 5)[2:] == ["real", VAR, 65536] and _ci.get("tandas") == ["real", VAR]
   and _ci.get("configs_del_relevo") == [VAR], json.dumps(_ci, ensure_ascii=False) if _ci else (e or o).strip()[-400:])
if VAR != "pleno":
    _cod_np = PRE + """RM = R.carga_modulo("relevo_mac_real_np", %r)
p = R.K / "config" / R.MC.nombre_config(R.ALIAS, "pleno")
RM.cual_config(p, R.sha(p))
print("el relevo aceptó la pleno")
""" % str(T / "relevo" / "relevo_mac.py")
    rc, o, e = orden("0j_real_relevo_niega_la_pleno", [PY_SIS, "-I", "-B", "-c", _cod_np], env_sin("EXP2_LANZADOR_ENSAYO"))
    ok("0j · en REAL, el relevo de este alias se niega a ir con la pleno (rc 3, «la configuración del relevo es la «%s» "
       "congelada»)" % VAR, rc == 3 and ("es la «%s» congelada" % VAR) in e, (e or o).strip()[-300:])

if os.environ.get("ENSAYO_SOLO_0"):                  # humo: sólo la parte 0 (para probar el guion sin las tandas)
    di("\nSOLO_0 %s: %d de %d pasan" % (ALIAS, sum(1 for _, c in RES if c), len(RES)))
    sys.exit(0)

# ------------------------------------------------------------------ 1 · S1e E0
di("\n== 1 · TANDA S1e E0 (constitución v1 → v2), servidor falso en 127.0.0.1:%d ==" % P_T)
TPY = T / "tandas" / "lanza_tanda_c3.py"
srv_t = ER.Servidor(W / "servidor_tandas", P_T)
PIDS = [("servidor_tandas", srv_t.p.pid)]
try:
    suf_e = T / "tandas" / "real" / "entradas_S1e" / "suficiencia_S1e.json"
    suf_c = T / "tandas" / "real" / "entradas_S1c" / "suficiencia_S1c.json"
    K_ = R.construye()
    ok("1a · las entradas de suficiencia de S1c y S1e del árbol del alias (REGENERADAS desde el código) tienen las huellas "
       "fijadas en construye.py", Path(K_.SUFICIENCIA_S1E[0]) == suf_e and Path(K_.SUFICIENCIA_S1C[0]) == suf_c
       and sha(suf_e) == K_.SUFICIENCIA_S1E[1] and sha(suf_c) == K_.SUFICIENCIA_S1C[1],
       "%s… · %s…" % (sha(suf_e)[:12], sha(suf_c)[:12]))
    (W / "datos").mkdir(exist_ok=True)
    rc, o, e = orden("1b_conflicto_S1", [ER.PY_RT, "-I", "-B", T / "comun" / "conflicto.py", ER.EVENTOS_S1], env_sin())
    fconf = W / "datos" / "conflicto_S1.json"
    hconf = CC.escribe_canonico(fconf, json.loads(o))
    ok("1b · el conflicto de S1 (comun/conflicto.py sobre eventos_S1.jsonl) sale con la huella del de la ronda 3 "
       "(8a835423…, comparada sólo por sha256) y es el de tandas/real/entradas_S1/ del árbol del alias",
       hconf == "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9"
       and sha(T / "tandas" / "real" / "entradas_S1" / "conflicto_S1.json") == hconf, hconf)
    args =["--suficiencia", str(suf_e), "--sha-suficiencia", K_.SUFICIENCIA_S1E[1], "--conflicto", str(fconf),
            "--sha-conflicto", hconf]
    env_t = env_sin(MANTLE_ENSAYO=E_T)
    rc, o, e = orden("1c_prepara_S1e", [PY_SIS, "-I", "-B", TPY, "prepara", "S1e"] + args, env_t)
    prep = ultimo_json(o) or {}
    ok("1c · prepara S1e (rc 0): mensaje montado en el ensayo (%s), con reserva del peor caso" % prep.get("preparada"),
       rc == 0 and str(E_T) in str(prep.get("preparada")), json.dumps({k: prep.get(k) for k in (
           "mensaje_sha", "tokens_estimados", "reserva_por_llamada_usd", "con_bedrock_reserva", "complemento_usd",
           "peor_caso_usd")}, ensure_ascii=False) if rc == 0 else (e or o)[-500:])
    sha_kimi_s1e = "aa2611abd15a5f5fde7a3664bf4a1fe64806c7f2461c9032ea695a55af8db428"
    ok("1d · el mensaje de S1e es BYTE A BYTE el que se mandó a Kimi el 7-dic (mensaje_sha %s…, fila 22 de gasto.jsonl): las "
       "plantillas y las entradas no cambian con el modelo" % sha_kimi_s1e[:12], prep.get("mensaje_sha") == sha_kimi_s1e,
       "el de hoy: %s" % prep.get("mensaje_sha"))
    rc, o, e = orden("1e_autoriza_S1e", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_t, entrada=ER.PALABRAS)
    ok("1e · autoriza S1e E0 (palabras de ENSAYO, no un sí de Adrián): clave mantle·%s·C3S1e·E0" % ALIAS,
       rc == 0 and ("mantle·%s·C3S1e·E0" % ALIAS) in o, (o + e).strip()[-300:])
    e22 = ER.salida_s1("buena", n=22, region=True)
    ev = lambda c: {"accion": "evaluar", "candidato": c}                     # noqa: E731
    fin_ = lambda x: ER.contenido({"accion": "final", "respuesta": x})     # noqa: E731
    srv_t.encola([ER.contenido(ev(e22)), fin_(e22)] + [fin_(e22)] * 4)
    n0 = len(srv_t.peticiones())
    aut = E_T / "tandas" / "real" / "S1e" / "AUTORIZACION_E0.txt"
    rc, o, e = orden("1f_llama_S1e", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E0", "--mensaje-sha", prep.get("mensaje_sha"),
                                      "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion", aut],
                     env_t, tope=1800)
    res = ultimo_json(o) or {}
    pet = srv_t.peticiones()[n0:]
    cuerpos = [p.get("cuerpo") or {} for p in pet]
    ok("1f · llama S1e E0 (rc 0): 6 peticiones al servidor falso y la tanda queda CONGELADA",
       rc == 0 and res.get("estado") == "CONGELADA" and len(pet) == 6,
       json.dumps({k: res.get(k) for k in ("estado", "k_de_n", "validas", "codigos", "usada")}, ensure_ascii=False)
       if res else (e or o)[-600:])
    ok("1g · cada petición lleva model = %s y el cuerpo %s y nada más; la clave en la cabecera" % (R.MODELO, TXT_CUERPO),
       cuerpos and all({k: c.get(k) for k in CUERPO} == CUERPO and set(c) == set(CUERPO) | {"messages"} for c in cuerpos)
       and all(p.get("authorization_bearer") for p in pet), sorted({c.get("model") for c in cuerpos}))
    cg = E_T / "tandas" / "congeladas"
    mc = metadatos(cg)
    ok("1h · lo congelado está en la carpeta del ensayo (tandas/congeladas: CONGELADA_S1.json, liberacion_v2.json, "
       "calibracion_S1.json, salida_S1.json)", {"CONGELADA_S1.json", "liberacion_v2.json", "calibracion_S1.json",
                                                "salida_S1.json"} <= set(mc), sorted(mc))
    filas = ER.libro(E_T)
    ok("1i · el libro de PRUEBA (con_bedrock_copia/gasto.jsonl del ensayo) reserva el peor caso (45 llamadas) con el alias y el "
       "modelo en el motivo, y «ENSAYO EN SECO»",
       filas and filas[0]["llamadas"] == 45 and ("Mantle · %s (%s) · C3 S1e" % (ALIAS, R.MODELO)) in filas[0]["motivo"]
       and "ENSAYO EN SECO" in filas[0]["motivo"],
       json.dumps([[f["llamadas"], f["reserva_usd"], f["motivo"][:60]] for f in filas], ensure_ascii=False))
    v2 = e22["liberacion"]
    ok("1j · la v2 congelada del ensayo es la sintética (huella)", sha(cg / "liberacion_v2.json") == CC.huella(v2))

    # -------------------------------------------------------------- 2 · S3 E0
    di("\n== 2 · TANDA S3 E0 (calibración del G1 simulado) sobre la v2 sintética congelada ==")
    rc, o, e = orden("2a_prepara_S3", [PY_SIS, "-I", "-B", TPY, "prepara", "S3", "--liberacion", cg / "liberacion_v2.json",
                                       "--sha-liberacion", sha(cg / "liberacion_v2.json")], env_t)
    prep3 = ultimo_json(o) or {}
    ok("2a · prepara S3 (rc 0): la rejilla de objetivos carga con la procedencia del despliegue del alias (su acta)",
       rc == 0 and str(E_T) in str(prep3.get("preparada")),
       json.dumps({k: prep3.get(k) for k in ("mensaje_sha", "tokens_estimados", "reserva_por_llamada_usd",
                                             "con_bedrock_reserva", "complemento_usd", "peor_caso_usd")}, ensure_ascii=False)
       if rc == 0 else (e or o)[-500:])
    rc, o, e = orden("2b_autoriza_S3", [PY_SIS, "-I", "-B", TPY, "autoriza", "S3", "E0"], env_t, entrada=ER.PALABRAS)
    ok("2b · autoriza S3 E0: clave mantle·%s·C3S3·E0" % ALIAS, rc == 0 and ("mantle·%s·C3S3·E0" % ALIAS) in o,
       (o + e).strip()[-300:])
    # la forma que dieron DeepSeek V3.2 y Qwen3 235B en las sondas de disponibilidad del 28-nov (config, «forma_del_texto»: «el
    # JSON solo»): sin bloque cercado y sin reasoning_content (en S1e y en el relevo, la de Kimi: cercado y con razonamiento)
    srv_t.encola([{"content": json.dumps(ER.salida_s3(v2), ensure_ascii=False)} for _ in range(5)])
    n0, f0 = len(srv_t.peticiones()), len(ER.libro(E_T))
    rc, o, e = orden("2c_llama_S3", [PY_SIS, "-I", "-B", TPY, "llama", "S3", "E0", "--mensaje-sha", prep3.get("mensaje_sha"),
                                     "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                     E_T / "tandas" / "real" / "S3" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res3 = ultimo_json(o) or {}
    pet3 = [p.get("cuerpo") or {} for p in srv_t.peticiones()[n0:]]
    ok("2c · llama S3 E0 (rc 0): 5 peticiones de %s con el cuerpo %s; las 5 respuestas con el JSON SOLO (sin cercar) y SIN "
       "reasoning_content valen y la tanda queda CONGELADA" % (R.MODELO, TXT_CUERPO),
       rc == 0 and res3.get("estado") == "CONGELADA" and len(pet3) == 5 and all(
           {k: c.get(k) for k in CUERPO} == CUERPO and set(c) == set(CUERPO) | {"messages"} for c in pet3),
       json.dumps({k: res3.get(k) for k in ("estado", "k_de_n", "validas", "codigos")}, ensure_ascii=False)
       if res3 else (e or o)[-600:])
    mc = metadatos(cg)
    f3 = ER.libro(E_T)[f0:]
    ok("2d · CONGELADA_S3.json y calibracion_S3.json en tandas/congeladas del ensayo; el libro de PRUEBA, 5 llamadas a nombre "
       "del alias", {"CONGELADA_S3.json", "calibracion_S3.json"} <= set(mc) and f3 and f3[0]["llamadas"] == 5
       and ("Mantle · %s (%s) · C3 S3" % (ALIAS, R.MODELO)) in f3[0]["motivo"],
       json.dumps([[f["llamadas"], f["reserva_usd"]] for f in f3]))
finally:
    srv_t.para()
    di("   servidor falso de las tandas (pid %d) parado por su PID" % srv_t.p.pid)

# ------------------------------------------------------------------ 3 · el relevo, local, con el bucle del gemelo en seco
di("\n== 3 · EL RELEVO EN MODO LOCAL con el bucle del gemelo en seco (despliegue del alias) y repite.py ==")
D_, acta_sha, como = ER.despliegue_para_el_ensayo(W)
ok("3a · el despliegue del gemelo es el del árbol del alias con SU acta (sin copia)", Path(D_) == T / "runtime" / "despliegue_r3",
   "%s · acta %s…" % (como, acta_sha[:12]))
datos = ER.datos_relevo(W)
Rdir, S = W / "relevo_local", W / "salidas_local"
Rdir.mkdir()
srv_r = ER.Servidor(W / "servidor_relevo", P_R, relevo=Rdir)
PIDS.append(("servidor_relevo", srv_r.p.pid))
cond = W / "datos" / "condiciones_seco.json"
cond.write_text(json.dumps({"fase": "ronda 3 · ENSAYO EN SECO del relevo (otros LLM): condiciones SINTÉTICAS (poses de prueba)",
                            "condiciones": [dict(id=i, d=d, l=l, th=t, orden=o_) for i, d, l, t, o_ in ER.CONDS]}, indent=1))
RPY = T / "relevo" / "relevo_mac.py"
env_r = env_sin(MANTLE_ENSAYO=E_R)
try:
    _, _, fv, hv, fk, hk = datos
    rc, o, e = orden("3b_autoriza_relevo", [PY_SIS, "-I", "-B", RPY, "autoriza", "--llamadas", 200, "--horas", 1, "--config",
                                            R.CONFIG_PLENO[0], "--liberacion", fv, "--sha-liberacion", hv, "--calibracion",
                                            fk, "--sha-calibracion", hk], env_r, entrada=ER.PALABRAS)
    aut = Path(o.split("escrita: ", 1)[1].split(" · ", 1)[0]) if rc == 0 and "escrita: " in o else None
    ok("3b · autoriza el relevo (200 llamadas · 1 h, palabras de ENSAYO): clave mantle·%s·relevo·R3" % ALIAS,
       rc == 0 and aut is not None and ("mantle·%s·relevo·R3" % ALIAS) in o, (o + e).strip()[-300:])
    lcmd = [PY_SIS, "-I", "-B", str(RPY), "lanza", "--local", str(Rdir), "--autorizacion", str(aut), "--config",
            str(R.CONFIG_PLENO[0]), "--sha-config", R.CONFIG_PLENO[1], "--liberacion", str(fv), "--sha-liberacion", hv,
            "--calibracion", str(fk), "--sha-calibracion", hk]
    t_l = time.time()
    p = ER.lanza_relevo(E_R, ["--local", Rdir], aut, datos, log=W / "logs" / "relevo_local.log")
    PIDS.append(("relevo_mac_local", p.pid))
    corr = ER.espera_arranque(E_R, p)
    ok("3c · el relevo arranca dentro de la copia de con_bedrock.sh (registro «arranque») en el ensayo", corr is not None,
       str(corr))
    t0 = time.time()
    rc, o, e = orden("3d_bucle_gemelo_seco", [ER.PY_RT, "-I", "-B", Path(D_) / "fase13c_g1sim.py", "--conjunto", "ronda3",
                                             "--acta-sha", acta_sha, "--seco", "--relevo", Rdir, "--salidas", S,
                                             "--condiciones", cond, "--liberacion", fv, "--calibracion", fk,
                                             "--tope-relevo-s", "120"], env_sin("EXP2_LANZADOR_ENSAYO"), tope=1500)
    ok("3d · el bucle del gemelo en seco termina (rc 0, «FIN») en %.0f s" % (time.time() - t0), rc == 0 and "FIN " in o,
       "rc %d · %s" % (rc, (e.strip().splitlines() or o.strip().splitlines() or ["?"])[-1][:300]))
    (E_R / "relevo" / "real" / "PARAR").write_text("fin del ensayo\n")
    rc_r = ER.espera(p, 60)
    apunta_popen("3e_relevo_lanza_local", lcmd, env_r, rc_r, time.time() - t_l, W / "logs" / "relevo_local.log")
    reg = ER.jsonl(corr / "registro.jsonl") if corr else []
    arr = next((x for x in reg if x.get("evento") == "arranque"), {})
    par = next((x for x in reg if x.get("evento") == "parada"), {})
    llam = [x for x in reg if x.get("evento") == "llamada"]
    ok("3e · el relevo se para con el fichero de parada del Mac (rc 0)", rc_r == 0 and "fichero de parada" in par.get("motivo", ""),
       par.get("motivo", ""))
    pets = sorted(n for n in os.listdir(Rdir) if n.startswith("peticion_"))
    resps = sorted(n for n in os.listdir(Rdir) if n.startswith("respuesta_"))
    q = srv_r.peticiones()
    ok("3f · una petición del bucle → una llamada al servidor falso → una respuesta en la carpeta del relevo (%d)" % len(pets),
       len(pets) == len(resps) == len(q) == len(llam) > 0, "%d peticiones · %d respuestas · %d al servidor · %d llamadas" % (
           len(pets), len(resps), len(q), len(llam)))
    ok("3g · el cuerpo de cada llamada del relevo es el %s de %s y nada más" % (TXT_CUERPO, R.MODELO),
       q and all({k: x["cuerpo"].get(k) for k in CUERPO} == CUERPO and set(x["cuerpo"]) == set(CUERPO) | {"messages"} for x in q),
       sorted({x["cuerpo"].get("model") for x in q}))
    filas = ER.libro(E_R)
    nuevas = [f for f in filas if "RELEVO de la ronda 3 · llamada" in f["motivo"]]
    ok("3h · el libro de PRUEBA: anticipo de 1 llamada (1 h) y una fila por llamada no cubierta, a nombre del alias",
       filas and filas[0]["llamadas"] == 1 and ALIAS in filas[0]["motivo"] and R.MODELO in filas[0]["motivo"],
       "anticipo %s $ · filas nuevas %d · por llamada %s" % (filas[0]["reserva_usd"] if filas else None, len(nuevas),
                                                            sorted({x["reserva"]["usd"] for x in llam})))
    cab = sorted(S.glob("cabecera_*.json"))
    rc, o, e = orden("3i_repite", [ER.PY_RT, "-I", "-B", T / "runtime" / "repite.py", "--ensayos", S / "ensayos.jsonl",
                                   "--liberacion", fv, "--calibracion", fk, "--comun", Path(D_) / "comun", "--relevo", Rdir,
                                   "--cabecera", cab[-1] if cab else "", "--despliegue", D_], env_sin("EXP2_LANZADOR_ENSAYO"))
    ok("3i · runtime/repite.py del árbol sobre el registro, la carpeta del relevo y la cabecera: 0 diferencias",
       rc == 0 and "0 diferencias" in o, ([l for l in o.splitlines() if "diferencias" in l] or [(e or o)[-300:]])[-1][:300])
finally:
    srv_r.para()
    di("   servidor falso del relevo (pid %d) parado por su PID" % srv_r.p.pid)

# ------------------------------------------------------------------ 3' · el modo ssh con un ssh FALSO: la carpeta remota por defecto
di("\n== 3' · EL MODO SSH CON UN ssh FALSO (guion local; nunca gpuedge): la carpeta remota por defecto ==")
casa = W / "casa_falsa_de_gpuedge"
Rrem = casa / ("exp2_g1_r3_%s" % ALIAS) / "relevo"
Rrem.mkdir(parents=True)
falso = W / "ssh_falso"
falso.write_text(ER.SSH_FALSO)
os.chmod(falso, 0o755)
reg_ssh = W / "ssh_falso.jsonl"
srv_s = ER.Servidor(W / "servidor_ssh", P_S)
PIDS.append(("servidor_ssh", srv_s.p.pid))
try:
    rc, o, e = orden("3j_autoriza_relevo_ssh", [PY_SIS, "-I", "-B", RPY, "autoriza", "--llamadas", 50, "--horas", 1, "--config",
                                                R.CONFIG_PLENO[0], "--liberacion", fv, "--sha-liberacion", hv, "--calibracion",
                                                fk, "--sha-calibracion", hk], env_sin(MANTLE_ENSAYO=E_S), entrada=ER.PALABRAS)
    aut_s = Path(o.split("escrita: ", 1)[1].split(" · ", 1)[0]) if rc == 0 and "escrita: " in o else None
    ER.escribe_peticion(Rrem, ER.pet_c2("s_p1"))
    ER.escribe_peticion(Rrem, ER.pet_c3("s_p2", datos))
    srv_s.encola([ER.contenido(ER.C2_CROSS), ER.contenido(ER.C3_CROSS)])
    extra = {"RELEVO_SSH_BIN": falso, "SSH_FALSO_CASA": casa, "SSH_FALSO_REGISTRO": reg_ssh}
    scmd = [PY_SIS, "-I", "-B", str(RPY), "lanza", "--ssh", "--autorizacion", str(aut_s), "..."]
    t_s = time.time()
    ps = ER.lanza_relevo(E_S, ["--ssh"], aut_s, datos, extra_env=extra, log=W / "logs" / "relevo_ssh.log")
    PIDS.append(("relevo_mac_ssh", ps.pid))
    r1, r2 = ER.espera_respuesta(Rrem, "s_p1", 40), ER.espera_respuesta(Rrem, "s_p2", 40)
    (Rrem / "PARAR_RELEVO").write_text("para\n")
    rc_s = ER.espera(ps, 40)
    apunta_popen("3k_relevo_lanza_ssh_falso", scmd, ER.entorno(E_S, **extra), rc_s, time.time() - t_s,
                 W / "logs" / "relevo_ssh.log")
    ssh = ER.jsonl(reg_ssh)
    ordenes = [x["orden"] for x in ssh if not x["control"]]
    ok("3k · sin --remoto, todas las órdenes por ssh van a gpuedge y a ~/exp2_g1_r3_%s/relevo (no a la de Kimi), sin "
       "variables AWS_*; las dos respuestas llegan y el relevo para con PARAR_RELEVO (rc 0)" % ALIAS,
       rc == 0 and rc_s == 0 and r1 is not None and r2 is not None and ssh and all(x["host"] == "gpuedge" for x in ssh)
       and ordenes and all(("exp2_g1_r3_%s/relevo" % ALIAS) in o_ for o_ in ordenes)
       and not any("exp2_g1_ronda3_prueba" in o_ for o_ in ordenes) and all(not x["entorno_aws"] for x in ssh),
       "%d órdenes · hosts %s · la primera: %s" % (len(ssh), sorted({x["host"] for x in ssh}),
                                                    (ordenes[0] if ordenes else "")[:140]))
finally:
    srv_s.para()
    di("   servidor falso del modo ssh (pid %d) parado por su PID" % srv_s.p.pid)

# ------------------------------------------------------------------ 4 · la forma «JSON solo, sin razonamiento» en S1e y en el relevo
# En 1 y 3 el servidor falso contesta con la forma de Kimi (bloque cercado ```json y reasoning_content sintético); en 2 (S3) ya
# con la de DeepSeek/Qwen en las sondas del 28-nov. Aquí S1e y el relevo con esa misma forma, en escenarios aparte.
di("\n== 4 · LA FORMA DE DEEPSEEK/QWEN DEL 28-NOV (JSON solo, sin reasoning_content) EN S1e Y EN EL RELEVO ==")
solo = lambda obj: {"content": json.dumps(obj, ensure_ascii=False)}         # noqa: E731
srv_f = ER.Servidor(W / "servidor_forma", P_F)
PIDS.append(("servidor_forma", srv_f.p.pid))
try:
    env_f = env_sin(MANTLE_ENSAYO=E_F)
    rc, o, e = orden("4a_prepara_S1e_forma", [PY_SIS, "-I", "-B", TPY, "prepara", "S1e"] + args, env_f)
    prepf = ultimo_json(o) or {}
    rc2, o2, e2 = orden("4b_autoriza_S1e_forma", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_f, entrada=ER.PALABRAS)
    srv_f.encola([solo(ev(e22)), solo({"accion": "final", "respuesta": e22})] + [solo({"accion": "final", "respuesta": e22})] * 4)
    rc3, o3, e3 = orden("4c_llama_S1e_forma", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E0", "--mensaje-sha",
                                              prepf.get("mensaje_sha"), "--config", R.CONFIG_PLENO[0], "--sha-config",
                                              R.CONFIG_PLENO[1], "--autorizacion",
                                              E_F / "tandas" / "real" / "S1e" / "AUTORIZACION_E0.txt"], env_f, tope=1800)
    resf = ultimo_json(o3) or {}
    petf = srv_f.peticiones()
    ok("4a · S1e E0 con las 6 respuestas en JSON SOLO y SIN reasoning_content: prepara, autoriza y llama (rc 0, 0, 0), 6 "
       "peticiones de %s con el cuerpo %s y la tanda queda CONGELADA con la misma v2 sintética" % (R.MODELO, TXT_CUERPO),
       rc == rc2 == rc3 == 0 and prepf.get("mensaje_sha") == prep.get("mensaje_sha") and resf.get("estado") == "CONGELADA"
       and len(petf) == 6 and all({k: (p.get("cuerpo") or {}).get(k) for k in CUERPO} == CUERPO
                                   and set(p.get("cuerpo") or {}) == set(CUERPO) | {"messages"} for p in petf)
       and sha(E_F / "tandas" / "congeladas" / "liberacion_v2.json") == CC.huella(v2),
       json.dumps({k: resf.get(k) for k in ("estado", "k_de_n", "validas", "codigos", "usada")}, ensure_ascii=False)
       if resf else "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
finally:
    srv_f.para()
    di("   servidor falso de la forma en S1e (pid %d) parado por su PID" % srv_f.p.pid)

casa_f = W / "casa_falsa_de_gpuedge_forma"
Rrem_f = casa_f / ("exp2_g1_r3_%s" % ALIAS) / "relevo"
Rrem_f.mkdir(parents=True)
reg_ssh_f = W / "ssh_falso_forma.jsonl"
srv_sf = ER.Servidor(W / "servidor_ssh_forma", P_SF)
PIDS.append(("servidor_ssh_forma", srv_sf.p.pid))
try:
    rc, o, e = orden("4d_autoriza_relevo_ssh_forma", [PY_SIS, "-I", "-B", RPY, "autoriza", "--llamadas", 50, "--horas", 1,
                                                      "--config", R.CONFIG_PLENO[0], "--liberacion", fv, "--sha-liberacion", hv,
                                                      "--calibracion", fk, "--sha-calibracion", hk], env_sin(MANTLE_ENSAYO=E_SF),
                     entrada=ER.PALABRAS)
    aut_f = Path(o.split("escrita: ", 1)[1].split(" · ", 1)[0]) if rc == 0 and "escrita: " in o else None
    ER.escribe_peticion(Rrem_f, ER.pet_c2("f_p1"))
    ER.escribe_peticion(Rrem_f, ER.pet_c3("f_p2", datos))
    srv_sf.encola([solo(ER.C2_CROSS), solo(ER.C3_CROSS)])
    extra_f = {"RELEVO_SSH_BIN": falso, "SSH_FALSO_CASA": casa_f, "SSH_FALSO_REGISTRO": reg_ssh_f}
    t_s = time.time()
    psf = ER.lanza_relevo(E_SF, ["--ssh"], aut_f, datos, extra_env=extra_f, log=W / "logs" / "relevo_ssh_forma.log")
    PIDS.append(("relevo_mac_ssh_forma", psf.pid))
    f1, f2 = ER.espera_respuesta(Rrem_f, "f_p1", 40), ER.espera_respuesta(Rrem_f, "f_p2", 40)
    (Rrem_f / "PARAR_RELEVO").write_text("para\n")
    rc_sf = ER.espera(psf, 40)
    apunta_popen("4e_relevo_lanza_ssh_forma", [PY_SIS, "-I", "-B", str(RPY), "lanza", "--ssh", "--autorizacion", str(aut_f),
                                               "..."], ER.entorno(E_SF, **extra_f), rc_sf, time.time() - t_s,
                 W / "logs" / "relevo_ssh_forma.log")

    def resumen(r):            # sólo campos de control de una respuesta SINTÉTICA del relevo (la decisión es la de prueba)
        if not r:
            return None
        ll = r.get("llamada") or {}
        return {"error": r.get("error"), "llamada_estado": ll.get("estado"), "modelo": ll.get("modelo"),
                "accion_o_rol": (r.get("decision") or {}).get("accion") or (r.get("decision") or {}).get("rol")}
    base = [resumen(r1), resumen(r2)]
    forma = [resumen(f1), resumen(f2)]
    ok("4b · el relevo (modo ssh falso) con las 2 respuestas en JSON SOLO y SIN reasoning_content: las dos se publican sin "
       "error, con estado OK, modelo devuelto = %s y la decisión de prueba (Cross / crossing), igual que con la forma de Kimi "
       "en 3k; para con PARAR_RELEVO (rc 0)" % R.MODELO,
       rc == 0 and rc_sf == 0 and forma == base and all(x and x["error"] is None and x["llamada_estado"] == "OK"
                                                         and x["modelo"] == R.MODELO for x in forma)
       and [x["accion_o_rol"] for x in forma] == ["Cross", "crossing"],
       json.dumps({"forma_de_kimi_3k": base, "json_solo_4b": forma}, ensure_ascii=False))
finally:
    srv_sf.para()
    di("   servidor falso de la forma en el relevo (pid %d) parado por su PID" % srv_sf.p.pid)

# ------------------------------------------------------------------ cierre
LIBRO_REAL_DESPUES = {n: sha(CB_REAL / n) for n in ("tope.json", "con_bedrock.sh")}
# 14-dic: mientras puede correr una tanda REAL de otro alias, el libro real puede crecer por ella; lo que se exige es que ninguna
# fila nueva sea de este ensayo (ni «ENSAYO» ni este alias en el motivo) y que el tope y con_bedrock.sh no cambien.
_filas = (CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines()[CB_REAL_FILAS_ANTES:]
_mias = [l for l in _filas if "ENSAYO" in l or ALIAS in l or "ensayo_seco" in l]
ok("Z · el tope y con_bedrock.sh REALES tienen el mismo sha256 que al empezar este ensayo, y ninguna fila nueva del libro real "
   "es de este ensayo ni de %s (filas nuevas de otros: %d)" % (ALIAS, len(_filas) - len(_mias)),
   LIBRO_REAL_ANTES == LIBRO_REAL_DESPUES and not _mias, json.dumps({k: v[:12] for k, v in LIBRO_REAL_DESPUES.items()}))
vivos = []
for nombre, pid in PIDS:
    try:
        os.kill(pid, 0)
        vivos.append((nombre, pid))
    except OSError:
        pass
ok("Z · no queda vivo ningún proceso de los que lanzó este ensayo (%s)" % ", ".join("%s %d" % x for x in PIDS), not vivos, vivos)
pasan = sum(1 for _, c in RES if c)
di("\nRESUMEN %s: %d de %d comprobaciones pasan · %d órdenes apuntadas en %s" % (ALIAS, pasan, len(RES), len(ORDENES),
                                                                                W / "ORDENES.jsonl"))
sys.exit(0 if pasan == len(RES) else 1)
