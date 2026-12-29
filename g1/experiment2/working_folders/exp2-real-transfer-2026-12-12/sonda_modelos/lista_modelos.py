#!/usr/bin/env python3
"""Lista de modelos del punto bedrock-mantle: UNA petición GET /v1/models. No genera texto. Imprime sólo ids.
Nunca imprime la clave ni el entorno."""
import json, os, sys, urllib.request, urllib.error
URL = "https://bedrock-mantle.us-east-1.api.aws/v1/models"
KEY = os.environ.get("AWS_" + "BEARER_TOKEN_BEDROCK", "")
if not KEY:
    sys.exit("lista: no hay clave en el entorno")
req = urllib.request.Request(URL, headers={"Authorization": "Bearer " + KEY}, method="GET")
out = {"url": URL}
try:
    with urllib.request.urlopen(req, timeout=60) as f:
        d = json.loads(f.read().decode())
        datos = d.get("data") if isinstance(d, dict) else d
        ids = sorted(str(x.get("id")) for x in (datos or []) if isinstance(x, dict))
        out.update(http=f.status, n=len(ids), ids=ids, claves_de_un_elemento=sorted((datos or [{}])[0].keys()) if datos else [])
except urllib.error.HTTPError as e:
    out.update(http=e.code, error=e.read().decode(errors="replace")[:400].replace(KEY, "***"))
except Exception as e:
    out.update(http=None, error=type(e).__name__ + ": " + str(e)[:200].replace(KEY, "***"))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_lista_modelos.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: out[k] for k in out if k != "ids"}, ensure_ascii=False))
for i in out.get("ids", []):
    print("  ", i)
