#!/usr/bin/python3
"""BANCO DEL PARCHE EN EL GEMELO · juicio pasa / no pasa por comprobación, sobre lo recogido (PLAN_BANCO.md).
Escrito ANTES de la pasada; no mira nada más que los ficheros recogidos. No es una prueba estadística.
    /usr/bin/python3 -B -E banco_juzga.py CARPETA_RESULTADOS [SUFIJO]
«Quieto» = el criterio de humo_gemelo.py «quieto» (menos de 0,01 m y 1,0° entre lecturas), no un umbral del experimento.
«Lado» = signo de (x-cx)·cos(eje) + (y-cy)·sin(eje) con el centro y el eje de la PILA (g1_goto.py: -3.90, 1.25, 135°):
el punto A queda en el lado negativo; cruzar es acabar en el positivo."""
import json
import math
import os
import re
import sys

R = sys.argv[1]; SUF = sys.argv[2] if len(sys.argv) > 2 else ""
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(AQUI)))          # la carpeta de la tarea: g1_estado.py
CX, CY, EJE = -3.90, 1.25, 135.0
PREVIO = (CX - 0.85 * math.cos(math.radians(EJE)), CY - 0.85 * math.sin(math.radians(EJE)))   # punto previo de la pila
TGT = (-2.55, 0.636, 135.0); CORTA, LARGA = 20.0, 90.0
res = []


def J(n):
    try:
        return json.load(open(os.path.join(R, n)))
    except Exception:
        return None


def T(n):
    try:
        return open(os.path.join(R, n), encoding="utf-8", errors="replace").read()
    except Exception:
        return ""


def lado(x, y):
    return (x - CX) * math.cos(math.radians(EJE)) + (y - CY) * math.sin(math.radians(EJE))


def lee(et, cual):
    """→ (x, y, yaw) de la última lectura, recorrido_m, giro_deg del bloque; None si no se lee."""
    t = T("%s.%s.txt" % (et, cual))
    L = re.findall(r"x ([-+0-9.]+)\s+y ([-+0-9.]+)\s+z [-+0-9.]+\s+yaw\s+([-+0-9.]+)", t)
    m = re.search(r"recorrido entre la primera y la última lectura: ([0-9.]+) m, ([0-9.]+)", t)
    if not L or not m:
        return None
    return tuple(float(v) for v in L[-1]), float(m.group(1)), float(m.group(2))


def quieto(et):
    a, b = lee(et, "despues"), lee(et, "despues2")
    if not a or not b:
        return False, "sin lecturas"
    d = math.hypot(b[0][0] - a[0][0], b[0][1] - a[0][1])
    ok = a[1] < 0.01 and a[2] < 1.0 and b[1] < 0.01 and b[2] < 1.0 and d < 0.01
    return ok, "recorrido %.4f/%.4f m, entre bloques (5 s) %.4f m" % (a[1], b[1], d)


def cierre(et):
    """→ (rc, procesos de la pila vivos tras el caso), de la línea «fin ETIQUETA …» de PASADA.txt."""
    m = re.search(r"fin %s rc=(\d+) · .*vivos tras el caso: (\d+)" % re.escape(et), T("PASADA.txt"))
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def rc(et):
    return cierre(et)[0]


def reg(et):
    return J("registros/%s.json" % et)


def kinds(r, pref="door"):
    return [e.get("kind") for e in (r or {}).get("events", []) if str(e.get("kind", "")).startswith(pref)]


def decisiones(r):
    out = []
    for e in (r or {}).get("events", []):
        if e.get("kind") == "door_decision":
            d = e.get("data") if isinstance(e.get("data"), dict) else e
            out.append((d.get("accion"), d.get("origen"), d.get("id")))
    return out


def canal(et, n):
    return J("canal/%s/%s" % (et, n))


def pon(nombre, ok, evidencia):
    res.append((nombre, bool(ok), evidencia)); print("%-8s %s · %s" % ("PASA" if ok else "NO PASA", nombre, evidencia))


