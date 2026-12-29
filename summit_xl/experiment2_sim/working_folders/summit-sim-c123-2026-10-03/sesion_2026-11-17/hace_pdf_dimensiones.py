#!/usr/bin/python3
"""PDF de una pagina, en ingles, con las dimensiones apuntadas el 17-nov-2026 para que Natan las repase."""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
W, H = landscape(A4)
c = canvas.Canvas('ROBOT_DIMENSIONS_for_Natan.pdf', pagesize=(W, H))
RED, INK, GREY, PANEL = HexColor('#c0392b'), HexColor('#1a1a1a'), HexColor('#555555'), HexColor('#f6f8fa')

def panel(x, y, w, h, titulo):
    c.setFillColor(PANEL); c.setStrokeColor(HexColor('#bbbbbb')); c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, 6, fill=1, stroke=1)
    c.setFillColor(INK); c.setFont('Helvetica-Bold', 11); c.drawString(x + 8, y + h - 15, titulo)

def flecha(x, y, dx, dy):
    s = 5
    p = c.beginPath(); p.moveTo(x, y)
    if dx:
        p.lineTo(x + dx * s, y + 2.2); p.lineTo(x + dx * s, y - 2.2)
    else:
        p.lineTo(x + 2.2, y + dy * s); p.lineTo(x - 2.2, y + dy * s)
    p.close(); c.setFillColor(RED); c.drawPath(p, fill=1, stroke=0)

def cota_h(x1, x2, y, texto, ty, tx=None, tam=9):
    c.setStrokeColor(RED); c.setLineWidth(1.1); c.line(x1, y, x2, y); flecha(x1, y, 1, 0); flecha(x2, y, -1, 0)
    c.setFillColor(RED); c.setFont('Helvetica-Bold', tam)
    if tx is None:
        c.drawCentredString((x1 + x2) / 2, ty, texto)
    else:
        c.drawString(tx, ty, texto)

def cota_v(x, y1, y2, texto, tx, tam=9):
    c.setStrokeColor(RED); c.setLineWidth(1.1); c.line(x, y1, x, y2); flecha(x, y1, 0, 1); flecha(x, y2, 0, -1)
    c.saveState(); c.translate(tx, (y1 + y2) / 2); c.rotate(90)
    c.setFillColor(RED); c.setFont('Helvetica-Bold', tam); c.drawCentredString(0, 0, texto); c.restoreState()

def nota(x, y, t, tam=8):
    c.setFillColor(GREY); c.setFont('Helvetica', tam); c.drawString(x, y, t)

c.setFillColor(INK); c.setFont('Helvetica-Bold', 17)
c.drawCentredString(W / 2, 567, 'Robot and door dimensions · 17 Nov 2026 · please check, Natan')
c.setFillColor(GREY); c.setFont('Helvetica', 10)
c.drawCentredString(W / 2, 551, 'All values in millimetres, outside edge to outside edge, as written down during the session. Sketches, not to scale. Tick OK or write the correct value.')

# 1 puerta (corregido por Natan: la hoja abre hacia dentro del despacho de Renxi)
panel(30, 300, 260, 240, '1 · Door, seen from above')
c.setFillColor(HexColor('#555555')); c.rect(45, 352, 35, 16, fill=1, stroke=0); c.rect(236, 352, 39, 16, fill=1, stroke=0)
c.setFillColor(HexColor('#c9a66b')); c.setStrokeColor(HexColor('#7a5a22')); c.setLineWidth(0.8); c.rect(80, 368, 7.8, 130, fill=1, stroke=1)
nota(92, 488, 'door leaf, open'); nota(48, 342, 'wall', 7); nota(252, 342, 'wall', 7)
c.setFillColor(INK); c.setFont('Helvetica-Bold', 10); c.drawCentredString(175, 462, "RENXI'S OFFICE"); c.drawString(250, 322, 'LAB')
nota(118, 450, '(the door opens into the office)', 7)
cota_h(87.8, 236, 380, 'free passage 743', 386)
nota(105, 414, '(door open: from the door leaf', 7); nota(105, 405, 'to the frame)', 7)
cota_h(80, 236, 340, 'door frame 782', 327)
nota(40, 308, 'Sofa corner to box corner (Renxi\'s office): 870')

# 2 summit planta
panel(300, 300, 262, 240, '2 · Summit XL, seen from above')
c.setFillColor(HexColor('#333333'))
for wx in (358, 462):
    for wy in (353, 453):
        c.roundRect(wx, wy, 40, 24, 4, fill=1, stroke=0)
c.setFillColor(HexColor('#f0c36d')); c.setStrokeColor(HexColor('#8a6d1f')); c.setLineWidth(1); c.roundRect(355, 380, 150, 70, 6, fill=1, stroke=1)
c.setFillColor(HexColor('#5a4712')); c.setFont('Helvetica', 9); c.drawCentredString(430, 412, 'front ->')
cota_v(338, 353, 477, 'WIDTH 620 (wheels, outside)', 331)
cota_h(355, 505, 338, 'LENGTH 750 (with casing)', 325)
cota_h(358, 502, 492, 'wheel to wheel 720', 497)
nota(512, 470, 'rear of', 7); nota(512, 462, 'rear wheel', 7); nota(512, 454, 'to front of', 7); nota(512, 446, 'front wheel', 7)

