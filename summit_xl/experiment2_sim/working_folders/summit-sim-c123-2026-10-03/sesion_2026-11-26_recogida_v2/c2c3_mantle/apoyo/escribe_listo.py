#!/usr/bin/env python3
"""Escribe c2c3_mantle/LISTO_MANTLE.md con las cifras MEDIDAS (sha, recuentos del ensayo, libro de hoy) y las órdenes
0–8 copiadas tal cual de los ficheros de órdenes del alias por defecto. Sólo lee (y escribe LISTO_MANTLE.md); no llama
a nada. Se niega si los guiones, el lanzador o las configuraciones no son los del ensayo que se le da. 28-nov-2026.
  escribe_listo.py ENSAYO_kimi-k2.5 ENSAYO_deepseek-v3.2 ENSAYO_qwen3-235b      (las tres carpetas ensayo_seco_<fecha>)
El texto fijo (lo que no son cifras) es del 28-nov por la noche: si cambia algo de fondo, hay que reescribirlo aquí."""
import hashlib, json, subprocess, sys
from pathlib import Path

M = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle")
G = M / "guiones"
sys.path.insert(0, str(G))
import mantle_comun as MC  # noqa: E402
import presupuesto_mantle as PT  # noqa: E402

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
c8 = lambda h: "`%s…`" % h[:8]
hora = subprocess.run(["date", "+%H:%M"], capture_output=True, text=True).stdout.strip()
ALIAS = list(MC.MODELOS)
DEF = MC.ALIAS_POR_DEFECTO
ENS = dict(zip(ALIAS, [Path(x) for x in sys.argv[1:4]]))
RES = {a: json.loads((ENS[a] / "RESULTADO.json").read_text()) for a in ALIAS}
VAR = {a: MC.lee_variantes(M / a) for a in ALIAS}
for a in ALIAS:                      # el ensayo se hizo con los guiones, el lanzador y las configuraciones de ahora
    assert RES[a]["pasan"] == RES[a]["total"], a
    assert RES[a]["guiones"] == {str(p): sha(p) for p in sorted(G.glob("*.py"))}, "guiones cambiados tras el ensayo de " + a
    assert RES[a]["lanzador"] == {str(M / a / ("lanza_%s.py" % a)): sha(M / a / ("lanza_%s.py" % a))}, a
    assert RES[a]["variantes"] == {n: x["sha256"] for n, x in VAR[a]["variantes"].items()}, a
plan = PT.plan(MC.CB_REAL)
ex = {a: RES[a]["medidas"]["exhaustiva_autorizacion_del_ensayo"] for a in ALIAS}
exg = {a: RES[a]["medidas"]["exhaustiva_gastadas_del_libro_real"] for a in ALIAS}
n_fmt = lambda n: ("%d" % n) if n < 10000 else "{:,}".format(n).replace(",", " ")
usd = lambda x: ("%.2f" % x).replace(".", ",") + " $"


def ordenes_0_a_8(cond):
    txt = MC.ordenes_de(M / DEF, DEF, "pleno", cond).read_text(encoding="utf-8")
    cuerpo = txt[txt.index("\n## 0 · "):]
    return cuerpo[:cuerpo.index("\n## 8T1 · ")].strip("\n")


def tabla_variantes(a):
    filas = ["| variante | qué envía además de `model`, `messages` y `max_completion_tokens` 65 536 | sha256 de su configuración |",
             "|---|---|---|"]
    for n, x in VAR[a]["variantes"].items():
        d = x["decodificacion"]
        que = ", ".join("`%s` %s" % (k, v) for k, v in d.items()) or "nada más"
        filas.append("| `%s`%s | %s | `%s` |" % (n, " (nivel pleno, el de defecto)" if n == "pleno" else
                                                " (nivel mínimo)" if n == "minimo" else "", que, x["sha256"]))
    return "\n".join(filas)


p = plan
sy = p["sonda_y_dos_E0"]
L = []
A = L.append
A("# C2 y C3 con un modelo de Bedrock por el punto mantle (por defecto, Kimi K2.5) · listo para la sonda · sábado 28-nov-2026, %s CET" % hora)
A("")
A("**[M]** medido aquí · **[C]** leído en código o documentos · **[R]** lo dice el encargo u otro documento, sin comprobarlo\n"
  "yo · **[H]** hipótesis.")
A("")
A("**No se ha llamado a nada**: ni a un modelo, ni a Bedrock, ni a AWS. No he leído el Llavero, ni\n"
  "`AWS_BEARER_TOKEN_BEDROCK`, ni `~/.aws`. No he ejecutado `con_bedrock.sh`: sólo copias sin la generación de la clave,\n"
  "dentro del ensayo, con su propio tope y su propio libro. El libro real sigue con sus %d filas (sha `%s…`, igual antes\n"
  "y después) [M]. No he tocado `c2c3_terra/`, ni la lógica de `llm/`, `escalera/` ni c25, ni `runtime/`, `d4/`,\n"
  "`datos/`, D4 ni el vault. Las horas salen de `date`; los sha, de `hashlib`."
  % (p["filas_libro"], sha(MC.CB_REAL / "gasto.jsonl")[:8]))
A("")
A("El porqué del cambio de modelo, y lo que pesa, está en **`DESVIACION_MANTLE.md`**.")
A("")
A("## 1 · En corto")
A("")
A("- **Terra no está disponible para esta cuenta**: HTTP 400 por `bedrock-runtime` (17:06) y HTTP 401 por mantle (19:08)\n"
  "  [M: metadatos de sus transportes]. `c2c3_terra/` queda como registro, sin editar.")
