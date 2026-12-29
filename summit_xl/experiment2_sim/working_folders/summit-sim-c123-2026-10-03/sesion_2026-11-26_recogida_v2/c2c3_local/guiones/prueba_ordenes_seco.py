#!/usr/bin/env python3
"""Prueba EN SECO, de punta a punta, de las órdenes de ordenes_C2_local.txt y ordenes_C3_local.txt · 26-nov-2026.

Corre las MISMAS órdenes (las genera escribe_ordenes.ordenes con otra carpeta base), con el MISMO lanzador corre_local.sh
en su camino de pruebas (CORRE_LOCAL_SECO: sin túnel, sin clave, --modo seco) y con las preparaciones REALES (prep_C2_v2,
prep_C3). Sin red, sin modelo, sin Bedrock. Las respuestas son INVENTADAS y van en sobres con la forma de llama.cpp
(razonamiento en reasoning_content), para ejercitar la separación:
  · C2: políticas inventadas válidas por forma (las de c2_preparado/guiones/prueba_c2_v2.py) → E0 con 3 válidas →
        PENDIENTE_E1 → E1 → fusión 8 de 10.
  · C3: respuestas inválidas POR FORMA (no JSON / esquema), para que la validación no compare nada con el mapa →
        E0 sin consenso → PENDIENTE_E1 → E1 → FALLIDA. Quien prepara no mira el mapa.
Lo que escribe consenso (decisiones sobre D3, política) va a ficheros que esta prueba no abre ni imprime: sólo se miran
códigos de salida, veredictos y la separación del razonamiento.
  prueba_ordenes_seco.py        → c2c3_local/prueba_seco_<fecha>/RESULTADO.json
"""
import json, os, shlex, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import escribe_ordenes as EO  # noqa: E402

PY = "/usr/bin/python3"
RES = []
RAZ = "Thinking. A tempting answer is {\"ok\": true} but the records matter."


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else str(detalle)[:400]})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:300]), flush=True)


def sobre(content, razonamiento=RAZ):
    return json.dumps({"id": "seco", "object": "chat.completion", "model": "gpt-oss-120b",
                       "choices": [{"index": 0, "finish_reason": "stop",
                                    "message": {"role": "assistant", "content": content,
                                                "reasoning_content": razonamiento}}]}).encode()


def politica(delta):
    return {"cross_when": {"all": [{"lin": {"terms": {"est_l": 1.0, "est_theta": 0.003}, "abs": True, "op": "<=",
                                            "value": 0.04 + delta}},
                                   {"cmp": {"var": "est_d", "op": "<=", "value": 0.80}}]},
            "abort_when": {"cmp": {"var": "cov_xx", "op": ">", "value": 0.01}},
            "target_rules": [], "default_target": None,
            "relationships": [{"variables": ["est_l", "est_theta"], "description": "invented for a local test"}],
            "evidence": [{"claim": "invented for a local test", "record_ids": []}], "limitations": ["invented"]}


def respuestas(d, contenidos):
    d.mkdir(parents=True)
    for k, t in enumerate(contenidos, 1):
        (d / ("llamada_%d.cuerpo.json" % k)).write_bytes(sobre(t, RAZ + " (%d)" % k))
    return d


def corre(cmd, env=None, salida=None):
    e = dict(os.environ, **(env or {}))
    e.pop("EXP2_GPTOSS_CLAVE", None)
    if salida:
        with open(salida, "w") as f:
            r = subprocess.run(["/bin/bash", "-c", cmd], stdout=f, stderr=subprocess.PIPE, text=True, env=e)
        return r.returncode, "", r.stderr
    r = subprocess.run(["/bin/bash", "-c", cmd], capture_output=True, text=True, env=e)
    return r.returncode, r.stdout, r.stderr


