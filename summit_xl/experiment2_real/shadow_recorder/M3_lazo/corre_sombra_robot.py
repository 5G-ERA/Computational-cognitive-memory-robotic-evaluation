#!/usr/bin/env python3
"""M3 · orquestador de UN episodio del lazo EN SOMBRA (4-nov-2026). DESCRIPTIVO · SOMBRA.

Un episodio por orden, operado a mano, para el host del Summit XL real (y para el humo en un banco propio en
loopback). Sin banco, sin M1/restauracion.py, sin M1/referencia.py y sin sorteo: no hay verdad del mundo; la pose la da
el AMCL del robot y la travesía la lleva otro (summit_ab_robusto.sh). Lo que hace:
  1. comprueba el entorno DDS (dominio = --dominio, cyclonedds, CYCLONEDDS_URI; 39 sólo en el robot, con la URI del
     contenedor nav-loc-navigation-1; 44/47 sólo atados a loopback); 40 y 41 vedados;
  2. crea la carpeta del episodio (nueva) y escribe EPISODIO.json (salida A, meta B de M1/marcas_17sep.txt, que son
     las del robot; inflación del robot, A9) y CONFIG.json (modo, canal_privado por seguridad/canal_privado.plan con
     instancia «sombra» y una base de marcador que no se lanza, capacidades congeladas v0.3 con su SHA-256, validador
     en modo «replay», decisor_llm, "sombra": true, sin pose_restaurada);
  3. lanza el nodo de seguridad y el ejecutor M3_lazo/lazo_sombra_ros.py con corre_f5.Procesos (cada uno en su propia
     sesión: start_new_session = setsid; salida a fichero), espera a que el ejecutor acabe y para la seguridad;
  4. escribe SOMBRA_EJECUCION.json (y TRAZA_ORQUESTADOR.json: lo que este proceso leyó bajo R).
Reutiliza sin copiar: corre_f5.Procesos (start/ready/execute/stop, señales por grupo) con un __init__ propio, porque el
anclado fija el entorno del banco (banco_v2.entorno: el XML de la estación, por enp6s0 con multicast, y el dominio de
dominio_banco, 41–44); corre_f5._nice; ejecutor_exploracion.dentro/escribe_json; corre_lazo_llm.PLAZO_DECISION_S.
para_instancia no se usa: no hay instancia de banco que parar.
La carpeta del episodio va bajo R/F5b_exploracion/corridas/ (por defecto corridas/sombra/<lote>/<id>/): la guarda del
corredor (ejecutor_exploracion.dentro) no deja escribir el registro fuera de F5b_exploracion, así que una --salida
fuera de ahí se rechaza aquí, antes de lanzar nada.

  /usr/bin/python3 -B corre_sombra_robot.py --lote L --id S01 --condicion C3 --dominio 39 [--extra extra.json] [--modo prueba]
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
R = AQUI.parent
_LEIDOS = set()


def _gancho(evento, args):
    if evento != 'open' or not args:
        return
    ruta, modo = args[0], (args[1] if len(args) > 1 else None)
    flags = args[2] if len(args) > 2 else 0
    if not isinstance(ruta, (str, bytes, os.PathLike)):
        return
    if isinstance(modo, str) and any(c in modo for c in 'wax+'):
        return
    if modo is None and isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
        return
    try:
        _LEIDOS.add(os.path.abspath(os.fsdecode(ruta)))
    except Exception:                                   # noqa: BLE001
        pass


sys.addaudithook(_gancho)
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(R / 'F5b_exploracion'))
import corre_lazo_llm as CLL                # noqa: E402  (carga corre_lazo → corre_f5b → corre_f5)
CF = CLL.CF
CO, EX = CF.CO, CF.EX
sys.path.insert(0, str(R / 'seguridad'))
import canal_privado as CP                  # noqa: E402

VERSION = 'corre_sombra_robot 0.1 (4-nov-2026)'
EJECUTOR = AQUI / 'lazo_sombra_ros.py'
INSTANCIA = 'sombra'
BASE_MARCADOR = ['sombra-sin-base']
PH13 = R / 'seguridad' / 'ph13_PH13_transcrito.json'
MARCAS = R / 'M1' / 'marcas_17sep.txt'
PUERTAS = R / 'M1' / 'puertas_m1.json'
CAPACIDADES = 'F7_paquete/capacidades_summit_v0.3.json'
SHA_V03_PH12 = 'd63ae0a9607bc8f5e0051ade5a4c26405c78ddd838e6386933047856fafece4f'   # = lazo_llm_ros.SHA_V03_PH12
INFLACION_ROBOT = {'inflation_radius': 1.5, 'cost_scaling_factor': 4.0}               # = lazo.POLITICA (A9)
TOPE_S = 300
DOMINIOS = {'39': 'robot real (host del Summit XL)', '44': 'humo en loopback', '47': 'humo en loopback'}
VEDADOS = {'40': 'banco v1 de gpuedge', '41': 'lote en vivo de gpuedge'}
CONTENEDOR_NAV2 = 'nav-loc-navigation-1'
CLAVES_EXTRA = ('decisor_llm', 'cobertura_informe', 'sombra_disparo')
CORRIDAS = CF.AQUI / 'corridas' / 'sombra'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ahora():
    return datetime.now().astimezone().isoformat(timespec='seconds')


class ProcesosSombra(CO.Procesos):
    """corre_f5.Procesos con el entorno del proceso (ya comprobado) en vez del del banco."""

    def __init__(self, env):
        self.env = dict(env)
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'
        self.logs = {}


def texto_uri(uri):
    if uri.startswith('file://'):
        return Path(uri[len('file://'):]).read_text()
    if uri.lstrip().startswith('<'):
        return uri
    return Path(uri).read_text()


def comprueba_entorno(dominio, env=None):
    """Falla cerrado. Devuelve un resumen (sin el contenido de la URI)."""
    env = dict(os.environ if env is None else env)
    d = str(dominio)
    if d in VEDADOS or d not in DOMINIOS:
        raise SystemExit('corre_sombra_robot: dominio %s no admitido (%s; vedados %s)' % (d, sorted(DOMINIOS), VEDADOS))
    if env.get('ROS_DOMAIN_ID') != d:
        raise SystemExit('corre_sombra_robot: ROS_DOMAIN_ID=%r y --dominio %s' % (env.get('ROS_DOMAIN_ID'), d))
    if env.get('RMW_IMPLEMENTATION') != 'rmw_cyclonedds_cpp':
        raise SystemExit('corre_sombra_robot: RMW_IMPLEMENTATION tiene que ser rmw_cyclonedds_cpp')
    uri = env.get('CYCLONEDDS_URI') or ''
    if not uri:
        raise SystemExit('corre_sombra_robot: falta CYCLONEDDS_URI')
    out ={'dominio': d, 'uso': DOMINIOS[d], 'uri_sha256': hashlib.sha256(uri.encode()).hexdigest()}
    if d == '39':
        if env.get('EXP2_SOMBRA_EN_ROBOT') != '1':
            raise SystemExit('corre_sombra_robot: el dominio 39 sólo desde sombra_en_robot.sh (EXP2_SOMBRA_EN_ROBOT=1)')
        try:
            r = subprocess.run(['docker', 'exec', CONTENEDOR_NAV2, 'printenv', 'CYCLONEDDS_URI'], capture_output=True,
                               text=True, timeout=20)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SystemExit('corre_sombra_robot: sin contenedor %s (¿no es el robot?): %r' % (CONTENEDOR_NAV2, exc))
        if r.returncode != 0 or r.stdout.strip() != uri.strip():
            raise SystemExit('corre_sombra_robot: la CYCLONEDDS_URI no es la del contenedor %s' % CONTENEDOR_NAV2)
        out['uri'] = 'la del contenedor %s' % CONTENEDOR_NAV2
    else:
        try:
            x = texto_uri(uri)
        except OSError as exc:
            raise SystemExit('corre_sombra_robot: CYCLONEDDS_URI ilegible: %r' % exc)
        lo = re.search(r'NetworkInterface[^>]*(name="lo"|address="127\.0\.0\.1")', x)
        if not lo or not re.search(r'<AllowMulticast>\s*false\s*</AllowMulticast>', x) or re.search(r'name="(en|eth|wl)', x):
            raise SystemExit('corre_sombra_robot: fuera del robot sólo en loopback (interfaz lo, sin multicast); '
                             'el cyclone_estacion.xml del banco de R va por enp6s0 con multicast')
        out['uri'] = 'loopback'
    return out


def marcas(ruta=MARCAS):
    out = {}
    for linea in Path(ruta).read_text().splitlines():
        p = linea.split()
        if len(p) >= 4:
            out[p[0]] = {'x': float(p[1]), 'y': float(p[2]), 'yaw': math.radians(float(p[3]))}
    return out


def semilla(lote, ident):
    return int(hashlib.sha256(('exp2-sombra|%s|%s' % (lote, ident)).encode()).hexdigest()[:15], 16)


def carpeta(lote, ident, salida=None):
    for x in (lote, ident):
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', x) or x.startswith('.'):
            raise SystemExit('corre_sombra_robot: lote e id con [A-Za-z0-9_.-]')
    d = Path(salida).expanduser() if salida else CORRIDAS / lote / ident
    try:
        d = EX.dentro(d)
    except ValueError as exc:
        raise SystemExit('corre_sombra_robot: %s (la guarda del corredor sólo deja escribir en F5b_exploracion)' % exc)
    return d


def prepara(a, d, extra):
    m = marcas()
    if a.desde not in m or a.hasta not in m:
        raise SystemExit('corre_sombra_robot: marcas %s/%s no están en %s' % (a.desde, a.hasta, MARCAS))
    if sha(R / CAPACIDADES) != SHA_V03_PH12:
        raise SystemExit('corre_sombra_robot: la ficha de capacidades no es la v0.3 aprobada (PH-12)')
    sobran = set(extra) - set(CLAVES_EXTRA)
    if sobran:
        raise SystemExit('corre_sombra_robot: claves de --extra no previstas: %s' % sorted(sobran))
    ep = {'id': a.id, 'particion': 'lazo', 'indice': 0, 'semilla': semilla(a.lote, a.id), 'salida': m[a.desde],
          'meta': m[a.hasta], 'inflacion': dict(INFLACION_ROBOT), 'condicion': a.condicion, 'modo_recogida': 'lazo',
          'tope_episodio_s': TOPE_S, 'salida_dir': str(d / 'salidas')}
    canal = CP.plan(list(BASE_MARCADOR), str(PH13), INSTANCIA)
    canal['seguridad'] = canal['seguridad'] + ['--registro', str(d / 'seguridad.jsonl')]
    dec = {'modo': 'prueba', 'memoria': 'memoria_1.json', 'transporte': str(d / 'transporte_llm.jsonl'),
           'registro': str(d / 'decisor_llm.jsonl')}
    dec.update(extra.get('decisor_llm') or {})
    cfg = {'modo': a.modo, 'banco': 'amcl', 'edad_pose_max_s': CO.lee(PUERTAS)['PH-09']['edad_pose_max_s'],
           'canal_privado': canal, 'sombra': True, 'sombra_traza': True, 'capacidades': CAPACIDADES,
           'capacidades_sha256': SHA_V03_PH12, 'modo_validador': 'replay', 'decisor_llm': dec}
    for k in ('cobertura_informe', 'sombra_disparo'):
        if k in extra:
            cfg[k] = extra[k]
    return ep, cfg


def lee_jsonl(ruta):
    p = Path(ruta)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.is_file() else []


def resumen_decision(d):
    filas = lee_jsonl(d / 'salidas' / 'fronteras.jsonl')
    return [{k: f.get(k) for k in ('boundary_id', 'k', 'fase', 'tipo', 'condicion', 'terminal', 'accion', 'habilidad',
                                   'parametros')} | {'ejecucion': (f.get('ejecucion') or {}).get('estado')} for f in filas]


def escribe_traza(destino):
    raiz = R.resolve()
    vistos = set(_LEIDOS) | {os.path.abspath(m.__file__) for m in list(sys.modules.values())
                             if isinstance(getattr(m, '__file__', None), str)}
    bajo_r = {}
    for p in sorted(vistos):
        try:
            rp = Path(p).resolve()
            rel = str(rp.relative_to(raiz))
        except (OSError, ValueError):
            continue
        if rp.is_file() and '__pycache__' not in rel and not rel.startswith('F5b_exploracion/corridas/'):
            bajo_r[rel] = sha(rp)
    Path(destino).write_text(json.dumps({'version': VERSION, 'R': str(raiz), 'bajo_R': bajo_r}, ensure_ascii=False, indent=1))


def corre(a):
    entorno = comprueba_entorno(a.dominio)
    extra = json.loads(Path(a.extra).read_text()) if a.extra else {}
    d = carpeta(a.lote, a.id, a.salida)
    if d.exists():
        raise SystemExit('corre_sombra_robot: %s ya existe (un episodio por orden, carpeta nueva)' % d)
    ep, cfg = prepara(a, d, extra)
    d.mkdir(parents=True)
    EX.escribe_json(d / 'EPISODIO.json', ep)
    EX.escribe_json(d / 'CONFIG.json', cfg)
    estado = {'etiqueta': 'SOMBRA · descriptivo (no es evidencia del Experimento 2 salvo que Renxi lo decida)',
              'version': VERSION, 'lote': a.lote, 'id': a.id, 'condicion': a.condicion, 'modo': a.modo,
              'entorno': entorno, 'carpeta': str(d), 'inicio': ahora(), 'nice': CO._nice(19),
              'huellas': {'EPISODIO.json': sha(d / 'EPISODIO.json'), 'CONFIG.json': sha(d / 'CONFIG.json'),
                          'lazo_sombra_ros.py': sha(EJECUTOR), 'corre_sombra_robot.py': sha(__file__)}}
    io = ProcesosSombra(os.environ)
    disparo = dict({'espera_max_s': 900.0}, **(cfg.get('sombra_disparo') or {}))
    plazo = float(disparo['espera_max_s']) + TOPE_S + CLL.PLAZO_DECISION_S + 240.0
    seg = None
    try:
        seg = io.start(cfg['canal_privado']['seguridad'], d / 'seguridad.log')
        io.ready(seg, d / 'seguridad.jsonl')               # el nodo creó su registro encadenado: arrancó
        estado['seguridad_lista'] = ahora()
        time.sleep(2.0)                                    # descubrimiento DDS antes del apretón de manos
        argv = [CO.PYTHON, '-B', str(EJECUTOR), '--episodio', str(d / 'EPISODIO.json'), '--config', str(d / 'CONFIG.json')]
        estado['ejecutor_argv'] = argv
        EX.escribe_json(d / 'SOMBRA_EJECUCION.json', estado)
        io.execute(argv, plazo, [seg], d / 'ejecutor.log')
        estado['estado'] = 'finalizada'
        estado['rc'] = 0
    except subprocess.CalledProcessError as exc:
        estado.update(estado='ejecutor_rc_%s' % exc.returncode, rc=exc.returncode)
    except (Exception, KeyboardInterrupt) as exc:          # noqa: BLE001
        estado.update(estado='fallo', error=CO._breve(exc))
        if isinstance(exc, KeyboardInterrupt):
            estado['interrumpido'] = True
    finally:
        if seg is not None:
            try:
                io.stop(seg)
                estado['seguridad_parada'] = ahora()
            except Exception as exc:                       # noqa: BLE001
                estado['error_parada_seguridad'] = CO._breve(exc)
        res = d / 'salidas' / 'resumen.json'
        if res.is_file():
            r = CO.lee(res)
            estado['resumen'] = {k: r.get(k) for k in ('codigo_salida', 'causa_fin', 'n_fronteras', 'fases_vistas',
                                                        'duracion_s', 'decidiendo_s', 'sombra', 'estado_sombra',
                                                        'resultado_finalizacion')}
            estado['resumen']['resultado_finalizacion'] = {k: (r.get('resultado_finalizacion') or {}).get(k)
                                                           for k in ('estado', 'estado_sombra', 'motivo')}
        estado['fronteras'] = resumen_decision(d)
        estado['fin'] = ahora()
        try:
            escribe_traza(d / 'TRAZA_ORQUESTADOR.json')
        except Exception as exc:                           # noqa: BLE001
            estado['error_traza'] = repr(exc)
        EX.escribe_json(d / 'SOMBRA_EJECUCION.json', estado)
    return estado


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--lote', required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--condicion', choices=('C2', 'C3'), required=True)
    ap.add_argument('--dominio', required=True, help='39 en el robot; 44 o 47 sólo en el humo en loopback')
    ap.add_argument('--extra', help='JSON: decisor_llm (modo, memoria, respuesta_prueba…), sombra_disparo, cobertura_informe')
    ap.add_argument('--modo', choices=('prueba', 'real'), default='prueba',
                    help='real: el ejecutor exige E1, E4 y la cobertura; lazo_sombra_ros.py no está anclado, así que no arranca')
    ap.add_argument('--salida', help='carpeta del episodio (dentro de R/F5b_exploracion); por defecto corridas/sombra/<lote>/<id>')
    ap.add_argument('--desde', default='A', help='marca de salida (M1/marcas_17sep.txt)')
    ap.add_argument('--hasta', default='B', help='marca de meta (M1/marcas_17sep.txt)')
    a = ap.parse_args()
    e = corre(a)
    print(json.dumps({k: e.get(k) for k in ('id', 'condicion', 'modo', 'estado', 'rc', 'resumen', 'fronteras', 'carpeta',
                                            'error')}, ensure_ascii=False, default=str))
    sys.exit(0 if e.get('estado') == 'finalizada' else 1)
