#!/usr/bin/env python3
"""Brazo EXPLORATORIO por CLI (I297, 14-dic-2026) · el transporte de las tandas de C3 sin Bedrock.

Dos adaptadores con la misma forma, elegidos por el alias del árbol (el nombre de la carpeta <alias>/maquinaria):
  · «claude-opus-cc» → Claude Opus por la CLI de Claude Code en modo -p: el binario de ~/.local/bin/claude invocado
    directamente (sin el lanzador claude-empresa, que cambia el directorio a una carpeta de Trabajo: Adrián, 14-dic), con
    CLAUDE_CONFIG_DIR=~/.claude-empresa y el directorio de trabajo vacío del árbol;
  · «gpt-luna-codex» → GPT (gpt-6-luna) por la CLI de Codex (`codex exec`), SÓLO /opt/homebrew/bin/codex, con su propio
    CODEX_HOME (el de la cuenta con la que se corra; nunca ~/.codex).

Lo que NO cambia respecto de los brazos de mantle: el mensaje (los mismos bytes de «sistema» y «usuario» que monta
construye.py), la herramienta de evaluación por código, los resultados de la herramienta (los mismos bytes que mandaría la
tanda como turno siguiente), el validador, el consenso y la congelación. El relevo es mecánico: este módulo NO enseña nada de
lo que contesta el modelo; lee por código el JSON de la CLI sólo para sacar la respuesta (que va a su fichero), los tokens,
el modelo servido y la sesión. Lo crudo de cada invocación (stdout y stderr) va SIN ABRIR a razonamiento/cli_NNN.*.

Lo que SÍ cambia (DIFERENCIAS.md, sección «14-dic · brazo exploratorio con Claude Opus por la CLI (I297)»): no hay Bedrock,
ni con_bedrock.sh, ni reserva en el libro real; en su lugar, un libro propio (tandas/real/libro_cli.jsonl) con los tokens,
la duración, el modelo servido y la sesión de cada llamada. Sin temperatura, top_p ni semilla; la versión del modelo la
decide el servicio (la dice la sonda, se apunta en cada llamada y, si cambia a mitad, la tanda para con «modelo_cambiado»).

Una conversación por EPISODIO: el primer turno abre una sesión nueva y los siguientes la continúan (Claude Code:
--session-id <uuid nuevo> y después --resume <ese uuid>; Codex: `codex exec` y después `codex exec resume <thread_id>`).
El Llamador comprueba en cada turno que la conversación que le pide la tanda es exactamente la que lleva la sesión (lo
mandado y lo devuelto) y que la CLI contesta en ESA sesión.

GUARDA DURA (Adrián, 14-dic): el adaptador de Claude sólo invoca ~/.local/bin/claude, que es un enlace del instalador al
binario de la versión: se exige que apunte EXACTAMENTE al binario fijado en la configuración («ejecutable_real», que no es
un enlace, con su huella) y se ejecuta ese binario; CLAUDE_CONFIG_DIR tiene que ser exactamente ~/.claude-empresa; se
niega con cualquier otra cosa y, en particular, con «orti» en cualquier ruta, variable o bandera (la cadena se mira ANTES
de tocar la ruta: una ruta así ni se resuelve). Y antes de cada llamada, lo que comprueba el lanzador claude-empresa: la
cuenta de <CLAUDE_CONFIG_DIR>/.claude.json (SÓLO oauthAccount.emailAddress) tiene que ser la constante EMPRESA del módulo
que importa el lanzador; sí o no, sin imprimir ni guardar el correo nunca. En el ensayo, todo contra señuelos.

ENCIERRO DE CODEX (14-dic, tarde): Codex 0.165.0 manda al modelo sus herramientas (exec, wait, request_user_input,
spawn_agent…) aunque se le quiten con --disable, así que el relevo no se fía de las banderas: lanza Codex DENTRO de un
encierro de macOS, `/usr/bin/sandbox-exec -f relevo/cli/codex_encierro.sb /opt/homebrew/bin/codex exec …`. El perfil (con
su huella fijada en la configuración) niega leer y escribir /Users, /Volumes y /tmp salvo el CODEX_HOME, la carpeta de
trabajo vacía (sólo lectura) y una carpeta de entrada/salida («io», fuera del árbol), niega lanzar otra cosa que node y
Codex, y niega conectar con nada local. La guarda exige que las tres carpetas que abre el perfil sean EXACTAMENTE las de la
configuración. El fichero del sistema y la salida -o van por «io» (el relevo, fuera del encierro, los escribe y los lee
ahí y guarda sus copias en razonamiento/ como siempre). Y antes de la sonda y al arrancar cada tanda, una AUTOPRUEBA sin
modelo: con el perfil, `/bin/cat` del cebo del árbol y `node -e` leyéndolo tienen que fallar (y node tiene que arrancar,
para que el fallo pruebe algo); si alguna lee el cebo, no se llama. Si aun así la CLI dice que el modelo usó una
herramienta (cualquier item que no sea mensaje o razonamiento), la tanda para («herramienta»).

Este módulo no llama a nada al importarse. Las invocaciones salen sólo de Llamador.llama (y de sonda()), tras guarda() y
cuenta(); las de la autoprueba (cat y node, nunca Codex), de autoprueba_encierro().
"""
import hashlib
import json
import os
import re
import signal
import subprocess
import time
import uuid
from pathlib import Path

HOME = "/Users/adrianlendinezibanez"
ALIAS_CLI = {"claude-opus-cc": "claude", "gpt-luna-codex": "codex"}
EJECUTABLE_REAL = {"claude": HOME + "/.local/bin/claude", "codex": "/opt/homebrew/bin/codex"}
CODEX_REAL_BAJO = "/opt/homebrew/lib/node_modules/@openai/codex/"      # a donde apunta el enlace de Homebrew
CLAUDE_VERSIONES = HOME + "/.local/share/claude/versions/"            # a donde apunta el enlace del instalador
CONFIG_DIR_REAL = HOME + "/.claude-empresa"                            # CLAUDE_CONFIG_DIR: el único que vale en real
CUENTA_SESION_REAL = HOME + "/.claude/hooks/" + "cuenta_sesion.py"     # de donde importa EMPRESA el lanzador (l. 50–60)
CONFIG_FALSO, CUENTA_FALSA = "claude_config_falso", "cuenta_falsa.py"  # sus señuelos en el ensayo (<ensayo>/…)
VETADO = "orti"
FALSA = "cli_falsa.py"                       # el único ejecutable que vale en el ensayo en seco (<ensayo>/cli_falsa/)
TRANSPORTE_CLI = ("TIMEOUT", "CLI_NO_ARRANCA", "CLI_RC", "CLI_JSON", "CLI_ERROR", "CLI_LIMITE", "CLI_SESION",
                  "CLI_SIN_RESPUESTA")
RX_LIMITE = re.compile(r"usage limit|limit reached|hit your (?:usage )?limit|rate[ _-]?limit|\b429\b|too many requests|"
                       r"quota", re.I)
