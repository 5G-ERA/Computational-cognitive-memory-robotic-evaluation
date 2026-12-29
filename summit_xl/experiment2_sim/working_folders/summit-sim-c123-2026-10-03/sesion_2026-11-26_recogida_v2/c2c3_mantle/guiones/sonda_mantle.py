#!/usr/bin/env python3
"""Sonda mínima de C2/C3 con un modelo de Amazon Bedrock por el punto bedrock-mantle: 1 llamada SIN datos del
experimento, con la MISMA configuración anclada (la misma variante) que E0 · 28-nov-2026.
Sale de c2c3_terra/guiones/sonda_terra.py (6d1b476f…), que a su vez era la sonda local de gpt-oss con el canal cambiado.

Pasa (sale 0) si se cumplen las seis:
  1. canal: Bedrock es un proveedor y no expone propiedades (url_propiedades = NO_OBSERVABLE): se declara
     («no_observable_declarado»);
  2. transporte: estado OK del arnés (HTTP 200: el punto acepta el cuerpo de E0 ENTERO, con todo lo que envía esta
     variante: max_completion_tokens y, según la variante, temperature, top_p y reasoning_effort);
  3. modelo devuelto ADMITIDO, y la regla es ESTRICTA (arreglo del 28-nov tras la revisión de c2c3_terra, donde se
     aceptaba «el mismo modelo con otra forma»): lo devuelto tiene que ser, letra a letra, el id configurado, o uno de
     los valores que la configuración DECLARE en «_modelo_devuelto_declarado» (se declara después de ver una sonda, con
     su evidencia, y cambia el sha: prepara_modelo.py --modelo-devuelto). Nada más: ni prefijos, ni sufijos de versión,
     ni mayúsculas;
  4. finish_reason «stop»;
  5. el razonamiento se separa de la respuesta ANTES de leerla (corre_llm.separa_razonamiento, la MISMA función de E0);
  6. la respuesta separada pasa el parser congelado (llm_comun.parsea) y es {"ok": true}.
Apunta además, sin que cuente para pasar, el «usage» que devuelve el proveedor.

SI EL PUNTO RECHAZA LA PETICIÓN (HTTP 4xx/5xx): la sonda no lleva datos del experimento y el cuerpo de un error es del
proveedor, no del modelo, así que se apunta en sonda.json y se imprime el error del proveedor (código, tipo, parámetro y
los 300 primeros caracteres del mensaje) y qué campos de la petición nombra. Con eso, que_quitar.py dice qué variante
toca. Cada intento es otra orden que llama, con otro sí.

  sonda_mantle.py --config CFG --mensajes M.json --salida DIR --modo prueba
  sonda_mantle.py --config CFG --mensajes M.json --salida DIR --modo real --sha256-config H --autorizacion F
La clave la lee el arnés de la variable que nombra la configuración (la pone con_bedrock.sh); aquí no se lee ni se imprime.
"""
import argparse, importlib.util, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402

LLM = MC.F / "llm"
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402

