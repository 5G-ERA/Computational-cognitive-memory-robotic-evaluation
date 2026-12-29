#!/usr/bin/env python3
"""¿El precio pesimista de tope.json cubre el de su fuente? Sin red · 28-nov-2026.
Sale de c2c3_terra/guiones/compara_precio.py (4d1e2ea6…); la comparación es la misma, cambia lo que se dice.

Va entre la sonda y E0 (orden 2c de C2 y de C3) y, otra vez, dentro del lanzador antes de reservar CUALQUIER llamada.
Compara los precios pesimistas de tope.json (los que reserva con_bedrock.sh) con los de la fuente que nombra tope.json:
la configuración de GPT-5.6 Terra del Experimento 1 (ago-2026), tramo «short_272k». PARA (sale 1) si:
  · el pesimista de entrada o el de salida es MENOR que el de la fuente;
  · la fuente no se lee, no es la anclada (sha256), no es de global.openai.gpt-5.6-terra o no es del tramo short_272k;
  · lo que se reserva por llamada (entrada + salida máximas) no cabe en ese tramo (más de 272 000 tokens);
  · la salida reservada por llamada es menor que el límite que pide la configuración del alias.

QUÉ DICE Y QUÉ NO, CON UN MODELO DE MANTLE QUE NO ES TERRA. tope.json sigue reservando con el precio de TERRA más un
25 % (2,5 / 15,0 $/M): 1,043 $ por llamada. Para Kimi K2.5, DeepSeek V3.2 o Qwen3 235B esa reserva es, según el encargo,
muy holgada [R]; en el Exp. 1 (ago-2026) el coste medido por llamada de DeepSeek V3.2 y de Kimi K2.5 fue como un
tercio del de Terra [R: ficha «Brazos Bedrock» del vault; otra carga, otro punto]. Pero NO hay una fuente anclada del
precio por token de ninguno de los tres por el punto mantle [H]: lo que esta orden comprueba es sólo que nadie ha
bajado la reserva por debajo de la fuente de Terra. Si el precio real de un modelo fuera MAYOR que el pesimista (no se
espera), el gasto pasaría de lo reservado sin que el libro lo viera; lo mide después la 4b con los tokens reales.
Bajar el precio pesimista de tope.json necesita el sí de Adrián en el momento (como subir el tope), además de su
fuente; lo hace el agente principal, que es quien edita tope.json, y cambiando antes a mano la fuente anclada aquí.

  compara_precio.py [--alias A [--variante V] | --config CFG] [--tope tope.json] [--fuente F.json] [--json]
Sale 0 si el pesimista cubre la fuente; 1 (PARAR y decírselo a Adrián) si no. No escribe nada, no llama a nada.
"""
import argparse, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402

FUENTE = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp1-reconstruccion-2026-11-08/repo/bedrock_terra/config/"
              "model_terra_bedrock.json")
