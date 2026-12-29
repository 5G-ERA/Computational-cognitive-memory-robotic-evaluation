#!/usr/bin/env python3
"""Sonda mínima de C2 en Bedrock: 1 llamada SIN datos del experimento, con la MISMA configuración anclada que E0 · 26-nov-2026.

Qué comprueba, en este orden (sale 0 sólo si todo pasa):
  1. transporte: estado OK del arnés (punto OpenAI-compatible de bedrock-runtime, clave bearer, id del modelo);
  2. que el servidor acepta lo que mandará E0: max_completion_tokens 16000, temperature 1.0, top_p 1.0, sin semilla;
  3. modelo devuelto = configurado, finish_reason «stop»;
  4. que la respuesta pasa el MISMO parser congelado de C2 (`llm_comun.parsea`: JSON entero o un único bloque cercado) y
     da {"ok": true}. Si gpt-oss devolviera su razonamiento dentro del texto (marcas <reasoning> o canales de harmony),
     el parser lo rechazaría aquí, con 1 llamada, y no en las 5 de E0. Eso se para y se le dice a Adrián: cambiar el
     parser es cambiar la release, no se hace solo.

  sonda_c2_v2.py --config CFG --mensajes MENSAJES_SONDA.json --salida DIR --modo prueba
  sonda_c2_v2.py --config CFG --mensajes MENSAJES_SONDA.json --salida DIR --modo real --sha256-config H --autorizacion F
La clave la lee el arnés de la variable que nombra la configuración; aquí no se lee ni se imprime.
"""
import argparse, hashlib, importlib.util, json, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]                                   # summit-sim-c123-2026-10-03
LLM = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "llm"
ARNES = RAIZ / "arnes" / "arnes_api.py"
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402

MARCAS_RAZONAMIENTO = re.compile(r"<\s*/?\s*reasoning|<\|channel\|>|<\|start\|>|<\|message\|>|\banalysis\b", re.I)


def ahora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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
    info = {"inicio": ahora(), "modo": a.modo, "config": {"ruta": str(Path(a.config).resolve()), "sha256": sha(a.config)},
            "mensajes": {"ruta": str(Path(a.mensajes).resolve()), "sha256": sha(a.mensajes)}}
    if a.modo == "real":
        if not (a.autorizacion and Path(a.autorizacion).is_file()):
            sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el paso)")
        if a.sha256_config != sha(a.config):
            sys.exit("modo real: --sha256-config no casa con la configuración")
        info["autorizacion"] = {"ruta": str(Path(a.autorizacion).resolve()), "sha256": sha(a.autorizacion)}
    out.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("arnes_api_sonda", str(ARNES))
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    arnes = A.Arnes(str(a.config), str(out / "transporte_sonda.jsonl"), modo=a.modo,
                    sha256_config_esperado=a.sha256_config or sha(a.config))
    r = arnes.llama(mensajes=mensajes)
    d = r.get("derivado") or {}
    texto = r.get("texto")
    if texto is not None:
        (out / "respuesta.txt").write_text(texto, encoding="utf-8")
    try:
        obj, via = L.parsea(texto)
        parseo = {"codigo": "OK", "via": via, "es_ok_true": obj == {"ok": True}}
    except L.Rechazo as e:
        parseo = {"codigo": e.codigo, "motivo": e.motivo, "es_ok_true": False}
    res = dict(info, fin=ahora(), estado=r.get("estado"), estado_http=r.get("estado_http"), intentos=r.get("intentos"),
               id_llamada=r.get("id_llamada"), modelo_devuelto=d.get("modelo_devuelto"),
               modelo_coincide=d.get("modelo_coincide"), finish_reason=d.get("finish_reason"), uso=d.get("uso"),
               motivo_sin_texto=d.get("motivo_sin_texto"), parseo=parseo,
               marcas_de_razonamiento_en_el_texto=bool(texto and MARCAS_RAZONAMIENTO.search(texto)),
               texto_largo=None if texto is None else len(texto))
    comprobaciones = {"transporte_ok": res["estado"] == "OK", "modelo_coincide": res["modelo_coincide"] is True,
                      "finish_reason_stop": res["finish_reason"] == "stop",
                      "parser_congelado_ok": parseo["codigo"] == "OK" and parseo["es_ok_true"],
                      "sin_marcas_de_razonamiento": not res["marcas_de_razonamiento_en_el_texto"]}
    res["comprobaciones"] = comprobaciones
    res["pasa"] = all(comprobaciones.values())
    (out / "sonda.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("estado", "estado_http", "modelo_devuelto", "finish_reason", "uso", "parseo",
                                          "comprobaciones", "pasa")}, ensure_ascii=False))
    sys.exit(0 if res["pasa"] else 1)


if __name__ == "__main__":
    main()
