"""同行对比: 谁算同行, 以及每家公司的对比数字。
同行的依据: 1) 知名公司按主营业务分组(下面的 GROUPS, 可以自己改); 2) 其余公司用美国证监会的四位行业代码, 不够就放宽到三位, 从中取市值名次最接近的。
每家公司的数字都来自它自己的那一页(stock.CACHE), 所以和单独打开时一样。
peers.json 由 .venv/bin/python peers.py --build <行业代码文件> 生成: 行业代码, 以及美国大公司的营收增长、净利率、净资产收益率中位数。"""
import json, statistics, sys, threading, time
from datetime import datetime, timedelta
from pathlib import Path
import stock as N

FILE, MOST, FIRST = Path(__file__).parent / 'peers.json', 4, 3       # 最多比 4 家, 默认 3 家
GROUPS = [(zh, en, ids.split()) for zh, en, ids in (
    ('大型科技公司', 'Large technology companies', 'AAPL MSFT GOOGL AMZN META'),
    ('芯片', 'Chips', 'NVDA AVGO AMD INTC QCOM MU TXN MRVL ADI'),
    ('芯片设备', 'Chip equipment', 'AMAT LRCX KLAC TER'),
    ('电脑与服务器', 'Computers and servers', 'DELL HPQ HPE SMCI'),
    ('企业软件', 'Business software', 'ORCL CRM ADBE NOW IBM INTU WDAY'),
    ('网络安全', 'Cybersecurity', 'PANW CRWD FTNT ZS'),
    ('网络设备', 'Network equipment', 'CSCO ANET CIEN'),
    ('银行卡与支付', 'Cards and payments', 'V MA AXP PYPL'),
    ('大型银行', 'Large banks', 'JPM BAC WFC C USB PNC'),
    ('投资银行与券商', 'Investment banks and brokers', 'GS MS SCHW IBKR'),
    ('超市与百货', 'Supermarkets and general stores', 'WMT COST TGT KR'),
    ('家装零售', 'Home improvement stores', 'HD LOW FND'),
    ('饮料', 'Drinks', 'KO PEP MNST KDP'),
    ('餐饮', 'Restaurants', 'MCD SBUX CMG YUM'),
    ('大型制药', 'Large drug makers', 'LLY JNJ ABBV MRK PFE BMY'),
    ('生物制药', 'Biotechnology', 'AMGN GILD VRTX REGN BIIB'),
    ('医疗保险', 'Health insurance', 'UNH CVS ELV CI HUM'),
    ('汽车', 'Cars', 'TSLA GM F RIVN'),
    ('石油', 'Oil', 'XOM CVX COP OXY'),
    ('影视娱乐', 'Film and entertainment', 'NFLX DIS CMCSA'),
    ('电信', 'Telecoms', 'TMUS VZ T'),
    ('航空航天与国防', 'Aerospace and defence', 'BA RTX LMT NOC GD'),
    ('航天', 'Space', 'SPCX RKLB BA LMT'),
    ('出行与外卖', 'Travel and delivery apps', 'UBER BKNG ABNB DASH LYFT'),
    ('运动服饰', 'Sportswear', 'NKE LULU DECK UAA'),
    ('日用品', 'Household goods', 'PG CL KMB CHD'),
    ('航空公司', 'Airlines', 'DAL UAL LUV AAL'),
    ('快递', 'Parcel delivery', 'UPS FDX XPO'),
    ('工程与农业机械', 'Construction and farm machinery', 'CAT DE CMI PCAR'),
    ('交易平台', 'Trading platforms', 'COIN HOOD IBKR SCHW'),
    ('金融数据', 'Financial data', 'SPGI MCO MSCI FICO'),
    ('中国互联网公司', 'Chinese internet companies', 'BABA PDD JD BIDU NTES'),
    ('中国电动车', 'Chinese electric cars', 'NIO XPEV LI TSLA'),
    ('芯片（A 股与美股）', 'Chips, China and US', '688981 688256 INTC TXN'),
    ('银行（A 股与美股）', 'Banks, China and US', '600036 JPM BAC WFC'))]

