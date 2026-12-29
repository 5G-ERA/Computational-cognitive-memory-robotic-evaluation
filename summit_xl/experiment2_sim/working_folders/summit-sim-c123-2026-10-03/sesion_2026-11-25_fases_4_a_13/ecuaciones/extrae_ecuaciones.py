#!/usr/bin/env python3
"""Extrae TODAS las ecuaciones OMML (m:oMath) del .docx del protocolo de Renxi, en orden,
con la sección en que aparecen (último párrafo-título anterior: «Phase …», «Step …» o un
párrafo entero en negrita) y una forma lineal legible.

Uso: python3 extrae_ecuaciones.py RUTA.docx > ecuaciones.json
No usa nada fuera de la biblioteca estándar. No interpreta: sólo transcribe la estructura
OMML (fracciones, sub/superíndices, acentos, delimitadores, matrices, arrays de ecuaciones).
"""
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def q(ns, t):
    return "{%s}%s" % (ns, t)


def chr_de(nodo, etiqueta_pr, defecto):
    pr = nodo.find(q(M, etiqueta_pr))
    if pr is not None:
        c = pr.find(q(M, "chr"))
        if c is not None:
            return c.get(q(M, "val"), defecto)
    return defecto


def lin(n):
    """Forma lineal de un nodo OMML."""
    t = n.tag
    hijos = list(n)
    if t == q(M, "r"):
        return "".join(x.text or "" for x in n.iter(q(M, "t")))
    if t == q(M, "f"):
        num = lin(n.find(q(M, "num")))
        den = lin(n.find(q(M, "den")))
        return "(%s) / (%s)" % (num, den)
    if t == q(M, "sSub"):
        return "%s_{%s}" % (lin(n.find(q(M, "e"))), lin(n.find(q(M, "sub"))))
    if t == q(M, "sSup"):
        return "%s^{%s}" % (lin(n.find(q(M, "e"))), lin(n.find(q(M, "sup"))))
    if t == q(M, "sSubSup"):
        return "%s_{%s}^{%s}" % (lin(n.find(q(M, "e"))), lin(n.find(q(M, "sub"))),
                                 lin(n.find(q(M, "sup"))))
    if t == q(M, "acc"):
        c = chr_de(n, "accPr", "̂")
        base = lin(n.find(q(M, "e")))
        nombre = {"̂": "hat", "̃": "tilde", "̅": "bar", "̇": "dot"}.get(c, "acc")
        return "%s(%s)" % (nombre, base)
    if t == q(M, "d"):
        pr = n.find(q(M, "dPr"))
        beg, end, sep = "(", ")", ","
        if pr is not None:
            for nom, var in (("begChr", "beg"), ("endChr", "end"), ("sepChr", "sep")):
                c = pr.find(q(M, nom))
                if c is not None:
                    v = c.get(q(M, "val"), "")
                    if var == "beg":
                        beg = v
                    elif var == "end":
                        end = v
                    else:
                        sep = v
        partes = [lin(e) for e in n.findall(q(M, "e"))]
        return beg + (sep + " ").join(partes) + end
    if t == q(M, "func"):
        return "%s(%s)" % (lin(n.find(q(M, "fName"))), lin(n.find(q(M, "e"))))
    if t == q(M, "nary"):
        c = chr_de(n, "naryPr", "∫")
        return "%s_{%s}^{%s}[%s]" % (c, lin(n.find(q(M, "sub"))) if n.find(q(M, "sub")) is not None else "",
                                     lin(n.find(q(M, "sup"))) if n.find(q(M, "sup")) is not None else "",
                                     lin(n.find(q(M, "e"))))
    if t == q(M, "eqArr"):
        return " ⏎ ".join(lin(e) for e in n.findall(q(M, "e")))
    if t == q(M, "m"):
        filas = []
        for mr in n.findall(q(M, "mr")):
            filas.append(" & ".join(lin(e) for e in mr.findall(q(M, "e"))))
        return "[" + " ; ".join(filas) + "]"
    if t == q(M, "bar"):
        return "bar(%s)" % lin(n.find(q(M, "e")))
    if t == q(M, "box") or t == q(M, "borderBox"):
        return "[%s]" % lin(n.find(q(M, "e")))
    if t == q(M, "limLow"):
        return "%s_{%s}" % (lin(n.find(q(M, "e"))), lin(n.find(q(M, "lim"))))
    if t == q(M, "limUpp"):
        return "%s^{%s}" % (lin(n.find(q(M, "e"))), lin(n.find(q(M, "lim"))))
    if t == q(M, "rad"):
        return "sqrt(%s)" % lin(n.find(q(M, "e")))
    if t == q(M, "groupChr"):
        return lin(n.find(q(M, "e")))
    if t.endswith("Pr") or t == q(M, "ctrlPr") or t.startswith("{%s}" % W):
        # propiedades y runs de Word dentro de la matemática: no aportan texto salvo w:t
        if t == q(W, "r"):
            return "".join(x.text or "" for x in n.iter(q(W, "t")))
        return ""
    return "".join(lin(h) for h in hijos)


def texto_parrafo(p):
    """Texto plano del párrafo (sin la matemática)."""
    out = []
    for r in p.iter(q(W, "t")):
        out.append(r.text or "")
    return "".join(out).strip()


def es_titulo(p):
    txt = texto_parrafo(p)
    if not txt:
        return None
    ppr = p.find(q(W, "pPr"))
    if ppr is not None:
        st = ppr.find(q(W, "pStyle"))
        if st is not None and "eading" in st.get(q(W, "val"), ""):
            return txt
    runs = [r for r in p.findall(q(W, "r")) if "".join(x.text or "" for x in r.iter(q(W, "t"))).strip()]
    if runs and all(r.find(q(W, "rPr")) is not None and r.find(q(W, "rPr")).find(q(W, "b")) is not None
                    and r.find(q(W, "rPr")).find(q(W, "b")).get(q(W, "val"), "1") not in ("0", "false")
                    for r in runs) and len(txt) < 140:
        return txt
    return None


def main(ruta):
    with zipfile.ZipFile(ruta) as z:
        raiz = ET.fromstring(z.read("word/document.xml"))
    cuerpo = raiz.find(q(W, "body"))
    seccion = "(antes del primer título)"
    previo = ""
    salida = []
    en_tabla = set()
    for tbl in cuerpo.iter(q(W, "tbl")):
        for p in tbl.iter(q(W, "p")):
            en_tabla.add(id(p))
    for p in cuerpo.iter(q(W, "p")):
        # una celda de tabla en negrita («Values», «Resolution») no es un título de sección
        tit = None if id(p) in en_tabla else es_titulo(p)
        if tit:
            seccion = tit
        maths = [m for m in p.iter(q(M, "oMath"))]
        if maths:
            for m in maths:
                salida.append({"n": len(salida) + 1, "seccion": seccion,
                               "contexto_anterior": previo[:200],
                               "texto_parrafo": texto_parrafo(p)[:200],
                               "lineal": lin(m).strip()})
        txt = texto_parrafo(p)
        if txt and not maths:
            previo = txt
    json.dump(salida, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
