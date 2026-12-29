#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md la sección 13 (14-dic, encargo «bloqueo C» de las 19:12): en el árbol de claude-opus-cc,
comun/entradas.py fija las huellas congeladas del PROPIO brazo. Reescribe desde «## 13. » hasta el final y deja BYTE A BYTE lo
anterior. Sólo código y metadatos (sha256, diff de entradas.py contra la copia de antes en tmp/bloqueoC_respaldo/, los
recuentos de los ensayos y la comparación de huellas).
OJO: escribe_diferencias_i299.py reescribe desde «## 12. » y escribe_diferencias_cli.py desde «## 10. » hasta el final (se
llevarían ésta): si se vuelve a correr alguno, correr éste después.
    escribe_diferencias_bloqueoC.py"""
import difflib
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
D = N / "DIFERENCIAS.md"
T = N / "claude-opus-cc" / "maquinaria"
RESP = N / "tmp" / "bloqueoC_respaldo"
ENT, ENT_ANTES = T / "comun" / "entradas.py", RESP / "entradas.py"
COPIA_DESPL = T / "runtime" / "despliegue_r3" / "comun" / "entradas.py"
ACTA = T / "runtime" / "despliegue_r3" / "ACTA_R3.json"
ENS_I299 = N / "claude-opus-cc" / "ensayo_cli_i299_20261214_191943"
ENS_CLI = N / "claude-opus-cc" / "ensayo_cli_20261214_192047"
H_ANTES, H_DESPUES = N / "huellas_claude-opus-cc_ANTES_BLOQUEOC.json", N / "huellas_claude-opus-cc_DESPUES_BLOQUEOC.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linea_resultado(d):
    ls = [x for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines() if x.startswith("== RESULTADO")]
    return ls[-1].strip("= ").strip() if ls else "(sin línea de resultado)"


def pasa(d, prefijos):
    """Las comprobaciones de esos prefijos, con su veredicto (de SALIDA.txt del ensayo: sólo las líneas [PASA]/[NO PASA])."""
    out = []
    for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines():
        for v in ("[PASA] ", "[NO PASA] "):
            if x.startswith(v) and x[len(v):].split(" ", 1)[0] in prefijos:
                out.append((v.strip(), x[len(v):].split(" · ", 1)[0]))
    return out


ha, hd = json.loads(H_ANTES.read_text(encoding="utf-8")), json.loads(H_DESPUES.read_text(encoding="utf-8"))
P = str(N / "claude-opus-cc") + "/"
a, b = ha["huellas"], hd["huellas"]
cambia = sorted(k[len(P):] for k in a if k in b and a[k] != b[k])
desap = sorted(k[len(P):] for k in a if k not in b)
nuevas = sorted(k[len(P):] for k in b if k not in a)
nuevas_fuera = [k for k in nuevas if not k.startswith((ENS_I299.name, ENS_CLI.name))]
diff = "".join(difflib.unified_diff(ENT_ANTES.read_text(encoding="utf-8").splitlines(True),
                                    ENT.read_text(encoding="utf-8").splitlines(True),
                                    "maquinaria/comun/entradas.py (antes)", "maquinaria/comun/entradas.py (después)", n=1))

s = D.read_text(encoding="utf-8")
corte = s.find("\n## 13. ")
antes = s if corte < 0 else s[:corte + 1]          # lo anterior, sin tocar ni un byte
o = []
w = o.append
w("""
## 13. 14-dic · bloqueo C quitado en el árbol de claude-opus-cc: las huellas congeladas del propio brazo

Encargo de la cadena de Opus (14-dic, 19:12): que `comun/entradas.py` de `claude-opus-cc/maquinaria/` (y sólo ahí) fije las
congeladas de ESTE brazo, para que en real se puedan hacer `prepara S3`, `autoriza S3 E0` y `llama S3 E0`. Cambio mecánico:
tres constantes de huella. No se toca ningún otro valor de `entradas.py`, ni `plantillas/`, ni el resto de `comun/`.

### 13.1 Qué cambia

