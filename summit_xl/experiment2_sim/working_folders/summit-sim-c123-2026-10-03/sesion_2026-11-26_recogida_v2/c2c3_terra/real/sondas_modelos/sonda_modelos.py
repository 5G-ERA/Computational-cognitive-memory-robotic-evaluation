#!/usr/bin/env python3
"""Sonda de disponibilidad: UNA petición por modelo al punto bedrock-mantle, sin datos del experimento.
Se lanza sólo por con_bedrock.sh (tope y libro). Imprime estado HTTP, mensaje de error, modelo devuelto, tokens."""
import json, os, sys, time, urllib.request, urllib.error
URL = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
tok = os.environ["AWS_BEARER_TOKEN_BEDROCK"]
class SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
abre = urllib.request.build_opener(SinRedireccion)
salida = []
for modelo in sys.argv[2:]:
    cuerpo = {"model": modelo, "messages": [
        {"role": "system", "content": "This is a connectivity and format test. It is not part of any task."},
        {"role": "user", "content": "Reply with exactly this JSON object and nothing else: {\"ok\": true}"}],
        "max_completion_tokens": 512}
    req = urllib.request.Request(URL, data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json", "Accept": "application/json"})
    t0 = time.time(); r = {"modelo": modelo}
    try:
        with abre.open(req, timeout=120) as resp:
            d = json.loads(resp.read().decode()); ch = (d.get("choices") or [{}])[0]
            r.update(http=resp.status, modelo_devuelto=d.get("model"), finish_reason=ch.get("finish_reason"),
                     texto=(ch.get("message") or {}).get("content", "")[:80], uso=d.get("usage"))
    except urllib.error.HTTPError as e:
        try: err = json.loads(e.read().decode()).get("error", {})
        except Exception: err = {}
        r.update(http=e.code, error=err.get("code"), mensaje=(err.get("message") or "")[:160])
    except Exception as e:
        r.update(http=None, error=type(e).__name__, mensaje=str(e)[:160])
    r["segundos"] = round(time.time() - t0, 1); salida.append(r); print(json.dumps(r, ensure_ascii=False))
json.dump({"cuando": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "url": URL, "resultados": salida}, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
