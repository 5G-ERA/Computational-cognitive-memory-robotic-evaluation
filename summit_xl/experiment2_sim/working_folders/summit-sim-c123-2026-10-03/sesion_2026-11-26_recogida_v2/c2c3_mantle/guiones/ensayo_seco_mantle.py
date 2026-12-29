#!/usr/bin/env python3
"""Ensayo EN SECO, de punta a punta y sin red, de las órdenes de C2 y C3 de UN alias de c2c3_mantle · 28-nov-2026.
Sale de c2c3_terra/guiones/ensayo_seco_terra.py (069aaae9…): los mismos recorridos, por el lanzador del alias, y los nuevos.

Nada sale de esta máquina: ni Bedrock, ni AWS, ni el Llavero, ni ningún modelo. Corre las MISMAS órdenes (las genera
escribe_ordenes_mantle.ordenes con otra carpeta base) con el MISMO lanzador del alias (<alias>/lanza_<alias>.py) en su
modo de ensayo (MANTLE_ENSAYO=DIR): con_bedrock.sh es una COPIA (su propio tope.json, su propio gasto.jsonl y, en lugar
de la generación de la clave con el Llavero, un token falso; se comprueba que el resto del guion es idéntico byte a
byte), las configuraciones son las ancladas con url 127.0.0.1 y marca_prueba (se comprueban campo a campo), y el arnés
de verdad habla con servidor_falso_mantle.py. Recorridos:
  · PREPARACIÓN: las ocho variantes (sha en VARIANTES.json, en el lanzador y en el fichero), que preparar otra vez da los
    mismos sha, que otro límite u otro «modelo devuelto» declarado los cambia, y que con algo real hecho no se cambia una
    configuración sin --motivo. Las órdenes escritas de todas las variantes = lo que genera el programa.
  · REAL: preparaciones REALES (prep_C2_v2, prep_C3_recorte) y respuestas inválidas POR FORMA: sonda → C2 E0 → C3 E0 →
    C2 E1 → C3 E1 sobre UN libro con el tope de 20 $ (el C3 E1 no cabe; con el tope de la copia en 30 $ pasa).
  · SINT_*: datos SINTÉTICOS (llm/pruebas/sintetico.py, fuera de la recogida): consenso en E0; o PENDIENTE_E1 → E1 → OK.
  · TRANSPORTE (E0, E1, E0 y E1, C3, con la preparación real) y ARNÉS (una caída = una petición con reintentos 0).
  · SONDAS que se paran, y qué dice la 2F1 (que_quitar.py) de cada una: HTTP 400 sin nombrar campo, HTTP 401, otro
    «model» (sin prefijo, con versión, en mayúsculas, con «global.»), sin «model», marcas de razonamiento, <think>
    dentro del contenido, finish_reason «length», conexión cerrada.
  · NIVELES: el punto rechaza reasoning_effort → la 2F1 dice «sin_reasoning_effort» con su sha → la 2F2 aparta la sonda →
    otro sí → la sonda de esa variante pasa → E0 con esa variante (y con el pleno se niega); la cadena pleno → sin uno →
    sin dos → minimo; un 400 que no nombra nada; uno que nombra max_completion_tokens (PARAR).
  · FORMAS: la respuesta con la forma que este modelo dio en la sonda de disponibilidad del 28-nov (Kimi: el JSON en un
    bloque cercado), el razonamiento en un campo aparte, y el usage con y sin tokens de razonamiento.
  · MODELO estricto: E0 con otro «model» devuelto → la 4b sale 1; un valor DECLARADO en la configuración sí pasa.
  · PALABRAS, REUSO y CERROJO, PRECIO, PRESUPUESTO (y con una copia del libro de hoy), PUERTAS, la COPIA de con_bedrock.sh.
  · SELLO: el sello de un solo uso es el sha256 del instante. Copias de una autorización gastada con la zona, la clave,
    el paso, la variante o las palabras cambiadas → rechazadas; horas imposibles → rc 3 sin traza; PRUEBA EXHAUSTIVA DE
    UN BYTE (sustituir cada byte por los otros 255, borrarlo, e insertar cada uno de los 256 en cada hueco): ninguna
    copia que conserve el instante vuelve a valer, para ningún alias, condición, paso ni variante; las tres
    autorizaciones que el libro real tenía gastadas el 28-nov, reconocidas (tal cual, puestas con la forma de aquí, y
    todas sus copias de un byte).
  · ANCLAS: con un guion cambiado, VARIANTES.json cambiado o el sha de corre_llm.py distinto, el lanzador se niega.
  · REAL + CENTINELA: el lanzador en modo REAL con un centinela en lugar de con_bedrock.sh.
  · diag_D3.py sobre una D3 SINTÉTICA.
Al final: con_bedrock.sh, tope.json, la fuente del precio y gasto.jsonl reales con el mismo sha que al empezar, y
c2c3_terra (real, logs, config, guiones) y las carpetas de los alias igual que al empezar.
  ensayo_seco_mantle.py [--alias A]        → c2c3_mantle/<alias>/ensayo_seco_<fecha>/RESULTADO.json
"""
import argparse, fcntl, importlib.util, json, os, re, shutil, socket, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402
import escribe_ordenes_mantle as EO  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402
import compara_precio as CP  # noqa: E402
import corre_mantle as CM  # noqa: E402
import escribe_manifiesto_mantle as EM  # noqa: E402

PY = "/usr/bin/python3"
V2, F, TERRA = MC.V2, MC.F, MC.TERRA
CB_REAL = MC.CB_REAL
SINT_PY = F / "llm" / "pruebas" / "sintetico.py"
SERVIDOR, DIAG, PREPARA = AQUI / "servidor_falso_mantle.py", AQUI / "diag_D3.py", AQUI / "prepara_modelo.py"
PALABRAS_SECO = "PRUEBA EN SECO (no es un sí de Adrián)"
RUTA_MANTLE, RUTA_RUNTIME = MC.RUTA_MANTLE, "/openai/v1/chat/completions"
POL_C2_GPTOSS = (V2 / "c2c3_local" / "real" / "C2" / "corridas" / "C2_E0" / "politica_consenso_C2.json",
                 "12d984210764d94919e13c7a1f0be90b4d55a5611fecc3f1be5572e0652d67cf")
POL_C3_GPTOSS = (V2 / "c2c3_local" / "recorte_C3" / "real" / "C3" / "corridas" / "C3_E0" / "politica_consenso_C3.json",
                 "006f391dc24fb25c4ffb91ec2600f1edfa273e177eb24c8b06e10bb2e4942735")
SHA_TERRA = "8862b6a2b3df5a39b7a7c71f9c86db3dfafb8446c748d5f65a33c4a059e93ee4"       # la configuración de Terra por mantle
SELLO_VIEJO_1908 = "c67b1b1dded744dd61ddf22a3a5edf1abd2ca32b81cb2c4097e3c12cf2cd921e"  # el «sello» de la fila 2 del libro real
RECUENTOS = ("jaccard", "celdas_region_por_llamada", "n_region", "n_robusta", "n_acepta", "n_aborta",
             "componentes_antes", "aceptados", "\"estados\"", "rejillas")
QUITAR = ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3", "MANTLE_ENSAYO", "TERRA_ENSAYO", "C2_VISTAS_SINTETICAS")
RES = []
EXTRA = {}
N_COLA = [0]
AL = D = V = MODELO_ID = LANZA = None          # el alias, su carpeta, su VARIANTES.json, su id y su lanzador (main)


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else str(detalle)[:600]})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:400]), flush=True)


sha = MC.sha
hora = MC.hora


def cfg(variante="pleno"):
    x = V["variantes"][variante]
    return D / "config" / x["fichero"], x["sha256"]


def ENV(E, **kw):
    return dict({"MANTLE_ENSAYO": str(E)}, **kw)


def _metadatos(d):
    """Nombres, tamaños y fechas de lo que hay bajo d: no se abre ningún fichero."""
    out = []
    for raiz, dirs, fichs in os.walk(d):
        dirs.sort()
        for x in sorted(fichs):
            st = os.stat(os.path.join(raiz, x))
            out.append([os.path.relpath(os.path.join(raiz, x), d), st.st_size, st.st_mtime_ns])
    return out


def estado_real(W):
    g = CB_REAL / "gasto.jsonl"
    alias = sorted(d for d in MC.MANTLE.iterdir() if (d / "config" / "VARIANTES.json").is_file())
    e = {"con_bedrock.sh": sha(CB_REAL / "con_bedrock.sh"), "tope.json": sha(CB_REAL / "tope.json"),
         "fuente_precio": sha(CP.FUENTE), "gasto.jsonl": sha(g) if g.exists() else None,
         "gasto.jsonl_filas": len([x for x in g.read_text(encoding="utf-8").splitlines() if x.strip()]) if g.exists() else 0}
    for sub in ("real", "logs", "config", "guiones"):
        e["c2c3_terra/" + sub] = _metadatos(TERRA / sub)
    e["c2c3_terra (ficheros sueltos)"] = sorted([p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in TERRA.iterdir()
                                                if p.is_file())
    for d in alias:                      # lo de cada alias, salvo los ensayos (éste escribe en el suyo)
        e["c2c3_mantle/%s" % d.name] = [x for x in _metadatos(d) if not x[0].startswith("ensayo_seco_")]
    e["c2c3_mantle/guiones"] = [x for x in _metadatos(AQUI) if "__pycache__" not in x[0]]
    e["c2c3_mantle (cerrojo real)"] = (MC.MANTLE / MC.CERROJO).exists()
    return e


def entorno(env=None):
    e = {k: v for k, v in os.environ.items() if k not in QUITAR}
    e.update(env or {})
    return e


def corre(cmd, env=None, salida=None, shell="/bin/bash"):
    r = subprocess.run([shell, "-c", cmd], capture_output=True, text=True, env=entorno(env))
    if salida:
        Path(salida).write_text("rc=%d\n--- stdout ---\n%s\n--- stderr ---\n%s" % (r.returncode, r.stdout, r.stderr))
    return r.returncode, r.stdout, r.stderr


# ---------------------------------------------------------------- la copia de con_bedrock.sh y los escenarios
INI = 'AWS_BEARER_TOKEN_BEDROCK="$('            # empieza la generación de la clave (Llavero + provide_token)
FIN = "export AWS_BEARER_TOKEN_BEDROCK"
HORAS = "HORAS=$(( N + 1 )); (( HORAS > 12 )) && HORAS=12"   # la caducidad del arreglo del agente principal (15:24)
FALSO = "ENSAYO-token-falso-no-es-de-AWS-0123456789abcdef"


def copia_con_bedrock(dest, tope_usd=None):
    src = (CB_REAL / "con_bedrock.sh").read_text()
    i = src.index(INI)
    j = src.index(FIN, i) + len(FIN)
    medio = ("# COPIA DE ENSAYO (ensayo_seco_mantle.py): sin Llavero y sin AWS; un token FALSO, sólo para el servidor falso de "
             "127.0.0.1. La caducidad que se habría pedido (HORAS) se le pasa a la orden para comprobarla.\n"
             "AWS_BEARER_TOKEN_BEDROCK=\"%s\"\nexport MANTLE_ENSAYO_HORAS_CLAVE=\"$HORAS\"\n" % FALSO + FIN)
    nuevo = src[:i] + medio + src[j:]
    d = Path(dest) / "con_bedrock_copia"
    d.mkdir(parents=True)
    (d / "con_bedrock.sh").write_text(nuevo)
    os.chmod(d / "con_bedrock.sh", 0o755)
    t = json.loads((CB_REAL / "tope.json").read_text())
    if tope_usd is not None:
        t["tope_usd"] = tope_usd
    t["_ensayo"] = "COPIA del ensayo en seco de mantle: no es el tope real"
    (d / "tope.json").write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n")
    os.symlink(CB_REAL / "venv", d / "venv")
    quitado = src[i:j]
    return d, {"una_sola_generacion": src.count(INI) == 1, "antes_identico": nuevo.startswith(src[:i]),
               "despues_identico": nuevo.endswith(src[j:]),
               "sin_llavero": "find-generic-password" not in nuevo and "provide_token" not in nuevo,
               "quitado_es_la_clave": "find-generic-password" in quitado and "provide_token" in quitado
                                      and '"$HORAS"' in quitado and quitado.count("\n") <= 8,
               "horas_se_conserva": HORAS in src[:i] and HORAS in nuevo,
               "lineas_quitadas": quitado.count("\n")}      # sin la línea «export …», que se queda igual


def escenario(W, nombre, puerto, tope_usd=None):
    E = W / ("ensayo_" + nombre)
    E.mkdir()
    _, info = copia_con_bedrock(E, tope_usd)
    (E / "config_prueba").mkdir()
    for x in V["variantes"].values():
        c = json.loads((D / "config" / x["fichero"]).read_text())
        c["url"] = "http://127.0.0.1:%d%s" % (puerto, RUTA_MANTLE)
        c["marca_prueba"] = "ENSAYO_MANTLE_SIN_RED (servidor_falso_mantle.py en 127.0.0.1; no es Bedrock)"
        c["_ensayo"] = "configuración anclada con url local y marca de prueba, para el ensayo en seco"
        (E / "config_prueba" / x["fichero"]).write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    return E, info


def planta_sonda(E, variante="pleno"):
    """Una «sonda que pasó» puesta a mano en el escenario (para los recorridos que empiezan en E0)."""
    f = E / "config_prueba" / V["variantes"][variante]["fichero"]
    s = E / "real" / "C2" / "sonda"
    s.mkdir(parents=True)
    (s / "sonda.json").write_text(json.dumps({"pasa": True, "modo": "prueba", "variante": variante,
                                              "config": {"ruta": str(f), "sha256": sha(f)},
                                              "plantada": "por el ensayo en seco: no es una sonda"}) + "\n")


def arranca_servidor(Ds):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    Ds.mkdir(parents=True)
    proc = subprocess.Popen([PY, "-B", str(SERVIDOR), str(Ds), str(p)])
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", p), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    return proc, p


def encola(Ds, items):
    (Ds / "cola").mkdir(exist_ok=True)
    for it in items:
        N_COLA[0] += 1
        (Ds / "cola" / ("%05d.json" % N_COLA[0])).write_text(json.dumps(it))


def peticiones(Ds):
    f = Ds / "peticiones.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def libro(E):
    f = E / "con_bedrock_copia" / "gasto.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def ordenes_de(cond, E, variante="pleno", prep=None):
    L, _ = EO.ordenes(AL, variante, cond, D, base=E / "real" / cond, prep=prep, logs=E / "logs")
    return {n: (t, cmd.replace("PALABRAS_DE_ADRIAN", PALABRAS_SECO), kind) for n, t, cmd, kind in L}


def respuesta(content, rt=None, **kw):
    r = {"content": content, "http": 200}
    if rt is not None:
        r["reasoning_tokens"] = rt
    r.update(kw)
    return r


SONDA_OK = respuesta('{"ok": true}')
MALAS = ["not json", '{"a": 1}', "[]", "not json", '{"policy": "x"}']


def flujo(E, nombre, cond, por, numeros, env=None, esperado=None, cola=None, srv=None):
    """Corre las órdenes `numeros` (encolando antes de cada orden que llama lo que diga `cola`). → {n: (rc, out, err)}."""
    salidas = {}
    for n in numeros:
        if cola and n in cola:
            encola(srv, cola[n])
        rc, o, e = corre(por[n][1], env=ENV(E, **(env or {})), salida=E / ("salida_%s_%s_%d.txt" % (cond, n, len(RES))))
        salidas[n] = (rc, o, e)
        esp = (esperado or {}).get(n, 0)
        ok("%s · %s · orden %s · %s → rc %d" % (nombre, cond, n, por[n][0][:58], esp), rc == esp, (rc, e[-400:], o[-200:]))
    return salidas


def ultima_json(o):
    for x in reversed(o.strip().splitlines()):
        try:
            return json.loads(x)
        except ValueError:
            continue
    return {}


def sonda_json(E):
    return json.loads((E / "real" / "C2" / "sonda" / "sonda.json").read_text())


def cuerpo_ok(p, variante="pleno"):
    """La petición lleva EXACTAMENTE el cuerpo de la variante (y nada más), a la ruta de mantle, con Authorization Bearer."""
    c = p.get("cuerpo")
    esp = dict({"model": MODELO_ID, "max_completion_tokens": V["limite_tokens"]}, **V["variantes"][variante]["decodificacion"])
    return (isinstance(c, dict) and set(c) == set(esp) | {"messages"} and all(c[k] == v for k, v in esp.items())
            and "max_tokens" not in c and "seed" not in c and p["con_authorization"] and p["authorization_bearer"]
            and p["ruta"] == RUTA_MANTLE)


def sin_recuentos(nombre, salidas):
    malas = sorted(n for n, (_, o, e) in salidas.items() for k in RECUENTOS if k in o or k in e)
    ok("%s · ninguna orden saca a pantalla recuentos del consenso (D3, rejilla, celdas, Jaccard)" % nombre, not malas, malas)


def orden_a_fichero_sola(nombre, cond, salidas, E, n="6", fichero=None):
    rc, o, e = salidas[n]
    f6 = E / "logs" / (fichero or ("consenso_%s_E0_salida.txt" % cond))
    ok("%s · %s · orden %s: en pantalla SÓLO su rc y la salida entera en logs/%s" % (nombre, cond, n, f6.name),
       o.splitlines() == ["orden %s · rc=%d · salida en %s (no se abre)" % (n, rc, f6.name)] and e == "" and f6.is_file(),
       (o[-200:], e[-200:]))


def niega(nombre, E, srv, cmd, palabra, salida=None, env=None):
    """La orden `cmd` tiene que salir 3 con `palabra` en stderr, sin traza, sin reservar, sin llamar y sin crear `salida`."""
    n_p, n_l = len(peticiones(srv)), len(libro(E))
    rc, o, e = corre(cmd, env=ENV(E, **(env or {})))
    ok("%s → rc 3 sin reservar, sin llamar%s" % (nombre, " y sin crear la carpeta" if salida else ""),
       rc == 3 and palabra in e and "Traceback" not in e and len(peticiones(srv)) == n_p and len(libro(E)) == n_l
       and not (salida and Path(salida).exists()), (rc, e[-300:]))
    return rc, o, e


# ---------------------------------------------------------------- la preparación
def ancla_del_lanzador(ruta):
    spec = importlib.util.spec_from_file_location("lanzador_%d" % len(RES), str(ruta))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.ANCLA


def preparacion(W):
    ancla = ancla_del_lanzador(LANZA)
    ok("PREPARACIÓN · el lanzador de %s lleva fijados el alias, el id %s, la url de mantle, el límite y las OCHO variantes "
       "con el sha de VARIANTES.json y del fichero" % (AL, MODELO_ID),
       ancla["alias"] == AL and ancla["modelo"] == MODELO_ID and ancla["url"] == MC.URL_MANTLE
       and ancla["limite_tokens"] == V["limite_tokens"] == 65536 and list(ancla["configs"]) == list(MC.variantes())
       and len(ancla["configs"]) == 8
       and all(tuple(ancla["configs"][n]) == (x["fichero"], x["sha256"]) and sha(D / "config" / x["fichero"]) == x["sha256"]
               for n, x in V["variantes"].items()) and len({x["sha256"] for x in V["variantes"].values()}) == 8, ancla["configs"])
    ok("PREPARACIÓN · el lanzador fija los guiones que toman parte en una llamada y el código de llm, escalera, arnés y "
       "con_bedrock.sh con el sha que tienen ahora",
       ancla["guiones"] == {g: sha(AQUI / g) for g in CM.GUIONES_ANCLADOS}
       and ancla["codigo"] == {n: sha(p) for n, p in CM.CODIGO_ANCLADO.items()}, (ancla["guiones"], ancla["codigo"]))
    for n, (dec, quitados) in MC.variantes().items():
        f, h = cfg(n)
        c = json.loads(f.read_text())
        r = subprocess.run([PY, "-B", str(MC.ARNES), "comprueba-config", str(f), "--modo", "real"], capture_output=True, text=True)
        ok("PREPARACIÓN · variante «%s»: url de mantle, modelo %s, max_completion_tokens 65536, decodificación %s, 0 "
           "reintentos, 1800 s, sin semilla, bearer; y arnes_api comprueba-config --modo real la da por completa"
           % (n, MODELO_ID, json.dumps(dec)),
           c["url"] == MC.URL_MANTLE and c["modelo"] == MODELO_ID and c["reintentos"] == 0 and c["limite_tokens"] == 65536
           and c["campo_limite_tokens"] == "max_completion_tokens" and c["tiempo_espera_s"] == 1800
           and c["decodificacion"] == dec and c["_llm_semilla"] is False and c["cabecera_clave"] == "bearer"
           and c["variable_clave"] == "AWS_BEARER_TOKEN_BEDROCK" and c["estados_http_reintentables"] == []
           and c["_variante"]["nombre"] == n and c["_variante"]["campos_quitados_del_pleno"] == list(quitados)
           and c["_modelo_devuelto_declarado"] is None and r.returncode == 0, (r.returncode, r.stderr[-200:]))
    pleno = json.loads(cfg("pleno")[0].read_text())
    ok("PREPARACIÓN · «pleno» = temperature 1.0 + top_p 1.0 + reasoning_effort high; «minimo» = decodificación vacía (sólo "
       "max_completion_tokens); y las ocho configuraciones sólo difieren en «decodificacion» y en sus apuntes",
       pleno["decodificacion"] == {"temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
       and json.loads(cfg("minimo")[0].read_text())["decodificacion"] == {}
       and all(sorted(k for k in pleno if pleno[k] != json.loads(cfg(n)[0].read_text())[k])
               == ["_ajustes_mantle", "_variante", "decodificacion"] for n in V["variantes"] if n != "pleno"))
    disp = pleno["_ajustes_mantle"]["sonda_de_disponibilidad_del_28_nov"]
    ok("PREPARACIÓN · la configuración apunta lo que dio la sonda de disponibilidad del 28-nov para este id (HTTP 200, "
       "«model» = %s, finish stop) y de dónde sale" % MODELO_ID,
       disp is not None and disp["http"] == 200 and disp["modelo_devuelto"] == MODELO_ID and disp["finish_reason"] == "stop"
       and disp["sha256"] == sha(MC.SONDAS_DISPONIBILIDAD), disp)
    # preparar otra vez, en otra carpeta: los mismos sha (las configuraciones no llevan fecha)
    P = W / "prep_otra"
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(P)], capture_output=True, text=True)
    otra = json.loads(r.stdout) if r.returncode == 0 else {}
    ok("PREPARACIÓN · prepara_modelo.py --modelo %s en otra carpeta da las MISMAS ocho configuraciones (mismos sha): sin "
       "fecha dentro, preparar otra vez no cambia nada" % MODELO_ID,
       r.returncode == 0 and otra.get("variantes") == {n: x["sha256"] for n, x in V["variantes"].items()}
       and otra["alias"] == AL, (r.returncode, r.stderr[-300:]))
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(P)], capture_output=True, text=True)
    de_nuevo = json.loads(r.stdout) if r.returncode == 0 else {}
    ok("PREPARACIÓN · y repetida en la misma carpeta: todo «igual», nada cambiado",
       r.returncode == 0 and de_nuevo.get("cambiados") == [] and de_nuevo["escritos"]["nuevo"] == 0
       and de_nuevo["lanzador"]["sha256"] == otra["lanzador"]["sha256"], (r.returncode, r.stderr[-300:], de_nuevo.get("escritos")))
    # con algo real hecho, una configuración no se cambia sin --motivo; con él, lo de antes se conserva
    (P / AL / "real" / "C2" / "sonda").mkdir(parents=True)
    (P / AL / "real" / "C2" / "sonda" / "sonda.json").write_text("{}")
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(P), "--limite-tokens", "32768"],
                       capture_output=True, text=True)
    ok("PREPARACIÓN · con algo hecho en real/, cambiar el límite (otra configuración) sin --motivo → se niega y no toca nada",
       r.returncode != 0 and "--motivo" in r.stderr and sha(P / AL / "config" / MC.nombre_config(AL, "pleno")) == cfg()[1],
       (r.returncode, r.stderr[-300:]))
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(P), "--limite-tokens", "32768",
                        "--motivo", "ensayo: el punto rechaza 65536"], capture_output=True, text=True)
    lim = json.loads(r.stdout) if r.returncode == 0 else {}
    antes = sorted((P / AL).glob("antes_*"))
    ok("PREPARACIÓN · con --motivo: las ocho configuraciones cambian (otro sha, límite 32768), las de antes se conservan en "
       "antes_<fecha>/ con su sha y queda apuntado el motivo",
       r.returncode == 0 and len(antes) == 1 and lim["limite_tokens"] == 32768
       and not set(lim["variantes"].values()) & {x["sha256"] for x in V["variantes"].values()}
       and sha(antes[0] / "config" / MC.nombre_config(AL, "pleno")) == cfg()[1]
       and json.loads((P / AL / "config" / MC.nombre_config(AL, "pleno")).read_text())["limite_tokens"] == 32768
       and len(list((P / AL).glob("CAMBIO_DE_CONFIGURACION_*.txt"))) == 1, (r.returncode, r.stderr[-300:]))
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", "modelo.que-no-existe"], capture_output=True, text=True)
    ok("PREPARACIÓN · un modelo no conocido sin --alias → se niega", r.returncode != 0 and "--alias" in r.stderr, r.stderr[-200:])
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--alias", "otro-alias", "--nombre", "x",
                        "--destino", str(W / "prep_alias")], capture_output=True, text=True)
    ok("PREPARACIÓN · un modelo nuevo con --alias y --nombre se prepara igual (parametrizado)",
       r.returncode == 0 and (W / "prep_alias" / "otro-alias" / "lanza_otro-alias.py").is_file()
       and (W / "prep_alias" / "otro-alias" / "ordenes_C2_otro-alias.txt").is_file(), (r.returncode, r.stderr[-300:]))


