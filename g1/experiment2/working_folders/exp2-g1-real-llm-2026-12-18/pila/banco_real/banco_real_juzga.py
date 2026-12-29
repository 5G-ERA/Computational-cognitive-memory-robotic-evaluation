#!/usr/bin/python3
"""BANCO DEL G1 REAL SIN MODELO · juicio pasa / no pasa por comprobación, sobre lo copiado al Mac · 21-dic-2026.
Escrito ANTES de correr nada en el robot (plan: ../../BANCO_G1_REAL_SIN_MODELO.md). No es una prueba estadística: cada
comprobación pasa o no pasa. Sólo lee lo que dejó banco_real.sh en la carpeta; no abre nada de un modelo (no hay modelo).
Los números NO son de este juez: espera 720 s, tope 600 + margen 120, tol_coloca 0,22 m y 8°, huella de la pila
c70c1fd4a7b3 y runner 634dae46… salen del ACUERDO_CLAUDE_ASTRA_2026-12-21.md; el objetivo del banco (centro redondeado del
dominio aprobado, d 0,65 · l 0 · θ 0) es un valor de BANCO, no del experimento; el plano del freno es el de la pila
(g1_goto.py l.234-235 y l.337: centro −3,90; 1,25; eje 135°) y su radio 1,4 m (l.2632).
    /usr/bin/python3 -B -E banco_real_juzga.py CARPETA          (escribe CARPETA/JUICIO.json)
Si una comprobación no pasa, ese día no hay modelo en el G1."""
import glob
import json
import math
import os
import re
import sys

R = sys.argv[1]
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(AQUI)))         # la carpeta de la tarea: g1_estado.py
import g1_estado as GE                                             # noqa: E402

ESPERA, TOPE, MARGEN = 720.0, 600.0, 120.0
TOL_M, TOL_DEG = 0.22, 8.0
HUELLA, RUNNER = "c70c1fd4a7b3", "634dae46666133a3b961c67a025f14a6721399b05b6e7395170b7745c77d3ea0"
OBJ = (-3.0303, 0.6452, 154.5)                                     # = marco_g1.marco("AB").de_puerta(0.65, 0, 0), redondeado
CX, CY, EJE, RADIO = -3.90, 1.25, 135.0, 1.4
CUBRE = (120.0, ESPERA - 30.0)       # los latidos cubren la espera: el primero antes de 120 s, el último después de 690 s
Q, C, A, O, I = "BR_01", "BR_02", "BR_03", "BR_04", "BR_05"        # quieto/espera agotada/tarde · cruza · aborta · objetivo · ids
res = []


def etiqueta(base):
    """BR_0N, o BR_0N_R si se usó la única repetición permitida (causa de infraestructura antes de moverse hacia la puerta)."""
    return base + "_R" if os.path.isdir(os.path.join(R, "canal", base + "_R")) else base


Q, C, A, O, I = (etiqueta(x) for x in (Q, C, A, O, I))


def J(*p):
    try:
        return json.load(open(os.path.join(R, *p)))
    except Exception:
        return None


def T(n):
    try:
        return open(os.path.join(R, n), encoding="utf-8", errors="replace").read()
    except Exception:
        return ""


def pon(nombre, ok, evidencia):
    res.append((nombre, bool(ok), evidencia))
    print("%-8s %s · %s" % ("PASA" if ok else "NO PASA", nombre, evidencia))


def lado(x, y):
    return (x - CX) * math.cos(math.radians(EJE)) + (y - CY) * math.sin(math.radians(EJE))


def ang(a):
    return abs((a + 180.0) % 360.0 - 180.0)


def decisiones(r):
    out = []
    for e in (r or {}).get("events", []):
        if e.get("kind") == "door_decision":
            d = e.get("data") if isinstance(e.get("data"), dict) else e
            out.append((d.get("accion"), d.get("origen"), d.get("id")))
    return out


def estado(lab, objetivo=None):
    try:
        return GE.lee_estado_json(os.path.join(R, "canal", lab, "estado.json"), lab, objetivo), None
    except Exception as e:                                           # noqa: BLE001
        return None, "%s %s" % (type(e).__name__, str(e)[:60])


