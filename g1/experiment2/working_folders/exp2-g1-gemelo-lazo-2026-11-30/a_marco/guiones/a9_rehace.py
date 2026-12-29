#!/usr/bin/env python3
"""A9 · Vuelve a correr los guiones heredados (a2, a1, a3) SIN pisar lo heredado · segunda pasada, 30-nov-2026.

Los guiones del agente cortado escriben en a_marco/ y a_marco/salidas/. Aquí se les cambia sólo DÓNDE escriben
(comun_a.A y comun_a.SAL → a_marco/rehecho/), se corren tal cual con runpy y se compara lo que sale con lo heredado,
campo a campo, sin contar fechas ni tiempos. Así marco_gemelo.json (huella 4f250811…) no se toca.

Uso: /usr/bin/python3 -I a9_rehace.py a2|a1|a3|compara
"""
import json, os, runpy, sys
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun_a as K

HEREDADO_A, HEREDADO_SAL = K.A, K.SAL
K.A = HEREDADO_A + "/rehecho"; K.SAL = K.A + "/salidas"
IGNORA = {"hecho", "fecha", "segundos", "ruta"}


def difs(a, b, camino=""):
    """Lista de diferencias entre dos objetos JSON (números con tolerancia 1e-9)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in IGNORA:
                continue
            if k not in a or k not in b:
                out.append("%s/%s: sólo en %s" % (camino, k, "heredado" if k in a else "rehecho")); continue
            out += difs(a[k], b[k], camino + "/" + str(k))
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append("%s: longitudes %d y %d" % (camino, len(a), len(b)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += difs(x, y, "%s[%d]" % (camino, i))
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        if abs(a - b) > 1e-9:
            out.append("%s: %r ≠ %r" % (camino, a, b))
    elif a != b:
        sa, sb = str(a), str(b)
        out.append("%s: %s ≠ %s" % (camino, sa[:80], sb[:80]))
    return out


def compara():
    pares = [(HEREDADO_A + "/marco_gemelo.json", K.A + "/marco_gemelo.json")]
    for n in sorted(os.listdir(HEREDADO_SAL)):
        if n.endswith(".json") and n[:2] in ("a1", "a2", "a3"):
            pares.append((HEREDADO_SAL + "/" + n, K.SAL + "/" + n))
    total = 0
    for h, r in pares:
        if not os.path.exists(r):
            print("FALTA el rehecho de", os.path.basename(h)); total += 1; continue
        D = difs(json.load(open(h, encoding="utf-8")), json.load(open(r, encoding="utf-8")))
        print("%-46s %s" % (os.path.basename(h), "IGUAL (sin contar fechas)" if not D else "%d DIFERENCIAS" % len(D)))
        for d in D[:12]:
            print("    ", d)
        total += len(D)
    for n in ("a1_cajas_puerta.txt", "a3_rejilla_compacta.txt"):
        a = open(HEREDADO_SAL + "/" + n, encoding="utf-8").read(); b = open(K.SAL + "/" + n, encoding="utf-8").read() if os.path.exists(K.SAL + "/" + n) else None
        print("%-46s %s" % (n, "IGUAL" if a == b else "DISTINTO")); total += (a != b)
    a = open(HEREDADO_SAL + "/a3_rejillas.txt", encoding="utf-8").read().split("\n", 1)[1]
    b = open(K.SAL + "/a3_rejillas.txt", encoding="utf-8").read().split("\n", 1)[1] if os.path.exists(K.SAL + "/a3_rejillas.txt") else None
    print("%-46s %s" % ("a3_rejillas.txt (sin la línea de la fecha)", "IGUAL" if a == b else "DISTINTO")); total += (a != b)
    print("TOTAL de diferencias: %d → %s" % (total, "PASA" if total == 0 else "NO PASA"))
    return 0 if total == 0 else 1


if __name__ == "__main__":
    que = sys.argv[1]
    if que == "compara":
        sys.exit(compara())
    guion = {"a2": "a2_marco_gemelo.py", "a1": "a1_puerta_mundo.py", "a3": "a3_tres_mapas.py"}[que]
    sys.argv = [guion]
    runpy.run_path(os.path.join(AQUI, guion), run_name="__main__")
