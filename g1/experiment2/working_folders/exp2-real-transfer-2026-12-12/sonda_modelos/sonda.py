#!/usr/bin/env python3
"""Availability probe: ONE one-word call per model, same endpoint and body shape as the frozen Experiment 1 configs.
Prints status, served model, token usage and whether a reply came. Never prints the key or the environment."""
import json, os, sys, time, urllib.request, urllib.error
URL="https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1/chat/completions"
KEY=os.environ.get("AWS_BEARER_TOKEN_BEDROCK")
if not KEY: sys.exit("sonda: no hay clave en el entorno")
out=[]
for nombre,modelo in (("Qwen3","qwen.qwen3-next-80b-a3b"),("GPT-5.6 Terra","global.openai.gpt-5.6-terra")):
    body={"model":modelo,"messages":[{"role":"user","content":"Reply with the single word: ok"}],"max_completion_tokens":64,"reasoning_effort":"low","service_tier":"default"}
    req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+KEY})
    t=time.time(); r={"modelo":nombre,"id":modelo}
    try:
        with urllib.request.urlopen(req,timeout=90) as f:
            d=json.loads(f.read().decode()); ch=(d.get("choices") or [{}])[0]; txt=((ch.get("message") or {}).get("content") or "")
            r.update(http=f.status,servido=d.get("model"),uso=d.get("usage"),fin=ch.get("finish_reason"),respuesta=txt.strip()[:20])
    except urllib.error.HTTPError as e:
        b=e.read().decode(errors="replace")[:400].replace(KEY,"***")
        r.update(http=e.code,error=b)
    except Exception as e:
        r.update(http=None,error=type(e).__name__+": "+str(e)[:200].replace(KEY,"***"))
    r["segundos"]=round(time.time()-t,1); out.append(r); print(json.dumps(r,ensure_ascii=False))
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"salida_sonda.json"),"w"),indent=1,ensure_ascii=False)
