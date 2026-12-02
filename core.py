"""Official-service clients. Credentials stay in memory; no shared accounts."""
import csv
import json
import math
import re
import io
from pathlib import Path
from urllib.parse import urlsplit, urljoin

import numpy as np
import requests

TNG = 'https://www.tng-project.org/api/'
EAGLE_HOSTS = {'virgodb.dur.ac.uk', 'virgodb.cosma.dur.ac.uk'}


class ServiceError(ValueError):
    pass


class Cancelled(ServiceError):
    pass


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled('任务已取消；未完成的数据不会用于绘图。')


def request(url, *, headers=None, auth=None, params=None, cancel=None,
            progress=None, binary=False, max_bytes=32*1024*1024):
    # Retain credentials only on the same HTTPS origin. The official TNG
    # download service uses signed URLs and must NOT receive the API-key header.
    try:
        check_cancel(cancel)
        original=urlsplit(url)
        for redirect in range(4):
            check_cancel(cancel)
            r = requests.get(url, headers=headers, auth=auth, params=params,
                             timeout=(10, 60), allow_redirects=False, stream=True)
            if not 300<=r.status_code<400:break
            location=r.headers.get('Location','')
            if not isinstance(location,str) or not location:
                r.close();raise ServiceError('重定向缺少有效目标地址。')
            target=urljoin(url,location)
            p=urlsplit(target)
            # Some legacy links name HTTP. Upgrade same-host links before use.
            if p.scheme=='http' and p.hostname==original.hostname and original.scheme=='https':
                target='https:'+target[len('http:'):];p=urlsplit(target)
            same_origin=(p.scheme==original.scheme=='https' and p.hostname==original.hostname and
                         (p.port or 443)==(original.port or 443) and not p.username and not p.password)
            tng_download=(original.scheme=='https' and original.hostname=='www.tng-project.org' and
                          original.path.startswith('/api/') and p.scheme=='https' and
                          p.hostname=='data-eu.tng-project.org' and (p.port or 443)==443 and
                          p.path.startswith(('/file/','/groupcat_plot/')) and not p.username and not p.password)
            r.close()
            if not same_origin and not tng_download:raise ServiceError('拒绝向其他站点或非 HTTPS 地址转发凭据。')
            if tng_download:headers=None;auth=None
            url=target
            if p.query:params=None
        else:raise ServiceError('官网重定向次数过多，请稍后重试。')
        with r:
            if r.status_code in (401, 403):
                raise ServiceError('认证失败或无访问权限，请检查自己的账号/API key。')
            if r.status_code == 429:
                raise ServiceError('请求过多，请稍后重试。')
            if not r.ok:
                raise ServiceError(f'官方服务返回 HTTP {r.status_code}。')
            chunks, size = [], 0
            total = int(r.headers.get('Content-Length',0))
            if total > max_bytes:
                raise ServiceError('响应超过大小上限，请缩小查询或使用官方直接绘图。')
            for chunk in r.iter_content(65536):
                check_cancel(cancel)
                size += len(chunk)
                if size > max_bytes:
                    raise ServiceError('响应超过大小上限，请缩小查询或使用官方直接绘图。')
                chunks.append(chunk)
                if progress:progress(size,total,'接收字节')
            check_cancel(cancel)
            data=b''.join(chunks)
            return data if binary else data.decode('utf-8-sig')
    except requests.RequestException:
        raise ServiceError('连接失败或超时，请检查网络与官方服务状态。') from None


def tng_url(path):
    url=urljoin(TNG,path)
    p=urlsplit(url)
    if p.scheme!='https' or p.netloc!='www.tng-project.org' or not p.path.startswith('/api/'):
        raise ServiceError('拒绝向非官方 API 地址发送密钥。')
    return url


def tng_get(path, key, params=None, **kwargs):
    if not key.strip():
        raise ServiceError('请先输入自己的 TNG API key。')
    url = tng_url(path)
    try:
        return json.loads(request(url, headers={'api-key': key.strip()}, params=params,**kwargs))
    except json.JSONDecodeError:
        raise ServiceError('官方 API 未返回 JSON。') from None


def bounded_int(value, low=1, high=500):
    number = int(value)
    if not low <= number <= high:
        raise ValueError(f'数值必须在 {low}–{high} 之间。')
    return number


