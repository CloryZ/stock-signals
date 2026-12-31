"""生成公开版网站 docs/: 公司名单, 每家公司的数据, 给浏览器用的 Python 代码。文件合并成十来个, 方便上传。数字全部由本机版的函数算出。
.venv/bin/python public/build.py"""
import json, shutil, sqlite3, sys, tempfile, time
from datetime import date, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; HERE = Path(__file__).parent; SITE = ROOT / 'docs'; sys.path.insert(0, str(ROOT))
import long, news, peers as P, stock as N

TMP = Path(tempfile.mkdtemp()); _connect = N.connect
def connect():      # 用临时数据库, 不碰本机的 stocks.db
    N.HERE = TMP
    try: return _connect()
    finally: N.HERE = ROOT
N.model.models = lambda: {}

PARTS = 8
def main():
    db = connect(); exch = {(str(c), t): e for c, _, t, e in json.loads((HERE / 'exchange.json').read_text())['data']}; have = {f.stem for f in (HERE / 'raw').glob('*.json')}; far = json.loads((HERE / 'derived.json').read_text())
    us = json.loads((ROOT / 'us_list.json').read_text())
    with db: db.executemany('insert or ignore into universe values(?,?,?,?,?,?)', [(t, n, 'US', c, '', i) for i, (t, n, c) in enumerate(us)])
    # 股价一律填 1: 只为了走一遍原来的函数, 和股价有关的结果都不写进网站
    end = date.today(); days = [d.isoformat() for d in (end - timedelta(days=k) for k in range(600, -1, -1)) if d.weekday() < 5]; out = SITE / 'data'; out.mkdir(parents=True, exist_ok=True); view, parts = {}, [{} for _ in range(PARTS)]; bad = []; seen = []
    for sid in sorted(have | {k for k in far['stocks']}):
        w = N.info(db, sid)
        if not w: bad.append(sid); continue
        f = HERE / 'raw' / f'{sid}.json'; raw = json.loads(f.read_text()) if f.exists() else dict(at=None, reports=[], basics=[], years=[], op=None, balance=None); ref = w['ref']
        with db:
            db.executemany('insert into prices values(?,?,1,1,1,1,1,null,null)', [(sid, d) for d in days]); db.executemany('insert into years4 values(?,?,?,?,?,?,?,?,?,?)', [(sid, *y) for y in raw['years']])
            if raw['op']: db.execute('insert into op values(?,?,?)', (sid, *raw['op']))
            db.execute('insert into balance values(?,?)', (sid, json.dumps(raw['balance'])))
        N.save_reports(db, sid, raw['reports']); N.save_basics(db, sid, raw['basics'])
        if not N.publish(db, w, False, True): bad.append(sid); continue
        d = json.loads(N.CACHE.pop(sid)); L = d['long']; N.CACHE[sid] = json.dumps(d); fig = {k: v for k, v in P.figures(sid).items() if k in ('grow', 'margin', 'roe', 'debt', 'fy', 'extra')}; N.CACHE.clear()
        last = db.execute('select shares,ttm,eq from basics where symbol=? and pub<? order by period desc,pub desc limit 1', (sid, days[-1])).fetchone() or (None,) * 3
        ok = d['pb'][-1] is not None or d['pe'][-1] is not None; dcf = L.get('dcf')      # 股数和股价对得上时才给每股的数字
        q = db.execute('select op.val from op join basics b on b.symbol=op.symbol and b.period=op.end where op.symbol=? limit 1', (sid,)).fetchone()
        ids, zh, en = P.default(db, sid) if ref in P.data()['sic'] or any(sid in g[2] for g in P.GROUPS) else ([], '', '')
        rep = d['rep'][-1]; v = dict(report=None if rep is None else d['reports'][rep], roe=d['roe'][-1], debt=d['debt'][-1], extra=d['extra'], firm=L.get('firm') or [], nodcf=L.get('nodcf'), dcf=dcf and {k: x for k, x in dcf.items() if k not in ('we', 'need', 'raw')},
                                     shares=last[0] if ok else None, ttm=last[1], eq=last[2], op=q[0] if q and q[0] > 0 else None, fig=fig, peers=[i for i in ids if i in have], basis=[zh, en], far=far['stocks'].get(sid))
        part = None
        if raw['years'] or raw['reports']: part = len(view) % PARTS; parts[part][sid] = {k: raw[k] for k in ('reports', 'basics', 'years', 'op', 'balance')}
        view[sid] = dict(at=raw['at'], part=part, view=v); seen.append(sid)
    E = ['', 'NASDAQ', 'NYSE', 'OTC', 'CBOE']; names = {'Nasdaq': 1, 'NYSE': 2, 'OTC': 3, 'CBOE': 4}; done = set(seen); rows = []
    for t, n, c in us:
        zh, en = N.CN.get(t, ''), N.EN.get(t) or N.tidy(n); rows.append([t, en, '' if zh == en else zh, int(c), names.get(exch.get((c, t)), 0), 1 if t in have and t in done else 2 if t in done else 0, '' if N.tidy(n) == en else N.tidy(n)])
    (SITE / 'data' / 'index.json').write_text(json.dumps(dict(at=max(json.loads((HERE / 'raw' / f'{i}.json').read_text())['at'] for i in have), far=far['at'], ref=P.data()['ref'], count=len(have & done), farCount=len(far['stocks']), exch=E, item=news.ITEM, form=news.FORM, list=rows), ensure_ascii=False, separators=(',', ':')))
    put = lambda name, x: (out / name).write_text(json.dumps(x, ensure_ascii=False, separators=(',', ':')))
    put('view.json', view); [put(f'raw-{i}.json', p) for i, p in enumerate(parts)]
    put('code.json', {f.name: f.read_text() for f in [ROOT / n for n in ('stock.py', 'long.py', 'risk.py', 'model.py', 'peers.py', 'model.json', 'rf.json', 'peers.json')] + [HERE / 'py' / n for n in ('small.py', 'lab.py')]})      # 完整版在浏览器里运行的代码, 和本机版是同一份
    db.close(); shutil.rmtree(TMP); print(len(seen), '家公司,', len(rows), '只股票; 跳过', bad)

main()