ZH = dict(x.split(' ') for x in '7372 软件|3674 半导体|2834 制药|6029 商业银行|4911 电力|6798 房地产信托|1311 石油天然气开采|6331 财产保险|6021 全国性银行|4931 电力与燃气|6022 州立银行|2911 炼油|3711 汽车|3841 医疗器械|6211 证券经纪|6282 投资管理|1040 金银矿|7370 互联网与数据处理|2836 生物制品|4813 固定通信|4922 天然气输送|6311 人寿保险|2080 饮料|5812 餐饮|1000 金属矿|6200 证券与商品交易所|5331 百货|6324 医疗保险|6199 金融服务|4011 铁路|3663 通信设备|3823 工业仪表|3572 存储设备|7374 数据处理|6411 保险经纪|3826 实验室仪器|7371 编程服务|2840 日化用品|3600 电气设备|3724 飞机发动机|4812 移动通信|3842 医疗用品|7011 酒店|4953 废物处理|3812 导航与探测设备|4924 燃气供应|3312 钢铁|4512 航空运输|8731 研发服务|8071 医学检验|3571 电脑|5961 网络零售|3576 网络设备|2111 烟草|3570 办公设备|7320 征信|5122 药品批发|4610 输油管道|4700 旅行与运输服务|1731 电气工程|4841 付费电视|2086 软饮料|4400 水运|2844 化妆品|3728 飞机零部件|7359 设备租赁|7900 娱乐|4833 电视台|3845 医疗电子设备|3531 工程机械|3678 连接器|3559 专用设备|6321 健康保险|3721 飞机|2000 食品|2060 糖果|5411 超市|5651 服装零售|7841 影视|7990 休闲娱乐'.split('|'))
def data():
    if not hasattr(data, 'd'): data.d = json.loads(FILE.read_text())
    return data.d

def default(db, sid):
    """(同行代码, 依据中文, 依据英文)"""
    for zh, en, ids in GROUPS:
        if sid in ids: return [x for x in ids if x != sid][:FIRST], f'同属“{zh}”，按主营业务分组', f'Same line of business: {en}'
    r = db.execute("select ref from universe where id=? and market='US'", (sid,)).fetchone()
    if not r: return [], '', ''
    S = data()['sic']
    if r[0] not in S:       # 不在前 700 家里, 现查一次
        try: j = N.web(f'https://data.sec.gov/submissions/CIK{int(r[0]):010}.json'); S[r[0]] = [None, j.get('sic') or '', j.get('sicDescription') or '', 9999]
        except Exception: return [], '', ''
    _, code, name, place = S[r[0]]; found = []
    for n in (4, 3):
        if len(found) >= FIRST or code in ('', '7389', '8880'): break          # 其他服务, 存托凭证: 什么公司都有
        near = sorted((abs(p - place), t) for c, (t, k, _, p) in S.items() if t and c != r[0] and k[:n] == code[:n] and t not in found and c in data()['ok'])
        found += [t for _, t in near][:FIRST - len(found)]
    return found, f'按美国证监会行业分类选取：{ZH.get(code, "代码 " + code)}', f'SEC industry: {name.removeprefix("Services-").removeprefix("Retail-").strip()}'

def figures(sid):
    """从这只股票自己那一页的结果里取数"""
    d = json.loads(N.CACHE[sid]); L = d['long']; f = L.get('firm') or []; z = f[-1] if f else {}; o = f[-4] if len(f) > 3 else {}
    y = next((x for x in L['years'] if x['y'] == 5), None); me, mk = (y['me'], y['mk']) if y else ({}, {}); last = lambda k: d[k][-1]
    grow = (z['rev'] / o['rev']) ** (1 / 3) - 1 if z.get('rev') and o.get('rev') and z['rev'] > 0 < o['rev'] else None
    return dict(grow=grow, margin=z['ni'] / z['rev'] if z.get('rev') else None, roe=last('roe'), debt=last('debt'), pe=last('pe'), pop=d.get('pop'),
                ret=me.get('ret'), vol=me.get('vol'), dd=me.get('dd'), fy=z.get('y'), extra=d.get('extra', False), mk=mk and {k: mk[k] for k in ('ret', 'vol', 'dd')})

BUSY, LINE, ERR = set(), threading.Lock(), {}
def fetch(ids):
    """一家一家取, 不并行"""
    for i in ids:
        with LINE:
            db = N.connect()
            try:
                w = N.info(db, i) | dict(ref_symbol=i); now = datetime.now(N.MARKET[w['market']]['tz']); t = N.marked(db, i)
                if w['market'] == 'US' and (not t or now - t > timedelta(hours=12) or not N.marked(db, i + ':years6')): N.job_us(db, w, now, False)
                ERR.pop(i, None)
                if not N.publish(db, w, False, True): ERR[i] = '上市时间较短¦Listed too recently'
            except Exception as e: ERR[i] = str(e) or type(e).__name__; print('peers', i, ERR[i], file=sys.stderr)
            finally: db.close(); BUSY.discard(i)

