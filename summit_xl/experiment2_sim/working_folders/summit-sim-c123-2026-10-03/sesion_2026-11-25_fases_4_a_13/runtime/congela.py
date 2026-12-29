#!/usr/bin/env python3
"""Escribe un congelado.json que politica_de_trabajo.py acepta · RONDA 3, 26-nov-2026 (REVISION_FINALES §2.2).

Mete en «ficheros», con su sha256 del disco: runtime_config, rango, los artefactos de cada política y TODO lo que
politica_de_trabajo.exigidos() pide. Las rutas se guardan relativas a la carpeta del congelado.

RONDA 4 (26-nov-2026, REVISION_RONDA3 §2.1–§2.3; runtime_humo/RONDA4.md):
  · --banco (una vez por banco: rvg_1 … rvg_4 en gpuedge, rva_K en la A6000), --guiones (rv_guiones) y --mundo-b1 (por
    defecto el mapa_fino/mapa_25mm_vano.yaml del PRIMER banco, el mismo que bucle_rt.py pone en MUNDO_B1): con ellos
    entran en «ficheros» los banco.sh, corre_rt.sh y cola_rt.sh MONTADOS de cada banco, ensayo.py, ensayo_rc.py, celda.py,
    sim2d.py y lo que importan, los mapas, salud_rc.py, analiza_v3.py y lo que importan, y el mundo de la guarda.
  · HOLGURA_ZONA: se apunta el valor del entorno al congelar (sin poner = sin poner).
  · se NIEGA si algún artefacto o el rango está marcado como falso o sintético (rt/falsas.py: la ruta o el contenido).
  · con C2 o C3, --llm-comun-de-las-politicas SHA es OBLIGATORIO: el sha256 del llm_comun.py con el que se escribieron las
    políticas (el «llm_comun_sha256» de validacion.json de la corrida de corre_llm.py, o el del manifiesto de su prep).
    Se niega si no es el del ../llm/llm_comun.py desplegado; si junto a una política hay un validacion.json, o la política
    trae «llm_comun_sha256», también tienen que casar. Sin validacion.json al lado, sólo con --sin-validacion "motivo".
    Se apunta en «llm_comun» y politica_de_trabajo y rt/carga.py lo comparan con el desplegado en cada arranque.
RONDA 5 (26-nov-2026, REVISION_RONDA4 §1.1 y §1.4; runtime_humo/RONDA5.md), con rt/procedencia.py:
  · G-A: con C2 o C3, se NIEGA si la política no sale de una corrida REAL de corre_llm.py: junto a ella (E1: en tanda_1/
    y tanda_2/) tienen que estar corrida.json con modo «real» y su autorización, validacion.json y los llamada_<k>.txt
    de las llamadas válidas, y casar entre sí (llamadas_validas, texto_sha256, un solo llm_comun). Esos ficheros entran
    en «ficheros» y se apunta «corridas». --sin-validacion YA NO EXISTE: una corrida seca (respuestas sintéticas) o de
    prueba no se congela por ningún camino.
  · G-D: con C2.5, --c25-sha SHA es OBLIGATORIO (los 64 caracteres, escritos por quien congela): tiene que ser el sha del
    joblib y el congelado.sha256 de su C25_CONGELADO.json. El C2.5 del 25-nov (b849b6de…, recogida v1, umbral 0,85) se
    niega siempre. Se imprime y se apunta en «c25»: sha256, umbral, regla, registros_entrenamiento (fichero, sha256, n,
    éxitos) y el sha del manifiesto. El bueno hoy es el C2.5 v2 de la recogida v2: 2a7d854c…f5fd, umbral 0,72.
RONDA 6 (26-nov-2026, REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md) · ACTA EN LISTA BLANCA:
  python3 congela.py --acta ACTA --acta-sha SHA [--nota …]
  · todo lo de arriba (políticas, configuración, rango, bancos, guiones, mundo, --c25-sha, llm_comun) SALE DEL ACTA, y
    HOLGURA_ZONA también (antes salía del entorno de quien congelaba: G3). Si el entorno trae una variable del experimento
    con otro valor que el acta (HOLGURA_ZONA=todo, SINC=0…), se NIEGA en vez de taparla;
  · cada fichero de «ficheros» tiene que estar en la lista blanca del acta con el mismo sha, y lo del acta tiene que casar
    con el disco (también el árbol ENTERO de cada corrida C2/C3); la política C2/C3 se REHACE desde sus llamada_k.txt con
    la preparación del acta (sin modelo, sin red) y tiene que dar su sha (G1);
  · el congelado va siempre a <rt del acta>/congelado.json y apunta «acta» {ruta, sha256, tipo}.
  construye(a, entorno) es la foto de las rondas 3–5; las baterías la usan sin acta (pruebas/congela_sin_acta.py) y un
  congelado así no tiene «acta» y NINGUNA puerta lo acepta.
NO decide nada: qué artefactos, qué configuración y qué rango son los de la evaluación lo dice quien lo lanza. Se niega a
pisar un fichero que ya existe.

  python3 congela.py --salida RT/congelado.json --runtime-config RT/config_runtime_p99_D2A.json --rango RANGO.json \
      --banco ../rvg_1 --banco ../rvg_2 --banco ../rvg_3 --banco ../rvg_4 --guiones ../rv_guiones \
      --politica B1 --politica C2.5=../c25/congelado_E0/c25_congelado.joblib --c25-sha SHA_DEL_JOBLIB \
      --politica C2=CORRIDA_C2/politica_consenso_C2.json --politica C3=CORRIDA_C3/politica_consenso_C3.json \
      --llm-comun-de-las-politicas SHA --nota "…"
"""
import argparse, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import politica_de_trabajo as PT   # noqa: E402  (las falsas, con rt/falsas.py a través de PT.falsas)
from rt import procedencia as PR   # noqa: E402  (RONDA 5: corridas reales y C2.5 elegido)
from rt import acta as AC          # noqa: E402  (RONDA 6: lista blanca)


