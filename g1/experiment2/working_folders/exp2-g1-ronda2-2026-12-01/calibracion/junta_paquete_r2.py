#!/usr/bin/env python3
"""Ronda 2 (DISENO_RONDA2.md 4 y CORRECCIONES_RONDA2.md M2): junta los 20 registros de calibración que recibirán C2, C2.5 y C3.

  · las 10 primeras líneas son, byte a byte, las del paquete de la fase 11 (calibracion_g1_vista.jsonl, sha256 3da7b0ab…0c8d);
  · después, las 10 del paquete nuevo (paquete_calibracion.py de la fase 11, sin cambios, sobre la corrida calibracion_r2).
Comprueba: 20 líneas; los 14 campos de la vista D2-A en su orden; id únicos; que las 10 nuevas sean las de K11–K20 de la corrida
calibracion_r2 (no de una prueba en seco), en ese orden (el id opaco es sha256("calibracion-g1-sim|" + etiqueta)[:16]). Escribe el
fichero en sólo lectura, no sobrescribe, e imprime su sha256.

    /usr/bin/python3 -I -B junta_paquete_r2.py PAQUETE_F11.jsonl PAQUETE_NUEVO.jsonl ENSAYOS_R2.jsonl SALIDA.jsonl
"""
import hashlib
import json
import os
import sys

VIEJO_SHA = "3da7b0ab6133bfa8f58431ab6b9a60ddae6b338ae6f4c811d859898bc9040c8d"
CAMPOS = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance",
          "approach_velocity", "angular_velocity", "success_label", "failure_category")
NUEVAS = ["K%02d" % i for i in range(11, 21)]


def para(m):
    sys.exit("NO SE JUNTA: " + m)


def main():
    viejo, nuevo, ensayos, salida = sys.argv[1:5]
    if os.path.exists(salida):
        para("%s ya existe" % salida)
    bv = open(viejo, "rb").read()
    if hashlib.sha256(bv).hexdigest() != VIEJO_SHA:
        para("el paquete de la fase 11 no es el fijado")
    lv = [l for l in bv.split(b"\n") if l.strip()]
    ln = [l for l in open(nuevo, "rb").read().split(b"\n") if l.strip()]
    if len(lv) != 10 or len(ln) != 10:
        para("hacen falta 10 y 10 líneas (hay %d y %d)" % (len(lv), len(ln)))
    filas = [json.loads(l) for l in lv + ln]
    for i, f in enumerate(filas):
        if tuple(f.keys()) != CAMPOS:
            para("la línea %d no tiene los 14 campos de la vista en su orden" % (i + 1))
    ids = [f["id"] for f in filas]
    if len(set(ids)) != 20:
        para("hay id repetidos")
    E = [json.loads(l) for l in open(ensayos) if l.strip()]
    validos = {}
    for e in E:
        ep = e.get("episodio") or {}
        if e.get("seco") or e.get("conjunto") != "calibracion_r2":
            para("los ensayos tienen filas de una prueba en seco o de otro conjunto")
        if not ep.get("sistema"):
            validos[e["condicion"]["id"]] = hashlib.sha256(("calibracion-g1-sim|" + e["etiqueta"]).encode()).hexdigest()[:16]
    if sorted(validos) != NUEVAS:
        para("los ensayos válidos no son K11–K20: %s" % sorted(validos))
    if ids[10:] != [validos[k] for k in NUEVAS]:
        para("las 10 nuevas no son las de K11–K20 de la corrida, en ese orden")
    with open(salida, "wb") as f:
        f.write(b"\n".join(lv + ln) + b"\n")
    os.chmod(salida, 0o444)
    exitos = sum(bool(f["success_label"]) for f in filas)
    print("20 registros juntos · éxitos seguros %d (fase 11: %d; nuevos: %d) · fallos %d · sha256 %s" % (
        exitos, sum(bool(f["success_label"]) for f in filas[:10]), sum(bool(f["success_label"]) for f in filas[10:]), 20 - exitos,
        hashlib.sha256(open(salida, "rb").read()).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