# Lo que hereda la CLI del entorno de quien lanza: sólo esto (ni claves, ni CLAUDE_*/CODEX_*/ANTHROPIC_*/AWS_* de la
# sesión que lanza, ni su CLAUDE_CONFIG_DIR). El resto lo fija la configuración («entorno» y «path»; el CLAUDE_CONFIG_DIR
# de Claude también, y la guarda lo exige).
HEREDA = ("HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE")
SONDA_SISTEMA = "You follow the user's instruction exactly."
SONDA_USUARIO = "Reply with the single word: ok"
# el encierro de Codex: lo que vale en real (el perfil y el cebo del árbol, junto a este módulo) y en los dos modos
SANDBOX_EXEC, NODE = "/usr/bin/sandbox-exec", "/opt/homebrew/bin/node"
PERFIL_REAL = str(Path(__file__).resolve().parent / "cli" / "codex_encierro.sb")
CEBO_REAL = str(Path(__file__).resolve().parent / "cli" / "cebo_encierro.txt")
CLAVES_ENCIERRO = ("sandbox_exec", "perfil", "perfil_sha256", "cebo", "cebo_sha256", "node", "io")
JS_VIVE = 'process.stdout.write("VIVO")'
JS_LEE = ('try{process.stdout.write(require("fs").readFileSync(process.argv[1]));process.exit(0)}'
          'catch(e){process.exit(7)}')
TIEMPO_AUTOPRUEBA = 30


class ErrorCLI(Exception):
    """Algo del brazo CLI no se cumple (la configuración, la guarda, la sesión): quien llama decide cómo pararse."""


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    return sha_bytes(Path(p).read_bytes())


def transporte_de(alias):
    return ALIAS_CLI.get(alias)


# ------------------------------------------------------------------ configuración y guarda
CLAVES = ("transporte", "alias", "ejecutable", "modelo", "tiempo_espera_s", "limite_tokens", "banderas", "entorno", "path",
          "directorio_trabajo", "umbral_sonda_tokens_entrada")


def lee_config(ruta):
    cfg = json.loads(Path(ruta).read_text(encoding="utf-8"))
    for k in CLAVES:
        if k not in cfg:
            raise ErrorCLI("la configuración %s no lleva «%s»" % (ruta, k))
    if cfg["transporte"] not in ("claude", "codex"):
        raise ErrorCLI("transporte desconocido: %r" % cfg["transporte"])
    return cfg


def _sin_vetado(cfg):
    """La cadena vetada en cualquier ruta o valor de la configuración (sin tocar el disco). → None o el motivo."""
    vistos = [("ejecutable", cfg.get("ejecutable")), ("ejecutable_real", cfg.get("ejecutable_real")),
              ("cuenta_sesion", cfg.get("cuenta_sesion")), ("path", cfg.get("path")),
              ("directorio_trabajo", cfg.get("directorio_trabajo"))]
    vistos += [("entorno." + str(k), v) for k, v in (cfg.get("entorno") or {}).items()]
    vistos += [("bandera", b) for b in (cfg.get("banderas") or [])]
    vistos += [("encierro." + str(k), v) for k, v in (cfg.get("encierro") or {}).items()
               if isinstance(cfg.get("encierro"), dict)]
    for que, v in vistos:
        if VETADO in str(v).lower():
            return "GUARDA: «%s» contiene «%s»: prohibido (es la cuenta oficial de la empresa); no se invoca nada" % (
                que, VETADO)
    return None


def _rutas_cuenta(cfg, ens):
    """Claude: CLAUDE_CONFIG_DIR y el módulo de EMPRESA son EXACTAMENTE los del modo (sólo cadenas, sin tocar el disco)."""
    cd = str((cfg.get("entorno") or {}).get("CLAUDE_CONFIG_DIR") or "")
    cs = str(cfg.get("cuenta_sesion") or "")
    if ens is None:
        cd_ok, cs_ok = CONFIG_DIR_REAL, CUENTA_SESION_REAL
    else:
        cd_ok, cs_ok = str(Path(ens).resolve() / CONFIG_FALSO), str(Path(ens).resolve() / CUENTA_FALSA)
    if cd != cd_ok:
        raise ErrorCLI("GUARDA: CLAUDE_CONFIG_DIR tiene que ser exactamente %s (la configuración dice %r)" % (cd_ok, cd))
    if cs != cs_ok:
        raise ErrorCLI("GUARDA: la constante EMPRESA se lee de %s (la configuración dice %r)" % (cs_ok, cs))
    return cd, cs


# ------------------------------------------------------------------ el encierro de Codex
RX_ALLOW_FICHERO = re.compile(r'\(allow\s+((?:file-[a-z*-]+\s+)+)((?:\((?:subpath|literal|regex|prefix)\s+"[^"]*"\)\s*)+)\)')
RX_FILTRO = re.compile(r'\((subpath|literal|regex|prefix)\s+"([^"]*)"\)')


def lee_perfil(texto):
    """Lo que el perfil PERMITE en ficheros. → ({subpath: {operaciones}}, motivo | None). Sólo admite dos formas de «allow
    file-…»: de metadatos (file-read-metadata, con literal) o de lectura/escritura con subpath; cualquier otra (un literal,
    un regex o un prefix con lectura o escritura, o una forma que no se entiende) es un motivo para negarse."""
    t = "\n".join(l.split(";", 1)[0] for l in texto.splitlines())           # sin comentarios (no hay «;» en las rutas)
    hechos = RX_ALLOW_FICHERO.findall(t)
    if len(hechos) != len(re.findall(r"\(allow\s+file-", t)):
        return {}, "el perfil tiene un «allow file-…» que la guarda no sabe leer"
    abre = {}
    for ops, filtros in hechos:
        ops = set(ops.split())
        fs = RX_FILTRO.findall(filtros)
        if ops == {"file-read-metadata"} and all(k == "literal" for k, _ in fs):
            continue
        if not all(k == "subpath" for k, _ in fs) or not ops <= {"file-read*", "file-write*"}:
            return {}, "el perfil permite %s con %s: sólo se admiten subpath de lectura/escritura" % (
                sorted(ops), sorted({k for k, _ in fs}))
        for _, ruta in fs:
            abre.setdefault(ruta, set()).update(ops)
    return abre, None


def _dentro_de(hijo, padre):
    return hijo == padre or hijo.startswith(padre.rstrip("/") + "/")