def ordenes_escritas():
    for n in V["variantes"]:
        for cond in MC.CONDS:
            f = MC.ordenes_de(D, AL, n, cond)
            txt = f.read_text()
            ok("órdenes de %s · «%s» · %s = lo que genera escribe_ordenes_mantle (enteras: no llevan fecha)" % (AL, n, f.name),
               txt == EO.texto(AL, n, cond, D))
            cmds = [x for x in txt.splitlines() if x and not x.startswith("#")]
            llaman = [x for x in cmds if LANZA.name in x]
            f_cfg, h = cfg(n)
            otros = {y["sha256"] for m, y in V["variantes"].items() if m != n}
            ok("órdenes · «%s» · %s: llaman sólo %d (por %s), todas con la configuración y el sha de ESTA variante, y "
               "ninguna orden lleva el sha de otra" % (n, cond, 5 if cond == "C2" else 4, LANZA.name),
               len(llaman) == (5 if cond == "C2" else 4) and all(("%s %s" % (f_cfg, h)) in x for x in llaman)
               and not any(o in x for x in cmds for o in otros)
               and not any(("con_bedrock" in x or "LLM_SEMILLA" in x or "tablon" in x or "c2c3_local/real" in x
                            or "c2c3_terra" in x) for x in cmds), llaman[:1])
    for cond in MC.CONDS:
        txt = MC.ordenes_de(D, AL, "pleno", cond).read_text()
        lineas = txt.splitlines()
        cmds = [x for x in lineas if x and not x.startswith("#")]
        con = [x for x in cmds if "corre_llm.py consenso" in x]
        f6, f6r = (D / "logs" / ("consenso_%s_E0_salida.txt" % cond), D / "logs" / ("consenso_%s_E0_rep1_salida.txt" % cond))
        ok("%s · consenso sólo en la 6 y la 8T4, las dos ENTERAS a logs/ con noclobber y sólo el rc en pantalla" % cond,
           len(con) == 2 and all("( set -C; " in x and x.endswith("( exit $rc )") for x in con)
           and ("> %s 2>&1 ); rc=$?;" % f6) in con[0] and ("> %s 2>&1 ); rc=$?;" % f6r) in con[1])
        n_aut = 5 if cond == "C2" else 4
        ok("%s · %d autorizaciones por escribe_autorizacion.py --alias %s --variante pleno con heredoc ENTRECOMILLADO y "
           "PALABRAS_DE_ADRIAN sola en su línea; ni printf ni las palabras entre comillas dobles" % (cond, n_aut, AL),
           sum(1 for x in lineas if x == "PALABRAS_DE_ADRIAN") == n_aut
           and sum(1 for x in cmds if "escribe_autorizacion.py --alias %s --variante pleno" % AL in x
                   and x.endswith("<<'%s'" % MC.FIN_SI)) == n_aut
           and sum(1 for x in lineas if x == MC.FIN_SI) == n_aut and '"PALABRAS_DE_ADRIAN"' not in txt and "printf" not in txt)
        ok("%s · la cabecera dice el modelo, la variante, la tabla de las ocho variantes con su sha, y que subir el tope o "
           "bajar el precio pesimista necesita el sí de Adrián" % cond,
           MODELO_ID in lineas[0] and "«pleno»" in lineas[0] and all(x["sha256"] in txt for x in V["variantes"].values())
           and "las DOS cosas necesitan el sí de Adrián" in txt and "precio pesimista de TERRA" in txt)
        nums = [n for n, *_ in EO.ordenes(AL, "pleno", cond, D)[0]]
        ok("%s · el orden: 0, 1, 2%s, 2b, 2c, 3, 4, 4b, 5, 6, 7, 8, …" % (cond, ", 2F1, 2F2" if cond == "C2" else ""),
           nums[:14 if cond == "C2" else 12] == (["0", "1", "2", "2F1", "2F2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"]
                                                 if cond == "C2" else ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6",
                                                                       "7", "8"]), nums[:14])
        ok("%s · las salidas van a c2c3_mantle/%s/real/%s" % (cond, AL, cond),
           all(str(D / "real" / cond) in x for x in cmds if LANZA.name in x))
    if AL == "qwen3-235b":
        ok("qwen3-235b · la cabecera de sus órdenes avisa de lo que pasó en el Exp. 1 con otro Qwen3 y reasoning_effort high",
           "qwen.qwen3-next-80b-a3b" in MC.ordenes_de(D, AL, "pleno", "C2").read_text())


