#!/usr/bin/env python3
"""Exploración de desarrollo (S1/S4 del plan C1–C3 sim): fronteras con parada, calendario sorteado y continuación.

8-oct-2026, sesión 38b068dc (Claude). Generaliza F5_recogida/ejecutor_natural.py (núcleo sin ROS; los puertos ROS van en
ejecutor_exploracion_ros.py) según el plan de desarrollo v1.1 aprobado (lote A: A1, A3, A5):
- Frontera = primera ocurrencia de cada fase (regla común de F3b, como F5) MIENTRAS NAVEGA Nav2, o frontera de
  CONTINUACIÓN tras una habilidad que termina sin acabar la corrida (o tras un Nav2 que acaba sin llegar a B).
  Durante una habilidad síncrona (guiado, retroceso) las fases que atraviesa se anotan, no abren frontera.
- En cada frontera: el robot se para (≥3 s) con el reinicio común (R1-3: costmaps, ciclo de Nav2 y 3 s de re-marcado,
  los puertos lo hacen), decide el CALENDARIO (calendario.sortea, HMAC de la semilla y el índice) y se ejecuta la
  habilidad sorteada con los realizadores congelados. Ninguna condición en el lazo.
- Fin: B alcanzado (Nav2 SUCCEEDED), 8 fronteras, tope de 300 s, parada de seguridad o PROTOCOL_INVALID.
- Registro: la cadena de custodia de F5 (Cadena, append-only con fsync); por frontera, E_source (los 19 campos
  aprobados, igual que F5) + extras v2 (A3) + sorteo + desenlace del realizador + intervalo de parada (para casar la
  verdad que graba M1/referencia.py, proceso aparte: el ejecutor nunca la ve, L16).
- Sin inventario por fase: las fronteras son dinámicas (A5). Se declara.
"""
import copy
import math
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
R = AQUI.parent
sys.path.insert(0, str(R / 'F5_recogida'))
from comun_f5 import lee, sha, carga_modulo                    # noqa: E402
from soporte_f5 import activa_rutas                            # noqa: E402
activa_rutas()
import hashlib                                                  # noqa: E402
import json                                                     # noqa: E402
import regla_comienzo as RC                                     # noqa: E402
from ejecutor_natural import canon, positivo, json_seguro, PuertaAbierta, ProtocoloInvalido   # noqa: E402  (las mismas clases que F5)
sys.path.insert(0, str(AQUI))
import calendario                                               # noqa: E402

VERSION = 'ejecutor_exploracion 0.2 (8-oct-2026; primera fase sólo con Nav2 navegando)'
FASES = ('aproximacion', 'pre_cruce', 'parcial', 'cruzado')
MAX_FRONTERAS = 8
CAUSAS_FIN = ('B_ALCANZADO', 'MAX_FRONTERAS', 'TIEMPO_EPISODIO', 'PARADA_SEGURIDAD', 'PROTOCOL_INVALID', 'CONTACTO')
SINCRONAS = ('guided_doorway_traversal', 'controlled_retreat')


def dentro(ruta):
    """Las escrituras de F5b sólo dentro de F5b_exploracion (la guarda de F5 es la misma, para F5_recogida)."""
    p = Path(ruta).resolve()
    if p != AQUI and AQUI not in p.parents:
        raise ValueError('escritura fuera de F5b: ' + str(p))
    return p