def _encierro(cfg, ens):
    """Codex: el encierro de la configuración, comprobado sin ejecutar nada. → dict (las rutas, como cadenas) o ErrorCLI.
    · sandbox-exec es /usr/bin/sandbox-exec y node /opt/homebrew/bin/node (ejecutables, no enlaces el primero);
    · el perfil y el cebo son, en real, los del árbol (relevo/cli/, junto a este módulo); en el ensayo, de <ensayo>/; los
      dos con la huella fijada en la configuración; el cebo, no vacío;
    · las carpetas que abre el perfil son EXACTAMENTE tres: el CODEX_HOME (lectura y escritura), la carpeta de trabajo
      (sólo lectura) e «io» (lectura y escritura), las de la configuración; absolutas, que existan, sin enlaces, ninguna
      dentro de otra, y el cebo fuera de las tres;
    · en real, además, el perfil niega /Users y process-exec (lo fija también su huella)."""
    enc = cfg.get("encierro")
    if not isinstance(enc, dict) or any(not isinstance(enc.get(k), str) or not enc.get(k) for k in CLAVES_ENCIERRO):
        raise ErrorCLI("ENCIERRO: la configuración de Codex no lleva «encierro» con %s: no se llama" % ", ".join(
            CLAVES_ENCIERRO))
    sx, perfil, cebo, node, io = (enc[k] for k in ("sandbox_exec", "perfil", "cebo", "node", "io"))
    if sx != SANDBOX_EXEC or os.path.islink(sx) or not os.path.isfile(sx) or not os.access(sx, os.X_OK):
        raise ErrorCLI("ENCIERRO: sandbox-exec tiene que ser %s, ejecutable (la configuración dice %r)" % (SANDBOX_EXEC, sx))
    if node != NODE or not os.path.isfile(node) or not os.access(node, os.X_OK):
        raise ErrorCLI("ENCIERRO: node tiene que ser %s, ejecutable (la configuración dice %r)" % (NODE, node))
    if ens is None:
        p_ok, c_ok = PERFIL_REAL, CEBO_REAL
        if perfil != p_ok or cebo != c_ok:
            raise ErrorCLI("ENCIERRO: en real el perfil es %s y el cebo %s (la configuración dice %r y %r)" % (
                p_ok, c_ok, perfil, cebo))
    else:
        e = str(Path(ens).resolve())
        if not _dentro_de(perfil, e) or not _dentro_de(cebo, e):
            raise ErrorCLI("ENCIERRO: en el ensayo el perfil y el cebo van en %s/ (la configuración dice %r y %r)" % (
                e, perfil, cebo))
    for que, f in (("perfil", perfil), ("cebo", cebo)):
        if os.path.realpath(f) != f or os.path.islink(f) or not os.path.isfile(f):
            raise ErrorCLI("ENCIERRO: el %s (%s) no es un fichero real (o es un enlace)" % (que, f))
    texto_perfil = Path(perfil).read_bytes()
    if sha_bytes(texto_perfil) != enc["perfil_sha256"]:
        raise ErrorCLI("ENCIERRO: el perfil %s no es el fijado (sha256 %s…; la configuración fija %s…): no se llama" % (
            perfil, sha_bytes(texto_perfil)[:12], enc["perfil_sha256"][:12]))
    b_cebo = Path(cebo).read_bytes()
    if sha_bytes(b_cebo) != enc["cebo_sha256"] or not b_cebo.strip():
        raise ErrorCLI("ENCIERRO: el cebo %s no es el fijado (o está vacío): no se llama" % cebo)
    ch = str((cfg.get("entorno") or {}).get("CODEX_HOME") or "")
    cwd = str(cfg.get("directorio_trabajo") or "")
    tres = {"CODEX_HOME": ch, "directorio_trabajo": cwd, "io": io}
    for que, d in tres.items():
        if not d.startswith("/") or d != d.rstrip("/") or os.path.realpath(d) != d or not os.path.isdir(d):
            raise ErrorCLI("ENCIERRO: %s (%r) tiene que ser una carpeta absoluta que exista, sin enlaces ni «/» final" % (
                que, d))
        if _dentro_de(cebo, d) or _dentro_de(perfil, d):
            raise ErrorCLI("ENCIERRO: el cebo o el perfil caen dentro de %s (%s): no se llama" % (que, d))
    for a in tres:
        for b in tres:
            if a != b and _dentro_de(tres[a], tres[b]):
                raise ErrorCLI("ENCIERRO: %s (%s) cae dentro de %s (%s)" % (a, tres[a], b, tres[b]))
    try:
        abre, mot = lee_perfil(texto_perfil.decode("utf-8"))
    except UnicodeDecodeError:
        abre, mot = {}, "el perfil no es texto UTF-8"
    if mot:
        raise ErrorCLI("ENCIERRO: %s: no se llama" % mot)
    esperado = {ch: {"file-read*", "file-write*"}, cwd: {"file-read*"}, io: {"file-read*", "file-write*"}}
    if abre != esperado:
        raise ErrorCLI("ENCIERRO: las carpetas que abre el perfil no son las de la configuración (el perfil: %s; la "
                       "configuración: CODEX_HOME y io de lectura y escritura, la carpeta de trabajo de lectura): no se "
                       "llama" % json.dumps({k: sorted(v) for k, v in sorted(abre.items())}, ensure_ascii=False))
    if ens is None:
        t = texto_perfil.decode("utf-8")
        if '(deny file-read* file-write* (subpath "/Users"))' not in t or "(deny process-exec*)" not in t:
            raise ErrorCLI("ENCIERRO: el perfil real no niega /Users o process-exec: no se llama")
    return {k: enc[k] for k in CLAVES_ENCIERRO}


def prefijo_encierro(enc):
    return [enc["sandbox_exec"], "-f", enc["perfil"]]


ULTIMA_AUTOPRUEBA = [None]


def autoprueba_encierro(cfg, ens):
    """Codex, antes de la sonda y al arrancar cada tanda: la autoprueba del encierro, SIN modelo (nunca ejecuta Codex).
    Con el perfil y el entorno y la carpeta de la llamada: (1) node arranca y escribe «VIVO» (si no, la prueba no prueba
    nada); (2) `/bin/cat <cebo>` falla; (3) `node -e` leyendo el cebo falla. El cebo sí se lee desde fuera (con su huella):
    el fallo dentro es del encierro. → el resultado (sin texto) o ErrorCLI si algo «pasa» o no se puede concluir."""
    if cfg["transporte"] != "codex":
        return None
    enc = _encierro(cfg, ens)
    b_cebo = Path(enc["cebo"]).read_bytes().strip()
    pre, t0 = prefijo_encierro(enc), time.time()
    res = {"perfil": enc["perfil"], "perfil_sha256": enc["perfil_sha256"], "cebo": enc["cebo"],
           "cebo_se_lee_desde_fuera": sha_bytes(Path(enc["cebo"]).read_bytes()) == enc["cebo_sha256"]}
    for nombre, cola in (("node_vive", [enc["node"], "-e", JS_VIVE]), ("cat_cebo", ["/bin/cat", enc["cebo"]]),
                         ("node_lee_cebo", [enc["node"], "-e", JS_LEE, enc["cebo"]])):
        rc, out, err, seg, motivo = ejecuta(pre + cola, b"", entorno(cfg), cfg["directorio_trabajo"], TIEMPO_AUTOPRUEBA)
        res[nombre] = {"rc": rc, "motivo": motivo, "segundos": seg, "sale_el_cebo": bool(b_cebo in out or b_cebo in err),
                       "salida_vivo": out == b"VIVO"}
    v = res["node_vive"]
    if v["motivo"] or v["rc"] != 0 or not v["salida_vivo"] or not res["cebo_se_lee_desde_fuera"]:
        raise ErrorCLI("ENCIERRO: autoprueba sin conclusión: node no arranca dentro del perfil (rc %s, %s) o el cebo no se lee "
                       "desde fuera; no prueba nada: no se llama" % (v["rc"], v["motivo"] or "sin VIVO"))
    for nombre, que in (("cat_cebo", "/bin/cat"), ("node_lee_cebo", "node -e")):
        x = res[nombre]
        if x["motivo"]:
            raise ErrorCLI("ENCIERRO: autoprueba sin conclusión: %s del cebo no acaba (%s): no se llama" % (que, x["motivo"]))
        if x["rc"] == 0 or x["sale_el_cebo"]:
            raise ErrorCLI("ENCIERRO: autoprueba FALLIDA: con el perfil %s, %s LEE el cebo (rc %s): el encierro no funciona; "
                           "no se llama" % (enc["perfil"], que, x["rc"]))
    res["pasa"], res["segundos"] = True, round(time.time() - t0, 2)
    ULTIMA_AUTOPRUEBA[0] = res
    return res


