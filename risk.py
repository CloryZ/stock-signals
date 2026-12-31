"""风险: 老师课上的两个方法, 都用月收益率
  CAPM  这只股票的月收益 = Alpha + Beta × 大盘的月收益 + 误差, 用最近 60 个月(和雅虎的 Beta 一样长)
  VaR/ES  把所有月收益从差到好排, 第 5% 的位置是 VaR; 比它更差的那些月份的平均是 ES
两边都减去当月的无风险利率(超额收益), 和课上一样, 所以截距就是 Jensen's Alpha。价格含分红再投资。只用已经结束的月份。"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

LONG, SHORT, MINVAR = 60, 24, 36
NAME = {'US': '标普 500', 'A': '沪深 300'}
RF = json.loads((Path(__file__).parent / 'rf.json').read_text())      # 课上的三个月国债, 每个月用当月的利率
RF_A = .02 / 12       # A 股没有现成的无风险利率数据, 假设每年 2%

def rate(month, market):
    if market == 'A': return RF_A
    return RF.get(month) if month in RF else RF[max(k for k in RF if k < month)] if month > min(RF) else RF[min(RF)]

def monthly(dates, close):
    """每个月最后一天的价格 -> 月收益率"""
    s = pd.Series(np.asarray(close, float), index=list(dates)).sort_index()
    return s.groupby(s.index.str[:7]).last().pct_change().dropna()

def tail(r):
    """(VaR, ES), 和课上表格的算法一样: 位置不是整数时, 在前后两个数之间取"""
    x = np.sort(np.asarray(r)); p = len(x) * .05; k = int(p); v = x[k - 1] * (1 - p + k) + x[k] * (p - k)
    return float(v), float(np.append(x[:k], v).mean())

def capm(y, x):
    f = stats.linregress(x, y); t = f.intercept / f.intercept_stderr
    return dict(beta=f.slope, pBeta=f.pvalue, alpha=f.intercept, pAlpha=float(2 * stats.t.sf(abs(t), len(x) - 2)), r2=f.rvalue ** 2)

def report(dates, close, market, where):
    """market = [(日期, 点位)]。历史不够的部分是 None"""
    now = max(dates)[:7]; r = monthly(dates, close); r = r[r.index < now]; out = dict(name=NAME[where], months=len(r))
    if len(r) >= MINVAR: out['var'], out['es'] = (round(v, 4) for v in tail(r)); out['all'] = [round(float(v), 4) for v in r]
    if market:
        z = pd.concat([r, monthly(*zip(*market))], axis=1, join='inner').iloc[-LONG:]; z = z.sub([rate(m, where) for m in z.index], axis=0)
        if len(z) >= SHORT: out |= {k: round(float(v), 4) for k, v in capm(z.iloc[:, 0], z.iloc[:, 1]).items()} | dict(mon=list(z.index), y=[round(float(v), 4) for v in z.iloc[:, 0]], x=[round(float(v), 4) for v in z.iloc[:, 1]])
    return out
