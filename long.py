"""长线: 历史表现, 持有多久, 公司成长, 估值。月收益和课上一样算, 只用已经结束的月份。
哪些能延续到以后, 是用 60 只美股和 48 只 A 股检验过的(结果写在网页"长线指标检验"里): 波动和净利率能延续, 过去的收益、夏普比率、利润增长不能。"""
import numpy as np, pandas as pd
import risk
from risk import rate

TAX = .21             # 美国联邦企业所得税率
MRP = .0519           # 课上的市场风险溢价, 每年
HOLD = ((20, 1), (250, 12), (750, 36), (1250, 60))

def fall(c):
    """最大回撤: 幅度, 从哪天, 到哪天, 哪天回到原来的高点"""
    top = c.cummax(); d = c / top - 1; low = d.idxmin(); peak = c[:low].idxmax(); back = c[low:][c[low:] >= c[peak]]
    return dict(dd=round(float(d.min()), 4), a=peak, b=low, c=back.index[0] if len(back) else None)

def stats(c, months, market):
    r = risk.monthly(c.index, c.values); r = r[r.index.isin(months)]; ex = r - [rate(m, market) for m in r.index]; sd = r.std() * 12 ** .5
    return dict(ret=round(float((1 + r).prod() ** (12 / len(r)) - 1), 4), vol=round(float(sd), 4), sharpe=round(float(ex.mean() * 12 / sd), 2)) | fall(c)

def value(L, bal, price, shares, beta):
    """企业自由现金流(FCFF) + 加权平均资本成本(WACC)。现金流是还没付利息的, 所以用债主和股东合起来的回报率折现, 最后再减负债、加现金
    FCFF = 经营现金流 - 资本支出 + (付出的利息 - 收到的利息) × (1 - 税率)。收到的利息要拿掉, 因为现金最后会单独加上。取近 3 年占营收的平均比例, 乘最近一年营收"""
    rf = rate('9999', 'US') * 12; D, E = bal['debt'], price * shares; i = bal['interest']
    rd = min(.10, max(rf, i / D)) if i and D else rf + .01          # 没有公布利息的公司(如苹果), 按国债利率加 1 个百分点估计
    fcff = [y['fcf'] + ((y['interest'] if y['interest'] is not None else rd * D) - (y['income'] if y['income'] is not None else bal['cash'] * rate(y['end'][:7], 'US') * 12)) * (1 - TAX) for y in L]
    base = sum(f / y['rev'] for f, y in zip(fcff, L)) / 3 * L[-1]['rev']; re = rf + (1 if beta is None else beta) * MRP; w = E / (E + D); raw = w * re + (1 - w) * rd * (1 - TAX)
    return dict(fcf=base, shares=shares, debt=D, cash=bal['cash'], minority=bal['minority'], rf=round(rf, 4), re=round(re, 4), rd=round(rd, 4), we=round(w, 3), guess=[k for k, x in (('int', L[-1]['interest']), ('inc', L[-1]['income'])) if x is None], need=round(min(.12, max(.065, raw)), 3), raw=round(raw, 4), mrp=MRP, end=bal['end'])

def report(dates, close, price, market, sid, years, shares, debt, beta, bal=None, finance=False):
    c = pd.Series(np.asarray(close, float), index=list(dates)).sort_index(); r = risk.monthly(c.index, c.values); r = r[r.index < c.index[-1][:7]]
    out = dict(n=len(r), years=[], hold=[])
    if len(r) < 12: return out
    m = pd.Series(dict(market), dtype=float).sort_index(); m = m.reindex(sorted(set(m.index) | set(c.index))).ffill().reindex(c.index) if len(m) else m
    for y in (3, 5, 10, 0):
        n = y * 12 or len(r)
        if y and len(r) < n: continue
        mon = list(r.index[-n:]); start = c[c.index.str[:7] < mon[0]].index[-1]; w = c[start:]; k = m[start:] if len(m) else m
        out['years'].append(dict(y=y, n=n, start=start, end=c.index[-1], me=stats(w, mon, sid), mk=stats(k, mon, sid) if len(k) and k.notna().all() else None))
    if len(out['years']) > 1 and out['years'][-1]['n'] < out['years'][-2]['n'] + 12: out['years'].pop()       # 全部和上一档几乎一样长, 不重复给
    i = sorted({*range(len(c) - 1, -1, -5), 0, *(c.index.get_loc(x['start']) for x in out['years'])})
    out |= dict(d=[c.index[k] for k in i], s=[round(float(c.iloc[k]), 3) for k in i], m=[None if not len(m) or np.isnan(m.iloc[k]) else round(float(m.iloc[k]), 3) for k in i])
    for n, mo in HOLD:
        if len(c) >= n + 250:
            g = (c.shift(-n) / c - 1).dropna(); out['hold'].append(dict(m=mo, up=round(float((g > 0).mean()), 3), mid=round(float(g.median()), 3), bad=round(float(g.quantile(.1)), 3), mk=None if not len(m) else round(float(((m.shift(-n) / m - 1).dropna() > 0).mean()), 3)))
    Y = [dict(zip(('end', 'pub', 'rev', 'ni', 'cfo', 'capex', 'shares', 'interest', 'income'), y)) for y in years]
    for y in Y: y['fcf'] = y['cfo'] - y['capex'] if y['cfo'] is not None and y['capex'] is not None else None
    out['firm'] = [dict(y=y['end'][:7], rev=y['rev'], ni=y['ni'], fcf=y['fcf']) for y in Y[-10:]]
    L = Y[-3:]
    if bal and not bal['debt'] and (bal['interest'] or 0) > .002 * (L[-1]['rev'] or 0): bal = None       # 付了利息却找不到负债(如卡特彼勒, 用的科目不同): 数据不完整, 不估值
    if sid == 'US' and bal and len(L) == 3 and shares and not finance and all(y['fcf'] is not None and y['rev'] for y in L):
        v = value(L, bal, price, shares, beta)
        if v['fcf'] <= 0: out['nodcf'] = 'neg'
        else: out['dcf'] = v
    elif sid == 'US': out['nodcf'] = 'bank' if finance else 'data'
    else: out['nodcf'] = 'cn'
    return out
