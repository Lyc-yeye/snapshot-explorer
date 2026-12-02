"""Snapshot Explorer: a local, native Windows scientific-data utility."""
import csv
import json
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import webbrowser

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from core import EAGLE_RUNS, tng_get, tng_sample, eagle_sample, load_table, plot_arrays, nearest

BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Snapshot Explorer · 宇宙学模拟查询与绘图')
        self.geometry('1180x790')
        self.minsize(960, 680)
        self.option_add('*Font', ('Microsoft YaHei UI', 10))
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TButton', padding=(10, 6))
        style.configure('Treeview', rowheight=27)
        self.catalog = json.loads((BASE/'catalog.json').read_text(encoding='utf8'))
        self.columns, self.provenance, self.pending = {}, {}, queue.Queue()
        self.busy = False
        self.status = tk.StringVar(value='离线模式：浏览公开快照表，或载入本地 catalog 绘图。')
        ttk.Label(self, text='Snapshot Explorer', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=20, pady=(15, 0))
        ttk.Label(self, text='TNG / Illustris  ·  EAGLE  ·  SIMBA     |     官方数据直连 · 本地分析').pack(anchor='w', padx=22, pady=(0, 10))
        tabs = ttk.Notebook(self)
        tabs.pack(fill='both', expand=True, padx=18)
        self.browser = ttk.Frame(tabs, padding=12)
        self.remote = ttk.Frame(tabs, padding=12)
        self.plotter = ttk.Frame(tabs, padding=12)
        self.about = ttk.Frame(tabs, padding=18)
        for frame, title in [(self.browser,'快照与目录'),(self.remote,'账号与在线查询'),(self.plotter,'绘图工作台'),(self.about,'数据来源与使用说明')]:
            tabs.add(frame, text=title)
        self.tabs = tabs
        self.build_browser()
        self.build_remote()
        self.build_plotter()
        self.build_about()
        ttk.Label(self, textvariable=self.status, wraplength=1100).pack(fill='x', padx=20, pady=10)
        self.after(100, self.poll)

    def combo(self, parent, values, width=25):
        result = ttk.Combobox(parent, values=values, state='readonly', width=width)
        if values: result.current(0)
        return result

    def build_browser(self):
        bar = ttk.Frame(self.browser)
        bar.pack(fill='x')
        ttk.Label(bar, text='模拟 / 分辨率').pack(side='left')
        self.run = self.combo(bar, list(self.catalog), 35)
        self.run.pack(side='left', padx=10)
        self.run.bind('<<ComboboxSelected>>', lambda e:self.show_run())
        ttk.Label(bar, text='目标 z').pack(side='left')
        self.target_z = ttk.Entry(bar, width=10)
        self.target_z.insert(0,'0')
        self.target_z.pack(side='left', padx=8)
        ttk.Button(bar, text='寻找最近快照', command=self.find_nearest).pack(side='left')
        self.run_info = tk.StringVar()
        ttk.Label(self.browser, textvariable=self.run_info, wraplength=1080).pack(fill='x', pady=12)
        container = ttk.Frame(self.browser)
        container.pack(fill='both', expand=True)
        fields = ('snapshot','redshift','age_gyr','lookback_gyr','gas','stars','bh','fof','subfind')
        self.tree = ttk.Treeview(container, columns=fields, show='headings', selectmode='browse')
        labels = ['Snapshot','Redshift z','Age [Gyr]','Lookback [Gyr]','Gas','Stars','BH','FoF','Subfind']
        for k,title in zip(fields,labels):
            self.tree.heading(k,text=title)
            self.tree.column(k,width=110,anchor='center')
        scroll = ttk.Scrollbar(container,orient='vertical',command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left',fill='both',expand=True)
        scroll.pack(side='right',fill='y')
        buttons = ttk.Frame(self.browser)
        buttons.pack(fill='x',pady=10)
        ttk.Button(buttons,text='打开官方 Catalog / 数据入口',command=self.open_catalog).pack(side='left')
        ttk.Button(buttons,text='打开官方粒子快照入口',command=self.open_snapshots).pack(side='left',padx=8)
        ttk.Button(buttons,text='导出快照表 CSV',command=self.export_snapshots).pack(side='left')
        self.show_run()

    def show_run(self):
        item = self.catalog[self.run.get()]
        self.rows = item['snapshots']
        self.run_info.set(item['note'] + '  |  来源：' + item['source'])
        self.tree.delete(*self.tree.get_children())
        for i,row in enumerate(self.rows):
            self.tree.insert('', 'end', iid=str(i), values=[row.get(k,'—') for k in self.tree['columns']])

    def find_nearest(self):
        try:
            found = nearest(self.rows,self.target_z.get())
            iid = str(self.rows.index(found))
            self.tree.selection_set(iid)
            self.tree.see(iid)
            self.status.set(f"最近快照 {found['snapshot']}，z={found['redshift']}；超出表格范围时返回边界快照。")
        except ValueError as e: messagebox.showerror('输入错误',str(e))

    def open_catalog(self): webbrowser.open(self.catalog[self.run.get()]['catalog_url'])
    def open_snapshots(self): webbrowser.open(self.catalog[self.run.get()]['snapshot_url'])

    def export_snapshots(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            try:
                fields = list(dict.fromkeys(k for row in self.rows for k in row))
                with open(path,'w',encoding='utf-8-sig',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(self.rows)
                self.status.set('快照表已导出。来源见程序说明页。')
            except OSError as e: messagebox.showerror('保存失败',str(e))

    def build_remote(self):
        ttk.Label(self.remote,text='凭据只在本机当前会话内使用；不保存密码、密钥或 cookie。关闭程序后重新输入。',wraplength=1000).pack(anchor='w',pady=(0,12))
        tng=ttk.LabelFrame(self.remote,text='IllustrisTNG / Illustris · 官方 API key',padding=12)
        tng.pack(fill='x',pady=5)
        self.key=ttk.Entry(tng,show='●',width=48)
        self.key.grid(row=0,column=1,sticky='w',padx=8)
        ttk.Label(tng,text='API key').grid(row=0,column=0)
        ttk.Button(tng,text='获取模拟列表',command=self.refresh_tng).grid(row=0,column=2)
        self.tngrun=self.combo(tng,[k for k,v in self.catalog.items() if v['family']=='TNG'],28)
        self.tngrun.grid(row=1,column=1,sticky='w',padx=8,pady=8)
        ttk.Label(tng,text='Simulation').grid(row=1,column=0)
        ttk.Button(tng,text='获取全部快照',command=self.refresh_snapshots).grid(row=1,column=2)
        self.tngsnap=ttk.Entry(tng,width=8); self.tngsnap.insert(0,'99')
        self.tngsnap.grid(row=2,column=1,sticky='w',padx=8)
        ttk.Label(tng,text='Snapshot').grid(row=2,column=0)
        ttk.Button(tng,text='读取星系样本 → 绘图',command=self.query_tng).grid(row=2,column=2)
        eagle=ttk.LabelFrame(self.remote,text='EAGLE · 数据库账号',padding=12)
        eagle.pack(fill='x',pady=12)
        self.eagleuser=ttk.Entry(eagle,width=22)
        self.eaglepass=ttk.Entry(eagle,show='●',width=28)
        ttk.Label(eagle,text='用户名').grid(row=0,column=0)
        self.eagleuser.grid(row=0,column=1,padx=8)
        ttk.Label(eagle,text='密码').grid(row=0,column=2)
        self.eaglepass.grid(row=0,column=3,padx=8)
        self.eaglerun=self.combo(eagle,EAGLE_RUNS)
        self.eaglerun.grid(row=1,column=1,padx=8,pady=8)
        ttk.Label(eagle,text='Simulation').grid(row=1,column=0)
        self.eaglesnap=ttk.Entry(eagle,width=8); self.eaglesnap.insert(0,'28')
        self.eaglesnap.grid(row=1,column=3,sticky='w',padx=8)
        ttk.Label(eagle,text='Snapshot').grid(row=1,column=2)
        self.endpoint=ttk.Entry(eagle,width=68)
        self.endpoint.insert(0,'https://virgodb.dur.ac.uk:8443/Eagle/')
        self.endpoint.grid(row=2,column=1,columnspan=3,sticky='w',padx=8)
        ttk.Label(eagle,text='HTTPS 入口').grid(row=2,column=0)
        ttk.Button(eagle,text='读取星系样本 → 绘图',command=self.query_eagle).grid(row=3,column=1,sticky='w',padx=8,pady=8)
        ttk.Label(eagle,text='如服务不可达，可从官方网页导出 CSV 再载入绘图；程序不降级到 HTTP 发送密码。',wraplength=900).grid(row=4,column=0,columnspan=4,sticky='w')
        bottom=ttk.Frame(self.remote); bottom.pack(fill='x',pady=8)
        ttk.Label(bottom,text='读取条数（TNG 1–500；EAGLE 1–10000）').pack(side='left')
        self.limit=ttk.Entry(bottom,width=8); self.limit.insert(0,'100'); self.limit.pack(side='left',padx=8)
        ttk.Button(bottom,text='清空所有凭据',command=self.clear_credentials).pack(side='left')
        ttk.Label(self.remote,text='在线绘图读取的是恒星质量最高的有限样本，不能据此计算完整质量函数/SFRF。TNG 每个对象需一次额外请求。',wraplength=1050).pack(anchor='w',pady=10)

    def clear_credentials(self):
        for field in (self.key,self.eagleuser,self.eaglepass):field.delete(0,'end')
        self.status.set('输入框凭据已清空；已开始的网络请求会完成。')

    def start(self,action,done):
        if self.busy:
            messagebox.showinfo('正在查询','请等待当前任务完成。'); return
        self.busy=True
        self.status.set('正在读取官方服务/本地文件，请稍候……')
        def worker():
            try: self.pending.put((done,action(),None))
            except Exception as e: self.pending.put((None,None,e))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            done,value,error=self.pending.get_nowait()
            self.busy=False
            if error:
                # Do not echo request exceptions: they may contain sensitive URLs/headers.
                self.status.set('操作失败；可以检查输入并重试。')
                messagebox.showerror('操作失败', str(error) if isinstance(error,ValueError) else '读取失败，请检查文件格式、字段或网络。')
            else:
                try: done(value)
                except Exception as e: messagebox.showerror('处理失败',str(e))
        except queue.Empty: pass
        self.after(100,self.poll)

    def refresh_tng(self):
        key=self.key.get()
        def done(value):
            names=[s['name'] for s in value['simulations']]
            self.tngrun['values']=names
            if names:self.tngrun.set(names[0])
            self.status.set(f'官方 API 返回 {len(names)} 个可访问模拟。')
        self.start(lambda:tng_get('',key),done)

    def refresh_snapshots(self):
        key,run=self.key.get(),self.tngrun.get()
        def done(rows):
            if not rows:raise ValueError('该模拟未返回快照。')
            self.catalog[run]={'family':'TNG','source':'TNG API（当前会话）','note':'实时快照列表；属性由官方服务返回',
              'catalog_url':f'https://www.tng-project.org/data/downloads/{run}/',
              'snapshot_url':f'https://www.tng-project.org/data/downloads/{run}/',
              'snapshots':[dict(snapshot=r['number'],redshift=r['redshift']) for r in rows]}
            self.run['values']=list(self.catalog); self.run.set(run); self.show_run()
            self.tngsnap.delete(0,'end');self.tngsnap.insert(0,max(r['number'] for r in rows))
            self.status.set(f'已加载 {len(rows)} 个实时快照，可在快照页查询。')
            self.tabs.select(self.browser)
        self.start(lambda:tng_get(f'{run}/snapshots/',key),done)

    def query_tng(self):
        args=self.tngrun.get(),self.tngsnap.get(),self.key.get(),self.limit.get()
        self.start(lambda:tng_sample(*args),self.accept_remote)

    def query_eagle(self):
        args=self.eaglerun.get(),self.eaglesnap.get(),self.eagleuser.get(),self.eaglepass.get(),self.limit.get(),self.endpoint.get()
        self.start(lambda:eagle_sample(*args),self.accept_remote)

    def accept_remote(self,result):
        rows,meta=result
        if not rows:raise ValueError('该快照/筛选未返回对象。')
        self.set_columns({k:np.array([row[k] for row in rows]) for k in rows[0]},meta)

    def build_plotter(self):
        bar=ttk.Frame(self.plotter);bar.pack(fill='x')
        ttk.Button(bar,text='载入 CSV / HDF5 catalog',command=self.open_table).pack(side='left')
        ttk.Button(bar,text='导出查询 CSV + 来源 JSON',command=self.export_table).pack(side='left',padx=8)
        options=ttk.Frame(self.plotter);options.pack(fill='x',pady=10)
        ttk.Label(options,text='X').pack(side='left');self.x=self.combo(options,[],32);self.x.pack(side='left',padx=6)
        ttk.Label(options,text='Y').pack(side='left');self.y=self.combo(options,[],32);self.y.pack(side='left',padx=6)
        self.logx=tk.BooleanVar();self.logy=tk.BooleanVar()
        ttk.Checkbutton(options,text='log X',variable=self.logx).pack(side='left')
        ttk.Checkbutton(options,text='log Y',variable=self.logy).pack(side='left')
        self.kind=self.combo(options,['Scatter','Hexbin','Histogram X'],12);self.kind.pack(side='left',padx=6)
        ttk.Button(options,text='画图',command=self.draw).pack(side='left')
        self.plot_info=tk.StringVar(value='选择本地文件，或使用自己的账号读取在线样本。HDF5 显示完整字段路径；数值使用原生单位。')
        ttk.Label(self.plotter,textvariable=self.plot_info,wraplength=1070).pack(fill='x')
        self.figure=Figure(figsize=(9,4.5),dpi=100,layout='constrained')
        self.ax=self.figure.add_subplot()
        self.ax.set(title='Load a catalog to begin',xlabel='X',ylabel='Y')
        self.canvas=FigureCanvasTkAgg(self.figure,master=self.plotter)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        NavigationToolbar2Tk(self.canvas,self.plotter)

    def open_table(self):
        path=filedialog.askopenfilename(filetypes=[('Catalog','*.csv *.h5 *.hdf5')])
        if path:self.start(lambda:load_table(path),lambda cols:self.set_columns(cols,{'source':'local catalog','file':Path(path).name,'units':'native; check source documentation'}))

    def set_columns(self,columns,meta):
        self.columns,self.provenance=columns,meta
        fields=list(columns)
        if not fields:raise ValueError('未找到数值字段。')
        for combo in (self.x,self.y):combo['values']=fields
        mass=next((k for k in fields if k in ('mass_stars','MassType_Star') or k.endswith('masses.stellar')),fields[0])
        sfr=next((k for k in fields if k in ('sfr','StarFormationRate') or k.endswith('/sfr')),fields[-1])
        self.x.set(mass);self.y.set(sfr)
        self.plot_info.set(json.dumps(meta,ensure_ascii=False))
        self.status.set(f'已载入 {len(fields)} 个数值字段。按“画图”生成图像，工具栏保存 PNG/PDF/SVG。')
        self.tabs.select(self.plotter)

    def draw(self):
        try:
            if not self.columns:raise ValueError('请先载入数据。')
            x,y=self.x.get(),self.y.get()
            kind=self.kind.get()
            if kind=='Histogram X':
                # Histogram depends on X only, including any nonpositive/missing Y.
                raw=np.asarray(self.columns[x]);mask=np.isfinite(raw)
                if self.logx.get():mask &= raw>0
                a=raw[mask];dropped=int(len(raw)-mask.sum())
                if not len(a):raise ValueError('X 无有效数据。')
                self.figure.clear();self.ax=self.figure.add_subplot()
                bins=np.geomspace(a.min(),a.max(),41) if self.logx.get() and a.min()!=a.max() else 40
                self.ax.hist(a,bins=bins,color='#2864ac');self.ax.set_ylabel('Count')
            else:
                a,b,dropped=plot_arrays(self.columns,x,y,self.logx.get(),self.logy.get())
                self.figure.clear();self.ax=self.figure.add_subplot()
                if kind=='Hexbin':
                    artist=self.ax.hexbin(a,b,gridsize=55,mincnt=1,xscale='log' if self.logx.get() else 'linear',yscale='log' if self.logy.get() else 'linear',cmap='viridis')
                    self.figure.colorbar(artist,ax=self.ax,label='Count');self.ax.set_ylabel(y)
                else:
                    # ponytail: display at most 100k evenly spaced rows; export retains all rows.
                    stride=max(1,int(np.ceil(len(a)/100000)))
                    self.ax.scatter(a[::stride],b[::stride],s=5,alpha=.4,color='#2864ac',rasterized=True)
                    self.ax.set_ylabel(y)
            self.ax.set_xlabel(x)
            self.ax.set_xscale('log' if self.logx.get() else 'linear')
            if kind!='Histogram X':self.ax.set_yscale('log' if self.logy.get() else 'linear')
            title=self.provenance.get('run',self.provenance.get('file','Catalog'))
            self.ax.set_title(title+' | native units')
            self.ax.grid(alpha=.2)
            self.canvas.draw()
            self.status.set(f'{len(a):,} 个有效对象；排除 {dropped:,} 个无效/非正值。散点最多显示 100,000 点；样本选择与单位见来源说明。')
        except (ValueError,KeyError) as e:messagebox.showerror('绘图失败',str(e))

    def export_table(self):
        if not self.columns:return messagebox.showinfo('没有数据','请先载入数据。')
        lengths={len(v) for v in self.columns.values()}
        if len(lengths)!=1:return messagebox.showerror('字段长度不同','HDF5 含不同对象类型，请先裁剪成等长 catalog。')
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            try:
                with open(path,'w',encoding='utf-8-sig',newline='') as f:
                    w=csv.writer(f);w.writerow(self.columns);w.writerows(zip(*self.columns.values()))
                Path(path).with_suffix('.source.json').write_text(json.dumps(self.provenance,indent=2,ensure_ascii=False),encoding='utf8')
                self.status.set('已导出数值表及来源 JSON；凭据不在导出内容中。')
            except OSError as e:messagebox.showerror('保存失败',str(e))

    def build_about(self):
        content=(BASE/'USAGE_AND_DATA.md').read_text(encoding='utf8')
        from tkinter.scrolledtext import ScrolledText
        text=ScrolledText(self.about,wrap='word',font=('Microsoft YaHei UI',11),padx=12,pady=12)
        text.pack(fill='both',expand=True);text.insert('1.0',content);text.configure(state='disabled')


if __name__=='__main__':
    app=App()
    if len(sys.argv)==3 and sys.argv[1]=='--self-test':
        try:
            from smoke_gui import run
            run(app)
            Path(sys.argv[2]).write_text('PASS: Tk, metadata, all plots, PNG, HDF5, HTTPS CA bundle',encoding='utf8')
        except Exception:
            import traceback
            Path(sys.argv[2]).write_text(traceback.format_exc(),encoding='utf8')
            raise
        finally:app.destroy()
    else:app.mainloop()
