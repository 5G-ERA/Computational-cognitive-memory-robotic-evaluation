#!/usr/bin/env python3
"""Auditoría en contra de la recogida B1 (25-nov-2026). Sólo lee datos/, vistas/, plan/rc_final/ y, de D4, SÓLO las rutas
del manifiesto (nunca contenido). Imprime hallazgos; no imprime desenlaces de D4 (no los tiene)."""
import collections, hashlib, json, math, os, re, statistics, sys
S = os.path.expanduser("~/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_recogida_b1")
sys.path.insert(0, os.path.join(S, "guiones_final"))
import plan_rc as P

OUT = collections.OrderedDict()
def nota(k, v): OUT[k] = v; print("%-48s %s" % (k, json.dumps(v, ensure_ascii=False)[:600]))

TIDRE = re.compile(r"RC_d(\d{3})_l([+-]\d{3})_t([+-]\d{2})_r(\d)")
def celda_de_tid(t):
    m = TIDRE.fullmatch(t); d, l, th, r = int(m[1]) / 100, int(m[2]) / 100, float(int(m[3])), int(m[4])
    return P.D_V.index(d) * 81 + P.L_V.index(round(l, 2)) * 9 + P.TH_V.index(th), r

C = {json.loads(l)["celda"]: json.loads(l) for l in open(os.path.join(S, "plan/rc_final/celdas.jsonl"))}
celdas_txt = {p: [int(x) for x in open(os.path.join(S, "plan/rc_final/celdas_%s.txt" % p)).read().split()]
              for p in ("D2-A", "D2-B", "D3", "D4", "D4_posicion_no_vista", "D4_sesgo_loc_no_visto", "D4_rumbo_no_visto")}
R = {p: [json.loads(l) for l in open(os.path.join(S, "datos/registros_%s.jsonl" % p))] for p in ("D2-A", "D2-B", "D3")}
RAW = [json.loads(l) for m in ("gpuedge", "a6000") for l in open(os.path.join(S, "datos/RC_%s.rc.jsonl" % m))]
ALL = [r for p in R for r in R[p]]

# ------------------------------------------------------------------ (6) recuentos y sha
sha = lambda f: hashlib.sha256(open(os.path.join(S, f), "rb").read()).hexdigest()
nota("6.lineas", {p: len(v) for p, v in R.items()} | {"raw": len(RAW)})
nota("6.sha", {f: sha(f)[:8] for f in ("datos/registros_D2-A.jsonl", "datos/registros_D2-B.jsonl", "datos/registros_D3.jsonl",
     "datos/RC_gpuedge.rc.jsonl", "datos/RC_a6000.rc.jsonl", "datos/recuento_abiertos.json", "vistas/vista_D2-A.jsonl",
     "vistas/vista_D2-B.jsonl", "vistas/vista_D3.jsonl", "vistas/diccionario.json")})
raw_ids = sorted(r["trial_id"] for r in RAW); all_ids = sorted(r["trial_id"] for r in ALL)
nota("6.raw_igual_union_particiones", raw_ids == all_ids)
rawd = {r["trial_id"]: r for r in RAW}
nota("6.registros_identicos_a_raw", sum(1 for r in ALL if rawd[r["trial_id"]] != r))
nota("6.por_maquina", dict(collections.Counter(r["maquina"] for r in ALL)))

# ------------------------------------------------------------------ (1) campos §7.5, unidades, rangos
F75 = ["trial_id", "B1_version", "random_seed", "door_width", "door_position", "door_orientation", "commanded_position_values",
       "achieved_ground_truth_values", "robot_estimated_position_values", "localisation_covariance", "left_clearance",
       "right_clearance", "approach_velocity", "angular_velocity", "classification_timestamp", "success_label", "failure_category",
       "crossing_time", "minimum_clearance", "path_length", "recovery_count", "replanning_count", "oscillation_count",
       "system_failure_flag"]
