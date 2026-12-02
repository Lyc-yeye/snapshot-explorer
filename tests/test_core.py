import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import core


class CoreTests(unittest.TestCase):
    def test_metadata(self):
        catalog=json.loads((Path(__file__).resolve().parents[1]/'catalog.json').read_text(encoding='utf8'))
        for name,run in catalog.items():
            rows=run['snapshots']
            self.assertEqual(len(rows),len({r['snapshot'] for r in rows}))
            self.assertTrue(all(np.isfinite(r['redshift']) and r['redshift']>=0 for r in rows))
            self.assertTrue(all(a['redshift']>=b['redshift'] for a,b in zip(rows,rows[1:])))
        self.assertEqual(len(catalog['TNG100-1']['snapshots']),100)
        self.assertEqual(core.nearest(catalog['TNG100-1']['snapshots'],0)['snapshot'],99)
        with self.assertRaises(ValueError):core.nearest([],float('nan'))

    def test_auth_stays_on_official_https(self):
        for url in ['https://evil.example/api/','http://www.tng-project.org/api/',
                    'https://www.tng-project.org.evil.example/api/','https://www.tng-project.org/users/']:
            with self.assertRaises(ValueError):core.tng_get(url,'fake-test-key')
        for endpoint in ['http://virgodb.dur.ac.uk:8080/Eagle/', 'https://evil.example/Eagle/',
                         'https://a@virgodb.dur.ac.uk/Eagle/']:
            with self.assertRaises(ValueError):core.eagle_sample('RefL0100N1504',28,'u','p',10,endpoint)
        with patch('core.request',return_value='{"simulations": []}') as request:
            self.assertEqual(core.tng_get('', ' fake-test-key '),{'simulations':[]})
            self.assertEqual(request.call_args.kwargs['headers']['api-key'],'fake-test-key')

    def test_tng_sample_fields_and_provenance(self):
        with patch('core.tng_get',side_effect=[{'results':[{'id':1,'mass_log_msun':12.3}]},{'id':1,'mass_stars':3,'sfr':0}]) as get:
            rows,meta=core.tng_sample('TNG100-1',99,'fake',1)
            self.assertEqual(rows[0]['sfr'],0)
            self.assertEqual(rows[0]['mass_log_msun'],12.3)
            self.assertIn('NOT a complete',meta['selection'])
            self.assertNotIn('fake',json.dumps(meta))
            self.assertEqual(get.call_count,2)
        with self.assertRaises(ValueError):core.tng_sample('../bad',99,'fake',1)
        with self.assertRaises(ValueError):core.tng_sample('TNG100-1',99,'fake',501)

    def test_eagle_sql_and_parser(self):
        sql=core.eagle_sql('RefL0100N1504',28,100)
        self.assertIn('TOP 100',sql)
        with self.assertRaises(ValueError):core.eagle_sql('DROP TABLE',28,100)
        with self.assertRaises(ValueError):core.eagle_sql('RefL0100N1504',29,100)
        sample='#OK\n#QUERYTIMEOUT 60\n#QUERYTIME 0.1\n#COLUMN 1 name=MassType_Star JDBC_TYPE=7 JDBC_TYPENAME=real\n#COLUMN 2 name=StarFormationRate JDBC_TYPE=7 JDBC_TYPENAME=real\n#MassType_Star,StarFormationRate\n1000000,0\n'
        self.assertEqual(core.parse_eagle(sample),[{'MassType_Star':1e6,'StarFormationRate':0}])
        for bad in ['<html>Login</html>','#OK\n#ERROR timeout']:
            with self.assertRaises(ValueError):core.parse_eagle(bad)

    def test_plot_and_local_tables(self):
        cols={'mass':np.array([1,0,3,np.nan]),'sfr':np.array([0,2,4,5])}
        a,b,dropped=core.plot_arrays(cols,'mass','sfr',True,True)
        self.assertEqual(dropped,3);self.assertEqual(a.tolist(),[3])
        with self.assertRaises(ValueError):core.plot_arrays({'x':[1,2],'y':[1]},'x','y')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'example.csv';path.write_text('mass,sfr,label\n1,0,a\n2,3,b\n',encoding='utf8')
            parsed=core.load_table(path)
            self.assertNotIn('label',parsed);self.assertEqual(parsed['sfr'].tolist(),[0,3])
            import h5py
            path=Path(tmp)/'example.h5'
            with h5py.File(path,'w') as f:
                f['galaxy_data/sfr']=[0,1,2];f['halo_data/mass']=[3,4]
            parsed=core.load_table(path)
            self.assertIn('galaxy_data/sfr',parsed)
            with self.assertRaises(ValueError):core.plot_arrays(parsed,'galaxy_data/sfr','halo_data/mass')


if __name__=='__main__':unittest.main()
