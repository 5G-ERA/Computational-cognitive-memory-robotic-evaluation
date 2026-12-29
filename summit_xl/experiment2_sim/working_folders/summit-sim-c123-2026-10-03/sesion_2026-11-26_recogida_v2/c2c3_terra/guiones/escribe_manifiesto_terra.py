#!/usr/bin/env python3
"""Escribe c2c3_terra/MANIFIESTO_TERRA.json: el sha256 de todo lo que usa la construcción de C2 y C3 con Terra · 28-nov-2026.
No llama a nada. Se niega a pisar un manifiesto que ya existe.
  escribe_manifiesto_terra.py ENSAYO_DIR
28-nov por la tarde (ARREGLOS_TERRA.md): añade ARREGLOS_TERRA.md, la fuente del precio, las copias .antes_20261128t y la
configuración de antes; con_bedrock.sh y tope.json pasan a «bedrock», con quién los cambió. Copia de antes:
escribe_manifiesto_terra.py.antes_20261128t.
28-nov 17:3x, punto bedrock-mantle (MANTLE_TERRA.md): añade MANTLE_TERRA.md, las copias .antes_20261128u (la configuración
de la sonda de las 17:06 entre ellas), la sonda rechazada con su autorización y su registro, el libro real (que ya tiene
esa fila) y las llamadas hechas (una: esa sonda, HTTP 400). Copia de antes: escribe_manifiesto_terra.py.antes_20261128u."""
import hashlib, json, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TERRA = AQUI.parent
V2 = TERRA.parent
RAIZ = V2.parent
F = RAIZ / "sesion_2026-11-25_fases_4_a_13"
CB = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
FUENTE_PRECIO = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp1-reconstruccion-2026-11-08/repo/bedrock_terra/config/"
                     "model_terra_bedrock.json")
CFG = TERRA / "config" / "config_bedrock_terra.json"
LIBRO = CB / "gasto.jsonl"
FALLIDA = TERRA / "real" / "C2" / "sonda_fallida_1"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tabla(rutas):
    return {str(p): sha(p) for p in rutas}


def antes(sufijo):
    return tabla(sorted(list(TERRA.glob("*" + sufijo)) + list(AQUI.glob("*" + sufijo))
                        + list((TERRA / "config").glob("*" + sufijo))))