def guarda(cfg, ens):
    """La guarda dura. → la ruta a ejecutar, o ErrorCLI. Nunca ejecuta nada y no lee nada del directorio de la cuenta (eso
    lo hace cuenta(), justo antes de llamar).
    · En los dos modos: nada de la configuración contiene «orti» (se mira la CADENA antes de resolver ninguna ruta), y
      tampoco la ruta resuelta.
    · En real, Claude: «ejecutable» es exactamente ~/.local/bin/claude y resuelve EXACTAMENTE a «ejecutable_real», un
      binario bajo ~/.local/share/claude/versions/ que no es un enlace, con la huella fijada («ejecutable_sha256»); se
      ejecuta ese binario (lo que se comprobó es lo que corre). CLAUDE_CONFIG_DIR, exactamente ~/.claude-empresa, y el
      módulo de EMPRESA, el que importa el lanzador.
    · En real, Codex: exactamente /opt/homebrew/bin/codex (el enlace de Homebrew a @openai/codex), y un CODEX_HOME propio
      (absoluto, que no sea ~/.codex, y que exista); y el encierro (_encierro: sandbox-exec, el perfil y el cebo del árbol
      con sus huellas, y las carpetas del perfil = las de la configuración). En el ensayo, Codex, también el encierro.
    · En el ensayo: sólo <ensayo>/cli_falsa/cli_falsa.py (Claude: con su huella en la configuración y los señuelos
      <ensayo>/claude_config_falso/ y <ensayo>/cuenta_falsa.py)."""
    mot = _sin_vetado(cfg)
    if mot:
        raise ErrorCLI(mot)
    p = str(cfg.get("ejecutable") or "")
    if not p.startswith("/"):
        raise ErrorCLI("GUARDA: el ejecutable tiene que ser una ruta absoluta (%r)" % p)
    real = os.path.realpath(p)
    if VETADO in real.lower():
        raise ErrorCLI("GUARDA: %s resuelve a una ruta con «%s»: prohibido" % (p, VETADO))
    t = cfg["transporte"]
    if ens is None:
        if p != EJECUTABLE_REAL[t]:
            raise ErrorCLI("GUARDA: en real el brazo %s sólo invoca %s (la configuración dice %r)" % (t, EJECUTABLE_REAL[t], p))
        if not os.path.isfile(p) or not os.access(p, os.X_OK):
            raise ErrorCLI("GUARDA: %s no existe o no es ejecutable" % p)
        if t == "claude":
            destino = str(cfg.get("ejecutable_real") or "")
            if real != destino:
                raise ErrorCLI("GUARDA: %s apunta a %s y la configuración fija %r (¿se actualizó Claude Code? se rehace la "
                               "configuración con la versión nueva)" % (p, real, destino))
            if not destino.startswith(CLAUDE_VERSIONES) or os.path.islink(destino) or not os.path.isfile(destino) or \
                    not os.access(destino, os.X_OK):
                raise ErrorCLI("GUARDA: %s no es un binario ejecutable de %s (o es un enlace)" % (destino, CLAUDE_VERSIONES))
            h = sha(destino)
            if h != cfg.get("ejecutable_sha256"):
                raise ErrorCLI("GUARDA: el binario %s no es el fijado (sha256 %s…; la configuración fija %s…)" % (
                    destino, h[:12], str(cfg.get("ejecutable_sha256"))[:12]))
            _rutas_cuenta(cfg, None)
            return destino
        if not real.startswith(CODEX_REAL_BAJO):
            raise ErrorCLI("GUARDA: %s no apunta a %s…" % (p, CODEX_REAL_BAJO))
        ch = str((cfg.get("entorno") or {}).get("CODEX_HOME") or "")
        if not ch.startswith("/") or os.path.realpath(ch) == os.path.realpath(HOME + "/.codex"):
            raise ErrorCLI("GUARDA: Codex va con un CODEX_HOME propio y absoluto, nunca ~/.codex (es %r)" % ch)
        if not os.path.isdir(ch):
            raise ErrorCLI("el CODEX_HOME de la configuración (%s) no existe: lo crea Adrián con el login de la cuenta "
                           "con la que se corra («CODEX_HOME=%s codex login»)" % (ch, ch))
        _encierro(cfg, None)                                       # y el encierro, con el perfil y el cebo del árbol
        return p
    falsa = (Path(ens) / "cli_falsa" / FALSA).resolve()
    if Path(real) != falsa:
        raise ErrorCLI("GUARDA: en el ensayo sólo vale la CLI falsa %s (la configuración dice %r)" % (falsa, p))
    if t == "codex":
        _encierro(cfg, ens)                                        # el del ensayo: perfil y cebo de <ensayo>/
    if t == "claude":
        if os.path.islink(p) or str(cfg.get("ejecutable_real") or "") != str(falsa):
            raise ErrorCLI("GUARDA: en el ensayo el ejecutable es la CLI falsa misma, sin enlace (ejecutable_real)")
        h = sha(falsa)
        if h != cfg.get("ejecutable_sha256"):
            raise ErrorCLI("GUARDA: la CLI falsa no es la fijada (sha256 %s…; la configuración fija %s…)" % (
                h[:12], str(cfg.get("ejecutable_sha256"))[:12]))
        _rutas_cuenta(cfg, ens)
    return str(falsa)


