import sys,json
for l in sys.stdin:
    r=json.loads(l); e=r['evento']
    if e=='guarda': print(r['hora'],e,r['lote'],r['intento'],'bancos',r['bancos'],'ens',r['ensayos'],'hz',r['hz_mediana'],r['hz_min_banco'],'sinc',r['sinc_fallida'],'sen',r['senales'],'sp',r['n_setting_pose'],'pasa',r['pasa'],'sha_mal',r['sha_b1_mal'])
    elif e=='lanza': pass
    else: print(r['hora'],e,json.dumps({k:v for k,v in r.items() if k not in('hora','evento')})[:300])