def main():
    out = TERRA / "MANIFIESTO_TERRA.json"
    if out.exists():
        sys.exit("%s ya existe: no se pisa" % out)
    ens = Path(sys.argv[1])
    res = json.loads((ens / "RESULTADO.json").read_text())
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()
    m = {
        "cond": "C2 y C3", "hecho": hora,
        "que": "C2 y C3 del Experimento 2 con GPT-5.6 Terra en Amazon Bedrock por el punto bedrock-mantle "
               "(openai.gpt-5.6-terra, us-east-1). Encargo de Adrián del 28-nov 14:31 («Terra, si prepara todo. Tope "
               "20 $»); Renxi I179. El cambio al punto mantle (28-nov 17:3x, MANTLE_TERRA.md) está preparado SIN llamar. "
               "Antes, a las 17:06, el agente principal lanzó UNA sonda al punto bedrock-runtime con el perfil global: "
               "HTTP 400 «Operation not allowed» (real/C2/sonda_fallida_1).",
        "config": {"ruta": str(CFG), "sha256": sha(CFG), "url": json.loads(CFG.read_text())["url"],
                   "modelo": json.loads(CFG.read_text())["modelo"],
                   "base_config_bedrock": tabla([TERRA / "config" / "config_bedrock_terra_base.json"]),
                   "plantilla": tabla([F / "llm" / "config" / "config_bedrock_PLANTILLA.json"]),
                   "reintentos": json.loads(CFG.read_text())["reintentos"],
                   "antes": tabla([TERRA / "config" / "config_bedrock_terra.json.antes_20261128t",
                                   TERRA / "config" / "config_bedrock_terra.json.antes_20261128u"]),
                   "nota_antes": ".antes_20261128u (dc2edb3d…) es la de la sonda rechazada de las 17:06 (bedrock-runtime, "
                                 "perfil global); .antes_20261128t (a609c0af…), la misma con 1 reintento. corre_terra.py "
                                 "no acepta ninguna de las dos"},
        "preparaciones": {
            "C2": {"prep": str(V2 / "c2_preparado" / "prep_C2_v2"),
                   "ficheros": tabla([V2 / "c2_preparado" / "prep_C2_v2" / x for x in ("mensajes.json", "manifiesto.json")])},
            "C3": {"prep": str(V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte"),
                   "ficheros": tabla([V2 / "c2c3_local" / "recorte_C3" / "prep_C3_recorte" / x
                                      for x in ("mensajes.json", "manifiesto.json")])}},
        "sonda_mensajes": tabla([V2 / "c2_preparado" / "sonda" / "mensajes_sonda.json"]),
        "ordenes": tabla([TERRA / "ordenes_C2_terra.txt", TERRA / "ordenes_C3_terra.txt", TERRA / "AUTORIZACION_PLANTILLA.txt"]),
        "documentos": tabla([TERRA / "LISTO_TERRA.md", TERRA / "DESVIACION_TERRA.md", TERRA / "ARREGLOS_TERRA.md",
                             TERRA / "MANTLE_TERRA.md"]),
        "guiones_nuevos": tabla(sorted(AQUI.glob("*.py"))),
        "presupuesto": tabla(sorted((TERRA / "presupuesto").glob("*.json"))),
        "codigo_sin_tocar": tabla([F / "llm" / "llm_comun.py", F / "llm" / "corre_llm.py", F / "escalera" / "escalera.py",
                                   RAIZ / "arnes" / "arnes_api.py"] + sorted((F / "llm" / "prompts").glob("*.txt"))
                                  + sorted((F / "llm" / "esquemas").glob("*.json"))),
        "bedrock": {"ficheros": tabla([CB / "con_bedrock.sh", CB / "tope.json"]),
                    "nota": "los cambió el agente principal el 28-nov (con_bedrock.sh 15:24: la clave dura N+1 h, como "
                            "mucho 12 h; tope.json 15:25: la fuente del precio). Esta preparación no los toca. Antes: "
                            "con_bedrock.sh 131d7878…, tope.json 39c74b46…. con_bedrock.sh genera la clave para "
                            "us-east-1 y vale también en el punto mantle [R: GET /v1/models, 200]. El texto «regla» de "
                            "tope.json sólo habla de SUBIR el tope: que bajar el precio pesimista también necesita el sí "
                            "de Adrián está escrito en las órdenes, en compara_precio.py y en corre_terra.py"},
        "fuente_precio": tabla([FUENTE_PRECIO]),
        "copias_antes_20261128t": antes(".antes_20261128t"),
        "copias_antes_20261128u": antes(".antes_20261128u"),
        "gasto_jsonl_real": ("no existe" if not LIBRO.exists() else
                             {"sha256": sha(LIBRO),
                              "filas": len([x for x in LIBRO.read_text(encoding="utf-8").splitlines() if x.strip()]),
                              "nota": "esta preparación no lo toca; lo escribe con_bedrock.sh"}),
        "sonda_rechazada_1706": ({"que": "la sonda de las 17:06 al punto bedrock-runtime con el perfil global: HTTP 400 "
                                         "«Operation not allowed». La lanzó el agente principal; aquí sólo se ha renombrado "
                                         "(real/C2/sonda → sonda_fallida_1, AUTORIZACION_sonda.txt → "
                                         "AUTORIZACION_sonda_fallida_1.txt), sin editar nada",
                                  "ficheros": tabla([FALLIDA / "sonda.json", FALLIDA / "transporte_sonda.jsonl",
                                                     TERRA / "real" / "C2" / "AUTORIZACION_sonda_fallida_1.txt"]
                                                    + sorted((TERRA / "logs").glob("corre_terra_sonda_C2_*.log")))}
                                 if FALLIDA.is_dir() else "no está"),
        "politicas_gptoss_registro": tabla([
            V2 / "c2c3_local" / "real" / "C2" / "corridas" / "C2_E0" / "politica_consenso_C2.json",
            V2 / "c2c3_local" / "recorte_C3" / "real" / "C3" / "corridas" / "C3_E0" / "politica_consenso_C3.json"]),
        "D3": {"ruta": str(V2 / "vistas" / "vista_D3.jsonl"),
               "sha256_del_manifiesto_de_prep_C2_v2": json.loads((V2 / "c2_preparado" / "prep_C2_v2" / "manifiesto.json")
                                                                 .read_text())["vista_D3"]["sha256"],
               "nota": "no abierta en esta preparación; diag_D3.py la leerá cuando existan las políticas de Terra"},
        "ensayo_en_seco": {"carpeta": str(ens), "RESULTADO.json": sha(ens / "RESULTADO.json"), "pasan": res["pasan"],
                           "total": res["total"]},
        "llamadas_hechas": {"por_bedrock_runtime": 1 if FALLIDA.is_dir() else 0, "por_bedrock_mantle": 0,
                            "nota": "la de bedrock-runtime es la sonda rechazada de las 17:06 (HTTP 400, sin respuesta del "
                                    "modelo). Por el punto mantle, con el arnés, ninguna: lo único hecho contra mantle es "
                                    "el GET /v1/models del agente principal (HTTP 200) [R]"},
    }
    out.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, sha(out))


if __name__ == "__main__":
    main()
