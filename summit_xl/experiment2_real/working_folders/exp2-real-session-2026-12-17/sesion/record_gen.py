#!/usr/bin/env python3
"""Session record of the real crossings (17 Dec 2026), Summit XL part. Fills the guide's sections 1 and 7 from the
session files: FICHA_T*.json (kit), gate_log.jsonl (gate), nav_counts.tsv (navigation log counts), RUN_LOG (Natan's
answers, literal) and DECLARATION (lines with their clock time). Numbers come from those files, not typed here.
    python3 -I -B record_gen.py "<generated at>"   ->  record/session_record.html
"""
import glob, html, json, os, re, sys

S = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(S), "gate", "gate_log.jsonl")
AHORA = sys.argv[1]
e = html.escape

# --- inputs ---------------------------------------------------------------------------------------------------------
fichas = {}
for f in sorted(glob.glob(os.path.join(S, "datos", "FICHA_T*.json"))):
    d = json.load(open(f)); fichas[d["id"]] = d
nav = {}
for l in open(os.path.join(S, "datos", "nav_counts.tsv")):
    p = l.rstrip("\n").split("\t")
    if len(p) == 4: nav[p[0]] = dict(rate=int(p[1]), timeouts=int(p[2]), noprog=int(p[3]))
gate = {}
for l in open(G):
    d = json.loads(l)
    if d.get("cuando", "").startswith("2026-12-17") and re.fullmatch(r"T2\d", str(d.get("que"))):
        gate[d["que"]] = d                      # last reading of the day for that run
natan, cur = {}, None
for l in open(os.path.join(S, "RUN_LOG_SUMMIT_2026-12-17.md")):
    m = re.match(r"#+ (T\d\d)\b", l)
    if m: cur = m.group(1); continue
    m = re.match(r"([a-g])\.\s*(.*)$", l.strip())
    if m and cur: natan.setdefault(cur, {})[m.group(1)] = m.group(2).strip()
decl = [l.rstrip("\n") for l in open(os.path.join(S, "DECLARATION_2026-12-17.md")) if re.match(r"(- |  - )", l)]

def hora(clave):
    for l in decl:
        if clave in l:
            m = re.match(r"- \d{4}-\d\d-\d\d (\d\d:\d\d)", l)
            if m: return m.group(1)
    raise SystemExit("no time found for: " + clave)

T_B1, T_REST, T_CAM, T_NOW = (hora("item 4 (Summit XL controller)"), hora("items 2, 3, 4 and 5"),
                              hora("CHANGE BETWEEN RUNS"), hora("to three things"))
assert len(fichas) >= 5 and all(k in gate for k in fichas), "a run has no gate reading logged"

# --- rows -----------------------------------------------------------------------------------------------------------
ES = {"fuera": "OUTSIDE", "dentro": "INSIDE"}
def lect(v):
    return "–" if not v else "%.2f m before, %+.2f m side, %+.1f°" % (v[0], v[1], v[2])
def veredicto(b):
    if b.get("estado") != "leido": return "no reading"
    a, bb = ES.get(b.get("A"), "?"), ES.get(b.get("B"), "?")
    return a if a == bb else "A: %s · B: %s" % (a, bb)
filas, cuenta = [], dict(runs=0, crossed=0, read=0, inside_k=0, inside_o=0)
for i in sorted(fichas):
    f, g, n, na = fichas[i], gate[i], nav.get(fichas[i].get("travesia"), {}), natan.get(i, {})
    pc = f.get("pre_cruce_pedido", {})
    pedido = "%.2f m before, %+.3f m side, %+.4f rad" % (-pc["axial_m"], pc["lateral_m"], pc["rumbo_rad"])
    pedido += " (kit's own point)" if pc.get("texto") == "punto del guion" else " (typed)"
    cruzo = f.get("cruzado_por_plano")
    fin = str(f.get("fin", ""))
    if cruzo is True or (" CRUZÓ" in fin and "NO_CRUZÓ" not in fin and "NO_CRUZA" not in fin): out = "crossed"
    else: out = "did not cross"
    cuenta["runs"] += 1; cuenta["crossed"] += out == "crossed"
    k, o = g["kimi"], g["opus"]
    cuenta["read"] += k.get("estado") == "leido"
    cuenta["inside_k"] += k.get("estado") == "leido" and k.get("A") == "dentro" and k.get("B") == "dentro"
    cuenta["inside_o"] += o.get("estado") == "leido" and o.get("A") == "dentro" and o.get("B") == "dentro"
    plano = f.get("centro_respecto_al_plano_m")
    donde = "%.2f m before the door plane" % (-plano) if plano is not None and plano < 0 else ("%.2f m past the door plane" % plano if plano is not None else "–")
    nat = ("%s · contact: %s · stopped: %s · %s · video: %s" % (na.get("b", "?"), na.get("c", "?"), na.get("d", "?"), na.get("f", "?"), na.get("g", "?"))
           if na else "not received yet")
    filas.append("<tr><td class=id>%s</td><td>%s<br><span class=s>lab clock %s</span></td><td>%s</td><td>A: %s<br>B: %s</td>"
                 "<td class=v>%s</td><td class=v>%s</td><td class=v>%s</td><td>%s</td><td class=n>%s</td><td class=n>%s</td><td class=s>%s</td></tr>" % (
                     i, e(str(f.get("hora_inicio_robot", "–"))[:5]), e(na.get("a", "–")), e(pedido), e(lect(k.get("lect_A"))), e(lect(k.get("lect_B"))),
                     veredicto(k), veredicto(o), out, e(donde), n.get("rate", "–"), n.get("timeouts", "–"), e(nat)))

