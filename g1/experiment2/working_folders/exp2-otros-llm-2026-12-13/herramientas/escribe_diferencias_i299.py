#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md la sección 12 (14-dic, I299): lo que le faltaba al árbol de claude-opus-cc para seguir la cadena
completa por la CLI (S3 E0 y el relevo del Mac). Reescribe desde «## 12. » hasta el final y deja BYTE A BYTE lo anterior.
Sólo código y metadatos (sha256, diff del código contra la copia de antes en tmp/i299_respaldo/, los recuentos de los ensayos).
OJO: escribe_diferencias_cli.py reescribe desde «## 10. » hasta el final (se llevaría ésta): si se vuelve a correr, correr éste
después.
    escribe_diferencias_i299.py"""
import difflib
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
D = N / "DIFERENCIAS.md"
T = N / "claude-opus-cc" / "maquinaria"
RESP = N / "tmp" / "i299_respaldo"
CAMBIADOS = [("claude-opus-cc/maquinaria/tandas/lanza_tanda_c3.py", T / "tandas" / "lanza_tanda_c3.py", RESP / "lanza_tanda_c3.py"),
             ("claude-opus-cc/maquinaria/relevo/relevo_mac.py", T / "relevo" / "relevo_mac.py", RESP / "relevo_mac.py"),
             ("ensayo_cli.py", N / "ensayo_cli.py", RESP / "ensayo_cli.py")]
NUEVOS = [("ensayo_cli_i299.py", N / "ensayo_cli_i299.py"),
          ("herramientas/escribe_diferencias_i299.py", Path(__file__).resolve())]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def resultado(patron):
    ds = sorted(d for d in (N / "claude-opus-cc").glob(patron) if (d / "RESULTADO.json").is_file())
    return (ds[-1], json.loads((ds[-1] / "RESULTADO.json").read_text(encoding="utf-8"))) if ds else (None, None)


s = D.read_text(encoding="utf-8")
corte = s.find("\n## 12. ")
antes = s if corte < 0 else s[:corte + 1]          # lo anterior, sin tocar ni un byte
o = []
w = o.append
w("""
## 12. 14-dic · claude-opus-cc sigue la cadena completa por la CLI: S3 E0 y el relevo del Mac (I299)

Adrián (I299, 14-dic) decide que Claude Opus siga la cadena completa como brazo EXPLORATORIO (I297 sigue en pie). Lo que le
faltaba al árbol, preparado EN SECO y sin llamar a ningún modelo:

- **S3 E0 por la CLI** (`tandas/lanza_tanda_c3.py`). `prepara S3`, `autoriza S3 E0` y `llama S3 E0` ya tenían su rama CLI
  (I297): sin reserva, libro propio, sonda vigente, una sesión NUEVA por llamada (5). Faltaba una cosa: si la guarda o la
  cuenta se negaban ANTES de una llamada de S3 (la cuenta cambiada a mitad), el `ErrorCLI` no se recogía (traza y
  `corrida.json` en curso). Ahora se recoge como en los episodios de S1g: no se llama, la tanda para (rc 5), `corrida.json`
  se cierra con la parada y la validación la deja INCOMPLETA.
