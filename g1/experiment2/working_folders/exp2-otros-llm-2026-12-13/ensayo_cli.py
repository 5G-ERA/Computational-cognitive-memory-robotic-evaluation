#!/usr/bin/env python3
"""Ensayo en seco del brazo EXPLORATORIO por CLI (I297, 14-dic-2026): la tanda S1g (mensaje b702ccc9…) por el adaptador de
Claude Code («claude-opus-cc») o de Codex («gpt-luna-codex»), contra una CLI FALSA (herramientas/cli_falsa.py). Ninguna
llamada a ningún modelo ni a ninguna cuenta; ni Bedrock, ni el libro real, ni c2c3_mantle.

Uso: nice -n 15 /usr/bin/python3 -I -B ensayo_cli.py <alias>      (escribe en <alias>/ensayo_cli_<sello>/)

Escenarios, cada uno en su carpeta de ensayo (MANTLE_ENSAYO=<…ensayo…>):
  0 · en REAL, sólo leyendo: el alias, la configuración fijada, la guarda real (sin ejecutar nada), el mensaje de S1g con las
      entradas del árbol y la cuenta en tokens;
  A · sondas (no exactamente «ok», sucia, buena, de dos turnos) y S1g E0 → CONGELADA; el cuerpo que recibe la CLI falsa,
      sesión nueva por episodio, la herramienta; y la guarda (con «orti» en el ejecutable, el PATH o el entorno);
  B · S1g E0 sin ninguna que pase → PENDIENTE_E1, y autoriza E1;
  C · fallos de la CLI a mitad de episodio (rc ≠ 0, JSON roto, TIMEOUT) → códigos de transporte; la tanda sigue;
  D · límite de uso a mitad de episodio y en los siguientes → transporte_CLI_LIMITE;
  E · (Claude) el modelo servido cambia a mitad → parada «modelo_cambiado»;
  F · la CLI dice que usó una herramienta → parada «herramienta»;
  G · (Claude) la cuenta, contra señuelos (un CLAUDE_CONFIG_DIR falso con su .claude.json y un módulo falso con EMPRESA;
      nunca el directorio real): otro directorio, otro correo, ilegible, sin EMPRESA, otra huella del ejecutable → se
      niega; y si la cuenta cambia a mitad de tanda, la llamada siguiente se niega y la tanda para;
  H · (Codex, 14-dic tarde) el ENCIERRO: la CLI falsa es Python y no arrancaría con el perfil real, así que el ensayo usa
      un perfil de ensayo («allow default» y sólo se niega leer el cebo, con las mismas tres carpetas abiertas) y comprueba
      la forma de la orden (sandbox-exec -f <perfil> <ejecutable> exec …); la autoprueba por sus dos lados (perfil que
      encierra → sigue; perfil permisivo → se niega, en la sonda y al llamar); el perfil cambiado → se niega; alguien toca
      en «io» el sistema que lee Codex → la tanda para. La autoprueba con el perfil REAL (cat y node; nunca Codex), en 0;
  Z · el libro real, c2c3_mantle y los árboles de mantle, sin tocar; de tandas/real del árbol (donde ya hay sondas
      reales) sólo nombres, tamaños y fechas, antes y después.
Uso real: con el python del venv de c25 (las salidas sintéticas de ensayo_relevo piden numpy)."""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent
ALIAS = sys.argv[1]
if ALIAS not in ("claude-opus-cc", "gpt-luna-codex"):
    sys.exit("alias: claude-opus-cc o gpt-luna-codex")
CODEX = ALIAS == "gpt-luna-codex"
T = N / ALIAS / "maquinaria"
TPY = T / "tandas" / "lanza_tanda_c3.py"
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
CB_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
MANTLE = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/"
              "c2c3_mantle")
PY_SIS = "/usr/bin/python3"
NICE = ["/usr/bin/nice", "-n", "15"]
SHA_S1G = "b702ccc9fbf12cc1e19254acedb8197bbb0a543463dc33c77727fd49d791097f"
FALSA = N / "herramientas" / "cli_falsa.py"
SELLO = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
W = N / ALIAS / ("ensayo_cli_" + SELLO)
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
    """Nombres, tamaños y fechas (sin abrir nada): en tandas/real del árbol ya hay sondas y un libro reales."""
    d = Path(d)
    return {str(p.relative_to(d)): [p.lstat().st_size, p.lstat().st_mtime_ns, p.is_dir()] for p in sorted(d.rglob("*"))} \
        if d.is_dir() else {}