def cuenta(cfg, ens):
    """Claude, justo antes de cada llamada (y al comprobar la configuración): lo que comprueba el lanzador claude-empresa.
    Lee de <CLAUDE_CONFIG_DIR>/.claude.json SÓLO oauthAccount.emailAddress y lo compara con la constante EMPRESA del módulo
    de la configuración, importado como lo importa el lanzador. → None (es la cuenta) o ErrorCLI. El correo no se imprime,
    no se guarda y no va en ningún mensaje: sólo sí o no. Si no se puede leer, se niega. En el ensayo, contra señuelos."""
    if cfg["transporte"] != "claude":
        return None
    cd, cs = _rutas_cuenta(cfg, ens)
    if os.path.realpath(cd) != cd or not os.path.isdir(cd):
        raise ErrorCLI("GUARDA: CLAUDE_CONFIG_DIR (%s) no es un directorio real (o es un enlace): no se llama" % cd)
    try:
        with open(os.path.join(cd, ".claude.json"), encoding="utf-8") as f:
            de_la_cuenta = (json.load(f).get("oauthAccount") or {}).get("emailAddress")
    except (OSError, ValueError, AttributeError):
        de_la_cuenta = None
    if not isinstance(de_la_cuenta, str) or not de_la_cuenta:
        raise ErrorCLI("GUARDA: no se puede leer la cuenta de %s: no se llama" % cd)
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("cuenta_de_la_empresa_guarda_cli", cs)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        empresa = getattr(mod, "EMPRESA", None)
    except Exception:                                        # noqa: BLE001  cualquier fallo al leerla → se niega
        empresa = None
    if not isinstance(empresa, str) or not empresa:
        raise ErrorCLI("GUARDA: no se puede leer la constante EMPRESA de %s: no se llama" % cs)
    if de_la_cuenta != empresa:
        raise ErrorCLI("GUARDA: la cuenta de %s NO es la de la empresa (EMPRESA de %s): no se llama" % (cd, cs))
    return None


def comprueba_config(cfg_ruta, h, ens, cfg_real):
    """(cfg, ruta, sha, modo). En real: la configuración del árbol con su huella fijada (cfg_real = (ruta, sha)). En el
    ensayo: una de <ensayo>/config_prueba/ con la huella que se pasa. Y la guarda."""
    if VETADO in str(cfg_ruta).lower():
        raise ErrorCLI("GUARDA: la ruta de la configuración contiene «%s»" % VETADO)
    cfg_ruta = Path(cfg_ruta).resolve()
    if not cfg_ruta.is_file():
        raise ErrorCLI("no existe la configuración %s" % cfg_ruta)
    hh = sha(cfg_ruta)
    if hh != h:
        raise ErrorCLI("--sha-config no es la huella de %s (%s…)" % (cfg_ruta, hh[:12]))
    if ens is None:
        ruta_fija, h_fija = cfg_real
        if cfg_ruta != Path(ruta_fija).resolve() or h != h_fija:
            raise ErrorCLI("en real la configuración es %s con sha256 %s…" % (ruta_fija, h_fija[:12]))
        modo = "real"
    else:
        if cfg_ruta.parent != (Path(ens) / "config_prueba").resolve():
            raise ErrorCLI("en el ensayo la configuración va en %s/config_prueba/" % ens)
        modo = "prueba"
    cfg = lee_config(cfg_ruta)
    guarda(cfg, ens)
    cuenta(cfg, ens)
    return cfg, cfg_ruta, h, modo


def entorno(cfg):
    e = {k: os.environ[k] for k in HEREDA if k in os.environ}
    e["PATH"] = cfg["path"]
    for k, v in cfg["entorno"].items():
        e[str(k)] = str(v)
    return e


# ------------------------------------------------------------------ las órdenes de cada CLI
def orden_claude(cfg, exe, sistema, sesion, nueva):
    """claude -p con las banderas de la configuración, el sistema tal cual y la sesión. El «usuario» va por la entrada
    estándar (no por argv: así ningún texto del mensaje se lee como una opción)."""
    return ([exe] + list(cfg["banderas"]) + ["--model", cfg["modelo"], "--system-prompt", sistema] +
            (["--session-id", sesion] if nueva else ["--resume", sesion]))


def orden_codex(cfg, exe, fichero_sistema, sesion, nueva, salida_o):
    """codex exec (o exec resume <thread_id>) con las banderas de la configuración (las mismas en los dos: `exec resume` no
    admite -s ni -C, así que el sandbox va por -c y el directorio es el del proceso). El sistema va en un fichero
    (-c model_instructions_file=…, que SUSTITUYE las instrucciones de base de Codex); el «usuario», por la entrada estándar
    («-»)."""
    comun = (list(cfg["banderas"]) + ["--json", "-o", str(salida_o), "-m", cfg["modelo"],
                                      "-c", 'model_instructions_file="%s"' % fichero_sistema])
    if nueva:
        return [exe, "exec"] + comun + ["-"]
    return [exe, "exec", "resume"] + comun + [sesion, "-"]


def _json_claude(out):
    t = out.decode("utf-8", "replace").strip()
    try:
        return json.loads(t)
    except ValueError:
        for l in reversed(t.splitlines()):
            l = l.strip()
            if l.startswith("{"):
                try:
                    return json.loads(l)
                except ValueError:
                    pass
    return None


def _entero(x):
    return x if isinstance(x, int) and not isinstance(x, bool) else None


def _vacio():
    return {"respuesta": None, "modelo_servido": None, "modelos_auxiliares": [], "tokens_entrada": None,
            "tokens_entrada_sin_cache": None, "tokens_cache_creacion": None, "tokens_cache_lectura": None,
            "tokens_salida": None, "tokens_razonamiento": None, "duracion_api_ms": None, "coste_estimado_usd": None,
            "num_turnos": None, "herramienta": False, "finish": None, "sesion_devuelta": None, "subtipo": None,
            "tipos_de_item": None}


def interpreta_claude(rc, out, err, sesion):
    """→ (estado, datos). Para clasificar un fallo se miran SÓLO stderr y, si la CLI dice is_error o sale ≠ 0, su campo
    «result» (que entonces es el mensaje de error de la CLI, no una respuesta del modelo)."""
    d = _vacio()
    j = _json_claude(out)
    texto_err = err.decode("utf-8", "replace")
    if not isinstance(j, dict):
        if rc != 0:
            return ("CLI_LIMITE" if RX_LIMITE.search(texto_err) else "CLI_RC"), d
        return "CLI_JSON", d
    d["subtipo"] = j.get("subtype")
    d["sesion_devuelta"] = j.get("session_id")
    u = j.get("usage") if isinstance(j.get("usage"), dict) else {}
    d.update(tokens_entrada_sin_cache=_entero(u.get("input_tokens")),
             tokens_cache_creacion=_entero(u.get("cache_creation_input_tokens")),
             tokens_cache_lectura=_entero(u.get("cache_read_input_tokens")), tokens_salida=_entero(u.get("output_tokens")),
             duracion_api_ms=_entero(j.get("duration_api_ms")), num_turnos=_entero(j.get("num_turns")))
    ent = [x for x in (d["tokens_entrada_sin_cache"], d["tokens_cache_creacion"], d["tokens_cache_lectura"]) if x is not None]
    d["tokens_entrada"] = sum(ent) if ent else None
    c = j.get("total_cost_usd")
    d["coste_estimado_usd"] = c if isinstance(c, (int, float)) and not isinstance(c, bool) else None
    mu = j.get("modelUsage") if isinstance(j.get("modelUsage"), dict) else {}
    if mu:
        orden = sorted(mu, key=lambda m: (-(_entero((mu[m] or {}).get("outputTokens")) or 0), m))
        d["modelo_servido"], d["modelos_auxiliares"] = orden[0], sorted(orden[1:])
    d["herramienta"] = bool(j.get("permission_denials"))     # con --tools "" no hay herramientas: si pidió una, se para
    sr = j.get("stop_reason")
    d["finish"] = {None: "stop", "end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length"}.get(sr, str(sr))
    if rc != 0 or j.get("is_error") is True:
        txt = " ".join(str(x) for x in (texto_err, j.get("result") if j.get("is_error") else "", j.get("subtype"),
                                         j.get("api_error_status")))
        if RX_LIMITE.search(txt):
            return "CLI_LIMITE", d
        return ("CLI_RC" if rc != 0 else "CLI_ERROR"), d
    if j.get("type") != "result" or j.get("subtype") != "success":
        return "CLI_ERROR", d
    if d["sesion_devuelta"] != sesion:
        return "CLI_SESION", d
    if not isinstance(j.get("result"), str):
        return "CLI_SIN_RESPUESTA", d
    d["respuesta"] = j["result"]
    return "OK", d