def una_condicion(W, cond, E0, E1):
    base = W / "real" / cond
    L, h = EO.ordenes(cond, base=base)
    por = {n: (t, cmd, kind) for n, t, cmd, kind in L}
    R0, R1 = respuestas(W / ("resp_%s_E0" % cond), E0), respuestas(W / ("resp_%s_E1" % cond), E1)
    cuerpo_sonda = W / ("sonda_%s.cuerpo.json" % cond)
    cuerpo_sonda.write_bytes(sobre('{"ok": true}'))
    sec = lambda n: por[n][1].replace("PALABRAS_DE_ADRIAN", "PRUEBA EN SECO (no es un sí de Adrián)")
    for n in ("1", "2", "3", "4", "5", "6", "7", "8"):
        env = {"CORRE_LOCAL_SECO": str(R0), "CORRE_LOCAL_SECO_CUERPO": str(cuerpo_sonda)}
        rc, o, e = corre(sec(n), env=env, salida=W / ("salida_%s_%s.txt" % (cond, n)))
        if n == "8":
            libro = json.loads((base / ("escalera_%s" % cond) / ("ESCALERA_%s.json" % cond)).read_text())
            ok("%s · orden 8 · escalera tras E0 → PENDIENTE_E1" % cond, rc == 0 and libro.get("veredicto") == "PENDIENTE_E1",
               (rc, e[-300:], libro.get("veredicto")))
        else:
            ok("%s · orden %s · %s · sale 0" % (cond, n, por[n][0][:60]), rc == 0, (rc, e[-300:]))
    s = json.loads((base / "sonda" / "sonda.json").read_text())
    ok("%s · sonda seco: pasa, razonamiento separado (campo aparte) y guardado aparte" % cond,
       s.get("pasa") and s["separacion"]["forma"] == "campo_aparte" and
       (base / "sonda" / "razonamiento" / "llamada_1.reasoning_content.txt").read_text() == RAZ and
       (base / "sonda" / "llamada_1.txt").read_text() == '{"ok": true}', s.get("comprobaciones"))
    auts = [(base / ("AUTORIZACION_%s.txt" % x)).read_text() for x in ("sonda", "E0")]
    ok("%s · autorizaciones: llevan las palabras, la hora de `date`, el paso, el modelo y el sha de la config" % cond,
       all("Sí de Adrián: «PRUEBA EN SECO" in t and "Hora: 2026-" in t and "Paso: " in t and h in t
           and "gpt-oss-120b local" in t for t in auts), auts)
    c0 = base / "corridas" / ("%s_E0" % cond)
    info = json.loads((c0 / "corrida.json").read_text())
    ok("%s · E0 · corrida.json: modo seco (no vale para el acta), semillas base+1…5, separación declarada" % cond,
       info["modo"] == "seco" and info["semillas"] == [2026112590 + k for k in range(1, 6)]
       and "separacion_razonamiento" in info, (info["modo"], info["semillas"]))
    txt = [(c0 / ("llamada_%d.txt" % k)).read_text() for k in range(1, 6)]
    ok("%s · E0 · ninguna llamada_k.txt lleva el razonamiento; las 5 lo tienen en razonamiento/" % cond,
       all("Thinking." not in t for t in txt) and
       all((c0 / "razonamiento" / ("llamada_%d.reasoning_content.txt" % k)).exists() for k in range(1, 6)))
    for n in ("9", "10", "11", "12", "13"):
        rc, o, e = corre(sec(n), env={"CORRE_LOCAL_SECO": str(R1)}, salida=W / ("salida_%s_%s.txt" % (cond, n)))
        ok("%s · orden %s · %s · sale 0" % (cond, n, por[n][0][:60]), rc == 0, (rc, e[-300:]))
    i1 = json.loads((base / "corridas" / ("%s_E1" % cond) / "corrida.json").read_text())
    ok("%s · E1 · semillas base+6…10 (5 llamadas NUEVAS)" % cond,
       i1["semillas"] == [2026112590 + 5 + k for k in range(1, 6)], i1["semillas"])
    lib = json.loads((base / ("escalera_%s_E1" % cond) / ("ESCALERA_%s.json" % cond)).read_text())
    return lib, base, h


