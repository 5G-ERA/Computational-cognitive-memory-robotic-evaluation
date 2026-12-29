#!/usr/bin/env python3
"""Batería de la RONDA 24 (28/29-nov-2026; runtime_humo/RONDA24.md) · el cambio de MODELO EXTERNO (Kimi K2.5 de Amazon Bedrock por
bedrock-mantle, la misma configuración «pleno» en C2 y C3) y la regla B de C2, en el Mac, sin ROS, sin red y SIN MODELOS: no llama a
nada, no abre ninguna respuesta. De las corridas de verdad sólo mira el sha de las dos políticas, el de los papeles y, de las tres
escaleras, su veredicto, su condición y su «vigente» (y copia byte a byte, sin abrirlo, el ESCALERA de la C2 fallida, como se hace
desde la ronda 10 con el de la C3 fallida).

  G1 · las políticas de una evaluación son la C2 (regla B) y la C3 (regla A) de Kimi K2.5, por sha = el disco; las de gpt-oss, historia.
  G2 · el validador desplegado es llm_comun 91ef27af… (LLM_COMUN_EVAL); la pareja de hoy es la de C3 (validada fcd36798…) y
       equivalencia_llm la demuestra AHORA sobre los dos ficheros; para C2 ya no hay pareja; la de la C2 de gpt-oss, sólo historia (y
       sigue reproducible con sus dos ficheros); lo único que cambia entre los dos llm_comun (DICC_C2 y valida_c2) cae FUERA del cierre de C3.
  G3 · los históricos, por valor: la C2 de Kimi K2.5 FALLIDA (ced7f602…, 3 de 10, VARIABLE_NO_ADMITIDA las siete) sustituida por la de
       la regla B; la C3 fallida de gpt-oss; y las dos políticas de gpt-oss que se construyeron bien (politicas_sustituidas).
  G4 · los papeles nuevos por sha = el disco; las dos escaleras nuevas dicen OK y señalan las políticas de POLITICAS_LLM_EVAL; de los
       tres de la regla A, uno vigente y dos sólo históricos.
  G5 · el fichero literal: lo de antes, byte a byte (su prefijo tiene el sha de la ronda 23); las siete viñetas nuevas = K1…K6 y RB.
  G6 · los textos dicen la verdad de hoy: el resumen del acta, el informe, PROCEDIMIENTO_ACTA.md y RUNTIME_LISTO.md.
  EV/N · en el mundo de evaluación inventado de ensayo15 (dado la vuelta en esta ronda): el acta se escribe con los dos históricos, los
       seis papeles y el modelo; y lo que tiene que PARAR (sin --historica C2, sin un papel, otra escalera, otro modelo en una tanda,
       otra configuración en C3 que en C2, sin el bloque del modelo, sin las sustituidas, --fallida C2, otro llm_comun desplegado).
  python3 -B pruebas/prueba_ronda24.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
En gpuedge, R24_F='{"…": "ruta"}' da allí las rutas que no son las del Mac (como R21_F)."""
import copy, hashlib, json, os, re, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo13 as E13         # noqa: E402
import ensayo15 as E15         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
RV2 = os.path.join(SES, "sesion_2026-11-26_recogida_v2"); MT = os.path.join(RV2, "c2c3_mantle"); K = os.path.join(MT, "kimi-k2.5", "real")
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_COMUN_GPTOSS=os.path.join(LLM, "llm_comun.py.antes_20261127g"),
         LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), LISTO=os.path.join(R, "RUNTIME_LISTO.md"), REVISADOS=os.path.join(R, "revisados.json"),
         PY_ETIQUETA=None, DEC=os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"),
         POL_C2=os.path.join(K, "C2", "corridas", "C2_E0", "politica_consenso_C2.json"),
         POL_C3=os.path.join(K, "C3", "corridas", "C3_E0", "politica_consenso_C3.json"),
         DOCS={"DESVIACION_MANTLE.md": os.path.join(MT, "DESVIACION_MANTLE.md"), "INFORME_K25.md": os.path.join(K, "INFORME_K25.md"),
               "DESVIACION_REGLA_B.md": os.path.join(MT, "regla_B", "DESVIACION_REGLA_B.md"),
               "AUTORIZACION_ADRIAN_2026-11-28_regla_B.md": os.path.join(MT, "AUTORIZACION_ADRIAN_2026-11-28_regla_B.md"),
               "ESCALERA_C2.json": os.path.join(K, "C2", "escalera_C2_reglaB", "ESCALERA_C2.json"),
               "ESCALERA_C3.json": os.path.join(K, "C3", "escalera_C3", "ESCALERA_C3.json")})
F.update(json.loads(os.environ.get("R24_F") or "{}"))   # el humo de gpuedge da allí sus rutas; en el Mac, nada
DEC_SHA24 = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # medido en la ronda 24 (28-nov-2026 23:52 CET)
DEC_SHA23 = "c92927b7ad03775c7f1166b4b57a01f80c995b964c9bf3f1b214032cac4148a3"   # el de la ronda 23: el prefijo del fichero de hoy
C2_K25, C3_K25 = "c120050e57cf4a5cdebad71ae98f9f991994efd8e633fc6458d1dac571c51f62", "a0ad764ab316d7cec30537c01e0a1e07f21c926dd535f7df420ba5672e9cdd04"
C2_OSS, C3_OSS = "12d984210764d94919e13c7a1f0be90b4d55a5611fecc3f1be5572e0652d67cf", "006f391dc24fb25c4ffb91ec2600f1edfa273e177eb24c8b06e10bb2e4942735"
V_ANTES, V_DESPL = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8", "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6"
PLENO = "a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27"
C2_FALLIDA = "ced7f602a4c5acc884bc18255737e7ea8ea7a686b4c3a624d142d6f89aedbb35"


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:900] if det and not cond else ""), flush=True)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest() if os.path.isfile(r) else None


from rt import acta as AC          # noqa: E402
from rt import metricas as ME      # noqa: E402
from rt import procedencia as PR   # noqa: E402

# ------------------------------------------------------------------------------------------------ G1 · las políticas
ok("G1.0 · POLITICAS_LLM_EVAL son la C2 (regla B) y la C3 (regla A) de Kimi K2.5, y su sha es el de los dos ficheros de política en disco "
   "(sólo su sha)", AC.POLITICAS_LLM_EVAL == {"C2": C2_K25, "C3": C3_K25} and sha(F["POL_C2"]) == C2_K25 and sha(F["POL_C3"]) == C3_K25,
   (AC.POLITICAS_LLM_EVAL, sha(F["POL_C2"]), sha(F["POL_C3"])))
