#!/usr/bin/python3
"""Reparto del tiempo de cada parada del 23-dic, SIN abrir nada ciego: de lanzamiento_Tnn.json sólo la hora de lanzamiento
(claves cuyo nombre lleva 'hora', 'lanz', 'inicio' o '_s' y cuyo valor es una hora o un número de segundos de reloj);
de FICHA sólo en los bancos sin modelo; de registros y relevo, sólo la hora del fichero. GO y EN_A, de eventos_chat.txt."""
import json, os, re, sys, glob, time, datetime
W, O = sys.argv[1], sys.argv[2]
L = W + "/lote_gpuedge_20261223"
def hms(t): return time.strftime("%H:%M:%S", time.localtime(t))
ev = []
for l in open(O + "/eventos_chat.txt", encoding="utf-8", errors="replace"):
    m = re.match(r"EV\s+(\d+)\s+(\d\d):(\d\d)\s+(\S+)\s+(\S+)(?:\s+(T\d+))?", l)
    if m: ev.append((int(m.group(1)), int(m.group(2)) * 60 + int(m.group(3)), m.group(4), m.group(5), m.group(6)))
# día 3 = desde la última vez que la hora retrocede más de 120 min
ini = 0
for i in range(1, len(ev)):
    if ev[i][1] < ev[i - 1][1] - 120: ini = i
ev = ev[ini:]
def lanz(T):
    f = L + "/logs/lanzamiento_%s.json" % T
    if not os.path.exists(f): return None, None
    d = json.load(open(f, encoding="utf-8"))
    ks = sorted(d.keys())
    for k in ks:
        v = d[k]
        if isinstance(v, (int, float)) and 1.7e9 < v < 1.9e9: return v, k
    for k in ks:
        v = d[k]
        if isinstance(v, str) and re.match(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d", v):
            try:
                t = datetime.datetime.fromisoformat(v.replace("Z", "+00:00")[:25])
                if t.tzinfo is None: t = t.replace(tzinfo=datetime.timezone.utc)
                return t.timestamp(), k
            except Exception: pass
    return None, ",".join(ks)[:120]
print("T    GO(chat)  ENTER(lanz.)  registro→Mac  EN_A sig.(chat) | GO→ENTER  ENTER→registro  registro→EN_A   (min; chat con resolución de 1 min, hora CET)")
filas = []
for T in ["T%d" % n for n in range(52, 69)]:
    go = [e for e in ev if e[3] == "GO" and e[4] == T]
    tg = go[-1][1] if go else None
    lg = go[-1][0] if go else None
    tl, k = lanz(T)
    r = W + "/registros/%s/salidas/registro.jsonl" % T
    tr = os.path.getmtime(r) if os.path.exists(r) else None
    ea = [e for e in ev if e[3] == "EN_A" and lg is not None and e[0] > lg]
    te = ea[0][1] if ea else None
    def m(a, b): return "%5.1f" % ((b - a) / 60.0) if a is not None and b is not None else "    ?"
    tgs = tg * 60 if tg is not None else None
    # las horas del chat son GMT (máquina del laboratorio): +60 min para CET; las de fichero ya son locales (CET)
    base = time.mktime(time.strptime("2026-12-23 00:00:00", "%Y-%m-%d %H:%M:%S"))
    G = base + tgs + 3600 if tgs is not None else None
    E = base + te * 60 + 3600 if te is not None else None
    print("%-4s %-9s %-13s %-13s %-15s | %s      %s           %s" % (T, hms(G)[:5] if G else "?", hms(tl) if tl else "? (%s)" % k, hms(tr) if tr else "sin registro", hms(E)[:5] if E else "?", m(G, tl), m(tl, tr), m(tr, E)))
    filas.append((T, G, tl, tr, E))
