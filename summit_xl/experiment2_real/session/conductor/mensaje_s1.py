#!/usr/bin/python3
"""El mensaje de FRONTERA de C3 y de C2 para la clase S1 (Summit XL) · 17-dic-2026.

No toca la maquinaria. Recibe el `construye` DEL BRAZO (plantillas/construye.py, ya importado y sin cambiar) y usa por
import todo lo suyo: los huecos, las gramáticas, el dominio del objetivo, el margen, el diccionario de variables, la tabla
de eventos, las declaraciones de las personas, _monta y la huella. Lo único nuevo son cuatro plantillas (plantillas_s1/,
escritas por haz_plantillas_s1.py con sustituciones exactas sobre las de la frontera de S3) y dos funciones que son las de
construye.py línea a línea con "S1" donde decía "S3":

  mensaje_c3_frontera_s1  = construye.mensaje_c3_frontera  con: la calibración tiene que ser de clase S1; MARGEN, VARIABLES y
                            DICCIONARIO de S1; la clave de procedencia «calibracion_S1»; el tipo «c3_frontera_s1».
  mensaje_c2_frontera_s1  = construye.mensaje_c2_frontera  con: los eventos, la declaración y las capacidades de S1 SOLA
                            (CLASES_C2; lo que recibe C3 en S1 —v2 y c_S1— sale también sólo de los eventos de S1). ESTO ES
                            UNA DECISIÓN DE PERSONAS (DECISIONS_FOR_PEOPLE.md): con ("S1", "S3") iría también lo del G1.

Los includes de las plantillas ({{@_c3_marco.txt}}, {{@_navegacion.txt}}…) se siguen leyendo de plantillas/ del brazo.
"""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
PL = AQUI / "plantillas_s1"
CLASE = "S1"
CLASES_C2 = ("S1",)                      # decisión de personas (ver el docstring)
TIPO_C3, TIPO_C2 = "c3_frontera_s1", "c2_frontera_s1"
PLANTILLAS_S1 = {                        # tipo → ((sistema, sha256), (usuario, sha256))
    TIPO_C3: (("c3_frontera_s1_sistema.txt", "f74c613ffa2ec2c260defa80eeb0f1b5a85ad91531f70202001360601e2d34d7"), ("c3_frontera_s1_usuario.txt", "990c9e19f64263f3a5121ead687cbab3c7aed107a38a73fa583a6f60f9712cd9")),
    TIPO_C2: (("c2_frontera_s1_sistema.txt", "5a0461060c0a887a7cb39f5a5fa14087254961ea1947aa8f72084a7d7915c3ce"), ("c2_frontera_s1_usuario.txt", "3845dda6d8e7697245f0a6795918c7b4524ca51b9ae5b036de03b0715ccaed3a")),
}


class ErrorS1(Exception):
    pass


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def huellas():
    """{fichero: sha256} de lo que decide el texto de S1 que no es de la maquinaria (va al montaje del relevo)."""
    out = {"mensaje_s1.py": sha(__file__)}
    for par in PLANTILLAS_S1.values():
        for nombre, _ in par:
            out["plantillas_s1/" + nombre] = sha(PL / nombre)
    return out


def instala(K):
    """Da de alta los dos tipos de S1 en K.PLANTILLAS (EN MEMORIA: el fichero no se toca), con la ruta entera de cada
    plantilla; antes comprueba su sha256 con el fijado aquí. Falla cerrado."""
    for tipo, par in PLANTILLAS_S1.items():
        for nombre, h in par:
            if not (PL / nombre).is_file() or sha(PL / nombre) != h:
                raise ErrorS1("la plantilla %s no es la fijada (%s…)" % (nombre, h[:12]))
        puesto = (str(PL / par[0][0]), str(PL / par[1][0]))
        if K.PLANTILLAS.get(tipo, puesto) != puesto:
            raise ErrorS1("el tipo %s ya está dado de alta con otras plantillas" % tipo)
        K.PLANTILLAS[tipo] = puesto
    return K