def acaba_sin_cruzar(et, origen, motivo_empieza=None):
    ac, r, fin = canal(et, "acuse.json") or {}, reg(et), lee(et, "despues")
    ok = (ac.get("accion") == "abort" and ac.get("origen") == origen and (r or {}).get("result") == "aborted_door_decision"
          and not any(d[0] == "cross" for d in decisiones(r)) and fin is not None and lado(*fin[0][:2]) < 0
          and (motivo_empieza is None or str(ac.get("motivo", "")).startswith(motivo_empieza)))
    return ok, "acuse %s/%s espera_s %s · registro %s · lado final %s" % (
        ac.get("accion"), ac.get("origen"), ac.get("espera_s"), (r or {}).get("result"), ("%.2f" % lado(*fin[0][:2])) if fin else None)


E = lambda b: "BANCO_%s%s" % (b, SUF)
# a · sin variables nuevas hace lo de d880bab
r0, r1 = reg(E("a0_REF")), reg(E("a1_SIN"))
e0 = sorted(l for l in T(E("a0_REF") + ".env").splitlines() if not l.startswith("G1_ARM="))
e1 = sorted(l for l in T(E("a1_SIN") + ".env").splitlines() if not l.startswith("G1_ARM="))
ok = (r0 is not None and r1 is not None and r0.get("result") == r1.get("result") == "reached" and kinds(r0) == kinds(r1) and e0 == e1 and e0
      and not os.path.isdir(os.path.join(R, "canal", E("a1_SIN"))) and not decisiones(r1) and "DECISION DE PUERTA" not in T(E("a1_SIN") + ".out"))
pon("a  sin variables nuevas = d880bab", ok, "resultado %s / %s · fases de puerta iguales: %s (%d) · entorno igual salvo G1_ARM: %s · duración %s / %s s (se informa, no se juzga)" % (
    (r0 or {}).get("result"), (r1 or {}).get("result"), kinds(r0) == kinds(r1), len(kinds(r0)), e0 == e1, (r0 or {}).get("duration_s"), (r1 or {}).get("duration_s")))
# b, c · se niega a arrancar
for letra, et, frase in (("b  se niega sin la rutina de puerta", E("b_SINRUTINA"), "exige la rutina de puerta"),
                         ("c  se niega con cintas + objetivo", E("c_CINTAS"), "cintas no se ejecuta")):
    a, d = lee(et, "antes"), lee(et, "despues")
    mov = math.hypot(d[0][0] - a[0][0], d[0][1] - a[0][1]) if a and d else None
    ok = rc(et) not in (None, 0) and frase in T(et + ".out") and reg(et) is None and mov is not None and mov < 0.01 and not canal(et, "estado.json")
    pon(letra, ok, "rc %s · mensaje «%s»: %s · sin registro: %s · el robot se movió %s m" % (rc(et), frase, frase in T(et + ".out"), reg(et) is None, None if mov is None else round(mov, 4)))
# d · tiempo
ok, ev = acaba_sin_cruzar(E("d_TIEMPO"), "tiempo")
ac = canal(E("d_TIEMPO"), "acuse.json") or {}
pon("d  espera corta: aborta por tiempo", ok and isinstance(ac.get("espera_s"), (int, float)) and ac["espera_s"] > CORTA, ev)
# e · cross
et = E("e_CROSS"); ac, r, fin, est = canal(et, "acuse.json") or {}, reg(et), lee(et, "despues"), canal(et, "estado.json") or {}
ok = (ac.get("accion") == "cross" and ac.get("origen") == "fichero" and ac.get("id") == est.get("id") and ("cross", "fichero", est.get("id")) in decisiones(r)
      and (r or {}).get("result") == "reached" and fin is not None and lado(*fin[0][:2]) > 0)