def escribe_json(ruta, obj):
    ruta = dentro(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(json_seguro(obj), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n')


class Cadena:
    """Custodia append-only con fsync (la de F5_recogida/ejecutor_natural.py, con la guarda de F5b)."""
    def __init__(self, ruta):
        self.f = dentro(ruta).open('x'); self.ultimo = 'genesis'; self.seq = 0

    def apunta(self, tipo, contenido):
        d = dict(seq=self.seq, prev_sha256=self.ultimo, tipo=tipo, contenido=json_seguro(contenido))
        bruto = (canon(d) + '\n').encode()
        self.f.write(bruto.decode()); self.f.flush(); os.fsync(self.f.fileno())
        self.ultimo = hashlib.sha256(bruto).hexdigest(); self.seq += 1
        return self.ultimo

    def close(self):
        self.f.close()


def prepara(episodio, config):
    """Preflight sin ROS. El episodio lo genera episodios_f5b.py (salida por la REGLA aprobada, inflación del plan)."""
    ep, cfg = copy.deepcopy(episodio), copy.deepcopy(config)
    obligatorias = {'id', 'particion', 'indice', 'semilla', 'salida', 'meta', 'inflacion', 'condicion',
                    'modo_recogida', 'tope_episodio_s', 'salida_dir'}
    if set(ep) != obligatorias:
        raise ProtocoloInvalido('campos del episodio de exploración: faltan %s; sobran %s'
                                % (sorted(obligatorias - set(ep)), sorted(set(ep) - obligatorias)))
    if ep['particion'] not in ('dev', 'maquinaria') or ep['condicion'] is not None or ep['modo_recogida'] != 'exploracion':
        raise ProtocoloInvalido('F5b: sólo dev o maquinaria, exploración, sin condición')
    if cfg.get('modo') not in ('real', 'prueba') or cfg.get('banco') != 'amcl':
        raise PuertaAbierta('F5b exige amcl y modo real/prueba explícito')
    dentro(ep['salida_dir'])
    plan, plan_sha = calendario.carga_plan()
    if not positivo(ep['tope_episodio_s']) or ep['tope_episodio_s'] > plan['limites_corrida']['tope_s']:
        raise PuertaAbierta('tope del episodio fuera del plan (≤ %s s)' % plan['limites_corrida']['tope_s'])
    for k in ('salida', 'meta'):
        if set(ep[k]) != {'x', 'y', 'yaw'} or any(isinstance(v, bool) or not isinstance(v, (float, int))
                                                  or not math.isfinite(v) for v in ep[k].values()):
            raise ProtocoloInvalido('pose inválida')
    inf = ep['inflacion']
    niveles = plan['inflacion']['niveles_inflation_radius_m']
    if not isinstance(inf, dict) or inf.get('inflation_radius') not in niveles \
            or inf.get('cost_scaling_factor') != plan['inflacion']['cost_scaling_factor']:
        raise ProtocoloInvalido('inflación fuera del plan de desarrollo')
    v = lee(R / 'decisiones/valores_provisionales.json')
    params = {k: x for k, x in v['PH-15']['PARAMS_FASE'].items() if not k.startswith('_')}
    if set(params) != {'aproximacion_m', 'pre_cruce_m', 'lateral_max_m', 'salida_m', 'cov_xy_max_m'} \
            or not all(map(positivo, params.values())):
        raise PuertaAbierta('PARAMS_FASE incompletos')
    ym = carga_modulo('yaml_f5b', R / 'c1/yaml_minimo.py')
    y = ym.carga(R / 'c1/robots.yaml')
    puerta = ym.seccion(y, 'summit', 'puerta')
    huella = tuple(float(x) for x in ym.seccion(y, 'summit')['huella'])
    geo = carga_modulo('geometria_f5b', R / 'c1/geometria.py')
    fichas_ruta = R / 'F7_paquete/capacidades_summit_v0.3.json'
    if sha(fichas_ruta) != v['PH-12']['capacidades_sha256']:
        raise PuertaAbierta('capacidades cambiadas')
    return dict(ep=ep, cfg=cfg, valores=v, params=params, geometria=geo, huella=huella, puerta=puerta,
                fichas=lee(fichas_ruta)['contenido'], fichas_ruta=str(fichas_ruta), fichas_sha256=sha(fichas_ruta),
                plan=plan, plan_sha256=plan_sha,
                cadena='fd7d33817e63b0d9b8ed6414854980289a488c1af7d601249d29cb4368a485e7')


class Ejecutor:
    """Núcleo sin ROS. Puertos (io): para_en_frontera() -> dict; realiza(habilidad, parametros, meta) -> dict (Nav2:
    estado EN_CURSO; síncronas: su terminal); congela() -> evidencia ahora; extras_v2(evidencia, fase) -> dict;
    detener(causa); finaliza() -> dict. Y el bucle principal llama a paso() y avisa con nav2_fin(estado)."""

    def __init__(self, p, puertos, reloj=time.monotonic, reloj_mono_ns=time.monotonic_ns):
        self.p, self.io, self.reloj, self.mono_ns = p, puertos, reloj, reloj_mono_ns
        self.ep = p['ep']
        self.inicio = reloj()
        self.causa, self.cerrado, self.codigo = None, False, 0
        self.vistas, self.cola, self.fronteras = set(), [], []
        self.atravesadas_en_habilidad, self.atravesadas_sin_dato = [], []
        self.en_habilidad = False
        self.navegando = True                      # la línea base de Nav2 ya va camino de B cuando se abre el detector
        self.historia_capacidades = []
        self.dir = dentro(self.ep['salida_dir'])
        self.dir.mkdir(parents=True, exist_ok=True)
        if any((self.dir / n).exists() for n in ('registro.jsonl', 'fronteras.jsonl', 'resumen.json')):
            raise ProtocoloInvalido('salida usada')
        self.reg = Cadena(self.dir / 'registro.jsonl')
        self.ff = (self.dir / 'fronteras.jsonl').open('x')
        self.sentido = RC.sentido_episodio(self.ep['salida'], self.ep['meta'], p['puerta'])
        escribe_json(self.dir / 'inicio_ejecutor.json', dict(
            episode_id=self.ep['id'], version=VERSION, inicio_mono_s=self.inicio, tope_episodio_s=self.ep['tope_episodio_s'],
            plan_desarrollo_sha256=p['plan_sha256'], calendario_sha256=sha(AQUI / 'calendario.py'),
            ejecutor_sha256=sha(Path(__file__)), inflacion=self.ep['inflacion']))

    # --- fronteras ---------------------------------------------------------------------------------------------
    def _fase(self, evidencia):
        return RC.fase_de(self.p['geometria'], evidencia, self.p['puerta'], self.p['huella'], self.sentido, self.p['params'])

    def detectar(self, evidencia):
        """Callback del detector en línea (regla común de comienzo): primera ocurrencia de cada fase."""
        if self.cerrado or self.causa:
            return
        pose = evidencia.get('pose_amcl')
        if pose is not None and any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                                    for v in pose):
            self.aborta('PROTOCOL_INVALID', 4)
            return
        fase, detalle = self._fase(evidencia)
        if fase not in FASES or fase in self.vistas:
            return
        self.vistas.add(fase)
        if self.en_habilidad or not self.navegando:
            # Sólo abre frontera la primera ocurrencia MIENTRAS Nav2 navega (diseño). Dentro de una habilidad síncrona o
            # con el robot parado (p. ej. la pose de AMCL tras la actualización sin movimiento) se anota y no abre:
            # dev-40 del piloto (8-oct) abrió así una primera fase junto a la continuación, con evidencia caducada.
            self.atravesadas_en_habilidad.append({'fase': fase, 'mono_ns': self.mono_ns(),
                                                  'sin_navegar': not self.en_habilidad})
            return
        self._encola(evidencia, fase, detalle, 'primera_fase')

    def _encola(self, evidencia, fase, detalle, tipo):
        if len(self.fronteras) + len(self.cola) >= MAX_FRONTERAS:
            return
        e = copy.deepcopy(evidencia)
        e.update(corte_mono_s=self.reloj(), corte_mono_ns=self.mono_ns(), puerta=copy.deepcopy(self.p['puerta']),
                 fase=fase, detalle_fase=detalle)
        v2 = self.io.extras_v2(e, fase, list(self.historia_capacidades))
        self.cola.append({'tipo': tipo, 'fase': fase, 'E_source': e, 'v2': v2})

    def continuacion(self, motivo):
        """Frontera de continuación: la evidencia de AHORA, con el robot ya parado por la habilidad o por Nav2."""
        if self.cerrado or self.causa:
            return
        if len(self.fronteras) + len(self.cola) >= MAX_FRONTERAS:
            self.aborta('MAX_FRONTERAS')
            return
        e = self.io.congela()
        if e.get('pose_amcl') is None:
            self.reg.apunta('aborto', {'motivo': 'continuación sin pose AMCL', 'tras': motivo,
                                       'pose_stamp': e.get('pose_stamp'), 'corte_sensor_s': e.get('corte_sensor_s')})
            self.aborta('PROTOCOL_INVALID', 4)
            return
        fase, detalle = self._fase(e)
        self.vistas.add(fase)
        self._encola(e, fase, detalle, 'continuacion:' + motivo)

    # --- bucle -------------------------------------------------------------------------------------------------
    def aborta(self, causa, codigo=0):
        if causa not in CAUSAS_FIN:
            raise ProtocoloInvalido('causa de fin no prevista: %s' % causa)
        if self.causa is None:
            self.causa = causa
            if causa != 'B_ALCANZADO':
                self.io.detener(causa)
        self.codigo = max(self.codigo, codigo)

    def limite(self):
        if not self.causa and self.reloj() - self.inicio >= self.ep['tope_episodio_s']:
            self.aborta('TIEMPO_EPISODIO')
        return self.causa is not None

    def nav2_fin(self, exito):
        """El objetivo de Nav2 en curso terminó solo: en B, fin; si no, frontera de continuación."""
        self.navegando = False
        if exito:
            self.aborta('B_ALCANZADO')
        else:
            self.continuacion('nav2_sin_B')

    def paso(self):
        if self.limite() or not self.cola:
            return
        b = self.cola.pop(0)
        k = len(self.fronteras)
        bid = '%s/%d' % (self.ep['id'], k)
        self.navegando = False                      # la parada de frontera cancela Nav2
        parada = self.io.para_en_frontera()
        if parada.get('error'):
            self.aborta('PROTOCOL_INVALID', 4)
            return
        sorteo = calendario.sortea(self.ep['semilla'], k, b['fase'], self.p['plan'])
        h_ev = self.reg.apunta('frontera', dict(boundary_id=bid, k=k, tipo=b['tipo'], fase=b['fase'],
                                                E_source=b['E_source'], v2=b['v2'], parada=parada, sorteo=sorteo))
        sincrona = sorteo['habilidad'] in SINCRONAS
        self.en_habilidad = sincrona
        self.historia_capacidades.append({'k': k, 'habilidad': sorteo['habilidad'], 'parametros': sorteo['parametros']})
        try:
            r = self.io.realiza(sorteo['habilidad'], copy.deepcopy(sorteo['parametros']), self.ep['meta'], bid)
        finally:
            self.en_habilidad = False
        fila = dict(boundary_id=bid, episode_id=self.ep['id'], k=k, tipo=b['tipo'], fase=b['fase'],
                    familia=sorteo['familia'], habilidad=sorteo['habilidad'], parametros=sorteo['parametros'],
                    sorteo_hmac=sorteo['sorteo']['hmac_sha256'], parada=parada, ejecucion=json_seguro(r),
                    evidencia_sha256=h_ev, atravesadas_en_habilidad=list(self.atravesadas_en_habilidad))
        self.atravesadas_en_habilidad = []
        self.reg.apunta('ejecucion', fila)
        self.ff.write(canon(fila) + '\n'); self.ff.flush(); os.fsync(self.ff.fileno())
        self.fronteras.append(fila)
        estado = (r or {}).get('estado')
        if str((r or {}).get('motivo', '')).startswith('SEGURIDAD') or estado == 'SEGURIDAD':
            self.aborta('PARADA_SEGURIDAD')
        elif estado == 'EN_CURSO':
            self.navegando = True
            return                                  # Nav2 sigue: la próxima frontera la abre la detección o nav2_fin
        elif estado in ('ERROR_INTERNO',) or (r or {}).get('motivo') == 'PROTOCOL_INVALID':
            self.aborta('PROTOCOL_INVALID', 4)
        else:
            self.continuacion('tras_' + sorteo['familia'])

    def finalizar(self, causa=None):
        if self.cerrado:
            return self.resumen
        if causa:
            self.aborta(causa)
        try:
            fin = self.io.finaliza()
        except Exception as e:                     # noqa: BLE001
            fin = {'estado': 'ERROR_INTERNO', 'error': repr(e)}
        if isinstance(fin, dict) and fin.get('estado') not in (None, 'COMPLETADO'):
            self.codigo = 5
        self.reg.close(); self.ff.close(); self.cerrado = True
        self.resumen = dict(episode_id=self.ep['id'], version=VERSION, codigo_salida=self.codigo, causa_fin=self.causa,
                            modo_recogida='exploracion', condicion=None, n_fronteras=len(self.fronteras),
                            fronteras_pendientes=len(self.cola), fases_vistas=sorted(self.vistas),
                            atravesadas_sin_dato=self.atravesadas_sin_dato, resultado_finalizacion=fin,
                            fronteras_sha256=sha(self.dir / 'fronteras.jsonl'), registro_ultimo_hash=self.reg.ultimo,
                            inflacion=self.ep['inflacion'], duracion_s=self.reloj() - self.inicio)
        escribe_json(self.dir / 'resumen.json', self.resumen)
        return self.resumen