ok("G1.1 · las de gpt-oss (12d98421…, 006f391d…) ya no están en POLITICAS_LLM_EVAL: están en POLITICAS_SUSTITUIDAS_EVAL, enteras",
   C2_OSS not in AC.POLITICAS_LLM_EVAL.values() and C3_OSS not in AC.POLITICAS_LLM_EVAL.values()
   and [x["politica_sha256"] for x in AC.POLITICAS_SUSTITUIDAS_EVAL] == [C2_OSS, C3_OSS]
   and [x["cond"] for x in AC.POLITICAS_SUSTITUIDAS_EVAL] == ["C2", "C3"] and all(x["modelo"] == "gpt-oss" for x in AC.POLITICAS_SUSTITUIDAS_EVAL),
   AC.POLITICAS_SUSTITUIDAS_EVAL)
sa = open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read()
ok("G1.2 · en rt/acta.py los sha de las políticas de gpt-oss sólo aparecen ENTEROS en POLITICAS_SUSTITUIDAS_EVAL (una vez cada uno)",
   sa.count(C2_OSS) == 1 and sa.count(C3_OSS) == 1 and sa.index(C2_OSS) > sa.index("POLITICAS_SUSTITUIDAS_EVAL = ["), (sa.count(C2_OSS), sa.count(C3_OSS)))

# ------------------------------------------------------------------------------------------------ G2 · el validador y la pareja de C3
eq, m = PR.equivalencia_llm("C3", F["LLM_COMUN_VIEJO"], F["LLM_COMUN"])
ok("G2.0 · el validador desplegado es llm_comun 91ef27af…dcb6 (LLM_COMUN_EVAL = el disco) y el de antes, fcd36798…e9f8",
   AC.LLM_COMUN_EVAL == V_DESPL == sha(F["LLM_COMUN"]) and sha(F["LLM_COMUN_VIEJO"]) == V_ANTES, (sha(F["LLM_COMUN"]), sha(F["LLM_COMUN_VIEJO"])))
ok("G2.1 · la ÚNICA pareja fijada es la de C3 (validada fcd36798…, desplegada 91ef27af…) y equivalencia_llm la demuestra AHORA sobre los "
   "dos ficheros: sin motivos, 50 nombres, y el sha de la equivalencia es el revisado",
   sorted(PR.LLM_COMUN_EQUIVALENTES) == ["C3"] and PR.LLM_COMUN_EQUIVALENTES["C3"]["validada"] == V_ANTES
   and PR.LLM_COMUN_EQUIVALENTES["C3"]["desplegado"] == V_DESPL and m == [] and eq.get("n") == 50
   and eq.get("sha256") == PR.LLM_COMUN_EQUIVALENTES["C3"]["equivalencia_sha256"] and eq.get("por_clave") == {}, (m, eq.get("n"), eq.get("sha256")))
ok("G2.2 · para C2 ya no hay pareja (la C2 de Kimi K2.5 se validó con el desplegado): equivalencia_llm(\"C2\", …) dice «no hay pareja»; "
   "llm_de_corrida la admite sin declarar nada, y a la C3 sólo con la pareja declarada",
   any("no hay pareja" in x for x in PR.equivalencia_llm("C2", F["LLM_COMUN_VIEJO"], F["LLM_COMUN"])[1])
   and PR.llm_de_corrida("C2", V_DESPL, F["LLM_COMUN"]) == []
   and any("sin pareja declarada" in x for x in PR.llm_de_corrida("C3", V_ANTES, F["LLM_COMUN"]))
   and PR.llm_de_corrida("C3", V_ANTES, F["LLM_COMUN"], dict(sha256=V_ANTES, fichero=F["LLM_COMUN_VIEJO"], equivalencia_sha256=eq.get("sha256"))) == []
   and any("no hay pareja" in x for x in PR.llm_de_corrida("C2", V_ANTES, F["LLM_COMUN"], dict(sha256=V_ANTES, fichero=F["LLM_COMUN_VIEJO"],
                                                                                           equivalencia_sha256=eq.get("sha256")))), "")
H = PR.LLM_COMUN_EQUIVALENTES_HISTORICAS
PAR0 = copy.deepcopy(PR.LLM_COMUN_EQUIVALENTES)
try:
    PR.LLM_COMUN_EQUIVALENTES = copy.deepcopy(H)                       # sólo en memoria: la pareja histórica, con sus dos ficheros
    eqh, mh = PR.equivalencia_llm("C2", F["LLM_COMUN_GPTOSS"], F["LLM_COMUN_VIEJO"])
finally:
    PR.LLM_COMUN_EQUIVALENTES = PAR0
ok("G2.3 · la pareja de la C2 de gpt-oss (155d9fc0… → fcd36798…) queda SÓLO como historia (LLM_COMUN_EQUIVALENTES_HISTORICAS, con su "
   "«retirada»), y sigue reproducible con sus dos ficheros (puesta en memoria: sin motivos, su sha de entonces)",
   sorted(H) == ["C2"] and H["C2"]["validada"].startswith("155d9fc0") and H["C2"]["desplegado"] == V_ANTES and "RONDA 24" in H["C2"].get("retirada", "")
   and mh == [] and eqh.get("sha256") == H["C2"]["equivalencia_sha256"], (mh, eqh.get("sha256")))
sv, sd = (open(F[k], encoding="utf-8").read() for k in ("LLM_COMUN_VIEJO", "LLM_COMUN"))
Tv, topv = PR._modulo(sv); Td, topd = PR._modulo(sd)
Cv, Cd = PR._cierre(Tv, topv, PR.LLM_C3_RAICES), PR._cierre(Td, topd, PR.LLM_C3_RAICES)
cambian = sorted(x for x in set(topv) | set(topd) if [PR._fuente(sv, Tv.body[i]) for i in topv.get(x, [])] != [PR._fuente(sd, Td.body[i]) for i in topd.get(x, [])])
ok("G2.4 · lo ÚNICO que cambia entre los dos llm_comun es la regla B (el nombre nuevo DICC_C2 y valida_c2), y los dos caen FUERA del cierre "
   "de C3 (50 nombres, el mismo en los dos); nada de fuera del cierre lo contamina (_contamina) en ninguno de los dos",
   cambian == ["DICC_C2", "valida_c2"] and Cv == Cd and len(Cv) == 50 and not (set(cambian) & Cd)
   and PR._contamina(Tv, topv, Cv, "C3") == [] and PR._contamina(Td, topd, Cd, "C3") == [], (cambian, len(Cv), len(Cd)))
