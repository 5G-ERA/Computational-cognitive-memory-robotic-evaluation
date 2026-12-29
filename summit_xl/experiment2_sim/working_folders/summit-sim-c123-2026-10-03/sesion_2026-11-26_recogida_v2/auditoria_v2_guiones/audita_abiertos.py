#!/usr/bin/env python3
"""Auditoría independiente de la recogida v2 (26-nov-2026) · parte abierta.

No abre D4_reserva_sellada/, ids_privados_no_construir/ ni solo_auditoria/. Lee: plan/rv_final (listas y lotes),
la lista del 25-nov (sólo plan, sin resultados), datos/ (abiertos), vistas/, humo/. Imprime sólo recuentos y booleanos.
"""
import glob, hashlib, json, os, re, sys
from collections import Counter, defaultdict

V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R25 = os.path.join(os.path.dirname(V), "sesion_2026-11-25_recogida_b1")
VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueB",
        "SIN_ABRIR", "etiquetas", "historia", "referencia", "ids_privados", "solo_auditoria")
SIM2D_B1 = "c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2"
B1 = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
OUT = {}


def abre(p, modo="r"):
    assert not any(v.lower() in p.lower() for v in VETO), "ruta vetada: " + p
    assert "/sesion_2026-11-25_recogida_b1/datos" not in p
    return open(p, modo)


def sha(p):
    return hashlib.sha256(abre(p, "rb").read()).hexdigest()


def jl(p):
    return [json.loads(l) for l in abre(p) if l.strip()]


# ---------- A · plan ----------
L = {}
for f in sorted(glob.glob(os.path.join(V, "plan/rv_final/listas/*.jsonl"))):
    e = jl(f); assert len(e) == 1; L[e[0]["trial_id"]] = e[0]
A = dict(listas=len(L))
A["sesgo_rango_no_cero"] = sum(1 for e in L.values() if e.get("sesgo_rango") != 0.0)
A["recogida_no_v2"] = sum(1 for e in L.values() if e.get("recogida") != "v2_laser_real")
A["ensayos_por_particion"] = dict(Counter(e["particion"] for e in L.values()))
A["ensayos_por_maquina"] = dict(Counter(e["maquina"] for e in L.values()))
celdas = defaultdict(set)
for e in L.values():
    celdas[e["particion"]].add(e["celda"])
A["celdas_por_particion"] = {p: len(s) for p, s in celdas.items()}
A["celdas_casan_con_txt"] = {}
for p in ("D2-A", "D2-B", "D3", "D4"):
    txt = {int(x) for x in abre(os.path.join(V, "plan/rv_final/celdas_%s.txt" % p)).read().split()}
    A["celdas_casan_con_txt"][p] = txt == celdas[p]
A["dos_reps_por_celda"] = all(v == 2 for v in Counter(e["celda"] for e in L.values()).values())
# 25-nov: sólo listas (plan)
viejo = {}
for f in glob.glob(os.path.join(R25, "plan/rc_final/listas/RC_*.jsonl")):
    e = jl(f)[0]; viejo[e["trial_id"]] = e
dif = Counter(); dif_ids = 0
for t, e in L.items():
    o = viejo.get(t)
    if o is None:
        dif["falta_en_25nov"] += 1; continue
    ks = {k for k in set(e) | set(o) if e.get(k) != o.get(k)}
    for k in ks:
        dif[k] += 1
A["listas_25nov_RC"] = len(viejo)
A["campos_que_difieren_vs_25nov"] = dict(dif)
A["sesgo_25nov_no_cero"] = sum(1 for o in viejo.values() if o.get("sesgo_rango", 0) != 0)
# lotes
asig = {}
for f in sorted(glob.glob(os.path.join(V, "plan/rv_final/lotes/*.txt"))):
    for l in abre(f):
        if l.strip():
            n, c, li, d = l.split(); assert n not in asig; asig[n] = (os.path.basename(f), c, d)
A["en_lotes"] = len(asig)
A["lotes_igual_listas"] = set(asig) == set(L)
A["destino_sellado_si_y_solo_si_D4"] = all((asig[t][2] == "sellado") == (L[t]["particion"] == "D4") for t in L)
A["destinos"] = dict(Counter(v[2] for v in asig.values()))
A["candidato_siempre_A1"] = all(v[1] == "A1" for v in asig.values())
A["lote_en_maquina_de_la_lista"] = all(L[t]["maquina"] in asig[t][0] for t in L)
OUT["A_plan"] = A
D4 = {t for t, e in L.items() if e["particion"] == "D4"}
ABIERTOS = {t for t in L if t not in D4}