def mensaje_c3_frontera_s1(K, v2, sha_v2, cal, sha_cal, peticion):
    CC, E = K.CC, K.E
    v1, _, _ = K.liberacion_v1()
    K._exige_peticion(peticion, "C3")
    if not isinstance(cal, dict) or cal.get("clase") != CLASE:
        raise K.ErrorMontaje("la calibración de la frontera de S1 tiene que ser la de S1")
    base = peticion["base"]
    if set(base) != K.CLAVES_BASE:
        raise K.ErrorMontaje("base: claves %s, se esperaban %s" % (sorted(base), sorted(K.CLAVES_BASE)))
    if base["liberacion_sha"] not in (sha_v2, CC.huella(v2)) or base["calibracion_sha"] not in (sha_cal, CC.huella(cal)):
        raise K.ErrorMontaje("la base no se calculó con la liberación y la calibración fijadas")
    if base["frontera"] != peticion["frontera"]:
        raise K.ErrorMontaje("la frontera de la base no es la de la petición")
    if K._estado_limpio(peticion["estado"]) != K._estado_limpio({"lecturas": base["lecturas"], "canales": base["canales"]}):
        raise K.ErrorMontaje("las lecturas de la base no son las del estado de la petición")
    if set(base["g"]) != {m["nombre"] for m in v2["meta_parametros"]} \
            or set(base["estados"]) != {r["nombre"] for r in v2["roles"]}:
        raise K.ErrorMontaje("base: g o estados no corresponden a la liberación")
    dom = K.dominio_objetivo()
    vs = dict(K._gramaticas(), MARGEN=K.margen_texto(CLASE), **K.textos_dominio(dom))
    vu = {"LIBERACION": CC.canon(K.campos_estructurados(v2, v1)), "CALIBRACION": CC.canon(K.cal_estructurada(cal)),
          "VARIABLES": ", ".join(E.VARIABLES_CLASE[CLASE]), "DICCIONARIO": K.diccionario_variables(CLASE),
          "FRONTERA": str(peticion["frontera"]), "BASE": CC.canon(base)}
    usadas = {"liberacion_v2": sha_v2, "calibracion_S1": sha_cal, "comun/dominio_objetivo.json": K.huella_dominio(dom),
              "peticion": {"id": peticion["id"], "huella": CC.huella(peticion)}, "frontera_s1": huellas()}
    trans = ["liberación v2: JSON canónico de sus campos estructurados; significado sólo de lo que viene de v1",
             "petición: el mensaje no lleva id, condición ni hora",
             "frontera de la clase S1 (Summit XL): las plantillas de la frontera de S3 con el cuerpo y la clase cambiados "
             "(mensaje_s1.py, 17-dic-2026)"]
    return K._monta(TIPO_C3, vs, vu, usadas, trans, [("CALIBRACION", "calibracion", None), ("BASE", "base", None)])


def mensaje_c2_frontera_s1(K, peticion):
    CC = K.CC
    ent = K.lee_entradas()
    v1, _, sha_v1 = K.liberacion_v1()
    K._exige_peticion(peticion, "C2")
    evs = [(c,) + tuple(K.carga_eventos(c)) for c in CLASES_C2]                 # (clase, eventos, sha)
    bloque, csvs = K.bloque_eventos([(c, ev) for c, ev, _ in evs])
    vu = {"DEFINICIONES": K.definiciones_c2(v1),
          "DECLARACIONES": "\n".join(ent["declaraciones"][c] for c in CLASES_C2),
          "CAPACIDADES": "\n".join(ent["capacidades"][c] for c in CLASES_C2), "ATRIBUCION": ent["atribucion"],
          "EVENTOS": bloque, "FRONTERA": str(peticion["frontera"]),
          "ESTADO": CC.canon(K._estado_limpio(peticion["estado"]))}
    usadas = dict(ent["usadas"], **{"comun/liberacion_v1.json (sólo nombre, sentido y dominio)": sha_v1,
                                    "comun/dominio_objetivo.json": K.huella_dominio(ent["dominio"]),
                                    "peticion": {"id": peticion["id"], "huella": CC.huella(peticion)},
                                    "frontera_s1": huellas()})
    usadas.update({"eventos_%s.jsonl" % c: h for c, _, h in evs})
    trans = ent["transformaciones"] + [K.TABLA_COMPRIMIDA,
                                       "v1 en C2: nombre, primera frase del significado y dominio de cada meta-parámetro "
                                       "de personas; sin el rol ni la frase de anclaje",
                                       "petición: el mensaje no lleva id, condición ni hora",
                                       "frontera de la clase S1 (Summit XL): eventos, declaración y capacidades de %s"
                                       % " y ".join(CLASES_C2)]
    vs = {"DOMINIO_GUARDA": K.textos_dominio(ent["dominio"])["DOMINIO_GUARDA"]}
    return K._monta(TIPO_C2, vs, vu, usadas, trans, [("EVENTOS", "eventos_csv", csvs), ("ESTADO", "estado", None)], CLASES_C2)


def mensaje_desde_peticion_s1(K, peticion, liberacion=None, calibracion=None):
    """Lo que usa el relevo de S1 en lugar de construye.mensaje_desde_peticion (misma firma tras K)."""
    if not isinstance(peticion, dict):
        raise K.ErrorMontaje("la petición no es un objeto")
    if peticion.get("politica") == "C2":
        return mensaje_c2_frontera_s1(K, peticion)
    if peticion.get("politica") == "C3":
        if not liberacion or not calibracion:
            raise K.ErrorMontaje("C3 necesita la liberación y la calibración fijadas")
        v2, sha_v2 = K.lee_json_fijado(liberacion[0], liberacion[1], "liberación v2")
        cal, sha_cal = K.lee_json_fijado(calibracion[0], calibracion[1], "calibración S1")
        return mensaje_c3_frontera_s1(K, v2, sha_v2, cal, sha_cal, peticion)
    raise K.ErrorMontaje("petición: política desconocida %r" % peticion.get("politica"))


