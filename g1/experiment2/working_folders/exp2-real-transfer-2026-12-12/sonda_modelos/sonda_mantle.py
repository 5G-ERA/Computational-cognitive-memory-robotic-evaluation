#!/usr/bin/env python3
"""Availability probe through bedrock-mantle: ONE one-word call per model. Minimal body.
Prints status, served model, token usage and whether a reply came. Never prints the key or the environment."""
import json, os, sys, time, urllib.request, urllib.error
URL="https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
KEY=os.environ.get("AWS_BEARER_TOKEN_BEDROCK")
if not KEY: sys.exit("sonda: no hay clave en el entorno")
out=[]
for nombre,modelo in (("Qwen3 (id del Exp. 1)","qwen.qwen3-next-80b-a3b"),("GPT-5.6 Terra","openai.gpt-5.6-terra")):
    body={"model":modelo,"messages":[{"role":"user","content":"Reply with the single word: ok"}],"max_completion_tokens":64}
    req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+KEY})
    t=time.time(); r={"modelo":nombre,"id":modelo,"punto":"bedrock-mantle"}
    try:
        with urllib.request.urlopen(req,timeout=120) as f:
            d=json.loads(f.read().decode()); ch=(d.get("choices") or [{}])[0]; txt=((ch.get("message") or {}).get("content") or "")
            r.update(http=f.status,servido=d.get("model"),uso=d.get("usage"),fin=ch.get("finish_reason"),respuesta=txt.strip()[:20])
    except urllib.error.HTTPError as e:
        r.update(http=e.code,error=e.read().decode(errors="replace")[:400].replace(KEY,"***"))
    except Exception as e:
        r.update(http=None,error=type(e).__name__+": "+str(e)[:200].replace(KEY,"***"))
    r["segundos"]=round(time.time()-t,1); out.append(r); print(json.dumps(r,ensure_ascii=False))
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"salida_sonda_mantle.json"),"w"),indent=1,ensure_ascii=False)