# ---------- B · registros abiertos ----------
B = {}
reg = {}
for p in ("D2-A", "D2-B", "D3"):
    for r in jl(os.path.join(V, "datos/analisis/registros_%s.rc.jsonl" % p)):
        assert r["trial_id"] not in reg; assert r["particion"] == p; reg[r["trial_id"]] = r
B["registros"] = len(reg)
B["ids_igual_abiertos_del_plan"] = set(reg) == ABIERTOS
B["ningun_D4"] = not (set(reg) & D4)
B["particion_igual_lista"] = all(L[t]["particion"] == r["particion"] for t, r in reg.items())
B["celda_igual_lista"] = all(L[t]["celda"] == r["celda"] for t, r in reg.items())
B["maquina_igual_lista"] = all(L[t]["maquina"] == r["maquina"] for t, r in reg.items())
B["semilla_igual_lista"] = sum(1 for t, r in reg.items() if r.get("random_seed") == L[t]["semilla"])
B["sesgo_rango_cero"] = sum(1 for r in reg.values() if r.get("sesgo_rango") == 0.0)
lv_ok = 0; lv_det = Counter()
for t, r in reg.items():
    lv = r.get("laser_v2") or {}
    c = dict(sha=lv.get("sim2d_sha") == SIM2D_B1, ok=lv.get("ok") is True, lista0=lv.get("sesgo_rango_lista") == 0.0,
             eco=lv.get("eco_ajuste") == lv.get("ajuste_enviado"),
             sin_sesgo=("sesgo" not in (lv.get("ajuste_enviado") or "sesgo")),
             claves_b1=sorted(json.loads(lv.get("ajuste_enviado") or "{}").keys()) == ["k_v", "k_w", "latencia_s", "semilla"],
             ajuste_igual_lista=json.loads(lv.get("ajuste_enviado") or "{}") == dict(
                 semilla=L[t]["semilla_sim"], latencia_s=L[t]["latencia_s"], k_v=L[t]["k_v"], k_w=L[t]["k_w"]))
    for k, v in c.items():
        if not v:
            lv_det[k] += 1
    lv_ok += all(c.values())
B["laser_v2_todas_las_condiciones"] = lv_ok
B["laser_v2_fallos_por_condicion"] = dict(lv_det)
B["B1_version_ok"] = sum(1 for r in reg.values() if B1 in str(r.get("B1_version")))
por = defaultdict(Counter)
for r in reg.values():
    p = r["particion"]; por[p]["n"] += 1
    por[p]["excluidos"] += bool(r.get("excluido"))
    por[p]["exitos"] += (r.get("success_label") is True and not r.get("excluido"))
    por[p]["choques"] += bool(r.get("choque"))
    por[p]["exitos_sin_holgura"] += bool(r.get("success_label_sin_holgura"))
    if r.get("success_label") is not True:
        por[p]["cat_%s" % r.get("failure_category")] += 1
    por[p]["maq_" + r["maquina"]] += 1
B["recuentos"] = {p: dict(sorted(c.items())) for p, c in por.items()}
B["celdas_con_2_ensayos"] = all(v == 2 for v in Counter(r["celda"] for r in reg.values()).values())
# ficheros por máquina = unión de particiones
porm = {}
for m in ("gpuedge", "a6000"):
    R = jl(os.path.join(V, "datos/analisis/rv_%s.rc.jsonl" % m)); porm[m] = R
B["rv_por_maquina"] = {m: len(R) for m, R in porm.items()}
B["rv_maquinas_igual_particiones"] = sorted(json.dumps(r, sort_keys=True) for R in porm.values() for r in R) == \
    sorted(json.dumps(r, sort_keys=True) for r in reg.values())
B["sha"] = {os.path.basename(f): sha(f) for f in sorted(glob.glob(os.path.join(V, "datos/analisis/*.jsonl")))}
tot = json.load(abre(os.path.join(V, "datos/analisis/totales.json")))
B["totales_json"] = tot
OUT["B_registros"] = B

# ---------- C · crudos abiertos en datos/ ----------
C = dict(ficheros_corridas=Counter(), ids_en_crudos=set(), ids_D4_en_nombres=0, arranque_ok=0, arranque_malo=0,
         crudo_laser_ok=0, crudo_sesgo0=0, cola_lineas_cerrado=0, cola_menciona_D4=0, ros_log_dirs=0, log_dirs=0,
         ros_log_D4=0, log_D4=0, otros_nombres=Counter())
