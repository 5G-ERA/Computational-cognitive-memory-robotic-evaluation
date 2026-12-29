#!/usr/bin/env python3
"""Escribe c2c3_mantle/<alias>/MANIFIESTO_<alias>.json: el sha256 de todo lo que usa la construcción de C2 y C3 con el
modelo de ese alias · 28-nov-2026. Sale de c2c3_terra/guiones/escribe_manifiesto_terra.py (7e89fe9d…). No llama a nada.

  escribe_manifiesto_mantle.py --alias A [--ensayo DIR_DEL_ENSAYO]
Lo llama prepara_modelo.py al preparar (sin ensayo) y se vuelve a correr tras el ensayo en seco (con --ensayo). Si ya hay
un manifiesto y hay algo hecho en <alias>/real, el de antes se conserva en <alias>/antes_<fecha>/.
"""
import argparse, json, shutil, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402
import compara_precio as CP  # noqa: E402

TERRA_G = MC.TERRA / "guiones"
DERIVA_DE = {"comprueba_autorizacion.py": "comprueba_autorizacion.py", "escribe_autorizacion.py": "escribe_autorizacion.py",
             "compara_precio.py": "compara_precio.py", "comprueba_sonda.py": "comprueba_sonda.py",
             "tokens_transporte.py": "tokens_transporte.py", "diag_D3.py": "diag_D3.py",
             "corre_mantle.py": "corre_terra.py", "sonda_mantle.py": "sonda_terra.py",
             "presupuesto_mantle.py": "presupuesto_terra.py", "servidor_falso_mantle.py": "servidor_falso_terra.py",
             "escribe_ordenes_mantle.py": "escribe_ordenes_terra.py", "escribe_manifiesto_mantle.py": "escribe_manifiesto_terra.py",
             "ensayo_seco_mantle.py": "ensayo_seco_terra.py", "prepara_modelo.py": "ajusta_config_terra.py"}
NUEVOS = ("mantle_comun.py", "que_quitar.py", "aparta_sonda.py")


def tabla(rutas):
    return {str(p): MC.sha(p) for p in rutas if Path(p).is_file()}


def hay_real(D):
    """¿Hay algo hecho de verdad con esta preparación? (una sonda, una corrida, un registro de lanzamiento)"""
    D = Path(D)
    return any((D / x).is_dir() and any((D / x).iterdir()) for x in ("real", "logs"))