pon("e  «cross» con id bueno: cruza", ok, "acuse %s/%s · registro %s · lado final %s" % (ac.get("accion"), ac.get("origen"), (r or {}).get("result"), ("%.2f" % lado(*fin[0][:2])) if fin else None))
# f, g · id de otra parada / sin id: no cruza
et = E("fg_IDS"); act = T(et + ".actor.txt")
tr = re.split(r"--- [0-9:]+ ", act)
def tras(orden):          # el «mira» que sigue a esa orden: ¿había ya acuse?, ¿cuánto llevaba esperando?
    for i, b in enumerate(tr):
        if b.startswith(orden + "\n") and i + 1 < len(tr):
            n = tr[i + 1]; m = re.search(r"'espera_s': ([0-9.]+)", n)
            return ("acuse.json : {'_no_se_lee'" in n), (float(m.group(1)) if m else None)
    return None, None
fo, fe = tras("cross_otra_id"); go, ge = tras("cross_sin_id")
okfin, ev = acaba_sin_cruzar(et, "fichero", "accion no reconocida")
pon("f  «cross» con id de OTRA parada: no cruza", fo is True and fe is not None and okfin, "6 s después sigue esperando (sin acuse: %s, espera_s %s) · %s" % (fo, fe, ev))
pon("g  «cross» SIN id: no cruza", go is True and ge is not None and fe is not None and ge > fe and okfin, "6 s después sigue esperando (sin acuse: %s, espera_s %s) · %s" % (go, ge, ev))
# h · abort
ok, ev = acaba_sin_cruzar(E("h_ABORT"), "fichero")
pon("h  «abort»: no cruza", ok, ev)
# i · objetivo alcanzable
et = E("i_OBJETIVO"); est, ac, r, fin = canal(et, "estado.json") or {}, canal(et, "acuse.json") or {}, reg(et), lee(et, "despues")
p = est.get("pose") or {}
dt = math.hypot(p.get("x", 9e9) - TGT[0], p.get("y", 9e9) - TGT[1]); dp = math.hypot(p.get("x", 9e9) - PREVIO[0], p.get("y", 9e9) - PREVIO[1])
ok1 = est.get("objetivo") == list(TGT) and dt < dp
ok2 = ac.get("accion") == "cross" and (r or {}).get("result") == "reached" and fin is not None and lado(*fin[0][:2]) > 0
pon("i  objetivo alcanzable: va y vuelve a esperar (y con «cross» cruza)", ok1 and ok2,
    "estado.objetivo %s · parada a %.2f m del objetivo y a %.2f m del punto previo de la pila · después: acuse %s, registro %s" % (est.get("objetivo"), dt, dp, ac.get("accion"), (r or {}).get("result")))
# j · señales durante la espera
for letra, et in (("j1 SIGHUP durante la espera: para y deja acuse", E("j1_HUP")), ("j2 SIGTERM durante la espera: para y deja acuse", E("j2_TERM"))):
    ac, r, fin = canal(et, "acuse.json") or {}, reg(et), lee(et, "despues"); q, qe = quieto(et)
    ok = (ac.get("accion") == "abort" and ac.get("origen") == "interrumpida" and r is not None and not any(d[0] == "cross" for d in decisiones(r))
          and q and fin is not None and lado(*fin[0][:2]) < 0 and cierre(et)[1] == 0)
    pon(letra, ok, "acuse %s/%s · registro %s · %s · rc %s" % (ac.get("accion"), ac.get("origen"), (r or {}).get("result"), qe, rc(et)))
# k · SIGTERM durante el cruce
et = E("k_TERMCRUCE"); ac, r = canal(et, "acuse.json") or {}, reg(et); q, qe = quieto(et)
act = T(et + ".actor.txt"); bl = re.split(r"--- [0-9:]+ ", act)
def bloque(titulo):
    for b in bl:
        if b.startswith(titulo):
            m = re.search(r"recorrido entre la primera y la última lectura: ([0-9.]+) m", b)
            v = re.findall(r"vx ([-+0-9.]+) vy ([-+0-9.]+) wz ([-+0-9.]+)", b)
            return (float(m.group(1)) if m else None), (max(max(abs(float(x)) for x in t) for t in v) if v else None)
    return None, None