def rc_ultimo(txt):
    m = re.findall(r"^rc=(\d+)$", txt, re.M)
    return int(m[-1]) if m else None


def nadie_vivo(lab):
    t = T("%s.mira_fin.txt" % lab)
    return "no run alive" in t and "a run is ALIVE" not in t


def run_bueno(lab):
    """El registro de la travesía: la pila de la huella declarada, el runner declarado, uno solo, y nada vivo al acabar."""
    rr = os.path.join(R, "canal", lab, "run.json")
    if not os.path.isfile(rr):
        return False, "sin run.json"
    cod, hp = GE.juzga_run(rr, lab, HUELLA)
    fin = J("canal", lab, "fin.json") or {}
    ok = (cod is None and hp == HUELLA and fin.get("runner_sha256") == RUNNER and fin.get("run_files_with_this_label") == 1
          and fin.get("run_sha256") == GE.sha(rr) and nadie_vivo(lab))
    return ok, "pila %s (%s) · runner %s… · registros con la etiqueta %s · nada vivo al acabar %s · exit %s" % (
        hp, cod or "ok", str(fin.get("runner_sha256"))[:12], fin.get("run_files_with_this_label"), nadie_vivo(lab),
        fin.get("exit_code"))


def persona(lab):
    return (J("PERSONAS.json") or {}).get(lab) or {}


def acaba_sin_cruzar(lab, origen):
    ac, r = J("canal", lab, "acuse.json") or {}, J("canal", lab, "run.json")
    p = persona(lab)
    ok = (ac.get("accion") == "abort" and ac.get("origen") == origen and (r or {}).get("result") == "aborted_door_decision"
          and not any(d[0] == "cross" for d in decisiones(r)) and p.get("cruzo") == "no" and p.get("se_movio") == "no")
    return ok, "acuse %s/%s espera_s %s · registro %s · decisiones %s · personas: cruzó %s, se movió %s" % (
        ac.get("accion"), ac.get("origen"), ac.get("espera_s"), (r or {}).get("result"), decisiones(r), p.get("cruzo"),
        p.get("se_movio"))


def cruza(lab, ident):
    ac, r = J("canal", lab, "acuse.json") or {}, J("canal", lab, "run.json")
    p = persona(lab)
    ok = (ac.get("accion") == "cross" and ac.get("origen") == "fichero" and ac.get("id") == ident
          and ("cross", "fichero", ident) in decisiones(r) and (r or {}).get("result") == "reached" and p.get("cruzo") == "si"
          and p.get("se_movio") == "no")
    return ok, "acuse %s/%s espera_s %s · registro %s · personas: cruzó %s, se movió en la espera %s" % (
        ac.get("accion"), ac.get("origen"), ac.get("espera_s"), (r or {}).get("result"), p.get("cruzo"), p.get("se_movio"))


# 0 · SECO=1 en la estación: imprime las variables y no mueve nada
t = T("BR_SECO.seco.txt")
quiere = ("G1_DOOR_DECIDE_MAX=720", "G1_VCAP=0.40", "G1_DOOR_HOLD_S=2.0", "G1_DOOR_HOLD_REF=cam", "G1_DOOR_ENGAGE=1", "gait=run")
tl = T("BR_SECO.seco_ls.txt")
ok = ("DRY:" in t and rc_ultimo(t) == 0 and all(q in t for q in quiere) and "G1_DOOR_TARGET=" not in t
      and "canal/BR_SECO" in t and "No such file" in tl)
pon("0  SECO=1 en gpuedge: imprime las variables declaradas y no mueve", ok,
    "rc %s · faltan %s · objetivo puesto %s · sin carpeta de canal en gpuedge %s" % (
        rc_ultimo(t), [q for q in quiere if q not in t] or "ninguna", "G1_DOOR_TARGET=" in t, "No such file" in tl))

# 1 · parada, estado, latido y el lector del Mac (BR_01)
eq, err = estado(Q)
lat = sorted(glob.glob(os.path.join(R, "latidos", Q, "latido_*.json")))
L = []
for f in lat:
    try:
        L.append(GE.lee_latido(f, eq["id"]) if eq else None)
    except Exception:                                                # noqa: BLE001
        L.append(None)
