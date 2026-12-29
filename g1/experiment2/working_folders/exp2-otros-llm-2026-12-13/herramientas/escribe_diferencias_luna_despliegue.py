#!/usr/bin/env python3
"""Añade a DIFERENCIAS.md la sección 16 (14-dic, quinto encargo de las 20:48): el despliegue de la prueba por episodio del G1
simulado, listo en local para gpt-luna-codex (c_G1 fijada, comun/ del brazo en el despliegue, v2 y c_G1 al lado, acta y
MANIFIESTO rehechos), con la carpeta remota del relevo, las órdenes sin ejecutar y los topes de tiempo. Reescribe desde
«## 16. » hasta el final y deja BYTE A BYTE lo anterior. Sólo código y metadatos (sha256, diffs contra las copias de antes en
tmp/luna_despliegue/respaldo/, los recuentos de los ensayos y la comparación de huellas).
OJO: escribe_diferencias_luna_i299.py reescribe desde «## 15. » (y los anteriores desde antes): si se corre alguno, éste después.
    escribe_diferencias_luna_despliegue.py"""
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
DESP = T / "runtime" / "despliegue_r3"
TC = N / "claude-opus-cc" / "maquinaria"
DESP_C = TC / "runtime" / "despliegue_r3"
RESP = N / "tmp" / "luna_despliegue" / "respaldo"
R3 = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
ENS = N / ALIAS / "ensayo_cli_i299_20261214_205523"
ENS_CLI = N / ALIAS / "ensayo_cli_20261214_205645"
ENS_S1H = N / ALIAS / "ensayo_s1h_20261214_205705"
ENS_CLI_ANTES = N / ALIAS / "ensayo_cli_20261214_202427"
ENS_S1H_ANTES = N / ALIAS / "ensayo_s1h_20261214_202503"
H_ANTES, H_DESPUES = N / "huellas_gpt-luna-codex_ANTES_DESPLIEGUE.json", N / "huellas_gpt-luna-codex_DESPUES_DESPLIEGUE.json"
HC_ANTES, HC_DESPUES = (N / "huellas_claude-opus-cc_ANTES_LUNA_DESPLIEGUE.json",
                        N / "huellas_claude-opus-cc_DESPUES_LUNA_DESPLIEGUE.json")
CFG = T / "relevo" / "cli" / "config_cli_gpt-luna-codex.json"
CG = T / "tandas" / "congeladas"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linea_resultado(d):
    ls = [x for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines() if x.startswith("== RESULTADO")]
    return ls[-1].strip("= ").strip() if ls else "(sin línea de resultado)"


def veredictos(d, prefijos=None):
    out = []
    for x in (d / "SALIDA.txt").read_text(encoding="utf-8").splitlines():
        for v in ("[PASA] ", "[NO PASA] "):
            if x.startswith(v) and (prefijos is None or x[len(v):].split(" ", 1)[0] in prefijos):
                out.append("%s %s" % (v.strip(), x[len(v):].split(" · ", 1)[0]))
    return out


def no_pasan(d):
    return [x.split("] ", 1)[1] for x in veredictos(d) if x.startswith("[NO PASA]")]


def dif(a, b, nombre):
    return "".join(difflib.unified_diff(Path(a).read_text(encoding="utf-8").splitlines(True),
                                        Path(b).read_text(encoding="utf-8").splitlines(True),
                                        nombre + " (antes)", nombre + " (después)", n=0))


def plano(d, pre=""):
    out = {}
    for k, v in d.items():
        p = pre + "/" + k if pre else k
        if isinstance(v, dict):
            out.update(plano(v, p))
        else:
            out[p] = v
    return out


def compara(fa, fb, raiz, ensayos=()):
    ha, hb = json.loads(fa.read_text(encoding="utf-8")), json.loads(fb.read_text(encoding="utf-8"))
    a, b = ha["huellas"], hb["huellas"]
    P = str(raiz) + "/"
    cambia = sorted(k[len(P):] for k in a if k in b and a[k] != b[k])
    cont = sorted(k[len(P):] for k in a if k in b and a[k][0] != b[k][0])
    desap = sorted(k[len(P):] for k in a if k not in b)
    nuevas = sorted(k[len(P):] for k in b if k not in a)
    return ha, hb, cambia, cont, desap, nuevas, [k for k in nuevas if not k.startswith(tuple(ensayos))]