ok("G2.5 · la regla B, en el llm_comun desplegado: DICC_C2 son los doce nombres del diccionario de datos del prompt (los nueve de VARS_C2 "
   "más id, success y failure_category), una tupla, y sólo la lee valida_c2",
   "DICC_C2 = (\"id\", \"est_d\", \"est_l\", \"est_theta\", \"cov_xx\", \"cov_xy\", \"cov_yy\", \"cov_yawyaw\", \"left_clearance\",\n"
   "           \"right_clearance\", \"success\", \"failure_category\")" in sd and sd.count("DICC_C2") == 2
   and sd.count("if v not in DICC_C2:") == 1 and sd.count("if v not in VARS_C2:") == 0 and sv.count("if v not in VARS_C2:") == 1
   and "DICC_C2" not in sv, sd.count("DICC_C2"))

# ------------------------------------------------------------------------------------------------ G3 · los históricos
FR = AC.FALLIDAS_REVISADAS
ok("G3.0 · FALLIDAS_REVISADAS lleva las dos fallidas, las dos SUSTITUIDAS, cada una con su regla anterior, su autorización y SU MODELO: la "
   "C3 de gpt-oss (141ace07…) y la C2 de Kimi K2.5 (ced7f602…)",
   sorted(FR) == ["C2", "C3"] and FR["C2"]["sha256"] == C2_FALLIDA and FR["C3"]["sha256"].startswith("141ace07")
   and all(all(FR[c]["sustituida"].get(k) for k in ("por", "autorizacion", "regla_anterior", "modelo")) for c in FR)
   and FR["C3"]["sustituida"]["modelo"].startswith("gpt-oss") and FR["C2"]["sustituida"]["modelo"].startswith("Kimi K2.5")
   and "regla B" in FR["C2"]["sustituida"]["por"] and "c120050e" in FR["C2"]["sustituida"]["por"] and "a0ad764a" in FR["C3"]["sustituida"]["por"]
   and "admito tu propuesta, pero el tope son 40 $, no mas," in FR["C2"]["sustituida"]["autorizacion"], {c: FR[c]["sustituida"] for c in FR})
with tempfile.TemporaryDirectory(prefix="r24h_") as T:
    A_ = dict(_dir=T, historicas={})
    for c, src in (("C2", F["ESC_C2"]), ("C3", F["ESC"])):
        d = os.path.join(T, "ESCALERA_%s.json" % c)
        open(d, "wb").write(open(src, "rb").read())                    # copia byte a byte; no se imprime
        info, mot = AC.veredicto_fallida(c, d)
        A_["historicas"][c] = dict(escalera=d, sustituida=FR[c]["sustituida"], **(info or {}))
        A_.setdefault("_mot", {})[c] = (info, mot)
    i2, m2 = A_["_mot"]["C2"]; i3, m3 = A_["_mot"]["C3"]
    ok("G3.1 · el ESCALERA real de la C2 de Kimi K2.5 (copia byte a byte) es EL veredicto revisado: sha ced7f602…, FALLIDA de C2, no "
       "sintético, con el motivo fijado («sin consenso 8 de 10 (3 salidas válidas < 8)»); y el de la C3 de gpt-oss sigue valiendo",
       m2 == [] and i2["sha256"] == C2_FALLIDA and i2["veredicto"] == "FALLIDA" and i2["condicion"] == "C2" and i2["motivo"] == FR["C2"]["motivo"]
       and "3 salidas válidas < 8" in i2["motivo"] and m3 == [] and i3["motivo"] == FR["C3"]["motivo"], (m2, i2, m3))
    iv2, iv3 = AC.invalidas_de_fallida(A_, "C2"), AC.invalidas_de_fallida(A_, "C3")
    ok("G3.2 · las no válidas de la C2 fallida, por RECUENTO DE CÓDIGOS (sin abrir respuestas): 7 de 10 (llamadas 1, 3 y 6–10), las siete "
       "VARIABLE_NO_ADMITIDA, y casan con el ESCALERA; las de la C3 de gpt-oss, las de siempre (3 EXPANSION_NO_SOPORTADA y 1 ESQUEMA)",
       iv2.get("n") == 10 and iv2.get("validas") == 3 and iv2.get("invalidas") == [1, 3, 6, 7, 8, 9, 10]
       and iv2.get("por_codigo") == {"VARIABLE_NO_ADMITIDA": 7} and iv2.get("casa") is True and "INFORME_K25.md" in iv2.get("fuente", "")
       and iv3.get("por_codigo") == {"EXPANSION_NO_SOPORTADA": 3, "ESQUEMA": 1} and iv3.get("casa") is True, (iv2, iv3))
    ok("G3.3 · el ESCALERA de la C2 fallida no vale como fallida de C3, ni el de la C3 como fallida de C2",
       AC.veredicto_fallida("C3", os.path.join(T, "ESCALERA_C2.json"))[1] and AC.veredicto_fallida("C2", os.path.join(T, "ESCALERA_C3.json"))[1], "")
PS = AC.POLITICAS_SUSTITUIDAS_EVAL
base = dict(politicas_sustituidas=copy.deepcopy(PS), corridas={"C2": dict(politica_sha256=C2_K25), "C3": dict(politica_sha256=C3_K25)})
otra = copy.deepcopy(base); otra["politicas_sustituidas"][0]["motivo"] += " "
vuelve = copy.deepcopy(base); vuelve["corridas"]["C2"]["politica_sha256"] = C2_OSS
ok("G3.4 · comprueba_politicas_sustituidas: iguales por valor → nada; un espacio de más → lo dice; sin el bloque → lo dice; y una política "
   "sustituida que vuelve como política del acta → lo dice",
   AC.comprueba_politicas_sustituidas(base) == [] and AC.comprueba_politicas_sustituidas(otra) and AC.comprueba_politicas_sustituidas({})
   and any("es una política de este acta" in x for x in AC.comprueba_politicas_sustituidas(vuelve)),
   (AC.comprueba_politicas_sustituidas(otra), AC.comprueba_politicas_sustituidas(vuelve)))

