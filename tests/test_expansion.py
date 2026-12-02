import io
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import numpy as np
import requests
import h5py
import core
from science import sfms,density_function
from observations import transform,draw_overlay
from matplotlib.figure import Figure


class ExpansionTests(unittest.TestCase):
    def test_bulk_tng_uses_fields_not_objects(self):
        def hdf(name,data):
            buf=io.BytesIO()
            with h5py.File(buf,'w') as f:f['Subhalo/'+name]=data
            return buf.getvalue()
        mass=np.zeros((3,6));mass[:,4]=[1,2,3]
        responses=['<tr><td>side length of simulation box [ckpc/h]</td><td>75000</td></tr><tr><td>hubble constant little h</td><td>0.5</td></tr>',
                   hdf('SubhaloMassType',mass),hdf('SubhaloSFR',[0,1,2]),hdf('SubhaloFlag',[1,0,1])]
        with patch('core.request',side_effect=responses) as get:
            columns,meta=core.tng_columns('TNG100-1',99,'fake-test-key',['stellar_mass_Msun','sfr_Msun_per_yr'])
            self.assertEqual(get.call_count,4)
            self.assertEqual(columns['subhalo_id'].tolist(),[0,2])
            self.assertEqual(columns['stellar_mass_Msun'].tolist(),[2e10,6e10])
            self.assertEqual(columns['sfr_Msun_per_yr'].tolist(),[0,2])
            self.assertEqual(meta['volume_cMpc3'],150**3)
            self.assertTrue(meta['complete'])

    def test_empty_error_and_cancel(self):
        cancel=threading.Event();cancel.set()
        with self.assertRaises(core.Cancelled):core.request('https://example.invalid',cancel=cancel)
        with patch('core.requests.get',side_effect=requests.Timeout):
            with self.assertRaisesRegex(core.ServiceError,'连接失败'):core.request('https://example.invalid')
        for code in [401,403,429,500,302]:
            response=MagicMock();response.status_code=code;response.ok=False
            with patch('core.requests.get',return_value=response):
                with self.assertRaises(core.ServiceError):core.request('https://example.invalid')
        empty='#OK\n#COLUMN 1 name=GalaxyID JDBC_TYPE=-5 JDBC_TYPENAME=bigint\n#GalaxyID\n'
        self.assertEqual(core.parse_eagle(empty),[])
        self.assertEqual(core.parse_eagle(empty+'9007199254740993\n')[0]['GalaxyID'],9007199254740993)
        with self.assertRaises(core.ServiceError):core.parse_eagle(empty+'#ERROR query failed\n')
        self.assertNotIn('TOP',core.eagle_sql('RefL0100N1504',28,5,full=True))

    def test_cancel_during_transfer(self):
        event=threading.Event()
        response=MagicMock(status_code=200,ok=True,headers={})
        def chunks(*args):
            yield b'part 1';event.set();yield b'part 2'
        response.iter_content.side_effect=chunks
        with patch('core.requests.get',return_value=response):
            with self.assertRaises(core.Cancelled):core.request('https://example.invalid',cancel=event)

    def test_official_download_redirect_drops_api_key(self):
        redirect=MagicMock(status_code=302,headers={'Location':'https://data-eu.tng-project.org/file/groupcat/test/?token=fake-signed-url'})
        payload=MagicMock(status_code=200,ok=True,headers={})
        payload.iter_content.return_value=[b'example']
        with patch('core.requests.get',side_effect=[redirect,payload]) as get:
            value=core.request('https://www.tng-project.org/api/test/',headers={'api-key':'fake-test-key'},binary=True)
            self.assertEqual(value,b'example')
            self.assertIsNone(get.call_args_list[1].kwargs['headers'])
            self.assertIsNone(get.call_args_list[1].kwargs['auth'])
        redirect.headers={'Location':'https://evil.example/file/?token=fake'}
        with patch('core.requests.get',return_value=redirect):
            with self.assertRaises(core.ServiceError):core.request('https://www.tng-project.org/api/test/',headers={'api-key':'fake'})

    def test_statistics_have_known_answers(self):
        values=10.**np.array([0.1,0.2,0.7,0.8])
        result,removed=density_function(values,100,width=.5,complete=True)
        np.testing.assert_allclose(result['phi'],[.04,.04])
        self.assertEqual(result['count'].sum(),4);self.assertEqual(removed,0)
        with self.assertRaises(ValueError):density_function(values,100,complete=False)
        with self.assertRaises(ValueError):density_function(values,0,complete=True)
        result,removed=sfms([1e9]*5,[1,10,100,1000,10000],min_count=5)
        np.testing.assert_allclose(result['median_logSFR'],[2.])
        self.assertEqual(result['count'].tolist(),[5])
        self.assertEqual(removed,0)

    def test_excel_import_and_overlay_errors(self):
        # Tiny XLSX fixture, written as OOXML without running Excel or formulas.
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'observation.xlsx'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
                z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
                z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Observed" sheetId="1" r:id="rId1"/></sheets></workbook>')
                z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
                z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>mass</t></is></c><c r="B1" t="inlineStr"><is><t>sfr</t></is></c><c r="C1" t="inlineStr"><is><t>label</t></is></c></row><row r="2"><c r="A2"><v>100</v></c><c r="B2"><v>10</v></c><c r="C2" t="inlineStr"><is><t>Study A</t></is></c></row></sheetData></worksheet>')
            self.assertEqual(core.excel_sheets(path),['Observed'])
            data=core.load_table(path,'Observed',True)
            self.assertEqual(data['label'].tolist(),['Study A'])
            np.testing.assert_allclose(data['mass'],[100.])
            ax=Figure().add_subplot()
            count,dropped=draw_overlay(ax,{'data':data,'label':'Observation','mapping':{'x':'mass','y':'sfr','group':'label'}})
            self.assertEqual((count,dropped),(1,0))
        center,lo,hi=transform([100.],[10.],[20.],'linear to log10')
        np.testing.assert_allclose(center,[2.]);np.testing.assert_allclose(lo,[2-np.log10(90)])
        np.testing.assert_allclose(hi,[np.log10(120)-2])
        _,lo,hi=transform([100.],[10.],None,'linear to log10')
        np.testing.assert_allclose(lo,[2-np.log10(90)])
        np.testing.assert_allclose(hi,[np.log10(110)-2])
        with self.assertRaises(ValueError):transform([1.],[-1.],None)
