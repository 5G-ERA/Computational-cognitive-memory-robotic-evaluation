#!/bin/bash
A=$HOME/summit_sesiones/prep_20261124_ajuste                    # la raíz del runtime en gpuedge
RT=$A/rt_runtime                                               # el runtime (congelado.json va aquí)
PY=$A/venv_c25/bin/python                                       # el PY_RT del acta (Python 3.10.12)
V=$HOME/summit_sesiones/sesion_2026-11-26_recogida_v2           # el material de la recogida, en SÓLO LECTURA
L=$V/c2c3_local
MT=$V/c2c3_mantle                                               # los papeles del modelo externo y de la regla B (RONDA 24)
K=$MT/kimi-k2.5/real                                            # las corridas de Kimi K2.5 (la C2 de la regla B y la C3) y sus escaleras
ACTA=$A/actas/acta_evaluacion.json                              # fuera del runtime (escribe_acta se niega dentro)
F8=$A/fase8                                                     # filas e informe del §13.2
AX=icra@<lan-ip>                                           # la A6000 vista desde gpuedge (RONDA 22; ver abajo)
PA=/usr/bin/python3.10                                          # el python del sistema de la A6000: sólo para «comprueba» (RONDA 22)
PV=venv_c25/bin/python                                          # el python del anfitrión de la A6000 para el bucle y la vuelta: el venv
                                                                # del PY_RT desplegado allí (relativo a la raíz; RONDA 22, m-6)
export PYTHONDONTWRITEBYTECODE=1
cd $A                                                           # TODAS las órdenes, desde aquí
# variables de sesión de la fase 8 (29-nov-2026)
SHA=0061dea0db3ed781cb7340f6c3733b6b3171686f38c433a1a58f37fef3ee847b                     # paso 7: la huella del acta, leída del ancla del vault
DSHA=ba58f57046b98349cdda8e42fe11b33a68e0abff5eae6d89eaacb571776d7cf5                    # paso 8b: la huella de la lista del despliegue (medida en gpuedge a las 16:22:34 GMT)
PSHA=e14b9ebd6b4051011ced2239c0d8790bdd3ed0b8eae59d089876dc9ba991b109                    # paso 9b: la huella del paquete de la A6000 (= «paquete_sha256» de la fila del registro)
# ---- paso
# estado de los dos bucles: sólo lectura de sus registros de eventos (hora, evento y recuentos; ningún episodio)
echo "gpuedge $(date '+%F %T %Z')"
python3 - "$A/bucle_gpuedge_F8.log" <<'PY'
import json, sys, collections
c = collections.Counter(); ult = None; para = []; sust = 0
for l in open(sys.argv[1], encoding="utf-8", errors="replace"):
    l = l.strip()
    if not l.startswith("{"): continue
    try: d = json.loads(l)
    except Exception: continue
    e = d.get("evento"); c[e] += 1; ult = d
    if e == "PARA": para.append(d.get("motivo"))
    if e == "lote_sustituido": sust += 1
    if e == "guarda": print("   guarda %s intento %s pasa=%s hz=%s senales=%s setting_pose=%s" % (d.get("lote"), d.get("intento"), d.get("pasa"), d.get("hz_mediana"), d.get("senales"), d.get("n_setting_pose")))
print("   eventos:", dict(c)); print("   último: %s %s %s" % (ult.get("hora"), ult.get("evento"), ult.get("lote", "")))
print("   PARA:", para if para else 0, "· lotes sustituidos:", sust)
PY
pgrep -af bucle_rt.py | cut -c1-90
echo "A6000"
ssh -n $AX "date '+%F %T %Z'; python3 - ~/summit_banco_a6/prep_20261124_ajuste/bucle_a6000_F8.log <<'PY'
import json, sys, collections
c = collections.Counter(); ult = None; para = []; sust = 0
for l in open(sys.argv[1], encoding='utf-8', errors='replace'):
    l = l.strip()
    if not l.startswith('{'): continue
    try: d = json.loads(l)
    except Exception: continue
    e = d.get('evento'); c[e] += 1; ult = d
    if e == 'PARA': para.append((d.get('hora'), d.get('motivo')))
    if e == 'lote_sustituido': sust += 1
    if e == 'guarda': print('   guarda %s intento %s pasa=%s hz=%s senales=%s setting_pose=%s' % (d.get('lote'), d.get('intento'), d.get('pasa'), d.get('hz_mediana'), d.get('senales'), d.get('n_setting_pose')))
print('   eventos:', dict(c)); print('   último: %s %s %s' % (ult.get('hora'), ult.get('evento'), ult.get('lote', '')))
print('   PARA:', para if para else 0, '· lotes sustituidos:', sust)
PY
pgrep -af 'bucle[_]rt' | cut -c1-90; docker ps --format '{{.Names}}' | wc -l"