# ------------------------------------------------------------------------------------------------ G4 · los papeles
DM = AC.DOCUMENTOS_MODELO_EVAL
ok("G4.0 · DOCUMENTOS_MODELO_EVAL: los seis papeles del modelo externo y de la regla B, y su sha es el de los ficheros en disco",
   sorted(DM) == sorted(F["DOCS"]) and all(sha(F["DOCS"][n]) == DM[n] for n in DM), {n: (sha(F["DOCS"][n]) or "NO ESTÁ")[:16] for n in DM})
esc = {}
for n, c in sorted(AC.ESCALERAS_MODELO.items()):
    J = json.load(open(F["DOCS"][n], encoding="utf-8")) if os.path.isfile(F["DOCS"][n]) else {}
    esc[c] = dict(veredicto=J.get("veredicto"), condicion=J.get("condicion"), sintetica=J.get("prueba_sintetica"),
                  vigente=(J.get("vigente") or {}).get("sha256"), politica=(J.get("vigente") or {}).get("politica"), escalon=(J.get("vigente") or {}).get("escalon"))
ok("G4.1 · las dos escaleras nuevas (leídos sólo veredicto, condición y «vigente»): OK, de su condición, no sintéticas, en E0, y señalan "
   "las políticas de POLITICAS_LLM_EVAL",
   AC.ESCALERAS_MODELO == {"ESCALERA_C2.json": "C2", "ESCALERA_C3.json": "C3"}
   and all(esc[c]["veredicto"] == "OK" and esc[c]["condicion"] == c and esc[c]["sintetica"] is False and esc[c]["escalon"] == "E0"
           and esc[c]["vigente"] == AC.POLITICAS_LLM_EVAL[c] and esc[c]["politica"] == "politica_consenso_%s.json" % c for c in ("C2", "C3")), esc)
ok("G4.2 · los tres papeles de la regla A siguen por valor con los sha de siempre; la desviación, vigente; el informe y la escalera de "
   "entonces (de la corrida de gpt-oss), SÓLO HISTÓRICOS",
   AC.DOCUMENTOS_C3_REGLA_A == {"DESVIACION_RECORTE_C3.md": "72e479b60bb32b2caa96c3287da1bce4a1e2d5454c7b1c03dafd48953d7db3e7",
                                "INFORME_C3_RECORTE.md": "b2dd22ca2149f179a97ab5c692acbc827a293a47a2a373ecf3159710aea94b06",
                                "ESCALERA_C3.json": "ef3ec202501606fc4cfc65eb91e01df02aa3af4a01fd564f6fc6a58cbdb89d4e"}
   and AC.DOCUMENTOS_C3_SOLO_HISTORICOS == ("INFORME_C3_RECORTE.md", "ESCALERA_C3.json")
   and "ef3ec202…9d4e" in PS[1]["construida"], AC.DOCUMENTOS_C3_REGLA_A)

# ------------------------------------------------------------------------------------------------ G5 · las decisiones literales
lit = open(F["DEC"], encoding="utf-8").read()
corte = lit.find("\nDecisiones del cambio de modelo externo")
pre = lit[:corte] if corte > 0 else ""
ok("G5.0 · el fichero literal mide 5d85a41f…9c74 y rt/acta y rt/metricas lo fijan igual; lo de ANTES no ha cambiado ni una letra: su "
   "principio, hasta la sección nueva, tiene el sha de la ronda 23 (c92927b7…48a3)",
   sha(F["DEC"]) == DEC_SHA24 == AC.DECISIONES_LITERAL["sha256"] == ME.DECISIONES_LITERAL_SHA
   and hashlib.sha256(pre.encode("utf-8")).hexdigest() == DEC_SHA23, (sha(F["DEC"]), hashlib.sha256(pre.encode("utf-8")).hexdigest()))
nuevas = [l[2:] for l in lit[corte:].splitlines() if l.startswith("- ")]
P = AC.POSTERIORES_EVAL; PN = P[7:]
ok("G5.1 · las siete viñetas de la sección nueva son, letra por letra y en orden, el «texto» de K1…K6 y RB; las siete de antes siguen "
   "delante, iguales", [d["id"] for d in P] == ["RA", "I174", "L131", "D1", "D2", "D3", "D3′", "K1", "K2", "K3", "K4", "K5", "K6", "RB"]
   and len(nuevas) == 7 and [d["texto"] for d in PN] == nuevas, [(d["id"], d["texto"] == v) for d, v in zip(PN, nuevas)])
citas = ["«the C2, C2.5 and C3 are expected to be better than B1. If C2 behave like B1, it means the external LLM of C2 is useless. While C2.5 "
         "and C3 are both expected to be close to 100% success, because they remember how to repeat the success in their own respective way. "
         "In case we are far less than 100%, it means that the crossing success is not stable.»",
         "«yes, we need use same external LLM for C2, C2.5 and C3 for fair»", "«i will ditch gpt oss and try something better»",
         "«probamos con k2.5»", "«Sí: si la sonda de K2.5 pasa, lanza la primera tanda de C2 y la de C3.»",
         "«Sí: sube el tope a 30 $, lanza la segunda tanda de C2 y mira sólo los motivos de los dos rechazos.»",
         "«admito tu propuesta, pero el tope son 40 $, no mas,»"]
cab = ["Renxi, WhatsApp, 28-nov-2026 14:27:35: ", "Renxi, WhatsApp, 28-nov-2026 14:28:32: ", "Adrián a Renxi, WhatsApp, 28-nov-2026 14:28:58: ",
       "Adrián, chat, 28-nov-2026 19:38: ", "Adrián, chat, 28-nov-2026 19:39:46: ", "Adrián, chat, 28-nov-2026 21:53: ", "Adrián, chat, 28-nov-2026 22:33: "]
ok("G5.2 · cada una lleva quién, por dónde y cuándo, y su cita entre comillas angulares tal como la dio el encargo de la ronda 24 (las seis "
   "primeras son SÓLO eso; la de las 22:33 lleva detrás «(la propuesta: regla B, C2 con llamadas nuevas, recuento de las diez viejas, tope 40 $).»)",
   all(d["texto"] == c + q for d, c, q in list(zip(PN, cab, citas))[:6])
   and PN[6]["texto"] == cab[6] + citas[6] + " (la propuesta: regla B, C2 con llamadas nuevas, recuento de las diez viejas, tope 40 $).",
   [(d["id"], d["texto"][:70]) for d in PN])
