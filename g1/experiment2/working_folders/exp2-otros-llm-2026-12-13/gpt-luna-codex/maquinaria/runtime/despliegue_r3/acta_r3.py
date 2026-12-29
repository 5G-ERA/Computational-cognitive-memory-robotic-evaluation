#!/usr/bin/env python3
"""Acta de la ronda 3: fija el código del despliegue por árbol y por sha (PLAN_RONDA3_v3.md C.9) · 3-dic-2026.

ACTA_R3.json dice el sha256 de CADA fichero de código del despliegue y el de cada árbol (líneas «ruta⇥sha256» ordenadas, como
rt/procedencia.arbol: un fichero de más, de menos o cambiado cambia el árbol). comun/ (la copia de maquinaria/comun) va por su
árbol y fichero a fichero, con su origen. Lleva también las entradas: las condiciones (condiciones_ronda3.json, B17 de la
coordinación del 3-dic: el generador de la ronda 2 con la semilla 3100230702 que eligió Adrián; ya no es un hueco) y, como
huecos que se rellenan antes de correr de verdad, la liberación v2 y la calibración de S3 (salen de las tandas de C3). Con
algún hueco, el bucle sólo corre en seco. Además, en real, el bucle exige el dominio del objetivo aprobado (comun/) y el
preregistro congelado (<despliegue>/PREREGISTRO_RONDA3.md con el sha de comun/entradas.PREREGISTRO_SHA).

El bucle (fase13c_g1sim.py) comprueba el acta al arrancar con el sha TECLEADO (--acta-sha), como el acta de las rondas
anteriores: el acta no puede llevar su propio sha.

    $PY acta_r3.py escribe [--rehaz] [--ronda2 CARPETA]   escribe ACTA_R3.json (necesita numpy: la huella de las celdas del mapa)
    $PY acta_r3.py comprueba --acta-sha SHA              lo mismo que mira el bucle al arrancar (sólo biblioteca estándar)
    $PY acta_r3.py manifiesto                            MANIFIESTO.txt: sha256 y tamaño de todo lo que hay en el despliegue

En el Mac, además, el acta apunta qué cambió respecto a la ronda 2 (fichero a fichero) y qué no se copió, y por qué.
"""
import argparse
import ast
import hashlib
import json
import os
import stat
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
NOMBRE, MANIFIESTO = "ACTA_R3.json", "MANIFIESTO.txt"
ESQUEMA = "acta_ronda3/1"
RAIZ_CODIGO = ("fase13c_g1sim.py", "acta_r3.py")
ARBOLES = ("ses/runtime", "ses/comun", "g1", "mapa", "rango")
ENTRADAS = {"condiciones": "condiciones_ronda3.json", "liberacion": "liberacion_v2.json", "calibracion": "calibracion_S3.json"}
COMUN = "comun"
FUERA_DEL_MANIFIESTO = (MANIFIESTO, "salidas", "relevo", "__pycache__")
MAPA_YAML = "mapa/rbk_2026_09_17_16_23_20.yaml"

