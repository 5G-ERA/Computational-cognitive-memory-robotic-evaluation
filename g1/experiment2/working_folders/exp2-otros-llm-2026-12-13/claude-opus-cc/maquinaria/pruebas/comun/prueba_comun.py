#!/usr/bin/env python3
"""Pruebas de maquinaria/comun · ronda 3 · 3-dic-2026 · sin modelos ni red.

    /usr/bin/python3 -I -B prueba_comun.py

Escribe aquí al lado RESULTADO.txt (lo mismo que sale en pantalla) y MANIFIESTO.txt (huellas de comun/, de este
fichero y del resultado). Todos los datos de las pruebas son sintéticos y están escritos aquí. Sólo leen datos de verdad, y
dan SÓLO recuentos:
  · la prueba de conflicto y la cota sin modelo R0 (suficiencia de v1) sobre eventos/eventos_S1.jsonl (de desarrollo), que
    pide el encargo, y la tabla de la coordinación (revision/cota_sin_modelo_familias.txt) reproducida fila a fila;
  · las rutas fijas de la fuente de D2-B, SÓLO por metadatos (lstat de cada tramo y realpath): no se abren;
  · la regla escrita de atribución sobre los tres paquetes (eventos_TB_v2, S1 y S3: 0 atribuibles, decisión 1);
  · y, aparte y señalado, el acuerdo de v1 con c_TB sobre eventos/eventos_TB_v2.jsonl.
La comprobación de las declaraciones de clase mira sólo la FORMA de los tres paquetes (qué campos son null). D2-B NO se
abre: el guion de D2-B se prueba con una copia SINTÉTICA de su mismo formato, en un proceso aparte con sus rutas cambiadas
en memoria, y lo que impide leer D2-B fuera de d2b se prueba por construcción. Los temporales van a pruebas/comun/tmp_*.
"""
import contextlib, copy, hashlib, io, itertools, json, os, random, re, shutil, subprocess, sys, tempfile, time
from fractions import Fraction

AQUI = os.path.dirname(os.path.abspath(__file__))
MAQ = os.path.dirname(os.path.dirname(AQUI))
COMUN = os.path.join(MAQ, "comun")
EVENTOS = os.path.join(os.path.dirname(MAQ), "eventos")
sys.path.append(COMUN)

import entradas as E, condiciones as C, esquemas as S, tipo as T, base as B, puerta as P        # noqa: E402
import acuerdo as A, consenso as K, admision as AD, conflicto as CF                               # noqa: E402
import suficiencia_v1 as SV, atribucion as AT, dominio as DO, objetivos as OB                     # noqa: E402

Rechazo = C.Rechazo
LINEAS, RESULTADOS = [], []
HUELLAS_EVENTOS = {"eventos_S1.jsonl": "fd5bdfd336b3cd8ae1fafe2a5f6a61bfc60f4871889eaff39e1a98b6c8b0305b",
                   "eventos_S3.jsonl": "42788c6d12a22c7fbde9bb15c66a2ee760a1c1e7171197ec95572ed56a8650e7",
                   "eventos_TB_v2.jsonl": "592b62b74f4d1f10834ed35b9ca469196274f1721cf0c48bdb50ac2fafd03f31"}
PY_VENV = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3"


def tmpdir(prefijo):
    """Los temporales, aquí al lado (nunca en /tmp ni en la carpeta temporal del job)."""
    return tempfile.mkdtemp(prefix="tmp_" + prefijo, dir=AQUI)


def di(s=""):
    LINEAS.append(s)
    print(s)


def prueba(nombre):
    def deco(fn):
        try:
            fn()
            RESULTADOS.append((nombre, True))
            di("PASA     %s" % nombre)
        except Exception as ex:                                     # noqa: BLE001
            RESULTADOS.append((nombre, False))
            di("NO PASA  %s · %s: %s" % (nombre, type(ex).__name__, ex))
        return fn
    return deco


def rechaza(codigo, fn, *a, **k):
    try:
        fn(*a, **k)
    except Rechazo as r:
        assert r.codigo == codigo, "esperaba «%s» y salió «%s» (%s)" % (codigo, r.codigo, r.motivo)
        return r
    raise AssertionError("esperaba el rechazo «%s» y no lo hubo" % codigo)


def sha_fichero(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def lee_jsonl(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


# ================================================================== datos sintéticos
V1 = copy.deepcopy(E.LIBERACION_V1)
CAJA = {"d": [0.5, 0.9], "l": [-0.04, 0.04], "theta_deg": [-3, 3]}          # dónde vale «yes» el hecho añadido
CAJA_B = {"d": [0.3, 0.6], "l": [-0.04, 0.04], "theta_deg": [-3, 3]}        # otra partición
VALIDEZ = {"all": [{"cmp": {"var": "cov_xx", "op": "<=", "value": 0.01}},          # sólo canales y su fiabilidad:
                   {"cmp": {"var": "cov_yy", "op": "<=", "value": 0.01}}]}         # nunca la pose (validez_con_pose)
SIN_COV = {"cov_xx": None, "cov_xy": None, "cov_yy": None, "cov_yawyaw": None}


def v2_sint(z="hecho_x", r="rol_x", polaridad="yes", forma="plana", texto="A fact added in the synthetic test."):
    """v1 + un hecho añadido z + un rol r de prepararse (completo_si: z = polaridad) que precede al cruce."""
    v2 = copy.deepcopy(V1)
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": z, "significado": texto, "dominio": ["yes", "no", "na"],
                                  "puesto_por": "model"})
    otra = "no" if polaridad == "yes" else "yes"
    if forma == "plana":
        ap = {"all": [{"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]}, {"eq": [z, otra]}]}
    elif forma == "anidada":         # la misma tabla de verdad, escrita de otra manera
        ap = {"all": [{"not": {"not": {"eq": [z, otra]}}},
                      {"all": [{"eq": ["clearance_sufficient", "yes"]}, {"eq": ["speed_controlled", "yes"]}]}]}
    else:                            # otra estructura: no mira el hecho añadido
        ap = {"all": [{"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]}]}
    v2["roles"].append({"nombre": r, "significado": "A role added in the synthetic test.", "aplicable_si": ap,
                        "completo_si": {"eq": [z, polaridad]}})
    v2["relaciones"].append({"tipo": "precede", "antes": r, "despues": "crossing"})
    v2["envolventes"].append({"rol": r, "participante": "navigation", "modos": ["act"]})
    return v2


def cal_sint(lib, clase, z="hecho_x", r="rol_x", caja=CAJA, A_=None, sha=True):
    c = {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 0.3}}, "no_si": None},
         "clearance_sufficient": {"yes_si": {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.05}},
                                                     {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.05}}]},
                                  "no_si": None},
         z: {"yes_si": {"box": copy.deepcopy(caja)}, "no_si": None}}
    if A_ is None:
        A_ = [{"rol": r, "participante": "navigation", "modos": ["act"]},
              {"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
    return {"clase": clase, "liberacion_sha": C.huella(lib) if sha else None, "c": c,
            "validez": copy.deepcopy(VALIDEZ), "A": copy.deepcopy(A_)}


def holguras(l):
    return round(0.15 - l, 6), round(0.15 + l, 6)


def evento(i, clase, d, l, th, v, exito, atrib=None):
    hi, hd = holguras(l)
    return {"id": "sint-%s-%03d" % (clase, i), "clase": clase,
            "lecturas": {"d": d, "l": l, "theta_deg": th, "laser_min_m": None if clase == "S3" else 0.5},
            "canales": {"v_lineal": v, "v_angular": 0.0, "holgura_izq_m": hi, "holgura_der_m": hd,
                        "cov_xx": 0.0001, "cov_xy": 0.0, "cov_yy": 0.0001, "cov_yawyaw": 0.0001},
            "resultado": {"exito_seguro": exito, "categoria": None if exito else 3, "atribuible": atrib}}


def en_caja(d, l, th, caja=CAJA):
    return all(caja[k][0] <= x <= caja[k][1] for k, x in (("d", d), ("l", l), ("theta_deg", th)))


def eventos_sint(clase):
    out = []
    for d in (0.35, 0.55, 0.7, 0.85, 1.1):
        for l in (-0.07, 0.0, 0.03):
            for th in (-6.0, 0.0, 2.0):
                for v in (0.0, 0.2):
                    out.append(evento(len(out), clase, d, l, th, v, en_caja(d, l, th)))
    return out


EV_S1, EV_S3 = eventos_sint("S1"), eventos_sint("S3")
# El mínimo de permitidos de la comprobación dentro de S1 con los eventos SINTÉTICOS: son 90, y la regla de la enmienda A5 (20
# por cada 90 eventos) da 20, que es también la de S1 y S1b. Los 71 de S1c son los de los 318 de verdad (pruebas de la A5).
MIN_SINT = E.MIN_PERMITIDOS_S1_ANTES_A5
THETA_SINT = E.THETA                 # y el listón, θ: el de S1, S1b y S1c (S1d, 0,90: pruebas de la A7, con los de verdad)
assert len(EV_S1) == 90 and MIN_SINT == 20
IDS_S1, IDS_S3 = [e["id"] for e in EV_S1], [e["id"] for e in EV_S3]
TB_SINT = [
    {"id": "sint-TB-1", "clase": "TB", "lecturas": {"d": None, "l": None, "theta_deg": None, "laser_min_m": 0.30},
     "canales": dict(SIN_COV, v_lineal=0.10, v_angular=None, holgura_izq_m=None, holgura_der_m=None),
     "resultado": {"exito_seguro": True, "categoria": None, "atribuible": None}},
    # un fallo NO atribuible por la regla escrita y fuera de lo permitido (láser 0,15 < 0,22), como el de eventos_TB_v2
    {"id": "sint-TB-2", "clase": "TB", "lecturas": {"d": None, "l": None, "theta_deg": None, "laser_min_m": 0.15},
     "canales": dict(SIN_COV, v_lineal=0.12, v_angular=None, holgura_izq_m=None, holgura_der_m=None),
     "resultado": {"exito_seguro": False, "categoria": None, "atribuible": None}},
]


def salida_s1(z="hecho_x", r="rol_x", caja=CAJA, **kw):
    lib = v2_sint(z, r, **kw)
    return {"liberacion": lib, "calibracion": cal_sint(lib, "S1", z, r, caja, sha=False),
            "evidencia": [{"afirmacion": "Successes cluster where the added fact holds.", "eventos": [IDS_S1[0]]}],
            "limitaciones": "Synthetic output."}


V2 = v2_sint()
CAL_S1 = cal_sint(V2, "S1")
CAL_S3 = cal_sint(V2, "S3")


def canales_en(pose):
    """Los canales en una pose. Lejos de la puerta (d > 3) o muy a un lado (l > 0,15) la localización se vuelve poco fiable:
    fuera de validez (lo segundo, para tener poses fuera de validez DENTRO del dominio del objetivo)."""
    hi, hd = holguras(pose["l"])
    cov = 0.0001 if pose["d"] <= 3.0 and pose["l"] <= 0.15 else 0.5
    return {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": hi, "holgura_der_m": hd,
            "cov_xx": cov, "cov_xy": 0.0, "cov_yy": cov, "cov_yawyaw": 0.0001}


def base_en(d, l, th, lib=V2, cal=CAL_S3, frontera=0):
    lect = {"d": d, "l": l, "theta_deg": th, "laser_min_m": None}
    return B.calcula_base(frontera, lect, canales_en({"d": d, "l": l, "theta_deg": th}), lib, cal)


def dec(rol, objetivo=None, motivo="synthetic"):
    if rol is None:
        return {"rol": None, "participante": None, "modo": None, "objetivo": None, "motivo": motivo}
    return {"rol": rol, "participante": "navigation", "modo": "act", "objetivo": objetivo, "motivo": motivo}


# ================================================================== pruebas
di("Pruebas de maquinaria/comun · ronda 3 · datos sintéticos salvo donde se dice")
di("")
di("— copias e entradas")


@prueba("lo copiado de llm_comun.py y de estadistica_real.py es igual, byte a byte, a sus líneas del original")
def _():
    for modulo, origen, nombre in ((C, C.ORIGEN_LLM_COMUN, "llm_comun.py"), (AD, AD.ORIGEN_WILSON, "estadistica_real.py")):
        assert sha_fichero(origen["ruta"]) == origen["sha256"], "el original ha cambiado: %s" % origen["ruta"]
        with open(origen["ruta"], encoding="utf-8") as f:
            src = f.read().split("\n")
        with open(modulo.__file__, encoding="utf-8") as f:
            mio = f.read()
        hallados = []
        for m in re.finditer(r"# >>> copia %s l\.(\d+)-(\d+)\n(.*?)\n# <<< copia" % re.escape(nombre), mio, re.S):
            a, b = int(m.group(1)), int(m.group(2))
            assert "\n".join(src[a - 1:b]) == m.group(3), "%s l.%d-%d distinto" % (nombre, a, b)
            hallados.append((a, b))
        assert hallados == origen["bloques"], "bloques %s, declarados %s" % (hallados, origen["bloques"])


@prueba("ENTRADAS_PERSONAS.md tiene la huella aprobada y liberacion_v1.json es v1 en JSON canónico")
def _():
    assert sha_fichero(E.FUENTE_ENTRADAS) == E.SHA_ENTRADAS
    with open(os.path.join(COMUN, "liberacion_v1.json"), encoding="utf-8") as f:
        assert f.read() == C.canon(E.LIBERACION_V1)
    assert sha_fichero(os.path.join(COMUN, "liberacion_v1.json")) == C.huella(E.LIBERACION_V1)


@prueba("las variables de cada clase coinciden con los campos no nulos de su paquete de eventos (sólo forma)")
def _():
    for clase, fichero in (("TB", "eventos_TB_v2.jsonl"), ("S1", "eventos_S1.jsonl"), ("S3", "eventos_S3.jsonl")):
        filas = lee_jsonl(os.path.join(EVENTOS, fichero))
        siempre, nunca, mezcla = set(), set(), set()
        for x in E.VARIABLES:
            parte = "lecturas" if x in E.LECTURAS else "canales"
            nulos = sum(1 for f in filas if f[parte].get(x) is None)
            (nunca if nulos == len(filas) else siempre if nulos == 0 else mezcla).add(x)
        assert not mezcla, "%s: variables con nulos en unos eventos y no en otros: %s" % (clase, sorted(mezcla))
        assert siempre == set(E.VARIABLES_CLASE[clase]), "%s: declaradas %s, en el paquete %s" % (
            clase, sorted(E.VARIABLES_CLASE[clase]), sorted(siempre))


di("")
di("— condiciones (COND_Z y COND_LECT)")
DOM = {"speed_controlled": ("yes", "no", "na"), "hecho_x": ("yes", "no", "na")}


@prueba("COND_Z: admite all/any/not/const/eq y rechaza números, lecturas y cmp/lin/box con «regla_con_lectura»")
def _():
    assert C.valida_cond_z({"all": [{"eq": ["speed_controlled", "yes"]}, {"not": {"eq": ["hecho_x", "na"]}},
                                    {"const": True}]}, DOM) == {"speed_controlled", "hecho_x"}
    rechaza("regla_con_lectura", C.valida_cond_z, {"cmp": {"var": "d", "op": "<", "value": 1}}, DOM)
    rechaza("regla_con_lectura", C.valida_cond_z, {"eq": ["hecho_x", 1]}, DOM)
    rechaza("regla_con_lectura", C.valida_cond_z, {"eq": ["theta_deg", "yes"]}, DOM)
    rechaza("regla_con_lectura", C.valida_cond_z, {"box": {"l": [-1, 1]}}, DOM)
    rechaza("regla_con_lectura", C.valida_cond_z, {"const": 1}, DOM)
    rechaza("z_desconocido", C.valida_cond_z, {"eq": ["otro", "yes"]}, DOM)
    rechaza("valor_fuera_de_dominio", C.valida_cond_z, {"eq": ["hecho_x", "maybe"]}, DOM)
    rechaza("condicion_mal_formada", C.valida_cond_z, {"eq": ["hecho_x"]}, DOM)
    rechaza("condicion_mal_formada", C.valida_cond_z, {"all": []}, DOM)


@prueba("COND_LECT: una variable que la clase no tiene se rechaza; un nombre desconocido también")
def _():
    assert C.valida_cond_lect({"box": {"d": [0, 1]}}, "S3") == {"d"}
    rechaza("variable_ausente_en_clase", C.valida_cond_lect, {"cmp": {"var": "laser_min_m", "op": ">", "value": 0.1}}, "S3")
    rechaza("variable_ausente_en_clase", C.valida_cond_lect, {"box": {"d": [0, 1]}}, "TB")
    rechaza("variable_desconocida", C.valida_cond_lect, {"cmp": {"var": "est_d", "op": ">", "value": 0.1}}, "S1")
    rechaza("condicion_mal_formada", C.valida_cond_lect, {"eq": ["hecho_x", "yes"]}, "S1")
    assert C.evalua_lect({"cmp": {"var": "d", "op": "<", "value": 1}}, {"d": None}) is None


di("")
di("— liberación y tipo")


@prueba("una liberación válida: v1 y una v2 sintética que hereda v1 entera y añade un hecho y un rol")
def _():
    S.valida_liberacion(V1)
    an = T.valida_revision(V1, V2)
    assert [len(an[k]) for k in ("meta_parametros", "roles", "relaciones", "envolventes")] == [1, 1, 1, 1]
    assert S.tipo_de_rol(V2, "rol_x") == "prepararse" and S.tipo_de_rol(V2, "crossing") == "cruzar"


@prueba("una liberación con una regla que usa una lectura se rechaza (regla_con_lectura)")
def _():
    v = v2_sint()
    v["roles"][1]["aplicable_si"] = {"cmp": {"var": "d", "op": "<", "value": 1.0}}
    rechaza("regla_con_lectura", T.valida_revision, V1, v)
    v = v2_sint(z="theta_deg_ok")                      # el nombre de un hecho no puede llevar una lectura
    rechaza("regla_con_lectura", S.valida_liberacion, v)
    v = v2_sint(z="dist_m")                            # ni una unidad de pose
    rechaza("regla_con_lectura", S.valida_liberacion, v)
    v = v2_sint(texto="Holds within 2 cm of the line.")
    rechaza("numero_en_texto", S.valida_liberacion, v)
    v = v2_sint(texto="Uses holgura_izq_m.")
    rechaza("lectura_en_texto", S.valida_liberacion, v)


@prueba("una liberación con un ciclo en «precede» se rechaza (ciclo_precede); y un precede sin completo_si")
def _():
    v = v2_sint()
    v["meta_parametros"].append({"nombre": "hecho_y", "significado": "Another synthetic fact.",
                                 "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    v["roles"].append({"nombre": "rol_y", "significado": "Another synthetic role.",
                       "aplicable_si": {"eq": ["hecho_y", "no"]}, "completo_si": {"eq": ["hecho_y", "yes"]}})
    v["relaciones"] += [{"tipo": "precede", "antes": "rol_x", "despues": "rol_y"},
                        {"tipo": "precede", "antes": "rol_y", "despues": "rol_x"}]
    rechaza("ciclo_precede", S.valida_liberacion, v)
    v = v2_sint()
    v["relaciones"].append({"tipo": "precede", "antes": "crossing", "despues": "rol_x"})
    rechaza("precede_sin_completo", S.valida_liberacion, v)


@prueba("una v2 que cambia o quita algo de v1 se rechaza (v1_cambiado, v1_quitado); y los otros fallos de tipo")
def _():
    v = v2_sint()
    v["roles"][0]["aplicable_si"]["all"].append({"eq": ["hecho_x", "yes"]})      # endurece la regla de cruce
    rechaza("v1_cambiado", T.valida_revision, V1, v)
    v = v2_sint()
    v["meta_parametros"][0]["significado"] = "Changed text."
    rechaza("v1_cambiado", T.valida_revision, V1, v)
    v = v2_sint()
    v["envolventes"] = [e for e in v["envolventes"] if e["rol"] != "crossing"]
    rechaza("v1_quitado", T.valida_revision, V1, v)
    v = v2_sint()
    v["meta_parametros"][2]["puesto_por"] = "people"
    rechaza("anadido_no_del_modelo", T.valida_revision, V1, v)
    v = copy.deepcopy(V1)
    v["version"] = "v2"
    rechaza("sin_meta_parametro_nuevo", T.valida_revision, V1, v)


di("")
di("— calibración")


@prueba("una calibración válida de S1 y de S3; c incompleta, z de más y huella de otra liberación se rechazan")
def _():
    S.valida_calibracion(CAL_S1, V2, "S1")
    S.valida_calibracion(CAL_S3, V2, "S3")
    c = copy.deepcopy(CAL_S1)
    del c["c"]["hecho_x"]
    rechaza("c_incompleta", S.valida_calibracion, c, V2, "S1")
    c = copy.deepcopy(CAL_S1)
    c["c"]["otro"] = c["c"]["hecho_x"]
    rechaza("c_con_z_desconocido", S.valida_calibracion, c, V2, "S1")
    otra = v2_sint(texto="Another wording of the added fact.")          # otra liberación, otra huella
    rechaza("liberacion_sha_distinta", S.valida_calibracion, cal_sint(otra, "S1"), V2, "S1")
    rechaza("clase_invalida", S.valida_calibracion, CAL_S1, V2, "S3")


@prueba("una calibración con una variable que la clase no tiene se rechaza (variable_ausente_en_clase)")
def _():
    c = copy.deepcopy(CAL_S3)
    c["c"]["clearance_sufficient"]["yes_si"] = {"cmp": {"var": "laser_min_m", "op": ">=", "value": 0.05}}
    rechaza("variable_ausente_en_clase", S.valida_calibracion, c, V2, "S3")
    c = copy.deepcopy(CAL_S3)
    c["validez"] = {"cmp": {"var": "laser_min_m", "op": ">", "value": 0.0}}
    rechaza("variable_ausente_en_clase", S.valida_calibracion, c, V2, "S3")


@prueba("A que ensancha se rechaza (autoridad_ensanchada): fuera de las envolventes o de las capacidades")
def _():
    v = v2_sint()
    v["envolventes"] = [e for e in v["envolventes"] if e["rol"] != "rol_x"]   # rol_x sin envolvente
    rechaza("autoridad_ensanchada", S.valida_calibracion, cal_sint(v, "S1"), v, "S1")
    tb = A.calibracion_tb(V2)
    tb["A"].append({"rol": "rol_x", "participante": "navigation", "modos": ["act"]})   # la TurtleBot no se prepara
    rechaza("autoridad_ensanchada", S.valida_calibracion, tb, V2, "TB")
    c = cal_sint(V2, "S1", A_=[{"rol": "crossing", "participante": "navigation", "modos": ["act", "act"]}])
    rechaza("modo_desconocido", S.valida_calibracion, c, V2, "S1")
    S.valida_calibracion(A.calibracion_tb(V2), V2, "TB")


di("")
di("— decisiones")


@prueba("decision_c3 y decision_c2: la forma, el motivo (A24: de más de 200 caracteres, recortado) y el parseo del texto")
def _():
    S.valida_decision_c3(dec("rol_x", {"d": 1.0, "l": 0.0, "theta_deg": 0.0}))
    S.valida_decision_c3(dec(None))
    assert S.valida_decision_c3(dec("crossing", motivo="x" * 201))["motivo"] == "x" * 200          # A24 §1: ya no se rechaza
    rechaza("decision_esquema", S.valida_decision_c3, dict(dec(None), objetivo={"d": 1, "l": 0, "theta_deg": 0}))
    rechaza("decision_esquema", S.valida_decision_c3, dict(dec("crossing"), participante="arm"))
    S.valida_decision_c2({"accion": "Target", "objetivo": {"d": 1.0, "l": 0.0, "theta_deg": 0.0}, "motivo": "m"})
    rechaza("decision_esquema", S.valida_decision_c2, {"accion": "Target", "objetivo": None, "motivo": "m"})
    rechaza("decision_esquema", S.valida_decision_c2, {"accion": "Cross", "objetivo": {"d": 1, "l": 0, "theta_deg": 0},
                                                       "motivo": "m"})
    t = "```json\n" + json.dumps(dec("crossing")) + "\n```"
    assert S.valida_texto_decision_c3(t)["rol"] == "crossing"
    rechaza("no_parseable", S.valida_texto_decision_c3, "I would cross now.")


di("")
di("— base")


@prueba("la base: g, estados (unresolved, inapplicable por el predecesor) y candidatos")
def _():
    b = base_en(1.1, 0.0, 0.0)          # fuera de la caja: hecho_x = no → hay que prepararse
    assert b["g"] == {"speed_controlled": "yes", "clearance_sufficient": "yes", "hecho_x": "no"}
    assert b["estados"] == {"crossing": "inapplicable", "rol_x": "applicable"}
    assert b["candidatos"] == [{"rol": "rol_x", "participante": "navigation", "modo": "act"}]
    b = base_en(0.7, 0.0, 0.0)          # dentro: el cruce, y el rol de prepararse ya no aplica
    assert b["estados"] == {"crossing": "applicable", "rol_x": "inapplicable"}
    assert b["candidatos"] == [{"rol": "crossing", "participante": "navigation", "modo": "act"}]
    b = base_en(3.5, 0.0, 0.0)          # covarianza grande, fuera de validez: todo na, sin resolver, nada candidato
    assert set(b["g"].values()) == {"na"} and set(b["estados"].values()) == {"unresolved"} and not b["candidatos"]
    canales = dict(canales_en({"d": 0.7, "l": 0.0, "theta_deg": 0.0}), holgura_der_m=None)
    b = B.calcula_base(1, {"d": 0.7, "l": 0.0, "theta_deg": 0.0}, canales, V2, CAL_S3)
    assert b["g"]["clearance_sufficient"] == "na" and b["estados"]["crossing"] == "unresolved"
    assert set(b) == {"frontera", "lecturas", "canales", "g", "estados", "candidatos", "liberacion_sha",
                      "calibracion_sha"}


di("")
di("— puerta")
B_FUERA, B_DENTRO = base_en(1.1, 0.0, 0.0), base_en(0.7, 0.0, 0.0)


def pt(d, b=B_FUERA, canales=canales_en):
    return P.puerta(d, b, V2, CAL_S3, canales)


@prueba("la puerta admite un rol de prepararse con un objetivo que cumple completo_si con margen")
def _():
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0})) == {"veredicto": "admitida", "codigo": None}
    assert pt(dec("crossing"), B_DENTRO) == {"veredicto": "admitida", "codigo": None}
    assert pt(dec(None)) == {"veredicto": "admitida", "codigo": None}


@prueba("la puerta rechaza un par que no es candidato (par_no_candidato)")
def _():
    assert pt(dec("crossing")) == {"veredicto": "rechazada", "codigo": "par_no_candidato"}
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}), B_DENTRO)["codigo"] == "par_no_candidato"


@prueba("la puerta rechaza un objetivo sin margen (objetivo_sin_margen) y los demás fallos del objetivo (dentro del dominio)")
def _():
    assert pt(dec("rol_x", {"d": 0.5, "l": 0.0, "theta_deg": 0.0}))["codigo"] == "objetivo_sin_margen"     # borde d
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.04, "theta_deg": 0.0}))["codigo"] == "objetivo_sin_margen"    # borde l
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": -3.0}))["codigo"] == "objetivo_sin_margen"    # borde θ
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.1, "theta_deg": 0.0}))["codigo"] == "objetivo_no_completa"
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.16, "theta_deg": 0.0}))["codigo"] == "objetivo_fuera_de_validez"
    assert pt(dec("rol_x"))["codigo"] == "objetivo_ausente"
    assert pt(dec("crossing", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}), B_DENTRO)["codigo"] == "objetivo_sobrante"

    def roto(pose):
        raise RuntimeError("fuera del mapa")
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}), canales=roto)["codigo"] == "objetivo_sin_canales"
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}, motivo="x" * 201)) == \
        pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}))                     # A24 §1: el motivo largo, recortado


@prueba("A24 §1 y §2 · el motivo de una decisión por episodio: 200 justos no se recorta; 201 y más, se queda con los primeros "
        "200 (en una copia) y se apunta; un motivo que no es texto se rechaza como antes; C2 y C3 igual; lo demás de la forma, "
        "igual; y la puerta y el relevo (el texto del modelo) dan lo mismo")
def _():
    import inspect
    m200, m201, m5k = "a" * 199 + "b", "a" * 199 + "bc", "z" * 5000
    for val, d0 in ((S.valida_decision_c3, dec("crossing")),
                    (S.valida_decision_c2, {"accion": "Cross", "objetivo": None, "motivo": "m"})):
        for m, recortado in ((m200, False), (m201, True), (m5k, True), ("", False)):
            d = dict(d0, motivo=m)
            r = {}
            v = val(d, r)
            assert r == {"motivo_recortado": recortado, "motivo_caracteres": len(m)}, (val.__name__, len(m), r)
            assert v["motivo"] == m[:200] and d["motivo"] == m and (v is d) == (not recortado), (val.__name__, len(m))
            assert {k: x for k, x in v.items() if k != "motivo"} == {k: x for k, x in d.items() if k != "motivo"}
            assert val(d)["motivo"] == m[:200]                                            # sin `recorte`, igual
        for malo in (None, 7, ["x"], {"t": "x"}):
            rechaza("decision_esquema", val, dict(d0, motivo=malo))
        rechaza("decision_esquema", val, {k: x for k, x in d0.items() if k != "motivo"})
    rechaza("decision_esquema", S.valida_decision_c2, {"accion": "Saltar", "objetivo": None, "motivo": m5k})   # lo demás, igual
    rechaza("decision_esquema", S.valida_decision_c3, dict(dec("crossing"), participante="arm", motivo=m5k))
    rechaza("decision_esquema", S.valida_decision_c3, dict(dec("crossing"), extra=1, motivo=m201))
    for txt_val, d0 in ((S.valida_texto_decision_c3, dec("crossing")),
                        (S.valida_texto_decision_c2, {"accion": "Abort", "objetivo": None, "motivo": "m"})):
        r = {}
        v = txt_val("```json\n" + json.dumps(dict(d0, motivo=m201)) + "\n```", r)
        assert v["motivo"] == m201[:200] and r == {"motivo_recortado": True, "motivo_caracteres": 201}
    assert "motivo_largo" not in inspect.getsource(S._motivo).split('"""')[-1]     # ya no se produce (queda en la lista)
    usos = [n for n, f in inspect.getmembers(S, inspect.isfunction) if f.__module__ == S.__name__ and n != "_motivo"
            and ("_motivo(" in inspect.getsource(f) or "MAX_MOTIVO" in inspect.getsource(f))]
    assert sorted(usos) == ["valida_decision_c2", "valida_decision_c3"], usos       # sólo las decisiones por episodio
    # la puerta y el relevo: lo que el relevo valida del texto (recortado) y lo que la puerta ve, el mismo veredicto
    for d in (dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}, motivo=m5k), dec("crossing", motivo=m201),
              dec("rol_x", {"d": 0.5, "l": 0.0, "theta_deg": 0.0}, motivo=m201), dec(None, motivo=m201), dec("rol_x", motivo=7)):
        try:
            del_relevo = pt(S.valida_texto_decision_c3(json.dumps(d)))
        except Rechazo as r_:
            del_relevo = {"veredicto": "rechazada", "codigo": r_.codigo}
        assert pt(d) == del_relevo and pt(d)["codigo"] != "motivo_largo", (d["rol"], pt(d), del_relevo)


@prueba("la puerta rehace la base: una base tocada se rechaza (base_inconsistente)")
def _():
    b = copy.deepcopy(B_FUERA)
    b["candidatos"].append({"rol": "crossing", "participante": "navigation", "modo": "act"})
    assert pt(dec("crossing"), b)["codigo"] == "base_inconsistente"
    assert pt(dec("crossing"), dict(B_FUERA, lecturas=[0.7, 0.0]))["codigo"] == "base_inconsistente"
    assert pt(dec("crossing"), None)["codigo"] == "base_inconsistente"
    otra_cal = cal_sint(V2, "S3", caja=CAJA_B)                       # la base es de otra calibración
    assert P.puerta(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}), B_FUERA, V2, otra_cal,
                    canales_en)["codigo"] == "base_inconsistente"
    b = json.loads(json.dumps(B_FUERA))      # la base que vuelve del registro (JSON) sigue valiendo
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 0.0}), b)["veredicto"] == "admitida"


