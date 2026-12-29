#!/usr/bin/env python3
"""LA VUELTA de la A6000 a gpuedge · RONDA 21, 28-nov-2026 (decisión D3′ de Adrián, 28-nov 11:25 «dale»; runtime_humo/RONDA21.md).

D3′: «la A6000 corre ensayos enteros … desde esas listas, sin tener nunca el tar de D4, y devuelve los resultados sellados a gpuedge,
donde se analizan». Este programa es esa devolución, en dos pasos, y NO ABRE NADA de lo sellado: lee los bytes de cada fichero para su
sha y para meterlo en el tar, sin interpretarlos (ni JSON, ni registros, ni nombres de desenlace).

  (A6000, anfitrión, al acabar SU bucle)
  python3 devuelve_a6000.py empaqueta --acta ACTA --acta-sha SHA --etiqueta ET [--etiqueta ET2 …] --salida DEVUELTO.tar
      · el acta (rt/acta.lee) y el conjunto IMPORTADO (rt/acta.conjunto_importado: en la A6000; sin paquete, PARA);
      · mete en el tar, con su ruta relativa a la raíz (prep_20261124_ajuste): rva_K/rt_D4_sellado/ ENTERA de cada banco de la A6000
        del acta (sólo ficheros normales; un enlace, un dispositivo o algo fuera de ahí PARA) y los registros del bucle
        bucle_a6000_<ET>.log; NADA más de los bancos (ni la D4 vieja de la recogida que guardan, ni corridas/ abiertas);
      · y, delante, DEVOLUCION.json: el acta, la máquina, el sha del paquete importado (EXPORTADO.json) y el del GENERADO.json de
        gpuedge que trae, el sha de las entradas de la A6000, y el sha256 de cada fichero del tar;
      · escribe DEVUELTO.tar y DEVUELTO.tar.sha256 (sólo lectura) e imprime sólo recuentos y sha.
  (gpuedge, con el tar ya traído de la A6000 por scp, comprobado el sha a mano)
  python3 devuelve_a6000.py recibe --acta ACTA --acta-sha SHA --tar DEVUELTO.tar --tar-sha SHA [--es-prueba]
      · el sha del tar = el tecleado; DEVOLUCION.json = esta acta, la A6000, el GENERADO.json de AQUÍ (conjunto_generado, entero), y
        un paquete cuyo sha está apuntado como «listas_exportadas» de esta acta, destino a6000, en el registro del lector de aquí
        (el RASTRO de la ida: si no casa, PARA);
      · cada miembro: un fichero normal, ruta relativa sin «..», dentro de rva_K/rt_D4_sellado/ de un banco de la A6000 del acta o un
        bucle_a6000_<ET>.log; el conjunto de miembros = el de DEVOLUCION.json, y cada uno con su sha;
      · lo deja en <raíz de gpuedge>/rva_K/rt_D4_sellado/ (que NO puede existir: no se mezcla) y los registros del bucle en
        <raíz>/devuelto_a6000/; cada fichero, sólo lectura; y apunta la devolución en <raíz>/devoluciones_a6000.jsonl (hora, tar, sha,
        cuántos ficheros, paquete). Después, analiza_runtime --maquina=a6000 (con el manifiesto del lector) lo etiqueta AQUÍ.

RONDA 22 (28-nov-2026; REVISION_RONDA21 m-2 y m-6; runtime_humo/RONDA22.md):
  · (m-2) la vuelta trae, además, el EXPORTADO.json con que corrió la A6000 (miembro «EXPORTADO.json», su sha en DEVOLUCION.json). En
    gpuedge, «recibe» rehace su sha (= el «paquete_sha256» de DEVOLUCION.json y el de la fila «listas_exportadas» del registro) y lo
    cruza con el GENERADO.json de AQUÍ: su generado_sha256, el sha de CADA lista y de cada lote, y las entradas de la A6000
    (conjunto_maquina_sha256 = el de las entradas de la A6000 del conjunto generado aquí). Una DEVOLUCION.json que mienta en el sha del
    paquete ya no basta: tendría que traer un EXPORTADO.json con ese sha, y entonces sus listas son las de aquí.
  · (m-6) «empaqueta» sólo con el python del anfitrión que fija el acta (rt/acta.comprueba_python_anfitrion: ruta, sha y -I).
"""
import argparse, hashlib, io, json, os, stat, sys, tarfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import acta as AC   # noqa: E402

