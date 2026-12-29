#!/usr/bin/env python3
"""Imprime, para el shell de corre_rt.sh, la política de un trabajo «RT_<política>__<trial_id>» y sus ficheros congelados.
congelado.json = {"politicas": {"C2": [rutas], "C2.5": [ruta], "C3": [rutas], "B1": []}, "runtime_config": ruta,
"rango": ruta, "bancos": [rutas], "guiones": ruta, "mundo_b1": ruta, "entorno": {...}, "llm_comun": {...},
"ficheros": {ruta: sha256}}; si algo no casa, no imprime nada útil y sale con error (exit 3).

RONDA 3 (26-nov-2026, REVISION_FINALES §2.2): NO CASA si falta en «ficheros» runtime_config, rango, cualquier artefacto
o el código del runtime (lo exigido sale del DISCO, no del propio congelado).

RONDA 4 (26-nov-2026, REVISION_RONDA3 §2.1–§2.3 y §3.2, §3.3, §3.5; runtime_humo/RONDA4.md). Además:
  · G1, el código que DE VERDAD define y corre el episodio. El congelado trae «bancos» (las carpetas rvg_K / rva_K),
    «guiones» (rv_guiones) y «mundo_b1», y en «ficheros» tienen que estar, sacados del disco:
      - de CADA banco: banco.sh, corre_rt.sh y cola_rt.sh (los MONTADOS, que son los que corren), sim2d.py, y ensayo.py,
        ensayo_rc.py y celda.py con todo lo que importan de la carpeta del banco (planta_ros los importa con
        RC_GUIONES=$B: hoy entra también ensayo_v2.py), y los dos mapas de corre_rt.sh (FM y FN) con su imagen;
      - de rv_guiones: salud_rc.py y analiza_v3.py con lo que importan de allí (hoy huella_b1.py): la guarda del lote;
      - mundo_b1 (el MUNDO_B1 de la guarda) y su imagen;
      - todo *.py, *.sh y *.json de la carpeta del congelado, AHORA también en subcarpetas (rt/sub/x.py), menos
        congelado.json y __pycache__.
    Llamado como lo llama corre_rt.sh (NOMBRE CONGELADO BANCO GUIONES), el banco tiene que ser uno de «bancos» y los
    guiones los de «guiones». Sin esos dos argumentos NO CASA: es un corre_rt.sh de antes de la ronda 4.
    Entorno: RT_MEMO, si está puesto, tiene que ser un fichero congelado; MUNDO_B1, si está puesto, el «mundo_b1» del
    congelado; HOLGURA_ZONA, el valor que había al congelar (sin poner = sin poner); RC_GUIONES, si está puesto, el banco.
  · G2: ningún artefacto ni el rango puede estar marcado como falso o sintético (rt/falsas.py: la ruta o el contenido).
  · G3: si hay C2 o C3, el congelado trae llm_comun.sha256_politicas (el sha del llm_comun.py con el que se escribieron
    las políticas, que congela.py exige y comprueba) y tiene que ser el del ../llm/llm_comun.py desplegado; y si un
    artefacto C2/C3 trae «llm_comun_sha256», también tiene que casar.
  · el nombre del trabajo tiene que empezar por «RT_» y llevar «__».

RONDA 5 (26-nov-2026, REVISION_RONDA4 §1.1, §1.2, §1.4; runtime_humo/RONDA5.md), con rt/procedencia.py:
  · G-A: cada C2/C3 tiene que salir de una corrida REAL de corre_llm.py: corrida.json con modo «real» y su autorización,
    validacion.json y los llamada_<k>.txt, al lado (E1: en tanda_1/ y tanda_2/). Esos ficheros son EXIGIDOS en
    «ficheros»; las llamadas válidas de la política y los texto_sha256 tienen que casar con ellos; el llm_comun de las
    corridas tiene que ser llm_comun.sha256_politicas. Un congelado con llm_comun.sin_validacion no nulo NO CASA (ya no
    existe --sin-validacion).
  · G-D: con C2.5, el congelado trae «c25» (sha256, umbral, registros_entrenamiento, que escribe congela.py con
    --c25-sha) y tiene que casar con el joblib y con su C25_CONGELADO.json (que también es EXIGIDO); el C2.5 del 25-nov
    (b849b6de…) NO CASA nunca.
  · G-B: SINC sin poner o «1» (si no, NO CASA: con SINC=0 el ensayo no sincroniza el ruido).

RONDA 6 (26-nov-2026, REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md) · ACTA DE EVALUACIÓN en lista blanca
(comprueba_acta, rt/acta.py): además de todo lo de arriba, el congelado tiene que ser el del acta cuyo sha se teclea, cada
fichero suyo estar en la lista blanca con su sha, el disco casar con el acta (también el árbol ENTERO de la corrida C2/C3),
el entorno traer los valores del acta y la lista del trabajo estar en el acta. La línea de órdenes SIN acta ya no existe.

RONDA 7 (26-nov-2026, REVISION_RONDA6 R2): con LISTA, el trabajo tiene que estar en el CONJUNTO del acta (muestra.conjunto)
con esa lista y ese destino (un trabajo sellado con una lista que no es la suya, o que no existe en el conjunto, no casa).

  python3 politica_de_trabajo.py RT_C25__<trial_id> RT/congelado.json BANCO GUIONES ACTA ACTA_SHA [LISTA [DEST]]
  import politica_de_trabajo as PT; PT.comprueba_acta(nombre, congelado, banco, guiones, acta, acta_sha, lista, dest) → dict
  (PT.comprueba, sin acta, es la capa de las rondas 3–5: la usan comprueba_acta y las baterías; no es una puerta)
"""
import ast, glob, hashlib, json, os, re, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import falsas as FA   # noqa: E402
from rt import procedencia as PR   # noqa: E402  (RONDA 5: corridas reales de C2/C3 y el C2.5 elegido)
from rt import acta as AC          # noqa: E402  (RONDA 6: el acta de evaluación, lista blanca)