# --- el código de claude-opus-cc, antes y después (sólo código; lo que cambia con su relevo real en marcha, fuera)
def codigo_claude(h):
    P = str(N / "claude-opus-cc") + "/"
    fuera = ("maquinaria/relevo/real/", "maquinaria/tandas/real/", "maquinaria/tandas/congeladas/")
    return {k: v for k, v in h.items() if k.startswith(P) and not k[len(P):].startswith(fuera)
            and not k[len(P):].startswith("ensayo_") and "/__pycache__/" not in k}


hca = codigo_claude(json.loads(HC_ANTES.read_text(encoding="utf-8"))["huellas"])
hcb = codigo_claude(json.loads(HC_DESPUES.read_text(encoding="utf-8"))["huellas"])
claude_dist = sorted(k for k in set(hca) | set(hcb) if (hca.get(k) or [None])[0] != (hcb.get(k) or [None])[0])

ha, hd, cambia, cambia_cont, desap, nuevas, nuevas_fuera = compara(H_ANTES, H_DESPUES, N / ALIAS,
                                                                   (ENS.name, ENS_CLI.name, ENS_S1H.name))
A_viejo = json.loads((RESP / "ACTA_R3.json").read_text(encoding="utf-8"))
A_nuevo = json.loads((DESP / "ACTA_R3.json").read_text(encoding="utf-8"))
A_claude = json.loads((DESP_C / "ACTA_R3.json").read_text(encoding="utf-8"))
pv, pn, pc = plano(A_viejo), plano(A_nuevo), plano(A_claude)
claves_acta = sorted(k for k in set(pv) | set(pn) if pv.get(k) != pn.get(k))
claves_vs_claude = sorted(k for k in set(pn) | set(pc) if pn.get(k) != pc.get(k))
orig = A_nuevo["comun"]["origen"]
man = orig.get("manifiesto_de_su_agente") or {}
man_v = (A_viejo["comun"]["origen"] or {}).get("manifiesto_de_su_agente") or {}
acta_py_c = DESP_C / "acta_r3.py"
igual_salvo_alias = (acta_py_c.read_text(encoding="utf-8").replace("claude-opus-cc", ALIAS)
                     == (DESP / "acta_r3.py").read_text(encoding="utf-8"))
V = dict(ent_antes=sha(RESP / "entradas_maq.py"), ent=sha(T / "comun" / "entradas.py"),
         dif_ent=dif(RESP / "entradas_maq.py", T / "comun" / "entradas.py", "maquinaria/comun/entradas.py"),
         acta_py_antes=sha(RESP / "acta_r3.py"), acta_py=sha(DESP / "acta_r3.py"), acta_py_c=sha(acta_py_c)[:16],
         dif_acta=dif(RESP / "acta_r3.py", DESP / "acta_r3.py", "runtime/despliegue_r3/acta_r3.py"),
         igual_salvo_alias="sí" if igual_salvo_alias else "NO",
         despl_ent_antes=sha(RESP / "entradas_despl.py"), despl_ent=sha(DESP / "comun" / "entradas.py"),
         arbol_antes=A_viejo["comun"]["arbol"]["sha256"], arbol=A_nuevo["comun"]["arbol"]["sha256"],
         v2=sha(DESP / "liberacion_v2.json"), cg1=sha(DESP / "calibracion_S3.json"), cong_s3=sha(CG / "CONGELADA_S3.json"),
         acta_antes=sha(RESP / "ACTA_R3.json"), acta=sha(DESP / "ACTA_R3.json"), manif=sha(DESP / "MANIFIESTO.txt"),
         n_manif=len((DESP / "MANIFIESTO.txt").read_text(encoding="utf-8").splitlines()) - 3,
         cond=sha(DESP / "condiciones_ronda3.json"), prereg=sha(DESP / "PREREGISTRO_RONDA3.md"),
         fase13c=sha(DESP / "fase13c_g1sim.py"), leeme=sha(DESP / "LEEME.md"),
         cond_c=sha(DESP_C / "condiciones_ronda3.json"), prereg_c=sha(DESP_C / "PREREGISTRO_RONDA3.md"),
         fase13c_c=sha(DESP_C / "fase13c_g1sim.py"), prereg_r3=sha(R3 / "PREREGISTRO_RONDA3.md"),
         claves_acta=", ".join("`%s`" % k for k in claves_acta),
         claves_vs_claude=", ".join("`%s`" % k for k in claves_vs_claude),
         man_f=man.get("fichero"), man_sha=str(man.get("sha256"))[:16], man_casan=len(man.get("casan") or []),
         man_casan_antes=len(man_v.get("casan") or []), man_no=man.get("no_casan"),
         copia_igual=orig.get("copia_igual_que_el_origen"), origen=orig.get("carpeta"),
         huecos=[k for k, x in A_nuevo["entradas"].items() if x["sha256"] is None],
         ens=sha(N / "ensayo_cli_i299_luna.py")[:16], ens_antes=sha(RESP / "ensayo_cli_i299_luna.py")[:16],
         pre=sha(N / "tmp" / "luna_despliegue" / "precheck_luna_despliegue.py")[:16],
         fija=sha(N / "tmp" / "luna_despliegue" / "fija_cg1_luna.py")[:16],
         edita=sha(N / "tmp" / "luna_despliegue" / "edita_ensayo_luna.py")[:16],
         cfg=str(CFG), cfg_sha=sha(CFG), T=str(T), desp=str(DESP),
         acta_c=sha(DESP_C / "ACTA_R3.json")[:16])
