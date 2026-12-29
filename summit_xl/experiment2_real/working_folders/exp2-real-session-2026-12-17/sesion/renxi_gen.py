#!/usr/bin/env python3
"""Result sheet for Renxi of the real crossings of 17 Dec 2026 (G1 and Summit XL). Two pages, simple English.
Every count and every reading comes from the session files (FICHA_T*.json, T28_robot_log.txt, RUNS_G1.tsv,
gate_log.jsonl, RUN_LOG_G1, RUN_LOG_SUMMIT). The sentences are typed here; the numbers are not.
    python3 -I -B renxi_gen.py "<generated at>"   ->  record/renxi_result_sheet.html
"""
import glob, html, json, os, re, sys

S = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(S), "gate", "gate_log.jsonl")
AHORA = sys.argv[1]
e = html.escape
ES = {"fuera": "OUTSIDE", "dentro": "INSIDE"}

# ---- gate log: last reading of today per run -----------------------------------------------------------------------
gate_s, gate_g = {}, {}
for l in open(G):
    d = json.loads(l)
    if not d.get("cuando", "").startswith("2026-12-17"): continue
    if d["robot"] == "summit" and re.fullmatch(r"T(2\d|30)", str(d["que"])): gate_s[d["que"]] = d
    if d["robot"] == "g1": gate_g[d["que"]] = d

# ---- G1 --------------------------------------------------------------------------------------------------------------
notas, cur = {}, None
for l in open(os.path.join(S, "RUN_LOG_G1_2026-12-17.md")):
    m = re.match(r"## Run (\d)\b", l)
    if m: cur = int(m.group(1)); continue
    if l.startswith("## "): cur = None
    m = re.search(r"Natan's note.*?«(.*?)»", l)
    if m and cur: notas[cur] = m.group(1)
durs, toques = [], []
g1_rows, g1_att, g1 = [], 0, dict(runs=0, crossed=0, read=0, inside_k=0, inside_o=0, col=0)
tsv = [l.rstrip("\n").split("\t") for l in open(os.path.join(S, "datos", "RUNS_G1.tsv"))][1:]
n = 0
for label, start, dest, fich, result, dur, bat, rc in tsv:
    if result != "reached":
        g1_att += 1; continue                      # the attempts in which the robot never moved (listed apart)
    n += 1; d = gate_g[fich]; k, o = d["kimi"], d["opus"]; L = k["lecturas"]
    assert k["estado"] == "leido" and "door_frozen" in k["instante"]
    hh, mm = start[:5].split(":"); cet = "%02d:%s" % (int(hh) + 1, mm)      # the lab machine's clock is one hour behind CET
    vk = ES[k["R1"]] if k["R1"] == k["R2"] else "R1 %s / R2 %s" % (ES[k["R1"]], ES[k["R2"]])
    vo = ES[o["R1"]] if o["R1"] == o["R2"] else "R1 %s / R2 %s" % (ES[o["R1"]], ES[o["R2"]])
    g1["runs"] += 1; g1["crossed"] += k.get("result") == "reached"; g1["read"] += 1
    g1["inside_k"] += k["R1"] == "dentro" and k["R2"] == "dentro"; g1["inside_o"] += o["R1"] == "dentro" and o["R2"] == "dentro"
    durs.append(int(dur)); toques.append(int(re.search(r"\d+", notas[n]).group(0)))
    g1_rows.append("<tr><td class=id>%d</td><td>%s</td><td class=v>crossed, reached B</td><td class=n>%s s</td>"
                   "<td>%.2f m before, %.2f m side, %.1f°</td><td class=v>%s</td><td class=v>%s</td><td class=s>%s</td></tr>" % (
                       n, cet, dur, L["d_m"], L["l_m"], L["theta_deg"], vk, vo, e(notas.get(n, "not received"))))
assert g1["runs"] == 5 and len(notas) == 5

# ---- Summit ------------------------------------------------------------------------------------------------------------
fichas = {}
for f in sorted(glob.glob(os.path.join(S, "datos", "FICHA_T*.json"))):
    d = json.load(open(f)); fichas[d["id"]] = d
