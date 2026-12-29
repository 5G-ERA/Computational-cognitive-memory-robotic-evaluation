#!/usr/bin/env python3
"""H3: núcleo puro sin PyYAML, sin ROS; catálogo y propuestas sintéticas."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import validador_v2 as V

class Validador(unittest.TestCase):
    def setUp(self):
        self.f={'version':'PRUEBA','habilidades':{'s':{'parametros':{'metros':{'min':0,'max':1}},
                'disponibilidad':'AVAILABLE','meta_roles':['progress']}}}
        self.p={'skill':'s','parameters':{'metros':0.5},'meta_role':'progress','capability_version':'PRUEBA'}

    def test_roles_y_rechazo_etiqueta_ajena(self):
        self.assertEqual(V.valida(self.p,self.f),[])
        for rol in ('ETIQUETA_AJENA',{},[],1,'observe'):
            self.p['meta_role']=rol
            self.assertIn('CAPABILITY_INELIGIBLE',V.valida(self.p,self.f))
        self.f['habilidades']['s']['meta_roles']=[]
        for rol in V.carga_r_meta():
            self.p['meta_role']=rol
            self.assertIn('CAPABILITY_INELIGIBLE',V.valida(self.p,self.f))

    def test_ausente_y_rango_y_version(self):
        self.p['parameters']={}
        self.assertIn('INVALID_PARAMETER_SCHEMA',V.valida(self.p,self.f))
        for v in (2,float('nan'),float('inf')):
            self.p['parameters']={'metros':v}
            self.assertIn('OUT_OF_RANGE_PARAMETER',V.valida(self.p,self.f))
        self.p['parameters']={'metros':False}
        self.assertIn('INVALID_PARAMETER_SCHEMA',V.valida(self.p,self.f))
        self.p.update(parameters={'metros':0.5},capability_version='OTRA')
        self.assertIn('VERSION_MISMATCH',V.valida(self.p,self.f))

    def test_lista_literal_hash_y_tamper(self):
        p=Path(V.__file__).with_name('r_meta_s14.json')
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),V.R_META_SHA256)
        fuente=p.parent.parent/'protocolo_v5.4.txt'
        self.assertEqual(fuente.read_text().splitlines()[394],'R_meta = { '+', '.join(json.loads(p.read_text()))+' }')
        with tempfile.TemporaryDirectory(dir=str(p.parent)) as d:
            falso=Path(d)/'r.json'; falso.write_text('[]')
            with self.assertRaises(ValueError): V.carga_r_meta(falso)

    def test_json_catalogo_sin_yaml(self):
        with tempfile.TemporaryDirectory(dir=str(Path(V.__file__).parent)) as d:
            p=Path(d)/'f.json'; p.write_text(json.dumps(self.f))
            self.assertEqual(V.carga_fichas(p),self.f)

if __name__=='__main__': unittest.main(verbosity=2)