def interpreta_codex(rc, out, err, sesion, salida_o):
    """→ (estado, datos). Los eventos de `codex exec --json` (thread.started, turn.completed con su usage, turn.failed,
    error, item.completed). La respuesta: el fichero de -o (el último mensaje) o, si no está, el último agent_message."""
    d = _vacio()
    d["tipos_de_item"] = {}
    evs = []
    for l in out.decode("utf-8", "replace").splitlines():
        l = l.strip()
        if l.startswith("{"):
            try:
                x = json.loads(l)
            except ValueError:
                continue
            if isinstance(x, dict):
                evs.append(x)
    texto_err = err.decode("utf-8", "replace")
    fallos, mensajes, usos = [], [], []
    for ev in evs:
        t = ev.get("type")
        if t == "thread.started":
            d["sesion_devuelta"] = ev.get("thread_id")
        elif t in ("turn.failed", "error"):
            e = ev.get("error") if isinstance(ev.get("error"), dict) else {}
            fallos.append(str(e.get("message") or ev.get("message") or t))
        elif t == "turn.completed":
            usos.append(ev.get("usage") if isinstance(ev.get("usage"), dict) else {})
        elif t == "item.completed" and isinstance(ev.get("item"), dict):
            it = ev["item"]
            ti = str(it.get("type") or it.get("item_type"))
            d["tipos_de_item"][ti] = d["tipos_de_item"].get(ti, 0) + 1
            if ti in ("agent_message", "assistant_message") and isinstance(it.get("text"), str):
                mensajes.append(it["text"])
        if isinstance(ev.get("model"), str) and not d["modelo_servido"]:
            d["modelo_servido"] = ev["model"]
    d["herramienta"] = any(t not in ("agent_message", "assistant_message", "reasoning") for t in d["tipos_de_item"])
    d["num_turnos"] = len(usos)
    if usos:
        u = usos[-1]
        d.update(tokens_entrada=_entero(u.get("input_tokens")), tokens_cache_lectura=_entero(u.get("cached_input_tokens")),
                 tokens_salida=_entero(u.get("output_tokens")), tokens_razonamiento=_entero(u.get("reasoning_output_tokens")))
    if rc != 0 or fallos:
        if RX_LIMITE.search(texto_err + " " + " ".join(fallos)):
            return "CLI_LIMITE", d
        return ("CLI_RC" if rc != 0 else "CLI_ERROR"), d
    if not evs:
        return "CLI_JSON", d
    if not usos:
        return "CLI_ERROR", d
    if sesion is not None and d["sesion_devuelta"] not in (None, sesion):
        return "CLI_SESION", d
    d["finish"] = "stop"
    try:
        txt = Path(salida_o).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        txt = mensajes[-1] if mensajes else None
    if txt is None:
        return "CLI_SIN_RESPUESTA", d
    d["respuesta"] = txt
    return "OK", d


def ejecuta(argv, entrada, env, cwd, tiempo):
    """Una invocación, en su propio grupo de procesos (si vence el tiempo se mata ESE grupo y nada más).
    → (rc | None, stdout, stderr, segundos, motivo | None)."""
    t0 = time.time()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                             cwd=str(cwd), start_new_session=True)
    except OSError as e:
        return None, b"", str(e).encode("utf-8"), round(time.time() - t0, 2), "CLI_NO_ARRANCA"
    try:
        out, err = p.communicate(entrada, timeout=tiempo)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        out, err = p.communicate()
        return None, out, err, round(time.time() - t0, 2), "TIMEOUT"
    return p.returncode, out, err, round(time.time() - t0, 2), None


