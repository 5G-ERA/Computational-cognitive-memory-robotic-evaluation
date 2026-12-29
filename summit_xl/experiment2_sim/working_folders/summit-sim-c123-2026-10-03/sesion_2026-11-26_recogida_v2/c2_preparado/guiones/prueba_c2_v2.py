#!/usr/bin/env python3
"""Prueba de las órdenes de LISTO_C2_V2.md contra un servidor FALSO en 127.0.0.1 (sin modelo, sin red, sin AWS) · 26-nov-2026.

Corre las MISMAS órdenes que se lanzarán con el sí de Adrián, con la preparación real de C2 (prep_C2_v2) y una copia de la
configuración real en la que sólo cambian url (127.0.0.1), marca_prueba, cabecera_clave («ninguna») y variable_clave (null).
Las respuestas del «modelo» son políticas INVENTADAS para ejercitar el código; no dicen nada del banco.

Lo que sale de `consenso` (decisiones sobre D3 de una política inventada) va a ficheros que esta prueba no abre ni imprime:
quien prepara C2 no mira D3 (opción (a) de ARREGLOS_ESCALERA.md, la recomendada). Sólo se miran códigos de salida, el
veredicto de la escalera y los cuerpos que recibió el servidor falso.

  prueba_c2_v2.py           (escribe c2_preparado/prueba_falsa_<fecha>/RESULTADO.json)
"""
import hashlib, json, socket, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
P = AQUI.parent                                                        # c2_preparado
RAIZ = P.parents[1]
LLM = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "llm"
ESC = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "escalera" / "escalera.py"
PY = "/usr/bin/python3"
PREP = P / "prep_C2_v2"
CFG_REAL = P / "config" / "config_bedrock_C2_v2.json"
SONDA = P / "sonda" / "mensajes_sonda.json"
MODELO = "openai.gpt-oss-120b-1:0"
RES = []


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else detalle})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:300]))


def corre(args, salida=None):
    """Lanza una orden con nice 15. Si `salida`, la salida estándar va a ese fichero (no se imprime)."""
    cmd = ["nice", "-n", "15"] + [str(x) for x in args]
    if salida:
        with open(salida, "w") as f:
            r = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
        return r.returncode, "", r.stderr
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def puerto_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Servidor:
    def __init__(self, respuestas, peticiones, puerto=None):
        self.p = puerto or puerto_libre()
        self.peticiones = Path(peticiones)
        self.proc = subprocess.Popen(["nice", "-n", "15", PY, str(AQUI / "servidor_falso_bedrock.py"), str(respuestas),
                                      str(self.p), str(peticiones)])
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.p), timeout=0.2).close()
                return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError("el servidor falso no arranca")

    def para(self):
        self.proc.terminate()
        self.proc.wait()

    def cuerpos(self):
        if not self.peticiones.exists():
            return []
        return [json.loads(x) for x in self.peticiones.read_text().splitlines() if x.strip()]


def config_prueba(W, puerto, nombre):
    c = json.loads(CFG_REAL.read_text(encoding="utf-8"))
    c["url"] = "http://127.0.0.1:%d/openai/v1/chat/completions" % puerto
    c["marca_prueba"] = "PRUEBA_LOCAL_SIN_MODELO (servidor_falso_bedrock.py en 127.0.0.1; copia de config_bedrock_C2_v2.json)"
    c["cabecera_clave"], c["variable_clave"] = "ninguna", None
    f = W / nombre
    f.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return f


def politica(delta):
    """Política C2 INVENTADA y válida por forma (sin posición objetivo, I161/I162)."""
    return {"cross_when": {"all": [{"lin": {"terms": {"est_l": 1.0, "est_theta": 0.003}, "abs": True, "op": "<=",
                                            "value": 0.04 + delta}},
                                   {"cmp": {"var": "est_d", "op": "<=", "value": 0.80}}]},
            "abort_when": {"cmp": {"var": "cov_xx", "op": ">", "value": 0.01}},
            "target_rules": [], "default_target": None,
            "relationships": [{"variables": ["est_l", "est_theta"], "description": "invented for a local test"}],
            "evidence": [{"claim": "invented for a local test", "record_ids": []}], "limitations": ["invented"]}