ESQUEMA = "devolucion_a6000/1"
SUB = AC.SUBDESTINO["sellado"]                                        # rt_D4_sellado
MAQUINA = "a6000"


class Para(Exception):
    pass


def _sha_b(b):
    return hashlib.sha256(b).hexdigest()


def _sha(r):
    h = hashlib.sha256()
    with open(r, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""):
            h.update(x)
    return h.hexdigest()


def hora():
    return time.strftime("%F %T %Z")


def bancos_a6000(A):
    """Los bancos de la A6000 del acta: {rva_K: ruta absoluta en ESTA máquina}."""
    out = {}
    for b in A.get("bancos") or []:
        B = AC.ab(A, b); n = os.path.basename(os.path.normpath(B))
        if n in (AC.fase8(A, MAQUINA).get("bancos") or []):
            out[n] = B
    return out


def recoge(raiz, bancos, logs):
    """[(ruta relativa a raiz, ruta absoluta)] de lo que vuelve: cada fichero de <banco>/rt_D4_sellado/ y los registros del bucle. PARA
    ante un enlace, un dispositivo o una carpeta que no se puede recorrer. No abre ningún fichero."""
    out = []
    for n, B in sorted(bancos.items()):
        R = os.path.join(B, SUB)
        if not os.path.isdir(R):
            continue
        if os.path.islink(R):
            raise Para("%s es un enlace: no se devuelve" % R)
        for d, ds, fs in os.walk(R, onerror=lambda e: (_ for _ in ()).throw(Para("no se puede recorrer %s (%s)" % (R, e)))):
            for x in sorted(ds):
                if os.path.islink(os.path.join(d, x)):
                    raise Para("%s es un enlace: no se devuelve" % os.path.join(d, x))
            for x in sorted(fs):
                f = os.path.join(d, x); st = os.lstat(f)
                if not stat.S_ISREG(st.st_mode):
                    raise Para("%s no es un fichero normal: no se devuelve" % f)
                out.append((os.path.relpath(f, raiz), f))
    for L in logs:
        if not os.path.isfile(L) or os.path.islink(L):
            raise Para("el registro del bucle %s no está (o es un enlace)" % L)
        out.append((os.path.relpath(L, raiz), L))
    rel = [r for r, _ in out]
    if len(rel) != len(set(rel)) or any(r.startswith("..") or os.path.isabs(r) for r in rel):
        raise Para("rutas repetidas o fuera de la raíz")
    return out


