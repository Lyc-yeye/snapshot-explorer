"""Exercise real Tk widgets and all plot modes without credentials."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import numpy as np
from app import App

def run(app):
    app.update()
    app.set_language('en');app.update()
    assert app.tabs.tab(app.browser,'text')=='Snapshots & catalogs'
    assert 'Official' in app.run_info.get() and not any('\u4e00'<=c<='\u9fff' for c in app.run_info.get())
    assert 'English guide' in app.about_text.get('1.0','end')
    assert 'Load a local file' in app.plot_info.get()
    app.set_language('zh');app.update()
    assert app.tabs.tab(app.browser,'text')=='快照与目录'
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
        credentials=Path(tmp)/'fake-local.txt'
        credentials.write_text('API key: \n\n[EAGLE]\n用户名: fake-user\n密码: fake-test-password\n',encoding='utf8')
        with patch('app.filedialog.askopenfilename',return_value=str(credentials)):app.load_credentials()
        assert app.key.get()=='' and app.eagleuser.get()=='fake-user'
        app.clear_credentials()
        credentials.write_text('Username: fake-english-user\nPassword: fake-test-password\n',encoding='utf8')
        with patch('app.filedialog.askopenfilename',return_value=str(credentials)):app.load_credentials()
        assert app.eagleuser.get()=='fake-english-user'
        app.clear_credentials()
        path=Path(tmp)/'plot.png';app.figure.savefig(path);assert path.stat().st_size>1000
        import h5py
        from core import load_table
        path=Path(tmp)/'test.hdf5'
        with h5py.File(path,'w') as f:f['galaxy_data/sfr']=[0.,1.,2.]
        assert load_table(path)['galaxy_data/sfr'].tolist()==[0.,1.,2.]
        import requests.certs
        assert Path(requests.certs.where()).is_file()
        from openpyxl import load_workbook
        assert callable(load_workbook)
        # The figure is synthetic validation data, never presented as a result.
        app.set_columns({'mass':10.**np.repeat([8.1,8.4,8.7],10),'sfr':10.**np.linspace(-1,1,30)},
                        {'source':'local catalog','file':'Synthetic validation only'})
        app.volume.insert(0,'1000');app.complete.set(True)
        app.overlays=[{'data':{'x':np.array([8.1,8.4]),'y':np.array([-.6,0.]),'err':np.array([.1,.2]),'study':np.array(['A','B'])},
                       'label':'Synthetic observations','mapping':{'x':'x','y':'y','yerr_lo':'err','yerr_hi':'err','group':'study'},'source':{'file':'synthetic'},'color':'C1','marker':'o'}]
        with patch('app.messagebox.showerror',side_effect=lambda *a:errors.append(a)):
            for kind in ['SFMS','SFRF','Mass function']:
                app.kind.set(kind)
                if kind!='SFMS':app.overlays=[]
                app.draw();app.update()
                assert app.science_result is not None
                app.figure.savefig(Path(tmp)/(kind.replace(' ','_')+'.png'))
            app.kind.set('SFMS');app.draw()
            csv_path=Path(tmp)/'statistics.csv'
            with patch('app.filedialog.asksaveasfilename',return_value=str(csv_path)):app.export_science()
            assert csv_path.exists() and csv_path.with_suffix('.source.json').exists()
        assert not errors,errors
    print('GUI smoke passed: snapshot selection, all plots, log masks, PNG export.')


if __name__=='__main__':
    app=App()
    try:run(app)
    finally:app.destroy()
