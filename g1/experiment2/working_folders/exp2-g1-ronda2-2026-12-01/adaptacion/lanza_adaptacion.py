#!/usr/bin/env python3
"""RONDA 2 (fase 12b): el lanzador de la fase 12 con las preparaciones de la ronda 2.
Lanzador de la ADAPTACIÓN (fase 12, G1 simulado): una tanda de 5 llamadas de C2-A o de C3-A a Kimi K2.5 por bedrock-mantle ·
1-dic-2026. LA ÚNICA ORDEN QUE LLAMA AL MODELO EN LA FASE 12 pasa por aquí, y sólo con el sí de Adrián en el momento.

Es el camino B del estudio (estudio/TUBERIA_MANTLE.md, §3.2). Importa SIN TOCARLAS las piezas de la construcción
(c2c3_mantle/guiones: mantle_comun, corre_mantle, comprueba_autorizacion, presupuesto_mantle y compara_precio; y el lanzador de
kimi-k2.5, comprobado por su sha, sólo para leer su ANCLA). Cambia únicamente:
  · sus preparaciones, fijadas por huella AQUÍ: C2A → preparaciones_v2/prep_C2A y C3A → preparaciones_v2/prep_C3A;
  · su condición (C2A, C3A), que pasa a corre_llm.py llama como --cond C2 o C3;
  · su carpeta de salida: <fase 12>/real/<C2A|C3A>/corridas/<C2A|C3A>_E0, que no puede existir;
  · su clave de autorización (mantle·kimi-k2.5·C2A·E0 o C3A) y su «Paso:», que tiene que llevar la huella ENTERA de los mensajes.
Todo lo demás lo hacen las MISMAS funciones del lanzador de kimi-k2.5, por este orden y antes de gastar nada: las anclas de la
tubería (guiones y código con sus sha; si alguno cambió, no se lanza), el MISMO cerrojo (c2c3_mantle/.corre_mantle.cerrojo: una
orden de mantle a la vez), la configuración (la variante «pleno» anclada y nada más), la autorización (forma, ventana de 2 h, sin
la marca del ensayo, la clave de este paso, el modelo y la config), que no esté gastada (sha y sello en gasto.jsonl), la
preparación, la sonda que pasó con esa configuración (kimi-k2.5/real/C2/sonda), la carpeta de salida, el precio y que la reserva
del peor caso quepa en el tope. Si algo falla: sale 3, sin reservar, sin clave y sin carpeta. Si todo pasa, con_bedrock.sh
reserva 5 llamadas en gasto.jsonl y ejecuta corre_llm.py llama; la salida se filtra (fuera toda línea con «bearer») y se apunta en
<fase 12>/logs/.
Ensayo en seco: con MANTLE_ENSAYO=DIR, como el de la casa (copia de con_bedrock sin Llavero, config_prueba, modo prueba, la sonda
y las salidas bajo DIR). En ese modo no se exige la huella fijada de la preparación (como en el lanzador de kimi-k2.5).

  lanza_adaptacion.py llama C2A|C3A SALIDA CONFIG SHA AUTORIZACION
"""
import datetime
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
V2 = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2")
G = V2 / "c2c3_mantle" / "guiones"
K = V2 / "c2c3_mantle" / "kimi-k2.5"
sys.path.insert(0, str(G))
sys.dont_write_bytecode = True
import mantle_comun as MC              # noqa: E402
import corre_mantle as CM              # noqa: E402
import comprueba_autorizacion as CA    # noqa: E402
import presupuesto_mantle as PT        # noqa: E402
import compara_precio as CP            # noqa: E402

LANZADOR_KIMI = (K / "lanza_kimi-k2.5.py", "b89dd5b16074c7355a15369a7baa52d20b8b23a15d661a181b3fe5b444011f72")
PREPS = {"C2A": (AQUI / "preparaciones_r2" / "prep_C2A", "5cadaa4147430be70245a0d8d70976c8705f901ddff8adb8e0ec390c79287360"),   # RONDA 2
         "C3A": (AQUI / "preparaciones_r2" / "prep_C3A", "c418b02cd65fc2ab82d174c71e06159b13c50f47bf7f63ecbc1b493aa825f975")}
# (preparaciones_v2, tras la revisión en contra del 1-dic: caja unión en C2-A, tope del acople y cabecera completa en C3-A)
COND_LLM = {"C2A": "C2", "C3A": "C3"}
ALIAS, PASO, N, VARIANTE = "kimi-k2.5", "E0", 5, "pleno"
CM._QUIEN[0] = "lanza_adaptacion.py"
para = CM.para