A("- **Preparado y probado en seco para tres modelos**, cada uno en su carpeta `c2c3_mantle/<alias>/`:")
for a in ALIAS:
    A("  - `%s` → `%s`%s: ensayo **%d de %d** [M]." % (a, VAR[a]["modelo"], " (**el de defecto**)" if a == DEF else "",
                                                     RES[a]["pasan"], RES[a]["total"]))
A("- **Para preparar otro modelo**: `guiones/prepara_modelo.py --modelo ID` (§2).")
A("- **Mismos prompts que gpt-oss**, por sha: C2 `fdb7dd9e…d8c1` y C3 `574ccf37…8548` [M]. Regla A en C3, sin tocar.")
A("- **No se sabe qué parámetros acepta el punto para cada modelo** [H]. La sonda prueba el nivel **«pleno»** (65 536 de\n"
  "  salida, temperatura 1, top_p 1, razonamiento «high»). Si el punto lo rechaza por un parámetro, la orden **2F1** dice\n"
  "  qué variante toca y con qué sha (§5). Cada intento es otra orden que llama, con otro sí.")
A("- **Los tres arreglos de la revisión de Terra están hechos y probados** (§6, §7, §8):")
A("  - (a) el sello de un solo uso es el sha256 del instante y de nada más; una hora imposible da rc 3 sin traza;")
A("  - (b) el «modelo devuelto» es estricto: el id letra a letra, o lo que se declare tras una sonda;")
A("  - (c) las autorizaciones ya gastadas del libro real se reconocen. **Son tres, no cinco**: tres ficheros y tres filas,\n"
  "    que cubren cinco llamadas (1 + 1 + 3).")
A("- **Presupuesto con el libro de hoy** [M]: reservados %s de 20 $. Caben **%d llamadas**. La sonda y los dos E0 son\n"
  "  11 y caben; quedan %d de margen. **No cabe ni una repetición por transporte ni ningún E1** (§9)."
  % (usd(p["reservado_ya_usd"]), p["llamadas_que_caben_ahora"], sy["llamadas_de_margen_despues"]))
A("- **El precio pesimista es el de Terra** (1,043 $ por llamada). Para estos modelos es muy holgado según el encargo [R].\n"
  "  **Bajarlo necesita el sí de Adrián en el momento**, igual que subir el tope.")
A("- **Para lanzar falta el sí de Adrián en el momento**, en cada `AUTORIZACION_*.txt`. Una plantilla vacía se rechaza [M].")
A("- **Tablón: no hace falta.** Bedrock no es una máquina compartida.")
A("")
A("**Cuatro cosas que conviene saber antes de la primera orden:**")
A("")
A("1. **Hay que quedarse con un modelo antes del primer E0**, y dejarlo apuntado. Cambiar de modelo después de ver C2\n"
  "   sobre D3 sería elegirlo por el resultado (`DESVIACION_MANTLE.md`, punto 4). Es una propuesta mía: lo decide Adrián.")
A("2. **Kimi K2.5 de Bedrock no es el «KIMI2» del Exp. 1** (ése es Kimi-Dev-72B, el local del G1) [C: vault].")
A("3. **El Qwen3 de hoy (235B) no es el del Exp. 1** (`qwen.qwen3-next-80b-a3b`). Aquél no respondía con razonamiento\n"
  "   «high» [C]. Una sonda colgada aquí tarda media hora (plazo de 1800 s, sin reintento).")
A("4. **Con el tope de hoy no hay sitio para que algo salga mal**: una caída de conexión o un E1 obligan a parar y\n"
  "   preguntar a Adrián por el tope o por el precio.")
A("")
A("## 2 · Qué hay y dónde [M]")
A("")
A("```")
A("c2c3_mantle/")
A("  guiones/                      lo común a todos los modelos")
A("  <alias>/                      lo de un modelo: lo escribe guiones/prepara_modelo.py --modelo ID")
A("    config/config_mantle_<alias>.json             la variante «pleno»")
A("    config/config_mantle_<alias>.<variante>.json  las otras siete")
A("    config/VARIANTES.json                         variante → fichero → sha256")
A("    lanza_<alias>.py                              el lanzador, con los sha fijados dentro")
A("    ordenes_C2_<alias>.txt, ordenes_C3_<alias>.txt             las órdenes del «pleno»")
A("    variantes/<variante>/ordenes_C?_<alias>.<variante>.txt     las de cada otra variante")
A("    AUTORIZACION_PLANTILLA.txt, MANIFIESTO_<alias>.json")
A("    ensayo_seco_<fecha>/                          el ensayo en seco")
A("    real/, logs/                                  no existen todavía: los crea la primera orden real")
A("  apoyo/                        dos guiones de apoyo: no toman parte en ninguna llamada (§14)")
A("  LISTO_MANTLE.md, DESVIACION_MANTLE.md")
A("```")
A("")
A("| alias | id del modelo | configuración «pleno» | lanzador | ensayo en seco |")
A("|---|---|---|---|---|")
for a in ALIAS:
    A("| `%s`%s | `%s` | `%s` | %s | %d de %d (`%s`) |" % (
        a, " (defecto)" if a == DEF else "", VAR[a]["modelo"], VAR[a]["variantes"]["pleno"]["sha256"],
        c8(sha(M / a / ("lanza_%s.py" % a))), RES[a]["pasan"], RES[a]["total"], ENS[a].name))
