#!/usr/bin/env python3
"""Ensayo EN SECO, de punta a punta y sin red, de ordenes_C2_terra.txt y ordenes_C3_terra.txt · 28-nov-2026.

Nada sale de esta máquina: ni Bedrock, ni AWS, ni el Llavero, ni ningún modelo. Corre las MISMAS órdenes (las genera
escribe_ordenes_terra.ordenes con otra carpeta base) con el MISMO lanzador corre_terra.py en su modo de ensayo
(TERRA_ENSAYO=DIR): con_bedrock.sh es una COPIA (su propio tope.json, su propio gasto.jsonl, y en lugar de la generación de
la clave con el Llavero un token falso; se comprueba que el resto del guion es idéntico byte a byte, la caducidad N+1 h
incluida), la configuración es la anclada con url 127.0.0.1 y marca_prueba (se comprueba campo a campo), y el arnés de
verdad habla con servidor_falso_terra.py, que tiene la forma del punto OpenAI-compatible de Bedrock para Terra (Exp. 1).
Recorridos:
  · REAL: preparaciones REALES (prep_C2_v2, prep_C3_recorte) y respuestas inválidas POR FORMA (nada se compara con D2-A,
    D3 ni el mapa): sonda → C2 E0 → C3 E0 → C2 E1 → C3 E1, en ese orden, sobre UN libro con el tope de 20 $: el C3 E1 no
    cabe (se niega sin reservar ni llamar); con el tope de la copia subido a 30 $ (lo que haría el sí de Adrián) pasa.
  · SINT_C2_E0 / SINT_C2_E1 / SINT_C3_E0 / SINT_C3_E1: datos SINTÉTICOS (llm/pruebas/sintetico.py, fuera de la recogida):
    consenso en E0; o PENDIENTE_E1 → E1 → 8 de 10 → OK. De éstos sí se abren las salidas: todo es inventado.
  · TRANSPORTE (E0): la llamada 2 con la conexión cerrada → ERROR_CONEXION con UNA petición (reintentos 0) →
    REPETIR_TANDA_TRANSPORTE → 8T1–8T6 (otro sí, otra reserva de 5) → OK. Con sus puertas («repite» mal usado, sí reusado).
  · TRANSPORTE_E1: E0 con 3 válidas → PENDIENTE_E1 → E1 con un HTTP 500 → REPETIR (tanda 2) → 13T1–13T5 → OK.
  · TRANSPORTE_E0_E1: la repetición de E0 da PENDIENTE_E1 → 9–12 → la «13 tras 8T» → OK. TRANSPORTE_C3: las 8T de C3.
  · REAL_TRANSPORTE: con la preparación real, una caída de conexión → REPETIR (la usa el centinela para «repite» en real).
  · ARNÉS: la misma caída de conexión con reintentos 0 (una petición) y con el 1 de antes (dos peticiones).
  · SONDAS que se paran: HTTP 400, modelo devuelto distinto, marcas de razonamiento fuera del bloque.
  · PALABRAS: las de Adrián con $, ${…}, $(…), acento grave, comillas, barras, «;», varias líneas… llegan tal cual (bash y
    zsh) y no se ejecuta nada; la forma de antes (printf) sí ejecutaba. Desde fichero también. No se pisa una autorización.
  · REUSO y CERROJO: una autorización cuyo sha256 ya está en gasto.jsonl se rechaza (también copiada, y con la forma de
    fila de antes); con otra orden de corre_terra en marcha, también.
  · PRECIO: la 2c y corre_terra paran si el pesimista de tope.json baja de la fuente del Exp. 1 (o la fuente no es la
    anclada, o no cabe en el tramo, o la salida reservada baja de 65 536).
  · PRESUPUESTO: el plan con una repetición por transporte contada.
  · PUERTAS en modo ensayo (plantilla vacía, sí vacío, otro paso, otro sha, hora vieja o futura, carpeta que ya existe,
    LLM_SEMILLA_BASE_C3, E1 sin PENDIENTE_E1) y la copia de con_bedrock.sh sola (diff, reserva, tope, caducidad, uso).
  · PUERTAS en modo REAL con un CENTINELA en lugar de con_bedrock.sh (corre_terra importado y su ruta cambiada antes de
    main(): si una puerta fallara, lo que se ejecutaría es el centinela, que sólo apunta sus argumentos).
  · diag_D3.py sobre una D3 SINTÉTICA: con la política C2 de gpt-oss (12d98421…), la C3 de gpt-oss (006f391d…) y la C2
    del ensayo (contrastada con las decisiones que escribe corre_llm sobre la misma D3 sintética).
28-nov 17:3x, PUNTO BEDROCK-MANTLE (MANTLE_TERRA.md; copia de antes: ensayo_seco_terra.py.antes_20261128u):
  · la configuración anclada es la de mantle (url …bedrock-mantle.us-east-1.api.aws/v1/chat/completions, id
    openai.gpt-5.6-terra); el servidor falso sirve /v1/chat/completions y la ruta de antes da 404; la configuración de
    antes (dc2edb3d…, bedrock-runtime con el perfil global) y una autorización que la nombre se rechazan;
  · MODELO: qué acepta la sonda como «modelo devuelto» (el id exacto, o el mismo modelo con otra forma) y qué no (otro
    modelo, ninguno); y que E0 no se rompe si el punto devuelve el modelo con otra forma (MANTLE_OTRA_FORMA);
  · HUELLA: la autorización de un solo uso, reforzada: el motivo del libro lleva la huella (Sí + Hora + Clave sin
    espacios) y el sello (Hora + Clave), y una copia con un byte cambiado de una autorización ya usada se rechaza; también
    una copia cambiada de la de la sonda de las 17:06, cuya fila es de antes de las huellas;
  · PRESUPUESTO_HOY: el plan con el libro como está hoy (una fila: la sonda rechazada de las 17:06, 1,043 $).
Al final: con_bedrock.sh, tope.json, la fuente del precio y gasto.jsonl reales con el mismo sha que al empezar (el libro
real ya tiene la fila de la sonda de las 17:06: no se toca), y c2c3_terra/real y c2c3_terra/logs igual que al empezar
(nombres, tamaños y fechas; no se abre ningún fichero de ahí salvo la autorización y el sonda.json de la sonda rechazada).
  ensayo_seco_terra.py          → c2c3_terra/ensayo_seco_<fecha>/RESULTADO.json
Copia de antes de los arreglos del 28-nov por la tarde (ARREGLOS_TERRA.md): ensayo_seco_terra.py.antes_20261128t.
"""
import contextlib, datetime, fcntl, hashlib, io, json, os, shutil, socket, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import escribe_ordenes_terra as EO  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402
import compara_precio as CP  # noqa: E402
import corre_terra as CT  # noqa: E402

PY = "/usr/bin/python3"
TERRA, V2, F = EO.TERRA, EO.V2, EO.F
CB_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
SINT_PY = F / "llm" / "pruebas" / "sintetico.py"
SERVIDOR = AQUI / "servidor_falso_terra.py"
LANZA, DIAG = AQUI / "corre_terra.py", AQUI / "diag_D3.py"
PALABRAS_SECO = "PRUEBA EN SECO (no es un sí de Adrián)"
MODELO_ID = "openai.gpt-5.6-terra"                    # el id del punto bedrock-mantle (el de la configuración anclada)
RUTA_MANTLE, RUTA_RUNTIME = "/v1/chat/completions", "/openai/v1/chat/completions"
URL_MANTLE = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
SHA_RUNTIME = "dc2edb3dc1ce256585e5f603a41538d4631ea029c6d510f1dac31a469e5cac33"    # la config de la sonda de las 17:06
AUT_FALLIDA = TERRA / "real" / "C2" / "AUTORIZACION_sonda_fallida_1.txt"            # la de la sonda rechazada (17:06)
SONDA_FALLIDA = TERRA / "real" / "C2" / "sonda_fallida_1" / "sonda.json"
POL_C2_GPTOSS = (V2 / "c2c3_local" / "real" / "C2" / "corridas" / "C2_E0" / "politica_consenso_C2.json",
                 "12d984210764d94919e13c7a1f0be90b4d55a5611fecc3f1be5572e0652d67cf")
POL_C3_GPTOSS = (V2 / "c2c3_local" / "recorte_C3" / "real" / "C3" / "corridas" / "C3_E0" / "politica_consenso_C3.json",
                 "006f391dc24fb25c4ffb91ec2600f1edfa273e177eb24c8b06e10bb2e4942735")
RECUENTOS = ("jaccard", "celdas_region_por_llamada", "n_region", "n_robusta", "n_acepta", "n_aborta",
             "componentes_antes", "aceptados", "\"estados\"", "rejillas")
QUITAR = ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3", "TERRA_ENSAYO", "C2_VISTAS_SINTETICAS")
RES = []
N_COLA = [0]


