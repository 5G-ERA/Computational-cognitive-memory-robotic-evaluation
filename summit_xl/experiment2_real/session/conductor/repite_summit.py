#!/usr/bin/env python3
"""Repaso de las filas del conductor del Summit real: rehace cada paso con las piezas congeladas y lo compara · 17-dic-2026.
NUEVO: runtime/repite.py de la ronda 3 rehace filas del bucle del G1 (clase S3) y no sirve tal cual para éstas.
Por cada fila: (1) los ficheros de entrada siguen teniendo la huella apuntada; (2) el estado de cada frontera sale igual al
releer su registro; (3) por decisión: la base (C3), el veredicto de la puerta (C3), la acción con su regla y su objetivo, y
que la petición y la respuesta de la carpeta del relevo son las de la fila; (4) la regla de atribución; (5) los topes del
bucle (≤ 3 decisiones, ≤ 2 recolocaciones); (6) (18-dic) que la salida guardada del kit liga cada registro a su parada y
que el desenlace (ficha, ligadura, plano, cruce ejecutado) sale igual de la ficha. Sólo imprime nombres de comprobaciones y recuentos: nada de las decisiones.
    python3 -B -E repite_summit.py ensayos.jsonl [--brazo B]      salida 0 = todo igual · 1 = algo distinto"""
