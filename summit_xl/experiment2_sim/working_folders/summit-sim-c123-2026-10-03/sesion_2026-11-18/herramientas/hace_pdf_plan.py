"""PDF del plan de la sesión del G1 del 18-nov-2026 (con la parada en el punto previo). /usr/bin/python3 + reportlab."""
import sys
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

AZUL = colors.HexColor("#1f3a5f")
GRIS = colors.HexColor("#f2f4f7")
LINEA = colors.HexColor("#c9d1dc")
AVISO = colors.HexColor("#fff6e0")

ss = getSampleStyleSheet()
T = ParagraphStyle("T", parent=ss["Title"], fontSize=19, leading=23, textColor=AZUL, alignment=TA_LEFT, spaceAfter=2)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=10, leading=13, textColor=colors.HexColor("#555555"), spaceAfter=8)
H = ParagraphStyle("H", parent=ss["Heading2"], fontSize=13, leading=16, textColor=AZUL, spaceBefore=10, spaceAfter=4)
P = ParagraphStyle("P", parent=ss["Normal"], fontSize=10, leading=14, spaceAfter=5)
B = ParagraphStyle("B", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)
Q = ParagraphStyle("Q", parent=P, leftIndent=10, rightIndent=10, textColor=colors.HexColor("#333333"), fontName="Helvetica-Oblique",
                   backColor=GRIS, borderPadding=(5, 6, 5, 6), spaceBefore=4, spaceAfter=9)
C = ParagraphStyle("C", parent=ss["Code"], fontSize=8.3, leading=11, backColor=GRIS, borderPadding=(5, 6, 5, 6),
                   leftIndent=4, spaceBefore=3, spaceAfter=8)
CEL = ParagraphStyle("CEL", parent=P, fontSize=9, leading=12, spaceAfter=0)
CELB = ParagraphStyle("CELB", parent=CEL, fontName="Helvetica-Bold", textColor=colors.white)
W = ParagraphStyle("W", parent=P, backColor=AVISO, borderPadding=(5, 6, 5, 6), spaceBefore=4, spaceAfter=9)


def tabla(filas, anchos, cab=True):
    d = [[Paragraph(str(c), CELB if (cab and i == 0) else CEL) for c in f] for i, f in enumerate(filas)]
    t = Table(d, colWidths=anchos, repeatRows=1 if cab else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.5, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if cab:
        st.append(("BACKGROUND", (0, 0), (-1, 0), AZUL))
    t.setStyle(TableStyle(st))
    return t


def bl(xs):
    return [Paragraph(x, B, bulletText="•") for x in xs]


def pie(c, d):
    c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#777777"))
    c.drawString(18 * mm, 10 * mm, "Experiment 2 · G1 session plan · 18 Nov 2026 · development work, no result is claimed here")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, "page %d" % d.page); c.restoreState()


