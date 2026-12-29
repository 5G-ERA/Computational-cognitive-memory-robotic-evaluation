#!/usr/bin/env python3
"""Ensayo EN SECO de la tanda S1g (la repetición de S1e con el mensaje de la A15 §3) · exp2-otros-llm · 14-dic.

Por alias, contra el servidor falso de la ronda 3 (127.0.0.1) y la COPIA de con_bedrock.sh sin Llavero (su tope y su libro de
PRUEBA), sin red, sin Bedrock, sin ssh:
  0  EN REAL Y SÓLO LEYENDO (sin MANTLE_ENSAYO; no se toma el cerrojo, no se reserva, no se escribe en el árbol): S1g en
     TANDAS y en qué difiere de S1e, sus anclas (preregistro, dominio, A1–A15), su carpeta y su clave, lo que dice hoy A4 §5
     de S1e (S1g sin preparar en real), el «estado» de real/S1e/resultado_E0.json (sólo ese campo), el mensaje de S1g montado
     con las entradas del árbol (su mensaje_sha, la regla de la A15, el escáner) y su reserva con los precios del tope.json
     REAL (sólo lectura).
  1  el primer intento, en el ensayo: S1e E0 con 5 respuestas sintéticas que no pasan → PENDIENTE_E1; su E1 se niega (A15 §2).
  2  prepara S1g: el mensaje es aplica_a15 del de S1e preparado, dice la A15, mensaje_sha el del paso 0.
  3  las negativas de S1e tras preparar S1g (A4 §5): autoriza E0 y E1, revalida y llama E1 se niegan, sin reservar.
  4  autoriza y llama S1g E0 (un episodio que evalúa y da su final, cuatro con la final directa; el JSON solo, sin
     reasoning_content, la forma de DeepSeek/Qwen) → CONGELADA en tandas/congeladas (CONGELADA_S1.json con «tanda»: S1g);
     la herramienta contesta con los campos y los mínimos de la A15 (16 y 1); su E1 ya no se autoriza.
  5  S3 sobre lo congelado por S1g: prepara (--liberacion tandas/congeladas/liberacion_v2.json), autoriza, llama → CONGELADA_S3.
  6  en otro escenario, S1g E0 sin ninguna que pase → PENDIENTE_E1, y autoriza S1g E1 (la regla de la ronda; no se llama).
Las salidas del «modelo» son SINTÉTICAS (pruebas/relevo/ensayo_relevo.py). Sólo se imprimen estados, recuentos, huellas,
campos de control y nuestros textos; nada del modelo real.

    PY_RT -I -B ensayo_s1g.py ALIAS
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
SHA_S1E_E0 = "aa2611abd15a5f5fde7a3664bf4a1fe64806c7f2461c9032ea695a55af8db428"
SELLO = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
W = N / ALIAS / ("ensayo_s1g_" + SELLO)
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


def huellas_real_s1e():
    out = {}
    for a in ("deepseek-v3.2", "qwen3-235b"):
        r = N / a / "maquinaria" / "tandas" / "real" / "S1e"
        for d, sub, fs in os.walk(r):
            sub.sort()
            for n in sorted(fs):
                p = Path(d) / n
                st = p.stat()
                out[str(p)] = [sha(p), st.st_size, st.st_mtime_ns, oct(st.st_mode & 0o777)]
    return out


# ------------------------------------------------------------------ montaje (como ensayo_alias.py)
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
CB_REAL_FILAS_ANTES = len((CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines())
LIBRO_REAL_ANTES = {n: sha(CB_REAL / n) for n in ("tope.json", "con_bedrock.sh")}
REAL_S1E_1206 = json.loads((N / "huellas_realS1e_ANTES_S1g.json").read_text(encoding="utf-8"))
REAL_S1G_ANTES = {a: (N / a / "maquinaria" / "tandas" / "real" / "S1g").exists() for a in ("deepseek-v3.2", "qwen3-235b")}
TPY = T / "tandas" / "lanza_tanda_c3.py"
LT = R.carga_modulo("lanza_tanda_ensayo_s1g", TPY)
K_ = R.construye()
PIDS = []

di("ENSAYO EN SECO DE S1g · %s · %s · variante %s · %s" % (ALIAS, R.MODELO, VAR,
                                                           datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")))
di("   árbol %s · carpeta del ensayo %s" % (T, W))


def env_sin(*quitar, **poner):
    e = {k: v for k, v in os.environ.items() if k not in ER.QUITAR and k not in quitar}
    e.update({k: str(v) for k, v in poner.items()})
    return e


# el conflicto de S1, recalculado (como ensayo_alias.py; su huella, la de la ronda)
(W / "datos").mkdir()
rc, o, e = orden("00_conflicto_S1", [ER.PY_RT, "-I", "-B", T / "comun" / "conflicto.py", ER.EVENTOS_S1], env_sin())
fconf = W / "datos" / "conflicto_S1.json"
hconf = CC.escribe_canonico(fconf, json.loads(o))
suf_e = Path(K_.SUFICIENCIA_S1E[0])
ARGS = ["--suficiencia", str(suf_e), "--sha-suficiencia", K_.SUFICIENCIA_S1E[1], "--conflicto", str(fconf), "--sha-conflicto", hconf]
ok("00 · las entradas de S1e del árbol (la suficiencia, por su huella fijada; el conflicto, recalculado: 8a835423…)",
   rc == 0 and sha(suf_e) == K_.SUFICIENCIA_S1E[1]
   and hconf == "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9", hconf)

# ------------------------------------------------------------------ 0 · en REAL, sólo leyendo
di("\n== 0 · EN REAL, SÓLO LEYENDO (sin MANTLE_ENSAYO; sin cerrojo, sin reserva, sin escribir en el árbol) ==")
PRE = "import sys; sys.dont_write_bytecode=True; sys.path.insert(0, %r); import mantle_r3 as R; " % str(T / "relevo")
codigo_real = PRE + """import json
LT = R.carga_modulo("lanza_tanda_real_s1g", %r)
K = R.construye()
suf, hs = K.lee_json_fijado(str(K.SUFICIENCIA_S1E[0]), K.SUFICIENCIA_S1E[1], "suficiencia de S1e")
conf, hc = K.lee_json_fijado(%r, %r, "conflicto")
me = K.mensaje_c3_s1e(suf, conf, hs, hc)
mg = K.mensaje_c3_s1g(suf, conf, hs, hc)
v = R.MC.lee_variantes(R.K)
cb = R.CM.CARPETA_BEDROCK_REAL
def rv(t, m):
    x = LT.reserva(t, cb, m, v["limite_tokens"])
    return {"n": x["n"], "u": x["u"], "comp": x["comp"], "peor_caso_usd": x["peor_caso_usd"], "texto": x["texto"]}
