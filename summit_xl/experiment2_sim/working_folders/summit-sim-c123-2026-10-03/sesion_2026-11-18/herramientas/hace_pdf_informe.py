#!/usr/bin/python3
"""Informe para Renxi de la sesion del G1 del 18-nov-2026 (ingles). /usr/bin/python3 + reportlab."""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(AQUI, "G1_SESSION_REPORT_2026-11-18.pdf")
ss = getSampleStyleSheet()
INK = colors.HexColor("#1b2330"); MUT = colors.HexColor("#5a6475"); LINE = colors.HexColor("#c9d0da")
ACC = colors.HexColor("#1f5fa8"); SOFT = colors.HexColor("#eef2f7"); WARN = colors.HexColor("#8a4b00")
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=17, leading=21, textColor=INK, alignment=0, spaceAfter=2)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=9.5, leading=13, textColor=MUT, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12, leading=15, textColor=ACC, spaceBefore=11, spaceAfter=4, keepWithNext=1)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontSize=10.3, leading=13, textColor=INK, spaceBefore=7, spaceAfter=3, keepWithNext=1)
P = ParagraphStyle("P", parent=ss["Normal"], fontSize=9.6, leading=13.4, textColor=INK, spaceAfter=4)
B = ParagraphStyle("B", parent=P, leftIndent=11, bulletIndent=2, spaceAfter=2.5)
Q = ParagraphStyle("Q", parent=P, leftIndent=10, textColor=MUT, fontName="Helvetica-Oblique", spaceAfter=5)
C = ParagraphStyle("C", parent=P, fontSize=8.6, leading=11.2, spaceAfter=0)
CH = ParagraphStyle("CH", parent=C, fontName="Helvetica-Bold", textColor=colors.white)
CAP = ParagraphStyle("CAP", parent=P, fontSize=8.2, leading=10.6, textColor=MUT, spaceAfter=6)
NOTE = ParagraphStyle("NOTE", parent=P, fontSize=9, leading=12.4, textColor=WARN, backColor=colors.HexColor("#fff6e8"), borderPadding=5, spaceBefore=4, spaceAfter=8)

def tabla(filas, anchos, cab=True):
    d = [[Paragraph(str(c), CH if (cab and i == 0) else C) for c in f] for i, f in enumerate(filas)]
    t = Table(d, colWidths=[a * mm for a in anchos], repeatRows=1 if cab else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if cab:
        st += [("BACKGROUND", (0, 0), (-1, 0), ACC), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT])]
    t.setStyle(TableStyle(st)); return t

def bl(txt): return Paragraph(txt, B, bulletText="•")

def esquema():
    """Vista en planta, a escala: puerta, las dos cintas, el robot a 0,85 m y a 1,8 m, y desde donde ve el suelo la camara."""
    from reportlab.graphics.shapes import Drawing, Line, Rect, String, Polygon, Circle
    W, H = 174 * mm, 60 * mm; k = 36 * mm                   # 1 m = 36 mm
    d = Drawing(W, H); x0 = 30 * mm; yc = H / 2
    X = lambda m: x0 + m * k; Y = lambda m: yc + m * k
    gris = colors.HexColor("#8a8f99"); rojo = colors.HexColor("#c0392b"); verde = colors.HexColor("#1f7a3a")
    T = lambda x, y, t, c=INK, z=7: d.add(String(x, y, t, fontName="Helvetica", fontSize=z, fillColor=c))
    for xr, col in ((1.8, verde), (0.85, rojo)):             # zona de suelo que ve la camara, desde ~0,8 m por delante
        xa = xr - 0.80
        d.add(Rect(X(-0.02), Y(-0.56), (xa + 0.02) * k, 1.12 * k, fillColor=colors.Color(col.red, col.green, col.blue, 0.10), strokeColor=None))
        d.add(Line(X(xa), Y(-0.56), X(xa), Y(0.56), strokeColor=col, strokeWidth=0.9, strokeDashArray=[2, 2]))
    d.add(Rect(X(-0.10), Y(0.372), 0.10 * k, 0.26 * k, fillColor=gris, strokeColor=None))      # jambas
    d.add(Rect(X(-0.10), Y(-0.632), 0.10 * k, 0.26 * k, fillColor=gris, strokeColor=None))
    T(X(-0.10) - 22 * mm, Y(0) - 2.5, "door, 0.743 m", MUT)
    for sy in (0.39, -0.39):
        d.add(Line(X(0), Y(sy), X(1.0), Y(sy), strokeColor=colors.HexColor("#222222"), strokeWidth=2.4))
    T(X(1.04), Y(0.39) - 2.5, "tapes: 1 m long, 0.78 m apart")
    d.add(Line(X(0), Y(0), X(2.55), Y(0), strokeColor=LINE, strokeWidth=0.6, strokeDashArray=[3, 3]))
    for xr, col, lab in ((0.85, rojo, "robot at 0.85 m"), (1.8, verde, "robot at 1.8 m")):
        r = 0.285 * k
        d.add(Circle(X(xr), Y(0), r, fillColor=None, strokeColor=col, strokeWidth=1.3))
        d.add(Polygon([X(xr) - r - 5, Y(0), X(xr) - r + 2, Y(0) + 3, X(xr) - r + 2, Y(0) - 3], fillColor=col, strokeColor=None))
        T(X(xr) - 9 * mm, Y(-0.285) - 9, lab, col)
    T(X(1.04), Y(-0.56) + 2, "from 1.8 m the camera sees the floor from this line to the door: the whole lane", verde, 6.8)
    T(X(-0.02), Y(-0.56) - 9, "from 0.85 m: only the last 5 cm", rojo, 6.8)
    return d