falta = collections.Counter(k for r in ALL for k in F75 if k not in r)
nulo = collections.Counter(k for r in ALL for k in F75 if k in r and r[k] is None)
nota("1.campos_faltan", dict(falta)); nota("1.campos_nulos", dict(nulo))
prob = collections.defaultdict(list)
def mal(k, r, extra=""): prob[k].append(r["trial_id"] + extra)
lista = {}
for r in ALL:
    t = r["trial_id"]; ce, rep = celda_de_tid(t)
    L = json.loads(open(os.path.join(S, "plan/rc_final/listas/%s.jsonl" % t)).readline()); lista[t] = L
    if r["B1_version"] != P.B1_VERSION: mal("B1_version", r)
    if r["random_seed"] != P.BASE + 4 * ce + (rep - 1) or r["random_seed"] != L["semilla"]: mal("semilla", r)
    if r["celda"] != ce: mal("celda", r)
    if r["door_width"] != 0.742 or r["door_position"] != [1.7375, -4.275] or r["door_orientation"] != -90.0: mal("puerta", r)
    cp = r["commanded_position_values"]
    if (cp["d"], cp["l"], cp["th"]) != (C[ce]["d"], C[ce]["l"], C[ce]["th"]): mal("pedida", r)
    a = r["achieved_ground_truth_values"]
    if abs(a["d"] - cp["d"]) > 0.0105 or abs(a["l"] - cp["l"]) > 0.0105 or abs(a["th"] - cp["th"]) > 0.55: mal("teleporte>1cm/0.5", r)
    e = r["robot_estimated_position_values"]
    if e["d"] > 0.80 + 1e-9: mal("est_d>0.80", r, " %.4f" % e["d"])
    if abs(e["l"]) > 0.30 or abs(e["t"]) > 25: mal("est_fuera", r)
    c = r["localisation_covariance"]
    if not (len(c) == 4 and c[0] > 0 and c[2] > 0 and c[3] > 0 and c[1] ** 2 <= c[0] * c[2] + 1e-12): mal("cov", r)
    if max(c[0], c[2]) > 0.05 or c[3] > 0.1: mal("cov_grande", r)
    for k in ("left_clearance", "right_clearance"):
        if r[k] is None or not (0 <= r[k] <= 1.2): mal(k, r, " %s" % r[k])
    if not (-0.05 <= r["approach_velocity"] <= 0.6) or abs(r["angular_velocity"]) > 1.5: mal("vel", r)
    ts = r["classification_timestamp"]
    if not (1795600000 < ts < 1795640000): mal("ts", r)
    b = r.get("barrido_en_clasificacion")
    if not b or b["t_llegada"] > ts + 1e-6 or len(b["rangos_mm"]) != 723: mal("barrido_posterior_o_falta", r)
    if r["success_label"] not in (True, False): mal("label", r)
    if r["success_label"] and r["failure_category"] is not None: mal("cat_en_exito", r)
    if not r["success_label"] and r["failure_category"] not in range(1, 10): mal("cat_rango", r, " %s" % r["failure_category"])
    if r["failure_category"] == 4: mal("cat4", r)
    if r["success_label"] and (r["crossing_time"] is None or r["crossing_time"] > 30.0): mal("exito_sin_cruce<=30", r)
    if r["crossing_time"] is not None and not (0 < r["crossing_time"] <= 45): mal("crossing_time_rango", r)
    if r["success_label"] and (r.get("holgura_cruce") is None or r["holgura_cruce"] < 0.010): mal("exito_holgura<1cm", r)
    if r["minimum_clearance"] is None or r["minimum_clearance"] < -0.5 or r["minimum_clearance"] > 2: mal("min_clear", r)
    if r["path_length"] < 0 or r["path_length"] > 10: mal("path", r)
    for k in ("recovery_count", "replanning_count", "oscillation_count"):
        if not isinstance(r[k], int) or r[k] < 0: mal(k, r)
    if r["system_failure_flag"] is not False or r.get("excluido"): mal("sistema/excluido", r)
    if r["success_label"] and not r["success_label_sin_holgura"]: mal("sin_holgura<label", r)
    # sorteo: el registro casa con la lista y con sorteo_rc(semilla, region) recalculado aquí
    s2 = P.sorteo_rc(L["semilla"], L["region_sesgo"])
    for k in ("err_d", "err_l", "err_th", "latencia_s", "k_v", "k_w", "retardo_s", "semilla_sim"):
        if r["ruido"][k] != L[k] or L[k] != s2[k]: mal("sorteo_" + k, r)
    if r["sesgo_rango"] != L["sesgo_rango"] or L["sesgo_rango"] != s2["sesgo_rango"]: mal("sorteo_sesgo_rango", r)
    if r["region_sesgo"] != "interior" or abs(r["ruido"]["err_d"]) > 0.025 or abs(r["ruido"]["err_l"]) > 0.025 or abs(r["ruido"]["err_th"]) > 5 / 3: mal("region", r)
    if not (0 <= r["ruido"]["latencia_s"] <= 0.1 and 0.9 <= r["ruido"]["k_v"] <= 1.1 and 0.9 <= r["ruido"]["k_w"] <= 1.1 and 0.01 <= abs(r["sesgo_rango"]) <= 0.03): mal("molestias_rango", r)
    if r["maquina"] != L["maquina"]: mal("maquina", r)
    if r["particion"] != C[ce]["particion"] or r["subconjunto"] != C[ce]["subconjunto"]: mal("particion_vs_celdas", r)
    sl = r["salud"]
    if sl.get("n_setting_pose") != 2 or sl.get("senal_sistema") or sl.get("sinc_ok") is not True or (sl.get("hz_ctl") or 0) < 19.5: mal("salud", r)