A("")
A("**`prepara_modelo.py --modelo ID`** hace, para un modelo:")
A("")
A("- la base, con el programa de siempre: `corre_llm.py config-bedrock --modelo ID --region us-east-1` (plantilla\n"
  "  `ab8bbef0…`, la misma del 26-nov);")
A("- las ocho configuraciones: esa base con la url de mantle, `max_completion_tokens` 65 536, 0 reintentos y la\n"
  "  decodificación de cada variante. **No llevan fecha**: prepararlas otra vez da los mismos sha [M: ensayo];")
A("- el lanzador, con los sha de las ocho configuraciones, de los guiones que toman parte en una llamada y de\n"
  "  `corre_llm.py`, `llm_comun.py`, `escalera.py`, `arnes_api.py` y `con_bedrock.sh` **fijados dentro**. Si alguno cambia,\n"
  "  el lanzador se niega hasta que se prepare otra vez y se repita el ensayo [M: ensayo];")
A("- las órdenes de cada variante, la plantilla y el manifiesto.")
A("")
A("Para un modelo que no sea de los tres: `--alias A --nombre \"…\"`. Para otro límite de salida: `--limite-tokens N`.")
A("Si ya hay algo hecho en `<alias>/real`, cambiar una configuración pide `--motivo` y lo de antes se conserva en\n"
  "`<alias>/antes_<fecha>/` [M: ensayo].")
A("")
A("## 3 · La configuración y sus variantes [M]")
A("")
A("Igual en las ocho, y en los tres modelos:")
A("")
A("- url `https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions`;")
A("- `max_completion_tokens` 65 536; **0 reintentos**; plazo de 1800 s; sin semilla;")
A("- cabecera `bearer` con `AWS_BEARER_TOKEN_BEDROCK` (la clave de `con_bedrock.sh`);")
A("- `arnes_api.py comprueba-config --modo real` las da por completas.")
A("")
A("Lo que cambia de una a otra es sólo qué se envía de muestreo y razonamiento. Las de **`%s`**:" % DEF)
A("")
A(tabla_variantes(DEF))
A("")
A("Las de los otros dos modelos tienen la misma forma y sus propios sha: están en la cabecera de sus órdenes y en su\n"
  "`config/VARIANTES.json`.")
A("")
A("**Ojo con lo que significa bajar de nivel**: lo que no se envía queda en el valor por defecto del servidor, que no\n"
  "conozco [H]. Con una variante que no sea el pleno, los ajustes ya no son los de gpt-oss, y hay que decirlo.")
A("")
A("## 4 · Cómo se lanza")
A("")
A("Las órdenes exactas del modelo por defecto están en `%s/ordenes_C2_%s.txt` (sha %s) y\n`%s/ordenes_C3_%s.txt` (%s). "
  "Las 0–8 están copiadas en §13. Van una a una:" % (DEF, DEF, c8(sha(MC.ordenes_de(M / DEF, DEF, "pleno", "C2"))), DEF, DEF,
                                                    c8(sha(MC.ordenes_de(M / DEF, DEF, "pleno", "C3")))))
A("")
A("1. **C2**: 0 (presupuesto) → 1 (autorización de la sonda) → **2 (sonda, 1 llamada)** → 2b (tokens) → 2c (precio).")
A("   - Si la 2 no sale 0: **2F1** (qué dijo el punto) y PARAR. Si Adrián decide otro intento: **2F2** (aparta la sonda\n"
  "     fallida) y la 1 y la 2 de la lista de la variante que toque (§5).")
A("2. **C2**: 3 → **4 (E0, 5 llamadas)** → 4b → 5 (valida) → 6 (consenso, a fichero) → 7 (§22) → 8 (escalera).")
A("3. **C3**: 0 → 2 (comprueba la sonda de C2, sin red) → 2c → 3 → **4 (E0, 5)** → 4b → 5 → 6 → 7 → 8.")
A("4. **Si una 8 da `REPETIR_TANDA_TRANSPORTE`**: sus 8T1–8T6. **Si da `PENDIENTE_E1`**: sus 9–13. Con el tope de hoy\n"
  "   **no cabe ninguna de las dos**: PARAR y decírselo a Adrián (§9).")
A("5. 14 (presupuesto al final).")
A("")
A("**Llaman a Bedrock** sólo la 2 de C2 y la 4, la 8T2, la 10 y la 13T2 de cada condición, y sólo por el lanzador del\n"
  "modelo (`%s/lanza_%s.py`). Lo que hace cada una:" % (DEF, DEF))
A("")
A("- **Comprueba en seco**, y si algo falla sale 3 sin reservar, sin generar clave y sin crear la carpeta de salida:")
A("  - sus anclas: los guiones y el código con el sha con el que se preparó;")
A("  - que no haya otra orden de un lanzador de mantle en marcha (cerrojo en `c2c3_mantle/`);")
A("  - la configuración: una de las ocho del modelo, por su ruta y su sha;")
A("  - el paso (sonda, E0, repetición, E1), contra la carpeta y la escalera;")
A("  - la autorización (§6), y que no se haya usado ya;")
A("  - la preparación (en real, la de gpt-oss);")
A("  - en E0, E1 y las repeticiones, **que la sonda haya pasado con esta misma variante**;")
A("  - la carpeta de salida: dentro de `<alias>/real/`, y que no exista;")
A("  - el precio y que la reserva quepa en el tope.")
A("- **Luego** llama a `con_bedrock.sh --llamadas N --motivo \"Mantle · <alias> (<id>) · C? · paso · N llamada(s) · variante …\n"
  "  · autorización sha256 … · sello … · instante … · hora\" ORDEN`, que reserva el peor caso y genera la clave.")
