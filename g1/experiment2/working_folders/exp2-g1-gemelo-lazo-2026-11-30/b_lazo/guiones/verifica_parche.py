#!/usr/bin/python3 -I
"""Constructor B (segunda pasada, 30-nov-2026) · revisión MECÁNICA de parche_decision.diff, como si fuera de otro.

No importa ni ejecuta la pila: trabaja con su TEXTO y con su árbol sintáctico (ast). Comprueba:
  1. que el diff, aplicado al original con /usr/bin/patch, da EXACTAMENTE borrador/g1_goto.py (se le pasa la ruta del
     resultado de patch; aquí sólo se comparan huellas);
  2. que el diff no quita ni cambia ningún renglón (sólo añade);
  3. que, quitando del fichero parcheado (a) las tres sentencias nuevas de la cabecera, (b) las cuatro funciones _decide_*
     y (c) los `if` cuya condición empieza por DOOR_DECIDE, el árbol que queda es IDÉNTICO al del original;
  4. que fuera de esos trozos nadie usa los nombres nuevos;
  5. que los nombres temporales nuevos no existían ya en el original (no pisan nada);
  6. qué variables QUE YA EXISTÍAN toca el código nuevo (lo que hay que mirar con lupa).

    /usr/bin/python3 -I -B verifica_parche.py <resultado_de_patch> > ../salidas/verifica_parche.txt
"""
import sys
sys.dont_write_bytecode = True
import ast, hashlib, os, re

AQUI = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(AQUI)
RAIZ = os.path.dirname(B)
ORIG = os.path.join(RAIZ, "fuentes_gpuedge", "pila_parada", "src", "g1_goto.py")
PARCH = os.path.join(B, "borrador", "g1_goto.py")
DIFF = os.path.join(B, "parche_decision.diff")
NUEVOS = {"DOOR_DECIDE", "DOOR_DECIDE_MAX", "_decide_escribe", "_decide_estado", "_decide_lee", "_decide_acusa"}


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def empieza_por_door_decide(test):
    if isinstance(test, ast.Name) and test.id == "DOOR_DECIDE":
        return True
    return (isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) and isinstance(test.values[0], ast.Name)
            and test.values[0].id == "DOOR_DECIDE")


class Poda(ast.NodeTransformer):
    """Quita los `if DOOR_DECIDE…:` (en cualquier sitio) y apunta dónde estaban."""

    def __init__(self):
        self.quitados = []

    def visit_If(self, n):
        if empieza_por_door_decide(n.test):
            self.quitados.append((n.lineno, n.end_lineno, bool(n.orelse)))
            return None
        return self.generic_visit(n)


