#!/usr/bin/env python3
"""Engancha el canal de datos de la app para la estacion (10-nov-2026).

La estacion captura el canal «data» la primera vez que la PAGINA de la app envia algo por el. El 10-nov la pagina
no envio nada tras conectarse la estacion (el joystick de pantalla es nativo y no pasa por la pagina), asi que
window.__dc se quedo vacio y las ordenes no salian. El canal existe y esta abierto: aqui se toma con queryInstances.

  engancha_canal.py mira       # solo lee: canales, estado, si esta enganchado
  engancha_canal.py engancha   # asigna window.__dc; desde ese momento el driver de la estacion manda palancas
                               # A CERO a 20 Hz (lo normal de cualquier sesion). No manda movimiento.
No toca el repositorio de la pila comun.
"""
import json, sys, time
sys.path.insert(0, "/home/ros/Documents/g1_pila_comun/src")
import g1_goto as G

MIRA = """(function(){ var o={};
 try{ o.dc=queryInstances(RTCDataChannel).map(function(c){return {label:c.label,state:c.readyState};}); }catch(e){ o.err=""+e; }
 o.enganchado=!!window.__dc; o.estado_dc=window.__dc?window.__dc.readyState:null; o.enviadas=window.__sent||0; o.hash=location.hash;
 return JSON.stringify(o); })()"""
ENGANCHA = """(function(){ var a=queryInstances(RTCDataChannel).filter(function(c){return (c.label||"")==="data" && c.readyState==="open";});
 if(a.length!==1) return JSON.stringify({ok:false, motivo:"canales data abiertos: "+a.length});
 window.__dc=a[0]; return JSON.stringify({ok:true}); })()"""

def ev(cdp, ex):
    r = cdp.call("Runtime.evaluate", {"expression": ex, "returnByValue": True, "includeCommandLineAPI": True})
    return json.loads(((r.get("result") or {}).get("result") or {}).get("value") or "{}")

def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "mira"
    cdp = G.get_live_cdp()
    print("antes:", ev(cdp, MIRA))
    if modo == "engancha":
        print("engancha:", ev(cdp, ENGANCHA))
        time.sleep(1.5)
        print("despues:", ev(cdp, MIRA))

if __name__ == "__main__":
    main()
