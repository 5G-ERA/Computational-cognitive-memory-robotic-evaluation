# Lee los registros ABIERTOS de las colas (cola_*.log de corridas/ de cada banco) y cuenta, sin identificar ensayos:
# líneas «· trabajo cerrado» con hora, y huecos alrededor de los cerrados que no sean ≈ k·120 s. Sólo recuentos.
import glob, re, sys, collections
raiz = sys.argv[1]; pat = sys.argv[2]
n_cerr = 0; con_hora = 0; huecos = []; otras = collections.Counter()
for f in sorted(glob.glob("%s/%s/corridas/cola_*.log" % (raiz, pat))):
    prev = None; k = 0
    for l in open(f, errors="replace"):
        l = l.rstrip("\n")
        if "trabajo cerrado" in l:
            n_cerr += 1; k += 1
            if re.search(r"\d\d:\d\d:\d\d", l): con_hora += 1
            continue
        m = re.match(r"(\d\d):(\d\d):(\d\d) (empieza|acaba|ya hecho) (\S+)", l)
        if not m:
            otras[l[:40]] += 1; continue
        t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        if m[4] == "empieza" and k and prev is not None:
            huecos.append((t - prev) - 120 * k)
        if m[4] == "acaba": prev = t
        if m[4] == "empieza": k = 0
        if m[4] == "acaba": k = 0
    # cerrados al final del fichero: sin hueco medible
print(dict(cerrados=n_cerr, cerrados_con_hora=con_hora, huecos_medidos=len(huecos),
           exceso_sobre_k120_s=dict(min=min(huecos) if huecos else None, max=max(huecos) if huecos else None),
           huecos_con_exceso_mayor_60s=sum(1 for h in huecos if h > 60), lineas_otras=dict(otras)))