A("- **La salida** se filtra (fuera las líneas con «bearer») y se guarda en `<alias>/logs/`.")
A("")
A("**Qué se lee de lo nuevo, y nada más**: lo que imprimen las órdenes y los `INFORME_*.md`.")
A("")
A("- **Nunca**: `llamada_*.json/txt`, `razonamiento/`, `validacion.json`, `consenso.json`, `decisiones_*.jsonl` ni\n"
  "  `logs/consenso_*`.")
A("- La 6 y la 8T4 van enteras a `logs/consenso_C?_E0_salida.txt`, con noclobber; en pantalla sólo sale su rc.")
A("")
A("## 5 · Si la sonda no pasa: los niveles")
A("")
A("La sonda apunta en `sonda.json` el error del proveedor (código, tipo, parámetro y los 300 primeros caracteres del\n"
  "mensaje). No es una respuesta del modelo, y la sonda no lleva datos del experimento. La orden **2F1**\n"
  "(`guiones/que_quitar.py`, sin red) lo lee y dice una de tres cosas:")
A("")
A("| qué pasó en la sonda | qué dice la 2F1 |")
A("|---|---|")
A("| pasó | `PASO`: seguir con la 2b |")
A("| HTTP 400 que nombra `reasoning_effort`, `temperature` o `top_p` | `OTRA_VARIANTE`: la variante sin **esos** campos, con su ruta, su sha y sus órdenes |")
A("| HTTP 400 que habla de parámetros sin nombrar ninguno de ésos | `OTRA_VARIANTE`: el nivel `minimo` |")
A("| HTTP 400 que no habla de parámetros (así fue el de Terra de las 17:06) | `PARAR` |")
A("| HTTP 400 que nombra `max_completion_tokens` | `PARAR`: el límite de salida no es un nivel. Bajarlo es `prepara_modelo.py --limite-tokens N`, que cambia todos los sha, y lo decide Adrián |")
A("| HTTP 401, 403 o 404 (así fue el de Terra de las 19:08) | `PARAR`: no es de parámetros |")
A("| HTTP 429 o 5xx, plazo agotado, conexión caída | `PARAR` |")
A("| HTTP 200 con otro «model», sin «stop», o con una forma que el parser no lee | `PARAR` |")
A("")
A("- **Es una propuesta.** Cada intento es otra sonda: **otro sí de Adrián**, otra llamada y 1,04 $ más de reserva.")
A("- **Antes del intento siguiente**, la **2F2** (`guiones/aparta_sonda.py`) renombra la sonda fallida y su autorización a\n"
  "  `…_fallida_N`, sin borrar nada. Una sonda que pasó no se aparta [M].")
A("- **Con otra variante se siguen las órdenes de SU lista**, no las del pleno: tienen la misma numeración y llevan su\n"
  "  configuración y su sha. Con las del pleno, E0 se niega [M].")
A("- **La autorización de un intento no vale para el siguiente**: nombra otra configuración, y además ya está gastada [M].")
A("- En el ensayo, un punto que rechaza los tres campos de uno en uno acaba en `minimo` tras cuatro sondas [M].")
A("")
A("## 6 · La autorización: un sí, una orden (arreglo a)")
A("")
A("Las órdenes 1, 3, 9, 8T1 y 13T1 la escriben con `guiones/escribe_autorizacion.py`. **Las palabras de Adrián, literales,\n"
  "van en lugar de `PALABRAS_DE_ADRIAN`, entre las dos líneas `%s` del heredoc entrecomillado**: el shell no las toca\n"
  "[M: con bash y con zsh]. También valen desde un fichero: `--palabras-de F`." % MC.FIN_SI)
A("")
A("`guiones/comprueba_autorizacion.py` exige, cada cosa en una sola línea:")
A("")
A("- `Sí de Adrián: «…»`, que no esté vacía ni sea la plantilla. En real tampoco vale la marca del ensayo;")
A("- `Hora: AAAA-MM-DD HH:MM:SS ZONA`, exactamente así y con dígitos ASCII. La fecha y la hora tienen que existir, la zona\n"
  "  tiene que ser la de esta máquina a esa hora, y el instante no puede ser del futuro ni de hace más de 2 h;")
A("- `Clave: mantle·<alias>·<C2|C3>·<paso>`, la del modelo y el paso que se lanzan;")
A("- `Modelo: … <id> … config sha256 <sha>`, con el id suelto y el sha de **esa variante**.")
A("")
A("**El sello de un solo uso es el sha256 del instante `AAAA-MM-DD HH:MM:SS` y de nada más.** Sin la zona, sin la clave y\n"
  "sin las palabras.")
A("")
A("- El lanzador lo apunta en `gasto.jsonl` y, antes de reservar, lo busca. Con el sello, o con el sha256 del fichero, en\n"
  "  alguna fila: «YA USADA», sale 3.")
A("- **Lo que estaba mal** [R: la revisión]: el sello era el sha256 de las líneas Hora + Clave, y una autorización gastada\n"
  "  volvía a valer si se le editaba a mano la zona o la clave.")
A("- **Ahora** [M: ensayo]: una copia de una autorización gastada con la zona, la clave, el paso, la condición, la variante\n"
  "  o las palabras cambiadas se rechaza. Si conserva el instante, tiene el mismo sello.")
A("- **Una hora imposible da rc 3, sin traza** [M: ocho horas imposibles, por el lanzador y por\n"
  "  `comprueba_autorizacion.py`]. El lanzador, además, convierte cualquier error inesperado anterior a la reserva en rc 3.")
