#!/usr/bin/env python3
"""25-dic. Busca en el CODIGO de la maquinaria (solo .py) donde se fijan 'regla', 'motivo_largo', 'no_parseable'.
No abre nada de tandas, congeladas, salidas ni respuestas."""
import os, re, sys
ROOT = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
VETO = ["reserva","held","h_val","h_conf","sellad","conf-sim","f18_casos","f22_confirmacion","bloqueB","SIN_ABRIR","etiquetas","historia","referencia","ids_privados","solo_auditoria","validacion_d3","G18_B_","REGISTRO_SESION","d4/","D4_","privado","tandas","congelad","salidas","respuesta","llamada_","razonamiento","mensajes","peticion","relevo_"]
PAT = re.compile(sys.argv[1])
n = 0
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if not any(v in os.path.join(dp, d) + "/" for v in VETO) and not d.startswith(".") and d != "__pycache__"]
    for f in sorted(fn):
        p = os.path.join(dp, f)
        if not f.endswith(".py") or any(v in p for v in VETO):
            continue
        try:
            L = open(p, encoding="utf-8").read().split("\n")
        except Exception:
            continue
        for i, l in enumerate(L, 1):
            if PAT.search(l):
                print("%s:%d: %s" % (p.replace(ROOT + "/", ""), i, l.strip()[:230])); n += 1
                if n > 120: sys.exit(0)