# ------------------------------------------------------------------ el MISMO escáner, con los dos tipos de S1
REGLAS_QUE_NO_VAN = ("summit_palabras", "summit_318", "summit_numeros")   # prohíben nombrar al Summit en S3 y en la frontera
#                                                                           del G1: en la frontera de S1 el cuerpo ES el Summit
DE = {TIPO_C3: "c3_frontera", TIPO_C2: "c2_frontera"}


def instala_escaner(Es):
    """Es = plantillas/comprueba_mensajes.py del brazo, ya cargado. Da de alta EN MEMORIA los dos tipos de S1 en sus reglas:
    c2_frontera_s1 lleva TODAS las de c2_frontera; c3_frontera_s1, todas las de c3_frontera menos las tres «summit_…». Las
    listas de reglas no cambian: sólo a qué tipos se aplican. Devuelve cuántas reglas fijas lleva cada tipo."""
    for rid, _, tipos, _, _ in Es.REGLAS:
        for nuevo, viejo in DE.items():
            if viejo in tipos and not (nuevo == TIPO_C3 and rid in REGLAS_QUE_NO_VAN):
                tipos.add(nuevo)
    if TIPO_C3 in Es.SIN_SUMMIT:           # SIN_SUMMIT es el conjunto compartido de las tres reglas «summit_…»
        raise ErrorS1("las reglas «summit_…» no pueden aplicarse a la frontera de S1")
    Es.TODOS.update(DE)
    Es.TRAS_S1.update(DE)
    n = {t: sum(1 for r in Es.REGLAS if t in r[2]) for t in list(DE) + list(DE.values())}
    if n[TIPO_C2] != n["c2_frontera"] or n[TIPO_C3] != n["c3_frontera"] - len(REGLAS_QUE_NO_VAN):
        raise ErrorS1("las reglas del escáner de S1 no son las esperadas: %s" % n)
    return n


def plantillas_escaner_s1(K, Es, CB, v2=None, cal=None):
    """Como comprueba_mensajes.plantillas_de, para los dos tipos de S1: los mensajes de referencia (la v2 neutra, sin texto
    libre del modelo, y el estado del primer evento de S1) contra los que cuentan las reglas «…_menos_plantilla»."""
    import json
    ev, _ = K.carga_eventos(CLASE)
    est = {"lecturas": ev[0]["lecturas"], "canales": ev[0]["canales"]}
    pet = {"id": "plantilla", "politica": "C2", "condicion": "PLANTILLA", "frontera": 0, "estado": est, "base": None,
           "creada": "plantilla"}
    out = {TIPO_C2: mensaje_c2_frontera_s1(K, pet)}
    if v2 is not None and cal is not None:
        vn = Es.v2_neutra(v2)
        hv = K.CC.huella(vn)
        cn = dict(cal, liberacion_sha=hv)
        base = json.loads(json.dumps(CB.calcula_base(0, est["lecturas"], est["canales"], vn, cn, valida=False)))
        out[TIPO_C3] = mensaje_c3_frontera_s1(K, vn, hv, cn, K.CC.huella(cn), dict(pet, id="plantilla_c3", politica="C3",
                                                                                   base=base))
    return out


def escanea_s1(K, Es, CB, msg, v2=None, salida_s1=None, cal=None, _cache={}):
    """El escáner sobre UN mensaje de frontera de S1 antes de mandarlo → lista de fallos [(regla, parte, lo encontrado, por
    qué)]; vacía si pasa. Mismas reglas fijas (menos las tres «summit_…» en C3), mismas reglas que salen de los datos (los
    nombres que añade v2, que C2 no ve; el texto libre y los números de la salida de S1 congelada), y además: en C3 la
    calibración del mensaje tiene que decir clase S1."""
    import json
    if msg.get("tipo") not in DE:
        return [("tipo", "", str(msg.get("tipo")), "el relevo de S1 sólo manda mensajes de frontera de S1")]
    extras = Es.reglas_extra(v2=v2, salida_s1=salida_s1)
    for nuevo, viejo in DE.items():
        extras[nuevo] = list(extras.get(viejo, []))
    clave = (None if v2 is None else K.CC.huella(v2), None if cal is None else K.CC.huella(cal))
    if clave not in _cache:
        _cache[clave] = plantillas_escaner_s1(K, Es, CB, v2, cal)
    fallos, _ = Es.escanea_con_estructura(msg, extras, _cache[clave])
    if msg["tipo"] == TIPO_C3:
        for t in msg["procedencia"].get("tramos_datos_usuario", []):
            if t["que"] == "calibracion":
                try:
                    c = json.loads(msg["usuario"][t["ini"]:t["fin"]])
                except ValueError:
                    c = {}
                if c.get("clase") != CLASE:
                    fallos.append(("frontera_cal_clase", "usuario", str(c.get("clase")), "",
                                   "la calibración de la frontera de S1 tiene que ser la de S1"))
    return [(f[0], f[1], str(f[2])[:80], f[4]) for f in fallos]