# RONDA 4 · lo que corre en un banco (corre_rt.sh: FM, FN; banco.sh lanza $B/sim2d.py; planta_ros importa los tres .py)
SHELL_BANCO = ("banco.sh", "corre_rt.sh", "cola_rt.sh")
PY_BANCO = ("ensayo.py", "ensayo_rc.py", "celda.py", "sim2d.py")
MAPAS_BANCO = ("mapa_fino/mapa_25mm_vano.yaml", "mapa_robot/rbk_2026_09_17_16_23_20.yaml")
PY_GUIONES = ("salud_rc.py", "analiza_v3.py")


class NoCasa(Exception):
    pass


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def politica_del_nombre(nombre):
    """RONDA 4 (REVISION_RONDA3 §3.3): «RT_<política>__<id>»; antes «ZZ_B1__X» salía como B1."""
    if not nombre.startswith("RT_") or "__" not in nombre:
        raise NoCasa("nombre de trabajo %r: tiene que ser RT_<política>__<trial_id>" % nombre)
    return nombre.split("__")[0][3:].replace("C25", "C2.5")


def cierre_py(carpeta, raices):
    """Los .py de «carpeta» que hacen falta para importar «raices»: ellas y lo que importan (import x / from x import …,
    nivel 0) que exista como carpeta/x.py, recursivamente. Lectura con ast: no ejecuta nada."""
    hechos, pend = set(), [os.path.join(carpeta, r) for r in raices]
    while pend:
        f = os.path.normpath(pend.pop())
        if f in hechos:
            continue
        if not os.path.isfile(f):
            raise NoCasa("falta %s" % f)
        hechos.add(f)
        for nodo in ast.walk(ast.parse(open(f, "rb").read(), f)):
            if isinstance(nodo, ast.Import):
                mods = [a.name.split(".")[0] for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
                mods = [nodo.module.split(".")[0]]
            else:
                continue
            for m in mods:
                g = os.path.join(carpeta, m + ".py")
                if os.path.isfile(g):
                    pend.append(g)
    return hechos


def mapa_e_imagen(yaml):
    if not os.path.isfile(yaml):
        raise NoCasa("falta el mapa %s" % yaml)
    m = re.search(r"^image:\s*(\S+)", open(yaml, errors="replace").read(), re.M)
    if not m:
        raise NoCasa("el mapa %s no dice su imagen" % yaml)
    img = m.group(1).strip("'\"")
    return [yaml, os.path.normpath(img if os.path.isabs(img) else os.path.join(os.path.dirname(yaml), img))]


def codigo_de(D):
    """*.py, *.sh y *.json de la carpeta del congelado y de sus subcarpetas (RONDA 4), menos congelado.json y __pycache__."""
    out = []
    for raiz, dirs, fs in os.walk(D):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        out += [os.path.join(raiz, f) for f in fs if f.endswith((".py", ".sh", ".json")) and
                not (raiz == D and f == "congelado.json")]
    return out


def exigidos(M, D):
    """Rutas (normalizadas) que el congelado TIENE que llevar en «ficheros», con el motivo de cada una."""
    n = lambda r: os.path.normpath(r if os.path.isabs(r) else os.path.join(D, r))
    out = {}
    for r in [M.get("runtime_config"), M.get("rango")]:
        if not r:
            raise NoCasa("al congelado le falta runtime_config o rango")
        out[n(r)] = "configuración y rango"
    for p, rs in M.get("politicas", {}).items():
        for r in rs:
            out[n(r)] = "artefacto de %s" % p
            try:                                                      # RONDA 5: de dónde sale cada artefacto
                if p in ("C2", "C3"):
                    for f in PR.corrida(n(r))["ficheros"]:
                        out[os.path.normpath(f)] = "corrida real de %s (G-A)" % p
                elif p == "C2.5":
                    out[os.path.normpath(PR.c25(n(r))["manifiesto"])] = "manifiesto del C2.5 (G-D)"
            except PR.Rechazo as e:
                raise NoCasa("%s: %s" % (p, e))
    for f in codigo_de(D):
        out[os.path.normpath(f)] = "código del runtime"
    pols = set(M.get("politicas", {}))
    if "C2.5" in pols:
        if not os.path.isfile(n("../c25/c25_modelo.py")):
            raise NoCasa("hay C2.5 en el congelado y no existe %s" % n("../c25/c25_modelo.py"))
        for f in glob.glob(n("../c25") + "/*.py") + glob.glob(n("../comun") + "/*.py"):
            out[os.path.normpath(f)] = "código de C2.5"
    if pols & {"C2", "C3"}:
        f = n("../llm/llm_comun.py")
        if not os.path.isfile(f):
            raise NoCasa("hay C2/C3 en el congelado y no existe %s" % f)
        out[f] = "código de C2/C3"
        for c, x in sorted(((M.get("llm_comun") or {}).get("validadas") or {}).items()):   # RONDA 15: el otro llm_comun, congelado
            out[n(x["fichero"])] = "llm_comun con que se validó %s (RONDA 15)" % c
    # RONDA 4 (G1): bancos, guiones de la guarda y mundo de la guarda
    if not M.get("bancos") or not M.get("guiones") or not M.get("mundo_b1"):
        raise NoCasa("al congelado le faltan «bancos», «guiones» o «mundo_b1»: es de antes de la ronda 4 (congela.py)")
    for b in M["bancos"]:
        B = n(b)
        if not os.path.isdir(B):
            raise NoCasa("no existe el banco %s" % B)
        for f in SHELL_BANCO:
            if not os.path.isfile(os.path.join(B, f)):
                raise NoCasa("falta %s en el banco %s" % (f, B))
            out[os.path.join(B, f)] = "banco %s (montado)" % os.path.basename(B)
        for f in cierre_py(B, PY_BANCO):
            out[f] = "banco %s (ensayo, simulador)" % os.path.basename(B)
        for m in MAPAS_BANCO:
            for f in mapa_e_imagen(os.path.join(B, m)):
                out[f] = "banco %s (mapa)" % os.path.basename(B)
    for f in cierre_py(n(M["guiones"]), PY_GUIONES):
        out[f] = "guarda del lote (rv_guiones)"
    for f in mapa_e_imagen(n(M["mundo_b1"])):
        out[f] = "MUNDO_B1 de la guarda"
    return out


def falsas(M, D):
    """RONDA 4 (G2): motivos por los que algún artefacto o el rango está marcado como falso o sintético."""
    ab = lambda r: r if os.path.isabs(r) else os.path.join(D, r)
    malos = []
    for p, rs in sorted(M.get("politicas", {}).items()):
        for r in rs:
            m = FA.marca(ab(r))
            if m:
                malos.append("%s: %s" % (p, m))
    if M.get("rango"):
        m = FA.marca(ab(M["rango"]))
        if m:
            malos.append("rango: %s" % m)
    return malos


def procedencias(M, D):
    """RONDA 5 (G-A, G-D): lo que el congelado dice de cada artefacto tiene que casar con lo que hay en el disco."""
    ab = lambda r: r if os.path.isabs(r) else os.path.join(D, r)
    if (M.get("llm_comun") or {}).get("sin_validacion"):
        raise NoCasa("el congelado se escribió con --sin-validacion (%r): ya no vale (RONDA 5, G-A)" % M["llm_comun"]["sin_validacion"])
    pols = M.get("politicas", {})
    for p in ("C2", "C3"):
        for r in pols.get(p, []):
            try:
                c = PR.corrida(ab(r))
            except PR.Rechazo as e:
                raise NoCasa("%s: %s" % (p, e))
            if c["llm_comun_sha256"] != (M.get("llm_comun") or {}).get("sha256_politicas"):
                m = PR.llm_de_corrida(p, c["llm_comun_sha256"], os.path.normpath(os.path.join(D, "../llm/llm_comun.py")),
                                      ((M.get("llm_comun") or {}).get("validadas") or {}).get(p), base=D)     # RONDA 15
                if m or (M.get("llm_comun") or {}).get("sha256_politicas") != sha(os.path.normpath(os.path.join(D, "../llm/llm_comun.py"))):
                    raise NoCasa("%s: su corrida dice llm_comun %s y el congelado %s%s" % (p, c["llm_comun_sha256"][:16],
                                                                                        (M.get("llm_comun") or {}).get("sha256_politicas"),
                                                                                        (": " + "; ".join(m)) if m else ""))
    for r in pols.get("C2.5", []):
        try:
            c = PR.c25(ab(r))
        except PR.Rechazo as e:
            raise NoCasa("C2.5: %s" % e)
        q = M.get("c25") or {}
        if q.get("sha256") != c["sha256"] or q.get("umbral") != c["umbral"]:
            raise NoCasa("C2.5: el congelado dice sha %s umbral %r y el artefacto es %s umbral %r (congela.py --c25-sha)"
                         % (str(q.get("sha256"))[:16], q.get("umbral"), c["sha256"][:16], c["umbral"]))


def llm_comun(M, D):
    """RONDA 4 (G3): con C2 o C3, el llm_comun.py desplegado tiene que ser el que escribió las políticas."""
    if not set(M.get("politicas", {})) & {"C2", "C3"}:
        return None
    ab = lambda r: r if os.path.isabs(r) else os.path.join(D, r)
    f = os.path.normpath(os.path.join(D, "../llm/llm_comun.py"))
    hay = sha(f) if os.path.isfile(f) else None
    quiere = (M.get("llm_comun") or {}).get("sha256_politicas")
    if not quiere:
        raise NoCasa("hay C2/C3 y el congelado no trae llm_comun.sha256_politicas (el llm_comun que escribió las políticas)")
    if hay != quiere:
        raise NoCasa("llm_comun.py desplegado %s ≠ el que escribió las políticas %s" % (hay, quiere))
    for p in ("C2", "C3"):
        for r in M.get("politicas", {}).get(p, []):
            try:
                d = json.load(open(ab(r)))
            except (OSError, ValueError) as e:
                raise NoCasa("%s: no se puede leer %s (%s)" % (p, r, e))
            if d.get("llm_comun_sha256") and d["llm_comun_sha256"] != hay:
                m = PR.llm_de_corrida(p, d["llm_comun_sha256"], f, ((M.get("llm_comun") or {}).get("validadas") or {}).get(p), base=D)
                if m:                                                 # RONDA 15: sólo la pareja declarada y demostrada
                    raise NoCasa("%s: la política dice llm_comun %s y el desplegado es %s: %s" % (p, d["llm_comun_sha256"], hay, "; ".join(m)))
    return hay


def entorno(M, D, dentro, banco=None, env=None):
    """RONDA 4 (REVISION_RONDA3 §3.5): RT_MEMO, MUNDO_B1, HOLGURA_ZONA y RC_GUIONES no pueden llevar fuera del congelado."""
    env = os.environ if env is None else env
    n = lambda r: os.path.normpath(r if os.path.isabs(r) else os.path.join(D, r))
    reales = {os.path.realpath(x) for x in dentro}
    if env.get("RT_MEMO") and os.path.realpath(env["RT_MEMO"]) not in reales:
        raise NoCasa("RT_MEMO=%s no es un fichero congelado" % env["RT_MEMO"])
    if env.get("MUNDO_B1") and os.path.realpath(env["MUNDO_B1"]) != os.path.realpath(n(M["mundo_b1"])):
        raise NoCasa("MUNDO_B1=%s no es el mundo_b1 congelado (%s)" % (env["MUNDO_B1"], M["mundo_b1"]))
    if env.get("HOLGURA_ZONA") != (M.get("entorno") or {}).get("HOLGURA_ZONA"):
        raise NoCasa("HOLGURA_ZONA=%r y al congelar era %r" % (env.get("HOLGURA_ZONA"), (M.get("entorno") or {}).get("HOLGURA_ZONA")))
    if banco and env.get("RC_GUIONES") and os.path.realpath(env["RC_GUIONES"]) != os.path.realpath(banco):
        raise NoCasa("RC_GUIONES=%s no es el banco %s" % (env["RC_GUIONES"], banco))
    if env.get("SINC") not in (None, "1"):                            # RONDA 5 (G-B): sin SINC el ruido no se sincroniza
        raise NoCasa("SINC=%r: el runtime sólo corre con SINC sin poner o =1 (con SINC=0 no se sincroniza el ruido)" % env.get("SINC"))


def comprueba(nombre, man, banco=None, guiones=None, env=None):
    pol = politica_del_nombre(nombre)
    try:
        M = json.load(open(man))
    except (OSError, ValueError) as e:
        raise NoCasa("no se puede leer %s (%s)" % (man, e))
    D = os.path.dirname(os.path.abspath(man))
    ab = lambda r: r if os.path.isabs(r) else os.path.join(D, r)          # rutas relativas al manifiesto (valen en las dos máquinas)
    fich = M.get("ficheros") or {}
    malos = [r for r, s in fich.items() if not os.path.isfile(ab(r)) or sha(ab(r)) != s]
    if malos:
        raise NoCasa("sha distinto o fichero que falta: %s" % malos)
    if pol not in M.get("politicas", {}):
        raise NoCasa("política %s desconocida (el congelado trae %s)" % (pol, sorted(M.get("politicas", {}))))
    dentro = {os.path.normpath(ab(r)) for r in fich}
    fa = falsas(M, D)                                                 # RONDA 5: antes que exigidos (el motivo más claro primero)
    if fa:
        raise NoCasa("artefacto o rango marcado como FALSO o sintético: %s" % fa)
    faltan = sorted("%s (%s)" % (os.path.relpath(r, D), m) for r, m in exigidos(M, D).items() if r not in dentro)
    if faltan:
        raise NoCasa("%d ficheros exigidos no están congelados en «ficheros»: %s" % (len(faltan), faltan))
    llm_comun(M, D)
    procedencias(M, D)                                                # RONDA 5 (G-A, G-D)
    if banco is not None:
        bancos = {os.path.realpath(ab(b)) for b in M["bancos"]}
        if os.path.realpath(banco) not in bancos:
            raise NoCasa("el banco %s no es de los congelados %s" % (banco, M["bancos"]))
    if guiones is not None and os.path.realpath(guiones) != os.path.realpath(ab(M["guiones"])):
        raise NoCasa("los guiones %s no son los congelados %s" % (guiones, M["guiones"]))
    entorno(M, D, dentro, banco, env)
    return dict(POLITICA=pol, ARTEFACTOS=" ".join(ab(r) for r in M["politicas"][pol]), RTCFG=ab(M["runtime_config"]),
                RANGO=ab(M["rango"]))


def comprueba_acta(nombre, man, banco, guiones, acta, acta_sha, lista=None, dest="abierto", env=None):
    """RONDA 6 (REVISION_RONDA5 §4): comprueba() y además el ACTA, en lista blanca:
      · el acta tiene el sha TECLEADO y el congelado se escribió con ella (congelado «acta».sha256);
      · el congelado es el que sale del acta (políticas, configuración, rango, bancos, guiones, mundo, HOLGURA_ZONA, C2.5,
        llm_comun) y cada fichero suyo está en la lista blanca con el mismo sha;
      · lo del acta casa con el disco, también el árbol ENTERO de la corrida de C2/C3 (G1: una política copiada de otra
        carpeta, o una carpeta tocada, ya no casa);
      · el entorno trae los valores del acta (SINC, HOLGURA_ZONA, MUNDO_B1, RT_MEMO, PY_RT, RT…; null = sin poner);
      · la LISTA del trabajo (si se da) está en el acta con su sha, dentro de rv_guiones/listas/ (G4); de un trabajo
        sellado no se abre: el acta tiene que traer «d4».
    Lo que no está en el acta no pasa, lleve marca o no."""
    env = os.environ if env is None else env
    try:
        A = AC.lee(acta, acta_sha)
    except AC.Rechazo as e:
        raise NoCasa(str(e))
    d = comprueba(nombre, man, banco, guiones, env)
    M = json.load(open(man)); D = os.path.dirname(os.path.abspath(man))
    malos = AC.comprueba_congelado(A, M, D)
    if malos:
        raise NoCasa("el congelado no es el del acta: %s" % "; ".join(malos[:6]))
    malos = AC.disco(A)
    if malos:
        raise NoCasa("el disco no casa con el acta: %s" % "; ".join(malos[:6]))
    pol = d["POLITICA"]
    if pol in ("C2", "C3"):
        try:
            AC.corrida_en_acta(A, pol, d["ARTEFACTOS"])
        except AC.Rechazo as e:
            raise NoCasa(str(e))
    malos = AC.comprueba_entorno(A, env)
    if malos:
        raise NoCasa("el entorno no es el del acta: %s" % "; ".join(malos))
    if lista is not None:
        G = guiones if guiones is not None else (A["_dir"] and AC.ab(A, A["guiones"]))
        try:                                                          # RONDA 8: o de las listas generadas de D4
            L = AC.nombre_lista(A, lista) if AC.generado(A) else (
                os.path.relpath(os.path.abspath(lista), os.path.join(os.path.abspath(G), "listas")) if os.path.isabs(lista) else lista)
            AC.lista_en_acta(A, G, L, dest)
            e = AC.entrada(A, nombre)                                 # RONDA 7: y es la del conjunto para ESTE trabajo
        except AC.Rechazo as ex:
            raise NoCasa(str(ex))
        if (L, dest) != (e["lista"], e["destino"]):
            raise NoCasa("%s: el conjunto del acta le da la lista %s y el destino %s, no %s %s" % (nombre, e["lista"], e["destino"], L, dest))
    return dict(d, ACTA_TIPO=A["tipo"])


def main():
    try:
        if len(sys.argv) not in (7, 8, 9):
            raise NoCasa("se llama con NOMBRE CONGELADO BANCO GUIONES ACTA ACTA_SHA [LISTA [DEST]] (RONDA 6); esta llamada es "
                         "de un corre_rt.sh viejo: %s" % sys.argv[1:])
        x = sys.argv[1:]
        d = comprueba_acta(x[0], x[1], x[2], x[3], x[4], x[5], x[6] if len(x) > 6 else None, x[7] if len(x) > 7 else "abierto")
    except NoCasa as e:
        print("echo %s; exit 3" % shlex.quote("congelado.json no casa: %s" % e)); sys.exit(3)
    print("; ".join("%s=%s" % (k, shlex.quote(v)) for k, v in d.items()))


if __name__ == "__main__":
    main()
