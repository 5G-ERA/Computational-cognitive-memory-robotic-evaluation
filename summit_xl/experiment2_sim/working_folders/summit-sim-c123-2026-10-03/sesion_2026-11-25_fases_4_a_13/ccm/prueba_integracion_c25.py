#!/usr/bin/env python3
"""Integración CCM ← C2.5 de la pieza c25/ (su congelado SINTÉTICO de prueba) · 25-nov-2026.

Clasificador: c25/prueba_sintetica/rapida_logistica/C25_CONGELADO.json (modelo sintético de la pieza c25, no de la
recogida). Vistas: las MÍAS (prueba_sintetica/sint_vista_*.jsonl, de prueba_ccm.py). No se mira si el mapa «tiene
sentido»: ese modelo se entrenó en otro mundo sintético. Lo que se prueba es la tubería.

  nice -n 15 ../c25/.venv/bin/python3 prueba_integracion_c25.py
"""
import copy, hashlib, json, os, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(AQUI, "prueba_sintetica")
# O-7 (25-nov): rapida_logistica/ ya no existe; el congelado sintético final de c25 es congelado_a/ (el de prueba_c25.py)
MAN = os.path.join(os.path.dirname(AQUI), "c25", "prueba_sintetica", "congelado_a", "C25_CONGELADO.json")
RES = []


def comprueba(n, ok, det=""):
    RES.append(ok); print("%-8s %s  %s" % ("PASA" if ok else "NO PASA", n, det), flush=True)


def corre(salida):
    cmd = [sys.executable, os.path.join(AQUI, "ccm.py"), "--c25", os.path.join(AQUI, "adaptador_c25.py"), "--c25-congelado", MAN,
           "--vista-d2a", os.path.join(OUT, "sint_vista_D2-A.jsonl"), "--geometria-analitica", os.path.join(OUT, "sint_geometria.json"),
           "--contexto", os.path.join(AQUI, "contexto_fijo.json"), "--salida", salida]
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    if not os.path.exists(os.path.join(OUT, "sint_vista_D2-A.jsonl")):
        sys.exit("antes: python3 prueba_ccm.py (genera las vistas sintéticas)")
    man = json.load(open(MAN))
    a, b = os.path.join(OUT, "ccm_c25_1.json"), os.path.join(OUT, "ccm_c25_2.json")
    r1 = corre(a); r2 = corre(b)
    comprueba("I1 ccm.py + adaptador sobre el congelado de c25: sale 0 dos veces", r1.returncode == 0 and r2.returncode == 0,
              (r1.stdout + r1.stderr).strip()[-300:])
    if r1.returncode:
        sys.exit(1)
    o1, o2 = json.load(open(a)), json.load(open(b))
    R1 = o1["reglas"]["R1_alto_exito"]; oof = man["seleccion"]["ganador_metricas_oof_D3"]["ece_10"]
    # cambiada el 25-nov (O-1 a): H usa el MISMO τ que la decisión de C2.5; la ECE fuera de pliegue llega igual (R8)
    comprueba("I2 t* = umbral del manifiesto, τ de H = t* (docx Step 11.1) y ECE fuera de pliegue presente",
              R1["t_estrella"] == man["umbral"]["valor"] and R1["tau_alto_exito"] == man["umbral"]["valor"]
              and R1["regla"] == "R1_TAU_C25" and abs(R1["ece_d3"] - oof) < 1e-12,
              "t*=%.3f ECE=%.4f τ=%.4f |H|=%d componentes=%d elegido=%s" % (R1["t_estrella"], R1["ece_d3"], R1["tau_alto_exito"],
                                                                           R1["n_celdas_H"], o1["componentes_6vecindad"], o1["seleccion"]["elegido"]))
    comprueba("I3 sha del congelado en la procedencia = el del manifiesto", o1["procedencia"]["c25_sha256"] == man["congelado"]["sha256"])
    q = lambda o: hashlib.sha256(json.dumps({k: v for k, v in o.items() if k != "fecha"}, sort_keys=True).encode()).hexdigest()
    comprueba("I4 determinista (dos corridas, sin la fecha)", q(o1) == q(o2), q(o1)[:16])
    comprueba("I5 avisos del adaptador presentes", isinstance(o1["procedencia"]["avisos_c25"], dict), str(o1["procedencia"]["avisos_c25"]))
    print("\n%d de %d pasan" % (sum(RES), len(RES))); sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
