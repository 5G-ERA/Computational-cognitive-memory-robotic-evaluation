#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md la sección 14 (14-dic, tercer encargo de las 19:32): el despliegue de la prueba por episodio del G1
simulado, listo en local para claude-opus-cc (c_G1 fijada, comun/ del brazo en el despliegue, v2 y c_G1 al lado, acta y
MANIFIESTO rehechos). Reescribe desde «## 14. » hasta el final y deja BYTE A BYTE lo anterior. Sólo código y metadatos.
OJO: escribe_diferencias_bloqueoC.py reescribe desde «## 13. » (y los anteriores desde antes): si se corre alguno, éste después.
    escribe_diferencias_despliegue.py"""
import difflib
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
D = N / "DIFERENCIAS.md"
T = N / "claude-opus-cc" / "maquinaria"
DESP = T / "runtime" / "despliegue_r3"
RESP = N / "tmp" / "despliegue_respaldo"
R3 = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
ENS_I299 = N / "claude-opus-cc" / "ensayo_cli_i299_20261214_193333"
ENS_CLI = N / "claude-opus-cc" / "ensayo_cli_20261214_193442"
H_ANTES, H_DESPUES = N / "huellas_claude-opus-cc_ANTES_DESPLIEGUE.json", N / "huellas_claude-opus-cc_DESPUES_DESPLIEGUE.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linea_resultado(d):
    ls = [x for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines() if x.startswith("== RESULTADO")]
    return ls[-1].strip("= ").strip() if ls else "(sin línea de resultado)"


def veredictos(d, prefijos):
    out = []
    for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines():
        for v in ("[PASA] ", "[NO PASA] "):
            if x.startswith(v) and x[len(v):].split(" ", 1)[0] in prefijos:
                out.append("%s %s" % (v.strip(), x[len(v):].split(" · ", 1)[0]))
    return out


def dif(a, b, nombre):
    return "".join(difflib.unified_diff(Path(a).read_text(encoding="utf-8").splitlines(True),
                                        Path(b).read_text(encoding="utf-8").splitlines(True),
                                        nombre + " (antes)", nombre + " (después)", n=0))


ha, hd = json.loads(H_ANTES.read_text(encoding="utf-8")), json.loads(H_DESPUES.read_text(encoding="utf-8"))
P = str(N / "claude-opus-cc") + "/"
a, b = ha["huellas"], hd["huellas"]
cambia = sorted(k[len(P):] for k in a if k in b and a[k] != b[k])
cambia_contenido = sorted(k[len(P):] for k in a if k in b and a[k][0] != b[k][0])
desap = sorted(k[len(P):] for k in a if k not in b)
nuevas = sorted(k[len(P):] for k in b if k not in a)
nuevas_fuera = [k for k in nuevas if not k.startswith((ENS_I299.name, ENS_CLI.name))]
A_viejo, A_nuevo = json.loads((RESP / "ACTA_R3.json").read_text(encoding="utf-8")), json.loads((DESP / "ACTA_R3.json").read_text(encoding="utf-8"))


def plano(d, pre=""):
    out = {}
    for k, v in d.items():
        p = pre + "/" + k if pre else k
        if isinstance(v, dict):
            out.update(plano(v, p))
        else:
            out[p] = v
    return out


pa, pn = plano(A_viejo), plano(A_nuevo)
claves_acta = sorted(k for k in set(pa) | set(pn) if pa.get(k) != pn.get(k) and "/casan" not in k)
orig = A_nuevo["comun"]["origen"]
man = orig.get("manifiesto_de_su_agente") or {}
V = dict(ent_antes=sha(RESP / "entradas_maq.py"), ent=sha(T / "comun" / "entradas.py"),
         dif_ent=dif(RESP / "entradas_maq.py", T / "comun" / "entradas.py", "maquinaria/comun/entradas.py"),
         acta_py_antes=sha(RESP / "acta_r3.py"), acta_py=sha(DESP / "acta_r3.py"),
         dif_acta=dif(RESP / "acta_r3.py", DESP / "acta_r3.py", "runtime/despliegue_r3/acta_r3.py"),
         despl_ent_antes=sha(RESP / "entradas_despl.py"), despl_ent=sha(DESP / "comun" / "entradas.py"),
         arbol_antes=A_viejo["comun"]["arbol"]["sha256"], arbol=A_nuevo["comun"]["arbol"]["sha256"],
         v2=sha(DESP / "liberacion_v2.json"), cg1=sha(DESP / "calibracion_S3.json"),
         acta_antes=sha(RESP / "ACTA_R3.json"), acta=sha(DESP / "ACTA_R3.json"), manif=sha(DESP / "MANIFIESTO.txt"),
         n_manif=len((DESP / "MANIFIESTO.txt").read_text(encoding="utf-8").splitlines()) - 3,
         cond=sha(DESP / "condiciones_ronda3.json"), prereg=sha(DESP / "PREREGISTRO_RONDA3.md"),
         prereg_r3=sha(R3 / "PREREGISTRO_RONDA3.md"), claves_acta=", ".join("`%s`" % k for k in claves_acta),
         man_f=man.get("fichero"), man_sha=str(man.get("sha256"))[:16], man_casan=len(man.get("casan") or []),
         man_no=man.get("no_casan"), copia_igual=orig.get("copia_igual_que_el_origen"), origen=orig.get("carpeta"),
         huecos=[k for k, x in A_nuevo["entradas"].items() if x["sha256"] is None], ens=sha(N / "ensayo_cli_i299.py")[:16],
         ens_antes=sha(RESP / "ensayo_cli_i299.py")[:16])
assert V["v2"] == A_nuevo["entradas"]["liberacion"]["sha256"] and V["cg1"] == A_nuevo["entradas"]["calibracion"]["sha256"]
assert V["cond"].startswith("3d34995451ef") and V["prereg"] == V["prereg_r3"] and V["prereg"].startswith("e4db30b284ed")

s = D.read_text(encoding="utf-8")
corte = s.find("\n## 14. ")
antes = s if corte < 0 else s[:corte]
o = []
w = o.append
w("""
## 14. 14-dic · el despliegue de la prueba por episodio del G1 simulado, listo en local para claude-opus-cc

