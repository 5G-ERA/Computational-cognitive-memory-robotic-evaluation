#!/usr/bin/env python3
"""Ronda 3 · la regla escrita de atribución (condición 4 de Renxi, 3-dic-2026 15:45; decisión 1 de la coordinación) ·
3-dic-2026 · sin modelos ni red.

Renxi, literal: «(4) attributable only if the cancellation reason is logged and independent of how the run was going,
applied as a written rule to every cancelled run». El texto de la regla va en REGLA, tal cual lo fijó la coordinación; el
código de abajo la aplica, y nada más:

  · clasifica_evento(ev)        un evento de un paquete (TB, S1, S3): ¿su fallo es atribuible por la regla?
  · recuento_paquete(eventos)   sólo recuentos: éxitos, fallos, atribuibles por la regla, los que el paquete marca y las
                                discrepancias entre las dos cosas
  · clasifica_respuesta(r)      una respuesta del relevo (contrato §7): ¿fue un error de transporte de la llamada (I3)?
  · clasifica_ensayo(reg)       un ensayo del bucle (fase13c_g1sim.py): atribuible (I1, I2 o I3) o no, y, si no, cómo
                                puntúa: cruce fallido si había empezado a cruzar, Abort si no
  · gobierna(intentos)          la regla del primer intento: manda el primero de cada pareja condición-política salvo que
                                sea atribuible; entonces, la repetición; si también lo es, la condición queda «sin dato». Un
                                I4 no cuenta como intento: no se observó (T5 de la recomprobación 3, decidido): se salta

Línea de órdenes (el guion que pide la decisión 1: aplica la regla a los tres paquetes y SÓLO imprime recuentos):
    python3 -I -B atribucion.py eventos_TB_v2.jsonl eventos_S1.jsonl eventos_S3.jsonl
"""
import json
import os
import re
import sys

REGLA = """Regla escrita de atribución (ronda 3; Renxi, 3-dic-2026 15:45, condición 4; la coordinación, decisión 1).

Un fallo o una carrera parada es atribuible SÓLO si su motivo queda registrado en el momento Y es independiente de cómo iba la carrera.

Lista cerrada de motivos independientes:
  (I1) cualquier fallo ANTES de la primera decisión, como no poder poner el robot en la condición; o una recolocación fallida a la pose de la decisión antes de actuar;
  (I2) integridad del montaje: la pila no es d880bab, la configuración de la pila no es la de la fase 10, el registro no es de esta etiqueta, o la rutina de puerta no iba apagada;
  (I3) transporte de la llamada al modelo: HTTP ≥ 500, 429 o fallo de conexión sin respuesta, o el proveedor devolvió otro modelo;
  (I4) el relevo se paró por sus límites (autorización agotada o caducada, tope de gasto) o a mano, rechazó una petición repetida, se negó a mandar un mensaje que no pasa el escáner (código 15), o se cayó (sin latido); un modelo que sólo es lento no es I4. El bucle para sin puntuar ese ensayo. Un ensayo I4 no se observó, así que no cuenta como intento: se repite al relanzar sin gastar la única repetición de I1–I3.

Todo lo demás NO es independiente. En concreto:
  - cualquier tope de tiempo: el guion del Waffle a los 180 s, la cortada de 150 s y el tope del relevo con el relevo vivo;
  - aborto o fallo de navegación, contacto o parada de seguridad;
  - una travesía sin registro, viva al cerrarla o con el registro ilegible;
  - una excepción después de la primera decisión;
  - un rechazo de la puerta;
  - una respuesta del modelo cortada (finish length) o mal formada.

Cómo puntúa cada caso:
  - una atribuible queda fuera de toda tasa (numerador, denominador y auditoría), se informa con su motivo y se repite una vez en la misma condición. Si vuelve a ser atribuible, la condición queda «sin dato»;
  - una parada no independiente puntúa por lo que pasó: si se había empezado a cruzar, es un cruce fallido; si no, un Abort. No se repite."""

INDEPENDIENTES = {
    "I1": "un fallo antes de la primera decisión (no poder poner el robot en la condición) o una recolocación fallida antes de "
          "actuar",
    "I2": "integridad del montaje (pila d880bab, configuración de la fase 10, registro de esta etiqueta, rutina de puerta apagada)",
    "I3": "transporte de la llamada al modelo (HTTP ≥ 500, 429, conexión sin respuesta u otro modelo devuelto)",
    "I4": "el relevo se paró (por sus límites, a mano o por el escáner), rechazó una petición repetida o se cayó (sin latido); "
          "no cuenta como intento",
}

