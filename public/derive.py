"""公开版的历史表现: 只在自己的电脑上运行, 从本机存的股价算出结果, 写进 derived.json。
只写算好的结果(年化收益, 波动, 夏普, 最大回撤, Beta, VaR, 持有上涨的比例, 分组后的月数), 不写股价, 走势, 每月涨跌, 也不写市盈率这类能倒推出股价的数字。
.venv/bin/python public/derive.py"""
import json, math, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import long, risk

def bins(r, v):
    """月涨跌分组: 每组的宽度, 起点, 每组里跌超 VaR 的和其余的月数。和网页原来的分法一样"""
    lo, hi = min(r), max(r); w = next((w for w in (.01, .02, .04, .05, .1, .2) if (hi - lo) / w <= 16), .4); a = math.floor(lo / w + 1e-9); n = math.floor(hi / w + 1e-9) - a + 1; bad, good = [0] * n, [0] * n
    for x in r: (bad if x <= v else good)[min(n - 1, max(0, math.floor(x / w + 1e-9) - a))] += 1
    return dict(w=w, a=a, bad=bad, good=good)

if __name__ == '__main__':
    A, B = sqlite3.connect(ROOT / 'stocks.db'), sqlite3.connect(ROOT / 'checks' / 'total.db'); mk = A.execute("select date,close from market where id='US' order by date").fetchall(); out = {}
    T = [(A, 'symbol', i) for i, in A.execute('select distinct symbol from total')]; have = {i for *_, i in T}; T += [(B, 'id', i) for i, in B.execute('select distinct id from total') if i not in have and i != 'SPY']
    for db, col, sid in sorted(T, key=lambda t: t[2]):
        D, C = zip(*db.execute(f'select date,close from total where {col}=? order by date', (sid,)))
        R = risk.report(D, C, mk, 'US'); L = long.report(D, C, C[-1], mk, 'US', [], None, None, R.get('beta'))
        if not L['years']: continue
        if 'all' in R: R['bins'] = bins(R['all'], R['var'])
        out[sid] = dict(end=D[-1][:7], years=[{k: y[k] for k in ('y', 'n', 'start', 'me', 'mk')} for y in L['years']], hold=L['hold'], risk={k: R[k] for k in ('months', 'var', 'es', 'bins', 'beta', 'pBeta', 'alpha', 'pAlpha', 'r2') if k in R} | ({'n': len(R['x'])} if 'x' in R else {}))
    (Path(__file__).parent / 'derived.json').write_text(json.dumps(dict(at=max(D for D, in A.execute("select max(date) from total")), stocks=out), separators=(',', ':'))); print(len(out), '只', list(out))
