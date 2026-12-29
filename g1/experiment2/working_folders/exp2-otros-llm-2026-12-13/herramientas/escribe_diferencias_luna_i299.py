#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md la sección 15 (14-dic, cuarto encargo de las 20:06): lo de I299 llevado al árbol de GPT-6 Luna
(gpt-luna-codex): la parada limpia de S3 por la CLI, el relevo del Mac por la CLI de Codex DENTRO del encierro y las dos
huellas congeladas del brazo en comun/entradas. Reescribe desde «## 15. » hasta el final y deja BYTE A BYTE lo anterior (lo
comprueba contra la copia de tmp/luna_i299/respaldo/). Sólo código y metadatos: nada de tandas/real ni de congeladas.
OJO: escribe_diferencias_despliegue.py reescribe desde «## 14. » (y los anteriores desde antes): si se corre alguno, éste después.
    escribe_diferencias_luna_i299.py"""
import difflib
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
D = N / "DIFERENCIAS.md"
ALIAS = "gpt-luna-codex"
T = N / ALIAS / "maquinaria"
RESP = N / "tmp" / "luna_i299" / "respaldo"
PARCHEADO = N / "tmp" / "luna_i299" / "relevo_mac_parcheado.py"
PARCHE = N / "tmp" / "luna_i299" / "parche_relevo_i299.diff"
BASE_CLAUDE = N / "tmp" / "i299_respaldo" / "relevo_mac.py"
ENS = N / ALIAS / "ensayo_cli_i299_20261214_202313"
ENS_1 = N / ALIAS / "ensayo_cli_i299_20261214_202150"
REG_CLI = N / ALIAS / "ensayo_cli_20261214_202427"
REG_S1H = N / ALIAS / "ensayo_s1h_20261214_202503"
H_ANTES, H_DESPUES = N / "huellas_gpt-luna-codex_ANTES_LUNA_I299.json", N / "huellas_gpt-luna-codex_DESPUES_LUNA_I299.json"
HC_ANTES, HC_DESPUES = N / "huellas_claude-opus-cc_ANTES_LUNA_I299.json", N / "huellas_claude-opus-cc_DESPUES_LUNA_I299.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linea_resultado(d):
    ls = [x for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines() if x.startswith("== RESULTADO")]
    return ls[-1].strip("= ").strip() if ls else "(sin línea de resultado)"


def no_pasan(d):
    return [x[len("[NO PASA] "):].split(" · ", 1)[0] for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines()
            if x.startswith("[NO PASA] ")]


def dif(a, b, nombre):
    return "".join(difflib.unified_diff(Path(a).read_text(encoding="utf-8").splitlines(True),
                                        Path(b).read_text(encoding="utf-8").splitlines(True),
                                        nombre + " (antes)", nombre + " (después)", n=0))


ha, hd = json.loads(H_ANTES.read_text(encoding="utf-8")), json.loads(H_DESPUES.read_text(encoding="utf-8"))
P = str(N / ALIAS) + "/"
a, b = ha["huellas"], hd["huellas"]
cambia = sorted(k[len(P):] for k in a if k in b and a[k] != b[k])
desap = sorted(k[len(P):] for k in a if k not in b)
nuevas = sorted(k[len(P):] for k in b if k not in a)
raices_nuevas = sorted({k.split("/")[0] for k in nuevas})
PC = str(N / "claude-opus-cc") + "/"
FUERA = ("maquinaria/relevo/real/", "maquinaria/tandas/real/", "maquinaria/tandas/congeladas/")


def codigo_claude(k):
    r = k[len(PC):]
    return k.startswith(PC) and not r.startswith(FUERA) and not r.startswith("ensayo_") and "/__pycache__/" not in r


ca = {k: v for k, v in json.loads(HC_ANTES.read_text(encoding="utf-8"))["huellas"].items() if codigo_claude(k)}
cb = {k: v for k, v in json.loads(HC_DESPUES.read_text(encoding="utf-8"))["huellas"].items() if codigo_claude(k)}
dist_claude = sorted(k for k in set(ca) | set(cb) if (ca.get(k) or [None])[0] != (cb.get(k) or [None])[0])
assert sha(BASE_CLAUDE) == sha(RESP / "relevo_mac.py"), "la base del parche no es la de este árbol"
assert sha(PARCHEADO) == sha(N / "claude-opus-cc" / "maquinaria" / "relevo" / "relevo_mac.py")
assert cambia == ["maquinaria/comun/entradas.py", "maquinaria/relevo/relevo_mac.py", "maquinaria/tandas/lanza_tanda_c3.py"], cambia
assert not desap and not dist_claude
V = dict(ent_antes=sha(RESP / "entradas.py"), ent=sha(T / "comun" / "entradas.py"),
         dif_ent=dif(RESP / "entradas.py", T / "comun" / "entradas.py", "maquinaria/comun/entradas.py"),
         lz_antes=sha(RESP / "lanza_tanda_c3.py"), lz=sha(T / "tandas" / "lanza_tanda_c3.py"),
         dif_lz=dif(RESP / "lanza_tanda_c3.py", T / "tandas" / "lanza_tanda_c3.py", "maquinaria/tandas/lanza_tanda_c3.py"),
         rm_antes=sha(RESP / "relevo_mac.py"), rm_parche=sha(PARCHEADO), rm=sha(T / "relevo" / "relevo_mac.py"),
         parche=sha(PARCHE)[:16], n_parche=len(PARCHE.read_text(encoding="utf-8").splitlines()),
         dif_rm=dif(PARCHEADO, T / "relevo" / "relevo_mac.py", "maquinaria/relevo/relevo_mac.py (con el parche de I299)"),
         ens=sha(N / "ensayo_cli_i299_luna.py")[:16], res=linea_resultado(ENS), res_1=linea_resultado(ENS_1),
         no_1=", ".join(no_pasan(ENS_1)), ens_dir=ENS.name, ens_1_dir=ENS_1.name,
         reg_cli=linea_resultado(REG_CLI), reg_cli_no=", ".join(no_pasan(REG_CLI)), reg_cli_dir=REG_CLI.name,
         reg_s1h=linea_resultado(REG_S1H), reg_s1h_no=", ".join(no_pasan(REG_S1H)), reg_s1h_dir=REG_S1H.name,
         n_antes=ha["n"], n_despues=hd["n"], nuevas=len(nuevas),
         raices=", ".join("`%s/` (%d)" % (r, sum(1 for k in nuevas if k.split("/")[0] == r)) for r in raices_nuevas),
         n_claude=len(set(ca) | set(cb)), prechk=sha(N / "tmp" / "luna_i299" / "precheck_luna.py")[:16],
         fija=sha(N / "tmp" / "luna_i299" / "fija_entradas_luna.py")[:16])

s = D.read_text(encoding="utf-8")
corte = s.find("\n## 15. ")
antes = s if corte < 0 else s[:corte]
assert antes == (RESP / "DIFERENCIAS.md").read_text(encoding="utf-8").rstrip("\n") + "\n" or \
    antes == (RESP / "DIFERENCIAS.md").read_text(encoding="utf-8"), "lo anterior a §15 ya no es lo de la copia"
o = []
w = o.append
w("""
## 15. 14-dic · gpt-luna-codex sigue la cadena: S3 E0 y el relevo del Mac por la CLI de Codex, dentro del encierro