| constante | antes (Kimi) | después (este brazo) |
|---|---|---|
| `V2_CONGELADA_SHA` | `7f94d433…` | `%(v2)s` (sha256 de `tandas/congeladas/liberacion_v2.json`) |
| `C_S1_CONGELADA_SHA` | `6a2aa788…` | `%(c1)s` (sha256 de `tandas/congeladas/calibracion_S1.json`) |
| `C_G1_CONGELADA_SHA` | `44daa6ad…` | `None` (no hay c_G1 de este brazo; saldrá de su S3) |

- **La función de huella** es la de quien compara: `mantle_r3.comprueba_congeladas_s1` usa `sha()`, el sha256 del fichero
  (`sha(d / n) != h`). Las dos se calcularon por código, sin abrir el contenido de las congeladas, y coinciden con las del
  encargo (55ac7049…, 8ec0eaaa…).
- **`None` en la c_G1 lo admite el código.** Es como la dejó la A21 §5. En real, `mantle_r3.comprueba_congelada_s3` mira
  primero que exista `CONGELADA_S3.json` («no hay calibración de S3 congelada»); con None se niega con «no está fijada».
  `C_G1_CONGELADA_SHA` no se usa en ningún otro sitio: sólo en `mantle_r3.py`, líneas 823–827.
- Encima de las tres constantes van dos líneas de comentario que dicen de dónde salen (son de este brazo; las de Kimi eran
  7f94d433…, 6a2aa788… y 44daa6ad…).
- sha256 de `maquinaria/comun/entradas.py`: `%(ent_antes)s` → `%(ent_despues)s`.

```diff
%(diff)s```

### 13.2 Comprobación previa, antes de tocar nada

La pregunta: ¿algún registro ya escrito de este árbol fija la huella de `comun/entradas.py` (`cf8b9226…`) o la del árbol
`comun/` (`7e37f4a9…`) de forma que el cambio invalide la S1g congelada? Se buscaron las dos huellas como cadena literal en esos
registros, y de cada registro se listaron sólo los NOMBRES de sus campos de huella
(`tmp/precheck_bloqueoC.py`). No se imprimió ningún contenido ni ningún valor.

- **0 apariciones**, y ningún campo que se refiera a `comun/`, en:
  - `tandas/real/S1g/AUTORIZACION_E0.txt`, `resultado_E0.json`, `E0/corrida.json` y `preparacion/manifiesto.json`;
  - `tandas/congeladas/CONGELADA_S1.json`;
  - `tandas/real/libro_cli.jsonl` y `tandas/real/entradas_S1*/…`.
- **`CONGELADA_S1.json`** fija `mensaje_sha` y `preparacion_manifiesto_sha256`, además de las huellas de v2, c_S1 y
  salida_S1. Ninguna cambia: el mensaje y el manifiesto de S1g siguen siendo los mismos ficheros, y `mensaje_sha` es la huella
  de sistema + usuario, no de la procedencia.
- **1 aparición** en `tandas/real/S1g/preparacion/mensaje_c3_s1.json`, en `procedencia.comun["entradas.py"]`.
  - `construye.py` la apunta al montar el mensaje: es la procedencia de con qué `entradas.py` se montó el de S1g.
  - Ningún código la vuelve a leer. Se buscó `"entradas.py"` en `relevo/`, `tandas/`, `plantillas/`, `comun/`, `runtime/` y
    `runtime/despliegue_r3/`: sólo la escribe `construye.py`, y `acta_r3.py` lee la copia del despliegue.
  - La versión que apunta difiere de la de ahora SÓLO en estas tres constantes, que no entran en el mensaje.
  - Queda como registro histórico y no invalida nada.
- **`runtime/despliegue_r3/ACTA_R3.json`** fija `comun.ficheros.entradas.py` (`cf8b9226…`) y el árbol `comun` (`7e37f4a9…`,
  el de la copia y el del origen). Son los de la COPIA que va con el despliegue, no los de `maquinaria/comun`: por eso esa copia
  no se toca (13.3).

Veredicto: nada escrito fija `maquinaria/comun/entradas.py` de forma que el cambio invalide la S1g congelada, y se siguió.
Copia de antes: `tmp/bloqueoC_respaldo/entradas.py` (`cf8b9226…`).

### 13.3 La copia de `comun/` del despliegue: NO se toca