Tercer encargo de la cadena de Opus (14-dic, 19:32). La S3 E0 real de este brazo acabó a las 19:27 CONGELADA (5 de 5), con
`calibracion_S3.json` 7a6f640b… y `CONGELADA_S3.json` d67ca03b… en `tandas/congeladas/`. Sin ssh, sin gpuedge y sin
modelos. Sólo en `claude-opus-cc/maquinaria/`.

### 14.1 Qué cambia

1. **`comun/entradas.py`** (`%(ent_antes)s` → `%(ent)s`): sólo `C_G1_CONGELADA_SHA`, de `None` al sha256 del fichero
   `tandas/congeladas/calibracion_S3.json`.
   - Es la función de quien compara: `mantle_r3.comprueba_congelada_s3` exige que `sha(fichero)` sea el valor de
     `CONGELADA_S3.json` y que ése sea la constante.
   - Las dos cosas se comprobaron por código, sin abrir el contenido.

```diff
%(dif_ent)s```

2. **`runtime/despliegue_r3/acta_r3.py`** (`%(acta_py_antes)s` → `%(acta_py)s`): sólo `COMUN_ORIGEN`, que ahora apunta al
   `comun/` de este árbol, con una línea de comentario encima.
   - `MANIFIESTO_COMUN` se deja como estaba, en el de Kimi, porque es sólo informativo: ningún código lee
     `manifiesto_de_su_agente` ni `copia_igual_que_el_origen`.
   - El acta dice por ello: `manifiesto_de_su_agente` = `%(man_f)s` (`%(man_sha)s…`), con `casan` = %(man_casan)d ficheros y
     `no_casan` = %(man_no)s.
   - También dice `origen.carpeta` = `%(origen)s` y `copia_igual_que_el_origen` = %(copia_igual)s.

```diff
%(dif_acta)s```

