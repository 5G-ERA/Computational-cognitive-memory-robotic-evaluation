#!/usr/bin/python3
"""ENVOLTORIO del relevo de la ronda 3 para la clase S1 (Summit XL) · 17-dic-2026.

El relevo es el del BRAZO, sin cambiar un byte: relevo/relevo_mac.py y relevo/mantle_r3.py se importan tal cual (y se
comprueba su sha256). Este fichero sólo cambia EN MEMORIA, antes de llamar a su main(), los puntos en los que el relevo dice
«S3» o «G1»:

  1. las entradas       la calibración se valida como de clase S1 (comun/esquemas.valida_calibracion(k, v2, "S1", exige_sha))
  2. el mensaje         construye.mensaje_desde_peticion → mensaje_s1.mensaje_desde_peticion_s1 (frontera de S1)
  3. el escáner         mantle_r3.escanea_mensaje → mensaje_s1.escanea_s1 (el MISMO comprueba_mensajes.py, con los tipos de S1)
  4. las anclas         en real, la calibración tiene que ser la c_S1 CONGELADA del brazo (CONGELADA_S1.json y comun/entradas),
                        en lugar de la c_G1 congelada; el resto de las anclas (preregistro, enmiendas, v2 y c_S1), igual
  5. el montaje         el del brazo MÁS las huellas de mensaje_s1.py, las cuatro plantillas de S1, este fichero y el lanzador
                        del brazo: una autorización del relevo del G1 no vale para éste, ni al revés
  6. los rótulos        el texto de la autorización y el motivo del libro dicen «Summit XL REAL, clase S1» y no «G1 simulado»
  7. dónde escribe      en real, en relevo_real/<brazo>/ de ESTA carpeta (no en la maquinaria); en el ensayo, donde siempre

Todo lo demás es el relevo: la forma de la petición, «sin candidatos no se llama», la base, la reserva y el tope de gasto,
la autorización de un solo uso con sus límites, el latido, los códigos de parada, el razonamiento guardado sin leer.

No se lanza solo: `lanza` exige la autorización con las palabras de Adrián, igual que el relevo del G1.
    /usr/bin/python3 -I -B relevo_s1_<brazo>.py autoriza|lanza|resumen …        (las mismas órdenes que relevo_mac.py)
"""
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
AG = Path("/Users/adrianlendinezibanez/Documents/_agentes")
BRAZOS = {"kimi": AG / "exp2-g1-ronda3-2026-12-03/maquinaria",
          "claude-opus-cc": AG / "exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
          "gpt-luna-codex": AG / "exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria"}
LANZADOR = {"kimi": "relevo_s1_kimi.py", "claude-opus-cc": "relevo_s1_opus.py", "gpt-luna-codex": "relevo_s1_luna.py"}
# sha256 de los ficheros del brazo contra los que se escribió este envoltorio (si cambian, no se sigue)
FIJADOS = {
    "kimi": {"relevo/relevo_mac.py": "345c7b64dc7a66cfa5062bd5afd52716f6ed9fcf8782104552acf828108cdbfc", "relevo/mantle_r3.py": "0f1d2005829140edbdc5c493a337e38e1c57a9e6e17a1435c2cf6b16fd335160", "plantillas/construye.py": "cfca360c2a4804960c76b73e64de4e91d00e7fb5a1d80d2e7e71c1a1e80c8121",
             "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e351bb3ad680f67594843e36b7cc21d823ab0878dfc637c21"},
    "claude-opus-cc": {"relevo/relevo_mac.py": "e718faca58756ef9af1d803052ea8ec13d3f5adcdf3defe0bc291ff274215caa", "relevo/mantle_r3.py": "0592de1775c8066bdeb0a5fa419dcb396872c7b80efb0547a433422b571e30b0", "plantillas/construye.py": "7c4436d017efd1e15bee2b76c08e1eec8692106a1cb6858e806d1cabebe1bade",
                       "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e351bb3ad680f67594843e36b7cc21d823ab0878dfc637c21"},
    # 18-dic: GPT-6 Luna por Codex, el árbol del 14–15-dic tal cual (además, su adaptador de la CLI y su configuración)
    "gpt-luna-codex": {"relevo/relevo_mac.py": "70072a02b9f100b905f66c5a2df844ee5593f5d0a5da4361164435f5258c3bca", "relevo/mantle_r3.py": "4394663eb81e48d024529f677126eb8943a09daa69097203de8f05f79741d62c", "plantillas/construye.py": "7c4436d017efd1e15bee2b76c08e1eec8692106a1cb6858e806d1cabebe1bade",
                       "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e351bb3ad680f67594843e36b7cc21d823ab0878dfc637c21",
                       "relevo/cli_r3.py": "418bb78c925c12601ad3f2eed452e1988727a70104c757a76c998bcea97a8eac",
                       "relevo/cli/config_cli_gpt-luna-codex.json": "47c7a2fd2c395e14678ece4a5640785b070dece79b49b7c49fd9eb846d75c9ce"},
}
TEXTO_AUT = (("prueba por episodio en el G1 simulado",
              "Summit XL REAL, clase S1: una decisión por parada y cada movimiento lo lanza una persona"),
             ("calibración S3 sha256", "calibración S1 sha256"))