`runtime/despliegue_r3/comun/entradas.py` sigue en `%(despl)s…`, la de Kimi, igual que el origen que apunta el acta.

- Ningún código compara `maquinaria/comun` con esa copia.
- La copia la usa el bucle del gemelo (`fase13c_g1sim.py`, en el despliegue), que no lee estas tres constantes: en `runtime/`
  sólo las nombra la propia copia de `entradas.py`.
- La `ACTA_R3.json` ya escrita (`%(acta)s…`, sin cambios) fija su árbol. Cambiarla haría que `acta_r3.comprueba`, el paso (d) de
  `fase13c_g1sim.py`, se negara con «comun/ no es el del acta» hasta rehacer el acta. Así que no «tiene que seguir igual» a la
  del árbol: lo que tiene que seguir igual es su acta.

### 13.4 `acta_r3.py` y `COMUN_ORIGEN`: no se cambian; esto haría falta cuando exista la c_G1

1. **Línea 43:** `COMUN_ORIGEN = R3 + "/maquinaria/comun"` pasa a ser
   `COMUN_ORIGEN = "%(origen)s"`.
2. **Línea 44, `MANIFIESTO_COMUN`:** este brazo no tiene `pruebas/comun/MANIFIESTO.txt`.
   - Si se deja el de Kimi, el acta apuntará `entradas.py` en «no_casan».
   - Si se apunta a un fichero que no existe, el campo no se escribe.
   - Es un campo informativo: ningún código lee `manifiesto_de_su_agente` ni `copia_igual_que_el_origen`. Lo decide quien lo
     vea.
3. **Después:**
   - copiar `maquinaria/comun` a `runtime/despliegue_r3/comun` (rsync sin `__pycache__`, como dice el comentario de la
     línea 43; hoy sólo cambiaría `entradas.py`);
   - `acta_r3.py escribe --rehaz`, que da un acta nueva con sha nuevo: es el que se teclea en `--acta-sha` de `fase13c`
     (ningún código del relevo lo fija; se buscó `006a5173…`);
   - `acta_r3.py manifiesto`, si el MANIFIESTO del despliegue tiene que seguir al día.
4. **Ojo:** hoy el acta deja `entradas.liberacion` y `entradas.calibracion` en null, y `fase13c_g1sim.py` en real para con
   «el acta tiene huecos» (líneas 758–759). Antes de rehacerla, hay que poner en el despliegue `liberacion_v2.json` (`55ac…`)
   y `calibracion_S3.json` (la c_G1).
5. Y `C_G1_CONGELADA_SHA` pasa a ser el sha256 de `tandas/congeladas/calibracion_S3.json` de este brazo cuando su S3 congele.

### 13.5 Ensayos (sin llamar a ningún modelo ni a ninguna cuenta; nada escrito en `tandas/real` ni en `tandas/congeladas`)

`ensayo_cli_i299.py` (`4e6a944d…` → `%(ens)s…`) cambia en tres sitios:

- **0c, al revés que antes.** Antes comprobaba el bloqueo; ahora comprueba que las fijadas son las de los ficheros del brazo,
  que la c_G1 está en None y que no hay `calibracion_S3`.
- **0d, nueva. En REAL, sin escribir:** se llaman las mismas funciones que `prepara S3` comprueba antes de montar el mensaje.
  - `ancla_enmiendas("S3")`: `comprueba_enmiendas_s3`, y después `comprueba_congeladas_s1` sin v2, porque el manifiesto de S3
    no existe;
  - `salida_s1_de(v2)` y la rejilla;
  - además, la v2 que llevaría el manifiesto, una v2 que no es (control) y `anclas_prueba` del relevo.
  - Se comprueba que `tandas/real` y `tandas/congeladas` no cambian (nombres, tamaños y fechas).
- **K0–K3, nuevas.** `prepara S3` EN REAL (sin `MANTLE_ENSAYO`) sobre una COPIA del árbol, en la carpeta del ensayo, con las
  congeladas de un S1g del ensayo (CLI falsa):
  - con las huellas de Kimi se niega;
  - con las que fija ahora el árbol (las del brazo, que no son las de la copia) se niega igual, así que la comparación sigue
    viva;
  - con las de la copia pasa: rc 0, `ensayo_en_seco` false, la v2 de la copia y la salida de S1 de esa v2.
  - La copia no lleva `tandas/real`, `relevo/real` ni nombres vetados.