def ok(nombre, cond, detalle=None):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": None if cond else str(detalle)[:600]})
    print(("PASA   " if cond else "FALLA  ") + nombre + ("" if cond else "  · %s" % str(detalle)[:400]), flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora(fmt="+%Y-%m-%d %H:%M:%S %Z"):
    return subprocess.run(["date", fmt], capture_output=True, text=True).stdout.strip()


def _metadatos(d):
    """Nombres, tamaños y fechas de lo que hay bajo d (c2c3_terra/real o c2c3_terra/logs): no se abre ningún fichero."""
    out = []
    for raiz, dirs, fichs in os.walk(d):
        dirs.sort()
        for x in sorted(fichs):
            st = os.stat(os.path.join(raiz, x))
            out.append([os.path.relpath(os.path.join(raiz, x), d), st.st_size, st.st_mtime_ns])
    return out


def estado_real():
    g = CB_REAL / "gasto.jsonl"
    return {"con_bedrock.sh": sha(CB_REAL / "con_bedrock.sh"), "tope.json": sha(CB_REAL / "tope.json"),
            "fuente_precio": sha(CP.FUENTE),
            "gasto.jsonl": sha(g) if g.exists() else None,
            "gasto.jsonl_filas": len([x for x in g.read_text(encoding="utf-8").splitlines() if x.strip()]) if g.exists() else 0,
            "c2c3_terra/real": _metadatos(TERRA / "real"), "c2c3_terra/logs": _metadatos(TERRA / "logs")}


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
    medio = ("# COPIA DE ENSAYO (ensayo_seco_terra.py): sin Llavero y sin AWS; un token FALSO, sólo para el servidor falso de "
             "127.0.0.1. La caducidad que se habría pedido (HORAS) se le pasa a la orden para comprobarla.\n"
             "AWS_BEARER_TOKEN_BEDROCK=\"%s\"\nexport TERRA_ENSAYO_HORAS_CLAVE=\"$HORAS\"\n" % FALSO + FIN)
    nuevo = src[:i] + medio + src[j:]
    d = Path(dest) / "con_bedrock_copia"
    d.mkdir(parents=True)
    (d / "con_bedrock.sh").write_text(nuevo)
    os.chmod(d / "con_bedrock.sh", 0o755)
    t = json.loads((CB_REAL / "tope.json").read_text())
    if tope_usd is not None:
        t["tope_usd"] = tope_usd
    t["_ensayo"] = "COPIA del ensayo en seco de Terra: no es el tope real"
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
    cfg = json.loads(EO.CONFIG.read_text())
    cfg["url"] = "http://127.0.0.1:%d%s" % (puerto, RUTA_MANTLE)
    cfg["marca_prueba"] = "ENSAYO_TERRA_SIN_RED (servidor_falso_terra.py en 127.0.0.1; no es Bedrock)"
    cfg["_ensayo"] = "configuración anclada con url local y marca de prueba, para el ensayo en seco"
    (E / "config_prueba.json").write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n")
    return E, info


def arranca_servidor(D):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    D.mkdir(parents=True)
    proc = subprocess.Popen([PY, "-B", str(SERVIDOR), str(D), str(p)])
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", p), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    return proc, p


def encola(D, items):
    (D / "cola").mkdir(exist_ok=True)
    for it in items:
        N_COLA[0] += 1
        (D / "cola" / ("%05d.json" % N_COLA[0])).write_text(json.dumps(it))


def peticiones(D):
    f = D / "peticiones.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def libro(E):
    f = E / "con_bedrock_copia" / "gasto.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def ordenes_de(cond, E, prep=None, base_c2=None):
    L, _ = EO.ordenes(cond, base=E / "real" / cond, prep=prep, logs=E / "logs", base_c2=base_c2 or (E / "real" / "C2"))
    return {n: (t, cmd.replace("PALABRAS_DE_ADRIAN", PALABRAS_SECO), kind) for n, t, cmd, kind in L}


def respuesta(content, rt=1500, **kw):
    return dict({"content": content, "http": 200, "reasoning_tokens": rt}, **kw)


SONDA_OK = respuesta('{"ok": true}', rt=38)
MALAS = ["not json", '{"a": 1}', "[]", "not json", '{"policy": "x"}']


def flujo(E, nombre, cond, por, numeros, env=None, esperado=None, cola=None, srv=None):
    """Corre las órdenes `numeros` (encolando antes de cada orden que llama lo que diga `cola`). → {n: (rc, out, err)}."""
    salidas = {}
    for n in numeros:
        if cola and n in cola:
            encola(srv, cola[n])
        rc, o, e = corre(por[n][1], env=dict(env or {}, TERRA_ENSAYO=str(E)), salida=E / ("salida_%s_%s.txt" % (cond, n)))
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
    """La orden `cmd` tiene que salir 3 con `palabra` en stderr, sin reservar, sin llamar y sin crear `salida`."""
    n_p, n_l = len(peticiones(srv)), len(libro(E))
    rc, o, e = corre(cmd, env=dict(env or {}, TERRA_ENSAYO=str(E)))
    ok("%s → rc 3 sin reservar, sin llamar%s" % (nombre, " y sin crear la carpeta" if salida else ""),
       rc == 3 and palabra in e and len(peticiones(srv)) == n_p and len(libro(E)) == n_l
       and not (salida and Path(salida).exists()), (rc, e[-300:]))
    return rc, o, e


# ---------------------------------------------------------------- recorridos
def recorrido_real(W, puerto, srv):
    E, _ = escenario(W, "REAL", puerto)
    C2, C3 = ordenes_de("C2", E), ordenes_de("C3", E)
    m = [respuesta(x) for x in MALAS]
    p0 = len(peticiones(srv))
    s2 = flujo(E, "REAL", "C2", C2, ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"],
               cola={"2": [SONDA_OK], "4": m}, srv=srv)
    s = json.loads((E / "real" / "C2" / "sonda" / "sonda.json").read_text())
    ok("REAL · sonda: pasa; canal «no_observable_declarado»; modelo devuelto = el id de mantle (regla «exacto»); finish "
       "stop; forma sin_razonamiento",
       s.get("pasa") and s["comprobaciones"]["canal_congelado"] == "no_observable_declarado"
       and s["modelo_devuelto"] == MODELO_ID == s["modelo_configurado"] and s["modelo_coincide"] is True
       and s["comprobaciones"]["modelo_aceptado"] is True and s["modelo_regla"] == "exacto"
       and "modelo_coincide" not in s["comprobaciones"] and s["separacion"]["forma"] == "sin_razonamiento",
       s.get("comprobaciones"))
    ok("REAL · sonda: un solo intento (reintentos 0)", s.get("intentos") == 1, s.get("intentos"))
    t = json.loads(s2["2b"][1])
    ok("REAL · 2b: tokens de la sonda leídos del transporte (razonamiento 38) y sin el texto de la respuesta",
       t["llamadas"][0]["tokens"]["razonamiento"] == 38 and t["llamadas"][0]["estado"] == "OK" and '"ok": true' not in s2["2b"][1]
       and (E / "real" / "C2" / "tokens" / "tokens_sonda.json").is_file(), s2["2b"][1][-300:])
    ok("REAL · 2c: el precio pesimista de la copia cubre la fuente y lo dice («no está comprobado»)",
       "PASA" in s2["2c"][1] and "no está comprobado" in s2["2c"][1], s2["2c"][1][-300:])
    c0 = E / "real" / "C2" / "corridas" / "C2_E0"
    info = json.loads((c0 / "corrida.json").read_text())
    ok("REAL · C2 E0 · corrida.json: modo prueba (no pasa por real), 5 OK, sin semilla, config de prueba anclada",
       info["modo"] == "prueba" and info["estados"] == ["OK"] * 5 and info["semillas"] == [None] * 5
       and info["config_base"]["ruta"] == str(E / "config_prueba.json"), (info["modo"], info.get("estados"), info["semillas"]))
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
    ok("REAL · C2 · orden 13 → FALLIDA, «sin semilla», ids de llamada distintos", e13["veredicto"] == "FALLIDA"
       and (e13.get("semillas") or {}).get("modo") == "sin semilla", (e13["veredicto"], e13.get("semillas")))
    lib = libro(E)
    ok("REAL · libro de la copia tras sonda + C2 E0 + C3 E0 + C2 E1: 4 reservas (1, 5, 5, 5) = 16,69 $",
       [x["llamadas"] for x in lib] == [1, 5, 5, 5] and abs(sum(x["reserva_usd"] for x in lib) - 16 * 1.04304) < 0.01, lib)
    auts = [E / "real" / "C2" / "AUTORIZACION_sonda.txt", E / "real" / "C2" / "AUTORIZACION_E0.txt",
            E / "real" / "C3" / "AUTORIZACION_E0.txt", E / "real" / "C2" / "AUTORIZACION_E1.txt"]
    ok("REAL · cada fila del libro lleva el sha256 ENTERO de su autorización, y son las cuatro distintas",
       all(sha(a) in x["motivo"] for a, x in zip(auts, lib)) and len({sha(a) for a in auts}) == 4,
       [x["motivo"][:120] for x in lib])
    hs = [CA.huellas(a) for a in auts]
    ok("REAL · cada fila del libro lleva además la huella (Sí + Hora + Clave sin espacios) y el sello (Hora + Clave) de su "
       "autorización, y son distintos en las cuatro",
       all(("· huella %s · sello %s ·" % h) in x["motivo"] for h, x in zip(hs, lib)) and len({h[0] for h in hs}) == 4
       and len({h[1] for h in hs}) == 4 and all(len(y) == 64 for h in hs for y in h), [x["motivo"][-260:] for x in lib])
    n_antes = len(peticiones(srv))
    s3b = flujo(E, "REAL", "C3", C3, ["9", "10"], esperado={"10": 3}, srv=srv)
    ok("REAL · C3 E1 con 20 $: NO CABE → corre_terra se niega (rc 3) sin reservar, sin llamar y sin crear la corrida",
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
    m_sonda = json.loads(EO.V2.joinpath("c2_preparado", "sonda", "mensajes_sonda.json").read_text())
    m_c2 = json.loads((EO.CONDS["C2"]["prep"] / "mensajes.json").read_text())
    m_c3 = json.loads((EO.CONDS["C3"]["prep"] / "mensajes.json").read_text())
    esperados = [m_sonda] + [m_c2] * 5 + [m_c3] * 5 + [m_c2] * 5 + [m_c3] * 5
    cuerpo_ok = all(p["cuerpo"].get("model") == MODELO_ID and p["cuerpo"].get("max_completion_tokens") == 65536
                    and "max_tokens" not in p["cuerpo"] and p["cuerpo"].get("temperature") == 1.0
                    and p["cuerpo"].get("top_p") == 1.0 and p["cuerpo"].get("reasoning_effort") == "high"
                    and "seed" not in p["cuerpo"] and set(p["cuerpo"]) == {"model", "messages", "max_completion_tokens",
                                                                          "temperature", "top_p", "reasoning_effort"}
                    and p["con_authorization"] and p["authorization_bearer"] and p["ruta"] == RUTA_MANTLE
                    for p in pet)
    ok("REAL · 21 peticiones, todas a la ruta de mantle (/v1/chat/completions) con el cuerpo de la config anclada (model "
       "openai.gpt-5.6-terra, max_completion_tokens 65536, temperature 1, top_p 1, reasoning_effort high, sin seed ni "
       "max_tokens, nada más) y Authorization Bearer",
       len(pet) == 21 and cuerpo_ok, (len(pet), [sorted(p["cuerpo"]) for p in pet[:1]]))
    ok("REAL · los mensajes enviados son IDÉNTICOS a mensajes.json de la preparación (sonda, C2 = prep_C2_v2 fdb7dd9e…, "
       "C3 = prep_C3_recorte 574ccf37…) en las 21",
       len(pet) == 21 and all(p["cuerpo"]["messages"] == e for p, e in zip(pet, esperados)))
    sin_recuentos("REAL", dict(**{"C2_" + k: v for k, v in s2.items()}, **{"C3_" + k: v for k, v in s3.items()},
                               **{"C2b_" + k: v for k, v in s2b.items()}, **{"C3c_" + k: v for k, v in s3c.items()}))
    return E


def recorrido_sint(W, puerto, srv, S, nombre, cond, prep, E0, E1=None, base_c2=None):
    E, _ = escenario(W, nombre, puerto)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de(cond, E, prep=prep, base_c2=base_c2)
    nums = ["0", "1", "2", "2b", "2c", "3", "4", "4b", "5", "6", "7", "8"]
    cola = {"2": [SONDA_OK], "4": [respuesta(x) for x in E0]} if cond == "C2" else {"4": [respuesta(x) for x in E0]}
    if E1:
        nums += ["9", "10", "10b", "11", "12", "13"]
        cola["10"] = [respuesta(x) for x in E1]
    sal = flujo(E, nombre, cond, por, nums, env=env, cola=cola, srv=srv)
    orden_a_fichero_sola(nombre, cond, sal, E)
    sin_recuentos(nombre, sal)
    return E, sal


def transporte_E0(W, puerto, srv, S, prep2, resp, esc_pendiente):
    """Punto 1: con reintentos 0, una caída de conexión es UNA petición, la tanda pasa a REPETIR_TANDA_TRANSPORTE y la
    repetición (8T1–8T6) va con su propio sí y su propia reserva."""
    Et, _ = escenario(W, "TRANSPORTE", puerto)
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
    envE = dict(env, TERRA_ENSAYO=str(Et))
    rc, o, e = corre(por["8T1"][1], env=envE)
    aut_rep = base / "AUTORIZACION_E0_rep1.txt"
    ok("TRANSPORTE · 8T1 escribe la autorización de la repetición con «Clave: terra·C2·E0·rep1»",
       rc == 0 and "Clave: terra·C2·E0·rep1" in aut_rep.read_text().splitlines(), (rc, e[-200:]))
    otra = base / "AUTORIZACION_E0_otra.txt"
    corre("%s %s --cond C2 --paso E0 --salida %s <<'X'\n%s · otra\nX" % (EO.PY_LANZA, EO.ESCRIBE_AUT, otra, PALABRAS_SECO),
          env=envE)
    cor = base / "corridas"
    L = "%s %s" % (EO.PY_LANZA, LANZA)
    tail = "%s %s" % (EO.CONFIG, EO.SHA_CONFIG)
    niega("TRANSPORTE · «llama» a C2_E0_rep1 (E0 sólo va a C2_E0; la repetición, con «repite»)", Et, srv,
          "%s llama C2 %s %s %s %s" % (L, prep2, cor / "C2_E0_rep1", tail, aut_rep), "C2_E0", cor / "C2_E0_rep1", env)
    niega("TRANSPORTE · «repite» a C2_E0_rep2 cuando la escalera sólo juzgó C2_E0", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc, cor / "C2_E0_rep2", tail, aut_rep), "repetición 2",
          cor / "C2_E0_rep2", env)
    niega("TRANSPORTE · «repite» con una autorización de E0 (no de E0·rep1)", Et, srv,
          "%s repite C2 %s %s %s %s %s" % (L, prep2, esc, cor / "C2_E0_rep1", tail, otra), "terra·C2·E0·rep1",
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
    s1 = flujo(Et, "TRANSPORTE_E1", "C2", por, ["13T1"], env=env, srv=srv)
    niega("TRANSPORTE_E1 · «tanda2» a C2_E1 otra vez con la escalera en REPETIR de la tanda 2 (va a C2_E1_rep1)", Et, srv,
          "%s %s tanda2 C2 %s %s %s %s %s %s" % (EO.PY_LANZA, LANZA, prep2, esc1, base / "corridas" / "C2_E1",
                                                  EO.CONFIG, EO.SHA_CONFIG, base / "AUTORIZACION_E1_rep1.txt"),
          "C2_E1_rep1", None, env)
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


def transporte_C3(W, puerto, srv, S, prep3, resp, base_c2):
    """Las órdenes 8T de C3 (consenso de la repetición a su propio fichero, regla A sin tocar)."""
    Et, _ = escenario(W, "TRANSPORTE_C3", puerto)
    por = ordenes_de("C3", Et, prep=prep3, base_c2=base_c2)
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
    """La diferencia medida entre reintentos 0 (hoy) y 1 (antes): una caída de conexión, cuántas peticiones."""
    D = W / "arnes_reintentos"
    D.mkdir()
    c = json.loads(EO.CONFIG.read_text())
    c.update(url="http://127.0.0.1:%d%s" % (puerto, RUTA_MANTLE),
             marca_prueba="ENSAYO_TERRA_SIN_RED (servidor_falso_terra.py en 127.0.0.1; no es Bedrock)")
    (D / "cfg_reintentos_0.json").write_text(json.dumps(c, indent=1, ensure_ascii=False))
    (D / "cfg_ruta_de_antes.json").write_text(json.dumps(dict(c, url="http://127.0.0.1:%d%s" % (puerto, RUTA_RUNTIME)),
                                                         indent=1, ensure_ascii=False))
    (D / "cfg_reintentos_1_como_antes.json").write_text(json.dumps(dict(c, reintentos=1, pausa_reintento_s=0), indent=1,
                                                                   ensure_ascii=False))
    prog = ("import sys, json; sys.path.insert(0, %r); import arnes_api as A; "
            "a = A.Arnes(sys.argv[1], sys.argv[2], modo='prueba'); "
            "r = a.llama(mensajes=[{'role': 'user', 'content': 'ensayo'}]); "
            "print(json.dumps({'estado': r['estado'], 'intentos': r['intentos']}))" % str(EO.RAIZ / "arnes"))
    for nombre, n_cola, esperado in (("cfg_reintentos_0.json", 1, 1), ("cfg_reintentos_1_como_antes.json", 2, 2)):
        encola(srv, [{"cierra": True}] * n_cola)
        p0 = len(peticiones(srv))
        r = subprocess.run([PY, "-B", "-c", prog, str(D / nombre), str(D / ("transporte_" + nombre + "l"))],
                           capture_output=True, text=True, env=entorno({"AWS_BEARER_TOKEN_BEDROCK": FALSO}))
        res = ultima_json(r.stdout)
        ok("ARNÉS · %s: una caída de conexión → ERROR_CONEXION con %d petición(es) HTTP%s" % (
            nombre, esperado, " (con una sola reserva: lo que se arregla)" if esperado == 2 else " (la reserva es exacta)"),
           res.get("estado") == "ERROR_CONEXION" and res.get("intentos") == esperado
           and len(peticiones(srv)) - p0 == esperado, (r.returncode, r.stderr[-300:], res, len(peticiones(srv)) - p0))
    p0, n_cola = len(peticiones(srv)), len(list((srv / "cola").glob("*.json")))
    prog2 = prog.replace("'intentos': r['intentos']", "'intentos': r['intentos'], 'http': r['estado_http']")
    r = subprocess.run([PY, "-B", "-c", prog2, str(D / "cfg_ruta_de_antes.json"), str(D / "transporte_ruta_de_antes.jsonl")],
                       capture_output=True, text=True, env=entorno({"AWS_BEARER_TOKEN_BEDROCK": FALSO}))
    res = ultima_json(r.stdout)
    ok("ARNÉS · la ruta de antes (/openai/v1/…, la de bedrock-runtime) en el servidor falso → HTTP 404 con una petición y sin "
       "gastar la cola: el ensayo corre por la ruta de mantle", res.get("estado") == "ERROR_HTTP" and res.get("http") == 404
       and len(peticiones(srv)) - p0 == 1 and peticiones(srv)[-1]["ruta"] == RUTA_RUNTIME
       and len(list((srv / "cola").glob("*.json"))) == n_cola, (r.returncode, r.stderr[-300:], res))


def sondas_que_paran(W, puerto, srv):
    for nombre, item, comprueba in (
            ("HTTP_400", {"http": 400, "error": "unsupported_parameter"},
             lambda s: s["estado"] == "ERROR_HTTP" and not s["comprobaciones"]["transporte_ok"]),
            ("MODELO_OTRO", respuesta('{"ok": true}', model="openai.gpt-5.6-terra-otra-version"),
             lambda s: s["modelo_coincide"] is False and s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo"
             and s["comprobaciones"]["transporte_ok"] and not s["comprobaciones"]["modelo_aceptado"]),
            ("MODELO_LUNA", respuesta('{"ok": true}', model="openai.gpt-5.6-luna"),
             lambda s: s["modelo_aceptado"] is False and s["modelo_regla"] == "otro_modelo"),
            ("SIN_MODEL", respuesta('{"ok": true}', sin_model=True),
             lambda s: s["modelo_devuelto"] == "NO_DEVUELTO" and s["modelo_aceptado"] is False
             and s["modelo_regla"] == "no_devuelto"),
            ("MARCAS", respuesta('Here: <reasoning>x</reasoning>{"ok": true}'),
             lambda s: s["separacion"]["estado"] == "RECHAZADA")):
        E, _ = escenario(W, "SONDA_" + nombre, puerto)
        C2 = ordenes_de("C2", E)
        flujo(E, "SONDA_" + nombre, "C2", C2, ["1", "2"], esperado={"2": 1}, cola={"2": [item]}, srv=srv)
        s = json.loads((E / "real" / "C2" / "sonda" / "sonda.json").read_text())
        ok("SONDA_%s · la sonda NO pasa (sale 1) y lo dice en sonda.json" % nombre, s.get("pasa") is False and comprueba(s),
           s.get("comprobaciones"))
        if nombre == "MARCAS":
            ok("SONDA_MARCAS · el lector no ve nada (llamada_1.txt vacío)",
               (E / "real" / "C2" / "sonda" / "llamada_1.txt").read_text() == "")
        C3 = ordenes_de("C3", E)
        rc, o, e = corre(C3["2"][1], env={"TERRA_ENSAYO": str(E)})
        ok("SONDA_%s · la orden 2 de C3 (comprueba la sonda) se niega" % nombre, rc != 0 and "NO" in e, (rc, e[-200:]))


def palabras_sin_shell(W, puerto, srv):
    """Punto 4: las palabras de Adrián (órdenes 1, 3, 9, 8T1 y 13T1) no pasan por el shell."""
    E, _ = escenario(W, "PALABRAS", puerto)
    C2 = ordenes_de("C2", E)
    env = {"TERRA_ENSAYO": str(E)}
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
           "ensayo)" % n, CA.comprueba(f, "C2", paso, EO.SHA_CONFIG, ensayo=True)[0]
           and not CA.comprueba(f, "C2", paso, EO.SHA_CONFIG)[0], CA.comprueba(f, "C2", paso, EO.SHA_CONFIG, ensayo=True))
    c = Z / "se_ejecuto_con_la_forma_de_antes"
    rc, o, e = corre("printf 'Sí de Adrián: «%%s»\\n' \"sí $(touch %s)\" > %s" % (c, Z / "forma_de_antes.txt"))
    ok("PALABRAS · la forma de antes (printf con las palabras entre comillas dobles) SÍ ejecutaba un $(…) de las palabras",
       c.exists(), (rc, e[-200:]))
    fp = Z / "palabras.txt"
    fp.write_text(raras + "\n")
    rc, o, e = corre("%s %s --cond C2 --paso E1 --salida %s --palabras-de %s" % (
        EO.PY_LANZA, EO.ESCRIBE_AUT, base / "AUTORIZACION_E1.txt", fp), env=env)
    si = [x for x in (base / "AUTORIZACION_E1.txt").read_text().splitlines() if x.startswith("Sí de Adrián:")]
    ok("PALABRAS · --palabras-de FICHERO (escrito sin shell): las mismas palabras, tal cual", rc == 0
       and si == ["Sí de Adrián: «%s»" % raras], (rc, e[-200:], si))
    cmd = C2["8T1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " primera línea\n\n   segunda línea  \nClave: terra·C2·E1")
    rc, o, e = corre(cmd, env=env)
    f = base / "AUTORIZACION_E0_rep1.txt"
    lineas = f.read_text().splitlines()
    ok("PALABRAS · un sí de varias líneas queda en UNA, unido con « / », y una «Clave:» dentro del sí no cuenta como línea",
       rc == 0 and [x for x in lineas if x.startswith("Sí de Adrián:")] == [
           "Sí de Adrián: «%s primera línea / segunda línea / Clave: terra·C2·E1»" % PALABRAS_SECO]
       and [x for x in lineas if x.startswith("Clave:")] == ["Clave: terra·C2·E0·rep1"] and "unidas" in o
       and CA.comprueba(f, "C2", "E0·rep1", EO.SHA_CONFIG, ensayo=True)[0]
       and not CA.comprueba(f, "C2", "E1", EO.SHA_CONFIG, ensayo=True)[0], (rc, lineas[:3], o[-200:]))
    h0 = sha(base / "AUTORIZACION_sonda.txt")
    rc, o, e = corre(C2["1"][1], env=env)
    ok("PALABRAS · repetir la orden 1 NO pisa la autorización: sale ≠ 0 («ya existe») y el fichero queda igual",
       rc != 0 and "ya existe" in e and sha(base / "AUTORIZACION_sonda.txt") == h0, (rc, e[-200:]))
    crudas, _ = EO.ordenes("C2", base=E / "real_sin_rellenar" / "C2", logs=E / "logs")
    crudas = {n: cmd for n, _, cmd, _ in crudas}
    rc1, _, e1 = corre(crudas["1"], env=env)
    niega("PALABRAS · la orden 1 tal cual (PALABRAS_DE_ADRIAN sin cambiar) y luego la 2", E, srv, crudas["2"],
          "PLANTILLA VACÍA", E / "real_sin_rellenar" / "C2" / "sonda")


def reuso_y_cerrojo(W, puerto, srv):
    """Punto 2: una autorización = una orden que llama. Y una sola orden de corre_terra a la vez."""
    E, _ = escenario(W, "REUSO", puerto)
    C2 = ordenes_de("C2", E)
    env = {"TERRA_ENSAYO": str(E)}
    base = E / "real" / "C2"
    aut = base / "AUTORIZACION_sonda.txt"
    flujo(E, "REUSO", "C2", C2, ["1", "2"], cola={"2": [SONDA_OK]}, srv=srv)
    h = sha(aut)
    lib = libro(E)
    ok("REUSO · la sonda apunta en gasto.jsonl el sha256 ENTERO de su autorización", len(lib) == 1 and h in lib[0]["motivo"],
       lib)
    (base / "sonda").rename(base / "sonda_fallida_1")
    niega("REUSO · repetir la sonda (carpeta renombrada) con la MISMA autorización → «YA USADA»", E, srv, C2["2"][1],
          "YA USADA", base / "sonda")
    copia = base / "AUTORIZACION_sonda_copia.txt"
    shutil.copy(aut, copia)
    niega("REUSO · la misma autorización copiada a otro fichero (mismo sha256) → «YA USADA»", E, srv,
          C2["2"][1].replace(str(aut), str(copia)), "YA USADA", base / "sonda")
    aut.rename(base / "AUTORIZACION_sonda_fallida_1.txt")
    time.sleep(1.2)                                   # otra hora: una autorización nueva tiene otro sello
    corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · segunda"), env=env)
    h2 = sha(aut)
    g = E / "con_bedrock_copia" / "gasto.jsonl"
    with open(g, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cuando": hora(), "llamadas": 1, "reserva_usd": 0.0,
                            "motivo": "Terra · C2 · sonda · 1 llamada(s) · autorización sha256 %s… · %s (fila del ensayo "
                                      "con la forma de antes)" % (h2[:12], hora())}, ensure_ascii=False) + "\n")
    niega("REUSO · una fila con la forma de antes (12 caracteres del sha256 y «…») también cuenta → «YA USADA»", E, srv,
          C2["2"][1], "YA USADA", base / "sonda")
    aut.rename(base / "AUTORIZACION_sonda_fallida_2.txt")
    time.sleep(1.2)
    corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · tercera"), env=env)
    bueno = g.read_bytes()
    g.write_bytes(bueno + b'{"motivo": "\xff\xfe no es UTF-8"}\n')
    n_p = len(peticiones(srv))
    rc, o, e = corre(C2["2"][1], env=env)
    ilegible = g.read_bytes()
    g.write_bytes(bueno)
    ok("REUSO · gasto.jsonl ilegible → rc 3 sin reservar (el libro no cambia), sin llamar y sin carpeta: sin libro no se "
       "sabe si ya se usó", rc == 3 and "no se lee" in e and ilegible == bueno + b'{"motivo": "\xff\xfe no es UTF-8"}\n'
       and len(peticiones(srv)) == n_p and not (base / "sonda").exists(), (rc, e[-250:]))
    (E / "logs").mkdir(exist_ok=True)
    with open(E / "logs" / CT.CERROJO, "a") as fc:
        fcntl.flock(fc, fcntl.LOCK_EX | fcntl.LOCK_NB)
        niega("CERROJO · con otra orden de corre_terra en marcha (cerrojo tomado) → no se lanza", E, srv, C2["2"][1],
              "otra orden de corre_terra.py en marcha", base / "sonda")
        fcntl.flock(fc, fcntl.LOCK_UN)
    s = flujo(E, "CERROJO", "C2", C2, ["2"], cola={"2": [SONDA_OK]}, srv=srv)
    ok("CERROJO · suelto el cerrojo, la misma orden (con su autorización sin usar) pasa y apunta su sha256",
       s["2"][0] == 0 and sha(aut) in libro(E)[-1]["motivo"], s["2"][2][-200:])