# Field names and units follow the official group-catalog specification.
TNG_FIELDS={
 'stellar_mass_Msun':('SubhaloMassType',4,'mass'),
 'sfr_Msun_per_yr':('SubhaloSFR',None,'identity'),
 'gas_mass_Msun':('SubhaloMassType',0,'mass'),
 'dm_mass_Msun':('SubhaloMassType',1,'mass'),
 'total_mass_Msun':('SubhaloMass',None,'mass'),
 'bh_mass_Msun':('SubhaloBHMass',None,'mass'),
 'stellar_metallicity':('SubhaloStarMetallicity',None,'identity'),
 'vmax_km_per_s':('SubhaloVmax',None,'identity'),
}


def tng_columns(run,snap,key,fields,cancel=None,progress=None):
    """One whole-catalog request per distinct field, never one per galaxy."""
    import h5py
    if not re.fullmatch(r'[A-Za-z0-9_-]+',run):raise ValueError('无效模拟名称。')
    snap=bounded_int(snap,0,10000)
    fields=list(dict.fromkeys(fields))
    if not fields or any(f not in TNG_FIELDS for f in fields):raise ValueError('请选择支持的参数。')
    if not key.strip():raise ServiceError('请先输入自己的 TNG API key。')
    # Public run metadata states the precise native box size and little h.
    public_url=f'https://www.tng-project.org/data/downloads/{run}/'
    text=request(public_url,cancel=cancel)
    parameters={}
    for label,value in re.findall(r'<tr[^>]*>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>',text,re.S):
        label=re.sub('<[^>]+>','',label).lower()
        value=re.sub('<[^>]+>','',value).strip()
        if 'side length of simulation box' in label:parameters['boxsize']=float(value)
        if "hubble constant" in label:parameters['h']=float(value)
    h=parameters.get('h');box=parameters.get('boxsize')
    if h is None or box is None or not (0<h<2 and box>0):
        raise ServiceError('无法核实官方盒长和 h，停止自动单位换算。')
    names=list(dict.fromkeys(TNG_FIELDS[f][0] for f in fields))
    if run.startswith('TNG') and not run.endswith('-Dark'):names.append('SubhaloFlag')
    arrays={}
    for i,name in enumerate(names):
        check_cancel(cancel)
        def report(done,total,message):
            if progress:progress(done,total,f'字段 {i+1}/{len(names)} · {name}')
        payload=request(tng_url(f'{run}/files/groupcat-{snap}/'),headers={'api-key':key.strip()},
                        params={'Subhalo':name},binary=True,max_bytes=512*1024*1024,cancel=cancel,progress=report)
        with h5py.File(io.BytesIO(payload),'r') as file:
            found=[]
            file.visititems(lambda n,obj:found.append(n) if isinstance(obj,h5py.Dataset) and n.split('/')[-1]==name else None)
            if len(found)!=1:raise ServiceError('官方字段文件的结构与预期不符。')
            dataset=file[found[0]]
            if name=='SubhaloFlag':arrays['_flag']=dataset[:]
            for field in fields:
                native,component,scale=TNG_FIELDS[field]
                if native==name:
                    value=dataset[:] if component is None else dataset[:,component]
                    arrays[field]=np.asarray(value,dtype=float)*(1e10/h if scale=='mass' else 1.)
        del payload
    lengths={len(a) for a in arrays.values()}
    if len(lengths)!=1:raise ServiceError('官方字段长度不一致，不能按对象对齐。')
    count=lengths.pop()
    flag=arrays.pop('_flag',None)
    mask=np.ones(count,dtype=bool) if flag is None else flag.astype(bool)
    data={k:v[mask] for k,v in arrays.items()};data['subhalo_id']=np.arange(count)[mask]
    return data,{'source':'IllustrisTNG field subsets','run':run,'snapshot':snap,'complete':True,
                 'selection':'All snapshot subhalos'+('; SubhaloFlag=1' if flag is not None else ''),
                 'rows_before_flag':count,'rows':int(mask.sum()),'h':h,'boxsize_ckpc_h':box,
                 'volume_cMpc3':(box/1000/h)**3,'fields':fields,'units':'Physical Msun and Msun/yr; other units encoded in field names',
                 'url':TNG+f'{run}/files/groupcat-{snap}/','specification':'https://www.tng-project.org/data/docs/specifications/'}