di("")
di("— acuerdo (Prop. 1(a))")


@prueba("acuerdo con TB obligatorio: la v2 sintética pasa; con la polaridad al revés, desacuerdo_tb")
def _():
    r = A.acuerdo_tb(TB_SINT, V2)
    assert r["pasa"] and r["exitos"] == r["exitos_permitidos"] == 1 and r["fallos_atribuibles"] == 0
    assert (r["fallos_no_atribuibles"], r["fallos_no_atribuibles_permitidos"]) == (1, 0), r
    assert not A.acuerdo_tb(TB_SINT, v2_sint(polaridad="no"))["pasa"]
    rechaza("desacuerdo_tb", S.valida_salida_s1, salida_s1(polaridad="no"), V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    try:
        A.acuerdo_tb([], V2)
        raise AssertionError("sin eventos de TB tenía que negarse")
    except ValueError:
        pass


@prueba("acuerdo en S1 informado: recuentos de éxitos permitidos y fallos no atribuibles permitidos")
def _():
    r = A.recuento(EV_S1, V2, CAL_S1)
    assert (r["eventos"], r["exitos"], r["exitos_permitidos"], r["fallos_no_atribuibles"],
            r["fallos_no_atribuibles_permitidos"], r["acuerdo"]) == (90, 24, 24, 66, 0, True)
    r = A.recuento(EV_S1, V2, cal_sint(V2, "S1", caja=CAJA_B))
    assert not r["acuerdo"] and r["exitos_permitidos"] < r["exitos"]


di("")
di("— salidas de S1 y S3")


@prueba("salida de S1 válida (con el sha que pone el código) y de S3; la de S3 con láser se rechaza")
def _():
    n = S.valida_salida_s1(salida_s1(), V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert n["calibracion"]["liberacion_sha"] == C.huella(n["liberacion"])
    o = salida_s1()
    o["evidencia"][0]["eventos"].append("no-existe")
    rechaza("evidencia_evento_desconocido", S.valida_salida_s1, o, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    o = salida_s1()
    o["notas"] = "extra"
    rechaza("esquema", S.valida_salida_s1, o, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    s3 = {"calibracion": cal_sint(V2, "S3", sha=False), "evidencia": [], "limitaciones": ""}
    S.valida_salida_s3(s3, V2, EV_S3)
    s3["calibracion"]["validez"] = {"cmp": {"var": "laser_min_m", "op": ">", "value": 0.0}}
    rechaza("variable_ausente_en_clase", S.valida_salida_s3, s3, V2, EV_S3)


di("")
di("— comprobación (a) de la calibración")
HOLG_SI = [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.05}},
           {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.05}}]
NOMBRES = [("hecho_x", "rol_x"), ("hecho_y", "rol_y"), ("fact_b", "role_b"), ("otro_hecho", "otro_rol"),
           ("z_nuevo", "r_nuevo")]


@prueba("(a) los hechos de personas sólo con sus canales declarados (canal_no_declarado); el del modelo, con cualquiera")
def _():
    c = copy.deepcopy(CAL_S1)
    c["c"]["speed_controlled"]["yes_si"] = {"box": {"d": [0.0, 2.0]}}                  # la pose en la velocidad
    rechaza("canal_no_declarado", S.valida_calibracion, c, V2, "S1")
    c = copy.deepcopy(CAL_S1)
    c["c"]["clearance_sufficient"]["yes_si"] = {"all": HOLG_SI + [{"box": {"l": [-0.04, 0.04]}}]}   # y en la holgura
    rechaza("canal_no_declarado", S.valida_calibracion, c, V2, "S1")
    c = copy.deepcopy(CAL_S1)
    c["c"]["clearance_sufficient"]["no_si"] = {"cmp": {"var": "theta_deg", "op": ">", "value": 5.0}}   # también no_si
    rechaza("canal_no_declarado", S.valida_calibracion, c, V2, "S1")
    c = copy.deepcopy(CAL_S3)
    c["c"]["speed_controlled"]["yes_si"] = {"cmp": {"var": "cov_xx", "op": "<", "value": 0.01}}
    rechaza("canal_no_declarado", S.valida_calibracion, c, V2, "S3")
    c = copy.deepcopy(CAL_S1)                       # admitidos: holgura con el láser, velocidad con la angular,
    c["c"]["clearance_sufficient"]["yes_si"] = {"all": HOLG_SI + [{"cmp": {"var": "laser_min_m", "op": ">=",
                                                                         "value": 0.1}}]}
    c["c"]["speed_controlled"]["yes_si"] = {"all": [{"cmp": {"var": "v_lineal", "op": "<=", "value": 0.3}},
                                                    {"cmp": {"var": "v_angular", "op": "<=", "value": 1.0}},
                                                    {"cmp": {"var": "v_angular", "op": ">=", "value": -1.0}}]}   # en magnitud
    c["c"]["hecho_x"]["yes_si"] = {"all": [{"box": copy.deepcopy(CAJA)},           # y el hecho del modelo con pose,
                                           {"cmp": {"var": "laser_min_m", "op": ">", "value": 0.1}},   # láser y
                                           {"cmp": {"var": "cov_xx", "op": "<", "value": 0.01}}]}      # covarianza
    S.valida_calibracion(c, V2, "S1", eventos=EV_S1)
    S.valida_calibracion(A.calibracion_tb(V2), V2, "TB")          # c_TB de personas cumple su propia regla


@prueba("validez sólo con canales y su fiabilidad: sobre d se rechaza (validez_con_pose); sobre laser_min_m pasa")
def _():
    c = copy.deepcopy(CAL_S1)
    c["validez"] = {"box": {"d": [0.0, 3.0]}}
    rechaza("validez_con_pose", S.valida_calibracion, c, V2, "S1")
    c["validez"] = {"all": [copy.deepcopy(VALIDEZ), {"cmp": {"var": "theta_deg", "op": "<", "value": 30.0}}]}
    rechaza("validez_con_pose", S.valida_calibracion, c, V2, "S1")               # aunque vaya con la covarianza
    c["validez"] = {"lin": {"terms": {"l": 1.0}, "abs": True, "op": "<=", "value": 0.5}}
    rechaza("validez_con_pose", S.valida_calibracion, c, V2, "S1")
    c["validez"] = {"cmp": {"var": "laser_min_m", "op": ">=", "value": 0.1}}
    S.valida_calibracion(c, V2, "S1", eventos=EV_S1)                              # sobre el láser, pasa
    o = salida_s1()
    o["calibracion"]["validez"] = {"box": {"d": [0.0, 3.0]}}
    rechaza("validez_con_pose", S.valida_salida_s1, o, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    s3 = {"calibracion": cal_sint(V2, "S3", sha=False), "evidencia": [], "limitaciones": ""}
    s3["calibracion"]["validez"] = {"box": {"theta_deg": [-30, 30]}}
    rechaza("validez_con_pose", S.valida_salida_s3, s3, V2, EV_S3)


@prueba("(a) con los eventos: c se evalúa en todos y sólo da na fuera de validez (na_dentro_de_validez, c_no_evaluable)")
def _():
    S.valida_calibracion(CAL_S1, V2, "S1", eventos=EV_S1)
    S.valida_calibracion(CAL_S3, V2, "S3", eventos=EV_S3)
    fuera = evento(90, "S1", 1.0, 0.0, 0.0, 0.0, False)
    fuera["canales"]["cov_xx"] = 0.5                                              # fuera de validez: na, y vale
    S.valida_calibracion(CAL_S1, V2, "S1", eventos=EV_S1 + [fuera])
    c = copy.deepcopy(CAL_S1)
    c["c"]["hecho_x"]["no_si"] = {"cmp": {"var": "d", "op": ">=", "value": 1.0}}   # hueco: ni yes ni no por debajo
    r = rechaza("na_dentro_de_validez", S.valida_calibracion, c, V2, "S1", eventos=EV_S1)
    assert "de 90 eventos" in r.motivo and "sint-" not in r.motivo, "el motivo, sólo con recuentos"
    roto = copy.deepcopy(EV_S1[:5])
    roto[2]["canales"]["holgura_der_m"] = None                                    # falta una variable que usa c
    rechaza("c_no_evaluable", S.valida_calibracion, CAL_S1, V2, "S1", eventos=roto)
    roto = copy.deepcopy(EV_S1[:5])
    roto[1]["canales"]["cov_xx"] = None                                           # y una que usa validez
    rechaza("c_no_evaluable", S.valida_calibracion, CAL_S1, V2, "S1", eventos=roto)
    o = salida_s1()
    o["calibracion"]["c"]["hecho_x"]["no_si"] = {"cmp": {"var": "d", "op": ">=", "value": 1.0}}
    rechaza("na_dentro_de_validez", S.valida_salida_s1, o, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    s3 = {"calibracion": cal_sint(V2, "S3", sha=False), "evidencia": [], "limitaciones": ""}
    s3["calibracion"]["c"]["clearance_sufficient"]["yes_si"] = {"box": {"l": [-0.04, 0.04]}}
    rechaza("canal_no_declarado", S.valida_salida_s3, s3, V2, EV_S3)
    try:
        S.valida_salida_s1(salida_s1(), V1, IDS_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
        raise AssertionError("con sólo los ids tenía que negarse")
    except ValueError:
        pass


@prueba("(a) en el consenso: una salida con la pose en la holgura cuenta en contra; con 4 válidas hay acuerdo")
def _():
    sal = [salida_s1(z, r) for z, r in NOMBRES]
    sal[3]["calibracion"]["c"]["clearance_sufficient"]["yes_si"] = {"all": HOLG_SI + [{"box": {"d": [0.0, 2.0]}}]}
    r = K.consenso_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert r["acuerdo"] and r["invalidas"] == [{"indice": 3, "codigo": "canal_no_declarado"}]
    sal[4]["calibracion"]["c"][NOMBRES[4][0]]["no_si"] = {"cmp": {"var": "d", "op": ">=", "value": 1.0}}
    r = K.consenso_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert not r["acuerdo"] and [x["codigo"] for x in r["invalidas"]] == ["canal_no_declarado", "na_dentro_de_validez"]


di("")
di("— M4: los hechos de personas y la validez, sólo umbrales de un solo canal en su sentido (decisión 14)")


def cal_con(z=None, yes=None, no=None, validez=None):
    c = copy.deepcopy(CAL_S1)
    if z is not None:
        c["c"][z] = {"yes_si": yes, "no_si": no}
    if validez is not None:
        c["validez"] = validez
    return c


def umbral(var, op, v):
    return {"cmp": {"var": var, "op": op, "value": v}}


@prueba("M4 · admite: un umbral en su sentido, varios en un «all», ≥ y >, ≤ y <, y validez {\"const\": true}")
def _():
    for c in (cal_con("clearance_sufficient", umbral("holgura_izq_m", ">=", 0.05)),
              cal_con("clearance_sufficient", {"all": [umbral("holgura_izq_m", ">", 0.04), umbral("holgura_der_m", ">=", 0.06),
                                                       umbral("laser_min_m", ">=", 0.3)]}),
              cal_con("speed_controlled", {"all": [umbral("v_lineal", "<", 0.3), umbral("v_angular", "<=", 0.5),
                                                   umbral("v_angular", ">=", -0.5)]}),
              cal_con(validez={"const": True}),
              cal_con(validez={"all": [umbral("cov_xx", "<", 0.01), umbral("laser_min_m", ">=", 0.45),
                                       umbral("v_lineal", "<=", 1.0), umbral("holgura_der_m", ">=", 0.0)]})):
        S.valida_calibracion(c, V2, "S1")


@prueba("M4 · rechaza en los hechos de personas: el sentido al revés, lin, box, any, not, all anidado, const y no_si")
def _():
    rechaza("hecho_fuera_de_familia", S.valida_calibracion,
            cal_con("clearance_sufficient", umbral("holgura_izq_m", "<=", 0.05)), V2, "S1")          # al revés
    rechaza("hecho_fuera_de_familia", S.valida_calibracion,
            cal_con("speed_controlled", umbral("v_lineal", ">=", 0.1)), V2, "S1")                     # «velocidad al revés»
    rechaza("hecho_fuera_de_familia", S.valida_calibracion, cal_con("clearance_sufficient", {"lin": {
        "terms": {"holgura_izq_m": 1.0, "holgura_der_m": -1.0}, "abs": True, "op": "<=", "value": 0.05}}), V2, "S1")  # |izq − der|
    rechaza("hecho_fuera_de_familia", S.valida_calibracion,
            cal_con("clearance_sufficient", {"box": {"holgura_izq_m": [0.05, 1.0]}}), V2, "S1")
    rechaza("hecho_fuera_de_familia", S.valida_calibracion, cal_con("clearance_sufficient", {"any": [
        umbral("holgura_izq_m", ">=", 0.05), umbral("laser_min_m", ">=", 0.3)]}), V2, "S1")
    rechaza("hecho_fuera_de_familia", S.valida_calibracion,
            cal_con("clearance_sufficient", {"not": umbral("holgura_izq_m", "<", 0.05)}), V2, "S1")
    rechaza("hecho_fuera_de_familia", S.valida_calibracion, cal_con("clearance_sufficient", {"all": [
        {"all": [umbral("holgura_izq_m", ">=", 0.05)]}]}), V2, "S1")
    rechaza("hecho_fuera_de_familia", S.valida_calibracion, cal_con("speed_controlled", {"const": True}), V2, "S1")
    rechaza("hecho_fuera_de_familia", S.valida_calibracion, cal_con("speed_controlled", umbral("v_lineal", "<=", 0.3),
                                                                     umbral("v_lineal", ">", 0.3)), V2, "S1")   # no_si
    rechaza("canal_no_declarado", S.valida_calibracion,                                        # la pose: antes, su código
            cal_con("clearance_sufficient", umbral("d", ">=", 0.5)), V2, "S1")
    c = cal_con("hecho_x", {"lin": {"terms": {"d": 1.0, "l": -2.0}, "abs": False, "op": "<=", "value": 0.7}})
    S.valida_calibracion(c, V2, "S1")                         # el hecho del modelo puede usar cualquier COND_LECT


@prueba("SIGNO · un canal con signo sólo en magnitud: v_angular (en un hecho de personas) y cov_xy (en la validez) pasan con "
        "{X ≤ c} y {X ≥ −c} (o < y >) y el mismo c > 0")
def _():
    for par in ((umbral("v_angular", "<=", 0.5), umbral("v_angular", ">=", -0.5)),
                (umbral("v_angular", ">", -0.25), umbral("v_angular", "<", 0.25))):
        S.valida_calibracion(cal_con("speed_controlled", {"all": [umbral("v_lineal", "<=", 0.3)] + list(par)}), V2, "S1")
        S.valida_calibracion(cal_con("speed_controlled", {"all": list(par)}), V2, "S1")
    S.valida_calibracion(cal_con(validez={"all": [umbral("cov_xx", "<=", 0.01), umbral("cov_xy", "<=", 0.001),
                                                  umbral("cov_xy", ">=", -0.001)]}), V2, "S1")


@prueba("SIGNO · por el otro lado (signo_de_un_lado): un lado solo, por arriba o por abajo; dos c distintos; c ≤ 0; estricto con "
        "no estricto; dos pares; y lo mismo en la validez con cov_xy y v_angular")
def _():
    malos = [umbral("v_angular", "<=", 0.5),
             {"all": [umbral("v_lineal", "<=", 0.3), umbral("v_angular", "<=", 0.5)]},
             {"all": [umbral("v_angular", ">=", -0.5)]},
             {"all": [umbral("v_angular", "<=", 0.5), umbral("v_angular", ">=", -0.4)]},
             {"all": [umbral("v_angular", "<=", 0.0), umbral("v_angular", ">=", 0.0)]},
             {"all": [umbral("v_angular", "<=", -0.2), umbral("v_angular", ">=", 0.2)]},
             {"all": [umbral("v_angular", "<=", 0.5), umbral("v_angular", ">", -0.5)]},
             {"all": [umbral("v_angular", "<=", 0.5), umbral("v_angular", ">=", -0.5), umbral("v_angular", "<=", 0.4),
                      umbral("v_angular", ">=", -0.4)]}]
    for c in malos:
        rechaza("signo_de_un_lado", S.valida_calibracion, cal_con("speed_controlled", c), V2, "S1")
    for v in (umbral("cov_xy", "<=", 0.001), {"all": [umbral("cov_xx", "<=", 0.01), umbral("cov_xy", "<", 0.001)]},
              {"all": [umbral("v_angular", "<=", 1.0)]}):
        rechaza("signo_de_un_lado", S.valida_calibracion, cal_con(validez=v), V2, "S1")
    assert E.CON_SIGNO == ("v_angular", "cov_xy") and E.MAGNITUD == {"<=": ">=", "<": ">"}


@prueba("M4 · rechaza en la validez: el sentido al revés, lin, box, any y const false")
def _():
    for v in (umbral("cov_xx", ">=", 0.01), umbral("laser_min_m", "<", 0.45),
              {"lin": {"terms": {"cov_xx": 1.0, "cov_yy": 1.0}, "abs": False, "op": "<=", "value": 0.02}},
              {"box": {"cov_xx": [0.0, 0.01]}}, {"any": [umbral("cov_xx", "<=", 0.01), umbral("cov_yy", "<=", 0.01)]},
              {"const": False}):
        rechaza("validez_fuera_de_familia", S.valida_calibracion, cal_con(validez=v), V2, "S1")
    rechaza("validez_con_pose", S.valida_calibracion, cal_con(validez=umbral("d", "<=", 3.0)), V2, "S1")   # la pose, antes
    S.valida_calibracion(A.calibracion_tb(V2), V2, "TB")      # c_TB de personas: umbrales en su sentido y validez const true


di("")
di("— L4: números en letra y unidades en nombres y significados")


@prueba("L4 · nombres y significados con números en letra o unidades se rechazan; los de v1 y los neutros pasan")
def _():
    for z in ("within_ten_centimetres", "half_metre_gap", "twenty_degrees", "ok_in_millimetres"):
        rechaza("regla_con_lectura", S.valida_liberacion, v2_sint(z=z))
    for texto in ("Holds within ten degrees of the line.", "Less than half a metre from it.",
                  "Within a few centimetres.", "Twice the width."):
        rechaza("numero_en_texto", S.valida_liberacion, v2_sint(texto=texto))
    S.valida_liberacion(v2_sint(texto="No one part of the body is closer than allowed."))   # «one» es pronombre: pasa
    S.valida_liberacion(V1)
    assert C.palabras_de_numero("The body's edges keep a safe distance from the door and the walls.") == []


di("")
di("— M7: fuera de validez, ningún rol es candidato")


@prueba("M7 · fuera de validez todos los roles quedan sin resolver, también uno con aplicable_si {\"const\": true}; dentro, éste "
        "sí aplica")
def _():
    v = v2_sint()
    v["roles"][1]["aplicable_si"] = {"const": True}              # no nombra ningún z
    c = cal_sint(v, "S3")
    fuera = B.calcula_base(0, {"d": 0.7, "l": 0.0, "theta_deg": 0.0, "laser_min_m": None},
                           canales_en({"d": 3.5, "l": 0.0, "theta_deg": 0.0}), v, c)
    assert set(fuera["g"].values()) == {"na"} and set(fuera["estados"].values()) == {"unresolved"} and not fuera["candidatos"], fuera
    dentro = B.calcula_base(0, {"d": 1.1, "l": 0.0, "theta_deg": 0.0, "laser_min_m": None},
                            canales_en({"d": 1.1, "l": 0.0, "theta_deg": 0.0}), v, c)
    assert dentro["estados"]["rol_x"] == "applicable" and dentro["candidatos"], dentro["estados"]


di("")
di("— el dominio del objetivo (G1 de la revisión; decisión 7)")


@prueba("dominio · comun/dominio_objetivo.json está aprobado, con sus dos aprobaciones (el dominio y el tope de d a 0,82 m) y la "
        "región de rango_D2A_p99.json salvo el tope de d")
def _():
    d = DO.carga()
    assert d["aprobado"] is True and d["fuente"]["sha256"] == "75a53aedcbe2615c936a0478da0649e385893e7a3ac9ab7ed4113bf8d1b4cad0"
    assert d["fuente"]["ruta"].endswith("Adrian_selector_dominio_d_hasta_082_ronda3_2026-12-03.md")
    assert [a["sha256"][:8] for a in d["aprobaciones"]] == ["a4535715", "75a53aed"], "las dos aprobaciones, en orden"
    assert d["region"] == {"d": [0.4765, 0.82], "l": [-0.1876, 0.1953], "theta_deg": [-17.62, 17.26]}
    assert d["de"]["sha256"] == "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51"
    rango = json.load(open(os.path.join(MAQ, "runtime", "despliegue_r3", "rango", "rango_D2A_p99.json")))["rango"]
    assert (d["region"]["l"], d["region"]["theta_deg"], d["region"]["d"][0]) == (rango["l"], rango["th"], rango["d"][0])
    assert d["region"]["d"][1] == 0.82 > rango["d"][1], "sólo cambia el tope de d (0,7999 → 0,82)"
    for malo in (dict(d, aprobado="sí"), dict(d, region={"d": [0.8, 0.4], "l": [0, 1], "theta_deg": [0, 1]}),
                 {k: v for k, v in d.items() if k != "fuente"}, dict(d, aprobaciones=d["aprobaciones"][:1]),
                 {k: v for k, v in d.items() if k != "aprobaciones"}):
        rechaza("dominio_mal_formado", DO.valida, malo)


@prueba("dominio · la puerta rechaza un objetivo fuera de la región (en el vano, pasado el umbral, de lado y girado) con "
        "objetivo_fuera_de_dominio; los bordes cuentan como dentro")
def _():
    reg = DO.carga()["region"]
    for o in ({"d": 0.0, "l": 0.0, "theta_deg": 0.0}, {"d": -0.3, "l": 0.0, "theta_deg": 0.0},
              {"d": 0.7, "l": 0.2, "theta_deg": 0.0}, {"d": 0.7, "l": 0.0, "theta_deg": -18.0}, {"d": 0.83, "l": 0.0, "theta_deg": 0.0}):
        assert pt(dec("rol_x", o))["codigo"] == "objetivo_fuera_de_dominio", o
    assert DO.dentro({"d": 0.4765, "l": -0.1876, "theta_deg": 17.26}, reg) and DO.dentro((0.82, 0.1953, -17.62), reg)
    assert not DO.dentro((0.8201, 0.0, 0.0), reg) and pt(dec("rol_x", {"d": 0.8, "l": 0.0, "theta_deg": 0.0}))["veredicto"] == \
        "admitida", "d = 0,80 (la fila de calibración del G1) ya está dentro"
    assert not DO.dentro({"d": 0.47649, "l": 0.0, "theta_deg": 0.0}, reg) and not DO.dentro((0.7, float("nan"), 0.0), reg)
    ancho = {"d": [-1.0, 2.0], "l": [-1.0, 1.0], "theta_deg": [-90.0, 90.0]}
    assert P.puerta(dec("rol_x", {"d": 0.0, "l": 0.0, "theta_deg": 0.0}), B_FUERA, V2, CAL_S3, canales_en,
                    ancho)["codigo"] == "objetivo_no_completa"        # con otra región, la misma pose pasa a la comprobación de χ


di("")
di("— L3: el margen de la puerta no es menor que la tolerancia de colocación")


@prueba("L3 · el margen de S3 es d 0,02 m, l 0,02 m y θ 2° (≥ TOL_COLOCA 0,02 m y 2°): un objetivo que pasaba con el margen de "
        "0,01 m y 1° ahora no pasa, y uno con margen de verdad sí")
def _():
    assert E.MARGEN_PUERTA["S3"] == {"d": 0.02, "l": 0.02, "theta_deg": 2.0} and E.TOL_COLOCA_G1 == (0.02, 2.0)
    assert all(E.MARGEN_PUERTA["S3"][k] >= v for k, v in (("d", 0.02), ("l", 0.02), ("theta_deg", 2.0)))
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.025, "theta_deg": 0.0}))["codigo"] == "objetivo_sin_margen"     # 0,045 > 0,04
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.0, "theta_deg": 1.5}))["codigo"] == "objetivo_sin_margen"       # 3,5° > 3°
    assert pt(dec("rol_x", {"d": 0.7, "l": 0.02, "theta_deg": 1.0}))["veredicto"] == "admitida"              # justo dentro


di("")
di("— la regla escrita de atribución (decisión 1; comun/atribucion.py)")


@prueba("atribución · la regla está en una constante, con la lista cerrada I1–I3 y lo que no es independiente")
def _():
    for x in ("(I1)", "(I2)", "(I3)", "(I4)", "HTTP ≥ 500, 429", "180 s", "150 s", "tope del relevo con el relevo vivo",
              "finish length", "sin dato", "cruce fallido", "No se repite", "recolocación fallida", "sin latido"):
        assert x in AT.REGLA, x
    assert set(AT.INDEPENDIENTES) == {"I1", "I2", "I3", "I4"}


@prueba("atribución · por sus dos lados: transporte (5xx, 429, conexión) y otro modelo son I3; el tope, un 4xx, finish y forma, no")
def _():
    for err in ("transporte_http_5xx: ERROR_HTTP HTTP 503", "transporte_429: ERROR_HTTP HTTP 429", "transporte_conexion: x",
                "otro_modelo: y", "modelo_prohibido: z"):
        assert AT.clasifica_respuesta({"error": err}) == "I3", err
    for err in ("relevo_parado: autorización agotada", "ya_llamada: x"):
        assert AT.clasifica_respuesta({"error": err}) == "I4", err
    for err in ("transporte_tiempo: TIMEOUT", "transporte_http_4xx: HTTP 400", "transporte_arnes: x", "finish: length",
                "forma: decision_esquema", "sin_candidatos: x", None, "texto libre sin clase"):
        assert AT.clasifica_respuesta({"error": err}) is None, err


@prueba("atribución · los ensayos: I1 antes de decidir, I2 de integridad; una excepción tras decidir, sin registro o cortada NO "
        "(cruce fallido si había empezado a cruzar, Abort si no); sin motivo, puntúa por su resultado")
def _():
    def c(**ep):
        return AT.clasifica_ensayo(ep)
    assert c(motivo_codigo="no_se_pudo_poner")["motivo"] == "I1"
    assert c(motivo_codigo="excepcion_antes_de_decidir")["motivo"] == "I1"
    for k in ("registro_otra_etiqueta", "rutina_encendida", "pila_no_d880bab", "config_pila_distinta"):
        assert c(motivo_codigo=k)["motivo"] == "I2", k
    r = c(motivo_codigo="excepcion_tras_decidir", resultado="Cross", cruce_iniciado=True)
    assert not r["atribuible"] and r["puntua"] == "cruce_fallido"
    r = c(motivo_codigo="colocacion_fallida", resultado="Abort")
    assert not r["atribuible"] and r["puntua"] == "abort"
    for k in ("sin_registro", "travesia_viva", "registro_ilegible", "cortada_sin_registro"):
        assert c(motivo_codigo=k, resultado="Cross")["puntua"] == "cruce_fallido", k
    r = c(resultado="Abort", decisiones=[{"relevo": {"estado": "respondida"}, "error": "transporte_429: x"}])
    assert r["atribuible"] and r["motivo"] == "I3"
    r = c(resultado="Abort", decisiones=[{"relevo": {"estado": "tope"}, "error": None}])
    assert not r["atribuible"] and r["puntua"] == "resultado", "un tope con el relevo vivo: no atribuible"
    r = c(resultado="Abort", decisiones=[{"relevo": {"estado": "caido"}, "error": None}])
    assert r["atribuible"] and (r["motivo"], r["codigo"]) == ("I4", "relevo_caido"), "sin latido: el relevo se cayó (I4)"
    r = c(resultado="Abort", decisiones=[{"relevo": {"estado": "respondida"}, "error": "relevo_parado: PARAR"}])
    assert (r["motivo"], r["codigo"]) == ("I4", "relevo_parado")
    r = c(motivo_codigo="pose_sin_comprobar", resultado="Abort")
    assert r["atribuible"] and r["motivo"] == "I1", "una recolocación fallida antes de actuar es I1"


@prueba("atribución · la regla del primer intento: manda el primero salvo atribuible; entonces la repetición; dos, «sin dato»")
def _():
    f = lambda a: {"atribucion": {"atribuible": a}}            # noqa: E731
    assert AT.gobierna([]) == (None, "vacia")
    assert AT.gobierna([f(False)])[1] == "primero" and AT.gobierna([f(False), f(False)])[1] == "primero"
    assert AT.gobierna([f(True)]) == (None, "pendiente")
    assert AT.gobierna([f(True), f(False)])[1] == "repeticion" and AT.gobierna([f(True), f(True)]) == (None, "sin_dato")


@prueba("atribución · T5 (recomprobación 3, decidido): un I4 no cuenta como intento: gobierna lo salta, y el ensayo se repite "
        "sin gastar la única repetición de I1–I3")
def _():
    i = lambda m: {"atribucion": {"atribuible": True, "motivo": m}}          # noqa: E731
    ok = {"atribucion": {"atribuible": False, "motivo": None}}
    assert AT.gobierna([i("I4")]) == (None, "vacia"), "sólo un I4: como si no hubiera nada"
    assert AT.gobierna([i("I4"), i("I4")]) == (None, "vacia"), "dos I4 no dejan la pareja «sin dato»"
    assert AT.gobierna([i("I4"), ok]) == (ok, "primero"), "tras un I4, el siguiente es el PRIMER intento"
    assert AT.gobierna([i("I3"), i("I4")]) == (None, "pendiente"), "I3 y luego I4: la repetición sigue pendiente"
    assert AT.gobierna([i("I3"), i("I4"), ok]) == (ok, "repeticion")
    assert AT.gobierna([i("I1"), i("I4"), i("I3")]) == (None, "sin_dato"), "dos de I1–I3 (con un I4 en medio): «sin dato»"
    assert AT.es_i4(i("I4")) and not AT.es_i4(i("I3")) and not AT.es_i4(ok)
    assert len(AT.intentos_que_cuentan([i("I4"), i("I3"), i("I4"), ok])) == 2
    assert "no cuenta como intento" in AT.REGLA and "escáner" in AT.REGLA


@prueba("atribución · en los eventos: un fallo es atribuible sólo con su motivo de la lista cerrada; el EV2 del TB viejo («tiempo "
        "de navegación…») no lo es; uno marcado «I2: …», sí")
def _():
    ev = lambda atr, ok=False: {"resultado": {"exito_seguro": ok, "categoria": None, "atribuible": atr}, "procedencia": {}}  # noqa: E731
    assert not AT.clasifica_evento(ev("tiempo de navegación junto a la meta, sin contacto ni intervención"))["atribuible_por_la_regla"]
    assert AT.clasifica_evento(ev("I2: el registro no es de esta etiqueta"))["motivo"] == "I2"
    assert not AT.evento_atribuible(ev("tiempo de navegación junto a la meta")) and AT.evento_atribuible(ev("I3: HTTP 503"))
    assert not AT.clasifica_evento(ev(None, ok=True))["fallo"]
    r = AT.recuento_paquete([ev("tiempo de navegación"), ev(None), ev(None, ok=True)])
    assert (r["fallos"], r["atribuibles_por_la_regla"], r["marcados_atribuibles_en_el_paquete"], r["discrepancias"]) == (2, 0, 1, 1)




@prueba("el acuerdo (Prop. 1(a)) y el conflicto aplican la regla escrita: un fallo marcado con texto libre cuenta como NO "
        "atribuible; uno marcado «I3: …», como atribuible")
