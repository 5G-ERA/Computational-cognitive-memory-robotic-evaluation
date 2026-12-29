#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md las secciones 10 y 11 (14-dic, I297): los brazos EXPLORATORIOS por CLI, «claude-opus-cc» (Claude
Code, `claude -p`: el binario de ~/.local/bin/claude con CLAUDE_CONFIG_DIR=~/.claude-empresa, sin el lanzador claude-empresa)
y «gpt-luna-codex» (`codex exec`, desde la tarde del 14-dic dentro del encierro de sandbox-exec, con su propio código).
Reescribe desde «## 10. » hasta el
final y deja intacto lo anterior (no relee el árbol de qwen3-235b, que hoy cambia otro agente). Sólo código y metadatos.
OJO: escribe_diferencias.py reescribe el fichero entero sin estas secciones; si se vuelve a correr, correr éste después.
    escribe_diferencias_cli.py"""
import difflib, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import huellas as H                     # noqa: E402  (H.arbol: sha256 y metadatos; las rutas vetadas sólo se anotan)
N = Path(__file__).resolve().parent.parent
D = N / "DIFERENCIAS.md"
DS = N / "deepseek-v3.2" / "maquinaria"
A = {"claude-opus-cc": N / "claude-opus-cc" / "maquinaria", "gpt-luna-codex": N / "gpt-luna-codex" / "maquinaria"}
CAMBIADOS = ["relevo/mantle_r3.py", "tandas/lanza_tanda_c3.py"]
NUEVOS = ["relevo/cli_r3.py", "relevo/cli/config_cli_%s.json"]
NUEVOS_CODEX = ["relevo/cli/codex_encierro.sb", "relevo/cli/cebo_encierro.txt"]       # el encierro (14-dic, tarde)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ultimo(alias):
    ds = sorted((N / alias).glob("ensayo_cli_*"))
    return (ds[-1], json.loads((ds[-1] / "RESULTADO.json").read_text(encoding="utf-8"))) if ds else (None, None)


s = D.read_text(encoding="utf-8")
corte = s.find("\n## 10. ")
s = (s if corte < 0 else s[:corte]).rstrip("\n") + "\n"
o = []
w = o.append
w("""
## 10. 14-dic · brazo exploratorio con Claude Opus por la CLI (I297)

Árbol `claude-opus-cc/maquinaria/`, copiado del de deepseek-v3.2 (sin `tandas/real/S*/` ni `tandas/congeladas/`) y con el
transporte cambiado: en vez de Bedrock, **Claude Code en modo `-p`** con la cuenta de `~/.claude-empresa` (decisión de
personas, I297). Desde las 16:20 del 14-dic (Adrián) **no pasa por el lanzador `claude-empresa`**, que cambia el directorio de
trabajo a una carpeta de Trabajo: se invoca directamente el binario al que apunta `~/.local/bin/claude`, con
`CLAUDE_CONFIG_DIR=~/.claude-empresa` y el directorio vacío del árbol, y el adaptador hace él mismo la comprobación de cuenta
que hacía el lanzador. El brazo es **EXPLORATORIO** y así se declara: no entra en la comparación del preregistro con los brazos de
Bedrock. Relevo mecánico y ciego: los mismos bytes de S1g (`mensaje_sha b702ccc9…`), la herramienta de evaluación corrida por
código y el mismo validador; las respuestas van a ficheros que nadie abre; sólo salen códigos, recuentos y huellas.

### Lo que NO es igual que en los brazos de Bedrock

