#!/usr/bin/env python3
"""El entorno de corre_rt.sh sale del ACTA, no de la terminal · RONDA 6, 26-nov-2026 (REVISION_RONDA5 §1.3 G3, §2.3 y §4).

  python3 -I -B entorno_acta.py exporta ACTA SHA    → palabras «VAR=valor» (entre comillas de shell) para «env -i»: los
        valores del acta (los null, sin poner) y los de la sesión (ACTA, ACTA_SHA, CONGELADO_SHA, CERROJO_FD). Se niega
        (exit 3, motivo en stdout) si el acta no casa con el sha tecleado o si el entorno de quien llama trae una variable
        DEL ACTA con otro valor (p. ej. HOLGURA_ZONA=todo, SINC=0, PY_RT a otro python): eso no se tapa, se para.
  python3 -I -B entorno_acta.py comprueba ACTA SHA  → exit 0 si el entorno es EXACTAMENTE el del acta (más los de la sesión
        y los que pone bash); si no, exit 3 y el motivo.
  python3 -I -B entorno_acta.py muestra ACTA SHA    → el acta en texto llano (lo mismo que imprime escribe_acta.py).
  RONDA 7 (REVISION_RONDA6 R1 y R2): python3 -I -B entorno_acta.py trabajo ACTA SHA CONGELADO_SHA BANCO NOMBRE LISTA DEST
        → «SELLO='…'» para el shell, si el trabajo está en el conjunto del acta con ESA lista y ESE destino; el sello lleva
        congelado, acta, trial_id, lote:línea y lista (rt/acta.sello). exit 3 si no está o no casa; exit 4 si el trabajo
        ya está guardado (o tiene su .jsonl) en OTRO banco del acta: un ensayo no se corre dos veces.
Python de la biblioteca estándar; -I: no lee PYTHONPATH ni nada del entorno; -B: no deja __pycache__ en rt/.
"""
import os, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import acta as AC   # noqa: E402


def main():
    if not ((len(sys.argv) == 4 and sys.argv[1] in ("exporta", "comprueba", "muestra")) or (len(sys.argv) == 9 and sys.argv[1] == "trabajo")):
        print("uso: entorno_acta.py exporta|comprueba|muestra ACTA SHA · trabajo ACTA SHA CONGELADO_SHA BANCO NOMBRE LISTA DEST"); sys.exit(2)
    orden, ruta, s = sys.argv[1:4]
    try:
        A = AC.lee(ruta, s)
    except AC.Rechazo as e:
        print("acta: %s" % e); sys.exit(3)
    if orden == "trabajo":                                            # RONDA 7
        cs, banco, nombre, lista, dest = sys.argv[4:9]
        if not AC.HEX64.match(cs):
            print("CONGELADO_SHA %r: hacen falta los 64 caracteres" % cs); sys.exit(3)
        try:
            e = AC.entrada(A, nombre)
        except AC.Rechazo as ex:
            print(ex); sys.exit(3)
        L = AC.nombre_lista(A, lista)                                 # RONDA 8: o de las generadas de D4
        if (L, dest) != (e["lista"], e["destino"]):
            print("%s: el acta le da la lista %s y el destino %s, no %s %s" % (nombre, e["lista"], e["destino"], L, dest)); sys.exit(3)
        if not any(os.path.realpath(AC.ab(A, b)) == os.path.realpath(banco) for b in A.get("bancos") or []):
            print("el banco %s no está en el acta" % banco); sys.exit(3)
        otros = AC.guardado_en_otro_banco(A, banco, nombre, dest)
        if otros:
            print("%s ya está en %s: no se corre otra vez" % (nombre, ", ".join(otros))); sys.exit(4)
        # RONDA 8: y la ruta de la lista (rv_guiones/listas o, si es generada, rt_D4_sellado/listas), para la cola
        print("SELLO=%s; LISTA_RUTA=%s" % (shlex.quote(AC.sello(A, cs, nombre)), shlex.quote(os.path.join(AC.dir_listas(A), e["lista"])))); return
    if orden == "muestra":
        print(AC.resumen(A)); return
    env = dict(os.environ)
    if orden == "comprueba":
        malos = AC.comprueba_entorno(A, env, estricto=True)
        if malos:
            print("entorno: %s" % "; ".join(malos)); sys.exit(3)
        return
    V = AC.valores(A)
    distintos = ["%s=%r y el acta dice %r" % (k, env[k], V.get(k)) for k in AC.DE_EXPERIMENTO if k in env and env[k] != V.get(k)]
    distintos += ["%s=%r puesto y el acta lo quiere sin poner" % (k, env[k]) for k in AC.SIN_PONER_EXPERIMENTO if k in env]
    if distintos:
        print("entorno de quien lanza: %s" % "; ".join(distintos)); sys.exit(3)
    try:
        e = AC.entorno_para_hijos(A, ACTA=A["_ruta"], ACTA_SHA=A["_sha"], CONGELADO_SHA=env.get("CONGELADO_SHA"),
                                  CERROJO_FD=env.get("CERROJO_FD"))
    except AC.Rechazo as ex:
        print("entorno: %s" % ex); sys.exit(3)
    print(" ".join(shlex.quote("%s=%s" % (k, v)) for k, v in sorted(e.items())))


if __name__ == "__main__":
    main()
