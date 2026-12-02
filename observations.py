"""Observation overlays in explicitly selected coordinates."""
import numpy as np


def transform(values,low=None,high=None,mode='as plotted'):
    values=np.asarray(values,dtype=float)
    # A single error column denotes a symmetric error in the INPUT coordinates.
    # Transform both bounds separately; log-space errors then become asymmetric.
    if low is None:low=high
    if high is None:high=low
    for err in (low,high):
        if err is not None and np.any(np.asarray(err,dtype=float)<0):
            raise ValueError('误差列应填写非负误差长度，不是上下界坐标。')
    def convert(a):
        with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
            if mode=='linear to log10':return np.where(a>0,np.log10(a),np.nan)
            if mode=='log10 to linear':return 10.**a
            return a
    center=convert(values)
    lo=None if low is None else center-convert(values-np.asarray(low,dtype=float))
    hi=None if high is None else convert(values+np.asarray(high,dtype=float))-center
    return center,lo,hi


def draw_overlay(ax,overlay,index=0):
    data=overlay['data'];mapping=overlay['mapping']
    def errors(key):
        name=mapping.get(key)
        return None if not name else np.asarray(data[name],dtype=float)
    x,xlo,xhi=transform(data[mapping['x']],errors('xerr_lo'),errors('xerr_hi'),mapping.get('x_mode','as plotted'))
    y,ylo,yhi=transform(data[mapping['y']],errors('yerr_lo'),errors('yerr_hi'),mapping.get('y_mode','as plotted'))
    if x.shape!=y.shape:raise ValueError('观测 X、Y 列长度不一致。')
    mask=np.isfinite(x)&np.isfinite(y)
    if ax.get_xscale()=='log':mask &= x>0
    if ax.get_yscale()=='log':mask &= y>0
    for err in (xlo,xhi,ylo,yhi):
        if err is not None:mask &= np.isfinite(err)&(err>=0)
    if not mask.any():raise ValueError('观测数据在所选坐标下无有效点。')
    group_name=mapping.get('group')
    groups=np.asarray(data[group_name],dtype=str) if group_name else np.full(len(x),'')
    unique=list(dict.fromkeys(groups[mask]))
    if len(unique)>30:raise ValueError('图例分组超过 30 个，请不要将每个对象的 ID 设为分组。')
    color=overlay.get('color') or f'C{(index+1)%10}'
    marker=overlay.get('marker','o')
    def err_pair(lo,hi,m):
        if lo is None and hi is None:return None
        if lo is None:lo=hi
        if hi is None:hi=lo
        return np.vstack([lo[m],hi[m]])
    for group in unique:
        m=mask&(groups==group)
        label=overlay['label']+(f' · {group}' if group else '')
        ax.errorbar(x[m],y[m],xerr=err_pair(xlo,xhi,m),yerr=err_pair(ylo,yhi,m),
                    fmt=marker,color=color,ms=5,capsize=2,elinewidth=.8,
                    linestyle='-' if overlay.get('line') else 'none',label=label,zorder=5)
    annotate=mapping.get('point_label')
    if annotate:
        if mask.sum()>200:raise ValueError('逐点标注最多 200 个点，请改用图例分组或减少数据。')
        for i in np.flatnonzero(mask):
            ax.annotate(str(data[annotate][i]),(x[i],y[i]),xytext=(4,4),textcoords='offset points',fontsize=8)
    return int(mask.sum()),int((~mask).sum())
