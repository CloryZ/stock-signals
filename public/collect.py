"""公开版的财报数据: 从美国证监会取每家公司的年报和季报, 用 stock.py 同一套规则整理, 每家在 raw/ 里存成一个小文件。不含任何股价。
.venv/bin/python public/collect.py          全部重取(约几分钟, 每秒最多 5 次请求)
.venv/bin/python public/collect.py AAPL KO  只取这几家"""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import peers, stock as N
OUT = Path(__file__).parent / 'raw'; LOCK, NEXT = threading.Lock(), [0.]

def slow(url, web=N.web):
    with LOCK: t = max(time.time(), NEXT[0]); NEXT[0] = t + .2
    time.sleep(max(0, t - time.time())); return web(url)
PAST = {'2134688': '96021', '2115436': '34088'}      # Sysco, 埃克森美孚: 2026 年换了登记编号, 以前的财报在旧编号下, 合在一起用
def both(url):
    d = slow(url); old = PAST.get(url.split('CIK')[-1].split('.')[0].lstrip('0'))
    if old:
        g = d['facts'].setdefault('us-gaap', {})
        for tag, x in slow(url.split('CIK')[0] + f'CIK{int(old):010}.json')['facts'].get('us-gaap', {}).items():
            for unit, rows in x['units'].items(): g.setdefault(tag, {'units': {}})['units'].setdefault(unit, [])[:0] = rows
    return d
N.web = both

def one(job):
    sid, cik = job
    for turn in range(3):
        try: reps, base, years, op, bal = N.reports_us(cik); break
        except Exception as e:
            if getattr(e, 'code', 0) == 404 or turn == 2: return sid, f'{type(e).__name__} {e}'
            time.sleep(2 * turn + 2)
    if not years and not reps: return sid, 'no annual reports'
    (OUT / f'{sid}.json').write_text(json.dumps(dict(cik=int(cik), at=time.strftime('%Y-%m-%d'), reports=reps, basics=base, years=years, op=op, balance=bal), separators=(',', ':'))); return sid, None

if __name__ == '__main__':
    ids = {t: c for t, _, c in reversed(json.loads((ROOT / 'us_list.json').read_text()))}      # 一家公司有几种股票时, 下面只用名单里的第一种
    want = sys.argv[1:] or [*dict.fromkeys([v[0] for v in sorted(peers.data()['sic'].values(), key=lambda v: v[3]) if v[0]] + [i for _, _, L in peers.GROUPS for i in L if i in ids])]
    t = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as x: res = list(x.map(one, [(i, ids[i]) for i in want if i in ids]))
    bad = [r for r in res if r[1]]; print(len(res) - len(bad), 'saved,', len(bad), 'without data,', round(time.time() - t), 's', flush=True)
    for r in bad: print(*r)