assert V["v2"] == A_nuevo["entradas"]["liberacion"]["sha256"] == sha(CG / "liberacion_v2.json")
assert V["cg1"] == A_nuevo["entradas"]["calibracion"]["sha256"] == sha(CG / "calibracion_S3.json")
assert V["cond"] == V["cond_c"] and V["cond"].startswith("3d34995451ef")
assert V["prereg"] == V["prereg_c"] == V["prereg_r3"] and V["prereg"].startswith("e4db30b284ed")
assert V["fase13c"] == V["fase13c_c"] and V["fase13c"].startswith("be2760e49d91")
assert V["cfg_sha"].startswith("47c7a2fd2c39")

s = D.read_text(encoding="utf-8")
corte = s.find("\n## 16. ")
antes = s if corte < 0 else s[:corte]
o = []
w = o.append
w("""
## 16. 14-dic · el despliegue de la prueba por episodio del G1 simulado, listo en local para gpt-luna-codex

Quinto encargo (14-dic, 20:48), el mismo que el tercero en claude-opus-cc (§13 y §14). La S3 E0 real de este brazo acabó a las
20:46 CONGELADA (5 de 5), con `calibracion_S3.json` (`%(cg1)s`) y `CONGELADA_S3.json` (`%(cong_s3)s`) en `tandas/congeladas/`;
`liberacion_v2.json` sigue en `%(v2)s`. Sin ssh, sin gpuedge y sin modelos. Sólo en `gpt-luna-codex/maquinaria/`. La fila
nueva de la tabla de clases (`sistema_io_cambiado → relevo_parado`, sólo en este brazo) la aceptó Adrián como **I303**; el
código no cambia por eso.

### 16.1 Qué cambia

1. **`comun/entradas.py`** (`%(ent_antes)s` → `%(ent)s`): sólo `C_G1_CONGELADA_SHA`, de `None` al sha256 del fichero
   `tandas/congeladas/calibracion_S3.json`, calculado por código con la función de quien compara (`mantle_r3.sha`;
   `tmp/luna_despliegue/fija_cg1_luna.py`, `%(fija)s…`). Es el del encargo.
   - Después, en un proceso nuevo y en real: `comprueba_congelada_s3(None, <esa>)` y `anclas_prueba(None, <v2>, <esa>)` dan
     None; con otra c_G1, «la calibración de la prueba no es la c_G1 congelada».

```diff
%(dif_ent)s```

2. **`runtime/despliegue_r3/acta_r3.py`** (`%(acta_py_antes)s` → `%(acta_py)s`): sólo `COMUN_ORIGEN`, que ahora apunta al
   `comun/` de este árbol, con una línea de comentario encima. Es el de claude-opus-cc (`%(acta_py_c)s…`) cambiando el
   alias: %(igual_salvo_alias)s, comprobado por diff.
   - `MANIFIESTO_COMUN` se deja en el de Kimi, como en claude-opus-cc (informativo: ningún código lo lee). El acta dice por
     ello `manifiesto_de_su_agente` = `%(man_f)s` (`%(man_sha)s…`), con `casan` = %(man_casan)d ficheros (antes
     %(man_casan_antes)d) y `no_casan` = %(man_no)s.
   - También dice `origen.carpeta` = `%(origen)s` y `copia_igual_que_el_origen` = %(copia_igual)s.

```diff
%(dif_acta)s```

3. **El despliegue:**
   - `comun/` copiado de `maquinaria/comun` con `rsync -a --delete --exclude __pycache__`. El contenido sólo cambia en
     `entradas.py` (`%(despl_ent_antes)s` → `%(despl_ent)s`); `esquemas.py` y `puerta.py` tienen el mismo sha256 y sólo
     cambian de fecha. El árbol de `comun` pasa de `%(arbol_antes)s` a `%(arbol)s`.
   - `liberacion_v2.json` (`%(v2)s`) y `calibracion_S3.json` (`%(cg1)s`), copiados de `tandas/congeladas/` con `cp -p` y
     puestos en 0444, sin abrirlos, donde el acta los espera (`ENTRADAS`, junto a `fase13c_g1sim.py`).
   - **`acta_r3.py escribe --rehaz`**: `ACTA_R3.json` pasa de `%(acta_antes)s` a **`%(acta)s`**, que es el que se teclea
     en `--acta-sha`. Huecos: %(huecos)s.
     - Claves que cambian: %(claves_acta)s.
     - Frente al acta de claude-opus-cc (`%(acta_c)s…`) difieren sólo las que dependen del brazo: %(claves_vs_claude)s.
       `mapa_celdas`, condiciones, documentos y el resto del código, iguales.
   - **`acta_r3.py manifiesto`**: `MANIFIESTO.txt` nuevo, **`%(manif)s`**, con %(n_manif)d ficheros.
   - `acta_r3.py comprueba --acta-sha <la nueva>`: «PASA: 26 ficheros de código y 6 árboles como en el acta · huecos:
     ninguno»; con la vieja, NO PASA. `sha256 -c` de las líneas del MANIFIESTO: todas casan.
4. **Iguales a los de claude-opus-cc, comprobado por huella antes de cambiar nada** (el encargo decía parar si no):
   - `fase13c_g1sim.py` `%(fase13c)s`;
   - `condiciones_ronda3.json` `%(cond)s`;
   - `PREREGISTRO_RONDA3.md` `%(prereg)s` (el mismo que `R3/PREREGISTRO_RONDA3.md`).
   - `diff -rq` del resto del despliegue de los dos brazos (sin el acta, el MANIFIESTO, `acta_r3.py`, `comun/`, ni las dos
     congeladas): ninguna diferencia. No hubo que parar.

### 16.2 Comprobación previa, antes de cada cambio (`tmp/luna_despliegue/precheck_luna_despliegue.py`, `%(pre)s…`)

Esta vez sólo dice **si aparece** cada huella, como cadena literal; no lista nombres de campos ni valores. Se buscaron:
`entradas.py` (el de hoy, 7a141182…, y el de Kimi del despliegue, cf8b9226…), los árboles de `maquinaria/comun` y de la
copia del despliegue (con la función del acta), `acta_r3.py` (560cfcbb…) y `ACTA_R3.json` (006a5173…).

- Registros mirados: de S3, S1h y S1g, `AUTORIZACION_E0.txt`, `resultado_E0.json`, `preparacion/manifiesto.json` y el
  mensaje; `libro_cli.jsonl` y las cuatro `sonda.json`. No se entró en `E0/` ni en nada de `tandas/congeladas/`.
- **Apariciones:**
  - `mensaje_c3_s3.json` lleva el `entradas.py` de hoy (7a141182…), en su procedencia de cuando se montó;
  - los mensajes de S1h y S1g, el de Kimi (cf8b9226…).
  - Es procedencia histórica, como en §14.2 y §15.2, y ningún código la vuelve a leer.
  - Nada más: nadie fija `acta_r3.py`, el acta ni la copia del despliegue. No existe `relevo/real` (no hay autorización del
    relevo de este brazo).
- **La comprobación previa no abrió `CONGELADA_S3.json`.** Por el código que la escribe (`lanza_tanda_c3.congela`), fija: `ficheros`
  (`calibracion_S3.json`), `mensaje_sha`, `preparacion_manifiesto_sha256`, `liberacion_v2_sha256`, `regla` y `orden`.
  Ninguno cambia.
- La rejilla de objetivos (`comun/objetivos.comprueba_procedencia`) compara con el acta sólo `mapa_celdas` (sha256 y
  `huella_g1_m`), que es la misma en el acta vieja y en la nueva.
- No se paró nada.

### 16.3 Ensayos (sin modelos, cuentas, ssh ni red; nada escrito en `tandas/real`, `tandas/congeladas` ni `relevo/`)

`ensayo_cli_i299_luna.py` (`%(ens_antes)s…` → `%(ens)s…`, con `tmp/luna_despliegue/edita_ensayo_luna.py`, `%(edita)s…`) pasa
a ser el equivalente del `ensayo_cli_i299.py` final de claude-opus-cc:

- **0c:** las tres huellas del brazo (v2, c_S1, c_G1) son las de sus ficheros y las del encargo; las copias del despliegue
  tienen las mismas; y la `comun/entradas.py` del despliegue es la de `maquinaria/comun`.
- **0d:** en real, sin escribir, lo que comprueba `prepara S3` y la c_G1 congelada con la fijada: None. Controles: una v2 y
  una c_G1 que no son, se niegan.
- **0e:** en real, sin escribir, lo que comprueban por huella `autoriza` y `lanza` del relevo por la CLI (`entradas`, leídas
  con su sha desde `tandas/congeladas` y desde el despliegue; `salida_s1`; preregistro; dominio; `anclas_prueba`): None. El
  `montaje` sale estable. Con una c_G1 que no es, se niega.
  - No se llaman `config_cli` (mira la cuenta real), la autoprueba del encierro, el cerrojo, `juzga_autorizacion`,
    `no_usada_cli` ni `sonda_vigente`.
- **0f:** el acta nueva pasa `acta_r3.comprueba` sin huecos, con `origen` = `maquinaria/comun` de este árbol y `no_casan`
  = ['entradas.py']; la vieja (006a5173…) da «Rechazo».
- **G0 (nuevo):** el bucle en seco usa el despliegue del árbol tal cual, porque su acta casa, y el acta nueva.
- **K3:** sólo el texto (la c_G1 de la copia sigue en None, como antes de su S3).
- «PROPUESTA» pasa a «I303, aceptada» en los textos de 0b y R; `CODIGO_ANTES` vigila también los ficheros del despliegue.

""" % V)
w("- `%s`: **%s**.\n" % (ENS.name, linea_resultado(ENS)))
for x in veredictos(ENS, ("0c", "0d", "0e", "0f", "K3", "G0", "G1", "G3", "G4", "G5", "G6", "G7")):
    w("  - %s\n" % x)