| | brazos de Bedrock (deepseek-v3.2, qwen3-235b) | claude-opus-cc (CLI) |
|---|---|---|
| Transporte | HTTP a bedrock-mantle por `con_bedrock.sh` | un proceso `claude -p` por turno (el binario de `~/.local/bin/claude`, con `CLAUDE_CONFIG_DIR=~/.claude-empresa`), cuenta de suscripción |
| Temperatura, top_p, semilla | temperature 1 y top_p 1 en la petición; sin semilla | **sin control**: la CLI no los expone; los que use el servicio |
| Versión del modelo | id fijo de Bedrock | **sin fijar**: se pide el alias `opus`; el id servido lo dice la sonda y cada llamada (`modelUsage`); si cambia a mitad, la tanda PARA (`modelo_cambiado`) |
| Mensaje de sistema | el «sistema» de S1g en la petición | el «sistema» byte a byte por `--system-prompt`, pero **dentro del arnés de Claude Code**, que puede añadir lo suyo (recordatorios, entorno): sin comprobar; se mide a ciegas por los tokens de entrada de la sonda |
| Historia | el relevo reenvía la conversación entera en cada petición | la guarda la CLI: `--session-id <uuid nuevo>` en el turno 1 y `--resume <uuid>` después; el relevo manda sólo el mensaje nuevo (el resultado de la herramienta) por la entrada estándar y comprueba que su copia de la conversación casa con la que espera |
| Razonamiento | reasoning_effort high (deepseek) / sin él (qwen, variante) | `--effort medium` (decisión de Adrián, 14-dic: «opus en modo medio») |
| Tope de salida | limite_tokens 65536 | `CLAUDE_CODE_MAX_OUTPUT_TOKENS=65536` (que la CLI lo respete: sin comprobar) |
| Reserva y tope en dólares | reserva por tanda contra `tope.json`; filas en `gasto.jsonl` | **ninguna**: ni `con_bedrock.sh`, ni clave, ni reserva, ni el libro real; un libro propio `tandas/real/libro_cli.jsonl` (inicio, llamadas con tokens, duración y modelo servido) |
| Límite | el tope de gasto | **el límite de uso de la suscripción**: si salta, `transporte_CLI_LIMITE` y el episodio acaba como con un TIMEOUT |
| Tiempo por llamada, reintentos | 1800 s, 0 | 1800 s, 0 (se mata el grupo de procesos de la CLI al vencer) |
| Copias de las respuestas | sólo en `real/` del árbol | también en el almacén de sesiones de la CLI: `~/.claude-empresa/projects/<el directorio vacio_cli del árbol, codificado>/<session_id>.jsonl` (el formato exacto del nombre, sin comprobar), fuera de esta carpeta: nadie las abre |

### La guarda del ejecutable (orden de Adrián: «PROHIBIDO usar `claude-orti`»)

`relevo/cli_r3.guarda` y `relevo/cli_r3.cuenta` corren en `autoriza`, en `sonda`, en `llama` y otra vez antes de CADA llamada.
Se niegan (rc 3, «GUARDA»; a mitad de tanda, la tanda para) si:
- «orti» aparece en la ruta de la configuración, el ejecutable, su ruta real, el módulo de EMPRESA, el PATH, el directorio de
  trabajo, cualquier variable del entorno o cualquier bandera;
- en real, el ejecutable no es exactamente `~/.local/bin/claude`, o no apunta EXACTAMENTE al binario fijado en la
  configuración (`ejecutable_real`, hoy `~/.local/share/claude/versions/2.1.346`: un Mach-O que no es un enlace) con su huella
  (`ejecutable_sha256`); se ejecuta ese binario, el que se comprobó. `~/.local/bin/claude` **es un enlace** (medido): la orden
  decía «no un enlace», y lo que no es un enlace es su destino. Si Claude Code se actualiza, el enlace cambia y la guarda se
  niega hasta rehacer la configuración;
- `CLAUDE_CONFIG_DIR` no es exactamente `~/.claude-empresa` (cadena, y al llamar, ruta real sin enlaces);
- antes de cada llamada, la cuenta de `~/.claude-empresa/.claude.json` (SÓLO `oauthAccount.emailAddress`) no es la constante
  `EMPRESA` del módulo que importa el lanzador (`~/.claude/hooks/cuenta_sesion.py`), o no se puede leer. Sí o no: el correo no
  se imprime, no se guarda y no va en ningún mensaje.
En el ensayo, todo contra señuelos (la CLI falsa con su huella, un `CLAUDE_CONFIG_DIR` falso con su `.claude.json` y un módulo
falso con `EMPRESA`); la cuenta real no se lee nunca en el ensayo.

### Banderas y entorno (configuración `relevo/cli/config_cli_claude-opus-cc.json`)