def main():
    ok = True
    print("original   %s  sha256 %s" % (ORIG, sha(ORIG)))
    print("parcheado  %s  sha256 %s" % (PARCH, sha(PARCH)))
    print("diff       %s  sha256 %s" % (DIFF, sha(DIFF)))

    # 1. patch
    if len(sys.argv) > 1:
        r = sys.argv[1]; igual = sha(r) == sha(PARCH)
        print("\n1. /usr/bin/patch sobre el original → %s: %s" % (sha(r)[:16], "IGUAL que borrador/g1_goto.py" if igual else "DISTINTO"))
        ok &= igual
    # 2. sólo añade
    d = open(DIFF, encoding="utf-8").read().splitlines()
    menos = [l for l in d if l.startswith("-") and not l.startswith("---")]
    mas = [l for l in d if l.startswith("+") and not l.startswith("+++")]
    trozos = [l for l in d if l.startswith("@@")]
    print("\n2. el diff: %d trozos · +%d renglones · −%d renglones → %s" % (len(trozos), len(mas), len(menos), "sólo añade" if not menos else "QUITA renglones"))
    ok &= not menos
    for t in trozos:
        print("     " + t)

    # 3. árbol
    to = open(ORIG, encoding="utf-8").read(); tp = open(PARCH, encoding="utf-8").read()
    Ao = ast.parse(to); Ap = ast.parse(tp)
    cab = []; cuerpo = []
    for n in Ap.body:
        if isinstance(n, ast.FunctionDef) and n.name.startswith("_decide_"):
            cab.append(("función %s" % n.name, n.lineno, n.end_lineno)); continue
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("DOOR_DECIDE", "DOOR_DECIDE_MAX") for t in n.targets):
            cab.append(("asignación %s" % n.targets[0].id, n.lineno, n.end_lineno)); continue
        cuerpo.append(n)
    Ap.body = cuerpo
    poda = Poda(); Ap = poda.visit(Ap); ast.fix_missing_locations(Ap)
    iguales = ast.dump(Ao) == ast.dump(Ap)
    print("\n3. quitando lo nuevo del parcheado, ¿queda el árbol del original? %s" % ("SÍ, idéntico" if iguales else "NO"))
    ok &= iguales
    for q, a, b in cab:
        print("     de cabecera/módulo: %-28s renglones %d–%d del parcheado" % (q, a, b))
    for a, b, tiene_else in poda.quitados:
        print("     `if DOOR_DECIDE…`: renglones %d–%d del parcheado%s" % (a, b, " (¡con else!)" if tiene_else else ""))
        ok &= not tiene_else
    print("     (un `if DOOR_DECIDE…` no lleva `else`: con la variable apagada no entra nada nuevo)")

    # 4. usos de los nombres nuevos fuera de lo quitado
    fuera = [(n.id, n.lineno) for n in ast.walk(Ap) if isinstance(n, ast.Name) and n.id in NUEVOS]
    print("\n4. usos de los nombres nuevos FUERA de lo quitado: %d %s" % (len(fuera), fuera[:5] if fuera else "(ninguno)"))
    ok &= not fuera

    # 5 y 6. nombres que el código nuevo asigna
    Ap2 = ast.parse(tp)
    nav_p = next(n for n in Ap2.body if isinstance(n, ast.FunctionDef) and n.name == "navigate_to")
    nav_o = next(n for n in Ao.body if isinstance(n, ast.FunctionDef) and n.name == "navigate_to")
    nombres_orig = {n.id for n in ast.walk(nav_o) if isinstance(n, ast.Name)}
    asign = set(); leidos = set()
    for n in ast.walk(nav_p):
        if isinstance(n, ast.If) and empieza_por_door_decide(n.test):
            for m in ast.walk(n):
                if isinstance(m, ast.Name):
                    (asign if isinstance(m.ctx, ast.Store) else leidos).add(m.id)
                if isinstance(m, ast.ExceptHandler) and m.name:
                    asign.add(m.name)
    temporales = sorted(a for a in asign if a not in nombres_orig)
    existentes = sorted(a for a in asign if a in nombres_orig)
    print("\n5. nombres NUEVOS que asigna el código nuevo (no existían en navigate_to): %s" % temporales)
    chocan = [t for t in temporales if re.search(r"\b%s\b" % re.escape(t), to)]
    print("   ¿alguno aparece en el original, en cualquier sitio? %s" % (chocan or "ninguno"))
    ok &= not chocan
    print("\n6. variables que YA EXISTÍAN en navigate_to y que el código nuevo ASIGNA: %s" % existentes)
    faltan = sorted(l for l in leidos if l not in nombres_orig and l not in asign and l not in NUEVOS
                    and l not in dir(__builtins__) and l not in ("os", "json", "time", "RUN_ENV", "DOOR_HOLD_S", "g"))
    print("   nombres que el código nuevo LEE y no están ni en navigate_to ni en el módulo conocido: %s" % (faltan or "ninguno"))
    mod = {n.id for n in ast.walk(Ao) if isinstance(n, ast.Name)} | {n.name for n in ast.walk(Ao) if isinstance(n, ast.FunctionDef)}
    sin_def = [l for l in faltan if l not in mod]
    print("   de ésos, sin definir en todo el original: %s" % (sin_def or "ninguno"))
    ok &= not sin_def
    # el SystemExit nuevo de la cabecera
    ifs_cab = [(a, b) for a, b, _ in poda.quitados if b < nav_p.lineno]
    print("\n   `if DOOR_DECIDE…` a nivel de módulo (antes de navigate_to): %s → es el `raise SystemExit` si falta G1_DOOR_HOLD_S" % ifs_cab)
    print("\nRESULTADO: %s" % ("PASA" if ok else "NO PASA"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