ok("G5.3 · quién decide cada una, en «autor» (K1 y K2, Renxi; las demás, Adrián), y la fuente de las siete nombra el fichero con su sha y "
   "dice que la sección la añadió el agente de la ronda 24 con el texto de su encargo, sin abrir el ancla ni WhatsApp",
   [d["autor"].split(" ")[0] for d in PN] == ["Renxi", "Renxi", "Adrián", "Adrián", "Adrián", "Adrián", "Adrián"]
   and all(DEC_SHA24 in d["fuente"] and "añadida al fichero por el agente de la ronda 24" in d["fuente"] and "no abrió el ancla ni WhatsApp" in d["fuente"] for d in PN)
   and all(DEC_SHA24 in d["fuente"] for d in AC.DECISIONES_EVAL + P), PN[0]["fuente"])
ok("G5.4 · la nota «C2.5 no usa modelo externo: «same external LLM» se aplica a C2 y C3» está en el fichero como nota del encargo (no es una "
   "viñeta ni una cita) y en K2 («en_el_codigo») como tal",
   "Nota del encargo de la ronda 24, que no es cita de nadie: C2.5 no usa modelo externo: «same external LLM» se aplica a C2 y C3." in lit
   and "no es cita de Renxi" in PN[1]["en_el_codigo"] and "C2.5 no usa modelo externo" in PN[1]["en_el_codigo"], PN[1]["en_el_codigo"])
A = dict(decisiones_posteriores=copy.deepcopy(P)); B = dict(decisiones_posteriores=copy.deepcopy(P)); B["decisiones_posteriores"][8]["texto"] += " "
ok("G5.5 · comprueba_posteriores: las catorce iguales → nada; un espacio de más en K2 → lo dice; con sólo las siete de antes → lo dice",
   AC.comprueba_posteriores(A) == [] and "K2" in (AC.comprueba_posteriores(B) or [""])[0]
   and AC.comprueba_posteriores(dict(decisiones_posteriores=copy.deepcopy(P[:7]))), AC.comprueba_posteriores(B))

# ------------------------------------------------------------------------------------------------ G6 · el modelo, por valor, y los textos
MX = AC.MODELO_EXTERNO_EVAL
ok("G6.0 · MODELO_EXTERNO_EVAL: Kimi K2.5 de Amazon Bedrock (moonshotai.kimi-k2.5) por bedrock-mantle, us-east-1, configuración «pleno» "
   "a3b62a18…fa27, en C2 y C3; C2.5 y B1 sin modelo externo; regla B en C2 y regla A en C3; gpt-oss, lo de antes; y dice que el esquema "
   "descriptivo de C2 no se ha actualizado",
   MX["modelo"] == "moonshotai.kimi-k2.5" and MX["proveedor"] == "Amazon Bedrock" and MX["punto"] == "bedrock-mantle" and MX["region"] == "us-east-1"
   and MX["configuracion"] == "pleno" and MX["config_base_sha256"] == PLENO and MX["condiciones"] == ["C2", "C3"]
   and MX["sin_modelo_externo"] == ["B1", "C2.5"] and MX["reglas"]["C2"].startswith("regla B") and MX["reglas"]["C3"].startswith("regla A")
   and "c2_politica.schema.json NO se ha actualizado" in MX["reglas"]["C2"] and "gpt-oss" in MX["anterior"], MX)
t_ok = dict(config_base_sha256=PLENO, modelos_devueltos=["moonshotai.kimi-k2.5"])
Aok = dict(modelo_externo=copy.deepcopy(MX), politicas={"B1": [], "C2": ["x"], "C2.5": ["y"], "C3": ["z"]},
           corridas={"C2": dict(tandas=[dict(t_ok)]), "C3": dict(tandas=[dict(t_ok)])})
def con(f):
    J = copy.deepcopy(Aok); f(J); return AC.comprueba_modelo_externo(J)
ok("G6.1 · comprueba_modelo_externo («same external LLM»): C2 y C3 con ese modelo y esa configuración → nada; otra configuración en una "
   "tanda de C3 → lo dice; otro modelo devuelto en C2 → lo dice; dos modelos en una tanda → lo dice; una tanda de dos buena y otra no → lo "
   "dice; sin tandas → lo dice; el bloque cambiado o ausente → lo dice",
   AC.comprueba_modelo_externo(Aok) == []
   and any("C3: la tanda 1 se hizo con la configuración" in x for x in con(lambda J: J["corridas"]["C3"]["tandas"][0].update(config_base_sha256="0" * 64)))
   and any("C2: la tanda 1 devolvió los modelos" in x for x in con(lambda J: J["corridas"]["C2"]["tandas"][0].update(modelos_devueltos=["gpt-oss:120b"])))
   and con(lambda J: J["corridas"]["C2"]["tandas"][0].update(modelos_devueltos=["moonshotai.kimi-k2.5", "otro"]))
   and any("C2: la tanda 2" in x for x in con(lambda J: J["corridas"]["C2"]["tandas"].append(dict(t_ok, config_base_sha256="1" * 64))))
   and any("no apunta las tandas" in x for x in con(lambda J: J["corridas"]["C3"].update(tandas=[])))
   and con(lambda J: J["modelo_externo"].update(modelo="otro")) and con(lambda J: J.pop("modelo_externo")), "")
PRt = open(F["PROC"], encoding="utf-8").read(); LIt = open(F["LISTO"], encoding="utf-8").read()
b5 = next((b for b in re.findall(r"```bash\n(.*?)```", PRt, re.S) if "escribe_acta.py --salida $ACTA --tipo evaluacion" in b), "")
ok("G6.2 · el bloque del paso 5 del procedimiento: C2 y C3 de $K (c2c3_mantle/kimi-k2.5/real), --historica de las DOS, --llm-comun-validada "
   "de C3 con el llm_comun de antes, los seis --documento-modelo, los tres --documento-c3 y --llm-comun-sha 91ef27af…; ninguna política "
   "de c2c3_local ni --llm-comun-validada C2",
   "K=$MT/kimi-k2.5/real" in PRt and "MT=$V/c2c3_mantle" in PRt
   and "--politica C2=$K/C2/corridas/C2_E0/politica_consenso_C2.json" in b5 and "--politica C3=$K/C3/corridas/C3_E0/politica_consenso_C3.json" in b5
   and "--historica C2=$K/C2/escalera_C2_E1/ESCALERA_C2.json" in b5 and "--historica C3=$L/real/C3/escalera_C3_E1/ESCALERA_C3.json" in b5
   and "--llm-comun-validada C3=$A/llm/llm_comun.py.antes_20261128r" in b5 and "--llm-comun-validada C2" not in b5
   and b5.count("--documento-modelo ") == 6 and b5.count("--documento-c3 ") == 3 and ("--llm-comun-sha " + V_DESPL) in b5
   and "--politica C2=$L" not in b5 and "--politica C3=$L" not in b5 and V_ANTES not in b5
   and all(("--documento-modelo $" in b5 and n in b5) for n in DM), b5[-900:])
