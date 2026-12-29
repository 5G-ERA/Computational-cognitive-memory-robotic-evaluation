#!/usr/bin/env python3
"""Prueba EN SECO, de punta a punta, de recorte_C3/ordenes_C3_recorte.txt (escalera NUEVA de C3, regla A) · 27-nov-2026.

Calcada de c2c3_local/guiones/prueba_ordenes_seco.py: corre las MISMAS órdenes (las genera escribe_ordenes.ordenes con
otra carpeta base), con el MISMO lanzador corre_local.sh en su camino de pruebas (CORRE_LOCAL_SECO: sin túnel, sin clave,
--modo seco). Sin red, sin modelo, sin Bedrock. Respuestas INVENTADAS en sobres con la forma de llama.cpp
(razonamiento en reasoning_content). Tres recorridos:
  · REAL: con la preparación REAL (prep_C3_recorte) y respuestas inválidas POR FORMA (no JSON / esquema), para que la
    validación no compare nada con el mapa real → E0 sin consenso → PENDIENTE_E1 → E1 → FALLIDA. Quien prepara no mira
    el mapa.
  · SINT_E0: con un mapa SINTÉTICO (llm/pruebas/sintetico.py → ccm_sintetico.json, preparado con prepara-c3) y 5 cajas
    que se salen de su componente (8–19 %) → 5 válidas recortadas → consenso → escalera OK tras E0.
  · SINT_E1: el mismo mapa sintético; E0 con 3 recortadas y 2 rechazadas por lo que queda tras recortar → PENDIENTE_E1 →
    E1 con 5 recortadas → 8 de 10 → OK.
Además: las puertas del modo real (sin autorización, sha malo, configuración nueva sin la semilla, semilla con la
configuración vieja), la sonda en seco que se para y la sonda contra un servidor falso con la forma de llama.cpp.
De la preparación REAL sólo se miran códigos de salida, veredictos, semillas y la separación del razonamiento; nada de
lo que escribe consenso se abre. De los recorridos SINTÉTICOS sí, porque todo es inventado.
Revisión del 27-nov ~12:10 (copia de antes: prueba_ordenes_seco.py.antes_20261127h): la orden 6 va entera a fichero
(cada recorrido, a SU carpeta logs/) y en pantalla sólo su rc; se prueba que ninguna orden imprime recuentos de celdas,
Jaccard ni celdas por llamada, que la 6 no pisa una salida anterior (noclobber), que su rc se propaga cuando falla, y
que la 14 prolonga el uso #724 del tablón en vez de soltarlo.
  prueba_ordenes_seco.py        → recorte_C3/prueba_seco_<fecha>/RESULTADO.json
"""
import json, os, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import escribe_ordenes as EO  # noqa: E402

PY = "/usr/bin/python3"
RES = []
RAZ = "Thinking. A tempting answer is {\"ok\": true} but the records matter."
BASE = EO.SEMILLA_BASE
SINT = EO.F / "llm" / "pruebas" / "sintetico.py"


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else str(detalle)[:400]})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:300]), flush=True)


def sobre(content, razonamiento=RAZ):
    return json.dumps({"id": "seco", "object": "chat.completion", "model": "gpt-oss-120b",
                       "choices": [{"index": 0, "finish_reason": "stop",
                                    "message": {"role": "assistant", "content": content,
                                                "reasoning_content": razonamiento}}]}).encode()


def respuestas(d, contenidos):
    d.mkdir(parents=True)
    for k, t in enumerate(contenidos, 1):
        (d / ("llamada_%d.cuerpo.json" % k)).write_bytes(sobre(t, RAZ + " (%d)" % k))
    return d


def corre(cmd, env=None, salida=None, sin_semilla=False):
    e = dict(os.environ, **(env or {}))
    e.pop("EXP2_GPTOSS_CLAVE", None)
    if sin_semilla:
        e.pop("LLM_SEMILLA_BASE_C3", None)
    if salida:
        with open(salida, "w") as f:
            r = subprocess.run(["/bin/bash", "-c", cmd], stdout=f, stderr=subprocess.PIPE, text=True, env=e)
        return r.returncode, "", r.stderr
    r = subprocess.run(["/bin/bash", "-c", cmd], capture_output=True, text=True, env=e)
    return r.returncode, r.stdout, r.stderr


