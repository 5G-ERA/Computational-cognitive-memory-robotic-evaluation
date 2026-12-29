#!/usr/bin/env python3
"""De la configuración que escribe `corre_llm.py config-bedrock` a la de C2 y C3 con GPT-5.6 Terra en Bedrock · 28-nov-2026.

Encargo (Adrián, 28-nov 14:31: «Terra, si prepara todo. Tope 20 $»; Renxi I179: el mismo LLM externo para C2 y C3):
los mismos ajustes que la corrida local de gpt-oss-120b salvo lo que Bedrock no acepte. UNA configuración para las dos
condiciones (mismo modelo, mismos ajustes; cada condición va en su proceso y su carpeta, como siempre).

Seis cambios sobre la salida del programa, y ninguno más:
  1. limite_tokens 32768 → 65536: lo de la corrida local (26-nov 21:55). Que Terra en Bedrock lo admita es [H] hasta la sonda.
  2. campo_limite_tokens «max_tokens» → «max_completion_tokens»: en el Experimento 1 (19-ago) este mismo punto, con este
     mismo id, devolvió HTTP 400 «unsupported_parameter» con max_tokens y aceptó max_completion_tokens [R].
  3. decodificacion + «reasoning_effort»: «high»: el razonamiento «high» de la corrida local. En llama.cpp iba en
     chat_template_kwargs; en el punto OpenAI-compatible de Bedrock es el campo «reasoning_effort» del cuerpo. En el
     Experimento 1, low/medium/high se aceptaron [R].
  4. reintentos 1 → 0 (28-nov, tras la revisión de la preparación; ARREGLOS_TERRA.md, punto 1): con_bedrock.sh reserva por
     LLAMADA y, con 1 reintento de transporte, una llamada podía hacer 2 peticiones HTTP (y cobrarse dos veces) con una
     sola reserva. Con 0, una llamada = una petición. Un TIMEOUT o un error de conexión deja la llamada sin texto, la
     escalera pide REPETIR_TANDA_TRANSPORTE (hoja §1.T) y la repetición es otra orden que llama, con su propio sí y su
     propia reserva (corre_terra.py repite / tanda2).
  5. url bedrock-runtime…/openai/v1/chat/completions → https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions
  6. modelo «global.openai.gpt-5.6-terra» → «openai.gpt-5.6-terra» (sin el prefijo «global.»).
     Los dos son del 28-nov a las 17:3x (MANTLE_TERRA.md), por lo que midió el agente principal ese día [R]: (a) la sonda
     de las 17:06 al punto bedrock-runtime con el perfil global dio HTTP 400 «Operation not allowed»; (b) el usuario de
     IAM tiene AdministratorAccess (no es de permisos); (c) las cuotas de la cuenta para la inferencia «Cross-region» y
     «Global cross-region» de GPT-5.6 Terra son 0 tokens por minuto, y las del punto bedrock-mantle, 20 000 000 de
     entrada y 2 000 000 de salida; (d) GET …bedrock-mantle.us-east-1.api.aws/v1/models con la clave de Bedrock dio 200
     y lista «openai.gpt-5.6-terra». `corre_llm.py config-bedrock` sólo sabe escribir la url de bedrock-runtime (la de
     «_url_plantilla» de su plantilla) y no se toca: el cambio se hace aquí, sobre la MISMA base, y queda declarado. El
     arnés (arnes_api.py) no restringe el host en modo real: sólo exige https (o esta máquina) [C, M: comprueba-config].
Sin tocar: temperature 1.0 y top_p 1.0 (top_p=1 aceptado en el Exp. 1 [R]; temperature=0 dio 400 «Only the default (1)
value is supported», así que 1.0 debería pasar, pero solo no se probó [H]); sin semilla (_llm_semilla false: en el Exp. 1
la semilla se aceptó pero no se respetó [R]); tiempo_espera_s 1800, pausa 5 s (sin efecto con 0 reintentos), sin estados
reintentables. No llama a nada, no lee credenciales. Se niega a sobrescribir.
Copia de antes del cambio 4: ajusta_config_terra.py.antes_20261128t (su salida: config_bedrock_terra.json.antes_20261128t,
sha256 a609c0af…). Copia de antes de los cambios 5 y 6: ajusta_config_terra.py.antes_20261128u (su salida:
config_bedrock_terra.json.antes_20261128u, sha256 dc2edb3d…, la de la sonda rechazada de las 17:06).

  ajusta_config_terra.py BASE.json SALIDA.json
"""
import hashlib, json, subprocess, sys
from pathlib import Path