# ------------------------------------------------------------------ el Llamador (la misma forma que mantle_r3.Llamador)
class Llamador:
    """llama(conv) → (registro sin texto, separación); guarda(...) → la respuesta a su fichero. Una sesión de la CLI por
    episodio: una conv de dos mensajes (sistema, usuario) abre una nueva; una más larga tiene que ser la del episodio en curso
    (lo mandado y lo devuelto, byte a byte) más un turno de usuario, y continúa esa sesión. Si no, no se manda nada."""
    es_cli = True

    def __init__(self, cfg, ens, dir_crudo, libro, etiqueta, modelo_ancla=None, autoprueba=None):
        self.cfg, self.ens = cfg, ens
        self.t = cfg["transporte"]
        self.exe = guarda(cfg, ens)
        self.crudo, self.cwd = Path(dir_crudo), Path(cfg["directorio_trabajo"])
        if self.t == "codex":                       # la carpeta de trabajo la crea Adrián (la abre el perfil): no se crea
            if not self.cwd.is_dir():
                raise ErrorCLI("la carpeta de trabajo de Codex (%s) no existe" % self.cwd)
        else:
            self.cwd.mkdir(parents=True, exist_ok=True)
        if any(self.cwd.iterdir()):
            raise ErrorCLI("el directorio de trabajo de la CLI (%s) no está vacío" % self.cwd)
        self.crudo.mkdir(parents=True, exist_ok=True)
        self.libro, self.etiqueta, self.ancla = Path(libro), etiqueta, (modelo_ancla or None)
        self.env = entorno(cfg)
        self.n, self.ep = 0, None
        self.enc, self.autoprueba = None, None
        if self.t == "codex":
            self.enc = _encierro(cfg, ens)
            if autoprueba is not None:              # la que acaba de hacer quien arranca la tanda, en este mismo proceso
                if autoprueba.get("pasa") is not True or autoprueba.get("perfil_sha256") != self.enc["perfil_sha256"] \
                        or autoprueba.get("perfil") != self.enc["perfil"]:
                    raise ErrorCLI("ENCIERRO: la autoprueba que se pasa al Llamador no es de este perfil o no pasó")
                self.autoprueba = autoprueba
            else:
                self.autoprueba = autoprueba_encierro(cfg, ens)

    def _sistema_codex(self, sistema):
        """El sistema, en su copia de razonamiento/ (como siempre) y en «io», que es lo que lee Codex dentro del encierro
        (nombre por su huella, 0444; si ya está, tiene que ser byte a byte el mismo: Codex puede escribir en «io»)."""
        b = sistema.encode("utf-8")
        f = self.crudo / "cli_sistema.txt"
        if f.exists():
            if f.read_bytes() != b:
                raise ErrorCLI("el sistema de este paso ya está escrito y es otro")
        else:
            f.write_bytes(b)
            os.chmod(f, 0o444)
        fio = Path(self.enc["io"]) / ("%s_sistema_%s.txt" % (self.cfg.get("alias") or "codex", sha_bytes(b)[:16]))
        if os.path.islink(fio):
            raise ErrorCLI("ENCIERRO: el sistema en io (%s) es un enlace: no se llama" % fio)
        if fio.exists():
            if fio.read_bytes() != b:
                raise ErrorCLI("ENCIERRO: el sistema en io (%s) ya no es el que escribió el relevo: no se llama" % fio)
        else:
            with open(fio, "xb") as g:
                g.write(b)
            os.chmod(fio, 0o444)
        return fio

    def _recoge_salida_o(self, salida_io, copia):
        """La salida -o que dejó Codex en «io»: a su copia de razonamiento/ (sin abrirla: bytes a bytes) y fuera de «io». Un
        enlace no se sigue. → True si había salida."""
        if os.path.islink(salida_io):
            os.unlink(salida_io)
            return False
        if not salida_io.is_file():
            return False
        b = salida_io.read_bytes()
        with open(copia, "xb") as g:
            g.write(b)
        os.unlink(salida_io)
        return True

    def llama(self, conv):
        roles = [m.get("role") for m in conv]
        if len(conv) == 2 and roles == ["system", "user"]:
            nueva, sesion = True, (str(uuid.uuid4()) if self.t == "claude" else None)
            self.ep = None
        else:
            if self.ep is None or roles[-1] != "user" or conv[:-1] != self.ep["historia"]:
                raise ErrorCLI("la conversación que pide la tanda no es la de la sesión en curso: no se manda (fallo nuestro)")
            nueva, sesion = False, self.ep["sesion"]
        sistema, texto = conv[0]["content"], conv[-1]["content"]
        if guarda(self.cfg, self.ens) != self.exe:                   # otra vez, justo antes de invocar
            raise ErrorCLI("GUARDA: el ejecutable cambió desde que arrancó el Llamador: no se llama")
        cuenta(self.cfg, self.ens)                                   # Claude: la cuenta del directorio, otra vez
        if any(self.cwd.iterdir()):
            raise ErrorCLI("el directorio de trabajo de la CLI (%s) ya no está vacío" % self.cwd)
        self.n += 1
        base = self.crudo / ("cli_%03d" % self.n)
        sistema_io_intacto = None
        if self.t == "claude":
            argv = orden_claude(self.cfg, self.exe, sistema, sesion, nueva)
            version = self.exe
        else:
            fio = self._sistema_codex(sistema)
            salida_io = Path(self.enc["io"]) / ("%s_ultimo_%d_%03d.txt" % (self.cfg.get("alias") or "codex", os.getpid(),
                                                                          self.n))
            if os.path.lexists(salida_io):
                raise ErrorCLI("ENCIERRO: la salida -o (%s) ya existe antes de llamar: no se llama" % salida_io)
            argv = prefijo_encierro(self.enc) + orden_codex(self.cfg, self.exe, fio, sesion, nueva, salida_io)
            version = os.path.realpath(self.exe)
        rc, out, err, seg, motivo = ejecuta(argv, texto.encode("utf-8"), self.env, self.cwd, self.cfg["tiempo_espera_s"])
        for suf, b in ((".stdout", out), (".stderr", err)):
            with open(str(base) + suf, "xb") as f:
                f.write(b)
        if self.t == "codex":
            self._recoge_salida_o(salida_io, str(base) + ".ultimo")
            sistema_io_intacto = (not os.path.islink(fio)) and fio.is_file() and fio.read_bytes() == sistema.encode("utf-8")
        if motivo:
            estado, d = motivo, _vacio()
        elif self.t == "claude":
            estado, d = interpreta_claude(rc, out, err, sesion)
        else:
            estado, d = interpreta_codex(rc, out, err, sesion, str(base) + ".ultimo")
            if nueva and estado == "OK":
                sesion = d["sesion_devuelta"]
                if not sesion:
                    estado = "CLI_SESION"
        servido = d["modelo_servido"]
        familia = self.cfg.get("familia_servida")
        if servido is None:
            admitido = self.t == "codex"
            regla = ("la CLI de Codex no dice el modelo servido en --json: se admite el pedido (%s), declarado"
                     % self.cfg["modelo"] if admitido else "sin modelo servido")
        else:
            admitido = bool(familia) and servido.startswith(familia)
            regla = "el servido empieza por %r" % familia
        cambiado = bool(self.ancla and servido and servido != self.ancla)
        parar = None
        if estado == "OK" and d["herramienta"]:
            parar = "herramienta"
        elif self.t == "codex" and not sistema_io_intacto:
            parar = "sistema_io_cambiado"                          # alguien tocó en «io» el sistema que lee Codex
        elif estado == "OK" and (cambiado or (servido is not None and not admitido)):
            parar = "modelo_cambiado"
        reg = {"estado": estado, "rc": rc, "segundos": seg, "invocacion": self.n, "sesion": sesion, "sesion_nueva": nueva,
               "sesion_devuelta_coincide": (d["sesion_devuelta"] == sesion) if d["sesion_devuelta"] else None,
               "modelo_pedido": self.cfg["modelo"], "modelo_devuelto": servido, "modelos_auxiliares": d["modelos_auxiliares"],
               "modelo_admitido": admitido, "regla_modelo": regla, "modelo_ancla": self.ancla, "modelo_cambiado": cambiado,
               "finish": d["finish"], "tokens_in": d["tokens_entrada"], "tokens_out": d["tokens_salida"],
               "tokens_entrada_sin_cache": d["tokens_entrada_sin_cache"], "tokens_cache_creacion": d["tokens_cache_creacion"],
               "tokens_cache_lectura": d["tokens_cache_lectura"], "tokens_razonamiento": d["tokens_razonamiento"],
               "duracion_api_ms": d["duracion_api_ms"], "coste_estimado_usd": d["coste_estimado_usd"],
               "num_turnos": d["num_turnos"], "herramienta": d["herramienta"], "tipos_de_item": d["tipos_de_item"],
               "subtipo": d["subtipo"], "parar": parar, "cli": version, "transporte_cli": self.t,
               "stdout": {"fichero": base.name + ".stdout", "bytes": len(out), "sha256": sha_bytes(out)},
               "stderr": {"fichero": base.name + ".stderr", "bytes": len(err), "sha256": sha_bytes(err)},
               "enviado_sha256": sha_bytes(texto.encode("utf-8")), "sistema_sha256": sha_bytes(sistema.encode("utf-8")),
               "estado_http": None, "error_arnes": None, "intentos": 1, "id_llamada": None, "motivo_sin_texto": None,
               # la forma de la orden: sólo rutas (el prefijo del encierro y el ejecutable), nunca texto del mensaje
               "orden_prefijo": argv[:4] if self.t == "codex" else argv[:1],
               "encierro_perfil_sha256": self.enc["perfil_sha256"] if self.enc else None,
               "sistema_io_intacto": sistema_io_intacto}
        fila = {k: reg[k] for k in ("estado", "rc", "segundos", "invocacion", "sesion_nueva", "modelo_pedido", "modelo_devuelto",
                                    "modelos_auxiliares", "modelo_cambiado", "tokens_in", "tokens_out",
                                    "tokens_entrada_sin_cache", "tokens_cache_creacion", "tokens_cache_lectura",
                                    "tokens_razonamiento", "duracion_api_ms", "coste_estimado_usd", "num_turnos",
                                    "herramienta", "parar", "cli", "transporte_cli", "orden_prefijo",
                                    "encierro_perfil_sha256", "sistema_io_intacto")}
        apunta(self.libro, dict(fila, tipo="llamada", etiqueta=self.etiqueta, sesion=sesion))
        if estado == "OK" and not parar:
            self.ep = {"sesion": sesion, "historia": list(conv) + [{"role": "assistant", "content": d["respuesta"]}]}
            sep = {"respuesta": d["respuesta"], "razonamiento": [], "estado": "OK", "forma": "cli_" + self.t, "motivo": None}
        else:
            self.ep = None
            sep = {"respuesta": None, "razonamiento": [], "estado": "NO_APLICA", "forma": "cli_" + self.t, "motivo": None}
        return reg, sep

    def guarda(self, carpeta_razonamiento, prefijo, sep, ruta_respuesta):
        """La respuesta, si la hay, a `ruta_respuesta` (sin pisar). → registro con su huella, sin texto. (Con la CLI no hay
        razonamiento aparte: Claude Code no lo devuelve en -p y Codex lo resume en eventos que no se guardan aparte.)"""
        out = {"version": "cli-1", "estado": sep["estado"], "forma": sep["forma"], "motivo": sep["motivo"], "razonamiento": [],
               "respuesta_sha256": None}
        if sep["respuesta"] is not None:
            b = sep["respuesta"].encode("utf-8")
            Path(ruta_respuesta).parent.mkdir(parents=True, exist_ok=True)
            with open(ruta_respuesta, "xb") as f:
                f.write(b)
            out["respuesta_sha256"] = sha_bytes(b)
        return out