ok("G6.3 · el procedimiento dice la verdad de hoy: Kimi K2.5 de Amazon Bedrock por bedrock-mantle con la configuración «pleno» a3b62a18… "
   "en C2 y C3; regla A en C3 y regla B en C2; gpt-oss sólo como historia; el esquema descriptivo de C2 sin actualizar; y que las "
   "siete viñetas nuevas no las copió del ancla el agente principal",
   all(x in PRt for x in ("Kimi K2.5 de Amazon Bedrock", "`moonshotai.kimi-k2.5`", "bedrock-mantle", "`a3b62a18…fa27`", "**C3 lleva la regla A**",
                          "**C2 la regla B**", "**gpt-oss, sólo como historia**", "`llm/esquemas/c2_politica.schema.json` no se ha\nactualizado con la regla B",
                          "no las copió del ancla el agente principal", "`5d85a41f…9c74`", "**[P RB]**", "**[P K2]**"))
   and "--c2 $K/C2/corridas/C2_E0/politica_consenso_C2.json" in PRt and "--c3 $K/C3/corridas/C3_E0/politica_consenso_C3.json" in PRt
   and "__ESTADO" not in PRt, [x for x in ("Kimi K2.5 de Amazon Bedrock", "**C2 la regla B**", "__ESTADO") if (x in PRt) != (x != "__ESTADO")])
ok("G6.4 · RUNTIME_LISTO.md tiene el bloque «Al día … ronda 24» con el modelo, la configuración, las dos reglas, gpt-oss como historia, el "
   "esquema sin actualizar y la duración medida en el ensayo general de esta ronda",
   "ronda 24" in LIt and all(x in LIt for x in ("Kimi K2.5", "bedrock-mantle", "a3b62a18…fa27", "regla B", "regla A", "gpt-oss", "c2_politica.schema.json",
                                                "RONDA24.md")), [x for x in ("Kimi K2.5", "bedrock-mantle", "a3b62a18…fa27", "c2_politica.schema.json", "RONDA24.md") if x not in LIt])