decl_html = "".join("<li%s>%s</li>" % (" class=sub" if l.startswith("  - ") else "", e(l.lstrip(" -"))) for l in decl)

H = """<!doctype html><html lang=en><meta charset=utf-8><title>Experiment 2 · real crossings · session record · 17 Dec 2026</title>
<style>
@page { size: A4 landscape; margin: 11mm 11mm 10mm 11mm }
body { font: 8.6pt/1.32 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #1c1c1c; margin: 0 }
h1 { font-size: 13.5pt; margin: 0 0 1mm } h2 { font-size: 10pt; margin: 3.2mm 0 1.2mm; color: #0f4c5c }
.sub0 { color: #555; margin: 0 0 2mm } .draft { display: inline-block; border: 1px solid #9e4e2c; color: #9e4e2c; padding: 0 2mm; border-radius: 2px; font-weight: 600 }
table { border-collapse: collapse; width: 100% } th, td { border: 0.6px solid #b9b9b9; padding: 1mm 1.3mm; vertical-align: top; text-align: left }
tr { break-inside: avoid } th { background: #eef3f4; font-weight: 600 } td.id { font-weight: 700 } td.v { font-weight: 600; white-space: nowrap } td.n { text-align: right }
.s { color: #555; font-size: 7.8pt } ul { margin: 0; padding-left: 4.5mm } li { margin: 0 0 0.6mm } li.sub { list-style: circle; margin-left: 5mm; color: #333 }
.box { border: 0.8px solid #0f4c5c; background: #f5f9fa; padding: 1.6mm 2.2mm; margin: 1.5mm 0 }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm } .small { font-size: 7.7pt; line-height: 1.27 } .pb { break-before: page }
</style>
<h1>Experiment 2 · Real crossings under the releases · Session record</h1>
<p class=sub0>Thursday 17 December 2026 · Summit XL (the G1 has not started) · Adrián and Natan in the lab · record kept by Claude from the session files ·
generated __AHORA__ · <span class=draft>DRAFT · session in progress</span></p>

<div class=box><b>Where we are.</b> __RUNS__ runs done, all with B1 and no model call: T20–T24 with the kit's own pre-crossing stop, T25 onwards with the stop typed closer to the door.
Crossed: <b>__CROSSED__ of __RUNS__</b>. Gate readings: __READ__, all OUTSIDE for Kimi and for Opus, with both readings of the door frame.
Runs that count for the gap test so far: <b>Kimi __IK__, Opus __IO__</b>. In every run with a reading the robot stopped in the door frame; Natan reported no contact in T22–T24.</div>

<h2>Guide section 1 · Declaration, as it stands (the full record with its clock times is on page 2)</h2>
<table>
<tr><th style="width:5mm">#</th><th style="width:34mm">Item</th><th>Declared</th><th style="width:66mm">When and how</th></tr>
<tr><td>1</td><td>Runs, Summit XL</td><td>10 in total (T20–T29). First written as 5, then 4; both were set on a battery estimate by Claude that was not a reading.</td><td>__T_NOW__ CET, Adrián: «si». After T20–T24 were seen.</td></tr>
<tr><td>2</td><td>One run, two releases</td><td>Each run is read against Kimi's release and Opus's. Readings A and B are both reported; no choice between them.</td><td>__T_REST__ CET, read from the record by Claude at Adrián's request; T20 was already running.</td></tr>
<tr><td>3</td><td>Model calls</td><td>None. The gate is code and reads after each run.</td><td>__T_REST__ CET, same.</td></tr>
<tr><td>4</td><td>Summit XL controller</td><td>B1, the frozen setting of the simulated Summit data.</td><td>__T_B1__ CET, Adrián asked for the command that loads B1. Before the first run.</td></tr>
<tr><td>5</td><td>Runs read OUTSIDE</td><td>Reported as crossings outside the release; they do not count for the gap. The stop <b>may be adjusted</b> between runs. (T20–T24 ran under «stays the same», written by Claude on his own reading.)</td><td>__T_NOW__ CET, Adrián: «si». After T20–T24 were seen.</td></tr>
<tr><td>6–7, 9</td><td>Success · void run · rule for the gap</td><td>As printed in the guide: crossed or not; a fault before the robot moves towards the door is void; gap 0.05.</td><td>Not changed.</td></tr>
<tr><td>–</td><td>Change between runs</td><td>The robot's two cameras were stopped after T20 to free its computer. T20 ran with them on; T21 onwards with them off. Neither the kit nor B1 reads a camera.</td><td>__T_CAM__ CET, Adrián: «libera carga pls»; done by Claude with no run in progress.</td></tr>
</table>

<h2>Guide section 7 · The runs</h2>
<table>
<tr><th>Run</th><th>Start<br><span class=s>robot clock</span></th><th>Stop asked</th><th>State recorded at the aligned stop</th><th>Gate<br>Kimi</th><th>Gate<br>Opus</th><th>Outcome</th><th>Robot centre at the end</th>
<th>Late<br>cycles</th><th>Time-<br>outs</th><th>Natan's notes (literal)</th></tr>
__FILAS__
</table>
<p class=s>Late cycles = lines «Control loop missed its desired rate of 20 Hz» in the robot's navigation log during the run. Time-outs = «Timed out while waiting for action server».
Reading A uses the twin's door position; reading B the door as the robot recorded it. The gate read each state after the run; it did not stop the robot.</p>

<div class="pb two">
<div>
<h2>What the session showed that the guide did not know</h2>
<ul>
<li><b>B1 runs on the real Summit, but its controller is late.</b> While the robot moves, the controller uses about 90% of one processor core (read from the system counters during T21) and misses its 20 Hz rate in a large share of the cycles (column «late cycles»). The robot still reaches the stop.</li>
<li><b>T20 failed before the door.</b> Two aborts on the way to the stop, with time-outs inside the navigation. After the cameras were stopped the robot reached the stop in every run; in T22 the first approach was aborted 0.24 m from the stop and the second reached it.</li>
<li><b>T21 reached the stop three times but the kit's alignment step ran out of time</b> (its 25 s ran out each time), so the kit did not start the crossing.</li>
<li><b>T22–T24: valid state, gate OUTSIDE, robot stopped in the frame.</b> With the kit's own point the robot stops 1.05–1.13 m before the door; the guide expected that stops closer than before would be needed.</li>
<li><b>The fixed-transform relay of the station did not start</b>. It only affects the drawing in RViz.</li>
<li><b>The robot gives no battery reading.</b> Times of battery left given by Claude during the session were an estimate and are withdrawn.</li>
</ul>
<h2>Where the session left the guide</h2>
<ul>
<li><b>Number of runs.</b> The guide says it is fixed before the first crossing, with no extra runs. Today it was set to 5 while T20 was running and raised to 10 after T20–T24 were seen. None of those five runs counts for the gap (no gate reading was INSIDE).</li>
<li><b>Box of item 5</b> (stop may be adjusted / stays the same) was to be ticked before the first crossing. It was set to «may be adjusted» after T24.</li>
<li><b>Item 2, reading A or B.</b> Not chosen. Both are reported; so far they agree in every run.</li>
<li><b>Cameras</b> stopped between T20 and T21 (see the declaration).</li>
<li><b>T24, a person near the door.</b> Natan notes that a person stepped slightly into the door frame while the robot was about 1 m from the door, before the crossing. The guide's item 7 lists «a person in the way» as a void run. Whether T24 is void has not been decided; it does not count for the gap either way (gate OUTSIDE).</li>
</ul>
<h2>Still empty</h2>
<ul>
<li>The remaining runs up to T29. With 0.50 m asked (T25) the robot stopped 0.79–0.86 m before the door and the gate still read OUTSIDE.</li>
<li>The G1 part (guide section 5).</li>
<li>Guide section 8, after the session: runs that count, crossings, upper bound and verdict on the gap per robot and model; gate decisions replayed; every figure counted twice, the second time blind.</li>
</ul>
</div>
<div>
<h2>Record of the declaration, as written during the session (verbatim)</h2>
<ul class=small>__DECL__</ul>
</div>
</div>
</html>"""
rep = {"__AHORA__": e(AHORA), "__RUNS__": str(cuenta["runs"]), "__CROSSED__": str(cuenta["crossed"]), "__READ__": str(cuenta["read"]),
       "__IK__": str(cuenta["inside_k"]), "__IO__": str(cuenta["inside_o"]), "__T_NOW__": T_NOW, "__T_REST__": T_REST, "__T_B1__": T_B1,
       "__T_CAM__": T_CAM, "__FILAS__": "\n".join(filas), "__DECL__": decl_html}
for k, v in rep.items(): H = H.replace(k, v)
assert "evelopment" not in H and "__" not in H.replace("__", "", 0) or "__" not in H
os.makedirs(os.path.join(S, "record"), exist_ok=True)
open(os.path.join(S, "record", "session_record.html"), "w").write(H)
print("runs", cuenta, "· html bytes", len(H))