s = []
s.append(Paragraph("Unitree G1 session, 18 November 2026", H1))
s.append(Paragraph("Experiment 2 &middot; pre-crossing records with the robot stationary, and what we found about its alignment &middot; "
                   "Adrian Lendinez, with Natan operating the robot", SUB))

s.append(Paragraph("1. Summary", H2))
for t in [
    "<b>The stop at the pre-crossing point works on the real G1.</b> The robot stands still for about 2 s at the point and then enters. "
    "The records now meet <i>“the robot was stationary at the intended decision point”</i>.",
    "<b>10 valid frozen records</b> at the pre-crossing point, normal light, 5 per direction: 6 open for calibration, 4 held out and unopened.",
    "<b>The outcome differs by direction.</b> In the open records, A→B touched the right side of the door frame every time; B→A was clean or had one light touch.",
    "<b>No lighting records.</b> In that room, lights off is full darkness and the blinds do not help: there is no intermediate level. "
    "The evidence for the lighting stage is still missing.",
    "<b>The G1 pre-crossing is stationary but not as well aligned as the Summit XL one.</b> Two white tapes on the floor, read by the "
    "robot camera, now measure its turn and lateral offset at the door. They show the robot reaches the point 20–30 cm off-centre, "
    "and they were used to correct it in six development traversals (Section 4). It was not perfect: 2 light touches remained and the "
    "stop grew long. The recordings show why (Section 4.5): mainly a generic unstick routine that fires while the robot stands still on "
    "purpose, and a door axis in the stack that is about 16° off the lane.",
    "<b>No C2.5 or C3 run has been made on these records.</b> Nothing in this report is a comparative result.",
]:
    s.append(bl(t))

s.append(Paragraph("2. Records obtained", H2))
s.append(Paragraph("Stack: the common fixed stack, plus the stop (zero command until still and aligned for 2.0 s, then a frozen marker). "
                   "Heading reference during the stop: camera. Light: all rooms on. Each record passes the manifest check and the "
                   "check that the command was zero in the whole window before the freeze.", P))
s.append(tabla([
    ["Record", "Direction", "Heading at freeze (camera)", "Lateral offset at freeze (map)", "Contact, as written by the operator"],
    ["G18_pru_01", "A→B", "−5.2°", "9 cm", "4 touches, right hand, door frame"],
    ["G18_cal_01", "A→B", "−0.9°", "6 cm", "3 touches, right hand, door frame"],
    ["G18_cal_03", "A→B", "+3.5°", "14 cm", "multiple collisions; stuck with the frame between arm and hip"],
    ["G18_pru_02", "B→A", "+0.9°", "12 cm", "0 touches"],
    ["G18_cal_02", "B→A", "+0.9°", "15 cm", "1 light touch, right hand"],
    ["G18_cal_04", "B→A", "−7.9°", "4 cm", "0 touches"],
    ["G18_B_01 – B_04", "2 + 2", "held out", "held out", "valid; not opened"],
], [27, 19, 33, 34, 61]))
s.append(Paragraph("The lateral offset comes from the map pose, which has its own localisation error; read it as an order of magnitude. "
                   "The held-out block was only checked for validity. Two white tapes were already on the floor during the block; "
                   "the stack did not use them (Section 4).", CAP))