def precio(W, puerto, srv):
    """Punto 3: el precio pesimista frente a su fuente, en la 2c y dentro de corre_terra."""
    E, _ = escenario(W, "PRECIO", puerto)
    C2 = ordenes_de("C2", E)
    env = {"TERRA_ENSAYO": str(E)}
    rc, o, e = corre(C2["2c"][1], env=env)
    ok("PRECIO · 2c: tope.json (2,5 / 15,0 $/M) contra la fuente (Exp. 1: 2,0 / 12,0, short_272k): pasa con +25 % y dice "
       "que el precio de HOY no está comprobado", rc == 0 and "+25.0 %" in o and "no está comprobado" in o
       and "short_272k" in o and "690ad4911396" in o, (rc, o[-400:]))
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
        niega("PRECIO · %s → corre_terra (E0)" % nombre, E, srv, C2["4"][1], "precio",
              E / "real" / "C2" / "corridas" / "C2_E0")
    tf.write_text(t0)
    f = json.loads(CP.FUENTE.read_text())
    for nombre, cambio, palabra in (("con precios más bajos (1,0 / 1,0) y otro sha256", {"price_per_1m_input_usd": 1.0,
                                                                                         "price_per_1m_output_usd": 1.0},
                                     "anclada"),
                                    ("de otro tramo (long_1m)", {"price_context_tier": "long_1m"}, "no de short_272k")):
        falsa = E / ("fuente_falsa_%d.json" % len(list(E.glob("fuente_falsa_*"))))
        falsa.write_text(json.dumps(dict(f, **cambio)))
        rc, o, e = corre("%s -B %s --fuente %s" % (PY, AQUI / "compara_precio.py", falsa), env=env)
        ok("PRECIO · una fuente %s → sale 1: sólo vale la fuente anclada" % nombre, rc == 1 and palabra in o, (rc, o[-300:]))
    rc, o, e = corre("%s -B %s --fuente %s" % (PY, AQUI / "compara_precio.py", E / "no_existe.json"), env=env)
    ok("PRECIO · sin fuente legible → sale 1", rc == 1 and "no se lee" in o, (rc, o[-300:]))
    rc, o, e = corre(C2["2c"][1], env=env)
    ok("PRECIO · con tope.json como estaba, la 2c vuelve a pasar", rc == 0, (rc, o[-200:]))


