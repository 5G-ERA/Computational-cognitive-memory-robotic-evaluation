#!/usr/bin/env python3
"""Batería de la RONDA 12 (27-nov-2026; runtime_humo/RONDA12.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo
inventado, en temporales propios que se borran, salvo lo que sólo se COPIA (lo mismo que prueba_ronda11.py, con su mundo
mundo_r11.py). La D4 es FALSA (…SINTETICA….tar, hecha aquí, registros inventados).
  D · el DENOMINADOR del §13.1 (REVISION_RONDA11 §2.2): APERTURA.json y la fila «abierta» con ensayos del tar y excluidos por
      motivo; la salida del conductor con su bloque «denominador»; la sección §13.1 del informe lo imprime y PARA si no suma.
  P · el INTÉRPRETE del §13.1 (§2.3): el conductor con otro python, o con el mismo binario por otra ruta, PARA ANTES de
      «evaluacion_131_inicio» (no gasta la evaluación); un acta sin py_rt_sha256 PARA; el informe imprime el intérprete y PARA si
      no es el PY_RT del acta.
  C · el CONDUCTOR (§2.5): el informe PARA si conductor_sha256 no es el de la receta del acta o el de su apertura.
  M · el MANIFIESTO (§2.6, m1 de la revisión 10): con la sección §13.1, cada procedencia del §13.2 trae el sha del manifiesto y es
      el del §13.1; PARA si difieren o falta.
  B · la D4 de los BANCOS (REVISION_RONDA11 D1): es_d4_recogida la reconoce (sólo como texto, rutas que no existen) y
      rt/metricas.abre_d4 la rechaza antes de leer nada; lo de siempre sigue igual.
  python3 -B pruebas/prueba_ronda12.py [RUNTIME]     (con un python que tenga numpy, sklearn y joblib: c25/.venv)
"""
import copy, importlib.util, json, os, shutil, subprocess, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
import mundo_r11 as MW         # noqa: E402
from rt import acta as AC      # noqa: E402
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:500] if det and not cond else ""), flush=True)


def registro(reg):
    return [json.loads(l) for l in open(reg) if l.strip()] if os.path.exists(reg) else []


