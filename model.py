"""预测模型: 用过去的股价和成交量训练, 预测未来 20 个交易日
  beat 跑赢同一批股票的一半以上   fall 途中跌超 10%   rise 途中涨超 10%
训练和考试由 train.py 完成, 参数存在 model.json。每一年只用那一年以前的数据训练出来的模型, 所以看过去某天时没有偷看未来。
方法: 逻辑回归。它比更复杂的树模型不差, 而且看得出原因。"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.special import ndtri

VOLS = ['vol', 'v5', 'v20', 'v250', 'hl']
GROUP = {'波动': VOLS + ['mx', 'mn', 'skew'], '近期涨跌': ['r1', 'r5', 'r10', 'r20', 'r60', 'r120', 'r250', 'm5', 'm10', 'm20', 'm50', 'm120', 'rsi', 'macd', 'night'], '成交量': ['vr5', 'vr20', 'cv'], '离一年高低点': ['pos', 'dd']}
FEATS = [k for g in GROUP.values() for k in g]

def features(o, h, l, c, v):
    """每个数字都只用当天和以前的数据; 除以波动, 让不同股票可以比较"""
    o, h, l, c, v = (pd.Series(x, dtype=float) for x in (o, h, l, c, v)); r = np.log(c).diff(); F = {}
    s = np.sqrt(r.rolling(60).var() / 2 + r.rolling(250, min_periods=120).var() / 2); F['vol'] = s
    for n in (5, 20): F[f'v{n}'] = r.rolling(n).std() / s
    F['v250'] = r.rolling(250, min_periods=120).std() / s; F['hl'] = np.log(h / l).rolling(20).mean() / s
    for n in (1, 5, 10, 20, 60, 120, 250): F[f'r{n}'] = np.log(c / c.shift(n)) / s / n ** .5
    for n in (5, 10, 20, 50, 120): F[f'm{n}'] = np.log(c / c.rolling(n).mean()) / s
    d = c.diff(); F['rsi'] = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
    e = c.ewm(span=12).mean() - c.ewm(span=26).mean(); F['macd'] = (e - e.ewm(span=9).mean()) / c / s
    F['vr5'] = np.log(v.rolling(5).mean() / v.rolling(60).mean()); F['vr20'] = np.log(v.rolling(20).mean() / v.rolling(250, min_periods=120).mean())
    hi, lo = c.rolling(250, min_periods=120).max(), c.rolling(250, min_periods=120).min(); F['pos'] = (c - lo) / (hi - lo); F['dd'] = np.log(c / hi) / s
    F['mx'], F['mn'], F['skew'] = r.rolling(20).max() / s, r.rolling(20).min() / s, r.rolling(60).skew()
    F['night'] = np.log(o / c.shift()).rolling(20).sum() / s; F['cv'] = r.rolling(20).corr(np.log(v.replace(0, np.nan)).diff())
    return pd.DataFrame(F).replace([np.inf, -np.inf], np.nan)[FEATS]

def score(m, x):
    """一个模型: 每个特征先按训练数据里的排位换成正态分数, 再加权。返回 (可能性, 每个特征的贡献)"""
    g, z = np.linspace(0, 1, len(m['knots'][0])), np.empty_like(x)
    for j, k in enumerate(m['knots']):
        k = np.asarray(k); u = .5 * (np.interp(x[:, j], k, g) - np.interp(-x[:, j], -k[::-1], -g[::-1])) if len(k) else 0
        if len(k): u = np.where(x[:, j] + 1e-7 > k[-1], 1., np.where(x[:, j] - 1e-7 < k[0], 0., u))  # 正好在最高/最低点时, 和训练时的算法一致
        z[:, j] = ndtri(np.clip(u, 1e-7, 1 - 1e-7))
    a = (z - m['mean']) / m['scale'] * m['coef']; return 1 / (1 + np.exp(-(a.sum(1) + m['bias']))), a

_M = {}
def models():
    if not _M: _M.update(json.loads((Path(__file__).parent / 'model.json').read_text()))
    return _M

def predict(market, dates, o, h, l, c, v):
    """每个交易日当时的预测; 历史不够的日子是 None"""
    M, F, yr, n = models()[market], features(o, h, l, c, v), np.array([int(d[:4]) for d in dates]), len(dates); out = {}
    for t, T in M['targets'].items():
        x = F[T['cols']].to_numpy(); p = np.full(n, np.nan); why = [None] * n; good = np.isfinite(x).all(1)
        for y in sorted(set(yr)):
            key = str(min(y, max(map(int, T['years'])))); i = np.flatnonzero(good & (yr == y))
            if key not in T['years'] or not len(i): continue
            p[i], a = score(T['years'][key], x[i])
            if t == 'beat':
                g = np.stack([a[:, [T['cols'].index(k) for k in ks]].sum(1) for ks in GROUP.values()], 1)
                for k, row in zip(i, g): why[k] = [round(float(q), 2) for q in row]
        out[t] = [None if not np.isfinite(q) else round(float(q), 3) for q in p]
        if t == 'beat': out['why'] = why
    return out | dict(groups=list(GROUP), exam=M['exam'])