def presupuesto(W, puerto):
    """Punto 5: el plan con una repetición por transporte contada."""
    E, _ = escenario(W, "PRESUPUESTO", puerto)
    env = {"TERRA_ENSAYO": str(E)}
    rc, o, e = corre("%s -B %s --json" % (PY, AQUI / "presupuesto_terra.py"), env=env)
    r = json.loads(o) if rc == 0 else {}
    pl = r.get("plan", [])
    ok("PRESUPUESTO · con UNA repetición por transporte contada: sonda + 2 E0 + la repetición = 16 llamadas (16,69 $) y NO "
       "cabe ningún E1", [s["cabe"] for s in pl] == [True, True, True, True, False, False] and len(pl) == 6
       and abs(pl[3]["acumulado_usd"] - 16 * 1.04304) < 0.01 and r.get("e1_que_caben") == 0, (rc, e[-200:], pl))
    ok("PRESUPUESTO · sin la repetición cabe UN E1 (16 llamadas) y el segundo no",
       r.get("e1_que_caben_sin_repeticion") == 1 and [s["cabe"] for s in r["plan_sin_repeticion"]] == [True] * 4 + [False])
    rc, o, e = corre("%s -B %s --json --usd-entrada 2.0 --usd-salida 12.0" % (PY, AQUI / "presupuesto_terra.py"), env=env)
    r = json.loads(o) if rc == 0 else {}
    pl = r.get("plan", [])
    ok("PRESUPUESTO · ¿y si…? con el precio de la fuente (2,0 / 12,0): con la repetición cabe UN E1 (21 llamadas, 17,52 $)",
       r.get("e1_que_caben") == 1 and abs(pl[4]["acumulado_usd"] - 21 * 0.834432) < 0.01, pl)


def presupuesto_hoy(W, puerto):
    """El plan con el libro como está HOY: una fila, la sonda rechazada de las 17:06 (se copia el libro real; no se toca)."""
    E, _ = escenario(W, "PRESUPUESTO_HOY", puerto)
    real = CB_REAL / "gasto.jsonl"
    filas = [json.loads(x) for x in real.read_text(encoding="utf-8").splitlines() if x.strip()]
    shutil.copy(real, E / "con_bedrock_copia" / "gasto.jsonl")
    rc, o, e = corre("%s -B %s --json" % (PY, AQUI / "presupuesto_terra.py"), env={"TERRA_ENSAYO": str(E)})
    r = json.loads(o) if rc == 0 else {}
    hecho = sum(x.get("reserva_usd", 0.0) for x in filas)
    u = r.get("reserva_por_llamada_usd", 0)
    cab = int((20.0 - hecho) / u + 1e-9) if u else None
    ok("PRESUPUESTO_HOY · con una copia del libro real (%d fila(s), %.3f $ reservados): quedan %s llamadas, y el plan sale "
       "de la misma cuenta que con_bedrock.sh" % (len(filas), hecho, cab),
       rc == 0 and r.get("filas_libro") == len(filas) and abs(r.get("reservado_ya_usd", -1) - hecho) < 1e-6
       and r.get("llamadas_que_caben_ahora") == cab, (rc, e[-200:], r.get("llamadas_que_caben_ahora")))
    if len(filas) == 1 and abs(hecho - 1.043) < 1e-6:        # el libro de las 17:06: la sonda rechazada y nada más
        pl, sr = r.get("plan", []), r.get("plan_sin_repeticion", [])
        ok("PRESUPUESTO_HOY · con la sonda rechazada ya reservada (1,043 $): caben 18; sonda nueva + 2 E0 = 12,52 $; con UNA "
           "repetición por transporte (17,73 $) NO cabe ningún E1; sin ella cabe UN E1 (17,73 $) y el segundo no",
           r.get("llamadas_que_caben_ahora") == 18 and [x["cabe"] for x in pl] == [True, True, True, True, False, False]
           and abs(pl[2]["acumulado_usd"] - 12 * 1.04304) < 0.01 and abs(pl[3]["acumulado_usd"] - 17 * 1.04304) < 0.01
           and r.get("e1_que_caben") == 0 and [x["cabe"] for x in sr] == [True] * 4 + [False]
           and abs(sr[3]["acumulado_usd"] - 17 * 1.04304) < 0.01 and r.get("e1_que_caben_sin_repeticion") == 1, (pl, sr))
    else:
        ok("PRESUPUESTO_HOY · (el libro real ya no es el de las 17:06: %d filas, %.3f $; las cifras de MANTLE_TERRA.md son "
           "de entonces)" % (len(filas), hecho), True)


