#!/usr/bin/env python3
"""Ronda 3 · la repetición desde el registro (CONTRATO_INTERFACES.md §8; PLAN_RONDA3_v3.md §A.5) · 3-dic-2026.

Lee ensayos.jsonl del bucle (fase13c_g1sim.py) y, sin modelos ni red, rehace y compara con lo registrado:
  · en TODAS las decisiones: las holguras del estado con la caja del G1 en la pose registrada, y la guarda común;
  · en C3: la base desde las lecturas, la liberación y la calibración (comun/base.calcula_base); si sale sin candidatos, que la
    frontera acabó en Abort sin llamada («sin candidatos: δ = ⊥ sin llamada») y sin petición en el relevo; si no, la puerta
    sobre la decisión registrada (comun/puerta.puerta_con_detalle, con los canales del objetivo y de sus 26 vecinos
    recalculados con la caja del G1) y la acción (Cross / Target / Abort, el objetivo, la regla y «colocable»), con las mismas
    funciones que el runtime (rt/politicas_r3.accion_c3);
  · en C2: la acción desde su decisión (rt/politicas_r3.accion_c2), con la misma guarda del objetivo;
  · en B1: que cruza si la guarda no lo para;
  · con --relevo: que la petición y la respuesta que hay en la carpeta del relevo son las registradas (huella y contenido) y,
    L5 de la revisión, que el MENSAJE que vio el modelo es el que sale de la petición: rehace el mensaje con
    plantillas/construye.mensaje_desde_peticion (la liberación y la calibración de la corrida) y compara su mensaje_sha con el
    de la respuesta;
  · la regla escrita de atribución (comun/atribucion.py): la atribución registrada de cada ensayo es la que da la regla;
  · con --condiciones, L5: que cada pareja condición-política de las condiciones (24 × 3) tiene un ensayo que manda (la regla
    del primer intento: el primero, salvo que sea atribuible; entonces la repetición) o queda «sin dato» (dos atribuibles);
    que ninguna tiene más de dos intentos ni una repetición sin un primero atribuible. Las filas I4 no cuentan como intento
    (T5 de la recomprobación 3): se saltan al contar, como en comun/atribucion.gobierna.
ENMIENDA A19 §1 (7-dic): una línea rota en ensayos.jsonl es una diferencia (se pone al día con fase13c_g1sim.py --cierra); una
MARCA de ensayo (<carpeta de ensayos.jsonl>/marcas/) sin fila es una diferencia (lo mismo); la fila de un ensayo cortado tiene
que ser la que da la A19 §1 por la fase de su marca; y, con --relevo, toda petición del relevo que ninguna fila nombra se
señala: si es de un ensayo cortado (su etiqueta tiene una fila cortada), se informa aparte con su id; si no, es una diferencia.
ENMIENDA A20: la fila de un cortado se compara con la regla escrita, comun/atribucion.corte, con las decisiones (códigos) de su
marca; en «cruce_terminado», que su código sea uno de los del registro y que la copia del registro (junto a ensayos.jsonl, en
travesias/registros/) diga lo mismo: con la huella de la marca, sin código; sin ella, «sin_registro» o «registro_ilegible»
(las comprobaciones de integridad del registro no se rehacen aquí). Y (ceguera, revisión 6) la decisión de la respuesta se
compara con el rol de fuera de la v2 ya cambiado por su código, y la huella del texto aparte: no se imprime nunca.
ENMIENDA A24 §3: las actas de las cabeceras junto a ensayos.jsonl (comun/entradas.mezcla_de_actas, la misma regla que el bucle
y analiza_r3.py): una sola acta, o la única mezcla declarada (C01 con el acta 046c36c5… y el resto con otra); si no, diferencia.
Imprime la línea «comprobado: --relevo sí|no · --condiciones sí|no · ensayos <sha256>», que analiza_r3.py exige (A19 §2).
Da «0 diferencias» o la lista, y sale con 0 o 1.

    $PY -I -B repite.py --ensayos F --liberacion F --calibracion F --comun DIR [--relevo DIR] [--condiciones F]
                        [--plantillas DIR] [--despliegue DIR]
(--despliegue: la copia del runtime con la que se corrió; por defecto, despliegue_r3/ al lado de este guion. --plantillas: por
defecto maquinaria/plantillas, al lado de runtime/.)
"""
import argparse
import collections
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA = os.path.join("mapa", "rbk_2026_09_17_16_23_20.yaml")
CFG = os.path.join("ses", "runtime", "config_runtime_p99_D2A.json")


