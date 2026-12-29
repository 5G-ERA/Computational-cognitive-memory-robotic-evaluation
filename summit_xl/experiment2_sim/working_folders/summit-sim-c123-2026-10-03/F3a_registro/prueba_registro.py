#!/usr/bin/env python3
"""Regresiones de custodia v1. Sintéticas, sin ROS/red; no diseñan estructuras C2/C3.
La suite v0 está en correcciones_astra/antes: exigía la interpretación retirada.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import registro_frontera as rf
import valida_registro as vr
from contratos import Contrato, ContratoInvalido

PAR = {'prueba':True, 'PH-15':{'terminales_extra':[]}, 'PH-21':{'max_reintentos':0}}

class Custodia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(AQUI))
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)

    def construye(self, contenido='opaco\n\x00', condicion='C1', hic=None):
        p = self.d / ('r'+str(len(list(self.d.iterdir())))+'.jsonl')
        with rf.Registro(p, episodio_id='E', condicion=condicion, release_condicion='PRUEBA',
                         release_versions={'PRUEBA':'v'}, modo='prueba', parametros=PAR) as reg:
            if condicion != 'C1':
                reg.guarda_llm('B', 'petición\n', 'respuesta\n', {})
            c = reg.guarda_propuesta('B', 'cruda\n  / no JSON /\x00')
            ultima = json.loads(p.read_text().split('\n')[-2])
            self.assertEqual(ultima['tipo'], 'propuesta')
            self.assertEqual(ultima['contenido']['proposal'], c.proposal)
            self.assertEqual(ultima['hash'], c.hash)
            self.assertEqual(c.sellos, {})
            for etapa in rf.ETAPAS:
                c.empieza(etapa)
            reg.guarda_frontera(c, contenido)
            reg.guarda_terminal('B', 'VALID_DECISION')
            if hic:
                reg.guarda_hic(hic, 'PRUEBA')
        return p, p.read_text().split('\n')[:-1], reg.ultimo_hash

    def valida(self, lineas, **kw):
        return vr.valida(lineas, parametros=PAR, **kw)

    def muta(self, lineas, tipo, cambia, recadena=False):
        regs = [json.loads(x) for x in lineas]
        cambia(next(r for r in regs if r['tipo'] == tipo))
        if recadena:
            mapa, previo = {}, rf.GENESIS
            for n,r in enumerate(regs):
                viejo = r['hash']
                for k in ('ref_propuesta','ref_frontera'):
                    if r['contenido'].get(k) in mapa:
                        r['contenido'][k] = mapa[r['contenido'][k]]
                r.update(secuencia=n, hash_previo=previo)
                r['hash']=rf.hash_registro(r)
                mapa[viejo]=r['hash']; previo=r['hash']
        return [rf.canonico(x) for x in regs]

    def test_custodia_opaca_y_aviso_sin_interpretacion(self):
        for valor in ('sin forma', ['no','secciones'], 7, None, {'binding':{'selected_skill':'NR'}}):
            _, lineas, ancla = self.construye(valor)
            inf = self.valida(lineas, ancla=ancla)
            self.assertEqual(inf.veredicto, 'PASA', inf.como_dict())
            self.assertEqual(inf.resumen['interpretacion'], 'sin comprobar')
            self.assertTrue(any('sólo custodia' in x for x in inf.avisos))

    def test_llm_crudo_C2_C3(self):
        for c in ('C2','C3'):
            _, lineas, _ = self.construye(condicion=c)
            self.assertEqual(self.valida(lineas).veredicto,'PASA')
            bad = self.muta(lineas, 'llm', lambda r:r['contenido'].update(response='otra'), True)
            self.assertEqual(self.valida(bad).veredicto,'NO PASA')

    def test_mutacion_truncado_ancla(self):
        _, lineas, ancla = self.construye()
        bad = self.muta(lineas,'frontera',lambda r:r['contenido'].update(registro_ccm='otro'))
        self.assertEqual(self.valida(bad).veredicto,'NO PASA')
        self.assertEqual(self.valida(lineas[:-1]).veredicto,'NO PASA')
        nueva = self.muta(lineas,'terminal',lambda r:r['contenido'].update(physical_consequence='otra'),True)
        self.assertEqual(self.valida(nueva,ancla=ancla).veredicto,'NO PASA')

    def test_sellos_antes_propuesta_y_etapa_omitida(self):
        _, lineas, _ = self.construye()
        for cambio in (lambda r:r['contenido']['sellos_etapas'].update(validator=0),
                       lambda r:r['contenido']['sellos_etapas'].pop('validator'),
                       lambda r:r['contenido'].update(sello_custodia_ns=0)):
            inf=self.valida(self.muta(lineas,'frontera',cambio,True))
            self.assertEqual(inf.veredicto,'NO PASA',inf.como_dict())

    def test_terminales_diez_y_hic(self):
        self.assertEqual(len(rf.TERMINALES_P22),10)
        for h in rf.HIC:
            _, lineas,_=self.construye(hic=h)
            self.assertEqual(self.valida(lineas).veredicto,'NO PASA' if h=='HIC_cognitive' else 'PASA')
        _, lineas,_=self.construye()
        bad=self.muta(lineas,'terminal',lambda r:r['contenido'].update(terminal_record='NO_INVENTADO'),True)
        self.assertEqual(self.valida(bad).veredicto,'NO PASA')
        # Conservar la cadena no permite perder el terminal.
        regs=[json.loads(x) for x in lineas]
        regs=[x for x in regs if x['tipo']!='terminal']
        previo=rf.GENESIS
        for i,r in enumerate(regs):
            r.update(secuencia=i,hash_previo=previo)
            if r['tipo']=='cierre': r['contenido']['n_registros']=i
            r['hash']=rf.hash_registro(r); previo=r['hash']
        self.assertEqual(self.valida([rf.canonico(x) for x in regs]).veredicto,'NO PASA')

    def test_orden_escritor_y_custodia_ajena(self):
        p=self.d/'escritor.jsonl'
        with rf.Registro(p,episodio_id='E',condicion='C1',release_condicion='PRUEBA',
                         release_versions={'p':'v'},modo='prueba',parametros=PAR) as reg:
            c=reg.guarda_propuesta('B','texto')
            with self.assertRaises(RuntimeError): c.empieza('safety')
            with self.assertRaises(RuntimeError): reg.guarda_frontera(None,{})
            reg.guarda_frontera(c,'opaco')
            with self.assertRaises(RuntimeError): reg.guarda_frontera(c,'otra')
            with self.assertRaises(RuntimeError): reg.guarda_propuesta('B','reintento')
            reg.guarda_terminal('B','TIMEOUT')
            with self.assertRaises(RuntimeError): reg.guarda_terminal('B','TIMEOUT')

    def test_C1_NR_procede_de_C1(self):
        import runpy
        base = AQUI.parent / 'base'
        ruta = base/'ccm/c1_waffle.py'
        esperado = next(x.split()[0] for x in (base/'SHA256SUMS').read_text().splitlines()
                        if x.split()[1] == 'ccm/c1_waffle.py')
        self.assertEqual(hashlib.sha256(ruta.read_bytes()).hexdigest(),esperado)
        c1 = runpy.run_path(str(ruta))
        propuesta = c1['decide'](None,None)
        # No hay una clasificación alternativa NR en el registro: se conserva la de C1.
        self.assertEqual(propuesta['meta_role'], c1['NR'])
        _, lineas, _ = self.construye(propuesta)
        guardada=next(json.loads(x)['contenido']['registro_ccm'] for x in lineas if json.loads(x)['tipo']=='frontera')
        self.assertEqual(guardada,propuesta)
        self.assertFalse(hasattr(rf,'NR'))

    def test_NR_sin_clasificacion_del_registro(self):
        p=rf.normaliza_parametros({'PH-17':{'no_representados':{'C2':['binding.selected_skill']}}})
        self.assertEqual(p['PH-17']['no_representados']['C2'],['binding.selected_skill'])
        self.assertFalse(hasattr(rf,'HOJAS_COMUNES'))

    def test_mapeo_sintetico_fichero_hash_y_rechazo(self):
        # Adaptador inerte de prueba: no es un mapeo propuesto para C2/C3.
        p=self.d/'mapeo_prueba.py'
        p.write_text('def verifica(crudo, contexto):\n    return [] if crudo == "PRUEBA" else ["rechazo sintético"]\n')
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        _,lineas,_=self.construye('PRUEBA')
        kw=dict(ruta_mapeo=p,sha256_mapeo_esperado=h,procedencia_mapeo='PRUEBA')
        self.assertEqual(self.valida(lineas,**kw).veredicto,'PASA')
        bad=self.muta(lineas,'frontera',lambda r:r['contenido'].update(registro_ccm='OTRO'),True)
        self.assertEqual(self.valida(bad,**kw).veredicto,'NO PASA')
        p.write_text('raise RuntimeError("NO SE DEBE EJECUTAR")')
        inf=self.valida(lineas,**kw)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')
        self.assertIn('SHA-256',' '.join(inf.faltan))

    def test_real_sin_mapeo_no_evaluable(self):
        _,lineas,_=self.construye()
        inf=self.valida(lineas,modo='real')
        self.assertEqual(inf.veredicto,'NO EVALUABLE')
        self.assertIn('PH-17',' '.join(inf.faltan))

if __name__=='__main__': unittest.main(verbosity=2)