# ------------------------------------------------------------------ los motivos que registra el bucle, en el momento
# Cada parada o fallo del bucle se registra con UNO de estos códigos (rt/supervisor, fase13c_g1sim.comprueba_cruce,
# rt/politicas_r3). El código dice a qué motivo de la lista cerrada corresponde, o que no es independiente.
MOTIVO_BUCLE = {
    "no_se_pudo_poner": "I1",                  # planta.prepara: la condición no se pudo poner (antes de decidir)
    "sin_pose_antes_de_decidir": "I1",         # no se pudo leer la pose antes de la primera decisión
    "excepcion_antes_de_decidir": "I1",        # el arranque o la lectura de la pose falló antes de la primera decisión
    "registro_otra_etiqueta": "I2",
    "rutina_encendida": "I2",
    "pila_no_d880bab": "I2",
    "config_pila_distinta": "I2",
    "pose_sin_comprobar": "I1",                # M6: la recolocación a la pose de la decisión falló antes de actuar
    "transporte_relevo": "I3",                 # la llamada del relevo tuvo un error de transporte independiente
    "relevo_parado": "I4",                     # el relevo contestó «relevo_parado» (sus límites, PARAR, un escáner que no pasa…)
    "ya_llamada": "I4",                        # el relevo rechazó una petición repetida
    "relevo_caido": "I4",                      # sin respuesta y sin latido del relevo (rt/relevo.py): caído, no lento
    # no independientes (puntúan por lo que pasó)
    "travesia_viva": None, "sin_registro": None, "registro_ilegible": None, "cortada_sin_registro": None,
    "excepcion_tras_decidir": None, "colocacion_fallida": None,
}

# Las clases de error que el relevo pone delante de su texto (relevo/relevo_mac.py): «<clase>: <detalle>».
CLASES_I3 = ("transporte_http_5xx", "transporte_429", "transporte_conexion", "otro_modelo", "modelo_prohibido")
CLASES_I4 = ("relevo_parado", "ya_llamada")         # las paradas del relevo (I4); la caída la ve el runtime (relevo «caido»)
CLASES_NO_INDEPENDIENTES = ("transporte_tiempo", "transporte_http_4xx", "transporte_arnes", "transporte_custodia",
                            "finish", "forma", "razonamiento_sin_separar", "sin_candidatos", "peticion_mal_formada",
                            "no_se_monta", "base_no_casa", "error_simulado")
RX_CLASE = re.compile(r"^([a-z0-9_]+):")


# ------------------------------------------------------------------ eventos de los paquetes
RX_MOTIVO_EVENTO = re.compile(r"^(I[123])\s*:")


def _motivo_de_evento(ev):
    """(lo registrado, código de la lista cerrada o None). Lo registrado de un fallo es lo que el paquete trae de él:
    resultado.atribuible, el final de la carrera (procedencia.resultado_original: ended_by, nav2_result) y la categoría.
    Sólo es de la lista cerrada si resultado.atribuible lo dice con su código («I1: …», «I2: …», «I3: …»): un tope de
    tiempo («cancelled the goal after 180 s»), una categoría de navegación (§5.2) o un texto libre no lo son."""
    p = ev.get("procedencia") or {}
    res = ev.get("resultado") or {}
    orig = p.get("resultado_original") if isinstance(p.get("resultado_original"), dict) else {}
    partes = [res.get("atribuible"), orig.get("ended_by"), orig.get("nav2_result"),
              None if res.get("categoria") is None else "categoría %s" % res.get("categoria")]
    texto = " · ".join(str(x) for x in partes if x is not None)
    m = RX_MOTIVO_EVENTO.match(res.get("atribuible") or "") if isinstance(res.get("atribuible"), str) else None
    return texto, (m.group(1) if m else None)


def clasifica_evento(ev):
    """{"fallo": bool, "atribuible_por_la_regla": bool, "motivo": None | "I1"/"I2"/"I3", "registrado": texto,
    "marcado_en_el_paquete": bool}. En los paquetes de la ronda 3 ningún fallo lleva un motivo de la lista cerrada: los de
    S1 y S3 son categorías de navegación (§5.2) y el de la TurtleBot, un tope de tiempo del guion del viaje."""
    res = ev.get("resultado") or {}
    fallo = res.get("exito_seguro") is not True
    marcado = res.get("atribuible") is not None
    if not fallo:
        return {"fallo": False, "atribuible_por_la_regla": False, "motivo": None, "registrado": None,
                "marcado_en_el_paquete": marcado}
    texto, motivo = _motivo_de_evento(ev)
    return {"fallo": True, "atribuible_por_la_regla": motivo is not None, "motivo": motivo, "registrado": texto or None,
            "marcado_en_el_paquete": marcado}


