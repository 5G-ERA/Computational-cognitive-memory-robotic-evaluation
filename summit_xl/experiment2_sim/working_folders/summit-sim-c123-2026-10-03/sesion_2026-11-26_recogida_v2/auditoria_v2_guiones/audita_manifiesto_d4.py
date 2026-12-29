#!/usr/bin/env python3
"""Auditoría de la D4 nueva SÓLO por su manifiesto (26-nov-2026).

No abre la carpeta D4_reserva_sellada/. Lee el manifiesto (sha de cada fichero + ruta relativa) en memoria y
imprime SÓLO recuentos, booleanos y sha: ni una ruta, ni un nombre de ensayo, ni un sha de fichero.
Lo que comprueba: sha del manifiesto (= sha de carpeta, regla de sella_rc.py), nº de ficheros, sha por banco
reconstruido (para cotejar con RECOGIDA_V2.md §2), y que los ensayos nombrados en las rutas son exactamente
los 202 de D4 del plan y ningún otro.
"""
import collections, glob, hashlib, json, os, re

V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(V, "D4_reserva_sellada.sha256-manifiesto")
crudo = open(MAN, "rb").read()
txt = crudo.decode()
lineas = txt.split("\n")
assert lineas[-1] == ""; lineas = lineas[:-1]
fmt = re.compile(r"^[0-9a-f]{64}  (\S.*)$")
rutas = []
malas = 0
for l in lineas:
    m = fmt.match(l)
    if not m:
        malas += 1; continue
    rutas.append(m.group(1))
por_banco = collections.OrderedDict()
for l, r in zip(lineas, rutas):
    p = r.split("/")
    por_banco.setdefault((p[0], p[1]), []).append("%s  %s" % (l[:64], "/".join(p[2:])))
sha_banco = {"%s/%s" % k: dict(ficheros=len(v), sha256=hashlib.sha256(("\n".join(v) + "\n").encode()).hexdigest())
             for k, v in por_banco.items()}
# ensayos del plan
D4 = set(); OTROS = set()
for f in glob.glob(os.path.join(V, "plan/rv_final/listas/*.jsonl")):
    e = json.loads(open(f).readline())
    (D4 if e["particion"] == "D4" else OTROS).add(e["trial_id"])
pat = re.compile(r"RC_d\d+_l[-+]\d+_t[-+]\d+_r[12]")
vistos = set(); con_otro = 0; humo = 0; sub = collections.Counter(); por_ensayo = collections.Counter()
banco_de = collections.defaultdict(set)
for r in rutas:
    ids = set(pat.findall(r)); vistos |= ids
    con_otro += bool(ids & OTROS) or bool(ids - D4 - OTROS)
    humo += "HUMO" in r
    p = r.split("/")
    sub[p[2] if len(p) > 3 else "(raíz del banco)"] += 1
    for t in ids:
        banco_de[t].add((p[0], p[1]))
        if p[2] == "corridas":
            por_ensayo[t] += 1
nombres_raiz = collections.Counter(re.sub(r"\d", "#", r.split("/")[2]) for r in rutas if len(r.split("/")) == 3)
out = dict(sha256_manifiesto=hashlib.sha256(crudo).hexdigest(), lineas=len(lineas), lineas_mal_formadas=malas,
           bancos=len(por_banco), sha_por_banco=sha_banco,
           ensayos_en_rutas=len(vistos), ensayos_igual_D4_del_plan=vistos == D4,
           rutas_con_ensayo_no_D4=con_otro, rutas_con_HUMO=humo, ficheros_por_subcarpeta=dict(sub),
           ficheros_en_raiz_de_banco=dict(nombres_raiz),
           ficheros_en_corridas_por_ensayo=dict(collections.Counter(por_ensayo.values())),
           ensayos_en_mas_de_un_banco=sum(1 for v in banco_de.values() if len(v) > 1))
print(json.dumps(out, ensure_ascii=False, indent=1))
