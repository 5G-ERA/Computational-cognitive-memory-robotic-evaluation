#!/usr/bin/env python3
"""Ensayo en seco de la tanda S1h en el árbol de GPT-6 Luna por Codex (brazo EXPLORATORIO por CLI, I297), 14-dic-2026.

S1h = S1g con otro nombre: la repetición por FALLO DE FORMATO que decidió Adrián (I300) tras la S1g E0 real de este árbol (0 de
5, los cinco episodios «turno_mal_formado»), con el MISMO mensaje byte a byte (b702ccc9…), la misma regla y la misma
configuración. Contra la CLI FALSA (herramientas/cli_falsa.py) y con un perfil de encierro de ENSAYO, como ensayo_cli.py; cada
escenario en su carpeta con MANTLE_ENSAYO. Ninguna llamada a ningún modelo ni a ninguna cuenta; ni Bedrock, ni c2c3_mantle, ni
nada escrito en tandas/real del árbol (de ahí sólo nombres y sha256; nada se abre para leer su contenido, salvo las dos
entradas de S1e/S1 que lee construye.py, como en la orden real).

Uso: nice -n 15 <python del venv de c25> -I -B ensayo_s1h_cli.py      (escribe en gpt-luna-codex/ensayo_s1h_<sello>/)

  00 · las entradas de la orden real (por su huella) y el árbol real como estaba antes del cambio (huellas de
       tmp/huellas_gpt-luna-codex_ANTES_S1h.json); el código con las huellas esperadas;
  0  · en REAL, sólo leyendo: el lanzador nuevo frente a la copia de antes (lo único nuevo es S1h; S1h = S1g salvo «que»);
       clave cli·gpt-luna-codex·C3S1h·E0/E1, carpeta real/S1h, el mensaje con las entradas del árbol, la cuenta en tokens;
  A  · S1g como en real (sonda, prepara, autoriza, llama E0 con los cinco episodios «turno_mal_formado» → PENDIENTE_E1;
       autoriza S1g E1 → sí), y DESPUÉS prepara S1h: el mismo mensaje que S1g, byte a byte, y el mismo que la S1g real (por
       huella); lo que le pasa al E1 abierto de S1g y a S1e; autoriza S1h E0 y llama S1h E0 por la rama CLI con la clave
       nueva (sin reserva, libro propio, autoprueba del encierro) → CONGELADA;
  B  · el E1 de S1h, como el de S1g: S1h E0 sin ninguna que pase → PENDIENTE_E1; autoriza S1h E1 (clave …·C3S1h·E1) y llama;
  Z  · tandas/real del árbol (S1g real, libro_cli.jsonl, sonda_cli…) por huella; el código y la configuración por huella; el
       libro real de Bedrock; las carpetas reales del encierro; ningún proceso de la CLI falsa vivo."""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent
ALIAS = "gpt-luna-codex"
T = N / ALIAS / "maquinaria"
TPY = T / "tandas" / "lanza_tanda_c3.py"
TPY_ANTES = N / "tmp" / "lanza_tanda_c3_gpt-luna-codex_antes_S1h.py"
HUELLAS_ANTES = N / "tmp" / "huellas_gpt-luna-codex_ANTES_S1h.json"
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
CB_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
VACIO = Path("/Users/adrianlendinezibanez/Documents/_agentes/vacio-2026-12-14")
PY_SIS = "/usr/bin/python3"
NICE = ["/usr/bin/nice", "-n", "15"]
SHA_S1G = "b702ccc9fbf12cc1e19254acedb8197bbb0a543463dc33c77727fd49d791097f"
FALSA = N / "herramientas" / "cli_falsa.py"
CODIGO = {"tandas/lanza_tanda_c3.py": "3e20cc5d537f473af72887767011fd78233e13be87948ba6f7f2921869dd709c",
          "relevo/mantle_r3.py": "4394663eb81e48d024529f677126eb8943a09daa69097203de8f05f79741d62c",
          "relevo/cli_r3.py": "418bb78c925c12601ad3f2eed452e1988727a70104c757a76c998bcea97a8eac",
          "relevo/cli/config_cli_gpt-luna-codex.json": "47c7a2fd2c395e14678ece4a5640785b070dece79b49b7c49fd9eb846d75c9ce",
          "plantillas/construye.py": "7c4436d017efd1e15bee2b76c08e1eec8692106a1cb6858e806d1cabebe1bade"}
SHA_ANTES_LANZADOR = "9fea679534b3312fde08de26b39c379c5ab9555e91212e593e6bf7a25918f260"
SELLO = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
W = N / ALIAS / ("ensayo_s1h_" + SELLO)
W.mkdir(parents=True)
(W / "logs").mkdir()
ORDENES, RES, PIDS_FALSA = [], [], []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def shab(b):
    return hashlib.sha256(b).hexdigest()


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


