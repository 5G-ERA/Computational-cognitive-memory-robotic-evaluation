#!/usr/bin/env python3
"""Genera genera_resultados_v7.py a partir de la v6 (15-dic-2026): sección nueva 7 con la significación estadística que pide Renxi al ver la v6.
Las cifras se leen de significacion_v7/significacion.json y se exige que cada p aparezca, con cuatro decimales, en la salida del recálculo a ciegas."""
import io, os
D = os.path.dirname(os.path.abspath(__file__))
t = io.open(os.path.join(D, "genera_resultados_v6.py"), encoding="utf-8").read()
def cambia(a, b):
    global t
    assert t.count(a) == 1, a[:80]
    t = t.replace(a, b)
cambia("Versión 6, 15-dic-2026 (las tres versiones de Renxi, α 0,05).", "Versión 7, 15-dic-2026 (significación estadística).")
cambia("version 6 · follows Supplementary Note 4 of V12.77", "version 7 · follows Supplementary Note 4 of V12.77")
cambia("<p><b>New in version 6 · your three versions.</b>",
       "<p><b>New in version 7 · statistical significance.</b> Section 7 answers your question on version 6: the exact test for every test and twin-transfer row, against 0.80 and against 0.85, and C3 against C2 start by start. Against 0.80 all seven tests are significant; against 0.85, four of seven. C3 beats C2 on crossings significantly for Opus only. Counted twice, the second time blind.</p>\n<p><b>New in version 6 · your three versions.</b>")
cambia("""A(\"\"\"<div class='keep'><h2>7 · Where Note 4 (V12.77) and the records differ now</h2>""",
       '''SG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "significacion_v7", "significacion.json"), encoding="utf-8"))
_RV = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recalculo_v7", "salida_recalculo_v7.txt"), encoding="utf-8").read()
for _x in SG["pruebas"] + SG["paso_gemelo"] + SG["c3_frente_a_c2"]:
    for _k, _v in _x.items():
        if _k.startswith("p_"): assert ("%.4f" % _v) in _RV, (_x, _k)          # cada p está en la salida del recálculo a ciegas
def pv(p): return ("&lt; 0.0001" if p < 0.00005 else "%.4f" % p) + (" · significant" if p < 0.05 else " · <b>not significant</b>")
A("<div class='keep'><h2>7 · Statistical significance of these results</h2>")
A("<p class='note'>Exact one-sided binomial test at 0.05 of \\"the success rate is at or below the threshold\\". It says the same as the bound: significant means the bound is above the threshold. Your abort rule of this morning is used. Nothing rerun.</p>")
A("<table><thead><tr><th style='width:40%'>Test in simulation · C3</th><th>Successes</th><th>p against 0.80</th><th>p against 0.85</th></tr></thead><tbody>")
for x in SG["pruebas"]: A("<tr><th>%s</th><td>%d of %d</td><td>%s</td><td>%s</td></tr>" % (x["fila"], x["s"], x["n"], pv(x["p_080"]), pv(x["p_085"])))
A("</tbody></table>")
A("<table><thead><tr><th style='width:40%'>Twin transfer · α 0.05</th><th>From</th><th>p, reference 0.80</th><th>p, reference 0.85</th></tr></thead><tbody>")
for x in SG["paso_gemelo"]: A("<tr><th>%s</th><td>%d of %d</td><td>%s</td><td>%s</td></tr>" % (x["fila"].replace("→ physical G1 from · ", "Physical G1 · from the ").replace("Summit → physical Summit", "Physical Summit").replace("fresh test of 30", "fresh test"), x["s"], x["n"], pv(x["p_ref080"]), pv(x["p_ref085"])))
A("</tbody></table>")
A("<table><thead><tr><th style='width:40%'>C3 against C2 · crossed, start by start</th><th>C2 · C3</th><th>Only C3 · only C2</th><th>p, C3 crosses more</th></tr></thead><tbody>")
for x in SG["c3_frente_a_c2"]: A("<tr><th>%s</th><td>%d · %d of %d</td><td>%d · %d</td><td>%s</td></tr>" % (x["brazo"] + ("" if "fresh" in x["brazo"] else " · 24 starts"), x["C2"], x["C3"], x["salidas"], x["solo_C3"], x["solo_C2"], pv(x["p_unilateral_C3_mayor"])))
A("</tbody></table>")
_t80 = sum(x["p_080"] < 0.05 for x in SG["pruebas"]); _t85 = sum(x["p_085"] < 0.05 for x in SG["pruebas"]); _nt = len(SG["pruebas"])
_cerca = sorted(p for x in SG["pruebas"] + SG["paso_gemelo"] for k, p in x.items() if k.startswith("p_") and 0.025 <= p < 0.05)
_c3 = [x["brazo"] for x in SG["c3_frente_a_c2"] if x["p_unilateral_C3_mayor"] < 0.05]
assert (_t80, _t85, _nt) == (7, 4, 7) and _c3 == ["Opus"]
_g = {x["fila"]: x for x in SG["paso_gemelo"]}
assert [k for k, x in _g.items() if x["p_ref085"] < 0.05] == ["Summit → physical Summit · Kimi", "Summit → physical Summit · Opus"]
assert [k for k, x in _g.items() if x["p_ref080"] < 0.05] == ["Summit → physical Summit · Kimi", "Summit → physical Summit · Opus", "→ physical G1 from · 24 starts · Opus", "→ physical G1 from · fresh test of 30 · Kimi"]
A("""<ul>
<li><b>Tests.</b> Against 0.80 all Z1 are significant. Against 0.85, Z2 of Z1: not GPT on the Summit, nor Kimi and GPT on the 24 G1 starts.</li>
<li><b>Twin transfer.</b> The test is against the reference plus α. Physical Summit: Kimi and Opus are significant with either reference; GPT with neither. Physical G1: only with reference 0.80, and only Opus and Kimi's fresh test.</li>
<li><b>C3 against C2 on crossings.</b> Significant for Opus only. For Kimi, on the 24 starts the difference favours C3 but does not reach 0.05; on the fresh test there is none. For GPT there is none: its C2 crossed all 24. The paired test (exact McNemar) is our choice.</li>
<li><b>No correction for multiple comparisons.</b> Each row is tested alone at 0.05. Z3 of the p-values above lie between 0.025 and 0.05 (Z4); a correction could remove them.</li>
<li><b>Not tested here.</b> The 136 recorded events of the physical G1 are development data: a significance on them would not be a test.</li>
</ul></div>""".replace("Z1", str(_nt)).replace("Z2", str(_t85)).replace("Z3", str(len(_cerca))).replace("Z4", ", ".join("%.3f" % p for p in _cerca)))
A(\"\"\"<div class='keep'><h2>8 · Where Note 4 (V12.77) and the records differ now</h2>''')
cambia("<div class='keep'><h2>8 · What is open</h2>", "<div class='keep'><h2>9 · What is open</h2>")
cambia("what counts as sufficient testing for a pass with statistical significance.</li>", "what counts as sufficient testing for a pass with statistical significance; whether a correction for multiple comparisons applies (section 7).</li>")
cambia("Section 6 restates bounds and differences that were counted twice.", "Section 6 restates bounds and differences that were counted twice. Section 7 was computed twice, the second time blind and from the records.")
io.open(os.path.join(D, "genera_resultados_v7.py"), "w", encoding="utf-8").write(t)
print("escrito genera_resultados_v7.py")
