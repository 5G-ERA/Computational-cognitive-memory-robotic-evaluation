import json, collections
O = {json.loads(l)["trial_id"]: json.loads(l) for l in open("../datos/registros_D2-B.jsonl")}
N = [json.loads(l) for l in open("repeticion_D2B.rc.jsonl")]
filas = []; agg = collections.Counter(); dif = collections.defaultdict(list)
for n in N:
    o = O[n["trial_id"]]; f = dict(tid=n["trial_id"], maq_orig=o["maquina"])
    f["semilla"] = n["random_seed"] == o["random_seed"]; f["ruido"] = n["ruido"] == o["ruido"] and n["sesgo_rango"] == o["sesgo_rango"]
    f["salida_verdad"] = n["achieved_ground_truth_values"] == o["achieved_ground_truth_values"]
    eo, en = o["robot_estimated_position_values"], n["robot_estimated_position_values"]
    f["d_est_mm"] = round(1000 * max(abs(eo[k] - en[k]) for k in "dl"), 1); f["d_est_th"] = round(abs(eo["t"] - en["t"]), 2)
    f["t_rel"] = (o["classification_t_rel"], n["classification_t_rel"])
    f["d_v"] = round(abs(o["approach_velocity"] - n["approach_velocity"]), 4); f["d_w"] = round(abs(o["angular_velocity"] - n["angular_velocity"]), 4)
    f["d_cov_max"] = round(max(abs(a - b) for a, b in zip(o["localisation_covariance"], n["localisation_covariance"])), 6)
    f["d_clear_mm"] = round(1000 * max(abs(o["left_clearance"] - n["left_clearance"]), abs(o["right_clearance"] - n["right_clearance"])), 1)
    f["label_igual"] = o["success_label"] == n["success_label"]; f["cat_igual"] = o["failure_category"] == n["failure_category"]
    f["entrada_identica"] = f["d_est_mm"] == 0 and f["d_est_th"] == 0 and f["d_v"] == 0 and f["d_w"] == 0 and f["d_cov_max"] == 0
    for k in ("semilla", "ruido", "salida_verdad", "label_igual", "cat_igual", "entrada_identica"):
        agg[k] += f[k]
    for k in ("d_est_mm", "d_est_th", "d_v", "d_w", "d_cov_max", "d_clear_mm"):
        dif[k].append(f[k])
    f["salud"] = (n["salud"]["n_setting_pose"], n["salud"]["senal_sistema"], n["salud"]["sinc_ok"], n["salud"]["hz_ctl"])
    filas.append(f)
res = dict(n=len(N), iguales={k: "%d/%d" % (v, len(N)) for k, v in agg.items()},
           max_dif={k: max(v) for k, v in dif.items()}, mediana_dif={k: sorted(v)[len(v)//2] for k, v in dif.items()},
           por_maquina_label={m: "%d/%d" % (sum(f["label_igual"] for f in filas if f["maq_orig"] == m), sum(1 for f in filas if f["maq_orig"] == m)) for m in ("gpuedge", "a6000")},
           salud=dict(collections.Counter(str(f["salud"][:3]) for f in filas)))
print(json.dumps(res, ensure_ascii=False, indent=1))
json.dump(dict(resumen=res, filas=filas), open("repeticion_D2B_comparacion.json", "w"), indent=1, ensure_ascii=False)
