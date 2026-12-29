#!/usr/bin/env python3
"""El mensaje de S1g frente al de S1e, por código y sin llamar a nada (exp2-otros-llm, 14-dic).

Por alias: monta con el construye.py DEL ÁRBOL el mensaje de S1e (mensaje_c3_s1e, el de E0) y el de S1g (mensaje_c3_s1g =
aplica_a15 del de S1e) con las MISMAS entradas que usa la tanda (la suficiencia de S1e del árbol, por su huella fijada; el
conflicto, recalculado con comun/conflicto.py sobre los eventos de la ronda, por su huella), y comprueba:
  · el mensaje_sha de S1e es el de E0 (aa2611ab…), mensaje_dice_a15: False en S1e, True en S1g;
  · S1g = S1e con las sustituciones de CAMBIOS_S1E_A15 (sistema) y CAMBIO_S1E_A15_USUARIO (usuario) y NADA MÁS, comprobado de
    dos maneras: aplicándolas a mano y con difflib por palabras;
  · las frases del texto (sistema; usuario sin la tabla de eventos ni la v1, que se tapan) que llevan una cifra o nombran un
    mínimo, una región, los permitidos o lo atribuible, para cotejarlas con lo que devuelve la herramienta de S1e/S1g;
  · los códigos y los campos que describe el mensaje frente a los de comun/herramienta_s1 y comun/esquemas.
Escribe en N/<alias>/analisis_S1g/ y saca por pantalla sólo huellas, recuentos y nuestras frases. Uso:
    PY_RT -I -B analiza_s1g.py ALIAS
"""
import difflib
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
N = Path(__file__).resolve().parent.parent
ALIAS = sys.argv[1]
T = N / ALIAS / "maquinaria"
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
PY_RT = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/"
         "bin/python3")
SHA_S1E_E0 = "aa2611abd15a5f5fde7a3664bf4a1fe64806c7f2461c9032ea695a55af8db428"
SHA_CONFLICTO = "8a835423b7ac12dac498faa37efc63112b3ec3770f787e25046bc2a3cd2ca0f9"
OUT = N / ALIAS / "analisis_S1g"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(T / "plantillas"))
sys.path.insert(0, str(T))
import construye as K                                            # noqa: E402
from comun import condiciones as CC, entradas as E, herramienta_s1 as H, esquemas as SQ   # noqa: E402


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


r = subprocess.run([PY_RT, "-I", "-B", str(T / "comun" / "conflicto.py"), str(RONDA / "eventos" / "eventos_S1.jsonl")],
                   capture_output=True, text=True, check=True)
conf = json.loads(r.stdout)
sha_conf = CC.huella(conf)
suf, sha_suf = K.lee_json_fijado(str(K.SUFICIENCIA_S1E[0]), K.SUFICIENCIA_S1E[1], "suficiencia de S1e")
me = K.mensaje_c3_s1e(suf, conf, sha_suf, sha_conf)
mg = K.mensaje_c3_s1g(suf, conf, sha_suf, sha_conf)
mg2 = K.aplica_a15(me)

res = {"alias": ALIAS, "construye_py_sha256": sha_bytes((T / "plantillas" / "construye.py").read_bytes()),
       "conflicto_sha": sha_conf, "conflicto_es_el_de_la_ronda": sha_conf == SHA_CONFLICTO,
       "suficiencia_S1e_sha": sha_suf, "S1e_mensaje_sha": me["mensaje_sha"], "S1e_es_el_de_E0": me["mensaje_sha"] == SHA_S1E_E0,
       "S1g_mensaje_sha": mg["mensaje_sha"], "S1g_igual_a_aplica_a15_de_S1e": (mg["sistema"], mg["usuario"]) == (
           mg2["sistema"], mg2["usuario"]),
       "mensaje_dice_a15": {"S1e": K.mensaje_dice_a15(me), "S1g": K.mensaje_dice_a15(mg)},
       "tokens_estimados": {"S1e": me["procedencia"]["tokens_estimados"], "S1g": mg["procedencia"]["tokens_estimados"]},
       "caracteres": {"S1e": me["procedencia"]["caracteres"], "S1g": mg["procedencia"]["caracteres"]},
       "procedencia_S1g": {k: mg["procedencia"].get(k) for k in ("minimo_permitidos_s1", "minimo_zona_s1")},
       "procedencia_S1e": {k: me["procedencia"].get(k) for k in ("minimo_permitidos_s1", "minimo_zona_s1")}}