AG = "/Users/adrianlendinezibanez/Documents/_agentes"
RONDA2 = AG + "/exp2-g1-ronda2-2026-12-01/prueba/despliegue"
R3 = AG + "/exp2-g1-ronda3-2026-12-03"
# OTROS-LLM, brazo gpt-luna-codex (14-dic): comun/ sale de la maquinaria de ESTE brazo (la de Kimi: R3 + "/maquinaria/comun")
COMUN_ORIGEN = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/comun"   # de aquí se copia comun/ (rsync, sin __pycache__)
MANIFIESTO_COMUN = R3 + "/maquinaria/pruebas/comun/MANIFIESTO.txt"
DOCUMENTOS = {"PLAN_RONDA3_v3.md": R3 + "/PLAN_RONDA3_v3.md", "PLAN_RONDA3_v2.md": R3 + "/PLAN_RONDA3_v2.md",
              "CONTRATO_INTERFACES.md": R3 + "/maquinaria/CONTRATO_INTERFACES.md", "ENTRADAS_PERSONAS.md": R3 + "/ENTRADAS_PERSONAS.md",
              "ENTRADAS_ENMIENDA_DOMINIO.md": R3 + "/ENTRADAS_ENMIENDA_DOMINIO.md",
              "REVISION_PLAN_RONDA3.md": R3 + "/revision/REVISION_PLAN_RONDA3.md", "eventos_ronda3.py": R3 + "/eventos/eventos_ronda3.py",
              "eventos_S3.jsonl": R3 + "/eventos/eventos_S3.jsonl", "eventos_TB_v2.jsonl": R3 + "/eventos/eventos_TB_v2.jsonl",
              "REVISION_CODIGO_RONDA3.md": R3 + "/revision/REVISION_CODIGO_RONDA3.md",
              # ARREGLOS_REVISION_CODIGO.md NO va aquí: es el informe sobre esta acta y lleva su sha (sería circular)
              "PREREGISTRO_RONDA3.md": R3 + "/PREREGISTRO_RONDA3.md",
              # las enmiendas del preregistro (6-dic): S1b, el segundo intento de S1, las exige en real
              "PREREGISTRO_RONDA3_ENMIENDA_A1.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A1.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A2.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A2.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A3.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A3.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A4.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A4.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A5.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A5.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A6.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A6.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A7.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A7.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A8.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A8.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A9.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A9.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A10.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A10.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A11.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A11.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A12.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A12.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A13.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A13.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A14.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A14.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A15.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A15.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A16.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A16.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A17.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A17.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A18.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A18.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A19.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A19.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A20.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A20.md",
              "PREREGISTRO_RONDA3_ENMIENDA_A21.md": R3 + "/PREREGISTRO_RONDA3_ENMIENDA_A21.md",
              "genera_condiciones_r3.py": R3 + "/maquinaria/runtime/genera_condiciones_r3.py",
              "condiciones_ronda3_lhs.json": R3 + "/maquinaria/runtime/condiciones/condiciones_ronda3_lhs.json",
              "analiza_r3.py": R3 + "/maquinaria/runtime/analiza_r3.py", "repite.py": R3 + "/maquinaria/runtime/repite.py",
              # G-A: escribe comun/rejilla_objetivo_g1.json (que va en el árbol de comun/ y en entradas.REJILLA_OBJETIVO)
              "genera_rejilla_objetivo.py": R3 + "/maquinaria/runtime/genera_rejilla_objetivo.py"}


def _enmiendas_vigentes():
    """Las enmiendas vigentes, de la copia de comun/entradas de este despliegue (ENMIENDAS_VIGENTES: una sola lista, revisión
    del código de S1f, L2), leídas sin importarla (ast): el acta las fija todas por su huella."""
    arbol = ast.parse(open(os.path.join(AQUI, "comun", "entradas.py"), encoding="utf-8").read())
    val = {}
    for n in arbol.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and \
                n.targets[0].id.startswith("ENMIENDA"):
            try:
                val[n.targets[0].id] = ast.literal_eval(n.value)
            except ValueError:
                v = n.value                               # sumas de tuplas y nombres: se resuelven con lo ya leído
                def ev_(x):
                    if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
                        return ev_(x.left) + ev_(x.right)
                    if isinstance(x, ast.Name):
                        return val[x.id]
                    if isinstance(x, ast.Tuple):
                        return tuple(ev_(e) for e in x.elts)
                    return ast.literal_eval(x)
                val[n.targets[0].id] = ev_(v)
    return val["ENMIENDAS_VIGENTES"]


for _nombre, _sha in _enmiendas_vigentes():
    DOCUMENTOS.setdefault(_nombre, R3 + "/" + _nombre)
QUE_CAMBIA = {
    "fase13c_g1sim.py": "(c) el bucle de la ronda 3, desde fase13b_g1sim.py v2; (e)–(j) tras la revisión del código: la regla "
                        "escrita de atribución con una repetición, M6, el dominio, el preregistro, TOL_COLOCA y el tope de 1920 s",
    "g1/planta_g1_gemelo.py": "(a) el estado mide con la caja que declara el mapa (la del G1); un MapaNav a secas no se acepta; "
                              "comprueba_pose (M6)",
    "ses/runtime/rt/supervisor.py": "M6 (la pose releída antes de ejecutar) y los motivos de parada registrados en el momento, "
                                    "para la regla de atribución",
    "ses/runtime/rt/politicas.py": "(a) colocable mide con la caja que declara el mapa (la del G1); nota de la ronda 3 en el docstring",
    "ses/runtime/rt/huella_g1.py": "(a) nuevo: la caja del G1 sobre el mapa de la oficina, el cálculo de eventos_ronda3.py",
    "ses/runtime/rt/relevo.py": "(b) nuevo: petición y respuesta por ficheros, con tope",
    "ses/runtime/rt/politicas_r3.py": "(b) nuevo: PoliticaC3Episodio y PoliticaC2Episodio (base, puerta, acción y registro); la "
                                      "guarda común del dominio del objetivo",
    "acta_r3.py": "(d) nuevo: escribe y comprueba esta acta",
}
QUITADOS = {
    "politicas/": "las políticas congeladas de la ronda 2: en la ronda 3 C2 y C3 preguntan en cada frontera (no se copian)",
    "ses/c25/": "C2.5 se quita",
    "ses/llm/": "sólo lo usaban las C2/C3 congeladas (rt/politicas.PoliticaLLM); comun/ lleva su copia del evaluador",
    "ses/runtime/memo_holguras_nav.json": "holguras con la huella del Summit guardadas por pose: cargarla devolvería las del Summit",
    "rango/rango_union.json": "sólo lo usaban C2-A, C2.5-A, C2-A2 y C2.5-A2, que no se corren",
    "condiciones_ronda2.json": "las condiciones de la ronda 2; la ronda 3 lleva otras (condiciones_ronda3.json, B17)",
    "DISENO_RONDA2.md, CORRECCIONES_RONDA2.md, PRUEBA_RONDA2.md, ADENDA_PRUEBA_R2.md": "documentos de la ronda 2; los de la ronda 3 "
                                                                                     "van por huella en «documentos»",
}