def sonda_prueba_canal(W):
    """La sonda con el arnés de verdad (modo prueba) contra un servidor falso con la forma de llama.cpp que sirve /props:
    con las propiedades congeladas llama y pasa; con un build distinto NO llama (0 peticiones POST)."""
    import socket, time
    srv_py = EO.F / "llm" / "pruebas" / "servidor_falso_razonamiento.py"
    c0 = json.loads(EO.CONDS["C2"]["config"].read_text())
    for nombre, build, espera_rc, espera_post in (("canal igual", "b10318-768d2a481", 0, 1),
                                                   ("canal distinto", "b99999-otro", 1, 0)):
        D = W / ("falso_" + nombre.replace(" ", "_"))
        D.mkdir()
        (D / "llamada_1.cuerpo.json").write_bytes(sobre('{"ok": true}'))
        (D / "props.json").write_text(json.dumps({"model_alias": "gpt-oss-120b", "build_info": build,
                                                  "model_path": "/home/icra/modelos/gpt-oss-120b-MXFP4.gguf",
                                                  "default_generation_settings": {"n_ctx": 131072}, "total_slots": 1}))
        s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
        pet = D / "peticiones.jsonl"
        proc = subprocess.Popen([PY, str(srv_py), str(D), str(p), str(pet)])
        try:
            time.sleep(0.8)
            c = dict(c0, url="http://127.0.0.1:%d/v1/chat/completions" % p, url_propiedades="http://127.0.0.1:%d/props" % p,
                     cabecera_clave="ninguna", variable_clave=None,
                     marca_prueba="PRUEBA_LOCAL_SIN_MODELO (servidor_falso_razonamiento.py en 127.0.0.1)")
            fc = D / "config_prueba.json"
            fc.write_text(json.dumps(c, indent=1))
            rc, o, e = corre("%s %s --config %s --mensajes %s --salida %s --modo prueba" % (
                PY, EO.SONDA, fc, EO.V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json", D / "sonda"))
        finally:
            proc.terminate(); proc.wait()
        n_post = len(pet.read_text().splitlines()) if pet.exists() else 0
        ok("sonda prueba · %s · sale %d y hace %d petición(es) de generación" % (nombre, espera_rc, espera_post),
           rc == espera_rc and n_post == espera_post, (rc, n_post, o[-200:], e[-200:]))


def main():
    hora = subprocess.run(["date", "+%Y%m%d_%H%M%S"], capture_output=True, text=True).stdout.strip()
    W = EO.LOCAL / ("prueba_seco_" + hora)
    W.mkdir()
    for cond in ("C2", "C3"):
        f = EO.LOCAL / ("ordenes_%s_local.txt" % cond)
        ok("ordenes_%s_local.txt = lo que genera escribe_ordenes (salvo la hora de la cabecera)" % cond,
           f.exists() and [l for l in f.read_text().splitlines()[1:]] == EO.texto(cond).splitlines()[1:])
    buena, otra = json.dumps(politica(0.0)), json.dumps(politica(0.01))
    lib2, base2, h2 = una_condicion(W, "C2", [buena, "not json", buena, json.dumps({"cross_when": {}}), otra],
                                    [buena, buena, otra, buena, buena])
    ok("C2 · orden 13 · fusión de las dos tandas: escalón E1 con veredicto OK o FALLIDA", lib2.get("veredicto") in ("OK", "FALLIDA"),
       lib2.get("veredicto"))
    lib3, base3, h3 = una_condicion(W, "C3", ["not json", '{"a": 1}', "not json", "[]", "not json"],
                                    ["not json", '{"a": 1}', "not json", "[]", "not json"])
    ok("C3 · orden 13 · sin válidas en ninguna tanda → FALLIDA (no sube de escalón, no se reconstruye)",
       lib3.get("veredicto") == "FALLIDA", lib3.get("veredicto"))
    # --- las puertas del modo real, sin red: se niegan ANTES de crear nada
    c = EO.CONDS["C2"]
    rc, o, e = corre("%s %s llama --cond C2 --prep %s --salida %s --modo real --config %s --sha256-config %s"
                     % (PY, EO.CORRE_LLM, c["prep"], W / "real_sin_si", c["config"], h2))
    ok("modo real sin --autorizacion: se niega sin crear nada", rc != 0 and "autorizacion" in e
       and not (W / "real_sin_si").exists(), e[-200:])
    (W / "AUT_falsa.txt").write_text("prueba\n")
    rc, o, e = corre("%s %s llama --cond C2 --prep %s --salida %s --modo real --config %s --sha256-config %s --autorizacion %s"
                     % (PY, EO.CORRE_LLM, c["prep"], W / "real_sha_malo", c["config"], "0" * 64, W / "AUT_falsa.txt"))
    ok("modo real con un sha de config que no casa: se niega sin crear nada", rc != 0 and "sha256-config" in e
       and not (W / "real_sha_malo").exists(), e[-200:])
    rc, o, e = corre("%s %s --config %s --mensajes %s --salida %s --modo real" % (
        PY, EO.SONDA, c["config"], EO.V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json", W / "sonda_sin_si"))
    ok("sonda real sin autorización: se niega sin crear nada", rc != 0 and "autorizacion" in e
       and not (W / "sonda_sin_si").exists(), e[-200:])
    # --- sonda seco que se para: texto fuera del bloque <reasoning>
    f = W / "sonda_texto_fuera.cuerpo.json"
    f.write_bytes(json.dumps({"model": "gpt-oss-120b", "choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "content": "Here: <reasoning>x</reasoning>{\"ok\": true}"}}]}).encode())
    rc, o, e = corre("%s %s --config %s --mensajes %s --salida %s --modo seco --cuerpo %s" % (
        PY, EO.SONDA, c["config"], EO.V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json", W / "sonda_fuera", f))
    s = json.loads((W / "sonda_fuera" / "sonda.json").read_text()) if (W / "sonda_fuera" / "sonda.json").exists() else {}
    ok("sonda seco con texto fuera del bloque <reasoning>: sale 1, separación RECHAZADA, el lector no ve nada",
       rc == 1 and s.get("separacion", {}).get("estado") == "RECHAZADA" and
       (W / "sonda_fuera" / "llamada_1.txt").read_text() == "", (rc, s.get("comprobaciones")))
    sonda_prueba_canal(W)
    n = sum(r["pasa"] for r in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"pasan": n, "total": len(RES), "pruebas": RES}, indent=1,
                                                 ensure_ascii=False) + "\n")
    print("%d de %d · %s" % (n, len(RES), W))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