`-p --output-format json --tools "" --strict-mcp-config --disallowedTools "mcp__*" --safe-mode --restricted
--disable-slash-commands --system-prompt-snapshot on --effort medium --model opus --system-prompt <sistema>` y `--session-id` /
`--resume`; directorio de trabajo `~/Documents/_agentes/vacio-2026-12-14/c` (vacío y de nombre neutro: el arnés le pasa la ruta al modelo); entorno por lista permitida
(HOME, USER, LOGNAME, TMPDIR, LANG, LC_*, PATH) más `CLAUDE_CONFIG_DIR=~/.claude-empresa`, `DISABLE_AUTOUPDATER`,
`DISABLE_AUTO_COMPACT`, `CLAUDE_CODE_DISABLE_{AUTO_MEMORY, CLAUDE_MDS,
GIT_INSTRUCTIONS, ATTACHMENTS, TERMINAL_TITLE, FAST_MODE, NONESSENTIAL_TRAFFIC}=1`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS=65536`,
`NO_COLOR=1`. `--bare` no vale (pide ANTHROPIC_API_KEY); `--no-session-persistence` no se usa (rompe `--resume`).

**Sin comprobar** (sólo por lectura de la ayuda y de la documentación; se mide a ciegas con los tokens de entrada de la sonda,
umbral 700 por llamada desde el 14-dic, decidido por Adrián tras medir en una captura local que el arnés añade unos 590 tokens fijos: identidad, recordatorio con el correo de la cuenta y bloque de entorno): que `--safe-mode` + `--restricted` dejen fuera hooks, CLAUDE.md, memoria, skills y plugins
del directorio de la cuenta; que `--system-prompt` reemplace TODO el prompt de Claude Code (sin la sección de entorno); que
`--resume` conserve el mismo `session_id` (si no, `CLI_SESION`); que `usage` sea por turno y no acumulado; que el arnés no
inserte recordatorios de sistema entre turnos.

**Lo que hacía el lanzador y ya no pasa**: cambiar el directorio de trabajo a una carpeta de Trabajo (por eso se deja). **Lo
que el adaptador no repite**: el lanzador exige su hook de ámbito en `~/.claude-empresa/settings.json`; `--restricted` y
`--safe-mode` dejan fuera ese fichero y los hooks en estas sesiones (sin herramientas, ese hook no tendría nada que parar).
Tampoco siembra `~/.claude-empresa/.claude.json` si falta: si falta, la comprobación de cuenta se niega. Sin comprobar: que
importar el módulo de EMPRESA (como lo hace el lanzador) funcione desde el relevo y no tenga efectos al importarse.

## 11. 14-dic · brazo exploratorio con GPT (gpt-6-luna) por la CLI de Codex (I297)

Árbol `gpt-luna-codex/maquinaria/` con su propia configuración y, desde la tarde del 14-dic, **su propio código**: el encierro
de Codex (abajo) está sólo en este árbol, así que `relevo/cli_r3.py`, `relevo/mantle_r3.py` y `tandas/lanza_tanda_c3.py` ya no
son los mismos bytes que en `claude-opus-cc` (que tiene una tanda real y no se ha tocado: huellas al final; el diff exacto
entre los dos árboles, abajo). Cuenta GRATUITA de ChatGPT con «Luna»; modelo `gpt-6-luna` con
`model_reasoning_effort="xhigh"`. Además de todo lo de la tabla de arriba (sin temperatura ni semilla, sin versión fija, sin
reserva, límite de la cuenta):

- **Modelo servido**: los eventos de `codex exec --json` no lo dicen; se registra «None» y se admite declarado. No se puede
  detectar un cambio de modelo a mitad.
- **Por qué un encierro** (medido el 14-dic sin modelo, en una captura local del coordinador, `captura_cli/`): Codex 0.165.0
  manda al modelo sus herramientas en un elemento `additional_tools` de la entrada —functions (exec, wait,
  request_user_input, request_user_input_async), clock (sleep), collaboration (spawn_agent…)— y
  `--disable shell_tool/unified_exec/multi_agent/code_mode_host/sleep_tool` sólo quita `sleep`. Las banderas no bastan.
- **El encierro**: la orden real es `/usr/bin/sandbox-exec -f relevo/cli/codex_encierro.sb /opt/homebrew/bin/codex exec …`.
  El perfil (copia exacta de `captura_cli/codex_encierro_v2.sb`, sha256 `39d2346a…`, 0444, fijado en la configuración; el
  coordinador lo probó con `sandbox-exec`) niega leer y escribir `/Users`, `/Volumes` y `/tmp` salvo `~/.codex-luna` (lectura
  y escritura), la carpeta de trabajo `~/Documents/_agentes/vacio-2026-12-14/x` (vacía, nombre neutro, sólo lectura) y la de
  entrada/salida `~/Documents/_agentes/vacio-2026-12-14/io` (lectura y escritura); niega lanzar otra cosa que `/usr/bin/env`,
  node, `codex.js` y el binario nativo de Codex; niega sockets Unix (salvo mDNSResponder) y localhost. Sí deja salir a
  internet (el servicio lo necesita).
- **La guarda, además**: `/usr/bin/sandbox-exec` existe y es ese; el perfil y el cebo (`relevo/cli/cebo_encierro.txt`, 0444)
  son los del árbol, con sus huellas fijadas en la configuración; las carpetas que ABRE el perfil (leídas del propio perfil)
  son EXACTAMENTE el `CODEX_HOME`, la carpeta de trabajo y «io» de la configuración, con esos permisos —un literal, un regex
  o un prefix de lectura o escritura, o una forma de «allow file-…» que no sabe leer, se niega—; las tres existen, sin enlaces
  ni «/» final, ninguna dentro de otra, y el cebo y el perfil fuera de ellas; en real, el perfil niega `/Users` y
  `process-exec`. Corre en `autoriza`, `sonda`, `llama` y antes de CADA llamada.
- **La autoprueba** (sin modelo; nunca ejecuta Codex): antes de la sonda (antes de escribir su autorización) y al arrancar cada
  tanda (en `llama`, antes de la fila de inicio, y otra vez en la orden interna, antes de crear la carpeta de salida), con el
  perfil y con el mismo entorno y la misma carpeta que la llamada: node tiene que arrancar dentro y escribir «VIVO» (si no, la
  prueba no prueba nada); `/bin/cat <cebo>` y `node -e` leyendo el cebo tienen que fallar sin que el cebo salga; el cebo sí se
  lee desde fuera, con su huella. Si alguna lee el cebo, o no se puede concluir, no se llama (rc 3, «ENCIERRO: autoprueba
  …»). El resultado (códigos, sin texto) va al libro (filas «sonda» e «inicio»), a `sonda.json` y a `corrida.json`. Con el
  perfil real, el 14-dic: node 0 y «VIVO», `cat` 71 (exec denegado), node leyendo el cebo 7 (EPERM).
- **Sistema y salida por «io»**: el relevo corre FUERA del encierro. El «sistema» lo escribe en «io»
  (`gpt-luna-codex_sistema_<sha16>.txt`, 0444; si ya está, tiene que ser byte a byte el mismo) y guarda su copia en
  `razonamiento/cli_sistema.txt` como siempre; va por `-c model_instructions_file="…"`, que sustituye a las instrucciones de
  serie. La salida `-o` va a «io» (`gpt-luna-codex_ultimo_<pid>_<n>.txt`, que no puede existir antes) y el relevo la pasa sin
  abrirla a `razonamiento/cli_NNN.ultimo` y la borra de «io» (un enlace no se sigue). Como Codex sí puede escribir en «io»,
  tras cada llamada se mira que el sistema siga intacto; si no, la tanda PARA (`sistema_io_cambiado`). En «io» quedan los
  ficheros de sistema (uno por sistema distinto) y los dos que dejó el coordinador en sus pruebas.
- **Lo que añade Codex al mensaje**: su contexto de entorno (directorio, fecha), su mensaje de permisos y las definiciones de
  `additional_tools`. Umbral de la sonda: **5000 tokens de entrada por llamada** (medido 4617 en la captura local): **a
  confirmar por Adrián**. Las sondas reales que ya hay en `tandas/real/sonda_cli/` son de la configuración anterior (otra
  huella): no valen para llamar; hace falta una sonda nueva con ésta.
- **Historia**: `codex exec … -` en el turno 1 (el id del hilo sale de `thread.started`) y `codex exec resume … <id> -` después;
  el texto final por `-o` y por el último `agent_message`; los tokens por `turn.completed`.
- **Aislamiento**: un `CODEX_HOME` propio (`~/.codex-luna`) para no cargar `~/.codex` (AGENTS.md, hooks.json, config.toml,
  memorias): no hace falta envolver en `<task>` y los bytes del mensaje no cambian. Lo creó Adrián con el login de la cuenta
  gratuita (14-dic; la guarda sólo mira que exista y no lo abre). Banderas: `--skip-git-repo-check --ignore-user-config
  --ignore-rules --strict-config`, `sandbox_mode="read-only"`, `approval_policy="never"`, `web_search="disabled"`,
  `history.persistence="none"`, `analytics.enabled=false`, `check_for_update_on_startup=false`, skills fuera, y `--disable` de
  shell_tool, unified_exec, view_image, multi_agent, apps, goals, hooks, memories, remote_plugin y shell_snapshot.
- **Detección, además del encierro**: si en los eventos aparece cualquier item que no sea mensaje o razonamiento (por ejemplo
  una llamada a exec, aunque el encierro la haga fallar), la tanda PARA («herramienta»).
- **Copias de las respuestas**: Codex guarda el hilo en `~/.codex-luna/sessions` (hace falta para `resume`).
- **Sin comprobar / lo que el encierro no cierra**: que Codex real funcione con el modelo dentro del encierro (el coordinador
  comprobó que arranca y construye la misma petición, con la variante `_captura` que permite localhost; contra el servicio
  real, no); que el modelo no intente usar las herramientas (si lo hace, se para, después). Dentro del encierro una
  herramienta podría todavía leer y escribir `~/.codex-luna` (con el login de la cuenta) y escribir en «io», y **node está
  permitido** (Codex lo necesita): si la herramienta exec de Codex pudiera lanzar node directamente, sin shell (sin
  comprobar), correría JavaScript con red hacia fuera; la autoprueba sólo prueba que node no lee el cebo. `sandbox-exec` está marcado como obsoleto por Apple: tras
  una actualización de macOS la autoprueba lo vería en la parte de ficheros, no en la de red.

### Ficheros, frente al árbol de deepseek-v3.2
""")
for alias, t in A.items():
    w("\n**%s**\n" % alias)
    for r in NUEVOS + (NUEVOS_CODEX if alias == "gpt-luna-codex" else []):
        r = r % alias if "%s" in r else r
        w("- añadido `%s` · sha256 `%s`" % (r, sha(t / r)))
    for r in CAMBIADOS:
        w("- cambiado `%s` · sha256 `%s` (deepseek-v3.2: `%s`)" % (r, sha(t / r), sha(DS / r)))
w("\nFuera de los árboles: `herramientas/cli_falsa.py` (la CLI falsa del ensayo, sha256 `%s`), `ensayo_cli.py` (el guion del "
  "ensayo, sha256 `%s`), `herramientas/huellas_arbol.py` (las huellas de un árbol, sha256 `%s`) y este "
  "`herramientas/escribe_diferencias_cli.py`." % (sha(N / "herramientas" / "cli_falsa.py"), sha(N / "ensayo_cli.py"),
                                                  sha(N / "herramientas" / "huellas_arbol.py")))
for r in CAMBIADOS:
    a = (DS / r).read_text(encoding="utf-8").splitlines()
    b = (A["claude-opus-cc"] / r).read_text(encoding="utf-8").splitlines()
    dif = list(difflib.unified_diff(a, b, "deepseek-v3.2/maquinaria/" + r, "claude-opus-cc/maquinaria/" + r, lineterm="", n=2))
    w("\n<details><summary><code>%s</code>: claude-opus-cc, diff exacto contra deepseek-v3.2 (%d líneas)</summary>\n\n```diff"
      % (r, len(dif)))
    o.extend(dif)
    w("```\n\n</details>")
