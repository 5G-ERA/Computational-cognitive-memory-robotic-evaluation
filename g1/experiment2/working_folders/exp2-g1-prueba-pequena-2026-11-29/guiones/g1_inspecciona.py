#!/usr/bin/env python3
"""Mira qué campos traen los 21 cortes del G1 (sin las listas largas). Sólo lectura; no escribe nada."""
import json, sys
from collections import Counter
sys.dont_write_bytecode = True
import g1_cortes as GC

C = GC.lee()
claves = Counter(); cl_pose = Counter(); cl_val = Counter(); cl_tel = Counter(); cl_las = Counter(); ev_k = Counter()
for c in C:
    r, m = c["reg"], c["man"]
    claves.update(r.keys()); cl_pose.update(r["pose"].keys()); cl_val.update(r["validez_percepcion"].keys())
    cl_tel.update((r.get("telemetria") or {}).keys()); cl_las.update((r.get("laser") or {}).keys())
    ev_k.update(sorted(set(e["kind"] for e in r.get("eventos_hasta_el_corte", []))))
print("claves del registro:", dict(claves))
print("pose:", dict(cl_pose))
print("validez:", dict(cl_val))
print("telemetria:", dict(cl_tel))
print("laser:", dict(cl_las))
print("eventos (cortes que traen cada tipo):", dict(ev_k))
print()
for c in C:
    r, m = c["reg"], c["man"]
    p, v, t, las = r["pose"], r["validez_percepcion"], r.get("telemetria") or {}, r.get("laser") or {}
    pc = t.get("pose_cov")
    print("== %s [%s] par=%s destino=%s res=%s herr=%s valido=%s" % (
        c["nombre"], c["dia"], m.get("PairID"), m["fuente"].get("destino"), m["fuente"].get("resultado_travesia"),
        m.get("herramienta"), m.get("valido")))
    print("   pose x=%s y=%s yaw=%s spd=%s fase=%s cmd=%s | t_al=%s tics=%s sig=%s" % (
        p.get("x"), p.get("y"), p.get("yaw"), p.get("spd"), p.get("phase"), p.get("cmd"), r.get("t_aligned"),
        r["alineacion"].get("tics_ENG_AL"), r["alineacion"].get("fase_siguiente")))
    print("   clearL_m=%s clearR_m=%s c0=%s c0_hard=%s loc_conf=%s loc_match=%s reloc10=%s cov_def=%s cov_blind=%s" % (
        v.get("clearL_m"), v.get("clearR_m"), v.get("c0"), v.get("c0_hard"), v.get("loc_conf"), v.get("loc_match"),
        v.get("reloc_rate10s"), v.get("cov_def"), v.get("cov_blind")))
    print("   pose_cov: %s | traza=%s | laser n=%s pose=(%s, %s, %s)" % (
        "no viene" if pc is None else "%d valores, %d distintos de cero" % (len(pc), sum(1 for x in pc if x)),
        t.get("pose_cov_trace"), len(las.get("pts") or []), las.get("x"), las.get("y"), las.get("yaw")))
    for e in r.get("eventos_hasta_el_corte", []):
        print("   ev", json.dumps(e, ensure_ascii=False))
    if r.get("parada"):
        print("   parada", json.dumps(r["parada"], ensure_ascii=False))
    if m.get("avisos") or m.get("fallos"):
        print("   avisos=%s fallos=%s" % (m.get("avisos"), m.get("fallos")))
