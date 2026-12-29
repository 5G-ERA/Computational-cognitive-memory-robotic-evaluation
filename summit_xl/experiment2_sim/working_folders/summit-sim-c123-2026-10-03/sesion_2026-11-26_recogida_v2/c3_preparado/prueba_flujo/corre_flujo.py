#!/usr/bin/env python3
"""Flujo entero de C3 sobre el mapa v2 contra el servidor FALSO de 127.0.0.1 · 26-nov-2026. Sin modelo, sin Bedrock.

corre_llm.py llama --modo prueba (el arnés de verdad) → valida → consenso → controles → arnes verifica → escalera.py llm
(y llm-tanda2 en E1). Dos configuraciones: la de las pruebas del 25-nov (con semilla) y una copia «como Bedrock»
(_llm_semilla false, que es lo que dice la plantilla de Bedrock). Código congelado de ../../../sesion_2026-11-25_fases_4_a_13
sin tocar. Escribe RESULTADO.json aquí.
"""
import json, socket, subprocess, sys, time, datetime
from pathlib import Path

R = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03")
LLM = R / "sesion_2026-11-25_fases_4_a_13" / "llm"
ESC = R / "sesion_2026-11-25_fases_4_a_13" / "escalera" / "escalera.py"
ARNES = R / "arnes" / "arnes_api.py"
P = R / "sesion_2026-11-26_recogida_v2" / "c3_preparado"
PREP = P / "prep_C3"
F = P / "prueba_flujo"
RESP = F / "respuestas"
W = F / ("corrida_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
PY = "/usr/bin/python3"
RES = []


def ok(n, c, det=""):
    RES.append({"prueba": n, "pasa": bool(c), "detalle": str(det)[-400:]})
    print(("PASA   " if c else "NO PASA") + "  " + n + ("" if c else "  · " + str(det)[-300:]))


def corre(*a):
    r = subprocess.run(["nice", "-n", "15", PY] + [str(x) for x in a], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def cl(*a):
    return corre(LLM / "corre_llm.py", *a)


def puerto_libre():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); puerto = s.getsockname()[1]; s.close()
    return puerto


def servidor(dir_resp, pet, puerto=None):
    puerto = puerto or puerto_libre()
    p = subprocess.Popen([PY, str(LLM / "pruebas" / "servidor_falso.py"), str(dir_resp), str(puerto), str(pet)])
    time.sleep(0.8)
    return p, puerto


def config(puerto, nombre, sin_semilla):
    c = json.loads((LLM / "pruebas" / "config_prueba_local.json").read_text())
    c["url"] = "http://127.0.0.1:%d/v1/chat/completions" % puerto
    if sin_semilla:
        c["_llm_semilla"] = False
    f = W / "config" / nombre
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(c, indent=1))
    return f


def tanda(nombre, dir_resp, sin_semilla, salida, via_tanda2_escalera=None, puerto=None, cfg=None):
    """En E1 las dos tandas usan el MISMO puerto y el MISMO fichero de configuración (como con Bedrock)."""
    pet = W / ("peticiones_%s.jsonl" % nombre)
    srv, puerto = servidor(dir_resp, pet, puerto)
    try:
        cfg = cfg or config(puerto, "config_%s.json" % nombre, sin_semilla)
        if via_tanda2_escalera:
            rc, out, err = corre(ESC, "llm-tanda2", "--cond", "C3", "--prep", PREP, "--escalera", via_tanda2_escalera,
                                 "--salida", salida, "--modo", "prueba", "--config", cfg)
        else:
            rc, out, err = cl("llama", "--cond", "C3", "--prep", PREP, "--salida", salida, "--modo", "prueba", "--config", cfg)
    finally:
        srv.terminate(); srv.wait()
    ok("%s: 5 llamadas OK por el arnés" % nombre, rc == 0 and out.count('"estado": "OK"') == 5, out + err)
    cuerpos = [json.loads(x) for x in pet.read_text().splitlines()] if pet.exists() else []
    msgs = json.loads((PREP / "mensajes.json").read_text())
    ok("%s: el servidor recibió 5 cuerpos con los mensajes de prep_C3" % nombre,
       len(cuerpos) == 5 and all(b["messages"] == msgs for b in cuerpos), len(cuerpos))
    ok("%s: sin herramientas, sin stream, sin historial" % nombre,
       all(not ({"tools", "stream", "conversation", "previous_response_id"} & set(b)) for b in cuerpos))
    semillas = [b.get("seed") for b in cuerpos]
    r = subprocess.run([PY, str(ARNES), "verifica", str(Path(salida) / "transporte_C3.jsonl"), "--modo", "prueba"],
                       capture_output=True, text=True)
    ok("%s: la cadena del registro del arnés verifica" % nombre, r.returncode == 0, r.stdout + r.stderr)
    for o in ("valida", "consenso", "controles"):
        rc, out, err = cl(o, "--cond", "C3", "--prep", PREP, "--corrida", salida)
        ok("%s: corre_llm %s corre" % (nombre, o), rc == 0, out + err)
    return semillas


