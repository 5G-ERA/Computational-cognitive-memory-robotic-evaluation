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