A("- Dos autorizaciones no pueden llevar el mismo segundo: `escribe_autorizacion.py` espera al siguiente [M].")
A("")
A("**La prueba exhaustiva de un byte** [M], sobre una autorización gastada en el ensayo. Son todas las copias a un byte:\n"
  "cada byte sustituido por los otros 255, cada byte borrado y los 256 bytes insertados en cada hueco. De cada copia se\n"
  "mira si valdría para **algún** modelo, condición, paso y variante.")
A("")
A("| modelo | copias | sin forma de autorización | no valen para ningún paso | «YA USADA» | el guion las aceptaría |")
A("|---|---|---|---|---|---|")
for a in ALIAS:
    e = ex[a]
    A("| `%s` | %s | %s | %s | %s | **%d** |" % (a, n_fmt(e["copias"]), n_fmt(e["sin_forma_de_autorizacion"]),
                                              n_fmt(e["no_valen_para_ningun_paso"]), n_fmt(e["ya_usadas"]), e["aceptadas"]))
A("")
A("- **Ninguna copia que conserve el instante vuelve a valer.**")
A("- **Las que el guion aceptaría son, todas, un dígito del instante cambiado por otro** que da otro instante válido y\n"
  "  reciente. Es el límite, y hay que decirlo claro: **una copia con la hora cambiada es, para el guion, otra\n"
  "  autorización**. El guion no sabe quién dijo el sí ni cuándo: eso lo sostiene quien la escribe.")
A("- Si se quisiera cerrar también eso, haría falta apuntar cada autorización al escribirla y no aceptar ninguna que no\n"
  "  esté apuntada. No lo he hecho: el encargo fija el sello en el instante, y no pararía a quien vuelva a escribir una\n"
  "  autorización con palabras viejas.")
A("")
A("## 7 · «Modelo devuelto» estricto (arreglo b) [M]")
A("")
A("- **La sonda pasa sólo si el «model» de la respuesta es el id configurado, letra a letra.** Sin prefijo, con «global.»\n"
  "  delante, con un sufijo de versión o en mayúsculas: no pasa (regla «otro_modelo»), y la 2F1 dice PARAR.")
A("- **O lo que se declare tras una sonda**: `prepara_modelo.py --modelo ID --modelo-devuelto X --evidencia \"…\"` escribe\n"
  "  la declaración dentro de las configuraciones. Cambian los sha, así que hay que sondear otra vez. Sin `--evidencia`\n"
  "  se niega. Lo decide Adrián.")
A("- **En E0 también se mira**: las órdenes de tokens (2b, 4b, 8T2b, 10b, 13T2b) reciben la configuración y **salen 1**\n"
  "  si alguna llamada devolvió otro «model». Esto lo he añadido yo. `corre_llm.py` y la escalera no lo miran, sólo lo\n"
  "  apuntan: los datos quedan como están y se para a preguntar.")
A("- En las sondas de las 19:33 los tres devolvieron su mismo id [C: `resultado_1.json`].")
A("")
A("## 8 · Las autorizaciones ya gastadas del libro real (arreglo c) [M]")
A("")
A("El encargo habla de cinco. **En el libro hay tres filas y tres ficheros de autorización, que cubren cinco llamadas.**")
A("")
A("| instante | fila | llamadas | qué fue | fichero (en `c2c3_terra/real/`) |")
A("|---|---|---|---|---|")
for g in MC.GASTADAS_LIBRO_REAL:
    A("| %s | %d | %d | %s | `%s` (%s) |" % (g["instante"], g["fila"], g["llamadas"], g["que"],
                                          str(g["fichero"]).split("/real/")[1], c8(g["sha256"])))
A("")
A("- Sus filas son de antes de este sello: una lleva sólo el sha256, otra el sello de entonces, y la tercera 16\n"
  "  caracteres del sha256.")
A("- **Se reconocen siempre por su instante**, esté o no la fila en el libro que se mire (`mantle_comun.GASTADAS_LIBRO_REAL`).")
A("- Puestas a mano con la forma de aquí, con su sí y su hora, valdrían por la forma dentro de sus 2 h. **Se rechazan\n"
  "  «YA USADA»**, y sus copias de un byte también [M]. Con `%s`: %s copias de las tres, %s «YA USADA», y las %d que\n"
  "  pasarían cambian, todas, un dígito del instante. Con los otros dos modelos sale lo mismo."
  % (DEF, n_fmt(exg[DEF]["copias"]), n_fmt(exg[DEF]["ya_usadas"]), exg[DEF]["aceptadas"]))
A("- Además se busca el sha256 del fichero entero o su principio seguido de «…», y el sello que apuntaba `corre_terra.py`.\n"
  "  Ese sello de Terra lo calculé con el guion de `c2c3_terra` y se reproduce [M].")
A("- Todas las filas del libro de hoy están reconocidas [M]. Las filas nuevas llevarán ya el sello.")
A("- En `c2c3_terra/` hay otro sí, `SI_ADRIAN_sonda_mantle_recibido.txt` (17:27:46). No es una autorización ni tiene fila:\n"
  "  no lo he metido en la lista. Tiene más de 2 h: ya no valdría por la hora.")
A("")
A("## 9 · Presupuesto [M: `guiones/presupuesto_mantle.py`, la misma cuenta que `con_bedrock.sh`]")
A("")
A("Reserva por llamada = 24 000 × 2,50 + 65 536 × 15,00 $/M = **1,0430 $**. Tope: 20 $. **Ya reservados: %s**\n"
  "(%d filas, %d llamadas: dos sondas de Terra y tres de disponibilidad). **Caben %d llamadas.**"
  % (usd(p["reservado_ya_usd"]), p["filas_libro"], p["llamadas_ya_reservadas"], p["llamadas_que_caben_ahora"]))