3. **El despliegue:**
   - `comun/` copiado de `maquinaria/comun` con `rsync -a --delete --exclude __pycache__`. El contenido sólo cambia en
     `entradas.py` (`%(despl_ent_antes)s…` → `%(despl_ent)s…`); `esquemas.py` y `puerta.py` tienen el mismo sha256 y sólo
     cambian de fecha. El árbol de `comun` pasa de `%(arbol_antes)s…` a `%(arbol)s…`.
   - `liberacion_v2.json` (`%(v2)s`) y `calibracion_S3.json` (`%(cg1)s`), copiados por código de `tandas/congeladas/`
     (`cp -p`, 0444, sin abrirlos), donde el acta los espera (`ENTRADAS`, junto a `fase13c_g1sim.py`).
   - **`acta_r3.py escribe --rehaz`**: `ACTA_R3.json` pasa de `%(acta_antes)s` a **`%(acta)s`**, que es el que se teclea
     en `--acta-sha`. Huecos: %(huecos)s. Claves que cambian: %(claves_acta)s.
   - **`acta_r3.py manifiesto`**: `MANIFIESTO.txt` nuevo, **`%(manif)s`**, con %(n_manif)d ficheros.
   - Sin cambios, comprobado por huella: `condiciones_ronda3.json` `%(cond)s` y `PREREGISTRO_RONDA3.md` `%(prereg)s` (el
     mismo que `R3/PREREGISTRO_RONDA3.md`).

### 14.2 Comprobación previa, antes de cada cambio (`tmp/precheck_despliegue.py`)

Se buscaron, como cadena literal, las huellas de lo que se iba a cambiar: `entradas.py` (el de hoy y el de Kimi), el árbol de
`maquinaria/comun` y el del despliegue, `acta_r3.py` y `ACTA_R3.json`. De cada registro se listaron sólo los nombres de sus
campos de huella.

- Registros mirados: S3 y S1g (`AUTORIZACION_E0.txt`, `resultado_E0.json`, `E0/corrida.json`, `preparacion/manifiesto.json`,
  los mensajes), `CONGELADA_S3.json`, `CONGELADA_S1.json` y `libro_cli.jsonl`.
- Ninguno fija `acta_r3.py`, el acta ni la copia del despliegue, y no existe `relevo/real` (no hay autorización del relevo).
- **La única aparición** es `procedencia.comun["entradas.py"]` en `mensaje_c3_s3.json`, con el 4f6240fa… de cuando se montó.
  Es procedencia histórica, igual que la de S1g (13.2), y ningún código la vuelve a leer.
- `CONGELADA_S3.json` fija `liberacion_v2_sha256`, `mensaje_sha` y `preparacion_manifiesto_sha256`, y ninguno cambia.
- No se paró nada.

### 14.3 Ensayos (sin modelos, cuentas ni ssh; nada escrito en `tandas/real` ni en `relevo/real`)

`ensayo_cli_i299.py` (`%(ens_antes)s…` → `%(ens)s…`) cambia en estos bloques:

- **0c:** las tres huellas del brazo y sus copias en el despliegue.
- **0d:** en real, sin escribir, lo que comprueba `prepara S3` y la c_G1, con dos controles (una v2 y una c_G1 que no son).
- **0e:** en real, sin escribir, lo que comprueban por huella `autoriza` y `lanza` del relevo por la CLI: `entradas` (leídas
  con su sha desde `tandas/congeladas` y desde el despliegue), `salida_s1`, preregistro, dominio y `anclas_prueba` dan None,
  y `montaje` sale estable. Con una c_G1 que no es, se niega.
  - NO se llaman `config_cli` (mira la cuenta real), el cerrojo de `tandas/real`, `juzga_autorizacion`, `no_usada_cli` ni
    `sonda_vigente`: piden una autorización escrita o escriben.
- **0f:** el acta nueva pasa `acta_r3.comprueba` sin huecos, y la vieja ya no pasa.
- **K:** la copia ya no lleva las congeladas que se copiaron al despliegue.
- **G:** `fase13c_g1sim.py --seco` corre con el despliegue del árbol y su acta nueva. `despliegue_para_el_ensayo` la usa
  tal cual porque casa, y el relevo por la CLI falsa da las mismas decisiones que `relevo_falso.py`.

