"""Snapshot Explorer: a local, cross-platform scientific-data utility."""
import csv
import json
import queue
import sys
import threading
import time
import io
import tkinter as tk
from tkinter import ttk, filedialog,font as tkfont
from pathlib import Path
import webbrowser

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from core import (EAGLE_RUNS,TNG_FIELDS,tng_get,tng_columns,tng_server_plot,eagle_sample,
                  eagle_schema,load_table,excel_sheets,plot_arrays,nearest,Cancelled)
from science import sfms,density_function
from observations import draw_overlay
import i18n
from i18n import translate,DisplayVar,messagebox
from platform_support import configure_fonts

BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
FONT_CHOICES=configure_fonts(BASE)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(translate('Snapshot Explorer v0.3.0 · 宇宙学模拟查询与绘图'))
        screen_w,screen_h=self.winfo_screenwidth(),self.winfo_screenheight()
        self.geometry(f'{min(1280,screen_w-60)}x{min(920,screen_h-80)}')
        self.minsize(min(1120,screen_w-60),min(720,screen_h-80))
        families=set(tkfont.families(self))
        self.ui_font=next((f for f in FONT_CHOICES if f in families),tkfont.nametofont('TkDefaultFont').actual('family'))
        self.option_add('*Font', (self.ui_font, 10))
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TButton', padding=(10, 6))
        style.configure('Treeview', rowheight=27)
        self.catalog = json.loads((BASE/'catalog.json').read_text(encoding='utf8'))
        self.columns, self.provenance, self.pending = {}, {}, queue.Queue()
        self.busy = False
        self.cancel_event=threading.Event()
        self.progress_updates=queue.Queue(maxsize=1)
        self.overlays=[]
        self.science_result=None
        self.server_image=None
        self.status = DisplayVar(value='离线模式：浏览公开快照表，或载入本地 catalog 绘图。')
        heading=ttk.Frame(self);heading.pack(fill='x',padx=20,pady=(15,0))
        self.language_pick=self.combo(heading,['中文','English'],10)
        self.language_pick.set('English' if i18n.LANGUAGE=='en' else '中文')
        self.language_pick.pack(side='right')
        self.language_pick.bind('<<ComboboxSelected>>',lambda e:self.set_language('en' if self.language_pick.get()=='English' else 'zh'))
        ttk.Label(heading, text='Snapshot Explorer', font=(self.ui_font, 22, 'bold')).pack(side='left')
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
        footer=ttk.Frame(self);footer.pack(fill='x',padx=20,pady=8)
        self.progressbar=ttk.Progressbar(footer,mode='determinate',length=150)
        self.progressbar.pack(side='right')
        ttk.Button(footer,text='取消任务',command=self.cancel_task).pack(side='right',padx=8)
        ttk.Label(footer, textvariable=self.status, wraplength=800).pack(side='left',fill='x',expand=True)
        self.set_language(i18n.LANGUAGE)
        self.after(100, self.poll)

    def translate_widgets(self,parent):
        if isinstance(parent,(ttk.Label,ttk.LabelFrame,ttk.Button,ttk.Checkbutton)):
            variable_label=isinstance(parent,ttk.Label) and parent.cget('textvariable')
            if not variable_label:
                if not hasattr(parent,'_original_text'):parent._original_text=str(parent.cget('text'))
                parent.configure(text=translate(parent._original_text))
        if isinstance(parent,ttk.Notebook):
            if not hasattr(parent,'_original_tabs'):parent._original_tabs={t:parent.tab(t,'text') for t in parent.tabs()}
            for tab,text in parent._original_tabs.items():parent.tab(tab,text=translate(text))
        if isinstance(parent,tk.Toplevel):
            if not hasattr(parent,'_original_title'):parent._original_title=parent.title()
            parent.title(translate(parent._original_title))
        for child in parent.winfo_children():self.translate_widgets(child)

    def set_language(self,language):
        i18n.set_language(language)
        self.language_pick.set('English' if language=='en' else '中文')
        self.title(translate('Snapshot Explorer v0.3.0 · 宇宙学模拟查询与绘图'))
        self.translate_widgets(self)
        if not self.columns and self.server_image is None:
            self.plot_info.set(translate('选择本地文件，或使用自己的账号读取在线样本。HDF5 显示完整字段路径；数值使用原生单位。'))
        filename='QUICK_START_EN.md' if language=='en' else 'USAGE_AND_DATA.md'
        self.about_text.configure(state='normal');self.about_text.delete('1.0','end')
        self.about_text.insert('1.0',(BASE/filename).read_text(encoding='utf8'));self.about_text.configure(state='disabled')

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
        self.run_info = DisplayVar()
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
        ttk.Button(buttons,text='官方字段与单位说明',command=self.open_schema).pack(side='left',padx=8)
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
    def open_schema(self):
        family=self.catalog[self.run.get()]['family']
        url={'TNG':'https://www.tng-project.org/data/docs/specifications/',
             'EAGLE':'https://astro.dur.ac.uk/ICC/Eagle/database.php',
             'SIMBA':'https://caesar.readthedocs.io/en/latest/catalog.html'}[family]
        webbrowser.open(url)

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
        ttk.Button(tng,text='读取所选字段 → 绘图',command=self.query_tng).grid(row=2,column=2)
        self.tngx=self.combo(tng,list(TNG_FIELDS),25);self.tngx.grid(row=3,column=1,sticky='w',padx=8,pady=8)
        self.tngy=self.combo(tng,list(TNG_FIELDS),25);self.tngy.set('sfr_Msun_per_yr');self.tngy.grid(row=3,column=2,sticky='w')
        ttk.Label(tng,text='所需 X / Y 参数').grid(row=3,column=0)
        ttk.Button(tng,text='官网直接绘图（单次请求）',command=self.server_plot_dialog).grid(row=4,column=1,sticky='w',padx=8)
        ttk.Label(tng,text='字段模式：每个所需字段一次请求，不逐个遍历星系。').grid(row=4,column=2,sticky='w')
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
        self.endpoint.insert(0,'https://virgodb.cosma.dur.ac.uk:8443/Eagle/')
        self.endpoint.grid(row=2,column=1,columnspan=3,sticky='w',padx=8)
        ttk.Label(eagle,text='HTTPS 入口').grid(row=2,column=0)
        ttk.Button(eagle,text='读取星系样本 → 绘图',command=self.query_eagle).grid(row=3,column=1,sticky='w',padx=8,pady=8)
        self.eaglefull=tk.BooleanVar(value=False)
        ttk.Checkbutton(eagle,text='完整快照（统计用）',variable=self.eaglefull).grid(row=3,column=2,columnspan=2)
        ttk.Label(eagle,text='查询参数').grid(row=4,column=0)
        defaults=['MassType_Star','StarFormationRate']
        self.eaglex=self.combo(eagle,defaults,22);self.eaglex.grid(row=4,column=1,padx=8)
        self.eagley=self.combo(eagle,defaults,22);self.eagley.set('StarFormationRate');self.eagley.grid(row=4,column=3,padx=8)
        ttk.Button(eagle,text='从官网读取字段',command=self.refresh_eagle_fields).grid(row=4,column=2)
        ttk.Label(eagle,text='完整快照不设 TOP 截断，数密度仍需核对质量完备性；凭据只发给官网 HTTPS 服务。',wraplength=950).grid(row=5,column=0,columnspan=4,sticky='w',pady=(6,0))
        bottom=ttk.Frame(self.remote); bottom.pack(fill='x',pady=8)
        ttk.Label(bottom,text='EAGLE 预览条数（1–10000）').pack(side='left')
        self.limit=ttk.Entry(bottom,width=8); self.limit.insert(0,'100'); self.limit.pack(side='left',padx=8)
        ttk.Button(bottom,text='清空所有凭据',command=self.clear_credentials).pack(side='left')
        ttk.Button(bottom,text='从本地私密文件载入凭据',command=self.load_credentials).pack(side='left',padx=8)
        ttk.Label(self.remote,text='TNG 字段下载返回完整快照的所选列；EAGLE 默认仅取前 N 项，勾选完整快照后才解除截断。',wraplength=1050).pack(anchor='w',pady=6)

    def load_credentials(self):
        path=filedialog.askopenfilename(filetypes=[('Local credentials','*.json *.txt')])
        if not path:return
        try:
            raw=Path(path).read_text(encoding='utf-8-sig')
            if Path(path).suffix.lower()=='.json':
                data=json.loads(raw);key=data.get('TNG',{}).get('api_key','');eagle=data.get('EAGLE',{})
                user,password=eagle.get('username',''),eagle.get('password','')
            else:
                import re
                def value(pattern):
                    match=re.search(pattern,raw,re.M|re.I)
                    return match[1].strip() if match else ''
                key=value(r'^API key:[ \t]*(.*)$');user=value(r'^(?:用户名|Username):[ \t]*(.*)$');password=value(r'^(?:密码|Password):[ \t]*(.*)$')
            for entry,value in [(self.key,key),(self.eagleuser,user),(self.eaglepass,password)]:
                if isinstance(value,str) and value and not value.startswith('未'):
                    entry.delete(0,'end');entry.insert(0,value)
            self.status.set('凭据已载入当前会话；不会写入项目、日志或导出数据。')
        except (OSError,ValueError,TypeError):messagebox.showerror('载入失败','无法解析私密凭据文件；请检查格式。')

    def clear_credentials(self):
        for field in (self.key,self.eagleuser,self.eaglepass):field.delete(0,'end')
        self.status.set('输入框凭据已清空；已开始的网络请求会完成。')

    def start(self,action,done):
        if self.busy:
            messagebox.showinfo('正在查询','请等待当前任务完成。'); return
        self.busy=True
        self.cancel_event.clear()
        try:self.progress_updates.get_nowait()
        except queue.Empty:pass
        self.progressbar.configure(mode='indeterminate');self.progressbar.start(15)
        self.status.set('正在读取官方服务/本地文件，请稍候……')
        def worker():
            try: self.pending.put((done,action(),None))
            except Exception as e: self.pending.put((None,None,e))
        threading.Thread(target=worker,daemon=True).start()

    def report(self,done,total,message):
        now=time.monotonic()
        if now-getattr(self,'_last_progress',0)<.1 and done!=total:return
        self._last_progress=now
        try:self.progress_updates.get_nowait()
        except queue.Empty:pass
        try:self.progress_updates.put_nowait((done,total,message))
        except queue.Full:pass

    def cancel_task(self):
        if self.busy:
            self.cancel_event.set()
            self.status.set('正在取消；等待当前网络响应结束，不再开始下一项请求。')

    def poll(self):
        try:
            done,total,message=self.progress_updates.get_nowait()
            if self.busy and not self.cancel_event.is_set():
                self.status.set(f'{message} · {done:,}'+(f' / {total:,}' if total else ''))
                if total:
                    self.progressbar.stop();self.progressbar.configure(mode='determinate',value=100*done/total)
        except queue.Empty:pass
        try:
            done,value,error=self.pending.get_nowait()
            self.busy=False
            self.progressbar.stop();self.progressbar.configure(mode='determinate',value=0)
            if isinstance(error,Cancelled) or self.cancel_event.is_set():
                self.status.set('任务已取消，未完成数据已丢弃。')
            elif error:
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
        args=self.tngrun.get(),self.tngsnap.get(),self.key.get(),[self.tngx.get(),self.tngy.get()]
        self.start(lambda:tng_columns(*args,cancel=self.cancel_event,progress=self.report),self.accept_remote)

    def query_eagle(self):
        args=self.eaglerun.get(),self.eaglesnap.get(),self.eagleuser.get(),self.eaglepass.get(),self.limit.get(),self.endpoint.get()
        fields=[self.eaglex.get(),self.eagley.get()];full=self.eaglefull.get()
        self.start(lambda:eagle_sample(*args,fields=fields,full=full,cancel=self.cancel_event,progress=self.report),self.accept_remote)

    def refresh_eagle_fields(self):
        args=self.eaglerun.get(),self.eagleuser.get(),self.eaglepass.get(),self.endpoint.get()
        def done(fields):
            if not fields:raise ValueError('官网没有返回字段。')
            for combo in (self.eaglex,self.eagley):combo['values']=fields
            self.status.set(f'官网确认 {len(fields)} 个字段；请选择数值型字段。')
        self.start(lambda:eagle_schema(*args,cancel=self.cancel_event),done)

    def server_plot_dialog(self):
        dialog=tk.Toplevel(self);dialog.title('TNG 官方参数图')
        choices=['mstar2_log','mstar2','mstar_30pkpc','sfr','sfr2','ssfr','Z_stars','Z_gas','fgas','mhalo_200']
        ttk.Label(dialog,text='官网图由服务器直接生成；观测叠加请使用字段模式。').pack(padx=16,pady=10)
        x=self.combo(dialog,choices);x.pack(pady=5)
        y=self.combo(dialog,choices);y.set('sfr');y.pack(pady=5)
        def submit():
            args=self.tngrun.get(),self.tngsnap.get(),self.key.get(),x.get(),y.get()
            dialog.destroy()
            self.start(lambda:tng_server_plot(*args,cancel=self.cancel_event,progress=self.report),self.accept_server_plot)
        ttk.Button(dialog,text='官网直接绘图',command=submit).pack(pady=12)
        self.translate_widgets(dialog)

    def accept_server_plot(self,result):
        from matplotlib.image import imread
        raw,meta=result
        self.science_result=None
        self.server_image=imread(io.BytesIO(raw),format='png')
        self.figure.clear();self.ax=self.figure.add_subplot();self.ax.imshow(self.server_image);self.ax.set_axis_off();self.canvas.draw()
        self.plot_info.set(json.dumps(meta,ensure_ascii=False));self.tabs.select(self.plotter)
        self.status.set('官网图已返回。若要叠加观测，请改用字段下载模式获取数值坐标。')

    def accept_remote(self,result):
        rows,meta=result
        if not rows or (isinstance(rows,dict) and not len(next(iter(rows.values())))):
            raise ValueError('该快照/筛选未返回对象。')
        columns=rows if isinstance(rows,dict) else {k:np.array([row[k] for row in rows]) for k in rows[0]}
        self.set_columns(columns,meta)

    def build_plotter(self):
        bar=ttk.Frame(self.plotter);bar.pack(fill='x')
        ttk.Button(bar,text='载入 Excel / CSV / HDF5',command=self.open_table).pack(side='left')
        ttk.Button(bar,text='导出查询 CSV + 来源 JSON',command=self.export_table).pack(side='left',padx=8)
        ttk.Button(bar,text='导出统计结果',command=self.export_science).pack(side='left')
        options=ttk.Frame(self.plotter);options.pack(fill='x',pady=10)
        ttk.Label(options,text='X').pack(side='left');self.x=self.combo(options,[],32);self.x.pack(side='left',padx=6)
        ttk.Label(options,text='Y').pack(side='left');self.y=self.combo(options,[],32);self.y.pack(side='left',padx=6)
        self.logx=tk.BooleanVar();self.logy=tk.BooleanVar()
        ttk.Checkbutton(options,text='log X',variable=self.logx).pack(side='left')
        ttk.Checkbutton(options,text='log Y',variable=self.logy).pack(side='left')
        self.kind=self.combo(options,['Scatter','Hexbin','Histogram X','SFMS','SFRF','Mass function'],14);self.kind.pack(side='left',padx=6)
        ttk.Button(options,text='画图',command=self.draw).pack(side='left')
        scientific=ttk.LabelFrame(self.plotter,text='SFMS / SFRF / 质量函数：X 选质量，Y 选 SFR；统计使用物理单位',padding=6)
        scientific.pack(fill='x',pady=(0,6))
        self.mass_is_log=tk.BooleanVar();self.sfr_is_log=tk.BooleanVar();self.complete=tk.BooleanVar()
        ttk.Checkbutton(scientific,text='X 已是 log10',variable=self.mass_is_log).grid(row=0,column=0,sticky='w')
        ttk.Checkbutton(scientific,text='Y 已是 log10',variable=self.sfr_is_log).grid(row=0,column=1,sticky='w')
        def entry(parent,row,col,label,default,width=9):
            ttk.Label(parent,text=label).grid(row=row,column=col,sticky='e',padx=(8,3))
            widget=ttk.Entry(parent,width=width);widget.insert(0,default);widget.grid(row=row,column=col+1,sticky='w');return widget
        self.mass_factor=entry(scientific,0,2,'质量→Msun 系数','1')
        self.sfr_factor=entry(scientific,0,4,'SFR→Msun/yr 系数','1')
        self.bin_width=entry(scientific,0,6,'bin [dex]','0.25',6)
        self.min_count=entry(scientific,1,0,'SFMS 每 bin 最少数','5',6)
        self.ssfr_cut=entry(scientific,1,2,'可选 log sSFR >','',9)
        self.volume=entry(scientific,1,4,'体积 [cMpc³]','',13)
        ttk.Checkbutton(scientific,text='确认完整体积样本',variable=self.complete).grid(row=1,column=6,columnspan=2,sticky='w',padx=6)
        overlaybar=ttk.Frame(self.plotter);overlaybar.pack(fill='x',pady=(0,6))
        ttk.Button(overlaybar,text='叠加观测 Excel / CSV',command=self.open_observation).pack(side='left')
        self.overlay_pick=self.combo(overlaybar,[],34);self.overlay_pick.pack(side='left',padx=6)
        ttk.Button(overlaybar,text='移除选中观测',command=self.remove_observation).pack(side='left')
        ttk.Label(overlaybar,text='可映射误差棒、图例分组和逐点标签；坐标转换需明确选择。').pack(side='left',padx=8)
        self.plot_info=tk.StringVar(value='选择本地文件，或使用自己的账号读取在线样本。HDF5 显示完整字段路径；数值使用原生单位。')
        ttk.Label(self.plotter,textvariable=self.plot_info,wraplength=1070).pack(fill='x')
        self.figure=Figure(figsize=(9,4.5),dpi=100,layout='constrained')
        self.ax=self.figure.add_subplot()
        self.ax.set(title='Load a catalog to begin',xlabel='X',ylabel='Y')
        self.canvas=FigureCanvasTkAgg(self.figure,master=self.plotter)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        NavigationToolbar2Tk(self.canvas,self.plotter)

    def open_table(self):
        path=filedialog.askopenfilename(filetypes=[('Catalog','*.xlsx *.csv *.tsv *.h5 *.hdf5')])
        if path:
            def load(sheet):
                self.start(lambda:load_table(path,sheet),lambda cols:self.set_columns(cols,{'source':'local catalog','file':Path(path).name,'sheet':sheet,'units':'native; check source documentation'}))
            self.choose_sheet(path,load)

    def choose_sheet(self,path,callback):
        if Path(path).suffix.lower()!='.xlsx':return callback(None)
        def done(names):
            if len(names)==1:return callback(names[0])
            dialog=tk.Toplevel(self);dialog.title('选择 Excel 工作表')
            ttk.Label(dialog,text='选择保存数据的工作表（首行须为列名）').pack(padx=20,pady=12)
            combo=self.combo(dialog,names,35);combo.pack(padx=20,pady=10)
            def selected():
                name=combo.get();dialog.destroy();callback(name)
            ttk.Button(dialog,text='载入',command=selected).pack(pady=12)
            self.translate_widgets(dialog)
        self.start(lambda:excel_sheets(path),done)

    def open_observation(self):
        if self.server_image is not None:
            return messagebox.showinfo('需要数值坐标','官网图是图片。请先载入数值数据并画图，再叠加观测。')
        path=filedialog.askopenfilename(filetypes=[('Observations','*.xlsx *.csv *.tsv')])
        if not path:return
        def load(sheet):
            self.start(lambda:load_table(path,sheet,True),lambda data:self.observation_dialog(data,Path(path).stem,{'file':Path(path).name,'sheet':sheet}))
        self.choose_sheet(path,load)

    def observation_dialog(self,data,default_label,source):
        numeric=[k for k,v in data.items() if np.asarray(v).dtype.kind in 'iufb']
        if not numeric:raise ValueError('观测表中没有数值列。')
        dialog=tk.Toplevel(self);dialog.title('观测列映射与标签')
        dialog.transient(self)
        ttk.Label(dialog,text='误差列填非负误差长度；原始值/log10 的转换与当前图坐标须匹配。',wraplength=660).grid(row=0,column=0,columnspan=4,padx=14,pady=12)
        controls={}
        definitions=[('x','X 列',numeric),('y','Y 列',numeric),('xerr_lo','X 下误差',['']+numeric),('xerr_hi','X 上误差',['']+numeric),
                     ('yerr_lo','Y 下误差',['']+numeric),('yerr_hi','Y 上误差',['']+numeric),('group','图例分组列',['']+list(data)),('point_label','逐点标签列',['']+list(data)),
                     ('x_mode','X 坐标转换',['as plotted','linear to log10','log10 to linear']),('y_mode','Y 坐标转换',['as plotted','linear to log10','log10 to linear'])]
        for row,(key,title,values) in enumerate(definitions,1):
            ttk.Label(dialog,text=title).grid(row=row,column=0,sticky='e',padx=10,pady=3)
            controls[key]=self.combo(dialog,values,40);controls[key].grid(row=row,column=1,columnspan=3,sticky='w',padx=8,pady=3)
        if len(numeric)>1:controls['y'].set(numeric[1])
        ttk.Label(dialog,text='图例名称').grid(row=11,column=0,sticky='e',padx=10)
        label=ttk.Entry(dialog,width=42);label.insert(0,default_label);label.grid(row=11,column=1,columnspan=3,sticky='w',padx=8,pady=5)
        ttk.Label(dialog,text='颜色 / marker').grid(row=12,column=0,sticky='e',padx=10)
        color=self.combo(dialog,['C1','C2','C3','C4','C5','C6','black'],10);color.set(f'C{(len(self.overlays)+1)%10}' if len(self.overlays)<6 else 'black');color.grid(row=12,column=1,sticky='w',padx=8)
        marker=self.combo(dialog,['o','s','^','D','v','x'],8);marker.grid(row=12,column=2,sticky='w')
        line=tk.BooleanVar();ttk.Checkbutton(dialog,text='连线',variable=line).grid(row=12,column=3)
        def submit():
            name=label.get().strip() or default_label
            mapping={k:v.get() for k,v in controls.items()}
            self.overlays.append({'label':name,'data':data,'mapping':mapping,'source':source,'color':color.get(),'marker':marker.get(),'line':line.get()})
            self.overlay_pick['values']=[f'{i+1}. {o["label"]}' for i,o in enumerate(self.overlays)]
            self.overlay_pick.current(len(self.overlays)-1)
            dialog.destroy()
            if self.columns:self.draw()
        ttk.Button(dialog,text='加入当前图',command=submit).grid(row=13,column=0,columnspan=4,pady=14)
        self.translate_widgets(dialog)

    def remove_observation(self):
        index=self.overlay_pick.current()
        if 0<=index<len(self.overlays):self.overlays.pop(index)
        self.overlay_pick['values']=[f'{i+1}. {o["label"]}' for i,o in enumerate(self.overlays)]
        if self.overlays:self.overlay_pick.current(0)
        else:self.overlay_pick.set('')
        if self.columns:self.draw()

    def set_columns(self,columns,meta):
        self.server_image=None
        self.science_result=None
        self.columns,self.provenance=columns,meta
        fields=list(columns)
        if not fields:raise ValueError('未找到数值字段。')
        for combo in (self.x,self.y):combo['values']=fields
        mass=next((k for k in fields if k in ('stellar_mass_Msun','mass_stars','MassType_Star') or k.endswith('masses.stellar')),fields[0])
        sfr=next((k for k in fields if k in ('sfr_Msun_per_yr','sfr','StarFormationRate') or k.endswith('/sfr')),fields[-1])
        self.x.set(mass);self.y.set(sfr)
        self.volume.delete(0,'end')
        if meta.get('volume_cMpc3'):self.volume.insert(0,str(meta['volume_cMpc3']))
        self.complete.set(bool(meta.get('complete',False)))
        for entry in (self.mass_factor,self.sfr_factor):entry.delete(0,'end');entry.insert(0,'1')
        self.mass_is_log.set(False);self.sfr_is_log.set(False)
        self.plot_info.set(json.dumps(meta,ensure_ascii=False))
        self.status.set(f'已载入 {len(fields)} 个数值字段。按“画图”生成图像，工具栏保存 PNG/PDF/SVG。')
        self.tabs.select(self.plotter)

    def draw(self):
        try:
            if not self.columns:raise ValueError('请先载入数据。')
            self.server_image=None
            x,y=self.x.get(),self.y.get()
            kind=self.kind.get()
            self.science_result=None
            if kind in ('SFMS','SFRF','Mass function'):
                a,dropped=self.draw_science(kind,x,y)
            elif kind=='Histogram X':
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
            if kind not in ('SFMS','SFRF','Mass function'):
                self.ax.set_xlabel(x)
                self.ax.set_xscale('log' if self.logx.get() else 'linear')
                if kind!='Histogram X':self.ax.set_yscale('log' if self.logy.get() else 'linear')
            title=self.provenance.get('run',self.provenance.get('file','Catalog'))
            self.ax.set_title(title+(' | '+kind if kind in ('SFMS','SFRF','Mass function') else ' | native units'))
            self.ax.grid(alpha=.2)
            overlay_points=0
            for i,overlay in enumerate(self.overlays):
                count,_=draw_overlay(self.ax,overlay,i);overlay_points+=count
            if self.overlays or kind in ('SFMS','SFRF','Mass function'):self.ax.legend(frameon=False,fontsize=8)
            self.canvas.draw()
            self.status.set(f'{len(a):,} 个对象/bin；排除 {dropped:,} 个无效/未通过筛选值；叠加 {overlay_points:,} 个观测点。单位、孔径与样本选择须核对。')
        except (ValueError,KeyError) as e:messagebox.showerror('绘图失败',str(e))

    def draw_science(self,kind,x,y):
        roles={'IllustrisTNG field subsets':('stellar_mass_Msun','sfr_Msun_per_yr'),
               'EAGLE SQL':('MassType_Star','StarFormationRate')}
        known=roles.get(self.provenance.get('source'))
        if known:
            if kind in ('SFMS','Mass function') and x!=known[0]:
                raise ValueError('此统计图的 X 必须选择恒星质量字段。请先读取对应参数。')
            if kind in ('SFMS','SFRF') and y!=known[1]:
                raise ValueError('此统计图的 Y 必须选择 SFR 字段。请先读取对应参数。')
        width=float(self.bin_width.get())
        if kind=='SFMS':
            result,dropped=sfms(self.columns[x],self.columns[y],width,int(self.min_count.get()),
                                self.mass_is_log.get(),self.sfr_is_log.get(),self.mass_factor.get(),self.sfr_factor.get(),self.ssfr_cut.get())
            self.figure.clear();self.ax=self.figure.add_subplot()
            label='Median'+(' (sSFR selected)' if self.ssfr_cut.get().strip() else ' (no SF cut)')
            self.ax.plot(result['logM'],result['median_logSFR'],color='C0',marker='o',label=label)
            self.ax.fill_between(result['logM'],result['p16'],result['p84'],color='C0',alpha=.18,label='16–84 percentile (population spread)')
            self.ax.set(xlabel='log10 stellar mass [Msun]',ylabel='log10 SFR [Msun/yr]')
        else:
            complete=self.complete.get() and (bool(self.provenance.get('complete')) or self.provenance.get('source')=='local catalog')
            sfr=kind=='SFRF';field=y if sfr else x
            result,dropped=density_function(self.columns[field],self.volume.get(),width,
                                            self.sfr_is_log.get() if sfr else self.mass_is_log.get(),
                                            self.sfr_factor.get() if sfr else self.mass_factor.get(),complete)
            self.figure.clear();self.ax=self.figure.add_subplot()
            valid=result['count']>0
            self.ax.errorbar(result['log_value'][valid],result['phi'][valid],yerr=result['poisson_sigma'][valid],fmt='o-',color='C0',label=kind+' (sqrt(N) Poisson error)')
            self.ax.set(xlabel='log10 SFR [Msun/yr]' if sfr else 'log10 stellar mass [Msun]',ylabel='Number density [cMpc^-3 dex^-1]',yscale='log')
        self.science_result=result
        return next(iter(result.values())),dropped

    def export_science(self):
        if not self.science_result:return messagebox.showinfo('尚无统计','请先绘制 SFMS、SFRF 或质量函数。')
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('Statistics','*.csv')])
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f);writer.writerow(self.science_result);writer.writerows(zip(*self.science_result.values()))
            meta={'data_source':self.provenance,'plot':self.kind.get(),'x':self.x.get(),'y':self.y.get(),
                  'bin_width_dex':self.bin_width.get(),'volume_cMpc3':self.volume.get(),
                  'mass_factor':self.mass_factor.get(),'sfr_factor':self.sfr_factor.get(),
                  'mass_input_log10':self.mass_is_log.get(),'sfr_input_log10':self.sfr_is_log.get(),
                  'min_count':self.min_count.get(),'ssfr_cut':self.ssfr_cut.get(),
                  'overlays':[{k:o[k] for k in ('label','mapping','source','color','marker')} for o in self.overlays]}
            Path(path).with_suffix('.source.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
            self.status.set('已导出统计数值和处理口径说明。')
        except OSError:messagebox.showerror('保存失败','请检查目标路径和权限。')

    def export_table(self):
        if self.server_image is not None:return messagebox.showinfo('官网图片','此模式只返回图片，不能导出原始数值。请改用字段模式。')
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
        text=ScrolledText(self.about,wrap='word',font=(self.ui_font,11),padx=12,pady=12)
        text.pack(fill='both',expand=True);text.insert('1.0',content);text.configure(state='disabled')
        self.about_text=text


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--lang',choices=['zh','en'],default='zh')
    parser.add_argument('--self-test',type=Path)
    args=parser.parse_args()
    i18n.set_language(args.lang)
    app=App()
    if args.self_test:
        try:
            from smoke_gui import run
            run(app)
            args.self_test.write_text('PASS: Tk, bilingual UI, all plots, PNG, HDF5, Excel, HTTPS CA bundle',encoding='utf8')
        except Exception:
            import traceback
            args.self_test.write_text(traceback.format_exc(),encoding='utf8')
            raise
        finally:app.destroy()
    else:app.mainloop()