A("")
A("| paso | llamadas | acumulado | ¿cabe? |")
A("|---|---|---|---|")
for s in p["plan"]:
    A("| %s | %d | %s | %s |" % (s["paso"].split(" (")[0], s["llamadas"], usd(s["acumulado_usd"]) if s["cabe"] else "—",
                                "sí" if s["cabe"] else "**no**"))
A("")
A("- **Sonda + C2 E0 + C3 E0 caben** (11 llamadas) y dejan %d de margen." % sy["llamadas_de_margen_despues"])
A("- **Ese margen son, como mucho, %d sondas más** (otras variantes). Cada una gasta 1." % sy["sondas_de_mas_que_caben"])
A("- **No cabe ninguna repetición por transporte ni ningún E1.** Si una escalera lo pide: PARAR y decírselo a Adrián.")
A("- `con_bedrock.sh` reserva la tanda entera antes de lanzarla y el lanzador lo mira antes todavía: el presupuesto nunca\n"
  "  se acaba a mitad de una tanda [M: ensayo].")
A("- **El precio pesimista es el de Terra más un 25 %.** Para estos modelos es muy holgado según el encargo [R]. En el\n"
  "  Exp. 1, DeepSeek V3.2 y Kimi K2.5 costaron por llamada como un tercio de Terra [C: ficha «Brazos Bedrock»]. **No hay\n"
  "  una fuente anclada de su precio por token** [H].")
A("- **Bajar el precio pesimista de `tope.json` necesita el sí de Adrián en el momento**, igual que subir el tope, y su\n"
  "  fuente. Lo hace el agente principal. Para ver qué cabría con otro precio, sin tocar nada:\n"
  "  `presupuesto_mantle.py --usd-entrada P --usd-salida Q`.")
A("- **La entrada reservada (24 000 tokens) la midió el tokenizador de gpt-oss.** Con otro modelo puede ser más. El techo\n"
  "  seguro de C2 son 43 324 [R: `c2c3_terra/presupuesto/tokens_C2_v2.json`]. Lo mide la 4b, que avisa si se pasa.")
A("")
A("## 10 · Ensayo en seco [M]")
A("")
A("`guiones/ensayo_seco_mantle.py --alias A`, uno por modelo, con `nice -n 15`:")
A("")
A("| modelo | resultado | carpeta | `RESULTADO.json` |")
A("|---|---|---|---|")
for a in ALIAS:
    A("| `%s` | **%d de %d** | `%s/%s` | %s |" % (a, RES[a]["pasan"], RES[a]["total"], a, ENS[a].name,
                                               c8(sha(ENS[a] / "RESULTADO.json"))))
A("")
A("**Qué es falso en el ensayo**:")
A("")
A("- **El servidor**: `servidor_falso_mantle.py`, en 127.0.0.1, con la ruta de mantle. Responde con la forma que se vio\n"
  "  en las sondas de las 19:33: el «model» pedido, «stop» y un `usage` de tres campos. **Cómo responde mantle a un cuerpo\n"
  "  con temperatura, top_p y razonamiento, o cómo rechaza un parámetro, es [H]**: los errores del servidor falso tienen\n"
  "  la forma de los dos errores reales de Terra, y poco más.")
A("- **`con_bedrock.sh`**: una copia del real. El diff son sólo las líneas que generan la clave, cambiadas por un token\n"
  "  falso. Tiene su propio `tope.json` y su propio libro.")
A("- **Las configuraciones**: las ancladas con url local y marca de prueba, comprobadas campo a campo.")
A("")
A("**Qué es de verdad**: el lanzador del modelo, el arnés, `corre_llm`, la escalera y las mismas órdenes escritas.")
A("")
A("Recorridos (los de Terra, por el lanzador nuevo, y los nuevos):")
A("")
A("- **PREPARACIÓN y órdenes**: las ocho variantes, que preparar otra vez da los mismos sha, y que las órdenes escritas de\n"
  "  todas las variantes son las que genera el programa.")
A("- **REAL**: preparaciones reales y respuestas inválidas por forma. Sonda → C2 E0 → C3 E0 → C2 E1 → C3 E1 rechazado\n"
  "  por presupuesto. Las 21 peticiones llevan el cuerpo del pleno y los mensajes de la preparación.")
A("- **SINT**, **TRANSPORTE** y **ARNÉS**: como con Terra (datos sintéticos, fuera de la recogida).")
A("- **SONDAS que se paran** (13 formas) y qué dice la 2F1 de cada una.")
A("- **NIVELES**: de la sonda rechazada a la variante que pasa, y E0 con ella.")
A("- **FORMAS**: con el mismo texto que cada modelo devolvió a las 19:33, la sonda pasa. Kimi K2.5 devolvió el JSON\n"
  "  dentro de un bloque cercado, y el parser congelado lo lee así.")
A("- **MODELO**, **SELLO** y **GASTADAS**: §6, §7 y §8.")
A("- **PALABRAS**, **REUSO**, **CERROJO**, **PRECIO**, **PRESUPUESTO**, **PUERTAS** y **COPIA**: como con Terra.")
A("- **ANCLAS**: con un sha fijado que ya no casa, el lanzador se niega.")
A("- **REAL + centinela**: el lanzador en modo real con un centinela en lugar de `con_bedrock.sh`, sobre una copia de\n"
  "  la carpeta del modelo. Con un sí bien formado llega al centinela; con cualquier puerta cerrada, no.")