- **El relevo del Mac por la CLI** (`relevo/relevo_mac.py`). Con `R.CLI_T` (el transporte del árbol), las mismas órdenes
  (`autoriza`, `lanza --ssh|--local`, `_dentro`, `resumen`) atienden cada petición de frontera con UNA INVOCACIÓN NUEVA de la
  CLI (dos mensajes: sistema y usuario → `--session-id` nuevo) por `cli_r3.Llamador`, que mira la guarda (ejecutable,
  directorio de trabajo vacío) y la cuenta ANTES DE CADA llamada. Lo mismo que con Bedrock: la forma de la petición, el
  escáner, la comprobación del montaje antes de cada mensaje, la escritura atómica de la respuesta (forma del contrato §7), el
  latido, «un id, una llamada» (`ya_llamada`), las paradas (PARAR, PARAR_RELEVO, horas y llamadas de la autorización, dos de
  transporte seguidas, montaje, escáner) y la autorización de un solo uso con «Límites:» y el montaje entero en «Paso:» (clave
  `cli·claude-opus-cc·relevo·R3`). Lo que no: ni `con_bedrock.sh`, ni reserva, ni tope, ni anticipo; el uso se marca con una
  fila «inicio» del libro propio (`tandas/real/libro_cli.jsonl`, con el cerrojo de `tandas/real`), la orden interna sólo corre
  si esa es la última fila de inicio, y la sonda del brazo (la última, de esta configuración, de menos de 24 h) es la condición
  para lanzar y el ancla del modelo servido. Paradas nuevas (rc 16, `RC_CLI`): la guarda o la cuenta se niegan antes de una
  llamada (la petición recibe `relevo_parado`, sin invocar), el límite de uso, una herramienta, el modelo servido cambiado.
- **Las clases de error de la CLI**, llevadas al vocabulario CERRADO de `comun/atribucion.py`, que NO se toca. Es una
  PROPUESTA del constructor y la decide una persona (cambia si un ensayo se repite o es Abort):

| fallo de la CLI | clase | lectura (atribucion.py) | además |
|---|---|---|---|
| límite de uso (`CLI_LIMITE`) | `relevo_parado` | I4 (no cuenta como intento) | el relevo se para (rc 16). Alternativa: `transporte_429` (I3: se repite una vez, y si la cuota no vuelve se gasta la repetición) |
| la guarda o la cuenta se niegan antes de llamar | `relevo_parado` | I4 | sin invocar; el relevo se para (rc 16) |
| la CLI no contesta a tiempo (`TIMEOUT`) | `transporte_tiempo` | no independiente (Abort) | como el tope del arnés de Bedrock |
| `CLI_NO_ARRANCA`, `CLI_RC`, `CLI_JSON`, `CLI_ERROR`, `CLI_SIN_RESPUESTA` | `transporte_arnes` | no independiente (Abort) | alternativa para `CLI_RC`/`CLI_ERROR`: `transporte_conexion` (I3); hoy no se distingue la causa |
| la sesión no es la pedida (`CLI_SESION`) | `transporte_custodia` | no independiente (Abort) | |
| el modelo servido no es el de la sonda o no es de la familia | `otro_modelo` | I3 (se repite) | el relevo se para (rc 16) |
| la CLI dice que el modelo pidió una herramienta | `forma` | no independiente (Abort) | el relevo se para (rc 16). Alternativa: `relevo_parado` (I4) |

  Dos estados de transporte de la CLI seguidos (cualquiera de `cli_r3.TRANSPORTE_CLI`) paran el relevo con rc 12, como con
  Bedrock. Las tablas viven en `relevo_mac.py` (`CLASE_ERROR_CLI`, `CLASE_HERRAMIENTA_CLI`, `CLASE_MODELO_CAMBIADO_CLI`) y
  van en el registro «arranque» de cada corrida.
- **`ensayo_cli.py`** (de los dos alias): A16 y Z2 comprobaban que el árbol del alias NO tuviera congeladas ni S1g real; desde
  las 16:51 claude-opus-cc las tiene. Ahora comprueban que el ensayo no las toca (nombres, tamaños y fechas antes y después,
  sin abrir nada), que es lo que querían decir. Con un árbol sin ellas, la comprobación es la misma de antes.

