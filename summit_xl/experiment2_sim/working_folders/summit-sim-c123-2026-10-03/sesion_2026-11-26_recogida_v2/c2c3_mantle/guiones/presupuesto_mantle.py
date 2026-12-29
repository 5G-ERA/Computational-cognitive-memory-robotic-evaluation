#!/usr/bin/env python3
"""Presupuesto de C2 y C3 con un modelo de Bedrock por mantle, en seco: cuántas llamadas caben y en qué orden ·
28-nov-2026. Sale de c2c3_terra/guiones/presupuesto_terra.py (a7b6ae37…): la misma cuenta.

Lee tope.json y gasto.jsonl de la carpeta de con_bedrock.sh (la real por defecto; --carpeta para la copia del ensayo) con
la MISMA cuenta que con_bedrock.sh: reserva por llamada = tokens_entrada_max × $/M entrada + tokens_salida_max × $/M
salida; una orden con N llamadas se lanza sólo si lo ya reservado + N × reserva ≤ tope. No escribe nada, no llama a nada.

  presupuesto_mantle.py [--carpeta DIR_CON_BEDROCK] [--json]
  presupuesto_mantle.py --usd-entrada P --usd-salida Q [--tokens-entrada E --tokens-salida S]   (¿y si…? sin tocar tope.json)

El libro es UNO para todos los modelos: lo que reservaron las sondas de Terra y las de disponibilidad cuenta igual.
El precio pesimista de tope.json es el de GPT-5.6 Terra más un 25 %: para los modelos de mantle es, según el encargo,
muy holgado, pero bajarlo necesita el sí de Adrián en el momento y su fuente (igual que subir el tope).
El plan cuenta la sonda del nivel «pleno», los dos E0, UNA repetición de tanda por transporte (con «reintentos» 0 un
TIMEOUT o un error de conexión no se reintenta: la escalera pide REPETIR_TANDA_TRANSPORTE y la repetición son 5 llamadas
nuevas con su propio sí y su propia reserva) y los E1. Cada sonda de más (otra variante tras un HTTP 400) es 1 llamada.
"""
import argparse, json, math, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402

CARPETA_REAL = MC.CB_REAL
REPETICION = ("una repetición de tanda por transporte (5; órdenes 8T o 13T)", 5)
PLAN = (("sonda del nivel «pleno» (1 llamada, sin datos)", 1), ("C2 · E0 (5 llamadas)", 5), ("C3 · E0 (5 llamadas)", 5),
        REPETICION, ("E1 de la primera condición que lo pida (5)", 5), ("E1 de la segunda condición que lo pida (5)", 5))
PLAN_SIN_REPETICION = tuple(x for x in PLAN if x is not REPETICION)
TECHO_ENTRADA_C2 = 43324     # bytes UTF-8 + 4096 (c2c3_terra/presupuesto/tokens_C2_v2.json): cota segura de la entrada de C2


def lee(carpeta):
    carpeta = Path(carpeta)
    tope = json.loads((carpeta / "tope.json").read_text())
    libro = carpeta / "gasto.jsonl"
    filas = [json.loads(x) for x in libro.read_text().splitlines() if x.strip()] if libro.exists() else []
    hecho = sum(d.get("reserva_usd", d.get("reserva_eur", 0.0)) for d in filas)   # igual que con_bedrock.sh
    return tope, filas, hecho


def por_llamada(p, te=None, ts=None, pe=None, ps=None):
    te = p["tokens_entrada_max_por_llamada"] if te is None else te
    ts = p["tokens_salida_max_por_llamada"] if ts is None else ts
    pe = p["usd_por_millon_entrada"] if pe is None else pe
    ps = p["usd_por_millon_salida"] if ps is None else ps
    return (te * pe + ts * ps) / 1e6


def cabe(carpeta, n):
    """(cabe, reservado, nuevo, tope, por_llamada): la misma cuenta que hace con_bedrock.sh antes de lanzar."""
    tope, _, hecho = lee(carpeta)
    u = por_llamada(tope["precios_pesimistas"])
    return hecho + n * u <= tope["tope_usd"] + 1e-9, hecho, n * u, tope["tope_usd"], u


def recorre(lista, hecho, u, T):
    acumulado, pasos = hecho, []
    for nombre, n in lista:
        cabe_ = acumulado + n * u <= T + 1e-9
        if cabe_:
            acumulado += n * u
        pasos.append({"paso": nombre, "llamadas": n, "reserva_usd": round(n * u, 4), "cabe": cabe_,
                      "acumulado_usd": round(acumulado, 4)})
    return pasos


