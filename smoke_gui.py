"""Exercise real Tk widgets and all plot modes without credentials."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import numpy as np
from app import App

def run(app):
    app.update()
    assert len(app.tree.get_children())==100
    app.target_z.delete(0,'end');app.target_z.insert(0,'0');app.find_nearest()
    assert app.tree.selection()==('99',)
    errors=[]
    with patch('app.messagebox.showerror',side_effect=lambda *a:errors.append(a)):
        app.set_columns({'mass':np.array([1.,2.,3.,0.]),'sfr':np.array([0.,1.,4.,2.])},{'source':'synthetic GUI test'})
        for kind in ['Scatter','Hexbin','Histogram X']:
            app.kind.set(kind)
            app.logx.set(True);app.logy.set(True)
            app.draw();app.update()
        # Histogram must not depend on the length or validity of Y.
        app.set_columns({'mass':np.array([1.,2.,3.]),'sfr':np.array([0.])},{'source':'synthetic histogram test'})
        app.kind.set('Histogram X');app.draw();app.update()
    assert not errors,errors
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'plot.png';app.figure.savefig(path);assert path.stat().st_size>1000
        import h5py
        from core import load_table
        path=Path(tmp)/'test.hdf5'
        with h5py.File(path,'w') as f:f['galaxy_data/sfr']=[0.,1.,2.]
        assert load_table(path)['galaxy_data/sfr'].tolist()==[0.,1.,2.]
        import requests.certs
        assert Path(requests.certs.where()).is_file()
    print('GUI smoke passed: snapshot selection, all plots, log masks, PNG export.')


if __name__=='__main__':
    app=App()
    try:run(app)
    finally:app.destroy()