def canon(x):
    return json.dumps(json.loads(json.dumps(x, ensure_ascii=False, default=str)), sort_keys=True, ensure_ascii=False)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def modulo_acta(D):
    """acta_r3.py del despliegue (su arbol() es el de rt/procedencia.arbol, el mismo que apunta la cabecera)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("acta_r3", os.path.join(D, "acta_r3.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ensayos", required=True)
    ap.add_argument("--liberacion", required=True)
    ap.add_argument("--calibracion", required=True)
    ap.add_argument("--comun", required=True)
    ap.add_argument("--relevo")
    ap.add_argument("--cabecera", help="cabecera_*.json de la corrida: se comprueba que la liberación, la calibración y comun/ son esos")
    ap.add_argument("--despliegue", default=os.path.join(AQUI, "despliegue_r3"))
    ap.add_argument("--condiciones", help="condiciones de la corrida: se comprueban sus 3 parejas por condición (L5)")
    ap.add_argument("--plantillas", default=os.path.join(os.path.dirname(AQUI), "plantillas"))
    a = ap.parse_args()
    D = os.path.abspath(a.despliegue)
    sys.path.insert(0, os.path.join(D, "ses", "runtime"))
    from rt import config as CF, huella_g1 as HG, politicas_r3 as P3, relevo as RV, supervisor as SU   # noqa: E402

    cfg = CF.valores(json.load(open(os.path.join(D, CFG))))
    nav, lector = HG.mapa_oficina(os.path.join(D, MAPA))
    mapa = HG.MapaHuella(nav, HG.HUELLA_G1, "G1")
    L, K = json.load(open(a.liberacion)), json.load(open(a.calibracion))
    L_sha, K_sha = P3.sha_fichero(a.liberacion), P3.sha_fichero(a.calibracion)
    CM = P3.Comun(a.comun)
    DOM = CM.dominio()["region"]
    prep = P3.roles_de_prepararse(L)
    difs, n = [], collections.Counter()
    K_ = None
    if a.relevo and os.path.isdir(a.plantillas):              # L5: el mensaje, rehecho desde la petición
        sys.path.insert(0, os.path.abspath(a.plantillas))
        import construye as K_                                  # noqa: E402

    def dif(donde, que, registrado, rehecho):
        n["comparaciones"] += 1
        if canon(registrado) != canon(rehecho):
            difs.append("%s · %s: registrado %s · rehecho %s" % (donde, que, canon(registrado)[:300], canon(rehecho)[:300]))

    def intenta(f, *args):
        try:
            return f(*args), None
        except Exception as ex:                                   # noqa: BLE001
            return None, "%s: %s" % (type(ex).__name__, str(ex)[:200])

    if a.cabecera:
        cab = json.load(open(a.cabecera))
        ac = modulo_acta(D)
        dif("cabecera de la corrida", "huellas de la liberación, la calibración y el árbol de comun/",
            [cab["liberacion"]["sha256"], cab["calibracion"]["sha256"], cab["comun"]["arbol"]], [L_sha, K_sha, ac.arbol(a.comun)])
    mezcla = CM.E.mezcla_de_actas(os.path.dirname(os.path.abspath(a.ensayos)))       # A24 §3: una sola regla
    if mezcla:
        difs.append("actas de las cabeceras (A24 §3): %s" % mezcla)
    filas = []
    for i, l in enumerate(open(a.ensayos, encoding="utf-8", errors="replace").read().split("\n")):
        if l.strip():
            try:
                filas.append(json.loads(l))
            except ValueError:                                  # A19 §1: no se lee; se pone al día con --cierra
                difs.append("ensayos.jsonl, línea %d: rota (a medias); el bucle la aparta con «fase13c_g1sim.py --cierra»" % (i + 1))
    etiquetas = {f.get("etiqueta") for f in filas}
    marcas_dir = os.path.join(os.path.dirname(os.path.abspath(a.ensayos)), "marcas")
    if os.path.isdir(marcas_dir):                               # A19 §1: ninguna marca sin fila
        for nm in sorted(os.listdir(marcas_dir)):
            if nm.endswith(".json") and not nm.startswith("."):
                n["marcas"] += 1
                if nm[:-5] not in etiquetas:
                    difs.append("marca %s sin fila: un ensayo cortado sin puntuar; «fase13c_g1sim.py --cierra» le da su fila "
                                "(A19 §1)" % nm[:-5])
    cortadas = set()
    registros_dir = os.path.join(os.path.dirname(os.path.abspath(a.ensayos)), "travesias", "registros")
    for fila in filas:
        if fila.get("cortado_por_la_muerte_del_bucle"):
            cortadas.add(fila.get("etiqueta"))
            n["ensayos_cortados"] += 1
            ep = fila.get("episodio") or {}
            fase = fila.get("marca_fase")
            donde_c = "%s (%s, cortado)" % (fila.get("etiqueta"), fila.get("politica"))
            juicio = ep.get("motivo_codigo") if fase == "cruce_terminado" else None
            regla = CM.AT.corte(fase, fila.get("decisiones_de_la_marca") or [], juicio)
            dif(donde_c, "fila por la regla de los cortados (comun/atribucion.corte, A19 §1 y A20) según su marca",
                [ep.get("resultado_supervisor", ep.get("resultado")), ep.get("motivo_codigo"), bool(ep.get("cruce_iniciado")),
                 bool(ep.get("decisiones"))],
                ["no encaja"] if regla is None else [regla["resultado"], regla["motivo_codigo"], regla["cruce_iniciado"], False])
            if fase == "cruce_terminado" and juicio in (None, "sin_registro", "registro_ilegible"):
                cr = ep.get("cruce") or {}
                rr_ = os.path.join(registros_dir, os.path.basename(str(cr.get("fichero") or "")))
                casa = bool(cr.get("fichero")) and os.path.isfile(rr_) and sha_bytes(open(rr_, "rb").read()) == cr.get("registro_sha256")
                n["cortados_con_cruce_terminado"] += 1
                if os.path.isdir(registros_dir):
                    dif(donde_c, "el registro del cruce terminado (está y casa con la huella de la marca ↔ sin código)",
                        juicio is None, casa)
    parejas = collections.defaultdict(list)
    for fila in filas:
        pol, ep = fila["politica"], fila.get("episodio") or {}
        n["ensayos"] += 1
        n["ensayos_" + pol] += 1
        parejas[(fila["condicion"]["id"], pol)].append(fila)
        ep_sin = {k: v for k, v in ep.items() if k != "atribucion"}
        rehecha = CM.AT.clasifica_ensayo(ep_sin)
        pick_a = lambda x: None if not isinstance(x, dict) else [x.get("atribuible"), x.get("motivo"), x.get("codigo")]   # noqa: E731
        dif("%s (%s)" % (fila["etiqueta"], pol), "atribución por la regla escrita", pick_a(fila.get("atribucion")), pick_a(rehecha))
        n["atribuibles"] += bool(rehecha["atribuible"])
        for j, d in enumerate(ep.get("decisiones") or []):
            donde = "%s (%s, decisión %s)" % (fila["etiqueta"], pol, d.get("k"))
            n["decisiones_" + pol] += 1
            e = d["estado"]
            lc, rc = mapa.lados_puerta(e["est_d"], e["est_l"], e["est_theta"])
            dif(donde, "holguras del estado con la caja del G1", [e.get("left_clearance"), e.get("right_clearance")], [lc, rc])
            g = SU.guardas(e, cfg)
            dif(donde, "guarda común", d.get("guarda"), g)
            if g:
                dif(donde, "acción con la guarda", d.get("accion"), "Abort")
                continue
            if pol == "B1":
                dif(donde, "acción de B1", d.get("accion"), "Cross")
                continue
            dif(donde, "frontera", d.get("frontera"), j)
            lect, can = P3.lecturas_canales(e)
            dec = d.get("decision")
            if pol == "C3":
                base, err_b = intenta(CM.base, j, lect, can, L, K)
                if err_b or d.get("regla") == "error_base":
                    dif(donde, "fallo al calcular la base", d.get("regla") == "error_base", err_b is not None)
                    continue
                n["bases_rehechas"] += 1
                dif(donde, "base", d.get("base"), base)
                dif(donde, "huellas de la liberación y la calibración en la base (JSON canónico)",
                    [(d.get("base") or {}).get("liberacion_sha"), (d.get("base") or {}).get("calibracion_sha")],
                    [P3.sha_canon(L), P3.sha_canon(K)])
                if not base["candidatos"]:                     # regla (b): sin candidatos no se llama al modelo
                    n["fronteras_sin_candidatos_sin_llamada"] += 1
                    dif(donde, "sin candidatos: acción, regla y que no hubo llamada",
                        [d.get("accion"), d.get("regla"), d.get("motivo"), d.get("peticion_id"), d.get("decision"), d.get("relevo")],
                        ["Abort", "sin_candidatos", P3.SIN_CANDIDATOS, None, None, None])
                    if a.relevo and os.path.isfile(RV.ruta_peticion(a.relevo, "%s_f%d" % (fila["etiqueta"], j))):
                        difs.append("%s · hay una petición en la carpeta del relevo para una frontera sin candidatos" % donde)
                    continue
                pr = (None, None) if dec is None else intenta(CM.puerta, dec, base, L, K, P3.canales_en(mapa, e))
                (puerta, detalle), err_p = (pr[0] if pr[0] is not None else (None, None)), pr[1]
                if err_p or d.get("regla") == "error_puerta":
                    dif(donde, "fallo en la puerta", d.get("regla") == "error_puerta", err_p is not None)
                    continue
                if dec is not None:
                    n["puertas_repasadas"] += 1
                pick = lambda p: None if p is None else [p.get("veredicto"), p.get("codigo")]    # noqa: E731
                dif(donde, "puerta (veredicto, código)", pick(d.get("puerta")), pick(puerta))
                dif(donde, "puerta: su frase", d.get("puerta_detalle"), detalle)
                acc = P3.accion_c3(dec, puerta, prep, mapa, cfg, DOM)
            else:
                acc = P3.accion_c2(dec, mapa, cfg, DOM)
            n["acciones_rehechas"] += 1
            dif(donde, "acción, objetivo, regla y colocable",
                [d.get("accion"), d.get("objetivo"), d.get("regla"), d.get("colocable")], [acc[0], acc[1], acc[2], acc[3]])
            rv = d.get("relevo")
            if a.relevo and isinstance(rv, dict) and rv.get("estado") == "error_peticion":
                n["peticiones_que_no_se_pudieron_dejar"] += 1                  # no hay fichero que comprobar
            elif a.relevo and isinstance(rv, dict):
                rp = RV.ruta_peticion(a.relevo, d.get("peticion_id"))
                if not os.path.isfile(rp):
                    difs.append("%s · la petición %s no está en %s" % (donde, d.get("peticion_id"), a.relevo))
                else:
                    b = open(rp, "rb").read()
                    pet = json.loads(b.decode("utf-8"))
                    n["peticiones_comprobadas"] += 1
                    dif(donde, "huella de la petición", rv.get("peticion_sha256"), sha_bytes(b))
                    dif(donde, "petición: id, política, condición y frontera", [d.get("peticion_id"), pol, fila["condicion"]["id"], j],
                        [pet.get("id"), pet.get("politica"), pet.get("condicion"), pet.get("frontera")])
                    dif(donde, "petición: estado enviado", {"lecturas": lect, "canales": can}, pet.get("estado"))
                    dif(donde, "petición: base enviada", d.get("base"), pet.get("base"))
                rr = RV.ruta_respuesta(a.relevo, d.get("peticion_id"))
                if rv.get("respuesta_sha256"):
                    if not os.path.isfile(rr):
                        difs.append("%s · la respuesta registrada no está en %s" % (donde, a.relevo))
                    else:
                        b = open(rr, "rb").read()
                        r = json.loads(b.decode("utf-8"))
                        n["respuestas_comprobadas"] += 1
                        dif(donde, "huella de la respuesta", rv.get("respuesta_sha256"), sha_bytes(b))
                        util = rv.get("estado") == "respondida" and r.get("error") is None and (r.get("llamada") or {}).get("estado") != "error"
                        dr_, sh_ = P3.enmascara_rol(r.get("decision") if util else None, L)     # ceguera: nunca el texto
                        dif(donde, "decisión de la respuesta (un rol de fuera de la v2, por su código y su huella)",
                            [dec, d.get("rol_fuera_sha256")], [dr_, sh_])
                        ms = (r.get("llamada") or {}).get("mensaje_sha")
                        if K_ is not None and isinstance(ms, str) and len(ms) == 64 and os.path.isfile(rp):
                            try:
                                msg = K_.mensaje_desde_peticion(pet, (a.liberacion, L_sha), (a.calibracion, K_sha))
                                n["mensajes_rehechos"] += 1
                                dif(donde, "mensaje que vio el modelo (mensaje_sha rehecho desde la petición)", ms,
                                    msg["mensaje_sha"])
                            except Exception as ex:                # noqa: BLE001
                                difs.append("%s · el mensaje no se rehace desde la petición: %s" % (donde, ex))
                elif os.path.isfile(rr):
                    n["respuestas_tardias_sin_usar"] += 1             # llegó después del tope: no se usó (no es una diferencia)
    sin_fila_cortado = []
    if a.relevo and os.path.isdir(a.relevo):                   # A19 §1: las peticiones que ninguna fila nombra
        nombradas = {d.get("peticion_id") for f in filas for d in ((f.get("episodio") or {}).get("decisiones") or [])
                     + (f.get("decisiones_de_la_marca") or [])}
        for nm in sorted(os.listdir(a.relevo)):
            if nm.startswith(RV.PREFIJO_PETICION) and nm.endswith(".json"):
                pid = nm[len(RV.PREFIJO_PETICION):-5]
                if pid in nombradas:
                    continue
                et = pid.rsplit("_f", 1)[0]
                if et in cortadas:
                    sin_fila_cortado.append(pid)
                else:
                    difs.append("petición %s del relevo: ninguna fila la nombra%s (A19 §1)" % (
                        pid, "" if et in etiquetas else " y su ensayo no tiene fila"))
        n["peticiones_sin_fila_de_ensayos_cortados"] = len(sin_fila_cortado)
    if a.condiciones:                                          # L5: 24 × 3, con la regla del primer intento
        conds = json.load(open(a.condiciones))["condiciones"]
        for c in conds:
            for pol in c.get("orden") or []:
                intentos = parejas.get((c["id"], pol), [])
                _, estado = CM.AT.gobierna(intentos)
                n["filas_i4_saltadas"] += len(intentos) - len(CM.AT.intentos_que_cuentan(intentos))
                intentos = CM.AT.intentos_que_cuentan(intentos)          # T5: un I4 no es un intento
                n["parejas"] += 1
                n["parejas_" + estado] += 1
                if estado in ("vacia", "pendiente"):
                    difs.append("%s %s: sin ensayo que mande (%s)" % (c["id"], pol, estado))
                if len(intentos) > 2:
                    difs.append("%s %s: %d intentos (como mucho 2)" % (c["id"], pol, len(intentos)))
                if len(intentos) == 2 and not (intentos[0].get("atribucion") or {}).get("atribuible"):
                    difs.append("%s %s: una repetición sin un primer intento atribuible" % (c["id"], pol))
        de_mas = sorted(set(parejas) - {(c["id"], pol) for c in conds for pol in c.get("orden") or []})
        if de_mas:
            difs.append("ensayos de parejas que no están en las condiciones: %s" % de_mas[:5])
        n["parejas_esperadas"] = 3 * len(conds)
    print("repite.py · %s" % os.path.abspath(a.ensayos))
    print("  liberación %s… · calibración %s… · comun %s · mapa %s" % (L_sha[:16], K_sha[:16], CM.describe(), lector))
    print("  " + " · ".join("%s %d" % (k, v) for k, v in sorted(n.items())))
    if sin_fila_cortado:
        print("AVISO (A19 §1): %d petición(es) del relevo de ensayos cortados que ninguna fila nombra (llamadas que no cuentan): %s"
              % (len(sin_fila_cortado), ", ".join(sin_fila_cortado)))
    print("comprobado: --relevo %s · --condiciones %s · ensayos %s" % (
        "sí" if a.relevo else "no", "sí" if a.condiciones else "no", sha_bytes(open(a.ensayos, "rb").read())))
    if difs:
        print("%d DIFERENCIAS:" % len(difs))
        for x in difs:
            print("  - " + x)
        return 1
    print("0 diferencias")
    return 0


if __name__ == "__main__":
    sys.exit(main())