def d4_falsa12(td, nombre="D4_R12_SINTETICA"):
    """D4 FALSA de 10 ensayos (5 celdas × 2), registros con la forma de analiza_rc para el analizador SINTÉTICO. 3: «excluido» de
    cat. 10 (señal de sistema); 4: «excluido» por salida infactible (los dos los quita el lector); 5: d estimada nula (rasgo nulo,
    lo quita lee_vista); 6: fallo de cat. 10 sin «excluido» (lo quita lee_vista). Desenlaces inventados."""
    LD = DF._mod(os.path.join(td, "d4"), "lector_d4"); EM = DF._mod(os.path.join(td, "d4"), "empaqueta_d4")
    C = os.path.join(td, nombre); rr = []
    for k in range(1, 11):
        tid = "D4F_R12_%d" % k; celda = (k + 1) // 2; exito = (k % 2 == 0)
        so = dict(trial_id=tid, particion="D4", maquina="gpuedge", d=0.70, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0, k_v=1.0, k_w=1.0,
                  retardo_s=0.0, celda=celda, subconjunto="FALSO")
        c = os.path.join(C, "gpuedge", "rvg_%d" % (1 + k % 2), "corridas"); os.makedirs(c, exist_ok=True)
        open(os.path.join(c, tid + ".jsonl"), "a").write(json.dumps(dict(trial_id=tid, sorteo=so, estado="FALSO")) + "\n")
        fc = None if exito else 6
        if k == 3:
            fc = 10
        if k == 4:
            fc = "salida_infactible"
        if k == 6:
            exito, fc = False, 10
        r = dict(trial_id=tid, particion="D4", celda=celda, subconjunto="FALSO", maquina="gpuedge", excluido=k in (3, 4),
                 robot_estimated_position_values=dict(d=None if k == 5 else 0.45 + 0.05 * k, l=-0.04 + 0.01 * k, t=-4.0 + k),
                 localisation_covariance=[0.0004 * k, 0.0, 0.0005, 0.001 * k], left_clearance=0.03 + 0.01 * k,
                 right_clearance=0.06 - 0.004 * k, approach_velocity=0.1, angular_velocity=0.0, success_label=exito,
                 failure_category=fc, nota="FALSO")
        if k == 3:
            r["system_failure_flag"] = True
        rr.append(r)
    open(os.path.join(C, "gpuedge", "registros_completos.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in rr))
    s_arbol, txt = LD.sha_carpeta(C)[:2]; open(C + ".sha256-manifiesto", "w").write(txt)
    EM.empaqueta(C, len(rr))
    return C + ".tar", sha(C + ".tar"), s_arbol, len(rr)


def lector(td, orden, args, prueba=True):
    return subprocess.run([sys.executable, "-B", os.path.join(td, "d4", "lector_d4.py"), orden] + list(args) + (["--prueba"] if prueba else []),
                          capture_output=True, text=True, env=ENV)


def conductor(td, acta, s, apd, py=None):
    return subprocess.run([py or sys.executable, "-I", "-B", os.path.join(td, "d4", "evalua_131.py"), "--acta", acta, "--acta-sha", s,
                           "--apertura", apd, "--motivo", "batería 12 (FALSO)", "--prueba"], capture_output=True, text=True, env=ENV)


def informe_mod():
    sp = importlib.util.spec_from_file_location("informe_r12", os.path.join(R, "informe_fase8.py")); IN = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(IN); IN.AC = AC
    return IN


def para_de(f, *a):
    try:
        f(*a)
        return None
    except SystemExit as x:
        return str(x)


# código que corre DENTRO de un python -I: carga d4/evalua_131.py (exige -I) y prueba sus dos comprobaciones nuevas con datos inventados
SONDA_131 = r'''
import importlib.util, json, sys, types
sp = importlib.util.spec_from_file_location("ev131", sys.argv[1]); EV = importlib.util.module_from_spec(sp); sys.modules["ev131"] = EV
sp.loader.exec_module(EV)
casos = json.loads(open(sys.argv[2]).read()); out = []
class ACf:
    @staticmethod
    def valores(A):
        return dict((A.get("entorno") or {}).get("valores") or {})
for que, x in casos:
    try:
        r = EV.denominador_apertura(x) if que == "den" else EV.interprete_del_acta(x, ACf)
        out.append(dict(ok=True, r=r))
    except EV.Para as e:
        out.append(dict(ok=False, error=str(e)))
print(json.dumps(out, ensure_ascii=False))
'''


# ================================================================================================================ D, P, C, M · el §13.1
with tempfile.TemporaryDirectory(prefix="r12_") as T:
    td, D, G = MW.arbol11(T, R); tar, st, anc, n = d4_falsa12(td)
    acta, s, reg, o = MW.acta11(td, D, G, R, tar, st, anc, n, "acta_r12.json", env=ENV)
    ok("D.prep · acta de PRUEBA (mundo_r11: B1 + C2 seca + C2.5 v2 + C3 fallida), D4 FALSA de %d ensayos con 2 + 2 exclusiones" % n, s,
       (o.stderr if o else "")[-400:])
    A = AC.lee(acta, s); j = AC.ab(A, A["politicas"]["C2.5"][0]); c2 = AC.ab(A, A["politicas"]["C2"][0]); a1 = os.path.join(G, "params", "A1.yaml")
    En = A.get("entorno") or {}
    ok("P.0 · escribe_acta apunta en «entorno» el PY_RT, su binario real y el sha de ese binario (py_rt_sha256)",
       AC.valores(A).get("PY_RT") == os.path.abspath(sys.executable) and En.get("py_rt_real") == os.path.realpath(sys.executable)
       and En.get("py_rt_sha256") == sha(os.path.realpath(sys.executable)), {k: En.get(k) for k in ("py_rt_real", "py_rt_sha256")})
    rs = AC.resumen(A) if hasattr(AC, "resumen") else ""
    ok("P.0b · el resumen del acta imprime el PY_RT con el sha de su binario", (not rs) or ("sha del binario %s" % En.get("py_rt_sha256")) in rs,
       [l for l in rs.splitlines() if "PY_RT" in l][:2])
    man = os.path.join(td, "EVAL_r12.json")
    r = lector(td, "congela", ["--salida", man, "--autoriza", "PRUEBA batería 12 (no es Adrián)", "--d4", tar, "--sha-d4", st, "--b1", a1,
                               "--runtime", os.path.join(D, "cfg.json"), "--evaluacion", os.path.join(D, "rt", "metricas.py"), "--c2", c2, "--c25", j,
                               "--acta", acta, "--acta-sha", s])
    ok("D.0 · congela con el acta", r.returncode == 0, r.stderr[-300:])
    sal = os.path.join(td, "resultados_D4_sellados_r12")
    r = lector(td, "abre", ["--acta", acta, "--acta-sha", s, "--congelado", man, "--sha-d4", st, "--motivo", "batería 12", "--d4", tar,
                            "--registro", reg, "--salidas", sal, "--analizador", "sintetico"])
    apd = os.path.join(sal, "apertura_%03d" % json.loads(r.stdout.strip().splitlines()[-1])["n"]) if r.returncode == 0 else None
    AP = json.load(open(os.path.join(apd, "APERTURA.json"))) if apd else {}
    ok("D.1 · abre: APERTURA.json trae el denominador del lector: 10 ensayos del tar, 8 filas, 2 excluidos (cat10_sistema 1, infactible 1)",
       AP.get("ensayos_tar") == 10 and AP.get("filas") == 8 and AP.get("excluidos") == 2
       and AP.get("excluidos_por_motivo") == {"cat10_sistema": 1, "infactible": 1}, (r.stderr[-300:], {k: AP.get(k) for k in ("ensayos_tar", "filas", "excluidos", "excluidos_por_motivo")}))
    fa = [x for x in registro(reg) if x.get("resultado") == "abierta"]
    ok("D.2 · … y la fila «abierta» del registro, lo mismo", fa and fa[-1].get("ensayos_tar") == 10 and fa[-1].get("excluidos_por_motivo") == AP.get("excluidos_por_motivo"), fa[-1:])
    # ------------------------------------------------------------ P · el intérprete, ANTES de gastar la evaluación
    otros = []
    for cand in ("/usr/bin/python3", "/opt/homebrew/bin/python3", "/usr/local/bin/python3"):
        if os.path.exists(cand) and os.path.realpath(cand) != os.path.realpath(sys.executable):
            otros.append(cand); break
    if otros:
        o = conductor(td, acta, s, apd, py=otros[0])
        ok("P.1 · el conductor con OTRO python (%s) → PARA por el PY_RT del acta, sin «evaluacion_131_inicio»" % otros[0],
           o.returncode != 0 and ("PY_RT" in o.stderr or "intérprete" in o.stderr) and not any(x.get("resultado") == "evaluacion_131_inicio" for x in registro(reg)),
           o.stderr[-300:])
    else:
        ok("P.1 · (no hay otro python en esta máquina: no se puede probar; se dice)", True)
    enl = os.path.join(T, "py_enlace"); os.symlink(sys.executable, enl)
    o = conductor(td, acta, s, apd, py=enl)
    ok("P.2 · el conductor con el MISMO binario por otra ruta (un enlace fuera del venv) → PARA («se lanza con el PY_RT del acta»), sin gastar",
       o.returncode != 0 and "PY_RT" in o.stderr and not any(x.get("resultado") == "evaluacion_131_inicio" for x in registro(reg)), o.stderr[-300:])
    sonda = os.path.join(T, "sonda_131.py"); open(sonda, "w").write(SONDA_131)
    pr, ps = En.get("py_rt_real"), En.get("py_rt_sha256"); py = AC.valores(A).get("PY_RT")
    Ab = dict(entorno=dict(valores=dict(PY_RT=py), py_rt_real=pr, py_rt_sha256=ps))
    casos = [["int", Ab], ["int", dict(entorno=dict(valores=dict(PY_RT=py), py_rt_real=pr))],
             ["int", dict(entorno=dict(valores=dict(PY_RT=py), py_rt_real=pr, py_rt_sha256="0" * 64))],
             ["int", dict(entorno=dict(valores=dict(PY_RT=py + "_otro"), py_rt_real=pr, py_rt_sha256=ps))],
             ["int", dict(entorno=dict(valores=dict(PY_RT=py), py_rt_real="/no/existe/python", py_rt_sha256=ps))],
             ["den", dict(ensayos_tar=10, filas=8, excluidos=2, excluidos_por_motivo={"cat10_sistema": 1, "infactible": 1}, sello=dict(ensayos=10))],
             ["den", dict(filas=8, excluidos=2, sello=dict(ensayos=10))],
             ["den", dict(ensayos_tar=10, filas=7, excluidos=2, excluidos_por_motivo={"cat10_sistema": 2}, sello=dict(ensayos=10))],
             ["den", dict(ensayos_tar=10, filas=8, excluidos=2, excluidos_por_motivo={"cat10_sistema": 1}, sello=dict(ensayos=10))],
             ["den", dict(ensayos_tar=10, filas=8, excluidos=2, excluidos_por_motivo={"cat10_sistema": 2}, sello=dict(ensayos=11))]]
    cf = os.path.join(T, "casos_131.json"); json.dump(casos, open(cf, "w"))
    o = subprocess.run([sys.executable, "-I", "-B", sonda, os.path.join(td, "d4", "evalua_131.py"), cf], capture_output=True, text=True, env=ENV)
    try:
        rr = json.loads(o.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        rr = [dict(ok=None, error=o.stderr[-300:])] * len(casos)
    ok("P.3 · evalua_131.interprete_del_acta: con el PY_RT del acta → sí (ruta, real, sha); sin py_rt_sha256, con otro sha, otra ruta u otro binario real → PARA",
       [x.get("ok") for x in rr[:5]] == [True, False, False, False, False] and (rr[0].get("r") or {}).get("sha256") == ps
       and "py_rt_sha256" in rr[1].get("error", ""), rr[:5])
    ok("P.4 · evalua_131.denominador_apertura: el bueno → sí; sin denominador, filas + excluidos ≠ ensayos, reparto que no suma, ensayos ≠ sello → PARA",
       [x.get("ok") for x in rr[5:]] == [True, False, False, False, False] and (rr[5].get("r") or {}).get("filas_vista") == 8, rr[5:])
    # ------------------------------------------------------------ la vía buena
    o = conductor(td, acta, s, apd)
    E = os.path.join(apd, "EVALUACION_131.json"); J = json.load(open(E)) if o.returncode == 0 and os.path.exists(E) else {}
    ok("D.3 · la vía buena (tras P.1 y P.2, que no gastaron la evaluación): rc 0", o.returncode == 0 and J, o.stderr[-400:])
    dn = J.get("denominador") or {}
    ok("D.4 · la salida lleva el denominador entero: 10 del tar − 2 del lector (cat10 1, infactible 1) − 2 de lee_vista (cat10 1, rasgo nulo 1) = 6 filas",
       dn.get("ensayos_tar") == 10 and dn.get("excluidos_lector") == 2 and dn.get("filas_vista") == 8 and dn.get("n_filas") == 6 == J.get("n_filas")
       and dn.get("excluidos_lee_vista") == {"cat10_sistema": 1, "infactible": 0, "rasgo_nulo": 1}, dn)
    it = J.get("interprete") or {}
    ok("P.5 · la salida lleva el intérprete del acta: ruta, binario real, sha y sys.prefix; el registro, su sha en la fila de inicio",
       it.get("ejecutable") == py and it.get("real") == pr and it.get("sha256") == ps and it.get("prefijo")
       and any(x.get("resultado") == "evaluacion_131_inicio" and x.get("interprete_sha256") == ps for x in registro(reg)), it)
    # ------------------------------------------------------------ la sección §13.1 del informe
    IN = informe_mod()
    S131 = IN.seccion_131(A, E, True)
    ok("D.5 · informe_fase8.seccion_131: denominador comprobado (suma), intérprete = PY_RT, conductor = receta",
       (S131.get("denominador") or {}).get("suma") is True and (S131.get("interprete") or {}).get("sha256") == ps
       and (S131.get("conductor") or {}).get("sha256") == sha(os.path.join(td, "d4", "evalua_131.py")), {k: S131.get(k) for k in ("denominador", "interprete", "conductor")})
    I = dict(acta_sha256=s, acta_tipo="prueba", congelado_sha256="0" * 64, informe_sha256="0" * 64, metricas_sha256="0" * 64, acta_py_sha256="0" * 64,
             lista_blanca_n=0, conjunto_sha256="0" * 64, politicas=["B1"], maquinas=["gpuedge"], procedencias=[], fallidas={},
             resultado=dict(ensayos=1, comunes=1, excluidos_en_alguna=0, exclusiones={"B1": {}}, exclusiones_tras_colocar={"B1": {}}, fallos_politica={},
                            lazo={"B1": {}}, secundaria_exclusion_como_no_exito={"B1": dict(exitos=1, n=1, tasa=1.0, excluidos_como_no_exito=0)},
                            holm=dict(decision=None, m_diseno=6), pareadas={}), seccion_13_1=S131)
    tx = IN.texto(I)
    ok("D.6 · el texto del §13.1 imprime el denominador («10 ensayos del tar − 2 … − 2 … = 6 filas»), el intérprete con su sha y el conductor",
       "denominador: 10 ensayos del tar − 2 excluidos por el lector" in tx and "= 6 filas (suma: SÍ" in tx and ("intérprete del §13.1: %s" % py) in tx
       and ps in tx and "= el de la receta del acta" in tx, [l for l in tx.splitlines() if "denominador" in l or "intérprete del" in l])
    # forjas sobre la salida APUNTADA (seccion_131 ya la aceptó): cada pieza nueva, en su función
    def con(**cambia):
        Jx = copy.deepcopy(J)
        for k, v in cambia.items():
            d_, *ks = k.split("__"); tgt = Jx
            for kk in [d_] + ks[:-1]:
                tgt = tgt.setdefault(kk, {})
            if ks:
                tgt[ks[-1]] = v
            else:
                Jx[d_] = v
        return Jx
    den_m = [("n_filas 7 (no suma)", con(n_filas=7)), ("lee_vista sin rasgo nulo", con(excluidos={"cat10_sistema": 1, "infactible": 0, "rasgo_nulo": 0})),
             ("bloque «denominador» con otros 11 del tar", con(denominador__ensayos_tar=11)), ("sin bloque «denominador»", con(denominador={})),
             ("APERTURA.json con otro sha", con(apertura__APERTURA_sha256="0" * 64))]
    e_den = [(nm, para_de(IN.denominador_131, A, Jx)) for nm, Jx in den_m]
    ok("D.7 · denominador_131 PARA si no suma, si la salida no casa con su apertura, si falta o si la apertura no tiene su sha",
       all(e for _, e in e_den) and para_de(IN.denominador_131, A, J) is None, e_den)
    e_int = [(nm, para_de(IN.interprete_131, A_, Jx)) for nm, A_, Jx in (
        ("otro sha", A, con(interprete__sha256="0" * 64)), ("otra ruta", A, con(interprete__ejecutable="/usr/bin/python3")),
        ("acta sin py_rt_sha256", dict(A, entorno={k: v for k, v in En.items() if k != "py_rt_sha256"}), J))]
    ok("P.6 · interprete_131 (informe) PARA si el intérprete de la salida no es el PY_RT del acta, o si el acta no trae su sha",
       all(e for _, e in e_int) and para_de(IN.interprete_131, A, J) is None, e_int)
    Asin = dict(A, muestra=dict(A["muestra"], d4={k: v for k, v in A["muestra"]["d4"].items() if k != "receta_sha256"}))
    otra_rec = lambda tipo: dict(A, tipo=tipo, muestra=dict(A["muestra"], d4=dict(A["muestra"]["d4"], receta_sha256=dict(
        A["muestra"]["d4"]["receta_sha256"], **{"evalua_131.py": "1" * 64}))))
    J1 = con(conductor_sha256="1" * 64)
    e_cd = [("otro conductor que el de la receta", para_de(IN.conductor_131, A, J1)), ("acta sin receta", para_de(IN.conductor_131, Asin, J)),
            ("prueba: salida = receta (otra), apertura con el de verdad", para_de(IN.conductor_131, otra_rec("prueba"), J1)),
            ("evaluación: salida = receta, ≠ RECETA_EVAL", para_de(IN.conductor_131, otra_rec("evaluacion"), J1))]
    ok("C.0 · conductor_131 PARA con otro conductor que el de la receta, con un acta sin receta, si la apertura se hizo con otro conductor "
       "y, en una evaluación, si no es rt/acta.RECETA_EVAL",
       all(e for _, e in e_cd) and "RECETA_EVAL" in e_cd[3][1] and "apertura" in e_cd[2][1] and para_de(IN.conductor_131, A, J) is None, e_cd)
    ok("C.1 · en una evaluación, el conductor se compara además con rt/acta.RECETA_EVAL (en el código)",
       "RECETA_EVAL.get(\"evalua_131.py\")" in open(os.path.join(R, "informe_fase8.py")).read().split("def conductor_131")[1].split("def cruza_manifiesto")[0])
    # ------------------------------------------------------------ M · el manifiesto del §13.1 y del §13.2
    sm = S131["manifiesto"]["sha256"]
    rb = [dict(filas="fg.jsonl", manifiesto_d4_sha256=sm), dict(filas="fa.jsonl", manifiesto_d4_sha256=sm)]
    casos_m = [("§13.1 y dos procedencias con su manifiesto", para_de(IN.cruza_manifiesto, rb, S131)),
               ("§13.1 y una procedencia con OTRO manifiesto", para_de(IN.cruza_manifiesto, [rb[0], dict(rb[1], manifiesto_d4_sha256="2" * 64)], S131)),
               ("§13.1 y las dos con otro (el mismo entre sí)", para_de(IN.cruza_manifiesto, [dict(x, manifiesto_d4_sha256="2" * 64) for x in rb], S131)),
               ("§13.1 y una procedencia SIN manifiesto (analiza de antes)", para_de(IN.cruza_manifiesto, [rb[0], dict(rb[1], manifiesto_d4_sha256=None)], S131)),
               ("sin §13.1, dos procedencias con manifiestos distintos", para_de(IN.cruza_manifiesto, [rb[0], dict(rb[1], manifiesto_d4_sha256="2" * 64)], None)),
               ("sin §13.1, sin manifiestos (destino abierto)", para_de(IN.cruza_manifiesto, [dict(filas="x")], None))]
    ok("M.0 · cruza_manifiesto: pasa sólo con el mismo manifiesto (o sin §13.1 ni manifiestos); PARA si difieren o si falta con §13.1",
       [e is None for _, e in casos_m] == [True, False, False, False, False, True], casos_m)
    sa = open(os.path.join(R, "analiza_runtime.py")).read(); si = open(os.path.join(R, "informe_fase8.py")).read()
    ok("M.1 · analiza_runtime apunta manifiesto_d4_sha256 en la procedencia tras comprobar el manifiesto (y antes de abrir ningún sellado); "
       "el informe lo pasa a cada procedencia y cruza ANTES de calcular",
       sa.index("AC.comprueba_manifiesto_d4(A, Mf,") < sa.index("manifiesto_d4_sha256=sm") < sa.index("crudo = ME.abre_d4(fj")
       and "manifiesto_d4_sha256=P.get(\"manifiesto_d4_sha256\")" in si
       and si.index("S131 = seccion_131(") < si.index("man_132 = cruza_manifiesto(res, S131)") < si.index("R = cuenta(filas, pols"))
    # ------------------------------------------------------------ lo de antes sigue: la repetición PARA
    o = conductor(td, acta, s, apd)
    ok("D.8 · repetir la evaluación sigue PARANDO («ya se evaluó»)", o.returncode != 0 and "ya se evaluó" in o.stderr, o.stderr[-200:])

# ================================================================================================================ B · la D4 de los bancos
LD = DF._mod(os.path.normpath(os.path.join(R, "..", "d4")), "lector_d4")
RZ, BS, N4 = LD.RAIZ, LD.BASE, LD.NOMBRE_D4          # el nombre de la D4, del lector (no escrito aquí)
banco = [RZ / "rvg_9" / N4 / "corridas" / "x.jsonl", RZ / "rva_3" / N4 / "x.jsonl",
         BS / "sesion_2026-11-26_recogida_v2" / "rvg_9" / N4 / "corridas" / "x.jsonl", RZ / "rvg_9" / N4]
# RONDA 13 (REVISION_RONDA12 m5.1): «carpeta/<N4>_no» ya NO es un negativo: sin la condición del padre, cualquier componente que
# empiece por el nombre de la D4 es D4 de la recogida (lo prueba prueba_ronda13.py, V.0). En su lugar, un nombre que lo CONTIENE
# sin empezar por él, que sigue sin serlo.
no_banco = [RZ / "rvg_9" / "rt_D4_sellado" / "x.jsonl", RZ / "rvg_9" / "corridas" / "x.jsonl", RZ / "rvg_9" / "rt" / "D4_otra" / "x.jsonl",
            RZ / "carpeta" / ("no_" + N4) / "x"]
ok("B.0 · (D1 de la revisión 11) es_d4_recogida reconoce la D4 de los bancos (<raíz>/rvg_K/<D4>/…, rva_K, y en la recogida) — "
   "sólo como texto, rutas que no existen",
   all(not p.exists() for p in banco) and all(LD.es_d4_recogida(p) for p in banco), [(str(p), LD.es_d4_recogida(p)) for p in banco])
ok("B.1 · … y no lo que no es D4 de un banco (rt_D4_sellado, corridas, otro nombre, una carpeta que no es de banco)",
   not any(LD.es_d4_recogida(p) for p in no_banco), [(str(p), LD.es_d4_recogida(p)) for p in no_banco])
ok("B.2 · lo de siempre sigue: el tar, sus manifiestos y las D4 vetadas, sí; un tar FALSO …SINTETICA….tar, no",
   all(LD.es_d4_recogida(q) for q in [LD.D4_TAR, LD.manifiesto_tar(LD.D4_TAR)] + list(LD.D4_VETADAS))
   and not LD.es_d4_recogida(RZ / "x" / "D4_R12_SINTETICA.tar"))
sys.path.insert(0, R)
from rt import metricas as ME   # noqa: E402
e = para_de(ME.abre_d4, str(banco[0]), "/no/existe/manifiesto.json", "/no/existe/acc.jsonl")
ok("B.3 · rt/metricas.abre_d4 con la ruta de la D4 de un banco → la rechaza el lector ANTES de mirar el manifiesto (sólo texto)",
   e and "no lee la D4" in e and not os.path.exists("/no/existe/acc.jsonl"), e)

print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