def construye(a, entorno):
    """La foto del disco de las rondas 3–5 (sin escribirla): M y la carpeta del congelado. «entorno» = {"HOLGURA_ZONA": …}:
    desde la RONDA 6 lo da el ACTA (main), no la terminal de quien congela (REVISION_RONDA5 G3)."""
    if os.path.exists(a.salida):
        sys.exit("%s ya existe: no se pisa" % a.salida)
    D = os.path.dirname(os.path.abspath(a.salida))
    rel = lambda r: os.path.relpath(os.path.abspath(r), D)
    pols = {}
    for p in a.politica:
        nom, _, rutas = p.partition("=")
        pols[nom] = [rel(r) for r in rutas.split(",") if r]
    mundo = a.mundo_b1 or os.path.join(a.banco[0], "mapa_fino", "mapa_25mm_vano.yaml")
    M = dict(nota=a.nota, escrito=time.strftime("%F %T %Z"), politicas=pols, runtime_config=rel(a.runtime_config),
             rango=rel(a.rango), bancos=[rel(b) for b in a.banco], guiones=rel(a.guiones), mundo_b1=rel(mundo),
             entorno=dict(entorno))
    fa = PT.falsas(M, D)
    if fa:
        sys.exit("NO se congela: artefacto o rango marcado como FALSO o sintético: %s" % fa)
    if set(pols) & {"C2", "C3"}:
        f = os.path.join(D, "../llm/llm_comun.py")
        hay = PT.sha(f) if os.path.isfile(f) else None
        quiere = a.llm_comun_de_las_politicas
        if not quiere:
            sys.exit("NO se congela: hay C2/C3 y falta --llm-comun-de-las-politicas (sha del llm_comun que escribió las políticas)")
        if quiere != hay:
            sys.exit("NO se congela: el llm_comun.py desplegado (%s) no es el que escribió las políticas (%s)" % (hay, quiere))
        fuentes = ["--llm-comun-de-las-politicas"]; M["corridas"] = {}
        val = getattr(a, "llm_comun_validadas", None) or {}           # RONDA 15: dos llm_comun, sólo los que declara el acta
        bval = getattr(a, "llm_comun_base", None) or D
        for p in ("C2", "C3"):
            for r in pols.get(p, []):
                ar = os.path.join(D, r)
                d = json.load(open(ar))
                if d.get("llm_comun_sha256"):
                    m = PR.llm_de_corrida(p, d["llm_comun_sha256"], f, val.get(p), base=bval)
                    if m:
                        sys.exit("NO se congela: %s dice llm_comun %s: %s" % (r, d["llm_comun_sha256"], "; ".join(m)))
                    fuentes.append("%s:llm_comun_sha256" % r)
                try:                                                  # RONDA 5 (G-A): corrida REAL al lado
                    c = PR.corrida(ar)
                except PR.Rechazo as e:
                    sys.exit("NO se congela: %s: %s" % (p, e))
                m = PR.llm_de_corrida(p, c["llm_comun_sha256"], f, val.get(p), base=bval)
                if m:
                    sys.exit("NO se congela: la corrida de %s dice llm_comun %s ≠ %s: %s" % (p, c["llm_comun_sha256"], quiere, "; ".join(m)))
                for x in c["corridas"]:
                    fuentes.append("%s (validacion.json %s)" % (rel(x["carpeta"]), x["validacion_json_sha256"][:16]))
                M["corridas"][p] = dict(politica=r, n=c["n"], corridas=[dict(x, carpeta=rel(x["carpeta"])) for x in c["corridas"]])
                print("%s: corrida real · %s · llamadas válidas %s · autorización %s" % (
                    p, ", ".join(rel(x["carpeta"]) for x in c["corridas"]), sorted(int(k) for k in d.get("llamadas_validas") or []),
                    ", ".join(x["autorizacion_sha256"][:16] for x in c["corridas"])))
        M["llm_comun"] = dict(sha256_politicas=quiere, comprobado_con=fuentes, sin_validacion=None)
        if val:                                                       # RONDA 15: la validación con otro llm_comun, declarada
            ab_ = lambda r: r if os.path.isabs(r) else os.path.normpath(os.path.join(bval, r))
            M["llm_comun"]["validadas"] = {c: dict(sha256=x["sha256"], fichero=os.path.relpath(ab_(x["fichero"]), D),
                                                   equivalencia_sha256=x["equivalencia_sha256"]) for c, x in sorted(val.items())}
    if "C2.5" in pols:                                                # RONDA 5 (G-D): qué C2.5, a la vista
        if len(pols["C2.5"]) != 1:
            sys.exit("NO se congela: C2.5 lleva UN artefacto (el joblib)")
        if not a.c25_sha or not PR.HEX64.match(a.c25_sha):
            sys.exit("NO se congela: con C2.5 hace falta --c25-sha con los 64 caracteres del sha del joblib, escrito por quien congela")
        if a.c25_sha in PR.C25_RETIRADOS:
            sys.exit("NO se congela: --c25-sha %s: %s" % (a.c25_sha[:16], PR.C25_RETIRADOS[a.c25_sha]))
        try:
            c = PR.c25(os.path.join(D, pols["C2.5"][0]))
        except PR.Rechazo as e:
            sys.exit("NO se congela: %s" % e)
        if c["sha256"] != a.c25_sha:
            sys.exit("NO se congela: --c25-sha %s y el joblib %s es %s" % (a.c25_sha[:16], pols["C2.5"][0], c["sha256"][:16]))
        M["c25"] = dict(c, manifiesto=rel(c["manifiesto"]))
        print("C2.5: %s · sha %s · umbral %r (%s) · entrenado con %s registros (%s éxitos), sha %s · manifiesto %s" % (
            pols["C2.5"][0], c["sha256"], c["umbral"], c["regla_umbral"], c["registros_entrenamiento"].get("n"),
            c["registros_entrenamiento"].get("exitos"), str(c["registros_entrenamiento"].get("sha256"))[:16], rel(c["manifiesto"])))
    try:
        ex = PT.exigidos(M, D)
        M["ficheros"] = {os.path.relpath(r, D): PT.sha(r) for r in sorted(ex)}
        PT.llm_comun(M, D)                                            # el congelado que sale tiene que pasar (salvo la máquina)
        PT.procedencias(M, D)
    except PT.NoCasa as e:
        sys.exit("NO se congela: %s" % e)
    return M, D