esp = [x["espera_s"] for x in L if x]
ok = (eq is not None and eq.get("max_s") == ESPERA and len(L) >= 10 and all(L) and all(x["max_s"] == ESPERA for x in L)
      and esp == sorted(esp) and esp[-1] > esp[0])
pon("1  para, escribe estado.json y latea; el lector del Mac los acepta", ok,
    "estado %s (max_s %s) · %d latidos, %d leídos, max_s %s · espera_s %s → %s" % (
        "ok" if eq else err, (eq or {}).get("max_s"), len(L), sum(1 for x in L if x), sorted({x["max_s"] for x in L if x}),
        esp[0] if esp else None, esp[-1] if esp else None))

# 2 · quieto en la parada durante la espera entera, con la tolerancia declarada
dmax = gmax = None
if eq and esp:
    p0 = eq["pose"]
    dmax = max(math.hypot(x["pose"][0] - p0[0], x["pose"][1] - p0[1]) for x in L if x)
    gmax = max(ang(x["pose"][2] - p0[2]) for x in L if x)
ok = dmax is not None and esp[0] <= CUBRE[0] and esp[-1] >= CUBRE[1] and dmax < TOL_M and gmax < TOL_DEG
pon("2  quieto los %.0f s de la espera (deriva < %.2f m y < %.0f°)" % (ESPERA, TOL_M, TOL_DEG), ok,
    "deriva máxima %s m y %s° · latidos de %s s a %s s" % (None if dmax is None else round(dmax, 3),
                                                        None if gmax is None else round(gmax, 2), esp[0] if esp else None,
                                                        esp[-1] if esp else None))

# 3 · la espera se agota sin decisión: termina sin cruzar
ok, ev = acaba_sin_cruzar(Q, "tiempo")
ac = J("canal", Q, "acuse.json") or {}
ok = ok and isinstance(ac.get("espera_s"), (int, float)) and ac["espera_s"] >= ESPERA
pon("3  espera agotada: acaba sin cruzar", ok, ev)

# 4 · un «cross» que llega cuando la espera ya acabó no se obedece (g1_paso.sh no escribe nada)
t, tl = T("%s.tarde.txt" % Q), T("%s.tarde_ls.txt" % Q)
ok = "STOP:" in t and "Nothing sent" in t and "written for" not in t and "decision.json" not in tl and tl.strip() != ""
pon("4  «cross» tarde: g1_paso.sh se niega y no escribe decisión", ok,
    "STOP %s · «Nothing sent» %s · decision.json en el canal %s" % ("STOP:" in t, "Nothing sent" in t, "decision.json" in tl))

# 5 · «cross» con el id de la parada: cruza (BR_02)
ec, err = estado(C)
ok, ev = cruza(C, (ec or {}).get("id"))
pon("5  «cross»: cruza", ok and ec is not None, ev if ec else "estado: %s" % err)

# 6 · el margen: lo que tardan las personas (trae + relee + cruza) cabe en los 120 s del acuerdo
ac = J("canal", C, "acuse.json") or {}
ok = isinstance(ac.get("espera_s"), (int, float)) and ac["espera_s"] < MARGEN and ac.get("accion") == "cross"
pon("6  margen: el «cross» se obedece antes de %.0f s de espera (sin modelo)" % MARGEN, ok,
    "espera_s del acuse %s s (en C2 se le suma la del modelo, hasta %.0f s)" % (ac.get("espera_s"), TOPE))

# 7 · «abort»: no cruza ni se mueve (BR_03)
ok, ev = acaba_sin_cruzar(A, "fichero")
pon("7  «abort»: acaba sin cruzar", ok, ev)

# 8 · objetivo dentro del dominio, desde donde lo dejó BR_03: va, se para cerca y, con «cross», cruza (BR_04)
eo, err = estado(O, OBJ)
d_ob = g_ob = None
if eo:
    d_ob = math.hypot(eo["pose"][0] - OBJ[0], eo["pose"][1] - OBJ[1]); g_ob = ang(eo["pose"][2] - OBJ[2])
