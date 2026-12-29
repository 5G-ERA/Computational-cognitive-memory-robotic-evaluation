#!/usr/bin/env python3
"""Sonda EN SECO de las PUERTAS del lanzador de mantle ante una segunda E0 de C2 con el alias kimi-k2.5 · 28-nov-2026.

No es el ensayo en seco de la casa (guiones/ensayo_seco_mantle.py escribe en kimi-k2.5/ensayo_seco_<fecha>/ y en
~/Documents/_agentes/mantle_c2c3_sint_2026-11-28/, fuera de regla_B: NO se ha ejecutado). Esto llama, una a una y sin
lanzar nada, a las funciones de comprobación del lanzador de verdad (guiones/corre_mantle.py, importado tal cual, con
-B para no escribir ningún .pyc junto a él) con entradas SINTÉTICAS:

  · sin red, sin con_bedrock.sh, sin servidor falso, sin modelo, sin Llavero;
  · no abre ninguna salida de un modelo ni la sonda real: de kimi-k2.5/real sólo hace stat de dos rutas (¿existe?);
  · lee, sin escribir: el lanzador (su ANCLA), VARIANTES.json, los sha de los guiones y del código anclado, tope.json y
    gasto.jsonl (el libro: motivos y sellos, no salidas) y el sha de prep_C2_v2/mensajes.json;
  · las autorizaciones de prueba se arman EN MEMORIA (no se deja en el disco nada con forma de autorización) y llevan
    la marca del ensayo («PRUEBA EN SECO»), que en real se rechaza;
  · escribe SÓLO bajo regla_B/ensayo_seco/: un árbol vacío de carpetas (arbol_puertas/), una escalera sintética y
    PUERTAS_resultado.json.

  /usr/bin/python3 -B sonda_puertas.py
"""
import contextlib, copy, importlib.util, io, json, re, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent                  # regla_B/ensayo_seco
RB = AQUI.parent
MANTLE = RB.parent
GUIONES = MANTLE / "guiones"
sys.path.insert(0, str(GUIONES))
import mantle_comun as MC  # noqa: E402
import corre_mantle as CM  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402
import presupuesto_mantle as PT  # noqa: E402
import escribe_ordenes_mantle as EO  # noqa: E402

ALIAS = "kimi-k2.5"
D = MC.dir_alias(ALIAS)
LANZA = D / ("lanza_%s.py" % ALIAS)
STAGING_LLM = RB / "staging" / "llm" / "llm_comun.py"
RES = []


def apunta(nombre, pasa, obtenido):
    RES.append({"prueba": nombre, "pasa": bool(pasa), "obtenido": obtenido})
    print(("PASA   " if pasa else "FALLA  ") + nombre)
    print("         → %s" % json.dumps(obtenido, ensure_ascii=False)[:900])