w("\nY `gpt-luna-codex` frente a `claude-opus-cc` (desde el encierro, 14-dic tarde; los dos árboles eran iguales en código):")
for r in ["relevo/cli_r3.py"] + CAMBIADOS:
    a = (A["claude-opus-cc"] / r).read_text(encoding="utf-8").splitlines()
    b = (A["gpt-luna-codex"] / r).read_text(encoding="utf-8").splitlines()
    dif = list(difflib.unified_diff(a, b, "claude-opus-cc/maquinaria/" + r, "gpt-luna-codex/maquinaria/" + r, lineterm="", n=2))
    w("\n<details><summary><code>%s</code>: gpt-luna-codex, diff exacto contra claude-opus-cc (%d líneas)</summary>\n\n```diff"
      % (r, len(dif)))
    o.extend(dif)
    w("```\n\n</details>")
w("\n### Ensayo en seco (`ensayo_cli.py ALIAS`, CLI falsa, sin ningún modelo ni cuenta, sin servidores ni red)\n")
for alias in A:
    d, res = ultimo(alias)
    if d:
        w("- %s: **%d de %d** comprobaciones, carpeta `%s/` (SALIDA.txt, ORDENES.jsonl, logs/, real_solo_lectura.json, "
          "guarda.json%s), guion `ensayo_cli.py` %s" % (
              alias, res["pasan"], res["total"], d.relative_to(N),
              ", guarda_encierro.json" if (d / "guarda_encierro.json").exists() else "",
              "de ahora" if d.stat().st_mtime >= (N / "ensayo_cli.py").stat().st_mtime else
              "ANTERIOR al del encierro (no se ha vuelto a correr: escribiría en su árbol, que ya tiene una tanda real)"))