### Ficheros, con su sha256 antes → después
""")
for nombre, ahora, antes_f in CAMBIADOS:
    w("- `%s`: `%s` → `%s`" % (nombre, sha(antes_f) if antes_f.exists() else "(no estaba)", sha(ahora)))
for nombre, f in NUEVOS:
    w("- `%s` (nuevo): `%s`" % (nombre, sha(f)))
w("""
Sin tocar (sha256 comprobado al escribir esto): `relevo/mantle_r3.py` `%s`, `relevo/cli_r3.py` `%s`, la configuración
`relevo/cli/config_cli_claude-opus-cc.json` `%s`, `runtime/relevo_falso.py` `%s`, `comun/atribucion.py` `%s`,
`comun/entradas.py` `%s`; ni `plantillas/`, ni `comun/`, ni `runtime/despliegue_r3/` (su ACTA no fija `relevo_mac.py`,
`mantle_r3.py`, `cli_r3.py` ni `lanza_tanda_c3.py`; ninguna autorización, manifiesto ni acta escritos fija su huella).
`relevo_mac.py` sí entra en la huella del MONTAJE que calcula `mantle_r3.montaje` en cada autorización del relevo: cambia la
huella de los montajes futuros; no había ninguna autorización del relevo escrita en este árbol (no hay `relevo/real/`).
""" % (sha(T / "relevo" / "mantle_r3.py"), sha(T / "relevo" / "cli_r3.py"),
       sha(T / "relevo" / "cli" / "config_cli_claude-opus-cc.json"), sha(T / "runtime" / "relevo_falso.py"),
       sha(T / "comun" / "atribucion.py"), sha(T / "comun" / "entradas.py")))
w("### Diff exacto del código (contra la copia de antes, `tmp/i299_respaldo/`)\n")
for nombre, ahora, antes_f in CAMBIADOS:
    if not antes_f.exists():
        continue
    dif = list(difflib.unified_diff(antes_f.read_text(encoding="utf-8").splitlines(), ahora.read_text(encoding="utf-8").splitlines(),
                                    "antes/" + nombre, "despues/" + nombre, n=1, lineterm=""))
    w("`%s` (%d líneas de diff):\n" % (nombre, len(dif)))
    w("```diff")
    o.extend(dif)
    w("```\n")
w("### Ensayos en seco\n")
for patron, que in (("ensayo_cli_i299_*", "`ensayo_cli_i299.py` (S3 E0 y el relevo por la CLI, con la CLI falsa)"),
                    ("ensayo_cli_2*", "`ensayo_cli.py claude-opus-cc` (el brazo CLI entero, de regresión)")):
    d, r = resultado(patron)
    if r:
        w("- %s: **%d de %d** pasan · `%s`%s" % (que, r["pasan"], r["total"], d.relative_to(N),
                                                 "" if r["pasan"] == r["total"] else " · NO PASAN: " + "; ".join(
                                                     n for n, c in r["bloques"] if not c)))
w("""
La primera pasada de `ensayo_cli_i299.py` (`ensayo_cli_i299_20261214_190108`) dio 38 de 42, y el fallo era del ENSAYO, no del
relevo. Una corrida que para dejaba sin consumir en el guion de la CLI falsa la acción de la petición que se contestó
«relevo_parado», así que la corrida siguiente recibía las respuestas corridas una posición (R11). Esa corrida no paró, y el
ensayo cortó su lanzador a los 60 s. Al cortarlo, la orden interna siguió viva mirando la misma carpeta que las corridas
siguientes (R12, R14 y R15) hasta el PARAR_RELEVO de R19 (Z4: nada vivo al acabar). Arreglo, en el ensayo: tras cada corrida
se tiran las acciones sobrantes (`descarta_sobrantes`), y si un lanzador no para a tiempo, su orden interna se para por su
PID. Segunda pasada: 42 de 42.

Observación que NO se ha tocado, porque es igual con Bedrock y no es de este encargo: si se mata el proceso `lanza` (SIGTERM,
no Ctrl-C, que llega a los dos), la orden interna `_dentro` sigue sola y ya sin el cerrojo, y otra corrida podría arrancar
sobre la misma carpeta. Se le dice a la coordinación.

