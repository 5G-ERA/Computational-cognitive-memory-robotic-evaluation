#!/usr/bin/env python3
"""Sonda mínima de C2/C3 con GPT-5.6 Terra en Amazon Bedrock: 1 llamada SIN datos del experimento, con la MISMA
configuración anclada que E0 · 28-nov-2026.

Copia de c2c3_local/recorte_C3/guiones/sonda_local.py (la de gpt-oss local, 26/27-nov) con UN cambio: el canal. Bedrock es
un proveedor y no expone propiedades (url_propiedades = NO_OBSERVABLE): verifica_canal no puede compararlas y lo declara
(«observable»: false, con la lista de lo no observable). La sonda local sólo daba eso por bueno en modo prueba; aquí se da
por bueno también en real, porque la configuración lo declara así (comprobaciones.canal_congelado =
«no_observable_declarado»). Nada más cambia:
  1. transporte: estado OK del arnés (HTTP 200: el punto acepta el cuerpo de E0 entero: max_completion_tokens 65536,
     temperature 1.0, top_p 1.0, reasoning_effort high, sin semilla), modelo devuelto ACEPTADO (abajo), finish_reason «stop»;
  2. el razonamiento se separa de la respuesta ANTES de leerla (corre_llm.separa_razonamiento, la MISMA función de E0);
  3. la respuesta separada pasa el parser congelado (llm_comun.parsea) y es {"ok": true}.
Apunta además, sin que cuente para pasar, el «usage» que devuelve el proveedor (tokens de entrada, salida y razonamiento).

EL MODELO DEVUELTO (28-nov 17:3x, punto bedrock-mantle; MANTLE_TERRA.md; copia de antes: sonda_terra.py.antes_20261128u).
Por bedrock-runtime el Exp. 1 vio que «model» volvía igual que el id pedido, y la sonda exigía eso (modelo_coincide del
arnés, igualdad exacta). Por bedrock-mantle NO se sabe qué vuelve en «model» para «openai.gpt-5.6-terra» [H hasta la
sonda]: sólo se ha visto GET /v1/models. Así que la comprobación pasa a ser «modelo_aceptado» (`modelo_aceptado()`):
  · «exacto»: lo devuelto es el id configurado, letra a letra; o
  · «mismo_modelo_otra_forma»: lo devuelto nombra el MISMO modelo de otra manera: el id sin sus prefijos de proveedor o de
    perfil (gpt-5.6-terra), con otros prefijos (global.openai.…, un ARN…) o con un sufijo de versión (…-2026-10-01,
    …-v1:0, …:0, …@fecha).
  Cualquier otra cosa NO pasa: otro modelo (…-luna, …-terra-mini), ningún «model» en la respuesta, o un texto vacío.
sonda.json apunta siempre lo devuelto (modelo_devuelto), si es exacto (modelo_coincide, el del arnés) y la regla que lo
aceptó (modelo_regla). corre_llm y la escalera no miran el modelo devuelto: lo apuntan (llamada_k.json, controles_22.json).

  sonda_terra.py --config CFG --mensajes M.json --salida DIR --modo prueba
  sonda_terra.py --config CFG --mensajes M.json --salida DIR --modo real --sha256-config H --autorizacion F
La clave la lee el arnés de la variable que nombra la configuración (la pone con_bedrock.sh); aquí no se lee ni se imprime.
"""
import argparse, hashlib, importlib.util, json, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]                                   # summit-sim-c123-2026-10-03 (c2c3_terra/guiones → …)
LLM = RAIZ / "sesion_2026-11-25_fases_4_a_13" / "llm"
ARNES = RAIZ / "arnes" / "arnes_api.py"
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402


def ahora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


PREFIJOS = ("global.", "us.", "eu.", "apac.", "openai.")      # de perfil de inferencia o de proveedor, en un id de Bedrock


def modelo_aceptado(configurado, devuelto):
    """→ (acepta, regla). Ver la cabecera: «exacto», «mismo_modelo_otra_forma» o el motivo del rechazo."""
    if not isinstance(devuelto, str) or not devuelto.strip() or devuelto == "NO_DEVUELTO":
        return False, "no_devuelto"
    if devuelto == configurado:
        return True, "exacto"
    nucleo = configurado.strip().lower()
    quitado = True
    while quitado:
        quitado = False
        for p in PREFIJOS:
            if nucleo.startswith(p):
                nucleo, quitado = nucleo[len(p):], True
    if not nucleo:
        return False, "id_configurado_sin_nucleo"
    rx = (r"(?:[a-z0-9_-]*[./:])*" + re.escape(nucleo)
          + r"(?:-v?\d[a-z0-9.:_-]*|:\d[a-z0-9.:_-]*|@[a-z0-9.:_-]+)?")
    if re.fullmatch(rx, devuelto.strip().lower()):
        return True, "mismo_modelo_otra_forma"
    return False, "otro_modelo"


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
    info = {"inicio": ahora(), "modo": a.modo, "config": {"ruta": str(Path(a.config).resolve()), "sha256": sha(a.config)},
            "mensajes": {"ruta": str(Path(a.mensajes).resolve()), "sha256": sha(a.mensajes)},
            "separacion_razonamiento": C.VERSION_SEPARACION}
    if a.modo == "real":
        if not (a.autorizacion and Path(a.autorizacion).is_file()):
            sys.exit("modo real: falta --autorizacion (fichero con el sí de Adrián, su hora y el paso)")
        if a.sha256_config != sha(a.config):
            sys.exit("modo real: --sha256-config no casa con la configuración")
        info["autorizacion"] = {"ruta": str(Path(a.autorizacion).resolve()), "sha256": sha(a.autorizacion)}
    out.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("arnes_api_sonda_terra", str(ARNES))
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
    uso = d.get("uso") or {}
    acepta, regla = modelo_aceptado(cfg.get("modelo"), d.get("modelo_devuelto")) if r.get("estado") == "OK" else \
        (False, "sin_respuesta")
    res = dict(info, fin=ahora(), canal=canal, estado=r.get("estado"), estado_http=r.get("estado_http"),
               intentos=r.get("intentos"), id_llamada=r.get("id_llamada"), modelo_configurado=cfg.get("modelo"),
               modelo_devuelto=d.get("modelo_devuelto"), modelo_coincide=d.get("modelo_coincide"),
               modelo_aceptado=acepta, modelo_regla=regla, finish_reason=d.get("finish_reason"), uso=uso,
               huella_sistema=d.get("huella_sistema"), motivo_sin_texto=d.get("motivo_sin_texto"),
               separacion=separacion, parseo=parseo,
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
    print(json.dumps({k: res[k] for k in ("estado", "estado_http", "modelo_configurado", "modelo_devuelto",
                                          "modelo_coincide", "modelo_regla", "finish_reason", "parseo",
                                          "comprobaciones", "pasa")}, ensure_ascii=False)
          + "\n" + json.dumps({"separacion": {k: separacion[k] for k in ("estado", "forma", "motivo")},
                               "uso": {"entrada": uso.get("prompt_tokens"), "salida": uso.get("completion_tokens"),
                                       "razonamiento": det.get("reasoning_tokens")}}, ensure_ascii=False))
    sys.exit(0 if res["pasa"] else 1)


if __name__ == "__main__":
    main()