A("- **DIAG**: `diag_D3.py`, copiado sin cambiar, sobre una D3 sintética.")
A("- **Al final**: `con_bedrock.sh`, `tope.json`, la fuente del precio y `gasto.jsonl` reales con el mismo sha que al\n"
  "  empezar; `c2c3_terra/` y las carpetas de los modelos, igual.")
A("")
A("**Lo que el ensayo no prueba**: nada de mantle de verdad. Un TIMEOUT de verdad (1800 s). Una segunda repetición.")
A("")
A("## 11 · `diag_D3.py`")
A("")
A("Es el de `c2c3_terra`, copiado sin cambiar (sha %s) [M]. Calcula agregados de C2 y C3 sobre D3 y nada más. La D3 real\n"
  "no la he abierto. Cuando existan las políticas (cada escalera en OK), sin red:" % c8(sha(G / "diag_D3.py")))
A("")
A("```bash")
SHA_D3 = json.loads((MC.PREPS["C2"][0] / "manifiesto.json").read_text())["vista_D3"]["sha256"]
assert SHA_D3 == "b65b534ce4a1c7613e1638b2404d5003f0463d9e357e70e62beffb90dd704a12"
A("nice -n 15 /usr/bin/python3 %s --vista %s --sha256-vista %s "
  "--escalera-c2 %s --escalera-c3 %s --salida %s"
  % (G / "diag_D3.py", MC.V2 / "vistas" / "vista_D3.jsonl", SHA_D3, M / DEF / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json",
     M / DEF / "real" / "C3" / "escalera_C3" / "ESCALERA_C3.json", M / DEF / "real" / ("DIAG_D3_%s.json" % DEF)))
A("```")
A("")
A("- El sha de D3 es el que apunta el manifiesto de `prep_C2_v2` [C]. El fichero de D3 no lo he abierto ni medido.")
A("- Para el registro, con las dos políticas de gpt-oss por su ruta: `--c2 …/c2c3_local/real/C2/corridas/C2_E0/politica_consenso_C2.json\n"
  "  --sha256-c2 12d98421…` y `--c3 …/c2c3_local/recorte_C3/real/C3/corridas/C3_E0/politica_consenso_C3.json --sha256-c3\n"
  "  006f391d…`. En el ensayo se cargan las dos, sobre la D3 sintética [M].")
A("- Son cifras de selección, no de confirmación (`DESVIACION_MANTLE.md`, punto 2).")
A("")
A("## 12 · Lo que NO está comprobado")
A("")
A("- **Nada de mantle con el arnés.** De mantle sólo hay tres sondas de disponibilidad, hechas fuera del arnés, con un\n"
  "  cuerpo mínimo [C].")
A("- **Qué parámetros acepta cada modelo**, y si los usa [H]. En el Exp. 1 se aceptaban y se ignoraban [C].")
A("- **Que acepte 65 536 de salida** [H]. Las sondas pidieron 512.")
A("- **Si devuelve el razonamiento, y cómo** [H]. Si lo mezcla en el contenido con marcas que el lector no conoce, las\n"
  "  salidas serán inválidas. La sonda lo ve con una respuesta mínima; con una larga, hasta E0 no se sabe.")
A("- **Que Kimi K2.5 mantenga el bloque cercado limpio en una respuesta larga** [H]. Con texto fuera del bloque, el parser\n"
  "  congelado la rechaza.")
A("- **El tiempo por llamada** [H]. El plazo es de 1800 s y no hay reintento.")
A("- **El precio de hoy** de los tres modelos [H].")
A("- (Lo que sí está visto: el Python del arnés llega al punto mantle. La sonda de Terra de las 19:08 fue por el arnés,\n"
  "  con `/usr/bin/python3`, y recibió su HTTP 401 [M: su registro y su transporte].)")
A("- **Un 429 o un 5xx de mantle** [H]: deja la llamada sin texto y la tanda iría a repetirse, que hoy no cabe.")
A("- **Que alguno de los tres le valga a Renxi**, y la residencia de los datos (`DESVIACION_MANTLE.md`).")
A("- **Nadie más ha revisado esto.** El encargo prohíbe llamar a ningún modelo: no he pedido una revisión en contra.")
A("")
A("## 13 · Las órdenes exactas del modelo por defecto, de la 0 a la 8, y cómo cambiar de modelo")
A("")
A("Copiadas tal cual de los dos ficheros (sin sus cabeceras). `PALABRAS_DE_ADRIAN` se cambia, en el momento, por las\n"
  "palabras literales de Adrián, entre las dos líneas `%s`. Las que siguen (8T1–8T6, 9–13, 13T1–13T5 y 14)\nestán en los "
  "mismos ficheros." % MC.FIN_SI)
A("")
A("**Para otro modelo**, las mismas órdenes con la misma numeración están en `<alias>/ordenes_C2_<alias>.txt` y\n"
  "`<alias>/ordenes_C3_<alias>.txt`: `deepseek-v3.2/…` y `qwen3-235b/…`. Cada modelo tiene su lanzador, sus\n"
  "configuraciones y su carpeta `real/`; no se mezclan. **Para otra variante del mismo modelo**:\n"
  "`<alias>/variantes/<variante>/ordenes_C?_<alias>.<variante>.txt`. **Para un modelo que no esté preparado**:\n"
  "`/usr/bin/python3 -B %s --modelo ID --alias A --nombre \"…\"` y su ensayo\n(`ensayo_seco_mantle.py --alias A`)."
  % (G / "prepara_modelo.py"))