def plan(carpeta, te=None, ts=None, pe=None, ps=None):
    tope, filas, hecho = lee(carpeta)
    p = tope["precios_pesimistas"]
    u = por_llamada(p, te, ts, pe, ps)
    T = tope["tope_usd"]
    pasos = recorre(PLAN, hecho, u, T)
    sin_rep = recorre(PLAN_SIN_REPETICION, hecho, u, T)
    u_techo = por_llamada(p, TECHO_ENTRADA_C2, ts, pe, ps)
    minimo = sum(n for _, n in PLAN[:3])                       # sonda + los dos E0
    caben = int(math.floor((T - hecho) / u + 1e-9))
    return {"carpeta": str(carpeta), "tope_usd": T, "reservado_ya_usd": round(hecho, 4), "filas_libro": len(filas),
            "llamadas_ya_reservadas": sum(d.get("llamadas", 0) for d in filas),
            "precios": {"usd_por_millon_entrada": p["usd_por_millon_entrada"] if pe is None else pe,
                        "usd_por_millon_salida": p["usd_por_millon_salida"] if ps is None else ps,
                        "tokens_entrada_max": p["tokens_entrada_max_por_llamada"] if te is None else te,
                        "tokens_salida_max": p["tokens_salida_max_por_llamada"] if ts is None else ts,
                        "de_tope_json": all(x is None for x in (te, ts, pe, ps))},
            "reserva_por_llamada_usd": round(u, 5),
            "llamadas_que_caben_desde_cero": int(math.floor(T / u + 1e-9)),
            "llamadas_que_caben_ahora": caben,
            "sonda_y_dos_E0": {"llamadas": minimo, "caben": caben >= minimo,
                               "llamadas_de_margen_despues": caben - minimo,
                               "sondas_de_mas_que_caben": max(0, min(3, caben - minimo))},
            "plan": pasos,
            "e1_que_caben": sum(1 for s in pasos if s["paso"].startswith("E1") and s["cabe"]),
            "repeticion_cabe": [s["cabe"] for s in pasos if s["paso"] == REPETICION[0]][0],
            "plan_sin_repeticion": sin_rep,
            "e1_que_caben_sin_repeticion": sum(1 for s in sin_rep if s["paso"].startswith("E1") and s["cabe"]),
            "con_el_techo_estricto_de_entrada": {"tokens_entrada": TECHO_ENTRADA_C2, "reserva_por_llamada_usd":
                                                 round(u_techo, 5), "llamadas_que_caben_desde_cero":
                                                 int(math.floor(T / u_techo + 1e-9))},
            "transporte": "reintentos 0: una llamada = una petición HTTP, así que con_bedrock.sh reserva una petición "
                          "por cada una que se puede cobrar (con la entrada reservada, 24 000 tokens, como techo: la "
                          "midió el tokenizador de gpt-oss, y con otro modelo puede ser más; lo dice la 4b). Un TIMEOUT "
                          "o un error de conexión no se reintenta: la tanda pasa a REPETIR_TANDA_TRANSPORTE y la "
                          "repetición es otra orden (repite / tanda2) con su propio sí y su propia reserva de 5"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta")
    ap.add_argument("--json", action="store_true")
    for x in ("--usd-entrada", "--usd-salida"):
        ap.add_argument(x, type=float)
    for x in ("--tokens-entrada", "--tokens-salida"):
        ap.add_argument(x, type=int)
    a = ap.parse_args()
    try:
        carpeta = a.carpeta or MC.carpeta_bedrock(MC.ensayo_dir())     # sólo el ensayo: la copia y su libro
    except ValueError as e:
        sys.exit(str(e))
    r = plan(carpeta, a.tokens_entrada, a.tokens_salida, a.usd_entrada, a.usd_salida)
    if a.json:
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return
    pr = r["precios"]
    print("tope %.2f $ · ya reservado %.2f $ (%d filas, %d llamadas en gasto.jsonl) · %s" % (
        r["tope_usd"], r["reservado_ya_usd"], r["filas_libro"], r["llamadas_ya_reservadas"],
        "precios de tope.json (los de Terra + 25 %)" if pr["de_tope_json"]
        else "PRECIOS SUPUESTOS (¿y si…?), tope.json sin tocar"))
    print("reserva por llamada = %d × %.2f + %d × %.2f $/M = %.4f $ · caben %d llamadas desde cero, %d ahora" % (
        pr["tokens_entrada_max"], pr["usd_por_millon_entrada"], pr["tokens_salida_max"], pr["usd_por_millon_salida"],
        r["reserva_por_llamada_usd"], r["llamadas_que_caben_desde_cero"], r["llamadas_que_caben_ahora"]))
    s = r["sonda_y_dos_E0"]
    print("sonda + C2 E0 + C3 E0 = %d llamadas: %s; después quedan %d llamada(s) de margen (cada sonda de más, por "
          "otra variante, gasta 1)" % (s["llamadas"], "caben" if s["caben"] else "NO CABEN", s["llamadas_de_margen_despues"]))
    print("plan con UNA repetición por transporte contada (antes de los E1):")
    for s in r["plan"]:
        print("  %-62s %2d × → %6.2f $  %s  (acumulado %.2f $)" % (s["paso"], s["llamadas"], s["reserva_usd"],
                                                                 "cabe   " if s["cabe"] else "NO CABE", s["acumulado_usd"]))
    print("  → la repetición %s; caben %d E1 si hay una repetición; %d si no la hay (plan sin repetición: %s)" % (
        "cabe" if r["repeticion_cabe"] else "NO CABE", r["e1_que_caben"], r["e1_que_caben_sin_repeticion"],
        ", ".join("%s %s" % (s["paso"].split(" (")[0], "cabe" if s["cabe"] else "NO CABE")
                  for s in r["plan_sin_repeticion"] if s["paso"].startswith("E1"))))
    t = r["con_el_techo_estricto_de_entrada"]
    print("con el techo estricto de entrada (%d tokens): %.4f $ por llamada, %d llamadas desde cero" % (
        t["tokens_entrada"], t["reserva_por_llamada_usd"], t["llamadas_que_caben_desde_cero"]))
    print("subir el tope o bajar el precio pesimista de tope.json: las dos cosas necesitan el sí de Adrián en el momento")
    print("transporte: " + r["transporte"])


if __name__ == "__main__":
    main()