def peers(sid, chosen=None):
    db = N.connect(); w = N.info(db, sid)
    if not w: return json.dumps(dict(error='未找到该股票。¦This stock was not found.'), ensure_ascii=False)
    ids, zh, en = default(db, sid)
    if chosen is not None: ids = [i for i in dict.fromkeys(chosen) if i != sid][:MOST]
    out, todo = [], []
    for i in [sid] + ids:
        p = N.info(db, i)
        if not p: continue
        n = db.execute('select count(*) from prices where symbol=?', (i,)).fetchone()[0]; t = N.marked(db, i); x = dict(id=i, name=p['name'], en=p['en'], market=p['market'])
        old = p['market'] == 'US' and i != sid and (not t or datetime.now(N.MARKET['US']['tz']) - t > timedelta(hours=12) or not N.marked(db, i + ':years6'))
        if n >= 120 and i not in N.CACHE and i not in BUSY: N.publish(db, p, False, bool(N.marked(db, i + ':reports')))      # 库里有就直接算, 不用排队
        if p['market'] == 'A' and n < 120: x['error'] = 'A 股数据恢复后可用¦Available once the China data source is back'
        elif i in ERR and time.time() - peers.tried.get(i, 0) < 90: x['error'] = ERR[i]
        elif i in BUSY or old or i not in N.CACHE:
            x['wait'] = True
            if i not in BUSY: BUSY.add(i); peers.tried[i] = time.time(); todo.append(i)
        if i in N.CACHE and not x.get('error'): x |= figures(i)
        if i in N.CACHE and i not in BUSY: x.pop('wait', None)
        out.append(x)
    db.close()
    if todo: threading.Thread(target=fetch, args=(todo,), daemon=True).start()
    return json.dumps(dict(id=sid, basis=None if chosen is not None else f'{zh}¦{en}', items=out, ref=data()['ref'], most=MOST, more=any(x.get('wait') for x in out)), ensure_ascii=False)
peers.tried = {}

def build(path):
    """行业代码文件 + 证监会按年份汇总的全部公司数据 -> peers.json"""
    raw = json.loads(Path(path).read_text()); order, tick = {}, {}
    for t, _, c in json.loads((N.HERE / 'us_list.json').read_text()):
        if c not in order: order[c] = len(order); tick[c] = t
    def frame(tag, when):
        time.sleep(.3); j = N.web(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{when}.json'); return {str(x['cik']): x['val'] for x in j['data']}
    def most(y):      # 和 stock.one_name 一样: 各科目里最大的
        out = {}
        for t in N.REVENUE[:4]:
            for c, v in frame(t, y).items(): out[c] = max(v, out.get(c, v))
        return out
    rev = {y: most(y) for y in ('CY2025', 'CY2022')}
    ni, eq = frame('ProfitLoss', 'CY2025') | frame('NetIncomeLossAvailableToCommonStockholdersBasic', 'CY2025') | frame('NetIncomeLoss', 'CY2025'), frame('StockholdersEquity', 'CY2025Q4I')
    have = [c for c in raw if c in ni]; med = lambda v: dict(v=round(statistics.median(v), 4), n=len(v))
    A, B = rev['CY2025'], rev['CY2022']
    ref = dict(grow=med([(A[c] / B[c]) ** (1 / 3) - 1 for c in have if A.get(c, 0) > 0 and B.get(c, 0) > 0]), margin=med([ni[c] / A[c] for c in have if A.get(c, 0) > 0]), roe=med([ni[c] / eq[c] for c in have if eq.get(c, 0) > 0]))
    FILE.write_text(json.dumps(dict(date=datetime.now().date().isoformat(), ref=ref, ok=have, sic={c: [tick.get(c), v['sic'] or '', v['d'] or '', order.get(c, 9999)] for c, v in raw.items()}), ensure_ascii=False))
    print(len(raw), '家,', len(have), '家有年报;', ref)

if __name__ == '__main__' and '--build' in sys.argv: build(sys.argv[-1])
