"""给 A 股训练数据加股票: .venv/bin/python -u grow.py [总数, 默认 200]
从所有 2022 年以前上市的 A 股里随机抽, 2018 年以后退市的也在内, 这样不会只挑到后来活下来的公司。
全程一个连接, 一只一只取, 每只之间停 1.5 秒。被限制, 或连续 3 只失败, 就停下不再试。解封后先运行 stock.py --check。
新数据先放在 train.db 的 fresh 表, 检查过才并入 prices。中断后重新运行会接着下载。"""
import fcntl, random, sqlite3, sys, time
from datetime import datetime
import stock

SINCE, UNTIL, PAUSE, MINROWS = '2016-01-01', '2026-12-30', 1.5, 500

def main(total=200, get=stock.bao, wait=True):
    say = lambda *a: print(f'{datetime.now():%m-%d %H:%M:%S}', *a, flush=True)
    if wait:                                   # 现在就占住唯一的连接名额, 网页程序在这期间不会另开连接
        f = open(stock.HERE / '.bao.lock', 'w'); fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); get.door = f
    d = sqlite3.connect(stock.HERE / 'train.db', timeout=60)
    d.execute('create table if not exists fresh(market,id,date,open,high,low,close,volume,primary key(market,id,date))')
    d.execute('create table if not exists names(id primary key,name,ipo,out,ord,rows)')
    have = {x for x, in d.execute("select distinct id from prices where market='A'")}
    if not d.execute('select 1 from names').fetchone():
        L = [x for x in get('query_stock_basic') if x['type'] == '1' and x['ipoDate'] < '2022-01-01' and (x['status'] == '1' or x['outDate'] >= '2018-01-01')]
        if len(L) < 3000: raise RuntimeError(f'名单不完整: {len(L)}')
        say('可抽的股票', len(L), '其中已退市', sum(x['status'] != '1' for x in L))
        L = sorted((x for x in L if x['code'][3:] not in have), key=lambda x: x['code']); random.Random(20261231).shuffle(L)
        with d: d.executemany('insert into names values(?,?,?,?,?,null)', [(x['code'], x['code_name'], x['ipoDate'], x['outDate'], i) for i, x in enumerate(L)])
    n = len(have) + d.execute('select count(*) from names where rows>=?', (MINROWS,)).fetchone()[0]; bad = 0
    for code, name, out in d.execute('select id,name,out from names where rows is null order by ord').fetchall():
        if n >= total: break
        try: R = stock.prices_a(code, SINCE, UNTIL); bad = 0
        except stock.Blocked as e: say('停下:', e); break
        except Exception as e:
            bad += 1; say(code, '失败', str(e)[:80])
            if bad >= 3: say('连续失败 3 次, 停下'); break
            time.sleep(10); continue
        with d:
            if len(R) >= MINROWS: d.executemany("insert or replace into fresh values('A',?,?,?,?,?,?,?)", [(code[3:], *r[:6]) for r in R]); n += 1
            d.execute('update names set rows=? where id=?', (len(R), code))
        say(n, code, name, len(R), '已退市 ' + out if out else '')
        time.sleep(PAUSE if wait else 0)
    if wait:
        import baostock; baostock.logout()
    say('结束, 共', n, '只')

if __name__ == '__main__':
    try: main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
    except stock.Blocked as e: print('停下:', e)
