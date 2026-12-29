#!/usr/bin/env python3
"""¿El precio pesimista de tope.json cubre el de su fuente? Sin red · 28-nov-2026 (ARREGLOS_TERRA.md, punto 3).

Va entre la sonda y E0 (orden 2c de C2 y de C3) y, otra vez, dentro de corre_terra.py antes de reservar CUALQUIER llamada.
Compara los precios pesimistas de tope.json (los que reserva con_bedrock.sh) con los de la fuente que nombra tope.json:
la configuración de Terra del Experimento 1 (ago-2026), tramo «short_272k». PARA (sale 1) si:
  · el pesimista de entrada o el de salida es MENOR que el de la fuente;
  · la fuente no se lee, no es la anclada (sha256), no es de global.openai.gpt-5.6-terra o no es del tramo short_272k;
  · lo que se reserva por llamada (entrada + salida máximas) no cabe en ese tramo (más de 272 000 tokens);
  · la salida reservada por llamada es menor que el límite que pide la configuración anclada (65 536).
EL PRECIO DE HOY NO ESTÁ COMPROBADO: la fuente es lo que el Exp. 1 apuntó en agosto, no la página de precios de Bedrock
de hoy. Que esto pase sólo dice que la reserva no es más optimista que esa fuente; no que el precio de hoy sea ése.
Y EL DEL PUNTO BEDROCK-MANTLE, TAMPOCO (28-nov 17:3x, MANTLE_TERRA.md): la fuente es del perfil global por bedrock-runtime
(global.openai.gpt-5.6-terra), y las llamadas van ahora por bedrock-mantle con el id openai.gpt-5.6-terra. No hay fuente
del precio por ese punto: la comparación sigue siendo contra la misma fuente anclada, y lo dice cada vez.
Bajar el precio pesimista de tope.json necesita el sí de Adrián en el momento (como subir el tope), además de su fuente.
Copia de antes: compara_precio.py.antes_20261128u.

  compara_precio.py [--tope tope.json] [--fuente model_terra_bedrock.json] [--config CFG] [--json]
Sale 0 si el pesimista cubre la fuente; 1 (PARAR y decírselo a Adrián) si no. No escribe nada, no llama a nada.
"""
import argparse, hashlib, json, os, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CARPETA_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
FUENTE = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp1-reconstruccion-2026-11-08/repo/bedrock_terra/config/"
              "model_terra_bedrock.json")
FUENTE_SHA = "690ad4911396de15d5be79182945fcb16442646db936a9d52a56ef9144275988"   # medido el 28-nov a las 15:3x
CONFIG = AQUI.parent / "config" / "config_bedrock_terra.json"
MODELO = "global.openai.gpt-5.6-terra"       # el modelo de la FUENTE (Exp. 1, perfil global por bedrock-runtime), no el
                                             # id de la configuración de hoy (openai.gpt-5.6-terra, por bedrock-mantle)