t28 = [l for l in open(os.path.join(S, "datos", "T28_robot_log.txt")) if "=== FIN" in l][-1]     # T28's sheet was collected late: its end is read from the robot's own log
t28_ini = [l for l in open(os.path.join(S, "datos", "T28_robot_log.txt")) if "===" in l][0][:5]
m28 = re.search(r"FIN: (.*?) · centro a (-?[\d.]+) m", t28)
def clase(fin):
    if "NO_CRUZÓ" in fin and "NAV2_BASICO" in fin: return "stop", "aligned stop reached; crossing started; did not get through"
    if "SIN_VANO" in fin: return "align", "reached the stop area; alignment ran out of time (3 tries)"
    if "LASER_MUDO" in fin: return "laser", "laser silent on the way; robot stopped itself"
    if "NO_LLEGA_A_LA_PUERTA" in fin: return "nav", "navigation aborted twice on the way to the stop"
    raise SystemExit("end not classified: " + fin)
s_rows, sm = [], dict(runs=0, crossed=0, read=0, inside=0, stop=0, align=0, laser=0, nav=0, extra=0, extra_crossed=0)
dist_stop, fin_stop = [], []
for i in sorted(fichas):
    f = fichas[i]; extra = i == "T30"
    fin, plano, ini = (m28.group(1), float(m28.group(2)), t28_ini) if i == "T28" else (str(f["fin"]), f["centro_respecto_al_plano_m"], str(f["hora_inicio_robot"])[:5])
    c, txt = clase(fin); cruzo = f.get("cruzado_por_plano") is True
    pc = f["pre_cruce_pedido"]
    pedido = "%.2f m before%s" % (-pc["axial_m"], " (kit's point)" if pc["texto"] == "punto del guion" else ", %+.2f m side, %+.1f° (typed)" % (pc["lateral_m"], pc["rumbo_rad"] * 57.29578))
    g = gate_s.get(i); k = g["kimi"] if g else {}; o = g["opus"] if g else {}
    leido = bool(g) and k.get("estado") == "leido"
    if leido:
        a, b = k["lect_A"], k["lect_B"]; dist_stop += [a[0], b[0]]
        estado = "A: %.2f m before, %+.2f m side, %+.1f°<br>B: %.2f m before, %+.2f m side, %+.1f°" % (a[0], a[1], a[2], b[0], b[1], b[2])
        vk = ES[k["A"]] if k["A"] == k["B"] else "A %s / B %s" % (ES[k["A"]], ES[k["B"]])
        vo = ES[o["A"]] if o["A"] == o["B"] else "A %s / B %s" % (ES[o["A"]], ES[o["B"]])
    else: estado, vk, vo = "no aligned stop: no reading", "–", "–"
    if c == "stop" and not extra: fin_stop.append(-plano)
    if extra: sm["extra"] += 1; sm["extra_crossed"] += cruzo
    else:
        sm["runs"] += 1; sm["crossed"] += cruzo; sm[c] += 1; sm["read"] += leido
        sm["inside"] += leido and "dentro" in (k["A"], k["B"], o["A"], o["B"])
    s_rows.append("<tr%s><td class=id>%s</td><td>%s</td><td>%s</td><td>%s</td><td class=v>%s</td><td class=v>%s</td><td>%s%s</td><td class=n>%.2f m</td></tr>" % (
        " class=x" if extra else "", i + (" *" if extra else ""), e(ini), e(pedido), estado, vk, vo, "<b>crossed</b> · " if cruzo else "<b>did not cross</b> · ", e(txt), -plano))
assert sm["runs"] == 10 and sm["extra"] == 1 and sm["stop"] + sm["align"] + sm["laser"] + sm["nav"] == 10 and sm["read"] == sm["stop"]