A("")
for cond in MC.CONDS:
    f = MC.ordenes_de(M / DEF, DEF, "pleno", cond)
    A("### `%s/%s` (sha256 `%s`)" % (DEF, f.name, sha(f)))
    A("")
    A("```bash")
    A(ordenes_0_a_8(cond))
    A("```")
    A("")
A("## 14 · Ficheros y sha [M]")
A("")
A("La lista entera de cada modelo, con su sha, está en su `MANIFIESTO_<alias>.json` (lo escribe\n"
  "`guiones/escribe_manifiesto_mantle.py`).")
A("")
A("**En `guiones/`** (de dónde sale cada uno en `c2c3_terra/guiones`, entre paréntesis):")
A("")
import escribe_manifiesto_mantle as EM  # noqa: E402
for g in sorted(G.glob("*.py")):
    de = EM.DERIVA_DE.get(g.name)
    A("- `%s` %s%s" % (g.name, c8(sha(g)), " (de `%s`%s)" % (de, ", sin cambiar" if sha(g) == sha(MC.TERRA / "guiones" / de) else "")
                      if de else " (nuevo)"))
A("")
A("**En `apoyo/`** (no toman parte en ninguna llamada ni en el ensayo): `escribe_listo.py`, que escribe este fichero con\n"
  "las cifras medidas y las órdenes copiadas de sus ficheros, y `verifica_final.py`, que comprueba, sólo leyendo, que lo\n"
  "que no se podía tocar tiene el sha del principio (42 de 42 ficheros) [M].")
A("")
A("**Sin tocar** [M]:")
A("")
A("- `llm_comun.py` %s, `corre_llm.py` %s, `escalera.py` %s, `arnes_api.py` %s." % (
    c8(sha(MC.LLM_COMUN)), c8(sha(MC.CORRE_LLM)), c8(sha(MC.ESC)), c8(sha(MC.ARNES))))
A("- `con_bedrock.sh` %s, `tope.json` %s y `gasto.jsonl` %s (%d filas): son del agente principal." % (
    c8(sha(MC.CB_REAL / "con_bedrock.sh")), c8(sha(MC.CB_REAL / "tope.json")), c8(sha(MC.CB_REAL / "gasto.jsonl")), p["filas_libro"]))
A("- `c2c3_terra/` entero: sólo leído. Las preparaciones, `c2c3_local/`, `runtime/`, `d4/`, `datos/`, D3 real, D4 y el vault.")
A("")
A("**Fuera de la recogida**: `_agentes/mantle_c2c3_sint_2026-11-28/` (datos sintéticos de los ensayos, desechables).")
A("")
A("## 15 · Lo que conviene saber de cómo lo hice")
A("")
A("- **`tope.json` sigue diciendo «GPT-5.6 Terra»** en su campo `modelo`, y su regla sólo habla de subir el tope. No lo he\n"
  "  tocado: es del agente principal.")
A("- **He leído los metadatos de transporte de las dos sondas de Terra** con el `tokens_transporte.py` nuevo, para ver el\n"
  "  error del proveedor (estado HTTP, código y mensaje). No es una respuesta del modelo. De ahí salen el «Operation not\n"
  "  allowed» y el «not available for this account» que cito como medidos.")
A("- **He leído las tres autorizaciones gastadas y el libro real**, para medir sus instantes y sus sha. En el ensayo las\n"
  "  autorizaciones se copian en memoria para probar que se rechazan: en el disco no queda ninguna copia de una\n"
  "  autorización con las palabras de Adrián [M]. Sí quedan, en cada ensayo, dos copias del libro real, y su fila 3\n"
  "  lleva en el motivo «la 4».")
A("- **Listé con `/bin/ls` la carpeta de la sesión** y salieron los nombres de sus carpetas, las reservadas entre ellas.\n"
  "  Sólo los nombres: no he abierto ni listado nada de dentro.")
A("- **Leí dos fichas del vault** («Brazos Bedrock» y «Extensión de recall · DeepSeek V3.2 y Kimi K2.5») y las\n"
  "  configuraciones de Terra y de Qwen3 del Exp. 1, para saber qué era «KIMI2» y qué se midió entonces. Al ir a listar\n"
  "  una carpeta de fichas, el guardián de ámbito me paró, bien parado; abrí las dos fichas por su ruta.")
A("- **Paré a mano un ensayo a medias** (por su número de proceso) para cambiar una regla de la 2F1, y borré las carpetas\n"
  "  de los ensayos de prueba de esta tarde y sus datos sintéticos. Quedan sólo los tres de la tabla de §10.")
A("- **Usé `find` una vez**, con `-maxdepth 1`, dentro de `c2c3_mantle/guiones`, que acababa de crear, para mirar si\n"
  "  había quedado una carpeta de caché. El encargo pedía `/bin/ls` en la carpeta del experimento. No alcanzó nada que\n"
  "  no fuera mío. El ensayo, además, recorre con el programa `c2c3_terra/{real,logs,config,guiones}` y las carpetas de\n"
  "  los modelos para comparar nombres, tamaños y fechas antes y después; no abre esos ficheros.")
A("- **Los ensayos corrieron en este MacBook**, de uno en uno y con `nice -n 15` (unos tres minutos y medio cada uno). No\n"
  "  lo apunté en el tablón.")
A("- **No he escrito en el vault ni el registro DCA**: lo prohíbe el encargo. Lo registra el agente principal.")
(M / "LISTO_MANTLE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(M / "LISTO_MANTLE.md", sha(M / "LISTO_MANTLE.md"), len(L))
