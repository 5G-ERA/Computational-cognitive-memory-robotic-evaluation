#!/usr/bin/env python3
"""H9: contrato compartido, ancla independiente y denominador íntegro; sólo estímulos sintéticos.

3-oct (revisión del Claude local): en real también son obligatorias el ancla de cada cadena (R-B) y el manifiesto de
condiciones programadas con su hash (R-C); los terminales van en el vocabulario único (M-B). Las pruebas antiguas que
no las pasaban se adaptaron para dárselas; los casos SIN ellas están en prueba_arreglos_claude_local.py.
"""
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
        self.man=I.congela_manifiesto(['C1'],self.inv,'real','FUENTE_SINTETICA','FIRMA_SINTETICA',aprobado=True)
        self.ancla_man=self.man['manifest_sha256']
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

    def valida(self,lineas,**kw):
        """Ancla PH-23 de la cadena: el último hash, recibido «aparte» (aquí, tomado al escribir)."""
        kw=dict(self.kw,**kw)
        kw.setdefault('ancla',json.loads(lineas[-1])['hash'] if lineas else None)
        return vr.valida(lineas,**kw)

    def conjunto(self,informes,**kw):
        kw=dict(dict(sha256_inventario_esperado=self.ancla,manifiesto=self.man,sha256_manifiesto_esperado=self.ancla_man),**kw)
        return vr.reconcilia_conjunto(self.inv,informes,**kw)

    def terminales(self,inv):
        return [{'boundary_id':o['opportunity_id'],'episode_id':e['episode_id'],
                 'terminal_record':'TIMEOUT','inventory_sha256':inv['inventory_sha256']}
                for e in inv['episodes'] for o in e['opportunities']]

    def test_original_aprobado_anclado(self):
        self.assertTrue(I.reconcilia(self.inv,self.terminales(self.inv),self.ancla)['pasa'])
        resultados=[self.valida(self.lineas(e),inventario=self.inv) for e in ('e1','e2')]
        for inf in resultados: self.assertEqual(inf.veredicto,'PASA',inf.como_dict())
        self.assertEqual(self.conjunto(resultados).veredicto,'PASA')

    def test_recorte_rehash_no_elude_ancla(self):
        inv=copy.deepcopy(self.inv); inv['episodes'].pop(); inv['n_opportunities']=1; inv['inventory_sha256']=I.huella(inv)
        with self.assertRaises(I.InventarioInvalido): I.reconcilia(inv,self.terminales(inv),self.ancla)
        with self.assertRaises(I.FaltaPuerta): I.reconcilia(inv,self.terminales(inv))
        inf=self.valida(self.lineas(),inventario=inv)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')

    def test_sin_ancla_aunque_autohash_correcto(self):
        inf=self.valida(self.lineas(),inventario=self.inv,sha256_inventario_esperado=None)
        self.assertEqual(inf.veredicto,'NO EVALUABLE')
        self.assertIn('PH-23',' '.join(inf.faltan))

    def test_vacio_cero_sin_aprobacion(self):
        for campo,valor in [('episodes',[]),('approved',None),('signature',None),('n_opportunities',0)]:
            inv=copy.deepcopy(self.inv); inv[campo]=valor; inv['inventory_sha256']=I.huella(inv)
            inf=self.valida(self.lineas(terminal=False),inventario=inv,sha256_inventario_esperado=inv['inventory_sha256'])
            self.assertEqual(inf.veredicto,'NO EVALUABLE',(campo,inf.como_dict()))
            with self.assertRaises((I.FaltaPuerta,I.InventarioInvalido)):
                I.reconcilia(inv,[],inv['inventory_sha256'])
        inv=copy.deepcopy(self.inv)
        inv['episodes'][0]['opportunities']=[]; inv['n_opportunities']=1; inv['inventory_sha256']=I.huella(inv)
        self.assertEqual(self.valida(self.lineas(),inventario=inv).veredicto,'NO EVALUABLE')

    def test_contraejemplo_lista_legacy_cero(self):
        inf=self.valida(self.lineas(terminal=False),inventario=('e1',[]))
        self.assertEqual(inf.veredicto,'NO EVALUABLE')

    def test_perdida_episodio_y_duplicados_conjunto(self):
        inf=self.valida(self.lineas(),inventario=self.inv)
        for lista in ([inf],[inf,inf]):
            self.assertEqual(self.conjunto(lista).veredicto,'NO PASA')
        self.assertFalse(I.reconcilia(self.inv,self.terminales(self.inv)[:1],self.ancla)['pasa'])

    def test_cabecera_cierre_no_suplen_terminal(self):
        inf=self.valida(self.lineas(terminal=False),inventario=self.inv)
        self.assertEqual(inf.veredicto,'NO PASA')

    def test_lector_compartido_y_cli(self):
        inv=self.d/'i.json'; inv.write_text(json.dumps(self.inv))
        self.assertEqual(vr.lee_inventario(inv),I.carga(inv))
        man=self.d/'m.json'; man.write_text(json.dumps(self.man))
        lineas=self.lineas()
        p=self.d/'r.jsonl'; p.write_text('\n'.join(lineas)+'\n')
        par=self.d/'p.json'; par.write_text(json.dumps(PAR))
        args=[sys.executable,'-B',str(D/'valida_registro.py'),'--modo','real','--parametros',str(par),
              '--inventario',str(inv),'--mapeo',str(self.m),'--sha256-mapeo',self.kw['sha256_mapeo_esperado'],
              '--procedencia-mapeo','DOBLE_SINTETICO',str(p)]
        anclas=['--sha256-inventario',self.ancla,'--ancla',json.loads(lineas[-1])['hash'],
                '--manifiesto',str(man),'--sha256-manifiesto',self.ancla_man]
        sin=subprocess.run(args,capture_output=True,text=True)
        self.assertEqual(sin.returncode,2,sin.stdout+sin.stderr)
        con=subprocess.run(args+anclas,capture_output=True,text=True)
        self.assertEqual(con.returncode,1,con.stdout+con.stderr) # Falta e2 en el conjunto.
        sin_man=subprocess.run(args+anclas[:4],capture_output=True,text=True)
        self.assertEqual(sin_man.returncode,2,sin_man.stdout+sin_man.stderr) # R-C: real sin manifiesto.

if __name__=='__main__': unittest.main(verbosity=2)