w("- `%s` (regresión `ensayo_cli.py gpt-luna-codex`): **%s**. No pasa: %s.\n" % (
    ENS_CLI.name, linea_resultado(ENS_CLI), ", ".join(no_pasan(ENS_CLI)) or "ninguna"))
w("  - Es la misma que a las 20:24 (`%s`: %s), con el mismo detalle: la S1h real ya existe (`intento_posterior`).\n" % (
    ENS_CLI_ANTES.name, linea_resultado(ENS_CLI_ANTES)))
w("- `%s` (regresión `ensayo_s1h_cli.py`): **%s**. No pasan: %s.\n" % (
    ENS_S1H.name, linea_resultado(ENS_S1H), ", ".join(no_pasan(ENS_S1H)) or "ninguna"))
w("  - Son las mismas siete que a las 20:25 (`%s`: %s), por lo mismo (§15.3):\n" % (
    ENS_S1H_ANTES.name, linea_resultado(ENS_S1H_ANTES)))
w("    - 00b, 0a, 0b y Z1: la S1h real (y ahora la S3) ya existen;\n")
w("    - 00c y Z2: el guion fija el lanzador en 3e20cc5d…;\n")
w("    - A3: la procedencia del mensaje apunta el sha de `entradas.py`. En el `mensaje_c3_s1.json` de este ensayo, cambiar "
  "6163ee8b… (el de hoy, que aparece una vez) por cf8b9226… da `993e8f31bff9b63d…`, el de la S1g real, sin abrirla.\n")
