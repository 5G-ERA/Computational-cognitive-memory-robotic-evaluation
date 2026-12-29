#!/usr/bin/env python3
"""Sonda de disponibilidad por bedrock-mantle, ruta /v1/responses: UNA llamada de una palabra por modelo dado.
Imprime estado, modelo servido, uso y si llegó respuesta. Nunca imprime la clave ni el entorno."""
import json, os, sys, time, urllib.request, urllib.error
URL = "https://bedrock-mantle.us-east-1.api.aws/v1/responses"
KEY = os.environ.get("AWS_" + "BEARER_TOKEN_BEDROCK", "")
if not KEY:
    sys.exit("sonda: no hay clave en el entorno")
MODELOS = sys.argv[2:]
if not MODELOS or not sys.argv[1].endswith(".json"):
    sys.exit("uso: sonda_responses.py SALIDA.json MODELO...")
out = []
for modelo in MODELOS:
    body = {"model": modelo, "input": "Reply with the single word: ok", "max_output_tokens": 256}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    t = time.time(); r = {"id": modelo, "punto": "bedrock-mantle", "ruta": "/v1/responses"}
    try:
        with urllib.request.urlopen(req, timeout=120) as f:
            d = json.loads(f.read().decode())
            txt = d.get("output_text") or ""
            tipos = []
            for o in d.get("output") or []:
                tipos.append(o.get("type"))
                for c in (o.get("content") or []) if isinstance(o, dict) else []:
                    if isinstance(c, dict) and c.get("text") and not txt:
                        txt = c["text"]
            r.update(http=f.status, servido=d.get("model"), estado=d.get("status"), uso=d.get("usage"), tipos_de_salida=tipos,
                     respuesta=str(txt).strip()[:20])
    except urllib.error.HTTPError as e:
        r.update(http=e.code, error=e.read().decode(errors="replace")[:300].replace(KEY, "***"))
    except Exception as e:
        r.update(http=None, error=type(e).__name__ + ": " + str(e)[:200].replace(KEY, "***"))
    r["segundos"] = round(time.time() - t, 1); out.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[1]), "w"), indent=1, ensure_ascii=False)