# ---------------------------------------------------------------- recorridos
def recorrido_real(W, puerto, srv):
    E, _ = escenario(W, "REAL", puerto)
    C2, C3 = ordenes_de("C2", E), ordenes_de("C3", E)
    m = [respuesta(x) for x in MALAS]
    p0 = len(peticiones(srv))
    s2 = flujo(E, "REAL", "C2", C2, ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"],
               cola={"2": [SONDA_OK], "4": m}, srv=srv)
    s = sonda_json(E)
    ok("REAL · sonda: pasa; variante pleno; canal «no_observable_declarado»; «model» devuelto = el id (regla «exacto»); "
       "finish stop; forma sin_razonamiento",
       s.get("pasa") and s["variante"] == "pleno" and s["comprobaciones"]["canal_congelado"] == "no_observable_declarado"
       and s["modelo_devuelto"] == MODELO_ID == s["modelo_configurado"] and s["modelo_coincide"] is True
       and s["comprobaciones"]["modelo_aceptado"] is True and s["modelo_regla"] == "exacto"
       and s["modelos_admitidos"] == [MODELO_ID] and s["separacion"]["forma"] == "sin_razonamiento"
       and s["error_proveedor"] is None, s.get("comprobaciones"))
    ok("REAL · sonda: un solo intento (reintentos 0)", s.get("intentos") == 1, s.get("intentos"))
    t = json.loads(s2["2b"][1])
    ok("REAL · 2b: tokens de la sonda leídos del transporte, sin el texto de la respuesta; «model» devuelto admitido",
       t["llamadas"][0]["estado"] == "OK" and t["llamadas"][0]["tokens"]["entrada"] > 0 and '"ok": true' not in s2["2b"][1]
       and t["modelo_devuelto_estricto"] == dict(t["modelo_devuelto_estricto"], admitidos=[MODELO_ID], no_admitidos=[], pasa=True)
       and (E / "real" / "C2" / "tokens" / "tokens_sonda.json").is_file(), s2["2b"][1][-300:])
    ok("REAL · 2c: el precio pesimista de la copia cubre la fuente (la de Terra) y dice que el de este modelo no está comprobado",
       "PASA" in s2["2c"][1] and "no está comprobado" in s2["2c"][1] and MODELO_ID in s2["2c"][1], s2["2c"][1][-300:])
    c0 = E / "real" / "C2" / "corridas" / "C2_E0"
    info = json.loads((c0 / "corrida.json").read_text())
    ok("REAL · C2 E0 · corrida.json: modo prueba (no pasa por real), 5 OK, sin semilla, config de prueba del pleno",
       info["modo"] == "prueba" and info["estados"] == ["OK"] * 5 and info["semillas"] == [None] * 5
       and info["config_base"]["ruta"] == str(E / "config_prueba" / cfg()[0].name), (info["modo"], info.get("estados")))
    v = ultima_json(s2["5"][1])
    ok("REAL · C2 · valida: 0 válidas, códigos de FORMA (NO_PARSEABLE / ESQUEMA): nada comparado con los datos",
       v.get("validas") == [] and set(v.get("codigos", [])) <= {"NO_PARSEABLE", "ESQUEMA"}, v)
    orden_a_fichero_sola("REAL", "C2", s2, E)
    e8 = json.loads((E / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
    ok("REAL · C2 · orden 8 → PENDIENTE_E1", e8["veredicto"] == "PENDIENTE_E1", e8["veredicto"])
    s3 = flujo(E, "REAL", "C3", C3, ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"], cola={"4": m}, srv=srv)
    ok("REAL · C3 · orden 2: comprueba la sonda de C2 sin red", "\"pasa\": true" in s3["2"][1], s3["2"][1][-200:])
    v = ultima_json(s3["5"][1])
    ok("REAL · C3 · valida: 0 válidas por forma, sin recorte (no se llegó al mapa)",
       v.get("validas") == [] and set(v.get("codigos", [])) <= {"NO_PARSEABLE", "ESQUEMA"} and v.get("recorte") == [None] * 5, v)
    orden_a_fichero_sola("REAL", "C3", s3, E)
    e8 = json.loads((E / "real" / "C3" / "escalera_C3" / "ESCALERA_C3.json").read_text())
    ok("REAL · C3 · orden 8 → PENDIENTE_E1", e8["veredicto"] == "PENDIENTE_E1", e8["veredicto"])
    s2b = flujo(E, "REAL", "C2", C2, ["9", "10", "10b", "11", "12", "13"], cola={"10": m}, srv=srv)
    e13 = json.loads((E / "real" / "C2" / "escalera_C2_E1" / "ESCALERA_C2.json").read_text())
    ok("REAL · C2 · orden 13 → FALLIDA, «sin semilla»", e13["veredicto"] == "FALLIDA"
       and (e13.get("semillas") or {}).get("modo") == "sin semilla", (e13["veredicto"], e13.get("semillas")))
    lib = libro(E)
    ok("REAL · libro de la copia tras sonda + C2 E0 + C3 E0 + C2 E1: 4 reservas (1, 5, 5, 5) = 16,69 $",
       [x["llamadas"] for x in lib] == [1, 5, 5, 5] and abs(sum(x["reserva_usd"] for x in lib) - 16 * 1.04304) < 0.01, lib)
    auts = [E / "real" / "C2" / "AUTORIZACION_sonda.txt", E / "real" / "C2" / "AUTORIZACION_E0.txt",
            E / "real" / "C3" / "AUTORIZACION_E0.txt", E / "real" / "C2" / "AUTORIZACION_E1.txt"]
    ss = [CA.sello(a) for a in auts]
    ok("REAL · cada fila del libro lleva el alias, el id, la variante, el sha256 ENTERO de su autorización, su sello (el "
       "sha256 de su instante) y su instante; los cuatro sellos son distintos",
       all(sha(a) in x["motivo"] and ("· sello %s · instante %s ·" % z) in x["motivo"]
           and ("Mantle · %s (%s) ·" % (AL, MODELO_ID)) in x["motivo"] and "· variante pleno ·" in x["motivo"]
           for a, z, x in zip(auts, ss, lib)) and len({z[0] for z in ss}) == 4
       and all(z[0] == MC.sello_de_instante(z[1]) for z in ss), [x["motivo"][:160] for x in lib])
    n_antes = len(peticiones(srv))
    s3b = flujo(E, "REAL", "C3", C3, ["9", "10"], esperado={"10": 3}, srv=srv)
    ok("REAL · C3 E1 con 20 $: NO CABE → el lanzador se niega (rc 3) sin reservar, sin llamar y sin crear la corrida",
       "no cabe en el tope" in s3b["10"][2] and len(libro(E)) == 4 and len(peticiones(srv)) == n_antes
       and not (E / "real" / "C3" / "corridas" / "C3_E1").exists(), s3b["10"][2][-300:])
    t = json.loads((E / "con_bedrock_copia" / "tope.json").read_text())
    t["tope_usd"] = 30.0
    t["_ensayo_subido"] = "simula el sí de Adrián a subir el tope (sólo en la copia)"
    (E / "con_bedrock_copia" / "tope.json").write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n")
    s3c = flujo(E, "REAL", "C3", C3, ["10", "10b", "11", "12", "13"], cola={"10": m}, srv=srv)
    e13 = json.loads((E / "real" / "C3" / "escalera_C3_E1" / "ESCALERA_C3.json").read_text())
    ok("REAL · C3 E1 con el tope de la copia en 30 $: pasa (la autorización de la 9 no se había gastado) → orden 13 → "
       "FALLIDA", e13["veredicto"] == "FALLIDA", e13["veredicto"])
    lib = libro(E)
    ok("REAL · libro final: 5 reservas (1, 5, 5, 5, 5), 21 llamadas", [x["llamadas"] for x in lib] == [1, 5, 5, 5, 5], lib)
    pet = peticiones(srv)[p0:]
    m_sonda = json.loads(MC.MENSAJES_SONDA[0].read_text())
    m_c2 = json.loads((MC.PREPS["C2"][0] / "mensajes.json").read_text())
    m_c3 = json.loads((MC.PREPS["C3"][0] / "mensajes.json").read_text())
    esperados = [m_sonda] + [m_c2] * 5 + [m_c3] * 5 + [m_c2] * 5 + [m_c3] * 5
    ok("REAL · 21 peticiones, todas a la ruta de mantle (/v1/chat/completions) con el cuerpo del pleno (model %s, "
       "max_completion_tokens 65536, temperature 1, top_p 1, reasoning_effort high, sin seed ni max_tokens, nada más) y "
       "Authorization Bearer" % MODELO_ID, len(pet) == 21 and all(cuerpo_ok(p) for p in pet),
       (len(pet), [sorted(p["cuerpo"]) for p in pet[:1]]))
    ok("REAL · los mensajes enviados son IDÉNTICOS a mensajes.json de la preparación (sonda, C2 = prep_C2_v2 fdb7dd9e…, "
       "C3 = prep_C3_recorte 574ccf37…) en las 21",
       len(pet) == 21 and all(p["cuerpo"]["messages"] == e for p, e in zip(pet, esperados))
       and sha(MC.PREPS["C2"][0] / "mensajes.json") == MC.PREPS["C2"][1]
       and sha(MC.PREPS["C3"][0] / "mensajes.json") == MC.PREPS["C3"][1])
    sin_recuentos("REAL", dict(**{"C2_" + k: v for k, v in s2.items()}, **{"C3_" + k: v for k, v in s3.items()},
                               **{"C2b_" + k: v for k, v in s2b.items()}, **{"C3c_" + k: v for k, v in s3c.items()}))
    return E


def recorrido_sint(W, puerto, srv, S, nombre, cond, prep, E0, E1=None):
    E, _ = escenario(W, nombre, puerto)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de(cond, E, prep=prep)
    nums = ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"]
    cola = {"4": [respuesta(x, rt=1500) for x in E0]}
    if cond == "C2":
        cola["2"] = [SONDA_OK]
    else:
        planta_sonda(E)                      # la sonda es la de C2 de la misma carpeta
    if E1:
        nums += ["9", "10", "10b", "11", "12", "13"]
        cola["10"] = [respuesta(x, rt=1500) for x in E1]
    sal = flujo(E, nombre, cond, por, nums, env=env, cola=cola, srv=srv)
    orden_a_fichero_sola(nombre, cond, sal, E)
    sin_recuentos(nombre, sal)
    return E, sal


def transporte_E0(W, puerto, srv, S, prep2, resp, esc_pendiente):
    """Con reintentos 0, una caída de conexión es UNA petición, la tanda pasa a REPETIR_TANDA_TRANSPORTE y la repetición
    (8T1–8T6) va con su propio sí y su propia reserva."""
    Et, _ = escenario(W, "TRANSPORTE", puerto)
    planta_sonda(Et)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de("C2", Et, prep=prep2)
    base = Et / "real" / "C2"
    items = [respuesta(x) for x in resp("C2", "consenso")]
    items[1] = {"cierra": True}
    p0 = len(peticiones(srv))
    sal = flujo(Et, "TRANSPORTE", "C2", por, ["3", "4", "4b", "5", "6", "7", "8"], env=env, cola={"4": items}, srv=srv)
    info = json.loads((base / "corridas" / "C2_E0" / "corrida.json").read_text())
    ok("TRANSPORTE · E0: la llamada 2, con la conexión cerrada sin respuesta → ERROR_CONEXION; las otras 4, OK",
       info.get("estados") == ["OK", "ERROR_CONEXION", "OK", "OK", "OK"], info.get("estados"))
    t = json.loads(sal["4b"][1])
    ok("TRANSPORTE · con reintentos 0 cada llamada hizo UNA petición HTTP, también la que falló (5 para 5)",
       [x["peticiones_http"] for x in t["llamadas"]] == [1] * 5 and len(peticiones(srv)) - p0 == 5,
       ([x["peticiones_http"] for x in t["llamadas"]], len(peticiones(srv)) - p0))
    esc = base / "escalera_C2" / "ESCALERA_C2.json"
    e8 = json.loads(esc.read_text())
    ok("TRANSPORTE · orden 8 → REPETIR_TANDA_TRANSPORTE de la tanda 1 (hoja §1.T)",
       e8["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and e8.get("tanda") == 1, (e8["veredicto"], e8.get("tanda")))
    envE = ENV(Et, **env)
    rc, o, e = corre(por["8T1"][1], env=envE)
    aut_rep = base / "AUTORIZACION_E0_rep1.txt"
    ok("TRANSPORTE · 8T1 escribe la autorización de la repetición con «Clave: %s»" % MC.clave(AL, "C2", "E0·rep1"),
       rc == 0 and ("Clave: " + MC.clave(AL, "C2", "E0·rep1")) in aut_rep.read_text().splitlines(), (rc, e[-200:]))
    otra = base / "AUTORIZACION_E0_otra.txt"
    corre("%s %s --alias %s --variante pleno --cond C2 --paso E0 --salida %s <<'X'\n%s · otra\nX" % (
        EO.PY_LANZA, EO.ESCRIBE_AUT, AL, otra, PALABRAS_SECO), env=envE)
    cor = base / "corridas"
    L = "%s %s" % (EO.PY_LANZA, LANZA)
    tail = "%s %s" % cfg()
    niega("TRANSPORTE · «llama» a C2_E0_rep1 (E0 sólo va a C2_E0; la repetición, con «repite»)", Et, srv,
          "%s llama C2 %s %s %s %s" % (L, prep2, cor / "C2_E0_rep1", tail, aut_rep), "C2_E0", cor / "C2_E0_rep1", env)
    niega("TRANSPORTE · «repite» a C2_E0_rep2 cuando la escalera sólo juzgó C2_E0", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc, cor / "C2_E0_rep2", tail, aut_rep), "repetición 2",
          cor / "C2_E0_rep2", env)
    niega("TRANSPORTE · «repite» con una autorización de E0 (no de E0·rep1)", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc, cor / "C2_E0_rep1", tail, otra), MC.clave(AL, "C2", "E0·rep1"),
          cor / "C2_E0_rep1", env)
    niega("TRANSPORTE · «repite» con una escalera en PENDIENTE_E1 (no hay nada que repetir)", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc_pendiente, cor / "C2_E0_rep1", tail, aut_rep),
          "REPETIR_TANDA_TRANSPORTE de la tanda 1", cor / "C2_E0_rep1", env)
    rep = [respuesta(x) for x in resp("C2", "consenso")]
    s2 = flujo(Et, "TRANSPORTE", "C2", por, ["8T2"], env=env, cola={"8T2": rep}, srv=srv)
    niega("TRANSPORTE · otra vez la 8T2 con la MISMA autorización (la escalera aún pide repetir) → «YA USADA»", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc, cor / "C2_E0_rep1", tail, aut_rep), "YA USADA", None, env)
    s3 = flujo(Et, "TRANSPORTE", "C2", por, ["8T2b", "8T3", "8T4", "8T5", "8T6"], env=env, srv=srv)
    lib = libro(Et)
    ok("TRANSPORTE · libro: E0 y su repetición, 5 + 5 llamadas, cada fila con el sha256 de SU autorización (distintas) y "
       "la repetición como «E0·rep1»", [x["llamadas"] for x in lib] == [5, 5]
       and sha(base / "AUTORIZACION_E0.txt") in lib[0]["motivo"] and sha(aut_rep) in lib[1]["motivo"]
       and "· E0·rep1 ·" in lib[1]["motivo"] and sha(aut_rep) != sha(base / "AUTORIZACION_E0.txt"), lib)
    ok("TRANSPORTE · 10 peticiones en total (5 de E0 y 5 de la repetición), ninguna de más",
       len(peticiones(srv)) - p0 == 10, len(peticiones(srv)) - p0)
    e = json.loads(esc.read_text())
    previo = esc.with_name("ESCALERA_C2_previo_1.json")
    ok("TRANSPORTE · 8T6: escalera con C2_E0 (anulada) y C2_E0_rep1 → OK en E0; el libro de la 8 queda como "
       "ESCALERA_C2_previo_1.json (REPETIR_TANDA_TRANSPORTE)", e["veredicto"] == "OK" and previo.is_file()
       and json.loads(previo.read_text())["veredicto"] == "REPETIR_TANDA_TRANSPORTE"
       and (e.get("vigente") or {}).get("corrida") == str(cor / "C2_E0_rep1"), (e["veredicto"], e.get("vigente")))
    orden_a_fichero_sola("TRANSPORTE", "C2", s3, Et, n="8T4", fichero="consenso_C2_E0_rep1_salida.txt")
    sin_recuentos("TRANSPORTE", dict(**sal, **{"r" + k: v for k, v in s2.items()}, **{"s" + k: v for k, v in s3.items()}))


def transporte_E1(W, puerto, srv, S, prep2, resp):
    """La repetición de E1 por transporte (13T1–13T5)."""
    Et, _ = escenario(W, "TRANSPORTE_E1", puerto)
    planta_sonda(Et)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de("C2", Et, prep=prep2)
    base = Et / "real" / "C2"
    e1 = [respuesta(x) for x in resp("C2", "consenso")]
    e1[2] = {"http": 500, "error": "fallo de transporte de prueba"}
    p0 = len(peticiones(srv))
    sal = flujo(Et, "TRANSPORTE_E1", "C2", por, ["3", "4", "4b", "5", "6", "7", "8", "9", "10", "10b", "11", "12", "13"],
                env=env, cola={"4": [respuesta(x) for x in resp("C2", "tres_validas")], "10": e1}, srv=srv)
    esc1 = base / "escalera_C2_E1" / "ESCALERA_C2.json"
    e13 = json.loads(esc1.read_text())
    ok("TRANSPORTE_E1 · E1 con un HTTP 500 en la llamada 3 → la 13 da REPETIR_TANDA_TRANSPORTE de la tanda 2",
       e13["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and e13.get("tanda") == 2, (e13["veredicto"], e13.get("tanda")))
    t = json.loads(sal["10b"][1])
    ok("TRANSPORTE_E1 · la 10b enseña el error HTTP 500 del PROVEEDOR de la llamada 3 (su mensaje), no una respuesta",
       [x["intentos"][0].get("estado_http") for x in t["llamadas"]] == [200, 200, 500, 200, 200]
       and t["llamadas"][2]["intentos"][0]["error_proveedor"]["mensaje"] == "fallo de transporte de prueba"
       and all("error_proveedor" not in x["intentos"][0] for i, x in enumerate(t["llamadas"]) if i != 2),
       [x["intentos"] for x in t["llamadas"]][2:3])
    s1 = flujo(Et, "TRANSPORTE_E1", "C2", por, ["13T1"], env=env, srv=srv)
    niega("TRANSPORTE_E1 · «tanda2» a C2_E1 otra vez con la escalera en REPETIR de la tanda 2 (va a C2_E1_rep1)", Et, srv,
          "%s %s tanda2 C2 %s %s %s %s %s %s" % ((EO.PY_LANZA, LANZA, prep2, esc1, base / "corridas" / "C2_E1") + cfg()
                                                  + (base / "AUTORIZACION_E1_rep1.txt",)), "C2_E1_rep1", None, env)
    s2 = flujo(Et, "TRANSPORTE_E1", "C2", por, ["13T2", "13T2b", "13T3", "13T4", "13T5"], env=env,
               cola={"13T2": [respuesta(x) for x in resp("C2", "consenso")]}, srv=srv)
    e = json.loads(esc1.read_text())
    ok("TRANSPORTE_E1 · 13T5: E0 (3 válidas) + la repetición de E1 (5) → 8 de 10 → OK; el libro de la 13 queda como "
       "previo_1", e["veredicto"] == "OK" and esc1.with_name("ESCALERA_C2_previo_1.json").is_file(), e["veredicto"])
    lib = libro(Et)
    ok("TRANSPORTE_E1 · libro: 5 (E0) + 5 (E1) + 5 (repetición de E1, «E1·rep1»), cada una con su autorización",
       [x["llamadas"] for x in lib] == [5, 5, 5] and "· E1·rep1 ·" in lib[2]["motivo"]
       and sha(base / "AUTORIZACION_E1_rep1.txt") in lib[2]["motivo"], lib)
    ok("TRANSPORTE_E1 · 15 peticiones, una por llamada", len(peticiones(srv)) - p0 == 15, len(peticiones(srv)) - p0)
    sin_recuentos("TRANSPORTE_E1", dict(**sal, **{"a" + k: v for k, v in s1.items()}, **{"b" + k: v for k, v in s2.items()}))


def transporte_E0_y_E1(W, puerto, srv, S, prep2, resp):
    """La repetición de E0 y DESPUÉS E1: la 10 lee el libro de la 8T6 y la «13 tras 8T» junta E0 + su repetición con E1."""
    Et, _ = escenario(W, "TRANSPORTE_E0_E1", puerto)
    planta_sonda(Et)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de("C2", Et, prep=prep2)
    base = Et / "real" / "C2"
    e0 = [respuesta(x) for x in resp("C2", "tres_validas")]
    e0[4] = {"cierra": True}
    p0 = len(peticiones(srv))
    sal = flujo(Et, "TRANSPORTE_E0_E1", "C2", por,
                ["3", "4", "4b", "5", "6", "7", "8", "8T1", "8T2", "8T2b", "8T3", "8T4", "8T5", "8T6"], env=env,
                cola={"4": e0, "8T2": [respuesta(x) for x in resp("C2", "tres_validas")]}, srv=srv)
    e = json.loads((base / "escalera_C2" / "ESCALERA_C2.json").read_text())
    ok("TRANSPORTE_E0_E1 · E0 con una caída → REPETIR; su repetición con 3 válidas → la 8T6 da PENDIENTE_E1",
       e["veredicto"] == "PENDIENTE_E1", e["veredicto"])
    s2 = flujo(Et, "TRANSPORTE_E0_E1", "C2", por, ["9", "10", "10b", "11", "12", "13tras8T"], env=env,
               cola={"10": [respuesta(x) for x in resp("C2", "consenso")]}, srv=srv)
    e = json.loads((base / "escalera_C2_E1" / "ESCALERA_C2.json").read_text())
    ok("TRANSPORTE_E0_E1 · la «13 tras 8T» (tanda 1 = E0 anulada + su repetición, tanda 2 = E1) → 8 de 10 → OK",
       e["veredicto"] == "OK" and [p.get("corrida") for p in e["pasos"] if p.get("tanda") == "1"]
       == [str((base / "corridas" / x).resolve()) for x in ("C2_E0", "C2_E0_rep1")], (e["veredicto"], e.get("motivo")))
    ok("TRANSPORTE_E0_E1 · libro 5 + 5 + 5 («E0», «E0·rep1», «E1») y 15 peticiones",
       [x["llamadas"] for x in libro(Et)] == [5, 5, 5] and "· E0·rep1 ·" in libro(Et)[1]["motivo"]
       and "· E1 ·" in libro(Et)[2]["motivo"] and len(peticiones(srv)) - p0 == 15, libro(Et))
    sin_recuentos("TRANSPORTE_E0_E1", dict(**sal, **{"b" + k: v for k, v in s2.items()}))


def transporte_C3(W, puerto, srv, S, prep3, resp):
    """Las órdenes 8T de C3 (consenso de la repetición a su propio fichero, regla A sin tocar)."""
    Et, _ = escenario(W, "TRANSPORTE_C3", puerto)
    planta_sonda(Et)
    por = ordenes_de("C3", Et, prep=prep3)
    base = Et / "real" / "C3"
    caja = resp("C3", "recorte_consenso")
    e0 = [respuesta(x) for x in caja]
    e0[0] = {"cierra": True}
    sal = flujo(Et, "TRANSPORTE_C3", "C3", por, ["2", "2c", "3", "4", "4b", "5", "6", "7", "8", "8T1", "8T2", "8T2b", "8T3",
                                                  "8T4", "8T5", "8T6"],
                cola={"4": e0, "8T2": [respuesta(x) for x in caja]}, srv=srv)
    e = json.loads((base / "escalera_C3" / "ESCALERA_C3.json").read_text())
    ok("TRANSPORTE_C3 · E0 de C3 con una caída → REPETIR → 8T1–8T6 → OK; el libro de la 8 queda como previo_1",
       e["veredicto"] == "OK" and (base / "escalera_C3" / "ESCALERA_C3_previo_1.json").is_file(), e["veredicto"])
    orden_a_fichero_sola("TRANSPORTE_C3", "C3", sal, Et, n="8T4", fichero="consenso_C3_E0_rep1_salida.txt")
    ok("TRANSPORTE_C3 · libro 5 + 5, la repetición «E0·rep1» con su autorización",
       [x["llamadas"] for x in libro(Et)] == [5, 5] and sha(base / "AUTORIZACION_E0_rep1.txt") in libro(Et)[1]["motivo"],
       libro(Et))
    sin_recuentos("TRANSPORTE_C3", sal)


def real_transporte(W, puerto, srv):
    """Preparación real de C2 y una caída de conexión → REPETIR (para «repite» en modo real con el centinela)."""
    E, _ = escenario(W, "REAL_TRANSPORTE", puerto)
    planta_sonda(E)
    C2 = ordenes_de("C2", E)
    m = [respuesta(x) for x in MALAS]
    m[1] = {"cierra": True}
    sal = flujo(E, "REAL_TRANSPORTE", "C2", C2, ["3", "4", "4b", "5", "6", "7", "8"], cola={"4": m}, srv=srv)
    e8 = json.loads((E / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
    ok("REAL_TRANSPORTE · con la preparación real, una caída de conexión → REPETIR_TANDA_TRANSPORTE de la tanda 1",
       e8["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and e8.get("tanda") == 1, e8["veredicto"])
    sin_recuentos("REAL_TRANSPORTE", sal)
    return E


def arnes_reintentos(W, puerto, srv):
    """La diferencia medida entre reintentos 0 (hoy) y 1 (la plantilla): una caída de conexión, cuántas peticiones."""
    Dd = W / "arnes_reintentos"
    Dd.mkdir()
    c = json.loads(cfg()[0].read_text())
    c.update(url="http://127.0.0.1:%d%s" % (puerto, RUTA_MANTLE),
             marca_prueba="ENSAYO_MANTLE_SIN_RED (servidor_falso_mantle.py en 127.0.0.1; no es Bedrock)")
    (Dd / "cfg_reintentos_0.json").write_text(json.dumps(c, indent=1, ensure_ascii=False))
    (Dd / "cfg_ruta_de_antes.json").write_text(json.dumps(dict(c, url="http://127.0.0.1:%d%s" % (puerto, RUTA_RUNTIME)),
                                                          indent=1, ensure_ascii=False))
    (Dd / "cfg_reintentos_1_como_la_plantilla.json").write_text(json.dumps(dict(c, reintentos=1, pausa_reintento_s=0),
                                                                           indent=1, ensure_ascii=False))
    prog = ("import sys, json; sys.path.insert(0, %r); import arnes_api as A; "
            "a = A.Arnes(sys.argv[1], sys.argv[2], modo='prueba'); "
            "r = a.llama(mensajes=[{'role': 'user', 'content': 'ensayo'}]); "
            "print(json.dumps({'estado': r['estado'], 'intentos': r['intentos']}))" % str(MC.ARNES.parent))
    for nombre, n_cola, esperado in (("cfg_reintentos_0.json", 1, 1), ("cfg_reintentos_1_como_la_plantilla.json", 2, 2)):
        encola(srv, [{"cierra": True}] * n_cola)
        p0 = len(peticiones(srv))
        r = subprocess.run([PY, "-B", "-c", prog, str(Dd / nombre), str(Dd / ("transporte_" + nombre + "l"))],
                           capture_output=True, text=True, env=entorno({"AWS_BEARER_TOKEN_BEDROCK": FALSO}))
        res = ultima_json(r.stdout)
        ok("ARNÉS · %s: una caída de conexión → ERROR_CONEXION con %d petición(es) HTTP%s" % (
            nombre, esperado, " (con una sola reserva: por eso van 0)" if esperado == 2 else " (la reserva es exacta)"),
           res.get("estado") == "ERROR_CONEXION" and res.get("intentos") == esperado
           and len(peticiones(srv)) - p0 == esperado, (r.returncode, r.stderr[-300:], res, len(peticiones(srv)) - p0))
    p0, n_cola = len(peticiones(srv)), len(list((srv / "cola").glob("*.json")))
    prog2 = prog.replace("'intentos': r['intentos']", "'intentos': r['intentos'], 'http': r['estado_http']")
    r = subprocess.run([PY, "-B", "-c", prog2, str(Dd / "cfg_ruta_de_antes.json"), str(Dd / "transporte_ruta_de_antes.jsonl")],
                       capture_output=True, text=True, env=entorno({"AWS_BEARER_TOKEN_BEDROCK": FALSO}))
    res = ultima_json(r.stdout)
    ok("ARNÉS · la ruta de bedrock-runtime (/openai/v1/…) en el servidor falso → HTTP 404 con una petición y sin gastar la "
       "cola: el ensayo corre por la ruta de mantle", res.get("estado") == "ERROR_HTTP" and res.get("http") == 404
       and len(peticiones(srv)) - p0 == 1 and peticiones(srv)[-1]["ruta"] == RUTA_RUNTIME
       and len(list((srv / "cola").glob("*.json"))) == n_cola, (r.returncode, r.stderr[-300:], res))


def sondas_que_paran(W, puerto, srv):
    sin_prefijo = MODELO_ID.split(".", 1)[1]
    casos = (
        ("HTTP_400_COMO_EL_DE_TERRA", {"http": 400, "error_json": {"error": {"code": "validation_error",
                                                                          "type": "invalid_request_error",
                                                                          "message": "Operation not allowed"}}},
         lambda s: s["estado"] == "ERROR_HTTP" and s["estado_http"] == 400 and not s["comprobaciones"]["transporte_ok"]
         and s["error_proveedor"] == {"codigo": "validation_error", "tipo": "invalid_request_error", "parametro": None,
                                      "mensaje": "Operation not allowed", "campos_nombrados": []}, ("PARAR", None)),
        ("HTTP_400_DE_PARAMETROS_SIN_NOMBRE", {"http": 400, "error_json": {"error": {
            "code": "unsupported_parameter", "type": "invalid_request_error", "message": "An unsupported parameter was sent."}}},
         lambda s: s["estado_http"] == 400 and s["error_proveedor"]["campos_nombrados"] == [], ("OTRA_VARIANTE", "minimo")),
        ("HTTP_401", {"http": 401, "error_json": {"error": {"code": "access_denied",
                                                           "message": "%s is not available for this account" % MODELO_ID}}},
         lambda s: s["estado_http"] == 401 and s["error_proveedor"]["codigo"] == "access_denied"
         and MODELO_ID in s["error_proveedor"]["mensaje"], ("PARAR", None)),
        ("HTTP_429", {"http": 429, "error_json": {"error": {"code": "throttled", "message": "Too many requests"}}},
         lambda s: s["estado_http"] == 429, ("PARAR", None)),
        ("CONEXION_CERRADA", {"cierra": True},
         lambda s: s["estado"] == "ERROR_CONEXION" and s["intentos"] == 1, ("PARAR", None)),
        ("MODELO_SIN_PREFIJO", respuesta('{"ok": true}', model=sin_prefijo),
         lambda s: s["modelo_coincide"] is False and s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo"
         and s["comprobaciones"]["transporte_ok"] and not s["comprobaciones"]["modelo_aceptado"], ("PARAR", None)),
        ("MODELO_CON_VERSION", respuesta('{"ok": true}', model=MODELO_ID + "-v1:0"),
         lambda s: s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo", ("PARAR", None)),
        ("MODELO_EN_MAYUSCULAS", respuesta('{"ok": true}', model=MODELO_ID.upper()),
         lambda s: s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo", ("PARAR", None)),
        ("MODELO_CON_GLOBAL", respuesta('{"ok": true}', model="global." + MODELO_ID),
         lambda s: s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo", ("PARAR", None)),
        ("SIN_MODEL", respuesta('{"ok": true}', sin_model=True),
         lambda s: s["modelo_devuelto"] == "NO_DEVUELTO" and s["modelo_aceptado"] is False
         and s["modelo_regla"] == "no_devuelto", ("PARAR", None)),
        ("MARCAS", respuesta('Here: <reasoning>x</reasoning>{"ok": true}'),
         lambda s: s["separacion"]["estado"] == "RECHAZADA", ("PARAR", None)),
        ("THINK_EN_EL_CONTENIDO", respuesta('<think>mmm</think>{"ok": true}'),
         lambda s: s["separacion"]["estado"] == "OK" and s["parseo"]["codigo"] == "NO_PARSEABLE"
         and not s["comprobaciones"]["parser_congelado_ok"], ("PARAR", None)),
        ("FINISH_LENGTH", respuesta('{"ok": true}', finish_reason="length"),
         lambda s: s["finish_reason"] == "length" and not s["comprobaciones"]["finish_reason_stop"], ("PARAR", None)))
    for nombre, item, comprueba, (decision, siguiente) in casos:
        E, _ = escenario(W, "SONDA_" + nombre, puerto)
        C2 = ordenes_de("C2", E)
        flujo(E, "SONDA_" + nombre, "C2", C2, ["1", "2"], esperado={"2": 1}, cola={"2": [item]}, srv=srv)
        s = sonda_json(E)
        ok("SONDA_%s · la sonda NO pasa (sale 1) y lo dice en sonda.json" % nombre, s.get("pasa") is False and comprueba(s),
           (s.get("comprobaciones"), s.get("error_proveedor"), s.get("modelo_regla")))
        if nombre == "MARCAS":
            ok("SONDA_MARCAS · el lector no ve nada (llamada_1.txt vacío)",
               (E / "real" / "C2" / "sonda" / "llamada_1.txt").read_text() == "")
        rc, o, e = corre(C2["2F1"][1], env=ENV(E))
        d = ultima_json(o)
        ok("SONDA_%s · la 2F1 (que_quitar.py) dice %s%s y sale %d" % (
            nombre, decision, " → «%s», con su sha y sus órdenes" % siguiente if siguiente else "", 1 if decision == "PARAR" else 0),
           rc == (1 if decision == "PARAR" else 0) and d.get("decision") == decision and d.get("variante_siguiente") == siguiente
           and (siguiente is None or (d.get("sha256") == cfg(siguiente)[1] and d.get("config") == str(cfg(siguiente)[0])
                                      and d.get("ordenes_C2") == str(MC.ordenes_de(D, AL, siguiente, "C2")))),
           (rc, d, e[-200:]))
        rc, o, e = corre(ordenes_de("C3", E)["2"][1], env=ENV(E))
        ok("SONDA_%s · la orden 2 de C3 (comprueba la sonda) se niega" % nombre, rc != 0 and "NO" in e, (rc, e[-200:]))
        if nombre in ("HTTP_401", "MODELO_SIN_PREFIJO"):
            corre(C2["3"][1], env=ENV(E))                      # una autorización de E0 buena
            niega("SONDA_%s · y E0 de C2, con su autorización, se niega: la sonda no pasó" % nombre, E, srv, C2["4"][1],
                  "no pasó con ESTA configuración", E / "real" / "C2" / "corridas" / "C2_E0")


def niveles(W, puerto, srv, S, prep2, resp):
    """No se sabe qué parámetros acepta el punto para cada modelo: de la sonda del «pleno» a la variante que acepte."""
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    # --- (a) el punto rechaza reasoning_effort
    E, _ = escenario(W, "NIVEL_SIN_RAZONAMIENTO", puerto)
    base = E / "real" / "C2"
    rech = {"rechaza_si_lleva": ["reasoning_effort"], "content": '{"ok": true}'}
    C2, C3 = ordenes_de("C2", E, prep=prep2), ordenes_de("C3", E)
    p0 = len(peticiones(srv))
    flujo(E, "NIVEL (pleno)", "C2", C2, ["1", "2"], env=env, esperado={"2": 1}, cola={"2": [rech]}, srv=srv)
    s = sonda_json(E)
    ok("NIVEL · el punto rechaza reasoning_effort: la sonda del «pleno» da HTTP 400 y apunta el error del proveedor "
       "(parámetro reasoning_effort)", s["pasa"] is False and s["estado_http"] == 400 and s["variante"] == "pleno"
       and s["error_proveedor"]["parametro"] == "reasoning_effort"
       and "reasoning_effort" in s["error_proveedor"]["campos_nombrados"]
       and set(s["error_proveedor"]["campos_nombrados"]) <= {"reasoning_effort", "model"}, s.get("error_proveedor"))
    rc, o, e = corre(C2["2F1"][1], env=ENV(E))
    d = ultima_json(o)
    var = "sin_reasoning_effort"
    ok("NIVEL · la 2F1 dice OTRA_VARIANTE «sin_reasoning_effort», con la ruta de su configuración, su sha256 y sus "
       "órdenes, y que cada intento necesita OTRO sí", rc == 0 and d.get("decision") == "OTRA_VARIANTE"
       and d.get("variante_siguiente") == var and d.get("sha256") == cfg(var)[1] and d.get("config") == str(cfg(var)[0])
       and d.get("ordenes_C2") == str(MC.ordenes_de(D, AL, var, "C2")) and d.get("ordenes_C3") == str(MC.ordenes_de(D, AL, var, "C3"))
       and "OTRO sí de Adrián" in o and cfg(var)[1] in o, (rc, d, e[-200:]))
    Cv2, Cv3 = ordenes_de("C2", E, variante=var, prep=prep2), ordenes_de("C3", E, variante=var)
    niega("NIVEL · la sonda de la otra variante con la autorización del «pleno» (aún sin apartar) → no vale: nombra otra "
          "configuración", E, srv, Cv2["2"][1], "Modelo", None, env)
    rc, o, e = corre(C2["2F2"][1], env=ENV(E))
    ok("NIVEL · la 2F2 aparta la sonda fallida y su autorización (…_fallida_1), sin borrar nada",
       rc == 0 and (base / "sonda_fallida_1" / "sonda.json").is_file() and (base / "AUTORIZACION_sonda_fallida_1.txt").is_file()
       and not (base / "sonda").exists() and not (base / "AUTORIZACION_sonda.txt").exists(), (rc, e[-200:]))
    gastada = (base / "AUTORIZACION_sonda_fallida_1.txt").read_text()
    (base / "AUTORIZACION_sonda.txt").write_text(gastada.replace(cfg()[1], cfg(var)[1]).replace("«pleno»", "«%s»" % var))
    niega("NIVEL · la autorización gastada, reescrita a mano para la otra variante (mismo instante) → «YA USADA»: cada "
          "intento necesita su sí", E, srv, Cv2["2"][1], "YA USADA", base / "sonda", env)
    (base / "AUTORIZACION_sonda.txt").rename(base / "AUTORIZACION_sonda_reescrita_a_mano.txt")
    flujo(E, "NIVEL («%s»)" % var, "C2", Cv2, ["1", "2", "2b", "2c"], env=env, cola={"2": [rech]}, srv=srv)
    s = sonda_json(E)
    ok("NIVEL · con otro sí, la sonda de «sin_reasoning_effort» pasa (el mismo punto, que sólo rechaza ese campo)",
       s["pasa"] is True and s["variante"] == var and s["config"]["sha256"] == sha(E / "config_prueba" / cfg(var)[0].name),
       s.get("comprobaciones"))
    corre(C2["3"][1], env=ENV(E, **env))                    # una autorización de E0 del «pleno», buena y sin usar
    niega("NIVEL · E0 con las órdenes del «pleno» → se niega: la sonda pasó con OTRA variante", E, srv, C2["4"][1],
          "ESTA configuración", base / "corridas" / "C2_E0", env)
    (base / "AUTORIZACION_E0.txt").rename(base / "AUTORIZACION_E0_del_pleno_sin_usar.txt")
    rc, o, e = corre(C3["2"][1], env=ENV(E))
    ok("NIVEL · la orden 2 de C3 del «pleno» también se niega (otra configuración) y la de la variante pasa",
       rc != 0 and "otra configuración" in e and corre(Cv3["2"][1], env=ENV(E))[0] == 0, (rc, e[-200:]))
    sal = flujo(E, "NIVEL («%s»)" % var, "C2", Cv2, ["3", "4", "4b", "5", "6", "7", "8"], env=env,
                cola={"4": [respuesta(x) for x in resp("C2", "consenso")]}, srv=srv)
    e8 = json.loads((base / "escalera_C2" / "ESCALERA_C2.json").read_text())
    pet = peticiones(srv)[p0:]
    ok("NIVEL · E0 con la variante: 5 válidas y escalera OK; las 5 peticiones llevan el cuerpo de «sin_reasoning_effort» "
       "(model, messages, max_completion_tokens, temperature y top_p: sin reasoning_effort)",
       ultima_json(sal["5"][1]).get("validas") == [1, 2, 3, 4, 5] and e8["veredicto"] == "OK" and len(pet) == 7
       and cuerpo_ok(pet[0], "pleno") and all(cuerpo_ok(p, var) for p in pet[1:]), (e8["veredicto"], len(pet)))
    lib = libro(E)
    ok("NIVEL · libro: sonda del pleno (1), sonda de la variante (1) y E0 (5), cada fila con su variante y su propio sello",
       [x["llamadas"] for x in lib] == [1, 1, 5] and "· variante pleno ·" in lib[0]["motivo"]
       and all("· variante %s ·" % var in x["motivo"] for x in lib[1:])
       and len({re.search(r"sello ([0-9a-f]{64})", x["motivo"]).group(1) for x in lib}) == 3, [x["motivo"][:150] for x in lib])
    # --- (b) la cadena entera: el punto rechaza los tres, de uno en uno
    E, _ = escenario(W, "NIVEL_CADENA", puerto)
    base = E / "real" / "C2"
    rech3 = {"rechaza_si_lleva": list(MC.CAMPOS_QUITABLES), "content": '{"ok": true}'}
    actual, vistos, p0 = "pleno", [], len(peticiones(srv))
    for _ in range(4):
        C = ordenes_de("C2", E, variante=actual)
        ultima = actual == "minimo"
        flujo(E, "NIVEL_CADENA («%s»)" % actual, "C2", C, ["1", "2"], esperado={"2": 0 if ultima else 1},
              cola={"2": [rech3]}, srv=srv)
        vistos.append(actual)
        if ultima:
            break
        d = ultima_json(corre(C["2F1"][1], env=ENV(E))[1])
        corre(C["2F2"][1], env=ENV(E))
        actual = d.get("variante_siguiente") or "?"
    pet = peticiones(srv)[p0:]
    ok("NIVEL_CADENA · un punto que rechaza los tres campos, de uno en uno: pleno → sin_reasoning_effort → "
       "sin_reasoning_effort_temperature → minimo, que pasa; cuatro sondas, cuatro síes, cuatro filas",
       vistos == ["pleno", "sin_reasoning_effort", "sin_reasoning_effort_temperature", "minimo"]
       and sonda_json(E)["pasa"] is True and sonda_json(E)["variante"] == "minimo" and [x["llamadas"] for x in libro(E)] == [1] * 4
       and len(pet) == 4 and all(cuerpo_ok(p, v) for p, v in zip(pet, vistos))
       and set(pet[-1]["cuerpo"]) == {"model", "messages", "max_completion_tokens"}
       and all((base / ("sonda_fallida_%d" % k)).is_dir() and (base / ("AUTORIZACION_sonda_fallida_%d.txt" % k)).is_file()
               for k in (1, 2, 3)), (vistos, len(pet)))
    # --- (c) un 400 que no nombra el campo → «minimo»; y en «minimo», PARAR
    E, _ = escenario(W, "NIVEL_SIN_NOMBRE", puerto)
    rech_sn = dict(rech3, rechaza_sin_nombrar=True)
    C = ordenes_de("C2", E)
    flujo(E, "NIVEL_SIN_NOMBRE (pleno)", "C2", C, ["1", "2"], esperado={"2": 1}, cola={"2": [rech_sn]}, srv=srv)
    rc, o, e = corre(C["2F1"][1], env=ENV(E))
    d = ultima_json(o)
    ok("NIVEL_SIN_NOMBRE · un HTTP 400 que habla de parámetros sin nombrar ninguno → la 2F1 propone el nivel «minimo» y "
       "avisa de que hay que leer el mensaje", rc == 0 and d.get("variante_siguiente") == "minimo"
       and "habla de otra cosa, PARAR" in o and "request parameters are not supported" in o, (rc, d))
    corre(C["2F2"][1], env=ENV(E))
    Cm = ordenes_de("C2", E, variante="minimo")
    flujo(E, "NIVEL_SIN_NOMBRE (minimo)", "C2", Cm, ["1", "2"], esperado={"2": 1},
          cola={"2": [{"http": 400, "error": "sigue sin valer"}]}, srv=srv)
    rc, o, e = corre(Cm["2F1"][1], env=ENV(E))
    ok("NIVEL_SIN_NOMBRE · y si el «minimo» también da 400 → PARAR (no queda nada que quitar)",
       rc == 1 and ultima_json(o).get("decision") == "PARAR" and "no queda nada que quitar" in o, (rc, o[-300:]))
    # --- (d) el 400 nombra max_completion_tokens → PARAR (otro límite es otra configuración)
    E, _ = escenario(W, "NIVEL_LIMITE", puerto)
    C = ordenes_de("C2", E)
    flujo(E, "NIVEL_LIMITE", "C2", C, ["1", "2"], esperado={"2": 1},
          cola={"2": [{"http": 400, "error_json": {"error": {"message": "max_completion_tokens must be at most 32768",
                                                             "type": "invalid_request_error",
                                                             "param": "max_completion_tokens"}}}]}, srv=srv)
    rc, o, e = corre(C["2F1"][1], env=ENV(E))
    ok("NIVEL_LIMITE · un HTTP 400 que nombra max_completion_tokens → PARAR: el límite de salida no es un nivel, y cómo "
       "se cambiaría (prepara_modelo.py --limite-tokens)", rc == 1 and ultima_json(o).get("decision") == "PARAR"
       and "--limite-tokens" in o and "lo decide Adrián" in o, (rc, o[-300:]))
    rc, o, e = corre(C["2F2"][1], env=ENV(E))
    rc2, o2, e2 = corre(C["2F2"][1], env=ENV(E))
    ok("NIVEL_LIMITE · la 2F2 dos veces: la segunda no encuentra nada que apartar y no hace nada",
       rc == 0 and rc2 != 0 and "no hay ninguna sonda" in e2, (rc, rc2, e2[-200:]))
    # --- una sonda que PASÓ no se aparta
    E, _ = escenario(W, "NIVEL_NO_APARTA", puerto)
    C = ordenes_de("C2", E)
    flujo(E, "NIVEL_NO_APARTA", "C2", C, ["1", "2", "2b"], cola={"2": [SONDA_OK]}, srv=srv)
    rc, o, e = corre(C["2F2"][1], env=ENV(E))
    rc1, o1, e1 = corre(C["2F1"][1], env=ENV(E))
    ok("NIVEL_NO_APARTA · con la sonda pasada, la 2F1 dice PASO y la 2F2 se niega a apartarla",
       rc != 0 and "PASÓ" in e and (E / "real" / "C2" / "sonda" / "sonda.json").is_file() and rc1 == 0
       and ultima_json(o1).get("decision") == "PASO", (rc, e[-200:], o1[-200:]))


def formas(W, puerto, srv):
    """La forma de la respuesta que cada modelo dio el 28-nov, y el razonamiento en un campo aparte."""
    disp = json.loads(MC.SONDAS_DISPONIBILIDAD.read_text())
    texto = [x["texto"] for x in disp["resultados"] if x["modelo"] == MODELO_ID]
    E, _ = escenario(W, "FORMA_DEL_28_NOV", puerto)
    C2 = ordenes_de("C2", E)
    flujo(E, "FORMA_DEL_28_NOV", "C2", C2, ["1", "2"], cola={"2": [respuesta(texto[0] if texto else '{"ok": true}')]}, srv=srv)
    s = sonda_json(E)
    cercado = bool(texto) and texto[0].strip().startswith("```")
    ok("FORMA · con el MISMO texto que %s devolvió en la sonda de disponibilidad de las 19:33 (%s), la sonda del arnés pasa: "
       "el parser congelado lo lee por «%s»" % (MODELO_ID, "el JSON dentro de un bloque cercado" if cercado else "el JSON solo",
                                                "bloque_cercado_unico" if cercado else "contenido_entero"),
       len(texto) == 1 and s["pasa"] is True and s["parseo"]["via"] == ("bloque_cercado_unico" if cercado else "contenido_entero"),
       (texto, s.get("parseo")))
    E, _ = escenario(W, "FORMA_RAZONAMIENTO_APARTE", puerto)
    C2 = ordenes_de("C2", E)
    sal = flujo(E, "FORMA_RAZONAMIENTO_APARTE", "C2", C2, ["1", "2", "2b"],
                cola={"2": [respuesta('{"ok": true}', rt=38, reasoning_content="primero pienso, luego contesto")]}, srv=srv)
    s = sonda_json(E)
    t = json.loads(sal["2b"][1])
    ok("FORMA · si el punto devuelve el razonamiento en un campo aparte (reasoning_content): la sonda pasa, lo separa "
       "(«campo_aparte») y lo guarda en razonamiento/; el lector sólo ve la respuesta; la 2b cuenta sus tokens (38)",
       s["pasa"] is True and s["separacion"]["forma"] == "campo_aparte" and len(s["separacion"]["razonamiento"]) == 1
       and (E / "real" / "C2" / "sonda" / "llamada_1.txt").read_text() == '{"ok": true}'
       and (E / "real" / "C2" / "sonda" / "razonamiento").is_dir() and t["llamadas"][0]["tokens"]["razonamiento"] == 38
       and "pienso" not in sal["2b"][1] and "pienso" not in sal["2"][1], (s.get("separacion"), t["llamadas"][0]["tokens"]))


def palabras_sin_shell(W, puerto, srv):
    """Las palabras de Adrián (órdenes 1, 3, 9, 8T1 y 13T1) no pasan por el shell."""
    E, _ = escenario(W, "PALABRAS", puerto)
    C2 = ordenes_de("C2", E)
    env = ENV(E)
    base = E / "real" / "C2"
    Z = E / "centinelas"
    Z.mkdir()
    a, b = Z / "se_ejecuto_dolar_parentesis", Z / "se_ejecuto_acento_grave"
    raras = (PALABRAS_SECO + ' · sí, $HOME ${HOME:-x} $(touch %s) `touch %s` "dobles" \'simples\' \\n \\ ! ; echo '
             'INYECTADO; %% «comillas» $$ fin' % (a, b))
    for shell, n, paso in (("/bin/bash", "1", "sonda"), ("/bin/zsh", "3", "E0")):
        cmd = C2[n][1].replace(PALABRAS_SECO, raras)
        rc, o, e = corre(cmd, env=env, shell=shell)
        f = base / ("AUTORIZACION_%s.txt" % paso)
        si = [x for x in f.read_text().splitlines() if x.startswith("Sí de Adrián:")] if f.exists() else []
        ok("PALABRAS · orden %s con %s: $, ${…}, $(…), acento grave, comillas, barras, «!», «;» y «$$» llegan TAL CUAL a la "
           "línea del sí" % (n, shell), rc == 0 and si == ["Sí de Adrián: «%s»" % raras], (rc, e[-300:], si))
        ok("PALABRAS · orden %s con %s: no se ejecuta nada (ni $(touch …) ni `touch …`; nada sale «INYECTADO»)" % (n, shell),
           not a.exists() and not b.exists() and "INYECTADO" not in o + e, (o[-200:], e[-200:]))
        ok("PALABRAS · orden %s: comprueba_autorizacion la acepta en el ensayo y la rechaza en real (lleva la marca del "
           "ensayo)" % n, CA.comprueba(f, AL, MODELO_ID, "C2", paso, cfg()[1], ensayo=True)[0]
           and not CA.comprueba(f, AL, MODELO_ID, "C2", paso, cfg()[1])[0],
           CA.comprueba(f, AL, MODELO_ID, "C2", paso, cfg()[1], ensayo=True))
    i1, i2 = CA.sello(base / "AUTORIZACION_sonda.txt")[1], CA.sello(base / "AUTORIZACION_E0.txt")[1]
    ok("PALABRAS · dos autorizaciones escritas seguidas no llevan el mismo instante (el sello es el instante: "
       "escribe_autorizacion espera al segundo siguiente)", i1 and i2 and i1 != i2, (i1, i2))
    c = Z / "se_ejecuto_con_la_forma_de_antes"
    rc, o, e = corre("printf 'Sí de Adrián: «%%s»\\n' \"sí $(touch %s)\" > %s" % (c, Z / "forma_de_antes.txt"))
    ok("PALABRAS · la forma de antes de todo esto (printf con las palabras entre comillas dobles) SÍ ejecutaba un $(…)",
       c.exists(), (rc, e[-200:]))
    fp = Z / "palabras.txt"
    fp.write_text(raras + "\n")
    rc, o, e = corre("%s %s --alias %s --variante pleno --cond C2 --paso E1 --salida %s --palabras-de %s" % (
        EO.PY_LANZA, EO.ESCRIBE_AUT, AL, base / "AUTORIZACION_E1.txt", fp), env=env)
    si = [x for x in (base / "AUTORIZACION_E1.txt").read_text().splitlines() if x.startswith("Sí de Adrián:")]
    ok("PALABRAS · --palabras-de FICHERO (escrito sin shell): las mismas palabras, tal cual", rc == 0
       and si == ["Sí de Adrián: «%s»" % raras], (rc, e[-200:], si))
    cmd = C2["8T1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " primera línea\n\n   segunda\tlínea  \nClave: %s"
                               % MC.clave(AL, "C2", "E1"))
    rc, o, e = corre(cmd, env=env)
    f = base / "AUTORIZACION_E0_rep1.txt"
    lineas = f.read_text().splitlines()
    ok("PALABRAS · un sí de varias líneas queda en UNA, unido con « / » (un tabulador pasa a un espacio), y una «Clave:» "
       "dentro del sí no cuenta como línea",
       rc == 0 and [x for x in lineas if x.startswith("Sí de Adrián:")] == [
           "Sí de Adrián: «%s primera línea / segunda línea / Clave: %s»" % (PALABRAS_SECO, MC.clave(AL, "C2", "E1"))]
       and [x for x in lineas if x.startswith("Clave:")] == ["Clave: " + MC.clave(AL, "C2", "E0·rep1")] and "unidas" in o
       and CA.comprueba(f, AL, MODELO_ID, "C2", "E0·rep1", cfg()[1], ensayo=True)[0]
       and not CA.comprueba(f, AL, MODELO_ID, "C2", "E1", cfg()[1], ensayo=True)[0], (rc, lineas[:3], o[-200:]))
    h0 = sha(base / "AUTORIZACION_sonda.txt")
    rc, o, e = corre(C2["1"][1], env=env)
    ok("PALABRAS · repetir la orden 1 NO pisa la autorización: sale ≠ 0 («ya existe») y el fichero queda igual",
       rc != 0 and "ya existe" in e and sha(base / "AUTORIZACION_sonda.txt") == h0, (rc, e[-200:]))
    crudas, _ = EO.ordenes(AL, "pleno", "C2", D, base=E / "real_sin_rellenar" / "C2", logs=E / "logs")
    crudas = {n: cmd for n, _, cmd, _ in crudas}
    corre(crudas["1"], env=env)
    n_p, n_l = len(peticiones(srv)), len(libro(E))
    rc, o, e = corre(crudas["2"], env=env)
    ok("PALABRAS · la orden 1 tal cual (PALABRAS_DE_ADRIAN sin cambiar) y luego la 2 → rc 3 sin reservar ni llamar",
       rc == 3 and len(peticiones(srv)) == n_p and len(libro(E)) == n_l, (rc, e[-300:]))


def reuso_y_cerrojo(W, puerto, srv):
    """Una autorización = una orden que llama. Y una sola orden de un lanzador de mantle a la vez."""
    E, _ = escenario(W, "REUSO", puerto)
    C2 = ordenes_de("C2", E)
    env = ENV(E)
    base = E / "real" / "C2"
    aut = base / "AUTORIZACION_sonda.txt"
    flujo(E, "REUSO", "C2", C2, ["1", "2"], cola={"2": [SONDA_OK]}, srv=srv)
    h = sha(aut)
    lib = libro(E)
    ok("REUSO · la sonda apunta en gasto.jsonl el sha256 ENTERO de su autorización", len(lib) == 1 and h in lib[0]["motivo"],
       lib)
    (base / "sonda").rename(base / "sonda_apartada_a_mano_1")
    niega("REUSO · repetir la sonda (carpeta renombrada) con la MISMA autorización → «YA USADA»", E, srv, C2["2"][1],
          "YA USADA", base / "sonda")
    copia = base / "AUTORIZACION_sonda_copia.txt"
    shutil.copy(aut, copia)
    niega("REUSO · la misma autorización copiada a otro fichero (mismo sha256) → «YA USADA»", E, srv,
          C2["2"][1].replace(str(aut), str(copia)), "YA USADA", base / "sonda")
    g = E / "con_bedrock_copia" / "gasto.jsonl"
    for k, (n_car, nombre) in enumerate(((12, "12 caracteres del sha256 y «…», como las filas de corre_terra de antes de las 17:30"),
                                         (16, "16 caracteres y «…», como la fila de las sondas de disponibilidad de las 19:33"))):
        aut.rename(base / ("AUTORIZACION_sonda_gastada_%d.txt" % k))
        corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · otra %d" % k), env=env)
        h2 = sha(aut)
        with open(g, "a", encoding="utf-8") as f:
            f.write(json.dumps({"cuando": hora(), "llamadas": 1, "reserva_usd": 0.0,
                                "motivo": "fila del ensayo con la forma de antes · autorización sha256 %s… · %s"
                                          % (h2[:n_car], hora())}, ensure_ascii=False) + "\n")
        niega("REUSO · una fila con %s también cuenta → «YA USADA»" % nombre, E, srv, C2["2"][1], "YA USADA: su sha256",
              base / "sonda")
    aut.rename(base / "AUTORIZACION_sonda_gastada_2.txt")
    corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · tercera"), env=env)
    # una fila con el sello de la FORMA DE TERRA (Hora + Clave, calculado con el comprueba_autorizacion.py de c2c3_terra)
    spec = importlib.util.spec_from_file_location("ca_terra", str(TERRA / "guiones" / "comprueba_autorizacion.py"))
    CAT = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(CAT)
    linea_hora = [x for x in aut.read_text().splitlines() if x.startswith("Hora:")][0]
    ft = E / "autorizacion_con_forma_de_terra.txt"
    ft.write_text("Sí de Adrián: «%s»\n%s\nClave: terra·C3·E1\nPaso: …\n" % (PALABRAS_SECO, linea_hora))
    huella_t, sello_t = CAT.huellas(ft)
    antes_t = g.read_bytes()
    with open(g, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cuando": hora(), "llamadas": 5, "reserva_usd": 0.0,
                            "motivo": "Terra · C3 · E1 · 5 llamada(s) · autorización sha256 %s · huella %s · sello %s · %s (fila "
                                      "del ensayo con la forma de corre_terra)" % (sha(ft), huella_t, sello_t, hora())},
                           ensure_ascii=False) + "\n")
    niega("REUSO · una autorización de Terra gastada por corre_terra.py (su fila lleva el sello de entonces: Hora + Clave) "
          "no vuelve a valer reescrita con la forma de aquí con el mismo instante → «YA USADA»", E, srv, C2["2"][1],
          "sello que corre_terra.py apuntaba", base / "sonda")
    ok("REUSO · … y ese sello de Terra lo calculó el guion de c2c3_terra, no el de aquí: mantle_comun.sellos_forma_terra lo "
       "reproduce", sello_t in MC.sellos_forma_terra(CA.sello(aut)[1], CA.analiza(aut.read_bytes())["zona"]) and len(sello_t) == 64)
    g.write_bytes(antes_t)
    bueno = g.read_bytes()
    g.write_bytes(bueno + b'{"motivo": "\xff\xfe no es UTF-8"}\n')
    n_p = len(peticiones(srv))
    rc, o, e = corre(C2["2"][1], env=env)
    ilegible = g.read_bytes()
    g.write_bytes(bueno)
    ok("REUSO · gasto.jsonl ilegible → rc 3 sin reservar (el libro no cambia), sin llamar y sin carpeta: sin libro no se "
       "sabe si ya se usó", rc == 3 and "no se lee" in e and ilegible == bueno + b'{"motivo": "\xff\xfe no es UTF-8"}\n'
       and len(peticiones(srv)) == n_p and not (base / "sonda").exists(), (rc, e[-250:]))
    with open(E / MC.CERROJO, "a") as fc:
        fcntl.flock(fc, fcntl.LOCK_EX | fcntl.LOCK_NB)
        niega("CERROJO · con otra orden de un lanzador de mantle en marcha (cerrojo tomado) → no se lanza", E, srv, C2["2"][1],
              "otra orden de un lanzador de mantle en marcha", base / "sonda")
        fcntl.flock(fc, fcntl.LOCK_UN)
    s = flujo(E, "CERROJO", "C2", C2, ["2"], cola={"2": [SONDA_OK]}, srv=srv)
    ok("CERROJO · suelto el cerrojo, la misma orden (con su autorización sin usar) pasa y apunta su sha256",
       s["2"][0] == 0 and sha(aut) in libro(E)[-1]["motivo"], s["2"][2][-200:])


# ---------------------------------------------------------------- el sello de un solo uso
def destinos():
    """Para qué puede valer una autorización: {línea de clave: (alias, id, cond, paso, [sha de sus variantes])}, con
    todos los alias preparados en c2c3_mantle."""
    out = {}
    for d in sorted(MC.MANTLE.iterdir()):
        if (d / "config" / "VARIANTES.json").is_file():
            v = MC.lee_variantes(d)
            for c in MC.CONDS:
                for p in MC.PASOS:
                    out["Clave: " + MC.clave(v["alias"], c, p)] = (v["alias"], v["modelo"], c, p,
                                                                   [x["sha256"] for x in v["variantes"].values()])
    return out


def exhaustiva(datos, filas, ahora, dest):
    """TODAS las copias a un byte de `datos`: cada byte sustituido por los otros 255, cada byte borrado y cada uno de los
    256 bytes insertado en cada hueco. Una copia se da por ACEPTADA si tiene forma de autorización, vale para algún
    alias, condición, paso y variante (a la hora `ahora`) y el libro `filas` no la da por usada."""
    an0 = CA.analiza(datos)
    cuenta = {"copias": 0, "sin_forma_de_autorizacion": 0, "no_valen_para_ningun_paso": 0, "ya_usadas": 0, "aceptadas": 0}
    aceptadas = []

    def prueba(m, tipo, pos):
        cuenta["copias"] += 1
        an = CA.analiza(m)
        if an["motivo"]:
            cuenta["sin_forma_de_autorizacion"] += 1
            return
        x = dest.get(an["clave"])
        if not x or not any(CA.juzga(an, x[0], x[1], x[2], x[3], h, ensayo=True, ahora=ahora)[0] for h in x[4]):
            cuenta["no_valen_para_ningun_paso"] += 1
            return
        if CM.uso(m, filas, an)[0]:
            cuenta["ya_usadas"] += 1
        else:
            cuenta["aceptadas"] += 1
            aceptadas.append((tipo, pos, an["instante"]))
    n = len(datos)
    for i in range(n):
        for b in range(256):
            if b != datos[i]:
                prueba(datos[:i] + bytes([b]) + datos[i + 1:], "sustituye", i)
        prueba(datos[:i] + datos[i + 1:], "borra", i)
    for i in range(n + 1):
        for b in range(256):
            prueba(datos[:i] + bytes([b]) + datos[i:], "inserta", i)
    ini = datos.index(b"\nHora: ") + len(b"\nHora: ")
    solo_instante = all(t == "sustituye" and ini <= p < ini + 19 and inst != an0["instante"] for t, p, inst in aceptadas)
    return cuenta, aceptadas, solo_instante


def trasplanta(txt, cond="C2", paso="sonda", variante="pleno"):
    """Una autorización cualquiera (p. ej. una de Terra) reescrita con la forma de aquí, conservando su sí y su hora."""
    si = [x for x in txt.splitlines() if x.startswith("Sí de Adrián:")][0]
    ho = [x for x in txt.splitlines() if x.startswith("Hora:")][0]
    return ("%s\n%s\nClave: %s\nPaso: …\nModelo: %s (%s) · config sha256 %s\nTope: …\n"
            % (si, ho, MC.clave(AL, cond, paso), V["nombre"], MODELO_ID, cfg(variante)[1])).encode("utf-8")


def sello_un_solo_uso(W, puerto, srv):
    E, _ = escenario(W, "SELLO", puerto)
    C2, C3 = ordenes_de("C2", E), ordenes_de("C3", E)
    env = ENV(E)
    base = E / "real" / "C2"
    aut = base / "AUTORIZACION_sonda.txt"
    flujo(E, "SELLO", "C2", C2, ["1", "2"], cola={"2": [SONDA_OK]}, srv=srv)
    datos = aut.read_bytes()
    an0 = CA.analiza(datos)
    se, inst = an0["sello"], an0["instante"]
    lib = libro(E)
    ok("SELLO · el sello de la autorización es el sha256 de su instante «AAAA-MM-DD HH:MM:SS» (19 caracteres ASCII, sin la "
       "zona) y de nada más, y la sonda lo apunta en el motivo con el sha256 del fichero y el instante",
       an0["motivo"] is None and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", inst)
       and se == __import__("hashlib").sha256(inst.encode("ascii")).hexdigest() == MC.sello_de_instante(inst)
       and len(lib) == 1 and ("autorización sha256 %s · sello %s · instante %s ·" % (sha(aut), se, inst)) in lib[0]["motivo"],
       lib)
    (base / "sonda").rename(base / "sonda_apartada_a_mano_1")
    txt = datos.decode("utf-8")
    si = [x for x in txt.splitlines() if x.startswith("Sí de Adrián:")][0]
    zona = an0["zona"]
    L = "%s %s" % (EO.PY_LANZA, LANZA)
    casos = (
        ("un byte cambiado en la línea «Tope:» (20 → 21)", txt.replace("Tope: 20 $", "Tope: 21 $"), C2["2"][1], "YA USADA: su sello"),
        ("un byte cambiado en la línea «Paso:»", txt.replace("Paso: sonda de C2", "Paso: sonda de C3"), C2["2"][1], "YA USADA: su sello"),
        ("una línea en blanco de más al final", txt + "\n", C2["2"][1], "YA USADA: su sello"),
        ("un espacio de más dentro de las palabras del sí", txt.replace("PRUEBA EN SECO", "PRUEBA  EN SECO"), C2["2"][1],
         "YA USADA: su sello"),
        ("una letra cambiada en las palabras del sí", txt.replace(si, si.replace("no es un sí", "no es un si")), C2["2"][1],
         "YA USADA: su sello"),
        ("otras palabras, con el mismo instante", txt.replace(si, "Sí de Adrián: «%s · otras palabras»" % PALABRAS_SECO),
         C2["2"][1], "YA USADA: su sello"),
        ("la CLAVE editada a otro paso (sonda → E0), lanzada como E0 de C2",
         txt.replace(MC.clave(AL, "C2", "sonda"), MC.clave(AL, "C2", "E0")),
         "%s llama C2 %s %s %s %s AUT" % ((L, MC.PREPS["C2"][0], base / "corridas" / "C2_E0") + cfg()), "YA USADA: su sello"),
        ("la CLAVE editada a otra condición y otro paso (C3 · E0), lanzada como E0 de C3",
         txt.replace(MC.clave(AL, "C2", "sonda"), MC.clave(AL, "C3", "E0")),
         "%s llama C3 %s %s %s %s AUT" % ((L, MC.PREPS["C3"][0], E / "real" / "C3" / "corridas" / "C3_E0") + cfg()),
         "YA USADA: su sello"),
        ("la línea «Modelo:» editada a OTRA variante (el sha de «minimo»), lanzada como sonda de «minimo»",
         txt.replace(cfg()[1], cfg("minimo")[1]), ordenes_de("C2", E, variante="minimo")["2"][1], "YA USADA: su sello"),
        ("la ZONA editada a mano (%s → UTC): ya no es la hora de esta máquina" % zona, txt.replace(" %s\nClave:" % zona, " UTC\nClave:"),
         C2["2"][1], "HORA IMPOSIBLE"),
        ("la ZONA editada a la otra de esta máquina (%s → %s), que a esa hora no rige" % (zona, "CEST" if zona == "CET" else "CET"),
         txt.replace(" %s\nClave:" % zona, " %s\nClave:" % ("CEST" if zona == "CET" else "CET")), C2["2"][1], "HORA IMPOSIBLE"),
        ("el mismo momento escrito en otra zona (una hora más, EET)",
         txt.replace("Hora: %s %s" % (inst, zona), "Hora: %s EET" % time.strftime("%Y-%m-%d %H:%M:%S",
                                                                                  time.localtime(an0["epoca"] + 3600))),
         C2["2"][1], "HORA IMPOSIBLE"),
        ("la hora sin zona", txt.replace(" %s\nClave:" % zona, "\nClave:"), C2["2"][1], "no tiene la forma"),
        ("un espacio de más tras la zona", txt.replace(" %s\nClave:" % zona, " %s \nClave:" % zona), C2["2"][1], "no tiene la forma"),
        ("dos espacios entre la fecha y la hora", txt.replace(inst, inst.replace(" ", "  ")), C2["2"][1], "no tiene la forma"),
        ("los dígitos del año en ancho completo (２０２６: no son ASCII)", txt.replace("Hora: " + inst[:4], "Hora: ２０２６"),
         C2["2"][1], "no tiene la forma"),
        ("un dígito arábigo-índico en los segundos", txt.replace(inst, inst[:-1] + "٣"), C2["2"][1], "no tiene la forma"),
        ("finales de línea CRLF", txt.replace("\n", "\r\n"), C2["2"][1], "caracteres de control"),
        ("un tabulador tras la hora", txt.replace(" %s\nClave:" % zona, " %s\t\nClave:" % zona), C2["2"][1], "caracteres de control"),
        ("una marca de orden de bytes al principio", "﻿" + txt, C2["2"][1], "exactamente una línea «Sí de Adrián"),
        ("un salto de línea Unicode (U+2028) dentro del sí", txt.replace("PRUEBA EN", "PRUEBA EN"), C2["2"][1],
         "caracteres de control"))
    for i, (nombre, nuevo, cmd, palabra) in enumerate(casos):
        copia = base / ("AUTORIZACION_copia_%d.txt" % i)
        copia.write_bytes(nuevo.encode("utf-8"))
        cmd = cmd.replace(str(aut), str(copia)).replace(" AUT", " " + str(copia))
        niega("SELLO · copia de la autorización ya gastada con %s → «%s»" % (nombre, palabra), E, srv, cmd, palabra, base / "sonda")
        if palabra.startswith("YA USADA"):
            an = CA.analiza(nuevo.encode("utf-8"))
            ok("SELLO · … esa copia tiene OTRO sha256, tiene forma de autorización y conserva el instante: el mismo sello",
               sha(copia) != sha(aut) and an["motivo"] is None and an["sello"] == se and nuevo != txt, an.get("motivo"))
    ok("SELLO · la zona no entra en el sello: con «%s» o con cualquier otra, el instante %s da el mismo" % (zona, inst),
       MC.sello_de_instante(inst) == se and zona not in inst)
    # horas imposibles: rc 3 y ninguna traza, por el lanzador y por comprueba_autorizacion.py
    for i, mala in enumerate(("2026-13-45 25:61:61", "2026-02-30 10:00:00", "0000-00-00 00:00:00", "9999-99-99 99:99:99",
                              "2026-11-28 24:00:00", "2026-11-31 12:00:00", "0001-01-01 00:00:00", "2026-03-29 02:30:00")):
        copia = base / ("AUTORIZACION_hora_imposible_%d.txt" % i)
        copia.write_bytes(txt.replace(inst, mala).encode("utf-8"))
        rc, o, e = niega("SELLO · hora imposible «%s» por el lanzador → «HORA IMPOSIBLE», sin traza" % mala, E, srv,
                         C2["2"][1].replace(str(aut), str(copia)), "HORA IMPOSIBLE", base / "sonda")
        r = subprocess.run([PY, "-B", str(AQUI / "comprueba_autorizacion.py"), "--fichero", str(copia), "--alias", AL,
                            "--cond", "C2", "--paso", "sonda", "--sha-config", cfg()[1], "--ensayo"],
                           capture_output=True, text=True, env=entorno())
        ok("SELLO · hora imposible «%s» por comprueba_autorizacion.py → rc 3, «HORA IMPOSIBLE», sin traza" % mala,
           r.returncode == 3 and "HORA IMPOSIBLE" in r.stderr and "Traceback" not in r.stderr, (r.returncode, r.stderr[-200:]))
    r = subprocess.run([PY, "-B", str(AQUI / "comprueba_autorizacion.py"), "--fichero", str(aut), "--alias", AL, "--cond", "C2",
                        "--paso", "sonda", "--sha-config", cfg()[1], "--ensayo"], capture_output=True, text=True, env=entorno())
    ok("SELLO · comprueba_autorizacion.py con la autorización buena: rc 0 (la forma vale; que esté gastada lo mira el lanzador)",
       r.returncode == 0 and "válida" in r.stdout, (r.returncode, r.stderr[-200:]))
    # el límite declarado: con OTRO instante es, para el guion, otra autorización
    ahora = an0["epoca"] + 60
    otro = txt.replace(inst, inst[:-1] + ("0" if inst[-1] != "0" else "1")).encode("utf-8")
    filas = MC.filas_libro(E / "con_bedrock_copia")
    ok("SELLO · LÍMITE DECLARADO, medido: la misma autorización con un dígito del instante cambiado tiene otro sello y, "
       "para el guion, es otra autorización (quién dijo el sí, y cuándo, lo sostiene quien la escribe)",
       CA.comprueba_datos(otro, AL, MODELO_ID, "C2", "sonda", cfg()[1], ensayo=True, ahora=ahora)[0]
       and CM.uso(otro, filas)[0] is None and CM.uso(datos, filas)[0] is not None)
    # --- la prueba exhaustiva de un byte, sobre la autorización gastada del ensayo
    dest = destinos()
    t0 = time.time()
    cuenta, acep, solo = exhaustiva(datos, filas, ahora, dest)
    EXTRA["exhaustiva_autorizacion_del_ensayo"] = dict(cuenta, bytes=len(datos), segundos=round(time.time() - t0, 1),
                                                       alias_que_se_miran=sorted({x[0] for x in dest.values()}),
                                                       posiciones_aceptadas_en_el_instante=sorted({p for _, p, _ in acep}),
                                                       instantes_aceptados=len({i for _, _, i in acep}))
    ok("SELLO · PRUEBA EXHAUSTIVA DE UN BYTE sobre la autorización gastada (%d bytes → %d copias: cada byte sustituido por "
       "los otros 255, borrado, y los 256 insertados en cada hueco; se mira si valen para ALGÚN alias, condición, paso y "
       "variante): %d sin forma de autorización, %d no valen para ningún paso, %d «YA USADA». NINGUNA copia que conserve "
       "el instante vuelve a valer" % (len(datos), cuenta["copias"], cuenta["sin_forma_de_autorizacion"],
                                       cuenta["no_valen_para_ningun_paso"], cuenta["ya_usadas"]),
       cuenta["copias"] == len(datos) * 256 + (len(datos) + 1) * 256 and cuenta["ya_usadas"] > 1000 and solo, (cuenta, acep[:5]))
    ok("SELLO · … las %d que el guion aceptaría son, todas, sustituciones de un dígito DENTRO de los 19 caracteres del "
       "instante que dan OTRO instante válido y reciente (%d instantes distintos): el límite declarado y nada más"
       % (cuenta["aceptadas"], len({i for _, _, i in acep})),
       solo and cuenta["aceptadas"] == len(acep) and all(i != inst for _, _, i in acep), acep[:5])
    # --- un sí NUEVO de verdad pasa
    aut.rename(base / "AUTORIZACION_sonda_gastada.txt")
    corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · otra vez"), env=env)
    s2 = flujo(E, "SELLO", "C2", C2, ["2"], cola={"2": [SONDA_OK]}, srv=srv)
    ok("SELLO · un sí NUEVO (otro instante) pasa, y su fila lleva su propio sello",
       s2["2"][0] == 0 and len(libro(E)) == 2 and CA.sello(aut)[0] in libro(E)[1]["motivo"] and CA.sello(aut)[0] != se,
       s2["2"][2][-200:])
    # --- (c) las autorizaciones que el libro real tenía gastadas el 28-nov, antes de este sello
    real = CB_REAL / "gasto.jsonl"
    filas_real = MC.filas_libro(CB_REAL)                         # el libro real: sólo se LEE
    Z = W / "sello_libro_real"
    Z.mkdir()
    shutil.copy(real, Z / "gasto.jsonl")
    h0 = sha(Z / "gasto.jsonl")
    ok("GASTADAS · mantle_comun.GASTADAS_LIBRO_REAL: tres autorizaciones (1 + 1 + 3 = 5 llamadas), cada una con el instante "
       "de su línea «Hora:» y el sha256 de su fichero, medidos ahora",
       len(MC.GASTADAS_LIBRO_REAL) == 3 and sum(g["llamadas"] for g in MC.GASTADAS_LIBRO_REAL) == 5
       and all(sha(g["fichero"]) == g["sha256"]
               and ("Hora: %s " % g["instante"]) in g["fichero"].read_text(encoding="utf-8") for g in MC.GASTADAS_LIBRO_REAL))
    ok("GASTADAS · cada una está en SU fila del libro real (por su sha256 entero o por su principio seguido de «…»)",
       all(len(filas_real) >= g["fila"] and (g["sha256"] in filas_real[g["fila"] - 1]
                                             or any(g["sha256"].startswith(m.group(1)) for m in
                                                    re.finditer(r"sha256 ([0-9a-f]{12,63})…", filas_real[g["fila"] - 1])))
           for g in MC.GASTADAS_LIBRO_REAL), len(filas_real))
    conocidas = [x for x in filas_real if any(g["sha256"][:12] in x for g in MC.GASTADAS_LIBRO_REAL)
                 or re.search(r"· sello [0-9a-f]{64} · instante ", x)]
    ok("GASTADAS · TODAS las filas del libro real de hoy (%d) son de una de esas tres o llevan ya el sello nuevo: ninguna "
       "autorización gastada queda sin reconocer" % len(filas_real), len(conocidas) == len(filas_real), len(filas_real))
    ok("GASTADAS · el «sello» que corre_terra apuntó en la fila 2 (Hora + Clave de Terra) se reproduce desde el instante de "
       "las 19:08:03: una autorización de Terra gastada no vuelve a valer reescrita con la forma de aquí",
       SELLO_VIEJO_1908 in MC.sellos_forma_terra("2026-11-28 19:08:03", "CET") and len(filas_real) >= 2
       and SELLO_VIEJO_1908 in filas_real[1])
    total = {"copias": 0, "ya_usadas": 0, "aceptadas": 0, "sin_forma_de_autorizacion": 0, "no_valen_para_ningun_paso": 0}
    for g in MC.GASTADAS_LIBRO_REAL:
        t0 = g["fichero"].read_text(encoding="utf-8")
        d0 = g["fichero"].read_bytes()
        e0 = CA._epoca(*[int(x) for x in re.split(r"[- :]", g["instante"])], "CET")
        m_real, _, _, _ = CM.uso(d0, [])
        ok("GASTADAS · la de las %s (%s), tal cual: por su forma no vale aquí (es de Terra o de las sondas) y, además, su "
           "instante está entre los gastados, con el libro vacío o con el real" % (g["instante"][11:], g["que"]),
           not any(CA.comprueba_datos(d0, x[0], x[1], x[2], x[3], h, ahora=e0 + 60)[0] for x in dest.values() for h in x[4])
           and m_real is not None and ("YA USADA" in m_real or "no tiene forma" in m_real), m_real)
        for cond, paso, variante in (("C2", "sonda", "pleno"), ("C2", "E0", "pleno"), ("C3", "E0", "minimo"),
                                     ("C2", "E1·rep1", "sin_top_p")):
            t = trasplanta(t0, cond, paso, variante)
            vale = CA.comprueba_datos(t, AL, MODELO_ID, cond, paso, cfg(variante)[1], ahora=e0 + 60)[0]
            ok("GASTADAS · la de las %s puesta a mano con la forma de aquí (%s · %s · %s), con su sí y su hora: por la forma "
               "VALDRÍA dentro de sus 2 h, y se rechaza «YA USADA» por su instante, con el libro vacío y con una copia "
               "del real" % (g["instante"][11:], cond, paso, variante),
               vale and "YA USADA: su instante" in str(CM.uso(t, [])[0])
               and "YA USADA" in str(CM.uso(t, MC.filas_libro(Z))[0]), (vale, CM.uso(t, [])[0]))
        t = trasplanta(t0)
        cuenta, acep, solo = exhaustiva(t, MC.filas_libro(Z), e0 + 60, dest)
        for k in total:
            total[k] += cuenta[k]
        ok("GASTADAS · PRUEBA EXHAUSTIVA DE UN BYTE sobre la de las %s puesta con la forma de aquí (%d copias): %d «YA "
           "USADA»; las %d que pasarían cambian, todas, un dígito del instante" % (g["instante"][11:], cuenta["copias"],
                                                                                   cuenta["ya_usadas"], cuenta["aceptadas"]),
           solo and cuenta["ya_usadas"] > 1000, (cuenta, acep[:3]))
    EXTRA["exhaustiva_gastadas_del_libro_real"] = total
    nueva = ("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: …\nModelo: %s (%s) · config sha256 %s\n"
             % (PALABRAS_SECO, hora(), MC.clave(AL, "C2", "sonda"), V["nombre"], MODELO_ID, cfg()[1])).encode("utf-8")
    ok("GASTADAS · una autorización NUEVA (la hora de ahora) no está usada con el libro de hoy: las filas de antes no "
       "bloquean la sonda siguiente; y la copia del libro no ha cambiado",
       CM.uso(nueva, MC.filas_libro(Z))[0] is None and CM.uso(nueva, filas_real)[0] is None and sha(Z / "gasto.jsonl") == h0)


def precio(W, puerto, srv):
    """El precio pesimista frente a su fuente, en la 2c y dentro del lanzador."""
    E, _ = escenario(W, "PRECIO", puerto)
    planta_sonda(E)
    C2 = ordenes_de("C2", E)
    env = ENV(E)
    rc, o, e = corre(C2["2c"][1], env=env)
    ok("PRECIO · 2c: tope.json (2,5 / 15,0 $/M) contra la fuente (Exp. 1, Terra: 2,0 / 12,0, short_272k): pasa con +25 %, "
       "da 1,0430 $ por llamada y dice que el precio de este modelo no está comprobado", rc == 0 and "+25.0 %" in o
       and "no está comprobado" in o and "short_272k" in o and "690ad4911396" in o and "1.0430 $ por llamada" in o, (rc, o[-400:]))
    tf = E / "con_bedrock_copia" / "tope.json"
    t0 = tf.read_text()
    corre(C2["3"][1], env=env)                                    # una autorización de E0 buena, sin usar
    for nombre, campo, valor, palabra in (
            ("entrada a 1,9 $/M (< 2,0 de la fuente)", "usd_por_millon_entrada", 1.9, "ENTRADA"),
            ("salida a 11,0 $/M (< 12,0 de la fuente)", "usd_por_millon_salida", 11.0, "SALIDA"),
            ("salida reservada de 60 000 tokens (< 65 536 de la configuración)", "tokens_salida_max_por_llamada", 60000,
             "65536"),
            ("entrada reservada de 250 000 tokens (no cabe en el tramo short_272k)", "tokens_entrada_max_por_llamada",
             250000, "no cabe en el tramo")):
        t = json.loads(t0)
        t["precios_pesimistas"][campo] = valor
        tf.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n")
        rc, o, e = corre(C2["2c"][1], env=env)
        ok("PRECIO · %s → la 2c sale 1: PARAR" % nombre, rc == 1 and "NO PASA" in o and palabra in o, (rc, o[-300:]))
        niega("PRECIO · %s → el lanzador (E0)" % nombre, E, srv, C2["4"][1], "precio",
              E / "real" / "C2" / "corridas" / "C2_E0")
    tf.write_text(t0)
    f = json.loads(CP.FUENTE.read_text())
    for nombre, cambio, palabra in (("con precios más bajos (1,0 / 1,0) y otro sha256", {"price_per_1m_input_usd": 1.0,
                                                                                         "price_per_1m_output_usd": 1.0},
                                     "anclada"),
                                    ("de otro tramo (long_1m)", {"price_context_tier": "long_1m"}, "no de short_272k")):
        falsa = E / ("fuente_falsa_%d.json" % len(list(E.glob("fuente_falsa_*"))))
        falsa.write_text(json.dumps(dict(f, **cambio)))
        rc, o, e = corre("%s -B %s --config %s --fuente %s" % (PY, AQUI / "compara_precio.py", cfg()[0], falsa), env=env)
        ok("PRECIO · una fuente %s → sale 1: sólo vale la fuente anclada" % nombre, rc == 1 and palabra in o, (rc, o[-300:]))
    rc, o, e = corre("%s -B %s --config %s --fuente %s" % (PY, AQUI / "compara_precio.py", cfg()[0], E / "no_existe.json"), env=env)
    ok("PRECIO · sin fuente legible → sale 1", rc == 1 and "no se lee" in o, (rc, o[-300:]))
    rc, o, e = corre(C2["2c"][1], env=env)
    ok("PRECIO · con tope.json como estaba, la 2c vuelve a pasar", rc == 0, (rc, o[-200:]))


def presupuesto(W, puerto):
    """El plan con una repetición por transporte contada."""
    E, _ = escenario(W, "PRESUPUESTO", puerto)
    env = ENV(E)
    rc, o, e = corre("%s -B %s --json" % (PY, AQUI / "presupuesto_mantle.py"), env=env)
    r = json.loads(o) if rc == 0 else {}
    pl = r.get("plan", [])
    ok("PRESUPUESTO · con el libro vacío y UNA repetición por transporte contada: sonda + 2 E0 + la repetición = 16 "
       "llamadas (16,69 $) y NO cabe ningún E1", [s["cabe"] for s in pl] == [True, True, True, True, False, False]
       and len(pl) == 6 and abs(pl[3]["acumulado_usd"] - 16 * 1.04304) < 0.01 and r.get("e1_que_caben") == 0, (rc, e[-200:], pl))
    ok("PRESUPUESTO · sin la repetición cabe UN E1 (16 llamadas) y el segundo no",
       r.get("e1_que_caben_sin_repeticion") == 1 and [s["cabe"] for s in r["plan_sin_repeticion"]] == [True] * 4 + [False])
    rc, o, e = corre("%s -B %s --json --usd-entrada 2.0 --usd-salida 12.0" % (PY, AQUI / "presupuesto_mantle.py"), env=env)
    r = json.loads(o) if rc == 0 else {}
    pl = r.get("plan", [])
    ok("PRESUPUESTO · ¿y si…? con otros precios (los de la fuente de Terra, 2,0 / 12,0): sale la cuenta (21 llamadas, "
       "17,52 $) sin tocar tope.json", r.get("e1_que_caben") == 1 and abs(pl[4]["acumulado_usd"] - 21 * 0.834432) < 0.01
       and r["precios"]["de_tope_json"] is False, pl)


def presupuesto_hoy(W, puerto):
    """El plan con el libro como está HOY (se copia el libro real; no se toca)."""
    E, _ = escenario(W, "PRESUPUESTO_HOY", puerto)
    real = CB_REAL / "gasto.jsonl"
    filas = [json.loads(x) for x in real.read_text(encoding="utf-8").splitlines() if x.strip()]
    shutil.copy(real, E / "con_bedrock_copia" / "gasto.jsonl")
    rc, o, e = corre("%s -B %s --json" % (PY, AQUI / "presupuesto_mantle.py"), env=ENV(E))
    r = json.loads(o) if rc == 0 else {}
    hecho = sum(x.get("reserva_usd", 0.0) for x in filas)
    u = r.get("reserva_por_llamada_usd", 0)
    cab = int((20.0 - hecho) / u + 1e-9) if u else None
    ok("PRESUPUESTO_HOY · con una copia del libro real (%d fila(s), %d llamadas, %.4f $ reservados): quedan %s llamadas, y "
       "el plan sale de la misma cuenta que con_bedrock.sh" % (len(filas), sum(x.get("llamadas", 0) for x in filas), hecho, cab),
       rc == 0 and r.get("filas_libro") == len(filas) and abs(r.get("reservado_ya_usd", -1) - hecho) < 1e-6
       and r.get("llamadas_que_caben_ahora") == cab, (rc, e[-200:], r.get("llamadas_que_caben_ahora")))
    EXTRA["presupuesto_con_el_libro_de_hoy"] = {k: r.get(k) for k in (
        "tope_usd", "reservado_ya_usd", "filas_libro", "llamadas_ya_reservadas", "reserva_por_llamada_usd",
        "llamadas_que_caben_ahora", "sonda_y_dos_E0", "repeticion_cabe", "e1_que_caben", "e1_que_caben_sin_repeticion")}
    EXTRA["presupuesto_con_el_libro_de_hoy"]["plan"] = [[s["paso"], s["cabe"], s["acumulado_usd"]] for s in r.get("plan", [])]
    if len(filas) == 3 and abs(hecho - 5.2151) < 1e-6:       # el libro de las 19:35 del 28-nov
        pl, sr, sy = r.get("plan", []), r.get("plan_sin_repeticion", []), r.get("sonda_y_dos_E0", {})
        ok("PRESUPUESTO_HOY · con 5,22 $ ya reservados (dos sondas de Terra y tres de disponibilidad): caben 14 llamadas; la "
           "sonda y los dos E0 (11, hasta 16,69 $) caben y dejan 3 de margen (hasta 3 sondas de otra variante); NO cabe "
           "ni una repetición por transporte ni ningún E1",
           r.get("llamadas_que_caben_ahora") == 14 and [x["cabe"] for x in pl] == [True, True, True, False, False, False]
           and abs(pl[2]["acumulado_usd"] - (5.2151 + 11 * 1.04304)) < 0.01 and sy.get("caben") is True
           and sy.get("llamadas_de_margen_despues") == 3 and sy.get("sondas_de_mas_que_caben") == 3
           and r.get("repeticion_cabe") is False and r.get("e1_que_caben") == 0
           and r.get("e1_que_caben_sin_repeticion") == 0 and [x["cabe"] for x in sr] == [True] * 3 + [False] * 2, (pl, sr, sy))
    else:
        ok("PRESUPUESTO_HOY · (el libro real ya no es el de las 19:35 del 28-nov: %d filas, %.4f $; las cifras de "
           "LISTO_MANTLE.md son de entonces)" % (len(filas), hecho), True)


def modelo_estricto(W, puerto, srv, S, prep2, resp):
    """«Modelo devuelto» estricto: el id exacto, o lo que la configuración DECLARE. Y que E0 lo diga si no."""
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    otra = MODELO_ID.split(".", 1)[1]
    E, _ = escenario(W, "MODELO_OTRO_EN_E0", puerto)
    por = ordenes_de("C2", E, prep=prep2)
    sal = flujo(E, "MODELO_OTRO_EN_E0", "C2", por, ["1", "2", "2c", "3", "4", "4b", "5", "6", "7", "8"], env=env,
                esperado={"4b": 1},
                cola={"2": [SONDA_OK], "4": [respuesta(x, model=otra) for x in resp("C2", "consenso")]}, srv=srv)
    c0 = E / "real" / "C2" / "corridas" / "C2_E0"
    e8 = json.loads((E / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
    c22 = json.loads((c0 / "controles_22.json").read_text())["provider_and_model_name"]
    t = json.loads(sal["4b"][1])
    ok("MODELO · si en E0 el punto devuelve «%s» en lugar de «%s»: la 4b SALE 1 y dice PARAR (no admitidos: ese valor); "
       "corre_llm y la escalera no lo miran (5 válidas, OK) y el §22 apunta el configurado y el devuelto" % (otra, MODELO_ID),
       sal["4b"][0] == 1 and "PARAR" in sal["4b"][2] and t["modelo_devuelto_estricto"]["pasa"] is False
       and t["modelo_devuelto_estricto"]["no_admitidos"] == [otra] and t["modelo_devuelto_estricto"]["admitidos"] == [MODELO_ID]
       and [(x["modelo_devuelto"], x["modelo_admitido"]) for x in t["llamadas"]] == [(otra, False)] * 5
       and ultima_json(sal["5"][1]).get("validas") == [1, 2, 3, 4, 5] and e8["veredicto"] == "OK"
       and c22["modelo_configurado"] == MODELO_ID and c22["modelos_devueltos"] == [otra]
       and c22["url"].endswith(RUTA_MANTLE) and (E / "real" / "C2" / "tokens" / "tokens_E0.json").is_file(),
       (sal["4b"][0], sal["4b"][2][-200:], t.get("modelo_devuelto_estricto")))
    sin_recuentos("MODELO_OTRO_EN_E0", sal)
    for dev, regla in ((MODELO_ID, "exacto"), (otra, "otro_modelo"), (MODELO_ID + " ", "otro_modelo"),
                       (MODELO_ID.upper(), "otro_modelo"), ("", "no_devuelto"), (None, "no_devuelto")):
        ok("MODELO · regla estricta sin nada declarado: %r → %s" % (dev, regla),
           MC.modelo_aceptado({"modelo": MODELO_ID}, dev) == (regla == "exacto", regla))
    # lo que se DECLARA tras una sonda: otra configuración (otro sha), y con ella sí pasa
    P = W / "prep_declarado"
    r = subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(P), "--modelo-devuelto", otra,
                        "--evidencia", "ensayo en seco: una sonda (inventada) devolvió ese valor"], capture_output=True, text=True)
    d = json.loads(r.stdout) if r.returncode == 0 else {}
    f_dec = P / AL / "config" / MC.nombre_config(AL, "pleno")
    c_dec = json.loads(f_dec.read_text()) if f_dec.is_file() else {}
    ok("MODELO · prepara_modelo.py --modelo-devuelto «%s» --evidencia …: las ocho configuraciones llevan la declaración y "
       "tienen OTRO sha (hay que sondear otra vez); sin --evidencia se niega" % otra,
       r.returncode == 0 and (c_dec.get("_modelo_devuelto_declarado") or {}).get("valores") == [otra]
       and not set(d["variantes"].values()) & {x["sha256"] for x in V["variantes"].values()}
       and MC.admitidos(c_dec) == [MODELO_ID, otra]
       and subprocess.run([PY, "-B", str(PREPARA), "--modelo", MODELO_ID, "--destino", str(W / "prep_sin_evidencia"),
                           "--modelo-devuelto", otra], capture_output=True, text=True).returncode != 0, (r.returncode, r.stderr[-300:]))
    c_dec.update(url="http://127.0.0.1:%d%s" % (puerto, RUTA_MANTLE), marca_prueba="ENSAYO_MANTLE_SIN_RED")
    f_p = W / "config_declarada_prueba.json"
    f_p.write_text(json.dumps(c_dec, indent=1, ensure_ascii=False) + "\n")
    for k, (dev, pasa, regla) in enumerate(((otra, True, "declarado"), (MODELO_ID, True, "exacto"),
                                            (otra + "-v2", False, "otro_modelo"))):
        encola(srv, [respuesta('{"ok": true}', model=dev)])
        out = W / ("sonda_declarada_%d" % k)
        r = subprocess.run([PY, "-B", str(AQUI / "sonda_mantle.py"), "--config", str(f_p), "--mensajes",
                            str(MC.MENSAJES_SONDA[0]), "--salida", str(out), "--modo", "prueba"],
                           capture_output=True, text=True, env=entorno({"AWS_BEARER_TOKEN_BEDROCK": FALSO}))
        s = json.loads((out / "sonda.json").read_text()) if (out / "sonda.json").is_file() else {}
        ok("MODELO · con «%s» declarado, una sonda que devuelve «%s» → %s (regla «%s»)" % (otra, dev, "pasa" if pasa else "NO pasa",
                                                                                           regla),
           r.returncode == (0 if pasa else 1) and s.get("pasa") is pasa and s.get("modelo_regla") == regla
           and s.get("modelos_admitidos") == [MODELO_ID, otra], (r.returncode, r.stderr[-200:], s.get("modelo_regla")))


def puertas_ensayo(W, puerto, srv, E_ok, prep_ok, S):
    E, info = escenario(W, "PUERTAS", puerto)
    ok("COPIA · con_bedrock.sh de la copia = el real salvo la generación de la clave (%d líneas: Llavero y provide_token, "
       "cambiadas por un token falso); la caducidad N+1 h (máx. 12 h) se conserva" % info["lineas_quitadas"],
       all(info[k] for k in ("una_sola_generacion", "antes_identico", "despues_identico", "sin_llavero",
                             "quitado_es_la_clave", "horas_se_conserva")), info)
    C2 = ordenes_de("C2", E)
    base = E / "real" / "C2"
    env = ENV(E)
    sonda_cmd = C2["2"][1]
    aut = base / "AUTORIZACION_sonda.txt"
    corre(C2["1"][1], env=env)                                            # una autorización de sonda buena
    buena = aut.read_text()
    ok("PUERTAS · comprueba_autorizacion acepta la autorización buena del ensayo",
       CA.comprueba(aut, AL, MODELO_ID, "C2", "sonda", cfg()[1], ensayo=True)[0])
    an = CA.analiza(buena.encode())
    zona = an["zona"]
    fmt = lambda dt: time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(dt))
    hace3h, luego = fmt(time.time() - 3 * 3600), fmt(time.time() + 3600)
    lineas = buena.splitlines()
    k_buena = MC.clave(AL, "C2", "sonda")
    otro_alias = [a for a in MC.MODELOS if a != AL][0]
    casos = {
        "plantilla AUTORIZACION_PLANTILLA.txt": (D / "AUTORIZACION_PLANTILLA.txt").read_text(),
        "orden 1 sin rellenar (PALABRAS_DE_ADRIAN)": buena.replace(PALABRAS_SECO, "PALABRAS_DE_ADRIAN"),
        "sí vacío «»": buena.replace(PALABRAS_SECO, ""),
        "sí de sólo espacios": buena.replace(PALABRAS_SECO, "   "),
        "autorización de otro paso (E0)": buena.replace(k_buena, MC.clave(AL, "C2", "E0")),
        "autorización de otra condición (C3)": buena.replace(k_buena, MC.clave(AL, "C3", "sonda")),
        "autorización de otro alias (%s)" % otro_alias: buena.replace(k_buena, MC.clave(otro_alias, "C2", "sonda")),
        "clave con la forma de Terra (terra·C2·sonda)": buena.replace(k_buena, "terra·C2·sonda"),
        "el sha de otra variante («minimo») en la línea «Modelo:»": buena.replace(cfg()[1], cfg("minimo")[1]),
        "el sha de la configuración de Terra (8862b6a2…) en la línea «Modelo:»": buena.replace(cfg()[1], SHA_TERRA),
        "línea «Modelo:» con «global.» delante del id": buena.replace("(" + MODELO_ID, "(global." + MODELO_ID),
        "línea «Modelo:» con el id seguido de «-v2»": buena.replace("(" + MODELO_ID, "(" + MODELO_ID + "-v2"),
        "dos líneas «Clave:» (la del paso y otra)": buena + "Clave: %s\n" % MC.clave(AL, "C2", "E0"),
        "dos líneas «Modelo:»": buena + [x for x in lineas if x.startswith("Modelo:")][0] + "\n",
        "dos líneas «Hora:» (la buena y otra)": buena + "Hora: %s\n" % hace3h,
        "hora de hace 3 h": "\n".join(x if not x.startswith("Hora:") else "Hora: " + hace3h for x in lineas) + "\n",
        "hora en el futuro": "\n".join(x if not x.startswith("Hora:") else "Hora: " + luego for x in lineas) + "\n",
        "sin hora": "\n".join(x for x in lineas if not x.startswith("Hora:")) + "\n",
        "dos líneas de sí": buena + "Sí de Adrián: «otro»\n",
        "un fichero de más de 4096 bytes": buena + "relleno\n" * 600}
    for nombre, txt in casos.items():
        aut.write_text(txt)
        niega("PUERTAS · %s" % nombre, E, srv, sonda_cmd, "autorización", base / "sonda")
    aut.write_text(buena)
    f_cfg, h_cfg = cfg()
    f_min, h_min = cfg("minimo")
    otro_d = MC.dir_alias(otro_alias)
    otros = [("sha de la orden que no casa (0…0)", sonda_cmd.replace(h_cfg, "0" * 64), {}, "sha256"),
             ("LLM_SEMILLA_BASE_C3 en el entorno", sonda_cmd, {"LLM_SEMILLA_BASE_C3": "2026112790"}, "LLM_SEMILLA_BASE_C3"),
             ("otra configuración (la de Terra, c2c3_terra/config/config_bedrock_terra.json)", sonda_cmd.replace(
                 "%s %s" % (f_cfg, h_cfg), "%s %s" % (TERRA / "config" / "config_bedrock_terra.json", SHA_TERRA)), {}, "configuración"),
             ("la configuración del «pleno» con el sha de «minimo» en la orden", sonda_cmd.replace(h_cfg, h_min), {}, "sha256"),
             ("la configuración de «minimo» con el sha del «pleno» en la orden",
              sonda_cmd.replace(str(f_cfg) + " ", str(f_min) + " "), {}, "sha256"),
             ("la salida de la sonda en otra carpeta (no …/real/C2/sonda)", sonda_cmd.replace(str(base / "sonda"), str(E / "otra_sonda")),
              {}, "va a"),
             ("la sonda lanzada como de C3", sonda_cmd.replace(" sonda C2 ", " sonda C3 "), {}, "la de C2"),
             ("MANTLE_ENSAYO apuntando a una carpeta que no es un ensayo", sonda_cmd, {"MANTLE_ENSAYO": str(W)}, "no es una carpeta de ensayo")]
    if (otro_d / "config" / "VARIANTES.json").is_file():
        vo = MC.lee_variantes(otro_d)
        otros.append(("la configuración de OTRO alias (%s) con este lanzador" % otro_alias, sonda_cmd.replace(
            "%s %s" % (f_cfg, h_cfg), "%s %s" % (otro_d / "config" / vo["variantes"]["pleno"]["fichero"],
                                                 vo["variantes"]["pleno"]["sha256"])), {}, "configuración"))
        otros.append(("estas órdenes con el lanzador de OTRO alias (%s)" % otro_alias,
                      sonda_cmd.replace(str(LANZA), str(EO.lanzador(otro_d, otro_alias))), {}, "configuración"))
    otros.append(("una autorización que no existe", sonda_cmd.replace(str(aut), str(base / "AUTORIZACION_que_no_existe.txt")),
                  {}, "no existe el fichero de autorización"))
    for nombre, cmd, extra, palabra in otros:
        niega("PUERTAS · %s" % nombre, E, srv, cmd, palabra, None, extra)
    (base / "sonda").mkdir(parents=True)
    rc, o, e = corre(sonda_cmd, env=env)
    ok("PUERTAS · la carpeta de la sonda ya existe → rc 3 sin reservar", rc == 3 and "ya existe" in e and not libro(E), e[-200:])
    shutil.rmtree(base / "sonda")
    # E0 sin sonda; y E1 sin PENDIENTE_E1 (la escalera de SINT_C2_E0 dice OK)
    corre(C2["3"][1], env=env)
    niega("PUERTAS · E0 sin ninguna sonda en la carpeta → no se lanza", E, srv, C2["4"][1], "no hay sonda que haya pasado",
          base / "corridas" / "C2_E0")
    planta_sonda(E)
    niega("PUERTAS · E0 con la corrida en otra carpeta (no …/real/C2/corridas)", E, srv,
          C2["4"][1].replace(str(base / "corridas" / "C2_E0"), str(E / "otras_corridas" / "C2_E0")), "va a",
          E / "otras_corridas" / "C2_E0")
    esc_ok = E_ok / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"
    corre(C2["9"][1], env=env)
    cmd = "%s %s tanda2 C2 %s %s %s %s %s %s" % ((EO.PY_LANZA, LANZA, prep_ok, esc_ok, base / "corridas" / "C2_E1") + cfg()
                                                 + (base / "AUTORIZACION_E1.txt",))
    rc, o, e = corre(cmd, env=ENV(E, C2_VISTAS_SINTETICAS=str(S)))
    ok("PUERTAS · E1 con la escalera en OK (no PENDIENTE_E1) → rc 3 sin reservar", rc == 3 and "PENDIENTE_E1" in e
       and not libro(E), e[-250:])
    rc, o, e = corre("%s %s" % (EO.PY_LANZA, LANZA), env=env)
    rc2, o2, e2 = corre("%s %s sonda C2" % (EO.PY_LANZA, LANZA), env=env)
    rc3, o3, e3 = corre("%s %s" % (EO.PY_LANZA, AQUI / "corre_mantle.py"), env=env)
    ok("PUERTAS · el lanzador sin argumentos o con menos de los que tocan → uso (rc 2); y corre_mantle.py no se ejecuta "
       "directamente", rc == 2 and rc2 == 2 and "uso:" in e and rc3 != 0 and "no se ejecuta directamente" in e3, (rc, rc2, rc3))
    shutil.rmtree(base / "sonda")
    # la copia de con_bedrock.sh, sola, con órdenes inocuas
    d = E / "con_bedrock_copia"
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 --motivo 'ensayo: echo' /bin/echo hola-desde-la-copia" % d)
    ok("COPIA · con_bedrock.sh --llamadas 1 … echo: reserva 1,0430 $ y ejecuta la orden", rc == 0 and "hola-desde-la-copia" in o
       and "reservados 1.04 $" in e and [x["llamadas"] for x in libro(E)] == [1], (rc, o, e[-200:]))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 --motivo 'ensayo: entorno' /usr/bin/env" % d)
    entorno_ = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
    ok("COPIA · la orden recibe el token FALSO, AWS_CONFIG_FILE y AWS_SHARED_CREDENTIALS_FILE en /dev/null, y nada de AWS_*KEY*",
       rc == 0 and entorno_.get("AWS_BEARER_TOKEN_BEDROCK") == FALSO and entorno_.get("AWS_CONFIG_FILE") == "/dev/null"
       and entorno_.get("AWS_SHARED_CREDENTIALS_FILE") == "/dev/null"
       and not any(k.startswith("AWS_") and "KEY" in k for k in entorno_), sorted(k for k in entorno_ if k.startswith("AWS")))
    ok("COPIA · caducidad de la clave que se pediría con --llamadas 1: 2 h", entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE") == "2",
       entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE"))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 5 --motivo 'ensayo: entorno 5' /usr/bin/env" % d)
    entorno_ = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
    ok("COPIA · caducidad con --llamadas 5 (una tanda): 6 h", rc == 0 and entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE") == "6",
       entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE"))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 30 --motivo 'ensayo: demasiadas' /bin/echo NO-DEBE-SALIR" % d)
    ok("COPIA · 30 llamadas más (7 ya reservadas): NO se lanza, no apunta nada y la orden no corre",
       rc != 0 and "NO se lanza" in e and "NO-DEBE-SALIR" not in o and len(libro(E)) == 3, (rc, e[-200:]))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 /bin/echo SIN-MOTIVO" % d)
    ok("COPIA · sin --motivo: uso (rc 2), no apunta nada", rc == 2 and "SIN-MOTIVO" not in o and len(libro(E)) == 3, (rc, e))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 12 --motivo 'ensayo: justo' /usr/bin/env" % d)
    entorno_ = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
    ok("COPIA · 7 ya reservadas + 12 = 19 llamadas (19,82 $ ≤ 20 $): se lanza, y la caducidad se queda en 12 h (13 > 12)",
       rc == 0 and entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE") == "12", (rc, e[-200:], entorno_.get("MANTLE_ENSAYO_HORAS_CLAVE")))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 --motivo 'ensayo: una más' /bin/echo NO" % d)
    ok("COPIA · la llamada 20 (20,86 $ > 20 $) ya no cabe", rc != 0 and "NO se lanza" in e, (rc, e[-200:]))


def anclas(W, puerto, srv):
    """El lanzador se niega si lo que lleva fijado ya no es lo que hay. Se prueba con una COPIA del lanzador y de las
    configuraciones en otra carpeta (los guiones son los de verdad, por un enlace): en la copia se cambia lo que el
    lanzador lleva fijado, o lo que hay en su carpeta, y nada de lo de verdad se toca."""
    A = W / "arbol_copiado"
    A.mkdir()
    os.symlink(AQUI, A / "guiones")
    (A / AL / "config").mkdir(parents=True)
    for f in (D / "config").iterdir():
        shutil.copy(f, A / AL / "config" / f.name)
    lanza_c = A / AL / LANZA.name
    shutil.copy(LANZA, lanza_c)
    l0 = lanza_c.read_text()
    E, _ = escenario(W, "ANCLAS", puerto)
    C2 = ordenes_de("C2", E)
    env = ENV(E)
    base = E / "real" / "C2"
    corre(C2["1"][1], env=env)
    # las órdenes, con el lanzador y la configuración de la copia
    cmd = C2["2"][1].replace(str(LANZA), str(lanza_c)).replace(str(cfg()[0]), str(A / AL / "config" / cfg()[0].name))
    encola(srv, [SONDA_OK])
    rc, o, e = corre(cmd, env=env)
    pasa0 = rc == 0 and (base / "sonda" / "sonda.json").is_file() and sonda_json(E)["pasa"] is True
    ok("ANCLAS · una copia del lanzador y de las configuraciones, sin tocar: funciona (la sonda pasa por el servidor falso)",
       pasa0, (rc, e[-300:], o[-200:]))
    if (base / "sonda").exists():
        shutil.rmtree(base / "sonda")
    (base / "AUTORIZACION_sonda.txt").rename(base / "AUTORIZACION_sonda_gastada.txt")
    corre(C2["1"][1], env=env)
    for g in CM.GUIONES_ANCLADOS:
        lanza_c.write_text(l0.replace(sha(AQUI / g), "0" * 64))
        niega("ANCLAS · si guiones/%s ya no tuviera el sha fijado en el lanzador (un guion cambiado tras preparar) → se niega: "
              "hay que preparar otra vez y repetir el ensayo" % g, E, srv, cmd, "ha cambiado desde que se preparó", base / "sonda")
    lanza_c.write_text(l0)
    vj = A / AL / "config" / "VARIANTES.json"
    v0 = vj.read_text()
    vj.write_text(v0.replace('"limite_tokens": 65536', '"limite_tokens": 32768'))
    niega("ANCLAS · con VARIANTES.json distinto de lo que fija el lanzador → se niega", E, srv, cmd,
          "no dice lo mismo que su lanzador", base / "sonda")
    vj.write_text(v0)
    cf = A / AL / "config" / cfg("sin_top_p")[0].name
    c0 = cf.read_bytes()
    cf.write_bytes(c0 + b"\n")
    niega("ANCLAS · con UNA configuración cambiada en un byte (otra variante, no la de la orden) → se niega", E, srv, cmd,
          "no casa con sus configuraciones", base / "sonda")
    cf.write_bytes(c0)
    cf = A / AL / "config" / cfg()[0].name
    c0 = cf.read_bytes()
    cf.write_bytes(c0.replace(b'"reintentos": 0', b'"reintentos": 1'))
    niega("ANCLAS · con la configuración de la orden cambiada (reintentos 1) → se niega", E, srv, cmd,
          "no casa con sus configuraciones", base / "sonda")
    cf.write_bytes(c0)
    lanza_c.write_text(l0.replace(sha(MC.CORRE_LLM), "0" * 64))
    niega("ANCLAS · si corre_llm.py ya no tuviera el sha fijado en el lanzador → se niega: PARAR y decírselo a Adrián", E,
          srv, cmd, "corre_llm.py ha cambiado", base / "sonda")
    lanza_c.write_text(l0.replace(sha(CB_REAL / "con_bedrock.sh"), "1" * 64))
    niega("ANCLAS · lo mismo con con_bedrock.sh: el lanzador lleva fijado el de hoy (el del agente principal de las 15:24)",
          E, srv, cmd, "con_bedrock.sh ha cambiado", base / "sonda")
    lanza_c.write_text(l0.replace('"url": "%s"' % MC.URL_MANTLE, '"url": "https://otro.punto.example/v1/chat/completions"'))
    niega("ANCLAS · un lanzador con otra url que la de mantle en su ancla → se niega", E, srv, cmd, "ancla completa",
          base / "sonda")
    lanza_c.write_text(l0)
    encola(srv, [SONDA_OK])
    rc, o, e = corre(cmd, env=env)
    ok("ANCLAS · con todo como estaba, el mismo lanzador vuelve a funcionar (y la autorización no se había gastado)",
       rc == 0 and sonda_json(E)["pasa"] is True and len(libro(E)) == (2 if pasa0 else 1), (rc, e[-300:]))


CENTINELA = """#!/bin/bash
# CENTINELA del ensayo: ocupa el sitio de con_bedrock.sh en modo REAL. No ejecuta nada: apunta sus argumentos y sale.
printf '%s\\n' "$@" > "$(dirname "$0")/argumentos_$(date +%s)_$$_$RANDOM.txt"
env | grep -c '^AWS_BEARER_TOKEN_BEDROCK=' > "$(dirname "$0")/token_en_entorno.txt"
echo CENTINELA
exit 0
"""


def puertas_real(W, E_real, prep_sint, E_rt):
    """El lanzador en modo REAL (sin MANTLE_ENSAYO) con un centinela en lugar de con_bedrock.sh, sobre una COPIA de la
    carpeta del alias (sus configuraciones, con los mismos sha): ninguna puerta abierta puede llegar a Bedrock, porque
    lo que se ejecutaría es el centinela; y nada se escribe en la carpeta de verdad del alias."""
    Z = W / "centinela"
    Z.mkdir()
    (Z / "con_bedrock.sh").write_text(CENTINELA)
    os.chmod(Z / "con_bedrock.sh", 0o755)
    shutil.copy(CB_REAL / "tope.json", Z / "tope.json")
    M = W / "centinela_mantle"
    Dc = M / AL
    (Dc / "config").mkdir(parents=True)
    for f in (D / "config").iterdir():
        shutil.copy(f, Dc / "config" / f.name)
    A = W / "aut_real"
    A.mkdir()
    de_verdad0 = [_metadatos(D / x) for x in ("real", "logs")]
    cfg_c, h = Dc / "config" / cfg()[0].name, cfg()[1]
    base = Dc / "real"

    def autz(paso, cond, palabras, variante="pleno"):
        f = A / ("AUT_%s_%s_%d.txt" % (cond, paso.replace("·", "_"), len(list(A.iterdir()))))
        time.sleep(1.05)                                    # un instante por autorización (lo que hace escribe_autorizacion)
        f.write_text("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: …\nModelo: %s (%s) · config sha256 %s\n"
                     % (palabras, hora(), MC.clave(AL, cond, paso), V["nombre"], MODELO_ID, cfg(variante)[1]))
        return f

    def planta_real(variante="pleno"):
        s = base / "C2" / "sonda"
        s.mkdir(parents=True, exist_ok=True)
        (s / "sonda.json").write_text(json.dumps({"pasa": True, "modo": "real", "variante": variante,
                                                  "config": {"sha256": cfg(variante)[1]}}))

    def lanza(args):
        antes = set(Z.glob("argumentos_*.txt"))
        prog = ("import os, sys, importlib.util; from pathlib import Path; sys.path.insert(0, %r); "
                "import mantle_comun as MC, corre_mantle as CM; "
                "spec = importlib.util.spec_from_file_location('lanzador_de_verdad', %r); "
                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
                "MC.MANTLE = Path(%r); CM.CARPETA_BEDROCK_REAL = Path(%r); "
                "assert 'centinela' in str(CM.CARPETA_BEDROCK_REAL) and 'centinela' in str(MC.MANTLE) "
                "and not os.environ.get('MANTLE_ENSAYO'); "
                "sys.argv = [%r] + %r; CM.main(m.ANCLA, MC.MANTLE / %r)"
                % (str(AQUI), str(LANZA), str(M), str(Z), LANZA.name, [str(x) for x in args], AL))
        r = subprocess.run([PY, "-B", "-c", prog], capture_output=True, text=True, env=entorno())
        nuevos = sorted(set(Z.glob("argumentos_*.txt")) - antes)
        return r.returncode, r.stdout, r.stderr, [x.read_text().splitlines() for x in nuevos]

    p2 = MC.PREPS["C2"][0]
    sonda_s = base / "C2" / "sonda"
    for nombre, f_aut in (("plantilla", D / "AUTORIZACION_PLANTILLA.txt"),
                          ("marca del ensayo", autz("sonda", "C2", PALABRAS_SECO)),
                          ("sí vacío", autz("sonda", "C2", ""))):
        rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, f_aut, sonda_s])
        ok("REAL+centinela · sonda con %s → rc 3 y el centinela NO se llama" % nombre, rc == 3 and not llam
           and "autorización" in e and not sonda_s.exists(), (rc, e[-250:], llam))
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, A / "AUT_que_no_existe.txt", sonda_s])
    ok("REAL+centinela · sonda con una autorización que no existe → rc 3 y el centinela NO se llama", rc == 3 and not llam
       and "no existe el fichero de autorización" in e and "Traceback" not in e, (rc, e[-250:], llam))
    viejo = A / "AUT_C2_sonda_de_hace_3h.txt"
    viejo.write_text("Sí de Adrián: «ensayo con centinela, no es un sí»\nHora: %s\nClave: %s\nPaso: …\nModelo: %s (%s) · config "
                     "sha256 %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(time.time() - 3 * 3600)),
                                       MC.clave(AL, "C2", "sonda"), V["nombre"], MODELO_ID, h))
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, viejo, sonda_s])
    ok("REAL+centinela · sonda con una autorización de hace 3 h → rc 3 y el centinela NO se llama", rc == 3 and not llam
       and "hace más de" in e, (rc, e[-250:], llam))
    a_s4 = autz("sonda", "C2", "ensayo con centinela, no es un sí")
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, a_s4, sonda_s])
    a = llam[0] if llam else []
    ok("REAL+centinela · sonda con un sí bien formado → el centinela recibe --llamadas 1, el motivo y sonda_mantle.py en "
       "modo real con la configuración anclada del pleno y los mensajes de la sonda",
       rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "1"] and a[2] == "--motivo" and sha(a_s4) in a[3]
       and a[4:7] == ["/usr/bin/nice", "-n", "15"] and a[9].endswith("sonda_mantle.py") and "--modo" in a
       and a[a.index("--modo") + 1] == "real" and a[a.index("--config") + 1] == str(cfg_c)
       and a[a.index("--sha256-config") + 1] == h and a[a.index("--mensajes") + 1] == str(MC.MENSAJES_SONDA[0])
       and a[a.index("--salida") + 1] == str(sonda_s), (rc, e[-250:], a))
    ok("REAL+centinela · el lanzador no le pasa ningún AWS_BEARER_TOKEN_BEDROCK al centinela (lo pone con_bedrock.sh)",
       (Z / "token_en_entorno.txt").read_text().strip() == "0")
    se4, in4 = CA.sello(a_s4)
    c_real = json.loads(Path(a[a.index("--config") + 1]).read_text()) if "--config" in a else {}
    ok("REAL+centinela · el motivo lleva «Mantle · %s (%s) · C2 · sonda · 1 llamada(s) · variante pleno», el sello y el "
       "instante de la autorización, y NO dice «ENSAYO»; la configuración es la de mantle de verdad (url https, sin marca "
       "de prueba)" % (AL, MODELO_ID),
       len(a) > 3 and ("Mantle · %s (%s) · C2 · sonda · 1 llamada(s) · variante pleno · autorización sha256 %s · sello %s · "
                       "instante %s ·" % (AL, MODELO_ID, sha(a_s4), se4, in4)) in a[3] and "ENSAYO" not in a[3]
       and c_real.get("url") == MC.URL_MANTLE and c_real.get("modelo") == MODELO_ID and c_real.get("marca_prueba") is None,
       a[3:4])
    ok("REAL+centinela · el registro del lanzamiento va a la copia de la carpeta del alias (logs/), no a la de verdad",
       len(list((Dc / "logs").glob("lanza_%s_sonda_C2_*.log" % AL))) == 1
       and de_verdad0 == [_metadatos(D / x) for x in ("real", "logs")])
    # lo que con_bedrock.sh habría apuntado (el motivo que recibió el centinela) y copias de esa autorización
    (Z / "gasto.jsonl").write_text(json.dumps({"cuando": hora(), "llamadas": 1, "reserva_usd": 1.0430,
                                               "motivo": a[3] if len(a) > 3 else ""}, ensure_ascii=False) + "\n")
    t4 = a_s4.read_text()
    for nombre, nuevo, args in (
            ("un byte cambiado en «Paso:»", t4.replace("Paso: …", "Paso: ‥"), ["sonda", "C2", cfg_c, h, "AUT", sonda_s]),
            ("la zona editada", re.sub(r"(Hora: .{19}) \S+", r"\1 UTC", t4), ["sonda", "C2", cfg_c, h, "AUT", sonda_s]),
            ("la clave editada a E0 (lanzada como E0)", t4.replace(MC.clave(AL, "C2", "sonda"), MC.clave(AL, "C2", "E0")),
             ["llama", "C2", p2, base / "C2" / "corridas" / "C2_E0", cfg_c, h, "AUT"])):
        f = A / ("AUT_copia_%d.txt" % len(list(A.iterdir())))
        f.write_text(nuevo)
        rc, o, e, llam = lanza([f if x == "AUT" else x for x in args])
        ok("REAL+centinela · una copia de una autorización ya apuntada con %s → rc 3, centinela no llamado" % nombre,
           rc == 3 and not llam and ("YA USADA" in e or "HORA IMPOSIBLE" in e) and "Traceback" not in e, (rc, e[-250:]))
    (Z / "gasto.jsonl").unlink()
    for g in MC.GASTADAS_LIBRO_REAL[1:]:                    # las dos del 28-nov que aún estarían dentro de sus 2 h
        f = A / ("AUT_trasplante_%d.txt" % len(list(A.iterdir())))
        f.write_bytes(trasplanta(g["fichero"].read_text(encoding="utf-8")))
        rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, f, sonda_s])
        ok("REAL+centinela · la autorización gastada de las %s reescrita con la forma de aquí → rc 3, centinela no llamado "
           "(YA USADA por su instante, o ya fuera de sus 2 h)" % g["instante"][11:],
           rc == 3 and not llam and ("YA USADA: su instante" in e or "hace más de" in e), (rc, e[-250:]))
        f.write_text("Sí de Adrián: «PALABRAS_DE_ADRIAN»\n")          # no se deja en el disco una copia de un sí de verdad
    a_glob = autz("sonda", "C2", "ensayo con centinela, no es un sí · otro id")
    a_glob.write_text(a_glob.read_text().replace("(" + MODELO_ID, "(global." + MODELO_ID))
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, a_glob, sonda_s])
    ok("REAL+centinela · una autorización cuya línea «Modelo:» nombra otro id → rc 3, centinela no llamado",
       rc == 3 and not llam and "Modelo" in e, (rc, e[-250:]))
    rc, o, e, llam = lanza(["sonda", "C2", TERRA / "config" / "config_bedrock_terra.json", SHA_TERRA,
                            autz("sonda", "C2", "ensayo con centinela, no es un sí · config de Terra"), sonda_s])
    ok("REAL+centinela · la sonda con la configuración de Terra → rc 3, centinela no llamado", rc == 3 and not llam
       and "configuración" in e, (rc, e[-250:]))
    rc, o, e, llam = lanza(["sonda", "C2", cfg()[0], h, autz("sonda", "C2", "ensayo con centinela, no es un sí · otra carpeta"),
                            sonda_s])
    ok("REAL+centinela · la configuración de OTRA carpeta (aquí, la de verdad vista desde la copia) → rc 3: tiene que ser "
       "la de la carpeta del lanzador", rc == 3 and not llam and "configuración" in e, (rc, e[-250:]))
    aE0 = autz("E0", "C2", "ensayo con centinela, no es un sí")
    c_e0 = base / "C2" / "corridas" / "C2_E0"
    rc, o, e, llam = lanza(["llama", "C2", p2, c_e0, cfg_c, h, aE0])
    ok("REAL+centinela · E0 de C2 sin una sonda que haya pasado → rc 3, centinela no llamado",
       rc == 3 and not llam and "sonda" in e, (rc, e[-250:]))
    planta_real("minimo")
    rc, o, e, llam = lanza(["llama", "C2", p2, c_e0, cfg_c, h, aE0])
    ok("REAL+centinela · E0 del «pleno» cuando la sonda pasó con «minimo» → rc 3, centinela no llamado",
       rc == 3 and not llam and "ESTA configuración" in e, (rc, e[-250:]))
    planta_real("pleno")
    rc, o, e, llam = lanza(["llama", "C2", p2, c_e0, cfg_c, h, aE0])
    a = llam[0] if llam else []
    ok("REAL+centinela · E0 de C2 con la sonda del «pleno» pasada → --llamadas 5 y corre_llm.py llama --cond C2 --prep "
       "prep_C2_v2 --modo real --config anclada", rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"]
       and a[9].endswith("corre_llm.py") and a[10] == "llama" and a[a.index("--prep") + 1] == str(p2)
       and a[a.index("--modo") + 1] == "real" and a[a.index("--config") + 1] == str(cfg_c)
       and "· C2 · E0 · 5 llamada(s) · variante pleno ·" in a[3], (rc, e[-250:], a))
    for nombre, args in (("con la preparación sintética del ensayo", ["llama", "C2", prep_sint, c_e0, cfg_c, h, aE0]),
                         ("C3 con la preparación de C2", ["llama", "C3", p2, base / "C3" / "corridas" / "C3_E0", cfg_c, h,
                                                          autz("E0", "C3", "ensayo con centinela, no es un sí")]),
                         ("C2 con la autorización de C3", ["llama", "C2", p2, c_e0, cfg_c, h,
                                                           autz("E0", "C3", "ensayo con centinela, no es un sí")]),
                         ("C2 con la corrida fuera de la carpeta real del alias", ["llama", "C2", p2, W / "fuera" / "C2_E0",
                                                                                   cfg_c, h, aE0])):
        rc, o, e, llam = lanza(args)
        ok("REAL+centinela · E0 %s → rc 3, centinela no llamado" % nombre, rc == 3 and not llam, (rc, e[-250:]))
    esc = E_real / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"      # PENDIENTE_E1, preparación real de C2
    rc, o, e, llam = lanza(["tanda2", "C2", p2, esc, base / "C2" / "corridas" / "C2_E1", cfg_c, h,
                            autz("E1", "C2", "ensayo con centinela, no es un sí")])
    a = llam[0] if llam else []
    ok("REAL+centinela · E1 de C2 con PENDIENTE_E1 → --llamadas 5 y escalera.py llm-tanda2 en modo real",
       rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"] and a[9].endswith("escalera.py")
       and a[10] == "llm-tanda2" and a[a.index("--modo") + 1] == "real", (rc, e[-250:], a))
    # «repite» en real: la escalera de REAL_TRANSPORTE (REPETIR, tanda 1) con sus rutas puestas en la copia
    esc_rt = base / "C2" / "escalera_C2" / "ESCALERA_C2.json"
    esc_rt.parent.mkdir(parents=True)
    esc_rt.write_text((E_rt / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text()
                      .replace(str((E_rt / "real").resolve()), str(base.resolve())))
    sal_rt = base / "C2" / "corridas" / "C2_E0_rep1"
    rc, o, e, llam = lanza(["repite", "C2", p2, esc_rt, sal_rt, cfg_c, h,
                            autz("E0·rep1", "C2", "ensayo con centinela, no es un sí")])
    a = llam[0] if llam else []
    ok("REAL+centinela · la repetición de E0 con REPETIR_TANDA_TRANSPORTE → --llamadas 5, motivo «E0·rep1» y "
       "corre_llm.py llama --salida …/C2_E0_rep1 --modo real", rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"]
       and "· E0·rep1 ·" in a[3] and a[9].endswith("corre_llm.py") and a[10] == "llama"
       and a[a.index("--salida") + 1] == str(sal_rt) and a[a.index("--modo") + 1] == "real", (rc, e[-250:], a))
    rc, o, e, llam = lanza(["repite", "C2", p2, esc_rt, sal_rt, cfg_c, h, aE0])
    ok("REAL+centinela · la repetición con la autorización de E0 → rc 3, centinela no llamado", rc == 3 and not llam
       and (MC.clave(AL, "C2", "E0·rep1") in e or "YA USADA" in e), (rc, e[-250:]))
    t = json.loads((Z / "tope.json").read_text())
    t["precios_pesimistas"]["usd_por_millon_salida"] = 11.0
    (Z / "tope.json").write_text(json.dumps(t))
    shutil.rmtree(sonda_s)
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, autz("sonda", "C2", "ensayo con centinela, no es un sí · precio"), sonda_s])
    ok("REAL+centinela · con el precio de salida de tope.json por debajo de la fuente → rc 3 «precio», centinela no llamado",
       rc == 3 and not llam and "precio" in e, (rc, e[-250:]))
    shutil.copy(CB_REAL / "tope.json", Z / "tope.json")
    (Z / "gasto.jsonl").write_text(json.dumps({"llamadas": 15, "reserva_usd": 19.5, "motivo": "ensayo: casi todo gastado"}) + "\n")
    rc, o, e, llam = lanza(["sonda", "C2", cfg_c, h, autz("sonda", "C2", "ensayo con centinela, no es un sí · tope"), sonda_s])
    ok("REAL+centinela · con 19,50 $ ya reservados, una sonda (1,04 $) no cabe → rc 3, centinela no llamado, y lo dice",
       rc == 3 and not llam and "no cabe en el tope" in e and "sí en el momento" in e, (rc, e[-300:]))
    (Z / "gasto.jsonl").unlink()
    ok("REAL+centinela · nada de lo anterior creó carpetas de salida (ni en la copia ni en la carpeta de verdad del alias)",
       not sonda_s.exists() and not c_e0.exists() and not sal_rt.exists() and not (W / "fuera").exists()
       and de_verdad0 == [_metadatos(D / x) for x in ("real", "logs")])
    for f in A.iterdir():                     # las autorizaciones «bien formadas» del centinela quedan inservibles
        f.write_text(f.read_text().replace("ensayo con centinela, no es un sí", "PALABRAS_DE_ADRIAN"))
    ok("REAL+centinela · sus autorizaciones quedan como plantilla (no valen para nada)",
       all(not CA.comprueba(f, AL, MODELO_ID, "C2", "sonda", cfg()[1])[0] for f in A.iterdir()))