import hashlib, importlib.util, json, os, subprocess, sys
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
    spec = importlib.util.spec_from_file_location("conductor", AQUI + "/episodio_summit_llm.py")
    CO = importlib.util.module_from_spec(spec); spec.loader.exec_module(CO)
    R3 = CO.BRAZOS[brazo][0]; D = R3 + "/runtime/despliegue_r3"; RT = D + "/ses/runtime"
    for p in (RT, D + "/g1", D):
        sys.path.insert(0, p)
    from rt import config as CF, huella_g1 as HG, politicas_r3 as P3
    F13 = CO.modulo("fase13c_g1sim", D + "/fase13c_g1sim.py")
    sys.path.insert(0, CO.EVENTOS); import eventos_ronda3 as EV
    sys.path.insert(0, AQUI); import summit_estado as SE
    kit = CO.modulo("pre_cruce_a_pose_kit", CO.KIT_POSE)
    CO.G_DE_PUERTA = HG.G.de_puerta
    CM = P3.Comun(D + "/comun"); cfg = CF.valores(json.load(open(F13.CFG))); dom = CM.dominio()["region"]
    mapa_nav = EV.mapa_nav(EV.MAPA_YAML); pk = (kit.CX, kit.CY, kit.EJE)
    original = P3.lecturas_canales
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
        if f.get("de_marca"):                             # (18-dic) fila de un ensayo cortado: sale de su marca, no hay pasos que rehacer
            print("%-34s %s %-14s fila de marca (fase %s): sin pasos que rehacer" % (
                f.get("etiqueta"), f.get("politica"), f.get("brazo"), (f.get("marca") or {}).get("fase")))
            continue
        par, ent, reg = f["parametros"], f["entradas"], f["episodio"]
        for rel, h in ent["ficheros"].items():
            ve("huella de %s" % os.path.basename(rel), os.path.isfile(AG + "/" + rel) and sha(AG + "/" + rel) == h)
        lib = cal = None
        if f["politica"] == "C3":
            ve("huella de la liberación", sha(ent["liberacion_ruta"]) == ent["liberacion_sha256"])
            ve("huella de la calibración", sha(ent["calibracion_ruta"]) == ent["calibracion_sha256"])
            lib, cal = json.load(open(ent["liberacion_ruta"])), json.load(open(ent["calibracion_ruta"]))
        mapa = CO.MapaSummit(HG.MapaHuella(mapa_nav, HG.HUELLA_SUMMIT, "Summit XL"), par["lectura"], pk, SE)
        estados = []
        for fr in f["planta"]["fronteras"]:
            try:
                e = SE.lee(fr["registro"], EV, mapa_nav, par["lectura"], pk)
                ve("frontera %s: estado releído igual" % fr["k"],
                   canon({x: e[x] for x in e if x != "_summit"}) == canon(fr["estado"]) and e["_summit"]["registro_sha"] == fr["registro_sha"])
            except Exception:                                            # noqa: BLE001
                e = None; ve("frontera %s: el registro se relee" % fr["k"], False)
            estados.append(e)
        decs = reg.get("decisiones") or []
        ve("topes del bucle", len(decs) <= cfg["max_recolocaciones"] + 1 and (reg.get("n_recolocaciones") or 0) <= cfg["max_recolocaciones"])
        prep = P3.roles_de_prepararse(lib) if lib else None
        for i, d in enumerate(decs):
            e = estados[i] if i < len(estados) else None
            if e is None:
                ve("decisión %d: tiene estado" % (i + 1), False); continue
            ve("decisión %d: estado apuntado = estado leído" % (i + 1), all(d["estado"].get(x) == canon(e[x]) for x in d["estado"]))
            if d.get("guarda"):
                continue
            lect, can = original(e)
            if par["laser"] == "registro":
                lect = dict(lect, laser_min_m=e.get("laser_min_m"))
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
        pl = f["planta"]                                  # (18-dic, revisión) lo que liga cada registro a SU parada y el desenlace
        lit = pl.get("literales") or {}
        for es in pl.get("esperas") or []:
            if "salida_kit_sha256" not in es:
                continue
            rk = os.path.join(pl["registros"], es["id"], "salida_kit_registro.txt")
            ok = os.path.isfile(rk) and sha(rk) == es["salida_kit_sha256"]
            if ok:
                lin = open(rk, encoding="utf-8", errors="replace").read().splitlines()
                pre = lit["registro_de"].format(ID=es["id"])
                ok = any(x.startswith(lit["esperando"]) for x in lin) and any(
                    x.startswith(pre) and ("/%s/%s/salidas/registro.jsonl" % (es["lote_kit"], es["id"])) in x for x in lin)
                if ok and "registro_fijo_esperando" in lit:   # (18-dic, kit 20261218) y la línea fija, entera, de ESE número
                    pf = lit["registro_fijo_esperando"].split("{ID}")[0]
                    ok = [x.rstrip() for x in lin if x.startswith(pf)] == [lit["registro_fijo_esperando"].replace("{ID}", es["id"])]
            ve("parada %s: la salida guardada del kit dice que esperaba, con ese número y ese lote" % es["id"], ok)
        if pl.get("kit_20261218"):                        # (18-dic) cada «donde» y la lectura de B1, contra sus ficheros
            col = ((f.get("parametros") or {}).get("modos") or {}).get("colocado_a_mano")
            for d in pl.get("donde") or []:
                if d.get("salida_sha256"):
                    p_ = d.get("punto") or [None]
                    kp = dict(AX=p_[0], LAT=p_[1], RUM=p_[2]) if p_[0] is not None else None
                    ok = (os.path.isfile(d["ruta"]) and sha(d["ruta"]) == d["salida_sha256"]
                          and CO.comprueba_donde(lit, d["ruta"], col, kp) == d["comprobacion"])
                    ve("«donde» %s: la salida guardada da la misma comprobación (%s)" % (d.get("k"), d.get("comprobacion")), ok)
            b1 = ((f.get("parametros") or {}).get("modos") or {}).get("b1_variante")
            if b1:
                ve("variante de llegada: la lectura de B1 es la de la fila", os.path.isfile(b1["mira"]) and sha(b1["mira"]) == b1["mira_sha256"])
        ids = [x["id"] for x in pl.get("fronteras") or []]
        shs = [x["registro_sha"] for x in pl.get("fronteras") or []]
        ve("fronteras: ni número ni registro repetidos en el episodio", len(set(ids)) == len(ids) and len(set(shs)) == len(shs))
        ds = f.get("desenlace_summit") or {}
        if ds.get("ficha_sha256"):
            rf = os.path.join(pl["registros"], ds["id"], "FICHA_%s.json" % ds["id"])
            ok = os.path.isfile(rf) and sha(rf) == ds["ficha_sha256"]
            if ok:
                F = json.load(open(rf, encoding="utf-8"))
                fin = str(F.get("fin") or "").split(" ")[0][:40] or None
                lig = F.get("ligada_a_esta_sombra")
                ok = (F.get("id") == ds["id"] and fin == ds.get("fin_kit") and lig == ds.get("ficha_ligada")
                      and ds.get("cruzado_por_plano_kit") == (F.get("cruzado_por_plano") if lig is True else None)
                      and ds.get("cruce_ejecutado") == (None if fin is None else fin in lit["fin_del_cruce"]))
                if ok and "fin_clase" in ds:             # (18-dic, kit 20261218) la clase de la FIN
                    ok = CO.clase_fin(lit, F.get("fin")) == ds["fin_clase"]
            ve("desenlace: ficha, ligadura, plano y cruce ejecutado salen igual de la ficha", ok)
        if ds.get("salida_cruza_sha256"):                 # (18-dic, kit 20261218) lo que dejó la orden «cruza»
            rc_ = os.path.join(pl["registros"], ds["id"], "salida_kit_cruza.txt")
            ve("desenlace: la salida guardada de «cruza» da la misma clase (%s)" % ds.get("salida_cruza"),
               os.path.isfile(rc_) and sha(rc_) == ds["salida_cruza_sha256"] and CO.clase_salida_cruza(lit, rc_) == ds.get("salida_cruza"))
        if "cruce_ejecutado" in f:
            ve("fila: cruce_ejecutado = el del desenlace", f["cruce_ejecutado"] == ds.get("cruce_ejecutado"))
        ve("regla de atribución", canon(CM.AT.clasifica_ensayo({k: v for k, v in reg.items() if k != "atribucion"})) == canon(f["atribucion"]))
        mal_total += len(mal)
        print("%-34s %s %-14s %2d comprobaciones · %s" % (f["etiqueta"], f["politica"], f["brazo"], n,
                                                         "TODO IGUAL" if not mal else "DISTINTO: " + "; ".join(mal)), flush=True)
    return 1 if mal_total else 0


if __name__ == "__main__":
    sys.exit(main())