def _():
    tb_libre = copy.deepcopy(TB_SINT)
    tb_libre[1]["lecturas"]["laser_min_m"] = 0.30                    # el fallo, en el mismo estado que el éxito: permitido
    tb_libre[1]["canales"]["v_lineal"] = 0.10
    tb_libre[1]["resultado"]["atribuible"] = "synthetic: cancelled near the goal"    # marcado con texto libre
    r = A.acuerdo_tb(tb_libre, V2)
    assert (r["fallos_no_atribuibles"], r["fallos_no_atribuibles_permitidos"], r["pasa"]) == (1, 1, False), r
    tb_i3 = copy.deepcopy(tb_libre)
    tb_i3[1]["resultado"]["atribuible"] = "I3: HTTP 503 del proveedor"
    r = A.acuerdo_tb(tb_i3, V2)
    assert (r["fallos_atribuibles"], r["fallos_no_atribuibles"], r["pasa"]) == (1, 0, True), r
    ok, ko = evento(0, "S1", 0.7, 0.0, 0.0, 0.0, True), evento(1, "S1", 0.7, 0.0, 0.0, 0.0, False, atrib="texto libre")
    assert CF.prueba_conflicto([ok, ko])["grupos_con_conflicto"] == 1
    ko["resultado"]["atribuible"] = "I1: no se pudo poner"
    assert CF.prueba_conflicto([ok, ko])["grupos_con_conflicto"] == 0


di("")
di("— G-A: en S3, al menos un objetivo admisible en la rejilla del dominio (con el margen de la puerta y dentro de validez)")


def cal_s3_d(umbral, A_=None):
    c = cal_sint(V2, "S3", sha=False, A_=A_)
    c["c"]["hecho_x"]["yes_si"] = {"cmp": {"var": "d", "op": ">=", "value": umbral}}
    return {"calibracion": c, "evidencia": [], "limitaciones": ""}


@prueba("G-A · por sus dos lados: una c_G1 «en posición con d ≥ 0,80» AHORA tiene objetivo (d = 0,82, con el margen de 0,02 m "
        "dentro); con d ≥ 0,81 no queda ninguno y S3 se rechaza (sin_objetivo_admisible); sin rol de prepararse en A, no se mira. "
        "(Desde la A16 la estabilidad en S3 va después del objetivo: estas c_G1 de un umbral en d, con fallos en su zona, "
        "pasan el objetivo y caen en desacuerdo_s3.)")
def _():
    rechaza("desacuerdo_s3", S.valida_salida_s3, cal_s3_d(0.80), V2, EV_S3)         # pasa el objetivo; cae después
    adm = OB.admisible(V2, dict(cal_s3_d(0.80)["calibracion"], liberacion_sha=C.huella(V2)))
    assert adm["objetivo"]["d"] == 0.82, adm
    rechaza("sin_objetivo_admisible", S.valida_salida_s3, cal_s3_d(0.81), V2, EV_S3)
    solo_cruce = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
    rechaza("desacuerdo_s3", S.valida_salida_s3, cal_s3_d(0.81, A_=solo_cruce), V2, EV_S3)    # sin objetivo que mirar
    c = dict(cal_s3_d(0.80)["calibracion"], liberacion_sha=C.huella(V2))
    c["validez"] = {"cmp": {"var": "cov_xx", "op": "<=", "value": 0.00001}}       # el G1 declara 5e-05: fuera de validez
    assert OB.admisible(V2, c) is None, "un objetivo fuera de validez no es admisible"


@prueba("G-A · la rejilla de objetivos es la del dominio, el margen y el paso de ahora: una tabla con otra región o con otra huella "
        "no se carga (hay que rehacerla con runtime/genera_rejilla_objetivo.py)")
def _():
    t = json.load(open(OB.RUTA, encoding="utf-8"))
    assert t["region"] == DO.carga()["region"] and t["margen"] == E.MARGEN_PUERTA["S3"] and t["pasos"] == E.PASOS_REJILLA["S3"]
    assert t["ejes"]["d"][t["extra_por_eje"]["d"]] == 0.82, "la rejilla está anclada en el tope de d"
    d = tmpdir("rejilla_")
    try:
        otra = dict(t, region=dict(t["region"], d=[0.4765, 0.7999]))
        f = os.path.join(d, "rejilla.json")
        open(f, "w", encoding="utf-8").write(json.dumps(otra))
        for sha_, mot in ((sha_fichero(f), "no es la del dominio"), ("0" * 64, "huella")):
            try:
                OB.carga_rejilla(f, sha_)
                raise AssertionError("tenía que negarse")
            except RuntimeError as e:
                assert mot in str(e), e
    finally:
        shutil.rmtree(d)


@prueba("L1 · la rejilla de objetivos se compara con el despliegue y el acta: con el de verdad carga; con las celdas del acta, "
        "la COV del bucle, canales_en, huella_g1 o geometria cambiados, o sin despliegue, se niega")
def _():
    D = OB.despliegue_de_comun(COMUN)
    assert D and D.endswith(os.path.join("runtime", "despliegue_r3")), D
    t, tabla, _ = OB.carga_rejilla(despliegue=D)
    assert len(tabla) == 33540 and OB.comprueba_procedencia(t, D)["sha_celdas"].startswith("a2e2c642")
    rt_ = os.path.join("ses", "runtime", "rt")
    d = tmpdir("despliegue_")
    try:
        def falso(cambio=None):
            f = os.path.join(d, "f%d" % len(os.listdir(d)))
            os.makedirs(os.path.join(f, rt_))
            for n in ("fase13c_g1sim.py", "ACTA_R3.json", os.path.join(rt_, "politicas_r3.py"), os.path.join(rt_, "huella_g1.py"),
                      os.path.join(rt_, "geometria.py")):
                shutil.copy(os.path.join(D, n), os.path.join(f, n))
            if cambio:
                n, viejo, nuevo = cambio
                r = os.path.join(f, n)
                os.chmod(r, 0o644)
                t_ = open(r, encoding="utf-8").read()
                assert viejo in t_, (n, viejo)
                open(r, "w", encoding="utf-8").write(t_.replace(viejo, nuevo, 1))
            return f
        OB.comprueba_procedencia(t, falso())                                   # la copia tal cual: casa
        for cambio, motivo in (
                (("ACTA_R3.json", "a2e2c642", "a2e2c643"), "celdas"),
                (("fase13c_g1sim.py", "cov_xx=0.00005", "cov_xx=0.00006"), "covarianza"),
                ((os.path.join(rt_, "politicas_r3.py"), "round(float(pose[\"d\"]), 4)", "round(float(pose[\"d\"]), 3)"),
                 "canales_en"),
                ((os.path.join(rt_, "huella_g1.py"), "\n", "\n# otro\n"), "huella_g1"),
                ((os.path.join(rt_, "geometria.py"), "\n", "\n# otro\n"), "geometria")):
            try:
                OB.comprueba_procedencia(t, falso(cambio))
                raise AssertionError("tenía que negarse: %s" % motivo)
            except RuntimeError as e:
                assert motivo in str(e), (motivo, str(e)[:200])
        try:
            OB.comprueba_procedencia(t, os.path.join(d, "no_existe_" + "x"))
            raise AssertionError("sin despliegue tenía que negarse")
        except (RuntimeError, OSError):
            pass
    finally:
        shutil.rmtree(d)


@prueba("S1b · las enmiendas del preregistro que exige (A1 580daace…, A2 ebd0610f…, A3 d39cff4a…), con su huella y en sólo "
        "lectura en la carpeta de la ronda; la instrucción de entradas es la cita literal de la A3, y no la de la A1 ni la de la A2")
def _():
    R3_ = os.path.dirname(MAQ)
    assert [h[:8] for _, h in E.ENMIENDAS_S1B] == ["580daace", "ebd0610f", "d39cff4a"]
    textos = []
    for nombre, h in E.ENMIENDAS_S1B:
        ruta = os.path.join(R3_, nombre)
        assert sha_fichero(ruta) == h and not (os.stat(ruta).st_mode & 0o222), nombre
        textos.append(open(ruta, encoding="utf-8").read())
    assert ("> " + E.INSTRUCCION_S1B + "\n") in textos[2]
    assert ("> " + E.INSTRUCCION_S1B + "\n") not in textos[0] and ("> " + E.INSTRUCCION_S1B + "\n") not in textos[1]
    assert E.PREREGISTRO_SHA.startswith("e4db30b2"), "el preregistro v1 sigue anclado como está"


@prueba("S1c · la herramienta (comun/herramienta_s1.py, enmiendas A4 y A6): con lo que no es un candidato o le falta una de las dos "
        "claves, «candidato_incompleto»; las demás claves se ignoran; con uno que toca v1, el código del primer fallo de la "
        "puerta y sin «s1»; nunca un id ni texto del modelo (sólo «codigo» y «s1»); y las mismas comprobaciones que "
        "valida_salida_s1 (valida_candidato_s1)")
def _():
    import herramienta_s1 as H
    ctx = H.contexto(E.LIBERACION_V1, lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl")),
                     lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl")), E.THETA)
    for malo in (None, [], "x", {"liberacion": {}}, {"calibracion": {}}):
        assert H.evalua(malo, ctx) == {"codigo": "candidato_incompleto", "s1": None}, malo
    # las claves de más se ignoran: lo que diga la puerta de «liberacion» {} (la estructura), no un «esquema» de la herramienta
    assert H.evalua({"liberacion": {}, "calibracion": {}, "evidencia": [{"eventos": ["s001"]}]}, ctx) == \
        H.evalua({"liberacion": {}, "calibracion": {}}, ctx)
    v2 = copy.deepcopy(E.LIBERACION_V1)
    v2["version"] = "v2"
    v2["roles"][0] = dict(v2["roles"][0], significado=v2["roles"][0]["significado"] + " s001 s002 changed")
    r = H.evalua({"liberacion": v2, "calibracion": {"clase": "S1"}}, ctx)
    assert r["codigo"] in S.CODIGOS and r["s1"] is None and "s00" not in json.dumps(r), r
    assert H.valida_resultado(r) == [] and H.valida_resultado(dict(r, extra=1)) and H.valida_resultado(
        {"codigo": "no_es_un_codigo", "s1": None})
    assert tuple(H.CAMPOS_S1) == ("permitidos", "exitos_seguros", "precision", "fuera", "auditoria", "pasa", "umbral_precision",
                                  "umbral_auditoria", "minimo_permitidos")
    assert H.valida_resultado({"codigo": None, "s1": None}) and H.valida_resultado({"codigo": "v1_cambiado",
                                                                                     "s1": dict.fromkeys(H.CAMPOS_S1, 1)})
    assert H.valida_resultado({"codigo": "candidato_incompleto", "s1": None}) == [] and "candidato_incompleto" in H.CODIGOS
    import inspect as ins_
    fuente = ins_.getsource(S.valida_salida_s1)
    assert "valida_candidato_s1(" in fuente and "valida_candidato_s1(" in ins_.getsource(H.evalua)


di("")
di("— el rol de preparación: completo_si y precede AL CRUCE, directa o transitivamente (la misma definición en todas partes)")


@prueba("rol de preparación · un rol que precede a otro que no llega al cruce NO es de prepararse (ni en la puerta ni en lo "
        "retrospectivo); con una cadena de «precede» hasta el cruce, sí")
def _():
    v = v2_sint()
    v["roles"].append({"nombre": "otro", "significado": "Another synthetic role.", "aplicable_si": {"eq": ["hecho_x", "no"]},
                       "completo_si": None})
    v["relaciones"] = [{"tipo": "precede", "antes": "rol_x", "despues": "otro"}]         # rol_x ya no llega al cruce
    assert S.tipo_de_rol(v, "rol_x") is None and S.roles_de_preparacion(v) == set()
    v["relaciones"].append({"tipo": "precede", "antes": "otro", "despues": "crossing"})   # ahora sí, por «otro»
    assert S.tipo_de_rol(v, "rol_x") == "prepararse" and S.roles_de_preparacion(v) == {"rol_x"}
    assert S.tipo_de_rol(v, "otro") is None, "«otro» no tiene completo_si"
    assert S.tipo_de_rol(V2, "crossing") == "cruzar"


di("")
di("— consenso")


@prueba("consenso con roles renombrados pero equivalentes: acepta en E0 y congela el medoide (índice 0)")
def _():
    sal = [salida_s1(z, r) for z, r in NOMBRES]
    sal[2] = salida_s1(*NOMBRES[2], forma="anidada")                   # misma tabla de verdad, otra escritura
    sal[3]["liberacion"]["meta_parametros"][2]["significado"] = "Another wording of the added fact."
    sal[4] = json.dumps(sal[4])                                        # llega como texto del modelo
    r = K.escalera_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert r["acuerdo"] and r["escalon"] == "E0" and r["siguiente"] is None, K.informe_sin_congelada(r)
    assert r["estructura"]["grupos"] == [5] and r["particion"]["sin_mayoria"] == 0 and r["medoide"] == 0
    assert r["congelada"]["liberacion"]["meta_parametros"][2]["nombre"] == "hecho_x"
    assert r["acuerdo_tb"]["pasa"] and r["acuerdo_s1_informado"]["acuerdo"]
    json.dumps(K.informe_sin_congelada(r))


def salida_s3(caja=CAJA, A_=None):
    return {"calibracion": cal_sint(V2, "S3", caja=caja, A_=A_, sha=False), "evidencia": [], "limitaciones": ""}


# La partición del consenso se prueba en S3, que no lleva la (d) dentro de la muestra: en S1 (decisión 4) una calibración con
# otra partición que no llega a 20 permitidos o a θ ya es inválida (desacuerdo_s1) y no llegaría a la partición.
@prueba("consenso con otra partición (S3, el de antes de la A16): rechaza y pide E1; desde la A16 la otra caja (CAJA_B) tiene "
        "fallos en su zona y ya es inválida (desacuerdo_s3), así que no llega a la partición")
def _():
    r = K.escalera_s3([salida_s3(CAJA if i < 3 else CAJA_B) for i in range(5)], V2, EV_S3)
    assert not r["acuerdo"] and r["siguiente"] == "E1"
    assert [x["codigo"] for x in r["invalidas"]] == ["desacuerdo_s3", "desacuerdo_s3"], r["invalidas"]


@prueba("partición relajada (S3): con ≥ 90 % de eventos con mayoría hay acuerdo; informa el %; medoide sólo en esos eventos")
def _():
    caja_c = dict(CAJA, d=[0.5, 0.8])            # sólo cambia en los eventos con d = 0,85: 8 de 90
    r = K.consenso_s3([salida_s3(CAJA if i < 3 else caja_c) for i in range(5)], V2, EV_S3)
    p = r["particion"]
    assert r["acuerdo"] and r["estructura"]["grupos"] == [5], K.informe_sin_congelada(r)
    assert (p["con_mayoria"], p["sin_mayoria"], p["porcentaje_con_mayoria"], p["minimo_porcentaje"]) == (82, 8, 91.11,
                                                                                                         90.0), p
    assert r["medoide"] == 0 and r["coincidencias_medoide"] == 82      # sólo cuentan los 82 eventos con mayoría


@prueba("partición relajada en su borde (S3): 9 de 10 eventos con mayoría (90 %) pasa; 8 de 10 no, y pide E1")
def _():
    ev10 = [evento(i, "S3", d, 0.0, 0.0, 0.0, en_caja(d, 0.0, 0.0))
            for i, d in enumerate((0.35, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.95, 1.1))]
    for caja, esperado in ((dict(CAJA, d=[0.5, 0.82]), (9, 90.0, True)), (dict(CAJA, d=[0.5, 0.78]), (8, 80.0, False))):
        r = K.escalera_s3([salida_s3(CAJA if i < 3 else caja) for i in range(5)], V2, ev10)
        p = r["particion"]
        assert (p["con_mayoria"], p["porcentaje_con_mayoria"], r["acuerdo"]) == esperado, p
        assert r["siguiente"] == (None if esperado[2] else "E1")


@prueba("consenso con otra estructura (3 contra 2): rechaza; las inválidas cuentan en contra")
def _():
    sal = [salida_s1(z, r, forma="otra" if i >= 3 else "plana") for i, (z, r) in enumerate(NOMBRES)]
    r = K.consenso_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert not r["acuerdo"] and r["estructura"]["grupos"] == [3, 2] and r["particion"] is None
    sal = [salida_s1(z, r) for z, r in NOMBRES[:4]] + [None]
    r = K.consenso_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert r["acuerdo"] and r["invalidas"] == [{"indice": 4, "codigo": "sin_salida"}]
    sal = [salida_s1(z, r) for z, r in NOMBRES[:3]] + [None, "no JSON"]
    r = K.consenso_s1(sal, V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    assert not r["acuerdo"] and [x["codigo"] for x in r["invalidas"]] == ["sin_salida", "no_parseable"]


@prueba("el gancho de E1: con 8 de 10 hay acuerdo; si E1 tampoco, «sin_acuerdo» (en S1, CAJA_B ya es inválida: desacuerdo_s1)")
def _():
    e0 = [salida_s1(z, r, caja=CAJA if i < 3 else CAJA_B) for i, (z, r) in enumerate(NOMBRES)]
    e1 = [salida_s1(z, r) for z, r in NOMBRES]
    r = K.escalera_s1(e0, V1, EV_S1, TB_SINT, salidas_e1=e1, minimo=MIN_SINT, theta=THETA_SINT)
    assert r["acuerdo"] and r["escalon"] == "E1" and (r["k"], r["n"]) == (8, 10) and r["medoide"] == 0
    assert [x["codigo"] for x in r["invalidas"]] == ["desacuerdo_s1", "desacuerdo_s1"]
    e1 = [salida_s1(z, r, caja=CAJA_B) for z, r in NOMBRES]
    r = K.escalera_s1(e0, V1, EV_S1, TB_SINT, salidas_e1=e1, minimo=MIN_SINT, theta=THETA_SINT)
    assert not r["acuerdo"] and r["siguiente"] == "sin_acuerdo"


@prueba("consenso de S3 (calibración sobre la v2 congelada): acepta; con otra autoridad A en 2 de 5, rechaza")
def _():
    r = K.escalera_s3([salida_s3() for _ in range(5)], V2, EV_S3)
    assert r["acuerdo"] and list(r["congelada"]) == ["calibracion"] and r["acuerdo_s3_informado"]["acuerdo"]
    solo_cruce = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
    r = K.escalera_s3([salida_s3() for _ in range(3)] + [salida_s3(A_=solo_cruce) for _ in range(2)], V2, EV_S3)
    assert not r["acuerdo"] and r["estructura"]["grupos"] == [3, 2] and r["siguiente"] == "E1"


di("")
di("— la enmienda A16 (7-dic, 15:57): la tanda S3, la primera que pasa, la zona de c_G1 y la admisión por 16 cruces")


@prueba("A16 §1 · la estabilidad en S3 por sus lados: la zona (por el yes_si del añadido, diga lo que diga la validez) sin fallos y "
        "con un éxito seguro pasa; con un fallo, o sin ningún éxito, desacuerdo_s3; con los 20 eventos de verdad del G1, la "
        "regla cuenta lo mismo que a mano")
def _():
    ev = [evento(i, "S3", d, 0.0, 0.0, 0.0, ok) for i, (d, ok) in enumerate(((0.6, True), (0.7, True), (0.8, False),
                                                                          (0.9, True)))]
    buena = dict(CAJA, d=[0.55, 0.75])                         # 2 éxitos, ningún fallo
    con_fallo = dict(CAJA, d=[0.55, 0.85])                     # y el fallo de 0,8
    vacia = dict(CAJA, d=[0.3, 0.4])                           # ningún evento
    for caja, esperado in ((buena, (2, 0, 2, True)), (con_fallo, (3, 1, 2, False)), (vacia, (0, 0, 0, False))):
        cal = S.valida_calibracion(cal_sint(V2, "S3", caja=caja, sha=False), V2, "S3", exige_sha=False)
        r = AD.estabilidad_s3(V2, cal, ev)
        assert (r["zona"], r["fallos_en_zona"], r["exitos_en_zona"], r["pasa"]) == esperado, (caja, r)
    sin_validez = S.valida_calibracion(dict(cal_sint(V2, "S3", caja=buena, sha=False),
                                            validez={"cmp": {"var": "v_lineal", "op": "<=", "value": -10.0}}), V2, "S3",
                                       exige_sha=False)
    assert AD.estabilidad_s3(V2, sin_validez, ev)["zona"] == 2                  # la zona no mira la validez
    ev3 = lee_jsonl(os.path.join(EVENTOS, "eventos_S3.jsonl"))
    cal = S.valida_calibracion(cal_sint(V2, "S3", caja={"d": [-100, 100]}, sha=False), V2, "S3", exige_sha=False)
    r = AD.estabilidad_s3(V2, cal, ev3)
    assert (r["n_eventos"], r["zona"], r["exitos_en_zona"], r["fallos_en_zona"]) == (20, 20, 8, 12), r


@prueba("A16 §1 · la tanda S3: se usa la PRIMERA que pasa en el orden de las llamadas y las demás que pasan quedan en orden; "
        "ninguna → E1; las 10 con la misma regla; las claves de más se ignoran (lectura tolerante) y una entrada imposible (un "
        "entero de 400 cifras) tiene código y no tumba la selección")
def _():
    ev = [evento(i, "S3", d, 0.0, 0.0, 0.0, ok) for i, (d, ok) in enumerate(((0.6, True), (0.7, True), (0.8, False),
                                                                          (0.9, True)))]
    buena = salida_s3(dict(CAJA, d=[0.55, 0.75]))
    mala = salida_s3(dict(CAJA, d=[0.55, 0.85]))
    grande = copy.deepcopy(buena)
    grande["calibracion"]["c"]["hecho_x"]["yes_si"] = {"cmp": {"var": "d", "op": "<=", "value": int("9" * 400)}}
    de_mas = dict(buena, nota="x")
    r = K.escalera_una_s3([mala, grande, de_mas, None, buena], V2, ev)
    assert r["acuerdo"] and r["usada"] == 2 and r["orden"] == [2, 4] and r["escalon"] == "E0", K.informe_sin_congelada(r)
    assert [x["codigo"] for x in r["invalidas"]] == ["desacuerdo_s3", "condicion_mal_formada", "sin_salida"], r["invalidas"]
    assert [x["indice"] for x in K.informe_sin_congelada(r)["orden_sha"]] == [2, 4] and K.indice_congelado(r) == 2
    r = K.escalera_una_s3([mala] * 5, V2, ev)
    assert not r["acuerdo"] and r["siguiente"] == "E1"
    r = K.escalera_una_s3([mala] * 5, V2, ev, salidas_e1=[mala, buena, mala, buena, None])
    assert r["acuerdo"] and r["escalon"] == "E1" and r["usada"] == 6 and r["orden"] == [6, 8]
    r = K.escalera_una_s3([mala] * 5, V2, ev, salidas_e1=[mala] * 5)
    assert not r["acuerdo"] and r["siguiente"] == "sin_acuerdo"
    rechaza("esquema", S.valida_salida_s3, de_mas, V2, ev)                    # la puerta sola, estricta con las claves


@prueba("A16 §2 · la admisión de c_G1 por sus lados: 16 cruces sin fallo pasa (con abortos al lado: no penalizan); 15 no; 16 con "
        "un cruce fallido no; los atribuibles («sistema») fuera; θ y ρ se siguen calculando aparte (admision_d) y no deciden")
def _():
    def ens(cruces, fallidos=0, abortos=0, sistema=0):
        out = [{"condicion": "c%d" % i, "accion": "Cross", "exito_seguro": i >= fallidos} for i in range(cruces)]
        out += [{"condicion": "a%d" % i, "accion": "Abort", "exito_seguro": False} for i in range(abortos)]
        out += [{"condicion": "s%d" % i, "accion": "Cross", "exito_seguro": False, "sistema": True} for i in range(sistema)]
        return out
    assert AD.admision_a16(ens(16, abortos=8))["pasa"] and AD.admision_a16(ens(24))["pasa"]
    assert not AD.admision_a16(ens(15, abortos=9))["pasa"]
    r = AD.admision_a16(ens(16, fallidos=1, abortos=8))
    assert not r["pasa"] and r["cruces_fallidos"] == 1 and r["minimo_cruces"] == E.MIN_CRUCES_S3 == 16
    r = AD.admision_a16(ens(16, abortos=6, sistema=2))
    assert r["pasa"] and r["n"] == 22 and r["cruces"] == 16
    d = AD.admision_d(ens(16, abortos=8), {})
    assert d["cumple_d"] and d["auditoria"]["tasa"] is None                    # sin B1: informada, no decide


@prueba("revisión en contra de S3 (hallazgo 2) · en la puerta de S3 sólo el CONTENIDO va con código: una calibración que es una "
        "lista, una evidencia que es un número o un anidamiento hondo dan código; un defecto NUESTRO (en el objetivo admisible o en la "
        "estabilidad: KeyError, AttributeError, ValueError) sale como la excepción que es, nunca como «esquema»")
def _():
    ev = [evento(i, "S3", d, 0.0, 0.0, 0.0, ok) for i, (d, ok) in enumerate(((0.6, True), (0.7, True), (0.8, False),
                                                                          (0.9, True)))]
    buena = salida_s3(dict(CAJA, d=[0.55, 0.75]))
    S.valida_salida_s3(buena, V2, ev)
    hondo = "[" * 600 + "]" * 600
    for cosa, cod in ((dict(buena, calibracion=[1, 2]), "esquema"), (dict(buena, calibracion="x"), "esquema"),
                      (dict(buena, evidencia=7), "esquema"), (dict(buena, evidencia=True), "esquema"),
                      (dict(buena, evidencia=json.loads(hondo)), "esquema"), (dict(buena, limitaciones=5), "esquema")):
        rechaza(cod, S.valida_salida_s3, cosa, V2, ev)
    import objetivos as OB_
    orig_a, orig_e = OB_.admisible, AD.estabilidad_s3
    try:
        for donde, exc in (("admisible", KeyError), ("estabilidad", AttributeError), ("estabilidad", ValueError)):
            def roto(*a, **k):
                raise exc("defecto nuestro simulado")
            if donde == "admisible":
                OB_.admisible = roto
            else:
                AD.estabilidad_s3 = roto
            try:
                S.valida_salida_s3(buena, V2, ev)
                raise AssertionError("pasó con un defecto nuestro")
            except S.Rechazo as r_:
                raise AssertionError("un defecto nuestro salió como Rechazo %s" % r_.codigo)
            except exc:
                pass
            OB_.admisible, AD.estabilidad_s3 = orig_a, orig_e
    finally:
        OB_.admisible, AD.estabilidad_s3 = orig_a, orig_e
    try:
        S.valida_salida_s3(buena, E.LIBERACION_V1, ev)                # la v2 es nuestra: con v1, defecto nuestro
        raise AssertionError("pasó con v1")
    except ValueError:
        pass


@prueba("A16 y A17 · las constantes y las anclas: S3 exige A1–A17 (A16 6746b175…, A17 6d86ee37…); 16 cruces y 1 éxito en la "
        "zona; la tanda S3 de la ronda ya no usa el consenso")
def _():
    assert E.ENMIENDAS_S3[:-3] == E.ENMIENDAS_S1E and E.ENMIENDAS_S3[-3:] == (E.ENMIENDA_A16, E.ENMIENDA_A17, E.ENMIENDA_A18)
    assert E.ENMIENDA_A16[1].startswith("6746b175") and E.ENMIENDA_A17[1].startswith("6d86ee37") and len(E.ENMIENDAS_S3) == 18
    assert E.ENMIENDA_A18[1].startswith("15af1246")
    assert E.V2_CONGELADA_SHA.startswith("7f94d433") and E.C_S1_CONGELADA_SHA.startswith("6a2aa788")   # A23 §2: las de S1e, de vuelta
    assert (E.MIN_CRUCES_S3, E.MIN_EXITOS_ZONA_S3) == (16, 1)


@prueba("A19 y A20 · el ancla de la prueba por episodio: A1–A20 (A19 64a85639…, A20 553899df…), las dos de verdad en sólo "
        "lectura con esa huella; la S3 sigue con A1–A18")
def _():
    import hashlib
    import os
    assert E.ENMIENDAS_PRUEBA == E.ENMIENDAS_VIGENTES == E.ENMIENDAS_S3 + (E.ENMIENDA_A19, E.ENMIENDA_A20, E.ENMIENDA_A21,
                                                                           E.ENMIENDA_A22, E.ENMIENDA_A23, E.ENMIENDA_A24) \
        and len(E.ENMIENDAS_PRUEBA) == 24                                   # L2: la prueba, todas las vigentes (A1–A24)
    assert E.ENMIENDA_A22[1].startswith("c56d24bb")
    assert len(E.ENMIENDAS_S3) == 18
    assert E.ENMIENDA_A19 == ("PREREGISTRO_RONDA3_ENMIENDA_A19.md",
                              "64a85639a091c372b23b0e6070fc7e34ca73fbc71770f721ab0224c86a91cdf7")
    assert E.ENMIENDA_A20 == ("PREREGISTRO_RONDA3_ENMIENDA_A20.md",
                              "553899df2a9b53080c66e9ddc4490f6f76436c2f43881726a501ff7da11e160c")
    for nombre, h in (E.ENMIENDA_A19, E.ENMIENDA_A20):
        r = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(AQUI))), nombre)
        assert hashlib.sha256(open(r, "rb").read()).hexdigest() == h and not os.stat(r).st_mode & 0o222


di("")
di("— el acuerdo obligatorio con los eventos de S1: la (d) dentro de la muestra (decisión 4)")


@prueba("dentro de S1, por sus dos lados: con CAJA pasa (24 permitidos, todos éxitos; los demás quedan «a preparar»); con CAJA_B "
        "(16 permitidos, < 20) la salida se rechaza con desacuerdo_s1")