""" % V)
w("- `%s`: **%s**.\n" % (ENS_I299.name, linea_resultado(ENS_I299)))
for x in veredictos(ENS_I299, ("0c", "0d", "0e", "0f", "G1", "G3", "G4", "G5", "G6")):
    w("  - %s\n" % x)
w("- `%s` (regresión `ensayo_cli.py claude-opus-cc`): **%s**.\n" % (ENS_CLI.name, linea_resultado(ENS_CLI)))
w("""
### 14.4 Lo que hace falta en gpuedge para `fase13c_g1sim.py --conjunto ronda3` en real (sólo leído; nada ejecutado)

Las fuentes son el `LEEME.md` del despliegue, el docstring de `fase13c_g1sim.py`, `g1/humo_travesia.sh` y
`g1/humo_gemelo.py`.

- **Intérprete del bucle:** `PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python` (docstring de `fase13c`).
  - Las travesías usan `/usr/bin/python3` (3.10.12), que tiene que importar `numpy`, `websocket` y `requests`
    (`humo_travesia.sh`).
  - `acta_r3.py escribe` necesita numpy (la huella de las celdas del mapa); por eso, en la orden de abajo, `comprueba` también
    va con el `PY` del bucle.
- **Lo que tiene que estar corriendo:**
  - el gemelo, el contenedor docker `g1sim`, con rosbridge en `ws://localhost:8765`, el mundo `lab` y la entidad `g1`, con ROS
    Humble y `/home/ubuntu/g1_ws` dentro (`humo_gemelo.py`);
  - la pila en `~/Documents/g1_pila_parada`, con `config/pila_comun_g1.env`. El bucle comprueba su huella (`HUELLA_PILA`
    e035316e7071) y `humo_travesia.sh` se niega si ya hay un `g1_sim_adapter.py` vivo;
  - el relevo del Mac (`relevo_mac.py lanza` del brazo CLI, por ssh), que exige que exista la carpeta remota
    `~/exp2_g1_r3_claude-opus-cc/relevo`. El bucle no arranca si quedan peticiones sin respuesta (código 7).
- **Quién arranca el gemelo y con qué orden: no consta en lo leído.** `humo_gemelo.py` sólo cita `arranca_gemelo.sh:24` como
  origen del entorno ROS.
  - La memoria de la sesión (sin verificar aquí) dice que el gemelo va en gpuedge, con la imagen ORIGINAL (nunca rebuild), con
    `g1_ws` montado y con `arranca_gemelo.sh`.
  - Lo arranca una persona, con el sí de Adrián: los guiones dicen «SÓLO con el sí de Adrián».
- **En real, además:**
  - el dominio aprobado (`comun/dominio_objetivo.json`);
  - `PREREGISTRO_RONDA3.md` en sólo lectura con e4db30b2… (va en el despliegue);
  - `--acta-sha %(acta)s`.
  - Que el bucle vaya en un tmux, porque dura horas, es sugerencia mía: el LEEME no lo dice.
- **Qué carpetas escribe:**
  - `~/exp2_g1_r3_claude-opus-cc/salidas/ronda3/`: `ensayos.jsonl`, cabeceras, `marcas/`, `travesias/` (con `registros/`) y
    el cerrojo `BUCLE.lock`;
  - `~/exp2_g1_r3_claude-opus-cc/relevo/` (`RELEVO_CONTRATO` = la carpeta `relevo` del despliegue, adaptación OTROS-LLM);
  - y la pila, lo suyo: `dataset/` y `goto.log` en `~/Documents/g1_pila_parada`. Esa carpeta es compartida con las corridas
    de Kimi, y el bucle busca su registro por etiqueta y hora.
- **Cuánto duró la pasada de Kimi:** sólo nombres y fechas de las carpetas de corrida de su relevo en el Mac
  (`R3/maquinaria/relevo/real/corridas/`):
  - es la ventana del relevo, no la del bucle;
  - 8-dic, de 17:23:33 a 17:29:06: la primera, que paró;
  - de 18:12:18 a 21:09:56, unas **2 h 58 min**.
  - El LEEME calcula unas 9 h para el peor caso (autorización de 300 llamadas y 11 h).
