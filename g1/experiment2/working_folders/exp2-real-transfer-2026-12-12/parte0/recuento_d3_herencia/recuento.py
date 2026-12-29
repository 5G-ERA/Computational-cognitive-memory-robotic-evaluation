"""Recuento independiente de herencia: liberacion_v2.json (v1.1 congelada) -> release_v2.0_DRAFT3.json.

Regla de ceguera: nada del fichero OLD, ni de los items de NEW que existen en OLD, sale por
pantalla ni al JSON. Solo recuentos, booleanos, hashes, nombres de claves de primer nivel,
versiones y el contenido de lo que es nuevo en NEW. Ademas, antes de escribir el contenido de
un item nuevo se comprueba que no comparta ninguna cadena con OLD (guarda): si la comparte, se
retiene y solo se dice cuantas coincidencias hay y de que campo de OLD vienen.

Uso: nice -n 15 /usr/bin/python3 -B recuento.py
"""
import hashlib
import json
import os
from collections import Counter

OLD = os.path.expanduser(
    "~/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json")
NEW = os.path.expanduser(
    "~/Documents/_agentes/exp2-real-transfer-2026-12-12/parte0/release_v2.0_DRAFT3.json")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recuento.json")
LISTS = ["meta_parametros", "roles", "relaciones", "envolventes"]
MIN_SUB = 5  # longitud minima de una cadena de OLD para buscarla como subcadena
ATTRIB = {"puesto_por"}  # campos de autoria: no son texto ciego del modelo


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def esc(s):
    """Forma de una cadena dentro de un JSON canonico (sin las comillas)."""
    return canon(s)[1:-1]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(path):
    with open(path, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def string_leaves_with_field(x, field=None):
    """(cadena, clave de dict mas cercana) para cada valor de cadena."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from string_leaves_with_field(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from string_leaves_with_field(v, field)
    elif isinstance(x, str):
        yield x, field


def strings_and_keys(x):
    """Todas las cadenas de un item: valores y claves de dict."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from strings_and_keys(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings_and_keys(v)
    elif isinstance(x, str):
        yield x


old = load(OLD)
new = load(NEW)

# Indice de cadenas de OLD (solo valores; las claves son esquema) -> campos de OLD de donde vienen
old_str_fields = {}
for s, fld in string_leaves_with_field(old):
    old_str_fields.setdefault(s, set()).add(str(fld))
old_long = [s for s in old_str_fields if len(s) >= MIN_SUB]


def guard(x):
    """Coincidencias de cadenas de x con cadenas de OLD. No devuelve ninguna cadena."""
    exact = 0
    fields = set()
    lens = []
    for s in strings_and_keys(x):
        if s in old_str_fields:
            exact += 1
            fields |= old_str_fields[s]
            lens.append(len(s))
    cx = canon(x)
    sub = 0
    for s in old_long:
        if esc(s) in cx:
            sub += 1
            fields |= old_str_fields[s]
    # Una coincidencia que en OLD solo aparece como etiqueta de autoria (puesto_por) no es texto
    # ciego: se apunta pero no retiene el item. Cualquier otra coincidencia lo retiene.
    blind = set()
    for s in strings_and_keys(x):
        if s in old_str_fields and not old_str_fields[s] <= ATTRIB:
            blind.add(s)
    for s in old_long:
        if esc(s) in cx and not old_str_fields[s] <= ATTRIB:
            blind.add(s)
    return {
        "limpio": len(blind) == 0,
        "coincidencias_ciegas": len(blind),
        "coincidencias_solo_de_autoria": (exact > 0 or sub > 0) and len(blind) == 0,
        "coincidencias_exactas": exact,
        "longitudes_exactas": sorted(lens),
        "coincidencias_subcadena_len>=%d" % MIN_SUB: sub,
        "campos_OLD_de_las_coincidencias": sorted(fields),
    }


res = {}

# 1. hashes
res["1_sha256"] = {"OLD": sha(OLD), "NEW": sha(NEW)}

# 2. claves de primer nivel
ko, kn = list(old.keys()), list(new.keys())
res["2_claves"] = {
    "OLD": ko,
    "NEW": kn,
    "en_NEW_no_en_OLD": [k for k in kn if k not in old],
    "en_OLD_no_en_NEW": [k for k in ko if k not in new],
}

# 3 y 4. herencia por lista
res["3_herencia"] = {}
res["4_anadidos"] = {}
for L in LISTS:
    lo, ln = old.get(L, []), new.get(L, [])
    co = Counter(canon(i) for i in lo)
    cn = Counter(canon(i) for i in ln)
    kept = sum(min(co[k], cn[k]) for k in co)
    added_items = [i for i in ln if canon(i) not in co]
    res["3_herencia"][L] = {
        "OLD_items": len(lo),
        "NEW_items": len(ln),
        "kept": kept,
        "kept_txt": "kept %d of %d" % (kept, len(lo)),
        "added": len(added_items),
        "OLD_no_en_NEW": len(lo) - kept,
        "duplicados_canonicos_OLD": sum(v - 1 for v in co.values() if v > 1),
        "duplicados_canonicos_NEW": sum(v - 1 for v in cn.values() if v > 1),
    }
    out = []
    for it in added_items:
        g = guard(it)
        entry = {"guarda": g}
        entry["contenido"] = it if g["limpio"] else "RETENIDO: comparte cadenas con OLD"
        if L == "meta_parametros" and isinstance(it, dict):
            dom = it.get("dominio")
            resumen = {
                "dominio_tipo": type(dom).__name__,
                "dominio_n_valores": len(dom) if isinstance(dom, (list, dict)) else None,
                "dominio_todos_distintos": (len(set(canon(v) for v in dom)) == len(dom))
                if isinstance(dom, list) else None,
                "corchetes_[_en_significado": str(it.get("significado", "")).count("["),
                "claves": sorted(it.keys()),
            }
            if g["limpio"]:
                resumen["nombre"] = it.get("nombre")
                resumen["puesto_por"] = it.get("puesto_por")
            entry["resumen_meta"] = resumen
        out.append(entry)
    res["4_anadidos"][L] = out

# 5. "lighting"
res["5_lighting"] = {}
for L in ["roles", "relaciones", "envolventes"]:
    c = canon(new.get(L, []))
    res["5_lighting"][L] = {"exacto": "lighting" in c, "sin_mayusculas": "lighting" in c.lower()}
res["5_lighting"]["alguno"] = any(v["exacto"] for v in res["5_lighting"].values())
res["5_lighting"]["alguno_sin_mayusculas"] = any(
    v["sin_mayusculas"] for k, v in res["5_lighting"].items() if isinstance(v, dict))


# 6. envolventes por (rol, participante)
def env_map(lst):
    m, dup = {}, 0
    for e in lst:
        k = (canon(e.get("rol")), canon(e.get("participante")))
        if k in m:
            dup += 1
        m[k] = sorted(canon(x) for x in (e.get("modos") or []))
    return m, dup


mo, dupo = env_map(old.get("envolventes", []))
mn, dupn = env_map(new.get("envolventes", []))
res["6_envolventes"] = {
    "OLD_cambiadas_o_ausentes_en_NEW": sum(1 for k, v in mo.items() if k not in mn or mn[k] != v),
    "NEW_con_clave_no_en_OLD": sum(1 for k in mn if k not in mo),
    "claves_duplicadas_OLD": dupo,
    "claves_duplicadas_NEW": dupn,
}

# 7. claves nuevas de primer nivel
meta_new = {}
for m in new.get("meta_parametros", []):
    if isinstance(m, dict) and "nombre" in m:
        meta_new[m["nombre"]] = m.get("dominio")
role_names = [r.get("nombre") for r in new.get("roles", []) if isinstance(r, dict) and isinstance(r.get("nombre"), str)]
parts = [e.get("participante") for e in new.get("envolventes", []) if isinstance(e, dict)]
parts = [p for p in parts if isinstance(p, str)]
modes = []
for e in new.get("envolventes", []):
    if isinstance(e, dict):
        for x in e.get("modos") or []:
            modes.append(x if isinstance(x, str) else canon(x))


def exige_pairs(ex):
    """Devuelve (forma, [(nombre, valor)])."""
    if isinstance(ex, dict):
        return "dict", list(ex.items())
    if isinstance(ex, list):
        if all(isinstance(p, (list, tuple)) and len(p) == 2 for p in ex):
            return "lista_de_pares", [(p[0], p[1]) for p in ex]
        if all(isinstance(p, dict) for p in ex):
            out = []
            for p in ex:
                n = p.get("nombre", p.get("meta_parametro"))
                v = p.get("valor", p.get("valores"))
                out.append((n, v))
            return "lista_de_dicts", out
        if all(isinstance(p, str) for p in ex):
            return "lista_de_nombres", [(p, None) for p in ex]
    return type(ex).__name__, None


def in_domain(v, dom):
    if not isinstance(dom, list):
        return None
    dc = set(canon(d) for d in dom)
    if isinstance(v, list):
        return all(canon(x) in dc for x in v) and len(v) > 0
    return canon(v) in dc


res["7_claves_nuevas"] = {}
for k in res["2_claves"]["en_NEW_no_en_OLD"]:
    val = new[k]
    g = guard(val)
    entry = {"guarda": g, "valor": val if g["limpio"] else "RETENIDO: comparte cadenas con OLD"}
    if isinstance(val, list) and val and all(isinstance(r, dict) for r in val) and \
            any({"clase", "exige", "si_no"} & set(r.keys()) for r in val):
        reglas = []
        for r in val:
            cr = canon(r)
            forma, pares = exige_pairs(r.get("exige"))
            if pares is None:
                nombres_ok = None
                valores_ok = None
            else:
                nombres_ok = all(isinstance(n, str) and n in meta_new for n, _ in pares)
                if forma == "lista_de_nombres":
                    valores_ok = None
                else:
                    valores_ok = all(n in meta_new and bool(in_domain(v, meta_new[n])) for n, v in pares
                                     if isinstance(n, str))
            si_no = r.get("si_no")
            gs = guard(si_no)
            reglas.append({
                "claves_exactamente_clase_exige_si_no": set(r.keys()) == {"clase", "exige", "si_no"},
                "si_no": si_no if gs["limpio"] else "RETENIDO",
                "exige_forma": forma,
                "exige_n": len(pares) if pares is not None else None,
                "exige_nombres_son_meta_parametros_de_NEW": nombres_ok,
                "exige_valores_en_dominio": valores_ok,
                "contiene_nombre_de_rol_NEW": any(esc(n) in cr for n in role_names),
                "contiene_participante_NEW": any(esc(p) in cr for p in parts),
                "contiene_modo_NEW": any(esc(m) in cr for m in modes),
            })
        entry["reglas"] = reglas
    res["7_claves_nuevas"][k] = entry

# 8. versiones
res["8_version"] = {"OLD": old.get("version"), "NEW": new.get("version")}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
    f.write("\n")

print(json.dumps(res, ensure_ascii=False, indent=2))