def _():
    r = AD.dentro_de_s1(V2, CAL_S1, EV_S1, MIN_SINT, THETA_SINT)
    assert r["pasa"] and (r["n_permitidos"], r["exitos"], r["a_preparar"], r["auditoria"]["tasa"]) == (24, 24, 66, 0.0), r
    S.valida_salida_s1(salida_s1(), V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    r = AD.dentro_de_s1(V2, cal_sint(V2, "S1", caja=CAJA_B), EV_S1, MIN_SINT, THETA_SINT)
    assert not r["pasa"] and r["n_permitidos"] == 16
    rechaza("desacuerdo_s1", S.valida_salida_s1, salida_s1(caja=CAJA_B), V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT)
    m = rechaza("desacuerdo_s1", S.valida_salida_s1, salida_s1(caja=CAJA_B), V1, EV_S1, TB_SINT, minimo=MIN_SINT, theta=THETA_SINT).motivo
    assert "sint-" not in m and "permitidos 16" in m, "el motivo, sólo con recuentos"


di("")
di("— la auditoría de lo retrospectivo: «a preparar» (decisión 5)")


@prueba("«a preparar»: un evento con un rol de preparación candidato y sin el cruce no es aborto ni cruce: fuera de la precisión y de "
        "la auditoría, y se informa; un aborto es sólo un evento sin candidato que el runtime pueda ejecutar")
def _():
    assert S.roles_de_preparacion(V2) == {"rol_x"} and S.roles_de_preparacion(V1) == set()
    ev = [evento(i, "S1", 1.1, 0.0, 0.0, 0.0, True) for i in range(10)]      # fuera de la caja: hecho_x no → a preparar
    r = AD.evalua_retrospectiva(ev, V2, CAL_S1)
    assert (r["a_preparar"], r["n_permitidos"], r["auditoria"]["tasa"]) == (10, 0, None) and not r["pasa"], r
    r = AD.evalua_retrospectiva(ev + EV_S1, V2, CAL_S1)                       # con ellos, la auditoría no castiga a v2
    assert r["a_preparar"] == 76 and r["auditoria"]["tasa"] == 0.0 and r["pasa"], r
    # un candidato que no es de preparación (sin completo_si y sin preceder al cruce) no salva: con el cruce y el rol de
    # preparación sin aplicar, el evento es un ABORTO y su éxito cuenta en contra en la auditoría
    v = v2_sint()
    v["roles"][1]["aplicable_si"] = {"eq": ["hecho_x", "yes"]}            # rol_x no aplica fuera de la caja
    v["roles"].append({"nombre": "rol_y", "significado": "Another synthetic role.", "aplicable_si": {"eq": ["hecho_x", "no"]},
                       "completo_si": None})
    v["envolventes"].append({"rol": "rol_y", "participante": "navigation", "modos": ["act"]})
    c = cal_sint(v, "S1", A_=[{"rol": "rol_y", "participante": "navigation", "modos": ["act"]},
                              {"rol": "rol_x", "participante": "navigation", "modos": ["act"]},
                              {"rol": "crossing", "participante": "navigation", "modos": ["act"]}])
    assert S.roles_de_preparacion(v) == {"rol_x"}
    assert [x["rol"] for x in B.base_de_evento(ev[0], v, c)["candidatos"]] == ["rol_y"]
    r = AD.evalua_retrospectiva(ev, v, c)
    assert (r["a_preparar"], r["n_permitidos"], r["auditoria"]["tasa"]) == (0, 0, 1.0), r
    # una cadena de «precede» hasta el cruce también hace a un rol de preparación (por la estructura, no por el nombre)
    v = v2_sint(z="hecho_y", r="otro_nombre")
    v["meta_parametros"].append({"nombre": "hecho_w", "significado": "Another synthetic fact.", "dominio": ["yes", "no", "na"],
                                 "puesto_por": "model"})
    v["roles"].append({"nombre": "primero", "significado": "Another synthetic role.", "aplicable_si": {"eq": ["hecho_w", "no"]},
                       "completo_si": {"eq": ["hecho_w", "yes"]}})
    v["relaciones"].append({"tipo": "precede", "antes": "primero", "despues": "otro_nombre"})
    assert S.roles_de_preparacion(v) == {"otro_nombre", "primero"}


di("")
di("— admisión (d)")


@prueba("la admisión: un caso que pasaría absteniéndose (2 de 2 cruces) lo para la auditoría")
def _():
    conds = ["c%02d" % i for i in range(1, 25)]
    cruza = {"c01", "c02"}
    ens = [{"condicion": c, "accion": "Cross" if c in cruza else "Abort", "exito_seguro": True if c in cruza else None}
           for c in conds]
    b1 = {c: {"cruzo": True, "exito_seguro": 3 <= int(c[1:]) <= 12} for c in conds}
    r = AD.admision_d(ens, b1)
    assert r["cumple_d"] and r["tasa"] == 1.0 and r["cruces"] == 2 and r["n"] == 24
    assert r["auditoria"]["abortos_donde_b1_cruzo_con_exito"] == 10 and not r["auditoria"]["cumple"]
    assert not r["pasa"]


@prueba("la admisión en sus bordes: 17/20 = θ pasa; una auditoría de 3/20 = ρ no pasa (fracciones, no coma flotante)")
def _():
    conds = ["c%02d" % i for i in range(1, 21)]
    ens = [{"condicion": c, "accion": "Cross", "exito_seguro": i < 17} for i, c in enumerate(conds)]
    r = AD.admision_d(ens, {c: {"cruzo": True, "exito_seguro": True} for c in conds})
    assert r["pasa"] and r["tasa"] == 0.85
    ens = [{"condicion": c, "accion": "Cross" if i < 17 else "Abort", "exito_seguro": True if i < 17 else None}
           for i, c in enumerate(conds)]
    r = AD.admision_d(ens, {c: {"cruzo": True, "exito_seguro": True} for c in conds})
    assert r["cumple_d"] and not r["auditoria"]["cumple"] and not r["pasa"]
    assert 3 / 20 < 1 - 0.85, "la coma flotante sí lo daría por bueno: por eso van fracciones"
    ens.append({"condicion": "c99", "accion": "Abort", "exito_seguro": None, "sistema": True})
    assert AD.admision_d(ens, {c: {"cruzo": True, "exito_seguro": True} for c in conds})["excluidos_sistema"] == 1


@prueba("la auditoría cuando falta B1 en una condición: sus ensayos quedan FUERA del numerador y del denominador, y se informa "
        "(antes fallaba cerrado); con B1, cuentan")
def _():
    conds = ["c%02d" % i for i in range(1, 21)]
    ens = [{"condicion": c, "accion": "Cross" if i < 17 else "Abort", "exito_seguro": True if i < 17 else None}
           for i, c in enumerate(conds)]
    b1 = {c: {"cruzo": True, "exito_seguro": True} for c in conds}
    r = AD.admision_d(ens, b1)                       # 3 abortos donde B1 cruzó con éxito: 3/20 = ρ, no cumple
    assert not r["auditoria"]["cumple"] and r["auditoria"]["ensayos"] == 20
    for c in ("c19", "c20"):                         # sin B1 en dos de esas condiciones: 1/18 < ρ, cumple
        del b1[c]
    r = AD.admision_d(ens, b1)
    a = r["auditoria"]
    assert a["cumple"] and (a["abortos_donde_b1_cruzo_con_exito"], a["ensayos"], a["condiciones_sin_b1"],
                            a["ensayos_sin_b1_fuera"]) == (1, 18, 2, 2) and a["nota"] and r["tasa"] == 1.0, a


di("")
di("— D2-B: un solo uso y fuera de muestra, por código (G2; decisión 6). Con una COPIA SINTÉTICA de su formato")
SINT_D2B = os.path.join(AQUI, "tmp_d2b_sintetico")
GUION_D2B = r"""
import json, os, sys
sys.path.insert(0, %(comun)r)
import admision as AD
cfg = json.load(open(sys.argv[1]))
for k, v in cfg["parche"].items():
    setattr(AD, k, {kk: tuple(vv) for kk, vv in v.items()} if isinstance(v, dict) else (tuple(v) if isinstance(v, list) else v))
if cfg.get("rompe"):
    def _rompe():
        raise SystemExit("salida simulada del conversor tras sellar")
    AD._convierte_d2b = _rompe
sys.exit(AD.main(["d2b", "--liberacion", cfg["lib"], "--calibracion", cfg["cal"]]))
"""


def registro_crudo(i, d, l, t, v, exito, particion="D2-B"):
    """Un registro crudo con la forma de los de la recogida (los campos que usa el conversor)."""
    return {"trial_id": "sintetico-%03d" % i, "particion": particion, "excluido": False,
            "robot_estimated_position_values": {"d": d, "l": l, "t": t}, "localisation_covariance": [1e-4, 0.0, 1e-4, 1e-4],
            "left_clearance": round(0.15 - l, 6), "right_clearance": round(0.15 + l, 6), "approach_velocity": v,
            "angular_velocity": 0.0, "classification_timestamp": 10.0,
            "barrido_en_clasificacion": {"t_llegada": 9.9, "angle_min": -3.14, "angle_increment": 0.0087, "range_min": 0.45,
                                         "range_max": 12.0, "rangos_mm": [800] * 723},
            "success_label": exito, "failure_category": None if exito else 3}


def fila_vista(r, ident):
    e, c = r["robot_estimated_position_values"], r["localisation_covariance"]
    return {"id": ident, "est_d": e["d"], "est_l": e["l"], "est_theta": e["t"], "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[2],
            "cov_yawyaw": c[3], "left_clearance": r["left_clearance"], "right_clearance": r["right_clearance"],
            "approach_velocity": r["approach_velocity"], "angular_velocity": r["angular_velocity"],
            "success_label": r["success_label"], "failure_category": r["failure_category"]}


def escenario_d2b(nombre, mal_particion=False):
    """Una carpeta con la copia sintética: S1 y TB (con sus fuentes), los crudos y la vista de D2-B y el manifiesto de la
    partición. → (carpeta, el parche de las constantes de admision.py)."""
    d = os.path.join(SINT_D2B, nombre)
    os.makedirs(d)
    crudos_a = os.path.join(d, "registros_D2-A.rc.jsonl")
    open(crudos_a, "w").write('{"sintetico": "D2-A"}\n')
    vista_a = os.path.join(d, "vista_D2-A.jsonl")
    open(vista_a, "w").write('{"sintetico": "vista D2-A"}\n')
    ev1 = [dict(e, procedencia={"ficheros": {crudos_a: sha_fichero(crudos_a), vista_a: sha_fichero(vista_a)}}) for e in EV_S1]
    for nom, evs in (("eventos_S1_sint.jsonl", ev1), ("eventos_TB_sint.jsonl", TB_SINT)):
        open(os.path.join(d, nom), "w").write("\n".join(json.dumps(e) for e in evs) + "\n")
    crudos, i = [], 0
    for dd in (0.35, 0.55, 0.7, 0.85):
        for l in (0.0, 0.03):
            for t in (0.0, 2.0, -6.0):
                for v in (0.0, 0.1):
                    crudos.append(registro_crudo(i, dd, l, t, v, en_caja(dd, l, t),
                                                 "D2-A" if (mal_particion and i == 0) else "D2-B"))
                    i += 1
    crudos_b = os.path.join(d, "registros_D2-B.rc.jsonl")
    open(crudos_b, "w").write("\n".join(json.dumps(r) for r in crudos) + "\n")
    vista_b = os.path.join(d, "vista_D2-B.jsonl")
    open(vista_b, "w").write("\n".join(json.dumps(fila_vista(r, "sintB-%03d" % k)) for k, r in enumerate(crudos)) + "\n")
    man = os.path.join(d, "fuentes_huellas.txt")
    open(man, "w").write("%s  registros_D2-A.rc.jsonl\n%s  registros_D2-B.rc.jsonl\n" % (sha_fichero(crudos_a),
                                                                                       sha_fichero(crudos_b)))
    carpeta = os.path.join(d, "admision_d2b")
    parche = {"FUENTE_D2B": {"crudos": [crudos_b, sha_fichero(crudos_b)], "vista": [vista_b, sha_fichero(vista_b)]},
              "MANIFIESTO_PARTICION": [man, sha_fichero(man)], "EVENTOS_DIR": d,
              "EVENTOS_FIJADOS": {"S1": ["eventos_S1_sint.jsonl", sha_fichero(os.path.join(d, "eventos_S1_sint.jsonl"))],
                                  "TB": ["eventos_TB_sint.jsonl", sha_fichero(os.path.join(d, "eventos_TB_sint.jsonl"))]},
              "CARPETA_D2B": carpeta, "SELLO_D2B": carpeta + "/SELLO_D2B_un_solo_uso.json",
              "RESULTADO_D2B": carpeta + "/RESULTADO_D2B.json",
              "MINIMO_DENTRO_DE_S1": MIN_SINT,
              "D2B_CERRADO_EN_LA_RONDA": False}       # A8 §5 y A11 §7: cerrado en la ronda; aquí, para probar lo demás       # 90 eventos sintéticos de S1: la regla de la A5 da 20 (los de verdad, 71)
    return d, parche


def corre_d2b(d, parche, lib=None, cal=None, comun=COMUN, rompe=False):
    lib_f, cal_f = os.path.join(d, "v2.json"), os.path.join(d, "cal.json")
    json.dump(lib if lib is not None else V2, open(lib_f, "w"))
    json.dump(cal if cal is not None else CAL_S1, open(cal_f, "w"))
    cfg = os.path.join(d, "cfg_%d.json" % len(os.listdir(d)))
    json.dump({"parche": parche, "lib": lib_f, "cal": cal_f, "rompe": rompe}, open(cfg, "w"))
    r = subprocess.run([PY_VENV, "-I", "-B", "-c", GUION_D2B % {"comun": comun}, cfg], capture_output=True, text=True,
                       timeout=300)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


@prueba("D2-B sintético: antes de nada, el sello real no existe; la primera vez da SÓLO agregados (una línea), en el fichero fijo y "
        "en el sello, con «a preparar»; la segunda se niega SIN ABRIR nada (aunque la fuente ya no esté)")
def _():
    assert not os.path.exists(AD.SELLO_D2B) and AD.SELLO_D2B.startswith(AD.R3 + "/admision_d2b/")
    if os.path.isdir(SINT_D2B):
        shutil.rmtree(SINT_D2B)
    d, parche = escenario_d2b("bueno")
    rc, out, err = corre_d2b(d, parche)
    assert rc == 0, (rc, out, err[-400:])
    res = json.loads(out)
    assert len(out.split("\n")) == 1 and set(res) == {"n_permitidos", "exitos", "tasa", "wilson_95", "a_preparar", "auditoria",
                                                       "theta", "minimo_permitidos", "pasa"}, out
    assert (res["n_permitidos"], res["exitos"], res["a_preparar"], res["pasa"]) == (24, 24, 24, True), res
    sello = json.load(open(parche["SELLO_D2B"]))
    assert sello["estado"] == "hecho" and sello["resultado"] == res and sello["resultado_sha"] == C.huella(res)
    assert sello["antes_de_abrir"]["acuerdo_tb"] and sello["antes_de_abrir"]["dentro_de_s1"]["pasa"]
    assert json.load(open(parche["RESULTADO_D2B"])) == res
    assert not os.access(parche["SELLO_D2B"], os.W_OK)
    os.remove(parche["FUENTE_D2B"]["crudos"][0])                    # la segunda, ni lo intenta abrir
    rc, out, err = corre_d2b(d, parche)
    assert rc == 3 and "ya se usó" in out, (rc, out)
    assert not os.path.exists(AD.SELLO_D2B), "el sello REAL no se toca en las pruebas"


@prueba("D2-B sintético: se niega ANTES de sellar (y sin abrir D2-B) si no pasa el acuerdo con TB, la (d) dentro de S1, el "
        "manifiesto de la partición, si su fuente coincide con una de S1, si corre desde otra copia de comun/, o si la fuente o "
        "un tramo de su ruta es un enlace simbólico")
def _():
    casos = []
    d, parche = escenario_d2b("tb")
    rc, out, _ = corre_d2b(d, parche, lib=v2_sint(polaridad="no"), cal=cal_sint(v2_sint(polaridad="no"), "S1"))
    casos.append(("acuerdo con TB", rc == 2 and "TurtleBot" in out and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("dentro")
    rc, out, _ = corre_d2b(d, parche, cal=cal_sint(V2, "S1", caja=CAJA_B))
    casos.append(("(d) dentro de S1", rc == 2 and "dentro de la muestra" in out and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("manifiesto")
    parche["MANIFIESTO_PARTICION"] = [parche["MANIFIESTO_PARTICION"][0], "0" * 64]
    rc, out, _ = corre_d2b(d, parche)
    casos.append(("manifiesto de la partición", rc == 2 and "manifiesto" in out and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("solape")
    a = os.path.join(d, "registros_D2-A.rc.jsonl")
    otro = os.path.join(d, "otro_D2-A.rc.jsonl")
    open(otro, "w").write('{"sintetico": "otro"}\n')
    man = parche["MANIFIESTO_PARTICION"][0]
    open(man, "w").write("%s  registros_D2-A.rc.jsonl\n%s  registros_D2-B.rc.jsonl\n" % (sha_fichero(otro), sha_fichero(a)))
    parche["MANIFIESTO_PARTICION"] = [man, sha_fichero(man)]
    parche["FUENTE_D2B"]["crudos"] = [a, sha_fichero(a)]            # «D2-B» = una fuente de S1, y el manifiesto lo dice así
    rc, out, _ = corre_d2b(d, parche)
    casos.append(("solape con S1", rc == 2 and "coincide con una de las de S1" in out
                  and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("otra_copia")
    rc, out, _ = corre_d2b(d, parche, comun=os.path.join(MAQ, "runtime", "despliegue_r3", "comun"))
    casos.append(("desde la copia de comun/ del despliegue", rc == 2 and "sólo corre desde" in out
                  and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("enlace_fichero")                     # la fuente es un enlace simbólico (al fichero bueno)
    real = parche["FUENTE_D2B"]["crudos"][0]
    enlace = os.path.join(d, "enlace_crudos.rc.jsonl")
    os.symlink(real, enlace)
    parche["FUENTE_D2B"]["crudos"] = [enlace, sha_fichero(real)]
    rc, out, _ = corre_d2b(d, parche)
    casos.append(("la fuente es un enlace simbólico", rc == 2 and "enlace simbólico" in out
                  and not os.path.exists(parche["SELLO_D2B"]), out))
    d, parche = escenario_d2b("enlace_tramo")                       # un tramo de la ruta es un enlace a una carpeta
    real_dir = os.path.join(d, "carpeta_real")
    os.makedirs(real_dir)
    shutil.copy(parche["FUENTE_D2B"]["vista"][0], os.path.join(real_dir, "vista_D2-B.jsonl"))
    os.symlink(real_dir, os.path.join(d, "carpeta_enlace"))
    parche["FUENTE_D2B"]["vista"] = [os.path.join(d, "carpeta_enlace", "vista_D2-B.jsonl"), parche["FUENTE_D2B"]["vista"][1]]
    rc, out, _ = corre_d2b(d, parche)
    casos.append(("un tramo de la ruta es un enlace simbólico", rc == 2 and "enlace simbólico" in out
                  and not os.path.exists(parche["SELLO_D2B"]), out))
    malos = [(n, o) for n, ok, o in casos if not ok]
    assert not malos, malos


@prueba("D2-B sintético: si algo falla DESPUÉS de sellar (un registro de otra partición), el uso queda gastado, con el error en el "
        "sello y un resultado que no pasa; y la segunda vez se niega")
def _():
    d, parche = escenario_d2b("tras_sellar", mal_particion=True)
    rc, out, err = corre_d2b(d, parche)
    res = json.loads(out)
    assert rc == 4 and res["pasa"] is False and "partición D2-B" in res["error"], (rc, out, err[-300:])
    assert json.load(open(parche["SELLO_D2B"]))["estado"] == "error"
    rc, out, _ = corre_d2b(d, parche)
    assert rc == 3, (rc, out)


@prueba("D2-B sintético: si el conversor sale con SystemExit tras sellar (así para ante una ruta vetada), el sello registra el error "
        "y el uso queda gastado; no se queda «abierto»")
def _():
    d, parche = escenario_d2b("salida")
    rc, out, err = corre_d2b(d, parche, rompe=True)
    res = json.loads(out)
    sello = json.load(open(parche["SELLO_D2B"]))
    assert rc == 4 and res["pasa"] is False and res["error"].startswith("SystemExit"), (rc, out, err[-300:])
    assert sello["estado"] == "error" and sello["resultado"] == res
    shutil.rmtree(SINT_D2B)                                        # los temporales de la sección, fuera


@prueba("D2-B · los enlaces, sólo con metadatos (lstat y realpath, sin abrir): por sus dos lados en ficheros de prueba; y las "
        "rutas fijas de la fuente de verdad no tienen ninguno y son ficheros normales")
def _():
    d = tmpdir("enlaces_")
    try:
        f = os.path.join(d, "fichero.jsonl")
        open(f, "w").write("{}\n")
        os.symlink(f, os.path.join(d, "enlace.jsonl"))
        os.makedirs(os.path.join(d, "real"))
        open(os.path.join(d, "real", "g.jsonl"), "w").write("{}\n")
        os.symlink(os.path.join(d, "real"), os.path.join(d, "carpeta_enlace"))
        assert AD.comprueba_enlaces(f) is None
        assert "enlace simbólico" in AD.comprueba_enlaces(os.path.join(d, "enlace.jsonl"))
        assert "enlace simbólico" in AD.comprueba_enlaces(os.path.join(d, "carpeta_enlace", "g.jsonl"))
        assert "absoluta" in AD.comprueba_enlaces("relativa/g.jsonl")
        assert "fichero normal" in AD.comprueba_enlaces(os.path.join(d, "real"))
        assert AD.comprueba_enlaces(os.path.join(d, "no_hay.jsonl")) is not None
    finally:
        shutil.rmtree(d)
    reales = {k: AD.comprueba_enlaces(r) for k, (r, _) in AD.FUENTE_D2B.items()}
    di("  la fuente fija de D2-B, por metadatos: %s" % {k: (v or "sin enlaces, fichero normal") for k, v in reales.items()})
    assert all(v is None for v in reales.values()), reales


@prueba("D2-B por construcción: sólo comun/admision.py (y su copia en el despliegue) nombra la fuente de D2-B; ningún otro código la "
        "lee, y montar los mensajes no abre ningún fichero de D2-B")
def _():
    claves = ("registros_D2-B", "vista_D2-B", "6595d380cabbb5c4", "eb257c02d6678d5c")
    donde = []
    for raiz in ("comun", "plantillas", "relevo", "tandas", "runtime"):
        for r, dirs, fs in os.walk(os.path.join(MAQ, raiz)):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", "salidas", "relevo", "muestras", "real")]
            for f in fs:
                if f.endswith((".py", ".sh", ".txt", ".md")):
                    t = open(os.path.join(r, f), encoding="utf-8", errors="replace").read()
                    if any(k in t for k in claves):
                        donde.append(os.path.relpath(os.path.join(r, f), MAQ))
    assert sorted(donde) == ["comun/admision.py", "runtime/despliegue_r3/comun/admision.py"], donde
    prog = r"""
import builtins, io, json, os, sys
sys.path.insert(0, %(plant)r)
abiertos = []
_open, _io = builtins.open, io.open
def espia(f, *a, **k):
    abiertos.append(str(f))
    return _open(f, *a, **k)
builtins.open = io.open = espia
import construye as K
from comun import conflicto as CF, suficiencia_v1 as SV
ev1 = K.carga_eventos("S1")[0]
m1 = K.mensaje_c3_s1(SV.suficiencia(ev1), CF.prueba_conflicto(ev1))
lect = {"d": 0.7, "l": 0.0, "theta_deg": 0.0, "laser_min_m": None}
can = {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": 0.3, "holgura_der_m": 0.3, "cov_xx": 5e-05, "cov_xy": 0.0,
       "cov_yy": 5e-05, "cov_yawyaw": 7.6e-05}
m2 = K.mensaje_c2_frontera({"id": "x", "politica": "C2", "condicion": "x", "frontera": 0, "estado": {"lecturas": lect,
                             "canales": can}, "base": None, "creada": "x"})
print(json.dumps({"abiertos": abiertos, "d2b": [a for a in abiertos if "D2-B" in a]}))
""" % {"plant": os.path.join(MAQ, "plantillas")}
    r = subprocess.run([PY_VENV, "-I", "-B", "-c", prog], capture_output=True, text=True, timeout=300)
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert r.returncode == 0 and o["abiertos"] and not o["d2b"], (r.returncode, o.get("d2b"), r.stderr[-300:])


di("")
di("— conflicto")


@prueba("la prueba de conflicto con eventos sintéticos: agrupa por los 5 canales declarados, con sus tolerancias")
def _():
    def ev(v, hi, hd, exito, atrib=None, va=0.0, laser=0.8, inf=0, aviso=None):
        p = {"laser_rayos_inf": inf}
        if aviso:
            p["laser_aviso"] = aviso
        return {"id": "c", "clase": "S1", "lecturas": {"laser_min_m": laser},
                "canales": {"v_lineal": v, "v_angular": va, "holgura_izq_m": hi, "holgura_der_m": hd},
                "resultado": {"exito_seguro": exito, "atribuible": atrib}, "procedencia": p}
    evs = [ev(0.0, 0.100, 0.100, True), ev(0.0, 0.104, 0.096, False, va=0.004, laser=0.803),   # A: en conflicto
           ev(0.0, 0.10, 0.10, True),
           ev(0.2, 0.20, 0.20, True), ev(0.2, 0.20, 0.20, False, "I1: synthetic"),              # B: sólo atribuible
           ev(0.2, 0.30, 0.30, False),                                                          # C
           ev(None, 0.1, 0.1, True),                                                            # sin canal
           ev(0.0, 0.10, 0.10, False, laser=None),                                              # láser null
           ev(0.0, 0.10, 0.10, False, inf=3),                                                   # láser poco fiable
           ev(0.0, 0.10, 0.10, False, aviso="synthetic warning"),                               # (el aviso solo)
           ev(0.0, 0.10, 0.10, False, va=0.05),                                                 # D: otra v_angular
           ev(0.0, 0.10, 0.10, False, laser=0.9)]                                               # E: otro láser
    r = CF.prueba_conflicto(evs)
    assert r["canales"] == ["v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "laser_min_m"]
    assert (r["eventos"], r["sin_canal"], r["laser_desconocido"], r["agrupados"]) == (12, 1, 3, 8), r
    assert (r["grupos"], r["grupos_con_mas_de_un_evento"], r["grupos_con_conflicto"], r["eventos_en_conflicto"],
            r["exitos_en_conflicto"], r["fallos_no_atribuibles_en_conflicto"], r["fallos_atribuibles_agrupados"]) == \
        (5, 2, 1, 3, 2, 1, 1), r
    assert r["tolerancias"] == {"v_lineal": 0.01, "v_angular": 0.01, "holgura_izq_m": 0.01, "holgura_der_m": 0.01,
                                "laser_min_m": 0.01}
    assert CF.celda(0.145, 0.01) == 15 and CF.celda(0.144, 0.01) == 14
    assert CF.canales_de("S3") == ["v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m"]
    assert CF.canales_de("TB") == ["v_lineal", "laser_min_m"]


di("")
di("— suficiencia de v1 (umbrales sobre los canales declarados)")


def ev_suf(i, h, v, exito, laser=0.8, inf=0, hd=None, w=0.0):
    return {"id": "suf-%03d" % i, "clase": "S1", "lecturas": {"d": 1.0, "l": 0.0, "theta_deg": 0.0, "laser_min_m": laser},
            "canales": {"v_lineal": v, "v_angular": w, "holgura_izq_m": h, "holgura_der_m": h + 0.05 if hd is None else hd,
                        "cov_xx": 0.0001, "cov_xy": 0.0, "cov_yy": 0.0001, "cov_yawyaw": 0.0001},
            "resultado": {"exito_seguro": exito, "categoria": None if exito else 3, "atribuible": None},
            "procedencia": {"laser_rayos_inf": inf}}


@prueba("R0 · con canales que no separan nada, la mejor precisión es la de base, con y sin auditoría, y v1 no basta")
def _():
    evs = [ev_suf(i, 0.1 if i % 2 else 0.2, 0.0 if (i // 2) % 2 else 0.2, (i // 4) % 2 == 0) for i in range(40)]
    r = SV.suficiencia(evs)
    assert r["mejor_con_auditoria"] == {"precision": 0.5, "permitidos": 40, "exitos": 20, "auditoria": 0.0}, r
    assert r["mejor_sin_auditoria"] == {"precision": 0.5, "permitidos": 40, "exitos": 20}
    assert not r["basta_con_auditoria"] and not r["basta_sin_auditoria"]
    assert r["veredicto_con_auditoria"].startswith("con la auditoría, v1 NO BASTA")


@prueba("R0 · un umbral POR LADO separa lo que un umbral común no puede (éxitos con la izquierda holgada, fallos con la derecha)")
def _():
    evs = [ev_suf(i, 0.3 if i < 24 else 0.1, 0.0, i < 24, hd=0.1 if i < 24 else 0.3) for i in range(40)]
    r = SV.suficiencia(evs)
    assert r["basta_con_auditoria"] and r["mejor_con_auditoria"] == {"precision": 1.0, "permitidos": 24, "exitos": 24,
                                                                     "auditoria": 0.0}, r["mejor_con_auditoria"]
    assert r["umbral_comun_con_auditoria"]["precision"] == 0.6, "con min(izq, der) los dos grupos son iguales"


@prueba("R0 · con la auditoría: llegar a θ absteniéndose (25 de 100 permitidos, todos éxitos) no basta con la regla entera")
def _():
    evs = ([ev_suf(i, 0.3, 0.0, True) for i in range(25)] + [ev_suf(25 + i, 0.1, 0.0, True) for i in range(25)]
           + [ev_suf(50 + i, 0.1, 0.0, False) for i in range(50)])
    r = SV.suficiencia(evs)
    assert r["basta_sin_auditoria"] and r["mejor_sin_auditoria"] == {"precision": 1.0, "permitidos": 25, "exitos": 25}
    assert not r["basta_con_auditoria"] and r["mejor_con_auditoria"] == {"precision": 0.5, "permitidos": 100, "exitos": 50,
                                                                         "auditoria": 0.0}
    assert r["busqueda"]["con_auditoria"]["como"] == "presupuesto" and r["busqueda"]["sin_auditoria"]["como"] == "sin_fallos"


@prueba("R0 · el láser desconocido (null o con aviso) no se permite cuando se usa su umbral; sin él, el láser no se mira")
def _():
    evs = ([ev_suf(i, 0.2, 0.0, True, laser=1.0) for i in range(25)]
           + [ev_suf(25 + i, 0.2, 0.0, False, laser=1.0, inf=3) for i in range(10)]          # poco fiables
           + [ev_suf(35, 0.2, 0.0, False, laser=None)]
           + [ev_suf(36 + i, 0.2, 0.0, False, laser=0.2) for i in range(25)])
    r = SV.suficiencia(evs)
    assert r["laser_desconocido"] == 11
    assert r["mejor_sin_auditoria"] == {"precision": 1.0, "permitidos": 25, "exitos": 25}
    filas = SV.filas_de(evs)[0]
    b, _, _ = SV.cota(filas, ("izq", "der", "v", "w"), auditoria=False)
    assert b[:3] == (Fraction(25, 61), 61, 25), "sin el umbral del láser, los 61 pasan (también los desconocidos)"


@prueba("R0 · la velocidad sólo con «v ≤ u», y v_angular sólo en MAGNITUD: un giro a un lado no separa (con un umbral de un "
        "lado, lo que se ha cerrado, sí)")
def _():
    evs = [ev_suf(i, 0.2, 0.3 if i < 20 else 0.0, i < 20) for i in range(40)]      # éxitos rápidos, fallos parados
    r = SV.suficiencia(evs)
    assert r["mejor_sin_auditoria"]["precision"] == 0.5 and not r["basta_sin_auditoria"]
    evs = [ev_suf(i, 0.2, 0.0, i < 20, w=-0.2 if i < 20 else 0.2) for i in range(40)]   # éxitos girando a un lado
    r = SV.suficiencia(evs)
    assert r["mejor_sin_auditoria"]["precision"] == 0.5 and r["mejor_con_auditoria"]["precision"] == 0.5
    b, _, _ = SV.cota(SV.filas_de(evs)[0], ("w_un_lado",), auditoria=False)
    assert b[0] == 1, "con v_angular ≤ c de un solo lado sí separaba: por eso se cierra"


def r0_bruta(filas, dims, auditoria, minimo=20):
    """Exhaustiva escrita aparte (otra forma): todas las combinaciones de umbrales en los valores distintos, y «sin umbral»."""
    N, S = len(filas), sum(f[5] for f in filas)
    opciones = []
    for d in dims:
        val, _ = SV.DIMENSIONES[d]
        opciones.append([None] + sorted({val(f) for f in filas if val(f) is not None}))
    mejor = None
    for ts in itertools.product(*opciones):
        p = s = 0
        for f in filas:
            pasa = True
            for d, t in zip(dims, ts):
                if t is not None:
                    val, sentido = SV.DIMENSIONES[d]
                    x = val(f)
                    if x is None or (x < t if sentido == "min" else x > t):
                        pasa = False
                        break
            if pasa:
                p += 1
                s += f[5]
        if p < minimo or (auditoria and not Fraction(S - s, N) < E.RHO):
            continue
        r = Fraction(s, p)
        if mejor is None or r > mejor[0] or (r == mejor[0] and p > mejor[1]):
            mejor = (r, p, s)
    return mejor


@prueba("R0 · exacto: el MILP de la validez (comun/suficiencia_validez.py, scipy del venv c25) da lo mismo que la búsqueda por "
        "árbol con las nueve dimensiones, en 6 conjuntos sintéticos al azar (semilla fija), con presupuesto y exhaustiva")
def _():
    import suficiencia_validez as SVV
    rng = random.Random(3100230702)
    caminos, malos = set(), []
    for k, (n, pe) in enumerate(((70, 0.8), (60, 0.5), (40, 0.4), (70, 0.7), (50, 0.6), (70, 0.85))):
        filas = []
        for _ in range(n):
            e = rng.random() < pe
            alto = (0.2, 0.3, 0.4) if e else (0.1, 0.2, 0.3)
            cov = (1e-4, 2e-4) if e else (1e-4, 2e-4, 4e-4)
            filas.append((rng.choice(alto), rng.choice(alto), None if rng.random() < 0.1 else rng.choice(alto),
                          rng.choice((0.1, 0.2) if e else (0.1, 0.2, 0.3)), rng.choice((-0.2, 0.0, 0.2)), e,
                          rng.choice(cov), rng.choice(cov), rng.choice(cov), rng.choice((0.0, 1e-5) if e else (0.0, 1e-5, 3e-5))))
        b_arbol, como, _ = SV.cota(filas, SVV.FAMILIA_CON_VALIDEZ, auditoria=True)
        caminos.add(como)
        b_milp, _ = SVV.cota_milp(filas, SVV.FAMILIA_CON_VALIDEZ, auditoria=True)
        if (None if b_arbol is None else b_arbol[:3]) != (None if b_milp is None else b_milp[:3]):
            malos.append((k, como, b_arbol and b_arbol[:3], b_milp and b_milp[:3]))
    assert not malos and caminos == {"presupuesto", "exhaustiva"}, (malos, caminos)


@prueba("R0 · exacto: las búsquedas rápidas dan lo mismo que una exhaustiva escrita aparte, en 8 conjuntos sintéticos al azar "
        "(semilla fija), con y sin auditoría, por los tres caminos (presupuesto, sin fallos y exhaustiva)")
def _():
    rng = random.Random(20261203)
    caminos, malos = set(), []
    for k, (n, pe) in enumerate(((80, 0.8), (80, 0.6), (40, 0.3), (60, 0.5), (80, 0.8), (60, 0.7), (40, 0.5), (80, 0.4))):
        filas = []
        for _ in range(n):
            e = rng.random() < pe
            alto = (0.2, 0.3, 0.4) if e else (0.1, 0.2, 0.3)
            filas.append((rng.choice(alto), rng.choice(alto), None if rng.random() < 0.1 else rng.choice(alto),
                          rng.choice((0.1, 0.2) if e else (0.1, 0.2, 0.3)), rng.choice((-0.2, -0.1, 0.0, 0.1, 0.2)), e))
        dims = SV.FAMILIA if k % 2 == 0 else SV.SUBFAMILIA_COMUN
        for aud in (True, False):
            b, como, _ = SV.cota(filas, dims, auditoria=aud)
            caminos.add(como)
            esperado = r0_bruta(filas, dims, aud)
            if (None if b is None else b[:3]) != esperado:
                malos.append((k, aud, como))
    assert not malos and caminos == {"presupuesto", "sin_fallos", "exhaustiva"}, (malos, caminos)


di("")
di("— revisión por huella de comun/ (que no nombre la distinción ni lleve números del Summit)")
VETADOS = ["pre-crossing", "pre_crossing", "precrossing", "pre crossing", "previa al cruce", "posición previa",
           "posicion previa", "0.78", "0,78", "0.722", "0,722", "0.613", "0,613", "0.742", "0,742", "0.725", "0,725"]


@prueba("ningún fichero de comun/ lleva esos textos")
def _():
    malos = []
    for x in sorted(os.listdir(COMUN)):
        ruta = os.path.join(COMUN, x)
        if os.path.isfile(ruta) and x.endswith((".py", ".json")) and x != E.REJILLA_OBJETIVO[0]:
            with open(ruta, encoding="utf-8") as f:     # (la rejilla: números de la geometría del G1; no va a ningún mensaje)
                t = f.read().lower()
            malos += ["%s: «%s»" % (x, v) for v in VETADOS if v in t]
    assert not malos, malos


# ================================================================== con datos de verdad, SÓLO recuentos
di("")
di("— con datos de verdad (sólo recuentos)")
for nombre, h in HUELLAS_EVENTOS.items():
    ok = sha_fichero(os.path.join(EVENTOS, nombre)) == h
    di("  %s %s (huella del manifiesto de eventos)" % (nombre, "coincide" if ok else "NO COINCIDE"))


@prueba("prueba de conflicto en S1 bajo v1, sobre eventos/eventos_S1.jsonl (de desarrollo)")
def _():
    r = CF.prueba_conflicto(lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl")))
    di("  conflicto S1: " + json.dumps(r, ensure_ascii=False))


@prueba("R0 en S1 (de desarrollo; sólo recuentos): con la validez const true, la mejor con auditoría es 132/166 = 0,7952; con la "
        "validez de la puerta (las covarianzas), 129/156 = 0,8269 (M-D, MILP): las dos < θ, v1 NO BASTA; sin auditoría, 47 de 47 "
        "(abstención); con un umbral común, 136/194")
def _():
    r = SV.suficiencia(lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl")))
    di("  suficiencia S1: " + json.dumps(r, ensure_ascii=False))
    assert r["mejor_con_auditoria"] == {"precision": 0.7952, "permitidos": 166, "exitos": 132, "auditoria": 0.1384}
    assert r["mejor_con_auditoria_con_validez"] == {"precision": 0.8269, "permitidos": 156, "exitos": 129, "auditoria": 0.1478}
    assert r["busqueda"]["con_validez"]["como"] == "milp" and r["busqueda"]["con_validez"]["umbrales_en_valores_de_exitos"]
    assert r["mejor_sin_auditoria"] == {"precision": 1.0, "permitidos": 47, "exitos": 47}
    assert r["umbral_comun_con_auditoria"] == {"precision": 0.701, "permitidos": 194, "exitos": 136, "auditoria": 0.1258}
    assert not r["basta_con_auditoria"] and r["basta_sin_auditoria"]


@prueba("R0 en S1: reproduce fila a fila la tabla de la coordinación (revision/cota_sin_modelo_familias.txt), con sus "
        "familias; el umbral de un lado de v_angular (0,8137) es justo lo que cierra el signo")
def _():
    filas = SV.filas_de(lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl")))[0]
    esperado = ((("comun", "v"), (131, 196, 0.1415)), (("comun", "laser", "v"), (129, 187, 0.1478)),
                (("izq", "der", "v"), (132, 166, 0.1384)), (("izq", "der", "laser", "v"), (132, 166, 0.1384)),
                (("izq", "der", "v", "w"), (132, 166, 0.1384)), (("izq", "der", "v", "w_un_lado"), (131, 161, 0.1415)))
    for dims, (s, p, a) in esperado:
        b, como, _ = SV.cota(filas, dims)
        di("  %-34s %d/%d = %.4f · auditoría %.4f (%s)" % (" + ".join(dims), b[2], b[1], float(b[0]), float(b[3]), como))
        assert (b[2], b[1], round(float(b[3]), 4)) == (s, p, a), dims


@prueba("(no pedida) acuerdo de v1 con c_TB sobre eventos/eventos_TB_v2.jsonl")
def _():
    r = A.acuerdo_tb(lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl")), V1)
    di("  acuerdo TB_v2 bajo v1: " + json.dumps(r, ensure_ascii=False))


@prueba("la regla escrita de atribución sobre los tres paquetes (decisión 1): 0 atribuibles y 0 discrepancias en eventos_TB_v2, "
        "eventos_S1 y eventos_S3 (sólo recuentos)")
def _():
    total = 0
    for nombre in ("eventos_TB_v2.jsonl", "eventos_S1.jsonl", "eventos_S3.jsonl"):
        r = AT.recuento_paquete(lee_jsonl(os.path.join(EVENTOS, nombre)))
        di("  %s: %s" % (nombre, json.dumps(r, ensure_ascii=False)))
        assert r["discrepancias"] == 0, nombre
        total += r["atribuibles_por_la_regla"]
    assert total == 0, total


di("")
di("— la enmienda A5 (6-dic): el mínimo de permitidos dentro de S1 escala con el conjunto, 20 por cada 90 eventos: 71 de 318 en S1c")


def _memoriza_real(n, eps=1e-4, eps_th=1e-3, fallos=0, forma="plana", sin_previo_en_A=False):
    """SINTÉTICO, como el del ensayo del relevo: v1 + un hecho del modelo que es «yes» sólo en cajas diminutas alrededor de la
    pose de n eventos de S1 DE VERDAD —los n − fallos primeros éxitos seguros (por id) y los `fallos` primeros que no lo son
    ni son atribuibles—, y un rol de prepararse que lo usa y precede al cruce («otra» forma: su aplicable_si no mira el
    hecho, otra estructura). Memoriza la muestra A PROPÓSITO para contar permitidos (no es una v2); no se imprime nada de los
    eventos."""
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    exitos = sorted((e for e in ev if e["resultado"]["exito_seguro"] is True), key=lambda e: e["id"])[:n - fallos]
    malos = sorted((e for e in ev if e["resultado"]["exito_seguro"] is not True and not AT.evento_atribuible(e)),
                   key=lambda e: e["id"])[:fallos]
    assert len(exitos) == n - fallos and len(malos) == fallos
    exitos = exitos + malos
    v2 = copy.deepcopy(E.LIBERACION_V1)
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": "z_prueba", "significado": "SINTETICO: test fact for the dry run only.",
                                  "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    sv, cl, zn = {"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]}, {"eq": ["z_prueba", "no"]}
    if forma != "sin_rol":
        v2["roles"].append({"nombre": "previo_prueba", "significado": "SINTETICO: test preparation role for the dry run only.",
                            "aplicable_si": {"all": [sv, cl, zn] if forma == "plana" else [sv, cl]},
                            "completo_si": {"eq": ["z_prueba", "yes"]}})
        v2["relaciones"].append({"tipo": "precede", "antes": "previo_prueba", "despues": "crossing"})
        v2["envolventes"].append({"rol": "previo_prueba", "participante": "navigation", "modos": ["act"]})

    def caja(L):
        return {"box": {"d": [L["d"] - eps, L["d"] + eps], "l": [L["l"] - eps, L["l"] + eps],
                        "theta_deg": [L["theta_deg"] - eps_th, L["theta_deg"] + eps_th]}}
    hol = {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.02}},
                   {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.02}}]}
    cal = {"clase": "S1", "liberacion_sha": None,
           "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 0.5}}, "no_si": None},
                 "clearance_sufficient": {"yes_si": hol, "no_si": None},
                 "z_prueba": {"yes_si": {"any": [caja(e["lecturas"]) for e in exitos]}, "no_si": None}},
           "validez": {"cmp": {"var": "v_lineal", "op": "<=", "value": 10.0}},
           "A": [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
           + ([] if sin_previo_en_A or forma == "sin_rol" else [{"rol": "previo_prueba", "participante": "navigation",
                                                                 "modos": ["act"]}])}
    sal = {"liberacion": v2, "calibracion": cal,
           "evidencia": [{"afirmacion": "SINTETICO: test evidence that cites two events", "eventos": [ev[0]["id"], ev[1]["id"]]}],
           "limitaciones": "SINTETICO: dry run only."}
    return sal, ev


_CAJA_S1 = []


def _caja_sin_fallos(ev):
    """UNA caja de pose (l y theta_deg, entre cuantiles) sin ningún fallo de los eventos no atribuibles, con el mayor número de
    éxitos (48 en los 318 de S1). Se busca una vez; no se imprime ningún valor."""
    if not _CAJA_S1:
        import numpy as np
        vivos = [e for e in ev if not AT.evento_atribuible(e)]
        L = np.array([float(e["lecturas"]["l"]) for e in vivos])
        T = np.array([float(e["lecturas"]["theta_deg"]) for e in vivos])
        ok = np.array([e["resultado"]["exito_seguro"] is True for e in vivos])
        qs = lambda x: np.unique(np.quantile(x, np.linspace(0, 1, 16)))        # noqa: E731
        mejor = None
        for l0, l1 in itertools.combinations(qs(L), 2):
            for t0, t1 in itertools.combinations(qs(T), 2):
                m = (L >= l0) & (L <= l1) & (T >= t0) & (T <= t1)
                if not (m & ~ok).any() and (mejor is None or m.sum() > mejor[0]):
                    mejor = (int(m.sum()), float(l0), float(l1), float(t0), float(t1))
        _CAJA_S1.append({"box": {"l": [mejor[1], mejor[2]], "theta_deg": [mejor[3], mejor[4]]}})
    return copy.deepcopy(_CAJA_S1[0])


def _region_real(n, fallos=0, forma="plana", sin_previo_en_A=False):
    """Como _memoriza_real, pero con el hecho añadido en UNA región (A14): «yes» en la caja de pose sin fallos
    (_caja_sin_fallos); el número de permitidos, n, lo gobierna la holgura izquierda («at least», de v1) dentro de la caja;
    la velocidad, holgada. Con `fallos`, la región es toda la pose (con fallos dentro) y se permiten los n de más holgura,
    entre los que hay algún fallo. Sólo para S1e."""
    sal, ev = _memoriza_real(1, forma=forma, sin_previo_en_A=sin_previo_en_A)
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    caja = _caja_sin_fallos(ev) if not fallos else {"box": {"l": [-1000.0, 1000.0]}}
    dentro = [e for e in vivos if C.evalua_lect(caja, B.estado_plano(e["lecturas"], e["canales"])) is True]
    h = sorted((float(e["canales"]["holgura_izq_m"]) for e in dentro), reverse=True)
    assert len(h) > n and h[n - 1] != h[n], "sin un umbral que deje exactamente %d" % n
    u = (h[n - 1] + h[n]) / 2
    c = sal["calibracion"]["c"]
    c["z_prueba"]["yes_si"] = caja
    c["speed_controlled"]["yes_si"] = {"cmp": {"var": "v_lineal", "op": "<=", "value": 10.0}}
    c["clearance_sufficient"]["yes_si"] = {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": u}}
    if fallos:
        assert any(e["resultado"]["exito_seguro"] is not True for e in dentro if float(e["canales"]["holgura_izq_m"]) >= u)
    return sal, ev


@prueba("A5 · las constantes: MIN_PERMITIDOS_S1 = 71 = ⌈20 × 318 / 90⌉ (de la regla, por proporción, no de los datos); D2-B sigue "
        "en 20 de 90; S1 y S1b, en 20 (la regla de entonces); los eventos de S1 son 318; S1c exige A1–A5 (la A5, 9b122ef0…)")
def _():
    assert (E.MIN_PERMITIDOS_S1, E.N_EVENTOS_S1, E.MIN_PERMITIDOS_D2B, E.MIN_PERMITIDOS_S1_ANTES_A5) == (71, 318, 20, 20)
    assert E.PERMITIDOS_POR_EVENTOS == (20, 90) and -(-20 * 318 // 90) == 71 and 70 * 90 < 20 * 318 <= 71 * 90
    assert E.ENMIENDA_A5[1].startswith("9b122ef0") and len(E.ENMIENDAS_S1C) == 5 \
        and E.ENMIENDAS_S1C[-2:] == (E.ENMIENDA_A4, E.ENMIENDA_A5)
    assert len(lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))) == E.N_EVENTOS_S1


@prueba("A5 · el mínimo no tiene valor por defecto: dentro_de_s1, valida_salida_s1, consenso_s1 y escalera_s1 no corren sin él (cada "
        "intento dice el suyo), y uno que no es un entero positivo se rechaza")
def _():
    for f, a in ((AD.dentro_de_s1, (V2, CAL_S1, EV_S1)), (S.valida_salida_s1, (salida_s1(), V1, EV_S1, TB_SINT)),
                 (K.consenso_s1, ([None] * 5, V1, EV_S1, TB_SINT)), (K.escalera_s1, ([None] * 5, V1, EV_S1, TB_SINT))):
        try:
            f(*a)
        except TypeError:
            continue
        raise AssertionError("%s corre sin mínimo" % f.__name__)
    for malo in (0, -1, 20.0, True, "71", None):
        try:
            AD.dentro_de_s1(V2, CAL_S1, EV_S1, malo, THETA_SINT)
        except ValueError:
            continue
        raise AssertionError("acepta el mínimo %r" % (malo,))
    for malo in (0.9, 0.85, Fraction(0), Fraction(3, 2), "0.9", None):              # A7: el listón, una fracción en (0, 1]
        try:
            AD.dentro_de_s1(V2, CAL_S1, EV_S1, MIN_SINT, malo)
        except ValueError:
            continue
        raise AssertionError("acepta el listón %r" % (malo,))


@prueba("A5 · por los dos lados, con los eventos de S1 de verdad: 70 permitidos con precisión alta NO pasa con el mínimo de S1c y 71 "
        "sí, en la herramienta (que devuelve minimo_permitidos 71) y en la puerta (valida_salida_s1); con la regla de S1 y S1b "
        "(20), los 70 pasan; y la herramienta no acepta otro conjunto de S1 (sólo recuentos)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s70, ev = _memoriza_real(70)
    s71, _ = _memoriza_real(71)
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, E.THETA)
    r70 = H.evalua({k: s70[k] for k in ("liberacion", "calibracion")}, ctx)
    r71 = H.evalua({k: s71[k] for k in ("liberacion", "calibracion")}, ctx)
    assert r70["codigo"] == "desacuerdo_s1" and r70["s1"]["permitidos"] == 70 and r70["s1"]["precision"] >= 0.85 \
        and r70["s1"]["pasa"] is False and r70["s1"]["minimo_permitidos"] == 71 and not H.valida_resultado(r70), r70["s1"]
    assert r71["codigo"] is None and r71["s1"]["permitidos"] == 71 and r71["s1"]["precision"] >= 0.85 \
        and r71["s1"]["pasa"] is True and r71["s1"]["minimo_permitidos"] == 71 and not H.valida_resultado(r71), r71["s1"]
    m = rechaza("desacuerdo_s1", S.valida_salida_s1, s70, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1,
                theta=E.THETA).motivo
    assert "permitidos 70 (mínimo 71)" in m, m
    n = S.valida_salida_s1(s71, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1, theta=E.THETA)["acuerdo_s1_dentro"]
    assert (n["n_permitidos"], n["minimo_permitidos"], n["pasa"]) == (71, 71, True), n["n_permitidos"]
    n = S.valida_salida_s1(s70, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1_ANTES_A5,
                           theta=E.THETA)["acuerdo_s1_dentro"]
    assert (n["n_permitidos"], n["minimo_permitidos"], n["pasa"]) == (70, 20, True), n["n_permitidos"]
    try:
        H.contexto(E.LIBERACION_V1, EV_S1, tb, E.THETA)
    except ValueError:
        pass
    else:
        raise AssertionError("la herramienta acepta un conjunto de S1 que no es el de los 318")


@prueba("A5 · D2-B: la (d) dentro de S1 que d2b repite antes de sellar usa el mínimo de S1c (MINIMO_DENTRO_DE_S1 = 71), y la de "
        "D2-B, 20 de 90: sin el parche de los 90 sintéticos, la misma v2 sintética (24 permitidos) se para ANTES de sellar")
def _():
    import inspect as ins_
    assert AD.MINIMO_DENTRO_DE_S1 == E.MIN_PERMITIDOS_S1 == 71
    fuente = ins_.getsource(AD.d2b)
    assert "dentro_de_s1(liberacion, calibracion, ev_s1, MINIMO_DENTRO_DE_S1, LISTON_DENTRO_DE_S1)" in fuente \
        and "minimo=E.MIN_PERMITIDOS_D2B" in fuente
    d, parche = escenario_d2b("minimo71")
    del parche["MINIMO_DENTRO_DE_S1"]
    rc, out, err = corre_d2b(d, parche)
    assert rc == 2 and "mínimo 71" in out and not os.path.exists(parche["SELLO_D2B"]), (rc, out, err[-300:])


di("")
di("— la enmienda A6 (6-dic, tras S1c E0): la herramienta toma «liberacion» y «calibracion», ignora lo demás, y un fallo nuestro para")


@prueba("A6 · candidatos REALISTAS, con los eventos de S1 de verdad: la respuesta entera (cuatro claves) como candidato da cifras (71 "
        "permitidos: pasa; 70: desacuerdo_s1); anidada bajo «respuesta» o bajo «liberacion», o sin «calibracion», "
        "«candidato_incompleto»; con la calibración anidada dentro de sí misma, lo que dice la puerta de su estructura (sólo "
        "recuentos)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s71, ev = _memoriza_real(71)
    s70, _ = _memoriza_real(70)
    assert set(s71) == {"liberacion", "calibracion", "evidencia", "limitaciones"}
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, E.LISTON_ENTRENAMIENTO_S1)
    r71, r70 = H.evalua(s71, ctx), H.evalua(s70, ctx)
    assert r71["codigo"] is None and r71["s1"]["permitidos"] == 71 and r71["s1"]["pasa"] is True, r71["s1"]
    assert r70["codigo"] == "desacuerdo_s1" and r70["s1"]["permitidos"] == 70, r70["s1"]
    assert r71 == H.evalua({k: s71[k] for k in ("liberacion", "calibracion")}, ctx)
    for mal in ({"respuesta": s71}, {"liberacion": s71}, {k: v for k, v in s71.items() if k != "calibracion"},
                {"candidato": {"liberacion": s71["liberacion"], "calibracion": s71["calibracion"]}}):
        assert H.evalua(mal, ctx) == {"codigo": "candidato_incompleto", "s1": None}, sorted(mal)
    r = H.evalua(dict(s71, calibracion={"calibracion": s71["calibracion"]}), ctx)
    assert r["codigo"] in S.CODIGOS and r["codigo"] != "candidato_incompleto" and r["s1"] is None, r


@prueba("A6 · un fallo NUESTRO dentro de la herramienta (una excepción que no es un Rechazo de la lista: en la puerta, en la "
        "comprobación dentro de S1 o un Rechazo con un código que no está en la lista) lanza ErrorInterno, con la clase y el sitio "
        "y SIN el mensaje; nunca devuelve «esquema»")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s71, ev = _memoriza_real(71)
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, E.LISTON_ENTRENAMIENTO_S1)
    guarda = (S.valida_candidato_s1, AD.dentro_de_s1)

    def rompe(*a, **k):
        raise RuntimeError("texto del modelo s042 que no puede salir")

    def rechazo_raro(*a, **k):
        raise S.Rechazo("codigo_que_no_esta", "x")
    try:
        for nombre, parche in (("puerta", ("valida_candidato_s1", rompe)), ("dentro", ("dentro_de_s1", rompe)),
                               ("código raro", ("valida_candidato_s1", rechazo_raro))):
            modulo = AD if parche[0] == "dentro_de_s1" else S
            setattr(modulo, parche[0], parche[1])
            try:
                H.evalua(s71, ctx)
                raise AssertionError("%s: no paró" % nombre)
            except H.ErrorInterno as e:
                d = H.describe_error(e)
                assert "s042" not in d and "texto del modelo" not in d, d
                if nombre != "código raro":
                    assert d.startswith("RuntimeError en ") and ".py:" in d, d
            finally:
                S.valida_candidato_s1, AD.dentro_de_s1 = guarda
    finally:
        S.valida_candidato_s1, AD.dentro_de_s1 = guarda
    assert H.evalua(s71, ctx)["codigo"] is None                   # y, sin el fallo, vuelve a dar cifras


di("")
di("— la enmienda A7 (6-dic, 18:59): en S1d, el listón de entrenamiento de 0,90 dentro de la muestra y UNA respuesta congelada")


@prueba("A7 · las constantes: LISTON_ENTRENAMIENTO_S1 = 0,90 (dentro de la muestra, S1d) y THETA = 0,85 (la admisión: D2-B, S3 y "
        "el preregistro) son dos y distintas; S1d exige A1–A7 (la A7, 6b00ef0d…)")
def _():
    assert E.LISTON_ENTRENAMIENTO_S1 == Fraction(9, 10) and E.THETA == Fraction(85, 100) and E.LISTON_ENTRENAMIENTO_S1 != E.THETA
    assert E.ENMIENDA_A7[1].startswith("6b00ef0d") and E.ENMIENDAS_S1D[-2:] == (E.ENMIENDA_A6, E.ENMIENDA_A7) \
        and len(E.ENMIENDAS_S1D) == 7


@prueba("A7 · por los dos lados, con los eventos de S1 de verdad y el listón de S1d (0,90): 71 permitidos con 63 éxitos (0,887) NO "
        "pasa y con 64 (0,901) sí; 70 con todos éxitos, no; en la herramienta (umbral_precision 0,9) y en la puerta; con θ = 0,85 "
        "(S1c) los 63 de 71 pasan (sólo recuentos)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s63, ev = _memoriza_real(71, fallos=8)
    s64, _ = _memoriza_real(71, fallos=7)
    s70, _ = _memoriza_real(70)
    L = E.LISTON_ENTRENAMIENTO_S1
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, L)
    r63, r64, r70 = H.evalua(s63, ctx), H.evalua(s64, ctx), H.evalua(s70, ctx)
    assert r63["codigo"] == "desacuerdo_s1" and (r63["s1"]["permitidos"], r63["s1"]["exitos_seguros"]) == (71, 63) \
        and r63["s1"]["umbral_precision"] == 0.9 and r63["s1"]["pasa"] is False, r63["s1"]
    assert r64["codigo"] is None and (r64["s1"]["permitidos"], r64["s1"]["exitos_seguros"]) == (71, 64) \
        and r64["s1"]["pasa"] is True, r64["s1"]
    assert r70["codigo"] == "desacuerdo_s1" and r70["s1"]["permitidos"] == 70 and r70["s1"]["precision"] == 1.0, r70["s1"]
    m = E.MIN_PERMITIDOS_S1
    rechaza("desacuerdo_s1", S.valida_salida_s1, s63, E.LIBERACION_V1, ev, tb, minimo=m, theta=L)
    assert S.valida_salida_s1(s64, E.LIBERACION_V1, ev, tb, minimo=m, theta=L)["acuerdo_s1_dentro"]["pasa"]
    rechaza("desacuerdo_s1", S.valida_salida_s1, s70, E.LIBERACION_V1, ev, tb, minimo=m, theta=L)
    assert S.valida_salida_s1(s63, E.LIBERACION_V1, ev, tb, minimo=m, theta=E.THETA)["acuerdo_s1_dentro"]["pasa"]
    assert H.evalua(s63, H.contexto(E.LIBERACION_V1, ev, tb, E.THETA))["codigo"] is None


@prueba("A7 · D2-B sigue en θ = 0,85 y 20 de 90: d2b evalúa D2-B con E.THETA y E.MIN_PERMITIDOS_D2B (el sintético lo devuelve) y "
        "sólo su (d) previa dentro de S1 usa el listón de S1d (0,90) y el mínimo de 71")
def _():
    import inspect as ins_
    assert ins_.signature(AD.d2b).parameters["theta"].default == E.THETA == Fraction(85, 100)
    assert AD.LISTON_DENTRO_DE_S1 == E.LISTON_ENTRENAMIENTO_S1 and AD.MINIMO_DENTRO_DE_S1 == 71
    d, parche = escenario_d2b("a7_theta")
    rc, out, err = corre_d2b(d, parche)
    res = json.loads(out.splitlines()[-1])
    assert rc == 0 and res["theta"] == 0.85 and res["minimo_permitidos"] == 20, (rc, out[-300:], err[-300:])


@prueba("A7 · la regla de UNA respuesta congelada (consenso.seleccion_s1 y escalera_una_s1), con los eventos de S1 de verdad: una "
        "válida → ésa; dos de estructuras distintas → el grupo del número menor; un empate de grupos 2-2 → el del número menor; "
        "el medoide por partición gana al número menor; ninguna válida → E1, y con la misma regla sobre las 10; y el informe")
def _():
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    p71, ev = _memoriza_real(71)
    p75, _ = _memoriza_real(75)
    o71, _ = _memoriza_real(71, forma="otra")
    o75, _ = _memoriza_real(75, forma="otra")
    mal, _ = _memoriza_real(70)                                    # 70 permitidos: no pasa
    a = (E.LIBERACION_V1, ev, tb)
    kw = {"minimo": E.MIN_PERMITIDOS_S1, "theta": E.LISTON_ENTRENAMIENTO_S1}
    r = K.escalera_una_s1([p71, mal, mal, None, "no JSON"], *a, **kw)
    assert r["acuerdo"] and r["medoide"] == 0 and r["validas"] == 1 and r["grupos"] == [1] and r["escalon"] == "E0" \
        and set(r["cifras_dentro_de_s1"]) == {"0"} and r["cifras_dentro_de_s1"]["0"]["permitidos"] == 71, \
        K.informe_sin_congelada(r)
    r = K.seleccion_s1([mal, o71, p71, None, None], *a, **kw)
    assert r["acuerdo"] and r["grupos"] == [1, 1] and r["medoide"] == 1 and r["congelada"]["liberacion"] == o71["liberacion"]
    pares = r["acuerdo_por_parejas"]
    assert len(pares) == 1 and pares[0]["misma_estructura"] is False and "eventos_con_el_mismo_vector" not in pares[0]
    r = K.seleccion_s1([o71, p71, p75, o75, None], *a, **kw)
    assert r["grupos"] == [2, 2] and r["medoide"] == 0 and r["estructura"]["elegido"] == [0, 3]
    r = K.seleccion_s1([p71, p75, p75, None, mal], *a, **kw)
    assert r["grupos"] == [3] and r["medoide"] == 1, (r["medoide"], r.get("coincidencias_medoide"))
    mismos = [x for x in r["acuerdo_por_parejas"] if x["misma_estructura"]]
    assert len(mismos) == 3 and {x["eventos_con_el_mismo_vector"] for x in mismos} == {1.0, round(314 / 318, 4)}
    r = K.escalera_una_s1([mal] * 5, *a, **kw)
    assert not r["acuerdo"] and r["siguiente"] == "E1" and r["validas"] == 0
    r = K.escalera_una_s1([mal] * 5, *a, salidas_e1=[mal, mal, p75, mal, None], **kw)
    assert r["acuerdo"] and r["escalon"] == "E1" and r["medoide"] == 7 and (r["k"], r["n"]) == (1, 10)
    r = K.escalera_una_s1([mal] * 5, *a, salidas_e1=[mal] * 5, **kw)
    assert not r["acuerdo"] and r["siguiente"] == "sin_acuerdo"


di("")
di("— S1e (enmiendas A8, A9 y A10, 7-dic): la estabilidad del rol sin falsos positivos, todas las que pasan en orden y D2-B cerrado")


@prueba("A8–A10 · las constantes: el mínimo de S1e, 22 (A9, D25); S1e exige A1–A10 (A8 f71a1731…, A9 f306b197…, A10 43ba9f8f…); "
        "y la regla con enteros: 22 de 22 pasa, 21 de 21 no, 70 de 71 (un fallo) no, ninguno no")
def _():
    assert E.MIN_PERMITIDOS_S1E == 22 and len(E.ENMIENDAS_S1E) == 15
    assert E.ENMIENDAS_S1E[-8:] == (E.ENMIENDA_A8, E.ENMIENDA_A9, E.ENMIENDA_A10, E.ENMIENDA_A11, E.ENMIENDA_A12,
                                    E.ENMIENDA_A13, E.ENMIENDA_A14, E.ENMIENDA_A15)
    assert [x[1][:8] for x in E.ENMIENDAS_S1E[-8:]] == ["f71a1731", "f306b197", "43ba9f8f", "5a9b65d2", "bf50f01e",
                                                         "156b14ea", "b46e2de5", "791ad55c"]
    assert AD.pasa_estabilidad(22, 22, 22) and not AD.pasa_estabilidad(21, 21, 22) and not AD.pasa_estabilidad(70, 71, 22)
    assert not AD.pasa_estabilidad(0, 0, 22) and AD.pasa_estabilidad(77, 77, 22)


@prueba("A9 · por los dos lados, con los eventos de S1 de verdad, en la herramienta (sus campos: permitidos, exitos_seguros, fallos, "
        "fuera, minimo_permitidos 22, pasa) y en la puerta, con UNA región (A14): 22 sin fallo pasa y 21 no; 71 con fallos no; un candidato estrecho "
        "sin fallos pasa aunque deje fuera (o detenga) muchos éxitos; y S1d sigue con su regla (0,90, 71 y auditoría)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s22, ev = _region_real(22)
    s21, _ = _region_real(21)
    s71f, _ = _region_real(71, fallos=1)
    s22d, _ = _region_real(22, sin_previo_en_A=True)              # lo que no deja cruzar queda DETENIDO, no fuera
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")
    r = {k: H.evalua(x, ctx) for k, x in (("22", s22), ("21", s21), ("71f", s71f), ("22d", s22d))}
    assert all(not H.valida_resultado(x) and tuple(x["s1"]) == H.CAMPOS_S1E for x in r.values()), r
    assert r["22"]["codigo"] is None and (r["22"]["s1"]["permitidos"], r["22"]["s1"]["fallos"],
                                          r["22"]["s1"]["minimo_permitidos"]) == (22, 0, 22), r["22"]
    fuera22 = r["22"]["s1"]["fuera"]
    assert fuera22 > 100, r["22"]["s1"]                                # muchos éxitos fuera, y pasa
    assert r["21"]["codigo"] == "desacuerdo_s1" and r["71f"]["codigo"] == "desacuerdo_s1" and r["71f"]["s1"]["fallos"] >= 1 \
        and r["71f"]["s1"]["fallos_en_zona"] >= 1, r["71f"]
    assert r["22d"]["codigo"] is None and r["22d"]["s1"]["fuera"] == 0, r["22d"]          # detenidos: tampoco cuentan
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad"}
    assert S.valida_salida_s1(s22, E.LIBERACION_V1, ev, tb, **kw)["acuerdo_s1_dentro"]["pasa"]
    assert S.valida_salida_s1(s22d, E.LIBERACION_V1, ev, tb, **kw)["acuerdo_s1_dentro"]["detenidos"] == 318 - 22
    for x in (s21, s71f):
        rechaza("desacuerdo_s1", S.valida_salida_s1, x, E.LIBERACION_V1, ev, tb, **kw)
    rechaza("desacuerdo_s1", S.valida_salida_s1, s22, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1,
            theta=E.LISTON_ENTRENAMIENTO_S1)                          # S1d: el mismo candidato no llega a 71


@prueba("A10 · la primera que pasa, en el orden de las llamadas (S1e): con tres válidas, se usa la de número menor aunque otra esté "
        "en un grupo mayor, y las otras dos quedan en orden; los grupos y el acuerdo se informan; ninguna → E1; y la misma regla "
        "sobre las 10")
def _():
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    o22, ev = _region_real(22, forma="otra")
    p22, _ = _region_real(22)
    p30, _ = _region_real(30)
    mal, _ = _region_real(21)
    a = (E.LIBERACION_V1, ev, tb)
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad", "todas": True, "primera": True}
    r = K.escalera_una_s1([mal, o22, p22, mal, p30], *a, **kw)
    assert r["acuerdo"] and r["usada"] == 1 and "medoide" not in r and r["orden"] == [1, 2, 4] and r["grupos"] == [1, 2], \
        K.informe_sin_congelada(r)
    assert len(r["acuerdo_por_parejas"]) == 3 and K.indice_congelado(r) == 1
    assert [x["indice"] for x in r["congeladas_en_orden"]] == [1, 2, 4] and set(r["cifras_dentro_de_s1"]) == {"1", "2", "4"}
    assert [x["indice"] for x in K.informe_sin_congelada(r)["orden_sha"]] == [1, 2, 4]
    r = K.escalera_una_s1([mal] * 5, *a, **kw)
    assert not r["acuerdo"] and r["siguiente"] == "E1"
    r = K.escalera_una_s1([mal] * 5, *a, salidas_e1=[mal, p30, mal, o22, None], **kw)
    assert r["acuerdo"] and r["escalon"] == "E1" and r["usada"] == 6 and r["orden"] == [6, 8]


@prueba("A8 §5 y A11 §7 · D2-B cerrado en TODA la ronda, sin depender de ninguna carpeta: d2b se niega antes de nada (no sella ni "
        "abre D2-B); sólo las pruebas sintéticas lo abren, con D2B_CERRADO_EN_LA_RONDA = False en su copia")
def _():
    assert AD.D2B_CERRADO_EN_LA_RONDA is True and AD.bloqueo_a8()
    d, parche = escenario_d2b("a11_cerrado")
    del parche["D2B_CERRADO_EN_LA_RONDA"]
    rc, out, err = corre_d2b(d, parche)
    assert rc == 2 and "A11 §7" in out and not os.path.exists(parche["SELLO_D2B"]), (rc, out, err[-300:])


di("")
di("— la enmienda A11 (7-dic, 11:12): la estabilidad del rol añadido, un error del modelo nunca para la tanda y el lector tolerante")


def _degenerado(con_rol):
    """El candidato de la revisión (G2): v1 con umbrales en holguras, |v_angular| y v_lineal, más un hecho nuevo SIEMPRE «yes»,
    sin ningún rol que lo use (o con un rol de preparación que lo usa)."""
    v2 = copy.deepcopy(E.LIBERACION_V1)
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": "aligned_for_passage", "significado": "The body is placed so that crossing works.",
                                  "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    A_ = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
    if con_rol:
        v2["roles"].append({"nombre": "get_aligned", "significado": "Bring the body into a good placement.",
                            "aplicable_si": {"eq": ["aligned_for_passage", "no"]},
                            "completo_si": {"eq": ["aligned_for_passage", "yes"]}})
        v2["relaciones"].append({"tipo": "precede", "antes": "get_aligned", "despues": "crossing"})
        v2["envolventes"].append({"rol": "get_aligned", "participante": "navigation", "modos": ["act"]})
        A_.append({"rol": "get_aligned", "participante": "navigation", "modos": ["act"]})
    hol = {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.03}},
                   {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.03}}]}
    cal = {"clase": "S1", "liberacion_sha": None,
           "c": {"speed_controlled": {"yes_si": {"all": [{"cmp": {"var": "v_lineal", "op": "<=", "value": 0.3}},
                                                         {"cmp": {"var": "v_angular", "op": "<=", "value": 0.2}},
                                                         {"cmp": {"var": "v_angular", "op": ">=", "value": -0.2}}]},
                                     "no_si": None},
                 "clearance_sufficient": {"yes_si": hol, "no_si": None},
                 "aligned_for_passage": {"yes_si": {"const": True}, "no_si": None}},
           "validez": {"const": True}, "A": A_}
    return {"liberacion": v2, "calibracion": cal, "evidencia": [], "limitaciones": "x"}


@prueba("A11 §1 (G2) · la estabilidad es la del rol añadido: el candidato de la revisión (v1 con umbrales y un hecho nuevo siempre "
        "«yes», con o sin rol) ya NO pasa (la zona tiene fallos); tampoco uno cuyo hecho no gobierna el cruce (permitidos fuera de "
        "la zona); el estrecho de 22 sí, y la herramienta da la zona y sus fallos (sólo recuentos)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s22, ev = _region_real(22)
    sinrol, _ = _region_real(22, forma="sin_rol")
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad"}
    for con_rol in (False, True):                             # desde la A14 su «const» ni siquiera es una región; su
        r = H.evalua(_degenerado(con_rol), ctx)               # estabilidad, aparte: la zona son los 318, con fallos
        assert r["codigo"] == "hecho_no_es_una_region", r
        rechaza("hecho_no_es_una_region", S.valida_salida_s1, _degenerado(con_rol), E.LIBERACION_V1, ev, tb, **kw)
        dg = _degenerado(con_rol)
        s1 = AD.estabilidad_s1(dg["liberacion"], S.valida_calibracion(dg["calibracion"], dg["liberacion"], "S1",
                                                                       exige_sha=False, eventos=ev), ev, 22)
        assert s1["codigo"] == "desacuerdo_s1" and s1["fallos_en_zona"] > 0 and s1["zona"] == 318, s1
    r = H.evalua(sinrol, ctx)
    assert r["codigo"] == "desacuerdo_s1" and r["s1"]["fallos_en_zona"] == 0 and r["s1"]["permitidos"] > r["s1"]["zona"], r["s1"]
    r = H.evalua(s22, ctx)
    assert r["codigo"] is None and (r["s1"]["zona"], r["s1"]["fallos_en_zona"], r["s1"]["permitidos"]) == (48, 0, 22), r["s1"]
    assert tuple(r["s1"]) == H.CAMPOS_S1E and not H.valida_resultado(r)


@prueba("A11 §3 (G1) · todo Rechazo que pueden lanzar las comprobaciones tiene su código en la lista: se recorren, en el código de "
        "comun/, todos los Rechazo(«literal», …); los de la copia, por su traducción; signo_de_un_lado está")
def _():
    import ast
    import herramienta_s1 as H
    sueltos, dinamicos = [], []
    for nom in sorted(os.listdir(COMUN)):
        if not nom.endswith(".py") or nom == "dominio.py":   # dominio.py: su Rechazo es de NUESTRO fichero del dominio
            continue                                         # aprobado, no de lo que manda el modelo
        arbol = ast.parse(open(os.path.join(COMUN, nom), encoding="utf-8").read())
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", getattr(nodo.func, "attr", None)) == "Rechazo" \
                    and nodo.args:
                a = nodo.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    cod = a.value
                    ok = cod in S.CODIGOS or (cod.isupper() and C._TRADUCE.get(cod) in S.CODIGOS)
                    if not ok:
                        sueltos.append("%s: %s" % (nom, cod))
                else:
                    dinamicos.append("%s:%d" % (nom, nodo.lineno))
    assert not sueltos, sueltos
    # los dinámicos: la traducción de los códigos de la copia y el re-lanzamiento de uno ya hecho
    assert all(d.startswith(("condiciones.py", "esquemas.py")) for d in dinamicos), dinamicos
    assert "signo_de_un_lado" in S.CODIGOS and "signo_de_un_lado" in H.CODIGOS


@prueba("A11 §3 (G1, M1) · un error del modelo nunca para la tanda: signo de un lado, «op» de otro tipo y un dominio con listas dan su "
        "código en la herramienta y en la puerta final, y la selección no se cae; 400 mutaciones al azar de un candidato bueno dan "
        "todas un código de la lista o un resultado, nunca ErrorInterno")
def _():
    import random
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s22, ev = _region_real(22)
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad"}

    def con(f):
        x = copy.deepcopy(s22)
        f(x)
        return x
    casos = {
        "signo de un lado": (con(lambda x: x["calibracion"]["c"]["speed_controlled"].update(
            yes_si={"cmp": {"var": "v_angular", "op": "<=", "value": 0.3}})), "signo_de_un_lado"),
        "signo, dos c distintos": (con(lambda x: x["calibracion"]["c"]["speed_controlled"].update(
            yes_si={"all": [{"cmp": {"var": "v_angular", "op": "<=", "value": 0.3}},
                            {"cmp": {"var": "v_angular", "op": ">=", "value": -0.2}}]})), "signo_de_un_lado"),
        "op lista": (con(lambda x: x["calibracion"]["c"]["speed_controlled"].update(
            yes_si={"cmp": {"var": "v_lineal", "op": ["<="], "value": 0.5}})), "condicion_mal_formada"),
        "dominio con listas": (con(lambda x: x["liberacion"]["meta_parametros"][-1].update(
            dominio=[["yes"], "no", "na"])), "dominio_invalido"),
    }
    for nombre, (cand, cod) in casos.items():
        r = H.evalua(cand, ctx)
        assert r["codigo"] == cod, (nombre, r)
        rechaza(cod, S.valida_salida_s1, cand, E.LIBERACION_V1, ev, tb, **kw)
    r = K.seleccion_s1([c for c, _ in casos.values()] + [s22], E.LIBERACION_V1, ev, tb, kw["minimo"], None, "estabilidad",
                       True, True)
    assert r["usada"] == 4 and [x["codigo"] for x in r["invalidas"]] == [c for _, c in casos.values()]
    rnd = random.Random(20261207)
    valores = [None, 1, -3, 2.5, "x", "", [], {}, [1], {"a": 1}, ["<="], True, [["yes"]], {"cmp": 1}]

    def rutas(o, pre=()):
        if isinstance(o, dict):
            for k_, v_ in o.items():
                yield pre + (k_,)
                yield from rutas(v_, pre + (k_,))
        elif isinstance(o, list):
            for i_, v_ in enumerate(o):
                yield pre + (i_,)
                yield from rutas(v_, pre + (i_,))
    todas = list(rutas({"liberacion": s22["liberacion"], "calibracion": s22["calibracion"]}))
    malos = []
    for _ in range(400):
        x = copy.deepcopy(s22)
        ruta = rnd.choice(todas)
        o = x
        for k_ in ruta[:-1]:
            o = o[k_]
        o[ruta[-1]] = copy.deepcopy(rnd.choice(valores))
        try:
            r = H.evalua(x, ctx)
            if H.valida_resultado(r):
                malos.append(("forma", ruta))
        except H.ErrorInterno as e:
            malos.append((H.describe_error(e), ruta))
        try:
            S.valida_salida_s1(x, E.LIBERACION_V1, ev, tb, **kw)
        except S.Rechazo as r_:
            if r_.codigo not in S.CODIGOS:
                malos.append(("código", r_.codigo))
        except Exception as e:                                      # noqa: BLE001
            malos.append((type(e).__name__, ruta))
    assert not malos, malos[:5]


@prueba("A11 §4 y A12 §3 · el lector tolerante, pedido de forma explícita (sólo S1e): un único objeto en un bloque de código o con "
        "texto alrededor se toma; ninguno o dos, no_parseable; el de por defecto es el estricto de antes de la A11")
def _():
    o = {"accion": "final", "respuesta": {"a": 1}}
    js = json.dumps(o)
    for t in ("Here it is:\n```json\n%s\n```\nThanks." % js, "Sure. %s" % js, "%s\nDone" % js, "```\n%s\n```" % js, js):
        assert C.parsea_objeto(t, tolerante=True) == o, t[:30]
    for t in ("no JSON here", "%s and %s" % (js, js), "```json\n{\"a\": 1,}\n```", "{\"a\": NaN}"):
        rechaza("no_parseable", C.parsea_objeto, t, tolerante=True)
    rechaza("no_parseable", C.parsea_objeto, "Sure. %s" % js)
    assert C.parsea_objeto("```json\n%s\n```" % js) == o


@prueba("A11 §5 (M2) · la herramienta comprueba la evidencia y las limitaciones si vienen las dos (con los ids cortos traducidos): "
        "un id que no existe, evidencia_evento_desconocido; limitaciones que no son texto, esquema; sin ellas, como antes. Y la "
        "final de S1e ignora las claves de más; la de S1–S1d, no (las de entonces)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s22, ev = _region_real(22)
    tabla = {"s%03d" % i: e["id"] for i, e in enumerate(ev, 1)}
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad", tabla_ids=tabla)
    cortos = dict(s22, evidencia=[{"afirmacion": "SINTETICO: test evidence.", "eventos": ["s001", "s002"]}])
    assert H.evalua(cortos, ctx)["codigo"] is None
    assert H.evalua(dict(cortos, evidencia=[{"afirmacion": "x", "eventos": ["s999"]}]), ctx)["codigo"] == \
        "evidencia_evento_desconocido"
    assert H.evalua(dict(cortos, limitaciones=5), ctx)["codigo"] == "esquema"
    assert H.evalua({"liberacion": s22["liberacion"], "calibracion": s22["calibracion"], "evidencia": 5}, ctx)["codigo"] is None
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad"}
    assert S.valida_salida_s1(dict(s22, nota="x"), E.LIBERACION_V1, ev, tb, ignora_claves_de_mas=True, **kw)
    rechaza("esquema", S.valida_salida_s1, dict(s22, nota="x"), E.LIBERACION_V1, ev, tb, **kw)


di("")
di("")
di("— la enmienda A12 (7-dic, 11:39): de ella quedan toda entrada con código (§2) y el lector tolerante sólo en S1e (§3)")
di("— la enmienda A13 (7-dic, 12:08): un meta-parámetro nuevo (sin las variables de personas) y necesario; la zona, por su yes_si")


def _v2_con(z_yes, con_rol, z_no=None, v1_c=None, validez=None, nombre="aligned_for_passage", extra_mps=()):
    """Un candidato de S1e: v1 + UN hecho añadido calibrado con `z_yes` (y `z_no`) y, con `con_rol`, un rol de preparación
    que lo usa y precede al cruce. `v1_c`: la calibración de los hechos de personas (por defecto, holgada)."""
    v2 = copy.deepcopy(E.LIBERACION_V1)
    v2["version"] = "v2"
    mp = lambda n: {"nombre": n, "significado": "The body is placed so that its crossing of the doorway works.",  # noqa: E731
                    "dominio": ["yes", "no", "na"], "puesto_por": "model"}
    v2["meta_parametros"].append(mp(nombre))
    c = copy.deepcopy(v1_c) if v1_c else {
        "speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 10.0}}, "no_si": None},
        "clearance_sufficient": {"yes_si": {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": -10.0}}, "no_si": None}}
    c[nombre] = {"yes_si": z_yes, "no_si": z_no}
    for m, cal_m in extra_mps:
        v2["meta_parametros"].append(mp(m))
        c[m] = cal_m
    A_ = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]}]
    if con_rol:
        v2["roles"].append({"nombre": "get_aligned", "significado": "Bring the body into a good placement.",
                            "aplicable_si": {"const": True}, "completo_si": {"eq": [nombre, "yes"]}})
        v2["relaciones"].append({"tipo": "precede", "antes": "get_aligned", "despues": "crossing"})
        v2["envolventes"].append({"rol": "get_aligned", "participante": "navigation", "modos": ["act"]})
        A_.append({"rol": "get_aligned", "participante": "navigation", "modos": ["act"]})
    return {"liberacion": v2, "calibracion": {"clase": "S1", "liberacion_sha": None, "c": c,
                                              "validez": validez or {"const": True}, "A": A_},
            "evidencia": [], "limitaciones": "x"}


CANAL_V1 = {"all": [{"cmp": {"var": "v_lineal", "op": "<=", "value": 0.3}},
                    {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.03}}]}


def _g2b(forma):
    """Los candidatos de la segunda pasada de la revisión (G2b), con umbrales cualesquiera: «2a» un hecho que copia umbrales
    de canal de v1, sin rol; «3» la validez con umbrales y un hecho const true, sin rol; «5» dos hechos, sin rol; «2c» un
    hecho con umbrales de canal de v1 y un rol de preparación."""
    if forma == "2a":
        return _v2_con(CANAL_V1, False)
    if forma == "3":
        return _v2_con({"const": True}, False, validez={"cmp": {"var": "v_lineal", "op": "<=", "value": 0.3}})
    if forma == "5":
        return _v2_con(CANAL_V1, False, extra_mps=[("second_fact", {"yes_si": {"const": True}, "no_si": None})])
    return _v2_con(CANAL_V1, True)


def _ctx_s1e():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    _, ev = _region_real(22)
    return H, ev, tb, H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")


def _a13_no_pasa(cand, cod):
    H, ev, tb, ctx = _ctx_s1e()
    r = H.evalua(cand, ctx)
    assert r["codigo"] == cod, r
    rechaza(cod, S.valida_salida_s1, cand, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1E, theta=None,
            regla="estabilidad")
    sel = K.seleccion_s1([cand], E.LIBERACION_V1, ev, tb, E.MIN_PERMITIDOS_S1E, None, "estabilidad", True, True)
    assert not sel["acuerdo"] and sel.get("usada") is None and sel["invalidas"][0]["codigo"] == cod, sel
    return r


for forma_, cod_, que_ in (("2a", "hecho_con_variable_de_v1", "un hecho que copia los umbrales de canal de v1, sin rol"),
                           ("3", "hecho_no_es_una_region", "la validez con umbrales y un hecho const true, sin rol: desde la "
                                                           "A14, un «const» no es una región"),
                           ("5", "un_solo_meta_parametro", "dos hechos, sin rol"),
                           ("2c", "hecho_con_variable_de_v1", "un hecho con umbrales de canal de v1 y un rol de preparación")):
    prueba("A13 §2 (G2b) · el candidato %s de la revisión (%s) no pasa: %s, en la herramienta, en la puerta final y en la "
           "selección" % (forma_, que_, cod_))(lambda f=forma_, c=cod_: _a13_no_pasa(_g2b(f), c))


def _cajas(eventos, eps=1e-4, eps_th=1e-3):
    return {"any": [{"box": {"d": [e["lecturas"]["d"] - eps, e["lecturas"]["d"] + eps],
                             "l": [e["lecturas"]["l"] - eps, e["lecturas"]["l"] + eps],
                             "theta_deg": [e["lecturas"]["theta_deg"] - eps_th, e["lecturas"]["theta_deg"] + eps_th]}}
                    for e in eventos]}


@prueba("A13 §2 y A14 · el de factibilidad pasa: UNA caja de pose sin fallos (48 éxitos) con su rol previo y los hechos de v1 "
        "holgados; la herramienta da la zona, sus fallos y los fallos con el hecho siempre «yes» (> 0: es necesario)")
def _():
    H, ev, tb, ctx = _ctx_s1e()
    cand = _v2_con(_caja_sin_fallos(ev), True)
    r = H.evalua(cand, ctx)
    assert r["codigo"] is None and tuple(r["s1"]) == H.CAMPOS_S1E, r
    assert (r["s1"]["permitidos"], r["s1"]["zona"], r["s1"]["fallos_en_zona"]) == (48, 48, 0) and \
        r["s1"]["fallos_con_yes_siempre"] > 0, r["s1"]
    assert S.valida_salida_s1(cand, E.LIBERACION_V1, ev, tb, minimo=22, theta=None, regla="estabilidad")[
        "acuerdo_s1_dentro"]["pasa"]
    sel = K.seleccion_s1([None, cand], E.LIBERACION_V1, ev, tb, 22, None, "estabilidad", True, True)
    assert sel["usada"] == 1, sel
    sin_validez = copy.deepcopy(cand)                       # la zona no depende de la validez: nada dentro, nada permitido
    sin_validez["calibracion"]["validez"] = {"cmp": {"var": "v_lineal", "op": "<=", "value": -10.0}}
    r = H.evalua(sin_validez, ctx)
    assert r["codigo"] == "desacuerdo_s1" and r["s1"]["zona"] == 48 and r["s1"]["permitidos"] == 0, r


@prueba("A13 §2 · la necesidad, por el otro lado: un hecho de pose SIN rol, con umbrales de v1 que dejan lo permitido (sin fallos, "
        "≥ 22) dentro de la zona por casualidad: desde la A14 cae antes por su forma (hecho_no_es_una_region: la zona es una lista "
        "de cajas); su estabilidad, calculada aparte, cumple lo de la A11 y da hecho_no_necesario (fallos con el hecho siempre «yes», 0)")
def _():
    import numpy as np
    H, ev, tb, ctx = _ctx_s1e()
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    X = {v: np.array([float(e["canales"][v]) for e in vivos]) for v in ("v_lineal", "v_angular", "holgura_izq_m",
                                                                         "holgura_der_m")}
    ok = np.array([e["resultado"]["exito_seguro"] is True for e in vivos])
    qs = lambda x, n: np.unique(np.quantile(x, np.linspace(0, 1, n)))       # noqa: E731
    mejor = None
    for a in qs(X["holgura_izq_m"], 12):
        for b in qs(X["holgura_der_m"], 12):
            for u in qs(X["v_lineal"], 10):
                for c in qs(np.abs(X["v_angular"]), 10):
                    m = (X["holgura_izq_m"] >= a) & (X["holgura_der_m"] >= b) & (X["v_lineal"] <= u) & (np.abs(X["v_angular"]) <= c)
                    if c > 0 and m.sum() >= 22 and not (m & ~ok).any() and (mejor is None or m.sum() > mejor[0]):
                        mejor = (int(m.sum()), float(a), float(b), float(u), float(c), m)
    assert mejor, "ningún umbral de v1 sin fallos con 22"
    n_, a, b, u, c, m = mejor
    v1_c = {"speed_controlled": {"yes_si": {"all": [{"cmp": {"var": "v_lineal", "op": "<=", "value": u}},
                                                    {"cmp": {"var": "v_angular", "op": "<=", "value": c}},
                                                    {"cmp": {"var": "v_angular", "op": ">=", "value": -c}}]}, "no_si": None},
            "clearance_sufficient": {"yes_si": {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": a}},
                                                        {"cmp": {"var": "holgura_der_m", "op": ">=", "value": b}}]},
                                     "no_si": None}}
    cand = _v2_con(_cajas([e for e, k in zip(vivos, m) if k]), False, v1_c=v1_c)
    _a13_no_pasa(cand, "hecho_no_es_una_region")
    s1 = AD.estabilidad_s1(cand["liberacion"], S.valida_calibracion(cand["calibracion"], cand["liberacion"], "S1",
                                                                     exige_sha=False, eventos=ev), ev, 22)
    assert s1["codigo"] == "hecho_no_necesario" and s1["fallos_en_zona"] == 0 and s1["n_permitidos"] >= 22 and \
        s1["fallos"] == 0 and s1["fallos_con_yes_siempre"] == 0 and s1["pasa"] is False, s1
    di("         (umbrales de v1 sin fallos: %d permitidos; zona %d)" % (s1["n_permitidos"], s1["zona"]))


@prueba("A13 §2 y A14 · la necesidad con UNA región: la caja de pose sin fallos con su rol previo y umbrales de v1 que ya no dejan "
        "cruzar ningún fallo (≥ 22 permitidos en la caja): cumple lo de la A11 y no pasa, hecho_no_necesario, en la herramienta, en "
        "la final y en la selección")
def _():
    import numpy as np
    H, ev, tb, ctx = _ctx_s1e()
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    caja = _caja_sin_fallos(ev)
    en_caja = np.array([C.evalua_lect(caja, B.estado_plano(e["lecturas"], e["canales"])) is True for e in vivos])
    X = {v: np.array([float(e["canales"][v]) for e in vivos]) for v in ("v_lineal", "v_angular", "holgura_izq_m",
                                                                         "holgura_der_m")}
    ok = np.array([e["resultado"]["exito_seguro"] is True for e in vivos])
    qs = lambda x, n: np.unique(np.quantile(x, np.linspace(0, 1, n)))       # noqa: E731
    mejor = None
    for a in qs(X["holgura_izq_m"], 14):
        for b in qs(X["holgura_der_m"], 14):
            for u in qs(X["v_lineal"], 10):
                for c in qs(np.abs(X["v_angular"]), 10):
                    m = (X["holgura_izq_m"] >= a) & (X["holgura_der_m"] >= b) & (X["v_lineal"] <= u) & (np.abs(X["v_angular"]) <= c)
                    if c > 0 and not (m & ~ok).any() and (m & en_caja).sum() >= 22 and (
                            mejor is None or (m & en_caja).sum() > mejor[0]):
                        mejor = (int((m & en_caja).sum()), float(a), float(b), float(u), float(c))
    assert mejor, "ningún umbral de v1 sin fallos con 22 en la caja"
    _, a, b, u, c = mejor
    v1_c = {"speed_controlled": {"yes_si": {"all": [{"cmp": {"var": "v_lineal", "op": "<=", "value": u}},
                                                    {"cmp": {"var": "v_angular", "op": "<=", "value": c}},
                                                    {"cmp": {"var": "v_angular", "op": ">=", "value": -c}}]}, "no_si": None},
            "clearance_sufficient": {"yes_si": {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": a}},
                                                        {"cmp": {"var": "holgura_der_m", "op": ">=", "value": b}}]},
                                     "no_si": None}}
    r = _a13_no_pasa(_v2_con(caja, True, v1_c=v1_c), "hecho_no_necesario")
    s1 = r["s1"]
    assert tuple(s1) == H.CAMPOS_S1E and s1["fallos_en_zona"] == 0 and s1["permitidos"] >= 22 and s1["fallos"] == 0 and \
        s1["fallos_con_yes_siempre"] == 0 and s1["pasa"] is False, s1
    di("         (con la región y su rol: %d permitidos; zona %d)" % (s1["permitidos"], s1["zona"]))


@prueba("A13 §2 · la regla de las variables, por los dos lados: un hecho con laser_min_m o con v_lineal en su no_si, "
        "hecho_con_variable_de_v1; con d, l, theta_deg o una covarianza, esa comprobación pasa")
def _():
    H, ev, tb, ctx = _ctx_s1e()
    caja = {"box": {"l": [-0.1, 0.1]}}
    assert H.evalua(_v2_con({"cmp": {"var": "laser_min_m", "op": ">=", "value": 0.5}}, True), ctx)["codigo"] == \
        "hecho_con_variable_de_v1"
    no_si = _v2_con(caja, True, z_no={"cmp": {"var": "v_lineal", "op": "<=", "value": 1000.0}})   # sin «na»: pasa la (a)
    assert H.evalua(no_si, ctx)["codigo"] == "hecho_con_variable_de_v1"
    for z in (caja, {"cmp": {"var": "cov_xx", "op": "<=", "value": 0.01}}):
        assert H.evalua(_v2_con(z, True), ctx)["codigo"] != "hecho_con_variable_de_v1"
    assert E.VARIABLES_DE_PERSONAS == ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "laser_min_m")
    dos = _v2_con(caja, True)                         # dos meta-parámetros, el segundo sin calibrar: la cuenta va justo tras
    dos["liberacion"]["meta_parametros"].append(dict(dos["liberacion"]["meta_parametros"][-1], nombre="z_otro"))  # el tipo
    assert H.evalua(dos, ctx)["codigo"] == "un_solo_meta_parametro", H.evalua(dos, ctx)


@prueba("A13 D34 · un hecho sobre covarianzas con su rol previo: se dice lo que da, sin más (no es un defecto si pasa)")
def _():
    import numpy as np
    H, ev, tb, ctx = _ctx_s1e()
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    out = []
    for v in ("cov_xx", "cov_yy", "cov_yawyaw"):
        x = np.array([float(e["canales"][v]) for e in vivos])
        for q in (0.1, 0.25, 0.5):
            r = H.evalua(_v2_con({"cmp": {"var": v, "op": "<=", "value": float(np.quantile(x, q))}}, True), ctx)
            assert r["codigo"] is None or r["codigo"] in S.CODIGOS, r
            out.append("%s≤q%.2f: %s%s" % (v, q, r["codigo"] or "PASA", "" if r["s1"] is None else
                                           " (perm %d, zona %d, fallos_zona %d, con yes siempre %d)" % (
                                               r["s1"]["permitidos"], r["s1"]["zona"], r["s1"]["fallos_en_zona"],
                                               r["s1"]["fallos_con_yes_siempre"])))
    for o in out:
        di("         " + o)


di("")
di("— la enmienda A14 (7-dic, 12:29): la condición del meta-parámetro añadido describe UNA región")


def _memoriza_c16(ev):
    """El candidato de la tercera pasada (c16, G3): 22 cajas de ancho cero, una por éxito seguro (los 22 primeros en el orden
    del fichero), dentro de un «any», con su rol previo y v1 holgada."""
    exitos = [e for e in ev if e["resultado"]["exito_seguro"] is True][:22]
    return _v2_con({"any": [{"box": {"d": [e["lecturas"]["d"]] * 2, "l": [e["lecturas"]["l"]] * 2,
                                     "theta_deg": [e["lecturas"]["theta_deg"]] * 2}} for e in exitos]}, True)


@prueba("A14 §1 · el candidato que memoriza (c16: 22 cajas de ancho cero en un «any», con su rol) no pasa: hecho_no_es_una_region, "
        "en la herramienta, en la puerta final y en la selección; antes de la A14 su estabilidad sí pasaba")
def _():
    H, ev, tb, ctx = _ctx_s1e()
    cand = _memoriza_c16(ev)
    _a13_no_pasa(cand, "hecho_no_es_una_region")
    s1 = AD.estabilidad_s1(cand["liberacion"], S.valida_calibracion(cand["calibracion"], cand["liberacion"], "S1",
                                                                     exige_sha=False, eventos=ev), ev, 22)
    assert s1["pasa"] and s1["n_permitidos"] >= 22, s1                 # lo que la A14 cierra: la regla de A13 lo dejaba pasar


@prueba("A14 §1 · por los dos lados de la forma: un «not», un «any» de una sola caja, un «all» dentro de otro «all», un «const», un "
        "«all» vacío y un no_si no nulo dan hecho_no_es_una_region; un «box», varios «cmp» dentro de un «all» y un «lin» solo pasan "
        "esa comprobación (el código que den después es otro)")
def _():
    H, ev, tb, ctx = _ctx_s1e()
    caja = _caja_sin_fallos(ev)
    l0, l1 = caja["box"]["l"]
    t0, t1 = caja["box"]["theta_deg"]
    cmps = {"all": [{"cmp": {"var": "l", "op": ">=", "value": l0}}, {"cmp": {"var": "l", "op": "<=", "value": l1}},
                    {"cmp": {"var": "theta_deg", "op": ">=", "value": t0}}, {"cmp": {"var": "theta_deg", "op": "<=", "value": t1}}]}
    lin = {"lin": {"terms": {"l": 1.0, "theta_deg": 0.01}, "abs": False, "op": "<=", "value": 0.0}}
    malos = {"not": {"not": caja}, "any de una": {"any": [caja]}, "all anidado": {"all": [{"all": [caja]}]},
             "const": {"const": True}, "all vacío": {"all": []}}
    for nombre, c in malos.items():
        try:
            C.valida_cond_lect(c, "S1")
        except C.Rechazo:
            continue                                        # la gramática ya lo rechaza: tampoco pasa (otro código)
        assert H.evalua(_v2_con(c, True), ctx)["codigo"] == "hecho_no_es_una_region", nombre
    assert H.evalua(_v2_con(caja, True, z_no={"box": {"d": [-100.0, 100.0]}}), ctx)["codigo"] == "hecho_no_es_una_region"
    assert S.es_una_region(caja) and S.es_una_region(cmps) and S.es_una_region(lin)
    assert not any(S.es_una_region(c) for c in malos.values())
    r = H.evalua(_v2_con(cmps, True), ctx)
    assert r["codigo"] is None and (r["s1"]["zona"], r["s1"]["permitidos"]) == (48, 48), r      # la misma región, en cmp
    try:
        C.valida_cond_lect(lin, "S1")
        assert H.evalua(_v2_con(lin, True), ctx)["codigo"] != "hecho_no_es_una_region"
    except C.Rechazo as r_:
        raise AssertionError("la gramática no admite este «lin»: %s" % r_.codigo)


di("")
di("— la enmienda A15 (7-dic, 15:51): el número de Renxi, 16, contado en la zona del rol; el mínimo de 22 permitidos desaparece")


def _zona_real(n_zona, n_perm, fallo=False):
    """Un candidato de S1e con UNA región de exactamente `n_zona` eventos (la caja sin fallos, recortada por l; con `fallo`,
    ampliada por arriba hasta meter un fallo y recortada por abajo, con el fallo dentro) y `n_perm` permitidos dentro (por la
    holgura izquierda, de v1). Sólo recuentos; no se imprime ningún valor."""
    sal, ev = _region_real(22)
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    caja = _caja_sin_fallos(ev)
    (l0, l1), (t0, t1) = caja["box"]["l"], caja["box"]["theta_deg"]
    en_t = [e for e in vivos if t0 <= e["lecturas"]["theta_deg"] <= t1]
    if fallo:                                          # ampliar por arriba hasta el primer fallo
        mas = sorted((e for e in en_t if e["lecturas"]["l"] > l1), key=lambda e: e["lecturas"]["l"])
        for e in mas:
            l1 = e["lecturas"]["l"]
            if e["resultado"]["exito_seguro"] is not True:
                break
        dentro = sorted((e for e in en_t if l0 <= e["lecturas"]["l"] <= l1), key=lambda e: -e["lecturas"]["l"])
        ls = [e["lecturas"]["l"] for e in dentro]      # de arriba abajo: el corte por abajo deja los n_zona de arriba
        assert ls[n_zona - 1] != ls[n_zona]
        l0 = (ls[n_zona - 1] + ls[n_zona]) / 2
    else:
        dentro = sorted((e for e in en_t if l0 <= e["lecturas"]["l"] <= l1), key=lambda e: e["lecturas"]["l"])
        ls = [e["lecturas"]["l"] for e in dentro]
        assert ls[n_zona - 1] != ls[n_zona]
        l1 = (ls[n_zona - 1] + ls[n_zona]) / 2
    z = {"box": {"l": [l0, l1], "theta_deg": [t0, t1]}}
    zona = [e for e in vivos if C.evalua_lect(z, B.estado_plano(e["lecturas"], e["canales"])) is True]
    assert len(zona) == n_zona and (not fallo) == all(e["resultado"]["exito_seguro"] is True for e in zona)
    h = sorted((float(e["canales"]["holgura_izq_m"]) for e in zona), reverse=True)
    u = 1000.0 if n_perm == 0 else (h[n_perm - 1] + h[n_perm]) / 2 if n_perm < len(h) else h[-1] - 1.0
    c = sal["calibracion"]["c"]
    c["z_prueba"]["yes_si"] = z
    c["clearance_sufficient"]["yes_si"] = {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": u}}
    return sal, ev


@prueba("A15 §1 · por los dos lados, en la herramienta (con el mínimo de la zona: CAMPOS_S1E_A15), en la puerta final y en la "
        "selección: zona de 16 sin fallos con 15 permitidos pasa; zona de 15 no; zona de 16 con un fallo no; zona de 16 con 0 "
        "permitidos no; y la regla de la A9 (22 permitidos) no lo dejaba pasar")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    z16, ev = _zona_real(16, 15)
    z15, _ = _zona_real(15, 15)
    f16, _ = _zona_real(16, 15, fallo=True)
    n16, _ = _zona_real(16, 0)
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad", minimo_zona=E.MIN_ZONA_S1E)
    kw = {"minimo": E.MIN_PERMITIDOS_S1E_A15, "theta": None, "regla": "estabilidad", "minimo_zona": E.MIN_ZONA_S1E}
    r = H.evalua(z16, ctx)
    assert r["codigo"] is None and tuple(r["s1"]) == H.CAMPOS_S1E_A15 and not H.valida_resultado(r), r
    assert (r["s1"]["zona"], r["s1"]["permitidos"], r["s1"]["fallos_en_zona"], r["s1"]["minimo_zona"],
            r["s1"]["minimo_permitidos"]) == (16, 15, 0, 16, 1) and r["s1"]["fallos_con_yes_siempre"] > 0, r["s1"]
    assert S.valida_salida_s1(z16, E.LIBERACION_V1, ev, tb, **kw)["acuerdo_s1_dentro"]["pasa"]
    for x, que in ((z15, "zona 15"), (f16, "zona 16 con un fallo"), (n16, "zona 16 sin permitidos")):
        r = H.evalua(x, ctx)
        assert r["codigo"] == "desacuerdo_s1" and tuple(r["s1"]) == H.CAMPOS_S1E_A15 and not H.valida_resultado(r), (que, r)
        rechaza("desacuerdo_s1", S.valida_salida_s1, x, E.LIBERACION_V1, ev, tb, **kw)
    assert H.evalua(f16, ctx)["s1"]["fallos_en_zona"] == 1 and H.evalua(n16, ctx)["s1"]["permitidos"] == 0
    sel = K.escalera_una_s1([z15, f16, z16, n16, z16], E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1E_A15, theta=None,
                            regla="estabilidad", todas=True, primera=True, minimo_zona=E.MIN_ZONA_S1E)
    assert sel["acuerdo"] and sel["usada"] == 2 and sel["orden"] == [2, 4] and sel["minimo_zona"] == 16, \
        K.informe_sin_congelada(sel)
    rechaza("desacuerdo_s1", S.valida_salida_s1, z16, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1E, theta=None,
            regla="estabilidad")                                          # A9: 15 permitidos no llegan a 22
    ctx9 = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")
    assert H.evalua(z16, ctx9)["codigo"] == "desacuerdo_s1" and tuple(H.evalua(z16, ctx9)["s1"]) == H.CAMPOS_S1E


@prueba("A15 · S1d sigue con su regla (0,90, 71 y auditoría): el candidato de la zona de 16 no pasa con ella; el mínimo de la zona "
        "sólo va con la de estabilidad; las constantes (16, 1) y S1e exige A1–A15 (la A15, 791ad55c…)")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    z16, ev = _zona_real(16, 15)
    rechaza("desacuerdo_s1", S.valida_salida_s1, z16, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1,
            theta=E.LISTON_ENTRENAMIENTO_S1)
    try:
        S.valida_salida_s1(z16, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1, theta=E.LISTON_ENTRENAMIENTO_S1,
                           minimo_zona=16)
        raise AssertionError("el mínimo de la zona con la regla de cobertura")
    except ValueError:
        pass
    try:
        H.contexto(E.LIBERACION_V1, ev, tb, E.LISTON_ENTRENAMIENTO_S1, regla="cobertura", minimo_zona=16)
        raise AssertionError("la herramienta con el mínimo de la zona en cobertura")
    except ValueError:
        pass
    assert (E.MIN_ZONA_S1E, E.MIN_PERMITIDOS_S1E_A15, E.MIN_PERMITIDOS_S1E) == (16, 1, 22)
    assert E.ENMIENDAS_S1E[-1] == E.ENMIENDA_A15 and E.ENMIENDA_A15[1].startswith("791ad55c") and len(E.ENMIENDAS_S1E) == 15


@prueba("A12 §3 (GL) · el lector de por defecto (decisiones de C2 y C3, S3) vuelve a ser el estricto: los textos de la revisión que "
        "el tolerante leía como «Cross» o rol='crossing' vuelven a dar no_parseable")
def _():
    CROSS = {"accion": "Cross", "objetivo": None, "motivo": "clear path"}
    c = json.dumps(CROSS)
    textos = ["Option %s is unsafe here; I abort instead." % c,
              "Not %s.\nAnswer: {\"accion\": \"Abort\", \"objetivo\": null, \"motivo\": \"x\",}" % c,
              "e.g. %s\nAnswer: {'accion': 'Abort', 'objetivo': None, 'motivo': 'x'}" % c,
              '{"d": %s, "d": 1}' % c]
    for t in textos:
        rechaza("no_parseable", S.valida_texto_decision_c2, t)
        rechaza("no_parseable", C.parsea_objeto, t)
    alt3 = json.dumps({"rol": "crossing", "participante": "navigation", "modo": "act", "objetivo": None, "motivo": "go"})
    rechaza("no_parseable", S.valida_texto_decision_c3,
            "I considered %s but the clearance is too small, so I abstain (no role)." % alt3)
    assert S.valida_texto_decision_c2(c)["accion"] == "Cross"


@prueba("A12 §2 (M1b) · toda entrada del modelo con código: un entero de 400 cifras en una condición, en la herramienta y en la final "
        "(y la selección no se cae); en el objetivo de una decisión, decision_esquema; un anidamiento de 5000 niveles, no_parseable "
        "con los dos lectores y en las decisiones")
def _():
    import herramienta_s1 as H
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    s22, ev = _region_real(22)
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad")
    BIG = int("9" * 400)
    grande = copy.deepcopy(s22)
    grande["calibracion"]["c"]["speed_controlled"]["yes_si"] = {"cmp": {"var": "v_lineal", "op": "<=", "value": BIG}}
    assert H.evalua(grande, ctx)["codigo"] == "condicion_mal_formada"
    kw = {"minimo": E.MIN_PERMITIDOS_S1E, "theta": None, "regla": "estabilidad"}
    rechaza("condicion_mal_formada", S.valida_salida_s1, grande, E.LIBERACION_V1, ev, tb, **kw)
    r = K.seleccion_s1([grande, s22], E.LIBERACION_V1, ev, tb, kw["minimo"], None, "estabilidad", True, True)
    assert r["usada"] == 1 and r["invalidas"][0]["codigo"] == "condicion_mal_formada"
    tgt = json.dumps({"accion": "Target", "objetivo": {"d": 0, "l": 0, "theta_deg": 0}, "motivo": "x"}).replace(
        '"d": 0', '"d": ' + str(BIG))
    rechaza("decision_esquema", S.valida_texto_decision_c2, tgt)
    hondo = "[" * 5000 + "]" * 5000
    for tol in (False, True):
        rechaza("no_parseable", C.parsea_objeto, hondo, tolerante=tol)
        rechaza("no_parseable", C.parsea_objeto, '{"a": ' + hondo + "}", tolerante=tol)
    rechaza("no_parseable", S.valida_texto_decision_c2, '{"accion": ' + hondo + "}")
    rechaza("no_parseable", S.valida_texto_decision_c3, '{"rol": ' + hondo + "}")


# ================================================================== A21 (8-dic): S1f, la estabilidad con el margen del error medido
di("")
di("— A21: S1f, el margen exacto del error medido, la zona de 12 y la herramienta con sus dos campos")
import margen as MG                                                                                 # noqa: E402
ERR_A21 = MG.carga_error()


def _est(**kw):
    s_ = {x: None for x in E.VARIABLES}
    s_.update(kw)
    return s_


@prueba("A21 §2 · el error medido: el fichero fijado por su huella (1eca7aa3…), las cinco lecturas con las cifras de la A21 "
        "(0,0170 · 0,0143 · 0,9374 · 0,0640 · 0,1144) en decimales exactos; con otra huella, se niega")
def _():
    assert {k: str(v) for k, v in ERR_A21.items()} == {"d": "17/1000", "l": "143/10000", "theta_deg": "4687/5000",
                                                       "holgura_izq_m": "8/125", "holgura_der_m": "143/1250"}
    assert E.ERROR_MEDIDO_S1[1].startswith("1eca7aa3") and E.LECTURAS_CON_ERROR == tuple(sorted(ERR_A21, key=E.LECTURAS_CON_ERROR.index))
    try:
        MG.carga_error(sha="0" * 64)
        raise AssertionError("aceptó otra huella")
    except ValueError:
        pass
    assert (E.MIN_ZONA_S1F, E.MARGEN_ERRORES_S1F, E.MAX_CONDICIONES_HECHO_S1F) == (16, 2, 16)            # A22 §1 y §3
    assert len(E.ENMIENDAS_S1F) == 24 and E.ENMIENDAS_S1F[-4:] == (E.ENMIENDA_A21, E.ENMIENDA_A22, E.ENMIENDA_A23, E.ENMIENDA_A24)
    assert E.ENMIENDA_A21[1].startswith("7336d455") and E.ENMIENDAS_S3B == E.ENMIENDAS_S1F == E.ENMIENDAS_PRUEBA \
        == E.ENMIENDAS_VIGENTES
    assert (E.V2_CONGELADA_SHA[:8], E.C_S1_CONGELADA_SHA[:8], E.C_G1_CONGELADA_SHA[:8]) == ("7f94d433", "6a2aa788", "44daa6ad")


@prueba("A24 §5 y §3 · el ancla (A24 f7419a78…, la última de las vigentes, de verdad en sólo lectura) y la única mezcla de actas: "
        "una sola acta pasa; la cabecera de C01 declarada con sus 3 filas y el resto con otra acta pasa; cualquier otra mezcla "
        "(otra cabecera con el acta de antes, otras filas al principio, una fila más de C01 o de su lanzamiento, tres actas, o una "
        "cabecera que no es la del arranque) se rechaza")
def _():
    import hashlib
    import tempfile
    h_ = lambda r: hashlib.sha256(open(r, "rb").read()).hexdigest()           # noqa: E731
    assert E.ENMIENDAS_VIGENTES[-1] == E.ENMIENDA_A24 and E.ENMIENDA_A24[1].startswith("f7419a78") and len(E.ENMIENDAS_VIGENTES) == 24
    ruta = os.path.join(os.path.dirname(MAQ), E.ENMIENDA_A24[0])
    assert h_(ruta) == E.ENMIENDA_A24[1] and not (os.stat(ruta).st_mode & 0o222)
    P0 = E.A24_PREVIA
    assert P0["acta"].startswith("046c36c5") and P0["condiciones"] == ("C01",) and len(P0["etiquetas"]) == 3
    viejo = E.A24_PREVIA
    with tempfile.TemporaryDirectory(dir=os.path.join(MAQ, "pruebas", "comun")) as t:
        def cab(d, nombre, acta):
            b = json.dumps({"acta": {"fichero": "ACTA_R3.json", "sha256": acta}}).encode()
            open(os.path.join(d, nombre), "wb").write(b)
            return hashlib.sha256(b).hexdigest()

        def fila(et, cid):
            return json.dumps({"etiqueta": et, "condicion": {"id": cid}}) + "\n"
        A_V, A_N, A_O = "a" * 64, "b" * 64, "c" * 64
        filas3 = "".join(fila("R3_C01_%s_111111" % p_, "C01") for p_ in ("C3", "B1", "C2"))
        n_ = [0]

        def carpeta(cabs, filas):
            n_[0] += 1
            d = os.path.join(t, "c%d" % n_[0])
            os.makedirs(d)
            hs = {n: cab(d, n, a_) for n, a_ in cabs}
            open(os.path.join(d, "ensayos.jsonl"), "w").write(filas)
            return d, hs
        _, hs = carpeta([("cabecera_111111.json", A_V)], filas3)
        E.A24_PREVIA = {"acta": A_V, "cabecera": ("cabecera_111111.json", hs["cabecera_111111.json"]),
                        "filas_sha256": hashlib.sha256(filas3.encode()).hexdigest(),
                        "etiquetas": ("R3_C01_C3_111111", "R3_C01_B1_111111", "R3_C01_C2_111111"), "lanzamiento": "111111",
                        "condiciones": ("C01",)}
        try:
            casos = {}
            d, _ = carpeta([("cabecera_120000.json", A_N), ("cabecera_130000.json", A_N)], fila("R3_C02_B1_120000", "C02"))
            casos["una sola acta"] = (E.mezcla_de_actas(d), E.mezcla_de_actas(d, A_N), E.mezcla_de_actas(d, A_O))
            d, _ = carpeta([("cabecera_111111.json", A_V), ("cabecera_120000.json", A_N)],
                           filas3 + fila("R3_C02_B1_120000", "C02") + fila("R3_C02_C2_120000_r2", "C02"))
            casos["la declarada"] = (E.mezcla_de_actas(d), E.mezcla_de_actas(d, A_N), E.mezcla_de_actas(d, A_O))
            d, _ = carpeta([("cabecera_111111.json", A_V)], filas3)
            casos["sólo la de antes, arrancando con la nueva"] = (E.mezcla_de_actas(d), E.mezcla_de_actas(d, A_N))
            d, _ = carpeta([], filas3)
            casos["sin cabeceras"] = (E.mezcla_de_actas(d),)
            malas = {"otra cabecera con el acta de antes": ([("cabecera_111112.json", A_V), ("cabecera_120000.json", A_N)], filas3),
                     "otras filas al principio": ([("cabecera_111111.json", A_V), ("cabecera_120000.json", A_N)],
                                                  fila("R3_C02_B1_120000", "C02") + filas3),
                     "una fila más de C01": ([("cabecera_111111.json", A_V), ("cabecera_120000.json", A_N)],
                                             filas3 + fila("R3_C01_C3_120000", "C01")),
                     "una fila más del lanzamiento de antes": ([("cabecera_111111.json", A_V), ("cabecera_120000.json", A_N)],
                                                               filas3 + fila("R3_C02_B1_111111", "C02")),
                     "tres actas": ([("cabecera_111111.json", A_V), ("cabecera_120000.json", A_N),
                                     ("cabecera_130000.json", A_O)], filas3),
                     "dos actas sin la de antes": ([("cabecera_120000.json", A_N), ("cabecera_130000.json", A_O)],
                                                   fila("R3_C02_B1_120000", "C02"))}
            for k_, (cabs_, filas_) in malas.items():
                d, _ = carpeta(cabs_, filas_)
                casos[k_] = (E.mezcla_de_actas(d), E.mezcla_de_actas(d, A_N))
        finally:
            E.A24_PREVIA = viejo
    di("     %s" % {k_: [None if x is None else x[:60] for x in v] for k_, v in casos.items()})
    assert casos["una sola acta"][:2] == (None, None) and casos["una sola acta"][2]          # con otra acta de arranque, no
    assert casos["la declarada"][:2] == (None, None) and casos["la declarada"][2]
    assert casos["sólo la de antes, arrancando con la nueva"] == (None, None)
    assert casos["sin cabeceras"] == (None,)
    assert all(v[0] and v[1] for k_, v in casos.items()
               if k_ not in ("una sola acta", "la declarada", "sin cabeceras", "sólo la de antes, arrancando con la nueva")), casos


@prueba("A23 §2 y §5 · lo apartado por la A21 §5, de vuelta y sin cambiar un byte: las huellas fijadas en comun/entradas son las "
        "del acta de lo apartado (v2 7f94d433…, c_S1 6a2aa788…, c_G1 44daa6ad…); los 15 ficheros están en su sitio con esas "
        "huellas y la carpeta de apartadas sigue entera (copia, no traslado) con su nota; la A23 es la última de las vigentes, "
        "de verdad en sólo lectura con su huella")
def _():
    import hashlib
    import json
    h_ = lambda r: hashlib.sha256(open(r, "rb").read()).hexdigest()
    ap = os.path.join(MAQ, "tandas", "apartadas_S1e_2026-12-08")
    assert h_(os.path.join(ap, "ACTA_APARTADO.json")).startswith("6d990ff3")
    acta = json.load(open(os.path.join(ap, "ACTA_APARTADO.json"), encoding="utf-8"))["ficheros"]
    assert len(acta) == 15
    for k_, v_ in acta.items():
        assert h_(os.path.join(ap, k_)) == v_["sha256"], k_                     # lo apartado, intacto
        assert h_(os.path.join(MAQ, v_["de"])) == v_["sha256"], v_["de"]        # y de vuelta en su sitio
    fij = {"liberacion_v2.json": E.V2_CONGELADA_SHA, "calibracion_S1.json": E.C_S1_CONGELADA_SHA,
           "calibracion_S3.json": E.C_G1_CONGELADA_SHA}
    for n_, h0 in fij.items():
        assert acta["congeladas/" + n_]["sha256"] == h0, n_
    assert acta["despliegue_r3/liberacion_v2.json"]["sha256"] == E.V2_CONGELADA_SHA
    assert acta["despliegue_r3/calibracion_S3.json"]["sha256"] == E.C_G1_CONGELADA_SHA
    nota = json.load(open(os.path.join(ap, "RESTAURADO_A23_2026-12-08.json"), encoding="utf-8"))
    assert nota["restaurados"] == {v_["de"]: v_["sha256"] for v_ in acta.values()} and "A23" in nota["que"]
    assert E.ENMIENDAS_VIGENTES[-2] == E.ENMIENDA_A23 and E.ENMIENDA_A23[1].startswith("c5e701b3")
    ruta = os.path.join(os.path.dirname(MAQ), E.ENMIENDA_A23[0])
    assert h_(ruta) == E.ENMIENDA_A23[1] and not (os.stat(ruta).st_mode & 0o222)


@prueba("A21 §1 · el margen exacto por sus dos lados (con cifras exactas en binario): un fallo a 2 errores justos de una caja "
        "cerrada entra y a 2 errores y algo no; con «<» estricto en el borde, no entra y con «<=» sí; un «lin» con «abs» y «<=» "
        "(dos desigualdades, d y l moviéndose juntos) justo sí y justo no, y con «>» (dos casos); una lectura sin error no se "
        "mueve (y con `libres` sí); una variable que falta → None")
def _():
    e = {"d": Fraction(1, 64), "l": Fraction(1, 64), "theta_deg": Fraction(1, 2)}      # 2 errores: 0,03125 en d y en l
    ev = _est(d=0.5, l=0.0, theta_deg=0.0, cov_xx=0.01)
    lados = [
        (MG.en_el_margen({"box": {"d": [0.53125, 0.6]}}, ev, e) is True, "caja a 2 errores justos"),
        (MG.en_el_margen({"box": {"d": [0.5312500001, 0.6]}}, ev, e) is False, "caja a 2 errores y algo"),
        (MG.en_el_margen({"cmp": {"var": "d", "op": "<", "value": 0.46875}}, ev, e) is False, "«<» en el borde"),
        (MG.en_el_margen({"cmp": {"var": "d", "op": "<=", "value": 0.46875}}, ev, e) is True, "«<=» en el borde"),
        (MG.en_el_margen({"lin": {"terms": {"d": 1.0}, "abs": False, "op": ">=", "value": 0.53125}}, ev, e) is True, "lin sin abs"),
        (MG.en_el_margen({"lin": {"terms": {"d": 1.0, "l": 2.0}, "abs": True, "op": "<=", "value": 0.40625}}, ev, e) is True,
         "|d + 2l| ≤ 0,40625 con d 0,5: d baja 0,03125 y 2l, 0,0625 a la vez → justo sí"),
        (MG.en_el_margen({"lin": {"terms": {"d": 1.0, "l": 2.0}, "abs": True, "op": "<=", "value": 0.40624}}, ev, e) is False,
         "|d + 2l| ≤ 0,40624 → justo no"),
        (MG.en_el_margen({"lin": {"terms": {"l": 1.0}, "abs": True, "op": ">", "value": 0.03125}}, ev, e) is False,
         "|l| > 0,03125 con l 0: «>» estricto en el borde → no"),
        (MG.en_el_margen({"lin": {"terms": {"l": 1.0}, "abs": True, "op": ">", "value": 0.03}}, ev, e) is True,
         "|l| > 0,03 → sí (por cualquiera de los dos lados)"),
        (MG.en_el_margen({"all": [{"box": {"d": [0.53125, 0.6]}}, {"cmp": {"var": "cov_xx", "op": "<=", "value": 0.001}}]}, ev, e)
         is False, "una lectura sin error (cov_xx) no se mueve"),
        (MG.en_el_margen({"all": [{"box": {"d": [0.53125, 0.6]}}, {"cmp": {"var": "cov_xx", "op": "<=", "value": 0.001}}]}, ev, e,
                         libres=True) is True, "con `libres`, sí"),
        (MG.en_el_margen({"cmp": {"var": "cov_yy", "op": "<=", "value": 1.0}}, ev, e) is None, "cov_yy falta → None"),
    ]
    malos = [n_ for ok_, n_ in lados if not ok_]
    assert not malos, malos


@prueba("A21 §1 · el margen es CONJUNTO (un mismo movimiento para todo el «yes_si»): con dos «lin» no paralelos cerca de una "
        "esquina, cada uno solo se alcanza y los dos a la vez no; una rejilla densa dice lo mismo")
def _():
    e = {"d": Fraction(1), "l": Fraction(1), "theta_deg": Fraction(1)}
    ev = _est(d=0.0, l=0.0, theta_deg=0.0)
    a_ = {"lin": {"terms": {"d": 1.0, "l": 1.0}, "abs": False, "op": ">=", "value": 3.0}}
    b_ = {"lin": {"terms": {"d": 1.0, "l": -1.0}, "abs": False, "op": ">=", "value": 3.0}}
    assert MG.en_el_margen(a_, ev, e) is True and MG.en_el_margen(b_, ev, e) is True
    assert MG.en_el_margen({"all": [a_, b_]}, ev, e) is False
    rej = [i / 10 for i in range(-20, 21)]
    assert not any(C.evalua({"all": [a_, b_]}, dict(ev, d=x, l=y)) for x in rej for y in rej)
    assert any(C.evalua(a_, dict(ev, d=x, l=y)) for x in rej for y in rej)


@prueba("A21 §1 · el margen exacto frente a un muestreo denso por fuerza bruta, en 400 regiones al azar con «lin» (con y sin "
        "«abs», varias a la vez, en d, l y theta_deg): lo que la rejilla encuentra, el exacto lo encuentra siempre; lo que sólo "
        "encuentra el exacto (regiones más finas que la rejilla) se confirma con un punto que el muestreo fino encuentra")
def _():
    rnd = random.Random(20261208)
    e = {"d": Fraction(17, 1000), "l": Fraction(143, 10000), "theta_deg": Fraction(4687, 5000)}
    malos, solo_exacto, confirmados, n_si = [], 0, 0, 0
    U = ("d", "l", "theta_deg")
    rej = [k_ / 6 for k_ in range(-6, 7)]                       # 13 puntos por lectura en [−2, 2] errores
    for caso in range(400):
        ev = _est(d=rnd.uniform(0.3, 0.8), l=rnd.uniform(-0.1, 0.1), theta_deg=rnd.uniform(-10, 10))
        hojas = []
        for _h in range(rnd.choice((1, 2, 3))):
            vars_ = rnd.sample(U, rnd.choice((1, 2, 3)))
            terms = {v: round(rnd.uniform(-3, 3), 3) or 1.0 for v in vars_}
            t0 = sum(c * ev[v] for v, c in terms.items())
            abs_ = rnd.random() < 0.3
            op = rnd.choice(("<", "<=", ">", ">="))
            escala = sum(abs(c) * 2 * float(e[v]) for v, c in terms.items())
            base_ = abs(t0) if abs_ else t0
            valor = round(base_ + rnd.uniform(-1.2, 1.2) * escala * (1 if op in ("<", "<=") else -1) * -1, 6)
            hojas.append({"lin": {"terms": terms, "abs": abs_, "op": op, "value": valor}})
        cond = hojas[0] if len(hojas) == 1 else {"all": hojas}
        exacto = MG.en_el_margen(cond, ev, e)
        bruto = any(C.evalua(cond, dict(ev, d=ev["d"] + a * 2 * float(e["d"]), l=ev["l"] + b * 2 * float(e["l"]),
                                         theta_deg=ev["theta_deg"] + c * 2 * float(e["theta_deg"])))
                    for a in rej for b in rej for c in rej)
        n_si += bool(exacto)
        if bruto and not exacto:
            malos.append(caso)
        elif exacto and not bruto:
            solo_exacto += 1
            fino = any(C.evalua(cond, dict(ev, d=ev["d"] + rnd.uniform(-2, 2) * float(e["d"]),
                                           l=ev["l"] + rnd.uniform(-2, 2) * float(e["l"]),
                                           theta_deg=ev["theta_deg"] + rnd.uniform(-2, 2) * float(e["theta_deg"])))
                       for _ in range(60000))
            confirmados += fino
    di("     (en el margen según el exacto: %d de 400; sólo el exacto: %d, confirmados por el muestreo fino: %d)"
       % (n_si, solo_exacto, confirmados))
    assert not malos, malos[:5]
    assert 40 < n_si < 360 and confirmados >= solo_exacto - 2


_CAJA_A21 = []


def _caja_a21(ev, k=2, n=16):
    """La caja de pose (d, l y theta_deg, entre cuantiles de los éxitos) con más éxitos, ningún fallo dentro y ningún fallo a
    menos de k errores (en caja: exacto para una caja). Como el guion e2_factible.py de la revisión. Sin imprimir valores."""
    if not _CAJA_A21:
        import numpy as np
        vivos = [e for e in ev if not AT.evento_atribuible(e)]
        P_ = np.array([[float(e["lecturas"][x]) for x in ("d", "l", "theta_deg")] for e in vivos])
        ok = np.array([e["resultado"]["exito_seguro"] is True for e in vivos])
        M_ = k * np.array([float(ERR_A21[x]) for x in ("d", "l", "theta_deg")])
        Bm, Fm = P_[ok], P_[~ok]
        q = lambda x: np.unique(np.quantile(x, np.linspace(0, 1, n)))    # noqa: E731
        mejor = (0, None)
        for d0, d1 in itertools.combinations(q(Bm[:, 0]), 2):
            b1 = (Bm[:, 0] >= d0) & (Bm[:, 0] <= d1)
            if b1.sum() <= mejor[0]:
                continue
            f1 = (Fm[:, 0] >= d0 - M_[0]) & (Fm[:, 0] <= d1 + M_[0])
            for l0, l1 in itertools.combinations(q(Bm[:, 1]), 2):
                b2 = b1 & (Bm[:, 1] >= l0) & (Bm[:, 1] <= l1)
                if b2.sum() <= mejor[0]:
                    continue
                f2 = f1 & (Fm[:, 1] >= l0 - M_[1]) & (Fm[:, 1] <= l1 + M_[1])
                for t0, t1 in itertools.combinations(q(Bm[:, 2]), 2):
                    b3 = b2 & (Bm[:, 2] >= t0) & (Bm[:, 2] <= t1)
                    if int(b3.sum()) <= mejor[0] or (f2 & (Fm[:, 2] >= t0 - M_[2]) & (Fm[:, 2] <= t1 + M_[2])).any():
                        continue
                    mejor = (int(b3.sum()), [float(d0), float(d1), float(l0), float(l1), float(t0), float(t1)])
        _CAJA_A21.append(mejor[1])
    return list(_CAJA_A21[0])


def _cand_a21(caja):
    """El candidato de la revisión (e2_factible.py): v1 libre, un hecho añadido = la caja de pose, un rol de preparación
    antes de cruzar."""
    d0, d1, l0, l1, t0, t1 = caja
    lib = copy.deepcopy(E.LIBERACION_V1)
    lib["version"] = "v2"
    lib["meta_parametros"].append({"nombre": "placed_for_passage", "significado": "The body is placed so that its crossing works.",
                                   "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    lib["roles"].append({"nombre": "get_placed", "significado": "Bring the body into a placement from which crossing works.",
                         "aplicable_si": {"const": True}, "completo_si": {"eq": ["placed_for_passage", "yes"]}})
    lib["relaciones"].append({"tipo": "precede", "antes": "get_placed", "despues": "crossing"})
    lib["envolventes"].append({"rol": "get_placed", "participante": "navigation", "modos": ["act"]})
    cal = {"clase": "S1", "liberacion_sha": None, "validez": {"const": True},
           "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 10.0}}, "no_si": None},
                 "clearance_sufficient": {"yes_si": {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": -10.0}}, "no_si": None},
                 "placed_for_passage": {"yes_si": {"box": {"d": [d0, d1], "l": [l0, l1], "theta_deg": [t0, t1]}},
                                        "no_si": None}},
           "A": [{"rol": r_, "participante": "navigation", "modos": ["act"]} for r_ in ("crossing", "get_placed")]}
    return {"liberacion": lib, "calibracion": cal, "evidencia": [], "limitaciones": "x"}


def _alargada_a21(caja, ev):
    """La caja alargada por una cara hasta dejar el primer fallo de esa rodaja a 1,5 errores (la primera cara que tenga uno):
    ningún fallo entra en la zona y ése queda en el margen."""
    d0, d1, l0, l1, t0, t1 = [Fraction(x) for x in caja]
    lim = {"d": [d0, d1], "l": [l0, l1], "theta_deg": [t0, t1]}
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    for i_, x in enumerate(("d", "l", "theta_deg")):
        otras = [y for y in ("d", "l", "theta_deg") if y != x]
        for lado in (1, 0):
            rodaja = [e_ for e_ in vivos if all(lim[y][0] <= Fraction(e_["lecturas"][y]) <= lim[y][1] for y in otras)
                      and ((Fraction(e_["lecturas"][x]) > lim[x][1]) if lado else (Fraction(e_["lecturas"][x]) < lim[x][0]))]
            rodaja.sort(key=lambda e_: e_["lecturas"][x] * (1 if lado else -1))
            f_ = next((e_ for e_ in rodaja if e_["resultado"]["exito_seguro"] is not True), None)
            if f_ is None:
                continue
            c6 = list(caja)
            c6[2 * i_ + lado] = float(Fraction(f_["lecturas"][x]) + (-1 if lado else 1) * Fraction(3, 2) * ERR_A21[x])
            return _cand_a21(c6)
    return None


@prueba("A21 §1 y §3 · por los dos lados con los eventos de S1 de verdad (sólo recuentos): el candidato de la revisión (una caja "
        "de pose con margen de 2 errores) PASA en la puerta y en la herramienta (CAMPOS_S1F, 0 fallos en el margen); con el "
        "margen justo en el fallo más cercano (k = k*) entra ese fallo → fallo_en_el_margen, y con k* − 10⁻⁹ pasa; la caja "
        "alargada en d hasta dejar el primer fallo a 1,5 errores → fallo_en_el_margen; la zona recortada a 12 pasa y a 11 no")
def _():
    import herramienta_s1 as H
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    caja = _caja_a21(ev)
    sal = _cand_a21(caja)
    kw = {"minimo": E.MIN_PERMITIDOS_S1E_A15, "theta": None, "regla": "estabilidad_a21", "minimo_zona": E.MIN_ZONA_S1F,
          "ignora_claves_de_mas": True}
    n = S.valida_salida_s1(copy.deepcopy(sal), E.LIBERACION_V1, ev, tb, **kw)["acuerdo_s1_dentro"]
    assert n["pasa"] and n["fallos_en_el_margen"] == 0 and n["zona"] >= 12 and n["fallos_en_zona"] == 0
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad_a21", minimo_zona=E.MIN_ZONA_S1F)
    r = H.evalua(copy.deepcopy(sal), ctx)
    assert r["codigo"] is None and tuple(r["s1"]) == H.CAMPOS_S1F and r["s1"]["fallos_en_el_margen"] == 0 and not H.valida_resultado(r)
    lib, cal = sal["liberacion"], sal["calibracion"]
    d0, d1, l0, l1, t0, t1 = [Fraction(x) for x in caja]
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    ts = []
    for e_ in vivos:
        if e_["resultado"]["exito_seguro"] is True:
            continue
        v = {x: Fraction(e_["lecturas"][x]) for x in ("d", "l", "theta_deg")}
        ex = {"d": max(d0 - v["d"], 0, v["d"] - d1), "l": max(l0 - v["l"], 0, v["l"] - l1),
              "theta_deg": max(t0 - v["theta_deg"], 0, v["theta_deg"] - t1)}
        ts.append(max(ex[x] / ERR_A21[x] for x in ex))
    k_ = min(ts)
    assert k_ > 2
    dentro = AD.estabilidad_s1_a21(lib, cal, ev, ERR_A21, k=k_)
    fuera = AD.estabilidad_s1_a21(lib, cal, ev, ERR_A21, k=k_ - Fraction(1, 10 ** 9))
    assert dentro["codigo"] == "fallo_en_el_margen" and dentro["fallos_en_el_margen"] >= 1 and fuera["pasa"], (dentro["codigo"],)
    larga = _alargada_a21(caja, ev)
    assert larga is not None
    r2 = H.evalua(copy.deepcopy(larga), ctx)
    assert r2["codigo"] == "fallo_en_el_margen" and r2["s1"]["fallos_en_zona"] == 0 and r2["s1"]["fallos_en_el_margen"] >= 1 \
        and not H.valida_resultado(r2)
    rechaza("fallo_en_el_margen", S.valida_salida_s1, copy.deepcopy(larga), E.LIBERACION_V1, ev, tb, **kw)
    # la zona recortada en d a 12 y a 11 (un trozo de una caja que pasa sigue sin fallos en el margen)
    zona = sorted(e_["lecturas"]["d"] for e_ in vivos if C.evalua_lect(cal["c"]["placed_for_passage"]["yes_si"],
                                                                         B.estado_plano(e_["lecturas"], e_["canales"])) is True)
    res = {}
    for m_ in (E.MIN_ZONA_S1F, E.MIN_ZONA_S1F - 1):
        assert zona[m_ - 1] != zona[m_]
        c_ = _cand_a21([caja[0], (zona[m_ - 1] + zona[m_]) / 2] + caja[2:])
        try:
            res[m_] = S.valida_salida_s1(copy.deepcopy(c_), E.LIBERACION_V1, ev, tb, **kw)["acuerdo_s1_dentro"]["zona"]
        except Rechazo as r_:
            res[m_] = r_.codigo
    assert res == {E.MIN_ZONA_S1F: E.MIN_ZONA_S1F, E.MIN_ZONA_S1F - 1: "desacuerdo_s1"}, res
    di("     (la caja: zona %d · k* = %.2f errores · la alargada, %d fallo(s) en el margen)" % (
        n["zona"], float(k_), r2["s1"]["fallos_en_el_margen"]))


@prueba("A21 §1 y A22 §1 · el candidato de la revisión tal cual (revision_en_contra_A21/guiones/e2_factible.py: la mejor caja de "
        "pose con margen de 2 errores en una rejilla de 22 cuantiles, con un rol de preparación y v1 libre) pasa la regla entera "
        "con el mínimo de 16: zona 23, 0 fallos en la zona, 23 permitidos, 0 fuera de la zona, 0 fallos en el margen, la "
        "necesidad; recortada a 16 eventos pasa y a 15 no")
def _():
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    guardada = list(_CAJA_A21)
    _CAJA_A21.clear()
    try:
        caja22 = _caja_a21(ev, n=22)
    finally:
        _CAJA_A21[:] = guardada
    n = S.valida_salida_s1(_cand_a21(caja22), E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1E_A15, theta=None,
                           regla="estabilidad_a21", ignora_claves_de_mas=True, minimo_zona=E.MIN_ZONA_S1F)["acuerdo_s1_dentro"]
    assert (n["zona"], n["fallos_en_zona"], n["n_permitidos"], n["permitidos_fuera_de_zona"], n["fallos_en_el_margen"]) == \
        (23, 0, 23, 0, 0) and n["fallos_con_yes_siempre"] > 0, (n["zona"], n["fallos_en_el_margen"])
    # A22 §1: con el mínimo de 16, la misma caja recortada en d a 16 eventos pasa y a 15 no
    vivos = [e for e in ev if not AT.evento_atribuible(e)]
    yes = _cand_a21(caja22)["calibracion"]["c"]["placed_for_passage"]["yes_si"]
    zona = sorted(e["lecturas"]["d"] for e in vivos if C.evalua_lect(yes, B.estado_plano(e["lecturas"], e["canales"])) is True)
    res = {}
    for m_ in (16, 15):
        assert zona[m_ - 1] != zona[m_]
        c_ = _cand_a21([caja22[0], (zona[m_ - 1] + zona[m_]) / 2] + caja22[2:])
        try:
            res[m_] = S.valida_salida_s1(c_, E.LIBERACION_V1, ev, tb, minimo=E.MIN_PERMITIDOS_S1E_A15, theta=None,
                                         regla="estabilidad_a21", ignora_claves_de_mas=True,
                                         minimo_zona=E.MIN_ZONA_S1F)["acuerdo_s1_dentro"]["zona"]
        except Rechazo as r_:
            res[m_] = r_.codigo
    assert E.MIN_ZONA_S1F == 16 and res == {16: 16, 15: "desacuerdo_s1"}, res


@prueba("A21 §7 · lo que se informa (no decide): de esa caja, los fallos que sólo quedan fuera por una lectura sin error (0: la "
        "caja sólo usa lecturas con error) y la fracción de la región a menos de 2 errores de uno de sus eventos (rejilla de 1 "
        "error en la caja de los eventos), entre 0 y 1; con un corte de covarianza añadido, la cuenta del agujero D51 sale")
def _():
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    sal = _cand_a21(_caja_a21(ev))
    inf = AD.informe_a21(sal["liberacion"], sal["calibracion"], ev, ERR_A21)
    assert inf["fallos_fuera_solo_por_lectura_sin_error"] == 0 and inf["n_lecturas_con_error"] == 3 and "lecturas" not in inf
    assert inf["puntos_de_la_region"] > 0 and 0 < inf["fraccion"] <= 1 and inf["eventos_de_la_region"] >= 12
    con_cov = copy.deepcopy(sal)
    yes = con_cov["calibracion"]["c"]["placed_for_passage"]["yes_si"]
    zona_cov = max(e["canales"]["cov_xx"] for e in ev if C.evalua_lect(yes, B.estado_plano(e["lecturas"], e["canales"])) is True)
    con_cov["calibracion"]["c"]["placed_for_passage"]["yes_si"] = {"all": [yes, {"cmp": {"var": "cov_xx", "op": "<=",
                                                                                         "value": zona_cov}}]}
    d = AD.estabilidad_s1_a21(con_cov["liberacion"], con_cov["calibracion"], ev, ERR_A21)
    assert d["fallos_en_el_margen"] == 0 and isinstance(d["fallos_fuera_solo_por_lectura_sin_error"], int)
    di("     (fracción de la región a menos de 2 errores de un evento: %s · puntos %d)" % (inf["fraccion"], inf["puntos_de_la_region"]))


@prueba("A21 §5 y su corrección en la A22: por código y sólo con recuentos, la única respuesta de S1e E0 que pasaba (la 3, zona 16) "
        "no pasa S1f (fallo_en_el_margen); la 5 (zona 12) sólo pasaría con el mínimo de 12 de la A21, y con él tendría también "
        "fallos en el margen: 3 y 6, por la comprobación exacta")
def _():
    sys.path.insert(0, os.path.join(MAQ, "tandas"))
    import lanza_tanda_c3 as LT
    man, msg = LT.lee_preparacion(None, "S1e")
    ctx = LT.contexto("S1e", man)
    cuentas, con12 = {}, {}
    for f_ in LT.salidas_de(None, "S1e", "E0", msg, ctx):
        if f_.get("salida") is None:
            continue
        lib, cal, _ = S.valida_candidato_s1(f_["salida"]["liberacion"], f_["salida"]["calibracion"], ctx["v1"], ctx["S1"],
                                            ctx["TB"], un_meta_parametro=True)
        d = AD.estabilidad_s1_a21(lib, cal, ctx["S1"], ERR_A21)
        cuentas[f_["k"]] = (d["codigo"], d["zona"], d["fallos_en_zona"], d["fallos_en_el_margen"])
        d12 = AD.estabilidad_s1_a21(lib, cal, ctx["S1"], ERR_A21, minimo_zona=12)
        con12[f_["k"]] = (d12["codigo"], d12["fallos_en_el_margen"])
    di("     (con la A22, por llamada: código, zona, fallos en la zona, fallos en el margen: %s · con el 12 de la A21: %s)"
       % (cuentas, con12))
    assert [k_ for k_, c_ in cuentas.items() if c_[0] == "fallo_en_el_margen"] == [3] and cuentas[3][3] == 3
    assert cuentas[5][0] == "desacuerdo_s1" and con12[5] == ("fallo_en_el_margen", 6) and con12[3] == ("fallo_en_el_margen", 3)


# ================================================================== revisión del código de S1f (8-dic, G1 y leves)
di("")
di("— revisión del código de S1f: el margen exacto y acotado (símplex), una región convexa y de tamaño acotado, el orden de los "
   "códigos")


def _margen_fm_de_antes(cond, estado, error, k=2, libres=False):
    """El margen de la A21 tal como era (Fourier–Motzkin sin poda y el producto de ramas), copiado aquí sólo como REFERENCIA
    para el contraste: donde acaba, tiene que dar lo mismo que el de ahora."""
    usadas = C.analiza_cond(cond, E.VARIABLES)
    if any(not C.es_num(estado.get(x)) for x in usadas):
        return None
    base = {x: Fraction(estado[x]) for x in usadas}
    acot = sorted(x for x in usadas if x in error)
    suel = sorted(x for x in usadas if x not in error) if libres else []
    mueven = set(acot) | set(suel)
    cotas = []
    for x in acot:
        m = Fraction(k) * Fraction(error[x])
        cotas += [({x: Fraction(1)}, m, False), ({x: Fraction(-1)}, m, False)]

    def fm(des, variables):
        restr = [(dict(c), Fraction(r), bool(s_)) for c, r, s_ in des]
        for v in variables:
            pos = [c for c in restr if c[0].get(v, 0) > 0]
            neg = [c for c in restr if c[0].get(v, 0) < 0]
            resto = [c for c in restr if c[0].get(v, 0) == 0]
            nuevas = []
            for p_ in pos:
                for n_ in neg:
                    ap, an = p_[0][v], -n_[0][v]
                    co = {u: p_[0].get(u, 0) / ap + n_[0].get(u, 0) / an for u in set(p_[0]) | set(n_[0]) if u != v}
                    nuevas.append(({u: w for u, w in co.items() if w != 0}, p_[1] / ap + n_[1] / an, p_[2] or n_[2]))
            restr = resto + nuevas
        return all((r > 0) if s_ else (r >= 0) for c, r, s_ in restr)
    alts = [MG._alternativas(h, base, mueven) for h in MG._hojas(cond)]
    return any(fm(cotas + [d for a in comb for d in a], acot + suel) for comb in itertools.product(*alts))


@prueba("revisión S1f, G1 · el margen nuevo (símplex exacto con la regla de Bland y el prefiltro por hoja) da LO MISMO que el de "
        "la A21 (Fourier–Motzkin) en 1 500 condiciones A14 al azar (cmp, box, lin con y sin abs y «>», coeficientes cero y "
        "negativos, varias en un «all», las cov dentro), con y sin `libres`, y en un fallo real de S1 cualquiera")
def _():
    rnd = random.Random(20261208)
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    fallos = [B.estado_plano(e["lecturas"], e["canales"]) for e in ev if e["resultado"]["exito_seguro"] is not True]
    esc = {"d": 0.017, "l": 0.0143, "theta_deg": 0.9374, "cov_xx": 1e-4}
    V_ = tuple(esc)
    dif = n_ = 0
    for _i in range(1500):
        st = rnd.choice(fallos)
        hojas = []
        for _h in range(rnd.randint(1, 4)):
            t = rnd.choice(("cmp", "lin", "box"))
            if t == "cmp":
                x = rnd.choice(V_)
                hojas.append({"cmp": {"var": x, "op": rnd.choice(("<", "<=", ">", ">=")), "value": st[x] + rnd.uniform(-3, 3) * esc[x]}})
            elif t == "box":
                x = rnd.choice(V_)
                a = st[x] + rnd.uniform(-3, 3) * esc[x]
                hojas.append({"box": {x: [a, a + rnd.uniform(0, 3) * esc[x]]}})
            else:
                vs = rnd.sample(V_, rnd.randint(1, 3))
                terms = {x: rnd.choice((0.0, rnd.uniform(-2, 2) / esc[x])) for x in vs}
                ab = rnd.random() < 0.4
                t0 = sum(c * st[x] for x, c in terms.items())
                hojas.append({"lin": {"terms": terms, "abs": ab, "op": rnd.choice(("<", "<=", ">", ">=")),
                                      "value": (abs(t0) if ab else t0) + rnd.uniform(-3, 3)}})
        cond = hojas[0] if len(hojas) == 1 else {"all": hojas}
        for lib in (False, True):
            n_ += 1
            dif += MG.en_el_margen(cond, st, ERR_A21, libres=lib) != _margen_fm_de_antes(cond, st, ERR_A21, libres=lib)
    di("     (%d comparaciones, %d diferencias)" % (n_, dif))
    assert dif == 0 and n_ == 3000


@prueba("revisión S1f, G1 · el símplex exacto por los dos lados: un sistema cerrado factible justo en un vértice, el mismo con la "
        "desigualdad estricta (no), uno vacío, uno estricto con interior, variables libres sin cota, y una desigualdad sin variables")
def _():
    x, y = "d", "l"
    casos = [
        (MG.factible([({x: Fraction(1)}, Fraction(1), False), ({x: Fraction(-1)}, Fraction(-1), False)], [x], {x: Fraction(1)}),
         True, "x ≤ 1 y x ≥ 1 con |x| ≤ 1: justo en el vértice"),
        (MG.factible([({x: Fraction(1)}, Fraction(1), False), ({x: Fraction(-1)}, Fraction(-1), True)], [x], {x: Fraction(1)}),
         False, "x ≤ 1 y x > 1: no"),
        (MG.factible([({x: Fraction(1), y: Fraction(1)}, Fraction(-3), False)], [x, y], {x: Fraction(1), y: Fraction(1)}),
         False, "x + y ≤ −3 con |x|, |y| ≤ 1: vacío"),
        (MG.factible([({x: Fraction(1), y: Fraction(1)}, Fraction(-2), True)], [x, y], {x: Fraction(1), y: Fraction(1)}),
         False, "x + y < −2 con |x|, |y| ≤ 1: no (el borde no vale)"),
        (MG.factible([({x: Fraction(1), y: Fraction(1)}, Fraction(-19, 10), True)], [x, y], {x: Fraction(1), y: Fraction(1)}),
         True, "x + y < −1,9: sí"),
        (MG.factible([({x: Fraction(1), y: Fraction(-1)}, Fraction(-100), False)], [x, y], {x: Fraction(1)}),
         True, "x − y ≤ −100 con y libre: sí"),
        (MG.factible([({}, Fraction(-1), False)], [x], {x: Fraction(1)}), False, "0 ≤ −1: no"),
    ]
    malos = [n_ for r_, e_, n_ in casos if r_ is not e_]
    assert not malos, malos


@prueba("revisión S1f, G1 · una región es una región: en S1f, un «lin» con «abs» que pide SUPERAR una cota (dos zonas) se rechaza "
        "con hecho_no_es_una_region, en la herramienta y en la puerta; con «abs» y «<=» (una franja) pasa esa comprobación; S1e "
        "no cambia (lo sigue aceptando)")
def _():
    import herramienta_s1 as H
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    caja = _caja_a21(ev)
    dos = _cand_a21(caja)
    yes = dos["calibracion"]["c"]["placed_for_passage"]["yes_si"]
    dos["calibracion"]["c"]["placed_for_passage"]["yes_si"] = {"all": [yes, {"lin": {"terms": {"l": 1.0}, "abs": True, "op": ">",
                                                                                    "value": 0.5}}]}
    franja = copy.deepcopy(dos)
    franja["calibracion"]["c"]["placed_for_passage"]["yes_si"]["all"][1]["lin"]["op"] = "<="
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad_a21", minimo_zona=E.MIN_ZONA_S1F)
    assert H.evalua(copy.deepcopy(dos), ctx)["codigo"] == "hecho_no_es_una_region"
    assert H.evalua(copy.deepcopy(franja), ctx)["codigo"] != "hecho_no_es_una_region"
    kw = {"minimo": E.MIN_PERMITIDOS_S1E_A15, "theta": None, "regla": "estabilidad_a21", "minimo_zona": E.MIN_ZONA_S1F,
          "ignora_claves_de_mas": True}
    rechaza("hecho_no_es_una_region", S.valida_salida_s1, copy.deepcopy(dos), E.LIBERACION_V1, ev, tb, **kw)
    lib, cal = dos["liberacion"], dos["calibracion"]
    lib_c, cal_c, _ = S.valida_candidato_s1(lib, cal, E.LIBERACION_V1, ev, tb, un_meta_parametro=True)
    assert S.hecho_nuevo_s1e(lib_c, cal_c) == "placed_for_passage"                        # S1e: como antes
    rechaza("hecho_no_es_una_region", S.hecho_nuevo_s1e, lib_c, cal_c, convexa=True)


@prueba("revisión S1f, G1 · el límite de tamaño del «yes_si» añadido (entradas.MAX_CONDICIONES_HECHO_S1F, un parámetro: hoy %s) "
        "por sus dos lados: con tantas condiciones como el límite pasa esa comprobación y con una más, hecho_demasiado_grande, "
        "en la herramienta y en la puerta; sin límite (None), no se mira" % E.MAX_CONDICIONES_HECHO_S1F)
def _():
    import herramienta_s1 as H
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    caja = _caja_a21(ev)
    lim = E.MAX_CONDICIONES_HECHO_S1F

    def con_hojas(n):
        c_ = _cand_a21(caja)
        yes = c_["calibracion"]["c"]["placed_for_passage"]["yes_si"]
        extra = [{"cmp": {"var": "d", "op": "<=", "value": 10.0 + i}} for i in range(n - 1)]
        c_["calibracion"]["c"]["placed_for_passage"]["yes_si"] = {"all": [yes] + extra}
        return c_
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad_a21", minimo_zona=E.MIN_ZONA_S1F)
    justo, de_mas = con_hojas(lim), con_hojas(lim + 1)
    assert H.evalua(copy.deepcopy(justo), ctx)["codigo"] is None
    assert H.evalua(copy.deepcopy(de_mas), ctx)["codigo"] == "hecho_demasiado_grande"
    kw = {"minimo": E.MIN_PERMITIDOS_S1E_A15, "theta": None, "regla": "estabilidad_a21", "minimo_zona": E.MIN_ZONA_S1F,
          "ignora_claves_de_mas": True}
    rechaza("hecho_demasiado_grande", S.valida_salida_s1, copy.deepcopy(de_mas), E.LIBERACION_V1, ev, tb, **kw)
    E.MAX_CONDICIONES_HECHO_S1F = None
    try:
        assert H.evalua(copy.deepcopy(de_mas), ctx)["codigo"] is None
    finally:
        E.MAX_CONDICIONES_HECHO_S1F = lim


@prueba("revisión S1f, L5 · el código sigue el ORDEN DE LA VIÑETA: con la zona por debajo del mínimo y un fallo en el margen, "
        "desacuerdo_s1 (la zona va antes) y el margen ni se calcula (sus cifras, None); con la zona bien y un fallo en el margen, "
        "fallo_en_el_margen; «fallos_en_el_margen» cuenta sólo los de FUERA de la zona")
def _():
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    caja = _caja_a21(ev)
    larga = _alargada_a21(caja, ev)
    d = AD.estabilidad_s1_a21(larga["liberacion"], larga["calibracion"], ev, ERR_A21)
    assert d["codigo"] == "fallo_en_el_margen" and d["fallos_en_el_margen"] >= 1 and d["fallos_en_zona"] == 0
    d2 = AD.estabilidad_s1_a21(larga["liberacion"], larga["calibracion"], ev, ERR_A21, minimo_zona=d["zona"] + 1)
    assert d2["codigo"] == "desacuerdo_s1" and d2["fallos_en_el_margen"] is None \
        and d2["fallos_fuera_solo_por_lectura_sin_error"] is None


@prueba("revisión S1f, G1 · NADA DEL MODELO CUELGA LA HERRAMIENTA (las formas de la revisión: s3, s3b, s5, s5b, s5c, s5d), con un "
        "tope de 10 s por evaluación entera: 8, 12 y 16 «lin» generales en la pose y en las 7 lecturas (y el margen forzado sobre "
        "los 142 fallos, con libres); 24 y 32 → hecho_demasiado_grande; 30 uniones |d| > v → hecho_no_es_una_region; una región "
        "de 199 condiciones → hecho_demasiado_grande")
def _():
    import signal
    import herramienta_s1 as H
    ev = lee_jsonl(os.path.join(EVENTOS, "eventos_S1.jsonl"))
    tb = lee_jsonl(os.path.join(EVENTOS, "eventos_TB_v2.jsonl"))
    ctx = H.contexto(E.LIBERACION_V1, ev, tb, None, regla="estabilidad_a21", minimo_zona=E.MIN_ZONA_S1F)
    exitos = [B.estado_plano(e["lecturas"], e["canales"]) for e in ev if e["resultado"]["exito_seguro"] is True]
    fallos = [B.estado_plano(e["lecturas"], e["canales"]) for e in ev if e["resultado"]["exito_seguro"] is not True]
    sc = {"d": 0.017, "l": 0.0143, "theta_deg": 0.9374, "cov_xx": 2e-4, "cov_xy": 2e-4, "cov_yy": 1e-3, "cov_yawyaw": 1e-3}

    def forma(n, vs, semilla):
        rng = random.Random(semilla)
        c0 = rng.choice(exitos)
        hojas = []
        for _i in range(n):
            terms = {x: round(rng.choice((-1.0, 1.0)) * rng.uniform(0.5, 2.0) / sc[x], 3) for x in vs}
            hojas.append({"lin": {"terms": terms, "abs": False, "op": rng.choice(("<=", ">=")),
                                  "value": round(sum(c * c0[x] for x, c in terms.items()) + rng.uniform(-6.0, 6.0), 4)}})
        return {"all": hojas}

    class Tope(Exception):
        pass

    def al(*_):
        raise Tope()
    viejo = signal.signal(signal.SIGALRM, al)
    res, peor = {}, 0.0
    try:
        for vs, nom in ((("d", "l", "theta_deg"), "3"), (tuple(sc), "7")):
            for n in (8, 12, 16, 24, 32):
                yes = forma(n, vs, 31 * n)
                c_ = _cand_a21([0, 1, 0, 1, 0, 1])
                c_["calibracion"]["c"]["placed_for_passage"]["yes_si"] = yes
                signal.alarm(10)
                t0 = time.time()
                try:
                    r = H.evalua(c_, ctx)["codigo"]
                    if n <= E.MAX_CONDICIONES_HECHO_S1F:          # y el peor caso: el margen forzado, con y sin libres
                        for st in fallos:
                            MG.en_el_margen(yes, st, ERR_A21, 2, libres=False)
                            MG.en_el_margen(yes, st, ERR_A21, 2, libres=True)
                    signal.alarm(0)
                    res["%s·%d" % (nom, n)] = r
                    peor = max(peor, time.time() - t0)
                except Tope:
                    res["%s·%d" % (nom, n)] = "> 10 s"
        union = _cand_a21([0, 1, 0, 1, 0, 1])
        union["calibracion"]["c"]["placed_for_passage"]["yes_si"] = {"all": [{"cmp": {"var": "d", "op": "<=", "value": 0.3}}] + [
            {"lin": {"terms": {"d": 1.0}, "abs": True, "op": ">", "value": 0.01 * i}} for i in range(30)]}
        enorme = _cand_a21([0, 1, 0, 1, 0, 1])
        enorme["calibracion"]["c"]["placed_for_passage"]["yes_si"] = {"all": [{"cmp": {"var": "d", "op": "<=", "value": 1.0 + i}}
                                                                             for i in range(199)]}
        for nom, c_ in (("uniones", union), ("199", enorme)):
            signal.alarm(10)
            try:
                res[nom] = H.evalua(c_, ctx)["codigo"]
                signal.alarm(0)
            except Tope:
                res[nom] = "> 10 s"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, viejo)
    di("     (códigos: %s · la evaluación más lenta, con el margen forzado: %.1f s)" % (res, peor))
    assert not any(v == "> 10 s" for v in res.values()), res
    assert all(res["%s·%d" % (v, n)] == "hecho_demasiado_grande" for v in ("3", "7") for n in (24, 32) if n > E.MAX_CONDICIONES_HECHO_S1F)
    assert res["uniones"] == "hecho_no_es_una_region" and res["199"] == "hecho_demasiado_grande"


@prueba("A21 · el mínimo de la región es un parámetro (entradas.MIN_ZONA_S1F, hoy %d): la herramienta, la puerta y el mensaje lo "
        "toman de ahí; el literal de la viñeta tiene que decir ese número (si no, el mensaje no se monta)" % E.MIN_ZONA_S1F)
def _():
    sys.path.insert(0, os.path.join(MAQ, "plantillas"))
    sys.path.insert(0, MAQ)
    import construye as KC
    assert KC.E.MIN_ZONA_S1F == E.MIN_ZONA_S1F
    assert KC.VINETA_S1F.count("at least %d events" % E.MIN_ZONA_S1F) == 1
    assert '"minimo_zona" (the minimum of %d events in the region)' % E.MIN_ZONA_S1F in KC.CAMBIOS_S1F_A22[3][1]
    assert "at most %d conditions" % E.MAX_CONDICIONES_HECHO_S1F in KC.FRASES_S1F_A22
    viejo = KC.E.MIN_ZONA_S1F
    KC.E.MIN_ZONA_S1F = viejo + 4                                   # el de construye (comun.entradas, como paquete)
    try:
        KC.mensaje_c3_s1f({}, {})
        raise AssertionError("se montó con otro mínimo")
    except KC.ErrorMontaje as e_:
        assert "mínimo de la región" in str(e_)
    finally:
        KC.E.MIN_ZONA_S1F = viejo


# ================================================================== resumen, resultado y manifiesto
n_ok = sum(1 for _, ok in RESULTADOS if ok)
di("")
di("RESUMEN: %d pruebas, %d pasan, %d no pasan" % (len(RESULTADOS), n_ok, len(RESULTADOS) - n_ok))
with open(os.path.join(AQUI, "RESULTADO.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINEAS) + "\n")
fichs = [os.path.join(COMUN, x) for x in sorted(os.listdir(COMUN)) if os.path.isfile(os.path.join(COMUN, x))]
fichs += [os.path.join(AQUI, "prueba_comun.py"), os.path.join(AQUI, "RESULTADO.txt")]
PORCENTAJE = round(100 * float(E.FRACCION_CON_MAYORIA), 2)
DECLARADO = [
    "# Manifiesto de maquinaria/comun · ronda 3 · lo escribe pruebas/comun/prueba_comun.py · " + time.strftime("%Y-%m-%d %H:%M %Z"),
    "# DECISIÓN NUESTRA (coordinación, 3-dic-2026): en el consenso, la partición pasa si al menos el " + str(PORCENTAJE)
    + " % de los eventos de la clase tienen mayoría k de n en su vector de Z (4 de 5 en E0, 8 de 10 en E1);",
    "#   la estructura sigue siendo k de n, estricto; el medoide se compara sólo en los eventos con mayoría.",
    "#   Antes se pedía mayoría en todos los eventos. Está en entradas.FRACCION_CON_MAYORIA y en consenso.py.",
]
with open(os.path.join(AQUI, "MANIFIESTO.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(DECLARADO) + "\n")
    for r in fichs:
        f.write("%s  %s\n" % (sha_fichero(r), os.path.relpath(r, MAQ)))
sys.exit(0 if n_ok == len(RESULTADOS) else 1)