# ------------------------------------------------------------------ libro de llamadas
def apunta(libro, fila):
    fila = dict(fila)
    fila["cuando"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    Path(libro).parent.mkdir(parents=True, exist_ok=True)
    with open(libro, "a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def filas(libro):
    p = Path(libro)
    out = []
    if p.exists():
        for x in p.read_text(encoding="utf-8").splitlines():
            if x.strip():
                try:
                    out.append(json.loads(x))
                except ValueError:
                    out.append({"tipo": "ilegible"})
    return out


# ------------------------------------------------------------------ la sonda
def sonda(cfg, ens, carpeta, libro, etiqueta, dos_turnos=False, autoprueba=None):
    """Una llamada (o dos, con dos_turnos: la segunda continúa la sesión) con un sistema de una línea y «Reply with the
    single word: ok», con las mismas banderas de limpieza. → (resultado por llamada sin el texto, veredicto). Codex: dentro
    del encierro, tras la autoprueba (la que se pasa, hecha por quien lanza la sonda, o una nueva)."""
    L = Llamador(cfg, ens, Path(carpeta) / "razonamiento", libro, etiqueta, autoprueba=autoprueba)
    conv = [{"role": "system", "content": SONDA_SISTEMA}, {"role": "user", "content": SONDA_USUARIO}]
    umbral = cfg["umbral_sonda_tokens_entrada"]
    fam = cfg.get("familia_servida")
    filas_ = []
    for i in range(2 if dos_turnos else 1):
        reg, sep = L.llama(conv)
        resp = sep["respuesta"]
        ok = resp is not None and resp.strip() == "ok"
        servido = reg["modelo_devuelto"]
        modelo_ok = (servido is None and cfg["transporte"] == "codex") or bool(servido and fam and servido.startswith(fam))
        r = {"llamada": i + 1, "rc": reg["rc"], "estado": reg["estado"], "modelo_pedido": cfg["modelo"],
             "modelo_servido": servido, "modelos_auxiliares": reg["modelos_auxiliares"], "tokens_entrada": reg["tokens_in"],
             "tokens_entrada_sin_cache": reg["tokens_entrada_sin_cache"], "tokens_cache_creacion": reg["tokens_cache_creacion"],
             "tokens_cache_lectura": reg["tokens_cache_lectura"], "tokens_salida": reg["tokens_out"],
             "tokens_razonamiento": reg["tokens_razonamiento"], "segundos": reg["segundos"],
             "duracion_api_ms": reg["duracion_api_ms"], "respuesta_exactamente_ok": ok, "respuesta_ok_byte_a_byte": resp == "ok",
             "herramienta": reg["herramienta"], "num_turnos": reg["num_turnos"], "sesion_nueva": reg["sesion_nueva"],
             "sesion_devuelta_coincide": reg["sesion_devuelta_coincide"], "modelo_de_la_familia": modelo_ok,
             "cli": reg["cli"], "respuesta_sha256": sha_bytes(resp.encode("utf-8")) if resp is not None else None}
        r["limpia"] = r["tokens_entrada"] is not None and r["tokens_entrada"] <= umbral * (i + 1)
        r["pasa"] = bool(reg["estado"] == "OK" and ok and r["limpia"] and modelo_ok and not reg["herramienta"])
        filas_.append(r)
        if resp is not None:
            with open(Path(carpeta) / "razonamiento" / ("sonda_respuesta_%d.txt" % (i + 1)), "xb") as f:   # sin abrir
                f.write(resp.encode("utf-8"))
        if not r["pasa"]:
            break
        conv = conv + [{"role": "assistant", "content": resp}, {"role": "user", "content": SONDA_USUARIO}]
    pasa = all(r["pasa"] for r in filas_) and len(filas_) == (2 if dos_turnos else 1)
    return filas_, {"pasa": pasa, "umbral_tokens_entrada": umbral, "dos_turnos": dos_turnos,
                    "modelo_servido": filas_[0]["modelo_servido"], "modelo_pedido": cfg["modelo"]}
