#!/usr/bin/env python3
"""A8 y A9 (7-dic): la entrada de suficiencia de S1e. La regla de S1e (A9 §1): entre los eventos que una calibración deja
cruzar, ningún fallo, y al menos 22. Lo que el mensaje dice de v1: el mayor número de eventos que una calibración de v1 de la
familia (la de la puerta: umbrales en sus canales y, en la validez, const true o umbrales de covarianza) deja cruzar SIN
NINGÚN FALLO. Sin modelos ni red; con el venv c25 (scipy).

Con el CÓDIGO CONGELADO del preregistro, sin tocarlo y sin parámetros ocultos: comun/suficiencia_validez.cota_milp
(3de2eb2f…) con auditoria=False y minimo=22 maximiza la precisión (1, si hay un conjunto sin fallos de al menos 22) y, en el
desempate, el número de permitidos con esa precisión: el mayor conjunto sin fallos, exacto. Contraste con la familia sin la
validez de covarianzas (§12 del preregistro dice 47): el árbol congelado de suficiencia_v1 (_mayor_sin_fallos) y el mismo
MILP, que tienen que coincidir.

    genera DESTINO      escribe el JSON canónico (0444) y su sha256
"""
import hashlib, json, os, sys, time
MAQ = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
R3 = os.path.dirname(MAQ)
sys.path.insert(0, MAQ)
from comun import condiciones as CC, entradas as E, suficiencia_v1 as SV, suficiencia_validez as SVV   # noqa: E402

CONGELADO = {os.path.join(MAQ, "comun", "suficiencia_v1.py"): "716c98afef26fe5d6e311d907f11bdc0f03dffc85ac9aea4ee6f087533b1a792",
             os.path.join(MAQ, "comun", "suficiencia_validez.py"): "3de2eb2fdf020556d93a323084940e4e7751e01c3c4d0071052e7cc3757bfe1d"}
EVENTOS_S1 = (os.path.join(R3, "eventos", E.EVENTOS["S1"][0]), E.EVENTOS["S1"][1])


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(argv):
    for ruta, h in list(CONGELADO.items()) + [EVENTOS_S1]:
        if sha(ruta) != h:
            sys.exit("PARA: %s no tiene su sha256 fijado" % ruta)
    if len(argv) != 2 or argv[0] != "genera" or os.path.exists(argv[1]):
        sys.exit("uso: genera DESTINO (que no exista)")
    with open(EVENTOS_S1[0], encoding="utf-8") as f:
        ev = [json.loads(l) for l in f if l.strip()]
    filas, sin_canal, laser_desconocido = SV.filas_de(ev, "S1")
    m = E.MIN_PERMITIDOS_S1E
    t0 = time.time()
    b9, info9 = SVV.cota_milp(filas, SVV.FAMILIA_CON_VALIDEZ, auditoria=False, minimo=m)
    t9 = round(time.time() - t0, 1)
    b5, info5 = SVV.cota_milp(filas, SV.FAMILIA, auditoria=False, minimo=m)
    arbol5, nodos5 = SV._mayor_sin_fallos(SV._Datos(filas), SV.FAMILIA)
    for b in (b9, b5):
        if b is not None and b[0] != 1:
            sys.exit("PARA: ninguna calibración sin fallos con al menos %d permitidos (precisión %s)" % (m, b[0]))
    if b5 is None or b5[1] != arbol5:
        sys.exit("PARA: sin la validez, el MILP (%s) y el árbol (%d) no coinciden" % (b5, arbol5))
    out = {"clase": "S1", "bajo": "v1", "eventos": len(ev), "sin_canal": sin_canal, "laser_desconocido": laser_desconocido,
           "exitos": sum(f[5] for f in filas), "familia": dict(SV.TEXTO_FAMILIA),
           "regla": "sin falsos positivos (enmienda A9 §1): ningún fallo entre los permitidos y al menos 22",
           "minimo_permitidos": m,
           "mayor_sin_fallos": None if b9 is None else {"permitidos": b9[1], "exitos": b9[2]},
           "mayor_sin_fallos_sin_validez": {"permitidos": b5[1], "exitos": b5[2]},
           "busqueda": {"con_validez": info9, "sin_validez": {"milp": info5, "arbol_nodos": nodos5}}}
    b = CC.canon(out).encode("utf-8")
    os.makedirs(os.path.dirname(argv[1]), exist_ok=True)
    fd = os.open(argv[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    with os.fdopen(fd, "wb") as f:
        f.write(b)
    print(json.dumps({"escrito": argv[1], "sha256": sha(argv[1]), "con_validez": out["mayor_sin_fallos"],
                      "sin_validez": out["mayor_sin_fallos_sin_validez"], "segundos_con_validez": t9,
                      "segundos_total": round(time.time() - t0, 1)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