def tng_server_plot(run,snap,key,x='mstar2_log',y='ssfr',cancel=None,progress=None):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',run):raise ValueError('无效模拟名称。')
    allowed={'mstar2_log','mstar2','mstar_30pkpc','sfr','sfr2','ssfr','Z_stars','Z_gas','fgas','mhalo_200'}
    if x not in allowed or y not in allowed:raise ValueError('不支持的官网绘图参数。')
    if not key.strip():raise ServiceError('请先输入 API key。')
    url=tng_url(f'{run}/snapshots/{bounded_int(snap,0,10000)}/subhalos/plot.png')
    params={'xQuant':x,'yQuant':y,'cenSatSelect':'all','filterFlag':'True'}
    image=request(url,headers={'api-key':key.strip()},params=params,binary=True,cancel=cancel,progress=progress)
    return image,{'source':'TNG official server plot','run':run,'snapshot':int(snap),'params':params,'url':url}


def eagle_sql(run, snap, limit,fields=None,full=False):
    if run not in EAGLE_RUNS:
        raise ValueError('请选择受支持的 EAGLE 模拟。')
    snap = bounded_int(snap, 0, 28)
    limit = bounded_int(limit, 1, 10000)
    fields=list(dict.fromkeys(['GalaxyID','SnapNum','Redshift']+list(fields or ['MassType_Star','StarFormationRate'])+(['Spurious'] if full else [])))
    if any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',f) for f in fields):raise ValueError('无效字段名。')
    top='' if full else f'TOP {limit} '
    return (f'SELECT {top}'+', '.join(fields)+f' FROM {run}_SubHalo WHERE SnapNum = {snap}'+
            ('' if full else ' ORDER BY MassType_Star DESC'))


EAGLE_RUNS = ['RefL0100N1504', 'RefL0050N0752', 'RefL0025N0752',
              'RecalL0025N0752', 'RefL0025N0376']


def parse_eagle(text):
    if not text.lstrip().startswith('#OK') or re.search(r'^#ERROR',text,re.M):
        raise ServiceError('EAGLE 查询未成功，请检查账号、表名和服务状态。')
    columns = re.findall(r'^#COLUMN\s+\d+\s+name=(\w+)', text, re.M)
    integer={m[0] for m in re.findall(r'^#COLUMN[^\n]*name=(\w+)[^\n]*JDBC_TYPENAME=(bigint|int|smallint|tinyint)\b',text,re.M)}
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith('#')]
    if not columns:
        raise ServiceError('EAGLE 返回缺少字段定义。')
    if lines and next(csv.reader([lines[0]])) == columns:
        lines.pop(0)
    rows = []
    for values in csv.reader(lines):
        if len(values) != len(columns):
            raise ServiceError('EAGLE 返回字段数量不一致。')
        try:
            rows.append({k:(int(v) if k in integer else float(v)) for k,v in zip(columns,values)})
        except ValueError:
            raise ServiceError('EAGLE 返回包含非数值或错误信息。') from None
    return rows


def eagle_sample(run, snap, user, password, limit, endpoint,fields=None,full=False,cancel=None,progress=None):
    p = urlsplit(endpoint)
    if (p.scheme != 'https' or p.hostname not in EAGLE_HOSTS or
            p.port not in (None, 443, 8443) or p.path != '/Eagle/' or
            p.query or p.fragment or p.username or p.password):
        raise ServiceError('EAGLE 只接受官方域名下的 HTTPS /Eagle/ 地址。')
    if not user.strip() or not password:
        raise ServiceError('请输入自己的 EAGLE 用户名与密码。')
    sql = eagle_sql(run, snap, limit,fields,full)
    rows = parse_eagle(request(endpoint, auth=(user.strip(), password),
                               params={'action': 'doQuery', 'SQL': sql},cancel=cancel,progress=progress,max_bytes=128*1024*1024))
    if full:rows=[row for row in rows if not row.get('Spurious',0)]
    return rows, {'source': 'EAGLE SQL', 'run': run, 'snapshot': int(snap), 'sql': sql,
                  'units': {'MassType_Star': 'Msun', 'StarFormationRate': 'Msun/yr'},
                  'selection': 'All snapshot objects with Spurious=0; no TOP truncation' if full else f'Top {limit} by stellar mass; NOT a complete population',
                  'complete':bool(full),'volume_cMpc3':float(re.search(r'L(\d{4})',run)[1])**3,
                  'url': endpoint}


