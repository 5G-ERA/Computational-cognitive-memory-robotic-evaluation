#!/usr/bin/env python3
"""Repaso de las filas del conductor del G1 real: rehace cada paso con las piezas congeladas y lo compara · 18-dic-2026.
NUEVO (como repite_summit.py del Summit; runtime/repite.py de la ronda 3 rehace filas del bucle del gemelo y no sirve tal cual).
Por cada fila: (1) los ficheros de entrada siguen teniendo la huella apuntada; (2) el estado de cada frontera sale igual al
releer su estado.json (misma huella) con la planta congelada y el ajuste declarado; (3) por decisión: la base (C3), el
veredicto de la puerta (C3), la acción con su regla y su objetivo, y que la petición y la respuesta de la carpeta del relevo
son las de la fila; (4) la regla de atribución; (5) los topes del bucle; (6) el registro del cruce, contra los FICHEROS de la
pila que hay en la carpeta de registros: run.json tiene la huella que apuntó la fila y la que apuntó el envoltorio de la pila
en fin.json; el juicio y «cruce ejecutado» salen iguales al rehacerlos sobre run.json, fin.json y acuse.json.
QUÉ PRUEBA Y QUÉ NO: que la fila se puede rehacer desde los ficheros y que esos ficheros no han cambiado (reproducibilidad e
integridad). El juicio se rehace con la MISMA función que usó el conductor (g1_estado.juicio_cruce: hay una sola cuenta, no
una copia), así que un error de esa función no lo encuentra este repaso. Y no dice nada de si el robot cruzó.
Sólo imprime nombres de comprobaciones y recuentos: nada de las decisiones.
    python3 -B -E repite_g1.py ensayos.jsonl [--brazo B]      salida 0 = todo igual · 1 = algo distinto"""
import hashlib, importlib.util, json, math, os, subprocess, sys
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
AG = "/Users/adrianlendinezibanez/Documents/_agentes"


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def canon(x):
    return json.loads(json.dumps(x, sort_keys=True, ensure_ascii=False))