class Rechazo(Exception):
    pass


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _lineas_arbol(carpeta):
    """Las líneas de rt/procedencia.arbol (l.135–147): «ruta_relativa⇥sha256», sin __pycache__ ni .pyc, sin seguir enlaces."""
    lin = []
    for raiz, dirs, fs in os.walk(carpeta):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(fs):
            if f.endswith(".pyc"):
                continue
            r = os.path.join(raiz, f)
            lin.append("%s\t%s" % (os.path.relpath(r, carpeta), sha(r) if os.path.isfile(r) else "NO_ES_FICHERO"))
    return sorted(lin)


def arbol(carpeta):
    """= rt/procedencia.arbol: sha256 de las líneas ordenadas más un salto de línea final, y su número."""
    lin = _lineas_arbol(carpeta)
    return dict(sha256=hashlib.sha256(("\n".join(lin) + "\n").encode("utf-8")).hexdigest(), n=len(lin))


def arbol_raiz(aqui):
    lin = sorted("%s\t%s" % (r, sha(os.path.join(aqui, r))) for r in RAIZ_CODIGO)
    return dict(sha256=hashlib.sha256(("\n".join(lin) + "\n").encode("utf-8")).hexdigest(), n=len(lin))


def ficheros_codigo(aqui):
    out = {r: sha(os.path.join(aqui, r)) for r in RAIZ_CODIGO}
    for a in ARBOLES:
        for l in _lineas_arbol(os.path.join(aqui, a)):
            rel, s = l.split("\t")
            out[os.path.join(a, rel)] = s
    return dict(sorted(out.items()))


def arboles(aqui):
    out = {"raiz": arbol_raiz(aqui)}
    out.update({a: arbol(os.path.join(aqui, a)) for a in ARBOLES})
    return out


def constantes(aqui):
    """Las constantes de primer nivel del bucle que deciden la prueba (informativo: ya van fijadas por el sha del bucle)."""
    quiero = ("POLITICAS", "TOPE_RELEVO_S", "MAX_SISTEMA", "MAX_RELEVO_SEGUIDOS", "TOPE_TRAVESIA_S", "TOPE_PLANTA_S", "TOL_COLOCA",
              "HUELLA_PILA", "RELEVO_CONTRATO", "PASO_RELEVO_S", "LATIDO_MAX_S")
    out = {}
    for n in ast.parse(open(os.path.join(aqui, "fase13c_g1sim.py"), encoding="utf-8").read()).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in quiero:
            try:
                out[n.targets[0].id] = ast.literal_eval(n.value)
            except ValueError:
                out[n.targets[0].id] = ast.get_source_segment(open(os.path.join(aqui, "fase13c_g1sim.py"), encoding="utf-8").read(), n.value)
    return out


def celdas_del_mapa(aqui):
    """Huella de las celdas ocupadas del mapa, leídas sin PIL (rt/huella_g1): el bucle la compara con las que lee él."""
    sys.path.insert(0, os.path.join(aqui, "ses", "runtime"))
    from rt import huella_g1 as HG                                    # noqa: E402  (numpy)
    m = HG.mapa_nav_sin_pil(os.path.join(aqui, MAPA_YAML))
    return dict(sha256=HG.sha_celdas(m), n=int(len(m.c)), lector="sin PIL (rt/huella_g1.mapa_nav_sin_pil)",
                huella_g1_m=list(HG.HUELLA_G1))


def entradas(aqui):
    out = {}
    for k, n in ENTRADAS.items():
        r = os.path.join(aqui, n)
        out[k] = dict(fichero=n, sha256=sha(r) if os.path.isfile(r) else None)
    return out


