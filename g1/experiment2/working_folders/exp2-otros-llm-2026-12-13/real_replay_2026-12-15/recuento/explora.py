# Structure only: counts, key names and types. Prints no recorded value.
import glob, json, os, collections

PAT = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/datos_summit_real_2026*/sombra_2026*/T*/salidas/registro.jsonl"
PROHIBIDO = ["reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos",
             "f22_confirmacion", "bloqueB", "SIN_ABRIR", "etiquetas", "historia",
             "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "G18_B_",
             "REGISTRO_SESION", "d4/", "D4_", "privado"]

def tipo_de(v):
    if isinstance(v, dict):
        return "dict"
    if isinstance(v, list):
        return "list[%d]" % len(v)
    return type(v).__name__

for p in sorted(glob.glob(PAT)):
    tid = p.split("/")[-3]
    if any(s in p for s in PROHIBIDO):
        print(tid, "SKIPPED forbidden substring in path")
        continue
    tipos = collections.Counter()
    fr = []
    marcas = []
    malas = 0
    with open(p) as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                o = json.loads(ln)
            except Exception:
                malas += 1
                continue
            t = o.get("tipo")
            tipos[t] += 1
            if t == "frontera":
                fr.append(o.get("contenido"))
            if t == "sombra_corte_alineado":
                marcas.append(o.get("contenido"))
    print("==", tid, "lines_by_tipo:", len(tipos), "types", "n_frontera", len(fr), "n_marca", len(marcas), "bad", malas)
    for c in fr:
        es = (c or {}).get("E_source")
        if not isinstance(es, dict):
            print("   frontera E_source:", tipo_de(es))
            continue
        for k in ("pose_amcl", "covarianza_amcl", "puerta", "scan"):
            v = es.get(k)
            sub = ""
            if isinstance(v, dict):
                want = {"pose_amcl": ("x", "y", "yaw"), "puerta": ("cx", "cy", "eje_deg"),
                        "scan": ("ranges", "range_min", "range_max")}.get(k, ())
                sub = {w: tipo_de(v.get(w)) for w in want}
            print("   ", k, tipo_de(v), sub)
    for c in marcas:
        m = (c or {}).get("marca")
        if isinstance(m, dict):
            print("   marca.yaw_amcl_deg:", tipo_de(m.get("yaw_amcl_deg")))
        else:
            print("   marca:", tipo_de(m))