S1g, S1e = LT.TANDAS["S1g"], LT.TANDAS["S1e"]
print(json.dumps({
  "S1g_en_TANDAS": "S1g" in LT.TANDAS,
  "S1g_difiere_de_S1e_en": sorted(k for k in set(S1g) | set(S1e) if S1g.get(k) != S1e.get(k)),
  "orden_clase_S1": [t for t in LT.TANDAS if LT.clase(t) == "S1"],
  "S1g": {"regla_s1": LT.regla_s1("S1g"), "minimo_zona": LT.minimo_zona("S1g"), "minimo_s1": LT.minimo_s1("S1g"),
          "theta": LT.liston_s1("S1g"), "lector_a11": LT.lector_a11("S1g"), "herramienta": LT.con_herramienta("S1g"),
          "una_congelada": LT.una_congelada("S1g"), "todas": LT.todas("S1g"), "primera": S1g.get("primera"),
          "turnos": LT.TURNOS, "max_eval": LT.MAX_EVAL, "N": LT.N},
  "preregistro": R.comprueba_preregistro(None), "dominio": R.comprueba_dominio(None),
  "ancla_enmiendas_S1g": LT.ancla_enmiendas("S1g", None), "ancla_enmiendas_S1e": LT.ancla_enmiendas("S1e", None),
  "cerrada_a23_S1g": [LT.cerrada_a23(None, "S1g", p) for p in ("E0", "E1")],
  "carpeta_S1g": str(LT.carpeta(None, "S1g")), "S1g_preparada_en_real": (LT.carpeta(None, "S1g") / "preparacion").exists(),
  "intento_posterior_S1e_hoy": LT.intento_posterior(None, "S1e"),
  "intento_posterior_S1g_hoy": LT.intento_posterior(None, "S1g"),
  "estado_S1e_E0": (LT.lee_resultado(None, "S1e", "E0") or {}).get("estado"),
  "clave_S1g": [LT.clave("S1g", "E0"), LT.clave("S1g", "E1")],
  "congeladas": str(LT.congeladas(None)), "congeladas_existe": LT.congeladas(None).exists(),
  "mensaje": {"S1e_sha": me["mensaje_sha"], "S1g_sha": mg["mensaje_sha"], "dice_a15": [K.mensaje_dice_a15(me), K.mensaje_dice_a15(mg)],
              "tokens": [me["procedencia"]["tokens_estimados"]["total"], mg["procedencia"]["tokens_estimados"]["total"]],
              "escaner_S1g": LT.escanea_preparado("S1g", {}, mg), "e1_sin_a15_S1g_E0": LT.e1_sin_a15(None, "S1g", "E0", mg),
              "e1_sin_a15_S1g_con_el_mensaje_de_S1e": LT.e1_sin_a15(None, "S1g", "E0", me)},
  "reserva_real": {"S1g": rv("S1g", mg), "S1e": rv("S1e", me), "limite_tokens": v["limite_tokens"], "carpeta": str(cb)},
  "variante": LT.VARIANTE}, ensure_ascii=False, indent=1))