def evento_atribuible(ev):
    """Para las tasas de lo retrospectivo (admision.py): atribuible si el paquete lo MARCA (su motivo quedó registrado en
    él) y la regla lo confirma. Un evento marcado que la regla no confirma no es atribuible."""
    c = clasifica_evento(ev)
    return c["fallo"] and c["marcado_en_el_paquete"] and c["atribuible_por_la_regla"]


def recuento_paquete(eventos):
    """Sólo recuentos: eventos, éxitos, fallos, atribuibles por la regla, marcados en el paquete y discrepancias."""
    r = dict(eventos=0, exitos=0, fallos=0, atribuibles_por_la_regla=0, marcados_atribuibles_en_el_paquete=0,
             discrepancias=0, por_motivo={k: 0 for k in INDEPENDIENTES})
    for ev in eventos:
        c = clasifica_evento(ev)
        r["eventos"] += 1
        r["exitos"] += not c["fallo"]
        r["fallos"] += c["fallo"]
        r["atribuibles_por_la_regla"] += c["atribuible_por_la_regla"]
        r["marcados_atribuibles_en_el_paquete"] += c["fallo"] and c["marcado_en_el_paquete"]
        r["discrepancias"] += c["fallo"] and (c["marcado_en_el_paquete"] != c["atribuible_por_la_regla"])
        if c["motivo"]:
            r["por_motivo"][c["motivo"]] += 1
    return r


# ------------------------------------------------------------------ respuestas del relevo (contrato §7)
def clase_de_error(error):
    """La clase que el relevo pone delante del texto de error («<clase>: …»), o None."""
    if not isinstance(error, str):
        return None
    m = RX_CLASE.match(error.strip())
    return m.group(1) if m else None


def clasifica_respuesta(resp):
    """"I3" si la respuesta del relevo es un error de transporte independiente (HTTP ≥ 500, 429, conexión sin respuesta u
    otro modelo devuelto); "I4" si es una parada del relevo (relevo_parado, ya_llamada); None en cualquier otro caso
    (decisión, finish, forma, tope, rechazo…)."""
    if not isinstance(resp, dict):
        return None
    cl = clase_de_error(resp.get("error"))
    return "I3" if cl in CLASES_I3 else ("I4" if cl in CLASES_I4 else None)


# ------------------------------------------------------------------ ensayos del bucle
def clasifica_ensayo(reg):
    """reg: el episodio del bucle (fila["episodio"]) con «motivo_codigo» (el motivo registrado en el momento, de
    MOTIVO_BUCLE) y sus decisiones. → {"atribuible", "motivo" (I1/I2/I3 o None), "codigo", "puntua": "cruce_fallido" |
    "abort" | "resultado", "detalle"}. Un ensayo sin motivo registrado no es atribuible: puntúa por su resultado."""
    codigo = reg.get("motivo_codigo")
    motivo = MOTIVO_BUCLE.get(codigo) if codigo else None
    if codigo is None:                                            # ¿alguna llamada del relevo con un motivo independiente?
        for d in reg.get("decisiones") or []:                     # d["error"]: el «error» de la respuesta del relevo
            rel = d.get("relevo") if isinstance(d.get("relevo"), dict) else None
            if rel is None:
                continue
            if rel.get("estado") == "caido":                      # sin respuesta y sin latido: el relevo se cayó (I4)
                codigo, motivo = "relevo_caido", "I4"
                break
            if rel.get("estado") == "respondida":
                cl = clase_de_error(d.get("error"))
                if cl in CLASES_I3:
                    codigo, motivo = "transporte_relevo", "I3"
                    break
                if cl in CLASES_I4:
                    codigo, motivo = cl, "I4"
                    break
    if motivo is not None:
        return {"atribuible": True, "motivo": motivo, "codigo": codigo, "puntua": None,
                "detalle": INDEPENDIENTES[motivo]}
    cruzo = reg.get("resultado") == "Cross" or bool(reg.get("cruce_iniciado"))
    if codigo is None:
        return {"atribuible": False, "motivo": None, "codigo": None, "puntua": "resultado", "detalle": "sin parada que juzgar"}
    return {"atribuible": False, "motivo": None, "codigo": codigo, "puntua": "cruce_fallido" if cruzo else "abort",
            "detalle": "no independiente: puntúa por lo que pasó"}


# ------------------------------------------------------------------ A19 §1 y A20: un ensayo cortado por la muerte del bucle
FASES_CORTE = ("antes_de_decidir", "tras_la_primera_decision", "cruce_iniciado", "cruce_terminado")
# lo que puede dar el registro de un cruce terminado (fase13c_g1sim.juzga_registro): None si se lee, casa con su huella y pasa
CODIGOS_REGISTRO = ("sin_registro", "registro_ilegible", "travesia_viva", "registro_otra_etiqueta", "rutina_encendida",
                    "pila_no_d880bab", "config_pila_distinta")


