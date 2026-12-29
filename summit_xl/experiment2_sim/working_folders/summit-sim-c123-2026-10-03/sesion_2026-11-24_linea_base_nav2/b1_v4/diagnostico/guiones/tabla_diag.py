#!/usr/bin/env python3
"""Tabla corta de uno o varios .diag.jsonl (+ el desenlace de .ana.jsonl si está al lado)."""
import json, sys, os
for f in sys.argv[1:]:
    ana = {}
    fa = f.replace(".diag.jsonl", ".ana.jsonl")
    if os.path.exists(fa):
        for l in open(fa):
            r = json.loads(l); ana[r["trial_id"]] = r
    for l in open(f):
        o = json.loads(l); a = ana.get(o["id"], {})
        print("%-22s p%s k%s %-9s exito=%-5s cat=%-4s t=%5.2f l=%5s th=%6s hueco=%5s pa=%5s log=%5s sv=%2s ev=%s/%s lento=%s holg=%s/%s eA=%s" % (
            o["id"], o.get("puesto"), o.get("rep"), o["estado"], a.get("success_label"), a.get("failure_category"), o["t_s"],
            o.get("l_umbral_cm"), o.get("th_umbral"), o.get("prog_hueco_max_s"), o.get("prog_aborto_t"), o.get("t_log_progreso"),
            o.get("n_log_sin_validas"), o.get("ev_sin_validas"), o.get("ev_n"), o.get("lento_s"),
            a.get("holgura_cruce"), a.get("holgura_detras"), o.get("eamcl_umbral")))