Cuarto encargo (14-dic, 20:06). Adrián decidió (I302) que GPT-6 Luna siga por la cadena completa, como brazo exploratorio.
Su repetición S1h E0 acabó a las 19:49 CONGELADA (3 de 5). Aquí se lleva al árbol de Luna lo mismo que en el de Claude
(§12 y §13), en seco y sin ningún modelo.

- Sólo se tocó `gpt-luna-codex/maquinaria/` y los guiones de N.
- `claude-opus-cc/` no se tocó: su prueba real lee ese árbol. Se comprobó por huella al acabar (15.6).
- No se tocaron `plantillas/`, el resto de `comun/`, `cli_r3.py`, `mantle_r3.py`, la configuración de Codex, el perfil ni el
  cebo.
- Tampoco se tocó la copia del despliegue (`runtime/despliegue_r3/comun/`, `acta_r3.py`). Irá tras la S3, como en Claude.

### 15.1 Qué cambia

1. **`comun/entradas.py`** (`%(ent_antes)s` → `%(ent)s`): sólo las tres constantes de huella, con dos líneas de comentario.
   - La v2 y la c_S1 son las de este brazo: el sha256 de `tandas/congeladas/liberacion_v2.json` y `calibracion_S1.json`.
     Se calculó con `mantle_r3.sha`, que es la función con la que compara `comprueba_congeladas_s1`, y coincide con lo que
     dice el encargo.
   - La c_G1 queda en `None` hasta la S3 de este brazo.
   - El cambio lo hizo un guion, `tmp/luna_i299/fija_entradas_luna.py` (`%(fija)s…`), que comprueba que no cambia nada más.