FUENTE_SHA = "690ad4911396de15d5be79182945fcb16442646db936a9d52a56ef9144275988"   # medido el 28-nov
MODELO_FUENTE = "global.openai.gpt-5.6-terra"     # el modelo de la FUENTE (Exp. 1), no el de las llamadas de hoy
TRAMO, TRAMO_TOKENS = "short_272k", 272000
AVISO = ("la reserva usa el precio de GPT-5.6 Terra del Exp. 1 (ago-2026) más un 25 %. No hay fuente anclada del precio "
         "por token de este modelo por el punto bedrock-mantle: el encargo da la reserva por muy holgada, pero el "
         "precio de HOY no está comprobado. Bajar el precio pesimista de tope.json necesita el sí de Adrián en el "
         "momento, igual que subir el tope, y su fuente")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def compara(tope=None, fuente=FUENTE, config=None):
    """→ (pasa, info, motivos). `tope` por defecto: el de la copia del ensayo (MANTLE_ENSAYO) o el real. `config`:
    la configuración (variante) cuyo límite de salida tiene que caber en la reserva."""
    if tope is None:
        tope = MC.carpeta_bedrock(MC.ensayo_dir()) / "tope.json"
    if config is None:
        config = MC.dir_alias(MC.ALIAS_POR_DEFECTO) / "config" / MC.nombre_config(MC.ALIAS_POR_DEFECTO, "pleno")
    tope, fuente, config = Path(tope), Path(fuente), Path(config)
    motivos = []
    info = {"tope": {"ruta": str(tope)}, "fuente": {"ruta": str(fuente)}, "config": {"ruta": str(config)}, "aviso": AVISO}
    try:
        t = json.loads(tope.read_text(encoding="utf-8"))
        p = t["precios_pesimistas"]
        info["tope"].update(sha256=MC.sha(tope), usd_por_millon_entrada=p["usd_por_millon_entrada"],
                            usd_por_millon_salida=p["usd_por_millon_salida"],
                            tokens_entrada_max=p["tokens_entrada_max_por_llamada"],
                            tokens_salida_max=p["tokens_salida_max_por_llamada"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        return False, info, ["tope.json no se lee o no tiene precios_pesimistas completos: %s" % e]
    try:
        info["fuente"]["sha256"] = MC.sha(fuente)
        f = json.loads(fuente.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return False, info, ["la fuente del precio no se lee: %s" % e]
    if info["fuente"]["sha256"] != FUENTE_SHA:
        motivos.append("la fuente no es la anclada (sha256 %s…, se esperaba %s…): no se compara contra otra"
                       % (info["fuente"]["sha256"][:12], FUENTE_SHA[:12]))
    fe, fs, tramo = f.get("price_per_1m_input_usd"), f.get("price_per_1m_output_usd"), f.get("price_context_tier")
    info["fuente"].update(modelo=f.get("model"), usd_por_millon_entrada=fe, usd_por_millon_salida=fs, tramo=tramo)
    if f.get("model") != MODELO_FUENTE:
        motivos.append("la fuente es de %r, no de %s" % (f.get("model"), MODELO_FUENTE))
    if tramo != TRAMO:
        motivos.append("la fuente es del tramo %r, no de %s" % (tramo, TRAMO))
    if not (_num(fe) and _num(fs)):
        motivos.append("la fuente no trae precios de entrada y salida válidos: %r / %r" % (fe, fs))
    pe, ps = p["usd_por_millon_entrada"], p["usd_por_millon_salida"]
    te, ts = p["tokens_entrada_max_por_llamada"], p["tokens_salida_max_por_llamada"]
    if not all(_num(x) for x in (pe, ps, te, ts)):
        motivos.append("tope.json: precios o tokens máximos no válidos: %r" % [pe, ps, te, ts])
    elif _num(fe) and _num(fs):
        info["margen_pct"] = {"entrada": round(100 * (pe / fe - 1), 1), "salida": round(100 * (ps / fs - 1), 1)}
        info["reserva_por_llamada_usd"] = round((te * pe + ts * ps) / 1e6, 5)
        if pe < fe:
            motivos.append("el precio pesimista de ENTRADA (%.4g $/M) es menor que el de la fuente (%.4g $/M)" % (pe, fe))
        if ps < fs:
            motivos.append("el precio pesimista de SALIDA (%.4g $/M) es menor que el de la fuente (%.4g $/M)" % (ps, fs))
        if te + ts > TRAMO_TOKENS:
            motivos.append("se reservan %d + %d = %d tokens por llamada: no cabe en el tramo %s (≤ %d)"
                           % (te, ts, te + ts, TRAMO, TRAMO_TOKENS))
    try:
        c = json.loads(config.read_text(encoding="utf-8"))
        lim = c["limite_tokens"]
        info["config"].update(sha256=MC.sha(config), limite_tokens=lim, modelo=c.get("modelo"))
        if _num(ts) and ts < lim:
            motivos.append("tope.json reserva %d tokens de salida por llamada y la configuración pide hasta %d" % (ts, lim))
    except (OSError, ValueError, KeyError) as e:
        motivos.append("la configuración no se lee: %s" % e)
    return not motivos, info, motivos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", default=MC.ALIAS_POR_DEFECTO); ap.add_argument("--variante", default="pleno")
    ap.add_argument("--config"); ap.add_argument("--tope"); ap.add_argument("--fuente", default=str(FUENTE))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        config = a.config or (MC.dir_alias(a.alias) / "config" / MC.nombre_config(a.alias, a.variante))
        pasa, info, motivos = compara(a.tope, a.fuente, config)
    except ValueError as e:
        pasa, info, motivos = False, {"tope": {}, "fuente": {"ruta": a.fuente}, "config": {}}, [str(e)]
    info.update(pasa=pasa, motivos=motivos)
    if a.json:
        print(json.dumps(info, indent=1, ensure_ascii=False))
    else:
        t, f, c = info["tope"], info["fuente"], info["config"]
        print("modelo de la configuración: %s · límite de salida %s" % (c.get("modelo"), c.get("limite_tokens")))
        print("precio pesimista de tope.json: %s / %s $/M (entrada / salida) · %s + %s tokens por llamada%s" % (
            t.get("usd_por_millon_entrada"), t.get("usd_por_millon_salida"), t.get("tokens_entrada_max"),
            t.get("tokens_salida_max"),
            " = %.4f $ por llamada" % info["reserva_por_llamada_usd"] if "reserva_por_llamada_usd" in info else ""))
        print("fuente (Exp. 1, GPT-5.6 Terra, %s, tramo %s, sha256 %s…): %s / %s $/M" % (
            Path(f["ruta"]).name, f.get("tramo"), str(f.get("sha256"))[:12], f.get("usd_por_millon_entrada"),
            f.get("usd_por_millon_salida")))
        if "margen_pct" in info:
            print("margen del pesimista sobre la fuente: %+.1f %% entrada, %+.1f %% salida"
                  % (info["margen_pct"]["entrada"], info["margen_pct"]["salida"]))
        print("ojo: " + AVISO)
        print(("PASA: el pesimista cubre la fuente (la de Terra)" if pasa
               else "NO PASA · PARAR y decírselo a Adrián: " + "; ".join(motivos)))
    sys.exit(0 if pasa else 1)


if __name__ == "__main__":
    main()