s.append(Paragraph("3. Findings on the records", H2))
s.append(bl("<b>Stationary, both directions.</b> The robot settles in about 3 s. No threshold had to be changed."))
s.append(bl("<b>Direction separates the outcome, the pose at the freeze does not.</b> Heading and lateral offset at the freeze overlap "
            "between A→B and B→A (table above), yet only A→B touches. In A→B the robot turns to the right "
            "<i>after</i> the freeze, while walking through the doorway (−18°, −27°, −40° in about 10 s). "
            "The same drift is in the open A→B traversals of 11 and 17 November, before the stop existed."))
s.append(bl("<b>The pre-crossing point is loose compared with the Summit XL.</b> The stop accepts up to ±8° of heading error and "
            "does not centre the robot. With a 0.743 m doorway and a 0.570 m robot, the free margin is about 8.6 cm per side; "
            "the robot stops up to 15 cm off-centre. The Summit XL froze at about 1°."))
s.append(bl("<b>Lighting.</b> Not collected (Section 1). Dark attempts on 17 November never reached the pre-crossing point."))

s.append(PageBreak())
s.append(Paragraph("4. The tape lane: making the G1 pre-crossing mean the same as the Summit XL one", H2))
s.append(Paragraph("<b>This section is development of the alignment routine. It is outside the record block and it is not an "
                   "experimental result.</b>", P))
s.append(Paragraph("4.1 The idea", H3))
s.append(Paragraph("The Summit XL corrects itself at the pre-crossing point until it is square to the door, to about 1°. The G1 has no "
                   "reference that fine: it aims at the door with the camera and stops. During the session Adrian and Natan put "
                   "<b>two white tapes on the floor, one from the foot of each door jamb</b> (0.78 m apart, 1 m long, side A only), forming a "
                   "lane in front of the door. White on dark carpet is far easier to see than white jambs on a white wall.", P))
s.append(Paragraph("Two parallel lines on the floor give, from a single camera image, the two quantities the pre-crossing point lacks:", P))
s.append(bl("<b>Turn:</b> the two lines meet in the image at a vanishing point. If it is in the centre the robot is square to the lane; "
            "if it is to one side the robot is turned, and by how much."))
s.append(bl("<b>Lateral offset:</b> the slopes of the two lines, with the known separation between tapes, say how far the robot is from "
            "the lane centre."))
s.append(Paragraph("The detector is about 150 lines (bright thin lines, two robust line fits, the geometry above). It takes 0.1 s per image. "
                   "It also returns the camera height, which stays between 1.37 and 1.53 m over all images: an internal consistency check.", P))
im0 = os.path.join(AQUI, "cintas", "salida", "pose0_164026_carril.jpg")
im2 = os.path.join(AQUI, "cintas", "salida", "162213_001_hq_carril.jpg")
if os.path.exists(im0) and os.path.exists(im2):
    w = 84 * mm; h = w * 720 / 1280
    s.append(Table([[Image(im0, w, h), Image(im2, w, h)]], colWidths=[87 * mm, 87 * mm]))
    s.append(Paragraph("Robot camera with the two fitted lines (red, green) and the vanishing point (magenta mark). Left: robot placed "
                       "centred by hand; it reads 1.6° and 3 cm. Right: robot turned about 48°; the lane is still found although "
                       "one door jamb is almost out of view.", CAP))
s.append(Paragraph("4.2 Check against the robot placed by hand", H3))
s.append(KeepTogether([
    Paragraph("Robot standing still, three live readings per pose:", P),
    tabla([["What Natan did", "Turn read", "Offset read"],
           ["Centred in the lane, by eye (toes 55 cm from the tape ends)", "1.5° left", "3 cm left"],
           ["Moved 10 cm to its right, not turned", "2° right", "6 cm right: a change of 9 cm"],
           ["Back to centre, turned about 10° to its left", "8.7° left", "2 cm"]], [84, 38, 52]),
    Paragraph("Readings repeat within 0.2° and 1 cm with the robot swaying on its feet. A second, independent check came later "
              "(4.4): the robot side-stepped 22.6 cm according to its own localisation and the tapes saw the offset go from 26 cm to 4 cm. "
              "The references are by eye and the focal length is nominal, so this shows the detector follows the robot, not that it is "
              "exact to the centimetre.", CAP)]))
s.append(Paragraph("4.3 What the lane revealed", H3))
s.append(bl("<b>The G1 reaches the pre-crossing point 20–30 cm to the left of the lane centre, in every A→B traversal.</b> "
            "The free margin is 8.6 cm per side."))