nota("1+4a.problemas", {k: (len(v), v[:5]) for k, v in prob.items()})
nota("1.rangos_observados", dict(
    est_d=[min(r["robot_estimated_position_values"]["d"] for r in ALL), max(r["robot_estimated_position_values"]["d"] for r in ALL)],
    t_rel=[min(r["classification_t_rel"] for r in ALL), max(r["classification_t_rel"] for r in ALL)],
    clear=[min(min(r["left_clearance"], r["right_clearance"]) for r in ALL), max(max(r["left_clearance"], r["right_clearance"]) for r in ALL)],
    v=[min(r["approach_velocity"] for r in ALL), max(r["approach_velocity"] for r in ALL)],
    w=[min(r["angular_velocity"] for r in ALL), max(r["angular_velocity"] for r in ALL)],
    cov_xx=[min(r["localisation_covariance"][0] for r in ALL), max(r["localisation_covariance"][0] for r in ALL)],
    cov_yawyaw=[min(r["localisation_covariance"][3] for r in ALL), max(r["localisation_covariance"][3] for r in ALL)],
    crossing_time=[min(r["crossing_time"] for r in ALL if r["crossing_time"]), max(r["crossing_time"] for r in ALL if r["crossing_time"])],
    barrido_antes_s=[round(min(r["classification_timestamp"] - r["barrido_en_clasificacion"]["t_llegada"] for r in ALL), 3),
                     round(max(r["classification_timestamp"] - r["barrido_en_clasificacion"]["t_llegada"] for r in ALL), 3)]))
# instante: los que empiezan fuera (d >= 0.95) no pueden clasificarse a t_rel 0.05; los de 0.50/0.65 sí
by_d = collections.defaultdict(list)
for r in ALL:
    by_d[r["commanded_position_values"]["d"]].append(r["classification_t_rel"])
nota("1.t_rel_por_d", {str(d): [round(min(v), 2), round(statistics.median(v), 2), round(max(v), 2)] for d, v in sorted(by_d.items())})
# grupo d=0.80: est_d al empezar puede ser > 0.80 por el sesgo (err_d < 0): ¿se clasifican después de moverse?
d80 = [r for r in ALL if r["commanded_position_values"]["d"] == 0.80]
nota("1.d080_tras_moverse", dict(n=len(d80), t_rel_mayor_0_1=sum(r["classification_t_rel"] > 0.1 for r in d80),
                                 err_d_neg=sum(r["ruido"]["err_d"] < 0 for r in d80)))
# unidades: est t en grados y cov yaw en rad²; holgura izquierda/derecha frente a la verdad
dl = [r["left_clearance"] - r["clearance_truth"]["left"] for r in ALL if r["clearance_truth"]["left"] is not None]
dr = [r["right_clearance"] - r["clearance_truth"]["right"] for r in ALL if r["clearance_truth"]["right"] is not None]
nota("1.holgura_mapa_menos_verdad", dict(izq=[round(min(dl), 3), round(statistics.median(dl), 3), round(max(dl), 3)],
                                        der=[round(min(dr), 3), round(statistics.median(dr), 3), round(max(dr), 3)]))