def main():
    """RONDA 6: congela.py --acta RUTA --acta-sha SHA [--nota …]. TODO sale del acta (políticas, configuración, rango,
    bancos, guiones, mundo, --c25-sha, llm_comun, HOLGURA_ZONA), nada de la línea de órdenes ni del entorno; el congelado
    va a <rt del acta>/congelado.json y apunta «acta» {ruta, sha256, tipo}."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--acta", required=True); ap.add_argument("--acta-sha", required=True); ap.add_argument("--nota", default="")
    x = ap.parse_args()
    try:
        A = AC.lee(x.acta, x.acta_sha)
    except AC.Rechazo as e:
        sys.exit("NO se congela: %s" % e)
    V = AC.valores(A)
    fuera = ["%s=%r en el entorno y el acta dice %r" % (k, os.environ[k], V.get(k)) for k in AC.DE_EXPERIMENTO
             if k in os.environ and os.environ[k] != V.get(k)]
    if fuera:                                                         # RONDA 6 (G3): el entorno no decide; si lo intenta, se para
        sys.exit("NO se congela: %s" % "; ".join(fuera))
    RT = AC.ab(A, A["rt"]); pa = A.get("politicas") or {}
    a = argparse.Namespace(salida=os.path.join(RT, "congelado.json"), runtime_config=AC.ab(A, A["runtime_config"]),
                           rango=AC.ab(A, A["rango"]), banco=[AC.ab(A, b) for b in A["bancos"]], guiones=AC.ab(A, A["guiones"]),
                           mundo_b1=AC.ab(A, A["mundo_b1"]), llm_comun_de_las_politicas=(A.get("llm_comun") or {}).get("sha256"),
                           llm_comun_validadas=A.get("llm_comun_validacion"), llm_comun_base=A["_dir"],     # RONDA 15
                           c25_sha=(A.get("c25") or {}).get("sha256"), nota=x.nota or A.get("nota", ""),
                           politica=[p + ("=" + ",".join(AC.ab(A, r) for r in v) if v else "") for p, v in sorted(pa.items())])
    print("acta %s · sha %s · tipo %s%s" % (A["_ruta"], A["_sha"], A["tipo"], "   <<< DE PRUEBA >>>" if A["tipo"] != "evaluacion" else ""))
    print("HOLGURA_ZONA = %r (del acta)" % V.get("HOLGURA_ZONA"))
    M, D = construye(a, {"HOLGURA_ZONA": V.get("HOLGURA_ZONA")})
    M["acta"] = dict(ruta=os.path.relpath(A["_ruta"], D), sha256=A["_sha"], tipo=A["tipo"])
    malos = AC.comprueba_congelado(A, M, D) + AC.disco(A)
    for p in ("C2", "C3"):
        for r in pa.get(p, []):
            try:
                AC.corrida_en_acta(A, p, AC.ab(A, r))
                rec = AC.recalcula_desde_acta(A, p)
                print("%s: rehecha desde sus llamada_k.txt → sha %s = la política: %s" % (p, rec["sha256"][:16], rec["igual"]))
                if not rec["igual"]:
                    malos.append("%s: la política no sale de sus llamadas (rehecha %s ≠ %s)" % (p, rec["sha256"][:16], rec["politica_sha256"][:16]))
            except AC.Rechazo as e:
                malos.append(str(e))
    if malos:
        sys.exit("NO se congela: no casa con el acta (%d): %s" % (len(malos), "; ".join(malos[:8])))
    json.dump(M, open(a.salida, "w"), indent=1, ensure_ascii=False)
    print("escrito %s: %d políticas, %d ficheros, %d bancos · sha256 %s" % (a.salida, len(M["politicas"]), len(M["ficheros"]),
                                                                          len(M["bancos"]), PT.sha(a.salida)))


if __name__ == "__main__":
    main()