""" % (str(TPY), str(fconf), hconf)
rc, o, e = orden("0_real_solo_lectura", [PY_SIS, "-I", "-B", "-c", codigo_real], env_sin("EXP2_LANZADOR_ENSAYO"))
real = json.loads(o) if rc == 0 else {}
(W / "real_solo_lectura.json").write_text(json.dumps(real, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
ok("0a · en REAL, S1g está en TANDAS, detrás de S1f, y sólo difiere de S1e en «que» y en «mensaje_a15»; regla «estabilidad», "
   "zona 16, mínimo 1, sin listón, lector A11, herramienta (5 × 9 turnos, 8 evaluaciones), una congelada, la primera y todas",
   rc == 0 and real["S1g_difiere_de_S1e_en"] == ["mensaje_a15", "que"]
   and real["orden_clase_S1"] == ["S1", "S1b", "S1c", "S1d", "S1e", "S1f", "S1g"]
   and real["S1g"] == {"regla_s1": "estabilidad", "minimo_zona": 16, "minimo_s1": 1, "theta": None, "lector_a11": True,
                       "herramienta": True, "una_congelada": True, "todas": True, "primera": True, "turnos": 9, "max_eval": 8,
                       "N": 5} and real["variante"] == VAR,
   json.dumps({k: real.get(k) for k in ("S1g_difiere_de_S1e_en", "orden_clase_S1", "S1g", "variante")}, ensure_ascii=False)
   if rc == 0 else (e or o)[-600:])
ok("0b · en REAL, las anclas de S1g son las de S1e y se encuentran: preregistro, dominio y A1–A15 (None = pasa); S1g no está "
   "cerrada por la A23",
   rc == 0 and real["preregistro"] is None and real["dominio"] is None and real["ancla_enmiendas_S1g"] is None
   and real["ancla_enmiendas_S1e"] is None and real["cerrada_a23_S1g"] == [None, None],
   json.dumps({k: real.get(k) for k in ("preregistro", "dominio", "ancla_enmiendas_S1g", "cerrada_a23_S1g")}, ensure_ascii=False)
   if rc == 0 else "")
ok("0c · en REAL, S1g iría a tandas/real/S1g del árbol del alias (hoy sin preparar), con la clave mantle·%s·C3S1g·E0/E1, y "
   "congelaría en tandas/congeladas (hoy no existe)" % ALIAS,
   rc == 0 and real["carpeta_S1g"] == str(T / "tandas" / "real" / "S1g") and real["S1g_preparada_en_real"] is False
   and real["clave_S1g"] == ["mantle·%s·C3S1g·E0" % ALIAS, "mantle·%s·C3S1g·E1" % ALIAS]
   and real["congeladas"] == str(T / "tandas" / "congeladas") and real["congeladas_existe"] is False,
   json.dumps({k: real.get(k) for k in ("carpeta_S1g", "S1g_preparada_en_real", "clave_S1g", "congeladas_existe")},
              ensure_ascii=False) if rc == 0 else "")
ok("0d · en REAL, HOY (S1g sin preparar en real) A4 §5 aún no cierra S1e: intento_posterior(S1e) = None; real/S1e/resultado_E0.json "
   "dice «estado» PENDIENTE_E1 (sólo ese campo). S1e se cierra en real cuando se prepare S1g en real",
   rc == 0 and real["intento_posterior_S1e_hoy"] is None and real["intento_posterior_S1g_hoy"] is None
   and real["estado_S1e_E0"] == "PENDIENTE_E1",
   json.dumps({k: real.get(k) for k in ("intento_posterior_S1e_hoy", "estado_S1e_E0")}, ensure_ascii=False) if rc == 0 else "")
SHA_S1G = (real.get("mensaje") or {}).get("S1g_sha")
ok("0e · en REAL, el mensaje de S1g con las entradas del árbol: S1e = aa2611ab… (el de E0), dice la A15 sólo S1g, el escáner lo "
   "pasa y la guarda de la A15 lo deja pasar (con el mensaje de S1e, la guarda lo para)",
   rc == 0 and real["mensaje"]["S1e_sha"] == SHA_S1E_E0 and real["mensaje"]["dice_a15"] == [False, True]
   and real["mensaje"]["escaner_S1g"] is None and real["mensaje"]["e1_sin_a15_S1g_E0"] is None
   and "A15 §3" in str(real["mensaje"]["e1_sin_a15_S1g_con_el_mensaje_de_S1e"]),
   json.dumps(real.get("mensaje"), ensure_ascii=False) if rc == 0 else "")
ok("0f · en REAL, la reserva de S1g con los precios del tope.json real (sólo lectura): 45 llamadas en el peor caso",
   rc == 0 and real["reserva_real"]["S1g"]["n"] == 45,
   json.dumps(real.get("reserva_real"), ensure_ascii=False) if rc == 0 else "")

# ------------------------------------------------------------------ 1 · el primer intento, en el ensayo: S1e E0 sin ninguna
di("\n== 1 · EL PRIMER INTENTO EN EL ENSAYO: S1e E0 con 5 respuestas sintéticas que no pasan (servidor falso 127.0.0.1:%d) ==" % P_T)
solo = lambda obj: {"content": json.dumps(obj, ensure_ascii=False)}           # noqa: E731  la forma de DeepSeek/Qwen
fin_ = lambda x: solo({"accion": "final", "respuesta": x})                     # noqa: E731
ev_ = lambda c: solo({"accion": "evaluar", "candidato": c})                    # noqa: E731
buena = ER.salida_s1("buena", n=22, region=True)               # la región sin fallos: pasa con la A15
mala = ER.salida_s1("buena", n=22, fallos=1, region=True)      # la región con fallos dentro: desacuerdo_s1
env_t = env_sin(MANTLE_ENSAYO=E_T)
srv_t = ER.Servidor(W / "servidor_tandas", P_T)
PIDS.append(("servidor_tandas", srv_t.p.pid))
try:
    rc, o, e = orden("1a_prepara_S1e", [PY_SIS, "-I", "-B", TPY, "prepara", "S1e"] + ARGS, env_t)
    prep_e = ultimo_json(o) or {}
    rc2, o2, e2 = orden("1b_autoriza_S1e_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_t, entrada=ER.PALABRAS)
    srv_t.encola([fin_(mala)] * 5)
    rc3, o3, e3 = orden("1c_llama_S1e_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E0", "--mensaje-sha", prep_e.get("mensaje_sha"),
                                            "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            E_T / "tandas" / "real" / "S1e" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res_e = ultimo_json(o3) or {}
    ok("1a · S1e E0 en el ensayo: prepara (mensaje aa2611ab…), autoriza y llama (rc 0, 0, 0); 5 respuestas que no pasan → "
       "PENDIENTE_E1", rc == rc2 == rc3 == 0 and prep_e.get("mensaje_sha") == SHA_S1E_E0 and res_e.get("estado") == "PENDIENTE_E1",
       json.dumps({k: res_e.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res_e else
       "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
    rc, o, e = orden("1d_autoriza_S1e_E1_antes_de_S1g", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E1"], env_t,
                     entrada=ER.PALABRAS)
    ok("1d · antes de S1g, el E1 de S1e se niega (rc 3: A15 §2, sin revalidar; y su mensaje no dice la A15)",
       rc == 3 and "A15 §2" in (o + e) and not (E_T / "tandas" / "real" / "S1e" / "AUTORIZACION_E1.txt").exists(),
       (e or o).strip()[-300:])
    foto_s1e = metadatos(E_T / "tandas" / "real" / "S1e")
    filas_antes_s1g = len(ER.libro(E_T))

    # -------------------------------------------------------------- 2 · prepara S1g
    di("\n== 2 · PREPARA S1g ==")
    rc, o, e = orden("2a_prepara_S1g", [PY_SIS, "-I", "-B", TPY, "prepara", "S1g"] + ARGS, env_t)
    prep_g = ultimo_json(o) or {}
    dg = E_T / "tandas" / "real" / "S1g" / "preparacion"
    man_g = json.loads((dg / "manifiesto.json").read_text(encoding="utf-8")) if (dg / "manifiesto.json").exists() else {}
    msg_g = json.loads((dg / "mensaje_c3_s1.json").read_text(encoding="utf-8")) if (dg / "mensaje_c3_s1.json").exists() else {}
    msg_e = json.loads((E_T / "tandas" / "real" / "S1e" / "preparacion" / "mensaje_c3_s1.json").read_text(encoding="utf-8"))
    m15 = K_.aplica_a15(msg_e)
    ok("2a · prepara S1g (rc 0) en el ensayo, con --herramienta-s1g puesto por el lanzador; su mensaje_sha es el del paso 0 (%s…)"
       % str(SHA_S1G)[:12], rc == 0 and prep_g.get("mensaje_sha") == SHA_S1G and man_g.get("argumentos_de_construye", [])[-1:]
       == ["--herramienta-s1g"],
       json.dumps({k: prep_g.get(k) for k in ("mensaje_sha", "tokens_estimados", "reserva_por_llamada_usd", "con_bedrock_reserva",
                                             "complemento_usd", "peor_caso_usd")}, ensure_ascii=False) if rc == 0 else (e or o)[-500:])
    ok("2b · el mensaje preparado de S1g es aplica_a15 del de S1e preparado (sistema y usuario iguales), dice la A15, y el de S1e "
       "no; su procedencia dice los mínimos de la A15 (1 y 16)",
       msg_g and (msg_g["sistema"], msg_g["usuario"]) == (m15["sistema"], m15["usuario"])
       and K_.mensaje_dice_a15(msg_g) and not K_.mensaje_dice_a15(msg_e)
       and msg_g["procedencia"].get("minimo_permitidos_s1") == 1 and msg_g["procedencia"].get("minimo_zona_s1") == 16,
       "S1g %s · S1e %s" % (msg_g.get("mensaje_sha"), msg_e.get("mensaje_sha")))

    # -------------------------------------------------------------- 3 · las negativas de S1e (A4 §5)
    di("\n== 3 · S1e TRAS PREPARAR S1g (A4 §5): no se autoriza, no se revalida, no se llama ==")
    rc1, o1, e1 = orden("3a_autoriza_S1e_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E0"], env_t, entrada=ER.PALABRAS)
    rc2, o2, e2 = orden("3b_autoriza_S1e_E1", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1e", "E1"], env_t, entrada=ER.PALABRAS)
    rc3, o3, e3 = orden("3c_revalida_S1e_E0", [PY_SIS, "-I", "-B", TPY, "revalida", "S1e", "E0"], env_t)
    ip = LT.intento_posterior(E_T, "S1e")
    ok("3a · autoriza S1e E0, autoriza S1e E1 y revalida S1e E0 se niegan (rc 3) con «intento posterior preparado (S1g)»; "
       "intento_posterior, la comprobación que hace también «llama» antes de reservar, da ese motivo",
       rc1 == rc2 == rc3 == 3 and all("intento posterior preparado (S1g)" in (x + y) for x, y in ((o1, e1), (o2, e2), (o3, e3)))
       and ip and "(S1g)" in ip, (e1 or o1).strip()[-250:])
    rc, o, e = orden("3d_llama_S1e_E1", [PY_SIS, "-I", "-B", TPY, "llama", "S1e", "E1", "--mensaje-sha", SHA_S1E_E0, "--config",
                                         R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                         E_T / "tandas" / "real" / "S1e" / "AUTORIZACION_E1.txt"], env_t)
    ok("3b · llama S1e E1 se niega antes de reservar (rc 3, «NO se lanza»), sin fila nueva en el libro de prueba ni carpeta E1",
       rc == 3 and "NO se lanza" in (o + e) and len(ER.libro(E_T)) == filas_antes_s1g
       and not (E_T / "tandas" / "real" / "S1e" / "E1").exists(), (e or o).strip()[-300:])
    ok("3c · la carpeta de S1e del ensayo no ha cambiado (ningún fichero nuevo ni distinto) tras preparar S1g y las negativas",
       metadatos(E_T / "tandas" / "real" / "S1e") == foto_s1e, "%d ficheros" % len(foto_s1e))
    ok("3d · la guarda de la A15 de S1g, por código: con el mensaje de S1e, «S1g» no se autoriza ni se llama (E0 y E1)",
       all("A15 §3" in str(LT.e1_sin_a15(E_T, "S1g", p, msg_e)) for p in ("E0", "E1"))
       and LT.e1_sin_a15(E_T, "S1g", "E0", msg_g) is None, str(LT.e1_sin_a15(E_T, "S1g", "E0", msg_e))[:200])

    # -------------------------------------------------------------- 4 · S1g E0 → CONGELADA
    di("\n== 4 · S1g E0: autoriza y llama (respuestas sintéticas en JSON solo, sin reasoning_content) ==")
    rc, o, e = orden("4a_autoriza_S1g_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E0"], env_t, entrada=ER.PALABRAS)
    ok("4a · autoriza S1g E0 (palabras de ENSAYO, no un sí de Adrián): clave mantle·%s·C3S1g·E0" % ALIAS,
       rc == 0 and ("mantle·%s·C3S1g·E0" % ALIAS) in o, (o + e).strip()[-300:])
    srv_t.encola([ev_(buena), fin_(buena)] + [fin_(buena)] * 4)
    n0, f0 = len(srv_t.peticiones()), len(ER.libro(E_T))
    rc, o, e = orden("4b_llama_S1g_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1g", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                         R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                         E_T / "tandas" / "real" / "S1g" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
    res_g = ultimo_json(o) or {}
    pet = srv_t.peticiones()[n0:]
    cuerpos = [p.get("cuerpo") or {} for p in pet]
    ok("4b · llama S1g E0 (rc 0): 6 peticiones al servidor falso y la tanda queda CONGELADA (la primera que pasa)",
       rc == 0 and res_g.get("estado") == "CONGELADA" and len(pet) == 6,
       json.dumps({k: res_g.get(k) for k in ("estado", "k_de_n", "validas", "codigos", "usada")}, ensure_ascii=False)
       if res_g else (e or o)[-600:])
    ok("4c · cada petición lleva model = %s, el cuerpo %s y nada más; el sistema de la primera es el de S1g (b702…: dice "
       "«at least 16 events»)" % (R.MODELO, TXT_CUERPO),
       cuerpos and all({k: c.get(k) for k in CUERPO} == CUERPO and set(c) == set(CUERPO) | {"messages"} for c in cuerpos)
       and cuerpos[0]["messages"][0]["content"] == msg_g["sistema"] and cuerpos[0]["messages"][1]["content"] == msg_g["usuario"],
       sorted({c.get("model") for c in cuerpos}))
    herr = None
    try:
        t2 = cuerpos[1]["messages"][-1]["content"]
        herr = json.loads(t2[t2.index("{"):].split("\n")[0])
    except (IndexError, KeyError, ValueError):
        pass
    ok("4d · la herramienta contesta al «evaluar» con los campos de la A15, en el orden que dice el mensaje, «minimo_zona» 16 y "
       "«minimo_permitidos» 1 (lo mismo que dice el mensaje de S1g)",
       herr is not None and list((herr.get("s1") or {}).keys()) == ["permitidos", "exitos_seguros", "fallos", "fuera", "zona",
                                                                     "fallos_en_zona", "fallos_con_yes_siempre", "minimo_zona",
                                                                     "minimo_permitidos", "pasa"]
       and herr["s1"]["minimo_zona"] == 16 and herr["s1"]["minimo_permitidos"] == 1,
       json.dumps({"codigo": (herr or {}).get("codigo"), "s1": (herr or {}).get("s1")}, ensure_ascii=False))
    f4 = ER.libro(E_T)[f0:]
    ok("4e · el libro de PRUEBA: una fila de 45 llamadas «C3 S1g» a nombre del alias y del modelo, «ENSAYO EN SECO» (y el "
       "complemento, si lo hay)",
       f4 and f4[0]["llamadas"] == 45 and ("Mantle · %s (%s) · C3 S1g" % (ALIAS, R.MODELO)) in f4[0]["motivo"]
       and "ENSAYO EN SECO" in f4[0]["motivo"], json.dumps([[f["llamadas"], f["reserva_usd"], f["motivo"][:70]] for f in f4],
                                                          ensure_ascii=False))
    cg = E_T / "tandas" / "congeladas"
    mc = metadatos(cg)
    acta = json.loads((cg / "CONGELADA_S1.json").read_text(encoding="utf-8")) if (cg / "CONGELADA_S1.json").exists() else {}
    r0 = json.loads((E_T / "tandas" / "real" / "S1g" / "resultado_E0.json").read_text(encoding="utf-8"))
    ok("4f · congelada donde la espera S3: tandas/congeladas/{liberacion_v2, calibracion_S1, salida_S1, CONGELADA_S1}.json y "
       "orden/1…; CONGELADA_S1.json dice «tanda»: S1g, la zona de 16 y el mínimo de 1; la v2 es la sintética (huella)",
       {"CONGELADA_S1.json", "liberacion_v2.json", "calibracion_S1.json", "salida_S1.json", "orden/1/liberacion_v2.json"} <= set(mc)
       and acta.get("tanda") == "S1g" and acta.get("minimo_zona_s1") == 16 and acta.get("minimo_permitidos_s1") == 1
       and sha(cg / "liberacion_v2.json") == CC.huella(buena["liberacion"]),
       json.dumps({"tanda": acta.get("tanda"), "paso": acta.get("paso"), "usada": acta.get("usada"),
                   "minimo_zona_s1": acta.get("minimo_zona_s1"), "minimo_permitidos_s1": acta.get("minimo_permitidos_s1"),
                   "regla": (acta.get("regla") or "")[:160]}, ensure_ascii=False))
    ok("4g · resultado_E0.json de S1g: CONGELADA, con la regla de la A15 §1 (16 y 1) y el mensaje_sha de S1g",
       r0.get("estado") == "CONGELADA" and r0.get("minimo_zona_s1") == 16 and r0.get("minimo_permitidos_s1") == 1
       and r0.get("mensaje_sha") == SHA_S1G, (r0.get("regla_s1") or "")[:200])
    rc, o, e = orden("4h_autoriza_S1g_E1_tras_congelar", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E1"], env_t,
                     entrada=ER.PALABRAS)
    ok("4h · con S1g E0 CONGELADA, S1g E1 se niega (rc 3: E1 sólo tras un E0 sin acuerdo)",
       rc == 3 and "E1 sólo va tras un E0 sin acuerdo" in (o + e), (e or o).strip()[-200:])

    # -------------------------------------------------------------- 5 · S3 sobre lo congelado por S1g
    di("\n== 5 · S3 E0 SOBRE LA v2 CONGELADA POR S1g ==")
    rc, o, e = orden("5a_prepara_S3", [PY_SIS, "-I", "-B", TPY, "prepara", "S3", "--liberacion", cg / "liberacion_v2.json",
                                       "--sha-liberacion", sha(cg / "liberacion_v2.json")], env_t)
    prep3 = ultimo_json(o) or {}
    man3 = json.loads((E_T / "tandas" / "real" / "S3" / "preparacion" / "manifiesto.json").read_text(encoding="utf-8")) \
        if rc == 0 else {}
    ok("5a · prepara S3 --liberacion tandas/congeladas/liberacion_v2.json (rc 0): el manifiesto apunta la salida de S1 congelada "
       "por S1g (salida_S1.json, con su huella)",
       rc == 0 and ((man3.get("salida_s1") or {}).get("salida_S1") or {}).get("sha256") == sha(cg / "salida_S1.json"),
       json.dumps({k: prep3.get(k) for k in ("mensaje_sha", "tokens_estimados", "reserva_por_llamada_usd", "peor_caso_usd")},
                  ensure_ascii=False) if rc == 0 else (e or o)[-500:])
    rc, o, e = orden("5b_autoriza_S3", [PY_SIS, "-I", "-B", TPY, "autoriza", "S3", "E0"], env_t, entrada=ER.PALABRAS)
    srv_t.encola([solo(ER.salida_s3(buena["liberacion"])) for _ in range(5)])
    n0 = len(srv_t.peticiones())
    rc2, o2, e2 = orden("5c_llama_S3", [PY_SIS, "-I", "-B", TPY, "llama", "S3", "E0", "--mensaje-sha", prep3.get("mensaje_sha"),
                                        "--config", R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                        E_T / "tandas" / "real" / "S3" / "AUTORIZACION_E0.txt"], env_t, tope=1800)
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

# ------------------------------------------------------------------ 6 · S1g E0 sin ninguna → PENDIENTE_E1 → autoriza E1
di("\n== 6 · OTRO ESCENARIO: S1g E0 sin ninguna que pase → PENDIENTE_E1, y su E1 (la regla de la ronda; no se llama) ==")
env_e1 = env_sin(MANTLE_ENSAYO=E_E1)
srv_e1 = ER.Servidor(W / "servidor_e1", P_E1)
PIDS.append(("servidor_e1", srv_e1.p.pid))
try:
    rc, o, e = orden("6a_prepara_S1g", [PY_SIS, "-I", "-B", TPY, "prepara", "S1g"] + ARGS, env_e1)
    rc2, o2, e2 = orden("6b_autoriza_S1g_E0", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E0"], env_e1, entrada=ER.PALABRAS)
    srv_e1.encola([fin_(mala)] * 5)
    rc3, o3, e3 = orden("6c_llama_S1g_E0", [PY_SIS, "-I", "-B", TPY, "llama", "S1g", "E0", "--mensaje-sha", SHA_S1G, "--config",
                                            R.CONFIG_PLENO[0], "--sha-config", R.CONFIG_PLENO[1], "--autorizacion",
                                            E_E1 / "tandas" / "real" / "S1g" / "AUTORIZACION_E0.txt"], env_e1, tope=1800)
    res6 = ultimo_json(o3) or {}
    r06 = json.loads((E_E1 / "tandas" / "real" / "S1g" / "resultado_E0.json").read_text(encoding="utf-8")) if rc3 == 0 else {}
    ok("6a · S1g E0 con 5 respuestas que no pasan: prepara, autoriza y llama (rc 0, 0, 0) → PENDIENTE_E1, comprobado con la "
       "zona de 16 (resultado_E0.json)", rc == rc2 == rc3 == 0 and res6.get("estado") == "PENDIENTE_E1"
       and r06.get("minimo_zona_s1") == 16,
       json.dumps({k: res6.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res6 else
       "rc %s/%s/%s · %s" % (rc, rc2, rc3, (e3 or o3 or e2 or e)[-600:]))
    rc, o, e = orden("6d_autoriza_S1g_E1", [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", "E1"], env_e1, entrada=ER.PALABRAS)
    ok("6b · autoriza S1g E1 (rc 0): la regla de la ronda (A10, y la A15 §2–§3 cumplidas por construcción) lo da; clave "
       "mantle·%s·C3S1g·E1. NO se llama" % ALIAS, rc == 0 and ("mantle·%s·C3S1g·E1" % ALIAS) in o, (o + e).strip()[-300:])
finally:
    srv_e1.para()
    di("   servidor falso del escenario E1 (pid %d) parado por su PID" % srv_e1.p.pid)

# ------------------------------------------------------------------ cierre
LIBRO_REAL_DESPUES = {n: sha(CB_REAL / n) for n in ("tope.json", "con_bedrock.sh")}
_filas = (CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines()[CB_REAL_FILAS_ANTES:]
_mias = [l for l in _filas if "ENSAYO" in l or ALIAS in l or "ensayo_s" in l]
ok("Z · el tope y con_bedrock.sh REALES tienen el mismo sha256 que al empezar, y ninguna fila nueva del libro real (filas "
   "nuevas de otros: %d)" % (len(_filas) - len(_mias)), LIBRO_REAL_ANTES == LIBRO_REAL_DESPUES and not _mias,
   json.dumps({k: v[:12] for k, v in LIBRO_REAL_DESPUES.items()}))
ahora = huellas_real_s1e()
ok("Z · real/S1e de los DOS árboles, fichero a fichero (sha256, tamaño, mtime y modo), igual que a las 12:06 (%d ficheros); "
   "no se ha creado real/S1g en ningún árbol" % len(ahora),
   ahora == REAL_S1E_1206 and REAL_S1G_ANTES == {"deepseek-v3.2": False, "qwen3-235b": False}
   and not any((N / a / "maquinaria" / "tandas" / "real" / "S1g").exists() for a in ("deepseek-v3.2", "qwen3-235b")),
   "distintos: %d" % sum(1 for k in set(ahora) | set(REAL_S1E_1206) if ahora.get(k) != REAL_S1E_1206.get(k)))
vivos = []
for nombre, pid in PIDS:
    try:
        os.kill(pid, 0)
        vivos.append((nombre, pid))
    except OSError:
        pass
ok("Z · no queda vivo ningún proceso de los que lanzó este ensayo (%s)" % ", ".join("%s %d" % x for x in PIDS), not vivos, vivos)
pasan = sum(1 for _, c in RES if c)
di("\nRESUMEN S1g %s: %d de %d comprobaciones pasan · %d órdenes apuntadas en %s" % (ALIAS, pasan, len(RES), len(ORDENES),
                                                                                   W / "ORDENES.jsonl"))
sys.exit(0 if pasan == len(RES) else 1)