# ------------------------------------------------------------------------------------------------ EV / N · en el mundo de evaluación inventado
with tempfile.TemporaryDirectory(prefix="r24e_") as T:
    W = E15.mundo_eval(os.path.realpath(T), F, "e24"); W["py"] = sys.executable; td, D = W["td"], W["D"]
    cambiados = E15.marca_mundo(W)
    rc, o, e, a, s = E15.escribe_eval(W, F, "acta_e24.json")
    Aj = json.load(open(a, encoding="utf-8")) if s else {}
    ok("EV24.0 · escribe_acta --tipo evaluacion en el mundo inventado (su modelo y sus papeles, declarados en SU rt/acta.py: %s): rc 0; el "
       "acta lleva «modelo_externo» y «politicas_sustituidas» por valor, los seis «documentos_modelo», los dos históricos (C2 y C3) y la "
       "validación declarada sólo de C3" % sorted(x for x in cambiados if "MODELO" in x),
       rc == 0 and bool(s) and sorted(Aj.get("historicas") or {}) == ["C2", "C3"] and sorted(Aj.get("documentos_modelo") or {}) == sorted(DM)
       and Aj.get("politicas_sustituidas") == PS and (Aj.get("modelo_externo") or {}).get("modelo") == E15.MODELO_INVENTADO
       and (Aj.get("modelo_externo") or {}).get("nombre") == MX["nombre"] and sorted(Aj.get("llm_comun_validacion") or {}) == ["C3"]
       and Aj["historicas"]["C2"]["sha256"] == C2_FALLIDA and Aj["historicas"]["C2"]["sustituida"] == FR["C2"]["sustituida"], E13.ult(e, 700))
    if s:
        rc2, o2, e2 = E15.py_en(W, "from rt import acta as AC\nA = AC.lee(sys.argv[1], sys.argv[2])\nprint(len(AC.comprueba_evaluacion(A)))\n"
                                   "print(AC.resumen(A))", a, s)
        ok("EV24.1 · rt/acta.lee del mundo la acepta y el resumen dice el modelo («MODELO EXTERNO de C2 y C3: Kimi K2.5 (Bedrock) …  = fijado»), "
           "la regla de cada una, que las tandas de C2 y de C3 son de ese modelo y esa configuración, las POLÍTICAS SUSTITUIDAS de gpt-oss, "
           "los dos REGISTROS HISTÓRICOS con el modelo de cada corrida, los papeles (uno vigente y dos sólo históricos de la regla A; los "
           "seis del modelo) y el llm_comun fijado",
           rc2 == 0 and o2.splitlines()[0] == "0" and "MODELO EXTERNO de C2 y C3: Kimi K2.5 (Bedrock)" in o2 and "= fijado (MODELO_EXTERNO_EVAL)" in o2
           and "C2: sus tandas se hicieron con ese modelo y esa configuración" in o2 and "C3: sus tandas se hicieron con ese modelo y esa configuración" in o2
           and "C2: regla B" in o2 and "C3: regla A" in o2 and "sin modelo externo: B1, C2.5" in o2
           and "POLÍTICAS SUSTITUIDAS (se construyeron bien con otro modelo; historia, NO son condición)" in o2 and C2_OSS in o2 and C3_OSS in o2
           and "C2 · REGISTRO HISTÓRICO (regla anterior; NO es condición)" in o2 and "C3 · REGISTRO HISTÓRICO (regla anterior; NO es condición)" in o2
           and "modelo de aquella corrida: Kimi K2.5" in o2 and "modelo de aquella corrida: gpt-oss" in o2
           and "regla A de C3 · DESVIACION_RECORTE_C3.md" in o2 and "· VIGENTE (define la regla A)" in o2 and o2.count("· SÓLO HISTÓRICO (de la corrida de gpt-oss)") == 2
           and o2.count("modelo externo y regla B · ") == 6 and "la escalera de C2 (OK; señala su política del acta)" in o2
           and "= fijado (LLM_COMUN_EVAL, la regla B de C2)" in o2 and "(K2) Renxi 2026-11-28 14:28:32 (WhatsApp) · el mismo modelo externo:" in o2
           and "(RB) Adrián 2026-11-28 22:33 (chat) · regla B de C2:" in o2,
           (E13.ult(e2, 400), [x for x in ("= fijado (MODELO_EXTERNO_EVAL)", "C2: sus tandas se hicieron con ese modelo y esa configuración",
                                           "C2: regla B", "C3: regla A", "sin modelo externo: B1, C2.5", C2_OSS, C3_OSS, "modelo de aquella corrida: Kimi K2.5",
                                           "modelo de aquella corrida: gpt-oss", "· VIGENTE (define la regla A)", "la escalera de C2 (OK; señala su política del acta)",
                                           "= fijado (LLM_COMUN_EVAL, la regla B de C2)", "(K2) Renxi 2026-11-28 14:28:32 (WhatsApp) · el mismo modelo externo:",
                                           "(RB) Adrián 2026-11-28 22:33 (chat) · regla B de C2:") if x not in o2],
            o2.count("· SÓLO HISTÓRICO (de la corrida de gpt-oss)"), o2.count("modelo externo y regla B · ")))
    # ---------------------------------------------------------------- N · lo que tiene que parar (escribe_acta)
    esc2 = next(x for x in W["docs_m"] if x.endswith("ESCALERA_C2.json")); antes = os.path.join(td, "llm", E15.ANTES)
    casos = [("N24.1 · sin --historica C2 → PARA (la C2 de la regla anterior es registro histórico declarado)",
              dict(quita=(("--historica", "C2=" + W["hist2"]),)), "hace falta --historica C2"),
             ("N24.2 · sin uno de los seis --documento-modelo → PARA", dict(quita=(("--documento-modelo", W["docs_m"][0]),)), "hacen falta --documento-modelo"),
             ("N24.3 · --llm-comun-validada C2 (se validó con el desplegado) → PARA: no hace falta y no se admite",
              dict(mas=("--llm-comun-validada", "C2=" + antes)), "no hace falta (y no se admite)"),
             ("N24.4 · --fallida C2 en una evaluación (la de la regla anterior) → PARA: está sustituida",
              dict(quita=(("--politica", "C2=" + W["pol2"]), ("--prep", "C2=" + W["P2"]),
                          ("--mensajes-sha", "C2=" + E15.sha(os.path.join(W["P2"], "mensajes.json"))), ("--historica", "C2=" + W["hist2"])),
                   mas=("--fallida", "C2=" + W["hist2"])), "SUSTITUIDA"),
             ("N24.5 · el ESCALERA de la C3 fallida como --historica C2 → PARA: no es el veredicto revisado de C2",
              dict(cambia={("--historica", "C2=" + W["hist2"]): "C2=" + W["hist"]}), "no está probada")]
    for i, (nom, kw, frase) in enumerate(casos):
        rcn, on, en, an, sn = E15.escribe_eval(W, F, "acta_e24_n%d.json" % i, **kw)
        ok(nom, rcn != 0 and sn is None and frase in en and not os.path.exists(an), E13.ult(en, 400))
    b0 = open(esc2, "rb").read(); J2 = json.loads(b0); J2["vigente"]["sha256"] = E15.sha(W["pol3"])
    open(esc2, "w", encoding="utf-8").write(json.dumps(J2, indent=1, ensure_ascii=False) + "\n")
    E15.py_en(W, "pass")                                                # (nada: el rt/acta.py del mundo ya lleva el sha de antes de esta escalera)
    rcn, on, en, an, sn = E15.escribe_eval(W, F, "acta_e24_esc.json")
    open(esc2, "wb").write(b0)
    ok("N24.6 · la escalera nueva de C2 cambiada después (otro sha) → PARA: no tiene el sha fijado", rcn != 0 and sn is None
       and "--documento-modelo" in en and "no tiene el sha fijado" in en and not os.path.exists(an), E13.ult(en, 400))
    # ---------------------------------------------------------------- N · el acta cambiada a mano: ninguna puerta la acepta
    LEE = ("from rt import acta as AC\ntry:\n    AC.lee(sys.argv[1], sys.argv[2]); print('ACEPTADA')\nexcept AC.Rechazo as e:\n    print('RECHAZO', e)")
    def cambiada(nom, f, frase):
        J = json.load(open(a, encoding="utf-8")); f(J); am = os.path.join(td, "actas", "acta_e24_mod.json")
        json.dump(J, open(am, "w"), indent=1, ensure_ascii=False)
        rcm, om, em = E15.py_en(W, LEE, am, E15.sha(am)); os.remove(am)
        ok(nom, rcm == 0 and om.startswith("RECHAZO") and frase in om, (om[:500], E13.ult(em, 200)))
    if s:
        cambiada("N24.7 · el acta con OTRO modelo devuelto en la tanda de C2 → lee() la rechaza («modelo externo: C2: la tanda 1 devolvió …»)",
                 lambda J: J["corridas"]["C2"]["tandas"][0].update(modelos_devueltos=["otro-modelo"]), "modelo externo: C2: la tanda 1 devolvió los modelos")
        cambiada("N24.8 · el acta con OTRA configuración en la tanda de C3 que en la de C2 → lee() la rechaza (no es el mismo modelo externo "
                 "con la misma configuración)", lambda J: J["corridas"]["C3"]["tandas"][0].update(config_base_sha256="0" * 64),
                 "modelo externo: C3: la tanda 1 se hizo con la configuración")
        cambiada("N24.9 · el acta sin «modelo_externo» → lee() la rechaza", lambda J: J.pop("modelo_externo"), "el acta no lleva «modelo_externo»")
        cambiada("N24.10 · el acta sin «politicas_sustituidas» → lee() la rechaza", lambda J: J.pop("politicas_sustituidas"),
                 "sustituidas por el cambio de modelo: el acta no lleva «politicas_sustituidas»")
        cambiada("N24.11 · el acta sin «documentos_modelo» → lee() la rechaza", lambda J: J.pop("documentos_modelo"), "papeles del modelo externo:")
        cambiada("N24.12 · el acta sin el histórico de C2 → lee() la rechaza", lambda J: J["historicas"].pop("C2"),
                 "C2: falta el registro histórico de la fallida de la regla anterior")
        cambiada("N24.13 · el acta con otro llm_comun desplegado apuntado → lee() la rechaza (LLM_COMUN_EVAL)",
                 lambda J: J["llm_comun"].update(sha256=V_ANTES), "no es el fijado por valor (LLM_COMUN_EVAL")
        cambiada("N24.14 · el acta con la escalera nueva de C3 apuntada con otro sha → lee() la rechaza",
                 lambda J: J["documentos_modelo"]["ESCALERA_C3.json"].update(sha256="0" * 64), "papeles del modelo externo: ESCALERA_C3.json")
    # ---------------------------------------------------------------- el rt/acta.py DE VERDAD con el acta del mundo: el modelo inventado NO pasa
    if s:
        import subprocess
        o6 = subprocess.run([sys.executable, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); from rt import acta as AC\n"
                             "A = json.load(open(sys.argv[2])); A['_dir'] = sys.argv[3]; A['_ruta'] = sys.argv[2]; A['_sha'] = 'x'\n"
                             "print(json.dumps(AC.comprueba_evaluacion(A), ensure_ascii=False))", F["RT"], a, os.path.dirname(a)],
                            capture_output=True, text=True, env=E13.ENV)
        mot = json.loads(o6.stdout.strip().splitlines()[-1]) if o6.returncode == 0 and o6.stdout.strip() else ["(no corre) " + o6.stderr[-200:]]
        ok("EV24.M · el rt/acta.py DE VERDAD rechaza el acta del mundo también por el modelo: el bloque no es el fijado, las tandas de C2 y de "
           "C3 no son de moonshotai.kimi-k2.5 ni de la configuración «pleno», y los papeles no tienen el sha fijado",
           any("«modelo_externo» no es el fijado por valor" in x for x in mot) and any("modelo externo: C2: la tanda 1" in x for x in mot)
           and any("modelo externo: C3: la tanda 1" in x for x in mot) and any("papeles del modelo externo:" in x for x in mot)
           and not any("sustituidas por el cambio de modelo" in x for x in mot), [x[:110] for x in mot if "modelo" in x])