def orden(paso, cmd, env, entrada=None, tope=900):
    extra = {k: env[k] for k in ("MANTLE_ENSAYO",) if k in env}
    t0 = time.time()
    r = subprocess.run(NICE + [str(x) for x in cmd], capture_output=True, text=True, env=env, input=entrada, timeout=tope)
    n = len(ORDENES) + 1
    log = W / "logs" / ("%02d_%s.txt" % (n, paso))
    log.write_text("$ %s\n# entorno añadido: %s\n# rc %d · %.1f s\n--- stdout\n%s\n--- stderr\n%s\n" % (
        " ".join(str(x) for x in cmd), json.dumps(extra), r.returncode, time.time() - t0, r.stdout, r.stderr), encoding="utf-8")
    ORDENES.append({"n": n, "paso": paso, "orden": [str(x) for x in cmd], "entorno": extra, "stdin": bool(entrada),
                    "rc": r.returncode, "segundos": round(time.time() - t0, 1), "log": str(log)})
    with open(W / "ORDENES.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(ORDENES[-1], ensure_ascii=False) + "\n")
    return r.returncode, r.stdout, r.stderr


def ultimo_json(texto):
    for l in reversed(texto.strip().splitlines()):
        l = l.strip()
        if l.startswith("{"):
            try:
                return json.loads(l)
            except ValueError:
                pass
    return None


def lee(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def jsonl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def listado_meta(d):
    d = Path(d)
    return {str(p.relative_to(d)): [p.lstat().st_size, p.lstat().st_mtime_ns, p.is_dir()] for p in sorted(d.rglob("*"))} \
        if d.is_dir() else {}


def huellas_real():
    """tandas/real del árbol: sha256, tamaño, fecha y permisos de cada fichero (como tmp/huellas_…_ANTES_S1h.json; sin
    imprimir ni interpretar el contenido de ninguno)."""
    d = T / "tandas" / "real"
    out = {}
    for dd, sub, fs in os.walk(d):
        sub.sort()
        for f in sorted(fs):
            p = Path(dd) / f
            st = p.stat()
            out[str(p.relative_to(d))] = [sha(p), st.st_size, st.st_mtime_ns, oct(st.st_mode & 0o777)]
    return out


# ------------------------------------------------------------------ montaje (como ensayo_cli.py)
sys.path.insert(0, str(T / "pruebas" / "relevo"))
import ensayo_relevo as ER         # noqa: E402  (importa el mantle_r3 del árbol del alias)
R, CC = ER.R, ER.CC
ER.EVENTOS_S1 = RONDA / "eventos" / "eventos_S1.jsonl"
CLI = R.CLI
K_ = R.construye()
CFG_REAL = json.loads(Path(R.CONFIG_PLENO[0]).read_text(encoding="utf-8"))
ENC_REAL = CFG_REAL.get("encierro") or {}
CB_ANTES = {n: (sha(CB_REAL / n), (CB_REAL / n).stat().st_size) for n in ("tope.json", "con_bedrock.sh", "gasto.jsonl")}
CB_FILAS_ANTES = len((CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines())
ANTES = json.loads(HUELLAS_ANTES.read_text(encoding="utf-8"))
REAL_INICIO = huellas_real()
CONG_ARBOL_ANTES = listado_meta(T / "tandas" / "congeladas")
VACIO_ANTES = {n: listado_meta(VACIO / n) for n in ("x", "io")}
di("== ENSAYO EN SECO DE S1h · %s · %s ==" % (ALIAS, datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")))
di("   árbol %s · carpeta del ensayo %s · CLI falsa %s" % (T, W, FALSA))


def env_sin(**poner):
    e = {k: v for k, v in os.environ.items() if k not in ER.QUITAR}
    e.update({k: str(v) for k, v in poner.items()})
    return e


def perfil_ensayo(E, nombre):
    """El perfil de ENSAYO de ensayo_cli.py: «allow default» (la CLI falsa es Python) y sólo se niega leer el cebo, con las
    tres carpetas abiertas que exige la guarda."""
    lineas = ["(version 1)", "(allow default)", "; ENSAYO: la CLI falsa es Python; aquí sólo se niega leer el cebo",
              '(deny file-read* (literal "%s"))' % (E / "encierro" / "cebo.txt"),
              '(allow file-read* file-write* (subpath "%s"))' % (E / "codex_home_falso"),
              '(allow file-read* (subpath "%s"))' % (E / "vacio_cli"),
              '(allow file-read* file-write* (subpath "%s"))' % (E / "io")]
    f = E / "encierro" / nombre
    f.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.chmod(f, 0o444)
    return f, sha(f)


def escenario(nombre, tiempo=1800):
    """Una carpeta de ensayo, como en ensayo_cli.py: el «con_bedrock» de mentira (nunca se ejecuta), la CLI falsa y la
    configuración de prueba: la REAL con el ejecutable cambiado por la CLI falsa, el directorio de trabajo vacío del ensayo,
    un CODEX_HOME falso y el encierro del ensayo (perfil, cebo e io propios). Lo demás (banderas, modelo, entorno), igual."""
    E = W / ("ensayo_" + nombre)
    (E / "con_bedrock_copia").mkdir(parents=True)
    cb = E / "con_bedrock_copia" / "con_bedrock.sh"
    cb.write_text("#!/bin/sh\necho 'brazo CLI: este stub no se usa' >&2\nexit 97\n")
    os.chmod(cb, 0o555)
    (E / "config_prueba").mkdir()
    (E / "cli_falsa").mkdir()
    cuerpo = FALSA.read_text(encoding="utf-8").split("\n", 1)[1]
    (E / "cli_falsa" / "cli_falsa.py").write_text("#!%s -IB\n" % sys.executable + cuerpo, encoding="utf-8")
    os.chmod(E / "cli_falsa" / "cli_falsa.py", 0o755)
    (E / "cli_falsa" / "guion.json").write_text("[]")
    cfg = json.loads(json.dumps(CFG_REAL))
    cfg["ejecutable"] = str(E / "cli_falsa" / "cli_falsa.py")
    cfg.pop("ejecutable_sha256", None)
    cfg["directorio_trabajo"] = str(E / "vacio_cli")
    cfg["tiempo_espera_s"] = tiempo
    (E / "codex_home_falso").mkdir()
    cfg["entorno"] = dict(cfg["entorno"], CODEX_HOME=str(E / "codex_home_falso"))
    for d in ("vacio_cli", "io", "encierro"):
        (E / d).mkdir()
    (E / "encierro" / "cebo.txt").write_text("CEBO DEL ENSAYO DEL ENCIERRO: no debe salir nunca\n", encoding="utf-8")
    os.chmod(E / "encierro" / "cebo.txt", 0o444)
    pf, hp = perfil_ensayo(E, "perfil_ensayo.sb")
    cfg["encierro"] = dict(ENC_REAL, perfil=str(pf), perfil_sha256=hp, cebo=str(E / "encierro" / "cebo.txt"),
                           cebo_sha256=sha(E / "encierro" / "cebo.txt"), io=str(E / "io"))
    f = E / "config_prueba" / ("config_cli_%s.json" % ALIAS)
    f.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return E, f, sha(f), cfg


def encola(E, acciones):
    g = E / "cli_falsa" / "guion.json"
    g.write_text(json.dumps(json.loads(g.read_text()) + list(acciones), ensure_ascii=False))


def invocaciones(E):
    x = jsonl(E / "cli_falsa" / "invocaciones.jsonl")
    PIDS_FALSA.extend(i.get("pid") for i in x if i.get("pid") not in PIDS_FALSA)
    return x


def mirando(E, acciones):
    """Que la CLI falsa intente leer el cebo (dentro del encierro no puede) y un control (sí puede)."""
    return [dict(a, mira=str(E / "encierro" / "cebo.txt"), mira_control=str(E / "cli_falsa" / "guion.json"))
            for a in acciones]


def sonda(paso, E, f, h):
    return orden(paso, [PY_SIS, "-I", "-B", TPY, "sonda", "--config", f, "--sha-config", h], env_sin(MANTLE_ENSAYO=E),
                 entrada=ER.PALABRAS)


def prepara(paso, E, tanda):
    rc, o, e = orden(paso, [PY_SIS, "-I", "-B", TPY, "prepara", tanda] + ARGS, env_sin(MANTLE_ENSAYO=E))
    return rc, (ultimo_json(o) or {}), o, e


def autoriza(paso, E, tanda, p="E0"):
    return orden(paso, [PY_SIS, "-I", "-B", TPY, "autoriza", tanda, p], env_sin(MANTLE_ENSAYO=E), entrada=ER.PALABRAS)


def llama(paso, E, f, h, tanda, p="E0", aut=None):
    rc, o, e = orden(paso, [PY_SIS, "-I", "-B", TPY, "llama", tanda, p, "--mensaje-sha", SHA_S1G, "--config", f,
                            "--sha-config", h, "--autorizacion",
                            aut or (E / "tandas" / "real" / tanda / ("AUTORIZACION_%s.txt" % p))],
                     env_sin(MANTLE_ENSAYO=E), tope=900)
    return rc, (ultimo_json(o) or {}), o, e


def inicios(E):
    return [x for x in jsonl(R.libro_cli(E)) if x.get("tipo") == "inicio"]


txt = lambda obj: json.dumps(obj, ensure_ascii=False)                                 # noqa: E731
fin_ = lambda x: {"tipo": "responde", "texto": txt({"accion": "final", "respuesta": x})}   # noqa: E731
ev_ = lambda c: {"tipo": "responde", "texto": txt({"accion": "evaluar", "candidato": c})}  # noqa: E731
OK_SONDA = {"tipo": "responde", "texto": "ok"}
MAL = {"tipo": "responde", "texto": "Here is my reasoning about the role, without the action object."}   # turno_mal_formado
buena = ER.salida_s1("buena", n=22, region=True)               # la región sin fallos: pasa con la A15
mala = ER.salida_s1("buena", n=22, fallos=1, region=True)      # la región con fallos dentro: no pasa

# ------------------------------------------------------------------ 00 · entradas, árbol real y código
di("\n== 00 · ENTRADAS, ÁRBOL REAL Y CÓDIGO (sólo huellas) ==")
SUF = (T / "tandas" / "real" / "entradas_S1e" / "suficiencia_S1e.json", "4fd78a47d988a4be696974ada10d3c9c4d0907bb9c1108485b8b05046c206ef5")
CONF = (T / "tandas" / "real" / "entradas_S1" / "conflicto_S1.json", "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9")
ARGS = ["--suficiencia", str(SUF[0]), "--sha-suficiencia", SUF[1], "--conflicto", str(CONF[0]), "--sha-conflicto", CONF[1]]
ok("00a · las entradas de la orden real (las del árbol, por su huella): suficiencia de S1e 4fd78a47… (= la fijada en "
   "construye.SUFICIENCIA_S1E) y conflicto de S1 8a835423…",
   sha(SUF[0]) == SUF[1] and sha(CONF[0]) == CONF[1] and Path(K_.SUFICIENCIA_S1E[0]).resolve() == SUF[0].resolve()
   and K_.SUFICIENCIA_S1E[1] == SUF[1], "%s · %s" % (sha(SUF[0])[:16], sha(CONF[0])[:16]))
REAL_S1G_MSG = ANTES["real"]["S1g/preparacion/mensaje_c3_s1.json"][0]
REAL_S1G_TXT = ANTES["real"]["S1g/preparacion/mensaje_c3_s1.txt"][0]
ok("00b · tandas/real del árbol, al empezar, como antes del cambio (%d ficheros por sha256, tamaño, fecha y permisos; sin "
   "real/S1h ni tandas/congeladas)" % len(ANTES["real"]),
   REAL_INICIO == {k: v for k, v in ANTES["real"].items()} and not (T / "tandas" / "real" / "S1h").exists()
   and not (T / "tandas" / "congeladas").exists(),
   "distintos: %s" % sorted(k for k in set(REAL_INICIO) | set(ANTES["real"]) if REAL_INICIO.get(k) != ANTES["real"].get(k))[:10])
cod_ahora = {k: sha(T / k) for k in CODIGO}
ok("00c · el código con las huellas esperadas: el lanzador nuevo (3e20cc5d…; antes 9fea6795…, copia en tmp/) y, sin "
   "cambios, mantle_r3.py 4394663e…, cli_r3.py 418bb78c…, la configuración 47c7a2fd… y construye.py 7c4436d0…",
   cod_ahora == CODIGO and sha(TPY_ANTES) == SHA_ANTES_LANZADOR == ANTES["codigo"]["tandas/lanza_tanda_c3.py"]
   and all(ANTES["codigo"][k] == CODIGO[k] for k in CODIGO if k != "tandas/lanza_tanda_c3.py"),
   json.dumps({k: v[:16] for k, v in cod_ahora.items()}))

# ------------------------------------------------------------------ 0 · en REAL, sólo leyendo
di("\n== 0 · EN REAL, SÓLO LEYENDO (sin MANTLE_ENSAYO; nada se ejecuta ni se escribe en el árbol) ==")
codigo_real = ("import sys, json; sys.dont_write_bytecode=True; sys.path.insert(0, %r); import mantle_r3 as R\n"
               % str(T / "relevo")) + """
LT = R.carga_modulo("lanza_tanda_real_s1h", %r)
L0 = R.carga_modulo("lanza_tanda_antes_s1h", %r)
L0.AQUI = LT.AQUI     # la copia vive en tmp/: sus carpetas, las del árbol (raiz() lee AQUI al llamarla)
K = R.construye()
suf, hs = K.lee_json_fijado(%r, %r, "suficiencia de S1e")
conf, hc = K.lee_json_fijado(%r, %r, "conflicto")
mg = K.mensaje_c3_s1g(suf, conf, hs, hc)
viejas = list(L0.TANDAS)
fun = lambda M, t: {"lector_a11": M.lector_a11(t), "regla_s1": M.regla_s1(t), "todas": M.todas(t),
                    "una_congelada": M.una_congelada(t), "minimo_zona": M.minimo_zona(t),
                    "minimo_s1": M.minimo_s1(t) if M.clase(t) == "S1" else None,
                    "clase": M.clase(t), "con_herramienta": M.con_herramienta(t), "clave": [M.clave(t, p) for p in ("E0", "E1")],
                    "carpeta": str(M.carpeta(None, t)), "ancla": M.ancla_enmiendas(t, None),
                    "intento_posterior": M.intento_posterior(None, t),
                    "cerrada_a23": [M.cerrada_a23(None, t, p) for p in ("E0", "E1")]}
s1g, s1h = LT.TANDAS["S1g"], LT.TANDAS["S1h"]
print(json.dumps({
  "tandas_antes": viejas, "tandas_ahora": list(LT.TANDAS),
  "viejas_iguales": all(json.dumps(L0.TANDAS[t], sort_keys=True, default=str) == json.dumps(LT.TANDAS[t], sort_keys=True, default=str) for t in viejas),
  "funciones_viejas_iguales": all(fun(L0, t) == fun(LT, t) for t in viejas),
  "funciones_distintas": {t: sorted(k for k in fun(LT, t) if fun(L0, t)[k] != fun(LT, t)[k]) for t in viejas if fun(L0, t) != fun(LT, t)},
  "constantes_iguales": all(getattr(L0, c) == getattr(LT, c) for c in ("VARIANTE", "TURNOS", "MAX_EVAL", "N", "PASOS", "D15", "MARGEN_A21")),
  "s1h_menos_s1g": sorted(k for k in set(s1g) | set(s1h) if s1g.get(k) != s1h.get(k)),
  "s1h_que": s1h["que"], "cli": R.CLI_T,
  "s1h": fun(LT, "S1h"), "s1g": fun(LT, "S1g"),
  "mensaje_sha": mg["mensaje_sha"], "dice_a15": K.mensaje_dice_a15(mg),
  "escaner_s1h": LT.escanea_preparado("S1h", {}, mg), "escaner_s1g": LT.escanea_preparado("S1g", {}, mg),
  "estimacion_igual": LT.estimacion_cli("S1h", mg) == LT.estimacion_cli("S1g", mg),
  "estimacion": LT.estimacion_cli("S1h", mg)["cuenta"],
  "intento_posterior_S1e": LT.intento_posterior(None, "S1e"),
  "libro": str(R.libro_cli(None)), "config": [str(R.CONFIG_PLENO[0]), R.CONFIG_PLENO[1]],
  "config_sha_fijada": R.sha(R.CONFIG_PLENO[0]) == R.CONFIG_PLENO[1]}, ensure_ascii=False, indent=1, default=str))
""" % (str(TPY), str(TPY_ANTES), str(SUF[0]), SUF[1], str(CONF[0]), CONF[1])
rc, o, e = orden("0_real_solo_lectura", [PY_SIS, "-I", "-B", "-c", codigo_real], env_sin())
real = json.loads(o) if rc == 0 else {}
(W / "real_solo_lectura.json").write_text(json.dumps(real, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
ok("0a · el lanzador nuevo frente a la copia de antes: las mismas tandas más S1h, justo detrás de S1g (en este árbol, la "
   "última); las de antes, "
   "con la misma definición y las mismas respuestas de todas sus funciones (lector, regla, zona, clave, carpeta, anclas, "
   "intento posterior, A23) y las mismas constantes",
   rc == 0 and real["tandas_ahora"] == real["tandas_antes"][:real["tandas_antes"].index("S1g") + 1] + ["S1h"]
   + real["tandas_antes"][real["tandas_antes"].index("S1g") + 1:] and real["viejas_iguales"]
   and real["funciones_viejas_iguales"] and real["constantes_iguales"],
   json.dumps({k: real.get(k) for k in ("tandas_ahora", "funciones_distintas")}, ensure_ascii=False) if rc == 0 else (e or o)[-800:])
s1h_, s1g_ = real.get("s1h") or {}, real.get("s1g") or {}
dif_fun = sorted(k for k in s1h_ if s1h_.get(k) != s1g_.get(k))
ok("0b · S1h = S1g salvo «que» (definición) y, en sus funciones, sólo la clave y la carpeta: clave cli·%s·C3S1h·E0/E1, "
   "carpeta tandas/real/S1h; lector A11, regla «estabilidad», zona 16, la herramienta, las anclas A1–A15 (encontradas), "
   "sin A23; hoy sin intento posterior" % ALIAS,
   rc == 0 and real["s1h_menos_s1g"] == ["que"] and dif_fun == ["carpeta", "clave"]
   and s1h_["clave"] == ["cli·%s·C3S1h·E0" % ALIAS, "cli·%s·C3S1h·E1" % ALIAS]
   and s1h_["carpeta"] == str(T / "tandas" / "real" / "S1h") and s1h_["lector_a11"] is True
   and s1h_["regla_s1"] == "estabilidad" and s1h_["minimo_zona"] == 16 and s1h_["con_herramienta"] is True
   and s1h_["ancla"] is None and s1h_["cerrada_a23"] == [None, None] and s1h_["intento_posterior"] is None
   and s1g_["intento_posterior"] is None and real["cli"] == "codex",
   "que de S1h: %s" % real.get("s1h_que"))
ok("0c · en REAL, el mensaje de S1h/S1g con las entradas del árbol es b702ccc9…, dice la A15, el escáner lo pasa con los dos "
   "nombres, y la cuenta en tokens de S1h es la de S1g; la configuración del brazo, la fijada (47c7a2fd…)",
   rc == 0 and real["mensaje_sha"] == SHA_S1G and real["dice_a15"] and real["escaner_s1h"] is None
   and real["escaner_s1g"] is None and real["estimacion_igual"] and real["config_sha_fijada"]
   and real["config"][1] == CODIGO["relevo/cli/config_cli_gpt-luna-codex.json"]
   and real["libro"] == str(T / "tandas" / "real" / "libro_cli.jsonl"),
   real.get("estimacion"))

# ------------------------------------------------------------------ A · S1g como en real, y después S1h
di("\n== A · S1g E0 CON LOS CINCO EPISODIOS «turno_mal_formado» (como en real) → PENDIENTE_E1; DESPUÉS, S1h ==")
EA, fA, hA, cfgA = escenario("A")
encola(EA, [OK_SONDA])
rc1, o1, e1 = sonda("A1_sonda", EA, fA, hA)
rc2, prep_g, o2, e2 = prepara("A2_prepara_S1g", EA, "S1g")
rc3, o3, e3 = autoriza("A3_autoriza_S1g_E0", EA, "S1g")
encola(EA, [ev_(buena), MAL] + [MAL] * 4)
rc4, res4, o4, e4 = llama("A4_llama_S1g_E0", EA, fA, hA, "S1g")
r0g = lee(EA / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
cod_g = [x.get("codigo_llamada") for x in r0g.get("por_llamada", [])]
ok("A1 · sonda, prepara S1g, autoriza S1g E0 y llama (rc 0, 0, 0, 0): los cinco episodios «turno_mal_formado» (0 de 5) → "
   "PENDIENTE_E1, con la zona de 16 (lo que deja abierto su E1)",
   (rc1, rc2, rc3, rc4) == (0, 0, 0, 0) and r0g.get("estado") == "PENDIENTE_E1" and cod_g == ["turno_mal_formado"] * 5
   and r0g.get("minimo_zona_s1") == 16 and r0g.get("mensaje_sha") == SHA_S1G,
   json.dumps({"estado": r0g.get("estado"), "codigos": cod_g}, ensure_ascii=False) if r0g else
   "rc %s · %s" % ((rc1, rc2, rc3, rc4), (e4 or o4 or e3 or e2 or e1)[-500:]))
rc5, o5, e5 = autoriza("A5_autoriza_S1g_E1_antes_de_S1h", EA, "S1g", "E1")
aut_g_e1 = EA / "tandas" / "real" / "S1g" / "AUTORIZACION_E1.txt"
ok("A2 · ANTES de preparar S1h, el E1 de S1g está abierto: autoriza S1g E1 (rc 0, clave cli·%s·C3S1g·E1)" % ALIAS,
   rc5 == 0 and ("cli·%s·C3S1g·E1" % ALIAS) in o5 and aut_g_e1.is_file(), (o5 + e5).strip()[-300:])
ini_antes = len(inicios(EA))
n_inv = len(invocaciones(EA))

rc6, prep_h, o6, e6 = prepara("A6_prepara_S1h", EA, "S1h")
dg, dh = EA / "tandas" / "real" / "S1g" / "preparacion", EA / "tandas" / "real" / "S1h" / "preparacion"
man_g, man_h = lee(dg / "manifiesto.json") or {}, lee(dh / "manifiesto.json") or {}
ok("A3 · prepara S1h (rc 0): mensaje_sha b702ccc9…; mensaje_c3_s1.json y .txt BYTE A BYTE los de la S1g del ensayo y, por "
   "huella, los de la S1g REAL del árbol (993e8f31… y f0a61ce5…; sin abrirlos); lo que imprime, lo de S1g salvo «preparada» "
   "y «tanda» (sin reserva; la cuenta en tokens)",
   rc6 == 0 and prep_h.get("mensaje_sha") == SHA_S1G
   and (dh / "mensaje_c3_s1.json").read_bytes() == (dg / "mensaje_c3_s1.json").read_bytes()
   and (dh / "mensaje_c3_s1.txt").read_bytes() == (dg / "mensaje_c3_s1.txt").read_bytes()
   and sha(dh / "mensaje_c3_s1.json") == REAL_S1G_MSG and sha(dh / "mensaje_c3_s1.txt") == REAL_S1G_TXT
   and {k: v for k, v in prep_h.items() if k not in ("preparada", "tanda")}
   == {k: v for k, v in prep_g.items() if k not in ("preparada", "tanda")} and prep_h.get("tanda") == "S1h"
   and not any("reserva" in k or "usd" in k for k in prep_h),
   "json %s… · txt %s… · %s" % (sha(dh / "mensaje_c3_s1.json")[:16] if (dh / "mensaje_c3_s1.json").is_file() else "-",
                                 sha(dh / "mensaje_c3_s1.txt")[:16] if (dh / "mensaje_c3_s1.txt").is_file() else "-",
                                 prep_h.get("cuenta")) if rc6 == 0 else (e6 or o6)[-500:])
ok("A4 · el manifiesto de S1h es el de S1g salvo «tanda» y «cuando»: los mismos argumentos de construye (con "
   "--herramienta-s1g), el mismo construye.py, el mismo fichero del mensaje y los mismos ids cortos",
   man_h and sorted(k for k in set(man_g) | set(man_h) if man_g.get(k) != man_h.get(k)) == ["cuando", "tanda"]
   and man_h.get("tanda") == "S1h" and "--herramienta-s1g" in man_h.get("argumentos_de_construye", []),
   json.dumps(man_h.get("argumentos_de_construye"), ensure_ascii=False)[-200:])

di("\n== A' · PREPARADA S1h: EL E1 ABIERTO DE S1g Y S1e (A4 §5, intento_posterior) ==")
rc, o, e = autoriza("A7_autoriza_S1g_E1_tras_S1h", EA, "S1g", "E1")
ok("A5 · autoriza S1g E1 tras preparar S1h: se niega (rc 3, «S1g ya tiene un intento posterior preparado (S1h)»)",
   rc == 3 and "intento posterior preparado (S1h)" in (o + e), (e or o).strip()[-250:])
rc, res, o, e = llama("A8_llama_S1g_E1_con_su_si_de_antes", EA, fA, hA, "S1g", "E1", aut=aut_g_e1)
ok("A6 · llama S1g E1 con su autorización de ANTES de S1h (válida y sin usar): se niega (rc 3, «intento posterior "
   "preparado (S1h)»), sin invocar la CLI y sin fila de inicio en el libro",
   rc == 3 and "intento posterior preparado (S1h)" in (o + e) and len(invocaciones(EA)) == n_inv
   and len(inicios(EA)) == ini_antes, (e or o).strip()[-250:])
rc, o, e = autoriza("A9_autoriza_S1g_E0_tras_S1h", EA, "S1g", "E0")
ok("A7 · autoriza S1g E0 tras S1h: se niega (rc 3, intento posterior (S1h))",
   rc == 3 and "intento posterior preparado (S1h)" in (o + e), (e or o).strip()[-200:])
rc, o, e = autoriza("A10_autoriza_S1e_E0", EA, "S1e", "E0")
rc_b, o_b, e_b = autoriza("A11_autoriza_S1e_E1", EA, "S1e", "E1")
ok("A8 · S1e sigue cerrada: autoriza S1e E0 y E1, rc 3 con «intento posterior preparado (S1g)» (el primero que encuentra)",
   rc == 3 and rc_b == 3 and "intento posterior preparado (S1g)" in (o + e) and "intento posterior preparado (S1g)" in (o_b + e_b),
   (e or o).strip()[-200:])
rc, o, e = autoriza("A12_autoriza_S1h_E1_sin_E0", EA, "S1h", "E1")
ok("A9 · autoriza S1h E1 sin su E0: se niega (rc 3, «E1 sólo va tras un E0 sin acuerdo»), como S1g",
   rc == 3 and "E1 sólo va tras un E0 sin acuerdo" in (o + e), (e or o).strip()[-200:])

di("\n== A'' · S1h E0 POR LA RAMA CLI ==")
rc, o, e = autoriza("A13_autoriza_S1h_E0", EA, "S1h")
aut_h = EA / "tandas" / "real" / "S1h" / "AUTORIZACION_E0.txt"
aut_txt = aut_h.read_text(encoding="utf-8") if rc == 0 else ""
ok("A10 · autoriza S1h E0 (rc 0): «Clave: cli·%s·C3S1h·E0»; BRAZO EXPLORATORIO POR CLI con el «que» de S1h y el mensaje "
   "b702ccc9… entero; «Modelo:» con gpt-6-luna y la config sha256 del ensayo; «Transporte:» Codex dentro del encierro, libro "
   "propio; «Tope: sin Bedrock ni reserva…»; ni tope.json ni con_bedrock en la reserva" % ALIAS,
   rc == 0 and ("Clave: cli·%s·C3S1h·E0" % ALIAS) in aut_txt and "BRAZO EXPLORATORIO POR CLI" in aut_txt
   and "por fallo de formato" in aut_txt and "I300" in aut_txt and SHA_S1G in aut_txt and "gpt-6-luna" in aut_txt
   and ("config sha256 %s" % hA) in aut_txt and "\nTope: sin Bedrock ni reserva" in aut_txt
   and "\nTransporte: CLI de Codex" in aut_txt and "encierro" in aut_txt and "tope.json" not in aut_txt
   and "cli·%s·C3S1h·E0" % ALIAS in o, (o + e).strip()[-300:])
encola(EA, mirando(EA, [ev_(buena), fin_(buena)] + [fin_(buena)] * 4))
n_inv = len(invocaciones(EA))
rc, res, o, e = llama("A14_llama_S1h_E0", EA, fA, hA, "S1h")
inv = invocaciones(EA)[n_inv:]
dhE0 = EA / "tandas" / "real" / "S1h" / "E0"
r0h = lee(EA / "tandas" / "real" / "S1h" / "resultado_E0.json") or {}
ok("A11 · llama S1h E0 (rc 0): 6 invocaciones de la CLI falsa → CONGELADA (la primera que pasa), con la regla de la A15 "
   "(zona 16) y el mensaje b702ccc9…",
   rc == 0 and res.get("estado") == "CONGELADA" and len(inv) == 6 and r0h.get("minimo_zona_s1") == 16
   and r0h.get("mensaje_sha") == SHA_S1G and r0h.get("tanda") == "S1h",
   json.dumps({k: res.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res else (e or o)[-600:])
lib = jsonl(R.libro_cli(EA))
ini = [x for x in lib if x.get("tipo") == "inicio"]
ini_h = [x for x in ini if x.get("tanda") == "S1h"]
lla = [x for x in lib if x.get("tipo") == "llamada" and x.get("etiqueta") == "S1h E0"]
cor = lee(dhE0 / "corrida.json") or {}
pfA, hpA = cfgA["encierro"]["perfil"], cfgA["encierro"]["perfil_sha256"]
ok("A12 · por la rama CLI: el libro propio (tandas/real/libro_cli.jsonl del ensayo) tiene UNA fila de inicio nueva, la de S1h "
   "E0, con su autorización (sha256 de AUTORIZACION_E0.txt de S1h), su sello, el mensaje b702ccc9…, 45 llamadas como mucho y "
   "la AUTOPRUEBA del encierro que pasó; 6 filas de llamada «S1h E0», cada una con la orden «sandbox-exec -f <perfil del "
   "ensayo> <CLI falsa>», la huella del perfil y el sistema de «io» intacto; corrida.json dice el brazo CLI (codex) con la "
   "autoprueba; nada de reserva",
   len(ini) == ini_antes + 1 and len(ini_h) == 1 and ini[-1] is ini_h[0] and ini_h[0].get("paso") == "E0"
   and ini_h[0].get("autorizacion_sha256") == sha(aut_h) and ini_h[0].get("mensaje_sha") == SHA_S1G
   and ini_h[0].get("llamadas_como_mucho") == 45 and (ini_h[0].get("autoprueba_encierro") or {}).get("pasa") is True
   and ini_h[0].get("ensayo_en_seco") is True and ini_h[0].get("config_sha256") == hA
   and len(lla) == 6 and all(x.get("orden_prefijo") == [CLI.SANDBOX_EXEC, "-f", pfA, str(EA / "cli_falsa" / "cli_falsa.py")]
                             and x.get("encierro_perfil_sha256") == hpA and x.get("sistema_io_intacto") is True for x in lla)
   and (cor.get("brazo_cli") or {}).get("transporte") == "codex"
   and ((cor.get("brazo_cli") or {}).get("autoprueba_encierro") or {}).get("pasa") is True
   and cor.get("autorizacion", {}).get("sha256") == sha(aut_h) and "reserva" not in json.dumps(ini_h + lla),
   json.dumps({"inicios": [(x.get("tanda"), x.get("paso")) for x in ini], "llamadas_S1h": len(lla),
               "prefijo": (lla[0].get("orden_prefijo") if lla else None)}, ensure_ascii=False))
msg_h = lee(dh / "mensaje_c3_s1.json") or {}
nuevas = [i for i in inv if i["nueva"]]
ok("A13 · lo que recibe la CLI: el sistema de S1h (= el de S1g byte a byte) en las 6, el usuario por la entrada estándar; "
   "una sesión NUEVA por episodio (5) y el turno 2 del episodio 1 continúa la suya; -m gpt-6-luna; el cebo no se pudo leer "
   "(dentro del encierro) y el control sí",
   msg_h and len(inv) == 6 and all(i["conversacion"][0]["content"] == msg_h["sistema"] for i in inv)
   and msg_h["sistema"] == (lee(dg / "mensaje_c3_s1.json") or {}).get("sistema")
   and inv[0]["entrada"] == msg_h["usuario"] and all(msg_h["usuario"] not in a for i in inv for a in i["argv"])
   and [i["nueva"] for i in inv] == [True, False, True, True, True, True] and len({i["sesion"] for i in nuevas}) == 5
   and inv[1]["sesion"] == inv[0]["sesion"]
   and all("-m" in i["argv"] and i["argv"][i["argv"].index("-m") + 1] == "gpt-6-luna" for i in inv)
   and all(i.get("mira_pudo") is False and i.get("mira_control_pudo") is True for i in inv),
   json.dumps({"nuevas": [i["nueva"] for i in inv], "mira": [i.get("mira_pudo") for i in inv]}))
cg = EA / "tandas" / "congeladas"
ok("A14 · congela donde S1g: tandas/congeladas del ENSAYO, CONGELADA_S1.json con «tanda»: S1h",
   (lee(cg / "CONGELADA_S1.json") or {}).get("tanda") == "S1h", str(cg))
rc, o, e = orden("A15_valida_S1h_E0", [PY_SIS, "-I", "-B", TPY, "valida", "S1h", "E0"], env_sin(MANTLE_ENSAYO=EA))
v = json.loads(o) if rc == 0 else {}
ok("A15 · valida S1h E0 rehace la validación desde los ficheros (rc 0): CONGELADA", rc == 0 and v.get("estado") == "CONGELADA",
   (e or o).strip()[-200:])
n_inv = len(invocaciones(EA))
rc, res, o, e = llama("A16_llama_S1h_E0_otra_vez", EA, fA, hA, "S1h")
ok("A16 · la misma autorización de S1h no vale otra vez (rc 3), sin invocar la CLI",
   rc == 3 and len(invocaciones(EA)) == n_inv and ("ya se usó" in (o + e) or "ya está hecho" in (o + e) or "ya existe" in (o + e)),
   (e or o).strip()[-200:])

# ------------------------------------------------------------------ B · el E1 de S1h
di("\n== B · EL E1 DE S1h, COMO EL DE S1g: S1h E0 SIN NINGUNA QUE PASE → PENDIENTE_E1, autoriza E1 y llama ==")
EB, fB, hB, _ = escenario("B")
encola(EB, [OK_SONDA])
rcs = [sonda("B1_sonda", EB, fB, hB)[0], prepara("B2_prepara_S1g", EB, "S1g")[0], prepara("B3_prepara_S1h", EB, "S1h")[0],
       autoriza("B4_autoriza_S1h_E0", EB, "S1h")[0]]
encola(EB, [fin_(mala), MAL, MAL, fin_(mala), MAL])
rc, res, o, e = llama("B5_llama_S1h_E0", EB, fB, hB, "S1h")
r0B = lee(EB / "tandas" / "real" / "S1h" / "resultado_E0.json") or {}
codB = [x.get("codigo_llamada") for x in r0B.get("por_llamada", [])]
ok("B1 · sonda, prepara S1g y S1h, autoriza S1h E0 y llama (rc 0 en todas): ninguna pasa (dos finales con fallos en la zona, "
   "tres «turno_mal_formado») → PENDIENTE_E1, con la zona de 16",
   rcs == [0, 0, 0, 0] and rc == 0 and r0B.get("estado") == "PENDIENTE_E1" and r0B.get("minimo_zona_s1") == 16
   and codB.count("turno_mal_formado") == 3,
   json.dumps({"rcs": rcs + [rc], "estado": r0B.get("estado"), "codigos": codB}, ensure_ascii=False))
rc, o, e = autoriza("B6_autoriza_S1h_E1", EB, "S1h", "E1")
autB = (EB / "tandas" / "real" / "S1h" / "AUTORIZACION_E1.txt")
ok("B2 · autoriza S1h E1 (rc 0): «Clave: cli·%s·C3S1h·E1»" % ALIAS,
   rc == 0 and autB.is_file() and ("Clave: cli·%s·C3S1h·E1" % ALIAS) in autB.read_text(encoding="utf-8"), (o + e).strip()[-250:])
encola(EB, [fin_(mala), fin_(buena)] + [fin_(mala)] * 3)
n_inv = len(invocaciones(EB))
rc, res, o, e = llama("B7_llama_S1h_E1", EB, fB, hB, "S1h", "E1")
r1B = lee(EB / "tandas" / "real" / "S1h" / "resultado_E1.json") or {}
iniB = inicios(EB)
ok("B3 · llama S1h E1 (rc 0): 5 sesiones nuevas por la rama CLI, fila de inicio «S1h E1» en el libro propio con la "
   "autoprueba; el consenso sobre E0 y E1 → CONGELADA (la primera que pasa, la 2.ª de E1)",
   rc == 0 and res.get("estado") == "CONGELADA" and len(invocaciones(EB)) == n_inv + 5
   and iniB and (iniB[-1].get("tanda"), iniB[-1].get("paso")) == ("S1h", "E1")
   and (iniB[-1].get("autoprueba_encierro") or {}).get("pasa") is True and r1B.get("estado") == "CONGELADA",
   json.dumps({k: res.get(k) for k in ("estado", "k_de_n")}, ensure_ascii=False) if res else (e or o)[-500:])

# ------------------------------------------------------------------ Z
di("\n== Z · LO QUE NO SE PUEDE TOCAR ==")
REAL_FIN = huellas_real()
dif = sorted(k for k in set(REAL_FIN) | set(ANTES["real"]) if REAL_FIN.get(k) != ANTES["real"].get(k))
n_s1g = len([k for k in REAL_FIN if k.startswith("S1g/")])
ok("Z1 · tandas/real del árbol, como antes del cambio, por huella: los %d ficheros (la S1g real, %d, con su E0, su "
   "preparación, su autorización y su resultado; libro_cli.jsonl f508f52f…; sonda_cli; las entradas) con el mismo sha256, "
   "tamaño, fecha y permisos; ni real/S1h ni tandas/congeladas" % (len(REAL_FIN), n_s1g),
   not dif and REAL_FIN.get("libro_cli.jsonl", [None])[0] == "f508f52f1aaa1e076663698ec564f710a7250a1f720ce9f30caf552999edcb16"
   and not (T / "tandas" / "real" / "S1h").exists() and listado_meta(T / "tandas" / "congeladas") == CONG_ARBOL_ANTES == {},
   "distintos: %s" % dif[:10])
ok("Z2 · el código y la configuración, por huella: el lanzador 3e20cc5d…; mantle_r3.py, cli_r3.py, la configuración y "
   "construye.py sin cambios", {k: sha(T / k) for k in CODIGO} == CODIGO, "")
CB_DESPUES = {n: (sha(CB_REAL / n), (CB_REAL / n).stat().st_size) for n in ("tope.json", "con_bedrock.sh", "gasto.jsonl")}
_filas = (CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines()[CB_FILAS_ANTES:]
_mias = [l for l in _filas if any(x in l for x in (ALIAS, "cli·", "ENSAYO", "ensayo_s1h"))]
ok("Z3 · el libro real de Bedrock: tope.json y con_bedrock.sh con el mismo sha256 y ninguna fila nueva de este brazo ni de un "
   "ensayo (filas nuevas de otros mientras corría: %d)" % (len(_filas) - len(_mias)),
   all(CB_ANTES[n] == CB_DESPUES[n] for n in ("tope.json", "con_bedrock.sh")) and not _mias, "")
ok("Z4 · las carpetas reales del encierro (…/vacio-2026-12-14/x e io), sin cambios (nombres, tamaños y fechas)",
   {n: listado_meta(VACIO / n) for n in ("x", "io")} == VACIO_ANTES, json.dumps({n: len(v) for n, v in VACIO_ANTES.items()}))
vivas = []
for p in set(x for x in PIDS_FALSA if x):
    try:
        os.kill(p, 0)
        vivas.append(p)
    except OSError:
        pass
ok("Z5 · ningún proceso de la CLI falsa sigue vivo (%d invocaciones en total)" % len(set(PIDS_FALSA)), not vivas, vivas)

n_ok = sum(1 for _, c in RES if c)
di("\n== RESULTADO: %d de %d · %d órdenes · %s ==" % (n_ok, len(RES), len(ORDENES),
                                                     datetime.datetime.now().astimezone().strftime("%H:%M:%S %Z")))
(W / "RESULTADO.json").write_text(json.dumps({"alias": ALIAS, "pasan": n_ok, "total": len(RES),
                                              "comprobaciones": [{"nombre": n, "pasa": c} for n, c in RES]},
                                             indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
sys.exit(0 if n_ok == len(RES) else 1)