w("""
### 16.4 La carpeta remota del relevo y la clave de su autorización

- **`~/exp2_g1_r3_gpt-luna-codex/relevo`**, en gpuedge (`HOST` = `gpuedge`).
- **Dónde queda fijada:**
  - En `relevo/relevo_mac.py`, l.138: `REMOTO = "~/exp2_g1_r3_%%s/relevo" %% R.ALIAS`, derivada del alias. Es el valor por
    defecto de `lanza --ssh --remoto`; 0a lo comprueba en real.
  - Del lado del bucle, `fase13c_g1sim.py` l.147 usa `RELEVO_CONTRATO = <carpeta del despliegue>/relevo`. Las dos casan sólo
    si el despliegue se copia a `~/exp2_g1_r3_gpt-luna-codex/` (la orden de 16.5).
  - **No** está en la configuración del brazo ni en el acta. El acta fija el código de `fase13c` y, con él, la regla
    «`<despliegue>/relevo`», no la ruta.
- **Clave de la autorización del relevo: `cli·gpt-luna-codex·relevo·R3`** (`RM.CLAVE_CLI = R.clave_cli("relevo", "R3")`; 0a
  la comprueba en real). La autorización se escribe en `%(T)s/relevo/real/AUTORIZACION_RELEVO_<instante>.txt`.

### 16.5 Órdenes (NO ejecutadas)

**1. Copia a gpuedge**, como §14.4 con el alias de este brazo. El `test ! -e` hace que falle sin tocar nada si el destino ya
existe. Es sin `--delete`. Al final comprueba el acta, por su sha, y el MANIFIESTO, fichero a fichero. No toca
`~/exp2_g1_ronda3_prueba` (la de Kimi) ni `~/exp2_g1_r3_claude-opus-cc`.

```
ssh gpuedge 'test ! -e ~/exp2_g1_r3_gpt-luna-codex' && \\
  rsync -a --exclude __pycache__ --exclude salidas --exclude relevo \\
    %(desp)s/ gpuedge:exp2_g1_r3_gpt-luna-codex/ && \\
  ssh gpuedge 'mkdir ~/exp2_g1_r3_gpt-luna-codex/relevo && cd ~/exp2_g1_r3_gpt-luna-codex && \\
    ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -I -B acta_r3.py comprueba --acta-sha %(acta)s && \\
    tail -n +4 MANIFIESTO.txt | awk "{print \\$1\\"  \\"\\$3}" | sha256sum -c --quiet'
```

**2. Autorización del relevo**, en el Mac, con las palabras de Adrián. Las llamadas y las horas las decide él: el LEEME propone
300 llamadas y 11 h, que es el máximo.

```
cd %(T)s/relevo && /usr/bin/python3 -I -B relevo_mac.py autoriza --llamadas <N> --horas <H> \\
  --config %(cfg)s \\
  --liberacion %(T)s/tandas/congeladas/liberacion_v2.json --sha-liberacion %(v2)s \\
  --calibracion %(T)s/tandas/congeladas/calibracion_S3.json --sha-calibracion %(cg1)s <<'FIN_DEL_SI_DE_ADRIAN_MANTLE'
<las palabras de Adrián>
FIN_DEL_SI_DE_ADRIAN_MANTLE
```

**3. Lanzar el relevo**, en el Mac (dura horas: en segundo plano). Tiene la forma del relevo real de claude-opus-cc, leída de
sus argumentos en `ps`.

```
cd %(T)s/relevo && /usr/bin/nice -n 15 /usr/bin/python3 -I -B relevo_mac.py lanza --ssh \\
  --autorizacion %(T)s/relevo/real/AUTORIZACION_RELEVO_<instante>.txt \\
  --config %(cfg)s --sha-config %(cfg_sha)s \\
  --liberacion %(T)s/tandas/congeladas/liberacion_v2.json --sha-liberacion %(v2)s \\
  --calibracion %(T)s/tandas/congeladas/calibracion_S3.json --sha-calibracion %(cg1)s
```

  - Al lanzar exige:
    - la carpeta remota (la crea la orden 1);
    - una sonda de menos de 24 h: la vigente es la de hoy a las 18:33 (`sonda_cli/20261214_183315_805819`), que vale hasta el
      15-dic a las 18:33;
    - la autoprueba del encierro.
  - La sonda sólo se mira al lanzar, no en cada llamada.

**4. El bucle**, en gpuedge (dura horas; en un tmux, como sugerencia), con el gemelo y la pila arriba y el sí de Adrián
(§14.4):

```
cd ~/exp2_g1_r3_gpt-luna-codex && ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -I -B fase13c_g1sim.py \\
  --conjunto ronda3 --acta-sha %(acta)s
```

- **No a la vez que el bucle de claude-opus-cc.** El cerrojo `BUCLE.lock` es por despliegue (`<salidas>/BUCLE.lock`), así que
  no impide dos bucles de brazos distintos sobre el mismo gemelo y la misma pila (`~/Documents/g1_pila_parada`).
  - Sólo `humo_travesia.sh` se niega a lanzar una travesía si ya hay un `g1_sim_adapter.py` vivo (rc 3).
  - El relevo real de claude-opus-cc sigue en marcha en el Mac (visto en `ps` a las 20:57; no es mío y no se tocó).
- **Aviso, el mismo de §14.4:** las líneas 111–112 de `LEEME.md` (`%(leeme)s`, el mismo en los dos brazos) siguen diciendo
  `~/exp2_g1_ronda3_prueba`, la de Kimi. El código usa la del despliegue.

### 16.6 Topes de tiempo de este brazo (leídos; NO se cambió ninguno)

**Por llamada:**
- `tiempo_espera_s` = 1800 en `config_cli_gpt-luna-codex.json`. Lo aplica `cli_r3.ejecuta` (`Popen.communicate(timeout)`); al
  vencer mata ese grupo de procesos y la llamada es `TIMEOUT` → `transporte_tiempo`.
- Es el mismo `Llamador` en S3 y en el relevo.
- La configuración no fija ningún tope interno de Codex (lleva `--ignore-user-config`).

**Relevo del Mac (`relevo_mac.py`):**
- latido cada 20 s (`LATIDO_CADA_S`), desde un hilo propio que late también durante la llamada. Por ssh, cada escritura tiene
  60 s de tope;
- mira las peticiones cada 2 s (`PASO_SSH_S`);
- cada orden ssh tiene 120 s de tope;
- `MAX_SIN_CARPETA_S` = 900: 15 min sin llegar a la carpeta y para (rc 13);
- `MAX_PUBLICAR_S` = 1920 para dejar una respuesta;
- la autorización da como mucho `HORAS_MAX` = 11 h, contadas desde el arranque, y 1000 llamadas;
- `TIEMPO_AUTOPRUEBA` = 30 s y la ventana de la sonda (24 h), sólo al lanzar.

**Bucle (`fase13c_g1sim.py`):**
- `TOPE_RELEVO_S` = 1920 s desde la petición (1800 + 120 para el relevo): si se acaba, Abort, no atribuible;
- `LATIDO_MAX_S` = 300 s: si el latido no cambia en ese tiempo, «caído» (I4);
- `PASO_RELEVO_S` = 0,5;
- `MAX_RELEVO_SEGUIDOS` = 2: dos llamadas seguidas sin respuesta útil y para (código 6);
- la travesía (150 s) y la planta (190 s) cuentan desde la decisión. Mientras el modelo piensa, el robot espera parado y sólo
  corre el tope del relevo.

**Con llamadas de 153 a 303 s (las de la S3 real):**
- **Por llamada y espera del bucle: caben de sobra.** 303 s frente a 1800 s y a 1920 s.
- **Latido: no se acorta.** Que 303 s se parezca a los 300 s de `LATIDO_MAX_S` es casualidad: el hilo late cada 20 s mientras
  dura la llamada.
  - En seco, el bucle (G) miró el latido con 300 s, con carpeta local y llamadas cortas de la CLI falsa.
  - Una llamada larga con el latido, y el latido por ssh, no están probados.
- **Lo que sí se puede quedar corto: las horas de la autorización.**
  - El LEEME cuenta hasta 144 llamadas por pasada (24 condiciones × C2 y C3 × 3 fronteras), y el doble si todas se repiten.
    Calculaba unas 9 h con las llamadas de 2–3 min de Kimi.
  - Con 153–303 s, 144 llamadas son 6,1–12,1 h sólo de llamadas, más las travesías: como mucho 72 × 150 s = 3 h.
  - La pasada de Kimi tiene 85 nombres en `mensajes/` de su corrida `20261208_181218_622015` (sólo nombres, sin abrir) y duró
    2 h 58 min. Con 85 llamadas de Luna serían 3,6–7,2 h sólo de llamadas.
  - Si las 11 h se agotan, el relevo para («autorización agotada», I4, rc 10) y el bucle también (código 12). Se relanza con
    otra autorización, como prevé el LEEME; un I4 no cuenta como intento.
  - 300 llamadas sí cubren las 288 del peor caso.
- **La sonda vence el 15-dic a las 18:33.** Si `lanza` va después, hace falta otra sonda.
- **Sin medir:**
  - las llamadas del relevo llevan mensajes distintos de los de S3 (C2 y C3 por decisión), así que su duración puede ser otra;
  - en el gemelo, una espera parado de 5 min no está medida (las de Kimi eran de 2–3 min).

""" % V)
w("### 16.7 Huellas\n\n`%s` (%s, %d rutas) frente a `%s` (%s, %d rutas):\n\n" % (
    H_ANTES.name, ha["cuando"], ha["n"], H_DESPUES.name, hd["cuando"], hd["n"]))