pat = re.compile(r"^(RC_d\d+_l[-+]\d+_t[-+]\d+_r[12])\.(arranque\.txt|jsonl|trazas|txt)$")
for bd in sorted(glob.glob(os.path.join(V, "datos/*/rv[ga]_*"))):
    for f in sorted(os.listdir(os.path.join(bd, "corridas"))):
        m = pat.match(f)
        if not m:
            C["otros_nombres"][re.sub(r"L\d+", "Lnn", f)] += 1
            if f.startswith("cola_"):
                txt = abre(os.path.join(bd, "corridas", f)).read()
                C["cola_lineas_cerrado"] += txt.count("· trabajo cerrado")
                C["cola_menciona_D4"] += sum(1 for t in D4 if t in txt)
            continue
        t, ext = m.groups(); C["ficheros_corridas"][ext] += 1; C["ids_en_crudos"].add(t)
        if t in D4:
            C["ids_D4_en_nombres"] += 1
        p = os.path.join(bd, "corridas", f)
        if ext == "arranque.txt":
            a = abre(p).read()
            bueno = ("sha256 de sim2d.py: %s · esperado (banco de B1, sin sesgo): %s" % (SIM2D_B1, SIM2D_B1)) in a \
                and ("sha256 de los parámetros: %s" % B1) in a and "NO ES" not in a and "SHA DISTINTO" not in a
            C["arranque_ok" if bueno else "arranque_malo"] += 1
        if ext == "jsonl":
            r = jl(p)[-1]; lv = r.get("laser_v2") or {}
            C["crudo_laser_ok"] += bool(lv.get("ok") and lv.get("sim2d_sha") == SIM2D_B1)
            C["crudo_sesgo0"] += (lv.get("sesgo_rango_lista") == 0.0 and (r.get("sorteo") or {}).get("sesgo_rango", 0.0) == 0.0)
    for sub, k, kd in (("ros_log", "ros_log_dirs", "ros_log_D4"), ("log", "log_dirs", "log_D4")):
        for n in os.listdir(os.path.join(bd, sub)):
            C[k] += 1; C[kd] += any(t in n for t in D4)
C["ids_en_crudos_igual_registros"] = C["ids_en_crudos"] == set(reg)
C["ids_en_crudos"] = len(C["ids_en_crudos"])
C["ficheros_corridas"] = dict(C["ficheros_corridas"]); C["otros_nombres"] = dict(C["otros_nombres"])
C["cerrados_esperados"] = len(D4)
OUT["C_crudos"] = C

# ---------- D · bucles ----------
D = {}
for m in ("gpuedge", "a6000"):
    ev = jl(os.path.join(V, "datos/bucle_%s_RV.log" % m))
    g = [e for e in ev if e["evento"] == "guarda"]
    D[m] = dict(eventos=dict(Counter(e["evento"] for e in ev)), lotes=sorted(e["lote"] for e in g),
                intentos=sorted({e["intento"] for e in g}), pasa=all(e["pasa"] for e in g),
                forzada=any(e["forzada"] for e in g), ensayos=sum(e["ensayos"] for e in g),
                laser_v2_ok=sum(e["laser_v2_ok"] for e in g), laser_v2_mal=sum(len(e["laser_v2_mal"]) for e in g),
                senales=sum(e["senales"] for e in g), sinc_fallida=sum(e["sinc_fallida"] if isinstance(e["sinc_fallida"], int) else len(e["sinc_fallida"]) for e in g),
                sha_b1_mal=sum(len(e["sha_b1_mal"]) if isinstance(e["sha_b1_mal"], list) else int(bool(e["sha_b1_mal"])) for e in g),
                hz_mediana_min=min(e["hz_mediana"] for e in g), hz_min_banco_min=min(e["hz_min_banco"] for e in g),
                setting_pose=sorted({json.dumps(e["n_setting_pose"], sort_keys=True) for e in g})[:3],
                sha_b1_empieza=[e.get("sha_b1") for e in ev if e["evento"] == "empieza"],
                hay_PARA=any(e["evento"] == "PARA" for e in ev))
    D[m]["ensayos_esperados"] = sum(1 for e in L.values() if e["maquina"] == m)
OUT["D_bucles"] = D

# ---------- E · vistas ----------
E = {}
dic = json.load(abre(os.path.join(V, "vistas/diccionario.json")))
E["diccionario_claves"] = sorted(dic); E["sha_diccionario"] = sha(os.path.join(V, "vistas/diccionario.json"))
E["contenido_vistas_dir"] = sorted(os.listdir(os.path.join(V, "vistas")))
CL = ["id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance",
      "approach_velocity", "angular_velocity", "success_label", "failure_category"]