def main():
    W.mkdir(parents=True)
    t0 = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    cor = W / "corridas"
    # A · E0 con semilla, B · E0 «como Bedrock», C · sin posición objetivo
    for nombre, resp, ss in (("A_E0_semilla", "E0_cinco_buenas", False), ("B_E0_como_bedrock", "E0_cinco_buenas", True),
                             ("C_E0_sin_objetivo", "sin_objetivo", True)):
        sem = tanda(nombre, RESP / resp, ss, cor / nombre)
        ok("%s: semillas enviadas" % nombre, (all(s is None for s in sem) if ss else len(set(sem)) == 5), sem)
        v = json.loads((cor / nombre / "validacion.json").read_text())
        c = json.loads((cor / nombre / "consenso.json").read_text())
        ok("%s: 5 válidas" % nombre, v["validas"] == [1, 2, 3, 4, 5], v["validas"])
        ok("%s: consenso OK; conexa y dentro de K01 (alcance y holgura por celda: None = no se comprueban, el mapa no trae máscaras)" % nombre,
           c.get("estado") == "OK" and all(x in (True, None) for x in c.get("comprobaciones", {}).values()), {k: c.get(k) for k in ("estado", "motivo", "comprobaciones")})
        rc, out, err = corre(ESC, "llm", "--cond", "C3", "--prep", PREP, "--tanda1", cor / nombre, "--salida", W / ("escalera_" + nombre))
        e = json.loads((W / ("escalera_" + nombre) / "ESCALERA_C3.json").read_text()) if rc == 0 else {}
        ok("%s: escalera → OK en E0" % nombre, e.get("veredicto") == "OK", out + err)
        if nombre.startswith("C_"):
            pol = json.loads((cor / nombre / "politica_consenso_C3.json").read_text())
            ok("C_E0_sin_objetivo: la política congelada no tiene posición objetivo",
               pol.get("objetivo") in (None, {}) and pol.get("target_pose") in (None, {}), {k: pol.get(k) for k in ("objetivo", "target_pose")})
    # D · E1 con semilla y E · E1 «como Bedrock»: tanda 1 con 3 válidas → PENDIENTE_E1 → tanda 2 → escalera
    for nombre, ss in (("D_E1_semilla", False), ("E_E1_como_bedrock", True)):
        c1, c2 = cor / (nombre + "_t1"), cor / (nombre + "_t2")
        pu = puerto_libre(); cfg = config(pu, "config_%s.json" % nombre, ss)
        tanda(nombre + "_t1", RESP / "E1_tanda1_tres_buenas", ss, c1, puerto=pu, cfg=cfg)
        con = json.loads((c1 / "consenso.json").read_text())
        ok("%s: tanda 1 con 3 válidas → SIN_CONSENSO" % nombre, con.get("estado") == "SIN_CONSENSO", con.get("motivo"))
        e1 = W / ("escalera_" + nombre + "_t1")
        rc, out, err = corre(ESC, "llm", "--cond", "C3", "--prep", PREP, "--tanda1", c1, "--salida", e1)
        e = json.loads((e1 / "ESCALERA_C3.json").read_text()) if (e1 / "ESCALERA_C3.json").exists() else {}
        ok("%s: escalera → PENDIENTE_E1" % nombre, e.get("veredicto") == "PENDIENTE_E1", out + err)
        sem2 = tanda(nombre + "_t2", RESP / "E1_tanda2_cinco_buenas", ss, c2, via_tanda2_escalera=e1 / "ESCALERA_C3.json",
                     puerto=pu, cfg=cfg)
        ok("%s: semillas de la tanda 2" % nombre, (all(s is None for s in sem2) if ss else sem2 == [2026112590 + 5 + k for k in range(1, 6)]), sem2)
        e2 = W / ("escalera_" + nombre + "_t1t2")
        rc, out, err = corre(ESC, "llm", "--cond", "C3", "--prep", PREP, "--tanda1", c1, "--tanda2", c2, "--salida", e2)
        e = json.loads((e2 / "ESCALERA_C3.json").read_text()) if (e2 / "ESCALERA_C3.json").exists() else {}
        RES.append({"prueba": "%s: veredicto de la escalera con las dos tandas (informativo)" % nombre, "pasa": True,
                    "detalle": "rc=%d veredicto=%s motivo=%s · %s" % (rc, e.get("veredicto"), e.get("motivo"), (err or out).strip()[-300:])})
        print("INFO     %s: escalera con dos tandas → rc=%d %s · %s" % (nombre, rc, e.get("veredicto"), (e.get("motivo") or err.strip()[-200:])))
        if not ss:
            ok("%s: escalera → OK en E1 (8 de 10)" % nombre, e.get("veredicto") == "OK", out + err)
        else:   # fallo CONOCIDO (LISTO_PARA_LLAMAR.md §3): sin semilla, _misma_preparacion se niega a juntar las tandas
            ok("%s: FALLO CONOCIDO reproducido: sin semilla la escalera se niega a juntar las 10 (no se arregla aquí)" % nombre,
               rc != 0 and "semillas" in (err + out), err + out)
    n = sum(x["pasa"] for x in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"inicio": t0, "fin": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                                  "pasan": n, "total": len(RES), "pruebas": RES}, indent=1, ensure_ascii=False))
    print("%d de %d · %s" % (n, len(RES), W))


if __name__ == "__main__":
    main()