TEXTO_LIBRO = ("(prueba por episodio, G1 simulado)", "(Summit XL REAL, clase S1)")
# 18-dic · brazos por CLI: el rótulo «exploratorio» del árbol del 14-dic (I297) lo retiró Renxi el 15-dic (I319: «they are
# full arm… exploratory is highly misleading title»). SÓLO en el texto de la autorización (lo que lee la persona que autoriza);
# el código del brazo no se toca y sus rótulos internos (cabecera del log, fila «arranque») siguen diciendo lo que decían.
TEXTO_CLI = (("BRAZO EXPLORATORIO POR CLI (I297)", "BRAZO POR CLI (brazo pleno, I319)"),
             ("brazo EXPLORATORIO (I297), sin Bedrock", "brazo pleno (I319), sin Bedrock"),
             ("(brazo exploratorio por CLI, I297)", "(brazo pleno por CLI, I319)"))


def carga(brazo):
    """→ (RM, R): el relevo del brazo importado sin cambiar, con los siete cambios en memoria."""
    maq = BRAZOS[brazo]
    for p in (str(AQUI), str(maq / "relevo")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import mensaje_s1 as MS
    import relevo_mac as RM
    R, CC = RM.R, RM.CC
    for nombre, h in FIJADOS[brazo].items():
        if R.sha(maq / nombre) != h:
            sys.exit("relevo_s1: %s del brazo %s no es el fijado (%s…): no se sigue" % (nombre, brazo, h[:12]))
    from comun import base as CB, esquemas as SQ
    K = MS.instala(R.construye())
    Es = R.escaner()
    MS.instala_escaner(Es)
    lanzador = AQUI / LANZADOR[brazo]

    # 1. las entradas
    def entradas(lib, sha_lib, cal, sha_cal):
        try:
            v2, _ = K.lee_json_fijado(lib, sha_lib, "liberación v2")
            k1, _ = K.lee_json_fijado(cal, sha_cal, "calibración S1")
        except K.ErrorMontaje as e:
            RM.para(str(e))
        try:
            SQ.valida_liberacion(v2)
            if v2.get("version") != "v2":
                RM.para("la liberación no es la v2")
            SQ.valida_calibracion(k1, v2, "S1", exige_sha=True)
        except SQ.Rechazo as r:
            RM.para("la liberación o la calibración no valen (la calibración tiene que ser de clase S1): %s" % r)
        return v2, k1
    RM.entradas = entradas

    # 2. el mensaje
    K.mensaje_desde_peticion = lambda peticion, liberacion=None, calibracion=None: \
        MS.mensaje_desde_peticion_s1(K, peticion, liberacion, calibracion)

    # 3. el escáner
    def escanea_mensaje(msg, v2=None, salida_s1=None, cal=None):
        fallos = MS.escanea_s1(K, Es, CB, msg, v2, salida_s1, cal)
        extra = os.environ.get("ESCANER_EXTRA_ENSAYO")      # como en mantle_r3: SÓLO en el ensayo, para probar que se para
        if extra:
            if not R.MC.ensayo_dir():
                raise SystemExit("ESCANER_EXTRA_ENSAYO sólo vale en el ensayo en seco")
            if re.search(extra, msg["sistema"] + "\n" + msg["usuario"], re.I):
                fallos.append(("ensayo_extra", "todo", extra[:80], "regla de prueba del ensayo en seco"))
        return fallos
    R.escanea_mensaje = escanea_mensaje

    # 4. las anclas: la c_S1 congelada donde el relevo del G1 pedía la c_G1 congelada
    def congelada_s1(ens, sha_cal):
        if ens:
            return None
        d = R.congeladas_dir()
        f = d / "CONGELADA_S1.json"
        if not f.exists():
            return "no hay calibración de S1 congelada (%s)" % f
        h = (json.loads(f.read_text(encoding="utf-8")).get("ficheros") or {}).get("calibracion_S1.json")
        if not (d / "calibracion_S1.json").is_file() or R.sha(d / "calibracion_S1.json") != h:
            return "calibracion_S1.json no es la congelada (su huella no es la de CONGELADA_S1.json)"
        if R.CE.C_S1_CONGELADA_SHA is None or h != R.CE.C_S1_CONGELADA_SHA:
            return "la c_S1 congelada no es la fijada en comun/entradas"
        if sha_cal != h:
            return "la calibración del relevo de S1 no es la c_S1 congelada (%s…)" % h[:12]
        return None
    R.comprueba_congelada_s3 = congelada_s1

    # 5. el montaje
    montaje_del_brazo = R.montaje

    def montaje(sha_lib, sha_cal):
        m, _ = montaje_del_brazo(sha_lib, sha_cal)
        m = dict(m)
        m["calibracion_S1"] = m.pop("calibracion_S3")
        m["clase"] = "S1"
        m["frontera_s1"] = dict(MS.huellas(), **{"relevo_s1.py": R.sha(__file__), lanzador.name: R.sha(lanzador),
                                                 "clases_en_C2": list(MS.CLASES_C2)})
        return m, R.huella(m)
    R.montaje = montaje

    # 6. los rótulos
    escribe_del_brazo = R.escribe_autorizacion

    def sin_rotulo_viejo(x):
        if isinstance(x, str):
            for viejo, nuevo in TEXTO_CLI:
                x = x.replace(viejo, nuevo)
        return x

    def escribe_autorizacion(salida, clave, paso, *resto, **kw):
        for viejo, nuevo in TEXTO_AUT:
            if paso.count(viejo) != 1:
                raise R.Para("relevo_s1: el texto de la autorización del brazo no es el esperado (%r)" % viejo)
            paso = paso.replace(viejo, nuevo)
        if getattr(R, "CLI_T", None):                       # brazos por CLI: fuera el rótulo «exploratorio» (I319)
            paso = sin_rotulo_viejo(paso)
            resto = tuple(sin_rotulo_viejo(x) for x in resto)
            kw = {k: sin_rotulo_viejo(v) for k, v in kw.items()}
            if "xplorator" in paso.lower() or any(isinstance(x, str) and "xplorator" in x.lower()
                                                  for x in list(resto) + list(kw.values())):
                raise R.Para("relevo_s1: la autorización del brazo por CLI sigue llevando el rótulo «exploratorio»")
        return escribe_del_brazo(salida, clave, paso, *resto, **kw)
    R.escribe_autorizacion = escribe_autorizacion

    def rotula(lanza_del_brazo):
        def lanza(a):
            r = list(lanza_del_brazo(a))
            n = 0
            for i, x in enumerate(r):
                if isinstance(x, list):
                    for j, y in enumerate(x):
                        if isinstance(y, str) and TEXTO_LIBRO[0] in y:
                            x[j] = y.replace(TEXTO_LIBRO[0], TEXTO_LIBRO[1])
                            n += 1
            if n != 1:
                raise R.Para("relevo_s1: el motivo del libro no lleva el rótulo esperado (%d)" % n)
            return tuple(r)
        return lanza
    RM.lanza = rotula(RM.lanza)            # (lanza_cli, la del brazo por CLI, no lleva libro de Bedrock ni ese rótulo)

    # 7. dónde escribe, y con qué fichero se relanza dentro de con_bedrock.sh
    RM.raiz = lambda ens: (Path(ens) / "relevo" / "real") if ens else (AQUI / "relevo_real" / brazo)
    RM.__file__ = str(lanzador)
    RM.CM._QUIEN[0] = "relevo_s1 (%s)" % brazo
    return RM, R


def main(brazo):
    RM, R = carga(brazo)
    if len(sys.argv) > 1 and sys.argv[1] == "deriva-config":
        sys.exit("relevo_s1: «deriva-config» no es de este envoltorio")
    if not R.MC.ensayo_dir():
        (AQUI / "relevo_real" / brazo).mkdir(parents=True, exist_ok=True)
    RM.main()