# 3 summit lado
panel(572, 300, 240, 240, '3 · Summit XL, seen from the side')
c.setStrokeColor(GREY); c.setLineWidth(0.8); c.line(600, 350, 800, 350)
c.setFillColor(HexColor('#f0c36d')); c.setStrokeColor(HexColor('#8a6d1f')); c.setLineWidth(1); c.roundRect(620, 362, 150, 66, 5, fill=1, stroke=1)
c.setFillColor(HexColor('#888888')); c.rect(686, 428, 18, 22, fill=1, stroke=0); c.setFillColor(HexColor('#333333')); c.roundRect(677, 450, 36, 10, 3, fill=1, stroke=0)
c.setFillColor(HexColor('#333333')); c.circle(648, 370, 20, fill=1, stroke=0); c.circle(742, 370, 20, fill=1, stroke=0)
nota(718, 452, 'lidar + tower')
cota_v(606, 350, 428, 'body 390 (no lidar)', 599)
cota_v(790, 350, 460, 'max height 550', 803)
nota(655, 336, 'floor')

# 4 G1
panel(30, 40, 390, 250, '4 · Unitree G1, seen from the front (standing still, arms hanging)')
cx, y0 = 150, 62
c.setStrokeColor(HexColor('#34495e')); c.setFillColor(HexColor('#dfe6ec')); c.setLineWidth(1.5)
c.circle(cx, 238, 13, fill=1, stroke=1)
p = c.beginPath(); p.moveTo(cx - 26, 222); p.lineTo(cx + 26, 222); p.lineTo(cx + 24, 150); p.lineTo(cx - 24, 150); p.close(); c.drawPath(p, fill=1, stroke=1)
c.setLineCap(1)
c.setLineWidth(8)
for s in (-1, 1):
    c.line(cx + s * 26, 218, cx + s * 33, 180); c.line(cx + s * 33, 180, cx + s * 38, 140)
c.setLineWidth(10)
for s in (-1, 1):
    c.line(cx + s * 13, 150, cx + s * 14.5, y0 + 5)
c.setLineCap(0)
cota_v(cx - 75, y0, 251, 'height 1320', cx - 82)
for half, y, t in ((26.3, 226, 'shoulder to shoulder 365'), (36, 181, 'elbow to elbow 500'), (24.5, 158, 'hip to hip 340'),
                   (41, 138, 'hand to hand 570 (approx.)'), (21.6, 106, 'knee to knee 300'), (19.5, 54, 'feet to feet 270')):
    cota_h(cx - half, cx + half, y, t, y - 3, tx=cx + 62)
    c.setStrokeColor(RED); c.setLineWidth(0.4); c.setDash(2, 2); c.line(cx + half, y, cx + 59, y); c.setDash()
nota(cx + 62, 126, 'widest part: used as the passage width', 7)
nota(cx + 62, 86, 'No carried object. Arm swing while', 7)
nota(cx + 62, 77, 'walking is not included.', 7)
c.setFillColor(HexColor('#34495e')); c.roundRect(352, 68, 42, 11, 3, fill=1, stroke=0); c.rect(356, 79, 12, 14, fill=1, stroke=0)
cota_h(352, 394, 60, 'foot length 210', 48)
nota(352, 98, 'foot, side view', 7)

# 5 lista
panel(430, 40, 382, 250, '5 · Check list')
filas = [('Door frame', '782'), ('Door, free passage (door open)', '743'), ('Sofa corner to box corner', '870'),
         ('Summit width (wheels, outside)', '620'), ('Summit length (with casing)', '750'), ('Summit wheel to wheel', '720'),
         ('Summit body height (no lidar)', '390'), ('Summit max height', '550'), ('G1 hand to hand (approx.)', '570'),
         ('G1 elbow to elbow', '500'), ('G1 shoulder to shoulder', '365'), ('G1 hip to hip', '340'),
         ('G1 knee to knee', '300'), ('G1 feet to feet', '270'), ('G1 foot length ("shoe size")', '210'), ('G1 height', '1320')]
c.setFillColor(GREY); c.setFont('Helvetica-Bold', 8.5)
c.drawString(440, 262, 'What'); c.drawRightString(640, 262, 'mm'); c.drawString(660, 262, 'OK'); c.drawString(700, 262, 'Correct value')
y = 248
for n, v in filas:
    c.setFillColor(INK); c.setFont('Helvetica', 9.5); c.drawString(440, y, n)
    c.setFont('Helvetica-Bold', 9.5); c.drawRightString(640, y, v)
    c.setStrokeColor(INK); c.setLineWidth(0.8); c.rect(661, y - 1.5, 9, 9, fill=0, stroke=1)
    c.setStrokeColor(GREY); c.setLineWidth(0.5); c.line(700, y - 1.5, 800, y - 1.5)
    y -= 13.2

c.setFillColor(GREY); c.setFont('Helvetica', 9)
c.drawString(30, 22, 'Measured with a tape measure on 17 Nov 2026 by Adrián and Natan. G1 values and door layout follow Natan\'s sketches.     Checked by: ______________________     Date: ______________')
c.showPage(); c.save(); print('ok')
