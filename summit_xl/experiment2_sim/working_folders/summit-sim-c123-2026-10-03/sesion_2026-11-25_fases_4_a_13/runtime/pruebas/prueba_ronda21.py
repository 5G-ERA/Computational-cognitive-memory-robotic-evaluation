#!/usr/bin/env python3
"""Batería de la RONDA 21 (28-nov-2026; runtime_humo/RONDA21.md) en el Mac y en gpuedge, sin ROS, sin red, sin docker y sin modelos de
lenguaje. Todo inventado (más el mundo del E16, con su D4 FALSA, en temporales que se borran). Lo nuevo es la decisión D3′ de Adrián
(28-nov 11:25, «dale»; sustituye a D3) y los menores m-a … m-d de REVISION_RONDA20:
  DEC21 · el fichero literal 2f037b80…1a5a = rt/acta.DECISIONES_LITERAL; D3′ es la séptima posterior, letra por letra su viñeta, autor
          Adrián 28-nov 11:25; D3 se queda con su texto y dice SUSTITUIDA; comprueba_fase8_maquinas (por valor en una evaluación);
  P21   · plan_lazo: celdas ENTERAS repartidas entre gpuedge y la A6000 en un orden sembrado (REPARTO_FASE8), ensayos enteros por
          lote, maquina_fase8, determinista; duracion() (el suelo con el relleno de 120 s y lo que cuesta que la guarda baje bancos);
  B21   · bucle_rt en la A6000: la orden del contenedor (imagen por su ID, --cpus, usuario, montaje, entorno sin CERROJO_FD, ACTA de
          dentro), las rutas de dentro y de fuera, sólo el cerrojo de la máquina, la imagen comprobada por su ID (docker FALSO), y que
          allí nunca se llama al lector (por el código fuente);
  L21   · resuelve_lotes: un lote de gpuedge en la A6000 PARA (lo que R1.6 de la ronda 7 ya no alcanza);
  X21   · el PAQUETE de la A6000, de punta a punta sobre el mundo del E16 (acta de PRUEBA, D4 FALSA): «lector_d4 exporta» → sólo los
          lotes y las listas de la A6000, con su sha, y la fila «listas_exportadas» en el registro; en una copia del árbol SIN las
          generadas y con el paquete, rt/acta.conjunto es el importado (por sha) y lote_en_acta pasa; un paquete tocado, con un fichero
          de más, o con GENERADO.json al lado, no; el lector no exporta para gpuedge ni dentro de lo generado; y fuera de gpuedge,
          listas/abre/exporta de verdad PARAN (en_la_maquina_d4, con el nombre de máquina FALSO);
  V21   · devuelve_a6000: empaqueta sólo rva_K/rt_D4_sellado/ y los registros del bucle (ni la D4 vieja de la recogida ni corridas/ abiertas),
          sin seguir enlaces; recibe comprueba el sha, el rastro del paquete en el registro, cada miembro y no pisa nada;
  M21   · la máquina como bloque: bootstrap por celdas estratificado (igual que antes con una sola máquina; una celda en dos máquinas,
          ValueError); lazo con «_maquina» lo dice; m-b, m-c y m-d;
  PROC21 · el procedimiento al día (D3′, las dos máquinas, el paquete, la vuelta, el tablón en las dos, m-a y m-e);
  K21   · RECETA_EVAL = el disco.
  python3 -B pruebas/prueba_ronda21.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import copy, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import numpy as np            # noqa: E402
import mundo_r11 as MW         # noqa: E402
import ensayo13 as E13         # noqa: E402
import ensayo15 as E15         # noqa: E402
import ensayo16 as E16         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), REVISADOS=os.path.join(R, "revisados.json"), PY_ETIQUETA=None,
         DEC=os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"))
F.update(json.loads(os.environ.get("R21_F") or "{}"))   # el humo de gpuedge da allí sus rutas (como F en r20_humo.py); en el Mac, nada
DEC_SHA21 = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B (antes c92927b7…48a3)
IMAGEN_ID = "sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301"


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:700] if det and not cond else ""), flush=True)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def mod(n, r):
    import importlib.util
    s = importlib.util.spec_from_file_location(n, r); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


from rt import acta as AC       # noqa: E402
from rt import metricas as ME   # noqa: E402
PL = mod("plan_lazo_r21", os.path.join(R, "plan_lazo.py"))
BU = mod("bucle_rt_r21", os.path.join(R, "bucle_rt.py"))
DV = mod("devuelve_a6000_r21", os.path.join(R, "devuelve_a6000.py"))
IN = mod("informe_fase8_r21", os.path.join(R, "informe_fase8.py")); IN.ME = ME

# ------------------------------------------------------------------------------------------------ DEC21
L_ = open(F["DEC"], encoding="utf-8").read().splitlines()
vin = [l[2:].strip() for l in L_ if l.startswith("- D3′")]
P = {d["id"]: d for d in AC.POSTERIORES_EVAL}
ok("DEC21.0 · DECISIONES_LITERAL_ANCLA.md tiene el sha medido (RONDA 24: 5d85a41f…9c74) y rt/acta y rt/metricas lo fijan igual; toda fuente lo nombra",
   sha(F["DEC"]) == DEC_SHA21 and AC.DECISIONES_LITERAL["sha256"] == DEC_SHA21 and ME.DECISIONES_LITERAL_SHA == DEC_SHA21
   and all(DEC_SHA21 in d["fuente"] for d in AC.DECISIONES_EVAL + AC.POSTERIORES_EVAL), (sha(F["DEC"]), AC.DECISIONES_LITERAL))
ok("DEC21.1 · D3′ es la séptima posterior; su «texto» es, letra por letra, la viñeta «- D3′ …» del fichero; autor Adrián 28-nov 11:25 (no Renxi)",
   [d["id"] for d in AC.POSTERIORES_EVAL][6] == "D3′" and len(vin) == 1 and P["D3′"]["texto"] == vin[0]   # RONDA 24: la séptima, ya no la última
   and P["D3′"]["autor"] == "Adrián 2026-11-28 11:25" and "Renxi" not in P["D3′"]["autor"] and "«dale»" in P["D3′"]["texto"], (vin, P.get("D3′", {}).get("texto")))
ok("DEC21.2 · D3 conserva su texto literal (la viñeta de siempre) y su «en_el_codigo» dice SUSTITUIDA por D3′",
   P["D3"]["texto"].startswith("D3 · Toda la fase 8 en lazo cerrado corre en gpuedge") and "SUSTITUIDA por D3′" in P["D3"]["en_el_codigo"], "")
B12 = ["../rvg_%d" % k for k in range(1, 5)] + ["../rva_%d" % k for k in range(1, 9)]
ev = dict(tipo="evaluacion", fase8_maquinas=copy.deepcopy(AC.FASE8_MAQUINAS_EVAL), bancos=B12)
ev2 = copy.deepcopy(ev); ev2["fase8_maquinas"]["a6000"]["imagen"]["id"] = "sha256:" + "0" * 64
ev3 = copy.deepcopy(ev); ev3["bancos"] = B12[:4]
ev4 = copy.deepcopy(ev); ev4.pop("fase8_maquinas")
pr1 = dict(tipo="prueba"); pr2 = dict(tipo="prueba", fase8_maquinas={"gpuedge": {}}); pr3 = dict(tipo="prueba", fase8_maquinas=copy.deepcopy(AC.FASE8_MAQUINAS_EVAL))
ok("DEC21.3 · comprueba_fase8_maquinas: evaluación igual y con los 12 bancos → nada; otra imagen, sólo 4 bancos o sin el campo → lo dice; "
   "prueba sin campo o con la forma → nada; con otra forma → lo dice",
   AC.comprueba_fase8_maquinas(ev) == [] and AC.comprueba_fase8_maquinas(ev2) and AC.comprueba_fase8_maquinas(ev3) and AC.comprueba_fase8_maquinas(ev4)
   and AC.comprueba_fase8_maquinas(pr1) == [] and AC.comprueba_fase8_maquinas(pr3) == [] and AC.comprueba_fase8_maquinas(pr2),
   [AC.comprueba_fase8_maquinas(x) for x in (ev, ev2, ev3, ev4, pr1, pr2, pr3)])
F8 = AC.FASE8_MAQUINAS_EVAL
ok("DEC21.4 · FASE8_MAQUINAS_EVAL: gpuedge rvg_1…4 en el anfitrión; la A6000 rva_1…8 en contenedor, --cpus 2, la imagen por su ID medido, "
   "montaje ~/summit_banco_a6 → /home/ros/summit_sesiones, usuario 1000:1000; MAQUINA_D4 gpuedge en el acta y en el lector",
   F8["gpuedge"]["bancos"] == ["rvg_%d" % k for k in range(1, 5)] and F8["a6000"]["bancos"] == ["rva_%d" % k for k in range(1, 9)]
   and F8["a6000"]["cpus"] == 2 and F8["a6000"]["imagen"]["id"] == IMAGEN_ID and F8["a6000"]["montaje"] == dict(anfitrion="~/summit_banco_a6", contenedor="/home/ros/summit_sesiones")
   and F8["a6000"]["usuario"] == "1000:1000" and AC.MAQUINA_D4 == "gpuedge"
   and 'MAQUINA_D4 = "gpuedge"' in open(os.path.join(F["D4"], "lector_d4.py"), encoding="utf-8").read(), "")
ok("DEC21.5 · escribe_acta escribe «fase8_maquinas» por valor en toda acta; comprueba_evaluacion y lee() la miran",
   'A["fase8_maquinas"] = json.loads(json.dumps(AC.FASE8_MAQUINAS_EVAL))' in open(os.path.join(R, "escribe_acta.py"), encoding="utf-8").read()
   and 'malos += ["fase 8 (D3′): %s" % x for x in comprueba_fase8_maquinas(A)]' in open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read()
   and '("fase8_maquinas", comprueba_fase8_maquinas)' in open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read(), "")

# ------------------------------------------------------------------------------------------------ P21
ent = [dict(trial_id="RC_x_%03d" % i, particion="D4", maquina="gpuedge" if i % 3 == 0 else "a6000", semilla=i, celda=i // 2) for i in range(202)]
L, Lo = PL.planifica(ent)
maq_l = {k: PL._maquina_del_lote(k) for k in Lo}
lote_de = {}
for lote, v in Lo.items():
    for x in v:
        lote_de.setdefault(PL.ensayo_de(x[0]), set()).add(lote)
m_de = {e: maq_l[next(iter(ls))] for e, ls in lote_de.items()}
cel_m = {}
for e in ent:
    cel_m.setdefault(e["celda"], set()).add(m_de[e["trial_id"]])
n_m = {m: sum(1 for x in m_de.values() if x == m) for m in PL.MAQUINAS_FASE8}
ok("P21.0 · 202 ensayos en 101 celdas → 808 trabajos; 34 celdas (68 ensayos) en gpuedge y 67 (134) en la A6000 (REPARTO_FASE8 gpuedge, "
   "a6000, a6000 sobre la permutación sembrada de las celdas); 9 lotes en cada una",
   len(L) == 808 == sum(len(v) for v in Lo.values()) and n_m == dict(gpuedge=68, a6000=134) and PL.REPARTO_FASE8 == ("gpuedge", "a6000", "a6000")
   and sum(1 for m in maq_l.values() if m == "gpuedge") == 9 and sum(1 for m in maq_l.values() if m == "a6000") == 9, (n_m, len(Lo)))
ok("P21.1 · cada CELDA entera en una sola máquina, cada ensayo entero (sus cuatro políticas) en un solo lote, y «maquina_fase8» = la máquina de su lote; "
   "la lista conserva «maquina» de la recogida",
   all(len(s) == 1 for s in cel_m.values()) and all(len(s) == 1 for s in lote_de.values()) and len(lote_de) == 202
   and all(e["maquina_fase8"] == m_de[e["trial_id_d4"]] for e in L.values())
   and all(e["maquina"] == ("gpuedge" if int(e["trial_id_d4"][-3:]) % 3 == 0 else "a6000") for e in L.values()), "")
ok("P21.2 · lotes llenos: gpuedge 32 trabajos (8 ensayos, 2 por banco), A6000 64 (16 ensayos, 2 por banco); el último de cada una, menor",
   sorted(len(v) for k, v in Lo.items() if maq_l[k] == "gpuedge") == [16] + [32] * 8
   and sorted(len(v) for k, v in Lo.items() if maq_l[k] == "a6000") == [24] + [64] * 8 and PL.ENSAYOS_POR_LOTE == dict(gpuedge=8, a6000=16),
   sorted((k, len(v)) for k, v in Lo.items()))
L2, Lo2 = PL.planifica(list(reversed(ent)))
ent3 = [dict(e) for e in ent]
for e in ent3:
    e.pop("celda")
L3, Lo3 = PL.planifica(ent3)
ok("P21.3 · determinista (otro orden de entrada → mismas listas y lotes); sin «celda» cada ensayo es su propio bloque (y sigue siendo 1:2)",
   L2 == L and Lo2 == Lo and len(L3) == 808 and abs(sum(1 for e in L3.values() if e["maquina_fase8"] == "gpuedge") / 4 - 202 / 3) < 1, "")
mal = []
for lote, v in Lo.items():
    nb = PL.MAQS[maq_l[lote]]; bd = BU.bancos_por_ensayo(v, nb)
    for e in {PL.ensayo_de(x[0]) for x in v}:
        if len({bd[x[0]] for x in v if PL.ensayo_de(x[0]) == e}) != 1:
            mal.append((lote, e))
ok("P21.4 · bucle_rt.bancos_por_ensayo con los bancos de cada máquina (4 / 8): las cuatro políticas de cada ensayo en el MISMO banco", not mal, mal[:3])
d0 = PL.duracion(Lo)
ok("P21.5 · duracion: suelo gpuedge 8 565 s (8 × 1 005 + 525) y A6000 9 075 s (8 × 1 065 + 555), en paralelo: 2 h 31 min 15 s",
   d0 == dict(gpuedge=8565.0, a6000=9075.0), d0)
d1 = PL.duracion(Lo, fallan=dict(gpuedge=[0], a6000=[0])); d2 = PL.duracion(Lo, fallan=dict(gpuedge=[0, 1], a6000=[0, 1]))
d3 = PL.duracion(Lo, fallan=dict(a6000=[0, 1, 2]))
ok("P21.6 · (m-a) si la guarda falla en el lote 1 de cada máquina, la mitad de bancos SIGUE hasta el final: ≈ 4 h 56 min; en el 1 y el 2: ≈ 9 h 21 min "
   "(caben en 12 h); tres veces seguidas en la A6000 (8 → 4 → 2 → 1): ≈ 17 h, NO cabe",
   max(d1.values()) < 5 * 3600 and 9 * 3600 < max(d2.values()) < 9.5 * 3600 and max(d2.values()) < 12 * 3600 and max(d3.values()) > 12 * 3600,
   (d1, d2, d3))
src_pl = open(os.path.join(R, "plan_lazo.py"), encoding="utf-8").read()
ok("P21.7 · las constantes de la cuenta son las del código: PAD_CERRADO 120 (= corre_rt.sh), ESC 15 (= --esc por defecto de bucle_rt)",
   PL.PAD_CERRADO == 120.0 and PL.ESC == 15.0 and "PAD=${PAD_CERRADO:-120}" in open(os.path.join(R, "corre_rt.sh")).read()
   and 'ap.add_argument("--esc", type=float, default=15.0)' in open(os.path.join(R, "bucle_rt.py")).read(), "")

# ------------------------------------------------------------------------------------------------ B21
A0 = dict(fase8_maquinas=copy.deepcopy(AC.FASE8_MAQUINAS_EVAL))
h = os.path.expanduser("~/summit_banco_a6")
env = dict(ACTA="/home/ros/summit_sesiones/prep_20261124_ajuste/actas/a.json", ACTA_SHA="a" * 64, CONGELADO_SHA="b" * 64, CERROJO_FD="7",
           HOME="/home/ros", PY_RT="/home/ros/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python")
o = BU.orden_contenedor(A0, env, "nice -n 10 bash X", nombre="rva_L_1")
ok("B21.0 · orden del contenedor: --rm, su nombre, --user 1000:1000, --cpus 2, el montaje ~/summit_banco_a6:/home/ros/summit_sesiones, la imagen "
   "POR SU ID, el entorno del acta SIN CERROJO_FD y bash -c",
   o[:5] == ["docker", "run", "--rm", "--name", "rva_L_1"] and o[o.index("--user") + 1] == "1000:1000" and o[o.index("--cpus") + 1] == "2"
   and o[o.index("-v") + 1] == h + ":/home/ros/summit_sesiones:ro" and IMAGEN_ID in o and o[-3:] == ["bash", "-c", "nice -n 10 bash X"]
   # RONDA 22 (m-11): el árbol, en sólo lectura («:ro»); lo demás, como en la ronda 21
   and "-e" in o and "CERROJO_FD=7" not in o and "ACTA_SHA=" + "a" * 64 in o and o.index(IMAGEN_ID) > max(i for i, x in enumerate(o) if x == "-e"), o)
ok("B21.1 · rutas: al_anfitrion(/home/ros/summit_sesiones/…) = ~/summit_banco_a6/…; al_contenedor, la inversa; otra ruta no se toca",
   BU.al_anfitrion(A0, "/home/ros/summit_sesiones/prep_20261124_ajuste/rt_runtime") == h + "/prep_20261124_ajuste/rt_runtime"
   and BU.al_contenedor(A0, h + "/prep_20261124_ajuste/rva_3") == "/home/ros/summit_sesiones/prep_20261124_ajuste/rva_3"
   and BU.al_anfitrion(A0, "/opt/ros/humble/setup.bash") == "/opt/ros/humble/setup.bash"
   and BU.al_anfitrion(A0, "/home/ros/summit_sesionesX/y") == "/home/ros/summit_sesionesX/y", "")
with tempfile.TemporaryDirectory(prefix="r21b_") as td:
    viejo = BU.raiz
    BU.raiz = lambda m: td
    for k in range(1, 9):
        os.makedirs(os.path.join(td, "rva_%d" % k))
    b = BU.Bucle.__new__(BU.Bucle); b.m = "a6000"; b.a = types.SimpleNamespace(bancos=8, etiqueta="R21")
    ce = b.toma_cerrojos()
    for f in b._cerrojos:
        f.close()
    BU.raiz = viejo
ok("B21.2 · en la A6000 el bucle del anfitrión sólo toma el cerrojo de la máquina (el de cada banco lo toma su cola dentro del contenedor)",
   ce["pasa"] and [os.path.basename(x) for x in ce["tomados"]] == ["bucle_a6000.lock"], ce)
viejo_run = BU.subprocess.run
BU.subprocess.run = lambda c, **k: types.SimpleNamespace(returncode=0, stdout=IMAGEN_ID + "\n", stderr="")
i_ok = BU.imagen_del_acta(A0)
BU.subprocess.run = lambda c, **k: types.SimpleNamespace(returncode=0, stdout="sha256:" + "1" * 64 + "\n", stderr="")
i_otra = BU.imagen_del_acta(A0)
BU.subprocess.run = lambda c, **k: types.SimpleNamespace(returncode=1, stdout="", stderr="Error: No such image")
i_no = BU.imagen_del_acta(A0)
BU.subprocess.run = viejo_run
ok("B21.3 · imagen_del_acta (docker FALSO): el ID del acta → nada; otro ID o ninguna imagen → lo dice", i_ok == [] and i_otra and i_no, (i_ok, i_otra, i_no))
sb = open(os.path.join(R, "bucle_rt.py"), encoding="utf-8").read()
ok("B21.4 · en la A6000 nunca se llama al lector: prepara_acta PARA sin el paquete importado, main PARA si quedara algo por generar, la prueba de "
   "carga sola no corre; el contenedor que no arranca (rc 125–127) PARA 7; el congelado entero, dentro del contenedor (prueba previa)",
   'if AC.generado(A) and not AC.importado(A):' in sb and 'A6000: aquí no se generan listas ni se abre D4 (D3′)' in sb
   and 'la A6000 no genera listas: importa el paquete de gpuedge (D3′)' in sb and "p.returncode in (125, 126, 127)" in sb
   and 'mc = AC.comprueba_congelado(A, M, os.path.dirname(os.path.abspath(cong))) if a.maquina == "gpuedge" else []' in sb
   and '"/tmp/h/summit_sesiones' not in sb.split("def prepara_acta")[0].split("class Bucle")[1], "")

# ------------------------------------------------------------------------------------------------ L21
paras = []


def para_(m, rc, **kw):
    paras.append((m, rc)); raise SystemExit(rc)


Afake = dict()
viejo = (AC.generado, AC.conjunto, AC.lotes_de, AC.lote_en_acta)
AC.generado = lambda A: True; AC.conjunto = lambda A: {}
AC.lotes_de = lambda A: {"RT_gpuedge_L01": dict(maquina="gpuedge"), "RT_a6000_L01": dict(maquina="a6000")}
AC.lote_en_acta = lambda A, G, nom, maquina=None: (_ for _ in ()).throw(AC.Rechazo("el lote %s es de la máquina gpuedge según el acta, no de %s" % (nom, maquina))) \
    if maquina != AC.maquina_de_lote(nom) else []
a1 = types.SimpleNamespace(maquina="a6000", lotes=["D4"]); a2 = types.SimpleNamespace(maquina="a6000", lotes=["RT_gpuedge_L01"])
try:
    BU.resuelve_lotes(a1, Afake, "/x", para_); r1 = None
except SystemExit as e:
    r1 = e.code
try:
    BU.resuelve_lotes(a2, Afake, "/x", para_); r2 = None
except SystemExit as e:
    r2 = e.code
AC.generado, AC.conjunto, AC.lotes_de, AC.lote_en_acta = viejo
ok("L21.0 · resuelve_lotes en la A6000: «--lotes D4» = sólo los de la A6000; un lote de gpuedge → PARA 6 con «máquina»",
   r1 is None and a1.lotes == ["RT_a6000_L01"] and r2 == 6 and "máquina" in paras[-1][0], (r1, a1.lotes, r2, paras))

# ------------------------------------------------------------------------------------------------ X21 · el paquete, sobre el mundo del E16


def py_en(D, code, *args):
    o = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, %r)\n" % D + code] + list(args), capture_output=True,
                       text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return o.returncode, o.stdout, o.stderr


with tempfile.TemporaryDirectory(prefix="r21x_") as T:
    T = os.path.realpath(T); py = sys.executable
    W = E15.mundo_eval(T, F, "x21"); W["py"] = py; td, D = W["td"], W["D"]
    shutil.copy(os.path.join(F["RT"], "prueba_carga.py"), os.path.join(D, "prueba_carga.py"))
    tar, st, anc, n = E13.d4_falsa(W, "D4_X21_SINTETICA")
    rc, o_, e_, a, s, reg = E16.acta_c3(W, F, py, tar, st, anc, n, "acta_x21.json")
    rc2, _, e2 = E13.corre(py, [os.path.join(D, "congela.py"), "--acta", a, "--acta-sha", s]) if s else (1, "", "")
    rc3, o3, e3 = E13.listas(W, py, a, s) if s else (1, "", "")
    ok("X21.0 · el mundo del E16 (acta de PRUEBA, D4 FALSA de %d): acta, congelado y «listas» rc 0" % n, rc == 0 and rc2 == 0 and rc3 == 0,
       (E13.ult(e_), E13.ult(e2), E13.ult(e3)))
    LD = os.path.join(td, "d4", "lector_d4.py"); pk = os.path.join(td, "paquete_a6000")
    rc, o, e = E13.corre(py, [LD, "exporta", "--acta", a, "--acta-sha", s, "--maquina", "a6000", "--salida", pk, "--prueba"])
    R0 = json.loads(o.strip().splitlines()[-1]) if rc == 0 else {}
    G = os.path.join(td, "rt_D4_sellado"); CJ = json.load(open(os.path.join(G, "conjunto.json")))
    ca = [x for x in CJ if x["maquina"] == "a6000"]; cg = [x for x in CJ if x["maquina"] == "gpuedge"]
    J = json.load(open(os.path.join(pk, "EXPORTADO.json"))) if rc == 0 else {}
    filas = [json.loads(l) for l in open(reg)] if os.path.isfile(reg) else []
    fx = [x for x in filas if x.get("resultado") == "listas_exportadas"]
    ok("X21.1 · «lector_d4 exporta --maquina a6000»: rc 0; el paquete trae SÓLO los lotes y las listas de la A6000 (ninguno de gpuedge), cada uno "
       "con el sha de GENERADO.json, y sus entradas con su sha; ficheros de sólo lectura",
       rc == 0 and ca and cg and sorted(J.get("listas") or {}) == sorted({x["lista"] for x in ca})
       and sorted(J.get("lotes") or {}) == sorted({x["lote"] for x in ca}) and not any("gpuedge" in k for k in J.get("lotes") or {})
       and sorted(os.listdir(os.path.join(pk, "listas"))) == sorted({x["lista"] for x in ca})
       and all(sha(os.path.join(pk, "listas", k)) == v for k, v in (J.get("listas") or {}).items())
       and J.get("generado_sha256") == sha(os.path.join(G, "GENERADO.json")) and J.get("conjunto_maquina_sha256") == AC.sha_entradas(ca)
       and not os.access(os.path.join(pk, "EXPORTADO.json"), os.W_OK), (E13.ult(e), sorted(J.get("lotes") or {})))
    ok("X21.2 · el RASTRO: una fila «listas_exportadas» en el registro del lector (destino a6000, sha del paquete, cuántos lotes, listas y trabajos, "
       "y la hora); no es una apertura (ni «intento_listas» ni «abierta» nuevas)",
       len(fx) == 1 and fx[0].get("destino") == "a6000" and fx[0].get("paquete_sha256") == sha(os.path.join(pk, "EXPORTADO.json"))
       and fx[0].get("n_listas") == len(J.get("listas") or {}) and fx[0].get("n_trabajos") == len(ca) and fx[0].get("hora")
       and sum(1 for x in filas if x.get("resultado") == "intento_listas") == 1 and not any(x.get("resultado") == "abierta" for x in filas),
       fx)
    rcg, _, eg = E13.corre(py, [LD, "exporta", "--acta", a, "--acta-sha", s, "--maquina", "gpuedge", "--salida", os.path.join(td, "pg"), "--prueba"])
    rcd, _, ed = E13.corre(py, [LD, "exporta", "--acta", a, "--acta-sha", s, "--maquina", "a6000", "--salida", os.path.join(G, "dentro"), "--prueba"])
    rcp, _, ep = E13.corre(py, [LD, "exporta", "--acta", a, "--acta-sha", s, "--maquina", "a6000", "--salida", pk, "--prueba"])
    ok("X21.3 · el lector NO exporta para gpuedge (la máquina de D4), ni dentro de lo generado, ni encima de un paquete que ya existe",
       rcg != 0 and "gpuedge" in eg and rcd != 0 and "dentro" in ed and rcp != 0 and "ya existe" in ep, (E13.ult(eg), E13.ult(ed), E13.ult(ep)))
    # la «A6000»: una copia del árbol SIN lo generado (ni el tar de D4, ni el registro), con el paquete en su sitio
    T2 = os.path.join(T, "a6000"); os.makedirs(T2)
    td2 = os.path.join(T2, os.path.basename(td))
    shutil.copytree(td, td2, symlinks=True, ignore=lambda d, fs: [f for f in fs if f in ("rt_D4_sellado", "paquete_a6000") or "SINTETICA" in f
                                                                  or f.startswith("registro_prueba_d4") or f.endswith(".lock")])
    shutil.copytree(pk, os.path.join(td2, "rt_D4_sellado"))
    a2 = os.path.join(td2, os.path.relpath(a, td)); D2 = os.path.join(td2, os.path.relpath(D, td))
    code = ("from rt import acta as AC\nimport json\nA = AC.lee(sys.argv[1], sys.argv[2])\nC = AC.conjunto(A)\nG = AC.dir_gen(A)\n"
            "L = AC.lotes_de(A)\nm = []\nfor n, x in sorted(L.items()):\n    try:\n        AC.lote_en_acta(A, G, n, maquina=x.get('maquina'))\n"
            "    except AC.Rechazo as e:\n        m.append(str(e)[:100])\n"
            "print(json.dumps(dict(importado=AC.importado(A), n=len(C), maq=sorted({e['maquina'] for e in C.values()}), lotes=sorted(L), malos=m,"
            " gen=A['_generado'].get('importado'))))")
    rci, oi, ei = py_en(D2, code, a2, s)
    Ji = json.loads(oi.strip().splitlines()[-1]) if rci == 0 else {}
    ok("X21.4 · en la «A6000» (copia sin las generadas, con el paquete): importado; rt/acta.conjunto = SÓLO los trabajos de la A6000 (por sha) y "
       "cada lote pasa lote_en_acta (lo que mira el bucle y la cola)",
       rci == 0 and Ji.get("importado") and Ji.get("n") == len(ca) and Ji.get("maq") == ["a6000"] and Ji.get("lotes") == sorted({x["lote"] for x in ca})
       and not Ji.get("malos") and Ji.get("gen"), (E13.ult(ei), Ji))
    P2 = os.path.join(td2, "rt_D4_sellado")
    for x in (P2, os.path.join(P2, "listas")):
        os.chmod(x, 0o755)
    una = sorted(os.listdir(os.path.join(P2, "listas")))[0]; f1 = os.path.join(P2, "listas", una); os.chmod(f1, 0o644)
    v1 = open(f1).read(); open(f1, "w").write(v1.replace("}", ', "x": 1}', 1))
    rcm, om, em = py_en(D2, code, a2, s)
    open(f1, "w").write(v1)
    open(os.path.join(P2, "listas", "RT_B1__OTRA.jsonl"), "w").write("{}\n")
    rcx, ox, ex = py_en(D2, code, a2, s)
    os.remove(os.path.join(P2, "listas", "RT_B1__OTRA.jsonl"))
    shutil.copyfile(os.path.join(G, "GENERADO.json"), os.path.join(P2, "GENERADO.json"))
    rcg2, og2, eg2 = py_en(D2, "from rt import acta as AC\nA = AC.lee(sys.argv[1], sys.argv[2])\nprint(AC.importado(A))", a2, s)
    os.remove(os.path.join(P2, "GENERADO.json"))
    ok("X21.5 · el paquete importado PARA si una lista no tiene su sha, si trae un fichero de más; y con GENERADO.json al lado ya no es «importado»",
       rcm != 0 and "sha del paquete" in em and rcx != 0 and "de más" in ex and og2.strip() == "False", (E13.ult(em), E13.ult(ex), og2))
    # fuera de gpuedge, listas/abre/exporta de verdad (no prueba) PARAN en en_la_maquina_d4
    LDm = mod("lector_d4_r21", LD)
    import socket as _so
    viejo_h = LDm.socket.gethostname
    LDm.socket.gethostname = lambda: "Edge-5g-era"
    try:
        LDm.en_la_maquina_d4(); h1 = None
    except LDm.Denegada as e:
        h1 = str(e)
    LDm.socket.gethostname = lambda: "GPUEDGE"
    try:
        LDm.en_la_maquina_d4(); h2 = None
    except LDm.Denegada as e:
        h2 = str(e)
    LDm.socket.gethostname = viejo_h
    sl = open(LD, encoding="utf-8").read()
    ok("X21.6 · en_la_maquina_d4: «Edge-5g-era» (la A6000) → Denegada; «GPUEDGE» → pasa; listas y abre lo llaman fuera de prueba, tras el sello "
       "del tar y ANTES de extraer; exporta también",
       h1 and "sólo en gpuedge" in h1 and h2 is None and sl.count("if not prueba:                                                 # RONDA 21 (D3′): sólo en gpuedge") == 2
       and sl.index("en_la_maquina_d4()", sl.index("def listas(")) < sl.index("extrae_tar(tar", sl.index("def listas("))
       and sl.index("en_la_maquina_d4()", sl.index("def abre(")) < sl.index("extrae_tar(d4", sl.index("def abre("))
       and "en_la_maquina_d4()" in sl[sl.index("def exporta("):sl.index("def retira(")], (h1, h2))

# ------------------------------------------------------------------------------------------------ V21 · la vuelta
with tempfile.TemporaryDirectory(prefix="r21v_") as T:
    ra = os.path.join(T, "a6", "prep"); rg = os.path.join(T, "ge", "prep")
    for k in (1, 2):
        for sub in ("rt_D4_sellado/corridas", "rt_D4_sellado/log/X", "D4_vieja/corridas", "rt/corridas"):
            os.makedirs(os.path.join(ra, "rva_%d" % k, sub))
        open(os.path.join(ra, "rva_%d" % k, "rt_D4_sellado", "corridas", "RT_B1__E%d.jsonl" % k), "w").write("{\"x\": %d}\n" % k)
        open(os.path.join(ra, "rva_%d" % k, "rt_D4_sellado", "guardados.txt"), "w").write("RT_B1__E%d RT_a6000_L01\n" % k)
        open(os.path.join(ra, "rva_%d" % k, "rt_D4_sellado", "log", "X", "amcl.log"), "w").write("Setting pose\n")
        open(os.path.join(ra, "rva_%d" % k, "D4_vieja", "corridas", "viejo.jsonl"), "w").write("NO\n")
        open(os.path.join(ra, "rva_%d" % k, "rt", "corridas", "abierto.jsonl"), "w").write("NO\n")
        os.makedirs(os.path.join(rg, "rva_%d" % k))
    lg = os.path.join(ra, "bucle_a6000_F8.log"); open(lg, "w").write('{"evento": "fin"}\n')
    BA = {"rva_1": os.path.join(ra, "rva_1"), "rva_2": os.path.join(ra, "rva_2")}; BG = {k: os.path.join(rg, k) for k in BA}
    meta = dict(acta_sha256="a" * 64, paquete_sha256="p" * 64, generado_sha256="g" * 64, conjunto_maquina_sha256="c" * 64)
    tf = os.path.join(T, "DEVUELTO.tar"); s_t, Dv = DV.empaqueta_arbol(ra, BA, [lg], meta, tf)
    with tarfile.open(tf) as Tt:
        nombres = sorted(m.name for m in Tt.getmembers())
    ok("V21.0 · empaqueta: DEVOLUCION.json delante, rva_K/rt_D4_sellado/ entera de cada banco y el registro del bucle; NADA de la D4 vieja del banco "
       "ni de rt/ abierto; el tar y su .sha256, de sólo lectura",
       nombres[0] == "DEVOLUCION.json" and "bucle_a6000_F8.log" in nombres and all(("rt_D4_sellado" in x) for x in nombres if x.startswith("rva_"))
       and not any("D4_vieja" in x or "/rt/" in x for x in nombres) and Dv["n_ficheros"] == 7 and open(tf + ".sha256").read().split()[0] == s_t
       and not os.access(tf, os.W_OK), nombres)
    fila = dict(resultado="listas_exportadas", paquete_sha256="p" * 64, acta_sha256="a" * 64, destino="a6000")
    esp = dict(acta_sha256="a" * 64, generado_sha256="g" * 64); rd = os.path.join(rg, "devoluciones_a6000.jsonl")
    def rec(tar=tf, tsha=None, filas=(fila,), e=esp):
        try:
            return DV.recibe_arbol(tar, tsha or s_t, rg, BG, e, list(filas), rd), None
        except DV.Para as x:
            return None, str(x)
    r_mal1 = rec(tsha="0" * 64)[1]; r_mal2 = rec(filas=(dict(fila, paquete_sha256="q" * 64),))[1]
    r_mal3 = rec(e=dict(esp, generado_sha256="h" * 64))[1]
    r_ok, e_ok = rec()
    llegado = os.path.join(rg, "rva_2", "rt_D4_sellado", "corridas", "RT_B1__E2.jsonl")
    ok("V21.1 · recibe: otro sha del tar, un paquete que no está en el registro como «listas_exportadas», u otro GENERADO → PARA; bien → cada fichero "
       "en <raíz>/rva_K/rt_D4_sellado/ con su sha, sólo lectura; el registro del bucle en devuelto_a6000/; una fila en devoluciones_a6000.jsonl",
       r_mal1 and "sha tecleado" in r_mal1 and r_mal2 and "listas_exportadas" in r_mal2 and r_mal3 and "generado_sha256" in r_mal3
       and e_ok is None and open(llegado).read() == '{"x": 2}\n' and not os.access(llegado, os.W_OK)
       and os.path.isfile(os.path.join(rg, "devuelto_a6000", "bucle_a6000_F8.log")) and len(open(rd).readlines()) == 1
       and r_ok["n_ficheros"] == 7, (r_mal1, r_mal2, r_mal3, e_ok))
    r_dos = rec()[1]
    ok("V21.2 · recibir otra vez → PARA (ya existe rva_K/rt_D4_sellado: no se mezcla)", r_dos and "no se mezcla" in r_dos, r_dos)
    # un tar con un miembro fuera, y uno con un fichero que no casa con DEVOLUCION.json
    t2 = os.path.join(T, "malo.tar")
    with tarfile.open(t2, "w") as Tt:
        b = json.dumps(dict(Dv, ficheros={"../fuera": "0" * 64})).encode(); ti = tarfile.TarInfo("DEVOLUCION.json"); ti.size = len(b); Tt.addfile(ti, io.BytesIO(b))
        ti = tarfile.TarInfo("../fuera"); ti.size = 1; Tt.addfile(ti, io.BytesIO(b"x"))
    r_fu = rec(tar=t2, tsha=sha(t2))[1]
    t3 = os.path.join(T, "malo3.tar")
    with tarfile.open(t3, "w") as Tt:
        b = json.dumps(dict(Dv, ficheros={"rva_1/rt_D4_sellado/z": "0" * 64})).encode(); ti = tarfile.TarInfo("DEVOLUCION.json"); ti.size = len(b); Tt.addfile(ti, io.BytesIO(b))
        ti = tarfile.TarInfo("rva_1/rt_D4_sellado/z"); ti.size = 1; Tt.addfile(ti, io.BytesIO(b"x"))
    shutil.rmtree(os.path.join(rg, "rva_1", "rt_D4_sellado")); shutil.rmtree(os.path.join(rg, "rva_2", "rt_D4_sellado"))
    r_sh = rec(tar=t3, tsha=sha(t3))[1]
    os.symlink("/etc/hosts", os.path.join(ra, "rva_1", "rt_D4_sellado", "enlace"))
    try:
        DV.empaqueta_arbol(ra, BA, [lg], meta, os.path.join(T, "otro.tar")); r_en = None
    except DV.Para as x:
        r_en = str(x)
    ok("V21.3 · un miembro con «..» → PARA; un fichero sin el sha de DEVOLUCION.json → PARA; empaquetar con un enlace dentro → PARA (no se sigue)",
       r_fu and "ruta relativa limpia" in r_fu and r_sh and "sha de DEVOLUCION" in r_sh and r_en and "enlace" in r_en, (r_fu, r_sh, r_en))

# ------------------------------------------------------------------------------------------------ M21 · la máquina como bloque y menores
cel = [c for c in range(20) for _ in (0, 1)]; yc = np.random.default_rng(3).random(20); y = np.array([yc[c] + 0.1 * (i % 2) for i, c in enumerate(cel)], float)
f_ = lambda idx: {"m": float(np.mean(y[idx]))}
a0 = ME.bootstrap_celdas(f_, cel, ("m",), 300, 7)
a1 = ME.bootstrap_celdas(f_, cel, ("m",), 300, 7, estrato=["g"] * len(cel))
est = ["g" if c < 7 else "a" for c in cel]
a2 = ME.bootstrap_celdas(f_, cel, ("m",), 300, 7, estrato=est)
try:
    ME.bootstrap_celdas(f_, cel, ("m",), 50, 7, estrato=["g" if i % 2 else "a" for i in range(len(cel))]); a3 = None
except ValueError as e:
    a3 = str(e)
ok("M21.0 · bootstrap_celdas: con una sola máquina (o sin estrato) da EXACTAMENTE lo de antes; con dos, remuestrea dentro de cada una (otro IC); "
   "una celda en dos máquinas → ValueError",
   a0 == a1 and a2 != a0 and a2["m"] and a3 and "dos máquinas" in a3, (a0, a1, a2, a3))
fl = [dict(trial_id="T%d" % i, celda=i // 2, politica="B1", excluido=False, exito_seguro=i % 2, abortado=0, choque_o_parada=0, motivo_fin="x",
           _maquina="gpuedge" if i < 8 else "a6000", **{k: None for k in ME.MEDIDAS_13_2 if k not in ("exito_seguro", "abortado", "choque_o_parada")})
      for i in range(20)]
Lz = ME.lazo(fl, n_boot=50, _prueba=True)
ok("M21.1 · lazo con «_maquina» (la pone informe_fase8): IC por celdas con la máquina como bloque, y lo dice («ic95_celdas_bloques»)",
   Lz["B1"].get("ic95_celdas_bloques") == ["a6000", "gpuedge"] and Lz["B1"].get("ic95_celdas"), Lz["B1"].get("ic95_celdas_bloques"))
si = open(os.path.join(R, "informe_fase8.py"), encoding="utf-8").read()
ok("M21.2 · informe_fase8: «por_maquina» en cuenta (lazo de cada máquina sobre los comunes) y la sección «DESCRIPTIVO por máquina», sin pruebas ni Holm",
   'por_maquina = {m: dict(comunes=' in si and "DESCRIPTIVO por máquina (D3′: la máquina entra como bloque; sin pruebas ni Holm)" in si
   and "texto_maquinas(I, w)" in si, "")


def j131(por, nc):
    dec = ME.subconjuntos_8()
    X_ = dict(rotulo=dec["rotulo"], decision=dec["decision"], subconjuntos=dec["subconjuntos"], anchura_puerta=dec["anchura_puerta"],
              por_subconjunto={i: dict(n_celdas_presentes=k, n_ensayos=2 * k if isinstance(k, int) else 0, lecturas={}) for i, k in por.items()},
              celdas_no_casan=nc)
    return dict(subconjuntos_8=X_, condiciones=[])


def s131(J, es_prueba):
    try:
        return IN.subconjuntos_131(J, es_prueba), None
    except SystemExit as e:
        return None, str(e)


lleno = {"posicion_no_vista": 80, "sesgo_localizacion_no_visto": 11, "rumbo_no_visto": 10}
mb = [s131(j131(lleno, nc), False)[1] for nc in ("", {}, 0)] + [s131(j131(dict(lleno, rumbo_no_visto="10"), []), False)[1],
                                                                 s131(j131(dict(lleno, rumbo_no_visto=True), []), False)[1]]
mb_ok = s131(j131(lleno, []), False)[1]
ok("M21.3 · (m-b) en una evaluación, «celdas_no_casan» = «», {} o 0, o un «n_celdas_presentes» en texto o bool → PARA; con todo bien, pasa",
   all(x and ("tipos" in x or "no casan" in x) for x in mb) and mb_ok is None, (mb, mb_ok))
out = []
X0 = dict(rotulo="DESCRIPTIVO, §8", decision="D2", subconjuntos=ME.subconjuntos_8()["subconjuntos"], anchura_puerta={},
          por_subconjunto={"rumbo_no_visto": dict(n_celdas_presentes=2, n_ensayos=4, n_comunes=0, lazo=None)}, celdas_no_casan=[])
IN.texto_8(dict(resultado=dict(subconjuntos_8=X0), politicas=["B1"], seccion_13_1=None), out.append, lambda i: None)
ok("M21.4 · (m-c) un subconjunto con ensayos y 0 comunes lo dice en su línea («0 ensayos comunes … sin medidas del §13.2»)",
   any("0 ensayos comunes en este subconjunto (todos sus 4 ensayos" in l for l in out), out[:8])
md = []
for c in (None, "30", 30):
    try:
        ME.descriptivo_131([1, 0], {"B1": [1, 1]}, celda=c); md.append("pasa")
    except ValueError:
        md.append("ValueError")
    except TypeError:
        md.append("TypeError")
ok("M21.5 · (m-d) descriptivo_131 con celda None, un texto o un número (no una lista) → ValueError, no TypeError", md == ["ValueError"] * 3, md)

# ------------------------------------------------------------------------------------------------ PROC21
pr = open(F["PROC"], encoding="utf-8").read()
ok("PROC21.0 · el procedimiento es de la ronda 21, nombra D3′ y el fichero literal 2f037b80…; ya no dice «Nada de la a6000»",
   "Ronda 21" in pr and "D3′" in pr and "2f037b80" in pr and "Nada de la a6000" not in pr, "")
ok("PROC21.1 · paso 0: el tablón en las DOS máquinas (gpuedge y a6000), --exclusivo --ambito phd, y el porqué de las horas (duracion)",
   re.search(r"ocupa gpuedge --recurso cpu \\\n[^\n]*--exclusivo --ambito phd", pr) and re.search(r"ocupa a6000 --recurso cpu \\\n[^\n]*--exclusivo --ambito phd", pr)
   and "plan_lazo.duracion" in pr, "")
ok("PROC21.2 · las órdenes nuevas: «lector_d4.py exporta … --maquina a6000», el paso del paquete a la A6000 con su sha, el bucle de la A6000 con "
   "«--maquina a6000 --bancos 8», «devuelve_a6000.py empaqueta» y «recibe», y analiza_runtime --maquina=a6000 en gpuedge",
   "exporta --acta" in pr and "--maquina a6000 --salida" in pr and "--maquina a6000 --bancos 8" in pr and "devuelve_a6000.py empaqueta" in pr
   and "devuelve_a6000.py recibe" in pr and "--maquina=a6000" in pr, "")
ok("PROC21.3 · (m-a) dice que tras un «lote_sustituido» la máquina sigue con la mitad de bancos HASTA EL FINAL y que se prolonga en ese momento; "
   "(m-e) la decisión 2 citada con las comillas del fichero literal",
   "hasta el final" in pr and "lote_sustituido" in pr and "prolonga" in pr and "«una vez» = una por registro" in pr and '"una vez"' not in pr, "")
ok("PROC21.4 · el despliegue a la A6000: lo de la lista blanca del acta bajo summit_sesiones, byte a byte, más venv_c25, con su sha comprobado allí; "
   "y la 3070 no entra", "despliega_a6000" in pr and "venv_c25" in pr and "3070" in pr, "")

# ------------------------------------------------------------------------------------------------ K21
rec = {"lector_d4.py": sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K21.0 · RECETA_EVAL (RONDA 21) = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol; el lector y plan_lazo ya no son los de la 20",
   rec == AC.RECETA_EVAL and rec["lector_d4.py"] != "f6d08ac22b532e4fe16f7b690d4d098f0ed6fabbee8fc166782880d0b638e650"
   and rec["plan_lazo.py"] != "3eab999402d12401d47375f5e6da65f3dc078317a58323a708a3169a4d0749bc", {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