def comun(aqui):
    c = os.path.join(aqui, COMUN)
    if not os.path.isdir(c):
        return dict(carpeta=COMUN, arbol=None, ficheros=None)
    return dict(carpeta=COMUN, arbol=arbol(c), ficheros=dict(sorted((l.split("\t")[0], l.split("\t")[1]) for l in _lineas_arbol(c))))


def ronda2(aqui, r2):
    if not r2 or not os.path.isdir(r2):
        return None
    mio, cambiados, nuevos, iguales = ficheros_codigo(aqui), [], [], 0
    for rel, s in mio.items():
        r2_rel = "fase13b_g1sim.py" if rel == "fase13c_g1sim.py" else rel
        p = os.path.join(r2, r2_rel)
        if os.path.isfile(p):
            s2 = sha(p)
            if s2 == s:
                iguales += 1
            else:
                cambiados.append(dict(ruta=rel, ruta_ronda2=r2_rel, sha256_ronda2=s2, sha256_ronda3=s, que=QUE_CAMBIA.get(rel, "¿?")))
        else:
            nuevos.append(dict(ruta=rel, sha256=s, que=QUE_CAMBIA.get(rel, "¿?")))
    return dict(carpeta=r2, fase13b_g1sim_sha256=sha(os.path.join(r2, "fase13b_g1sim.py")), iguales=iguales,
                cambiados=cambiados, nuevos=nuevos, no_copiados=QUITADOS)


def origen_comun(aqui):
    """De dónde sale la copia de comun/ (en el Mac): la de maquinaria/comun, y si casa con el MANIFIESTO de su agente."""
    if not os.path.isdir(COMUN_ORIGEN) or not os.path.isdir(os.path.join(aqui, COMUN)):
        return None
    out = dict(carpeta=COMUN_ORIGEN, arbol=arbol(COMUN_ORIGEN))
    out["copia_igual_que_el_origen"] = out["arbol"] == arbol(os.path.join(aqui, COMUN))
    if os.path.isfile(MANIFIESTO_COMUN):
        lista = {}
        for l in open(MANIFIESTO_COMUN, encoding="utf-8"):
            if l.strip() and "  " in l:
                h, n = l.rstrip("\n").split("  ", 1)
                if n.startswith(COMUN + "/"):
                    lista[n[len(COMUN) + 1:]] = h
        copia = comun(aqui)["ficheros"] or {}
        out["manifiesto_de_su_agente"] = dict(fichero=MANIFIESTO_COMUN, sha256=sha(MANIFIESTO_COMUN),
                                              casan=sorted(k for k in copia if lista.get(k) == copia[k]),
                                              no_casan=sorted(k for k in copia if lista.get(k) != copia[k]))
    return out


def calcula(aqui=AQUI, r2=RONDA2):
    return dict(
        esquema=ESQUEMA, escrito=time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        escritor=dict(fichero="acta_r3.py", sha256=sha(os.path.join(aqui, "acta_r3.py"))),
        nota=("Ronda 3 del Experimento 2, la prueba por episodio en el G1 simulado. Código fijado por fichero y por árbol. Los huecos "
              "(sha256 null) se rellenan antes de correr de verdad y se reescribe el acta (escribe --rehaz); con alguno, el bucle sólo "
              "corre en seco. Las desviaciones declaradas y las decisiones aplicadas, en LEEME.md."),
        codigo=dict(ficheros=ficheros_codigo(aqui), arboles=arboles(aqui)),
        comun=dict(comun(aqui), origen=origen_comun(aqui)), entradas=entradas(aqui), mapa_celdas=celdas_del_mapa(aqui),
        constantes=constantes(aqui),
        leeme=dict(fichero="LEEME.md", sha256=sha(os.path.join(aqui, "LEEME.md")) if os.path.isfile(os.path.join(aqui, "LEEME.md")) else None),
        documentos={k: (sha(v) if os.path.isfile(v) else None) for k, v in DOCUMENTOS.items()},
        ronda2=ronda2(aqui, r2))