# 1 · S1g = S1e con las sustituciones de la A15 §3 y nada más (a mano)
s, u = me["sistema"], me["usuario"]
cuentas = []
for vieja, nueva in K.CAMBIOS_S1E_A15:
    cuentas.append(("sistema", s.count(vieja), mg["sistema"].count(nueva)))
    s = s.replace(vieja, nueva, 1)
v_u, n_u = K.CAMBIO_S1E_A15_USUARIO
cuentas.append(("usuario", u.count(v_u), mg["usuario"].count(n_u)))
u = u.replace(v_u, n_u, 1)
res["sustituciones"] = [{"parte": p, "vieja_en_S1e": a, "nueva_en_S1g": b} for p, a, b in cuentas]
res["S1g_es_S1e_con_las_sustituciones_y_nada_mas"] = (s == mg["sistema"] and u == mg["usuario"]
                                                     and all(a == 1 and b == 1 for _, a, b in cuentas))


# 2 · difflib por palabras (independiente de las sustituciones)
def palabras(t):
    return re.split(r"(\s+)", t)


dif = []
for parte in ("sistema", "usuario"):
    a, b = palabras(me[parte]), palabras(mg[parte])
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            dif.append({"parte": parte, "tipo": tag, "S1e": "".join(a[i1:i2]), "S1g": "".join(b[j1:j2])})
res["difflib_por_palabras"] = dif
# los tramos que cambian no tocan los datos del usuario (la tabla de eventos) ni la v1
v1_texto = K.liberacion_v1()[1]
tramos = mg["procedencia"].get("tramos_datos_usuario", [])
i_v1 = mg["usuario"].index(v1_texto)
ini_u = mg["usuario"].index(n_u)
fin_u = ini_u + len(n_u)
res["cambio_del_usuario_fuera_de_datos_y_v1"] = (all(not (t["ini"] < fin_u and t["fin"] > ini_u) for t in tramos)
                                                 and not (i_v1 < fin_u and i_v1 + len(v1_texto) > ini_u))
# el diff por líneas (sin contexto), a un fichero: sólo líneas de nuestro texto (se comprueba que ninguna es de datos ni de v1)
lineas_dif = []
for parte in ("sistema", "usuario"):
    for l in difflib.unified_diff(me[parte].split("\n"), mg[parte].split("\n"), "S1e/" + parte, "S1g/" + parte, n=0,
                                  lineterm=""):
        lineas_dif.append(l)
cuerpo = [l[1:] for l in lineas_dif if l[:1] in "+-" and not l.startswith(("+++", "---"))]
res["diff_lineas_sin_datos"] = all(c not in v1_texto and not re.match(r"s\d{3},", c) for c in cuerpo) and v1_texto not in "\n".join(
    cuerpo)
(OUT / "diff_mensaje_S1e_S1g.txt").write_text("\n".join(lineas_dif) + "\n", encoding="utf-8")


# 3 · frases con cifras o reglas (punto 4): sistema entero; usuario sin la tabla de eventos ni la v1
def tapa_usuario(m):
    t = m["usuario"]
    trozos = sorted([(x["ini"], x["fin"], "[TABLA DE EVENTOS]") for x in m["procedencia"].get("tramos_datos_usuario", [])]
                    + [(t.index(v1_texto), t.index(v1_texto) + len(v1_texto), "[LIBERACION V1]")])
    out, p = [], 0
    for a, b, rot in trozos:
        out.append(t[p:a])
        out.append(rot)
        p = b
    out.append(t[p:])
    return "".join(out)


CLAVES = re.compile(r"\d|at least|at most|minimum|maximum|region|permitted|attributab|five|ten\b|eight|nine|bar\b|θ|ρ|"
                    r"none of|no false|stopped|left out", re.I)