Lo que comprueba `ensayo_cli_i299.py`, bloque a bloque (todo con `MANTLE_ENSAYO` en su carpeta; ni `tandas/real` ni
`tandas/congeladas` del árbol): (0) en real, SÓLO LEYENDO: las rutas, la clave y la carpeta remota del relevo CLI, que las
clases propuestas son todas del vocabulario cerrado, y el BLOQUEO de S3 en real por las huellas de Kimi fijadas en
`comun/entradas.py` (sólo sha256 de las congeladas del árbol); (S) S1g E0 → CONGELADA en el ensayo y, sobre esa v2, `prepara`,
`autoriza` y `llama S3 E0`: 5 sesiones nuevas, el mensaje de S3 entero, CONGELADA_S3 y calibracion_S3 en el ensayo, el libro
propio; la cuenta cambiada a mitad → la llamada siguiente no se invoca, rc 5, INCOMPLETA, sin traza; el modelo cambiado → rc 5;
(R) el relevo local contra la CLI falsa: C2 y C3 con la MISMA decisión y el MISMO mensaje_sha que `relevo_falso.py`; lo que no
se llama (sin candidatos, mal formada, base que no casa, ya llamada, escáner); cada fallo con su clase y la lectura de
`atribucion.clasifica_respuesta`; las paradas (herramienta, límite, cuenta, modelo, dos de transporte, llamadas agotadas,
montaje, escáner, PARAR_RELEVO); la autorización de un solo uso; una sesión nueva por petición con [sistema, usuario]; el
entorno y el directorio de trabajo de la CLI; el libro; el latido; ningún correo de señuelo en ninguna salida; (G) el bucle del
gemelo en seco (`fase13c_g1sim.py --seco`) primero con `relevo_falso.py` y después con el relevo por la CLI y las mismas
decisiones: mismas peticiones, mismas decisiones, mismos ensayos, y `repite.py`: 0 diferencias; (Z) lo real sin tocar y ningún
proceso vivo.

Sin comprobar (no se puede en seco): la CLI real y la cuenta real (sustituidas por la falsa y los señuelos); que el texto de
límite de uso de la CLI real case con el patrón de `cli_r3`; `CLI_SESION` con la CLI real; el modo `--ssh` del relevo contra
gpuedge (el ensayo es `--local`; la parte ssh es la misma de Bedrock y no cambió); y nada en gpuedge.
""")
w("### Huellas del árbol entero (`herramientas/huellas_arbol.py`; las rutas vetadas sólo se anotan)\n")
ca, cd = N / "huellas_claude-opus-cc_ANTES_I299.json", N / "huellas_claude-opus-cc_DESPUES_I299.json"
if ca.exists() and cd.exists():
    a_, d_ = (json.loads(x.read_text(encoding="utf-8")) for x in (ca, cd))
    dd = sorted(k for k in set(a_["huellas"]) | set(d_["huellas"]) if a_["huellas"].get(k) != d_["huellas"].get(k))
    w("`%s` (%s, %d rutas) frente a `%s` (%s, %d rutas): cambian **%d**." % (
        ca.name, a_["cuando"], len(a_["huellas"]), cd.name, d_["cuando"], len(d_["huellas"]), len(dd)))
    fuera = [k for k in dd if "/ensayo_cli_" not in k]
    w("Fuera de las carpetas de ensayo nuevas: %s." % (", ".join("`%s`" % k.split("_agentes/")[-1] for k in fuera) or "ninguna"))
w("")
texto = "\n".join(o) + "\n"
if antes.endswith("\n\n") and texto.startswith("\n"):
    texto = texto[1:]
assert D.read_text(encoding="utf-8").startswith(antes)
D.write_text(antes + texto, encoding="utf-8")
print("DIFERENCIAS.md: sección 12 escrita (%d líneas añadidas; lo anterior, %d bytes, igual)" % (
    len("\n".join(o).splitlines()), len(antes.encode("utf-8"))))