def escribe(aqui=AQUI, r2=RONDA2, rehaz=False):
    ruta = os.path.join(aqui, NOMBRE)
    if os.path.exists(ruta):
        if not rehaz:
            raise SystemExit("ya existe %s: no se sobrescribe sin --rehaz" % ruta)
        os.chmod(ruta, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    A = calcula(aqui, r2)
    b = (json.dumps(A, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    with open(ruta, "wb") as f:
        f.write(b)
    os.chmod(ruta, 0o444)
    return ruta, hashlib.sha256(b).hexdigest(), A


def comprueba(aqui, ruta, sha_tecleado):
    """(acta, huecos). Rechazo si el acta no es la tecleada o si algún fichero o árbol de código no casa con ella."""
    with open(ruta, "rb") as f:
        b = f.read()
    h = hashlib.sha256(b).hexdigest()
    if not sha_tecleado or h != sha_tecleado.strip().lower():
        raise Rechazo("el acta %s tiene sha256 %s y se tecleó %s" % (ruta, h, sha_tecleado))
    A = json.loads(b.decode("utf-8"))
    if A.get("esquema") != ESQUEMA:
        raise Rechazo("esquema %r, se espera %r" % (A.get("esquema"), ESQUEMA))
    mal = []
    for rel, s in A["codigo"]["ficheros"].items():
        p = os.path.join(aqui, rel)
        if not os.path.isfile(p):
            mal.append("falta %s" % rel)
        elif sha(p) != s:
            mal.append("%s cambió (sha256 %s…, el acta dice %s…)" % (rel, sha(p)[:16], s[:16]))
    ahora = arboles(aqui)
    for k, t in A["codigo"]["arboles"].items():
        if ahora.get(k) != t:
            mal.append("el árbol %s no es el del acta (%s, el acta dice %s)" % (k, ahora.get(k), t))
    if mal:
        raise Rechazo("el código no es el del acta: " + "; ".join(mal))
    huecos = []
    for k, e in A["entradas"].items():
        p = os.path.join(aqui, e["fichero"])
        if e["sha256"] is None:
            huecos.append(k)
        elif not os.path.isfile(p) or sha(p) != e["sha256"]:
            raise Rechazo("la entrada %s (%s) no es la del acta" % (k, e["fichero"]))
    c = A["comun"]
    if c["arbol"] is None:
        huecos.append("comun")
    elif not os.path.isdir(os.path.join(aqui, c["carpeta"])) or arbol(os.path.join(aqui, c["carpeta"])) != c["arbol"]:
        raise Rechazo("comun/ no es el del acta")
    return A, huecos


def manifiesto(aqui=AQUI):
    filas = []
    for raiz, dirs, fs in os.walk(aqui):
        dirs[:] = sorted(d for d in dirs if d not in FUERA_DEL_MANIFIESTO)
        for f in sorted(fs):
            r = os.path.join(raiz, f)
            rel = os.path.relpath(r, aqui)
            if rel in FUERA_DEL_MANIFIESTO or f.endswith(".pyc"):
                continue
            filas.append((rel, sha(r), os.path.getsize(r)))
    filas.sort()
    acta = os.path.join(aqui, NOMBRE)
    cab = ["MANIFIESTO de %s · %s" % (aqui, time.strftime("%Y-%m-%d %H:%M:%S %Z")),
           "acta: %s  sha256 %s (se teclea al lanzar: --acta-sha)" % (NOMBRE, sha(acta) if os.path.isfile(acta) else "(no hay)"),
           "sha256  bytes  ruta"]
    texto = "\n".join(cab + ["%s  %d  %s" % (s, n, rel) for rel, s, n in filas]) + "\n"
    ruta = os.path.join(aqui, MANIFIESTO)
    if os.path.exists(ruta):
        os.chmod(ruta, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
    os.chmod(ruta, 0o444)
    return ruta, texto


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="orden", required=True)
    e = sp.add_parser("escribe")
    e.add_argument("--rehaz", action="store_true")
    e.add_argument("--ronda2", default=RONDA2)
    c = sp.add_parser("comprueba")
    c.add_argument("--acta-sha", required=True)
    sp.add_parser("manifiesto")
    a = ap.parse_args()
    if a.orden == "escribe":
        ruta, h, A = escribe(AQUI, a.ronda2, a.rehaz)
        print("%s  %s" % (h, ruta))
        print("huecos: %s" % ([k for k, x in A["entradas"].items() if x["sha256"] is None] + ([] if A["comun"]["arbol"] else ["comun"])))
        return 0
    if a.orden == "comprueba":
        try:
            A, huecos = comprueba(AQUI, os.path.join(AQUI, NOMBRE), a.acta_sha)
        except Rechazo as ex:
            print("NO PASA: %s" % ex)
            return 1
        print("PASA: %d ficheros de código y %d árboles como en el acta · huecos: %s" % (
            len(A["codigo"]["ficheros"]), len(A["codigo"]["arboles"]), huecos or "ninguno"))
        return 0
    ruta, texto = manifiesto(AQUI)
    print(texto, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