s.append(bl("<b>The stack and the tapes do not agree on where “straight through the door” is: they differ by about 16°.</b> "
            "The stack uses a door axis of 135° in the map. The lane axis read from the tapes is 151.0° (13 readings in 5 traversals, "
            "all within 150.4–151.8°). Two checks that do not use the tape reading point the same way: the laser sees the wall to the "
            "right of the door with its normal at 150–156°, and in the photos the tapes are square to the skirting board. "
            "An honest range for the door normal is 146–153°. What the data cannot exclude is a fixed offset between the camera and "
            "the robot heading; one direct measurement on site settles it (Section 6)."))
s.append(bl("<b>That alone puts the robot off-centre.</b> The stack places the pre-crossing point on its own 135° line, which runs away "
            "from the lane with distance: 14 cm to the left of the lane centre at 0.85 m, 32 cm at 1.5 m. The tapes read 24–30 cm."))
s.append(bl("<b>At the pre-crossing point itself (0.85 m) the lane cannot be seen.</b> The tapes are 1 m long and the camera sees the floor "
            "from about 0.8 m ahead, so the lane is under the robot's feet (sketch). It has to be read earlier."))
s.append(esquema())
s.append(Paragraph("Top view, to scale. At 0.85 m from the door only the last centimetres of the lane are in view; at 1.8 m the whole lane is.", CAP))
fm = os.path.join(AQUI, "figuras_informe", "fig1_door_axis_map.png")
if os.path.exists(fm):
    w = 128 * mm; s.append(Image(fm, w, w * 1160 / 1360))
    s.append(Paragraph("All open and development traversals of the day in the map. Green dashed: the door axis the stack uses (135°). "
                       "Magenta: the lane centre line from the tape readings (151°). Orange dots: where the robot froze with the tapes "
                       "(point at 1.5 m); red dots: with the camera (0.85 m). Grey: laser cells. The wall-line value printed in the legend "
                       "is one estimate; an independent recomputation gives 151–155°.", CAP))
s.append(Paragraph("4.4 Using the lane to align: what was tried on the robot", H3))
s.append(Paragraph("The lane was connected to the stop as an optional reference, off by default. With the robot already stopped it reads the "
                   "tapes; if the turn is outside tolerance it corrects and reads again; only then it freezes. Three additions were made "
                   "during the session, each after seeing the previous traversal:", P))
s.append(tabla([
    ["Traversal (A→B)", "What was on", "Turn: arrival → at freeze", "Offset from lane centre", "Door seen → frozen", "Contact (operator)"],
    ["G18_cin_01", "lane reference, point at 0.85 m", "lane not seen", "–", "14 s", "6 touches"],
    ["G18_cin_02", "point moved back to 1.5 m", "−6.6° → −2.4°", "29 cm left", "9 s", "2 touches, right hand"],
    ["G18_cin_02 (second)", "same", "−16.0° → +1.0°", "25 cm left", "15 s", "not written down"],
    ["G18_cin_04", "+ lane axis also governs the crossing", "−11.5° → −0.3°", "29 → 49 cm left", "25 s", "2 slight touches"],
    ["G18_cin_05", "+ tolerance 5°", "−5.0° → +3.1°", "22 cm left", "22 s", "not written down"],
    ["G18_cin_07", "+ side-step to the lane centre", "−12.1° → −2.4°", "26 → 4 → 14 cm", "42 s", "2 little touches"],
], [27, 40, 31, 28, 18, 30]))
s.append(Spacer(1, 3))
s.append(bl("<b>The turn correction works:</b> in five traversals out of five with the lane in view, the robot froze inside tolerance."))
s.append(bl("<b>Centring works in direction and size:</b> the robot side-stepped 22.6 cm and the tapes saw the offset go from 26 cm to 4 cm."))
s.append(bl("<b>Contacts with the lane reference: 2 light touches</b> in the three traversals with a written note, against 3 to 7 without it. "
            "Each configuration ran once and several things changed together: this is not a rate and not a result."))
s.append(bl("<b>But the stop grew from about 10 s to 42 s, and the touches did not go to zero.</b> Section 4.5 explains why."))

s.append(Paragraph("4.5 Why it was not perfect: analysis of the recordings", H3))
s.append(Paragraph("After the session the 13 valid open and development recordings were studied tick by tick by four independent analyses "
                   "(door geometry, the stop, approach and crossing, the detector). Every finding was recomputed from the raw data by a "
                   "separate checker with its own code, and a final pass looked for contradictions between them. The held-out block was "
                   "not part of this. What survived, in order of how much it explains:", P))