# ------------------------------------------------------------------------------------------------ el informe (su texto)
I0 = dict(acta_sha256="0" * 64, acta_tipo="prueba", congelado_sha256="1" * 64, informe_sha256="2" * 64, metricas_sha256="3" * 64, acta_py_sha256="4" * 64,
          lista_blanca_n=0, revisados=dict(motivo="(prueba del texto)"), conjunto_sha256="5" * 64, politicas=["B1", "C2", "C2.5", "C3"], maquinas=["gpuedge"],
          procedencias=[], interprete={}, resultado=dict(ensayos=0),   # sin «comunes»: texto() para ahí, después de lo que se mira
          posteriores=copy.deepcopy(P), modelo_externo=dict(copy.deepcopy(MX), corridas={"C2": [], "C3": ["la tanda 1 devolvió los modelos ['x'] y el fijado es moonshotai.kimi-k2.5"]}),
          politicas_sustituidas=copy.deepcopy(PS),
          historicas={c: dict(veredicto="FALLIDA", sha256=FR[c]["sha256"], motivo=FR[c]["motivo"], sustituida=FR[c]["sustituida"], invalidas={}) for c in FR})
# texto() construye una lista y sólo la une al final, y con este I de prueba (sin resultado) para en «comunes», DESPUÉS de lo que se mira:
# se ejecuta su fuente con la lista por fuera para leer lo ya escrito (no se toca informe_fase8.py; no se calcula nada)
lineas = []; err = ""
src = open(os.path.join(R, "informe_fase8.py"), encoding="utf-8").read()
assert src.count("def texto(I):\n    out = []; w = out.append;") == 1
ns = {"__name__": "informe_fase8_cap", "__file__": os.path.join(R, "informe_fase8.py"), "_CAPTURA": lineas}
try:
    exec(compile(src.replace("def texto(I):\n    out = []; w = out.append;", "def texto(I):\n    out = _CAPTURA; w = out.append;", 1),
                 "informe_fase8_cap", "exec"), ns)
    ns["texto"](I0)
except KeyError as ex:
    err = "KeyError: %s" % ex
t = "\n".join(lineas)
ok("I24.0 · el texto del informe: «MODELO EXTERNO de C2 y C3 (por valor en el acta): Kimi K2.5 (Bedrock) · moonshotai.kimi-k2.5 · Amazon "
   "Bedrock por bedrock-mantle (us-east-1) · configuración «pleno», sha a3b62a18…», la regla de cada una, las tandas de C2 (sí) y de C3 (NO, "
   "en este caso inventado), las dos «POLÍTICA SUSTITUIDA (historia; NO es condición ni entra en ninguna cuenta)», los dos registros "
   "históricos con el modelo de cada corrida, y K1 entre las decisiones posteriores",
   "MODELO EXTERNO de C2 y C3 (por valor en el acta): Kimi K2.5 (Bedrock) · moonshotai.kimi-k2.5 · Amazon Bedrock por bedrock-mantle (us-east-1) · "
   "configuración «pleno», sha " + PLENO in t and "      C2: regla B" in t and "      C3: regla A" in t
   and "      C2: sus tandas se hicieron con ese modelo y esa configuración" in t and "      C3: sus tandas NO son de ese modelo o de esa configuración" in t
   and t.count("POLÍTICA SUSTITUIDA (historia; NO es condición ni entra en ninguna cuenta)") == 2 and "C2 de gpt-oss · POLÍTICA SUSTITUIDA" in t
   and "C2 · REGISTRO HISTÓRICO" in t and "C3 · REGISTRO HISTÓRICO" in t and "modelo de aquella corrida: Kimi K2.5" in t
   and "modelo de aquella corrida: gpt-oss" in t and "(K1) Renxi 2026-11-28 14:27:35 (WhatsApp)" in t and "expected to be better than B1" in t
   and err == "KeyError: 'comunes'", (err, [l[:140] for l in t.splitlines() if "MODELO" in l or "SUSTITUIDA" in l or "HISTÓRICO" in l][:8]))

# ------------------------------------------------------------------------------------------------ K24
rec = {"lector_d4.py": sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K24.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol (no cambia en la ronda 24)", rec == AC.RECETA_EVAL,
   {k: (str(v)[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