```diff
%(dif_ent)s```

2. **`tandas/lanza_tanda_c3.py`** (`%(lz_antes)s` → `%(lz)s`): la parada limpia de I299 en el bucle de S3 por la CLI.
   - Si la guarda o el encierro se niegan antes de una llamada (`ErrorCLI`), no se llama.
   - La tanda para con «parada» en `corrida.json` y rc 5, sin traza.
   - Es el mismo código que en Claude salvo el comentario. S1h queda como estaba.

```diff
%(dif_lz)s```

3. **`relevo/relevo_mac.py`** (`%(rm_antes)s` → `%(rm)s`), en dos pasos:
   - **El parche de I299 de Claude**, aplicado con `patch` byte a byte (`tmp/luna_i299/parche_relevo_i299.diff`, %(n_parche)d
     líneas, `%(parche)s…`). La base de este árbol era la misma que la de Claude antes de I299 (`%(rm_antes)s`), y el
     resultado es el `relevo_mac.py` de Claude de hoy (`%(rm_parche)s`). Lo que trae está en §12.
   - **Lo propio de Codex**, encima de eso. Va abajo el diff entero.

   Lo propio de Codex:
   - **Encierro.** La autoprueba del encierro corre al **lanzar**, antes de la fila «inicio» del libro: si falla, no se lanza
     y no queda ni corrida ni fila. Corre otra vez en la **orden interna**, antes de la primera petición. Las dos van al
     libro y al registro «arranque», con el encierro. La guarda y el encierro (perfil, cebo y las tres carpetas, con sus
     huellas) los comprueba `cli_r3` otra vez antes de **cada** llamada; si se niegan, «relevo_parado» y rc 16.
   - **Un Llamador nuevo por petición**, con su carpeta `razonamiento/peticion_<id>/`.
     - Por qué: el Llamador de Codex escribe el sistema en `cli_sistema.txt` de su carpeta y no admite otro, y el sistema de
       C2 y el de C3 no son el mismo.
     - Con un solo Llamador, como el de Claude, la primera C3 tras una C2 se negaba («el sistema de este paso ya está escrito
       y es otro»). Lo prueba U1 del ensayo.
     - Cada petición abre así un hilo nuevo de Codex («exec», nunca «exec resume»).
     - El Llamador de la corrida queda para guardar las respuestas (un método sin estado). El resumen de la parada cuenta las
       invocaciones de la corrida.
   - **Transporte.** La línea «Transporte:» de la autorización del relevo nombra el encierro.
   - **Tabla de clases.** Es la de I301, sin cambios: límite de uso y guarda → `relevo_parado`; TIMEOUT → `transporte_tiempo`;
     no arranca, rc, JSON, error o sin respuesta → `transporte_arnes`; sesión → `transporte_custodia`; modelo cambiado →
     `otro_modelo`; herramienta → `forma`, con parada.
   - **Fila nueva, PROPUESTA (no está en I301):** `CLASE_SISTEMA_IO_CLI = "relevo_parado"`.
     - Cuándo: el sistema que lee Codex en «io» ya no es, al acabar la llamada, el que escribió el relevo
       (`sistema_io_cambiado`, que sólo da `cli_r3` con Codex).
     - Qué hace: la respuesta no se usa y el relevo se para (rc 16).
     - Por qué esa clase: es la custodia del encierro, como la guarda. Lo deciden las personas.
   - **El ancla del modelo servido, en este árbol.**
     - Codex no dice qué modelo sirve: sus eventos `--json` no traen «model». Por eso `cli_r3` admite el pedido
       (`gpt-6-luna`), declarado («se admite el pedido, declarado»), y la sonda no da ancla (`modelo_servido` vacío).
       `relevo_mac` pasa `--ancla -` y el Llamador va sin ancla.
     - Lo que sí fija el modelo pedido: la configuración con su huella (`47c7a2fd…`, en `mantle_r3.MODELOS_CLI`) y `-m
       gpt-6-luna` en cada orden. Además, la sonda vigente (la última, de esta configuración, de menos de 24 h) tiene que
       haber pasado.
     - Con el Codex de hoy **`otro_modelo` no puede saltar**. Sólo saltaría si algún evento trajera un «model» que no
       empezara por `familia_servida` (`gpt-6-luna`). No hay ancla con la que comparar ni se inventa ninguna.
     - Esa rama la prueba R0b del ensayo, con registros sintéticos. La CLI falsa, en modo codex, nunca da «model».