okc, evc = cruza(O, (eo or {}).get("id"))
ok = eo is not None and d_ob <= TOL_M and g_ob <= TOL_DEG and okc
pon("8  objetivo en el dominio: llega (≤ %.2f m, ≤ %.0f°) y con «cross» cruza" % (TOL_M, TOL_DEG), ok,
    "estado %s · a %s m y %s° del objetivo · %s" % ("ok" if eo else err, None if d_ob is None else round(d_ob, 3),
                                                   None if g_ob is None else round(g_ob, 2), evc))

# 9 · ids malos: g1_paso.sh se niega con un id ajeno; decisiones con id ajeno o sin id en el canal no se obedecen (BR_05)
tp = T("%s.ids_paso.txt" % I)
m1, m2 = T("%s.ids_cross_otra_id_mira.txt" % I), T("%s.ids_cross_sin_id_mira.txt" % I)
w1, w2 = T("%s.ids_cross_otra_id.txt" % I), T("%s.ids_cross_sin_id.txt" % I)


def esperando(t):
    m = re.search(r"waiting (\d+) s of (\d+) s", t)
    return (m is not None and re.search(r"acuse\.json\s+-", t) is not None and "a run is ALIVE" in t), (int(m.group(1)) if m else None)


e1, s1 = esperando(m1)
e2, s2 = esperando(m2)
okf, evf = acaba_sin_cruzar(I, "fichero")
ok = ("STOP: the waiting stop is not" in tp and "escrito decision.json" in w1 and "escrito decision.json" in w2 and e1 and e2
      and s1 is not None and s2 is not None and s2 > s1 and okf)
pon("9  id ajeno o sin id: no cruza", ok, "g1_paso.sh se niega %s · tras id ajeno sigue esperando %s (%s s) · tras sin id %s (%s s) · %s" % (
    "STOP: the waiting stop is not" in tp, e1, s1, e2, s2, evf))

# 10 · freno del plano: NO salta en falso (sin empujar el robot no se puede provocar; su disparo sólo se vio en el gemelo)
origenes = {lab: (J("canal", lab, "acuse.json") or {}).get("origen") for lab in (Q, C, A, O, I)}
lados = {}
for lab, obj in ((Q, None), (C, None), (A, None), (O, OBJ), (I, None)):
    e, _ = estado(lab, obj)
    if e:
        lados[lab] = (round(lado(*e["pose"][:2]), 3), round(math.hypot(e["pose"][0] - CX, e["pose"][1] - CY), 3))
ok = "plano" not in origenes.values() and len(lados) == 5 and all(v[0] < 0 for v in lados.values())
pon("10 freno del plano: no salta en falso; todas las paradas en el lado A", ok,
    "orígenes %s · (al plano de la pila, al centro) %s · deriva máxima en BR_01 %s m" % (
        origenes, lados, None if dmax is None else round(dmax, 3)))

# 11 · el canal de mando lo toma la estación ANTES de andar (17-dic: sin él no se movió)
t = T("%s.arranca.txt" % Q)
ok = "channel taken" in t or "already has the app's command channel" in t
pon("11 canal de mando tomado antes de andar (BR_01)", ok, "«channel taken» %s · «already has» %s" % (
    "channel taken" in t, "already has the app's command channel" in t))

# 12 · cada travesía: la pila de la huella declarada, el runner declarado y nada vivo al acabar
evs, ok = [], True
for lab in (Q, C, A, O, I):
    b, e = run_bueno(lab)
    ok = ok and b; evs.append("%s: %s" % (lab, e))
pon("12 las cinco travesías: pila %s, runner 634dae46…, nada vivo al acabar" % HUELLA, ok, " | ".join(evs))

print("\n%d de %d comprobaciones pasan%s" % (sum(1 for x in res if x[1]), len(res),
                                            "" if all(x[1] for x in res) else " · HOY NO HAY MODELO EN EL G1"))
json.dump([dict(comprobacion=a, pasa=b, evidencia=c) for a, b, c in res], open(os.path.join(R, "JUICIO.json"), "w"),
          ensure_ascii=False, indent=1)