def raiz(ens):
    """Dónde viven las salidas, la autorización y los registros: la carpeta de la fase 12, o la del ensayo."""
    return ens if ens else AQUI


def ancla_kimi():
    p, h = LANZADOR_KIMI
    if MC.sha(p) != h:
        para("el lanzador de kimi-k2.5 no es el que se estudió (%s…): PARAR y decírselo a Adrián" % h[:12])
    spec = importlib.util.spec_from_file_location("lanza_kimi_ancla", str(p))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)                       # sólo define ANCLA e importa corre_mantle: su main va tras __main__
    return m.ANCLA


def juzga_autorizacion(datos, ancla, cond_a, h_cfg, h_men, ens):
    """La de la construcción (comprueba_autorizacion.analiza y las mismas reglas de juzga) con la clave y el paso de aquí."""
    an = CA.analiza(datos)
    if an["motivo"]:
        return an["motivo"]
    if not ens and MC.MARCA_ENSAYO.lower() in an["palabras"].lower():
        return "la autorización es del ensayo en seco («%s»): en real no vale" % MC.MARCA_ENSAYO
    ahora = time.time()
    if an["epoca"] - ahora > CA.FUTURO_S:
        return "la hora de la autorización está en el futuro (%s)" % an["instante"]
    if ahora - an["epoca"] > MC.VENTANA_H * 3600:
        return "la autorización es de hace más de %.1f h (%s): hace falta un sí nuevo" % (MC.VENTANA_H, an["instante"])
    esperada = "Clave: " + MC.clave(ALIAS, cond_a, PASO)
    if an["clave"] != esperada:
        return "la autorización no es de este paso: su línea de clave no es «%s»" % esperada
    if not CA.rx_modelo(ancla["modelo"]).search(an["modelo"]) or ("config sha256 %s" % h_cfg) not in an["modelo"]:
        return "la línea «Modelo:» no nombra %s con la config sha256 %s" % (ancla["modelo"], h_cfg)
    pasos = [x for x in bytes(datos).decode("utf-8").split("\n") if x.startswith("Paso:")]
    if len(pasos) != 1 or ("mensajes sha256 %s" % h_men) not in pasos[0]:
        return "la línea «Paso:» no lleva la huella entera de los mensajes que se mandan (%s)" % h_men
    return None


def comprueba_prep(cond_a, prep, ens):
    import json
    prep = Path(prep)
    try:
        man = json.loads((prep / "manifiesto.json").read_text())
    except (OSError, ValueError) as e:
        para("la preparación no tiene manifiesto legible: %s" % e)
    if man.get("cond") != COND_LLM[cond_a] or man.get("adaptacion") != cond_a:
        para("la preparación no es de %s (cond %r, adaptación %r)" % (cond_a, man.get("cond"), man.get("adaptacion")))
    h = MC.sha(prep / "mensajes.json")
    if h != (man.get("ficheros") or {}).get("mensajes.json"):
        para("mensajes.json no casa con el manifiesto de la preparación")
    if man.get("vistas_sinteticas"):
        para("la preparación se hizo con vistas sintéticas")
    if ens is None:
        p0, h0 = PREPS[cond_a]
        if prep.resolve() != p0.resolve() or h != h0:
            para("en real, %s va con su preparación fijada (%s, mensajes %s…)" % (cond_a, p0, h0[:12]))
    return h


def comprueba_salida(cond_a, salida, base):
    import json
    s = Path(salida)
    sitio = base / cond_a / "corridas" / ("%s_E0" % cond_a)
    if s.resolve() != sitio.resolve():
        para("la salida de %s va a %s (no a %s)" % (cond_a, sitio, s))
    if s.exists():
        para("%s ya existe: una corrida no se reanuda ni se sobrescribe" % s)
    if s.parent.exists():
        for p in s.parent.iterdir():
            c = p / "corrida.json"
            try:
                en_curso = p.is_dir() and c.exists() and json.loads(c.read_text()).get("en_curso")
            except (OSError, ValueError):
                para("no se lee %s: no se sabe si hay otra corrida en curso" % c)
            if en_curso:
                para("hay otra corrida en curso (%s)" % p)


