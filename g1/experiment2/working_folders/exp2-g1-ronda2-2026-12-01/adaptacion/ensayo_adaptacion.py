#!/usr/bin/env python3
"""Ensayo EN SECO de la fase 12, rehecho tras la revisión en contra del 1-dic (DISENO_ADAPTACION.md 20 y ADENDA_ADAPTACION.md).
Sin red ni Bedrock: nada sale de esta máquina. NO se mira nada de las políticas: sólo códigos, recuentos y huellas.

  A. El camino entero por el lanzador nuevo (MANTLE_ENSAYO), en el ORDEN DE VERDAD: primero C3-A y luego C2-A. Escenario
     «…ensayo…» con la copia de con_bedrock.sh sin Llavero, su propio tope y su propio libro, la configuración «pleno» con la url de
     un servidor falso en 127.0.0.1 y una sonda plantada. Se comprueba que al servidor llegan EXACTAMENTE los mensajes de las
     preparaciones_v2 y el cuerpo «pleno», 5 peticiones por tanda, que el libro de la copia reserva 5 por tanda, y el validador sobre
     cada corrida. C2-A: 4 salidas sintéticas con su objetivo en el éxito de calibración a d = 0,80 (el caso que tumbaba la versión
     anterior) y una conexión cerrada → 4 válidas, acuerdo y política escrita.
  B. El validador sobre corridas hechas a mano (sin lanzador): los tres casos que pidió el revisor (objetivo en un éxito a 0,80,
     umbrales de holgura sacados del G1, umbral de covarianza sacado del G1), una respuesta de otro modelo, una cortada por longitud;
     un acuerdo que no cruza nunca (→ FALLIDA); y en C3-A un acople de 5000 °/m (→ rechazado por el tope).
  C. Las puertas del lanzador en REAL, una a una y sin lanzar nada; que una autorización de ensayo se rechaza en real; que el libro
     real no cambia. Y las huellas de los guiones y de las preparaciones que se han probado.
Las salidas sintéticas no copian nada de ninguna política: se escriben aquí con los valores de los registros de calibración.

    /usr/bin/python3 -I -B ensayo_adaptacion.py
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
V2 = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2")
G = V2 / "c2c3_mantle" / "guiones"
sys.path.insert(0, str(G))
sys.path.insert(0, str(AQUI))
sys.dont_write_bytecode = True
import mantle_comun as MC              # noqa: E402
import ensayo_seco_mantle as ES        # noqa: E402
import lanza_adaptacion as LA          # noqa: E402

PY_VAL = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3"
CAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/calibracion/resultados/paquete_20/calibracion_g1_vista_20.jsonl")   # RONDA 2
CFG = LA.K / "config" / "config_mantle_kimi-k2.5.json"
CFG_SHA = "a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27"
MODELO = "moonshotai.kimi-k2.5"
T_ID = {"translation": [0.0, 0.0, 0.0], "rotation_l_theta_deg": 0.0, "linear_scale": 1.0, "angular_scale": 1.0,
        "coupling_deg_per_m": 0.0, "robust_subregion": None, "evidence": [], "limitations": ["ensayo"]}
RES = []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond), detalle))
    print("%s %s%s" % ("PASA  " if cond else "NO PASA", nombre, (" · " + detalle) if detalle else ""), flush=True)


def corre(cmd, env=None, entrada=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, input=entrada)
    return r.returncode, r.stdout, r.stderr


def registro(cal, pose):
    return next(r for r in cal if (round(r["est_d"], 3), round(r["est_l"], 3), round(r["est_theta"], 1)) == pose)


def politica_c2(r, holgura=True, cov=False):
    """Una salida C2 sintética que cruza alrededor del registro r y pone su objetivo en él."""
    cond = [{"box": {"est_d": [round(r["est_d"] - 0.03, 4), round(r["est_d"], 4)],
                     "est_l": [round(r["est_l"] - 0.02, 4), round(r["est_l"] + 0.02, 4)],
                     "est_theta": [round(r["est_theta"] - 2, 2), round(r["est_theta"] + 2, 2)]}}]
    if holgura:
        cond += [{"cmp": {"var": "left_clearance", "op": ">=", "value": max(0.011, round(r["left_clearance"] - 0.003, 4))}},
                 {"cmp": {"var": "right_clearance", "op": ">=", "value": max(0.011, round(r["right_clearance"] - 0.003, 4))}}]
    else:
        cond += [{"cmp": {"var": "left_clearance", "op": ">=", "value": 0.011}},
                 {"cmp": {"var": "right_clearance", "op": ">=", "value": 0.011}}]
    if cov:
        cond += [{"cmp": {"var": "cov_xx", "op": "<=", "value": 6e-5}}, {"cmp": {"var": "cov_yy", "op": "<=", "value": 6e-5}}]
    return {"cross_when": {"all": cond}, "abort_when": {"const": False}, "target_rules": [],
            "default_target": {"est_d": r["est_d"], "est_l": r["est_l"], "est_theta": r["est_theta"]},
            "relationships": [{"variables": ["est_l"], "description": "synthetic test output"}],
            "evidence": [{"claim": "synthetic test output", "record_ids": [r["id"]]}], "limitations": ["synthetic"]}


NUNCA = {"cross_when": {"const": False}, "abort_when": {"const": False}, "target_rules": [], "default_target": None,
         "relationships": [], "evidence": [], "limitations": ["synthetic: never crosses"]}


def corrida_a_mano(D, cond, salidas):
    """salidas: [(texto, {campos de llamada_k.json que cambian})]."""
    D.mkdir(parents=True)
    (D / "corrida.json").write_text(json.dumps({"mensajes_sha256": LA.PREPS[cond][1], "a_mano": "ensayo en seco"}))
    for k, (texto, cambia) in enumerate(salidas, 1):
        (D / ("llamada_%d.txt" % k)).write_text(texto)
        m = {"k": k, "estado": "OK", "modelo_devuelto": MODELO, "modelo_coincide": True, "finish_reason": "stop",
             "texto_sha256": hashlib.sha256(texto.encode()).hexdigest()}
        m.update(cambia)
        (D / ("llamada_%d.json" % k)).write_text(json.dumps(m))


def valida(cond, corrida, dest):
    rc, o, e = corre([PY_VAL, "-I", "-B", str(AQUI / "valida_adaptacion.py"), cond, str(corrida), str(dest)])
    try:
        return json.loads(o.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (e or o).strip()[-300:]}


def tanda(E, Ds, cond, cola):
    env = dict(os.environ, MANTLE_ENSAYO=str(E))
    env.pop("AWS_BEARER_TOKEN_BEDROCK", None)
    aut = E / "real" / cond / "AUTORIZACION_E0.txt"
    rc, o, e = corre(["/usr/bin/python3", "-I", "-B", str(AQUI / "escribe_autorizacion_adaptacion.py"), "--cond", cond,
                      "--salida", str(aut)], env=env, entrada="PRUEBA EN SECO del lanzador de la adaptación: no es un sí de Adrián\n")
    ok("A · %s · autorización de ensayo escrita" % cond, rc == 0 and aut.is_file(), (e or "").strip()[-160:])
    ES.encola(Ds, cola)
    n0 = len(ES.peticiones(Ds))
    salida = E / "real" / cond / "corridas" / ("%s_E0" % cond)
    rc, o, e = corre(["/usr/bin/python3", "-I", "-B", str(AQUI / "lanza_adaptacion.py"), "llama", cond, str(salida), str(CFG),
                      CFG_SHA, str(aut)], env=env)
    ok("A · %s · el lanzador acaba bien" % cond, rc == 0, "rc %d" % rc)
    pet = ES.peticiones(Ds)[n0:]
    men = json.loads((LA.PREPS[cond][0] / "mensajes.json").read_text(encoding="utf-8"))
    cuerpos = [p.get("cuerpo") or {} for p in pet]
    ok("A · %s · 5 peticiones al servidor falso" % cond, len(pet) == 5, "%d" % len(pet))
    ok("A · %s · cada petición lleva EXACTAMENTE los mensajes de la preparación v2" % cond,
       len(cuerpos) == 5 and all(c.get("messages") == men for c in cuerpos))
    pleno = {"model": MODELO, "max_completion_tokens": 65536, "temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
    ok("A · %s · el cuerpo es el de la variante «pleno»" % cond,
       len(cuerpos) == 5 and all(all(c.get(k) == v for k, v in pleno.items()) for c in cuerpos))
    libro = [json.loads(x) for x in (E / "con_bedrock_copia" / "gasto.jsonl").read_text().splitlines() if x.strip()]
    ok("A · %s · el libro de la COPIA reserva 5 llamadas y nombra la adaptación" % cond,
       bool(libro) and libro[-1].get("llamadas") == 5 and ("%s (adaptación" % cond) in libro[-1].get("motivo", ""))
    return valida(cond, salida, E / ("validacion_" + cond))


def main():
    hh = MC.hora("+%Y%m%d_%H%M%S")
    W = AQUI / ("ensayo_seco_" + hh)
    W.mkdir()
    ES.AL, ES.D, ES.V = LA.ALIAS, LA.K, MC.lee_variantes(LA.K)
    ES.MODELO_ID = ES.V["modelo"]
    libro_real = MC.CB_REAL / "gasto.jsonl"
    h_libro0 = sha(libro_real)
    cal = [json.loads(l) for l in open(CAL) if l.strip()]
    k04, k10, k09 = registro(cal, (0.8, 0.08, 0.0)), registro(cal, (0.65, 0.16, -16.0)), registro(cal, (0.5, 0.08, -4.0))
    p080 = politica_c2(k04)
    Ds = W / "servidor"
    proc, puerto = ES.arranca_servidor(Ds)
    try:
        E, info = ES.escenario(W, "adaptacion", puerto)
        ok("A · copia de con_bedrock sin Llavero", info.get("sin_llavero") and info.get("quitado_es_la_clave"))
        ES.planta_sonda(E)
        T_fuera = dict(T_ID, translation=[0.5, 0.0, 0.0])
        res = tanda(E, Ds, "C3A", [{"content": json.dumps(T_ID)}, {"content": json.dumps(T_fuera)}, {"content": "{no es json"},
                                   {"content": json.dumps(dict(T_ID, otra=1))}, {"cierra": True}])
        cod = res.get("codigos", {})
        ok("A · C3A · fuera de límites, mal formada y clave de más rechazadas; la caída, sin texto",
           cod.get("2") == "RECHAZADA" and cod.get("3") == "RECHAZADA" and cod.get("4") == "RECHAZADA" and cod.get("5") == "SIN_TEXTO",
           json.dumps(cod))
        ok("A · C3A · con menos de 4 válidas sale FALLIDA y no escribe política", res.get("estado") == "FALLIDA" and
           not (E / "validacion_C3A" / "politica_consenso_C3A.json").exists(), str(res.get("motivo"))[:100])
        res = tanda(E, Ds, "C2A", [{"content": json.dumps(p080)}] * 4 + [{"cierra": True}])
        cod = res.get("codigos", {})
        ok("A · C2A · objetivo en el éxito a d = 0,80: 4 válidas y 1 sin texto", sorted(cod.values()) == ["OK"] * 4 + ["SIN_TEXTO"],
           json.dumps(cod))
        ok("A · C2A · acuerdo, cruza en la rejilla fija y política escrita", res.get("estado") == "OK" and
           (res.get("cruces_en_la_rejilla_fija") or 0) > 0 and bool(res.get("sha256")),
           "cruces %s %s" % (res.get("cruces_en_la_rejilla_fija"), res.get("error", "")))
    finally:
        proc.terminate()
    # B · el validador sobre corridas hechas a mano
    B = W / "a_mano"
    corrida_a_mano(B / "C2A_casos", "C2A", [(json.dumps(p080), {}), (json.dumps(politica_c2(k10)), {}),
                                            (json.dumps(politica_c2(k09, holgura=False, cov=True)), {}),
                                            (json.dumps(p080), {"modelo_devuelto": "otro.modelo", "modelo_coincide": False}),
                                            (json.dumps(p080), {"finish_reason": "length"})])
    res = valida("C2A", B / "C2A_casos", B / "val_C2A_casos")
    cod = res.get("codigos", {})
    ok("B · C2A · objetivo a 0,80, holguras del G1 y covarianza del G1: las tres válidas",
       [cod.get(k) for k in ("1", "2", "3")] == ["OK", "OK", "OK"], json.dumps(cod))
    ok("B · C2A · otro modelo y salida cortada: no válidas", cod.get("4") == "OTRO_MODELO" and cod.get("5") == "FINISH_length",
       json.dumps(cod))
    corrida_a_mano(B / "C2A_nunca", "C2A", [(json.dumps(NUNCA), {})] * 5)
    res = valida("C2A", B / "C2A_nunca", B / "val_C2A_nunca")
    ok("B · C2A · un acuerdo que no cruza nunca sale FALLIDA", res.get("estado") == "FALLIDA" and "no cruza" in str(res.get("motivo")),
       str(res.get("motivo"))[:120])
    corrida_a_mano(B / "C3A_acople", "C3A", [(json.dumps(dict(T_ID, coupling_deg_per_m=5000.0)), {})] +
                   [(json.dumps(T_ID), {})] * 4)
    res = valida("C3A", B / "C3A_acople", B / "val_C3A_acople")
    por = json.loads((B / "val_C3A_acople" / "validacion_C3A.json").read_text())["por_llamada"] \
        if (B / "val_C3A_acople" / "validacion_C3A.json").exists() else {}
    ok("B · C3A · un acople de 5000 °/m se rechaza por el tope", (por.get("1") or {}).get("codigo") == "RECHAZADA" and
       "acople" in str((por.get("1") or {}).get("motivo")), str((por.get("1") or {}).get("motivo"))[:120])
    # C · puertas en REAL, sin lanzar
    ancla = LA.ancla_kimi()
    ok("C · real · anclas de la tubería", LA.CM.comprueba_anclas(ancla, LA.K, None) == "kimi-k2.5")
    cfg_uso, h_uso, modo, variante = LA.CM.comprueba_config(ancla, LA.K, str(CFG), CFG_SHA, None)
    ok("C · real · configuración «pleno» anclada y aceptada por el arnés", modo == "real" and variante == "pleno")
    for c in ("C3A", "C2A"):
        ok("C · real · preparación v2 de %s fijada" % c, LA.comprueba_prep(c, LA.PREPS[c][0], None) == LA.PREPS[c][1])
        LA.comprueba_salida(c, AQUI / "real" / c / "corridas" / ("%s_E0" % c), AQUI / "real")
        ok("C · real · carpeta de salida de %s libre" % c, True)
    LA.CM.comprueba_sonda_previa(LA.K / "real", h_uso, "real", "pleno")
    ok("C · real · la sonda del 28-nov pasó con esta configuración", True)
    pasa_p, _, mot_p = LA.CP.compara(LA.CM.CARPETA_BEDROCK_REAL / "tope.json", LA.CP.FUENTE, str(CFG))
    ok("C · real · precio", pasa_p, "; ".join(mot_p or []))
    c10 = LA.PT.cabe(LA.CM.CARPETA_BEDROCK_REAL, 10)
    ok("C · real · caben las dos tandas (10 llamadas)", c10[0], "reservado %.2f $; con las 10, %.2f de %.2f $" % (c10[1], c10[1] + c10[2], c10[3]))
    aut = W / "ensayo_adaptacion" / "real" / "C2A" / "AUTORIZACION_E0.txt"
    mot = LA.juzga_autorizacion(aut.read_bytes(), ancla, "C2A", CFG_SHA, LA.PREPS["C2A"][1], None)
    ok("C · real · una autorización de ensayo se rechaza", bool(mot) and "ensayo" in mot.lower(), str(mot)[:100])
    ok("C · real · el libro real no ha cambiado", sha(libro_real) == h_libro0)
    huellas = {f: sha(AQUI / f) for f in ("prepara_adaptacion.py", "lanza_adaptacion.py", "escribe_autorizacion_adaptacion.py",
                                          "valida_adaptacion.py", "ensayo_adaptacion.py")}
    huellas.update({"mensajes_%s" % c: LA.PREPS[c][1] for c in LA.PREPS})
    n_ok = sum(1 for _, p, _ in RES if p)
    print("\nRESUMEN: %d de %d pasan · ensayo en %s" % (n_ok, len(RES), W))
    (W / "RESULTADO.json").write_text(json.dumps({"huellas_probadas": huellas,
                                                  "comprobaciones": [{"comprobacion": n, "pasa": p, "detalle": d} for n, p, d in RES]},
                                                 indent=1, ensure_ascii=False) + "\n")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