def fila_sin_id(r):
    e = r.get("robot_estimated_position_values") or {}; c = r.get("localisation_covariance") or [None] * 4
    return json.dumps([e.get("d"), e.get("l"), e.get("t"), c[0], c[1], c[2], c[3], r.get("left_clearance"),
                       r.get("right_clearance"), r.get("approach_velocity"), r.get("angular_velocity"),
                       r.get("success_label"), r.get("failure_category")])


def spearman(x, y):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        for k, i in enumerate(o):
            r[i] = k
        return r
    a, b = rk(x), rk(y); n = len(a); ma = sum(a) / n; mb = sum(b) / n
    num = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return round(num / den, 3)


todas_ids = []
for p in ("D2-A", "D2-B", "D3"):
    f = os.path.join(V, "vistas/vista_%s.jsonl" % p); F = jl(f)
    ids = [x["id"] for x in F]; todas_ids += ids
    R = [r for r in reg.values() if r["particion"] == p]
    idx = defaultdict(list)
    for r in R:
        idx[fila_sin_id(r)].append(r)
    unico = 0; casan = 0; orden_celda = []; orden_trial = []
    tid_sorted = sorted(r["trial_id"] for r in R)
    for k, x in enumerate(F):
        key = json.dumps([x[c] for c in CL[1:]]); m = idx.get(key, [])
        casan += bool(m)
        if len(m) == 1:
            unico += 1; orden_celda.append((k, m[0]["celda"])); orden_trial.append((k, tid_sorted.index(m[0]["trial_id"])))
    sin_sal = {hashlib.sha256(r["trial_id"].encode()).hexdigest()[:16] for r in R}
    sin_sal_celda = {hashlib.sha256(str(r["celda"]).encode()).hexdigest()[:16] for r in R}
    E[p] = dict(filas=len(F), sha=sha(f), claves_exactas=all(list(x.keys()) == CL for x in F),
                nulos_fuera_de_cat=sum(1 for x in F for c, v in x.items() if v is None and c != "failure_category"),
                cat_nula_en_fallo=sum(1 for x in F if x["failure_category"] is None and x["success_label"] is not True),
                cat_en_exito=sum(1 for x in F if x["failure_category"] is not None and x["success_label"] is True),
                ids_unicos=len(set(ids)) == len(ids), ids_hex16=all(re.fullmatch(r"[0-9a-f]{16}", i) for i in ids),
                orden_por_id=ids == sorted(ids), filas_casan_con_registro=casan, emparejadas_sin_ambiguedad=unico,
                ids_iguales_a_sha_sin_sal=len(set(ids) & sin_sal), ids_iguales_a_sha_de_celda=len(set(ids) & sin_sal_celda),
                spearman_fila_vs_celda=spearman([a for a, _ in orden_celda], [b for _, b in orden_celda]) if orden_celda else None,
                spearman_fila_vs_trial_id=spearman([a for a, _ in orden_trial], [b for _, b in orden_trial]) if orden_trial else None,
                exitos=sum(1 for x in F if x["success_label"] is True))
# sal nueva: solapamiento de ids con las vistas del 25-nov (sólo se lee el campo id)
viejas = set()
for f in glob.glob(os.path.join(R25, "vistas/vista_*.jsonl")):
    for l in abre(f):
        if l.strip():
            viejas.add(json.loads(l)["id"])
E["ids_25nov_leidos"] = len(viejas)
E["ids_v2_que_coinciden_con_25nov"] = len(set(todas_ids) & viejas)
OUT["E_vistas"] = E

# ---------- F · humo ----------
H = []
for m in ("gpuedge", "a6000"):
    H += jl(os.path.join(V, "humo/humo_v2_%s.rc.jsonl" % m))
OUT["F_humo"] = dict(filas=len(H), sesgo0=sum(1 for r in H if r.get("sesgo_rango") == 0.0),
                     laser_ok=sum(1 for r in H if (r.get("laser_v2") or {}).get("ok") and r["laser_v2"].get("sim2d_sha") == SIM2D_B1),
                     exitos=sum(1 for r in H if r.get("success_label") is True and not r.get("excluido")),
                     choques=sum(1 for r in H if r.get("choque")), celdas=sorted({r.get("celda") for r in H}),
                     sha={m: sha(os.path.join(V, "humo/humo_v2_%s.rc.jsonl" % m)) for m in ("gpuedge", "a6000")})
OUT["sha_A1_congelado"] = sha(os.path.join(os.path.dirname(V), "sesion_2026-11-24_linea_base_nav2/b1_v4/candidatos/A1.yaml"))
print(json.dumps(OUT, ensure_ascii=False, indent=1, default=str))