s.append(tabla([
    ["", "Cause", "Evidence", "Status", "Fix"],
    ["1", "<b>A generic “unstick” routine fires while the robot is standing still on purpose.</b> When the robot has not moved for about "
          "12 s, the normal navigation assumes it is stuck: it steps back and turns about 90°. The stop with the tapes lasts long enough "
          "to trigger it.",
     "Fires in 4 of the 5 tape traversals (9 episodes), also right after the freeze. Door seen → frozen: 9 and 15 s without it; "
     "25, 22 and 42 s with it. Frozen → through the door: 13–14 s without it; 32–45 s with it. It moved the robot from 29 to 49 cm "
     "off-centre in cin_04 and undid the good centring of cin_07.", "demonstrated",
     "Switch the routine off, and clear its memory, while aligning, stopping, centring, freezing and starting to cross."],
    ["2", "<b>Two reference lines.</b> The stack plans on the 135° line; the lane is at about 151° (4.3).",
     "Pre-crossing point born 14–32 cm off the lane. In the first version the heading followed the lane while the sideways correction "
     "during the crossing still followed the stack line: 8–23 side-step ticks per crossing against 0–4 with the camera "
     "(the “very small steps” noted by the operator).", "disagreement demonstrated; which line is right, probable",
     "One line for the pre-crossing point, the heading and the sideways correction."],
    ["3", "<b>Reading after aligning.</b> The robot first aligned to the stack axis, then read the tapes, then re-aligned 5–16° and read again.",
     "At least 8 s in the stop even when cause 1 did not fire (2 traversals).", "demonstrated",
     "Read the lane first, before reaching the point."],
    ["4", "<b>Coarse turning.</b> The smallest turn the G1 makes on command is 2–10°, it starts 0.6 s late and overshoots.",
     "5 clean single pulses. A tolerance of ±3° cannot be reached without hunting; ±5° is marginal.", "demonstrated, qualitatively",
     "Do not fine-tune the turn standing; correct while walking, with hysteresis."],
    ["5", "<b>One tape reading blocked for 5.0 s and another for 3.3 s</b> (normal: 0.5–1.0 s).", "One traversal (cin_05). Cause not in the data.",
     "open", "Time limit on the image capture."],
], [6, 52, 62, 22, 32]))
s.append(Spacer(1, 4))
ft = os.path.join(AQUI, "figuras_informe", "fig1_stop_time_budget.png")
if os.path.exists(ft):
    w = 150 * mm; s.append(Image(ft, w, w * 860 / 1600))
    s.append(Paragraph("Where the time goes between seeing the door and the frozen record, A→B. Red and pink: the unstick routine and the "
                       "re-alignment it forces. Green: reading the tapes (the long green bar in cin_05 is the blocked capture).", CAP))
s.append(Paragraph("<b>The detector is not the cause.</b> When the robot moved between two readings, the change read from the tapes matched the "
                   "robot's own localisation within 1–3 cm (4 pairs). Readings repeat within 0.2° and 1 cm. Two known defects: the focal "
                   "length used is about 20 % too high, which adds up to 2–3 cm of offset error once the robot is aligned; and its zero is "
                   "not calibrated (bounded at roughly ±2° and ±3–5 cm).", P))
s.append(Paragraph("<b>The 2 touches that remain are below what the system can measure today.</b> With the tapes the robot passed the door "
                   "jambs centred within ±3 cm according to its localisation. The free margin is 8.6 cm per side and the sway of the "
                   "walking robot takes 3 cm of it (5 cm at the 95th percentile): 3–5 cm are left, less than the precision of the "
                   "localisation, of the map cells (0.2 m) or of a lane read 1.6–2.4 m earlier. One more observation: <b>every touch "
                   "written down that day, in both directions, was of the robot's right hand</b> (19 going A→B, 1 going B→A). A door "
                   "misplaced in the map would give different hands in each direction; a fixed offset of the robot of 5–10 cm to its "
                   "right would give this. Suggested by the data, not demonstrated.", P))
s.append(Paragraph("<b>With the camera reference</b> the robot leaves the jambs turned about 20° to the right, with no turn commanded, and "
                   "its right arm sweeps the jamb (right hand 48–54 cm from the lane centre at the door, against 29–39 cm with the tapes). "
                   "The recordings do not say whether that twist is the cause of the touches or their effect.", P))