EXP1 = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp1-reconstruccion-2026-11-08/repo/bedrock_terra")
EVID = (EXP1 / "config" / "model_terra_effort_high.json", EXP1 / "out" / "probe_model_terra_bedrock.json")
URL_RUNTIME = "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1/chat/completions"
URL_MANTLE = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
MODELO_RUNTIME, MODELO_MANTLE = "global.openai.gpt-5.6-terra", "openai.gpt-5.6-terra"
SONDA_FALLIDA = Path(__file__).resolve().parent.parent / "real" / "C2" / "sonda_fallida_1" / "sonda.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    base, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit("%s ya existe: una configuración no se sobrescribe" % out)
    c = json.loads(base.read_text(encoding="utf-8"))
    esperado = {"modelo": MODELO_RUNTIME, "limite_tokens": 32768, "campo_limite_tokens": "max_tokens",
                "decodificacion": {"temperature": 1.0, "top_p": 1.0}, "_llm_semilla": False,
                "url": URL_RUNTIME, "reintentos": 1, "estados_http_reintentables": []}
    malas = {k: c.get(k) for k, v in esperado.items() if c.get(k) != v}
    if malas:
        sys.exit("la base no es la esperada: %s" % malas)
    c["limite_tokens"] = 65536
    c["campo_limite_tokens"] = "max_completion_tokens"
    c["decodificacion"] = {"temperature": 1.0, "top_p": 1.0, "reasoning_effort": "high"}
    c["reintentos"] = 0
    c["url"] = URL_MANTLE
    c["modelo"] = MODELO_MANTLE
    cuando = subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()
    c["_cond"] = "C2 y C3 (la misma configuración; cada condición en su proceso y su carpeta)"
    c["_que_terra"] = ("C2 y C3 del Experimento 2 con GPT-5.6 Terra en Amazon Bedrock, por el punto bedrock-mantle de "
                       "us-east-1 (id «openai.gpt-5.6-terra», sin el prefijo «global.»). Encargo de Adrián del 28-nov-2026 "
                       "14:31 («Terra, si prepara todo. Tope 20 $») y Renxi I179 (el mismo LLM externo para todas). Los "
                       "mismos ajustes que la corrida local de gpt-oss-120b (26-nov 21:55: razonamiento «high», 65 536 de "
                       "salida, temperatura 1, top_p 1) salvo lo que Bedrock no acepta: sin semilla. Sin versión fijable: "
                       "el id no lleva fecha [H: qué devuelve mantle como «model» no se sabe hasta la sonda]. Se ancla por "
                       "su sha256 (--sha256-config) antes de la primera llamada.")
    c["_punto_mantle"] = ("«_url_plantilla» es la de la plantilla de corre_llm.py config-bedrock (bedrock-runtime) y ya NO "
                          "es la url de esta configuración: la url es la del punto bedrock-mantle (cambio 5 de "
                          "_ajustes_terra). El precio por este punto NO está comprobado.")
    c["_ajustes_terra"] = {
        "cuando": cuando, "base": {"ruta": str(base.resolve()), "sha256": sha(base)},
        "cambios": [
            {"campo": "limite_tokens", "plantilla": 32768, "ahora": 65536,
             "motivo": "el de la corrida local de gpt-oss (26-nov 21:55); que Terra en Bedrock lo admita es [H] hasta la sonda"},
            {"campo": "campo_limite_tokens", "plantilla": "max_tokens", "ahora": "max_completion_tokens",
             "motivo": "Exp. 1, 19-ago, mismo punto y mismo id: max_tokens → HTTP 400 unsupported_parameter; "
                       "max_completion_tokens aceptado [R]"},
            {"campo": "decodificacion.reasoning_effort", "plantilla": None, "ahora": "high",
             "motivo": "el razonamiento «high» de la corrida local (allí chat_template_kwargs de llama.cpp); en el punto "
                       "OpenAI-compatible de Bedrock es reasoning_effort; Exp. 1: low/medium/high aceptados [R]"},
            {"campo": "reintentos", "plantilla": 1, "ahora": 0,
             "motivo": "28-nov, revisión de la preparación (ARREGLOS_TERRA.md, punto 1): con_bedrock.sh reserva por llamada; "
                       "con 1 reintento de transporte una llamada podía hacer 2 peticiones HTTP con una sola reserva. Con 0, "
                       "una llamada = una petición; un TIMEOUT o error de conexión deja la llamada sin texto → la escalera "
                       "pide REPETIR_TANDA_TRANSPORTE (hoja §1.T) y la repetición va con su propio sí y su propia reserva"},
            {"campo": "url", "plantilla": URL_RUNTIME, "ahora": URL_MANTLE,
             "motivo": "28-nov 17:3x (MANTLE_TERRA.md): la sonda de las 17:06 a bedrock-runtime con el perfil global dio HTTP "
                       "400 «Operation not allowed» [M: real/C2/sonda_fallida_1]; la cuenta tiene cuota 0 para la inferencia "
                       "«Cross-region» y «Global cross-region» de GPT-5.6 Terra y 20 000 000 / 2 000 000 tokens por minuto "
                       "(entrada / salida) en el punto bedrock-mantle; GET /v1/models de mantle con la clave de Bedrock dio "
                       "200 [R: lo midió el agente principal]. corre_llm.py config-bedrock sólo escribe la url de "
                       "bedrock-runtime: se cambia aquí, sin tocar ese programa"},
            {"campo": "modelo", "plantilla": MODELO_RUNTIME, "ahora": MODELO_MANTLE,
             "motivo": "el id que lista GET /v1/models de bedrock-mantle, sin el prefijo «global.» [R: agente principal, "
                       "28-nov]"}],
        "sin_cambiar": "temperature 1.0 y top_p 1.0; sin semilla (_llm_semilla false); tiempo_espera_s 1800; "
                       "pausa_reintento_s 5 (sin efecto con 0 reintentos); sin estados HTTP reintentables; url_propiedades "
                       "NO_OBSERVABLE; cabecera bearer con AWS_BEARER_TOKEN_BEDROCK (la misma clave de con_bedrock.sh)",
        "hipotesis_hasta_la_sonda": ["que el punto bedrock-mantle acepte POST /v1/chat/completions con este cuerpo (sólo se "
                                     "ha visto GET /v1/models)",
                                     "que temperature 1.0 se acepte (en el Exp. 1, por bedrock-runtime, sólo se probó 0, "
                                     "rechazado)",
                                     "que max_completion_tokens 65536 se acepte (en el Exp. 1 se usaron 4096 y 2048; por "
                                     "mantle, nada probado)",
                                     "que reasoning_effort high se acepte por mantle (en el Exp. 1 se aceptó por "
                                     "bedrock-runtime)",
                                     "qué devuelve mantle en «model»: la sonda acepta el id configurado o el mismo modelo "
                                     "con otra forma (con o sin prefijos, con sufijo de versión) y lo apunta; otro modelo, no",
                                     "que el razonamiento no venga en el contenido (como en bedrock-runtime, Exp. 1)",
                                     "el precio por el punto mantle: no está comprobado (tope.json reserva con los del "
                                     "Exp. 1 + 25 %)"],
        "sonda_rechazada_runtime": ({"ruta": str(SONDA_FALLIDA), "sha256": sha(SONDA_FALLIDA)} if SONDA_FALLIDA.exists()
                                    else None),
        "evidencia_exp1": [{"ruta": str(p), "sha256": sha(p)} for p in EVID if p.exists()]}
    out.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"config": str(out), "sha256": sha(out)}))


if __name__ == "__main__":
    main()