- **Las órdenes de copia (NO ejecutadas).** El destino es el que usan el relevo (`REMOTO`) y `RELEVO_CONTRATO`, y la de Kimi
  es `~/exp2_g1_ronda3_prueba`, que no se toca:

```
ssh gpuedge 'test ! -e ~/exp2_g1_r3_claude-opus-cc' && \\
  rsync -a --exclude __pycache__ --exclude salidas --exclude relevo \\
    %(desp)s/ gpuedge:exp2_g1_r3_claude-opus-cc/ && \\
  ssh gpuedge 'mkdir ~/exp2_g1_r3_claude-opus-cc/relevo && cd ~/exp2_g1_r3_claude-opus-cc && \\
    ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -I -B acta_r3.py comprueba --acta-sha %(acta)s && \\
    tail -n +4 MANIFIESTO.txt | awk "{print \\$1\\"  \\"\\$3}" | sha256sum -c --quiet'
```

  - El `test ! -e` hace que falle sin tocar nada si el destino ya existe.
  - Sin `--delete`, y nada se escribe en otra carpeta.
  - Comprobación final: el acta (por su sha) y el MANIFIESTO (sha256 de cada fichero).
  - Sólo se ha comprobado en local que el acta pasa; en gpuedge no se ha probado nada.
- **Aviso:** las líneas 111–112 del `LEEME.md` siguen diciendo `~/exp2_g1_ronda3_prueba`, que es la de Kimi. El código ya usa
  la del despliegue. El LEEME va en el acta (`leeme.sha256`): corregirlo es rehacer el acta otra vez, y no lo hice.

### 14.5 La prueba del Summit simulado de 50 (I294)

- **No la encontré en las carpetas nombradas.** Miré:
  - este directorio y el árbol del brazo;
  - el despliegue y lo que cita;
  - el primer nivel de `R3`;
  - el primer nivel de `summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13` y, de ahí, `ESTADO.md`,
    `LISTO_PARA_LLAMAR.md` y `PARA_RENXI.md`.
- La enmienda aceptada (`ENMIENDA_BRAZOS_OTROS_LLM_ACEPTADA_2026-12-14.md` §3) cita a Renxi («each model also repeats the
  Summit simulation test of 50») y dice que la de Kimi no se repite, pero no dice dónde está.
- No busqué de forma recursiva fuera de lo nombrado.

""" % dict(V, desp=str(DESP)))
w("### 14.6 Huellas\n\n`%s` (%s, %d rutas) frente a `%s` (%s, %d rutas):\n\n" % (
    H_ANTES.name, ha["cuando"], ha["n"], H_DESPUES.name, hd["cuando"], hd["n"]))
w("- cambian %d rutas: %s;\n" % (len(cambia), ", ".join("`%s`" % k for k in cambia)))
w("  - de ellas, con contenido distinto (sha256): %s;\n" % ", ".join("`%s`" % k for k in cambia_contenido))
w("  - las otras sólo cambian de fecha;\n")
w("- desaparecen: %d;\n" % len(desap))
w("- nuevas: %d. Fuera de las dos carpetas de ensayo: %s.\n" % (len(nuevas), ", ".join("`%s`" % k for k in nuevas_fuera)))
w("""
### 14.7 Avisos

- **Un tropiezo al editar `entradas.py`.** La primera edición dejó, además, la línea de `MIN_CRUCES_S3` con un espacio menos
  de alineación antes de su comentario. El valor era el mismo. Se repuso byte a byte desde la copia de antes, antes de seguir:
  el diff final es sólo la línea 335.
- **No se tocaron:** la tabla de clases de error, las llamadas y horas del relevo, las pruebas heredadas de Kimi ni los textos
  de `mantle_r3.py`.
- **No se corrieron en real** ni `autoriza` ni `lanza` del relevo.
""")

texto = "".join(o)
assert D.read_text(encoding="utf-8").startswith(antes)
D.write_text(antes + texto, encoding="utf-8")
print("DIFERENCIAS.md: %d bytes anteriores intactos; sección 14 de %d caracteres · sha256 %s" % (
    len(antes.encode("utf-8")), len(texto), sha(D)))