def modelo_devuelto(W, puerto, srv, S, prep2, resp):
    """Qué acepta la sonda como «modelo devuelto» por el punto mantle [H hasta la sonda], y que E0 no depende de la forma."""
    for nombre, modelo in (("SIN_PREFIJO", "gpt-5.6-terra"), ("CON_FECHA", "gpt-5.6-terra-2026-10-01"),
                           ("PERFIL_GLOBAL", "global.openai.gpt-5.6-terra")):
        E, _ = escenario(W, "MODELO_" + nombre, puerto)
        C2 = ordenes_de("C2", E)
        sal = flujo(E, "MODELO_" + nombre, "C2", C2, ["1", "2", "2b"],
                    cola={"2": [respuesta('{"ok": true}', rt=38, model=modelo)]}, srv=srv)
        s = json.loads((E / "real" / "C2" / "sonda" / "sonda.json").read_text())
        ok("MODELO_%s · el punto devuelve «%s» para el id «%s»: la sonda PASA con la regla «mismo_modelo_otra_forma», y "
           "apunta que no es exacto (modelo_coincide false)" % (nombre, modelo, MODELO_ID),
           s.get("pasa") is True and s["modelo_devuelto"] == modelo and s["modelo_coincide"] is False
           and s["modelo_aceptado"] is True and s["modelo_regla"] == "mismo_modelo_otra_forma"
           and '"modelo_regla": "mismo_modelo_otra_forma"' in sal["2"][1], s.get("comprobaciones"))
        rc, o, e = corre(ordenes_de("C3", E)["2"][1], env={"TERRA_ENSAYO": str(E)})
        ok("MODELO_%s · la orden 2 de C3 da la sonda por buena" % nombre, rc == 0 and '"pasa": true' in o, (rc, e[-200:]))
    # E0 entero con el modelo devuelto en otra forma: nada de corre_llm ni de la escalera lo mira; sólo lo apuntan
    E, _ = escenario(W, "MANTLE_OTRA_FORMA", puerto)
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    por = ordenes_de("C2", E, prep=prep2)
    otra = "gpt-5.6-terra"
    sal = flujo(E, "MANTLE_OTRA_FORMA", "C2", por, ["1", "2", "2c", "3", "4", "4b", "5", "6", "7", "8"], env=env,
                cola={"2": [respuesta('{"ok": true}', rt=38, model=otra)],
                      "4": [respuesta(x, model=otra) for x in resp("C2", "consenso")]}, srv=srv)
    c0 = E / "real" / "C2" / "corridas" / "C2_E0"
    e8 = json.loads((E / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json").read_text())
    c22 = json.loads((c0 / "controles_22.json").read_text())["provider_and_model_name"]
    t = json.loads(sal["4b"][1])
    ok("MANTLE_OTRA_FORMA · si el punto devuelve «%s» en las 5 llamadas de E0: 5 válidas, escalera OK; el §22 apunta el id "
       "configurado, el devuelto y la url; y la 4b dice que no coinciden letra a letra" % otra,
       ultima_json(sal["5"][1]).get("validas") == [1, 2, 3, 4, 5] and e8["veredicto"] == "OK"
       and c22["modelo_configurado"] == MODELO_ID and c22["modelos_devueltos"] == [otra]
       and c22["url"].endswith(RUTA_MANTLE)
       and [(x["modelo_devuelto"], x["modelo_coincide"]) for x in t["llamadas"]] == [(otra, False)] * 5,
       (e8["veredicto"], c22, [(x["modelo_devuelto"], x["modelo_coincide"]) for x in t["llamadas"]]))
    sin_recuentos("MANTLE_OTRA_FORMA", sal)


def _no_usada(aut, carpeta):
    """corre_terra.no_usada sin salir del proceso: → (rc, lo que dijo). rc 3 = se niega; 0 = no usada."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            CT.no_usada(aut, carpeta)
        return 0, err.getvalue()
    except SystemExit as x:
        return x.code, err.getvalue()


def huella_un_solo_uso(W, puerto, srv):
    """La autorización de un solo uso, reforzada (28-nov 17:3x): una copia con un byte cambiado de una ya usada se rechaza."""
    E, _ = escenario(W, "HUELLA", puerto)
    C2 = ordenes_de("C2", E)
    env = {"TERRA_ENSAYO": str(E)}
    base = E / "real" / "C2"
    aut = base / "AUTORIZACION_sonda.txt"
    flujo(E, "HUELLA", "C2", C2, ["1", "2"], cola={"2": [SONDA_OK]}, srv=srv)
    hu, se = CA.huellas(aut)
    lib = libro(E)
    ok("HUELLA · la sonda apunta en el motivo el sha256, la huella y el sello de su autorización",
       len(lib) == 1 and ("autorización sha256 %s · huella %s · sello %s ·" % (sha(aut), hu, se)) in lib[0]["motivo"], lib)
    (base / "sonda").rename(base / "sonda_fallida_1")
    txt = aut.read_text(encoding="utf-8")
    si = [x for x in txt.splitlines() if x.startswith("Sí de Adrián:")][0]
    casos = (
        ("un byte cambiado en la línea «Tope:» (20 → 21)", txt.replace("Tope: 20 $", "Tope: 21 $"), "huella"),
        ("un byte cambiado en la línea «Paso:»", txt.replace("Paso: sonda de C2", "Paso: sonda de C3"), "huella"),
        ("un espacio de más al final del fichero", txt + " ", "huella"),
        ("una línea en blanco de más y un tabulador tras la hora",
         txt.replace("\nClave:", "\t\n\nClave:"), "huella"),
        ("un espacio de más dentro de las palabras del sí", txt.replace("PRUEBA EN SECO", "PRUEBA  EN SECO"), "huella"),
        ("una letra cambiada en las palabras del sí", txt.replace(si, si.replace("no es un sí", "no es un si")), "sello"),
        ("otras palabras, con la misma hora y la misma clave",
         txt.replace(si, "Sí de Adrián: «%s · otras palabras»" % PALABRAS_SECO), "sello"))
    for i, (nombre, nuevo, por) in enumerate(casos):
        copia = base / ("AUTORIZACION_sonda_copia_%d.txt" % i)
        copia.write_text(nuevo, encoding="utf-8")
        valida = CA.comprueba(copia, "C2", "sonda", EO.SHA_CONFIG, ensayo=True)[0]
        rc, o, e = niega("HUELLA · copia de la autorización ya usada con %s (otro sha256, válida por la forma) → «YA USADA» "
                         "por su %s" % (nombre, por), E, srv, C2["2"][1].replace(str(aut), str(copia)),
                         "YA USADA: su %s" % por, base / "sonda")
        ok("HUELLA · … y esa copia tiene otro sha256 y pasaba comprueba_autorizacion: sin la huella habría valido",
           sha(copia) != sha(aut) and valida and nuevo != txt, (sha(copia) == sha(aut), valida))
    # una autorización NUEVA de verdad (otra hora) sí pasa: la huella no bloquea el sí siguiente
    aut.rename(base / "AUTORIZACION_sonda_fallida_1.txt")
    time.sleep(1.2)
    corre(C2["1"][1].replace(PALABRAS_SECO, PALABRAS_SECO + " · otra vez"), env=env)
    s2 = flujo(E, "HUELLA", "C2", C2, ["2"], cola={"2": [SONDA_OK]}, srv=srv)
    ok("HUELLA · un sí NUEVO (otra hora; la sonda de antes renombrada a _fallida_1 con su autorización) pasa, y su fila "
       "lleva su propia huella", s2["2"][0] == 0 and len(libro(E)) == 2 and CA.huellas(aut)[0] in libro(E)[1]["motivo"]
       and CA.huellas(aut)[0] != hu and CA.huellas(aut)[1] != se, s2["2"][2][-200:])
    # la autorización de la sonda de las 17:06 (real, ya gastada): su fila del libro es de antes de las huellas
    if AUT_FALLIDA.is_file() and (CB_REAL / "gasto.jsonl").is_file():
        Z = W / "huella_sonda_1706"
        Z.mkdir()
        shutil.copy(CB_REAL / "gasto.jsonl", Z / "gasto.jsonl")                 # una COPIA del libro real
        h0 = sha(Z / "gasto.jsonl")
        t0 = AUT_FALLIDA.read_text(encoding="utf-8")
        rc, e = _no_usada(AUT_FALLIDA, Z)
        ok("HUELLA · la autorización de la sonda rechazada de las 17:06, tal cual, contra una copia del libro real → «YA "
           "USADA» por su sha256", rc == 3 and "YA USADA: su sha256" in e, (rc, e[-200:]))
        ok("HUELLA · sus huellas medidas son las que corre_terra tiene apuntadas (GASTADAS_SIN_HUELLA)",
           CT.GASTADAS_SIN_HUELLA.get(sha(AUT_FALLIDA)) == CA.huellas(AUT_FALLIDA), CA.huellas(AUT_FALLIDA))
        mod = [x for x in t0.splitlines() if x.startswith("Modelo:")][0]
        puesta = t0.replace(mod, "Modelo: %s · config sha256 %s" % (EO.MODELO, EO.SHA_CONFIG))
        for nombre, nuevo, limpio in (
                ("con la línea «Modelo:» puesta al día (mantle, sha nuevo)", puesta, True),
                ("con la línea «Modelo:» al día y una letra cambiada en las palabras", puesta.replace("lanza", "lanzá"), True),
                ("con un espacio de más al final", t0 + " ", False)):
            f = Z / ("copia_%d.txt" % len(list(Z.glob("copia_*.txt"))))
            f.write_text(nuevo, encoding="utf-8")
            rc, e = _no_usada(f, Z)
            ok("HUELLA · una copia de esa autorización %s → «YA USADA» (su fila es de antes de las huellas: se reconoce por "
               "las apuntadas en corre_terra)" % nombre, rc == 3 and "copia cambiada" in e and sha(f) != sha(AUT_FALLIDA)
               and nuevo != t0, (rc, e[-200:]))
            if limpio:
                ok("HUELLA · … y esa copia nombraría el modelo y la configuración de hoy (sin las huellas apuntadas habría "
                   "pasado mientras su hora valiera)", CA.RX_MODELO.search(nuevo) is not None and EO.SHA_CONFIG in nuevo)
        nueva = Z / "nueva.txt"
        nueva.write_text("Sí de Adrián: «%s»\nHora: %s\nClave: terra·C2·sonda\nPaso: …\nModelo: %s · config sha256 %s\n"
                         % (PALABRAS_SECO, hora(), EO.MODELO, EO.SHA_CONFIG), encoding="utf-8")
        rc, e = _no_usada(nueva, Z)
        ok("HUELLA · una autorización nueva (otra hora) NO está usada con el libro de hoy: la fila de las 17:06 no bloquea la "
           "sonda nueva", rc == 0, (rc, e[-200:]))
        rc, e = _no_usada(AUT_FALLIDA, CB_REAL)                                   # el libro real: sólo se LEE
        ok("HUELLA · y contra el libro REAL (sólo leído): la autorización de las 17:06 está usada; la copia del libro no ha "
           "cambiado", rc == 3 and "YA USADA" in e and sha(Z / "gasto.jsonl") == h0, (rc, e[-200:]))
        for f in sorted(Z.glob("copia_*.txt")):      # no se deja en el disco nada que parezca un sí de Adrián
            f.write_text("\n".join(x if not x.startswith("Sí de Adrián:") else "Sí de Adrián: «PALABRAS_DE_ADRIAN»"
                                   for x in f.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
        ok("HUELLA · las copias de la autorización de las 17:06 hechas para esta prueba quedan como plantilla (sin las "
           "palabras de Adrián: no valen para nada)",
           len(list(Z.glob("copia_*.txt"))) == 3 and all("PALABRAS_DE_ADRIAN" in f.read_text(encoding="utf-8")
                                                         and "lanza" not in f.read_text(encoding="utf-8")
                                                         and not CA.comprueba(f, "C2", "sonda", EO.SHA_CONFIG)[0]
                                                         for f in Z.glob("copia_*.txt")))
    else:
        ok("HUELLA · (no está la autorización de la sonda de las 17:06 o el libro real: sin esa prueba)", False,
           (AUT_FALLIDA, CB_REAL / "gasto.jsonl"))


def puertas_ensayo(W, puerto, srv, E_ok, prep_ok, S):
    E, info = escenario(W, "PUERTAS", puerto)
    ok("COPIA · con_bedrock.sh de la copia = el real salvo la generación de la clave (%d líneas: Llavero y provide_token, "
       "cambiadas por un token falso); la caducidad N+1 h (máx. 12 h) se conserva" % info["lineas_quitadas"],
       all(info[k] for k in ("una_sola_generacion", "antes_identico", "despues_identico", "sin_llavero",
                             "quitado_es_la_clave", "horas_se_conserva")), info)
    C2 = ordenes_de("C2", E)
    base = E / "real" / "C2"
    env = {"TERRA_ENSAYO": str(E)}
    sonda_cmd = C2["2"][1]
    corre(C2["1"][1], env=env)                                            # una autorización de sonda buena
    buena = (base / "AUTORIZACION_sonda.txt").read_text()
    ok("PUERTAS · CA.comprueba acepta la autorización buena del ensayo",
       CA.comprueba(base / "AUTORIZACION_sonda.txt", "C2", "sonda", EO.SHA_CONFIG, ensayo=True)[0])
    hace3h = (datetime.datetime.now() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S CET")
    luego = (datetime.datetime.now() + datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S CET")
    lineas = buena.splitlines()
    casos = {
        "plantilla AUTORIZACION_PLANTILLA.txt": (TERRA / "AUTORIZACION_PLANTILLA.txt").read_text(),
        "orden 1 sin rellenar (PALABRAS_DE_ADRIAN)": buena.replace(PALABRAS_SECO, "PALABRAS_DE_ADRIAN"),
        "sí vacío «»": buena.replace(PALABRAS_SECO, ""),
        "sí de sólo espacios": buena.replace(PALABRAS_SECO, "   "),
        "autorización de otro paso (E0)": buena.replace("Clave: terra·C2·sonda", "Clave: terra·C2·E0"),
        "autorización de otra condición (C3)": buena.replace("Clave: terra·C2·sonda", "Clave: terra·C3·sonda"),
        "otro sha de config (el de antes, a609c0af…)": buena.replace(
            EO.SHA_CONFIG, "a609c0af03651046717331114f9a9c3d052b90fa20aed9409333eacddaf4e7d4"),
        "el sha de la config de la sonda de las 17:06 (bedrock-runtime, dc2edb3d…)": buena.replace(EO.SHA_CONFIG, SHA_RUNTIME),
        "línea «Modelo:» con el perfil global de antes (global.openai.gpt-5.6-terra) y el sha nuevo":
            buena.replace(MODELO_ID, "global." + MODELO_ID),
        "dos líneas «Clave:» (la del paso y otra)": buena + "Clave: terra·C2·E0\n",
        "hora de hace 3 h": "\n".join(x if not x.startswith("Hora:") else "Hora: " + hace3h for x in lineas) + "\n",
        "hora en el futuro": "\n".join(x if not x.startswith("Hora:") else "Hora: " + luego for x in lineas) + "\n",
        "sin hora": "\n".join(x for x in lineas if not x.startswith("Hora:")) + "\n",
        "dos líneas de sí": buena + "Sí de Adrián: «otro»\n"}
    for nombre, txt in casos.items():
        (base / "AUTORIZACION_sonda.txt").write_text(txt)
        niega("PUERTAS · %s" % nombre, E, srv, sonda_cmd, "autorización", base / "sonda")
    (base / "AUTORIZACION_sonda.txt").write_text(buena)
    otros = [("sha de la orden que no casa (0…0)", sonda_cmd.replace(EO.SHA_CONFIG, "0" * 64), {}, "sha256"),
             ("LLM_SEMILLA_BASE_C3 en el entorno", sonda_cmd, {"LLM_SEMILLA_BASE_C3": "2026112790"}, "LLM_SEMILLA_BASE_C3"),
             ("otra configuración (la local de gpt-oss)", sonda_cmd.replace(
                 str(EO.CONFIG) + " " + EO.SHA_CONFIG, "%s %s" % (V2 / "c2_preparado" / "config" / "config_local_gptoss120b_C2.json",
                                                                 "a2cc55afc98588fe82c3503a39dc9bafa965affa6bc8b3099a37c790a1d90e02")),
              {}, "configuración"),
             ("la configuración de antes (reintentos 1, a609c0af…)", sonda_cmd.replace(
                 str(EO.CONFIG) + " " + EO.SHA_CONFIG, "%s %s" % (str(EO.CONFIG) + ".antes_20261128t",
                                                                 "a609c0af03651046717331114f9a9c3d052b90fa20aed9409333eacddaf4e7d4")),
              {}, "configuración"),
             ("la configuración de la sonda de las 17:06 (bedrock-runtime con el perfil global, dc2edb3d…)", sonda_cmd.replace(
                 str(EO.CONFIG) + " " + EO.SHA_CONFIG, "%s %s" % (str(EO.CONFIG) + ".antes_20261128u", SHA_RUNTIME)),
              {}, "configuración"),
             ("la configuración anclada con el sha de la de las 17:06 en la orden", sonda_cmd.replace(EO.SHA_CONFIG, SHA_RUNTIME),
              {}, "sha256")]
    for nombre, cmd, extra, palabra in otros:
        niega("PUERTAS · %s" % nombre, E, srv, cmd, palabra, None, extra)
    (base / "sonda").mkdir(parents=True)
    rc, o, e = corre(sonda_cmd, env=env)
    ok("PUERTAS · la carpeta de la sonda ya existe → rc 3 sin reservar", rc == 3 and "ya existe" in e and not libro(E), e[-200:])
    shutil.rmtree(base / "sonda")
    # E1 sin PENDIENTE_E1: la escalera de SINT_C2_E0 dice OK
    esc_ok = E_ok / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"
    corre(C2["9"][1], env=env)
    cmd = "%s %s tanda2 C2 %s %s %s %s %s %s" % (EO.PY_LANZA, LANZA, prep_ok, esc_ok, base / "corridas" / "C2_E1", EO.CONFIG,
                                                 EO.SHA_CONFIG, base / "AUTORIZACION_E1.txt")
    rc, o, e = corre(cmd, env=dict(env, C2_VISTAS_SINTETICAS=str(S)))
    ok("PUERTAS · E1 con la escalera en OK (no PENDIENTE_E1) → rc 3 sin reservar", rc == 3 and "PENDIENTE_E1" in e
       and not libro(E), e[-250:])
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
    ok("COPIA · caducidad de la clave que se pediría con --llamadas 1: 2 h", entorno_.get("TERRA_ENSAYO_HORAS_CLAVE") == "2",
       entorno_.get("TERRA_ENSAYO_HORAS_CLAVE"))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 5 --motivo 'ensayo: entorno 5' /usr/bin/env" % d)
    entorno_ = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
    ok("COPIA · caducidad con --llamadas 5 (una tanda): 6 h", rc == 0 and entorno_.get("TERRA_ENSAYO_HORAS_CLAVE") == "6",
       entorno_.get("TERRA_ENSAYO_HORAS_CLAVE"))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 30 --motivo 'ensayo: demasiadas' /bin/echo NO-DEBE-SALIR" % d)
    ok("COPIA · 30 llamadas más (7 ya reservadas): NO se lanza, no apunta nada y la orden no corre",
       rc != 0 and "NO se lanza" in e and "NO-DEBE-SALIR" not in o and len(libro(E)) == 3, (rc, e[-200:]))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 /bin/echo SIN-MOTIVO" % d)
    ok("COPIA · sin --motivo: uso (rc 2), no apunta nada", rc == 2 and "SIN-MOTIVO" not in o and len(libro(E)) == 3, (rc, e))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 12 --motivo 'ensayo: justo' /usr/bin/env" % d)
    entorno_ = dict(x.split("=", 1) for x in o.splitlines() if "=" in x)
    ok("COPIA · 7 ya reservadas + 12 = 19 llamadas (19,82 $ ≤ 20 $): se lanza, y la caducidad se queda en 12 h (13 > 12)",
       rc == 0 and entorno_.get("TERRA_ENSAYO_HORAS_CLAVE") == "12", (rc, e[-200:], entorno_.get("TERRA_ENSAYO_HORAS_CLAVE")))
    rc, o, e = corre("%s/con_bedrock.sh --llamadas 1 --motivo 'ensayo: una más' /bin/echo NO" % d)
    ok("COPIA · la llamada 20 (20,86 $ > 20 $) ya no cabe", rc != 0 and "NO se lanza" in e, (rc, e[-200:]))


CENTINELA = """#!/bin/bash
# CENTINELA del ensayo: ocupa el sitio de con_bedrock.sh en modo REAL. No ejecuta nada: apunta sus argumentos y sale.
printf '%s\\n' "$@" > "$(dirname "$0")/argumentos_$(date +%s)_$$_$RANDOM.txt"
env | grep -c '^AWS_BEARER_TOKEN_BEDROCK=' > "$(dirname "$0")/token_en_entorno.txt"
echo CENTINELA
exit 0
"""


def puertas_real(W, E_real, prep_sint, E_rt):
    """corre_terra en modo REAL (sin TERRA_ENSAYO) con un centinela en lugar de con_bedrock.sh: ninguna puerta abierta
    puede llegar a Bedrock, porque lo que se ejecutaría es el centinela."""
    Z = W / "centinela"
    Z.mkdir()
    (Z / "con_bedrock.sh").write_text(CENTINELA)
    os.chmod(Z / "con_bedrock.sh", 0o755)
    shutil.copy(CB_REAL / "tope.json", Z / "tope.json")
    sonda_falsa = Z / "sonda_que_pasa" / "sonda.json"
    sonda_falsa.parent.mkdir()
    sonda_falsa.write_text(json.dumps({"pasa": True, "modo": "real", "config": {"sha256": EO.SHA_CONFIG}}))
    A = W / "aut_real"
    A.mkdir()

    def autz(paso, cond, palabras):
        f = A / ("AUT_%s_%s_%d.txt" % (cond, paso.replace("·", "_"), len(list(A.iterdir()))))
        f.write_text("Sí de Adrián: «%s»\nHora: %s\nClave: terra·%s·%s\nPaso: …\nModelo: %s · config sha256 %s\n"
                     % (palabras, hora(), cond, paso, EO.MODELO, EO.SHA_CONFIG))
        return f

    def lanza(args, sonda=None):
        antes = set(Z.glob("argumentos_*.txt"))
        prog = ("import sys; from pathlib import Path; sys.path.insert(0, %r); import corre_terra as CT; "
                "CT.CON_BEDROCK_REAL = Path(%r); CT.SONDA_REAL = Path(%r); CT.TERRA = Path(%r); "
                "assert CT.CON_BEDROCK_REAL.name == 'con_bedrock.sh' and 'centinela' in str(CT.CON_BEDROCK_REAL); "
                "sys.argv = ['corre_terra.py'] + %r; CT.main()"
                % (str(AQUI), str(Z / "con_bedrock.sh"), str(sonda or (Z / "no_hay_sonda.json")), str(Z),
                   [str(x) for x in args]))
        r = subprocess.run([PY, "-B", "-c", prog], capture_output=True, text=True, env=entorno())
        nuevos = sorted(set(Z.glob("argumentos_*.txt")) - antes)
        return r.returncode, r.stdout, r.stderr, [x.read_text().splitlines() for x in nuevos]

    cfg, h = EO.CONFIG, EO.SHA_CONFIG
    p2 = EO.CONDS["C2"]["prep"]
    for nombre, args in (("plantilla", ["sonda", "C2", cfg, h, TERRA / "AUTORIZACION_PLANTILLA.txt", W / "r_s1"]),
                         ("marca del ensayo", ["sonda", "C2", cfg, h, autz("sonda", "C2", PALABRAS_SECO), W / "r_s2"]),
                         ("sí vacío", ["sonda", "C2", cfg, h, autz("sonda", "C2", ""), W / "r_s3"])):
        rc, o, e, llam = lanza(args)
        ok("REAL+centinela · sonda con %s → rc 3 y el centinela NO se llama" % nombre, rc == 3 and not llam
           and "autorización" in e and not (W / args[-1]).exists(), (rc, e[-250:], llam))
    a_s4 = autz("sonda", "C2", "ensayo con centinela, no es un sí")
    rc, o, e, llam = lanza(["sonda", "C2", cfg, h, a_s4, W / "r_s4"])
    a = llam[0] if llam else []
    ok("REAL+centinela · sonda con un sí bien formado → el centinela recibe --llamadas 1, el sha256 ENTERO de la "
       "autorización en el motivo y sonda_terra.py en modo real con la config anclada (reintentos 0)",
       rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "1"] and a[2] == "--motivo" and sha(a_s4) in a[3]
       and a[4:7] == ["/usr/bin/nice", "-n", "15"] and a[9].endswith("sonda_terra.py") and "--modo" in a
       and a[a.index("--modo") + 1] == "real" and a[a.index("--config") + 1] == str(cfg)
       and a[a.index("--sha256-config") + 1] == h, (rc, e[-250:], a))
    ok("REAL+centinela · el lanzador no le pasa ningún AWS_BEARER_TOKEN_BEDROCK al centinela (lo pone con_bedrock.sh)",
       (Z / "token_en_entorno.txt").read_text().strip() == "0")
    hu4, se4 = CA.huellas(a_s4)
    ok("REAL+centinela · el motivo que recibe el centinela lleva además la huella y el sello de la autorización, y la orden "
       "es contra la configuración de mantle (url https://bedrock-mantle…/v1/chat/completions, id openai.gpt-5.6-terra)",
       len(a) > 3 and ("· huella %s · sello %s ·" % (hu4, se4)) in a[3]
       and json.loads(Path(a[a.index("--config") + 1]).read_text())["url"] == URL_MANTLE
       and json.loads(Path(a[a.index("--config") + 1]).read_text())["modelo"] == MODELO_ID, a[3:4])
    # lo que con_bedrock.sh habría apuntado (el motivo que recibió el centinela) y una copia de esa autorización con un byte cambiado
    (Z / "gasto.jsonl").write_text(json.dumps({"cuando": hora(), "llamadas": 1, "reserva_usd": 1.0430,
                                               "motivo": a[3] if len(a) > 3 else ""}, ensure_ascii=False) + "\n")
    a_s4b = A / "AUT_C2_sonda_copia_con_un_byte_cambiado.txt"
    a_s4b.write_text(a_s4.read_text().replace("Paso: …", "Paso: ‥"))
    rc, o, e, llam = lanza(["sonda", "C2", cfg, h, a_s4b, W / "r_s4b"])
    ok("REAL+centinela · una copia con un byte cambiado de una autorización ya apuntada (otro sha256, misma huella) → rc 3 "
       "«YA USADA», centinela no llamado", rc == 3 and not llam and "YA USADA: su huella" in e and sha(a_s4b) != sha(a_s4),
       (rc, e[-250:]))
    (Z / "gasto.jsonl").unlink()
    a_glob = autz("sonda", "C2", "ensayo con centinela, no es un sí · modelo de antes")
    a_glob.write_text(a_glob.read_text().replace(MODELO_ID, "global." + MODELO_ID))
    rc, o, e, llam = lanza(["sonda", "C2", cfg, h, a_glob, W / "r_s4c"])
    ok("REAL+centinela · una autorización cuya línea «Modelo:» nombra el perfil global de antes → rc 3, centinela no llamado",
       rc == 3 and not llam and "Modelo" in e, (rc, e[-250:]))
    for viejo, hv in ((str(cfg) + ".antes_20261128u", SHA_RUNTIME),):
        rc, o, e, llam = lanza(["sonda", "C2", viejo, hv, autz("sonda", "C2", "ensayo con centinela, no es un sí · config de antes"),
                                W / "r_s4d"])
        ok("REAL+centinela · la sonda con la configuración de las 17:06 (bedrock-runtime, dc2edb3d…) → rc 3, centinela no "
           "llamado: corre_terra ya no la acepta", rc == 3 and not llam and "configuración" in e, (rc, e[-250:]))
    aE0 = autz("E0", "C2", "ensayo con centinela, no es un sí")
    rc, o, e, llam = lanza(["llama", "C2", p2, W / "r_c2" / "C2_E0", cfg, h, aE0])
    ok("REAL+centinela · E0 de C2 sin una sonda que haya pasado → rc 3, centinela no llamado",
       rc == 3 and not llam and "sonda" in e, (rc, e[-250:]))
    rc, o, e, llam = lanza(["llama", "C2", p2, W / "r_c2" / "C2_E0", cfg, h, aE0], sonda=sonda_falsa)
    a = llam[0] if llam else []
    ok("REAL+centinela · E0 de C2 con sonda que pasó → --llamadas 5 y corre_llm.py llama --cond C2 --prep prep_C2_v2 "
       "--modo real --config anclada", rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"]
       and a[9].endswith("corre_llm.py") and a[10] == "llama" and a[a.index("--prep") + 1] == str(p2)
       and a[a.index("--modo") + 1] == "real" and a[a.index("--config") + 1] == str(cfg), (rc, e[-250:], a))
    for nombre, args in (("con la preparación sintética del ensayo",
                          ["llama", "C2", prep_sint, W / "r_c2b" / "C2_E0", cfg, h, aE0]),
                         ("C3 con la preparación de C2", ["llama", "C3", p2, W / "r_c3" / "C3_E0", cfg, h,
                                                          autz("E0", "C3", "ensayo con centinela, no es un sí")]),
                         ("C2 con la autorización de C3", ["llama", "C2", p2, W / "r_c2c" / "C2_E0", cfg, h,
                                                           autz("E0", "C3", "ensayo con centinela, no es un sí")])):
        rc, o, e, llam = lanza(args, sonda=sonda_falsa)
        ok("REAL+centinela · E0 %s → rc 3, centinela no llamado" % nombre, rc == 3 and not llam, (rc, e[-250:]))
    esc = E_real / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"      # PENDIENTE_E1, preparación real de C2
    rc, o, e, llam = lanza(["tanda2", "C2", p2, esc, W / "r_c2" / "C2_E1", cfg, h,
                            autz("E1", "C2", "ensayo con centinela, no es un sí")], sonda=sonda_falsa)
    a = llam[0] if llam else []
    ok("REAL+centinela · E1 de C2 con PENDIENTE_E1 → --llamadas 5 y escalera.py llm-tanda2 en modo real",
       rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"] and a[9].endswith("escalera.py")
       and a[10] == "llm-tanda2" and a[a.index("--modo") + 1] == "real", (rc, e[-250:], a))
    esc_rt = E_rt / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json"     # REPETIR (tanda 1), preparación real de C2
    sal_rt = E_rt / "real" / "C2" / "corridas" / "C2_E0_rep1"
    rc, o, e, llam = lanza(["repite", "C2", p2, esc_rt, sal_rt, cfg, h,
                            autz("E0·rep1", "C2", "ensayo con centinela, no es un sí")], sonda=sonda_falsa)
    a = llam[0] if llam else []
    ok("REAL+centinela · la repetición de E0 con REPETIR_TANDA_TRANSPORTE → --llamadas 5, motivo «E0·rep1» y "
       "corre_llm.py llama --salida …/C2_E0_rep1 --modo real", rc == 0 and len(llam) == 1 and a[:2] == ["--llamadas", "5"]
       and "· E0·rep1 ·" in a[3] and a[9].endswith("corre_llm.py") and a[10] == "llama"
       and a[a.index("--salida") + 1] == str(sal_rt) and a[a.index("--modo") + 1] == "real", (rc, e[-250:], a))
    rc, o, e, llam = lanza(["repite", "C2", p2, esc_rt, sal_rt, cfg, h, aE0], sonda=sonda_falsa)
    ok("REAL+centinela · la repetición con la autorización de E0 → rc 3, centinela no llamado", rc == 3 and not llam
       and "terra·C2·E0·rep1" in e, (rc, e[-250:]))
    a_reu = autz("sonda", "C2", "ensayo con centinela, no es un sí · reuso")
    (Z / "gasto.jsonl").write_text(json.dumps({"cuando": hora(), "llamadas": 1, "reserva_usd": 1.0430, "motivo":
                                               "Terra · C2 · sonda · 1 llamada(s) · autorización sha256 %s · %s"
                                               % (sha(a_reu), hora())}, ensure_ascii=False) + "\n")
    rc, o, e, llam = lanza(["sonda", "C2", cfg, h, a_reu, W / "r_s5"])
    ok("REAL+centinela · sonda con una autorización cuyo sha256 ya está en gasto.jsonl → rc 3 «YA USADA», centinela no "
       "llamado", rc == 3 and not llam and "YA USADA" in e, (rc, e[-250:]))
    (Z / "gasto.jsonl").unlink()
    t = json.loads((Z / "tope.json").read_text())
    t["precios_pesimistas"]["usd_por_millon_salida"] = 11.0
    (Z / "tope.json").write_text(json.dumps(t))
    rc, o, e, llam = lanza(["sonda", "C2", cfg, h, autz("sonda", "C2", "ensayo con centinela, no es un sí · precio"),
                            W / "r_s6"])
    ok("REAL+centinela · con el precio de salida de tope.json por debajo de la fuente → rc 3 «precio», centinela no llamado",
       rc == 3 and not llam and "precio" in e, (rc, e[-250:]))
    shutil.copy(CB_REAL / "tope.json", Z / "tope.json")
    ok("REAL+centinela · nada de lo anterior creó carpetas de salida",
       not any((W / x).exists() for x in ("r_s1", "r_s2", "r_s3", "r_s4", "r_s4b", "r_s4c", "r_s4d", "r_s5", "r_s6", "r_c2",
                                          "r_c2b", "r_c3", "r_c2c"))
       and not sal_rt.exists())
    for f in A.iterdir():                     # las autorizaciones «bien formadas» del centinela quedan inservibles
        f.write_text(f.read_text().replace("ensayo con centinela, no es un sí", "PALABRAS_DE_ADRIAN"))
    ok("REAL+centinela · sus autorizaciones quedan como plantilla (no valen para nada)",
       all(not CA.comprueba(f, "C2", "sonda", EO.SHA_CONFIG)[0] for f in A.iterdir()))


def diag(W, S, E_sint_c2, E_sint_c2_e1, E_real):
    env = {"C2_VISTAS_SINTETICAS": str(S)}
    vista = S / "vista_D3.jsonl"
    ids = [json.loads(x)["id"] for x in vista.read_text().splitlines()]
    out = W / "diag"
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


def ordenes_escritas():
    for cond in ("C2", "C3"):
        f = EO.SALIDA[cond]
        txt = f.read_text()
        lineas = txt.splitlines()
        ok("ordenes_%s_terra.txt = lo que genera escribe_ordenes_terra (salvo la hora de la cabecera)" % cond,
           lineas[1:] == EO.texto(cond).splitlines()[1:])
        cmds = [x for x in lineas if x and not x.startswith("#")]
        llaman = [x for x in cmds if "corre_terra.py" in x]
        n_ll = 5 if cond == "C2" else 4
        ok("%s · llaman a Bedrock sólo %s, y todas por corre_terra.py; ninguna nombra con_bedrock.sh ni la semilla ni el "
           "tablón ni c2c3_local/real" % (cond, "la 2, la 4, la 8T2, la 10 y la 13T2" if cond == "C2"
                                          else "la 4, la 8T2, la 10 y la 13T2"),
           len(llaman) == n_ll and not any(("con_bedrock" in x or "LLM_SEMILLA" in x or "tablon" in x
                                            or "c2c3_local/real" in x or "a6000" in x) for x in cmds), llaman)
        con = [x for x in cmds if "corre_llm.py consenso" in x]
        f6, f6r = (EO.LOGS / ("consenso_%s_E0_salida.txt" % cond), EO.LOGS / ("consenso_%s_E0_rep1_salida.txt" % cond))
        ok("%s · consenso sólo en la 6 y la 8T4, las dos ENTERAS a logs/ con noclobber y sólo el rc en pantalla" % cond,
           len(con) == 2 and all("( set -C; " in x and x.endswith("( exit $rc )") for x in con)
           and ("> %s 2>&1 ); rc=$?;" % f6) in con[0] and ("> %s 2>&1 ); rc=$?;" % f6r) in con[1])
        n_aut = 5 if cond == "C2" else 4
        ok("%s · %d autorizaciones por escribe_autorizacion.py con heredoc ENTRECOMILLADO y PALABRAS_DE_ADRIAN sola en su "
           "línea; ni printf ni las palabras entre comillas dobles" % (cond, n_aut),
           sum(1 for x in lineas if x == "PALABRAS_DE_ADRIAN") == n_aut
           and sum(1 for x in cmds if "escribe_autorizacion.py" in x and x.endswith("<<'%s'" % EO.FIN_SI)) == n_aut
           and sum(1 for x in lineas if x == EO.FIN_SI) == n_aut
           and '"PALABRAS_DE_ADRIAN"' not in txt and "printf" not in txt)
        ok("%s · la configuración de las órdenes es la del punto mantle (sha %s…) y no queda ningún sha de antes "
           "(dc2edb3d…, a609c0af…) ni el id del perfil global en ninguna orden" % (cond, EO.SHA_CONFIG[:8]),
           all(EO.SHA_CONFIG in x for x in llaman) and "a609c0af" not in txt and "dc2edb3d" not in txt
           and not any(("global.openai" in x or "bedrock-runtime" in x) for x in cmds)
           and "bedrock-mantle.us-east-1.api.aws/v1/chat/completions" in txt and "openai.gpt-5.6-terra" in lineas[0])
        ok("%s · la cabecera dice que bajar el precio pesimista de tope.json también necesita el sí de Adrián" % cond,
           "las DOS cosas necesitan el sí de" in txt and "precio pesimista de tope.json" in txt)
        nums = [n for n, *_ in EO.ordenes(cond)[0]]
        ok("%s · la 2c (precio) va entre la sonda y la autorización de E0" % cond,
           nums.index("2c") == nums.index("3") - 1 and nums.index("2c") > nums.index("2b"), nums)
        ok("%s · las salidas van a c2c3_terra/real/%s" % (cond, cond), all(str(TERRA / "real" / cond) in x for x in llaman))


def main():
    hh = hora("+%Y%m%d_%H%M%S")
    W = TERRA / ("ensayo_seco_" + hh)
    W.mkdir()
    S = Path("/Users/adrianlendinezibanez/Documents/_agentes/terra_c2c3_sint_2026-11-28") / ("sint_" + hh)
    antes = estado_real()
    ok("antes: ninguna variable de AWS ni de Bedrock en el entorno del ensayo",
       not any(k.startswith("AWS_") for k in os.environ), sorted(k for k in os.environ if k.startswith("AWS_")))
    # --- la configuración (punto 1)
    cfg = json.loads(EO.CONFIG.read_text())
    viejo = json.loads(EO.CONFIG.with_name(EO.CONFIG.name + ".antes_20261128u").read_text())
    plantilla_aut = (TERRA / "AUTORIZACION_PLANTILLA.txt").read_text()
    ok("configuración nueva (punto mantle): sha %s… igual en corre_terra, escribe_ordenes y la plantilla de autorización, "
       "que nombra el id de mantle y ya no el perfil global" % EO.SHA_CONFIG[:8],
       sha(EO.CONFIG) == EO.SHA_CONFIG == CT.SHA_CONFIG and EO.SHA_CONFIG in plantilla_aut and MODELO_ID in plantilla_aut
       and "global.openai" not in plantilla_aut and SHA_RUNTIME not in plantilla_aut and MODELO_ID in EO.MODELO
       and CA.MODELO_ID == MODELO_ID)
    ok("configuración nueva: url %s, modelo %s, reintentos 0, max_completion_tokens 65536, reasoning high, temperatura 1, "
       "top_p 1, sin semilla, 1800 s, bearer con AWS_BEARER_TOKEN_BEDROCK" % (URL_MANTLE, MODELO_ID),
       cfg["url"] == URL_MANTLE and cfg["modelo"] == MODELO_ID and cfg["reintentos"] == 0 and cfg["limite_tokens"] == 65536
       and cfg["campo_limite_tokens"] == "max_completion_tokens" and cfg["tiempo_espera_s"] == 1800
       and cfg["decodificacion"] == {"temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
       and cfg["_llm_semilla"] is False and cfg["cabecera_clave"] == "bearer"
       and cfg["variable_clave"] == "AWS_BEARER_TOKEN_BEDROCK" and cfg["estados_http_reintentables"] == [])
    ok("configuración nueva frente a la de la sonda de las 17:06 (dc2edb3d…, que queda como .antes_20261128u): sólo cambian "
       "«url» y «modelo» (y sus apuntes _ajustes_terra, _que_terra y _punto_mantle)",
       sorted(k for k in set(cfg) | set(viejo) if cfg.get(k) != viejo.get(k)) == ["_ajustes_terra", "_punto_mantle",
                                                                                  "_que_terra", "modelo", "url"]
       and viejo["modelo"] == "global.openai.gpt-5.6-terra" and "bedrock-runtime" in viejo["url"]
       and sha(EO.CONFIG.with_name(EO.CONFIG.name + ".antes_20261128u")) == SHA_RUNTIME
       and SHA_RUNTIME in EO.SHA_CONFIG_ANTES and EO.SHA_CONFIG not in EO.SHA_CONFIG_ANTES)
    cam = {x["campo"]: x for x in cfg["_ajustes_terra"]["cambios"]}
    ok("configuración nueva: sale de la MISMA base de corre_llm.py config-bedrock (d7b02479…) con seis cambios declarados, "
       "los dos nuevos «url» y «modelo»",
       cfg["_ajustes_terra"]["base"]["sha256"] == "d7b02479c784c68b3b970adc8f2d25e228c0418c94cbe7280929160c826bb2d4"
       and list(cam) == ["limite_tokens", "campo_limite_tokens", "decodificacion.reasoning_effort", "reintentos", "url",
                         "modelo"] and cam["url"]["ahora"] == URL_MANTLE and cam["modelo"]["ahora"] == MODELO_ID, list(cam))
    if SONDA_FALLIDA.is_file() and AUT_FALLIDA.is_file():
        sf = json.loads(SONDA_FALLIDA.read_text())
        ok("la sonda rechazada de las 17:06 está en real/C2/sonda_fallida_1 con su autorización, sin editar: HTTP 400, no "
           "pasa, hecha con la configuración de antes (dc2edb3d…) y con esa autorización (e016d11c…)",
           sf.get("pasa") is False and sf.get("estado_http") == 400 and sf["config"]["sha256"] == SHA_RUNTIME
           and sf["autorizacion"]["sha256"] == sha(AUT_FALLIDA)
           == "e016d11ccb8ff12558e06bef39fc34e77226a75f4f02119f49ce5e0c38351c19"
           and not (TERRA / "real" / "C2" / "sonda").exists()
           and not (TERRA / "real" / "C2" / "AUTORIZACION_sonda.txt").exists(), sf.get("estado_http"))
        ok("corre_terra, para E0, no da por buena esa sonda: mira real/C2/sonda/sonda.json, que no existe todavía",
           CT.SONDA_REAL == TERRA / "real" / "C2" / "sonda" / "sonda.json" and not CT.SONDA_REAL.exists())
    else:
        ok("(la sonda rechazada de las 17:06 no está en real/C2/sonda_fallida_1)", False)
    # --- las órdenes escritas
    ordenes_escritas()
    # --- el arnés de verdad, en modo REAL, acepta las 5 configuraciones por llamada (se construye; NO se llama)
    import importlib.util
    sys.path.insert(0, str(F / "llm"))
    import corre_llm as C                                            # noqa: E402
    spec = importlib.util.spec_from_file_location("arnes_api_ensayo", str(EO.RAIZ / "arnes" / "arnes_api.py"))
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    X = W / "arnes_real_sin_llamar"
    cfgs = C.configs_por_llamada(EO.CONFIG, X)
    arneses = [A.Arnes(str(f), str(X / "transporte_construccion.jsonl"), modo="real", sha256_config_esperado=sha(f))
               for f in cfgs]
    ok("arnés en modo REAL: las 5 configuraciones por llamada pasan PH-20/21/23 (sin semilla, url https del punto "
       "bedrock-mantle, reintentos 0): el arnés no restringe el host; construido, sin llamar",
       len(arneses) == 5 and all(a.c["url"] == URL_MANTLE and a.c["modelo"] == MODELO_ID
                                 and "seed" not in a.c["decodificacion"] and a.c["reintentos"] == 0 for a in arneses)
       and all(json.loads(f.read_text()).get("decodificacion") == {"temperature": 1.0, "top_p": 1.0,
                                                                   "reasoning_effort": "high"} for f in cfgs))
    try:
        A.Arnes(str(EO.CONFIG), str(X / "t2.jsonl"), modo="real", sha256_config_esperado="0" * 64)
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
        PY, EO.CORRE_LLM, S / "vista_D2-A.jsonl", S / "vista_D3.jsonl", prep2), env=sint)
    ok("SINT · prepara-c2 con las vistas sintéticas (el manifiesto lo apunta: vistas_sinteticas)", rc == 0 and
       json.loads((prep2 / "manifiesto.json").read_text()).get("vistas_sinteticas") == str(S), e[-200:])
    rc, o, e = corre("%s -B %s prepara-c3 --ccm %s --salida %s" % (PY, EO.CORRE_LLM, S / "ccm_sintetico.json", prep3))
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
        E3, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C3_E0", "C3", prep3, caja, base_c2=E2 / "real" / "C2")
        v = ultima_json(sal["5"][1])
        e8 = json.loads((E3 / "real" / "C3" / "escalera_C3" / "ESCALERA_C3.json").read_text())
        ok("SINT_C3_E0 · 5 válidas recortadas («N de M», N > 0) y escalera OK tras E0",
           v.get("validas") == [1, 2, 3, 4, 5] and all(r and not r.startswith("0 de") for r in v.get("recorte", []))
           and e8["veredicto"] == "OK", (v, e8["veredicto"]))
        nc = (S / "respuestas_C3" / "malas" / "NO_CONEXA.txt").read_text()
        hol = (S / "respuestas_C3" / "malas" / "HOLGURA.txt").read_text()
        E3b, sal = recorrido_sint(W, puerto, srv_dir, S, "SINT_C3_E1", "C3", prep3, [caja[0], nc, caja[1], hol, caja[2]],
                                  caja, base_c2=E2 / "real" / "C2")
        v = ultima_json(sal["5"][1])
        e13 = json.loads((E3b / "real" / "C3" / "escalera_C3_E1" / "ESCALERA_C3.json").read_text())
        ok("SINT_C3_E1 · E0: OK, NO_CONEXA, OK, HOLGURA, OK → PENDIENTE_E1; E1 → 8 de 10 → OK",
           v.get("codigos") == ["OK", "NO_CONEXA", "OK", "HOLGURA", "OK"] and e13["veredicto"] == "OK",
           (v.get("codigos"), e13["veredicto"]))
        # --- transporte (punto 1), con sus repeticiones
        transporte_E0(W, puerto, srv_dir, S, prep2, resp, E2b / "real" / "C2" / "escalera_C2" / "ESCALERA_C2.json")
        transporte_E1(W, puerto, srv_dir, S, prep2, resp)
        transporte_E0_y_E1(W, puerto, srv_dir, S, prep2, resp)
        transporte_C3(W, puerto, srv_dir, S, prep3, resp, E2 / "real" / "C2")
        E_rt = real_transporte(W, puerto, srv_dir)
        arnes_reintentos(W, puerto, srv_dir)
        sondas_que_paran(W, puerto, srv_dir)
        palabras_sin_shell(W, puerto, srv_dir)                 # punto 4
        reuso_y_cerrojo(W, puerto, srv_dir)                    # punto 2
        precio(W, puerto, srv_dir)                             # punto 3
        presupuesto(W, puerto)                                 # punto 5
        presupuesto_hoy(W, puerto)                             # con el libro de hoy (la sonda rechazada de las 17:06)
        modelo_devuelto(W, puerto, srv_dir, S, prep2, resp)    # qué acepta la sonda por mantle; E0 con otra forma
        huella_un_solo_uso(W, puerto, srv_dir)                 # la autorización de un solo uso, reforzada
        puertas_ensayo(W, puerto, srv_dir, E2, prep2, S)
        puertas_real(W, E_real, prep2, E_rt)
        diag(W, S, E2, E2b, E_real)
        ok("servidor falso: la cola quedó vacía (ninguna respuesta preparada sin pedir, ninguna llamada de más)",
           not list((srv_dir / "cola").glob("*.json")) and not any(
               json.loads(x).get("cuerpo") is None for x in (srv_dir / "peticiones.jsonl").read_text().splitlines()))
    finally:
        proc.terminate(); proc.wait()
    despues = estado_real()
    ok("después: con_bedrock.sh, tope.json, la fuente del precio y gasto.jsonl reales con el mismo sha que al empezar (el "
       "libro, con sus %d fila(s): no se ha añadido ninguna), y c2c3_terra/real y c2c3_terra/logs igual que al empezar "
       "(nombres, tamaños y fechas)" % despues["gasto.jsonl_filas"], antes == despues, (antes, despues))
    n = sum(x["pasa"] for x in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": hora(), "pasan": n, "total": len(RES), "estado_real": despues,
                                                 "pruebas": RES}, indent=1, ensure_ascii=False) + "\n")
    print("%d de %d · %s" % (n, len(RES), W))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