# vel en el instante para los que empiezan dentro (deberían ser ~0)
dentro = [r for r in ALL if r["classification_t_rel"] <= 0.06]
nota("1.vel_en_t_rel_0.05", dict(n=len(dentro), v_max=max(abs(r["approach_velocity"]) for r in dentro), w_max=max(abs(r["angular_velocity"]) for r in dentro)))

# ------------------------------------------------------------------ (2) vista de política
sal = open(os.path.join(S, "vistas/privado/sal.txt")).read().strip()
nota("2.sal_bits", len(sal) * 4)
CL = ["id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance",
      "approach_velocity", "angular_velocity", "success_label", "failure_category"]
vprob = collections.defaultdict(int); allids = []
for p in ("D2-A", "D2-B", "D3"):
    V = [json.loads(l) for l in open(os.path.join(S, "vistas/vista_%s.jsonl" % p))]
    I = {json.loads(l)["id"]: json.loads(l)["trial_id"] for l in open(os.path.join(S, "vistas/privado/ids_%s.jsonl" % p))}
    raw_txt = open(os.path.join(S, "vistas/vista_%s.jsonl" % p)).read()
    if "RC_" in raw_txt or "trial" in raw_txt or "celda" in raw_txt: vprob["texto_con_tid"] += 1
    if [v["id"] for v in V] != sorted(v["id"] for v in V): vprob["orden_no_id"] += 1
    rd = {r["trial_id"]: r for r in R[p]}
    if set(I.values()) != set(rd): vprob["ids_privado_no_casan"] += 1
    for v in V:
        allids.append(v["id"])
        if list(v.keys()) != CL: vprob["claves"] += 1
        t = I[v["id"]]
        if hashlib.sha256((sal + t).encode()).hexdigest()[:16] != v["id"]: vprob["id_no_recalcula"] += 1
        if hashlib.sha256(t.encode()).hexdigest()[:16] == v["id"]: vprob["id_sin_sal"] += 1
        r = rd[t]; e = r["robot_estimated_position_values"]; c = r["localisation_covariance"]
        exp = dict(id=v["id"], est_d=e["d"], est_l=e["l"], est_theta=e["t"], cov_xx=c[0], cov_xy=c[1], cov_yy=c[2], cov_yawyaw=c[3],
                   left_clearance=r["left_clearance"], right_clearance=r["right_clearance"], approach_velocity=r["approach_velocity"],
                   angular_velocity=r["angular_velocity"], success_label=r["success_label"], failure_category=r["failure_category"])
        if exp != v: vprob["valores_distintos"] += 1
        # ¿algún valor de la vista igual a un campo posterior/verdad del registro?
        for k in ("est_d", "est_l", "est_theta"):
            if v[k] == {"est_d": r["verdad_en_clasificacion"]["d"], "est_l": r["verdad_en_clasificacion"]["l"], "est_theta": r["verdad_en_clasificacion"]["t"]}[k]:
                vprob["igual_a_verdad_" + k] += 1
    nota("2.vista_" + p, dict(filas=len(V), registros=len(R[p])))
nota("2.ids_unicos", len(allids) == len(set(allids)))
nota("2.problemas", dict(vprob))
# ¿la vista deja reconstruir la pose pedida? (pose pedida = est − sesgo; con est redondeada a la rejilla)
hit = 0; tot = 0
for r in ALL:
    e = r["robot_estimated_position_values"]; cp = r["commanded_position_values"]
    if r["classification_t_rel"] <= 0.06:
        tot += 1
        dd = min(P.D_V, key=lambda x: abs(x - e["d"])); ll = min(P.L_V, key=lambda x: abs(x - e["l"])); tt = min(P.TH_V, key=lambda x: abs(x - e["t"]))
        hit += (dd, ll, tt) == (cp["d"], cp["l"], cp["th"])
nota("2.pose_pedida_recuperable_desde_est_(empiezan_dentro)", dict(n=tot, celda_exacta=hit))

