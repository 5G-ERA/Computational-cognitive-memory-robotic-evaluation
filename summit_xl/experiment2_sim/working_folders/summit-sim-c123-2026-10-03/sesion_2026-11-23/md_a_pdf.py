#!/usr/bin/python3
"""Markdown sencillo (títulos, párrafos, listas, tablas) a PDF con reportlab.
Uso: /usr/bin/python3 md_a_pdf.py entrada.md salida.pdf"""
import re
import sys
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ss = getSampleStyleSheet()
BODY = ParagraphStyle("b", parent=ss["Normal"], fontName="Helvetica", fontSize=10.5,
                      leading=14.5, spaceAfter=6, alignment=TA_LEFT)
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=17,
                    leading=21, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=12.5,
                    leading=16, spaceBefore=10, spaceAfter=5, keepWithNext=1)
CELL = ParagraphStyle("c", parent=BODY, fontSize=9.5, leading=12.5, spaceAfter=0)
CELLH = ParagraphStyle("ch", parent=CELL, fontName="Helvetica-Bold")


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', t)
    return t


def tabla(filas, ancho):
    filas = [f for f in filas if not re.fullmatch(r"\|[\s:|-]+\|", f)]
    datos = [[c.strip() for c in f.strip().strip("|").split("|")] for f in filas]
    n = len(datos[0])
    largo = [max(len(r[i]) for r in datos) + 2 for i in range(n)]
    total = sum(largo)
    anchos = [max(ancho * x / total, 18 * mm) for x in largo]
    k = ancho / sum(anchos)
    anchos = [a * k for a in anchos]
    cuerpo = [[Paragraph(inline(c), CELLH if i == 0 else CELL) for c in r]
              for i, r in enumerate(datos)]
    t = Table(cuerpo, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF1")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9AA5B1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def lista(items, tipo):
    def uno(texto, hijos):
        cont = [Paragraph(inline(texto), BODY)]
        if hijos:
            cont.append(ListFlowable(
                [ListItem(Paragraph(inline(h), BODY), leftIndent=12) for h in hijos],
                bulletType="bullet", start="–", leftIndent=14))
        return ListItem(cont, leftIndent=14)
    return ListFlowable([uno(t, h) for t, h in items], bulletType=tipo,
                        start=None if tipo == "1" else "•", leftIndent=16)


def main(src, dst):
    doc = SimpleDocTemplate(dst, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm)
    ancho = A4[0] - 40 * mm
    lineas = open(src, encoding="utf-8").read().split("\n")
    out, i = [], 0
    while i < len(lineas):
        l = lineas[i]
        if not l.strip():
            i += 1
        elif l.startswith("# "):
            out.append(Paragraph(inline(l[2:]), H1)); i += 1
        elif l.startswith("## "):
            out.append(Paragraph(inline(l[3:]), H2)); i += 1
        elif l.startswith("|"):
            j = i
            while j < len(lineas) and lineas[j].startswith("|"):
                j += 1
            out += [tabla(lineas[i:j], ancho), Spacer(1, 8)]; i = j
        elif re.match(r"(- |\d+\. )", l):
            tipo = "bullet" if l.startswith("- ") else "1"
            items = []
            while i < len(lineas) and re.match(r"(- |\d+\. |   +- )", lineas[i]):
                x = lineas[i]
                if x.startswith(" "):
                    items[-1][1].append(x.strip()[2:])
                else:
                    items.append((re.sub(r"^(- |\d+\. )", "", x), []))
                i += 1
            out += [lista(items, tipo), Spacer(1, 4)]
        else:
            j = i
            while j < len(lineas) and lineas[j].strip() and not re.match(r"(#|\||- |\d+\. )", lineas[j]):
                j += 1
            out.append(Paragraph(inline(" ".join(lineas[i:j])), BODY)); i = j

    def pie(c, d):
        c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#6B7785"))
        c.drawRightString(A4[0] - 20 * mm, 10 * mm, "%d" % d.page)
    doc.build(out, onFirstPage=pie, onLaterPages=pie)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