```diff
%(dif_rm)s```

### 15.2 Comprobación previa, antes de cada cambio (`tmp/luna_i299/precheck_luna.py`, `%(prechk)s…`)

**Qué se miró.** Se buscaron, como cadena literal, las huellas de lo que se iba a cambiar: `lanza_tanda_c3.py` 3e20cc5d…,
`relevo_mac.py` e6da539f…, `entradas.py` cf8b9226… y el árbol de `comun/`. Como control, también `mantle_r3.py` y
`cli_r3.py`. Los registros:
- de S1g y S1h: `AUTORIZACION_E0.txt`, `resultado_E0.json`, `preparacion/manifiesto.json` y `preparacion/mensaje_c3_s1.json`;
- `CONGELADA_S1.json`, `libro_cli.jsonl` y las cuatro `sonda_cli/*/sonda.json`.

No se entró en `S1g/E0/` ni en `S1h/E0/`. De cada registro se imprimieron sólo los nombres de sus campos de huella.

**Qué salió:**
- Ningún registro fija `lanza_tanda_c3.py`, `relevo_mac.py` ni el árbol de `comun/`. No existe `relevo/real`, así que no hay
  autorización del relevo.
- **La única aparición** es `procedencia.comun["entradas.py"]` (cf8b9226…) en `mensaje_c3_s1.json` de S1g y de S1h. Es
  procedencia histórica, como la de §13.2: el lanzador sólo vuelve a leer de la procedencia `construye_py_sha256`, `ids_cortos`
  y `tokens_estimados`. Sí cambia una cosa: un `mensaje_c3_s1.json` preparado HOY ya no tiene el sha256 del de entonces
  (A3 del ensayo de S1h, en 15.3).
- `CONGELADA_S1.json` fija las huellas de sus ficheros, `mensaje_sha` y `preparacion_manifiesto_sha256`. Ninguno cambia.
- El libro y las sondas fijan la configuración, el perfil y las autorizaciones. Ninguno cambia.
- No se paró nada.

### 15.3 Ensayos (sin modelos, cuentas, ssh ni red; nada escrito en `tandas/real`, `tandas/congeladas` ni `relevo/`)

**`ensayo_cli_i299_luna.py`** (nuevo, `%(ens)s…`; sale de `ensayo_cli_i299.py`, con el escenario de Codex de
`ensayo_s1h_cli.py`): **%(res)s** (`%(ens_dir)s/`). Cubre:
- **0**, en real y sólo leyendo:
  - las rutas y la clave del relevo;
  - la tabla de clases (I301 más la propuesta), toda dentro del vocabulario cerrado;
  - las huellas del brazo = las de sus ficheros = las del encargo, y la c_G1 en None;
  - **la comprobación «0»**: lo que comprueba `prepara S3` por huella con la v2 del brazo ya no se niega, y lo que espera a
    la S3 (c_G1, `anclas_prueba`) sigue bloqueado.
- **S**: S3 E0 por la CLI dentro del encierro, con 5 hilos nuevos: el cebo no se lee y el control sí. Y dos cortes:
  - S6: el perfil del encierro cambia durante S3. La llamada 2 se niega antes de invocar y la tanda para sin traza (rc 5,
    INCOMPLETA). Es el arreglo de 15.1.2.
  - S7: el sistema de «io» cambia (rc 5).
