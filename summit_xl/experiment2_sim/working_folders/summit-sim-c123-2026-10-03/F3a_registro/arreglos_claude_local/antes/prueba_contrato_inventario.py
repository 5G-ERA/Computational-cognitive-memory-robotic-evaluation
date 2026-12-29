#!/usr/bin/env python3
"""H9: contrato compartido, ancla independiente y denominador íntegro; sólo estímulos sintéticos."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D)); sys.path.insert(0,str(D.parent/'F3a_maquinaria'))
import inventario as I
import registro_frontera as rf
import valida_registro as vr

PAR={'PH-15':{'terminales_extra':[]},'PH-21':{'max_reintentos':0}}

class Inventario(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=str(D)); self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
        self.inv=I.congela(['e1','e2'],'salida',['PRUEBA_CAUSA'],'real','FUENTE_SINTETICA','FIRMA_SINTETICA',aprobado=True)
        self.ancla=self.inv['inventory_sha256']
        self.m=self.d/'mapeo.py'; self.m.write_text('def verifica(crudo, contexto):\n    return [] # DOBLE INERTE DE PRUEBA\n')
        self.kw=dict(modo='real',parametros=PAR,ruta_mapeo=self.m,
                     sha256_mapeo_esperado=hashlib.sha256(self.m.read_bytes()).hexdigest(),
                     procedencia_mapeo='DOBLE_SINTETICO',sha256_inventario_esperado=self.ancla)

    def lineas(self,e='e1',terminal=True):
        p=self.d/(e+str(len(list(self.d.iterdir())))+'.jsonl')
        with rf.Registro(p,episodio_id=e,condicion='C1',release_condicion='DOBLE_SINTETICO',
                         release_versions={'sintetica':'v'},modo='real',parametros=PAR) as r:
            if terminal: r.guarda_terminal(e+'/salida','TIMEOUT')
        return p.read_text().split('\n')[:-1]

    def terminales(self,inv):
        return [{'opportunity_id':o['opportunity_id'],'episode_id':e['episode_id'],
                 'terminal_status':'TIMEOUT','inventory_sha256':inv['inventory_sha256']}
                for e in inv['episodes'] for o in e['opportunities']]

    def test_original_aprobado_anclado(self):
        self.assertTrue(I.reconcilia(self.inv,self.terminales(self.inv),self.ancla)['pasa'])
        resultados=[vr.valida(self.lineas(e),inventario=self.inv,**self.kw) for e in ('e1','e2')]
        for inf in resultados: self.assertEqual(inf.veredicto,'PASA',inf.como_dict())
        self.assertEqual(vr.reconcilia_conjunto(self.inv,resultados,sha256_inventario_esperado=self.ancla).veredicto,'PASA')

    def test_recorte_rehash_no_elude_ancla(self):
        inv=copy.deepcopy(self.inv); inv['episodes'].pop(); inv['n_opportunities']=1; inv['inventory_sha256']=I.huella(inv)
        with self.assertRaises(I.InventarioInvalido): I.reconcilia(inv,self.terminales(inv),self.ancla)
        with self.assertRaises(I.FaltaPuerta): I.reconcilia(inv,self.terminales(inv))
        inf=vr.valida(self.lineas(),inventario=inv,**self.kw)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')

    def test_sin_ancla_aunque_autohash_correcto(self):
        kw=dict(self.kw,sha256_inventario_esperado=None)
        inf=vr.valida(self.lineas(),inventario=self.inv,**kw)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')
        self.assertIn('PH-23',' '.join(inf.faltan))

    def test_vacio_cero_sin_aprobacion(self):
        for campo,valor in [('episodes',[]),('approved',None),('signature',None),('n_opportunities',0)]:
            inv=copy.deepcopy(self.inv); inv[campo]=valor; inv['inventory_sha256']=I.huella(inv)
            inf=vr.valida(self.lineas(terminal=False),inventario=inv,**dict(self.kw,sha256_inventario_esperado=inv['inventory_sha256']))
            self.assertEqual(inf.veredicto,'NO EVALUABLE',(campo,inf.como_dict()))
            with self.assertRaises((I.FaltaPuerta,I.InventarioInvalido)):
                I.reconcilia(inv,[],inv['inventory_sha256'])
        inv=copy.deepcopy(self.inv)
        inv['episodes'][0]['opportunities']=[]; inv['n_opportunities']=1; inv['inventory_sha256']=I.huella(inv)
        self.assertEqual(vr.valida(self.lineas(),inventario=inv,**self.kw).veredicto,'NO EVALUABLE')

    def test_contraejemplo_lista_legacy_cero(self):
        inf=vr.valida(self.lineas(terminal=False),inventario=('e1',[]),**self.kw)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')

    def test_perdida_episodio_y_duplicados_conjunto(self):
        inf=vr.valida(self.lineas(),inventario=self.inv,**self.kw)
        for lista in ([inf],[inf,inf]):
            self.assertEqual(vr.reconcilia_conjunto(self.inv,lista,sha256_inventario_esperado=self.ancla).veredicto,'NO PASA')
        self.assertFalse(I.reconcilia(self.inv,self.terminales(self.inv)[:1],self.ancla)['pasa'])

    def test_cabecera_cierre_no_suplen_terminal(self):
        inf=vr.valida(self.lineas(terminal=False),inventario=self.inv,**self.kw)
        self.assertEqual(inf.veredicto,'NO PASA')

    def test_lector_compartido_y_cli(self):
        inv=self.d/'i.json'; inv.write_text(json.dumps(self.inv))
        self.assertEqual(vr.lee_inventario(inv),I.carga(inv))
        p=self.d/'r.jsonl'; p.write_text('\n'.join(self.lineas())+'\n')
        par=self.d/'p.json'; par.write_text(json.dumps(PAR))
        args=[sys.executable,'-B',str(D/'valida_registro.py'),'--modo','real','--parametros',str(par),
              '--inventario',str(inv),'--mapeo',str(self.m),'--sha256-mapeo',self.kw['sha256_mapeo_esperado'],
              '--procedencia-mapeo','DOBLE_SINTETICO',str(p)]
        sin=subprocess.run(args,capture_output=True,text=True)
        self.assertEqual(sin.returncode,2,sin.stdout+sin.stderr)
        con=subprocess.run(args+['--sha256-inventario',self.ancla],capture_output=True,text=True)
        self.assertEqual(con.returncode,1,con.stdout+con.stderr) # Falta e2 en el conjunto.

if __name__=='__main__': unittest.main(verbosity=2)