def respuestas(d, textos):
    d.mkdir(parents=True)
    for k, t in enumerate(textos, 1):
        (d / ("llamada_%d.txt" % k)).write_text(t, encoding="utf-8")
    return d


def mira_cuerpos(nombre, cuerpos, n, mensajes):
    claves = {"model", "messages", "max_completion_tokens", "temperature", "top_p"}
    b = [c["cuerpo"] for c in cuerpos]
    ok("%s · el servidor recibió %d peticiones" % (nombre, n), len(b) == n, len(b))
    ok("%s · cuerpo = model + messages + max_completion_tokens 16000 + temperature 1.0 + top_p 1.0; sin seed ni max_tokens"
       % nombre, all(set(x) == claves and x["model"] == MODELO and x["max_completion_tokens"] == 16000
                     and x["temperature"] == 1.0 and x["top_p"] == 1.0 for x in b), [sorted(x) for x in b][:1])
    ok("%s · mensajes idénticos a los preparados en todas" % nombre, all(x["messages"] == mensajes for x in b))
    ok("%s · ruta /openai/v1/chat/completions" % nombre, all(c["ruta"] == "/openai/v1/chat/completions" for c in cuerpos))


def main():
    hora = subprocess.run(["date", "+%Y%m%d_%H%M%S"], capture_output=True, text=True).stdout.strip()
    W = P / ("prueba_falsa_" + hora)
    W.mkdir()
    mensajes = json.loads((PREP / "mensajes.json").read_text(encoding="utf-8"))
    sonda_msgs = json.loads(SONDA.read_text(encoding="utf-8"))
    buena, otra = json.dumps(politica(0.0)), json.dumps(politica(0.01))

    # --- 0 · la configuración de prueba sólo difiere en lo declarado
    c_real = json.loads(CFG_REAL.read_text(encoding="utf-8"))
    cp = config_prueba(W, 1, "config_prueba_muestra.json")
    c_p = json.loads(cp.read_text(encoding="utf-8"))
    dif = sorted(k for k in set(c_real) | set(c_p) if c_real.get(k) != c_p.get(k))
    ok("config de prueba = la real salvo url, marca_prueba, cabecera_clave y variable_clave",
       dif == ["cabecera_clave", "marca_prueba", "url", "variable_clave"], dif)
    rc, o, e = corre([PY, RAIZ / "arnes" / "arnes_api.py", "comprueba-config", CFG_REAL, "--modo", "real"])
    ok("config real completa para el modo real (comprobación sin red)", rc == 0, e)

    # --- 1 · sonda: buena, y con el razonamiento dentro del texto
    for nombre, texto, espera in (("sonda buena", '{"ok": true}', 0),
                                  ("sonda con <reasoning> en el texto", "<reasoning>thinking</reasoning>{\"ok\": true}", 1)):
        R = respuestas(W / ("resp_" + nombre.replace(" ", "_").replace("<", "").replace(">", "")), [texto])
        S = Servidor(R, W / ("peticiones_%s.jsonl" % nombre.replace(" ", "_").replace("<", "").replace(">", "")))
        cfg = config_prueba(W, S.p, "config_prueba_%d.json" % S.p)
        rc, o, e = corre([PY, AQUI / "sonda_c2_v2.py", "--config", cfg, "--mensajes", SONDA,
                          "--salida", W / ("sonda_" + str(S.p)), "--modo", "prueba"])
        S.para()
        ok("%s · sale %d" % (nombre, espera), rc == espera, (rc, o[-300:], e[-300:]))
        mira_cuerpos(nombre, S.cuerpos(), 1, sonda_msgs)
    rc, o, e = corre([PY, AQUI / "sonda_c2_v2.py", "--config", CFG_REAL, "--mensajes", SONDA, "--salida", W / "sonda_real_sin_si",
                      "--modo", "real"])
    ok("sonda en modo real sin autorización: se niega antes de abrir nada", rc != 0 and "autorizacion" in e
       and not (W / "sonda_real_sin_si").exists(), e[-200:])

    # --- 2 · E0 sin consenso (3 válidas de 5) → PENDIENTE_E1 → tanda 2 → E1 (8 de 10)
    C = W / "corridas"
    R1 = respuestas(W / "resp_E0_tres", [buena, "not json", buena, json.dumps({"cross_when": {}}), otra])
    S = Servidor(R1, W / "peticiones_E0.jsonl")
    cfg = config_prueba(W, S.p, "config_prueba_%d.json" % S.p)
    rc, o, e = corre([PY, LLM / "corre_llm.py", "llama", "--cond", "C2", "--prep", PREP, "--salida", C / "C2_E0",
                      "--modo", "prueba", "--config", cfg])
    S.para()
    ok("E0 · llama --modo prueba: 5 llamadas", rc == 0, e[-300:])
    mira_cuerpos("E0", S.cuerpos(), 5, mensajes)
    info = json.loads((C / "C2_E0" / "corrida.json").read_text())
    ok("E0 · corrida.json: sin semilla en las 5 y 5 estados OK", info.get("semillas") == [None] * 5
       and info.get("estados") == ["OK"] * 5, (info.get("semillas"), info.get("estados")))
    for paso in ("valida", "consenso", "controles"):
        rc, o, e = corre([PY, LLM / "corre_llm.py", paso, "--cond", "C2", "--prep", PREP, "--corrida", C / "C2_E0"],
                         salida=W / ("salida_E0_%s.txt" % paso))
        ok("E0 · %s sale 0" % paso, rc == 0, e[-300:])
    v = json.loads((C / "C2_E0" / "validacion.json").read_text())
    ok("E0 · válidas 1, 3 y 5; la 2 NO_PARSEABLE, la 4 ESQUEMA", v["validas"] == [1, 3, 5]
       and [r["codigo"] for r in v["resultados"]][1] == "NO_PARSEABLE", [r["codigo"] for r in v["resultados"]])
    rc, o, e = corre([PY, ESC, "llm", "--cond", "C2", "--prep", PREP, "--tanda1", C / "C2_E0", "--salida", W / "escalera_C2"])
    r = json.loads(o) if rc == 0 and o.strip() else {}
    ok("E0 · escalera → PENDIENTE_E1", r.get("veredicto") == "PENDIENTE_E1", (rc, o[-300:], e[-300:]))

    # la tanda 2 usa la MISMA configuración anclada que la 1 (la escalera lo exige): servidor nuevo en el mismo puerto
    R2 = respuestas(W / "resp_E1_cinco", [buena, buena, otra, buena, buena])
    puerto1 = int(json.loads(cfg.read_text())["url"].split(":")[2].split("/")[0])
    S = Servidor(R2, W / "peticiones_E1.jsonl", puerto=puerto1)
    rc, o, e = corre([PY, ESC, "llm-tanda2", "--cond", "C2", "--prep", PREP, "--escalera", W / "escalera_C2" / "ESCALERA_C2.json",
                      "--salida", C / "C2_E1", "--modo", "prueba", "--config", cfg])
    S.para()
    ok("E1 · llm-tanda2 --modo prueba: 5 llamadas nuevas con la misma configuración", rc == 0, e[-300:])
    cu = [json.loads(x) for x in (W / "peticiones_E1.jsonl").read_text().splitlines() if x.strip()]
    mira_cuerpos("E1", cu, 5, mensajes)
    rc, o, e = corre([PY, LLM / "corre_llm.py", "valida", "--cond", "C2", "--prep", PREP, "--corrida", C / "C2_E1"],
                     salida=W / "salida_E1_valida.txt")
    ok("E1 · valida sale 0", rc == 0, e[-300:])
    sha_libro_E0 = hashlib.sha256((W / "escalera_C2" / "ESCALERA_C2.json").read_bytes()).hexdigest()
    # orden 13 (cambiada el 26-nov por la tarde, ARREGLOS_MENORES.md): la fusión va a OTRA --salida, escalera_C2_E1
    rc, o, e = corre([PY, ESC, "llm", "--cond", "C2", "--prep", PREP, "--tanda1", C / "C2_E0", "--tanda2", C / "C2_E1",
                      "--salida", W / "escalera_C2_E1"], salida=W / "salida_escalera_E1.txt")
    libro = json.loads((W / "escalera_C2_E1" / "ESCALERA_C2.json").read_text()) if rc == 0 else {}
    con = json.loads((W / "escalera_C2_E1" / "conjunto_E1" / "consenso.json").read_text()) if rc == 0 else {}
    ok("E1 · escalera fusiona 8 válidas de 10 con k = 8, «sin semilla», y da veredicto", rc == 0
       and con.get("k_min") == 8 and con.get("n") == 10 and len(con.get("validas", [])) == 8
       and (con.get("semillas") or {}).get("modo") == "sin semilla" and libro.get("veredicto") in ("OK", "FALLIDA"),
       (rc, e[-300:], libro.get("veredicto")))
    e0 = W / "escalera_C2" / "ESCALERA_C2.json"
    ok("E1 · la orden 13 no pisa el libro PENDIENTE_E1 de la orden 8 (mismo sha, sin _previo)",
       hashlib.sha256(e0.read_bytes()).hexdigest() == sha_libro_E0
       and json.loads(e0.read_text()).get("veredicto") == "PENDIENTE_E1"
       and not list((W / "escalera_C2").glob("ESCALERA_C2_previo_*.json")))

    # --- 3 · E0 con consenso (5 válidas) → OK sin tanda 2
    R3 = respuestas(W / "resp_E0_cinco", [buena] * 5)
    S = Servidor(R3, W / "peticiones_E0b.jsonl")
    cfg3 = config_prueba(W, S.p, "config_prueba_%d.json" % S.p)
    rc, o, e = corre([PY, LLM / "corre_llm.py", "llama", "--cond", "C2", "--prep", PREP, "--salida", C / "C2_E0b",
                      "--modo", "prueba", "--config", cfg3])
    S.para()
    for paso in ("valida", "consenso", "controles"):
        corre([PY, LLM / "corre_llm.py", paso, "--cond", "C2", "--prep", PREP, "--corrida", C / "C2_E0b"],
              salida=W / ("salida_E0b_%s.txt" % paso))
    rc, o, e = corre([PY, ESC, "llm", "--cond", "C2", "--prep", PREP, "--tanda1", C / "C2_E0b", "--salida", W / "escalera_C2b"])
    r = json.loads(o) if rc == 0 and o.strip() else {}
    ok("E0 con 5 válidas iguales · escalera → OK en E0", r.get("veredicto") == "OK", (rc, o[-300:], e[-300:]))
    rc, o, e = corre([PY, ESC, "llm-tanda2", "--cond", "C2", "--prep", PREP, "--escalera", W / "escalera_C2b" / "ESCALERA_C2.json",
                      "--salida", C / "C2_E1b", "--modo", "prueba", "--config", cfg3])
    ok("con E0 en OK, llm-tanda2 se niega (no hay E1)", rc != 0 and not (C / "C2_E1b").exists(), e[-200:])

    # --- 4 · modo real sin autorización: se niega antes de abrir nada
    rc, o, e = corre([PY, LLM / "corre_llm.py", "llama", "--cond", "C2", "--prep", PREP, "--salida", C / "C2_real_sin_si",
                      "--modo", "real", "--config", CFG_REAL, "--sha256-config", "0" * 64])
    ok("llama --modo real sin autorización: se niega", rc != 0 and "autorizacion" in e, e[-200:])

    n_ok = sum(x["pasa"] for x in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"],
                                                                           capture_output=True, text=True).stdout.strip(),
                                                  "pasan": n_ok, "total": len(RES), "pruebas": RES}, indent=1,
                                                 ensure_ascii=False) + "\n", encoding="utf-8")
    print("%d de %d · %s" % (n_ok, len(RES), W / "RESULTADO.json"))
    sys.exit(0 if n_ok == len(RES) else 1)


if __name__ == "__main__":
    main()