def frases(texto):
    out = []
    for n_l, l in enumerate(texto.split("\n"), 1):
        for f in re.split(r"(?<=[.;])\s+(?=[A-Z\"(\-])", l):
            if f.strip() and CLAVES.search(f):
                out.append((n_l, f.strip()))
    return out


fr = {"S1g_sistema": frases(mg["sistema"]), "S1g_usuario_sin_datos": frases(tapa_usuario(mg))}
with open(OUT / "frases_con_cifras_S1g.txt", "w", encoding="utf-8") as f:
    for k, v in fr.items():
        f.write("== %s (%d frases)\n" % (k, len(v)))
        for n_l, x in v:
            f.write("[línea %d] %s\n" % (n_l, x))
res["frases_con_cifras"] = {k: len(v) for k, v in fr.items()}

# 4 · los códigos y los campos que describe el mensaje, frente a los de la herramienta
codigos_msg = sorted(set(re.findall(r'The code "([a-z_0-9]+)"', mg["sistema"])))
i = mg["sistema"].index('"s1" is null unless')
j = mg["sistema"].index(" The tool never gives a result for a single event.", i) if \
    " The tool never gives a result for a single event." in mg["sistema"][i:] else i + 2000
campos_msg = re.findall(r'"([a-z_]+)" \(', mg["sistema"][i:j])
res["codigos"] = {"en_el_mensaje": codigos_msg, "lista_cerrada_de_la_herramienta": sorted(H.CODIGOS),
                  "del_mensaje_que_la_herramienta_no_tiene": sorted(set(codigos_msg) - set(H.CODIGOS))}
res["campos_s1"] = {"en_el_mensaje": campos_msg, "los_de_la_herramienta_con_la_A15": list(H.CAMPOS_S1E_A15),
                    "iguales_y_en_orden": campos_msg == list(H.CAMPOS_S1E_A15)}
ctx = H.contexto(K.liberacion_v1()[0], K.carga_eventos("S1")[0], [], None, regla="estabilidad",   # TB: no hace falta aquí
                 minimo_zona=E.MIN_ZONA_S1E)
res["herramienta_S1g"] = {"regla": ctx["regla"], "minimo_zona": ctx["minimo_zona"], "minimo_permitidos": ctx["minimo"],
                          "theta": ctx["theta"]}
res["entradas"] = {"MIN_ZONA_S1E": E.MIN_ZONA_S1E, "MIN_PERMITIDOS_S1E_A15": E.MIN_PERMITIDOS_S1E_A15,
                   "MIN_PERMITIDOS_S1E (A9, el de antes)": E.MIN_PERMITIDOS_S1E, "MAX_EVALUACIONES_S1C": E.MAX_EVALUACIONES_S1C,
                   "TURNOS_S1C": E.TURNOS_S1C}
(OUT / "analisis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
(OUT / "mensaje_S1g_sistema_y_usuario.sha256").write_text(
    "%s  sistema\n%s  usuario\n%s  mensaje_sha (comun/condiciones.huella de {sistema, usuario})\n" % (
        sha_bytes(mg["sistema"].encode()), sha_bytes(mg["usuario"].encode()), mg["mensaje_sha"]), encoding="utf-8")
print(json.dumps({k: res[k] for k in ("alias", "S1e_mensaje_sha", "S1e_es_el_de_E0", "S1g_mensaje_sha",
                                      "S1g_igual_a_aplica_a15_de_S1e", "mensaje_dice_a15", "S1g_es_S1e_con_las_sustituciones_y_nada_mas",
                                      "cambio_del_usuario_fuera_de_datos_y_v1", "diff_lineas_sin_datos", "tokens_estimados",
                                      "procedencia_S1g", "procedencia_S1e", "frases_con_cifras", "codigos", "campos_s1",
                                      "herramienta_S1g", "conflicto_es_el_de_la_ronda")}, ensure_ascii=False, indent=1))
print("difflib por palabras: %d trozos distintos" % len(dif))