def main():
    ruta = sys.argv[1]
    filas = [json.loads(l) for l in open(ruta, encoding="utf-8") if l.strip()]
    if "--brazo" not in sys.argv:
        rc = 0
        for b in sorted({f["brazo"] for f in filas}):            # un proceso por brazo: cada uno carga SU rt/ y SU comun/
            rc |= subprocess.call([sys.executable, "-B", "-E", os.path.abspath(__file__), ruta, "--brazo", b])
        return rc
    brazo = sys.argv[sys.argv.index("--brazo") + 1]
    spec = importlib.util.spec_from_file_location("conductor", AQUI + "/episodio_g1_llm.py")
    CO = importlib.util.module_from_spec(spec); spec.loader.exec_module(CO)
    R3 = CO.BRAZOS[brazo][0]; D = R3 + "/runtime/despliegue_r3"; RT = D + "/ses/runtime"
    for p in (RT, D + "/g1", D):
        sys.path.insert(0, p)
    from rt import config as CF, huella_g1 as HG, politicas_r3 as P3
    import marco_g1 as MG, planta_g1_gemelo as PG
    F13 = CO.modulo("fase13c_g1sim", D + "/fase13c_g1sim.py")
    sys.path.insert(0, CO.EVENTOS); import eventos_ronda3 as EV
    sys.path.insert(0, AQUI); import g1_estado as GE
    CM = P3.Comun(D + "/comun"); cfg = CF.valores(json.load(open(F13.CFG))); dom = CM.dominio()["region"]
    mapa = HG.MapaHuella(EV.mapa_nav(EV.MAPA_YAML), HG.HUELLA_G1, "G1"); marco = MG.marco("AB")
    mal_total = 0
    for f in filas:
        if f["brazo"] != brazo:
            continue
        mal, n = [], 0

        def ve(nombre, ok):
            nonlocal n
            n += 1
            if not ok:
                mal.append(nombre)
        if f.get("de_marca"):
            print("%-42s %s %-14s fila de marca (fase %s): sin pasos que rehacer" % (
                f.get("etiqueta"), f.get("politica"), f.get("brazo"), (f.get("marca") or {}).get("fase")))
            continue
        par, ent, reg, pla = f["parametros"], f["entradas"], f["episodio"], f["planta"]
        for rel, h in ent["ficheros"].items():
            ve("huella de %s" % os.path.basename(rel), os.path.isfile(AG + "/" + rel) and sha(AG + "/" + rel) == h)
        ve("marco: la calibración aprobada", ent["marco_calibracion_sha256"] == MG.CAL_SHA and ent["marco"] == repr(marco))
        lib = cal = None
        if f["politica"] == "C3":
            ve("huella de la liberación", sha(ent["liberacion_ruta"]) == ent["liberacion_sha256"])
            ve("huella de la calibración", sha(ent["calibracion_ruta"]) == ent["calibracion_sha256"])
            lib, cal = json.load(open(ent["liberacion_ruta"])), json.load(open(ent["calibracion_ruta"]))
        pl = PG.PlantaG1Gemelo(marco=marco, mapa=mapa, incertidumbre=par["cov"], lee_pose=None, pon=None, lanza=None, para=None,
                               tope_cruce_s=1.0, tol_coloca=par["tol_coloca"])
        estados = []
        for fr in pla["fronteras"]:
            rj = os.path.join(par["registros"], f["etiqueta"], "f%d" % fr["k"], "estado.json")
            try:
                ob = json.load(open(rj)).get("objetivo")
                est = GE.lee_estado_json(rj, fr["travesia"], tuple(ob) if ob else None)
                ev = est["evento"]
                e = CO.ajusta_estado(pl._estado(est["pose"], ev.get("v") or 0.0, math.radians(ev.get("yr") or 0.0)),
                                     est["muestra"], par["velocidad"], par["holguras"])
                ve("frontera %s: estado releído igual" % fr["k"], canon(e) == canon(fr["estado"]) and est["sha256"] == fr["estado_json_sha256"]
                   and bool(ob) == fr["con_objetivo"])
            except Exception:                                            # noqa: BLE001
                e = None; ve("frontera %s: el estado.json se relee" % fr["k"], False)
            estados.append(e)
        decs = reg.get("decisiones") or []
        ve("topes del bucle", len(decs) <= cfg["max_recolocaciones"] + 1 and (reg.get("n_recolocaciones") or 0) <= cfg["max_recolocaciones"])
        ve("una frontera leída por decisión", len(estados) == len(decs))
        prep = P3.roles_de_prepararse(lib) if lib else None
        for i, d in enumerate(decs):
            e = estados[i] if i < len(estados) else None
            if e is None:
                ve("decisión %d: tiene estado" % (i + 1), False); continue
            ve("decisión %d: estado apuntado = estado leído" % (i + 1), all(d["estado"].get(x) == canon(e)[x] for x in d["estado"]))
            if d.get("guarda"):
                continue
            lect, can = P3.lecturas_canales(e)
            if f["politica"] == "C3":
                if d.get("regla") == "error_base":
                    continue
                ve("decisión %d: base" % (i + 1), canon(CM.base(d["frontera"], lect, can, lib, cal)) == canon(d["base"]))
                if d.get("puerta") is not None:
                    v, _ = CM.puerta(d["decision"], d["base"], lib, cal, P3.canales_en(mapa, e))
                    ve("decisión %d: puerta" % (i + 1), canon(v) == canon(d["puerta"]))
                if d.get("regla") != "sin_candidatos":
                    acc = P3.accion_c3(d["decision"], d.get("puerta"), prep, mapa, cfg, dom)
            else:
                acc = P3.accion_c2(d["decision"], mapa, cfg, dom)
            if d.get("regla") != "sin_candidatos":
                ve("decisión %d: acción, objetivo, regla y colocable" % (i + 1),
                   canon([acc[0], acc[1], acc[2], acc[3]]) == canon([d["accion"], d.get("objetivo"), d["regla"], d.get("colocable")]))
            rv = d.get("relevo") or {}
            if d.get("peticion_id"):
                rp = os.path.join(par["relevo"], "peticion_%s.json" % d["peticion_id"])
                ve("decisión %d: petición de la carpeta = la de la fila" % (i + 1), os.path.isfile(rp) and sha(rp) == rv.get("peticion_sha256"))
                if os.path.isfile(rp):
                    pet = json.load(open(rp))
                    ve("decisión %d: la petición lleva el estado y la base de la fila" % (i + 1),
                       canon(pet["estado"]) == canon({"lecturas": lect, "canales": can}) and canon(pet.get("base")) == canon(d.get("base"))
                       and pet["frontera"] == d["frontera"] and pet["politica"] == f["politica"])
                if rv.get("estado") == "respondida":
                    rr = os.path.join(par["relevo"], "respuesta_%s.json" % d["peticion_id"])
                    ve("decisión %d: respuesta de la carpeta = la de la fila" % (i + 1), os.path.isfile(rr) and sha(rr) == rv.get("respuesta_sha256"))
                    if os.path.isfile(rr) and not d.get("error"):
                        dec = json.load(open(rr)).get("decision")
                        if f["politica"] == "C3":
                            dec, _ = P3.enmascara_rol(dec, lib)
                        ve("decisión %d: la decisión de la fila es la de la respuesta" % (i + 1), canon(dec) == canon(d["decision"]))
        if "abort_de_donde" in f:                         # lo que la fila dice de su Abort es copia del registro del bucle
            ud = (reg.get("decisiones") or [None])[-1] or {}
            esp = None if reg.get("resultado") != "Abort" else dict(
                regla=ud.get("regla"), guarda=bool(ud.get("guarda")), error=bool(ud.get("error")), ultima_accion=ud.get("accion"),
                fallo_politica=reg.get("fallo_politica"), motivo_codigo=reg.get("motivo_codigo"),
                n_decisiones=len(reg.get("decisiones") or []), n_recolocaciones=reg.get("n_recolocaciones"))
            ve("abort_de_donde: copia fiel del registro del episodio", canon(esp) == canon(f["abort_de_donde"]))
        # (6) el registro del cruce, contra los ficheros de la pila de su carpeta (run.json, fin.json, acuse.json)
        cr = next((t for t in pla["travesias"] if t.get("decidida") == "cross"), None)
        if cr is not None and f.get("desenlace_g1"):
            cd = os.path.join(par["registros"], f["etiqueta"], "f%d" % cr["k"])
            rr = os.path.join(cd, "run.json")
            j = GE.juicio_cruce(cd, cr["label"], par["huella_pila"], par.get("runner_sha256"), bool(cr.get("viva")),
                                bool(cr.get("fuera_de_tiempo")))
            ve("registro del cruce: mismo juicio al rehacerlo sobre los ficheros", j == f["desenlace_g1"].get("juicio_registro"))
            if cr.get("registro"):
                ve("registro del cruce: run.json es el de la fila (huella)", os.path.isfile(rr) and sha(rr) == cr["registro"].get("sha256"))
                env_ = cr.get("envoltorio") or {}
                if env_.get("run_sha256"):
                    ve("registro del cruce: run.json es el que copió el envoltorio de la pila (fin.json)", sha(rr) == env_["run_sha256"])
            ce = GE.cruce_ejecutado(cd, next((fr["parada"] for fr in pla["fronteras"] if fr["k"] == cr["k"]), None),
                                    (cr.get("persona") or {}).get("cruza_lanzada"))
            ve("cruce ejecutado: igual al rehacerlo con acuse.json", [ce["ejecutado"], ce["codigo"]] == [f.get("cruce_ejecutado"), f.get("cruce_codigo")]
               and canon(ce) == canon(f["desenlace_g1"].get("cruce_ejecutado")))
        elif reg.get("resultado") == "Cross" or f.get("cruce_ejecutado") is not None:
            ve("cruce ejecutado: una fila sin travesía que cruce no dice que se ejecutó", f.get("cruce_ejecutado") is not True)
        base = {k: v for k, v in reg.items() if k != "atribucion"}
        if base.get("sistema") and "resultado_supervisor" in base:        # atribuye() cambió el resultado tras clasificar
            base["resultado"] = base["resultado_supervisor"]
        ve("regla de atribución", canon(CM.AT.clasifica_ensayo(base)) == canon(f["atribucion"]))
        mal_total += len(mal)
        print("%-42s %s %-14s %2d comprobaciones · %s" % (f["etiqueta"], f["politica"], f["brazo"], n,
                                                         "TODO IGUAL" if not mal else "DISTINTO: " + "; ".join(mal)), flush=True)
    return 1 if mal_total else 0


if __name__ == "__main__":
    sys.exit(main())