""")
VAL = {"v2": "", "c1": "", "ent_antes": sha(ENT_ANTES), "ent_despues": sha(ENT), "diff": diff,
       "despl": sha(COPIA_DESPL)[:16], "acta": sha(ACTA)[:16], "origen": str(T / "comun"), "ens": sha(N / "ensayo_cli_i299.py")[:16]}
sys.path.insert(0, str(T / "relevo"))
import mantle_r3 as R                                    # noqa: E402  (sólo para leer las constantes y la función de huella)
VAL["v2"], VAL["c1"] = R.CE.V2_CONGELADA_SHA, R.CE.C_S1_CONGELADA_SHA
assert VAL["v2"] == R.sha(R.MAQ / "tandas" / "congeladas" / "liberacion_v2.json")
assert VAL["c1"] == R.sha(R.MAQ / "tandas" / "congeladas" / "calibracion_S1.json") and R.CE.C_G1_CONGELADA_SHA is None
o[-1] = o[-1] % VAL

w("Resultados:\n\n")
w("- `%s`: **%s**.\n" % (ENS_I299.name, linea_resultado(ENS_I299)))
for v, nombre in pasa(ENS_I299, ("0c", "0d", "K0", "K1", "K2", "K3")):
    w("  - %s %s\n" % (v, nombre))
w("- `%s` (regresión, `ensayo_cli.py claude-opus-cc`): **%s**.\n" % (ENS_CLI.name, linea_resultado(ENS_CLI)))
w("\n### 13.6 Huellas\n\n")
w("`%s` (%s, %d rutas) frente a `%s` (%s, %d rutas):\n\n" % (H_ANTES.name, ha["cuando"], ha["n"], H_DESPUES.name, hd["cuando"],
                                                         hd["n"]))
w("- cambian: %s;\n" % (", ".join("`%s`" % k for k in cambia) or "ninguna"))
w("- desaparecen: %d;\n" % len(desap))
w("- nuevas: %d, todas en las dos carpetas de ensayo nuevas (fuera de ellas: %d).\n" % (len(nuevas), len(nuevas_fuera)))
w("\n`runtime/despliegue_r3/comun/entradas.py` y `ACTA_R3.json` no cambian.\n")
w("\n### 13.7 Lo que queda, y avisos\n\n")
w("- **El relevo en real se sigue negando por la c_G1** (`anclas_prueba` → «no hay calibración de S3 congelada»). Se "
  "desbloquea cuando la S3 de este brazo congele, se fije su huella en `C_G1_CONGELADA_SHA` y se rehaga el acta (13.4).\n")
w("- **En real no se ha corrido nada que escriba:** ni `prepara`, ni `autoriza`, ni `llama` S3. La comprobación 0d sólo "
  "llama funciones que leen.\n")
w("- **Las pruebas heredadas de Kimi en el árbol siguen fijando sus valores.** Corridas contra este brazo, fallarían en esas "
  "aserciones:\n")
w("  - `pruebas/comun/prueba_comun.py`, líneas 1307, 2951 y 3043–3048;\n")
w("  - `pruebas/runtime/prueba_runtime_r3.py`, líneas 817–819;\n")
w("  - `pruebas/relevo/ensayo_relevo.py`, línea 1568 (`FIJADAS`).\n")
w("  No se tocan: están fuera del encargo, y los ensayos CLI no las corren.\n")
w("- **Los textos de dos motivos de `mantle_r3.py` siguen citando las huellas de Kimi** como «las que van» (líneas 464–465 "
  "con 7f94d433… y 6a2aa788…, y 824–825 con 44daa6ad…). Es sólo texto; `relevo/` no se toca.\n")

texto = "".join(o)
assert D.read_text(encoding="utf-8").startswith(antes)
D.write_text(antes + texto, encoding="utf-8")
print("DIFERENCIAS.md: %d bytes anteriores intactos; sección 13 de %d caracteres · sha256 %s" % (
    len(antes.encode("utf-8")), len(texto), sha(D)))