admitidos, modelo_aceptado, error_proveedor = MC.admitidos, MC.modelo_aceptado, MC.error_proveedor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--mensajes", required=True)
    ap.add_argument("--salida", required=True); ap.add_argument("--modo", choices=("prueba", "real"), required=True)
    ap.add_argument("--sha256-config"); ap.add_argument("--autorizacion")
    a = ap.parse_args()
    out = Path(a.salida)
    if out.exists():
        sys.exit("%s ya existe: una sonda no se repite en la misma carpeta" % out)
    mensajes = json.loads(Path(a.mensajes).read_text(encoding="utf-8"))
    if len(json.dumps(mensajes)) > 1000:
        sys.exit("la sonda no lleva datos: los mensajes son demasiado largos para ser la sonda")
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    info = {"inicio": MC.hora(), "modo": a.modo, "config": {"ruta": str(Path(a.config).resolve()), "sha256": MC.sha(a.config)},
            "variante": (cfg.get("_variante") or {}).get("nombre"),
            "mensajes": {"ruta": str(Path(a.mensajes).resolve()), "sha256": MC.sha(a.mensajes)},
            "separacion_razonamiento": C.VERSION_SEPARACION}
    if a.modo == "real":
        if not (a.autorizacion and Path(a.autorizacion).is_file()):
            sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el paso)")
        if a.sha256_config != MC.sha(a.config):
            sys.exit("modo real: --sha256-config no casa con la configuración")
        info["autorizacion"] = {"ruta": str(Path(a.autorizacion).resolve()), "sha256": MC.sha(a.autorizacion)}
    out.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("arnes_api_sonda_mantle", str(MC.ARNES))
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    arnes = A.Arnes(str(a.config), str(out / "transporte_sonda.jsonl"), modo=a.modo,
                    sha256_config_esperado=a.sha256_config or MC.sha(a.config))
    canal = arnes.verifica_canal()
    if canal.get("observable") and canal.get("diferencias"):
        res = dict(info, fin=MC.hora(), canal=canal, pasa=False, motivo="el servidor no es el congelado: no se llama")
        (out / "sonda.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"pasa": False, "canal": canal}, ensure_ascii=False))
        sys.exit(1)
    r = arnes.llama(mensajes=mensajes)
    d = r.get("derivado") or {}
    sep = C.separa_razonamiento(r.get("texto"), r.get("cuerpo")) if r.get("estado") == "OK" else \
        {"respuesta": None, "razonamiento": [], "estado": "NO_APLICA", "forma": None, "motivo": None}
    separacion = C.guarda_separacion(out, 1, sep, r.get("texto"))     # out/llamada_1.txt + out/razonamiento/
    try:
        obj, via = L.parsea(sep["respuesta"])
        parseo = {"codigo": "OK", "via": via, "es_ok_true": obj == {"ok": True}}
    except L.Rechazo as e:
        parseo = {"codigo": e.codigo, "motivo": e.motivo, "es_ok_true": False}
    uso = d.get("uso") or {}
    acepta, regla = modelo_aceptado(cfg, d.get("modelo_devuelto")) if r.get("estado") == "OK" else \
        (False, "sin_respuesta")
    err = error_proveedor(r.get("cuerpo")) if r.get("estado") == "ERROR_HTTP" else None
    res = dict(info, fin=MC.hora(), canal=canal, estado=r.get("estado"), estado_http=r.get("estado_http"),
               intentos=r.get("intentos"), id_llamada=r.get("id_llamada"), modelo_configurado=cfg.get("modelo"),
               modelos_admitidos=admitidos(cfg), modelo_devuelto=d.get("modelo_devuelto"),
               modelo_coincide=d.get("modelo_coincide"), modelo_aceptado=acepta, modelo_regla=regla,
               finish_reason=d.get("finish_reason"), uso=uso, huella_sistema=d.get("huella_sistema"),
               motivo_sin_texto=d.get("motivo_sin_texto"), separacion=separacion, parseo=parseo,
               error_proveedor=err,
               cuerpo_enviado={"campo_limite": cfg.get("campo_limite_tokens"), "limite": cfg.get("limite_tokens"),
                               "decodificacion": cfg.get("decodificacion"), "semilla": None})
    if canal.get("observable") is False and cfg.get("url_propiedades") == "NO_OBSERVABLE":
        canal_ok = "no_observable_declarado"           # proveedor: no hay propiedades que comparar (lo declara)
    else:
        canal_ok = canal.get("diferencias") == []
    comprobaciones = {"canal_congelado": canal_ok,
                      "transporte_ok": res["estado"] == "OK", "modelo_aceptado": acepta is True,
                      "finish_reason_stop": res["finish_reason"] == "stop",
                      "razonamiento_separado": separacion["estado"] == "OK",
                      "parser_congelado_ok": parseo["codigo"] == "OK" and parseo["es_ok_true"]}
    res["comprobaciones"] = comprobaciones
    res["pasa"] = all(bool(v) for v in comprobaciones.values())
    (out / "sonda.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    det = uso.get("completion_tokens_details") or {}
    print(json.dumps({k: res[k] for k in ("estado", "estado_http", "variante", "modelo_configurado", "modelo_devuelto",
                                          "modelo_coincide", "modelo_regla", "finish_reason", "parseo",
                                          "comprobaciones", "pasa")}, ensure_ascii=False)
          + "\n" + json.dumps({"separacion": {k: separacion[k] for k in ("estado", "forma", "motivo")},
                               "uso": {"entrada": uso.get("prompt_tokens"), "salida": uso.get("completion_tokens"),
                                       "razonamiento": det.get("reasoning_tokens")},
                               "error_proveedor": err}, ensure_ascii=False))
    sys.exit(0 if res["pasa"] else 1)


if __name__ == "__main__":
    main()