- **K**: `prepara S3` EN REAL sobre una copia del árbol. Con las huellas de Kimi se niega; con las del brazo (9e4afcc5…),
  que no son las de la copia, también; con las de la copia pasa.
- **U**: un solo Llamador para C2 y C3 se niega en la C3 (15.1.3).
- **R**: el relevo por la CLI, de R0 a R21. Incluye:
  - R2: la autoprueba al lanzar y en la orden interna;
  - R3b: dos sistemas, dos carpetas `peticion_<id>`;
  - R12 y R13: el encierro cambia a mitad: la siguiente se niega y `autoriza` también;
  - R14: el sistema de «io» cambia → `relevo_parado` (la propuesta);
  - R15: con un perfil que no niega el cebo, la autoprueba falla y no se lanza;
  - R21: el texto del cebo no está en ningún fichero.
- **G**: el bucle `fase13c --seco` de punta a punta, primero con `relevo_falso.py` y después con el relevo por la CLI. Dan las
  mismas peticiones, las mismas decisiones y los mismos ensayos; `repite.py` da 0 diferencias; en «io», un sistema por
  política.
- **Z**: el libro real de Bedrock, `tandas/real`, `tandas/congeladas`, `relevo/cli`, `relevo/real` (no existe), las carpetas
  reales del encierro y el código, sin cambios; ningún proceso del ensayo vivo.

La primera pasada (`%(ens_1_dir)s/`) dio %(res_1)s. Fallaron dos expectativas **del propio ensayo**, no del código: %(no_1)s.
- **0d:** la v2 de control la niega antes otra comprobación (la salida de S1 es de otra v2). Ahora sólo se exige que se
  niegue, como en el ensayo de Claude.
- **G7:** en «io» estaba también el sistema de la sonda del lanzador. Ahora se cuentan los que aparecen tras ella.
- Se corrigió el ensayo y se repitió entero.

**Regresiones:**
- **`ensayo_cli.py gpt-luna-codex`**: %(reg_cli)s (`%(reg_cli_dir)s/`). No pasa: %(reg_cli_no)s.
  - Falla sólo en `intento_posterior`: la S1h real ya existe y es el intento posterior de S1g. No viene de este cambio.
  - El resto de 0c pasa: mensaje b702ccc9…, A15, escáner, preregistro, dominio y anclas.
- **`ensayo_s1h_cli.py`** (del otro agente; no se toca): %(reg_s1h)s (`%(reg_s1h_dir)s/`). No pasan: %(reg_s1h_no)s.
  - **00b, 0a, 0b y Z1** fijan el árbol de ANTES de la S1h real: sin `real/S1h`, sin `tandas/congeladas` y sin intento
    posterior de S1g.
  - **00c y Z2** fijan el lanzador en 3e20cc5d…, el de antes de este cambio.
  - **A3** sí viene de este cambio: el `mensaje_c3_s1.json` que se prepara hoy lleva en su procedencia la huella de
    `comun/entradas.py` nueva.
    - El `.txt` y el `mensaje_sha` siguen iguales (b702ccc9…).
    - Comprobado por código sin abrir el real: el json del ensayo, con la huella de antes (cf8b9226…) puesta en
      `procedencia.comun["entradas.py"]`, da exactamente el sha256 de la S1g real (993e8f31…).
  - Lo demás pasa: la S1h del ensayo, con CONGELADA y E1, igual que antes.

### 15.4 Lo que queda sin comprobar

- **Codex de verdad dentro del encierro en el relevo.** Nada real se ejecutó. La autoprueba REAL del encierro con el perfil
  del árbol sí pasa (0e de `ensayo_cli.py`, sólo `/bin/cat` y `node`). La sonda y la S1h real las hizo el otro agente.
- **El ancla del modelo servido.** No se puede comprobar con Codex (15.1.3). `otro_modelo` sólo está probado con registros
  sintéticos.