def diag(W, S, E_sint_c2, E_sint_c2_e1, E_real):
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    vista = S / "vista_D3.jsonl"
    ids = [json.loads(x)["id"] for x in vista.read_text().splitlines()]
    out = W / "diag"
    ok("DIAG · diag_D3.py es el de c2c3_terra, sin cambiar (mismo sha)", sha(DIAG) == sha(TERRA / "guiones" / "diag_D3.py"))
    for nombre, extra in (("C2 de gpt-oss", "--c2 %s --sha256-c2 %s" % POL_C2_GPTOSS),
                          ("C3 de gpt-oss", "--c3 %s --sha256-c3 %s" % POL_C3_GPTOSS),
                          ("C2 y C3 de gpt-oss a la vez", "--c2 %s --sha256-c2 %s --c3 %s --sha256-c3 %s"
                           % (POL_C2_GPTOSS + POL_C3_GPTOSS))):
        f = out / ("diag_%s.json" % nombre.replace(" ", "_"))
        rc, o, e = corre("%s -B %s --vista %s --sha256-vista %s %s --salida %s" % (PY, DIAG, vista, sha(vista), extra, f),
                         env=env)
        d = json.loads(o) if rc == 0 else {}
        p = list((d.get("politicas") or {}).values())
        ok("DIAG · %s sobre D3 SINTÉTICA: sale 0 con aceptados, precisión, sensibilidad, especificidad y exactitud "
           "equilibrada" % nombre, rc == 0 and p and all(set(("aceptados", "precision", "sensibilidad", "especificidad",
                                                              "exactitud_equilibrada")) <= set(x["principal_sin_cat10"])
                                                         for x in p), (rc, e[-300:]))
        ok("DIAG · %s · no imprime ni guarda ninguna fila (ningún id de la vista en la salida)" % nombre,
           rc == 0 and f.exists() and not any(i in o for i in ids) and not any(i in f.read_text() for i in ids))
    c0 = E_sint_c2 / "real" / "C2" / "corridas" / "C2_E0"
    pol = c0 / "politica_consenso_C2.json"
    f = out / "diag_C2_del_ensayo.json"
    rc, o, e = corre("%s -B %s --vista %s --c2 %s --sha256-c2 %s --salida %s" % (PY, DIAG, vista, pol, sha(pol), f), env=env)
    d = json.loads(o)["politicas"]["C2"]["todos"] if rc == 0 else {}
    lab = {json.loads(x)["id"]: json.loads(x)["success_label"] for x in vista.read_text().splitlines()}
    dec = [json.loads(x) for x in (c0 / "decisiones_D3.jsonl").read_text().splitlines()]
    vp = sum(1 for x in dec if x["accion"] == "cross" and lab[x["id"]])
    fp = sum(1 for x in dec if x["accion"] == "cross" and not lab[x["id"]])
    fn = sum(1 for x in dec if x["accion"] != "cross" and lab[x["id"]])
    vn = sum(1 for x in dec if x["accion"] != "cross" and not lab[x["id"]])
    con = json.loads((c0 / "consenso.json").read_text())
    ok("DIAG · C2 del ensayo: VP/FP/FN/VN y aceptados = los de decisiones_D3.jsonl y consenso.json de corre_llm (misma D3)",
       rc == 0 and (d.get("vp"), d.get("fp"), d.get("fn"), d.get("vn")) == (vp, fp, fn, vn)
       and d.get("aceptados") == con["rejillas"]["D3"]["aceptados_consenso"], (d, (vp, fp, fn, vn)))
    S10 = S.parent / (S.name.replace("sint_", "sint10_"))
    S10.mkdir()
    filas, n10 = [], 0
    for x in vista.read_text().splitlines():
        r = json.loads(x)
        if not r["success_label"] and n10 < 5:
            r["failure_category"], n10 = 10, n10 + 1
        filas.append(json.dumps(r))
    (S10 / "vista_D3.jsonl").write_text("\n".join(filas) + "\n")
    rc, o, e = corre("%s -B %s --vista %s --c2 %s --sha256-c2 %s" % (PY, DIAG, S10 / "vista_D3.jsonl", pol, sha(pol)),
                     env={"C2_VISTAS_SINTETICAS": str(S10)})
    p = json.loads(o)["politicas"]["C2"] if rc == 0 else {}
    ok("DIAG · 5 fallos de categoría 10: fuera del principal (n 155, fallos −5) y dentro de «todos» (n 160)",
       rc == 0 and p["excluidos_cat10"] == 5 and p["principal_sin_cat10"]["n"] == 155 and p["todos"]["n"] == 160
       and p["principal_sin_cat10"]["fallos"] == p["todos"]["fallos"] - 5
       and p["principal_sin_cat10"]["exitos"] == p["todos"]["exitos"], (rc, e[-200:], p.get("excluidos_cat10")))
    esc0 = E_sint_c2 / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"
    rc, o2, e = corre("%s -B %s --vista %s --escalera-c2 %s" % (PY, DIAG, vista, esc0), env=env)
    q = json.loads(o2)["politicas"]["C2"] if rc == 0 else {}
    ok("DIAG · --escalera-c2 (OK en E0) da la misma política, el mismo sha y los mismos agregados que --c2",
       rc == 0 and q.get("sha256") == sha(pol) and q.get("todos") == d and q.get("ruta") == str(pol.resolve()), e[-200:])
    esc1 = E_sint_c2_e1 / "real" / "C2" / "escalera_C2_E1" / "ESCALERA_C2.json"
    rc, o2, e = corre("%s -B %s --vista %s --escalera-c2 %s" % (PY, DIAG, vista, esc1), env=env)
    q = json.loads(o2)["politicas"]["C2"] if rc == 0 else {}
    ok("DIAG · --escalera-c2 (OK en E1, 8 de 10): carga la política de conjunto_E1 (k 8, n 10)",
       rc == 0 and q.get("k") == 8 and q.get("n") == 10 and "conjunto_E1" in q.get("ruta", ""), (rc, e[-200:]))
    esc_p = E_real / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"
    rc, o2, e = corre("%s -B %s --vista %s --escalera-c2 %s" % (PY, DIAG, vista, esc_p), env=env)
    ok("DIAG · --escalera-c2 con una escalera en PENDIENTE_E1 → se niega (no hay política vigente)",
       rc != 0 and "no está en OK" in e, e[-200:])
    rc, o, e = corre("%s -B %s --vista %s --c2 %s --sha256-c2 %s" % (PY, DIAG, vista, pol, "0" * 64), env=env)
    ok("DIAG · sha de la política que no casa → se niega", rc != 0 and "sha256" in e, e[-200:])
    rc, o, e = corre("%s -B %s --vista %s --c2 %s --sha256-c2 %s" % (PY, DIAG, vista, pol, sha(pol)))
    ok("DIAG · una vista que no es la D3 admitida (sin C2_VISTAS_SINTETICAS) → se niega sin leerla", rc != 0
       and "vetada" in e, e[-200:])


