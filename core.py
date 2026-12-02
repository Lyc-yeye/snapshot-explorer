"""Official-service clients. Credentials stay in memory; no shared accounts."""
import csv
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit, urljoin

import numpy as np
import requests

TNG = 'https://www.tng-project.org/api/'
EAGLE_HOSTS = {'virgodb.dur.ac.uk', 'virgodb.cosma.dur.ac.uk'}


class ServiceError(ValueError):
    pass


def request(url, *, headers=None, auth=None, params=None):
    # Refuse redirects so authentication never follows a server-supplied location.
    try:
        r = requests.get(url, headers=headers, auth=auth, params=params,
                         timeout=(10, 60), allow_redirects=False, stream=True)
        with r:
            if r.status_code in (401, 403):
                raise ServiceError('认证失败或无访问权限，请检查自己的账号/API key。')
            if 300 <= r.status_code < 400:
                raise ServiceError('服务返回重定向；请核对官方入口，不会转发凭据。')
            if r.status_code == 429:
                raise ServiceError('请求过多，请稍后重试。')
            if not r.ok:
                raise ServiceError(f'官方服务返回 HTTP {r.status_code}。')
            chunks, size = [], 0
            for chunk in r.iter_content(65536):
                size += len(chunk)
                if size > 32 * 1024 * 1024:
                    raise ServiceError('响应超过 32 MiB，请缩小查询。')
                chunks.append(chunk)
            return b''.join(chunks).decode('utf-8-sig')
    except requests.RequestException:
        raise ServiceError('连接失败或超时，请检查网络与官方服务状态。') from None


def tng_get(path, key, params=None):
    if not key.strip():
        raise ServiceError('请先输入自己的 TNG API key。')
    url = urljoin(TNG, path)
    p = urlsplit(url)
    if p.scheme != 'https' or p.netloc != 'www.tng-project.org' or not p.path.startswith('/api/'):
        raise ServiceError('拒绝向非官方 API 地址发送密钥。')
    try:
        return json.loads(request(url, headers={'api-key': key.strip()}, params=params))
    except json.JSONDecodeError:
        raise ServiceError('官方 API 未返回 JSON。') from None


def bounded_int(value, low=1, high=500):
    number = int(value)
    if not low <= number <= high:
        raise ValueError(f'数值必须在 {low}–{high} 之间。')
    return number


def tng_sample(run, snap, key, limit):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', run):
        raise ValueError('无效模拟名称。')
    limit = bounded_int(limit)
    snap = bounded_int(snap, 0, 10000)
    root = f'{run}/snapshots/{snap}/subhalos/'
    result = tng_get(root, key, {'limit': limit, 'order_by': '-mass_stars'})
    rows = []
    # Sequential, bounded requests: avoid hammering the public service.
    for sub in result['results']:
        item = tng_get(root + str(int(sub['id'])) + '/', key)
        rows.append({'id': item['id'], 'mass_stars': item.get('mass_stars', np.nan),
                     'sfr': item.get('sfr', np.nan), 'mass_log_msun': sub.get('mass_log_msun', np.nan)})
    return rows, {'source': 'IllustrisTNG API', 'run': run, 'snapshot': snap,
                  'selection': f'Top {limit} by mass_stars; NOT a complete population',
                  'units': {'mass_stars': '1e10 Msun/h (native API)', 'sfr': 'Msun/yr',
                            'mass_log_msun': 'log10 total subhalo mass / Msun'},
                  'url': TNG + root}


def eagle_sql(run, snap, limit):
    if run not in EAGLE_RUNS:
        raise ValueError('请选择受支持的 EAGLE 模拟。')
    snap = bounded_int(snap, 0, 28)
    limit = bounded_int(limit, 1, 10000)
    return (f'SELECT TOP {limit} GalaxyID, SnapNum, Redshift, MassType_Star, '
            f'StarFormationRate FROM {run}_SubHalo WHERE SnapNum = {snap} '
            'ORDER BY MassType_Star DESC')


EAGLE_RUNS = ['RefL0100N1504', 'RefL0050N0752', 'RefL0025N0752',
              'RecalL0025N0752', 'RefL0025N0376']


def parse_eagle(text):
    if not text.lstrip().startswith('#OK'):
        raise ServiceError('EAGLE 查询未成功，请检查账号、表名和服务状态。')
    columns = re.findall(r'^#COLUMN\s+\d+\s+name=(\w+)', text, re.M)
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
            rows.append(dict(zip(columns, map(float, values))))
        except ValueError:
            raise ServiceError('EAGLE 返回包含非数值或错误信息。') from None
    return rows


def eagle_sample(run, snap, user, password, limit, endpoint):
    p = urlsplit(endpoint)
    if (p.scheme != 'https' or p.hostname not in EAGLE_HOSTS or
            p.port not in (None, 443, 8443) or p.path != '/Eagle/' or
            p.query or p.fragment or p.username or p.password):
        raise ServiceError('EAGLE 只接受官方域名下的 HTTPS /Eagle/ 地址。')
    if not user.strip() or not password:
        raise ServiceError('请输入自己的 EAGLE 用户名与密码。')
    sql = eagle_sql(run, snap, limit)
    rows = parse_eagle(request(endpoint, auth=(user.strip(), password),
                               params={'action': 'doQuery', 'SQL': sql}))
    return rows, {'source': 'EAGLE SQL', 'run': run, 'snapshot': int(snap), 'sql': sql,
                  'units': {'MassType_Star': 'Msun', 'StarFormationRate': 'Msun/yr'},
                  'selection': f'Top {limit} by stellar mass; NOT a complete population',
                  'url': endpoint}


def load_table(path):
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
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError('CSV 必须有字段名表头。')
        data = {k: [] for k in reader.fieldnames}
        for i, row in enumerate(reader):
            if i >= 2_000_000:
                raise ValueError('CSV 超过 200 万行。')
            for k in data:
                try: value = float(row[k])
                except (ValueError, TypeError): value = math.nan
                data[k].append(value)
    return {k: np.asarray(v) for k, v in data.items()
            if np.isfinite(v).any()}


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