- **`sistema_io_cambiado` → `relevo_parado`** es una PROPUESTA fuera de I301. Lo deciden las personas.
- **Lo que espera a la S3 real de este brazo:**
  - `autoriza` y `lanza` del relevo se niegan hoy en real, porque `anclas_prueba` no encuentra la c_G1 congelada. Es lo
    que debe pasar.
  - Tras la S3 faltan C_G1 en `comun/entradas.py`, la copia `runtime/despliegue_r3/comun/`, `acta_r3.py` y el acta (§14
    en Claude).
  - La carpeta remota `~/exp2_g1_r3_gpt-luna-codex/relevo` de gpuedge no se ha mirado.
- **Tiempos.** La configuración de Codex corta una llamada a los 1800 s y el bucle espera la respuesta como mucho
  `TOPE_RELEVO_S` = 1920 s. Caben, con 120 s de margen para la guarda y la publicación; en real no está medido.
- En real, cada llamada exige que la carpeta de trabajo del encierro (`…/vacio-2026-12-14/x`) siga vacía y que el sistema
  de «io» no haya cambiado.

### 15.5 Órdenes de S3 E0 de este brazo (NO ejecutadas; desde `gpt-luna-codex/maquinaria/tandas/`, con `/usr/bin/python3 -I -B`)

La sonda vigente es la de las 18:33 de hoy (`sonda_cli/20261214_183315_805819`). `mantle_r3.sonda_vigente` la da por buena en
real (comprobado por código, sin imprimir nada de ella), sin ancla. Vale hasta mañana a las 18:33; si `llama` va después,
hace falta otra `sonda` con esta configuración.

```
lanza_tanda_c3.py prepara S3 --liberacion /Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/tandas/congeladas/liberacion_v2.json --sha-liberacion 9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c
lanza_tanda_c3.py autoriza S3 E0 <<'FIN_DEL_SI_DE_ADRIAN_MANTLE'      (o --palabras-de F)
<las palabras de Adrián>
FIN_DEL_SI_DE_ADRIAN_MANTLE
lanza_tanda_c3.py llama S3 E0 --mensaje-sha <el mensaje_sha que imprime prepara> --config /Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/relevo/cli/config_cli_gpt-luna-codex.json --sha-config 47c7a2fd2c395e14678ece4a5640785b070dece79b49b7c49fd9eb846d75c9ce --autorizacion /Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/tandas/real/S3/AUTORIZACION_E0.txt
```

### 15.6 Huellas

- **`gpt-luna-codex/`:** antes `huellas_gpt-luna-codex_ANTES_LUNA_I299.json` (%(n_antes)d rutas), después
  `huellas_gpt-luna-codex_DESPUES_LUNA_I299.json` (%(n_despues)d).
  - Cambian sólo los tres ficheros de 15.1: `comun/entradas.py`, `relevo/relevo_mac.py` y `tandas/lanza_tanda_c3.py`.
  - No desaparece nada.
  - Hay %(nuevas)d rutas nuevas, todas de carpetas de ensayo: %(raices)s.
- **`claude-opus-cc/`, sólo el código:** fuera quedan `relevo/real/`, `tandas/real/` y `tandas/congeladas/`, que cambian solos
  con la prueba en marcha, y las carpetas `ensayo_*`.
  - Se compararon %(n_claude)d rutas por sha256, con **0 diferencias** (`tmp/luna_i299/compara_claude_codigo.py`).
  - En `claude-opus-cc/` no se escribió nada.
- **Guiones nuevos:** `ensayo_cli_i299_luna.py`, `herramientas/escribe_diferencias_luna_i299.py` y, en `tmp/luna_i299/`,
  `precheck_luna.py`, `fija_entradas_luna.py` y `compara_claude_codigo.py`. Las copias de antes están en
  `tmp/luna_i299/respaldo/`.

### 15.7 Avisos

- `ensayo_s1h_cli.py` y `ensayo_cli.py gpt-luna-codex` ya no pueden dar todo en verde en este árbol (15.3): fijan el estado
  de antes. No se tocaron.
- Este escritor reescribe desde «## 15. ». Los anteriores (§12, §13, §14…) reescriben desde su sección y borrarían ésta: si
  se corre alguno, éste después.
""" % V)
nuevo = antes + "".join(o)
D.write_text(nuevo, encoding="utf-8")
print("DIFERENCIAS.md: %s → %s (%d líneas)" % (sha(RESP / "DIFERENCIAS.md")[:16], sha(D)[:16], len(nuevo.splitlines())))