def corte(fase, decisiones=None, juicio_registro=None):
    """La fila de un ensayo cortado por la muerte del bucle, por lo que muestra su marca (A19 §1, afinada por la A20).
    decisiones: las de la marca (sólo códigos: relevo_estado y error_clase). juicio_registro: en «cruce_terminado», el código
    que dio su registro (None si se lee, casa con la huella de la marca y pasa las comprobaciones de cualquier cruce).
    → {"resultado", "motivo_codigo", "cruce_iniciado"} para clasifica_ensayo, o None si no encaja en ninguna rama.
      · antes_de_decidir → I1 (excepcion_antes_de_decidir), atribuible: se repite una vez (A20 §3);
      · tras_la_primera_decision → si la marca muestra que I3 o I4 ya lo habían parado, ese motivo, con la MISMA lectura que
        clasifica_ensayo (la primera llamada caída, o respondida con una clase de I3 o de I4) (A20 §2); si no, Abort no
        atribuible (excepcion_tras_decidir) (A20 §3);
      · cruce_iniciado (el cruce seguía, o no se llegó a apuntar su fin) → cruce fallido (A20 §1);
      · cruce_terminado → una fila normal: lo que diga su registro (A20 §1; sin registro, ilegible, otra huella o la travesía
        viva → cruce fallido; las comprobaciones de integridad, como en cualquier cruce)."""
    if fase == "antes_de_decidir":
        return {"resultado": "SISTEMA", "motivo_codigo": "excepcion_antes_de_decidir", "cruce_iniciado": False}
    if fase == "tras_la_primera_decision":
        codigo = "excepcion_tras_decidir"
        for d in decisiones or []:
            if d.get("relevo_estado") == "caido":
                codigo = "relevo_caido"
                break
            if d.get("relevo_estado") == "respondida":
                if d.get("error_clase") in CLASES_I3:
                    codigo = "transporte_relevo"
                    break
                if d.get("error_clase") in CLASES_I4:
                    codigo = d["error_clase"]
                    break
        return {"resultado": "Abort", "motivo_codigo": codigo, "cruce_iniciado": False}
    if fase == "cruce_iniciado":
        return {"resultado": "Cross", "motivo_codigo": "excepcion_tras_decidir", "cruce_iniciado": True}
    if fase == "cruce_terminado" and (juicio_registro is None or juicio_registro in CODIGOS_REGISTRO):
        return {"resultado": "Cross", "motivo_codigo": juicio_registro, "cruce_iniciado": True}
    return None


def es_i4(fila):
    """¿Es la fila un ensayo I4 (el relevo se paró o se cayó)? Esos no se observaron: no cuentan como intento (T5)."""
    a = fila.get("atribucion") or {}
    return a.get("atribuible") is True and a.get("motivo") == "I4"


def intentos_que_cuentan(intentos):
    """Las filas de una pareja sin las I4 (T5 de la recomprobación 3: un I4 no gasta la repetición de I1–I3)."""
    return [f for f in intentos if not es_i4(f)]


def gobierna(intentos):
    """La regla del primer intento. intentos = las filas de una pareja condición-política, en orden, cada una con
    «atribucion» (lo de clasifica_ensayo). → (fila que manda | None, estado): «primero», «repeticion», «sin_dato» (dos
    atribuibles), «pendiente» (un atribuible sin repetir todavía) o «vacia». Las filas I4 se SALTAN antes de nada: un I4
    no se observó y no cuenta como intento (T5, decidido por la coordinación el 6-dic), así que I1–I3 seguido de I4, o
    dos I4, no dejan la pareja «sin dato». Una tercera fila que cuente no se mira (y se informa aparte)."""
    intentos = intentos_que_cuentan(intentos or [])
    if not intentos:
        return None, "vacia"
    a0 = (intentos[0].get("atribucion") or {}).get("atribuible") is True
    if not a0:
        return intentos[0], "primero"
    if len(intentos) < 2:
        return None, "pendiente"
    a1 = (intentos[1].get("atribucion") or {}).get("atribuible") is True
    return (None, "sin_dato") if a1 else (intentos[1], "repeticion")


# ------------------------------------------------------------------ el guion: los tres paquetes, sólo recuentos
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("uso: python3 -I -B atribucion.py PAQUETE.jsonl [PAQUETE.jsonl …]")
        return 2
    total = 0
    for ruta in argv:
        with open(ruta, encoding="utf-8") as f:
            eventos = [json.loads(l) for l in f if l.strip()]
        r = recuento_paquete(eventos)
        total += r["atribuibles_por_la_regla"]
        print(json.dumps(dict(paquete=os.path.basename(ruta), **r), ensure_ascii=False, sort_keys=True))
    print(json.dumps({"atribuibles_por_la_regla_en_total": total}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
