"""Transparent binned statistics; no implicit star-forming selection."""
import numpy as np


def logs(values,already_log=False,factor=1):
    factor=float(factor)
    if not np.isfinite(factor) or factor<=0:raise ValueError('单位换算系数必须为正有限数。')
    values=np.asarray(values,dtype=float)
    if already_log:return values+np.log10(factor)
    result=np.full(values.shape,np.nan)
    mask=np.isfinite(values)&(values>0)
    result[mask]=np.log10(values[mask])+np.log10(factor)
    return result


def bins_for(values,width):
    width=float(width)
    if not np.isfinite(width) or not .02<=width<=2:raise ValueError('bin 宽度须在 0.02–2 dex 之间。')
    finite=values[np.isfinite(values)]
    if not len(finite):raise ValueError('没有可用的正值/对数值。')
    low=np.floor(finite.min()/width)*width
    high=np.floor(finite.max()/width)*width+width
    count=max(1,int(round((high-low)/width)))
    if count>5000:raise ValueError('分箱数过多，请检查数值与单位。')
    return low+np.arange(count+1)*width


def sfms(mass,sfr,width=.25,min_count=5,mass_log=False,sfr_log=False,mass_factor=1,sfr_factor=1,ssfr_cut=None):
    m=logs(mass,mass_log,mass_factor);s=logs(sfr,sfr_log,sfr_factor)
    if m.shape!=s.shape:raise ValueError('质量与 SFR 列长度不同。')
    valid=np.isfinite(m)&np.isfinite(s)
    if ssfr_cut not in (None,''):
        threshold=float(ssfr_cut)
        if not np.isfinite(threshold):raise ValueError('sSFR 阈值必须有限。')
        valid &= s-m>threshold
    if not valid.any():raise ValueError('筛选后没有可用对象。')
    m=m[valid];s=s[valid];edges=bins_for(m,width)
    indices=np.minimum(np.searchsorted(edges,m,side='right')-1,len(edges)-2)
    result={'logM':[],'median_logSFR':[],'p16':[],'p84':[],'count':[]}
    min_count=int(min_count)
    if min_count<1:raise ValueError('每 bin 最小数量必须大于零。')
    for i in range(len(edges)-1):
        values=s[indices==i]
        if len(values)<min_count:continue
        p16,median,p84=np.percentile(values,[16,50,84])
        for key,value in zip(result,[(edges[i]+edges[i+1])/2,median,p16,p84,len(values)]):result[key].append(value)
    if not result['count']:raise ValueError('所有 bin 均少于最小数量，请调宽 bin 或调低最小数量。')
    return {k:np.asarray(v) for k,v in result.items()},int((~valid).sum())


def density_function(values,volume,width=.25,already_log=False,factor=1,complete=False):
    if not complete:raise ValueError('数密度需要完整体积样本，不能使用截断的前 N 项样本。')
    volume=float(volume)
    if not np.isfinite(volume) or volume<=0:raise ValueError('请输入正的共动体积 [cMpc³]。')
    v=logs(values,already_log,factor);mask=np.isfinite(v)
    edges=bins_for(v,width);count,_=np.histogram(v[mask],bins=edges)
    normalization=volume*np.diff(edges)
    return {'log_value':(edges[:-1]+edges[1:])/2,'phi':count/normalization,
            'poisson_sigma':np.sqrt(count)/normalization,'count':count},int((~mask).sum())