# ------------------------------------------------------------------ (3) partición
part_tids = {p: set(r["trial_id"] for r in R[p]) for p in R}
nota("3.tid_en_dos_particiones", sum(len(part_tids[a] & part_tids[b]) for a in part_tids for b in part_tids if a < b))
for p in R:
    cel = collections.Counter(r["celda"] for r in R[p]); reps = collections.defaultdict(set)
    for r in R[p]: reps[r["celda"]].add(celda_de_tid(r["trial_id"])[1])
    nota("3.%s_celdas" % p, dict(celdas=len(cel), igual_lista=sorted(cel) == celdas_txt[p], todas_2=set(cel.values()) == {2},
                                 reps_1y2=all(v == {1, 2} for v in reps.values())))
# D4 desde el manifiesto (sólo rutas)
man = [l.rstrip("\n").split("  ", 1) for l in open(os.path.join(S, "D4_reserva_sellada.sha256-manifiesto"))]
d4t = collections.defaultdict(set)
for h, ruta in man:
    m = re.match(r"([^/]+)/([^/]+)/corridas/(RC_[^/]+)\.jsonl$", ruta)
    if m: d4t[m[3]].add(m[1] + "/" + m[2])
d4cel = collections.Counter(); d4rep = collections.defaultdict(set); fuera = []
for t in d4t:
    ce, rep = celda_de_tid(t); d4cel[ce] += 1; d4rep[ce].add(rep)
    if ce not in celdas_txt["D4"]: fuera.append(t)
nota("3.D4_manifiesto", dict(lineas=len(man), trial_ids=len(d4t), en_un_solo_banco=all(len(v) == 1 for v in d4t.values()),
                             fuera_de_celdas_D4=len(fuera), celdas=len(d4cel), igual_lista=sorted(d4cel) == celdas_txt["D4"],
                             todas_2=set(d4cel.values()) == {2}, reps_1y2=all(v == {1, 2} for v in d4rep.values()),
                             en_abiertos=len(set(d4t) & set(all_ids))))
d4_por_banco = collections.Counter(next(iter(v)) for v in d4t.values())
nota("3.D4_por_banco", dict(sorted(d4_por_banco.items())))
# máquina de cada ensayo de D4 según el plan
nota("3.D4_maquina_casa_plan", all(json.loads(open(os.path.join(S, "plan/rc_final/listas/%s.jsonl" % t)).readline())["maquina"] == next(iter(v)).split("/")[0] for t, v in d4t.items()))
# sha de la carpeta = sha del texto del manifiesto
mtxt = open(os.path.join(S, "D4_reserva_sellada.sha256-manifiesto"), "rb").read()
nota("3.D4_sha_manifiesto", hashlib.sha256(mtxt).hexdigest())
# regla de partición: bloques
bl = collections.defaultdict(list)
for ce, c in C.items(): bl[(P.D_V.index(c["d"]), c["grupo_lateral"], c["grupo_rumbo"])].append(ce)
bpart = {}
for k, v in bl.items():
    ps = collections.Counter(C[x]["particion"] if C[x]["subconjunto"] in ("vecindario", "posicion_no_vista") else "D2-A(suelta D4)" for x in v)
    bpart[k] = [x for x in ps if not x.startswith("D2-A(")]
    assert len(set(C[x]["particion"] for x in v if C[x]["subconjunto"] in ("vecindario", "posicion_no_vista"))) == 1, k
bp = {k: v[0] for k, v in bpart.items()}
reg = {}
for P_ in ("D3", "D4"):
    ks = [k for k, v in bp.items() if v == P_]
    reg[P_ + "_una_por_combo"] = sorted((a, b) for _, a, b in ks) == [(a, b) for a in range(3) for b in range(3)]
    reg[P_ + "_por_d"] = [sum(1 for k in ks if k[0] == i) for i in range(5)]
    reg[P_ + "_sin_repetir_grupo_en_d"] = all(len({k[1] for k in ks if k[0] == i}) == sum(1 for k in ks if k[0] == i) and
                                              len({k[2] for k in ks if k[0] == i}) == sum(1 for k in ks if k[0] == i) for i in range(5))
