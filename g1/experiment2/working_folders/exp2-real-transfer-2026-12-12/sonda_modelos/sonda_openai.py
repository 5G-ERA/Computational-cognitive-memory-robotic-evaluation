#!/usr/bin/env python3
"""Sonda de disponibilidad por bedrock-mantle: UNA llamada de una palabra por modelo de OpenAI de la lista. Cuerpo mínimo.
Imprime estado, modelo servido, uso de tokens y si llegó respuesta. Nunca imprime la clave ni el entorno."""
import json, os, sys, time, urllib.request, urllib.error
URL = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
KEY = os.environ.get("AWS_" + "BEARER_TOKEN_BEDROCK", "")
if not KEY:
    sys.exit("sonda: no hay clave en el entorno")
MODELOS = ["openai.gpt-6.3-astra", "openai.gpt-6.2-astra", "openai.gpt-6.2-sol", "openai.gpt-6.1-terra", "openai.gpt-6.1-sol",
           "openai.gpt-6-astra", "openai.gpt-6-sol", "openai.gpt-5.6-sol", "openai.gpt-5.5", "openai.gpt-5.4"]
out = []
for modelo in MODELOS:
    body = {"model": modelo, "messages": [{"role": "user", "content": "Reply with the single word: ok"}], "max_completion_tokens": 256}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    t = time.time(); r = {"id": modelo, "punto": "bedrock-mantle"}
    try:
        with urllib.request.urlopen(req, timeout=120) as f:
            d = json.loads(f.read().decode()); ch = (d.get("choices") or [{}])[0]
            txt = ((ch.get("message") or {}).get("content") or "")
            r.update(http=f.status, servido=d.get("model"), uso=d.get("usage"), fin=ch.get("finish_reason"), respuesta=txt.strip()[:20])
    except urllib.error.HTTPError as e:
        r.update(http=e.code, error=e.read().decode(errors="replace")[:300].replace(KEY, "***"))
    except Exception as e:
        r.update(http=None, error=type(e).__name__ + ": " + str(e)[:200].replace(KEY, "***"))
    r["segundos"] = round(time.time() - t, 1); out.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_sonda_openai.json"), "w"), indent=1, ensure_ascii=False)