def _prepara(args):
    orden, cond_a, salida, cfg, h, aut = args
    if orden != "llama":
        para("la única orden es «llama»")
    if cond_a not in PREPS:
        para("COND tiene que ser C2A o C3A")
    ens = MC.ensayo_dir()
    ancla = ancla_kimi()
    alias = CM.comprueba_anclas(ancla, K, ens)
    if alias != ALIAS:
        para("el ancla no es la de kimi-k2.5")
    candado = CM.cerrojo(ens if ens else MC.MANTLE)
    carpeta_cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
    con_bedrock = carpeta_cb / "con_bedrock.sh"
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno")
    cfg_uso, h_uso, modo, variante = CM.comprueba_config(ancla, K, cfg, h, ens)
    if variante != VARIANTE:
        para("la adaptación va con la variante «%s», la de la construcción (es «%s»)" % (VARIANTE, variante))
    prep = PREPS[cond_a][0]                           # también en el ensayo: se prueban los mensajes de verdad
    h_men = comprueba_prep(cond_a, prep, ens)
    datos_aut, mot = CA.lee(aut)
    if datos_aut is None:
        para("autorización: %s" % mot)
    mot = juzga_autorizacion(datos_aut, ancla, cond_a, h, h_men, ens)
    if mot:
        para("autorización: %s" % mot)
    h_aut, se_aut, inst_aut = CM.no_usada(datos_aut, carpeta_cb)
    CM.comprueba_sonda_previa((ens / "real") if ens else (K / "real"), h_uso, modo, variante)
    base = raiz(ens) / "real"
    comprueba_salida(cond_a, salida, base)
    pasa_p, _, mot_p = CP.compara(carpeta_cb / "tope.json", CP.FUENTE, cfg)
    if not pasa_p:
        para("precio: %s (compara_precio.py; PARAR y decírselo a Adrián)" % "; ".join(mot_p))
    cabe, hecho, nuevo, tope, u = PT.cabe(carpeta_cb, N)
    if not cabe:
        para("no cabe en el tope: reservado %.2f $ + esta orden %.2f $ (%d × %.4f $) > %.2f $" % (hecho, nuevo, N, u, tope))
    cmd = [MC.PY, "-B", str(MC.CORRE_LLM), "llama", "--cond", COND_LLM[cond_a], "--prep", str(prep), "--salida", str(salida),
           "--modo", modo, "--config", str(cfg_uso), "--sha256-config", h_uso, "--autorizacion", str(aut)]
    motivo = ("Mantle · %s (%s) · %s (adaptación de %s, RONDA 2 · fase 12b, G1 simulado) · %s · %d llamada(s) · variante %s · autorización "
              "sha256 %s · sello %s · instante %s · %s%s" % (alias, ancla["modelo"], cond_a, COND_LLM[cond_a], PASO, N, variante,
                                                            h_aut, se_aut, inst_aut, MC.hora(), " · ENSAYO EN SECO" if ens else ""))
    logs = raiz(ens) / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / ("lanza_adaptacion_%s_%s.log" % (cond_a, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    cabecera = "inicio %s · %s · llama %s (corre_llm --cond %s) · paso %s · variante %s · %s · %s · reserva %d × %.4f $ (llevamos %.2f de %.2f $)" % (
        MC.hora(), alias, cond_a, COND_LLM[cond_a], PASO, variante,
        "ENSAYO (modo prueba, copia de con_bedrock)" if ens else "REAL (Bedrock, punto mantle)", con_bedrock, N, u, hecho, tope)
    todo = [str(con_bedrock), "--llamadas", str(N), "--motivo", motivo, "/usr/bin/nice", "-n", "15"] + cmd
    return candado, todo, log, cabecera


def main():
    args = sys.argv[1:]
    if len(args) != 6:
        print("uso: lanza_adaptacion.py llama C2A|C3A SALIDA CONFIG SHA AUTORIZACION", file=sys.stderr)
        sys.exit(2)
    try:
        _candado, todo, log, cabecera = _prepara(args)    # noqa: F841 (el cerrojo se suelta al salir)
    except SystemExit:
        raise
    except Exception as e:                               # nada reservado todavía
        para("error inesperado antes de reservar (%s: %s)" % (type(e).__name__, str(e)[:300]))
    env = {k: v for k, v in os.environ.items() if k not in ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3")}
    with open(log, "a", encoding="utf-8") as L:
        def di(t):
            print(t, flush=True)
            L.write(t + "\n")
            L.flush()
        di(cabecera)
        p = subprocess.Popen(todo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        for linea in p.stdout:
            if "bearer" in linea.lower():
                continue
            di(linea.rstrip("\n"))
        rc = p.wait()
        di("fin %s rc=%d" % (MC.hora(), rc))
    sys.exit(rc)


if __name__ == "__main__":
    main()