b2 = [k for k, v in bp.items() if v == "D2-B"]
reg["D2B_uno_por_d"] = sorted(k[0] for k in b2) == [0, 1, 2, 3, 4]
reg["D2B_3_grupos_cada_eje"] = len({k[1] for k in b2}) == 3 and len({k[2] for k in b2}) == 3
reg["D2B_combos_distintas"] = len({k[1:] for k in b2}) == len(b2)
reg["D2A_min_bloques_por_combo"] = min(sum(1 for i in range(5) if bp[(i, a, b)] == "D2-A") for a in range(3) for b in range(3))
nf = {k: sum(C[x]["factible"] for x in v) for k, v in bl.items()}
reg["bloques_<5_fact_fuera_D2A"] = [k for k in bl if nf[k] < 5 and bp[k] != "D2-A"]
# sueltas: una por bloque de D2-A con >= 2 factibles, alternando
sueltas = collections.defaultdict(list)
for ce, c in C.items():
    if c["subconjunto"] in ("sesgo_loc_no_visto", "rumbo_no_visto"):
        sueltas[(P.D_V.index(c["d"]), c["grupo_lateral"], c["grupo_rumbo"])].append((ce, c["subconjunto"], c["factible"]))
elig = [k for k in bl if bp[k] == "D2-A" and nf[k] >= 2]
reg["sueltas"] = dict(bloques_D2A_elegibles=len(elig), bloques_con_suelta=len(sueltas), una_por_bloque=all(len(v) == 1 for v in sueltas.values()),
                      todas_factibles=all(x[2] for v in sueltas.values() for x in v),
                      tipos=dict(collections.Counter(x[1] for v in sueltas.values() for x in v)),
                      en_bloques_elegibles=set(sueltas) <= set(elig))
nota("3.regla_particion", reg)
# región de sesgo de los ensayos de D4 según su lista (sorteo previo, no desenlace)
regd4 = collections.Counter()
for t in d4t:
    L = json.loads(open(os.path.join(S, "plan/rc_final/listas/%s.jsonl" % t)).readline())
    s2 = P.sorteo_rc(L["semilla"], L["region_sesgo"]); ok = all(s2[k] == L[k] for k in ("err_d", "err_l", "err_th", "semilla_sim"))
    rg = P.region_de(L["err_d"], L["err_l"], L["err_th"])
    exp = P.REGION.get(L["subconjunto"], "interior")
    regd4[(L["subconjunto"], rg == exp and L["region_sesgo"] == exp, ok)] += 1
nota("3.D4_region_sorteo", {"%s|region_ok=%s|sorteo_recalcula=%s" % k: v for k, v in regd4.items()})
# cobertura recalculada contra la tabla del plan
cob = {}
for p in ("D2-A", "D2-B", "D3", "D4"):
    Fx = [c for c in C.values() if c["particion"] == p and c["factible"]]
    cob[p] = dict(d=[sum(c["d"] == v for c in Fx) for v in P.D_V], l=[sum(c["l"] == v for c in Fx) for v in P.L_V],
                  th=[sum(c["th"] == v for c in Fx) for v in P.TH_V])
nota("3.cobertura", cob)

# ------------------------------------------------------------------ (5) efecto de puesto (sólo abiertos)
res = collections.defaultdict(list)
for r in ALL:
    if r["classification_t_rel"] <= 0.06:
        e = r["robot_estimated_position_values"]; cp = r["commanded_position_values"]; z = r["ruido"]
        res["d"].append(e["d"] - (cp["d"] + z["err_d"])); res["l"].append(e["l"] - (cp["l"] + z["err_l"])); res["t"].append(e["t"] - (cp["th"] + z["err_th"]))
nota("5.residuo_nube_inicial(est−(pedida+sesgo))", {k: dict(n=len(v), med=round(statistics.median(v), 4), sd=round(statistics.pstdev(v), 4),
                                                           min=round(min(v), 4), max=round(max(v), 4)) for k, v in res.items()})
# orden dentro de cada banco (por hora de clasificación) y desenlace sólo en D2-A + D2-B
porb = collections.defaultdict(list)
for r in ALL: porb[r["banco"]].append(r)
pos = []
for b, v in porb.items():
    v.sort(key=lambda r: r["classification_timestamp"])
    for i, r in enumerate(v): pos.append((i / max(1, len(v) - 1), r))
