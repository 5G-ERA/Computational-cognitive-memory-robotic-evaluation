#!/usr/bin/python3
"""ENVOLTORIO del relevo de la ronda 3 para el G1 REAL (clase S3) · 18-dic-2026 · BORRADOR, probado sólo en falso.

El relevo es el del BRAZO, sin cambiar un byte: relevo/relevo_mac.py y relevo/mantle_r3.py se importan tal cual (y se
comprueba su sha256). Este fichero sólo cambia EN MEMORIA, antes de llamar a su main():

  1. el mensaje         las dos plantillas de sistema de la frontera (mensaje_g1real.instala): «in the laboratory»
  2. el montaje         el del brazo MÁS las huellas de mensaje_g1real.py, las dos plantillas, este fichero y el lanzador del
                        brazo: una autorización del relevo del G1 simulado no vale para éste, ni al revés
  3. los rótulos        el texto de la autorización y el motivo del libro dicen «G1 REAL, clase S3» y no «G1 simulado»; en los
                        brazos por CLI, además, la autorización dice «brazo pleno (I319)» y no «exploratorio (I297)» (21-dic)
  4. dónde escribe      en real, en relevo_real/<brazo>/ de ESTA carpeta (no en la maquinaria); en el ensayo, donde siempre

Lo demás NO cambia: la clase (S3), la calibración que exige (la c_S3 congelada del brazo), el escáner y sus reglas, la forma
de la petición, «sin candidatos no se llama», la reserva y el tope de gasto, la autorización de un solo uso con sus límites,
el latido, los códigos de parada.

Los brazos por CLI (claude-opus-cc: `claude -p`; gpt-luna-codex: `codex exec` dentro de su encierro), añadido el 18-dic:
  · el relevo del brazo va por lanza_cli(): no hay Bedrock, ni reserva, ni motivo del libro que rotular (el cambio 3 se queda
    en el texto de la autorización); la configuración de la CLI es la CONGELADA del brazo (relevo/cli/config_cli_<alias>.json,
    con su sha256 fijado en mantle_r3.CONFIG_PLENO): este envoltorio no la toca ni la sustituye;
  · el LIBRO PROPIO de la CLI, el cerrojo y la SONDA siguen en el árbol del brazo (tandas/real): la autorización de un solo
    uso y «la sonda de menos de 24 h de esta configuración» se comprueban allí, como en el relevo del G1 simulado;
  · la tabla de fallos de la CLI es la del brazo (I301) y, en gpt-luna-codex, su fila de I303: se COMPRUEBA al cargar que el
    brazo trae exactamente ésa (TABLA_I301, FILA_I303); si no, no se sigue.

No se lanza solo: `lanza` exige la autorización con las palabras de Adrián, igual que el relevo del G1 simulado.
    /usr/bin/python3 -I -B relevo_g1real_<brazo>.py autoriza|lanza|resumen …        (las mismas órdenes que relevo_mac.py)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
AG = Path("/Users/adrianlendinezibanez/Documents/_agentes")
BRAZOS = {"kimi": AG / "exp2-g1-ronda3-2026-12-03/maquinaria",
          "claude-opus-cc": AG / "exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
          "gpt-luna-codex": AG / "exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria"}
LANZADOR = {"kimi": "relevo_g1real_kimi.py", "claude-opus-cc": "relevo_g1real_opus.py", "gpt-luna-codex": "relevo_g1real_luna.py"}
TRANSPORTE = {"kimi": None, "claude-opus-cc": "claude", "gpt-luna-codex": "codex"}       # mantle_r3.CLI_T de cada brazo
# La tabla de fallos del relevo por CLI que aceptó Adrián (I301) y la fila de GPT-6 Luna (I303). NO se aplica aquí: la aplica
# el relevo del brazo; aquí sólo se comprueba que el brazo cargado trae exactamente ésta.
TABLA_I301 = {"TIMEOUT": "transporte_tiempo", "CLI_NO_ARRANCA": "transporte_arnes", "CLI_RC": "transporte_arnes",
              "CLI_JSON": "transporte_arnes", "CLI_ERROR": "transporte_arnes", "CLI_SIN_RESPUESTA": "transporte_arnes",
              "CLI_SESION": "transporte_custodia", "CLI_LIMITE": "relevo_parado"}
OTRAS_I301 = {"CLASE_HERRAMIENTA_CLI": "forma", "CLASE_MODELO_CAMBIADO_CLI": "otro_modelo"}
FILA_I303 = {"CLASE_SISTEMA_IO_CLI": "relevo_parado"}                                    # sólo gpt-luna-codex
# sha256 (16) de los ficheros del brazo contra los que se escribió este envoltorio (si cambian, no se sigue)
FIJADOS = {"kimi": {"relevo/relevo_mac.py": "345c7b64dc7a66cf", "relevo/mantle_r3.py": "0f1d2005829140ed",
                    "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e"},
           "claude-opus-cc": {"relevo/relevo_mac.py": "e718faca58756ef9", "relevo/mantle_r3.py": "0592de1775c8066b",
                              "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e", "relevo/cli_r3.py": "e88b7194c3bc3bbb"},
           "gpt-luna-codex": {"relevo/relevo_mac.py": "70072a02b9f100b9", "relevo/mantle_r3.py": "4394663eb81e48d0",
                              "plantillas/comprueba_mensajes.py": "6d023ebd0de5239e", "relevo/cli_r3.py": "418bb78c925c1260"}}
TEXTO_AUT = (("prueba por episodio en el G1 simulado",
              "G1 REAL, clase S3: una decisión por parada y cada movimiento lo lanza una persona"),)
TEXTO_LIBRO = ("(prueba por episodio, G1 simulado)", "(G1 REAL, clase S3)")
# 21-dic · brazos por CLI: el rótulo «exploratorio» del árbol del 14-dic (I297) lo retiró Renxi el 15-dic (I319: «they are
# full arm… exploratory is highly misleading title»). Lo mismo que hace relevo_s1.py en el Summit desde el 18-dic, y SÓLO en el
# texto de la autorización (lo que lee la persona que autoriza); el código del brazo no se toca y sus rótulos internos
# (cabecera del log, fila «arranque») siguen diciendo lo que decían. La copia de antes:
# versiones/relevo_g1real.py_20261221_antes_rotulo.
TEXTO_CLI = (("BRAZO EXPLORATORIO POR CLI (I297)", "BRAZO POR CLI (brazo pleno, I319)"),
             ("brazo EXPLORATORIO (I297), sin Bedrock", "brazo pleno (I319), sin Bedrock"),
             ("(brazo exploratorio por CLI, I297)", "(brazo pleno por CLI, I319)"))


def carga(brazo):
    """→ (RM, R): el relevo del brazo importado sin cambiar, con los cuatro cambios en memoria."""
    maq = BRAZOS[brazo]
    for p in (str(AQUI), str(maq / "relevo")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import mensaje_g1real as MG
    import relevo_mac as RM
    R = RM.R
    for nombre, h in FIJADOS[brazo].items():
        if R.sha(maq / nombre)[:16] != h:
            sys.exit("relevo_g1real: %s del brazo %s no es el fijado (%s…): no se sigue" % (nombre, brazo, h))
    if getattr(R, "CLI_T", None) != TRANSPORTE[brazo]:
        sys.exit("relevo_g1real: el transporte del brazo %s es %r y se esperaba %r" % (brazo, getattr(R, "CLI_T", None),
                                                                                    TRANSPORTE[brazo]))
    if TRANSPORTE[brazo]:                                             # brazo por CLI: su tabla de fallos es la aceptada
        if dict(RM.CLASE_ERROR_CLI) != TABLA_I301 or any(getattr(RM, k, None) != v for k, v in OTRAS_I301.items()):
            sys.exit("relevo_g1real: la tabla de fallos de la CLI del brazo %s no es la de I301: no se sigue" % brazo)
        if TRANSPORTE[brazo] == "codex" and any(getattr(RM, k, None) != v for k, v in FILA_I303.items()):
            sys.exit("relevo_g1real: el brazo %s no trae la fila de I303 (sistema de «io» cambiado → relevo_parado)" % brazo)
        if R.sha(R.CONFIG_PLENO[0]) != R.CONFIG_PLENO[1]:
            sys.exit("relevo_g1real: la configuración de la CLI del brazo %s no es la congelada" % brazo)
    MG.instala(R.construye())                                         # 1. el mensaje
    lanzador = AQUI / LANZADOR[brazo]
    montaje_del_brazo = R.montaje

    def montaje(sha_lib, sha_cal):                                    # 2. el montaje
        m, _ = montaje_del_brazo(sha_lib, sha_cal)
        m = dict(m)
        m["frontera_g1real"] = dict(MG.huellas(), **{"relevo_g1real.py": R.sha(__file__), lanzador.name: R.sha(lanzador)})
        return m, R.huella(m)
    R.montaje = montaje
    escribe_del_brazo = R.escribe_autorizacion

    def sin_rotulo_viejo(x):
        if isinstance(x, str):
            for viejo, nuevo in TEXTO_CLI:
                x = x.replace(viejo, nuevo)
        return x

    def escribe_autorizacion(salida, clave, paso, *resto, **kw):      # 3. los rótulos (**kw: los brazos por CLI pasan tope_linea)
        for viejo, nuevo in TEXTO_AUT:
            if paso.count(viejo) != 1:
                raise R.Para("relevo_g1real: el texto de la autorización del brazo no es el esperado (%r)" % viejo)
            paso = paso.replace(viejo, nuevo)
        if getattr(R, "CLI_T", None):                                 # brazos por CLI: fuera el rótulo «exploratorio» (I319)
            paso = sin_rotulo_viejo(paso)
            resto = tuple(sin_rotulo_viejo(x) for x in resto)
            kw = {k: sin_rotulo_viejo(v) for k, v in kw.items()}
            if "xplorator" in paso.lower() or any(isinstance(x, str) and "xplorator" in x.lower()
                                                  for x in list(resto) + list(kw.values())):
                raise R.Para("relevo_g1real: la autorización del brazo por CLI sigue llevando el rótulo «exploratorio»")
        return escribe_del_brazo(salida, clave, paso, *resto, **kw)
    R.escribe_autorizacion = escribe_autorizacion

    def rotula(lanza_del_brazo):
        def lanza(a):
            r = list(lanza_del_brazo(a))
            n = 0
            for x in r:
                if isinstance(x, list):
                    for j, y in enumerate(x):
                        if isinstance(y, str) and TEXTO_LIBRO[0] in y:
                            x[j] = y.replace(TEXTO_LIBRO[0], TEXTO_LIBRO[1])
                            n += 1
            if n != 1:
                raise R.Para("relevo_g1real: el motivo del libro no lleva el rótulo esperado (%d)" % n)
            return tuple(r)
        return lanza
    RM.lanza = rotula(RM.lanza)                                       # (por CLI se usa RM.lanza_cli: sin libro de Bedrock que rotular)
    RM.raiz = lambda ens: (Path(ens) / "relevo" / "real") if ens else (AQUI / "relevo_real" / brazo)     # 4. dónde escribe
    RM.__file__ = str(lanzador)
    RM.CM._QUIEN[0] = "relevo_g1real (%s)" % brazo
    return RM, R


def main(brazo):
    RM, R = carga(brazo)
    if len(sys.argv) > 1 and sys.argv[1] == "deriva-config":
        sys.exit("relevo_g1real: «deriva-config» no es de este envoltorio")
    if not R.MC.ensayo_dir():
        (AQUI / "relevo_real" / brazo).mkdir(parents=True, exist_ok=True)
    RM.main()
