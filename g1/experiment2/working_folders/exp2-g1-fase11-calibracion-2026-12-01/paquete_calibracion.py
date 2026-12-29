#!/usr/bin/env python3
"""Los registros de calibración que reciben C2, C2.5 y C3 (fase 11, §16.1: «The resulting records are copied unchanged to all three
methods») · 1-dic-2026, corregido tras la revisión en contra (ADENDA_CALIBRACION.md). Corre en el Mac sobre lo que se trae de gpuedge,
DESPUÉS de clasificar con analiza_fase10_rapido.py.

Escribe:
  DIR_VISTA/calibracion_g1_vista.jsonl   los 14 campos de la vista D2-A, en su mismo orden, uno por ensayo válido, en el orden K01…:
                                         las 11 entradas de la política en el instante de decisión tal como las calculó el bucle (el
                                         «estado» de la decisión de B1), más success_label (= éxito seguro), failure_category (tabla
                                         CAT_V1) y un id opaco. Nada más: ni la posición pedida, ni la clase de la selección, ni nada
                                         del cuerpo del G1. En sólo lectura; no se sobrescribe si ya existe; imprime su sha256.
  HECHOS                                 [{d, l, t, exito, excluido}] en el orden en que se corrieron, para «calibracion_g1.py
                                         siguiente». En otra carpeta: no viaja con la vista.
Válido = B1 cruzó, el registro de la travesía está copiado con su huella, llevaba la rutina apagada y la pila d880bab, y la distancia
se pudo medir. Lo demás es fallo del sistema (no entra en la vista; el bucle lo repite). Si la guarda común parara a B1 («no cruza»),
se informa aparte y no entra: no es un desenlace de B1.
Categoría de un fallo (en este orden): distancia mínima 0,0000 m (a la décima de mm) → 7; < 5 mm → 6; sin «reached»: 8 si alguna
esquina de la caja del cuerpo llegó a d ≤ 0,184 m (la cara de entrada de las jambas del vano en lab.world), 3 si nunca. Un éxito
seguro, categoría vacía, como en la vista D2-A.

    /usr/bin/python3 -I -B paquete_calibracion.py ENSAYOS.jsonl CLASIFICACION.jsonl REGISTROS_DIR DIR_VISTA HECHOS.jsonl
"""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/humo_run2")
import dist_marco as DMK                                       # noqa: E402

CAMPOS = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance",
          "approach_velocity", "angular_velocity", "success_label", "failure_category")          # el orden de la vista D2-A
ENTRADAS = CAMPOS[1:12]
ROCE = 0.005
D_ENTRADA = 0.184           # m: la mayor d de las cajas de lab.world que bordean el hueco (borde interior a ≤ 0,45 m del eje)
CUERPO = (0.30, 0.44)
MARCO = (-3.438, 0.894, 152.95)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def cuerpo_entro(rec):
    """¿Alguna esquina de la caja del cuerpo llegó a d ≤ D_ENTRADA en algún momento de la travesía?"""
    m = float("inf")
    for _, x, y, yw in DMK.poses_interpoladas(rec.get("samples") or []):
        for cx, cy in DMK.rect(x, y, yw, *CUERPO):
            m = min(m, DMK.a_puerta(MARCO, cx, cy, 0.0)[0])
    return m <= D_ENTRADA, (None if m == float("inf") else round(m, 4))


def categoria(c, rec):
    dm = c["dmin_toda_m"]
    if dm == 0.0:
        return 7, None
    if dm < ROCE:
        return 6, None
    if c.get("resultado_pila") != "reached":
        entro, mcorner = cuerpo_entro(rec)
        return (8 if entro else 3), mcorner
    raise ValueError("«cruza y falla» que llega sin roce: no debería existir (%s)" % c.get("condicion"))


def main():
    ens, cla, regs, dir_vista, hechos_ruta = sys.argv[1:6]
    E = [json.loads(l) for l in open(ens) if l.strip()]
    C = [json.loads(l) for l in open(cla) if l.strip()]
    assert len(E) == len(C), "ensayos y clasificación no casan"
    vista_ruta = os.path.join(dir_vista, "calibracion_g1_vista.jsonl")
    if os.path.exists(vista_ruta):
        sys.exit("la vista ya existe: no se sobrescribe (%s)" % vista_ruta)
    vista, hechos, aparte = [], [], []
    for e, c in zip(E, C):
        assert e["politica"] == "B1" and c["politica"] == "B1", "en la calibración sólo hay B1"
        assert e["condicion"]["id"] == c["condicion"], "fila descolocada"
        k = e["condicion"]
        motivo = None
        if c["clase"] == "sistema":
            motivo = "fallo del sistema: %s" % (c.get("nota") or c.get("motivo"))
        elif c["clase"] == "no cruza":
            motivo = "B1 no cruzó (guarda común): no es un desenlace de B1"
        elif c.get("dmin_toda_m") is None:
            motivo = "distancia sin medir"
        elif str(c.get("rutina")) != "0" or not isinstance(c.get("commit"), dict) or c["commit"].get("sha") != "d880bab":
            motivo = "sin la rutina apagada o sin la pila d880bab"
        rec = None
        if motivo is None:
            copia = os.path.join(regs, c["registro"])
            if sha(copia) != c["sha256"]:
                motivo = "la copia del registro no casa con su huella"
            else:
                rec = json.load(open(copia))
        hechos.append(dict(d=k["d"], l=k["l"], t=k["th"], exito=c["clase"] == "éxito seguro", excluido=motivo is not None))
        if motivo is not None:
            aparte.append(dict(condicion=k["id"], etiqueta=e["etiqueta"], motivo=motivo))
            continue
        dec = e["episodio"].get("decisiones") or []
        assert len(dec) == 1 and dec[0]["accion"] == "Cross", "B1 decide una vez y cruza"
        est = dec[0]["estado"]
        r = {x: est[x] for x in ENTRADAS}
        r["success_label"] = c["clase"] == "éxito seguro"
        r["failure_category"], esquina = (None, None) if r["success_label"] else categoria(c, rec)
        r["id"] = hashlib.sha256(("calibracion-g1-sim|" + e["etiqueta"]).encode()).hexdigest()[:16]
        vista.append((k["id"], {x: r[x] for x in CAMPOS}, esquina))
    ids = [z[0] for z in vista]
    assert len(set(ids)) == len(ids), "una condición con dos ensayos válidos"
    vista.sort(key=lambda z: z[0])
    os.makedirs(dir_vista, exist_ok=True)
    with open(vista_ruta, "w") as f:
        for _, r, _ in vista:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(vista_ruta, 0o444)
    with open(hechos_ruta, "w") as f:
        for h in hechos:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
    ex = sum(r["success_label"] for _, r, _ in vista)
    cats = {}
    for _, r, _ in vista:
        if not r["success_label"]:
            cats[str(r["failure_category"])] = cats.get(str(r["failure_category"]), 0) + 1
    print(json.dumps(dict(vista=vista_ruta, sha256=sha(vista_ruta), registros=len(vista), exitos_seguros=ex, fallos=len(vista) - ex,
                          categorias=cats, aparte=aparte,
                          esquina_mas_adentro_de_los_fallos_sin_llegar={k: m for k, _, m in vista if m is not None}),
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