def tasa(rs): return "%d/%d" % (sum(r["success_label"] for r in rs), len(rs))
dev = [x for x in pos if x[1]["particion"] in ("D2-A", "D2-B")]
nota("5.exito_por_tercio_de_cola_(D2-A+D2-B)", [tasa([r for q, r in dev if lo <= q < hi]) for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01))])
nota("5.exito_por_maquina_(D2-A+D2-B)", {m: tasa([r for _, r in dev if r["maquina"] == m]) for m in ("gpuedge", "a6000")})
nota("5.residuo_l_por_tercio", [round(statistics.median([r["robot_estimated_position_values"]["l"] - r["commanded_position_values"]["l"] - r["ruido"]["err_l"]
                                for q, r in pos if lo <= q < hi and r["classification_t_rel"] <= 0.06]), 4) for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01))])
nota("5.residuo_l_por_maquina", {m: round(statistics.median([r["robot_estimated_position_values"]["l"] - r["commanded_position_values"]["l"] - r["ruido"]["err_l"]
                                for r in ALL if r["maquina"] == m and r["classification_t_rel"] <= 0.06]), 4) for m in ("gpuedge", "a6000")})
nota("5.n_setting_pose", dict(collections.Counter(r["salud"]["n_setting_pose"] for r in ALL)))
nota("5.err_amcl_ini", [round(min(r["err_amcl_ini"] for r in ALL), 4), round(max(r["err_amcl_ini"] for r in ALL), 4)])
# mismo efecto por celda: pares de repeticiones en máquinas distintas vs iguales (concordancia)
pares = collections.defaultdict(list)
for r in ALL:
    if r["particion"] in ("D2-A", "D2-B"): pares[r["celda"]].append(r)
conc = collections.defaultdict(lambda: [0, 0])
for ce, v in pares.items():
    k = "mixta" if len({r["maquina"] for r in v}) == 2 else "misma"
    conc[k][0] += v[0]["success_label"] == v[1]["success_label"]; conc[k][1] += 1
nota("5.concordancia_reps_(D2-A+D2-B)", {k: "%d/%d" % tuple(v) for k, v in conc.items()})

# ------------------------------------------------------------------ (6) recuentos del registro (abiertos)
rec = {}
for p in R:
    V = R[p]; rec[p] = dict(exitos=sum(r["success_label"] for r in V), fracasos=sum(not r["success_label"] for r in V),
                            cat=dict(sorted(collections.Counter(r["failure_category"] for r in V if not r["success_label"]).items())),
                            sin_holgura=sum(r["success_label_sin_holgura"] for r in V),
                            d=["%d/%d" % (sum(r["success_label"] for r in V if r["commanded_position_values"]["d"] == x), sum(not r["success_label"] for r in V if r["commanded_position_values"]["d"] == x)) for x in P.D_V],
                            l=["%d/%d" % (sum(r["success_label"] for r in V if r["commanded_position_values"]["l"] == x), sum(not r["success_label"] for r in V if r["commanded_position_values"]["l"] == x)) for x in P.L_V],
                            th=["%d/%d" % (sum(r["success_label"] for r in V if r["commanded_position_values"]["th"] == x), sum(not r["success_label"] for r in V if r["commanded_position_values"]["th"] == x)) for x in P.TH_V],
                            maq={m: "%d/%d" % (sum(r["success_label"] for r in V if r["maquina"] == m), sum(not r["success_label"] for r in V if r["maquina"] == m)) for m in ("a6000", "gpuedge")},
                            holg1=[sum(1 for r in V if C[r["celda"]]["holgura_salida"] < 0.01), sum(r["success_label"] for r in V if C[r["celda"]]["holgura_salida"] < 0.01)],
                            holg2=[sum(1 for r in V if C[r["celda"]]["holgura_salida"] < 0.02), sum(r["success_label"] for r in V if C[r["celda"]]["holgura_salida"] < 0.02)])
nota("6.recuentos", rec)
json.dump(OUT, open(os.path.join(S, "auditoria_trabajo/salida_audita.json"), "w"), indent=1, ensure_ascii=False, default=str)
