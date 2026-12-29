#!/usr/bin/env python3
"""Compara dos ficheros de parametros de Nav2 (YAML sencillo) clave a clave.

Uso: python3 compara.py ROBOT.yaml BANCO.yaml [seccion ...]
No usa PyYAML (no esta en el Mac): aplana por sangria. Vale para mapas
anidados, listas en linea y listas de bloque. Da la linea de cada clave.
"""
import sys


def sin_comentario(s):
    out, q = [], None
    for ch in s:
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#":
            break
        out.append(ch)
    return "".join(out).rstrip()


def aplana(ruta):
    d = {}
    pila = []  # (sangria, clave)
    for n, cruda in enumerate(open(ruta, encoding="utf-8"), 1):
        l = sin_comentario(cruda.rstrip("\n"))
        if not l.strip() or l.strip() == "---":
            continue
        sang = len(l) - len(l.lstrip(" "))
        t = l.strip()
        if t.startswith("- ") or t == "-":
            # elemento de lista de bloque: cuelga de la ultima clave abierta
            while pila and pila[-1][0] > sang:
                pila.pop()
            # una lista puede ir a la misma sangria que su clave
            padre = ".".join(k for _, k in pila)
            v, ln = d.get(padre, ([], n))
            if not isinstance(v, list):
                v = []
            v.append(t[1:].strip())
            d[padre] = (v, ln)
            continue
        while pila and pila[-1][0] >= sang:
            pila.pop()
        if ":" not in t:
            continue
        k, _, v = t.partition(":")
        k, v = k.strip().strip("\"'"), v.strip()
        pila.append((sang, k))
        clave = ".".join(x for _, x in pila)
        if v == "":
            d.setdefault(clave, ([], n))  # puede ser mapa o lista de bloque
        else:
            d[clave] = (v, n)
    # quita los nodos-mapa vacios (los que tienen hijos)
    claves = list(d)
    for k in claves:
        if d[k][0] == [] and any(o.startswith(k + ".") for o in claves):
            del d[k]
    return d


def norma(v):
    if isinstance(v, list):
        return "[" + ", ".join(norma(x) for x in v) + "]"
    s = str(v).strip()
    if s.startswith("[") and s.endswith("]"):
        return "[" + ", ".join(norma(x) for x in s[1:-1].split(",") if x.strip()) + "]"
    s = s.strip("\"'")
    if s.lower() in ("true", "false"):
        return s.lower()
    try:
        return repr(float(s))
    except ValueError:
        return s


def main():
    a, b = aplana(sys.argv[1]), aplana(sys.argv[2])
    secs = sys.argv[3:]

    def vale(k):
        return not secs or any(k.startswith(s + ".") for s in secs)

    ka = {k for k in a if vale(k)}
    kb = {k for k in b if vale(k)}
    print("### CAMBIA DE VALOR (robot -> banco)")
    for k in sorted(ka & kb):
        if norma(a[k][0]) != norma(b[k][0]):
            print(f"~ {k}\n    robot L{a[k][1]}: {norma(a[k][0])}\n    banco L{b[k][1]}: {norma(b[k][0])}")
    print("\n### SOLO EN EL ROBOT (el banco no lo lleva)")
    for k in sorted(ka - kb):
        print(f"- {k} = {norma(a[k][0])}   (robot L{a[k][1]})")
    print("\n### SOLO EN EL BANCO (el robot no lo lleva)")
    for k in sorted(kb - ka):
        print(f"+ {k} = {norma(b[k][0])}   (banco L{b[k][1]})")
    print(f"\n# iguales: {sum(1 for k in ka & kb if norma(a[k][0]) == norma(b[k][0]))}")


if __name__ == "__main__":
    main()