def manifiesto(alias, D=None, ensayo=None):
    D = Path(D or MC.dir_alias(alias))
    v = MC.lee_variantes(D)
    libro = MC.CB_REAL / "gasto.jsonl"
    filas = [json.loads(x) for x in libro.read_text(encoding="utf-8").splitlines() if x.strip()] if libro.exists() else []
    del_alias = [x for x in filas if ("Mantle · %s (" % alias) in str(x.get("motivo", ""))]
    m = {
        "alias": alias, "modelo": v["modelo"], "nombre": v["nombre"], "cond": "C2 y C3", "hecho": MC.hora(),
        "que": "C2 y C3 del Experimento 2 con %s en Amazon Bedrock por el punto bedrock-mantle (%s, %s). Sale del intento "
               "con GPT-5.6 Terra (c2c3_terra/, que queda como registro): Terra no está disponible para esta cuenta (HTTP "
               "400 por bedrock-runtime a las 17:06 y HTTP 401 por mantle a las 19:08 del 28-nov). La preparación no "
               "llama a nada; las llamadas hechas con el lanzador de este alias están en «llamadas_hechas»."
               % (v["nombre"], v["modelo"], MC.REGION),
        "url": v["url"], "limite_tokens": v["limite_tokens"],
        "modelo_devuelto_declarado": v.get("modelo_devuelto_declarado"),
        "variantes": {n: {"fichero": str(D / "config" / x["fichero"]), "sha256": x["sha256"],
                          "decodificacion": x["decodificacion"], "nivel": MC.nivel(n),
                          "ordenes": tabla([MC.ordenes_de(D, alias, n, c) for c in MC.CONDS])}
                      for n, x in v["variantes"].items()},
        "config": {"VARIANTES.json": tabla([D / "config" / "VARIANTES.json"]),
                   "base_config_bedrock": tabla([D / "config" / ("config_mantle_%s_base.json" % alias)]),
                   "plantilla": tabla([MC.PLANTILLA_BEDROCK])},
        "lanzador": tabla([D / ("lanza_%s.py" % alias)]),
        "plantilla_autorizacion": tabla([D / "AUTORIZACION_PLANTILLA.txt"]),
        "preparaciones": {c: {"prep": str(MC.PREPS[c][0]),
                              "ficheros": tabla([MC.PREPS[c][0] / x for x in ("mensajes.json", "manifiesto.json")])}
                          for c in MC.CONDS},
        "sonda_mensajes": tabla([MC.MENSAJES_SONDA[0]]),
        "guiones": tabla(sorted(AQUI.glob("*.py"))),
        "guiones_derivan_de_c2c3_terra": {g: {"de": str(TERRA_G / t), "sha256_del_de_terra": MC.sha(TERRA_G / t)}
                                          for g, t in sorted(DERIVA_DE.items()) if (TERRA_G / t).is_file()},
        "guiones_nuevos": list(NUEVOS),
        "codigo_sin_tocar": tabla([MC.LLM_COMUN, MC.CORRE_LLM, MC.ESC, MC.ARNES]
                                  + sorted((MC.F / "llm" / "prompts").glob("*.txt"))
                                  + sorted((MC.F / "llm" / "esquemas").glob("*.json"))),
        "bedrock": {"ficheros": tabla([MC.CB_REAL / "con_bedrock.sh", MC.CB_REAL / "tope.json"]),
                    "nota": "son del agente principal; esta preparación no los toca. tope.json reserva con el precio "
                            "pesimista de GPT-5.6 Terra (Exp. 1 + 25 %): para este modelo es, según el encargo, muy "
                            "holgado [R], pero no hay fuente anclada de su precio [H]. Bajar el precio pesimista o subir "
                            "el tope necesita el sí de Adrián en el momento"},
        "fuente_precio": tabla([CP.FUENTE]),
        "gasto_jsonl_real": ("no existe" if not libro.exists() else
                             {"sha256": MC.sha(libro), "filas": len(filas),
                              "llamadas": sum(x.get("llamadas", 0) for x in filas),
                              "reservado_usd": round(sum(x.get("reserva_usd", 0.0) for x in filas), 4),
                              "nota": "esta preparación no lo toca; lo escribe con_bedrock.sh"}),
        "autorizaciones_gastadas_antes_del_sello": [
            {"instante": g["instante"], "sello": MC.sello_de_instante(g["instante"]), "fila_del_libro": g["fila"],
             "llamadas": g["llamadas"], "que": g["que"], "fichero": str(g["fichero"]), "sha256_declarado": g["sha256"],
             "sha256_medido": MC.sha(g["fichero"]) if Path(g["fichero"]).is_file() else None}
            for g in MC.GASTADAS_LIBRO_REAL],
        "sondas_de_disponibilidad_1933": tabla([MC.SONDAS_DISPONIBILIDAD,
                                                MC.SONDAS_DISPONIBILIDAD.with_name("AUTORIZACION_sondas_modelos.txt"),
                                                MC.SONDAS_DISPONIBILIDAD.with_name("sonda_modelos.py")]),
        "politicas_gptoss_registro": tabla([
            MC.V2 / "c2c3_local" / "real" / "C2" / "corridas" / "C2_E0" / "politica_consenso_C2.json",
            MC.V2 / "c2c3_local" / "recorte_C3" / "real" / "C3" / "corridas" / "C3_E0" / "politica_consenso_C3.json"]),
        "D3": {"ruta": str(MC.V2 / "vistas" / "vista_D3.jsonl"),
               "sha256_del_manifiesto_de_prep_C2_v2": json.loads((MC.PREPS["C2"][0] / "manifiesto.json")
                                                                 .read_text())["vista_D3"]["sha256"],
               "nota": "no abierta en esta preparación; diag_D3.py la leerá cuando existan las políticas"},
        "documentos": tabla([MC.MANTLE / "LISTO_MANTLE.md", MC.MANTLE / "DESVIACION_MANTLE.md"]),
        "llamadas_hechas": {"filas_del_libro_con_el_lanzador_de_este_alias": len(del_alias),
                            "llamadas_reservadas_con_el_lanzador_de_este_alias": sum(x.get("llamadas", 0) for x in del_alias),
                            "nota": "contadas en gasto.jsonl por su motivo («Mantle · %s (…»). Aparte está la sonda de "
                                    "disponibilidad de este modelo del 28-nov a las 19:33 (la lanzó el agente principal, "
                                    "fuera del arnés; HTTP 200) [R]" % alias},
    }
    if ensayo:
        ens = Path(ensayo)
        res = json.loads((ens / "RESULTADO.json").read_text())
        m["ensayo_en_seco"] = {"carpeta": str(ens), "RESULTADO.json": MC.sha(ens / "RESULTADO.json"),
                               "pasan": res["pasan"], "total": res["total"], "hecho": res.get("hecho"),
                               "guiones_del_ensayo": res.get("guiones"),
                               "mismos_guiones_que_ahora": res.get("guiones") == tabla(sorted(AQUI.glob("*.py"))),
                               "mismo_lanzador_que_ahora": res.get("lanzador") == m["lanzador"]}
    else:
        m["ensayo_en_seco"] = "sin hacer con esta preparación"
    return m


def escribe(alias, D=None, ensayo=None, antes=None):
    D = Path(D or MC.dir_alias(alias))
    out = D / ("MANIFIESTO_%s.json" % alias)
    m = manifiesto(alias, D, ensayo)
    if out.exists():
        try:
            viejo = json.loads(out.read_text(encoding="utf-8"))
        except ValueError:
            viejo = None
        if viejo is not None and {k: x for k, x in viejo.items() if k != "hecho"} == {k: x for k, x in m.items() if k != "hecho"}:
            return out, MC.sha(out), "igual"
        if hay_real(D):
            antes = Path(antes) if antes else D / ("antes_" + MC.hora("+%Y%m%d_%H%M%S"))
            antes.mkdir(parents=True, exist_ok=True)
            shutil.move(str(out), str(antes / out.name))
    out.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out, MC.sha(out), "escrito"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", default=MC.ALIAS_POR_DEFECTO); ap.add_argument("--ensayo"); ap.add_argument("--dir-alias")
    a = ap.parse_args()
    out, h, que = escribe(a.alias, a.dir_alias, a.ensayo)
    print(out, h, que)


if __name__ == "__main__":
    main()