def main(dst):
    doc = SimpleDocTemplate(dst, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                            title="G1 session plan, 18 Nov 2026", author="Adrian Lendinez")
    ancho = A4[0] - 36 * mm
    s = []
    s += [Paragraph("G1 session plan · Wednesday 18 November 2026", T),
          Paragraph("Experiment 2 · Unitree G1 with the new stop at the pre-crossing point · planned start about 15:30 CET (14:30 UK) "
                    "· operator: Natan · terminal: Adrián", SUB)]

    s.append(Paragraph("1. Why this session", H))
    s.append(Paragraph("Renxi, 18 Nov:", P))
    s.append(Paragraph("“the concept by now should be stable and freeze, we just need the evidence to prove the last bit ‘After the role "
                       "space was extended to represent the known effect of lighting, C3 significantly outperformed C2.5. Once the "
                       "task-relevant cognitive space was adequate, role-conditioned DCA reconstruction supported transfer across the "
                       "larger embodiment change.’”", Q))
    s.append(Paragraph("That sentence is the expected result. Today there are no G1 records that can test it: the two dark attempts of "
                       "17 Nov never reached the pre-crossing point and left no record. This session collects the records needed to test "
                       "it. Whatever comes out is reported as it comes out.", P))

    s.append(Paragraph("2. What is new today", H))
    s += bl(["<b>The G1 now stops at the pre-crossing point.</b> After aligning with the door, the stack keeps zero command until the robot "
             "has been still and aligned for 2 s, writes a <font face='Courier'>door_frozen</font> marker, and only then crosses. "
             "Until yesterday the G1 passed through that point while still turning. “Experiment 2 Context”: "
             "<i>“A frozen record is valid only when: the robot was stationary at the intended decision point”</i>.",
             "<b>Same stack, same configuration.</b> The stop lives in a separate copy (<font face='Courier'>g1_pila_parada</font>). "
             "The approved stack is untouched. With the stop set to 0 the behaviour is the old one.",
             "<b>Tested in the twin only.</b> Eight twin crossings with the stop: all stop about 2 s, freeze and cross, and their records "
             "pass the cut check. The twin is rigid, so it does not show whether the real G1 settles. That is the first thing to find out today.",
             "<b>Lighting is varied on purpose.</b> In the experiment plot, lighting is the factor that extends the G1 role space."])

    s.append(Paragraph("3. Decisions already taken", H))
    s.append(tabla([
        ["Decision", "Consequence for today"],
        ["Direction (A→B / B→A) stays inside the pre-crossing role, as two calibrations of the same role.", "Every block has both directions."],
        ["The role space is extended only for lighting.", "Two light levels: normal and reduced."],
        ["C2.5 will receive the same observations as C3, including direction and light level.", "Light and direction are written down for every crossing."],
        ["Calibration records and comparison records are different records.", "Half of each cell is kept unopened."],
        ["Reconstruction target: successful / unsuccessful crossing.", "The outcome of every crossing is noted by the operator."],
    ], [ancho * 0.58, ancho * 0.42]))
    s.append(Spacer(1, 4))
    s.append(Paragraph("Rule written before looking at any data: if C3 stays unstable on the G1 after per-direction calibration with the "
                       "stop, direction is reported as a second adequacy boundary.", P))

    s.append(KeepTogether([Paragraph("4. Who does what", H), tabla([
        ["Person", "Role"],
        ["Natan", "With the robot at all times. Localises the G1, watches each crossing, can stop it at any moment, reports contacts and outcome."],
        ["Adrián", "Launches every command in the GPU edge terminal. Writes the light condition and the operator notes."],
        ["Claude", "Reads the output Adrián pastes, keeps the session log. Launches nothing on the robot and no waiting tools while it moves."],
    ], [ancho * 0.16, ancho * 0.84])]))

    s.append(Paragraph("5. Step 0 · Load the stack with the stop (once)", H))
    s.append(Preformatted("cd ~/Documents/g1_pila_parada && source ~/g1env/bin/activate \\\n  && export MARCHA=run && source tools/pila_parada.sh", C))
    s.append(Paragraph("It must print: <font face='Courier'>Pila comun del G1 CON PARADA ... parada=2.0s ref=cam</font>. "
                       "G1 localised at A, all lights on.", P))

    s.append(Paragraph("6. Step 1 · Settling test (2 or 3 crossings, lights on)", H))
    s.append(Paragraph("Goal: does the real G1 stand still for 2 s in front of the door, and for how long does it wait?", P))
    s.append(Preformatted('luz "encendidas en todas las salas"\ncruzar_real B 0.40 G18_pru_01\n\n# when it has finished:\nparada\ncorta A_a_B_nominal 1\n\n'
                          '# way back:\ncruzar_real A 0.40 G18_pru_02\nparada\ncorta B_a_A_nominal 2', C))
    s.append(Paragraph("<b>By eye:</b> the robot arrives in front of the door, stands still for about 2 s, then enters. "
                       "<b>In <font face='Courier'>parada</font>:</b> the line CONGELADO (how long it waited) and the line "
                       "<i>movimiento aparente</i> (how much it sways).", P))
    s.append(tabla([
        ["If this happens", "Do this"],
        ["It stands for a long time and the log says HOLD timeout (25 s)", "<font face='Courier'>PARADA_V=0.08; PARADA_YR=5</font> and repeat"],
        ["It waits more than 10 s but ends up entering", "Usable. Note it and continue"],
        ["It enters without stopping", "The stop was not loaded: repeat step 0"],
        ["Anything unexpected", "Natan stops the robot. Paste the output"],
    ], [ancho * 0.55, ancho * 0.45]))
    s.append(Spacer(1, 4))
    s.append(Paragraph("Optional, one crossing each way: the other heading reference, <font face='Courier'>PARADA_REF=map</font> "
                       "(door axis of the map instead of the camera bearing). The twin could not tell the two apart.", P))

    s.append(Paragraph("7. Step 2 · Find the intermediate light level (1 or 2 crossings per level)", H))
    s.append(Preformatted('luz "reducida: WHAT_WAS_SWITCHED_OFF"\ncruzar_real B 0.40 G18_luz_01\nparada', C))
    s.append(Paragraph("A level is usable when the robot <b>reaches the pre-crossing point and freezes</b>. Full darkness did not reach it "
                       "yesterday. Suggested order: main office off with a blind half up; then lab only; keep the first level that works.", P))
    s.append(Paragraph("<b>Stop condition.</b> If every reduced level is either “crosses as normal” or “never reaches the "
                       "pre-crossing point”, there is no usable intermediate level today. Then only the normal-light half of the block is "
                       "recorded and Renxi is told before more time is spent.", W))

    s += ([
        Paragraph("8. Step 3 · The block (16 crossings)", H),
        Paragraph("All normal-light crossings first, then all reduced-light ones: changing the light takes time (motion sensors).", P),
        tabla([
            ["Light", "For calibration (open)", "Kept unopened"],
            ["normal", "G18_cal_01 →B · _02 →A · _03 →B · _04 →A", "G18_B_01 →B · _02 →A · _03 →B · _04 →A"],
            ["reduced", "G18_cal_05 →B · _06 →A · _07 →B · _08 →A", "G18_B_05 →B · _06 →A · _07 →B · _08 →A"],
        ], [ancho * 0.14, ancho * 0.43, ancho * 0.43]),
        Spacer(1, 5),
        Paragraph("After each crossing:", P),
        Preformatted('contacto G18_cal_01 N none|light|heavy "where it touched, or that it did not cross"\ncorta A_a_B_nominal ATTEMPTED', C),
    ])
    s += bl(["Pair name: <font face='Courier'>A_a_B_nominal</font>, <font face='Courier'>B_a_A_nominal</font>, "
             "<font face='Courier'>A_a_B_luz_reducida</font> or <font face='Courier'>B_a_A_luz_reducida</font>.",
             "ATTEMPTED = number of crossings launched today, counting all of them.",
             "The <font face='Courier'>G18_B_*</font> crossings are cut in the same way (the cut only says whether the record is valid). "
             "Nobody opens them: no views, no model, no statistics, until calibration and scoring are fixed.",
             "<b>If time runs short:</b> what cannot be dropped is both directions under both light levels. Reduce to one crossing per cell before dropping a cell."])

    s.append(Paragraph("9. What is written down for each crossing", H))
    s.append(tabla([
        ["What", "Where it comes from"],
        ["Label, direction, time, stop parameters", "Written automatically to the marks file of the day by <font face='Courier'>cruzar_real</font>"],
        ["Light condition", "<font face='Courier'>luz \"...\"</font>, said by the operator, plus camera brightness in the recording"],
        ["Outcome: crossed / did not cross, contacts, where", "<font face='Courier'>contacto</font>, operator note. Kept apart from the frozen record"],
        ["Frozen record at the pre-crossing point", "<font face='Courier'>corta</font>: taken at the door_frozen marker; valid only if the command was zero through the whole stop window"],
        ["Counts", "attempted, aligned, frozen, valid, with stop; classified = 0 today"],
    ], [ancho * 0.36, ancho * 0.64]))
    s.append(Spacer(1, 5))
    s.append(Paragraph("Crossing time, clearance or speed are not collected as results. The crossing outcome is the reference label for the "
                       "reconstruction, not a performance score of the routine.", P))

    s.append(Paragraph("10. After the session (not today, and only with Adrián’s go-ahead for each model run)", H))
    s.append(tabla([
        ["Step", "What"],
        ["1", "Per-direction calibration of the pre-crossing role on the open records (Authority Partitioning re-applied; the role is maintained, not recreated)."],
        ["2", "Scoring rule and outcome scale written on one page and fixed before the kept block is opened."],
        ["3", "C2.5 and C3 on the same records, twice: with the initial role space, and with the light-conditioned role added. The role structures are written by the clean model."],
        ["4", "The kept block is opened once, scored with the fixed rule, and reported as it comes out."],
    ], [ancho * 0.08, ancho * 0.92]))

    s.append(Paragraph("11. What this session cannot show", H))
    s += bl(["Sixteen crossings are a small sample. “Significantly” may need more sessions; the size needed is not known until the first "
             "results show how often crossings fail under reduced light.",
             "If nearly all crossings succeed, the records cannot separate C2.5 from C3: both would be right by answering “crosses”.",
             "The earlier G1 records (15 open, 4 kept, all without the stop) stay as development and are not mixed with today’s.",
             "Summit XL simulation-to-real is not covered today: 4 physical records, all A→B, one that did not cross.",
             "Stop thresholds (0.05 m/s, 3 deg/s) and the 8 deg heading tolerance are the current working values, not calibrated ones."])

    s.append(Paragraph("12. Safety", H))
    s += bl(["Nothing moves without Natan next to the robot.", "Every command that moves the robot is launched by Adrián.",
             "The robot semaphore is taken and released by <font face='Courier'>cruzar_real</font> itself.",
             "Reduced light: check the path is clear before each crossing; the operator keeps the robot in sight."])
    doc.build(s, onFirstPage=pie, onLaterPages=pie)
    print("escrito", dst)


if __name__ == "__main__":
    main(sys.argv[1])