RECUENTOS = ("jaccard", "celdas_region_por_llamada", "n_region", "n_robusta", "n_acepta", "n_aborta",
             "componentes_antes", "dentro_de_seleccionados")   # claves del resumen de consenso.json que corre_llm imprime
# («comprobaciones» a secas no: la sonda (2) imprime las SUYAS, de transporte y canal, sin datos del experimento)


def sin_recuentos(nombre, salidas, errs):
    """Ninguna orden del recorrido saca a pantalla (stdout ni stderr) el resumen de consenso: recuentos de celdas,
    Jaccard, celdas por llamada."""
    malas = sorted(n for n in salidas for clave in RECUENTOS
                   if clave in salidas[n].read_text() or clave in (errs.get(n) or ""))
    ok("%s · ninguna orden (%s) imprime recuentos de celdas, Jaccard ni celdas por llamada" % (
        nombre, "–".join((min(salidas, key=int), max(salidas, key=int)))), not malas, malas)


def recorrido(W, nombre, E0, E1, prep=None, tras_E0="PENDIENTE_E1"):
    """Las órdenes 1–8 (y 9–13 si tras_E0 es PENDIENTE_E1) en seco. Devuelve (libro final, carpeta base, sha config)."""
    cond = "C3"
    base = W / nombre / "real" / cond
    logs = W / nombre / "logs"
    L, h = EO.ordenes(cond, base=base, prep=prep, logs=logs)
    por = {n: (t, cmd, kind) for n, t, cmd, kind in L}
    R0 = respuestas(W / nombre / "resp_E0", E0)
    R1 = respuestas(W / nombre / "resp_E1", E1) if E1 else None
    cuerpo_sonda = W / nombre / "sonda.cuerpo.json"
    cuerpo_sonda.write_bytes(sobre('{"ok": true}'))
    sec = lambda n: por[n][1].replace("PALABRAS_DE_ADRIAN", "PRUEBA EN SECO (no es un sí de Adrián)")
    salidas, errs = {}, {}
    for n in ("1", "2", "3", "4", "5", "6", "7", "8"):
        env = {"CORRE_LOCAL_SECO": str(R0), "CORRE_LOCAL_SECO_CUERPO": str(cuerpo_sonda)}
        so = W / nombre / ("salida_%s.txt" % n)
        rc, o, e = corre(sec(n), env=env, salida=so, sin_semilla=True)   # la semilla la ponen las órdenes, no el entorno
        salidas[n], errs[n] = so, e
        if n == "8":
            libro = json.loads((base / "escalera_C3" / "ESCALERA_C3.json").read_text())
            ok("%s · orden 8 · escalera tras E0 → %s" % (nombre, tras_E0), rc == 0 and libro.get("veredicto") == tras_E0,
               (rc, e[-300:], libro.get("veredicto")))
        else:
            ok("%s · orden %s · %s · sale 0" % (nombre, n, por[n][0][:60]), rc == 0, (rc, e[-300:]))
    s = json.loads((base / "sonda" / "sonda.json").read_text())
    ok("%s · sonda seco: pasa, razonamiento separado (campo aparte) y guardado aparte" % nombre,
       s.get("pasa") and s["separacion"]["forma"] == "campo_aparte" and
       (base / "sonda" / "razonamiento" / "llamada_1.reasoning_content.txt").read_text() == RAZ and
       (base / "sonda" / "llamada_1.txt").read_text() == '{"ok": true}', s.get("comprobaciones"))
    auts = [(base / ("AUTORIZACION_%s.txt" % x)).read_text() for x in ("sonda", "E0")]
    cita = "Autorización escrita: %s (sha256 %s)" % (EO.AUT_ADRIAN, EO.sha(EO.AUT_ADRIAN))
    ok("%s · autorizaciones: palabras, hora de `date`, paso con la regla A, modelo, sha de la config nueva y la cita del "
       "fichero del «A» (98ab0fef…6fd0)" % nombre,
       all("Sí de Adrián: «PRUEBA EN SECO" in t and "Hora: 2026-" in t and "regla A" in t and h in t
           and "gpt-oss-120b local" in t and cita in t.splitlines() for t in auts)
       and EO.sha(EO.AUT_ADRIAN).startswith("98ab0fef") and EO.sha(EO.AUT_ADRIAN).endswith("6fd0"), auts)
    c0 = base / "corridas" / "C3_E0"
    info = json.loads((c0 / "corrida.json").read_text())
    ok("%s · E0 · corrida.json: modo seco, semillas NUEVAS %d…%d (no las viejas …591–600), base apuntada" % (
        nombre, BASE + 1, BASE + 5),
       info["modo"] == "seco" and info["semillas"] == [BASE + k for k in range(1, 6)]
       and (info.get("semilla_base_C3") or {}).get("valor") == BASE
       and not set(info["semillas"]) & set(range(2026112591, 2026112601)), (info["modo"], info["semillas"]))
    txt = [(c0 / ("llamada_%d.txt" % k)).read_text() for k in range(1, 6)]
    ok("%s · E0 · ninguna llamada_k.txt lleva el razonamiento; las 5 lo tienen en razonamiento/" % nombre,
       all("Thinking." not in t for t in txt) and
       all((c0 / "razonamiento" / ("llamada_%d.reasoning_content.txt" % k)).exists() for k in range(1, 6)))
    imp = json.loads(salidas["5"].read_text().strip().splitlines()[-1])
    # revisión del 27-nov ~12:10: la 6 va entera a fichero y en pantalla sólo su rc
    f6 = logs / EO.SALIDA_CONSENSO_E0
    ok("%s · orden 6 · en pantalla SÓLO su rc (stdout una línea «orden 6 · rc=0 …», stderr vacío)" % nombre,
       salidas["6"].read_text().splitlines() == ["orden 6 · rc=0 · salida en %s (no se abre)" % EO.SALIDA_CONSENSO_E0]
       and errs["6"] == "", (salidas["6"].read_text()[-200:], errs["6"][-200:]))
    ok("%s · orden 6 · la salida de consenso está en logs/%s (no vacía)" % (nombre, EO.SALIDA_CONSENSO_E0),
       f6.is_file() and f6.stat().st_size > 0, f6)
    if tras_E0 != "PENDIENTE_E1":
        sin_recuentos(nombre, salidas, errs)
        return libro, base, h, imp
    for n in ("9", "10", "11", "12", "13"):
        so = W / nombre / ("salida_%s.txt" % n)
        rc, o, e = corre(sec(n), env={"CORRE_LOCAL_SECO": str(R1)}, salida=so, sin_semilla=True)
        salidas[n], errs[n] = so, e
        ok("%s · orden %s · %s · sale 0" % (nombre, n, por[n][0][:60]), rc == 0, (rc, e[-300:]))
    sin_recuentos(nombre, salidas, errs)
    i1 = json.loads((base / "corridas" / "C3_E1" / "corrida.json").read_text())
    ok("%s · E1 · semillas NUEVAS %d…%d (5 llamadas nuevas)" % (nombre, BASE + 6, BASE + 10),
       i1["semillas"] == [BASE + 5 + k for k in range(1, 6)], i1["semillas"])
    lib = json.loads((base / "escalera_C3_E1" / "ESCALERA_C3.json").read_text())
    return lib, base, h, imp