def intenta(fn, *a, **k):
    """Llama a una función del lanzador; si se niega (para() → sys.exit(3)), recoge el rc y lo que dijo."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            r = fn(*a, **k)
        return {"rc": 0, "devuelve": r if isinstance(r, (str, int, float, bool, type(None))) else str(r),
                "dice": err.getvalue().strip()}
    except SystemExit as e:
        return {"rc": e.code, "devuelve": None, "dice": err.getvalue().strip()}


def ancla_del_lanzador(ruta):
    spec = importlib.util.spec_from_file_location("lanzador_sonda_puertas", str(ruta))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)                           # no lanza nada: main() sólo corre con __main__
    return m.ANCLA


def main():
    hora0 = MC.hora()
    ancla = ancla_del_lanzador(LANZA)
    v = MC.lee_variantes(D)
    cfg = D / "config" / v["variantes"]["pleno"]["fichero"]
    h_cfg = v["variantes"]["pleno"]["sha256"]
    prep, h_msj = MC.PREPS["C2"]
    sha_vivo = MC.sha(MC.LLM_COMUN)

    # ------------------------------------------------------------------ 1 · anclas (¿fija el lanzador a llm_comun?)
    r = intenta(CM.comprueba_anclas, ancla, D, None)
    apunta("ANCLAS-1 · hoy, con el código vivo sin tocar, las anclas del lanzador de %s casan (devuelve el alias)" % ALIAS,
           r["rc"] == 0 and r["devuelve"] == ALIAS,
           dict(r, ancla_llm_comun=ancla["codigo"].get("llm_comun.py"), llm_comun_vivo=sha_vivo))
    apunta("ANCLAS-2 · el lanzador lleva FIJADO el sha de llm_comun.py y hoy es el del vivo",
           ancla["codigo"].get("llm_comun.py") == sha_vivo, {"codigo_anclado": ancla["codigo"]})
    if STAGING_LLM.is_file() and MC.sha(STAGING_LLM) != sha_vivo:
        original = CM.CODIGO_ANCLADO["llm_comun.py"]
        CM.CODIGO_ANCLADO["llm_comun.py"] = STAGING_LLM   # «como si» el fichero anclado tuviera ya la regla B (en memoria)
        try:
            r = intenta(CM.comprueba_anclas, ancla, D, None)
        finally:
            CM.CODIGO_ANCLADO["llm_comun.py"] = original
        apunta("ANCLAS-3 · con el llm_comun.py de la regla B (el de staging) en el sitio del anclado, el lanzador de HOY "
               "SE NIEGA (rc 3): tras aplicar la regla B hay que preparar otra vez",
               r["rc"] == 3 and "ha cambiado desde que se preparó" in r["dice"],
               dict(r, staging_sha256=MC.sha(STAGING_LLM)))
    else:
        apunta("ANCLAS-3 · (no aplicable: no hay staging/llm/llm_comun.py distinto del vivo)", False,
               {"staging": str(STAGING_LLM), "existe": STAGING_LLM.is_file()})
    a2 = copy.deepcopy(ancla)
    a2["codigo"]["llm_comun.py"] = "0" * 64
    r = intenta(CM.comprueba_anclas, a2, D, None)
    apunta("ANCLAS-4 · un lanzador que fijara OTRO sha para llm_comun.py se niega (rc 3)",
           r["rc"] == 3 and "llm_comun.py" in r["dice"], r)

    # ------------------------------------------------------------------ 2 · el paso y la carpeta de salida
    T = AQUI / "arbol_puertas"
    if T.exists():
        shutil.rmtree(T)                                  # sólo lo mío, bajo regla_B/ensayo_seco
    base_s = T / "real"
    (base_s / "C2" / "corridas" / "C2_E0").mkdir(parents=True)      # una E0 «ya hecha» (carpeta vacía, sintética)
    (base_s / "C2" / "corridas" / "C2_E1").mkdir(parents=True)
    ocupada = base_s / "C2" / "corridas" / "C2_E0"
    r = intenta(CM.paso_de, "llama", "C2", str(prep), None, str(ocupada))
    apunta("PASO-1 · «llama» con una carpeta llamada C2_E0 → paso E0", r["rc"] == 0 and r["devuelve"] == "E0", r)
    for nombre in ("C2_E0_reglaB", "C2_reglaB_E0", "C2_E0b"):
        r = intenta(CM.paso_de, "llama", "C2", str(prep), None, str(base_s / "C2" / "corridas" / nombre))
        apunta("PASO-2 · «llama» con una carpeta llamada %s → SE NIEGA (rc 3): E0 sólo va a C2_E0" % nombre,
               r["rc"] == 3 and "E0 va a una carpeta C2_E0" in r["dice"], r)
    r = intenta(CM.comprueba_salida, "llama", "C2", str(ocupada), base_s)
    apunta("SALIDA-1 · (árbol sintético) E0 a …/real/C2/corridas/C2_E0 cuando YA EXISTE → SE NIEGA (rc 3)",
           r["rc"] == 3 and "ya existe" in r["dice"], r)
    otra_raiz = base_s / "C2_reglaB" / "corridas" / "C2_E0"
    r = intenta(CM.comprueba_salida, "llama", "C2", str(otra_raiz), base_s)
    apunta("SALIDA-2 · (árbol sintético) E0 a …/real/C2_reglaB/corridas/C2_E0 (otra raíz) → SE NIEGA (rc 3)",
           r["rc"] == 3 and "va a" in r["dice"], r)
    fuera = AQUI / "arbol_puertas" / "otra_parte" / "C2_E0"
    r = intenta(CM.comprueba_salida, "llama", "C2", str(fuera), base_s)
    apunta("SALIDA-3 · (árbol sintético) E0 a una carpeta fuera de …/real/C2/corridas → SE NIEGA (rc 3)",
           r["rc"] == 3 and "va a" in r["dice"], r)
    # con el alias de verdad: sólo stat de dos rutas; las dos se niegan ANTES de mirar dentro de corridas/
    real = D / "real"
    r = intenta(CM.comprueba_salida, "llama", "C2", str(real / "C2" / "corridas" / "C2_E0"), real)
    apunta("SALIDA-4 · (alias de verdad, sólo stat) E0 de C2 a kimi-k2.5/real/C2/corridas/C2_E0 → SE NIEGA: ya existe",
           r["rc"] == 3 and "ya existe" in r["dice"], r)
    r = intenta(CM.comprueba_salida, "llama", "C2", str(real / "C2_reglaB" / "corridas" / "C2_E0"), real)
    apunta("SALIDA-5 · (alias de verdad, sólo stat) E0 de C2 a kimi-k2.5/real/C2_reglaB/corridas/C2_E0 → SE NIEGA: otra raíz",
           r["rc"] == 3 and "va a" in r["dice"], r)
    r = intenta(CM.comprueba_salida, "tanda2", "C2", str(real / "C2" / "corridas" / "C2_E1"), real)
    apunta("SALIDA-6 · (alias de verdad, sólo stat) E1 de C2 a kimi-k2.5/real/C2/corridas/C2_E1 → SE NIEGA: ya existe",
           r["rc"] == 3 and "ya existe" in r["dice"], r)
    # «apartar»: con la carpeta corridas/ de antes renombrada, la misma ruta pasa
    (base_s / "C2" / "corridas").rename(base_s / "C2" / "corridas_antes_reglaB")
    r = intenta(CM.comprueba_salida, "llama", "C2", str(ocupada), base_s)
    apunta("SALIDA-7 · (árbol sintético) tras renombrar corridas/ → corridas_antes_reglaB/, E0 a …/corridas/C2_E0 PASA",
           r["rc"] == 0, r)
    r = intenta(CM.comprueba_salida, "tanda2", "C2", str(base_s / "C2" / "corridas" / "C2_E1"), base_s)
    apunta("SALIDA-8 · (árbol sintético) y E1 a …/corridas/C2_E1 PASA", r["rc"] == 0, r)

    # ------------------------------------------------------------------ 3 · tanda2: qué pide de la escalera
    esc_dir = T / "escalera_sintetica_en_otra_carpeta"
    esc_dir.mkdir()
    esc = esc_dir / "ESCALERA_C2.json"
    base_esc = {"condicion": "C2", "prueba_sintetica": True, "nota": "SINTÉTICA (sonda_puertas.py): no es una escalera",
                "prep": {"mensajes_sha256": h_msj}, "pasos": []}
    esc.write_text(json.dumps(dict(base_esc, veredicto="PENDIENTE_E1", tanda=2), ensure_ascii=False) + "\n")
    r = intenta(CM.paso_de, "tanda2", "C2", str(prep), str(esc), str(base_s / "C2" / "corridas" / "C2_E1"))
    apunta("TANDA2-1 · una ESCALERA_C2.json en PENDIENTE_E1, en CUALQUIER carpeta, con el sha de mensajes.json de la "
           "preparación → paso E1 (no mira dónde está la escalera ni dónde está la E0)",
           r["rc"] == 0 and r["devuelve"] == "E1", r)
    r = intenta(CM.paso_de, "tanda2", "C2", str(prep), str(esc), str(base_s / "C2" / "corridas" / "C2_E1_reglaB"))
    apunta("TANDA2-2 · con PENDIENTE_E1, una carpeta que no se llame C2_E1 → SE NIEGA (rc 3)",
           r["rc"] == 3 and "E1 va a una carpeta C2_E1" in r["dice"], r)
    esc.write_text(json.dumps(dict(base_esc, veredicto="FALLIDA"), ensure_ascii=False) + "\n")
    r = intenta(CM.paso_de, "tanda2", "C2", str(prep), str(esc), str(base_s / "C2" / "corridas" / "C2_E1"))
    apunta("TANDA2-3 · con una escalera en FALLIDA (como la vieja de C2) → SE NIEGA (rc 3)",
           r["rc"] == 3 and "E1 sólo con PENDIENTE_E1" in r["dice"], r)
    esc.write_text(json.dumps(dict(base_esc, veredicto="PENDIENTE_E1", tanda=2, prep={"mensajes_sha256": "0" * 64}),
                              ensure_ascii=False) + "\n")
    r = intenta(CM.paso_de, "tanda2", "C2", str(prep), str(esc), str(base_s / "C2" / "corridas" / "C2_E1"))
    apunta("TANDA2-4 · con otra preparación (otro sha de mensajes.json) → SE NIEGA (rc 3)",
           r["rc"] == 3 and "mensajes.json no es el de la tanda 1" in r["dice"], r)

    # ------------------------------------------------------------------ 4 · la autorización: ¿hay «clave ya gastada»?
    filas = MC.filas_libro(MC.CB_REAL)                    # el libro real, sólo leído
    clave = MC.clave(ALIAS, "C2", "E0")
    gastadas_E0 = [i for i, x in enumerate(filas, 1) if ("Mantle · %s (" % ALIAS) in x and "· C2 · E0 ·" in x]
    modelo_linea = ("Modelo: %s en Amazon Bedrock por el punto bedrock-mantle (%s, %s; variante «pleno»: …) · config "
                    "sha256 %s" % (v["nombre"], v["modelo"], MC.REGION, h_cfg))

    def autorizacion(hora, clave_):
        return ("Sí de Adrián: «%s (no es un sí de Adrián) · sonda_puertas.py»\nHora: %s\nClave: %s\nPaso: …\n%s\n"
                % (MC.MARCA_ENSAYO, hora, clave_, modelo_linea)).encode("utf-8")

    nueva = autorizacion(MC.hora(), clave)
    ok_e, mot_e = CA.comprueba_datos(nueva, ALIAS, v["modelo"], "C2", "E0", h_cfg, ensayo=True)
    ok_r, mot_r = CA.comprueba_datos(nueva, ALIAS, v["modelo"], "C2", "E0", h_cfg, ensayo=False)
    motivo, h_aut, sello, inst = CM.uso(nueva, filas)
    apunta("AUT-1 · el libro real YA tiene una fila «Mantle · %s … C2 · E0» (la clave %s se usó una vez)" % (ALIAS, clave),
           len(gastadas_E0) == 1, {"filas_del_libro": len(filas), "filas_con_C2_E0_de_este_alias": gastadas_E0})
    apunta("AUT-2 · una autorización NUEVA (otro instante) con esa MISMA clave tiene la forma que pide el lanzador "
           "(comprueba_datos) y NO consta como usada en el libro real (uso → sin motivo): no hay registro de «clave "
           "gastada», sólo de sellos (instantes) y de sha",
           ok_e and motivo is None, {"comprueba_datos_ensayo": [ok_e, mot_e], "uso_motivo": motivo, "instante": inst,
                                     "sello": sello})
    apunta("AUT-3 · esa misma autorización de prueba, en REAL, se rechaza por llevar la marca del ensayo (no sirve para "
           "lanzar nada)", (not ok_r) and "ensayo en seco" in str(mot_r), {"comprueba_datos_real": [ok_r, mot_r]})
    inst_viejo = None
    for i in gastadas_E0:
        m = re.search(r"instante ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2})", filas[i - 1])
        inst_viejo = m.group(1) if m else None
    if inst_viejo:
        zona = MC.hora().split()[-1]
        motivo_v, _, _, _ = CM.uso(autorizacion("%s %s" % (inst_viejo, zona), clave), filas)
        apunta("AUT-4 · en cambio, una copia con el INSTANTE de la E0 ya lanzada (%s) consta como YA USADA" % inst_viejo,
               bool(motivo_v) and "YA USADA" in motivo_v, {"uso_motivo": motivo_v})
    otra = autorizacion(MC.hora(), MC.clave(ALIAS, "C2", "E1"))
    ok_o, mot_o = CA.comprueba_datos(otra, ALIAS, v["modelo"], "C2", "E0", h_cfg, ensayo=True)
    apunta("AUT-5 · una autorización con la clave de E1 no vale para E0", (not ok_o) and "no es de este paso" in str(mot_o),
           {"comprueba_datos": [ok_o, mot_o]})
    ok_c, mot_c = CA.comprueba_datos(nueva, ALIAS, v["modelo"], "C2", "E0", "0" * 64, ensayo=True)
    apunta("AUT-6 · ni para otra configuración (otro sha en la orden)", (not ok_c) and "config sha256" in str(mot_c),
           {"comprueba_datos": [ok_c, mot_c]})

    # ------------------------------------------------------------------ 5 · presupuesto (la cuenta del lanzador)
    tabla = {}
    for n in (1, 5, 6, 10, 11, 15, 16):
        cabe, hecho, nuevo, tope, u = PT.cabe(MC.CB_REAL, n)
        tabla[str(n)] = {"cabe": cabe, "reservado_ya": round(hecho, 4), "esta_orden": round(nuevo, 4),
                         "total": round(hecho + nuevo, 4), "tope": tope, "por_llamada": round(u, 5)}
    apunta("PRESUPUESTO-1 · con el libro y el tope de ahora: una tanda (5 llamadas) cabe; dos tandas (10) no",
           tabla["5"]["cabe"] and not tabla["10"]["cabe"], tabla)

    # ------------------------------------------------------------------ 6 · el generador de órdenes y otra raíz
    L0, h0 = EO.ordenes(ALIAS, "pleno", "C2")
    L1, h1 = EO.ordenes(ALIAS, "pleno", "C2", base=D / "real" / "C2_reglaB")
    o4_0 = dict((n, c) for n, _, c, _ in L0)["4"]
    o4_1 = dict((n, c) for n, _, c, _ in L1)["4"]
    apunta("ORDENES-1 · escribe_ordenes_mantle.ordenes() admite otra carpeta base como PARÁMETRO DE FUNCIÓN (base=…; "
           "«sólo para el ensayo en seco»); su main() (la orden de terminal) no tiene ese parámetro",
           "C2_reglaB/corridas/C2_E0" in o4_1 and "C2/corridas/C2_E0" in o4_0 and h0 == h1 == h_cfg,
           {"orden_4_con_base_C2_reglaB": o4_1[-330:]})
    apunta("ORDENES-2 · …pero la orden 4 así generada (salida en real/C2_reglaB/corridas/C2_E0) es justo la que el "
           "lanzador rechaza (SALIDA-5)", True, {"ver": "SALIDA-5"})

    n = sum(x["pasa"] for x in RES)
    out = {"que": "sonda en seco de las puertas del lanzador de mantle (kimi-k2.5) ante una segunda E0 de C2; no es el "
                  "ensayo en seco de la casa; nada lanzado, sin red",
           "inicio": hora0, "fin": MC.hora(), "pasan": n, "total": len(RES),
           "codigo": {"corre_mantle.py": MC.sha(GUIONES / "corre_mantle.py"), "mantle_comun.py": MC.sha(GUIONES / "mantle_comun.py"),
                      "comprueba_autorizacion.py": MC.sha(GUIONES / "comprueba_autorizacion.py"),
                      "presupuesto_mantle.py": MC.sha(GUIONES / "presupuesto_mantle.py"),
                      "escribe_ordenes_mantle.py": MC.sha(GUIONES / "escribe_ordenes_mantle.py"),
                      "lanza_kimi-k2.5.py": MC.sha(LANZA), "llm_comun.py (vivo)": sha_vivo,
                      "sonda_puertas.py": MC.sha(__file__)},
           "libro": {"gasto.jsonl": MC.sha(MC.CB_REAL / "gasto.jsonl"), "tope.json": MC.sha(MC.CB_REAL / "tope.json")},
           "pruebas": RES}
    (AQUI / "PUERTAS_resultado.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("%d de %d · %s" % (n, len(RES), AQUI / "PUERTAS_resultado.json"))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