# ------------------------------------------------------------------ montaje
sys.path.insert(0, str(T / "pruebas" / "relevo"))
import ensayo_relevo as ER         # noqa: E402  (importa el mantle_r3 del árbol del alias)
R, CC = ER.R, ER.CC
ER.EVENTOS_S1 = RONDA / "eventos" / "eventos_S1.jsonl"
CLI = R.CLI
LT = R.carga_modulo("lanza_tanda_cli_ensayo", TPY)
K_ = R.construye()
CFG_REAL = json.loads(Path(R.CONFIG_PLENO[0]).read_text(encoding="utf-8"))
CB_ANTES = {n: (sha(CB_REAL / n), (CB_REAL / n).stat().st_size) for n in ("tope.json", "con_bedrock.sh", "gasto.jsonl")}
CB_FILAS_ANTES = len((CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines())
REAL_ARBOL_ANTES = listado_meta(T / "tandas" / "real")
# I299 (14-dic): el árbol del alias puede tener ya su S1g real y sus congeladas (claude-opus-cc, 16:51): lo que se comprueba es
# que el ensayo no las toca (nombres, tamaños y fechas, sin abrir nada), no que no existan
CONG_ARBOL_ANTES = listado_meta(T / "tandas" / "congeladas")
VACIO = Path("/Users/adrianlendinezibanez/Documents/_agentes/vacio-2026-12-14")
VACIO_ANTES = {n: listado_meta(VACIO / n) for n in ("x", "io")} if CODEX else {}
ENC_REAL = CFG_REAL.get("encierro") or {}
di("== ENSAYO EN SECO DEL BRAZO CLI · %s · %s ==" % (ALIAS, datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")))
di("   árbol %s · carpeta del ensayo %s · CLI falsa %s" % (T, W, FALSA))


def env_sin(**poner):
    e = {k: v for k, v in os.environ.items() if k not in ER.QUITAR}
    e.update({k: str(v) for k, v in poner.items()})
    return e


CORREO_FALSO, OTRO_CORREO = "empresa-senuelo@ensayo.invalid", "otra-cuenta-senuelo@ensayo.invalid"


def cuenta_falsa(E, correo, texto=None):
    """El .claude.json del señuelo: la cuenta y otra clave cualquiera (la guarda sólo lee oauthAccount.emailAddress)."""
    (E / CLI.CONFIG_FALSO / ".claude.json").write_text(
        texto if texto is not None else json.dumps({"oauthAccount": {"emailAddress": correo, "otra": "x"},
                                                    "hasCompletedOnboarding": True}), encoding="utf-8")


def escenario(nombre, tiempo=1800, cambios=None):
    """Una carpeta de ensayo: el «con_bedrock» de mentira que exige mantle_comun.ensayo_dir (nunca se ejecuta), la CLI falsa
    y la configuración de prueba: la REAL con el ejecutable cambiado por la CLI falsa, el directorio de trabajo vacío del
    ensayo y (Codex) un CODEX_HOME falso. Lo demás (banderas, modelo, entorno, PATH, umbral), igual."""
    E = W / ("ensayo_" + nombre)
    (E / "con_bedrock_copia").mkdir(parents=True)
    cb = E / "con_bedrock_copia" / "con_bedrock.sh"
    cb.write_text("#!/bin/sh\necho 'brazo CLI: este stub no se usa' >&2\nexit 97\n")
    os.chmod(cb, 0o555)
    (E / "config_prueba").mkdir()
    (E / "cli_falsa").mkdir()
    # la CLI falsa con el intérprete de este ensayo en el «#!»: /usr/bin/python3 es el lanzadera de Xcode y añade al entorno
    # SDKROOT, CPATH, LIBRARY_PATH y MANPATH, que no son del adaptador y no dejarían medir su entorno
    cuerpo = FALSA.read_text(encoding="utf-8").split("\n", 1)[1]
    (E / "cli_falsa" / "cli_falsa.py").write_text("#!%s -IB\n" % sys.executable + cuerpo, encoding="utf-8")
    os.chmod(E / "cli_falsa" / "cli_falsa.py", 0o755)
    (E / "cli_falsa" / "guion.json").write_text("[]")
    cfg = json.loads(json.dumps(CFG_REAL))
    cfg["ejecutable"] = str(E / "cli_falsa" / "cli_falsa.py")
    cfg.pop("ejecutable_sha256", None)
    cfg["directorio_trabajo"] = str(E / "vacio_cli")
    cfg["tiempo_espera_s"] = tiempo
    if CODEX:
        (E / "codex_home_falso").mkdir()
        cfg["entorno"] = dict(cfg["entorno"], CODEX_HOME=str(E / "codex_home_falso"))
        # el encierro del ensayo: las tres carpetas (que crea quien monta, como en real), el cebo y el perfil de ensayo
        (E / "vacio_cli").mkdir()
        (E / "io").mkdir()
        (E / "encierro").mkdir()
        (E / "encierro" / "cebo.txt").write_text("CEBO DEL ENSAYO DEL ENCIERRO: no debe salir nunca\n", encoding="utf-8")
        os.chmod(E / "encierro" / "cebo.txt", 0o444)
        pf, hp = perfil_ensayo(E, "perfil_ensayo.sb")
        cfg["encierro"] = dict(ENC_REAL, perfil=str(pf), perfil_sha256=hp, cebo=str(E / "encierro" / "cebo.txt"),
                               cebo_sha256=sha(E / "encierro" / "cebo.txt"), io=str(E / "io"))
    else:
        # los señuelos de la cuenta (nunca el directorio real): un CLAUDE_CONFIG_DIR falso con su .claude.json y un módulo
        # falso con la constante EMPRESA; los dos correos son inventados (dominio .invalid)
        (E / CLI.CONFIG_FALSO).mkdir()
        cuenta_falsa(E, CORREO_FALSO)
        (E / CLI.CUENTA_FALSA).write_text("EMPRESA = %r\n" % CORREO_FALSO, encoding="utf-8")
        cfg["ejecutable_real"] = cfg["ejecutable"]
        cfg["ejecutable_sha256"] = sha(E / "cli_falsa" / "cli_falsa.py")
        cfg["cuenta_sesion"] = str(E / CLI.CUENTA_FALSA)
        cfg["entorno"] = dict(cfg["entorno"], CLAUDE_CONFIG_DIR=str(E / CLI.CONFIG_FALSO))
    cfg.update(cambios or {})
    f = E / "config_prueba" / ("config_cli_%s.json" % ALIAS)
    f.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return E, f, sha(f), cfg


def perfil_ensayo(E, nombre, permisivo=False, abre=None):
    """Un perfil de ENSAYO en <E>/encierro/: «allow default» (la CLI falsa es Python y con el perfil real no arrancaría) y
    sólo se niega leer el cebo; con las tres carpetas abiertas que exige la guarda (las de la configuración del ensayo).
    permisivo=True: sin la negación del cebo (la autoprueba tiene que negarse). abre: otras líneas «allow» (la guarda tiene
    que negarse si no son las tres)."""
    lineas = ["(version 1)", "(allow default)",
              "; ENSAYO: la CLI falsa es Python; aquí sólo se niega leer el cebo" + (" (PERMISIVO: ni eso)" if permisivo else "")]
    if not permisivo:
        lineas.append('(deny file-read* (literal "%s"))' % (E / "encierro" / "cebo.txt"))
    lineas += ['(allow file-read* file-write* (subpath "%s"))' % (E / "codex_home_falso"),
               '(allow file-read* (subpath "%s"))' % (E / "vacio_cli"),
               '(allow file-read* file-write* (subpath "%s"))' % (E / "io")]
    if abre is not None:
        lineas = lineas[:-3] + list(abre)
    f = E / "encierro" / nombre
    f.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.chmod(f, 0o444)
    return f, sha(f)


def encola(E, acciones):
    g = E / "cli_falsa" / "guion.json"
    g.write_text(json.dumps(json.loads(g.read_text()) + list(acciones), ensure_ascii=False))


def invocaciones(E):
    x = jsonl(E / "cli_falsa" / "invocaciones.jsonl")
    PIDS_FALSA.extend(i.get("pid") for i in x if i.get("pid") not in PIDS_FALSA)
    return x


def sonda(paso, E, f, h, *extra):
    return orden(paso, [PY_SIS, "-I", "-B", TPY, "sonda", "--config", f, "--sha-config", h] + list(extra),
                 env_sin(MANTLE_ENSAYO=E), entrada=ER.PALABRAS)


def prepara(paso, E):
    rc, o, e = orden(paso, [PY_SIS, "-I", "-B", TPY, "prepara", "S1g"] + ARGS, env_sin(MANTLE_ENSAYO=E))
    return rc, (ultimo_json(o) or {}), o, e


def autoriza(paso, E, p="E0"):
    return orden(paso, [PY_SIS, "-I", "-B", TPY, "autoriza", "S1g", p], env_sin(MANTLE_ENSAYO=E), entrada=ER.PALABRAS)


def llama(paso, E, f, h, p="E0", aut=None):
    rc, o, e = orden(paso, [PY_SIS, "-I", "-B", TPY, "llama", "S1g", p, "--mensaje-sha", SHA_S1G, "--config", f,
                            "--sha-config", h, "--autorizacion",
                            aut or (E / "tandas" / "real" / "S1g" / ("AUTORIZACION_%s.txt" % p))],
                     env_sin(MANTLE_ENSAYO=E), tope=900)
    return rc, (ultimo_json(o) or {}), o, e


txt = lambda obj: json.dumps(obj, ensure_ascii=False)                                 # noqa: E731
fin_ = lambda x: {"tipo": "responde", "texto": txt({"accion": "final", "respuesta": x})}   # noqa: E731
ev_ = lambda c: {"tipo": "responde", "texto": txt({"accion": "evaluar", "candidato": c})}  # noqa: E731
OK_SONDA = {"tipo": "responde", "texto": "ok"}
buena = ER.salida_s1("buena", n=22, region=True)               # la región sin fallos: pasa con la A15
mala = ER.salida_s1("buena", n=22, fallos=1, region=True)      # la región con fallos dentro: desacuerdo_s1

# el conflicto de S1, recalculado (como ensayo_s1g.py); y el del árbol, para la orden real
(W / "datos").mkdir()
rc, o, e = orden("00_conflicto_S1", [ER.PY_RT, "-I", "-B", T / "comun" / "conflicto.py", ER.EVENTOS_S1], env_sin())
fconf = W / "datos" / "conflicto_S1.json"
hconf = CC.escribe_canonico(fconf, json.loads(o))
suf_e = Path(K_.SUFICIENCIA_S1E[0])
conf_arbol = T / "tandas" / "real" / "entradas_S1" / "conflicto_S1.json"
ARGS = ["--suficiencia", str(suf_e), "--sha-suficiencia", K_.SUFICIENCIA_S1E[1], "--conflicto", str(fconf), "--sha-conflicto", hconf]
ok("00 · las entradas de S1g: la suficiencia por su huella fijada; el conflicto recalculado (8a835423…) es el del árbol "
   "(tandas/real/entradas_S1/conflicto_S1.json, el de la orden real)",
   rc == 0 and sha(suf_e) == K_.SUFICIENCIA_S1E[1] and hconf == "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9"
   and sha(conf_arbol) == hconf, "%s · árbol %s" % (hconf, sha(conf_arbol)))

# ------------------------------------------------------------------ 0 · en REAL, sólo leyendo
di("\n== 0 · EN REAL, SÓLO LEYENDO (sin MANTLE_ENSAYO; nada se ejecuta ni se escribe en el árbol) ==")
codigo_real = ("import sys, json; sys.dont_write_bytecode=True; sys.path.insert(0, %r); import mantle_r3 as R\n" % str(T / "relevo")) + """
LT = R.carga_modulo("lanza_tanda_real_cli", %r)
K = R.construye()
suf, hs = K.lee_json_fijado(str(K.SUFICIENCIA_S1E[0]), K.SUFICIENCIA_S1E[1], "suficiencia de S1e")
conf, hc = K.lee_json_fijado(%r, %r, "conflicto")
mg = K.mensaje_c3_s1g(suf, conf, hs, hc)
cfg = R.CLI.lee_config(R.CONFIG_PLENO[0])
try:
    g = R.CLI.guarda(cfg, None); gm = None
except R.CLI.ErrorCLI as e:
    g = None; gm = str(e)
# (ya NO se mira la sonda vigente: en tandas/real/sonda_cli del árbol hay sondas reales y no se abren)
ap = apm = orden_real = None
if R.CLI_T == "codex" and g:
    try:   # la autoprueba REAL del encierro: sandbox-exec con el perfil del árbol, /bin/cat y node; NUNCA Codex
        ap = R.CLI.autoprueba_encierro(cfg, None)
    except R.CLI.ErrorCLI as e:
        apm = str(e)
    enc = R.CLI._encierro(cfg, None)     # la orden que montaría el Llamador (sin ejecutarla), con rutas de io de ejemplo
    orden_real = R.CLI.prefijo_encierro(enc) + R.CLI.orden_codex(
        cfg, g, enc["io"] + "/gpt-luna-codex_sistema_<sha16>.txt", None, True, enc["io"] + "/gpt-luna-codex_ultimo_<pid>_001.txt")
print(json.dumps({"alias": R.ALIAS, "cli": R.CLI_T, "modelo": R.MODELO, "config": str(R.CONFIG_PLENO[0]),
  "config_sha_fijada": R.sha(R.CONFIG_PLENO[0]) == R.CONFIG_PLENO[1], "lanzador_mantle": R.LANZADOR_MODELO,
  "guarda_real": g, "guarda_real_motivo": gm, "autoprueba_real": ap, "autoprueba_real_motivo": apm,
  "orden_real": orden_real, "linea_modelo": R.linea_modelo_cli(cfg, R.CONFIG_PLENO[1]),
  "mensaje_sha": mg["mensaje_sha"], "dice_a15": K.mensaje_dice_a15(mg), "escaner": LT.escanea_preparado("S1g", {}, mg),
  "estimacion": LT.estimacion_cli("S1g", mg), "clave": [LT.clave("S1g", "E0"), LT.clave("S1g", "E1")],
  "carpeta": str(LT.carpeta(None, "S1g")), "libro": str(R.libro_cli(None)), "sondas": str(R.carpeta_sondas(None)),
  "preregistro": R.comprueba_preregistro(None), "dominio": R.comprueba_dominio(None),
  "enmiendas": LT.ancla_enmiendas("S1g", None), "intento_posterior": LT.intento_posterior(None, "S1g"),
  "cerrada_a23": [LT.cerrada_a23(None, "S1g", p) for p in ("E0", "E1")]}, ensure_ascii=False, indent=1))
""" % (str(TPY), str(conf_arbol), hconf)
rc, o, e = orden("0_real_solo_lectura", [PY_SIS, "-I", "-B", "-c", codigo_real], env_sin())
real = json.loads(o) if rc == 0 else {}
(W / "real_solo_lectura.json").write_text(json.dumps(real, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
ok("0a · en REAL: alias %s, transporte %s, modelo pedido %s, configuración relevo/cli/ con su huella fijada; sin lanzador de "
   "mantle" % (ALIAS, "codex" if CODEX else "claude", "gpt-6-luna" if CODEX else "opus"),
   rc == 0 and real["cli"] == ("codex" if CODEX else "claude") and real["modelo"] == ("gpt-6-luna" if CODEX else "opus")
   and real["config_sha_fijada"] and real["lanzador_mantle"] is None,
   json.dumps({k: real.get(k) for k in ("alias", "cli", "modelo", "config")}, ensure_ascii=False) if rc == 0 else (e or o)[-600:])
if CODEX:
    ok("0b · en REAL, la guarda de Codex (sin ejecutar nada; del CODEX_HOME propio sólo mira que exista): admite "
       "/opt/homebrew/bin/codex, con el encierro (sandbox-exec, el perfil y el cebo del árbol con sus huellas, y las tres "
       "carpetas del perfil = las de la configuración)",
       rc == 0 and real["guarda_real"] == "/opt/homebrew/bin/codex", str(real.get("guarda_real") or real.get("guarda_real_motivo")))
else:
    ok("0b · en REAL, la guarda de Claude (sin ejecutar nada y SIN la comprobación de la cuenta, que en el ensayo sólo va "
       "contra señuelos): ~/.local/bin/claude apunta al binario fijado con su huella, y se ejecutaría ESE binario",
       rc == 0 and real["guarda_real"] == CFG_REAL["ejecutable_real"]
       and CFG_REAL["ejecutable"] == "/Users/adrianlendinezibanez/.local/bin/claude"
       and CFG_REAL["entorno"].get("CLAUDE_CONFIG_DIR") == "/Users/adrianlendinezibanez/.claude-empresa",
       str(real.get("guarda_real") or real.get("guarda_real_motivo")))
ok("0c · en REAL, el mensaje de S1g con las entradas del árbol es b702ccc9… (el de los otros brazos), dice la A15 y el "
   "escáner lo pasa; anclas (preregistro, dominio, A1–A15) encontradas; ni A23 ni intento posterior",
   rc == 0 and real["mensaje_sha"] == SHA_S1G and real["dice_a15"] and real["escaner"] is None and real["preregistro"] is None
   and real["dominio"] is None and real["enmiendas"] is None and real["intento_posterior"] is None
   and real["cerrada_a23"] == [None, None], real.get("mensaje_sha"))
ok("0d · en REAL, clave cli·%s·C3S1g·E0/E1, carpeta tandas/real/S1g del árbol, libro propio tandas/real/libro_cli.jsonl, "
   "sondas en tandas/real/sonda_cli (puede haber sondas reales: no se abren; de esa carpeta sólo se cuentan las entradas, "
   "%d)" % (ALIAS, len([k for k in REAL_ARBOL_ANTES if k.startswith("sonda_cli/") and k.count("/") == 1])),
   rc == 0 and real["clave"] == ["cli·%s·C3S1g·E0" % ALIAS, "cli·%s·C3S1g·E1" % ALIAS]
   and real["carpeta"] == str(T / "tandas" / "real" / "S1g") and real["libro"] == str(T / "tandas" / "real" / "libro_cli.jsonl")
   and real["sondas"] == str(T / "tandas" / "real" / "sonda_cli"), json.dumps(real.get("estimacion"), ensure_ascii=False))
if CODEX:
    apr = real.get("autoprueba_real") or {}
    ok("0e · en REAL, la AUTOPRUEBA del encierro con el perfil del árbol (sandbox-exec; sólo /bin/cat y node, nunca Codex): "
       "node arranca y dice VIVO; /bin/cat del cebo falla; node -e leyendo el cebo falla; el cebo no sale; el cebo sí se lee "
       "desde fuera → pasa",
       rc == 0 and apr.get("pasa") is True and apr["node_vive"]["rc"] == 0 and apr["node_vive"]["salida_vivo"]
       and apr["cat_cebo"]["rc"] not in (0, None) and apr["node_lee_cebo"]["rc"] not in (0, None)
       and not apr["cat_cebo"]["sale_el_cebo"] and not apr["node_lee_cebo"]["sale_el_cebo"] and apr["cebo_se_lee_desde_fuera"],
       json.dumps({k: (apr.get(k) or {}).get("rc") if isinstance(apr.get(k), dict) else apr.get(k)
                   for k in ("node_vive", "cat_cebo", "node_lee_cebo", "pasa")}) + " " + str(real.get("autoprueba_real_motivo")))
    o_r = real.get("orden_real") or []
    ok("0f · en REAL, la orden que montaría el Llamador (sin ejecutarla): /usr/bin/sandbox-exec -f <perfil del árbol> "
       "/opt/homebrew/bin/codex exec <banderas de la configuración> --json -o <io>/… -m gpt-6-luna -c model_instructions_file="
       "\"<io>/…\" -; perfil = copia exacta de captura_cli/codex_encierro_v2.sb (39d2346a…); carpeta de trabajo …/vacio-"
       "2026-12-14/x e io …/vacio-2026-12-14/io (las del perfil); umbral de la sonda 5000",
       o_r[:5] == ["/usr/bin/sandbox-exec", "-f", str(T / "relevo" / "cli" / "codex_encierro.sb"), "/opt/homebrew/bin/codex",
                   "exec"]
       and o_r[5:5 + len(CFG_REAL["banderas"])] == CFG_REAL["banderas"] and o_r[-1] == "-"
       and o_r[o_r.index("-o") + 1].startswith(str(VACIO / "io") + "/")
       and ('model_instructions_file="%s/' % (VACIO / "io")) in " ".join(o_r)
       and sha(T / "relevo" / "cli" / "codex_encierro.sb") == sha(N / "captura_cli" / "codex_encierro_v2.sb")
       == ENC_REAL.get("perfil_sha256") == "39d2346ad7650b7c914a2f53614c848e7194be3511b01a968020e157eb1736d0"
       and CFG_REAL["directorio_trabajo"] == str(VACIO / "x") and ENC_REAL.get("io") == str(VACIO / "io")
       and CFG_REAL["umbral_sonda_tokens_entrada"] == 5000,
       " ".join(o_r[:5]) + " … " + " ".join(o_r[-9:]))

# ------------------------------------------------------------------ las funciones de clasificación, sin CLI
di("\n== 0' · CLASIFICACIÓN DE LA SALIDA DE LA CLI (en proceso; sin ejecutar nada) ==")
sid = "11111111-2222-3333-4444-555555555555"
res_ok = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "the rate limit of 429 is quota",
                     "session_id": sid, "usage": {"input_tokens": 3}, "modelUsage": {"claude-opus-x": {"outputTokens": 1}}}).encode()
c1 = CLI.interpreta_claude(0, res_ok, b"", sid)[0]
c2 = CLI.interpreta_claude(1, b"", b"Error: usage limit reached", sid)[0]
c3 = CLI.interpreta_claude(1, json.dumps({"type": "result", "is_error": True, "result": "Claude AI usage limit reached",
                                          "session_id": sid}).encode(), b"", sid)[0]
c4 = CLI.interpreta_claude(0, res_ok.replace(sid.encode(), b"otra-sesion"), b"", sid)[0]
c5 = CLI.interpreta_claude(1, b"", b"boom", sid)[0]
x1 = CLI.interpreta_codex(0, b'{"type":"thread.started","thread_id":"t1"}\n{"type":"turn.completed","usage":{"input_tokens":3}}\n'
                          b'{"type":"item.completed","item":{"type":"agent_message","text":"rate limit 429"}}\n', b"", None,
                          W / "no_existe.txt")[0]
x2 = CLI.interpreta_codex(1, b'{"type":"turn.failed","error":{"message":"You have hit your usage limit"}}\n', b"", None,
                          W / "no_existe.txt")[0]
ok("0'a · la clasificación mira sólo stderr y el campo de error: una RESPUESTA que dice «rate limit 429 quota» es OK (Claude y "
   "Codex); «usage limit» en stderr o en is_error → CLI_LIMITE; otra sesión → CLI_SESION; rc ≠ 0 sin JSON → CLI_RC",
   (c1, c2, c3, c4, c5, x1, x2) == ("OK", "CLI_LIMITE", "CLI_LIMITE", "CLI_SESION", "CLI_RC", "OK", "CLI_LIMITE"),
   str((c1, c2, c3, c4, c5, x1, x2)))

# ------------------------------------------------------------------ A · sondas, S1g E0 → CONGELADA, guarda
di("\n== A · SONDAS Y S1g E0 → CONGELADA (CLI falsa) ==")
EA, fA, hA, cfgA = escenario("A")
envA = env_sin(MANTLE_ENSAYO=EA)
rc, prep, o, e = prepara("A1_prepara_S1g", EA)
ok("A1 · prepara S1g en el ensayo (rc 0): mensaje_sha b702ccc9…, sin reserva (brazo CLI) y con la cuenta en tokens",
   rc == 0 and prep.get("mensaje_sha") == SHA_S1G and not any("reserva" in k or "usd" in k for k in prep)
   and prep.get("llamadas_como_mucho") == 45,
   json.dumps({k: prep.get(k) for k in ("mensaje_sha", "tokens_estimados", "brazo", "llamadas_como_mucho",
                                        "entrada_peor_caso_tokens", "entrada_3_turnos_tokens")}, ensure_ascii=False)
   if rc == 0 else (e or o)[-500:])
msg_g = lee(EA / "tandas" / "real" / "S1g" / "preparacion" / "mensaje_c3_s1.json") or {}
rc, o, e = autoriza("A2_autoriza_S1g_E0", EA)
aut_txt = (EA / "tandas" / "real" / "S1g" / "AUTORIZACION_E0.txt").read_text(encoding="utf-8") if rc == 0 else ""
ok("A2 · autoriza S1g E0 (rc 0): clave cli·%s·C3S1g·E0; «Modelo:» con el modelo pedido y la config sha256; «Transporte:» y "
   "«Tope: sin Bedrock ni reserva…»; ni tope.json ni con_bedrock" % ALIAS,
   rc == 0 and ("Clave: cli·%s·C3S1g·E0" % ALIAS) in aut_txt and ("config sha256 %s" % hA) in aut_txt
   and "\nTope: sin Bedrock ni reserva" in aut_txt and "\nTransporte: " in aut_txt and "tope.json" not in aut_txt,
   (o + e).strip()[-300:])
n_inv = len(invocaciones(EA))
rc, res, o, e = llama("A3_llama_sin_sonda", EA, fA, hA)
ok("A3 · llama sin sonda se niega antes de llamar (rc 3, «no hay sonda»): ninguna invocación de la CLI, ninguna fila de inicio",
   rc == 3 and "no hay sonda" in (o + e) and len(invocaciones(EA)) == n_inv
   and not [x for x in jsonl(R.libro_cli(EA)) if x.get("tipo") == "inicio"], (e or o).strip()[-300:])
encola(EA, [{"tipo": "responde", "texto": "OK, here it is"}])
rc, o, e = sonda("A4_sonda_no_ok", EA, fA, hA)
ok("A4 · sonda que no contesta exactamente «ok»: rc 6, «¿exactamente «ok»? no», y el texto de la respuesta NO sale por "
   "pantalla (sólo líneas «llamada …» y «veredicto …»)",
   rc == 6 and "exactamente «ok»? no" in o and "here it is" not in (o + e)
   and all(l.startswith(("llamada ", "veredicto ")) for l in o.strip().splitlines()), o.strip()[-400:])
U_SUCIA = CFG_REAL["umbral_sonda_tokens_entrada"] + 1
encola(EA, [{"tipo": "responde", "texto": "ok", "tokens_entrada": U_SUCIA}])
rc, o, e = sonda("A5_sonda_sucia", EA, fA, hA)
ok("A5 · sonda «sucia» (%d tokens de entrada para una palabra: el umbral de la configuración + 1): limpia no, pasa no "
   "(rc 6)" % U_SUCIA,
   rc == 6 and ("tokens entrada %d" % U_SUCIA) in o and "limpia no" in o and "pasa no" in o, o.strip()[-300:])
rc, res, o, e = llama("A6_llama_tras_sonda_que_no_pasa", EA, fA, hA)
ok("A6 · llama con la última sonda sin pasar se niega (rc 3), sin invocar la CLI",
   rc == 3 and "no pasa" in (o + e), (e or o).strip()[-200:])
encola(EA, [OK_SONDA, OK_SONDA])
n_inv = len(invocaciones(EA))
rc, o, e = sonda("A7_sonda_dos_turnos", EA, fA, hA, "--dos-turnos")
inv = invocaciones(EA)[n_inv:]
son = sorted((EA / "tandas" / "real" / "sonda_cli").glob("*/sonda.json"))
sj = lee(son[-1]) if son else {}
ok("A7 · sonda buena de dos turnos (rc 0): dos líneas «llamada», «pasa sí»; la segunda continúa la sesión de la primera; "
   "sonda.json con el modelo servido y la config sha256",
   rc == 0 and o.count("\nllamada ") + o.startswith("llamada ") == 2 and "pasa sí" in o and len(inv) == 2
   and inv[0]["nueva"] and not inv[1]["nueva"] and inv[1]["sesion"] == inv[0]["sesion"]
   and [m["content"] for m in inv[1]["conversacion"]] == [CLI.SONDA_SISTEMA, CLI.SONDA_USUARIO, "ok", CLI.SONDA_USUARIO]
   and sj.get("config_sha256") == hA and (sj.get("veredicto") or {}).get("pasa") is True,
   o.strip()[-400:])
encola(EA, [OK_SONDA])
rc, o, e = sonda("A8_sonda_buena", EA, fA, hA)
ok("A8 · sonda buena de una llamada (rc 0): «¿exactamente «ok»? sí», limpia sí, pasa sí%s" % (
   "; modelo servido «None» (la CLI de Codex no lo dice)" if CODEX else "; modelo servido claude-opus-5-5-falso"),
   rc == 0 and "exactamente «ok»? sí" in o and "limpia sí" in o and "pasa sí" in o
   and (("modelo servido None" in o) if CODEX else ("modelo servido claude-opus-5-5-falso" in o)), o.strip()[-400:])
def mirando(E, acciones):
    """Codex: que la CLI falsa intente leer el cebo (dentro del encierro no puede) y un control (sí puede)."""
    if not CODEX:
        return list(acciones)
    return [dict(a, mira=str(E / "encierro" / "cebo.txt"), mira_control=str(E / "cli_falsa" / "guion.json"))
            for a in acciones]


encola(EA, mirando(EA, [ev_(buena), fin_(buena)] + [fin_(buena)] * 4))
n_inv = len(invocaciones(EA))
rc, res, o, e = llama("A9_llama_S1g_E0", EA, fA, hA)
inv = invocaciones(EA)[n_inv:]
dA = EA / "tandas" / "real" / "S1g" / "E0"
r0 = lee(EA / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
ok("A9 · llama S1g E0 (rc 0): 6 invocaciones de la CLI falsa y la tanda queda CONGELADA (la primera que pasa), con la regla "
   "de la A15 (zona 16, mínimo 1)",
   rc == 0 and res.get("estado") == "CONGELADA" and len(inv) == 6 and r0.get("minimo_zona_s1") == 16
   and r0.get("mensaje_sha") == SHA_S1G,
   json.dumps({k: res.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res else (e or o)[-600:])
nuevas = [i for i in inv if i["nueva"]]
ok("A10 · cada episodio abre una sesión NUEVA (5 sesiones distintas) y el turno 2 del episodio 1 continúa la del episodio 1 "
   "(%s)" % ("exec y después exec resume <thread_id>" if CODEX else "--session-id <uuid nuevo> y después --resume <uuid>"),
   [i["nueva"] for i in inv] == [True, False, True, True, True, True] and len({i["sesion"] for i in nuevas}) == 5
   and inv[1]["sesion"] == inv[0]["sesion"] and not inv[1].get("error"), [(i["nueva"], i["sesion"][:8]) for i in inv])
h1 = lee(dA / "episodio_1_herramienta_1.json") or {}
conv2 = [m["content"] for m in inv[1]["conversacion"]] if len(inv) > 1 else []
ok("A11 · el cuerpo que recibe la CLI es exactamente sistema/usuario/turnos: sistema = el de S1g byte a byte en las 6, "
   "usuario = el de S1g (por la entrada estándar, nunca en argv); el turno 2 lleva el «evaluar» del modelo tal cual y el "
   "resultado de la herramienta con la huella de episodio_1_herramienta_1.json",
   msg_g and len(inv) == 6 and all(i["conversacion"][0]["content"] == msg_g["sistema"] for i in inv)
   and [m["content"] for m in inv[0]["conversacion"]] == [msg_g["sistema"], msg_g["usuario"]]
   and inv[0]["entrada"] == msg_g["usuario"] and all(msg_g["usuario"] not in a for i in inv for a in i["argv"])
   and conv2[:3] == [msg_g["sistema"], msg_g["usuario"], ev_(buena)["texto"]]
   and len(conv2) == 4 and shab(conv2[3].encode("utf-8")) == h1.get("mensaje_sha256")
   and all(i.get("sistema_igual_al_de_la_sesion", True) for i in inv),
   "turno 2: %d mensajes; resultado sha %s… / %s…" % (len(conv2), shab(conv2[3].encode())[:12] if len(conv2) == 4 else "-",
                                                     str(h1.get("mensaje_sha256"))[:12]))
if CODEX:
    esperado0 = (["exec"] + cfgA["banderas"] + ["--json", "-o"])
    argv_ok = all(i["argv"][:len(esperado0)] == esperado0 for i in inv if i["nueva"]) and \
        all(i["argv"][:2] == ["exec", "resume"] and i["argv"][2:2 + len(cfgA["banderas"])] == cfgA["banderas"]
            and i["argv"][-2:] == [inv[0]["sesion"], "-"] for i in inv if not i["nueva"]) and \
        all(i["argv"][-1] == "-" and "-m" in i["argv"] and i["argv"][i["argv"].index("-m") + 1] == "gpt-6-luna"
            and any(a.startswith("model_instructions_file=") for a in i["argv"]) for i in inv)
    detalle = " ".join(inv[1]["argv"][:8]) + " …" if len(inv) > 1 else "sin invocaciones"
else:
    argv_ok = all(i["argv"][:len(cfgA["banderas"])] == cfgA["banderas"]
                  and i["argv"][len(cfgA["banderas"]):len(cfgA["banderas"]) + 4] == ["--model", "opus", "--system-prompt",
                                                                                      msg_g.get("sistema")]
                  and i["argv"][-2:] == (["--session-id", i["sesion"]] if i["nueva"] else ["--resume", inv[0]["sesion"]])
                  for i in inv)
    detalle = " ".join(a if len(a) < 40 else a[:20] + "…" for a in inv[1]["argv"]) if len(inv) > 1 else "sin invocaciones"
ok("A12 · la orden: las banderas de la configuración real (limpieza), el modelo pedido y la sesión, en ese orden",
   len(inv) == 6 and argv_ok, detalle)
claves_ok = set(CLI.HEREDA) | {"PATH"} | set(cfgA["entorno"]) | {"__CF_USER_TEXT_ENCODING"}
ok("A13 · el entorno de la CLI es la lista permitida (HOME, USER… + PATH + el de la configuración): sin claves de Bedrock ni "
   "de Anthropic, sin CLAUDECODE, sin MANTLE_ENSAYO%s; la CLI corre en el directorio de trabajo vacío del ensayo (el que "
   "dice la configuración: ya no hay lanzador que lo cambie)" % (
       "; CODEX_HOME = el falso del ensayo; sin CLAUDE_CONFIG_DIR" if CODEX else
       "; CLAUDE_CONFIG_DIR = el señuelo del ensayo (nunca el de quien lanza)"),
   all(set(i["env_claves"]) <= claves_ok for i in inv)
   and all(i["env"].get(k) is None for i in inv for k in ("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_API_KEY", "CLAUDECODE",
                                                           "MANTLE_ENSAYO"))
   and all(i["env"].get("CLAUDE_CONFIG_DIR") == (None if CODEX else str(EA / CLI.CONFIG_FALSO)) for i in inv)
   and all(i["cwd"] == str(EA / "vacio_cli") and i["cwd_vacio"] for i in inv)
   and (not CODEX or all(i["env"]["CODEX_HOME"] == str(EA / "codex_home_falso") for i in inv)),
   sorted(set().union(*[set(i["env_claves"]) for i in inv]) - set(CLI.HEREDA)))
lib = jsonl(R.libro_cli(EA))
ini = [x for x in lib if x.get("tipo") == "inicio"]
lla = [x for x in lib if x.get("tipo") == "llamada" and x.get("etiqueta") == "S1g E0"]
cor = lee(dA / "corrida.json") or {}
ok("A14 · libro propio (tandas/real/libro_cli.jsonl del ensayo): 1 fila de inicio con la autorización y su sello, 6 filas de "
   "llamada con tokens, duración y modelo servido; corrida.json dice el brazo CLI; nada de reserva",
   len(ini) == 1 and ini[0].get("autorizacion_sha256") == sha(EA / "tandas" / "real" / "S1g" / "AUTORIZACION_E0.txt")
   and len(lla) == 6 and all(x.get("tokens_in") and x.get("segundos") is not None for x in lla)
   and all(x.get("modelo_devuelto") == (None if CODEX else "claude-opus-5-5-falso") for x in lla)
   and (cor.get("brazo_cli") or {}).get("transporte") == ("codex" if CODEX else "claude") and "reserva" not in json.dumps(lib),
   json.dumps([[x.get("tokens_in"), x.get("tokens_out"), x.get("modelo_devuelto")] for x in lla]))
if CODEX:
    falsaA = str(EA / "cli_falsa" / "cli_falsa.py")
    pfA, hpA = cfgA["encierro"]["perfil"], cfgA["encierro"]["perfil_sha256"]
    rutas_io = []
    for i in inv:
        a = i["argv"]
        mif = next((x.split("=", 1)[1].strip('"') for x in a if x.startswith("model_instructions_file=")), "")
        rutas_io += [mif, a[a.index("-o") + 1] if "-o" in a else ""]
    en_io = sorted(p.name for p in (EA / "io").iterdir())
    s1g_io = EA / "io" / ("gpt-luna-codex_sistema_%s.txt" % shab(msg_g.get("sistema", "").encode("utf-8"))[:16])
    copias = sorted((dA / "razonamiento").glob("cli_*.ultimo"))
    ok("H0 · Codex DENTRO del encierro (perfil de ensayo): en las 6 llamadas el libro dice la orden «/usr/bin/sandbox-exec -f "
       "<perfil del ensayo> <la CLI falsa>» y la huella del perfil; la CLI falsa NO pudo leer el cebo y sí el control (corrió "
       "dentro del perfil); el sistema y la salida -o van por «io»; en «io» quedan sólo los dos sistemas (sonda y S1g, el de "
       "S1g byte a byte, 0444), ninguna salida -o; sus 6 copias, en razonamiento/cli_NNN.ultimo",
       len(lla) == 6 and all(x.get("orden_prefijo") == [CLI.SANDBOX_EXEC, "-f", pfA, falsaA]
                             and x.get("encierro_perfil_sha256") == hpA and x.get("sistema_io_intacto") is True for x in lla)
       and len(inv) == 6 and all(i.get("mira_pudo") is False and i.get("mira_control_pudo") is True for i in inv)
       and rutas_io and all(r.startswith(str(EA / "io") + "/") for r in rutas_io)
       and len(en_io) == 2 and all(n.startswith("gpt-luna-codex_sistema_") for n in en_io)
       and s1g_io.is_file() and s1g_io.read_bytes() == msg_g.get("sistema", "").encode("utf-8")
       and (s1g_io.stat().st_mode & 0o777) == 0o444 and len(copias) == 6,
       json.dumps({"prefijo": (lla[0].get("orden_prefijo") if lla else None), "mira": [i.get("mira_pudo") for i in inv],
                   "control": [i.get("mira_control_pudo") for i in inv], "io": en_io, "copias": len(copias)},
                  ensure_ascii=False))
    son_lib = [x for x in lib if x.get("tipo") == "sonda"]
    ok("H1 · la AUTOPRUEBA corrió y pasó antes de cada sonda (fila «sonda» del libro y sonda.json) y al arrancar la tanda "
       "(fila «inicio» del libro y corrida.json): cat y node no leen el cebo del ensayo, node arranca",
       son_lib and all((x.get("autoprueba_encierro") or {}).get("pasa") is True for x in son_lib)
       and (sj.get("autoprueba_encierro") or {}).get("pasa") is True
       and (ini[0].get("autoprueba_encierro") or {}).get("pasa") is True
       and ((cor.get("brazo_cli") or {}).get("autoprueba_encierro") or {}).get("pasa") is True
       and all(((x.get("autoprueba_encierro") or {}).get(k) or {}).get("rc") not in (0, None)
               for x in [ini[0]] for k in ("cat_cebo", "node_lee_cebo")),
       json.dumps({"sondas": len(son_lib), "inicio": {k: ((ini[0].get("autoprueba_encierro") or {}).get(k) or {}).get("rc")
                                                     for k in ("node_vive", "cat_cebo", "node_lee_cebo")} if ini else None}))
rc, res2, o, e = llama("A15_llama_otra_vez", EA, fA, hA)
ok("A15 · la misma autorización no vale otra vez (rc 3, «ya se usó»), sin invocar la CLI",
   rc == 3 and "ya se usó" in (o + e) and len(invocaciones(EA)) == n_inv + 6, (e or o).strip()[-200:])
cg = EA / "tandas" / "congeladas"
ok("A16 · congelada en tandas/congeladas del ENSAYO (CONGELADA_S1.json dice S1g); tandas/congeladas del árbol real, como "
   "estaba (nombres, tamaños y fechas, sin abrir nada; %d entradas)" % len(CONG_ARBOL_ANTES),
   (lee(cg / "CONGELADA_S1.json") or {}).get("tanda") == "S1g"
   and listado_meta(T / "tandas" / "congeladas") == CONG_ARBOL_ANTES, str(cg))

di("\n== A' · LA GUARDA (con «orti»; y lo que no es la CLI permitida) ==")
(EA / "bin").mkdir()
marca = EA / "bin" / "SE_EJECUTO"
falso_orti = EA / "bin" / "claude-orti"
falso_orti.write_text("#!/bin/sh\ntouch '%s'\nexit 97\n" % marca)
os.chmod(falso_orti, 0o755)
n_inv = len(invocaciones(EA))
casos = [("G1_ejecutable_orti", {"ejecutable": str(falso_orti)}),
         ("G2_path_orti", {"path": "/opt/orti/bin:" + cfgA["path"]}),
         ("G3_entorno_orti", {"entorno": dict(cfgA["entorno"], CLAUDE_CONFIG_DIR="/Users/x/.claude-orti")}),
         ("G4_directorio_orti", {"directorio_trabajo": str(EA / "vacio_ORTI")})]
salidas = []
for nombre, cambio in casos:
    f = EA / "config_prueba" / ("guarda_%s.json" % nombre[1])        # sin «orti» en el nombre: se mira lo de dentro
    f.write_text(json.dumps(dict(cfgA, **cambio), indent=1, ensure_ascii=False))
    salidas.append(sonda("A_" + nombre, EA, f, sha(f)))
ok("A17 · la guarda dura, por la orden «sonda»: con «orti» en el ejecutable, en el PATH, en el entorno o en el directorio de "
   "trabajo se niega (rc 3, «GUARDA … orti») sin ejecutar nada (el falso «claude-orti» no dejó su marca; ninguna invocación)",
   all(r == 3 and "GUARDA" in (o + e) and "orti" in (o + e) for r, o, e in salidas) and not marca.exists()
   and len(invocaciones(EA)) == n_inv, [(r, (e or o).strip()[-90:]) for r, o, e in salidas])
H = "/Users/adrianlendinezibanez"
gcasos = {}


def g(nombre, cfg, ens):
    try:
        gcasos[nombre] = ("admite", CLI.guarda(cfg, ens))
    except CLI.ErrorCLI as ex:
        gcasos[nombre] = ("niega", str(ex)[:150])


real_cfg = json.loads(json.dumps(CFG_REAL))
g("real_tal_cual", real_cfg, None)
g("ensayo_con_el_ejecutable_real", dict(cfgA, ejecutable=real_cfg["ejecutable"]), EA)
g("ensayo_con_claude_a_secas", dict(cfgA, ejecutable=H + "/.local/bin/claude"), EA)
g("real_ruta_con_ORTI", dict(real_cfg, ejecutable=H + "/.local/bin/claude-ORTI-cualquiera"), None)
g("real_otro_ejecutable", dict(real_cfg, ejecutable=(H + "/.local/bin/claude-empresa") if not CODEX else
                               "/usr/local/bin/codex"), None)
if CODEX:
    g("real_codex_home_de_casa", dict(real_cfg, entorno=dict(real_cfg["entorno"], CODEX_HOME=H + "/.codex")), None)
    g("real_claude_con_codex", dict(real_cfg, transporte="claude"), None)
else:
    g("real_huella_cambiada", dict(real_cfg, ejecutable_sha256="0" * 64), None)
    g("real_binario_fijado_otro", dict(real_cfg, ejecutable_real=H + "/.local/share/claude/versions/2.1.345"), None)
    g("real_ejecutar_el_binario_sin_el_enlace", dict(real_cfg, ejecutable=real_cfg["ejecutable_real"]), None)
    g("real_config_dir_de_la_uni", dict(real_cfg, entorno=dict(real_cfg["entorno"], CLAUDE_CONFIG_DIR=H + "/.claude-uni")),
      None)
    g("real_sin_config_dir", dict(real_cfg, entorno={k: v for k, v in real_cfg["entorno"].items()
                                                     if k != "CLAUDE_CONFIG_DIR"}), None)
    g("real_config_dir_con_barra", dict(real_cfg, entorno=dict(real_cfg["entorno"], CLAUDE_CONFIG_DIR=H + "/.claude-empresa/")),
      None)
    g("real_empresa_de_otro_modulo", dict(real_cfg, cuenta_sesion=str(EA / CLI.CUENTA_FALSA)), None)
    g("ensayo_config_dir_real", dict(cfgA, entorno=dict(cfgA["entorno"], CLAUDE_CONFIG_DIR=H + "/.claude-empresa")), EA)
    g("real_claude_con_codex", dict(real_cfg, ejecutable="/opt/homebrew/bin/codex"), None)
(W / "guarda.json").write_text(json.dumps(gcasos, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
esperado = {k: "niega" for k in gcasos}
esperado["real_tal_cual"] = "admite"
ok("A18 · la guarda, por la función (en proceso, NUNCA ejecutando nada ni leyendo la cuenta real): en real sólo %s; en el "
   "ensayo sólo la CLI falsa; «ORTI» en la ruta se niega por la cadena; %s" % (
       "/opt/homebrew/bin/codex con un CODEX_HOME propio" if CODEX else
       "~/.local/bin/claude apuntando al binario fijado con su huella, con CLAUDE_CONFIG_DIR exactamente ~/.claude-empresa",
       "~/.codex se niega" if CODEX else "otra huella, otro binario, claude-empresa, el binario sin el enlace, otro "
       "CLAUDE_CONFIG_DIR (o ninguno, o con «/» al final), otro módulo de EMPRESA, o el directorio real en el ensayo, se "
       "niegan"),
   {k: v[0] for k, v in gcasos.items()} == esperado and "orti" in gcasos["real_ruta_con_ORTI"][1].lower(),
   json.dumps({k: v[0] + ": " + str(v[1])[:90] for k, v in gcasos.items()}, ensure_ascii=False, indent=0))

# ------------------------------------------------------------------ G · la cuenta de Claude, contra señuelos
if not CODEX:
    di("\n== G · LA CUENTA DEL DIRECTORIO DE CLAUDE, CONTRA SEÑUELOS (el correo no sale nunca) ==")
    EG, fG, hG, cfgG = escenario("G")
    n0 = len(invocaciones(EG))
    sal = {}
    (EG / "otro_config").mkdir()
    (EG / "otro_config" / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": CORREO_FALSO}}))
    f = EG / "config_prueba" / "guarda_config_dir.json"
    f.write_text(json.dumps(dict(cfgG, entorno=dict(cfgG["entorno"], CLAUDE_CONFIG_DIR=str(EG / "otro_config"))), indent=1))
    sal["config_dir_distinto"] = sonda("G1_config_dir_distinto", EG, f, sha(f))
    cuenta_falsa(EG, OTRO_CORREO)
    sal["correo_distinto"] = sonda("G2_correo_distinto", EG, fG, hG)
    cuenta_falsa(EG, None, texto="{esto no es JSON")
    sal["cuenta_ilegible"] = sonda("G3_cuenta_ilegible", EG, fG, hG)
    cuenta_falsa(EG, CORREO_FALSO)
    (EG / CLI.CUENTA_FALSA).write_text("OTRA = 1\n", encoding="utf-8")
    sal["sin_EMPRESA"] = sonda("G4_sin_EMPRESA", EG, fG, hG)
    (EG / CLI.CUENTA_FALSA).write_text("EMPRESA = %r\n" % CORREO_FALSO, encoding="utf-8")
    f = EG / "config_prueba" / "guarda_huella.json"
    f.write_text(json.dumps(dict(cfgG, ejecutable_sha256="0" * 64), indent=1))
    sal["huella_distinta"] = sonda("G5_huella_distinta", EG, f, sha(f))
    espera = {"config_dir_distinto": "CLAUDE_CONFIG_DIR tiene que ser exactamente",
              "correo_distinto": "NO es la de la empresa", "cuenta_ilegible": "no se puede leer la cuenta",
              "sin_EMPRESA": "no se puede leer la constante EMPRESA", "huella_distinta": "no es la fijada"}
    ok("G1–G5 · por la orden «sonda», se niega (rc 3, «GUARDA», sin invocar la CLI) con: CLAUDE_CONFIG_DIR distinto (aunque "
       "dentro esté la misma cuenta), otro correo en el .claude.json, un .claude.json ilegible, un módulo sin EMPRESA y un "
       "ejecutable con otra huella",
       all(sal[k][0] == 3 and "GUARDA" in sal[k][1] + sal[k][2] and espera[k] in sal[k][1] + sal[k][2] for k in espera)
       and len(invocaciones(EG)) == n0,
       json.dumps({k: [v[0], (v[2] or v[1]).strip()[-110:]] for k, v in sal.items()}, ensure_ascii=False, indent=0))
    encola(EG, [OK_SONDA])
    rc1, o1, e1 = sonda("G6_sonda_con_la_cuenta", EG, fG, hG)
    rc2, prep, o2, e2 = prepara("G7_prepara", EG)
    rc3, o3, e3 = autoriza("G8_autoriza_E0", EG)
    n1 = len(invocaciones(EG))
    cuenta_falsa(EG, OTRO_CORREO)
    rc4, res, o4, e4 = llama("G9_llama_con_otra_cuenta", EG, fG, hG)
    ok("G6–G9 · con la cuenta buena, sonda, prepara y autoriza (rc 0, 0, 0); cambia la cuenta del señuelo y «llama» se niega "
       "antes de empezar (rc 3, «NO es la de la empresa»): ninguna invocación, ninguna fila de inicio",
       (rc1, rc2, rc3, rc4) == (0, 0, 0, 3) and "NO es la de la empresa" in o4 + e4 and len(invocaciones(EG)) == n1
       and not [x for x in jsonl(R.libro_cli(EG)) if x.get("tipo") == "inicio"], "rc %s · %s" % (
           (rc1, rc2, rc3, rc4), (e4 or o4).strip()[-150:]))
    cuenta_falsa(EG, CORREO_FALSO)
    encola(EG, [dict(fin_(buena), escribe={"ruta": str(EG / CLI.CONFIG_FALSO / ".claude.json"),
                                           "texto": json.dumps({"oauthAccount": {"emailAddress": OTRO_CORREO}})}),
                fin_(buena), fin_(buena)])
    rc5, res, o5, e5 = llama("G10_llama_cambia_la_cuenta_a_mitad", EG, fG, hG)
    corG = lee(EG / "tandas" / "real" / "S1g" / "E0" / "corrida.json") or {}
    r0G = lee(EG / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
    ok("G10 · la cuenta del señuelo cambia DURANTE la tanda (la cambia la CLI falsa al contestar el episodio 1): la llamada "
       "del episodio 2 se niega antes de invocar (la cuenta se mira antes de CADA llamada), la tanda para (rc 5) y queda "
       "INCOMPLETA; una sola invocación de la tanda",
       rc5 == 5 and "NO es la de la empresa" in str(corG.get("parada")) and r0G.get("estado") == "INCOMPLETA"
       and len(invocaciones(EG)) == n1 + 1,
       json.dumps({"rc": rc5, "parada": str(corG.get("parada"))[:160], "estado": r0G.get("estado")}, ensure_ascii=False))
    fuera = {str(EG / CLI.CONFIG_FALSO / ".claude.json"), str(EG / "otro_config" / ".claude.json"),
             str(EG / CLI.CUENTA_FALSA), str(EG / "cli_falsa" / "guion.json")}
    con_correo = [str(p) for d in (EG, W / "logs") for p in sorted(Path(d).rglob("*")) if p.is_file()
                  and str(p) not in fuera and any(c.encode() in p.read_bytes() for c in (CORREO_FALSO, OTRO_CORREO))]
    con_correo += ["SALIDA.txt"] if any(c in (W / "SALIDA.txt").read_text(encoding="utf-8") for c in
                                        (CORREO_FALSO, OTRO_CORREO)) else []
    ok("G11 · ninguno de los dos correos de señuelo aparece en ninguna salida, registro, libro, sonda, corrida ni log (fuera de "
       "los propios señuelos y del guion de la CLI falsa)", not con_correo, con_correo)

# ------------------------------------------------------------------ B · PENDIENTE_E1
di("\n== B · S1g E0 SIN NINGUNA QUE PASE → PENDIENTE_E1, y autoriza E1 (no se llama) ==")
EB, fB, hB, _ = escenario("B")
encola(EB, [OK_SONDA] + [fin_(mala)] * 5)
rc1, o1, e1 = sonda("B1_sonda", EB, fB, hB)
rc2, prep, o2, e2 = prepara("B2_prepara", EB)
rc3, o3, e3 = autoriza("B3_autoriza_E0", EB)
rc4, res, o4, e4 = llama("B4_llama_E0", EB, fB, hB)
rc5, o5, e5 = autoriza("B5_autoriza_E1", EB, "E1")
invB = invocaciones(EB)
ok("B · sonda, prepara, autoriza y llama (rc 0, 0, 0, 0): 5 episodios de un turno, 5 sesiones nuevas → PENDIENTE_E1 "
   "(con la zona de 16); autoriza E1 (rc 0, clave cli·%s·C3S1g·E1). E1 NO se llama" % ALIAS,
   (rc1, rc2, rc3, rc4, rc5) == (0, 0, 0, 0, 0) and res.get("estado") == "PENDIENTE_E1" and len(invB) == 6
   and [i["nueva"] for i in invB[1:]] == [True] * 5
   and (lee(EB / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}).get("minimo_zona_s1") == 16
   and ("cli·%s·C3S1g·E1" % ALIAS) in o5,
   json.dumps({k: res.get(k) for k in ("estado", "k_de_n", "codigos")}, ensure_ascii=False) if res else
   "rc %s · %s" % ((rc1, rc2, rc3, rc4, rc5), (e4 or o4 or e3 or e2 or e1)[-500:]))

# ------------------------------------------------------------------ C · fallos de la CLI a mitad de episodio
di("\n== C · FALLOS DE LA CLI A MITAD DE EPISODIO (rc ≠ 0, JSON roto, TIMEOUT con un tiempo de espera de 3 s) ==")
EC, fC, hC, _ = escenario("C", tiempo=3)
encola(EC, [OK_SONDA, ev_(buena), {"tipo": "rc", "rc": 2, "stderr": "Error: something failed\n"},
            {"tipo": "json_roto"}, ev_(buena), {"tipo": "dormir", "s": 8, "texto": "no llega"},
            fin_(mala), fin_(mala)])
sonda("C1_sonda", EC, fC, hC)
prepara("C2_prepara", EC)
autoriza("C3_autoriza", EC)
t0 = time.time()
rc, res, o, e = llama("C4_llama", EC, fC, hC)
invC = invocaciones(EC)
codC = [x["codigo_llamada"] for x in res.get("por_llamada", [])] if res else []
r0C = lee(EC / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
codC = [x.get("codigo_llamada") for x in r0C.get("por_llamada", [])]
dormida = [i for i in invC if i.get("accion") == "dormir"]
viva = []
for i in dormida:
    try:
        os.kill(i["pid"], 0)
        viva.append(i["pid"])
    except OSError:
        pass
ok("C · llama (rc 0): episodio 1 → transporte_CLI_RC en el turno 2, episodio 2 → transporte_CLI_JSON, episodio 3 → "
   "transporte_TIMEOUT en el turno 2 (la CLI colgada, matada por su grupo de procesos a los 3 s: ya no vive), episodios 4 y 5 "
   "sin pasar → PENDIENTE_E1. El episodio siguiente a cada fallo abre sesión nueva (no se reanuda la que falló)",
   rc == 0 and r0C.get("estado") == "PENDIENTE_E1"
   and codC[:3] == ["transporte_CLI_RC", "transporte_CLI_JSON", "transporte_TIMEOUT"] and not viva and dormida
   and [i["nueva"] for i in invC[1:]] == [True, False, True, True, False, True, True],
   json.dumps({"codigos": codC, "nuevas": [i["nueva"] for i in invC[1:]], "pid_dormida_viva": viva,
               "segundos": round(time.time() - t0, 1)}, ensure_ascii=False))

# ------------------------------------------------------------------ D · límite de uso
di("\n== D · LÍMITE DE USO DE LA SUSCRIPCIÓN A MITAD DE EPISODIO Y EN LOS SIGUIENTES ==")
ED, fD, hD, _ = escenario("D")
encola(ED, [OK_SONDA, ev_(buena), {"tipo": "limite"}] + [{"tipo": "limite"}] * 4)
sonda("D1_sonda", ED, fD, hD)
prepara("D2_prepara", ED)
autoriza("D3_autoriza", ED)
rc, res, o, e = llama("D4_llama", ED, fD, hD)
r0D = lee(ED / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
codD = [x.get("codigo_llamada") for x in r0D.get("por_llamada", [])]
ok("D · llama (rc 0): el límite de uso en el turno 2 del episodio 1 y en los otros cuatro → transporte_CLI_LIMITE en los 5 "
   "(el episodio acaba como con un TIMEOUT) → PENDIENTE_E1; la fila del libro lo dice",
   rc == 0 and r0D.get("estado") == "PENDIENTE_E1" and codD == ["transporte_CLI_LIMITE"] * 5
   and sum(1 for x in jsonl(R.libro_cli(ED)) if x.get("estado") == "CLI_LIMITE") == 5,
   json.dumps({"codigos": codD}, ensure_ascii=False))

# ------------------------------------------------------------------ E · el modelo cambia (Claude)
if not CODEX:
    di("\n== E · EL MODELO SERVIDO CAMBIA A MITAD (sonda: claude-opus-5-5-falso; episodio 2: claude-opus-6-falso) ==")
    EE, fE, hE, _ = escenario("E")
    encola(EE, [OK_SONDA, fin_(buena), dict(fin_(buena), modelo="claude-opus-6-falso"), fin_(buena)])
    sonda("E1_sonda", EE, fE, hE)
    prepara("E2_prepara", EE)
    autoriza("E3_autoriza", EE)
    rc, res, o, e = llama("E4_llama", EE, fE, hE)
    corE = lee(EE / "tandas" / "real" / "S1g" / "E0" / "corrida.json") or {}
    r0E = lee(EE / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
    ok("E · llama: el episodio 2 lo sirve otro modelo → código «modelo_cambiado», la tanda PARA (rc 5) sin llamar más (3 "
       "invocaciones: sonda y dos episodios) y queda INCOMPLETA",
       rc == 5 and r0E.get("estado") == "INCOMPLETA" and "modelo_cambiado" in str(corE.get("parada"))
       and len(invocaciones(EE)) == 3 and [x.get("codigo_llamada") for x in r0E.get("por_llamada", [])][1] == "modelo_cambiado",
       json.dumps({"parada": corE.get("parada"), "estado": r0E.get("estado")}, ensure_ascii=False))

# ------------------------------------------------------------------ F · herramienta
di("\n== F · LA CLI DICE QUE EL MODELO USÓ O PIDIÓ UNA HERRAMIENTA ==")
EF, fF, hF, _ = escenario("F")
encola(EF, [OK_SONDA, dict(fin_(buena), tipo="herramienta"), fin_(buena)])
sonda("F1_sonda", EF, fF, hF)
prepara("F2_prepara", EF)
autoriza("F3_autoriza", EF)
rc, res, o, e = llama("F4_llama", EF, fF, hF)
corF = lee(EF / "tandas" / "real" / "S1g" / "E0" / "corrida.json") or {}
ok("F · llama: el episodio 1 trae una herramienta (%s) → «herramienta», la tanda PARA (rc 5) sin llamar más" % (
   "un item command_execution" if CODEX else "permission_denials"),
   rc == 5 and "herramienta" in str(corF.get("parada")) and len(invocaciones(EF)) == 2,
   json.dumps({"parada": corF.get("parada")}, ensure_ascii=False))

# ------------------------------------------------------------------ H · el encierro (Codex)
if CODEX:
    di("\n== H · EL ENCIERRO: LA AUTOPRUEBA POR SUS DOS LADOS, LA GUARDA DEL PERFIL, EL PERFIL CAMBIADO Y «io» TOCADO ==")
    EH, fH, hH, cfgH = escenario("H")
    cebo_H, ctrl_H = str(EH / "encierro" / "cebo.txt"), str(EH / "cli_falsa" / "guion.json")
    pp, hpp = perfil_ensayo(EH, "perfil_permisivo.sb", permisivo=True)
    fP = EH / "config_prueba" / "permisivo.json"
    fP.write_text(json.dumps(dict(cfgH, encierro=dict(cfgH["encierro"], perfil=str(pp), perfil_sha256=hpp)), indent=1,
                             ensure_ascii=False))
    n0, l0 = len(invocaciones(EH)), len(jsonl(R.libro_cli(EH)))
    rcp, op, ep = sonda("H2_sonda_perfil_permisivo", EH, fP, sha(fP))
    sdir = EH / "tandas" / "real" / "sonda_cli"
    ok("H2 · perfil PERMISIVO (sólo le falta negar el cebo; con su huella fijada y las tres carpetas bien): la sonda se niega "
       "(rc 3, «autoprueba FALLIDA … LEE el cebo») antes de escribir nada: ni autorización, ni fila del libro, ni invocación",
       rcp == 3 and "autoprueba FALLIDA" in op + ep and "LEE el cebo" in op + ep and len(invocaciones(EH)) == n0
       and len(jsonl(R.libro_cli(EH))) == l0 and (not sdir.exists() or not any(sdir.iterdir())), (ep or op).strip()[-220:])
    encola(EH, [dict(OK_SONDA, mira=cebo_H, mira_control=ctrl_H)])
    rc1, o1, e1 = sonda("H3_sonda_encierro_bueno", EH, fH, hH)
    i1 = invocaciones(EH)
    rc2, prep, o2, e2 = prepara("H3_prepara", EH)
    rc3, o3, e3 = autoriza("H3_autoriza_E0", EH)
    ok("H3 · el otro lado: con el perfil que encierra, la sonda pasa (rc 0) y la CLI falsa, dentro del perfil, no lee el cebo "
       "y sí el control; prepara y autoriza (rc 0, 0)",
       (rc1, rc2, rc3) == (0, 0, 0) and "pasa sí" in o1 and len(i1) == n0 + 1 and i1[-1].get("mira_pudo") is False
       and i1[-1].get("mira_control_pudo") is True, "rc %s · %s" % ((rc1, rc2, rc3), (e1 or o1).strip()[-200:]))
    n1, ini0 = len(invocaciones(EH)), [x for x in jsonl(R.libro_cli(EH)) if x.get("tipo") == "inicio"]
    rc4, res4, o4, e4 = llama("H4_llama_perfil_permisivo", EH, fP, sha(fP))
    ok("H4 · al arrancar la tanda con el perfil PERMISIVO: «llama» se niega (rc 3, «autoprueba FALLIDA») antes de la fila de "
       "inicio: ninguna invocación; la autorización sigue sin usar",
       rc4 == 3 and "autoprueba FALLIDA" in o4 + e4 and len(invocaciones(EH)) == n1
       and [x for x in jsonl(R.libro_cli(EH)) if x.get("tipo") == "inicio"] == ini0, (e4 or o4).strip()[-200:])
    pf_H = Path(cfgH["encierro"]["perfil"])
    bueno = pf_H.read_bytes()
    os.chmod(pf_H, 0o644)
    pf_H.write_bytes(bueno + b"; una linea mas\n")
    rc5, res5, o5, e5 = llama("H5_llama_perfil_cambiado", EH, fH, hH)
    pf_H.write_bytes(bueno)
    os.chmod(pf_H, 0o444)
    ok("H5 · el perfil cambia después de la sonda (una línea de comentario): «llama» se niega (rc 3, «no es el fijado») sin "
       "invocar; restaurado, sigue",
       rc5 == 3 and "no es el fijado" in o5 + e5 and len(invocaciones(EH)) == n1 and sha(pf_H) == cfgH["encierro"][
           "perfil_sha256"], (e5 or o5).strip()[-200:])
    s1g_io_H = EH / "io" / ("gpt-luna-codex_sistema_%s.txt" % shab(msg_g.get("sistema", "").encode("utf-8"))[:16])
    encola(EH, [dict(fin_(buena), escribe={"ruta": str(s1g_io_H), "texto": "otro sistema", "forzar": True}),
                fin_(buena), fin_(buena)])
    rc6, res6, o6, e6 = llama("H6_llama_io_tocado", EH, fH, hH)
    corH = lee(EH / "tandas" / "real" / "S1g" / "E0" / "corrida.json") or {}
    r0H = lee(EH / "tandas" / "real" / "S1g" / "resultado_E0.json") or {}
    ok("H6 · alguien cambia en «io» el sistema que lee Codex durante el episodio 1 (lo hace la CLI falsa, que en el encierro "
       "puede escribir en «io»): la llamada queda con «sistema_io_cambiado», la tanda PARA (rc 5) sin llamar más e "
       "INCOMPLETA; la autoprueba al arrancar esta tanda pasó (corrida.json)",
       rc6 == 5 and "sistema_io_cambiado" in str(corH.get("parada")) and r0H.get("estado") == "INCOMPLETA"
       and len(invocaciones(EH)) == n1 + 1
       and ((corH.get("brazo_cli") or {}).get("autoprueba_encierro") or {}).get("pasa") is True,
       json.dumps({"rc": rc6, "parada": str(corH.get("parada"))[:140], "estado": r0H.get("estado")}, ensure_ascii=False))
    # la guarda del encierro, por la función (en proceso; nunca ejecuta nada)
    gE = {}

    def g2(nombre, cfg, ens):
        try:
            gE[nombre] = ("admite", CLI.guarda(cfg, ens))
        except CLI.ErrorCLI as ex:
            gE[nombre] = ("niega", str(ex)[:160])

    def con_perfil(nombre, abre):
        f, hf = perfil_ensayo(EH, nombre, abre=abre)
        return dict(cfgH, encierro=dict(cfgH["encierro"], perfil=str(f), perfil_sha256=hf))

    tres = ['(allow file-read* file-write* (subpath "%s"))' % (EH / "codex_home_falso"),
            '(allow file-read* (subpath "%s"))' % (EH / "vacio_cli"),
            '(allow file-read* file-write* (subpath "%s"))' % (EH / "io")]
    (EH / "io2").mkdir()
    (EH / "io" / "cebo2.txt").write_text("CEBO 2\n", encoding="utf-8")
    rcfg = json.loads(json.dumps(CFG_REAL))
    g2("ensayo_tal_cual", cfgH, EH)
    g2("ensayo_perfil_abre_otra_carpeta", con_perfil("p_otra.sb", tres + ['(allow file-read* (subpath "%s"))' % EH]), EH)
    g2("ensayo_io_solo_lectura", con_perfil("p_io_r.sb", tres[:2] + ['(allow file-read* (subpath "%s"))' % (EH / "io")]), EH)
    g2("ensayo_literal_de_lectura", con_perfil("p_lit.sb", tres + ['(allow file-read* (literal "/etc/hosts"))']), EH)
    g2("ensayo_forma_que_no_se_lee", con_perfil("p_rara.sb", tres + ['(allow file-read* (require-any (subpath "/opt")))']),
       EH)
    g2("ensayo_io_distinta_del_perfil", dict(cfgH, encierro=dict(cfgH["encierro"], io=str(EH / "io2"))), EH)
    g2("ensayo_cebo_dentro_de_io", dict(cfgH, encierro=dict(cfgH["encierro"], cebo=str(EH / "io" / "cebo2.txt"),
                                                             cebo_sha256=sha(EH / "io" / "cebo2.txt"))), EH)
    g2("ensayo_sin_encierro", {k: v for k, v in cfgH.items() if k != "encierro"}, EH)
    g2("ensayo_perfil_del_arbol", dict(cfgH, encierro=dict(cfgH["encierro"], perfil=ENC_REAL["perfil"],
                                                            perfil_sha256=ENC_REAL["perfil_sha256"])), EH)
    g2("ensayo_huella_del_perfil_otra", dict(cfgH, encierro=dict(cfgH["encierro"], perfil_sha256="0" * 64)), EH)
    g2("real_tal_cual", rcfg, None)
    g2("real_sin_encierro", {k: v for k, v in rcfg.items() if k != "encierro"}, None)
    g2("real_perfil_de_la_captura", dict(rcfg, encierro=dict(ENC_REAL, perfil=str(N / "captura_cli" /
                                                                                   "codex_encierro_v2.sb"))), None)
    g2("real_huella_del_perfil_otra", dict(rcfg, encierro=dict(ENC_REAL, perfil_sha256="0" * 64)), None)
    g2("real_io_otra_carpeta", dict(rcfg, encierro=dict(ENC_REAL, io=str(VACIO / "c"))), None)
    g2("real_carpeta_de_trabajo_la_vieja", dict(rcfg, directorio_trabajo=str(N / ALIAS / "vacio_cli")), None)
    g2("real_sandbox_exec_otro", dict(rcfg, encierro=dict(ENC_REAL, sandbox_exec="/usr/local/bin/sandbox-exec")), None)
    g2("real_cebo_fuera_del_arbol", dict(rcfg, encierro=dict(ENC_REAL, cebo=cebo_H, cebo_sha256=sha(cebo_H))), None)
    (W / "guarda_encierro.json").write_text(json.dumps(gE, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    espE = {k: "niega" for k in gE}
    espE.update(ensayo_tal_cual="admite", real_tal_cual="admite")
    ok("H7 · la guarda del encierro, por la función (sin ejecutar nada): admite el perfil del ensayo y el real tal cual; niega "
       "un perfil que abre otra carpeta, «io» de sólo lectura, un literal de lectura, una forma que no sabe leer, «io» o la "
       "carpeta de trabajo distintas de las del perfil, el cebo dentro de «io», sin «encierro», el perfil fuera de su sitio "
       "(el del árbol en el ensayo; el de captura_cli en real, aunque tenga la misma huella), otra huella, otro sandbox-exec "
       "y el cebo fuera del árbol",
       {k: v[0] for k, v in gE.items()} == espE,
       json.dumps({k: v[0] + ": " + str(v[1])[:110] for k, v in gE.items()}, ensure_ascii=False, indent=0))

# ------------------------------------------------------------------ Z
di("\n== Z · LO QUE NO SE PUEDE TOCAR ==")
CB_DESPUES = {n: (sha(CB_REAL / n), (CB_REAL / n).stat().st_size) for n in ("tope.json", "con_bedrock.sh", "gasto.jsonl")}
_filas = (CB_REAL / "gasto.jsonl").read_text(encoding="utf-8").splitlines()[CB_FILAS_ANTES:]
_mias = [l for l in _filas if any(x in l for x in (ALIAS, "cli·", "ENSAYO", "ensayo_cli"))]
ok("Z1 · el libro real de Bedrock: tope.json y con_bedrock.sh con el mismo sha256, y ninguna fila nueva de este brazo ni de "
   "un ensayo en gasto.jsonl (filas nuevas de otros, mientras corría: %d)" % (len(_filas) - len(_mias)),
   all(CB_ANTES[n] == CB_DESPUES[n] for n in ("tope.json", "con_bedrock.sh")) and not _mias,
   "; ".join(l[l.find('"motivo"'):][:110] for l in _filas[:4]))
ok("Z2 · tandas/real y tandas/congeladas del árbol del alias, sin cambios (nombres, tamaños y fechas, sin abrir nada: "
   "libro_cli.jsonl, sonda_cli, la S1g real si la hay y lo demás iguales): el ensayo escribe sólo en su carpeta",
   listado_meta(T / "tandas" / "real") == REAL_ARBOL_ANTES
   and listado_meta(T / "tandas" / "congeladas") == CONG_ARBOL_ANTES,
   "%d entradas · %d congeladas" % (len(REAL_ARBOL_ANTES), len(CONG_ARBOL_ANTES)))
if CODEX:
    ok("Z3 · las carpetas reales del encierro (…/vacio-2026-12-14/x e io), sin cambios (nombres, tamaños y fechas): el "
       "ensayo usa las suyas", {n: listado_meta(VACIO / n) for n in ("x", "io")} == VACIO_ANTES,
       json.dumps({n: len(v) for n, v in VACIO_ANTES.items()}))
vivas = []
for p in set(x for x in PIDS_FALSA if x):
    try:
        os.kill(p, 0)
        vivas.append(p)
    except OSError:
        pass
ok("Z4 · ningún proceso de la CLI falsa sigue vivo (%d invocaciones en total)" % len(set(PIDS_FALSA)), not vivas, vivas)

n_ok = sum(1 for _, c in RES if c)
di("\n== RESULTADO: %d de %d · %s ==" % (n_ok, len(RES), datetime.datetime.now().astimezone().strftime("%H:%M:%S %Z")))
(W / "RESULTADO.json").write_text(json.dumps({"alias": ALIAS, "pasan": n_ok, "total": len(RES),
                                              "comprobaciones": [{"nombre": n, "pasa": c} for n, c in RES]},
                                             indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
sys.exit(0 if n_ok == len(RES) else 1)