def eagle_schema(run,user,password,endpoint,cancel=None):
    # Reuse full URL/credential validation before issuing the metadata-only query.
    if run not in EAGLE_RUNS:raise ValueError('不支持的模拟。')
    p=urlsplit(endpoint)
    if p.scheme!='https' or p.hostname not in EAGLE_HOSTS or p.port not in (None,443,8443) or p.path!='/Eagle/' or p.query or p.fragment or p.username or p.password:
        raise ServiceError('只接受官方 EAGLE HTTPS 地址。')
    if not user or not password:raise ServiceError('请输入自己的数据库账号。')
    text=request(endpoint,auth=(user,password),params={'action':'doQuery','SQL':f'SELECT TOP 0 * FROM {run}_SubHalo'},cancel=cancel)
    if not text.startswith('#OK'):raise ServiceError('无法读取官方字段列表。')
    return [name for name,kind in re.findall(r'^#COLUMN\s+\d+\s+name=(\w+)[^\n]*JDBC_TYPENAME=(\w+)',text,re.M)
            if kind.lower() in {'real','float','double','int','bigint','smallint','tinyint','bit','decimal','numeric'}]


def excel_sheets(path):
    from openpyxl import load_workbook
    book=load_workbook(path,read_only=True,data_only=True)
    try:return book.sheetnames
    finally:book.close()


def load_table(path,sheet=None,include_text=False):
    path = Path(path)
    if path.suffix.lower() in ('.hdf5', '.h5'):
        import h5py
        with h5py.File(path) as f:
            columns = {}
            total_bytes = 0
            def visit(name, obj):
                nonlocal total_bytes
                if isinstance(obj, h5py.Dataset) and obj.ndim == 1 and obj.dtype.kind in 'iuf':
                    if len(obj) <= 2_000_000:
                        total_bytes += obj.size * obj.dtype.itemsize
                        if total_bytes > 256 * 1024 * 1024:
                            raise ValueError('数值列合计超过 256 MiB，请先裁剪所需字段。')
                        columns[name] = obj[:]
            f.visititems(visit)
        if not columns:
            raise ValueError('没有找到可绘图的一维数值字段（每列最多 200 万行）。')
        return columns
    if path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('CSV 超过 128 MiB，请先裁剪所需字段。')
    def read_rows(rows):
        try:headers=[str(v).strip() if v is not None else '' for v in next(rows)]
        except StopIteration:raise ValueError('表格为空。') from None
        if not headers or any(not h for h in headers) or len(headers)!=len(set(headers)):
            raise ValueError('首行必须包含非空且不重复的列名。')
        data={k:[] for k in headers}
        text={k:[] for k in headers}
        for i,values in enumerate(rows):
            if i >= 2_000_000:
                raise ValueError('表格超过 200 万行。')
            if not any(v is not None and str(v)!='' for v in values):continue
            for j,k in enumerate(headers):
                raw=values[j] if j<len(values) else None
                text[k].append('' if raw is None else str(raw))
                try: value = float(raw)
                except (ValueError, TypeError): value = math.nan
                data[k].append(value)
        numeric={k:np.asarray(v) for k,v in data.items() if np.isfinite(v).any()}
        if include_text:
            for k,values in text.items():
                invalid=any(v.strip().lower() not in {'','nan','na','n/a','null','none','—','-'} and not np.isfinite(data[k][i]) for i,v in enumerate(values))
                if k not in numeric or invalid:numeric[k]=np.asarray(values,dtype=str)
        return numeric
    if path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        book=load_workbook(path,read_only=True,data_only=True)
        try:
            ws=book[sheet] if sheet else book.active
            return read_rows(iter(ws.iter_rows(values_only=True)))
        finally:book.close()
    with path.open(encoding='utf-8-sig',newline='') as f:
        return read_rows(iter(csv.reader(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')))


def plot_arrays(columns, x, y, logx=False, logy=False):
    a, b = np.asarray(columns[x], dtype=float), np.asarray(columns[y], dtype=float)
    if a.shape != b.shape:
        raise ValueError('X/Y 字段长度不同，请选择同一对象类型的字段。')
    mask = np.isfinite(a) & np.isfinite(b)
    if logx: mask &= a > 0
    if logy: mask &= b > 0
    if not mask.any():
        raise ValueError('筛选后无有效数据；对数坐标要求数值大于零。')
    return a[mask], b[mask], int(len(a) - mask.sum())


def nearest(rows, redshift):
    z = float(redshift)
    if not math.isfinite(z) or z < 0:
        raise ValueError('红移必须是非负有限数。')
    return min(rows, key=lambda row: abs(float(row['redshift']) - z))