def main():
    global AL, D, V, MODELO_ID, LANZA
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", default=MC.ALIAS_POR_DEFECTO)
    a = ap.parse_args()
    AL = a.alias
    D = MC.dir_alias(AL)
    V = MC.lee_variantes(D)
    MODELO_ID = V["modelo"]
    LANZA = EO.lanzador(D, AL)
    hh = hora("+%Y%m%d_%H%M%S")
    W = D / ("ensayo_seco_" + hh)
    W.mkdir()
    S = Path("/Users/adrianlendinezibanez/Documents/_agentes/mantle_c2c3_sint_2026-11-28") / ("sint_%s_%s" % (hh, AL))
    antes = estado_real(W)
    guiones0, lanzador0 = EM.tabla(sorted(AQUI.glob("*.py"))), EM.tabla([LANZA])
    ok("antes: ninguna variable de AWS ni de Bedrock en el entorno del ensayo",
       not any(k.startswith("AWS_") for k in os.environ), sorted(k for k in os.environ if k.startswith("AWS_")))
    ok("antes: el alias %s (%s) está preparado; en su carpeta %s (el ensayo no escribe ahí: se comprueba al final)"
       % (AL, MODELO_ID, "YA hay algo real hecho" if EM.hay_real(D) else "no hay nada real hecho (ni real/ ni logs/)"),
       LANZA.is_file() and len(V["variantes"]) == 8)
    preparacion(W)
    ordenes_escritas()
    # --- el arnés de verdad, en modo REAL, acepta las 5 configuraciones por llamada (se construye; NO se llama)
    sys.path.insert(0, str(F / "llm"))
    import corre_llm as C                                            # noqa: E402
    spec = importlib.util.spec_from_file_location("arnes_api_ensayo", str(MC.ARNES))
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    for n in ("pleno", "minimo"):
        X = W / ("arnes_real_sin_llamar_" + n)
        cfgs = C.configs_por_llamada(cfg(n)[0], X)
        arneses = [A.Arnes(str(f), str(X / "transporte_construccion.jsonl"), modo="real", sha256_config_esperado=sha(f))
                   for f in cfgs]
        ok("arnés en modo REAL · «%s»: las 5 configuraciones por llamada pasan PH-20/21/23 (sin semilla, url https del "
           "punto bedrock-mantle, reintentos 0): construido, sin llamar" % n,
           len(arneses) == 5 and all(x.c["url"] == MC.URL_MANTLE and x.c["modelo"] == MODELO_ID
                                     and "seed" not in x.c["decodificacion"] and x.c["reintentos"] == 0 for x in arneses)
           and all(json.loads(f.read_text()).get("decodificacion") == V["variantes"][n]["decodificacion"] for f in cfgs))
    try:
        A.Arnes(str(cfg()[0]), str(W / "t2.jsonl"), modo="real", sha256_config_esperado="0" * 64)
        mal = None
    except A.ArnesError as x:
        mal = x
    ok("arnés en modo REAL: con otro sha anclado se niega (PH-23)", isinstance(mal, A.ConfigInvalida), mal)
    # --- datos sintéticos (fuera de la recogida) y servidor falso
    r = subprocess.run([PY, "-B", str(SINT_PY), str(S)], capture_output=True, text=True)
    ok("sintético: sintetico.py en %s" % S, r.returncode == 0, r.stderr[-200:])
    P = W / "preps_sinteticas"
    prep2, prep3 = P / "prep_C2_sint", P / "prep_C3_sint"
    sint = {"C2_VISTAS_SINTETICAS": str(S)}
    rc, o, e = corre("%s -B %s prepara-c2 --vista %s --validacion %s --salida %s" % (
        PY, MC.CORRE_LLM, S / "vista_D2-A.jsonl", S / "vista_D3.jsonl", prep2), env=sint)
    ok("SINT · prepara-c2 con las vistas sintéticas (el manifiesto lo apunta: vistas_sinteticas)", rc == 0 and
       json.loads((prep2 / "manifiesto.json").read_text()).get("vistas_sinteticas") == str(S), e[-200:])
    rc, o, e = corre("%s -B %s prepara-c3 --ccm %s --salida %s" % (PY, MC.CORRE_LLM, S / "ccm_sintetico.json", prep3))
    ok("SINT · prepara-c3 con el mapa sintético", rc == 0, e[-200:])
    resp = lambda cond, sub: [(S / ("respuestas_%s" % cond) / sub / ("llamada_%d.txt" % k)).read_text() for k in range(1, 6)]
    srv_dir = W / "servidor"
    proc, puerto = arranca_servidor(srv_dir)
    try:
        E_real = recorrido_real(W, puerto, srv_dir)
        # --- C2 sintética: consenso en E0
        E2, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C2_E0", "C2", prep2, resp("C2", "consenso"))
        e8 = json.loads((E2 / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
        v = ultima_json(sal["5"][1])
        ok("SINT_C2_E0 · 5 válidas y escalera OK tras E0 (4 de 5)", v.get("validas") == [1, 2, 3, 4, 5]
           and e8["veredicto"] == "OK", (v, e8["veredicto"]))
        f6 = (E2 / "logs" / "consenso_C2_E0_salida.txt").read_text()            # sintético: se puede abrir
        ok("SINT_C2_E0 · el resumen de consenso (estados y aceptados de D3 y de la rejilla) está en el fichero, no en pantalla",
           "\"aceptados\"" in f6 and "\"D3\"" in f6, f6[-300:])
        ok("SINT_C2_E0 · 4b: los tokens de E0 sin nada de las respuestas (ni «cross_when» ni «abort_when»)",
           sal["4b"][0] == 0 and "cross_when" not in sal["4b"][1] and "abort_when" not in sal["4b"][1]
           and json.loads(sal["4b"][1])["total"]["razonamiento"] == 5 * 1500, sal["4b"][1][-200:])
        # --- C2 sintética: E0 con 3 válidas → E1 → 8 de 10
        E2b, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C2_E1", "C2", prep2, resp("C2", "tres_validas"),
                                  resp("C2", "consenso"))
        e8 = json.loads((E2b / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
        e13 = json.loads((E2b / "real" / "C2" / "escalera_C2_E1" / "ESCALERA_C2.json").read_text())
        ok("SINT_C2_E1 · E0 con 3 válidas → PENDIENTE_E1; E1 → 8 de 10 → OK, «sin semilla»",
           e8["veredicto"] == "PENDIENTE_E1" and e13["veredicto"] == "OK"
           and (e13.get("semillas") or {}).get("modo") == "sin semilla", (e8["veredicto"], e13["veredicto"]))
        # --- C3 sintética (regla A): 5 recortadas → OK; y 3 + 2 rechazadas → E1 → OK
        caja = resp("C3", "recorte_consenso")
        E3, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C3_E0", "C3", prep3, caja)
        v = ultima_json(sal["5"][1])
        e8 = json.loads((E3 / "real" / "C3" / "escalera_C3" / "ESCALERA_C3.json").read_text())
        ok("SINT_C3_E0 · 5 válidas recortadas («N de M», N > 0) y escalera OK tras E0",
           v.get("validas") == [1, 2, 3, 4, 5] and all(r and not r.startswith("0 de") for r in v.get("recorte", []))
           and e8["veredicto"] == "OK", (v, e8["veredicto"]))
        nc = (S / "respuestas_C3" / "malas" / "NO_CONEXA.txt").read_text()
        hol = (S / "respuestas_C3" / "malas" / "HOLGURA.txt").read_text()
        E3b, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C3_E1", "C3", prep3, [caja[0], nc, caja[1], hol, caja[2]], caja)
        v = ultima_json(sal["5"][1])
        e13 = json.loads((E3b / "real" / "C3" / "escalera_C3_E1" / "ESCALERA_C3.json").read_text())
        ok("SINT_C3_E1 · E0: OK, NO_CONEXA, OK, HOLGURA, OK → PENDIENTE_E1; E1 → 8 de 10 → OK",
           v.get("codigos") == ["OK", "NO_CONEXA", "OK", "HOLGURA", "OK"] and e13["veredicto"] == "OK",
           (v.get("codigos"), e13["veredicto"]))
        transporte_E0(W, puerto, srv_dir, S, prep2, resp, E2b / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json")
        transporte_E1(W, puerto, srv_dir, S, prep2, resp)
        transporte_E0_y_E1(W, puerto, srv_dir, S, prep2, resp)
        transporte_C3(W, puerto, srv_dir, S, prep3, resp)
        E_rt = real_transporte(W, puerto, srv_dir)
        arnes_reintentos(W, puerto, srv_dir)
        sondas_que_paran(W, puerto, srv_dir)
        niveles(W, puerto, srv_dir, S, prep2, resp)
        formas(W, puerto, srv_dir)
        modelo_estricto(W, puerto, srv_dir, S, prep2, resp)
        palabras_sin_shell(W, puerto, srv_dir)
        reuso_y_cerrojo(W, puerto, srv_dir)
        sello_un_solo_uso(W, puerto, srv_dir)
        precio(W, puerto, srv_dir)
        presupuesto(W, puerto)
        presupuesto_hoy(W, puerto)
        puertas_ensayo(W, puerto, srv_dir, E2, prep2, S)
        anclas(W, puerto, srv_dir)
        puertas_real(W, E_real, prep2, E_rt)
        diag(W, S, E2, E2b, E_real)
        ok("servidor falso: la cola quedó vacía (ninguna respuesta preparada sin pedir, ninguna llamada de más)",
           not list((srv_dir / "cola").glob("*.json")) and not any(
               json.loads(x).get("cuerpo") is None for x in (srv_dir / "peticiones.jsonl").read_text().splitlines()))
    finally:
        proc.terminate(); proc.wait()
    despues = estado_real(W)
    distintas = sorted(k for k in antes if antes[k] != despues.get(k))
    ok("después: con_bedrock.sh, tope.json, la fuente del precio y gasto.jsonl reales con el mismo sha que al empezar (el "
       "libro, con sus %d fila(s): no se ha añadido ninguna); c2c3_terra (real, logs, config, guiones y sus ficheros "
       "sueltos), las carpetas de los alias (salvo este ensayo) y los guiones, igual que al empezar (nombres, tamaños y "
       "fechas); y ningún cerrojo en c2c3_mantle" % despues["gasto.jsonl_filas"], antes == despues, distintas)
    ok("después: los guiones y el lanzador de %s tienen el mismo sha que al empezar el ensayo" % AL,
       guiones0 == EM.tabla(sorted(AQUI.glob("*.py"))) and lanzador0 == EM.tabla([LANZA]))
    n = sum(x["pasa"] for x in RES)
    (W / "RESULTADO.json").write_text(json.dumps({
        "alias": AL, "modelo": MODELO_ID, "hecho": hora(), "pasan": n, "total": len(RES),
        "guiones": guiones0, "lanzador": lanzador0, "variantes": {k: x["sha256"] for k, x in V["variantes"].items()},
        "medidas": EXTRA,
        "estado_real": {k: despues[k] for k in ("con_bedrock.sh", "tope.json", "fuente_precio", "gasto.jsonl",
                                                "gasto.jsonl_filas")},
        "pruebas": RES}, indent=1, ensure_ascii=False) + "\n")
    print("%d de %d · %s" % (n, len(RES), W))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
