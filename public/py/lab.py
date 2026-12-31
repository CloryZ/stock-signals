"""在访客的浏览器里运行本机版的同一份计算代码(stock.py 等, 一个字没改)。
取数由 worker.js 完成, 这里只把取到的内容交给原来的函数。密钥不会传进 Python。"""
import json, sys, types, urllib.parse
from datetime import datetime
sys.modules['fcntl'] = types.ModuleType('fcntl')      # 浏览器里没有, 只有 A 股数据源要用
import small; small.install()
import stock as N, peers as P

GOT, RAW = {}, {}
(N.HERE / 'key.txt').write_text('browser')
N.turn = lambda: None
_db = N.connect(); N.connect = lambda: _db

def web(url, form=None):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)); k = q.get('symbol', '') + ' ' + q.get('adjust', '')
    if k not in GOT: raise RuntimeError('no data: ' + k)
    return json.loads(GOT[k])
N.web = web
N.reports_us = lambda cik: RAW.get(cik) or ([], [], [], None, None)

def company(sid, name, cik, raw):
    with _db: _db.execute('replace into universe values(?,?,?,?,?,?)', (sid, name, 'US', cik, '', 0))
    if raw:
        d = json.loads(raw); RAW[cik] = (d['reports'], d['basics'], [tuple(y) for y in d['years']], d['op'] and tuple(d['op']), d['balance'])

def run(sid):
    """和 stock.work 一样的顺序: 取数, 存库, 计算"""
    w = N.info(_db, sid) | dict(ref_symbol=sid); now = datetime.now(N.MARKET['US']['tz'])
    with _db: _db.execute("delete from log where symbol in (?,?,?,?)", (sid + ':reports', sid + ':years6', sid + ':total', 'US:index2'))
    N.job_us(_db, w, now, True)
    for k in [k for k in GOT if not k.startswith('SPY ')]: del GOT[k]
    return N.CACHE[sid] if N.publish(_db, w, False, True) else json.dumps(dict(short=True))

def figures(sid): return json.dumps(P.figures(sid))