def sonda_prueba_canal(W):
    """La sonda con el arnés de verdad (modo prueba) contra un servidor falso con la forma de llama.cpp que sirve /props:
    con las propiedades congeladas llama y pasa; con un build distinto NO llama (0 peticiones POST)."""
    import socket, time
    srv_py = EO.F / "llm" / "pruebas" / "servidor_falso_razonamiento.py"
    c0 = json.loads(EO.CONDS["C3"]["config"].read_text())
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
    W = EO.RECORTE / ("prueba_seco_" + hora)
    W.mkdir()
    f = EO.SALIDA
    ok("ordenes_C3_recorte.txt = lo que genera escribe_ordenes (salvo la hora de la cabecera)",
       f.exists() and f.read_text().splitlines()[1:] == EO.texto().splitlines()[1:])
    txt = f.read_text() if f.exists() else ""
    ok("las órdenes no nombran la preparación ni la configuración viejas ni c2c3_local/real",
       "c3_preparado/prep_C3 " not in txt and "config_local_gptoss120b_C3.json" not in txt
       and "c2c3_local/real/" not in txt and "c2c3_local/recorte_C3/real/C3" in txt)
    # --- revisión del 27-nov ~12:10: la 6 a fichero (sólo el rc en pantalla) y el tablón se prolonga
    cmds = [x for x in txt.splitlines() if x and not x.startswith("#")]
    f6 = EO.LOGS / EO.SALIDA_CONSENSO_E0
    con = [x for x in cmds if "corre_llm.py consenso" in x]
    ok("orden 6 real: la única que llama a consenso, ENTERA a %s (stdout y stderr, noclobber) y sólo el rc en pantalla"
       % f6, len(con) == 1 and ("( set -C; " in con[0]) and ("> %s 2>&1 ); rc=$?; echo \"orden 6 · rc=$rc" % f6) in con[0]
       and con[0].endswith("( exit $rc )") and str(f6).startswith(str(EO.RECORTE / "logs")), con)
    ok("orden 14 real: «prolonga 724 --hasta 18:00» y ninguna orden suelta nada en el tablón",
       cmds[-1] == "python3 %s prolonga 724 --hasta 18:00" % EO.T and not any(" suelta" in x for x in cmds), cmds[-1])
    ok("la salida de consenso de la orden 6 real todavía no existe (nada lanzado)", not f6.exists(), f6)
    # --- REAL: preparación real, respuestas inválidas por forma → FALLIDA
    malas = ["not json", '{"a": 1}', "not json", "[]", "not json"]
    lib, base, h, imp = recorrido(W, "REAL", malas, malas)
    ok("REAL · orden 13 · sin válidas en ninguna tanda → FALLIDA (no sube de escalón, no se reconstruye)",
       lib.get("veredicto") == "FALLIDA", lib.get("veredicto"))
    ok("REAL · valida imprime códigos y motivos de forma (NO_PARSEABLE / ESQUEMA), sin recorte (no se llegó al mapa)",
       set(imp.get("codigos", [])) <= {"NO_PARSEABLE", "ESQUEMA"} and imp.get("recorte") == [None] * 5, imp.get("codigos"))
    # --- SINTÉTICOS: el recorte de punta a punta sobre un mapa inventado
    S = W / "sint"
    subprocess.run([PY, "-B", str(SINT), str(S)], check=True, capture_output=True)
    rc, o, e = corre("%s -B %s prepara-c3 --ccm %s --salida %s" % (PY, EO.CORRE_LLM, S / "ccm_sintetico.json", S / "prep_C3"))
    ok("SINT · prepara-c3 con el mapa sintético", rc == 0, e[-200:])
    caja = [(S / "respuestas_C3" / "recorte_consenso" / ("llamada_%d.txt" % k)).read_text() for k in range(1, 6)]
    lib, base, h, imp = recorrido(W, "SINT_E0", caja, None, prep=S / "prep_C3", tras_E0="OK")
    ok("SINT_E0 · valida: 5 válidas, las 5 recortadas («N de M» con N > 0)",
       imp.get("validas") == [1, 2, 3, 4, 5] and all(r and not r.startswith("0 de") for r in imp.get("recorte", [])),
       imp)
    sys.path.insert(0, str(EO.F / "llm"))
    import llm_comun as L                                            # noqa: E402
    ccm = L.carga_ccm(S / "ccm_sintetico.json")
    pol = json.loads((base / "corridas" / "C3_E0" / "politica_consenso_C3.json").read_text())
    ok("SINT_E0 · política de consenso dentro de los seleccionados y con su recorte (ida y vuelta)",
       {tuple(c) for c in pol["region"]} <= ccm["celdas_seleccionadas"]
       and L.ConsensoC3.desde_json(pol, verifica=True).rej.seleccionadas == frozenset(ccm["celdas_seleccionadas"]))
    # la 6 redirigida: en SINTÉTICO sí se abre el fichero (todo es inventado), para ver que la redirección lleva el resumen
    f6 = W / "SINT_E0" / "logs" / EO.SALIDA_CONSENSO_E0
    r6 = json.loads(f6.read_text().strip().splitlines()[-1])
    ok("SINT_E0 · orden 6 · el resumen de consenso (estado OK, n_region, Jaccard) está en el fichero y no en pantalla",
       r6.get("estado") == "OK" and "n_region" in r6 and "jaccard_region" in r6, sorted(r6))
    import hashlib
    h6 = hashlib.sha256(f6.read_bytes()).hexdigest()
    L6 = {n: cmd for n, _, cmd, _ in EO.ordenes("C3", base=base, prep=S / "prep_C3", logs=W / "SINT_E0" / "logs")[0]}
    so = W / "SINT_E0" / "salida_6_otra_vez.txt"
    rc, o, e = corre(L6["6"], salida=so)
    ok("SINT_E0 · orden 6 otra vez: noclobber, no pisa la salida, sale ≠ 0 y en pantalla sólo el rc",
       rc != 0 and hashlib.sha256(f6.read_bytes()).hexdigest() == h6
       and so.read_text().splitlines() == ["orden 6 · rc=1 · salida en %s (no se abre)" % EO.SALIDA_CONSENSO_E0],
       (rc, so.read_text()[-200:], e[-200:]))
    Lf = {n: cmd for n, _, cmd, _ in EO.ordenes("C3", base=W / "rc_falla" / "real" / "C3", prep=S / "prep_C3",
                                                logs=W / "rc_falla" / "logs")[0]}
    so = W / "salida_6_rc_falla.txt"
    rc, o, e = corre(Lf["6"], salida=so)
    ff = W / "rc_falla" / "logs" / EO.SALIDA_CONSENSO_E0
    ok("orden 6 que falla (sin corrida): la línea sale con su rc ≠ 0, en pantalla sólo el rc, el error en el fichero",
       rc != 0 and e == "" and so.read_text().splitlines() == ["orden 6 · rc=%d · salida en %s (no se abre)"
                                                                % (rc, EO.SALIDA_CONSENSO_E0)]
       and "Traceback" in ff.read_text(), (rc, so.read_text()[-200:], e[-200:]))
    nc = (S / "respuestas_C3" / "malas" / "NO_CONEXA.txt").read_text()
    hol = (S / "respuestas_C3" / "malas" / "HOLGURA.txt").read_text()
    lib, base, h, imp = recorrido(W, "SINT_E1", [caja[0], nc, caja[1], hol, caja[2]], caja, prep=S / "prep_C3")
    ok("SINT_E1 · E0: 3 recortadas válidas y 2 rechazadas por lo que queda (NO_CONEXA, HOLGURA) con el recorte en el motivo",
       imp.get("codigos") == ["OK", "NO_CONEXA", "OK", "HOLGURA", "OK"]
       and all("(recorte: " in (imp["motivos"][i] or "") for i in (1, 3)), imp)
    ok("SINT_E1 · orden 13 · 8 de 10 con las recortadas → OK", lib.get("veredicto") == "OK", lib.get("veredicto"))
    # --- las puertas del modo real, sin red: se niegan ANTES de crear nada
    c = EO.CONDS["C3"]
    (W / "AUT_falsa.txt").write_text("prueba\n")
    vieja = EO.V2 / "c3_preparado" / "config" / "config_local_gptoss120b_C3.json"
    casos = (("sin --autorizacion", "", h, {}, "autorizacion"),
             ("sha de config que no casa", "--autorizacion %s" % (W / "AUT_falsa.txt"), "0" * 64, {}, "sha256-config"),
             ("configuración nueva sin LLM_SEMILLA_BASE_C3", "--autorizacion %s" % (W / "AUT_falsa.txt"), h, {},
              "LLM_SEMILLA_BASE_C3"))
    for i, (n, extra, hh, env, palabra) in enumerate(casos):
        out = W / ("real_puerta_%d" % i)
        rc, o, e = corre("%s %s llama --cond C3 --prep %s --salida %s --modo real --config %s --sha256-config %s %s"
                         % (PY, EO.CORRE_LLM, c["prep"], out, c["config"], hh, extra), env=env, sin_semilla=True)
        ok("modo real · %s: se niega sin crear nada" % n, rc != 0 and palabra in e and not out.exists(), e[-200:])
    out = W / "real_puerta_vieja"
    rc, o, e = corre("%s %s llama --cond C3 --prep %s --salida %s --modo real --config %s --sha256-config %s --autorizacion %s"
                     % (PY, EO.CORRE_LLM, c["prep"], out, vieja, EO.sha(vieja), W / "AUT_falsa.txt"),
                     env={"LLM_SEMILLA_BASE_C3": str(BASE)})
    ok("modo real · semilla nueva con la configuración VIEJA (sin _llm_semilla_base): se niega sin crear nada",
       rc != 0 and "_llm_semilla_base" in e and not out.exists(), e[-200:])
    rc, o, e = corre("/bin/bash %s llama C2 %s %s %s %s %s" % (EO.LANZA, c["prep"], W / "c2_no", c["config"], h,
                                                             W / "AUT_falsa.txt"))
    ok("corre_local.sh de esta copia se niega con C2 antes de abrir túnel", rc == 2 and not (W / "c2_no").exists(), o[-200:])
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