w("""
Qué recorre: (00) las entradas de S1g por sus huellas; (0) en REAL y sólo leyendo: alias, transporte, modelo, configuración
fijada, la guarda real sin ejecutar nada y sin leer la cuenta (Claude: `~/.local/bin/claude` → el binario fijado; Codex:
`/opt/homebrew/bin/codex` con el encierro), el
mensaje `b702ccc9…`, anclas, clave `cli·ALIAS·C3S1g·E0/E1`, libro y carpeta de sondas (ya no se mira la sonda vigente: en el
árbol puede haber sondas reales y no se abren); Codex: (0e) la AUTOPRUEBA REAL del encierro con el perfil del árbol (sólo
`/bin/cat` y node; nunca Codex) y (0f) la orden real que montaría el Llamador, sin ejecutarla; (0') la clasificación de la salida
(una respuesta que dice «rate limit» no es un límite); (A) sondas (no «ok» → rc 6 sin imprimir el texto; sucia por tokens;
de dos turnos; buena) y S1g E0 → CONGELADA, con 5 sesiones nuevas, el cuerpo exacto sistema/usuario/turnos (usuario por la
entrada estándar; resultado de la herramienta con la huella de `episodio_1_herramienta_1.json`), las banderas, el entorno por
lista y el directorio vacío; la autorización no se reusa; la guarda con «orti» en ejecutable, PATH, entorno y directorio (rc 3,
ninguna invocación) y la guarda en proceso; (B) PENDIENTE_E1 y autoriza E1; (C) rc ≠ 0, JSON roto y TIMEOUT a mitad de
episodio (la CLI colgada se mata por su grupo); (D) límite de uso → `transporte_CLI_LIMITE`; (E, Claude) el modelo servido
cambia → PARA, INCOMPLETA; (F) una herramienta → PARA; (G, Claude) la cuenta contra señuelos: otro `CLAUDE_CONFIG_DIR` (aunque
lleve la misma cuenta), otro correo, `.claude.json` ilegible, módulo sin `EMPRESA` y ejecutable con otra huella → rc 3 sin
invocar; `llama` con otra cuenta → rc 3 antes de empezar; la cuenta cambia a mitad de tanda → la llamada siguiente se niega,
la tanda para (rc 5) e INCOMPLETA; los correos de señuelo no aparecen en ninguna salida, registro ni log; (H, Codex) el
ENCIERRO con un perfil de ensayo (la CLI falsa es Python y con el perfil real no arrancaría: «allow default» y sólo se niega
leer el cebo, con las mismas tres carpetas abiertas): en cada llamada la orden es `sandbox-exec -f <perfil> <ejecutable>`,
la CLI falsa no puede leer el cebo y sí un control (corrió dentro), sistema y `-o` por «io» y sus copias en razonamiento/; la
autoprueba pasó antes de cada sonda y al arrancar la tanda; un perfil PERMISIVO con su huella fijada → la sonda y `llama` se
niegan (rc 3, «autoprueba FALLIDA … LEE el cebo») sin escribir ni invocar nada; el perfil cambiado tras la sonda → rc 3; el
sistema tocado en «io» a mitad → PARA, INCOMPLETA; y 18 casos de la guarda del encierro por la función (`guarda_encierro.json`);
(Z) `tope.json` y `con_bedrock.sh` reales iguales y ninguna fila de este brazo en `gasto.jsonl`; `tandas/real` del árbol sin
tocar (nombres, tamaños y fechas, sin abrir nada); Codex: las carpetas reales `x` e `io` sin tocar; ninguna CLI falsa viva.

Lo que el ensayo NO prueba: la CLI real ni la cuenta real (sustituidas por la falsa y los señuelos), así que todo lo «sin
comprobar» de arriba sigue sin comprobar; la conversación que reconstruye la CLI falsa la guarda ella, así que A11 prueba que el
relevo manda el mensaje nuevo correcto, no que la CLI real conserve la historia igual. Del encierro, el ensayo prueba la forma
de la orden y la autoprueba (por sus dos lados) con perfiles de ensayo, y la autoprueba con el perfil REAL sólo con `cat` y
node: que Codex real funcione dentro del perfil real lo comprobó el coordinador sin modelo (con la variante `_captura`).

### Huellas de los originales (brazo CLI)
""")
h0 = json.loads((N / "huellas_ANTES_CLI.json").read_text(encoding="utf-8"))
for nombre in ("huellas_DESPUES_CLI.json", "huellas_DESPUES_CLI_directo.json"):
    if not (N / nombre).exists():
        continue
    h1 = json.loads((N / nombre).read_text(encoding="utf-8"))
    dif = sorted(k for k in set(h0["huellas"]) | set(h1["huellas"]) if h0["huellas"].get(k) != h1["huellas"].get(k))
    w("`huellas_ANTES_CLI.json` (%s, %d rutas) frente a `%s` (%s, %d rutas): cambian **%d**%s." % (
        h0["cuando"], len(h0["huellas"]), nombre, h1["cuando"], len(h1["huellas"]), len(dif),
        (": " + ", ".join("`%s`" % k.split("_agentes/")[-1] for k in dif)) if dif else ""))
