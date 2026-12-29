#!/usr/bin/env python3
"""Contraste: recuento propio de las corridas del banco (pasadas 1 y 2) desde los .jsonl crudos.
No usa TABLA_pasadas_1_y_2 ni resume2.py/totales.py. Recalcula sp desde la traza.
"""
import json, glob, os, re, math, collections, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "banco_crudo", "corridas")
CX, CY, EJE = 1.779, -4.217, math.radians(-96.6)   # puerta del mapa (la que usa el guion del robot)
def sp(x, y): return (x - CX) * math.cos(EJE) + (y - CY) * math.sin(EJE)
tot = collections.Counter(); porcelda = []
filas = []
for f in sorted(glob.glob(os.path.join(D, "*.jsonl"))):
    celda = os.path.basename(f)[:-6]
    arr = open(os.path.join(D, celda + ".arranque.txt"), errors="replace").read() if os.path.exists(os.path.join(D, celda + ".arranque.txt")) else ""
    m = re.search(r"controlador (\S+)", arr)
    ctrl_decl = m.group(1) if m else "?"
    m2 = re.search(r"Created controller : FollowPath of type (\S+)", arr)
    ctrl_log = m2.group(1) if m2 else "?"
    m3 = re.search(r"FollowPath String value is: (\S+)", arr)
    ctrl_vivo = m3.group(1) if m3 else "?"
    m4 = re.search(r"inflation_radius Double value is: ([\d.]+) · padding global Double value is: ([\d.]+) · padding local Double value is: ([\d.]+)", arr)
    vivos = m4.groups() if m4 else ("?", "?", "?")
    extra = "obst" if "include_costmap_obstacles" in arr and re.search(r"include_costmap_obstacles\D+[Tt]rue", arr) else ""
    for l in open(f):
        l = l.strip()
        if not l: continue
        r = json.loads(l)
        tz = r.get("traza") or []
        fin = r.get("fin")
        mi_sp_fin = sp(fin[0], fin[1]) if fin else None
        mi_sp_max = max(sp(t[1], t[2]) for t in tz) if tz else None
        mi_holg = min(t[4] for t in tz if t[4] is not None) if tz else None
        estado = r.get("estado")
        mi_cruza = (mi_sp_fin is not None and mi_sp_fin >= 0.40 and estado != "CHOQUE" and (mi_holg is None or mi_holg > 0.0))
        teb = "Teb" in ctrl_log or "Teb" in ctrl_vivo
        filas.append(dict(celda=celda, ctrl=("teb" if teb else "dwb" if "dwb" in (ctrl_log+ctrl_vivo).lower() else "?"),
                          ctrl_log=ctrl_log, ctrl_vivo=ctrl_vivo, vivos=vivos, mapa=r.get("mapa"), mundo=r.get("mundo"),
                          infl=r.get("inflacion"), pad=r.get("padding"), modo=r.get("modo"), ruido=r.get("ruido"),
                          inicio=r.get("inicio"), estado=estado, plan=r.get("plan"), mi_sp_fin=mi_sp_fin, mi_sp_max=mi_sp_max,
                          su_sp_fin=r.get("sp_fin"), su_sp_max=r.get("sp_max"), mi_holg=mi_holg, su_cruza=r.get("cruza"),
                          mi_cruza=mi_cruza, recup=r.get("recuperaciones"), t=r.get("t_s"), err=r.get("err_amcl_max"),
                          objetivo=r.get("objetivo"), fin=fin, ini=r.get("ini_verdad")))
json.dump(filas, open(os.path.join(os.path.dirname(D), "..", "mi_recuento_banco_filas.json"), "w"), ensure_ascii=False, indent=0)
print("intentos totales:", len(filas))
c = collections.Counter(x["ctrl"] for x in filas); print("por controlador (del log de controller_server y del parámetro vivo):", dict(c))
for ctrl in ("teb", "dwb", "?"):
    s = [x for x in filas if x["ctrl"] == ctrl]
    if not s: continue
    print(f"\n== {ctrl}: n={len(s)} · cruza (mi criterio) {sum(x['mi_cruza'] for x in s)} · cruza (su campo) {sum(bool(x['su_cruza']) for x in s)} · estados {dict(collections.Counter(x['estado'] for x in s))}")
    print("   discrepancias mi_cruza vs su_cruza:", sum(1 for x in s if bool(x["su_cruza"]) != x["mi_cruza"]))
    print("   max |mi_sp_fin - su_sp_fin|:", max(abs(x["mi_sp_fin"] - x["su_sp_fin"]) for x in s if x["su_sp_fin"] is not None))
    print("   sp_max máximo de la traza:", max(x["mi_sp_max"] for x in s), " · nº con sp_max >= 0 (centro pasa el plano):", sum(1 for x in s if x["mi_sp_max"] >= 0))
teb = [x for x in filas if x["ctrl"] == "teb"]
def cuenta(sel, nombre):
    print(f"{nombre}: n={len(sel)} plan_ok={sum(1 for x in sel if x['plan']=='SUCCEEDED')} cruza={sum(x['mi_cruza'] for x in sel)} estados={dict(collections.Counter(x['estado'] for x in sel))}")
print("\n-- TEB, desgloses")
cuenta([x for x in teb if x["mapa"] == "robot"], "mapa robot (todas las inflaciones)")
for i in (1.5, 1.0, 0.6, 0.55):
    cuenta([x for x in teb if x["mapa"] == "robot" and x["infl"] == i and x["modo"] == "amcl" and x["ruido"] == "real"], f"mapa robot · AMCL · láser real · infl {i}")
cuenta([x for x in teb if x["mapa"] == "vano"], "mapa corregido (vano), todo")
cuenta([x for x in teb if x["mapa"] == "vano" and x["pad"] == 0.02 and "obst" not in x["celda"]], "mapa corregido, padding 0,02, TEB tal cual")
cuenta([x for x in teb if x["pad"] == 0.02 and "obst" not in x["celda"]], "TEB tal cual, padding 0,02, cualquier mapa (incluye huecos ensanchados)")
cuenta([x for x in teb if x["pad"] == 0.02 and "obst" not in x["celda"] and x["mapa"] in ("robot", "vano")], "TEB tal cual, padding 0,02, mapa robot o corregido")
cuenta([x for x in teb if x["modo"] == "verdad" and str(x["ruido"]).startswith("--ruido 0.0")], "pose perfecta y sin ruido")
cuenta([x for x in teb if x["mapa"] not in ("robot", "vano")], "huecos ensanchados")
print("\n-- TEB: recuperaciones y tiempos")
import statistics as st
ab = [x for x in teb if x["estado"] == "ABORTED"]
print("ABORTED:", len(ab), "recup min/med/max", min(x["recup"] for x in ab), st.median(x["recup"] for x in ab), max(x["recup"] for x in ab), "· t_s min/med/max", min(x["t"] for x in ab), st.median(x["t"] for x in ab), max(x["t"] for x in ab))
print("sp_max mediana (ABORTED):", st.median(x["mi_sp_max"] for x in ab), "sp_fin mediana:", st.median(x["mi_sp_fin"] for x in ab))
print("err AMCL máx (modo amcl): mediana", st.median(x["err"] for x in teb if x["modo"] == "amcl" and x["err"] is not None), "máx", max(x["err"] for x in teb if x["modo"] == "amcl" and x["err"] is not None))
print("\n-- celdas y controlador declarado/log/vivo")
vistos = {}
for x in filas: vistos.setdefault(x["celda"], (x["ctrl_log"], x["ctrl_vivo"], x["vivos"], x["mapa"], x["mundo"]))
for k, v in vistos.items(): print("  ", k, v)