def empaqueta_arbol(raiz, bancos, logs, meta, salida, exportado=None):
    """El tar de la vuelta (DEVOLUCION.json delante) en `salida` (no se pisa) y su .sha256. Devuelve (sha del tar, DEVOLUCION).
    RONDA 22 (m-2): `exportado` = la ruta del EXPORTADO.json con que corrió la A6000; va en el tar como «EXPORTADO.json»."""
    if os.path.exists(salida) or os.path.exists(salida + ".sha256"):
        raise Para("%s ya existe: no se pisa" % salida)
    fs = recoge(raiz, bancos, logs)
    if not any(r.split("/")[1:2] == [SUB] for r, _ in fs):
        raise Para("ningún banco de la A6000 trae %s/: no hay nada que devolver" % SUB)
    eb = open(exportado, "rb").read() if exportado else None
    D = dict(meta, esquema=ESQUEMA, hora=hora(), maquina=MAQUINA, ficheros={r: _sha(f) for r, f in fs}, n_ficheros=len(fs),
             bancos=sorted(bancos), registros_bucle=[os.path.relpath(L, raiz) for L in logs],
             exportado_sha256=_sha_b(eb) if eb is not None else None)
    jb = (json.dumps(D, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode()
    tmp = salida + ".a_medias"
    with tarfile.open(tmp, "w", format=tarfile.PAX_FORMAT) as T:
        ti = tarfile.TarInfo("DEVOLUCION.json"); ti.size = len(jb); ti.mode = 0o444; ti.mtime = int(time.time())
        T.addfile(ti, io.BytesIO(jb))
        if eb is not None:                                            # RONDA 22 (m-2): el paquete con que corrió, tal cual
            ti = tarfile.TarInfo("EXPORTADO.json"); ti.size = len(eb); ti.mode = 0o444; ti.mtime = int(time.time())
            T.addfile(ti, io.BytesIO(eb))
        for r, f in fs:
            ti = T.gettarinfo(f, arcname=r); ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mode = 0o444
            with open(f, "rb") as fo:
                T.addfile(ti, fo)
    os.rename(tmp, salida); os.chmod(salida, 0o444)
    s = _sha(salida)
    open(salida + ".sha256", "w").write("%s  %s\n" % (s, os.path.basename(salida))); os.chmod(salida + ".sha256", 0o444)
    return s, D


def lee_devolucion(tar, tar_sha, con_exportado=False):
    """(DEVOLUCION, [(miembro, bytes)]) del tar, si su sha es el tecleado y es un tar de la vuelta bien formado. PARA si no.
    RONDA 22 (m-2): con con_exportado=True devuelve (DEVOLUCION, miembros, bytes del EXPORTADO.json o None)."""
    if len(str(tar_sha)) != 64 or _sha(tar) != tar_sha:
        raise Para("el tar %s no tiene el sha tecleado" % tar)
    out = []; D = None; E = None
    with tarfile.open(tar, "r:") as T:
        for m in T.getmembers():
            n = os.path.normpath(m.name)
            if not m.isfile() or n.startswith("..") or os.path.isabs(n) or n != m.name:
                raise Para("miembro %r del tar: no es un fichero con ruta relativa limpia" % m.name)
            b = T.extractfile(m).read()
            if n == "DEVOLUCION.json":
                if D is not None:
                    raise Para("DEVOLUCION.json dos veces")
                try:
                    D = json.loads(b.decode("utf-8"))
                except ValueError as e:
                    raise Para("DEVOLUCION.json no se lee (%s)" % e)
                continue
            if n == "EXPORTADO.json":                                 # RONDA 22 (m-2)
                if E is not None:
                    raise Para("EXPORTADO.json dos veces")
                E = b
                continue
            out.append((n, b))
    if D is None or D.get("esquema") != ESQUEMA:
        raise Para("el tar no trae DEVOLUCION.json de %s" % ESQUEMA)
    return (D, out, E) if con_exportado else (D, out)


def cruza_exportado(eb, D, filas_registro, esperado, generado):
    """RONDA 22 (m-2): PARA si el EXPORTADO.json que trajo la vuelta (bytes `eb`) no es el que salió de AQUÍ: su sha = el de DEVOLUCION.json
    («paquete_sha256» y «exportado_sha256») = el de una fila «listas_exportadas» de esta acta con destino a6000; y, leído, su acta, su
    generado_sha256, el sha de CADA lista y de cada lote y el de las entradas son los del GENERADO.json de aquí (`generado` = {lotes,
    listas, entradas_a6000_sha256})."""
    if eb is None:
        raise Para("la vuelta no trae el EXPORTADO.json con que corrió la A6000 (m-2): no se puede cruzar con lo generado aquí")
    s = _sha_b(eb)
    if s != D.get("paquete_sha256") or s != D.get("exportado_sha256"):
        raise Para("el EXPORTADO.json de la vuelta (%s…) no es el que dice DEVOLUCION.json (%s…)" % (s[:16], str(D.get("paquete_sha256"))[:16]))
    if not [x for x in filas_registro if x.get("resultado") == "listas_exportadas" and x.get("paquete_sha256") == s
            and x.get("acta_sha256") == esperado.get("acta_sha256") and x.get("destino") == MAQUINA]:
        raise Para("el EXPORTADO.json de la vuelta (%s…) no está apuntado como «listas_exportadas» de esta acta en el registro de aquí" % s[:16])
    try:
        J = json.loads(eb.decode("utf-8"))
    except ValueError as e:
        raise Para("el EXPORTADO.json de la vuelta no se lee (%s)" % e)
    malos = []
    if J.get("acta_sha256") != esperado.get("acta_sha256") or J.get("maquina") != MAQUINA:
        malos.append("es de otra acta o de otra máquina")
    if J.get("generado_sha256") != esperado.get("generado_sha256"):
        malos.append("su generado_sha256 %s… no es el GENERADO.json de aquí" % str(J.get("generado_sha256"))[:16])
    for n, x in sorted((J.get("listas") or {}).items()):
        if generado["listas"].get(n) != x:
            malos.append("la lista %s no es la generada aquí" % n); break
    for n, L in sorted((J.get("lotes") or {}).items()):
        if (generado["lotes"].get(n) or {}).get("sha256") != (L or {}).get("sha256"):
            malos.append("el lote %s no es el generado aquí" % n)
    if J.get("conjunto_maquina_sha256") != generado["entradas_a6000_sha256"] or \
            AC.sha_entradas(J.get("conjunto") or []) != generado["entradas_a6000_sha256"]:
        malos.append("sus entradas no son las de la A6000 del conjunto generado aquí")
    if malos:
        raise Para("el EXPORTADO.json de la vuelta no casa con lo generado aquí (m-2): %s" % "; ".join(malos[:5]))
    return s


def recibe_arbol(tar, tar_sha, raiz, bancos, esperado, filas_registro, registro_dev, generado=None):
    """La vuelta en gpuedge: comprueba (lee_devolucion, `esperado` = {acta_sha256, generado_sha256}, el paquete en `filas_registro`
    como «listas_exportadas» de esta acta con destino a6000) y deja cada fichero en raiz/<miembro> (los registros del bucle en
    raiz/devuelto_a6000/), sólo lectura, sin pisar nada. Devuelve el resumen y lo apunta en `registro_dev`.
    RONDA 22 (m-2): con `generado` (lo de aquí: lotes, listas y el sha de las entradas de la A6000), cruza además el EXPORTADO.json que
    trae la vuelta (cruza_exportado); main() lo pasa siempre."""
    D, ms, eb = lee_devolucion(tar, tar_sha, con_exportado=True)
    for k, v in sorted(esperado.items()):
        if D.get(k) != v:
            raise Para("DEVOLUCION.json dice %s %s y aquí es %s" % (k, str(D.get(k))[:16], str(v)[:16]))
    if D.get("maquina") != MAQUINA:
        raise Para("la devolución es de %r, no de la A6000" % D.get("maquina"))
    fila = [x for x in filas_registro if x.get("resultado") == "listas_exportadas" and x.get("paquete_sha256") == D.get("paquete_sha256")
            and x.get("acta_sha256") == esperado.get("acta_sha256") and x.get("destino") == MAQUINA]
    if not fila:
        raise Para("el paquete con que corrió la A6000 (%s…) no está apuntado como «listas_exportadas» de esta acta en el registro "
                   "del lector de aquí: no se sabe de dónde salieron sus listas" % str(D.get("paquete_sha256"))[:16])
    if generado is not None:                                          # RONDA 22 (m-2)
        cruza_exportado(eb, D, filas_registro, esperado, generado)
    F = D.get("ficheros") or {}
    if sorted(F) != sorted(n for n, _ in ms):
        raise Para("los ficheros del tar (%d) no son los de DEVOLUCION.json (%d)" % (len(ms), len(F)))
    logs = set(D.get("registros_bucle") or [])
    destinos = {}
    for n, b in ms:
        if _sha_b(b) != F[n]:
            raise Para("%s no tiene el sha de DEVOLUCION.json" % n)
        p = n.split("/")
        if n in logs and len(p) == 1 and p[0].startswith("bucle_a6000_") and p[0].endswith(".log"):
            destinos[n] = os.path.join(raiz, "devuelto_a6000", p[0])
        elif len(p) >= 3 and p[0] in bancos and p[1] == SUB:
            destinos[n] = os.path.join(bancos[p[0]], *p[1:])
        else:
            raise Para("%s no es de rva_K/%s/ de un banco de la A6000 del acta ni un registro del bucle" % (n, SUB))
    ya = sorted({os.path.join(bancos[n.split("/")[0]], SUB) for n in destinos if n.split("/")[0] in bancos
                 if os.path.exists(os.path.join(bancos[n.split("/")[0]], SUB))})
    if ya:
        raise Para("ya existe %s: lo devuelto no se mezcla con nada" % ya[:3])
    for n, b in ms:
        d = destinos[n]
        if os.path.exists(d):
            raise Para("%s ya existe: no se pisa" % d)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        with open(d, "wb") as fo:
            fo.write(b)
        os.chmod(d, 0o444)
    r = dict(hora=hora(), evento="devolucion_a6000", tar=os.path.abspath(tar), tar_sha256=tar_sha, n_ficheros=len(ms),
             paquete_sha256=D.get("paquete_sha256"), acta_sha256=esperado.get("acta_sha256"), bancos=sorted({n.split("/")[0] for n in destinos
                                                                                                             if n.split("/")[0] in bancos}),
             registros_bucle=sorted(logs), exportado_cruzado=generado is not None)
    with open(registro_dev, "a") as f:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="orden", required=True)
    p = sp.add_parser("empaqueta"); p.add_argument("--acta", required=True); p.add_argument("--acta-sha", required=True)
    p.add_argument("--etiqueta", action="append", required=True); p.add_argument("--salida", required=True)
    p = sp.add_parser("recibe"); p.add_argument("--acta", required=True); p.add_argument("--acta-sha", required=True)
    p.add_argument("--tar", required=True); p.add_argument("--tar-sha", required=True); p.add_argument("--es-prueba", action="store_true")
    a = ap.parse_args()
    try:
        try:
            A = AC.lee(a.acta, a.acta_sha)
        except AC.Rechazo as e:
            raise Para("acta: %s" % e)
        if (A["tipo"] == "prueba") != bool(getattr(a, "es_prueba", False) or (a.orden == "empaqueta" and A["tipo"] == "prueba")):
            raise Para("un acta de tipo «prueba» sólo con --es-prueba; ésta es de %s" % A["tipo"])
        raiz = os.path.dirname(AC.ab(A, A["rt"])); B = bancos_a6000(A)
        if not B:
            raise Para("el acta no tiene bancos de la A6000")
        if a.orden == "empaqueta":
            mp = AC.comprueba_python_anfitrion(A, MAQUINA)                 # RONDA 22 (m-6)
            if mp:
                raise Para("; ".join(mp))
            if not AC.importado(A):
                raise Para("aquí no hay un paquete importado: se empaqueta en la A6000, tras su bucle")
            AC.conjunto(A)
            G = A["_generado"]
            logs = [os.path.join(raiz, "bucle_%s_%s.log" % (MAQUINA, et)) for et in a.etiqueta]
            ex = os.path.join(AC.dir_gen(A), "EXPORTADO.json")              # RONDA 22 (m-2): el paquete con que corrió
            if _sha(ex) != G["sha256"]:
                raise Para("EXPORTADO.json cambió desde que se comprobó")
            s, D = empaqueta_arbol(raiz, B, logs, dict(acta_sha256=A["_sha"], paquete_sha256=G["sha256"], generado_sha256=G["generado_sha256"],
                                                       conjunto_maquina_sha256=AC.sha_entradas(AC.conjunto(A).values())), a.salida,
                                   exportado=ex)
            print(json.dumps(dict(tar=os.path.abspath(a.salida), tar_sha256=s, n_ficheros=D["n_ficheros"], bancos=D["bancos"],
                                  paquete_sha256=G["sha256"]), ensure_ascii=False))
        else:
            if AC.importado(A):
                raise Para("aquí el conjunto es un paquete importado: se recibe en la máquina de D4 (%s), no en la A6000" % AC.MAQUINA_D4)
            AC.conjunto(A)
            reg = AC.ab(A, ((A.get("muestra") or {}).get("d4") or {}).get("registro_prueba")) if A["tipo"] == "prueba" and \
                ((A.get("muestra") or {}).get("d4") or {}).get("registro_prueba") else AC.registro_lector(A)
            filas = []
            if os.path.isfile(reg):
                for l in open(reg, errors="replace"):
                    try:
                        filas.append(json.loads(l))
                    except ValueError:
                        pass
            ent, lot, lis = AC.paquete_de_maquina(A, MAQUINA)              # RONDA 22 (m-2): lo de la A6000 generado AQUÍ
            gen = dict(lotes=A["_generado"]["lotes"], listas=A["_generado"]["listas"], entradas_a6000_sha256=AC.sha_entradas(ent))
            r = recibe_arbol(a.tar, a.tar_sha, raiz, B, dict(acta_sha256=A["_sha"], generado_sha256=A["_generado"]["sha256"]), filas,
                             os.path.join(raiz, "devoluciones_a6000.jsonl"), generado=gen)
            print(json.dumps(r, ensure_ascii=False))
    except Para as e:
        sys.exit("devuelve_a6000: PARA · %s" % e)


if __name__ == "__main__":
    main()