antes_m, antes_v = bloque("justo antes de la señal"); tras_m, tras_v = bloque("3 s después")
ok = (ac.get("accion") == "cross" and r is not None and (r or {}).get("result") != "reached" and q and tras_m is not None and tras_m < 0.01
      and cierre(et)[1] == 0)
pon("k  SIGTERM durante el cruce: se queda quieto", ok, "antes de la señal: se movía %s m en 0,5 s (|v| máx %s) · 3 s después: %s m en 2 s (|v| máx %s) · %s · registro %s · rc %s" % (
    antes_m, antes_v, tras_m, tras_v, qe, (r or {}).get("result"), rc(et)))
# l · freno del plano
et = E("l_PLANO"); ac, r = canal(et, "acuse.json") or {}, reg(et); q, qe = quieto(et)
otros = [(canal(E(x), "acuse.json") or {}).get("origen") for x in ("d_TIEMPO", "fg_IDS", "h_ABORT", "j1_HUP", "j2_TERM")]
ok = ac.get("accion") == "abort" and ac.get("origen") == "plano" and (r or {}).get("result") == "aborted_door_decision" and q and "plano" not in otros
pon("l  freno del plano: sin decisión, al cambiar de lado corta", ok, "acuse %s/%s · registro %s · %s · origen «plano» en los casos que no cambian de lado: %s" % (
    ac.get("accion"), ac.get("origen"), (r or {}).get("result"), qe, "plano" in otros))
# m · latido y max_s
ev = []; ok = True
for et, esp in ((E("d_TIEMPO"), CORTA), (E("e_CROSS"), LARGA), (E("fg_IDS"), LARGA)):
    est, lat = canal(et, "estado.json") or {}, canal(et, "latido.json") or {}
    b = (est.get("id") and lat.get("id") == est.get("id") and est.get("max_s") == esp and lat.get("max_s") == esp
         and isinstance(lat.get("espera_s"), (int, float)) and 0 <= lat["espera_s"] <= esp + 1.5)
    ok = ok and bool(b); ev.append("%s: max_s %s/%s, última espera_s %s" % (et[6:], est.get("max_s"), lat.get("max_s"), lat.get("espera_s")))
ok = ok and fe is not None and ge is not None and ge > fe
pon("m  latido y max_s en los ficheros", ok, " · ".join(ev) + " · espera_s crece entre dos miradas: %s → %s" % (fe, ge))
# n · el lector del Mac acepta el estado que escribe el gemelo
import g1_estado as GE
ev = []; ok = True; n = 0
for b in ("d_TIEMPO", "e_CROSS", "fg_IDS", "h_ABORT", "i_OBJETIVO", "j1_HUP", "j2_TERM", "k_TERMCRUCE", "l_PLANO"):
    et = E(b); ruta = os.path.join(R, "canal", et, "estado.json")
    try:
        d = GE.lee_estado_json(ruta, et, TGT if b == "i_OBJETIVO" else None); n += 1
    except Exception as e:                      # noqa: BLE001
        ok = False; ev.append("%s: %s %s" % (b, type(e).__name__, str(e)[:60]))
pon("n  g1_estado.lee_estado_json acepta el estado del gemelo", ok and n == 9, "%d de 9 estados leídos%s" % (n, (" · " + " · ".join(ev)) if ev else ""))
print("\n%d de %d comprobaciones pasan" % (sum(1 for r_ in res if r_[1]), len(res)))
json.dump([dict(comprobacion=a, pasa=b, evidencia=c) for a, b, c in res], open(os.path.join(R, "JUICIO%s.json" % SUF), "w"), ensure_ascii=False, indent=1)