w("- cambian %d rutas: %s;\n" % (len(cambia), ", ".join("`%s`" % k for k in cambia)))
w("  - de ellas, con contenido distinto (sha256): %s;\n" % ", ".join("`%s`" % k for k in cambia_cont))
w("  - las otras sólo cambian de fecha;\n")
w("- desaparecen: %d;\n" % len(desap))
w("- nuevas: %d. Fuera de las tres carpetas de ensayo: %s.\n" % (len(nuevas), ", ".join("`%s`" % k for k in nuevas_fuera)))
w("- `tandas/real`, `tandas/congeladas` y `relevo/` sin cambios.\n")
w("\n**claude-opus-cc, sólo el código** (`%s` frente a `%s`; fuera `relevo/real`, `tandas/real` y `tandas/congeladas`, que "
  "su relevo real sigue escribiendo): %d rutas comparadas, **%d distintas**. Ese árbol no se tocó.\n" % (
      HC_ANTES.name, HC_DESPUES.name, len(set(hca) | set(hcb)), len(claude_dist)))
w("""
### 16.8 Lo que queda sin comprobar

- Nada de gpuedge:
  - la copia y `comprueba` allí;
  - la carpeta remota;
  - el gemelo y la pila.
- El relevo por ssh en real: el latido por ssh y los tiempos de las llamadas del relevo.
- Cuánto tarda de verdad una pasada de este brazo.
- La prueba del Summit simulado de 50 (I294): no la busqué esta vez (§14.5).

### 16.9 Avisos

- **Ceguera: la letra de la regla del 13-dic y las comprobaciones previas.**
  - La regla sólo admite, bajo `real/` y `congeladas/`, nombre, tamaño, fecha y sha256.
  - Las comprobaciones previas de §13.2, §14.2 y §15.2 listaron además **nombres de campos** de los `CONGELADA_S1.json` y
    `CONGELADA_S3.json` (en `tandas/congeladas/`). No imprimieron ningún valor ni ninguna respuesta.
  - Todas, también la de hoy, leyeron por código registros de `tandas/real/` (autorizaciones, resultados, manifiestos, los
    mensajes de entrada y el libro) para buscar huellas como cadena. Hoy sólo imprimió sí o no, y no tocó `E0/` ni
    `congeladas/`.
  - Lo que fija `CONGELADA_S3.json` salió esta vez del código que la escribe.
  - Las funciones bajo prueba (`comprueba_congelada_s3`, `salida_s1_congelada`, `acta_r3.comprueba`…) leen esos ficheros
    por código en 0d, 0e y 0f, como en los encargos anteriores, y sólo devuelven None o un motivo.
  - Lo digo para que se decida si las comprobaciones previas siguen así.
- **Sin cambiar:**
  - `relevo_mac.py` sigue diciendo «PROPUESTA, fuera de la tabla aceptada (I301)» en el comentario de
    `CLASE_SISTEMA_IO_CLI`. No se pidió, y cambiarlo cambia la huella del montaje del relevo.
  - Tampoco se tocaron la tabla de clases, los topes, `plantillas/` ni el resto de `comun/`.
- **No se corrieron** `autoriza` ni `lanza` del relevo en real.
""")

texto = "".join(o)
assert D.read_text(encoding="utf-8").startswith(antes)
D.write_text(antes + texto, encoding="utf-8")
print("DIFERENCIAS.md: %d bytes anteriores intactos; sección 16 de %d caracteres · sha256 %s" % (
    len(antes.encode("utf-8")), len(texto), sha(D)))
