"""Value sets of runtime enum fields only (actions, states, classes, policies). Masked if they look like free text."""
import json, collections, re

A = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis"
lib = json.load(open("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json", encoding="utf-8"))
NOMBRES = {m["nombre"] for m in lib["meta_parametros"]} | {r["nombre"] for r in lib["roles"]}


def m(v):
    if v is None or isinstance(v, (bool, int)):
        return v
    v = str(v)
    if v in NOMBRES and v != "crossing":
        return "<ITEM>"
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,30}", v):
        return "<TEXT len=%d>" % len(v)
    return v


ens = [json.loads(l) for l in open(A + "/salidas_ronda3/ensayos.jsonl", encoding="utf-8") if l.strip()]
cla = [json.loads(l) for l in open(A + "/clasificacion_r3.jsonl", encoding="utf-8") if l.strip()]
C = collections.Counter
print("politica", C(m(f["politica"]) for f in ens))
print("episodio.politica == politica", all(f["episodio"]["politica"] == f["politica"] for f in ens))
print("conjunto", C(m(f["conjunto"]) for f in ens))
print("episodio.resultado", C((m(f["politica"]), m(f["episodio"]["resultado"])) for f in ens))
print("episodio.fase", C(m(f["episodio"]["fase"]) for f in ens))
print("cruce_iniciado", C((m(f["politica"]), f["episodio"]["cruce_iniciado"]) for f in ens))
print("has cruce", C((m(f["politica"]), "cruce" in f["episodio"]) for f in ens))
print("cruce.estado", C(m(f["episodio"]["cruce"]["estado"]) for f in ens if "cruce" in f["episodio"]))
print("cruce.clase_g1", C(m(f["episodio"]["cruce"]["clase_g1"]) for f in ens if "cruce" in f["episodio"]))
print("cruce.resultado_pila", C(m(f["episodio"]["cruce"]["resultado_pila"]) for f in ens if "cruce" in f["episodio"]))
print("cruce.modo", C(m(f["episodio"]["cruce"]["modo"]) for f in ens if "cruce" in f["episodio"]))
print("atribuible", C(f["atribucion"]["atribuible"] for f in ens), C(m(f["atribucion"]["puntua"]) for f in ens))
print("intento", C(f["intento"] for f in ens), "limpio", C(f["limpio"] for f in ens), "seco", C(f["seco"] for f in ens), "gemelo", C(f["gemelo"] for f in ens))
print("decisiones.accion by politica", C((m(f["politica"]), m(d["accion"])) for f in ens for d in f["episodio"]["decisiones"]))
print("decision.accion (model obj) vs accion equal:", C((d["decision"] or {}).get("accion") == d["accion"] for f in ens for d in f["episodio"]["decisiones"] if d.get("decision")))
print("decision.rol", C(m((d["decision"] or {}).get("rol")) for f in ens for d in f["episodio"]["decisiones"] if d.get("decision")))
print("n decisions per trial", C((m(f["politica"]), len(f["episodio"]["decisiones"])) for f in ens))
print("k index sequence ok", all([d["k"] for d in f["episodio"]["decisiones"]] == list(range(len(f["episodio"]["decisiones"]))) or [d["k"] for d in f["episodio"]["decisiones"]] == list(range(1, len(f["episodio"]["decisiones"]) + 1)) for f in ens))
print("puerta.veredicto", C(m((d.get("puerta") or {}).get("veredicto")) for f in ens for d in f["episodio"]["decisiones"]))
print("llamada.estado", C(m((d.get("llamada") or {}).get("estado")) for f in ens for d in f["episodio"]["decisiones"]))
print("llamada.finish", C(m((d.get("llamada") or {}).get("finish")) for f in ens for d in f["episodio"]["decisiones"]))
print("error is str count", sum(isinstance(d.get("error"), str) for f in ens for d in f["episodio"]["decisiones"]))
print("dentro_rango", C(d["dentro_rango"] for f in ens for d in f["episodio"]["decisiones"]))
print("colocable", C(d.get("colocable") for f in ens for d in f["episodio"]["decisiones"]))
print("condicion ids", len({f["condicion"]["id"] for f in ens}), "pairs unique", len({(f["condicion"]["id"], f["politica"]) for f in ens}))
# classification
print("cla rows with clase", sum("clase" in r for r in cla))
print("cla clase by politica", C((m(r["politica"]), m(r["clase"])) for r in cla if "clase" in r))
print("cla resultado_pila", C(m(r.get("resultado_pila")) for r in cla if "clase" in r))
print("cla pairs unique", len({(r["condicion"], r["politica"]) for r in cla if "clase" in r}))
print("cla dmin None by politica/clase", C((m(r["politica"]), m(r["clase"])) for r in cla if "clase" in r and r.get("dmin_toda_m") is None))
hdr = [r for r in cla if "clase" not in r][0]
print("cla header ensayos_sha256 starts a84e73c6:", str(hdr.get("ensayos_sha256", "")).startswith("a84e73c6"))
print("cla header roce_m is 0.005:", hdr.get("roce_m") == 0.005)
print("cla header funcion/nombre are str:", type(hdr.get("funcion")).__name__, type(hdr.get("nombre")).__name__)
# theta units: est_theta vs base.lecturas.theta_deg in the same decision
dif = [abs(d["estado"]["est_theta"] - d["base"]["lecturas"]["theta_deg"]) for f in ens for d in f["episodio"]["decisiones"] if d.get("base")]
print("max |est_theta - base.theta_deg|", max(dif) if dif else None, "n", len(dif))
dd = [abs(d["estado"]["est_d"] - d["base"]["lecturas"]["d"]) for f in ens for d in f["episodio"]["decisiones"] if d.get("base")]
dl = [abs(d["estado"]["est_l"] - d["base"]["lecturas"]["l"]) for f in ens for d in f["episodio"]["decisiones"] if d.get("base")]
print("max |est_d - base.d|", max(dd), "max |est_l - base.l|", max(dl))
