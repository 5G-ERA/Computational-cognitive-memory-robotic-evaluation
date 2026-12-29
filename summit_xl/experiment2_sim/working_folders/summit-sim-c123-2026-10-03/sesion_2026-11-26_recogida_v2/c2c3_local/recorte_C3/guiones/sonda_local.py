#!/usr/bin/env python3
"""Sonda mínima de C2/C3 con gpt-oss-120b LOCAL (A6000 de la universidad): 1 llamada SIN datos del experimento, con la
MISMA configuración anclada que E0 · 26-nov-2026 (cambios de Adrián de las 21:55).

Qué comprueba, en este orden (sale 0 sólo si todo pasa):
  0. (prueba y real) canal: GET de las propiedades del servidor (/props, sin generar nada) = las congeladas de PH-20
     (alias, build b10318-768d2a481, ruta del modelo, n_ctx 131072, 1 slot). Si difiere, NO se llama;
  1. transporte: estado OK del arnés, modelo devuelto = configurado, finish_reason «stop»;
  2. el razonamiento se separa de la respuesta ANTES de leerla (corre_llm.separa_razonamiento, la MISMA función de E0):
     el lector sólo ve la respuesta; el razonamiento queda íntegro en razonamiento/;
  3. la respuesta separada pasa el parser congelado (llm_comun.parsea) y es {"ok": true}.

  sonda_local.py --config CFG --mensajes M.json --salida DIR --modo seco   --cuerpo SOBRE.json
  sonda_local.py --config CFG --mensajes M.json --salida DIR --modo prueba
  sonda_local.py --config CFG --mensajes M.json --salida DIR --modo real --sha256-config H --autorizacion F
La clave la lee el arnés de la variable que nombra la configuración; aquí no se lee ni se imprime.
"""
import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# Copia del 27-nov (escalera nueva de C3 con la regla A) de c2c3_local/guiones/sonda_local.py: un nivel más hondo
# (c2c3_local/recorte_C3/guiones), así que la raíz es parents[3]. Nada más cambia.
RAIZ = AQUI.parents[3]                                   # summit-sim-c123-2026-10-03
LLM = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "llm"
ARNES = RAIZ / "arnes" / "arnes_api.py"
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402


def ahora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--mensajes", required=True)
    ap.add_argument("--salida", required=True); ap.add_argument("--modo", choices=("seco", "prueba", "real"), required=True)
    ap.add_argument("--sha256-config"); ap.add_argument("--autorizacion"); ap.add_argument("--cuerpo")
    a = ap.parse_args()
    out = Path(a.salida)
    if out.exists():
        sys.exit("%s ya existe: una sonda no se repite en la misma carpeta" % out)
    mensajes = json.loads(Path(a.mensajes).read_text(encoding="utf-8"))
    if len(json.dumps(mensajes)) > 1000:
        sys.exit("la sonda no lleva datos: los mensajes son demasiado largos para ser la sonda")
    info = {"inicio": ahora(), "modo": a.modo, "config": {"ruta": str(Path(a.config).resolve()), "sha256": sha(a.config)},
            "mensajes": {"ruta": str(Path(a.mensajes).resolve()), "sha256": sha(a.mensajes)},
            "separacion_razonamiento": C.VERSION_SEPARACION}
    if a.modo == "real":
        if not (a.autorizacion and Path(a.autorizacion).is_file()):
            sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el paso)")
        if a.sha256_config != sha(a.config):
            sys.exit("modo real: --sha256-config no casa con la configuración")
        info["autorizacion"] = {"ruta": str(Path(a.autorizacion).resolve()), "sha256": sha(a.autorizacion)}
    if a.modo == "seco" and not (a.cuerpo and Path(a.cuerpo).is_file()):
        sys.exit("modo seco: falta --cuerpo (sobre chat_completions sintético)")
    out.mkdir(parents=True)
    canal = None
    if a.modo == "seco":
        cuerpo = Path(a.cuerpo).read_bytes()
        m = json.loads(cuerpo)["choices"][0]
        r = {"estado": "OK", "id_llamada": "seco-sonda", "intentos": 1, "estado_http": None, "cuerpo": cuerpo,
             "texto": m["message"].get("content"),
             "derivado": {"modelo_devuelto": json.loads(cuerpo).get("model"), "modelo_coincide":
                          json.loads(cuerpo).get("model") == json.loads(Path(a.config).read_text()).get("modelo"),
                          "finish_reason": m.get("finish_reason"), "uso": None}}
    else:
        spec = importlib.util.spec_from_file_location("arnes_api_sonda_local", str(ARNES))
        A = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(A)
        arnes = A.Arnes(str(a.config), str(out / "transporte_sonda.jsonl"), modo=a.modo,
                        sha256_config_esperado=a.sha256_config or sha(a.config))
        canal = arnes.verifica_canal()
        if canal.get("observable") and canal.get("diferencias"):
            res = dict(info, fin=ahora(), canal=canal, pasa=False, motivo="el servidor no es el congelado: no se llama")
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
    res = dict(info, fin=ahora(), canal=canal, estado=r.get("estado"), estado_http=r.get("estado_http"),
               intentos=r.get("intentos"), id_llamada=r.get("id_llamada"), modelo_devuelto=d.get("modelo_devuelto"),
               modelo_coincide=d.get("modelo_coincide"), finish_reason=d.get("finish_reason"), uso=d.get("uso"),
               motivo_sin_texto=d.get("motivo_sin_texto"), separacion=separacion, parseo=parseo)
    canal_ok = a.modo == "seco" or (canal is not None and (canal.get("diferencias") == [] or
                                                          (a.modo == "prueba" and canal.get("observable") is False)))
    comprobaciones = {"canal_congelado": canal_ok,
                      "transporte_ok": res["estado"] == "OK", "modelo_coincide": res["modelo_coincide"] is True,
                      "finish_reason_stop": res["finish_reason"] == "stop",
                      "razonamiento_separado": separacion["estado"] == "OK",
                      "parser_congelado_ok": parseo["codigo"] == "OK" and parseo["es_ok_true"]}
    res["comprobaciones"] = comprobaciones
    res["pasa"] = all(comprobaciones.values())
    (out / "sonda.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("estado", "modelo_devuelto", "finish_reason", "uso", "parseo",
                                          "comprobaciones", "pasa")}, ensure_ascii=False)
          + "\n" + json.dumps({"separacion": {k: separacion[k] for k in ("estado", "forma", "motivo")}}, ensure_ascii=False))
    sys.exit(0 if res["pasa"] else 1)


if __name__ == "__main__":
    main()