s.append(Paragraph("Correction to the first version of this report (18 Nov, evening): it said the stop was long because the G1 shifts sideways "
                   "when it turns in place and turns when it side-steps. The recordings do not support that. Turning in place moves the robot "
                   "2–8 cm and a 0.25 m side-step turns it about 4°. The long stop was cause 1, which had been filtered out of the log lines "
                   "read during the session.", NOTE))
s.append(Paragraph("4.6 Next version", H3))
s.append(Paragraph("<b>Lane mode</b> answers causes 2, 3 and 4: read the lane once when the door engagement starts (about 1.8 m, whole lane in "
                   "view), store the lane <i>line</i> in the map, and walk to the pre-crossing point correcting turn and offset together on "
                   "the way. The stop and the crossing use the same line, and the pre-crossing point goes back to 0.85 m, the decision "
                   "point of today's record block. It is written and passes in the digital twin (16 of 16 traversals reach the goal, no "
                   "collision, frozen within 4.3° and 3 cm). The twin has no tapes, so the lane readings there are synthetic: this tests the "
                   "control logic only. <b>Cause 1 is not fixed yet</b> and goes in before the next robot session.", P))
s.append(Paragraph("Incidents: at start-up two USB bridges to the tablet were running and the first two launches did not move the robot; "
                   "the workstation rebooted once during a development traversal, cause not found. Neither affects the record block.", CAP))

s.append(Paragraph("5. Conclusion", H2))
s.append(bl("The G1 now gives frozen records with the robot stationary at the pre-crossing point, per direction. That part is done."))
s.append(bl("Pre-crossing does not yet mean the same on the G1 as on the Summit XL: stationary, but off-centre and with a loose heading. "
            "The tape lane measures this reliably; the first way of correcting with it was slow for a reason that is now identified and "
            "is not the tapes."))
s.append(bl("The door geometry stored in the stack is probably wrong by about 16° and its door centre lies 0.3–0.45 m past the jambs. "
            "This affects every G1 traversal so far, with or without tapes, and needs one direct measurement."))
s.append(bl("The lighting stage has no evidence. The statement <i>“After the role space was extended to represent the known effect of "
            "lighting, C3 significantly outperformed C2.5”</i> cannot be supported or tested with what exists today."))
s.append(bl("Today's 6 open records are development and calibration material. With 3 per direction they cannot carry a comparison."))

s.append(Paragraph("6. Plan", H2))
s.append(tabla([
    ["Step", "What", "Status"],
    ["1", "Switch off the unstick routine during the stop and the start of the crossing (cause 1), and put it into lane mode. Test in the "
          "digital twin.", "next"],
    ["2", "Measure on site, with a tape measure: (a) the robot set square to the door frame by hand, read its heading: this fixes the door "
          "axis; (b) the two jamb feet, to place the door centre; (c) the robot centred in the doorway, read, turn it 180° on the spot, "
          "read again: what changes sign is an offset of the robot, what does not is the door or the map; (d) the detector zero and focal "
          "length. Tapes on both sides of the door.", "next session"],
    ["3", "Development traversals with lane mode. Each touch called out by the operator and time-stamped, or filmed, so that it can be "
          "placed in the recording.", "next session"],
    ["4", "Lighting: obtain an intermediate level. Options to try: lights off in one room only, a portable lamp, or a session at dusk. "
          "Note that the tape reading itself is expected to fail in low light.", "open"],
    ["5", "A new record block once the alignment is fixed: per direction, normal and reduced light, calibration and held-out halves. "
          "Today's block is kept as it is, declared “tapes on the floor, not used”.", "after 1–4"],
    ["6", "Per-direction calibration on the open records. Scoring rule and outcome scale fixed in writing before any held-out block is opened.", "pending"],
    ["7", "C2.5 and C3 on the same records, with the initial role space and with the light-conditioned role.", "pending"],
], [12, 132, 30]))
s.append(Paragraph("Motion-routine performance is not concept-reconstruction performance: steps 1 to 3 only make the decision point "
                   "comparable between robots. The contact labels are the reference outcome for the records, not a result.", NOTE))

def pie(c, d):
    c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(MUT)
    c.drawString(18 * mm, 10 * mm, "G1 session report · 18 Nov 2026 · Experiment 2")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, "page %d" % d.page); c.restoreState()

SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=17 * mm,
                  title="G1 session report, 18 Nov 2026", author="Adrian Lendinez").build(s, onFirstPage=pie, onLaterPages=pie)
print(OUT)