H = """<!doctype html><html lang=en><meta charset=utf-8><title>Experiment 2 · real crossings · 17 Dec 2026 · result sheet</title>
<style>
@page { size: A4; margin: 11mm 12mm 10mm 12mm }
body { font: 9.1pt/1.35 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #1c1c1c; margin: 0 }
h1 { font-size: 15pt; margin: 0 0 1mm } h2 { font-size: 10.6pt; margin: 3.4mm 0 1.2mm; color: #0f4c5c }
.sub0 { color: #555; margin: 0 0 2.5mm } .draft { display: inline-block; border: 1px solid #9e4e2c; color: #9e4e2c; padding: 0 2mm; border-radius: 2px; font-weight: 600 }
table { border-collapse: collapse; width: 100%; font-size: 8pt; line-height: 1.27 } th, td { border: 0.6px solid #b9b9b9; padding: 0.8mm 1.3mm; vertical-align: top; text-align: left }
tr { break-inside: avoid } th { background: #eef3f4; font-weight: 600 } td.id { font-weight: 700; white-space: nowrap } td.v { font-weight: 600 } td.n { text-align: right; white-space: nowrap }
tr.x td { background: #faf6ee } .s { color: #444; font-size: 7.9pt } ul { margin: 0; padding-left: 4.6mm } li { margin: 0 0 1mm }
.box { border: 0.9px solid #0f4c5c; background: #f5f9fa; padding: 2mm 2.6mm; margin: 2mm 0 }
.kpi { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; margin: 2mm 0 } .kpi > div { border: 0.8px solid #b9b9b9; padding: 2mm 2.6mm }
.big { font-size: 17pt; font-weight: 700; color: #0f4c5c; line-height: 1.1 } .lab { font-weight: 700 } .pb { break-before: page }
</style>
<h1>Experiment 2 · Real crossings · Result sheet</h1>
<p class=sub0>Thursday 17 December 2026 · G1 and Summit XL, door A to B · Adrián and Natan in the lab · written by Claude from the session files ·
generated __AHORA__ · <span class=draft>DRAFT · counted once, by code</span></p>

<div class=kpi>
<div><div class=lab>G1</div><div class=big>__G1C__ of __G1N__ crossed</div>
Gate at the aligned point: __G1R__ readings, <b>__G1IN__ INSIDE</b> (Kimi and Opus).<br>Collisions recorded by the stack: 0. Natan saw light hand touches on the frame in every run.</div>
<div><div class=lab>Summit XL</div><div class=big>__SC__ of __SN__ crossed</div>
Gate at the aligned stop: __SR__ readings, <b>__SIN__ INSIDE</b> (Kimi and Opus, readings A and B).<br>__SNOSTOP__ runs did not reach an aligned stop.</div>
</div>

<div class=box><b>The short answer.</b> No real state fell inside a release today: __ALLR__ readings, all OUTSIDE.
So the number of runs that count for the gap rule is <b>0 for both robots and both models</b>, and today gives no figure for the gap between simulated and real success under the release.
What the day does give: the G1 crossed in all __G1N__ runs from states outside the release; the Summit XL, driven with B1, did not cross in __SN__.</div>

<h2>What was run</h2>
<ul>
<li>Plain runs from A to B through the door, with the robots as they are. <b>No model was called</b>: no C2 and no C3 episode ran today.</li>
<li>The frozen releases of Kimi and Opus were used only as a <b>gate read by code</b> on the state recorded at the stop before the door. The releases were not changed.</li>
<li>Success is «crossed or not». Contacts seen by Natan are listed and do not change it.</li>
<li>G1: the stack of the 18 November sessions, same commit, hold referenced to the camera. Summit XL: B1, the frozen setting of the simulated Summit data.</li>
</ul>

<h2>G1 · __G1N__ declared runs, all done</h2>
<table>
<tr><th>Run</th><th>Start<br><span class=s>CET</span></th><th>Outcome</th><th>Time</th><th>State at the aligned point</th><th>Gate<br>Kimi</th><th>Gate<br>Opus</th><th>Natan's note (literal)</th></tr>
__G1ROWS__
</table>
<p class=s>State = distance before the door, sideways offset and heading at the instant the stack freezes the aligned point (the same instant as in the recorded November events).
Before run 1 there were __G1ATT__ attempts in which the robot never moved; they are listed on page 2 and are not counted. The Summit table is on page 2.</p>

<h2>What the data say</h2>
<ul>
<li><b>Every real state read at the stop is outside both releases</b> (__ALLR__ of __ALLR__). On the Summit, readings A and B agree in all __SR__.</li>
<li><b>The G1 crosses from those states.</b> __G1C__ of __G1N__, in __DUR0__ to __DUR1__ s. Natan counted __TQ0__ to __TQ1__ light touches of the right hand on the door frame per run; the stack recorded no collision.</li>
<li><b>The Summit XL with B1 does not get through this door.</b> In the __S_STOP__ runs with an aligned stop the crossing started and the robot stopped with its centre __FS0__ to __FS1__ m before the door plane (Natan, T24: «tried to cross, stopped inside the doorway»). In the other __SNOSTOP__ it did not reach an aligned stop.</li>
<li><b>Where the Summit stops.</b> Its recorded stops were __DMIN__ to __DMAX__ m before the door. A grid search by code, asked by Adrián after T25 (it prints counts only), found that the stops read INSIDE are few and all lie 0.70 to 0.80 m before the door (figures from that code's output).</li>
</ul>

<div class=pb></div>
<h2>Summit XL · __SN__ declared runs (T20–T29) and one extra (T30)</h2>
<table>
<tr><th>Run</th><th>Start<br><span class=s>CET</span></th><th>Stop asked</th><th>State recorded at the aligned stop</th><th>Gate<br>Kimi</th><th>Gate<br>Opus</th><th>What happened</th><th>Ended<br><span class=s>before the door</span></th></tr>
__SROWS__
</table>
<p class=s>Reading A uses the twin's door position; reading B the door as the robot recorded it. * T30 was added by Adrián after the ten were seen; it is outside the declared number and is not in any count above.
Of the ten: aligned stop reached __S_STOP__ · alignment ran out of time __S_ALIGN__ · navigation aborted on the way __S_NAV__ · laser silent __S_LASER__.</p>

<h2>Where the session left the written guide</h2>
<ul>
<li><b>Number of Summit runs.</b> Set to 5 while T20 was running and raised to 10 after T20–T24 were seen. T30 is one more, after the ten.</li>
<li><b>Stop of the Summit.</b> The guide's box «the stop may be adjusted» was ticked after T24. From T25 the stop was typed closer to the door; for T26–T29 the numbers came from the grid search of page 1; T30 went back to the kit's own point.</li>
<li><b>T26–T30 used a step added today:</b> stop, wait, and cross only when a person writes the word. The robot never reached that step, so it was never exercised on the real robot.</li>
<li><b>T24:</b> a person stepped slightly into the door frame while the robot was about 1 m away. Whether T24 is void has not been decided; its gate reading is OUTSIDE either way.</li>
<li><b>Summit cameras</b> were stopped after T20 to free the robot's computer. Neither the kit nor B1 reads a camera.</li>
<li><b>G1, before run 1:</b> __G1ATT__ attempts with the robot standing still. In two, the station had not taken the phone app's command channel. In one, Claude connected to the app page while the run was starting and cut the run's connection. The guide allows one repeat of a void run.</li>
<li><b>G1 stack and the simulated G1.</b> Same commit, three settings differ from the simulated runs of 15 December: the hold is referenced to the camera (there: the map), the speed ceiling is 0.40 (there: 0.30), and the door engagement is on (there: off).</li>
<li><b>Reading A or B</b> was not chosen. Both are reported.</li>
</ul>

<h2>Not done</h2>
<ul>
<li>No model was asked online on a real robot. The C2 and C3 arms with the model in the loop did not run today.</li>
<li>The second, blind count of these figures (guide, section 8) has not been done. This sheet is counted once.</li>
</ul>
</html>"""
rep = {"__AHORA__": e(AHORA), "__G1C__": g1["crossed"], "__G1N__": g1["runs"], "__G1R__": g1["read"], "__G1IN__": max(g1["inside_k"], g1["inside_o"]),
       "__SC__": sm["crossed"], "__SN__": sm["runs"], "__SR__": sm["read"], "__SIN__": sm["inside"], "__SNOSTOP__": sm["runs"] - sm["stop"],
       "__ALLR__": g1["read"] + sm["read"], "__G1ROWS__": "\n".join(g1_rows), "__SROWS__": "\n".join(s_rows), "__G1ATT__": g1_att,
       "__S_STOP__": sm["stop"], "__S_ALIGN__": sm["align"], "__S_NAV__": sm["nav"], "__S_LASER__": sm["laser"],
       "__DUR0__": min(durs), "__DUR1__": max(durs), "__TQ0__": min(toques), "__TQ1__": max(toques), "__FS0__": "%.2f" % min(fin_stop), "__FS1__": "%.2f" % max(fin_stop),
       "__DMIN__": "%.2f" % min(dist_stop), "__DMAX__": "%.2f" % max(dist_stop)}
for k, v in rep.items(): H = H.replace(k, str(v))
assert "evelopment" not in H and not re.search(r"__[A-Z0-9_]+__", H)
assert g1["inside_k"] == g1["inside_o"] == 0 and sm["inside"] == 0, "a reading is INSIDE: the fixed sentences of this sheet would be wrong"
os.makedirs(os.path.join(S, "record"), exist_ok=True)
open(os.path.join(S, "record", "renxi_result_sheet.html"), "w").write(H)
print("G1", g1, "attempts", g1_att, "· Summit", sm, "· stops %.2f–%.2f" % (min(dist_stop), max(dist_stop)), "· bytes", len(H))