w("`gasto.jsonl` cambia por las filas de la tanda S1h de qwen3-235b que lanzó OTRO agente a la vez (Bedrock real); ninguna "
  "fila nombra `claude-opus-cc`, `gpt-luna-codex` ni `cli·` (comprobación Z1 de cada ensayo y recuento al acabar).")
hm = json.loads((N / "huellas_arboles_mantle_ANTES_CLI.json").read_text(encoding="utf-8"))
ds_antes = {k: v for k, v in hm["huellas"].items() if k.startswith(str(N / "deepseek-v3.2") + "/")}
ds_ahora = H.arbol(str(N / "deepseek-v3.2"))
ds_dif = sorted(k for k in set(ds_antes) | set(ds_ahora) if ds_antes.get(k) != ds_ahora.get(k))
w("El árbol de deepseek-v3.2, frente a `huellas_arboles_mantle_ANTES_CLI.json` (%s), recalculado al escribir esto: %d "
  "ficheros antes, %d ahora, **%d** diferencias. El de qwen3-235b no se compara: hoy lo cambia otro agente (S1h)." % (
      hm["cuando"], len(ds_antes), len(ds_ahora), len(ds_dif)))
ca, cd = N / "huellas_claude-opus-cc_ANTES_ENCIERRO.json", N / "huellas_claude-opus-cc_DESPUES_ENCIERRO.json"
if ca.exists() and cd.exists():
    a_, d_ = (json.loads(x.read_text(encoding="utf-8")) for x in (ca, cd))
    dd = sorted(k for k in set(a_["huellas"]) | set(d_["huellas"]) if a_["huellas"].get(k) != d_["huellas"].get(k))
    w("El árbol entero de `claude-opus-cc` (con su tanda real; las rutas vetadas sólo se anotan), antes y después del "
      "encierro (`herramientas/huellas_arbol.py`): `%s` (%s, %d rutas) frente a `%s` (%s, %d rutas): cambian **%d**%s." % (
          ca.name, a_["cuando"], len(a_["huellas"]), cd.name, d_["cuando"], len(d_["huellas"]), len(dd),
          (": " + ", ".join("`%s`" % k.split("_agentes/")[-1] for k in dd[:20])) if dd else ""))
w("")
D.write_text(s + "\n".join(o) + "\n", encoding="utf-8")
print("DIFERENCIAS.md: secciones 10 y 11 escritas (%d líneas añadidas)" % len("\n".join(o).splitlines()))
