#!/usr/bin/env python3
# cov_registro.py REGISTRO.jsonl · 23-dic-2026 · en el Mac. Del registro de una parada lee SÓLO la covarianza de AMCL
# (covarianza_amcl, allá donde esté) y dice la dispersión como la mira la guarda del conductor (supervisor congelado):
# raíz de (var x + var y) frente a 0,11154918217895692 m y sigma del rumbo frente a 5,7514314146889625 grados.
# NO imprime poses ni ningún otro campo (vale también para una parada pedida por el modelo).
import json, math, sys

LIM_M, LIM_G = 0.11154918217895692, 5.7514314146889625


def busca(o, ruta, sale):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "covarianza_amcl" and isinstance(v, list) and len(v) == 36:
                sale.append((ruta + "/" + k, v))
            else:
                busca(v, ruta + "/" + str(k), sale)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            busca(v, ruta + "/%d" % i, sale)


def main():
    if len(sys.argv) != 2:
        sys.exit("uso: cov_registro.py REGISTRO.jsonl")
    n = 0
    lineas = 0
    for li, l in enumerate(open(sys.argv[1], encoding="utf-8", errors="replace"), 1):
        l = l.strip()
        if not l:
            continue
        lineas += 1
        try:
            j = json.loads(l)
        except Exception:
            continue
        sale = []
        busca(j, "", sale)
        for ruta, c in sale:
            n += 1
            sx, sy, sg = math.sqrt(max(c[0], 0)), math.sqrt(max(c[7], 0)), math.degrees(math.sqrt(max(c[35], 0)))
            r = math.sqrt(max(c[0], 0) + max(c[7], 0))
            dentro = r <= LIM_M and sg <= LIM_G
            print("línea %d · %s · sx %.3f m · sy %.3f m · raíz %.3f m (límite %.4f) · rumbo %.1f° (límite %.2f) → %s (margen %.3f m)"
                  % (li, ruta.split("/")[-2] if ruta.count("/") > 1 else "raíz", sx, sy, r, LIM_M, sg, LIM_G,
                     "DENTRO" if dentro else "FUERA", LIM_M - r))
    print("registro de %d líneas · covarianzas encontradas: %d" % (lineas, n))


if __name__ == "__main__":
    main()