TRAMO, TRAMO_TOKENS = "short_272k", 272000
AVISO = ("el precio de HOY no está comprobado: la fuente es la configuración del Exp. 1 (ago-2026, perfil global por "
         "bedrock-runtime), no la página de precios de Bedrock de hoy; y el precio por el punto bedrock-mantle (el de "
         "estas llamadas) tampoco está comprobado. Bajar el precio pesimista de tope.json necesita el sí de Adrián en el "
         "momento, igual que subir el tope")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def compara(tope=None, fuente=FUENTE, config=CONFIG):
    """→ (pasa, info, motivos). `tope` por defecto: el de la copia del ensayo (TERRA_ENSAYO) o el real."""
    if tope is None:
        ens = os.environ.get("TERRA_ENSAYO")
        tope = (Path(ens) / "con_bedrock_copia" / "tope.json") if ens else (CARPETA_REAL / "tope.json")
    tope, fuente, config = Path(tope), Path(fuente), Path(config)
    motivos = []
    info = {"tope": {"ruta": str(tope)}, "fuente": {"ruta": str(fuente)}, "config": {"ruta": str(config)}, "aviso": AVISO}
    try:
        t = json.loads(tope.read_text(encoding="utf-8"))
        p = t["precios_pesimistas"]
        info["tope"].update(sha256=sha(tope), usd_por_millon_entrada=p["usd_por_millon_entrada"],
                            usd_por_millon_salida=p["usd_por_millon_salida"],
                            tokens_entrada_max=p["tokens_entrada_max_por_llamada"],
                            tokens_salida_max=p["tokens_salida_max_por_llamada"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        return False, info, ["tope.json no se lee o no tiene precios_pesimistas completos: %s" % e]
    try:
        info["fuente"]["sha256"] = sha(fuente)
        f = json.loads(fuente.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return False, info, ["la fuente del precio no se lee: %s" % e]
    if info["fuente"]["sha256"] != FUENTE_SHA:
        motivos.append("la fuente no es la anclada (sha256 %s…, se esperaba %s…): no se compara contra otra"
                       % (info["fuente"]["sha256"][:12], FUENTE_SHA[:12]))
    fe, fs, tramo = f.get("price_per_1m_input_usd"), f.get("price_per_1m_output_usd"), f.get("price_context_tier")
    info["fuente"].update(modelo=f.get("model"), usd_por_millon_entrada=fe, usd_por_millon_salida=fs, tramo=tramo)
    if f.get("model") != MODELO:
        motivos.append("la fuente es de %r, no de %s" % (f.get("model"), MODELO))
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
        if pe < fe:
            motivos.append("el precio pesimista de ENTRADA (%.4g $/M) es menor que el de la fuente (%.4g $/M)" % (pe, fe))
        if ps < fs:
            motivos.append("el precio pesimista de SALIDA (%.4g $/M) es menor que el de la fuente (%.4g $/M)" % (ps, fs))
        if te + ts > TRAMO_TOKENS:
            motivos.append("se reservan %d + %d = %d tokens por llamada: no cabe en el tramo %s (≤ %d)"
                           % (te, ts, te + ts, TRAMO, TRAMO_TOKENS))
    try:
        lim = json.loads(config.read_text(encoding="utf-8"))["limite_tokens"]
        info["config"].update(sha256=sha(config), limite_tokens=lim)
        if _num(ts) and ts < lim:
            motivos.append("tope.json reserva %d tokens de salida por llamada y la configuración pide hasta %d" % (ts, lim))
    except (OSError, ValueError, KeyError) as e:
        motivos.append("la configuración no se lee: %s" % e)
    return not motivos, info, motivos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tope"); ap.add_argument("--fuente", default=str(FUENTE)); ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pasa, info, motivos = compara(a.tope, a.fuente, a.config)
    info.update(pasa=pasa, motivos=motivos)
    if a.json:
        print(json.dumps(info, indent=1, ensure_ascii=False))
    else:
        t, f = info["tope"], info["fuente"]
        print("precio pesimista de tope.json: %s / %s $/M (entrada / salida) · %s + %s tokens por llamada" % (
            t.get("usd_por_millon_entrada"), t.get("usd_por_millon_salida"), t.get("tokens_entrada_max"),
            t.get("tokens_salida_max")))
        print("fuente (Exp. 1, %s, tramo %s, sha256 %s…): %s / %s $/M" % (
            Path(f["ruta"]).name, f.get("tramo"), str(f.get("sha256"))[:12], f.get("usd_por_millon_entrada"),
            f.get("usd_por_millon_salida")))
        if "margen_pct" in info:
            print("margen del pesimista sobre la fuente: %+.1f %% entrada, %+.1f %% salida"
                  % (info["margen_pct"]["entrada"], info["margen_pct"]["salida"]))
        print("ojo: " + AVISO)
        print(("PASA: el pesimista cubre la fuente" if pasa else "NO PASA · PARAR y decírselo a Adrián: " + "; ".join(motivos)))
    sys.exit(0 if pasa else 1)


if __name__ == "__main__":
    main()
