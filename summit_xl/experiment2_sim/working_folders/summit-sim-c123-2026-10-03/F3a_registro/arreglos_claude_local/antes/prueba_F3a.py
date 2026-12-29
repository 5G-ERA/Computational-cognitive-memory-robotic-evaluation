#!/usr/bin/env python3
"""Pruebas en frío de F3a: inventario.py, autoridad.py y realizadores.py. 3-oct-2026.

Puerta: ninguna para correrlas. TODO valor de puerta que aparece aquí es DE PRUEBA (constantes *_PRUEBA): no vale
para nada fuera de este fichero. Fuente: plan v1 §9 paso 9 y §F3a (l.356-363); B-V, A5, R18, T3.1, L16.

- Inventario y autoridad: Python puro (Mac /usr/bin/python3 3.9; gpuedge 3.10 con --solo-sin-ros).
- Realizadores: con los dobles de dobles_rclpy.py (mensajes construidos de interfaces_humble/, copiadas de Humble).
  Incluye la EQUIVALENCIA con ccm/habilidad_cruce.py: la original (con --sin-seguridad) y guided_doorway_traversal se
  conducen por el mismo mundo falso y tienen que mandar exactamente la misma secuencia de órdenes.
- Estáticas: lo que no puede aparecer en el código (AST), y la prueba L16 de ../pruebas (si está), sólo leyendo.
Escribe sólo en ./salidas_prueba/ (la borra al empezar). No escribe __pycache__ (ni aquí ni en base/ccm).

  /usr/bin/python3 prueba_F3a.py [--solo-sin-ros] [--ccm DIR]
Sale 0 si todo PASA y 1 si algo FALLA.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import types

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
SALIDAS = os.environ.get("F3A_SALIDAS") or os.path.join(AQUI, "..", "correcciones_astra", "resultados", "suite_F3a")
REPO_CCM = os.path.join(AQUI, "..", "base", "ccm")
PRUEBA_L16 = os.environ.get("PRUEBA_L16") or os.path.normpath(os.path.join(AQUI, "..", "pruebas", "prueba_temas_prohibidos.py"))

RES = []


def comprueba(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond)))
    print(("PASA  " if cond else "FALLA ") + nombre + ("" if cond or not detalle else f"  ·  {detalle}"))
    return bool(cond)


def lanza(exc, fn, *a, contiene=None, **kw):
    """True si fn lanza exc (y su mensaje contiene `contiene`)."""
    try:
        fn(*a, **kw)
    except exc as e:
        return contiene is None or contiene in str(e)
    except Exception:                     # otra excepción: la prueba falla con su nombre
        return False
    return False


def sha(ruta):
    with open(ruta, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def carga_fichero(nombre_mod, ruta):
    spec = importlib.util.spec_from_file_location(nombre_mod, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# =====================================================================================================================
# A · inventario
# =====================================================================================================================
CAUSAS_PRUEBA = ["condicion_paro_antes", "episodio_abortado_antes"]    # VALOR DE PRUEBA (las reales: PH-15)
FIRMA_PRUEBA = "VALOR DE PRUEBA, no es una firma"


def registro(inv, oid, estado, causa=None, **kw):
    ep = oid.rsplit("/", 1)[0]
    r = {"opportunity_id": oid, "episode_id": ep, "terminal_status": estado, "inventory_sha256": inv["inventory_sha256"]}
    if causa is not None:
        r["cause"] = causa
    r.update(kw)
    return r


def prueba_inventario(ccm):
    import inventario as I
    print("\n== A · inventario")
    eps = ["2026-10-xx/ep_001", "2026-10-xx/ep_002", {"episode_id": "2026-10-xx/ep_003", "semilla": 7}]
    inv = I.congela(eps, "por_fase", None, "prueba", "PRUEBA", FIRMA_PRUEBA, aprobado=True, congelado_en="2026-10-03T00:00:00+00:00")
    comprueba("A1 por_fase: 3 episodios → 12 oportunidades con id <episodio>/<fase>",
              inv["n_opportunities"] == 12 and inv["episodes"][0]["opportunities"][1]["opportunity_id"]
              == "2026-10-xx/ep_001/pre_cruce" and len(inv["inventory_sha256"]) == 64 and I.verifica(inv))
    inv_s = I.congela(eps, "salida", None, "prueba", "PRUEBA", FIRMA_PRUEBA, aprobado=True, congelado_en="2026-10-03T00:00:00+00:00")
    comprueba("A2 salida: 3 episodios → 3 oportunidades", inv_s["n_opportunities"] == 3
              and inv_s["episodes"][2]["opportunities"][0]["opportunity_id"] == "2026-10-xx/ep_003/salida")
    inv_b = I.congela(eps, "por_fase", None, "prueba", "PRUEBA", FIRMA_PRUEBA, aprobado=True, congelado_en="2026-10-03T00:00:00+00:00")
    comprueba("A3 congelar dos veces lo mismo da el mismo hash; otra definición, otro",
              inv_b["inventory_sha256"] == inv["inventory_sha256"] != inv_s["inventory_sha256"])
    comprueba("A4a sin definición → FaltaPuerta que nombra PH-03 (también en prueba)",
              lanza(I.FaltaPuerta, I.congela, eps, None, None, "prueba", contiene="PH-03")
              and lanza(I.FaltaPuerta, I.congela, eps, None, CAUSAS_PRUEBA, "real", "PH-03", "x", contiene="PH-03"))
    comprueba("A4b real sin causas de NOT_REACHED → FaltaPuerta que nombra PH-15",
              lanza(I.FaltaPuerta, I.congela, eps, "por_fase", None, "real", "PH-03/PH-15", FIRMA_PRUEBA, contiene="PH-15"))
    comprueba("A4c real sin firma, o con origen PRUEBA → FaltaPuerta",
              lanza(I.FaltaPuerta, I.congela, eps, "por_fase", CAUSAS_PRUEBA, "real", "PH-03/PH-15", None)
              and lanza(I.FaltaPuerta, I.congela, eps, "por_fase", CAUSAS_PRUEBA, "real", "PRUEBA", FIRMA_PRUEBA))
    inv_r = I.congela(eps, "por_fase", CAUSAS_PRUEBA, "real", "PH-03/PH-15 (VALOR DE PRUEBA)", FIRMA_PRUEBA, aprobado=True)
    ancla_prueba = inv_r["inventory_sha256"]  # Capturada antes de las mutaciones; NO ancla PH-23 real.
    comprueba("A5 real con todo → congela, y lleva las causas en el hash", inv_r["not_reached_causes"] == CAUSAS_PRUEBA
              and I.verifica(inv_r))
    comprueba("A6 episodio repetido, vacío o con espacios, y lista vacía → ValueError",
              lanza(ValueError, I.congela, ["a", "a"], "por_fase", None, "prueba")
              and lanza(ValueError, I.congela, [""], "por_fase", None, "prueba")
              and lanza(ValueError, I.congela, [" a"], "por_fase", None, "prueba")
              and lanza(ValueError, I.congela, [], "por_fase", None, "prueba"))
    t1 = json.loads(json.dumps(inv)); t1["episodes"][0]["opportunities"].pop()
    t2 = json.loads(json.dumps(t1)); t2["n_opportunities"] = 11; t2["inventory_sha256"] = I.huella(t2)
    t3 = json.loads(json.dumps(inv)); t3["opportunity_definition"] = "salida"; t3["inventory_sha256"] = I.huella(t3)
    comprueba("A7 tocado después de congelar → InventarioInvalido (hash; y estructura aunque se rehaga el hash)",
              lanza(I.InventarioInvalido, I.verifica, t1) and lanza(I.InventarioInvalido, I.verifica, t2)
              and lanza(I.InventarioInvalido, I.verifica, t3))
    ruta = os.path.join(SALIDAS, "inventario_prueba.json")
    I.guarda(inv, ruta)
    comprueba("A8 guarda y carga; no sobrescribe con otro inventario; el mismo sí",
              I.carga(ruta)["inventory_sha256"] == inv["inventory_sha256"]
              and lanza(I.InventarioInvalido, I.guarda, inv_s, ruta) and I.guarda(inv, ruta) == ruta)
    ids = [o["opportunity_id"] for e in inv["episodes"] for o in e["opportunities"]]
    completos = [registro(inv, i, "DECIDED") for i in ids]
    inf = I.reconcilia(inv, completos)
    comprueba("A9 un registro DECIDED por oportunidad → pasa", inf["pasa"] and inf["by_state"]["DECIDED"] == 12)
    inf = I.reconcilia(inv, completos[:-1])
    comprueba("A10 una oportunidad sin registro → no pasa (OPORTUNIDAD_SIN_REGISTRO)",
              not inf["pasa"] and [f["tipo"] for f in inf["failures"]] == ["OPORTUNIDAD_SIN_REGISTRO"])
    inf = I.reconcilia(inv, completos + [registro(inv, "2026-10-xx/ep_009/parcial", "DECIDED")])
    comprueba("A11 un registro sin oportunidad → no pasa (REGISTRO_SIN_OPORTUNIDAD)",
              not inf["pasa"] and [f["tipo"] for f in inf["failures"]] == ["REGISTRO_SIN_OPORTUNIDAD"])
    inf = I.reconcilia(inv, completos + [registro(inv, ids[0], "TIMEOUT")])
    comprueba("A12 dos registros terminales para una oportunidad → no pasa (REGISTRO_DUPLICADO)",
              not inf["pasa"] and [f["tipo"] for f in inf["failures"]] == ["REGISTRO_DUPLICADO"])
    a = [registro(inv_r, i, "DECIDED") for i in ids]
    a[1] = registro(inv_r, ids[1], "NOT_REACHED")
    a[2] = registro(inv_r, ids[2], "NOT_REACHED", "se_me_ocurre")
    a[3] = registro(inv_r, ids[3], "NOT_REACHED", CAUSAS_PRUEBA[0])
    inf = I.reconcilia(inv_r, a, ancla_prueba)
    comprueba("A13 NOT_REACHED sin causa y con causa fuera de la lista congelada → fallos; con causa admitida, no",
              sorted(f["tipo"] for f in inf["failures"]) == ["CAUSA_NO_ADMITIDA", "NOT_REACHED_SIN_CAUSA"])
    b = list(completos)
    b[0] = registro(inv, ids[0], "SKIPPED")
    b[1] = dict(registro(inv, ids[1], "ABORTED"), inventory_sha256="0" * 64)
    b[2] = dict(registro(inv, ids[2], "DECIDED"), episode_id="otro")
    b[3] = registro(inv, ids[3], "DECIDED", terminal_record_22="DECIDIDO_A_OJO")
    b[4] = registro(inv, ids[4], "DECIDED", terminal_record_22="VALID_DECISION")
    b[5] = registro(inv, ids[5], "PROTOCOL_INVALID", terminal_record_22="PROTOCOL_INVALID")
    b.append("no soy un registro")
    inf = I.reconcilia(inv, b)
    comprueba("A14 estado desconocido, hash de otro inventario, episodio que no cuadra, código §22 inventado y basura"
              " → un fallo cada uno",
              sorted(f["tipo"] for f in inf["failures"]) == sorted(["ESTADO_DESCONOCIDO", "HASH_INVENTARIO_DISTINTO",
                                                                     "EPISODIO_NO_CUADRA", "CODIGO_22_DESCONOCIDO",
                                                                     "REGISTRO_MAL_FORMADO"]), inf["failures"])
    # R18: una condición que para en la aproximación no genera las fronteras posteriores
    ep = "2026-10-xx/ep_001"
    solo_primera = [registro(inv_r, f"{ep}/aproximacion", "DECIDED")]
    resto = [registro(inv_r, f"{ep}/{f}", "NOT_REACHED", CAUSAS_PRUEBA[0]) for f in I.FASES_V54[1:]]
    otros = [registro(inv_r, i, "DECIDED") for i in ids if not i.startswith(ep + "/")]
    i1, i2 = I.reconcilia(inv_r, solo_primera + otros, ancla_prueba), I.reconcilia(inv_r, solo_primera + resto + otros, ancla_prueba)
    comprueba("A15 R18: parar antes deja 3 oportunidades sin registro (no pasa); con NOT_REACHED y causa, pasa con"
              " el denominador entero", not i1["pasa"] and len(i1["failures"]) == 3 and i2["pasa"]
              and i2["n_opportunities"] == 12 and i2["by_state"]["NOT_REACHED"] == 3)
    # las fases del v5.4, leídas del código de ccm/ (sin importarlo: necesita ROS)
    for etiqueta, d in (("base/ccm", ccm),):
        if not os.path.isdir(d):
            comprueba(f"A16 FASES_V54 = bolsa_a_fronteras.FRONTERAS ({etiqueta})", False, f"no existe {d}")
            continue
        fr = gf = None
        for nodo in ast.parse(open(os.path.join(d, "bolsa_a_fronteras.py")).read()).body:
            if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", None) == "FRONTERAS":
                fr = ast.literal_eval(nodo.value)
        for nodo in ast.parse(open(os.path.join(d, "geometria.py")).read()).body:
            if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", None) == "FASES":
                gf = ast.literal_eval(nodo.value)
        comprueba(f"A16 FASES_V54 = bolsa_a_fronteras.FRONTERAS y ⊂ geometria.FASES ({etiqueta})",
                  fr == I.FASES_V54 and gf is not None and set(fr) <= set(gf), f"{fr} / {gf}")
    # la línea de órdenes
    py = sys.executable
    eps_json = os.path.join(SALIDAS, "episodios_prueba.json")
    json.dump(eps, open(eps_json, "w"))
    inv_cli = os.path.join(SALIDAS, "inventario_cli.json")
    r1 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "congela", "--episodios", eps_json, "--modo", "prueba",
                         "--definicion", "por_fase", "--salida", inv_cli], capture_output=True, text=True)
    r2 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "verifica", inv_cli], capture_output=True, text=True)
    inv_c = json.load(open(inv_cli))
    regs = os.path.join(SALIDAS, "registros_prueba.jsonl")
    with open(regs, "w") as fh:
        for o in (o for e in inv_c["episodes"] for o in e["opportunities"]):
            fh.write(json.dumps(registro(inv_c, o["opportunity_id"], "DECIDED")) + "\n")
    r3 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "reconcilia", inv_cli, regs], capture_output=True, text=True)
    with open(regs, "a") as fh:
        fh.write("{esto no es json\n")
    r4 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "reconcilia", inv_cli, regs], capture_output=True, text=True)
    r5 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "congela", "--episodios", eps_json, "--puertas",
                         os.path.join(AQUI, "puertas_inventario.json"), "--salida", os.path.join(SALIDAS, "no.json")],
                        capture_output=True, text=True)
    r6 = subprocess.run([py, os.path.join(AQUI, "inventario.py"), "congela", "--episodios", eps_json, "--definicion",
                         "por_fase", "--salida", os.path.join(SALIDAS, "no2.json")], capture_output=True, text=True)
    comprueba("A17 CLI: congela/verifica/reconcilia salen 0/0/0; una línea ilegible hace 1; real con la plantilla de"
              " puertas sale 3 nombrando PH; real con --definicion no corre",
              (r1.returncode, r2.returncode, r3.returncode, r4.returncode, r5.returncode) == (0, 0, 0, 1, 3)
              and "PH-03" in r5.stderr and r6.returncode != 0 and not os.path.exists(os.path.join(SALIDAS, "no.json")),
              f"{r1.returncode} {r2.returncode} {r3.returncode} {r4.returncode} {r5.returncode} {r6.returncode} "
              f"{r5.stderr.strip()[:120]}")


# =====================================================================================================================
# B · autoridad
# =====================================================================================================================
TABLA_PRUEBA = {"_nota": "VALOR DE PRUEBA", "version": "prueba-1", "origen": "PRUEBA", "firma": None,
                "combinacion": "deniega_prevalece", "por_defecto": "deniega",
                "reglas": [{"id": "P1", "si": {"habilidad": "*", "estado_autoridad": "operador_presente"},
                            "efecto": "permite", "motivo": "prueba"},
                           {"id": "P2", "si": {"habilidad": "guided_doorway_traversal", "modo_evaluacion": "physical"},
                            "efecto": "deniega", "motivo": "prueba"},
                           {"id": "P3", "si": {"habilidad": ["protective_stop"]}, "efecto": "permite"}]}


def pide(h, e, m, **kw):
    return dict({"habilidad": h, "estado_autoridad": e, "modo_evaluacion": m}, **kw)


def prueba_autoridad():
    import autoridad as A
    print("\n== B · autoridad")
    plantilla = json.load(open(os.path.join(AQUI, "autoridad_tabla_PH13.json")))
    comprueba("B1 la tabla que se entrega (vacía) no carga, en ningún modo: FaltaPuerta que nombra PH-13",
              lanza(A.FaltaPuerta, A.Autoridad, plantilla, "real", contiene="PH-13")
              and lanza(A.FaltaPuerta, A.Autoridad, plantilla, "prueba", contiene="PH-13"))
    comprueba("B2 una tabla de PRUEBA carga en prueba y no en real",
              isinstance(A.Autoridad(TABLA_PRUEBA, "prueba"), A.Autoridad)
              and lanza(A.FaltaPuerta, A.Autoridad, TABLA_PRUEBA, "real", contiene="PH-13"))
    real = dict(TABLA_PRUEBA, origen="PH-13", firma="VALOR DE PRUEBA, no es una firma")
    comprueba("B3 con origen PH-13 y firma carga en real", A.Autoridad(real, "real").modo == "real")
    regs = []
    au = A.Autoridad(TABLA_PRUEBA, "prueba", sumidero=regs.append)
    r1 = au.consulta(pide("constrained_traversal", "operador_presente", "shadow", id_peticion="x1"))
    r2 = au.consulta(pide("guided_doorway_traversal", "operador_presente", "physical"))
    r3 = au.consulta(pide("constrained_traversal", "sin_operador", "shadow"))
    r4 = au.consulta(pide("protective_stop", "sin_operador", "physical"))
    comprueba("B4a deniega_prevalece: permite por P1; P2 deniega aunque P1 case; sin regla → por_defecto; lista de"
              " valores", (r1["resultado"], r1["regla_decisiva"], r2["resultado"], r2["regla_decisiva"],
                           r2["reglas_coincidentes"], r3["resultado"], r3["regla_decisiva"], r4["resultado"])
              == ("PERMITIDO", "P1", "DENEGADO", "P2", ["P1", "P2"], "DENEGADO", None, "PERMITIDO"))
    au2 = A.Autoridad(dict(TABLA_PRUEBA, combinacion="primera_coincidencia", por_defecto="permite"), "prueba")
    s1 = au2.consulta(pide("guided_doorway_traversal", "operador_presente", "physical"))
    s2 = au2.consulta(pide("constrained_traversal", "sin_operador", "shadow"))
    comprueba("B4b primera_coincidencia: gana P1 (la primera); sin regla → por_defecto = permite",
              (s1["resultado"], s1["regla_decisiva"], s2["resultado"], s2["regla_decisiva"])
              == ("PERMITIDO", "P1", "PERMITIDO", None))
    malas = {
        "regla sobre holgura": {"id": "M", "si": {"holgura_m": "0.05"}, "efecto": "permite"},
        "regla sobre la condición": {"id": "M", "si": {"condicion": "C3"}, "efecto": "deniega"},
        "regla sobre la fase": {"id": "M", "si": {"habilidad": "*", "fase": "pre_cruce"}, "efecto": "deniega"},
        "regla sobre parámetros": {"id": "M", "si": {"parametros": "x"}, "efecto": "deniega"},
        "efecto raro": {"id": "M", "si": {"habilidad": "*"}, "efecto": "a_veces"},
        "campo de regla de más": {"id": "M", "si": {"habilidad": "*"}, "efecto": "permite", "umbral": 0.2},
    }
    ok = all(lanza(A.TablaInvalida, A.Autoridad, dict(TABLA_PRUEBA, reglas=[r]), "prueba") for r in malas.values())
    ok = ok and lanza(A.TablaInvalida, A.Autoridad, dict(TABLA_PRUEBA, umbral_holgura=0.05), "prueba")
    ok = ok and lanza(A.TablaInvalida, A.Autoridad, dict(TABLA_PRUEBA, reglas=TABLA_PRUEBA["reglas"] * 2), "prueba")
    ok = ok and lanza(A.FaltaPuerta, A.Autoridad, dict(TABLA_PRUEBA, combinacion=None), "prueba")
    ok = ok and lanza(A.TablaInvalida, A.Autoridad, dict(TABLA_PRUEBA, combinacion="mayoria"), "prueba")
    comprueba("B5 tablas que casan sobre holgura, condición, fase o parámetros, campos de más, ids repetidos o"
              " combinación desconocida → rechazadas enteras", ok)
    n0 = len(regs)
    q1 = au.consulta(pide("constrained_traversal", "operador_presente", "shadow", condicion="C3"))
    q2 = au.consulta(pide("constrained_traversal", "operador_presente", "shadow", holgura_m=0.3))
    q3 = au.consulta({"habilidad": "constrained_traversal"})
    q4 = au.consulta("constrained_traversal")
    comprueba("B6 una petición con condición, evidencia, sin claves o que no es un objeto → DENEGADO"
              " (PETICION_INVALIDA) y registrada", all(q["resultado"] == "DENEGADO" and
                                                      q["motivo"].startswith("PETICION_INVALIDA") for q in (q1, q2, q3, q4))
              and len(regs) == n0 + 4)
    comprueba("B7 cada consulta y la carga quedan registradas con seq, hash de la tabla y marca de prueba",
              regs[0]["tipo"] == "carga" and [r["seq"] for r in regs] == list(range(len(regs)))
              and all(r["tabla_sha256"] == au.sha256 and r["valores_de_prueba"] for r in regs))
    jl = os.path.join(SALIDAS, "autoridad_registro.jsonl")
    au3 = A.Autoridad(TABLA_PRUEBA, "prueba", sumidero=A.sumidero_jsonl(jl))
    au3.consulta(pide("constrained_traversal", "operador_presente", "shadow"))
    comprueba("B8 sumidero JSONL: carga + consulta = 2 líneas", len(open(jl).read().splitlines()) == 2)
    prohibidas = ("holgura", "clearance", "fase", "phase", "vano", "doorway", "cruce", "cross", "condicion", "pose",
                  "geometria", "evidencia", "c1", "c2", "c3")
    ident = set()
    for n in ast.walk(ast.parse(open(os.path.join(AQUI, "autoridad.py")).read())):
        if isinstance(n, ast.Name):
            ident.add(n.id)
        elif isinstance(n, ast.Attribute):
            ident.add(n.attr)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            ident.add(n.name)
        elif isinstance(n, ast.arg):
            ident.add(n.arg)
        elif isinstance(n, ast.alias):
            ident.add(n.name)
    malos = sorted(i for i in ident if any(p in i.lower() for p in prohibidas))
    comprueba("B9 (estática, débil) ningún identificador de autoridad.py habla de holgura, fase, vano, cruce o"
              " condición", not malos, malos)
    r = subprocess.run([sys.executable, os.path.join(AQUI, "autoridad.py"), "--tabla",
                        os.path.join(AQUI, "autoridad_tabla_PH13.json")], capture_output=True, text=True)
    comprueba("B10 CLI con la tabla vacía sale 3 nombrando PH-13", r.returncode == 3 and "PH-13" in r.stderr,
              f"{r.returncode} {r.stderr.strip()}")


# =====================================================================================================================
# C · realizadores, con dobles de rclpy
# =====================================================================================================================
PERFIL = "banco_v1"


def puertas_prueba(fichas_sha, **cambios):
    """Valores DE PRUEBA de todas las puertas de los realizadores (los reales: PH-12, PH-13 y la duración sin puerta)."""
    d = {"origen": "PRUEBA", "firma": None,
         "capacidades_sha256": {"valor": fichas_sha, "puerta": "PH-12"},
         "evidencia_vano_sha256": {"valor": None, "puerta": "PH-12"},
         "tope_s": {"valor": {"constrained_traversal": 30.0, "controlled_retreat": 10.0,
                              "guided_doorway_traversal": 90.0}, "puerta": "PH-13"},
         "espera_datos_s": {"valor": 8.0, "puerta": "PRUEBA equivalencia heredada"},
         "sin_vano_s": {"valor": 6.0, "puerta": "PRUEBA equivalencia heredada"},
         "t_cad_s": {"valor": 1.0, "puerta": "PRUEBA equivalencia heredada"}}
    d.update(cambios)
    return d


class MundoPuerta:
    """Un mundo 2D mínimo para conducir la ley de control: base cinemática (para a 0,5 s sin orden, como
    sim2d.py:35,180), láser por trazado de rayos contra rectángulos, odometría perfecta. No hay choque ni holgura de
    verdad: nadie debe necesitarlos."""

    PUERTA = [(1.0, 1.3, 0.371, 3.0), (1.0, 1.3, -3.0, -0.371)]      # vano de 0,742 m, jambas de 0,30 m de fondo

    def __init__(self, d, m, pose0=(0.0, 0.0, 0.0), paredes=PUERTA, hz_scan=3.0, hz_odom=25.0, scan_desde=0.0,
                 scan_hasta=None, temas=("/robot/top_laser/scan", "/robot/robotnik_base_control/odom", "/robot/cmd_vel")):
        self.d, self.m, (self.x, self.y, self.yaw) = d, m, pose0
        self.paredes, self.hz_scan, self.hz_odom, self.scan_hasta = paredes, hz_scan, hz_odom, scan_hasta
        self.tema_scan, self.tema_odom, self.tema_cmd = temas
        self.v = self.w = 0.0
        self.t_cmd = -1e9
        m.oyentes.setdefault(self.tema_cmd, []).append(self._cb_cmd)
        m.al_avanzar.append(self._integra)
        m.programa(0.02, self._odom)
        m.programa(scan_desde + 0.1, self._scan)

    def _cb_cmd(self, msg):
        self.v, self.w, self.t_cmd = msg.linear.x, msg.angular.z, self.m.t

    def _integra(self, ta, tb):
        t = ta
        while t < tb - 1e-12:
            dt = min(0.01, tb - t)
            v, w = (self.v, self.w) if t - self.t_cmd <= 0.5 else (0.0, 0.0)
            self.x += v * math.cos(self.yaw) * dt
            self.y += v * math.sin(self.yaw) * dt
            self.yaw += w * dt
            t += dt

    def _odom(self):
        mods = sys.modules
        o = mods["nav_msgs.msg"].Odometry()
        o.pose.pose.position.x, o.pose.pose.position.y = float(self.x), float(self.y)
        o.pose.pose.orientation.z, o.pose.pose.orientation.w = math.sin(self.yaw / 2), math.cos(self.yaw / 2)
        self.m.emite(self.tema_odom, o)
        self.m.programa(1.0 / self.hz_odom, self._odom)

    def _scan(self):
        import numpy as np
        if self.scan_hasta is not None and self.m.t >= self.scan_hasta:
            return
        s = sys.modules["sensor_msgs.msg"].LaserScan()
        s.angle_min, s.angle_max, s.angle_increment = -2.35619449, 2.35619449, math.radians(0.5)
        s.range_min, s.range_max = 0.45, 25.0
        n = int(round((s.angle_max - s.angle_min) / s.angle_increment)) + 1
        a = self.yaw + s.angle_min + s.angle_increment * np.arange(n)
        ox, oy = self.x - 0.01924 * math.cos(self.yaw), self.y - 0.01924 * math.sin(self.yaw)   # LASER_X negativo
        dx, dy = np.cos(a), np.sin(a)
        dx = np.where(np.abs(dx) < 1e-12, 1e-12, dx)
        dy = np.where(np.abs(dy) < 1e-12, 1e-12, dy)
        mejor = np.full(n, np.inf)
        for (x0, x1, y0, y1) in self.paredes:
            tx1, tx2 = (x0 - ox) / dx, (x1 - ox) / dx
            ty1, ty2 = (y0 - oy) / dy, (y1 - oy) / dy
            tn = np.maximum(np.minimum(tx1, tx2), np.minimum(ty1, ty2))
            tf = np.minimum(np.maximum(tx1, tx2), np.maximum(ty1, ty2))
            golpe = (tn <= tf) & (tn > 0)
            mejor = np.where(golpe & (tn < mejor), tn, mejor)
        s.ranges = [float(r) for r in mejor]
        self.m.emite(self.tema_scan, s)
        self.m.programa(1.0 / self.hz_scan, self._scan)


def prueba_realizadores(ccm):
    import numpy as np  # noqa: F401  (el Mac tiene numpy 2.0.2 en /usr/bin/python3)
    import dobles_rclpy as D
    print("\n== C · realizadores (dobles de rclpy)")
    n_if = D.verifica_interfaces()
    comprueba("C0a interfaces_humble/ cuadra con su SHA256SUMS", n_if == 24, n_if)
    reg = D.Registro()
    m = D.Mundo(reg)
    D.instala(m, reg)
    # Extensiones sólo en los dobles de prueba: timers y mensaje ROS estándar.
    def create_timer(n, dt, cb):
        timer = types.SimpleNamespace(cancelado=False)
        def tick():
            if not timer.cancelado:
                cb()
                n.mundo.programa(dt, tick)
        n.mundo.programa(dt, tick)
        return timer
    D.Nodo.create_timer = create_timer
    D.Nodo.destroy_timer = lambda n, t: setattr(t, "cancelado", True)
    sys.modules["action_msgs.msg"].GoalStatusArray = type("GoalStatusArray", (), {})
    import realizadores as R
    SL, Tw = sys.modules["nav2_msgs.msg"].SpeedLimit, sys.modules["geometry_msgs.msg"].Twist
    comprueba("C0b los dobles se portan como rclpy: int en un float64 y campo inexistente fallan",
              lanza(AssertionError, setattr, SL(), "speed_limit", 1) and lanza(AttributeError, setattr, Tw(), "lineal", 0.0))
    comprueba("C1 import con dobles: cuatro realizadores, todos con ficha en capacidades v0.2",
              sorted(R.REALIZADORES) == ["constrained_traversal", "controlled_retreat", "guided_doorway_traversal",
                                         "protective_stop"])
    ruta_yaml = os.path.join(ccm, "capacidades_summit.yaml")
    fichas = R.Fichas(ruta_yaml=ruta_yaml)
    comprueba("C1b fichas JSON: su fuente es el capacidades_summit.yaml de base/ccm y del repo",
              fichas.fuente_sha256 == sha(ruta_yaml) and (not os.path.exists(os.path.join(REPO_CCM, "capacidades_summit.yaml"))
                                                          or fichas.fuente_sha256 == sha(os.path.join(REPO_CCM, "capacidades_summit.yaml")))
              and all(n in fichas.contenido["habilidades"] for n in R.REALIZADORES))
    rob = json.load(open(os.path.join(AQUI, "robots.json")))
    cfg, fuentes = R.carga_config(os.path.join(AQUI, "config_realizadores.json"), PERFIL)
    cfgdoc = json.load(open(os.path.join(AQUI, "config_realizadores.json")))
    s = rob["contenido"]["summit"]
    comprueba("C1c config: lo que viene de robots.yaml coincide con robots.json, y los dos con robots.yaml de base/ccm",
              (cfg["marco_mapa"], cfg["scan"], cfg["amcl_prohibido"]) == (s["marco_mapa"], s["scan"], s["amcl"])
              and cfgdoc["fuente_robots_yaml_sha256"] == rob["fuente_sha256"] == sha(os.path.join(ccm, "robots.yaml")))
    # --- validación de parámetros contra la ficha
    V = R.valida_parametros
    casos = [
        ("constrained_traversal", {"max_speed_mps": 0.2}, []), ("constrained_traversal", {"max_speed_mps": 0}, []),
        ("constrained_traversal", {"max_speed_mps": 0.30}, []),
        ("constrained_traversal", {"max_speed_mps": 0.31}, ["FUERA_DE_RANGO:max_speed_mps"]),
        ("constrained_traversal", {}, ["FALTA:max_speed_mps"]),
        ("constrained_traversal", {"max_speed_mps": 0.2, "metros": 1.0}, ["SOBRA:metros"]),
        ("constrained_traversal", {"max_speed_mps": True}, ["TIPO:max_speed_mps"]),
        ("constrained_traversal", {"max_speed_mps": "0.2"}, ["TIPO:max_speed_mps"]),
        ("constrained_traversal", {"max_speed_mps": float("nan")}, ["NO_FINITO:max_speed_mps"]),
        ("constrained_traversal", {"max_speed_mps": float("inf")}, ["NO_FINITO:max_speed_mps"]),
        ("guided_doorway_traversal", {"metros": 1.5}, ["FALTA:max_speed_mps"]),
        ("guided_doorway_traversal", {"metros": 1.5, "max_speed_mps": 0.0}, ["FUERA_DE_RANGO:max_speed_mps"]),
        ("controlled_retreat", {"distancia_m": 0.2, "max_speed_mps": 0.05}, []),
        ("protective_stop", {}, []), ("protective_stop", {"x": 1}, ["SOBRA:x"]),
        ("observation_repositioning", {}, []), ("teletransporte", {}, ["HABILIDAD_DESCONOCIDA:teletransporte"]),
    ]
    malos = [(h, p, V(h, p, fichas), e) for h, p, e in casos if V(h, p, fichas) != e]
    comprueba("C2a valida_parametros: todos los del esquema, sin defectos ni recortes; tipo, finito y rango (inclusivo)",
              not malos, malos)
    # diferencial con validador.py (base/ccm), donde los dos opinan: rango y tipo de lo que viene
    sys.modules.setdefault("yaml", types.ModuleType("yaml"))          # validador importa yaml; aquí no se usa
    val = carga_fichero("validador_base", os.path.join(ccm, "validador.py"))
    difs = []
    for h in ("constrained_traversal", "guided_doorway_traversal", "controlled_retreat"):
        esq = fichas.esquema(h)
        for nombre in esq:
            for v in (-0.1, 0.0, 0.005, 0.01, 0.05, 0.1, 0.10000001, 0.2, 0.3, 0.30000001, 0.5, 2.0, 2.1, 3, True):
                p = {k: (v if k == nombre else esq[k]["min"]) for k in esq}
                a = set(val.valida({"skill": h, "parameters": p}, fichas.contenido, "replay")) & \
                    {"INVALID_PARAMETER_SCHEMA", "OUT_OF_RANGE_PARAMETER"}
                b = V(h, p, fichas)
                if bool(a) != bool(b):
                    difs.append((h, p, sorted(a), b))
    comprueba("C2b diferencial con validador.py: en tipo y rango dicen lo mismo (el realizador además exige todos y"
              " finitos)", not difs, difs[:4])

    def contexto(mundo, config=None, puertas=None, modo="prueba", **kw):
        D.pon_mundo(mundo)
        nodo = sys.modules["rclpy.node"].Node("prueba_F3a")
        p = R.Puertas(puertas if puertas is not None else puertas_prueba(fichas.fuente_sha256), modo)
        return R.Contexto(nodo, config or cfg, fichas, p, fuentes=fuentes, reloj=mundo.reloj, ccm_dir=ccm, **kw)

    META = {"meta": {"x": 1.779, "y": -5.2, "yaw": -1.686}}           # una meta cualquiera (las reales: PH-14)
    NAV, LIM, BU = "/robot/navigate_to_pose", "/robot/speed_limit", "/robot/backup"

    def mundo_nav(guion=None, suscriptores=("controller_server",)):
        mm = D.Mundo(reg)
        mm.acciones[NAV] = guion or D.GuionAccion(t_resultado=2.0)
        mm.suscriptores_externos[LIM] = list(suscriptores)
        return mm

    # C3 éxito
    mm = mundo_nav(D.GuionAccion(t_resultado=2.0, feedback=[(0.5, {"distance_remaining": 1.0})]))
    ctx = contexto(mm)
    ct = R.ConstrainedTraversal(ctx)
    r = ct.ejecuta({"max_speed_mps": 0.2}, META)
    lims = mm.de_tema(LIM)
    g = mm.acciones[NAV].objetivos
    orden = [e for e in mm.diario if e[1] in ("publica", "objetivo")]
    comprueba("C3 constrained_traversal: SpeedLimit {percentage false, speed_limit 0.2 exacto} ANTES del objetivo;"
              " meta en robot_map; COMPLETADO marcado de prueba",
              r["estado"] == "COMPLETADO" and r["motivo"] == "NAV2_SUCCEEDED" and len(lims) == 1
              and lims[0][1].percentage is False and lims[0][1].speed_limit == 0.2
              and orden[0] == (orden[0][0], "publica", LIM) and orden[1][1:] == ("objetivo", NAV)
              and len(g) == 1 and g[0][1].pose.header.frame_id == "robot_map"
              and abs(g[0][1].pose.pose.position.x - 1.779) < 1e-12 and r["valores_de_prueba"] is True
              and r["ultimo_feedback"]["distance_remaining"] == 1.0, r)
    # C4/C5 sin suscriptor del límite, o sólo uno que no es Nav2
    for etiqueta, subs in (("C4 sin nadie suscrito al límite", ()), ("C5 suscrito sólo un 'echo', no Nav2", ("echo",))):
        mm = mundo_nav(suscriptores=subs)
        r = R.ConstrainedTraversal(contexto(mm)).ejecuta({"max_speed_mps": 0.2}, META)
        comprueba(f"{etiqueta} → NO_EJECUTADO SIN_SUSCRIPTOR_LIMITE, sin límite ni objetivo",
                  (r["estado"], r["motivo"]) == ("NO_EJECUTADO", "SIN_SUSCRIPTOR_LIMITE") and not mm.de_tema(LIM)
                  and not mm.acciones[NAV].objetivos, r["motivo"])
    mm = D.Mundo(reg)
    mm.suscriptores_externos[LIM] = ["controller_server"]
    r = R.ConstrainedTraversal(contexto(mm)).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C6 sin servidor de NavigateToPose → NO_EJECUTADO SIN_SERVIDOR, nada publicado",
              (r["estado"], r["motivo"]) == ("NO_EJECUTADO", "SIN_SERVIDOR") and not mm.publicados)
    mm = mundo_nav(D.GuionAccion(acepta=False))
    r = R.ConstrainedTraversal(contexto(mm)).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C7 objetivo rechazado → NO_EJECUTADO OBJETIVO_RECHAZADO", (r["estado"], r["motivo"]) ==
              ("NO_EJECUTADO", "OBJETIVO_RECHAZADO"))
    mm = mundo_nav(D.GuionAccion(resultado="ABORTED", t_resultado=1.0))
    r = R.ConstrainedTraversal(contexto(mm)).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C8 Nav2 aborta → FALLIDO NAV2_ABORTED", (r["estado"], r["motivo"]) == ("FALLIDO", "NAV2_ABORTED"))
    mm = mundo_nav(D.GuionAccion(resultado=None))
    ctx = contexto(mm, puertas=puertas_prueba(fichas.fuente_sha256, tope_s={"valor": {"constrained_traversal": 3.0},
                                                                            "puerta": "PH-13"}))
    t0 = mm.t
    r = R.ConstrainedTraversal(ctx).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C9 sin resultado en el tope (3 s de prueba) → TIEMPO_AGOTADO, objetivo cancelado y confirmado",
              (r["estado"], r["motivo"]) == ("TIEMPO_AGOTADO", "TIEMPO") and r["cancelacion_objetivo"]["estado_final"]
              == "CANCELED" and 3.0 <= mm.t - t0 < 3.5, (r.get("cancelacion_objetivo"), mm.t - t0))
    mm = mundo_nav(D.GuionAccion(resultado=None))
    ctx = contexto(mm)
    mm.programa(1.0, lambda: ctx.cancelacion.activa("ejecutor de prueba"))
    r = R.ConstrainedTraversal(ctx).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C10 cancelación del ejecutor a mitad → CANCELADO y objetivo cancelado",
              r["estado"] == "CANCELADO" and r["cancelacion_objetivo"]["estado_final"] == "CANCELED", r["motivo"])
    cfg_seg = dict(cfg, eventos_seguridad="/seguridad/eventos")
    Str = sys.modules["std_msgs.msg"].String
    mm = mundo_nav(D.GuionAccion(resultado=None))
    ctx = contexto(mm, config=cfg_seg)
    mm.programa(0.5, lambda: mm.emite("/seguridad/eventos", Str(data=json.dumps({"tipo": "asignacion", "causa": "ASIGNA"}))))
    mm.programa(1.0, lambda: mm.emite("/seguridad/eventos", Str(data="{no es json")))
    mm.programa(1.5, lambda: mm.emite("/seguridad/eventos", Str(data=json.dumps(
        {"seq": 7, "tipo": "intervencion", "causa": "OBSTACULO"}))))
    r = R.ConstrainedTraversal(ctx).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C11 intervención del nodo de seguridad → SEGURIDAD:OBSTACULO y objetivo cancelado; una asignación y un"
              " JSON roto no paran", (r["estado"], r["motivo"]) == ("SEGURIDAD", "SEGURIDAD:OBSTACULO")
              and r["cancelacion_objetivo"]["estado_final"] == "CANCELED"
              and any(e["que"] == "evento_seguridad_ilegible" for e in r["eventos"]), r["motivo"])
    mm = mundo_nav()
    r = R.ConstrainedTraversal(contexto(mm)).ejecuta({"max_speed_mps": 0.0}, META)
    comprueba("C12 max_speed_mps = 0,0 (dentro del esquema v0.2) → NO_EJECUTADO VALOR_NO_REALIZABLE: en SpeedLimit 0,0"
              " es SIN límite", (r["estado"], r["motivo"]) == ("NO_EJECUTADO", "VALOR_NO_REALIZABLE")
              and not mm.publicados and not mm.acciones[NAV].objetivos)
    mm = mundo_nav()
    ct = R.ConstrainedTraversal(contexto(mm))
    rs = [ct.ejecuta(p, META) for p in ({"max_speed_mps": 0.35}, {}, {"max_speed_mps": 0.2, "x": 1})]
    comprueba("C13 parámetros fuera de rango, ausentes o de más → NO_EJECUTADO PARAMETROS_INVALIDOS, nada enviado",
              all((x["estado"], x["motivo"]) == ("NO_EJECUTADO", "PARAMETROS_INVALIDOS") for x in rs)
              and not mm.publicados and not mm.acciones[NAV].objetivos)
    comprueba("C14 sin meta → FaltaPuerta que nombra PH-14", lanza(R.FaltaPuerta, ct.ejecuta, {"max_speed_mps": 0.2}, {},
                                                                    contiene="PH-14"))
    # modo real: puertas
    plant = json.load(open(os.path.join(AQUI, "puertas_realizadores.json")))
    comprueba("C15a modo real con la plantilla de puertas → FaltaPuerta", lanza(R.FaltaPuerta, R.Puertas, plant, "real"))
    firmado = dict(plant, origen="PH-12/PH-13 (VALOR DE PRUEBA)", firma="VALOR DE PRUEBA, no es una firma")
    mm = mundo_nav()
    ct = R.ConstrainedTraversal(contexto(mm, puertas=firmado, modo="real"))
    comprueba("C15b real, firmado pero sin el hash de la ficha → FaltaPuerta PH-12; nada publicado",
              lanza(R.FaltaPuerta, ct.ejecuta, {"max_speed_mps": 0.2}, META, contiene="PH-12") and not mm.publicados)
    con_ficha = dict(firmado, capacidades_sha256={"valor": fichas.fuente_sha256, "puerta": "PH-12"})
    ct = R.ConstrainedTraversal(contexto(mm, puertas=con_ficha, modo="real"))
    comprueba("C15c real con la ficha pero sin tope → FaltaPuerta PH-13; nada publicado",
              lanza(R.FaltaPuerta, ct.ejecuta, {"max_speed_mps": 0.2}, META, contiene="PH-13") and not mm.publicados)
    otra = dict(con_ficha, capacidades_sha256={"valor": "0" * 64, "puerta": "PH-12"})
    ct = R.ConstrainedTraversal(contexto(mm, puertas=otra, modo="real"))
    comprueba("C15d real con otra ficha aprobada → ErrorConfig", lanza(R.ErrorConfig, ct.ejecuta, {"max_speed_mps": 0.2}, META))
    ps = R.ProtectiveStop(contexto(mm, puertas=con_ficha, modo="real"))
    ps.ctx.config["duracion_protective_stop"] = None
    comprueba("C15e protective_stop sin política aprobada → FaltaPuerta PH-13",
              lanza(R.FaltaPuerta, ps.ejecuta, {}, contiene="PH-13") and not mm.publicados)
    mm = mundo_nav()
    ctx = contexto(mm)
    ctx.cancelacion.activa("previa")
    r = R.ConstrainedTraversal(ctx).ejecuta({"max_speed_mps": 0.2}, META)
    comprueba("C16 con la cancelación activa no arranca: NO_EJECUTADO CANCELACION_ACTIVA",
              (r["estado"], r["motivo"]) == ("NO_EJECUTADO", "CANCELACION_ACTIVA") and not mm.publicados)
    # C17 controlled_retreat
    mm = D.Mundo(reg)
    mm.acciones[BU] = D.GuionAccion(t_resultado=1.5)
    r = R.ControlledRetreat(contexto(mm)).ejecuta({"distancia_m": 0.2, "max_speed_mps": 0.05})
    gb = mm.acciones[BU].objetivos[0][1]
    comprueba("C17a controlled_retreat: BackUp con target.x = -0.2, speed = -0.05, time_allowance = tope (10 s de"
              " prueba) → COMPLETADO", r["estado"] == "COMPLETADO" and gb.target.x == -0.2 and gb.speed == -0.05
              and (gb.time_allowance.sec, gb.time_allowance.nanosec) == (10, 0) and gb.target.y == 0.0, r)
    mm = D.Mundo(reg)
    mm.acciones[BU] = D.GuionAccion(resultado="ABORTED")
    cr = R.ControlledRetreat(contexto(mm))
    r1 = cr.ejecuta({"distancia_m": 0.2, "max_speed_mps": 0.05})
    r2 = cr.ejecuta({"distancia_m": 0.6, "max_speed_mps": 0.05})
    comprueba("C17b BackUp aborta → FALLIDO; distancia 0,6 (> 0,50) → NO_EJECUTADO sin objetivo",
              r1["estado"] == "FALLIDO" and r2["motivo"] == "PARAMETROS_INVALIDOS" and len(mm.acciones[BU].objetivos) == 1)
    comprueba("C17c duracion_msg: 2,5 s → (2, 500000000); 0,9999999999 → (1, 0)",
              (R.duracion_msg(2.5).sec, R.duracion_msg(2.5).nanosec) == (2, 500000000)
              and (R.duracion_msg(0.9999999999).sec, R.duracion_msg(0.9999999999).nanosec) == (1, 0))
    # C18 protective_stop
    mm = D.Mundo(reg)
    mm.acciones[NAV] = D.GuionAccion(resultado=None)
    mm.acciones[BU] = D.GuionAccion(resultado=None)
    D.pon_mundo(mm)
    ajeno = sys.modules["rclpy.node"].Node("ajeno")
    ca = sys.modules["rclpy.action"].ActionClient(ajeno, sys.modules["nav2_msgs.action"].NavigateToPose, NAV)
    fa = ca.send_goal_async(sys.modules["nav2_msgs.action"].NavigateToPose.Goal())
    while not fa.done():
        mm.gira(ajeno, 0.05)
    ctx = contexto(mm)
    t0 = mm.t
    mm.programa(0.5, ctx.finaliza_episodio)
    r = R.ProtectiveStop(ctx).ejecuta({})
    ceros = mm.de_tema("/robot/cmd_vel")
    pet = mm.acciones[NAV].cancelaciones_generales + mm.acciones[BU].cancelaciones_generales
    comprueba("C18a protective_stop: cero en el acto, CancelGoal con id y sello a cero en las dos acciones, el objetivo"
              " ajeno queda CANCELED, cancelación compartida activa, cero hasta fin de episodio a 0,5 s (prueba); sin estado terminal externo → FALLIDO",
              r["estado"] == "FALLIDO" and r["motivo"] == "CANCELACION_NO_CONFIRMADA" and ceros and ceros[0][0] == t0 and all(c.linear.x == 0.0 and c.angular.z == 0.0
                                                                                  for _, c in ceros)
              and len(pet) == 2 and all(all(int(b) == 0 for b in q.goal_info.goal_id.uuid) and q.goal_info.stamp.sec == 0
                                        for _, q in pet)
              and fa.result().terminal == "CANCELED" and ctx.cancelacion.activada() and mm.t - t0 >= 0.5
              and len(ceros) >= 10 and r["cancelaciones"][NAV]["objetivos_cancelando"] == 1, (r, len(ceros)))
    mm = D.Mundo(reg)
    mm.acciones[NAV] = D.GuionAccion()
    mm.acciones[BU] = D.GuionAccion(servicio_cancel=False)
    ctx = contexto(mm)
    ctx.cancelacion.activa("ya estaba")
    mm.programa(0.5, ctx.finaliza_episodio)
    r = R.ProtectiveStop(ctx).ejecuta({})
    comprueba("C18b sin servicio de cancelación en BackUp → FALLIDO CANCELACION_NO_CONFIRMADA, pero el"
              " cero sale igual; corre aunque la cancelación ya estuviera activa",
              (r["estado"], r["motivo"]) == ("FALLIDO", "CANCELACION_NO_CONFIRMADA")
              and len(mm.de_tema("/robot/cmd_vel")) >= 10, r["motivo"])
    r = R.ProtectiveStop(contexto(D.Mundo(reg))).ejecuta({"x": 1})
    comprueba("C18c protective_stop con parámetros → NO_EJECUTADO PARAMETROS_INVALIDOS", r["motivo"] == "PARAMETROS_INVALIDOS")
    # C19 equivalencia con habilidad_cruce.py
    prueba_equivalencia(D, R, reg, ccm, contexto, fichas)
    # C21 sin oráculos
    malo = dict(json.load(open(os.path.join(AQUI, "config_realizadores.json"))))
    malo["perfiles"] = {"x": dict(malo["perfiles"][PERFIL], scan={"valor": "/sim/choque", "fuente": "prueba"})}
    ruta_mala = os.path.join(SALIDAS, "config_mala.json")
    json.dump(malo, open(ruta_mala, "w"))
    ok = lanza(R.ErrorOraculo, R.carga_config, ruta_mala, "x")
    for tema in ("/sim/holgura", "/robot/amcl_pose", "/tf", "tf", "/robot/../sim/choque", "/verdad/pose"):
        ok = ok and lanza(R.ErrorOraculo, R.GuidedDoorwayTraversal, contexto(D.Mundo(reg), config=dict(cfg, odom=tema)))
    ok = ok and lanza(R.ErrorOraculo, R.ConstrainedTraversal, contexto(D.Mundo(reg), config=dict(cfg, eventos_seguridad="/sim/x")))
    comprueba("C21a lista blanca: una config con /sim/* no carga; suscribirse a /sim/*, AMCL, la tf o fuera de /robot/ y"
              " /seguridad/ → ErrorOraculo", ok)
    cfg_robot, _ = R.carga_config(os.path.join(AQUI, "config_realizadores.json"), "robot")
    ok = all(lanza(R.ErrorConfig, c, contexto(D.Mundo(reg), config=cfg_robot), contiene="sin comprobar")
             for c in (R.ConstrainedTraversal, R.ControlledRetreat, R.ProtectiveStop))
    comprueba("C21c perfil «robot»: lo que está sin comprobar (acciones y límite de Nav2) impide crear los realizadores"
              " de Nav2 y protective_stop (ErrorConfig «sin comprobar»)", ok)
    argv, sys.argv = sys.argv, ["realizadores.py", "--puertas", os.path.join(AQUI, "puertas_realizadores.json")]
    import io
    import contextlib
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            R.main()
        rc = 0
    except SystemExit as e:
        rc = e.code
    finally:
        sys.argv = argv
    out = buf.getvalue()
    comprueba("C22 plantilla sale 3: PH-12/PH-13 y plazos guiados pendientes",
              rc == 3 and "PH-12" in out and "PH-13" in out and "espera_datos_s" in out and "sin_vano_s" in out, f"rc={rc}")


def prueba_equivalencia(D, R, reg, ccm, contexto, fichas):
    """La original (base/ccm/habilidad_cruce.py, --sin-seguridad) y guided_doorway_traversal, por el mismo mundo."""
    hab = carga_fichero("habilidad_cruce_original", os.path.join(ccm, "habilidad_cruce.py"))
    esc = {
        "centrado": dict(pose0=(0.0, 0.0, 0.0)),
        "desviado": dict(pose0=(0.0, 0.05, 0.08)),
        "sin_puerta": dict(paredes=[]),
        "laser_mudo": dict(scan_hasta=1003.0),
        "tope_4s": dict(tope=4.0),
        "sin_datos": dict(scan_desde=100.0),
        "lejos": dict(pose0=(-0.4, -0.04, -0.06), metros=2.0),
    }
    temas_orig, temas_nuevo = set(), set()
    for nombre, e in esc.items():
        e = dict(e)
        tope, metros = e.pop("tope", 90.0), e.pop("metros", 1.5)
        salidas = []
        for cual in ("original", "nuevo"):
            mm = D.Mundo(reg)
            D.pon_mundo(mm)
            MundoPuerta(D, mm, **e)
            if cual == "original":
                hab.time = types.SimpleNamespace(time=mm.reloj)          # su reloj, el del mundo
                a = argparse.Namespace(metros=metros, max_speed=0.06, tope=tope, sin_seguridad=True,
                                       scan="/robot/top_laser/scan", odom="/robot/robotnik_base_control/odom",
                                       cmd="/robot/cmd_vel", csv=None, json=None)
                n = hab.Habilidad(a)
                try:
                    motivo, dist, _ = n.corre()
                finally:
                    n.publica(0.0, 0.0)                                   # el finally de su main()
                temas_orig |= set(mm.temas_suscritos)
                dist = round(dist, 3)
            else:
                p = puertas_prueba(fichas.fuente_sha256, tope_s={"valor": {"guided_doorway_traversal": tope}, "puerta": "PH-13"})
                rz = R.GuidedDoorwayTraversal(contexto(mm, puertas=p))
                r = rz.ejecuta({"metros": metros, "max_speed_mps": 0.06})
                motivo, dist = r["motivo"], r.get("metros_recorridos")
                temas_nuevo |= set(mm.temas_suscritos)
            cmds = [(round(t - 1000.0, 9), c.linear.x, c.angular.z) for t, c in mm.de_tema("/robot/cmd_vel")]
            salidas.append((motivo, dist, cmds))
        (mo, do, co), (mn, dn, cn) = salidas
        mov_o = [c for c in co if c[1] or c[2]]
        if nombre == "sin_datos":
            ok = mo == mn == "SIN_DATOS" and not mov_o and all(not (c[1] or c[2]) for c in cn)
        elif nombre == "sin_puerta":       # no ve el vano: nunca manda movimiento, sólo ceros
            ok = mo == mn == "SIN_VANO" and do == dn and co == cn and not mov_o
        else:
            ok = mo == mn and abs(do - dn) <= 0.003 and (co == cn if nombre != "tope_4s" else
                  all(c in co for c in cn if c[1] or c[2])) and len(mov_o) > 0
        comprueba(f"C19 equivalencia con habilidad_cruce.py · {nombre}: mismo final ({mo}), misma distancia ({do}) y"
                  f" la misma secuencia de {len(co)} órdenes", ok,
                  f"original {mo} {do} {len(co)} órdenes · nuevo {mn} {dn} {len(cn)} · primera diferencia "
                  f"{next(((i, a, b) for i, (a, b) in enumerate(zip(co, cn)) if a != b), None)}")
        if nombre == "centrado":
            comprueba("C19b el mundo de prueba es útil: en «centrado» la original llega (LLEGÓ)", mo == "LLEGÓ", mo)
    comprueba("C21b la original se suscribe a /sim/holgura y /sim/choque; el realizador a nada de /sim/ ni a la tf",
              {"/sim/holgura", "/sim/choque"} <= temas_orig and not any(t.startswith("/sim") or t in ("/tf", "/tf_static")
                                                                         for t in temas_nuevo), sorted(temas_nuevo))
    # cancelación y seguridad en la habilidad
    mm = D.Mundo(reg)
    D.pon_mundo(mm)
    MundoPuerta(D, mm)
    ctx = contexto(mm, config=None)
    rz = R.GuidedDoorwayTraversal(ctx)
    mm.programa(5.0, lambda: ctx.cancelacion.activa("prueba"))
    r = rz.ejecuta({"metros": 1.5, "max_speed_mps": 0.06})
    cmds = mm.de_tema("/robot/cmd_vel")
    comprueba("C20a guided: cancelación a mitad → CANCELADO y las últimas 6 órdenes son cero",
              r["estado"] == "CANCELADO" and all(c.linear.x == 0.0 and c.angular.z == 0.0 for _, c in cmds[-6:])
              and any(c.linear.x for _, c in cmds), r["motivo"])
    mm = D.Mundo(reg)
    D.pon_mundo(mm)
    MundoPuerta(D, mm)
    import json as _j
    Str = sys.modules["std_msgs.msg"].String
    ctx = contexto(mm, config=None)
    ctx.config["eventos_seguridad"] = "/seguridad/eventos"
    rz = R.GuidedDoorwayTraversal(ctx)
    mm.programa(4.0, lambda: mm.emite("/seguridad/eventos", Str(data=_j.dumps({"tipo": "intervencion", "causa": "SIN_HOLGURA"}))))
    r = rz.ejecuta({"metros": 1.5, "max_speed_mps": 0.06})
    comprueba("C20b guided: intervención de seguridad → SEGURIDAD:SIN_HOLGURA", r["motivo"] == "SEGURIDAD:SIN_HOLGURA", r["motivo"])
    mm = D.Mundo(reg)
    D.pon_mundo(mm)
    rz = R.GuidedDoorwayTraversal(contexto(mm))
    r = rz.ejecuta({"metros": 1.5})
    comprueba("C20c guided sin max_speed_mps → NO_EJECUTADO, sin una sola orden (no hay 0,06 por defecto)",
              r["motivo"] == "PARAMETROS_INVALIDOS" and not mm.publicados)
    plant = json.load(open(os.path.join(AQUI, "puertas_realizadores.json")))
    firmado = dict(plant, origen="PH-12/PH-13 (VALOR DE PRUEBA)", firma="VALOR DE PRUEBA, no es una firma",
                   capacidades_sha256={"valor": fichas.fuente_sha256, "puerta": "PH-12"},
                   tope_s={"valor": {"guided_doorway_traversal": 90.0}, "puerta": "PH-13"})
    rz = R.GuidedDoorwayTraversal(contexto(mm, puertas=firmado, modo="real"))
    ok1 = lanza(R.FaltaPuerta, rz.ejecuta, {"metros": 1.5, "max_speed_mps": 0.06}, contiene="PH-12")
    otro = dict(firmado, evidencia_vano_sha256={"valor": "0" * 64, "puerta": "PH-12"})
    rz = R.GuidedDoorwayTraversal(contexto(mm, puertas=otro, modo="real"))
    ok2 = lanza(R.ErrorConfig, rz.ejecuta, {"metros": 1.5, "max_speed_mps": 0.06})
    comprueba("C20d guided en real: sin el hash de evidencia_vano → FaltaPuerta PH-12; con otro hash → ErrorConfig;"
              " nada publicado", ok1 and ok2 and not mm.publicados)
    comprueba("C20e la evidencia_vano que carga es la de base/ccm (hash del fichero)",
              rz.ev_sha256 == sha(os.path.join(ccm, "evidencia_vano.py")))


# =====================================================================================================================
# D · estáticas
# =====================================================================================================================
def prueba_estaticas():
    print("\n== D · estáticas")
    arbol = ast.parse(open(os.path.join(AQUI, "realizadores.py")).read())
    docs = set()
    for n in ast.walk(arbol):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            docs.add(id(n.body[0].value))
    nombres, cadenas = set(), []
    for n in ast.walk(arbol):
        if isinstance(n, ast.Name):
            nombres.add(n.id)
        elif isinstance(n, ast.Attribute):
            nombres.add(n.attr)
        elif isinstance(n, ast.alias):
            nombres.add(n.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            cadenas.append(n.value)
    vetados = {"holgura_lado", "holgura_barrido", "holgura_todas_direcciones", "holgura_cuerpo", "fase_cruce",
               "pasillo_frontal", "SeguridadComun", "seguridad_comun", "c1_waffle", "decide", "validador", "geometria",
               "lookup_transform", "can_transform", "Buffer", "TransformListener", "tf2_ros", "verdad_holg", "choque"}
    comprueba("D1 realizadores.py no usa holguras, fase, la seguridad en proceso, C1, el validador ni la tf",
              not (nombres & vetados), sorted(nombres & vetados))
    comprueba("D2 realizadores.py no tiene ninguna cadena (fuera de docstrings) con /sim", not [c for c in cadenas if "/sim" in c],
              [c for c in cadenas if "/sim" in c])
    if not os.path.exists(PRUEBA_L16):
        comprueba("D3 prueba L16 de ../pruebas sobre realizadores, inventario y autoridad", False, "no está: NO CORRIDA")
        return
    r = subprocess.run([sys.executable, PRUEBA_L16, "--dir", AQUI, "--ficheros", "realizadores.py", "inventario.py",
                        "autoridad.py", "--config"], capture_output=True, text=True)
    with open(os.path.join(SALIDAS, "prueba_L16_salida.txt"), "w") as fh:
        fh.write(f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    comprueba("D3 prueba_temas_prohibidos.py (../pruebas, --banco tf-verdad, falla cerrado) sobre realizadores, inventario"
              " y autoridad sale 0", r.returncode == 0, f"rc={r.returncode}; ver salidas_prueba/prueba_L16_salida.txt")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--solo-sin-ros", action="store_true", help="sólo inventario y autoridad")
    ap.add_argument("--ccm", default=os.environ.get("CCM_DIR") or os.path.normpath(os.path.join(AQUI, "..", "base", "ccm")))
    a = ap.parse_args()
    shutil.rmtree(SALIDAS, ignore_errors=True)
    os.makedirs(SALIDAS)
    print(f"python {sys.version.split()[0]} · ccm {a.ccm}")
    secciones = [("A", prueba_inventario, (a.ccm,)), ("B", prueba_autoridad, ())]
    if not a.solo_sin_ros:
        secciones += [("C", prueba_realizadores, (a.ccm,)), ("D", prueba_estaticas, ())]
    for letra, fn, args in secciones:
        try:
            fn(*args)
        except Exception as e:            # una excepción es un fallo de la sección, no un aborto mudo
            import traceback
            comprueba(f"{letra}! la sección {letra} terminó con una excepción", False,
                      f"{type(e).__name__}: {e} · {traceback.format_exc().splitlines()[-3].strip()}")
    if not a.solo_sin_ros:
        regresion = os.environ.get("ASTRA_PRUEBAS") or os.path.join(AQUI, "..", "correcciones_astra", "prueba_h5_h8.py")
        r = subprocess.run([sys.executable, "-B", regresion, "--grupo", "realizadores", "--realizadores",
                            os.path.join(AQUI, "realizadores.py")], capture_output=True, text=True, timeout=15)
        with open(os.path.join(SALIDAS, "H7_H8.txt"), "w") as fh:
            fh.write(r.stdout + r.stderr + f"\nrc={r.returncode}\n")
        comprueba("Y H7/H8 contraejemplos adversariales", r.returncode == 0, r.stderr[-1500:])
    n_ok = sum(1 for _, ok in RES if ok)
    print(f"\n{n_ok} PASA · {len(RES) - n_ok} FALLA")
    sys.exit(0 if n_ok == len(RES) else 1)


if __name__ == "__main__":
    main()
