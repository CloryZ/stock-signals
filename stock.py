"""股票技术信号: 取真实股价和财报 -> 存 SQLite -> 算指标和信号。由 serve.py 调用。
A 股用 BaoStock(免费, 不用注册)。美股股价用 Twelve Data: 没有 key.txt 时只能看苹果; 美股财报用美国证监会官方数据。
信号规则是事先定好的通用参数, 没有为了让历史成绩好看而调整; 训练出来的预测在 model.py。只供学习, 不是投资建议。
更新股票名单: .venv/bin/python stock.py --list
A 股数据源解封后, 马上检查一次: .venv/bin/python stock.py --check"""
import bisect, contextlib, fcntl, gzip, io, json, re, socket, sqlite3, sys, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request
import numpy as np
import long, model, risk
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
COST = 0.001      # 每次买或卖的成本 0.1%
AHEAD = 20        # 检验信号之后 20 个交易日的涨跌
WARM = 60         # 指标需要的预热天数
YEARS = 10        # A 股取最近 10 年
MARKET = {'A': dict(unit='¥', tz=ZoneInfo('Asia/Shanghai'), close=15), 'US': dict(unit='$', tz=ZoneInfo('America/New_York'), close=16)}
CN = dict(zip('AAPL MSFT NVDA GOOGL AMZN META TSLA TSM AVGO AMD INTC NFLX ORCL QCOM MU ASML ARM ADBE CRM CSCO IBM BABA PDD JD BIDU NTES NIO XPEV LI BILI JPM BAC GS V MA KO PEP MCD SBUX NKE DIS WMT COST PFE LLY JNJ XOM BA UBER COIN PLTR SPCX'.split(),
    '苹果 微软 英伟达 谷歌 亚马逊 Meta 特斯拉 台积电 博通 AMD 英特尔 奈飞 甲骨文 高通 美光 阿斯麦 Arm 奥多比 赛富时 思科 IBM 阿里巴巴 拼多多 京东 百度 网易 蔚来 小鹏汽车 理想汽车 哔哩哔哩 摩根大通 美国银行 高盛 Visa 万事达 可口可乐 百事 麦当劳 星巴克 耐克 迪士尼 沃尔玛 好市多 辉瑞 礼来 强生 埃克森美孚 波音 优步 Coinbase Palantir SpaceX'.split()))

EN = dict(zip(CN, 'Apple|Microsoft|Nvidia|Alphabet (Google)|Amazon|Meta|Tesla|TSMC|Broadcom|AMD|Intel|Netflix|Oracle|Qualcomm|Micron|ASML|Arm|Adobe|Salesforce|Cisco|IBM|Alibaba|PDD|JD.com|Baidu|NetEase|NIO|XPeng|Li Auto|Bilibili|JPMorgan Chase|Bank of America|Goldman Sachs|Visa|Mastercard|Coca-Cola|PepsiCo|McDonald\'s|Starbucks|Nike|Disney|Walmart|Costco|Pfizer|Eli Lilly|Johnson & Johnson|ExxonMobil|Boeing|Uber|Coinbase|Palantir|SpaceX'.split('|')))
MORE = [x.split(' ', 1) for x in '''BRK-B 伯克希尔|Berkshire Hathaway
CAT 卡特彼勒|Caterpillar
DE 迪尔|Deere
SNOW Snowflake|Snowflake
TXN 德州仪器|Texas Instruments
MRVL 迈威尔|Marvell
ADI 亚德诺|Analog Devices
AMAT 应用材料|Applied Materials
LRCX 泛林集团|Lam Research
KLAC 科磊|KLA
TER 泰瑞达|Teradyne
DELL 戴尔|Dell
HPQ 惠普|HP
HPE 慧与|HPE
SMCI 超微电脑|Supermicro
NOW ServiceNow|ServiceNow
INTU 财捷|Intuit
WDAY Workday|Workday
PANW 派拓网络|Palo Alto Networks
CRWD CrowdStrike|CrowdStrike
FTNT 飞塔|Fortinet
ZS Zscaler|Zscaler
ANET Arista|Arista
CIEN 讯远通信|Ciena
AXP 美国运通|American Express
PYPL PayPal|PayPal
WFC 富国银行|Wells Fargo
C 花旗|Citigroup
USB 美国合众银行|US Bancorp
PNC PNC 金融|PNC
MS 摩根士丹利|Morgan Stanley
SCHW 嘉信理财|Charles Schwab
IBKR 盈透证券|Interactive Brokers
TGT 塔吉特|Target
KR 克罗格|Kroger
HD 家得宝|Home Depot
LOW 劳氏|Lowe's
FND Floor & Decor|Floor & Decor
MNST 怪物饮料|Monster Beverage
KDP Keurig Dr Pepper|Keurig Dr Pepper
CMG Chipotle|Chipotle
YUM 百胜餐饮|Yum! Brands
ABBV 艾伯维|AbbVie
MRK 默沙东|Merck
BMY 百时美施贵宝|Bristol Myers Squibb
AMGN 安进|Amgen
GILD 吉利德|Gilead
VRTX 福泰制药|Vertex
REGN 再生元|Regeneron
BIIB 渤健|Biogen
UNH 联合健康|UnitedHealth
CVS CVS 健康|CVS Health
ELV Elevance|Elevance
CI 信诺|Cigna
HUM 哈门那|Humana
GM 通用汽车|General Motors
F 福特|Ford
RIVN Rivian|Rivian
CVX 雪佛龙|Chevron
COP 康菲石油|ConocoPhillips
OXY 西方石油|Occidental
CMCSA 康卡斯特|Comcast
TMUS T-Mobile|T-Mobile
VZ 威瑞森|Verizon
T AT&T|AT&T
RTX 雷神技术|RTX
LMT 洛克希德·马丁|Lockheed Martin
NOC 诺斯罗普·格鲁曼|Northrop Grumman
GD 通用动力|General Dynamics
RKLB 火箭实验室|Rocket Lab
BKNG 缤客|Booking
ABNB 爱彼迎|Airbnb
DASH DoorDash|DoorDash
LYFT Lyft|Lyft
LULU 露露乐蒙|Lululemon
DECK 德克斯户外|Deckers
UAA 安德玛|Under Armour
PG 宝洁|Procter & Gamble
CL 高露洁|Colgate
KMB 金佰利|Kimberly-Clark
CHD Church & Dwight|Church & Dwight
DAL 达美航空|Delta
UAL 美国联合航空|United Airlines
LUV 西南航空|Southwest
AAL 美国航空|American Airlines
UPS UPS|UPS
FDX 联邦快递|FedEx
XPO XPO|XPO'''.split('\n')]
CN |= {k: v.split('|')[0] for k, v in MORE}; EN |= {k: v.split('|')[1] for k, v in MORE}
EN |= {'688981': 'SMIC', '600519': 'Kweichow Moutai', '300750': 'CATL', '002594': 'BYD', '601318': 'Ping An Insurance', '600036': 'China Merchants Bank', '601398': 'ICBC', '601939': 'China Construction Bank', '601288': 'Agricultural Bank of China', '601988': 'Bank of China',
       '000858': 'Wuliangye', '000333': 'Midea Group', '000651': 'Gree Electric', '600900': 'China Yangtze Power', '601857': 'PetroChina', '600028': 'Sinopec', '601088': 'China Shenhua', '002415': 'Hikvision', '000002': 'China Vanke', '600276': 'Hengrui Pharma', '688041': 'Hygon', '688256': 'Cambricon',
       '002475': 'Luxshare', '000725': 'BOE Technology', '601899': 'Zijin Mining', '600030': 'CITIC Securities', '300059': 'East Money', '002230': 'iFlytek', '601012': 'LONGi', '000063': 'ZTE'}
def tidy(name):
    """证监会名单里的公司名多是全大写, 还带注册地后缀"""
    name = re.sub(r'\s*/[A-Z]{2,3}/?$|/$', '', name.strip())
    return ' '.join({'CO': 'Co', 'OF': 'of'}.get(w, w) if len(w) < 3 or not w.isupper() else w.capitalize() for w in name.split()) if name.isupper() else name

def connect():
    db = sqlite3.connect(HERE / 'stocks.db', timeout=30)
    for t in ('prices(symbol,date,open,high,low,close,volume,pe,pb,primary key(symbol,date))', 'log(symbol primary key,fetched)',
              'reports(symbol,period,pub,rev,ni,cfo,rev0,ni0,primary key(symbol,period,pub))',
              'basics(symbol,period,pub,eq,debt,ttm,shares,primary key(symbol,period,pub))',
              'op(symbol primary key,end,val)', 'years4(symbol,end,pub,rev,ni,cfo,capex,shares,interest,income,primary key(symbol,end))', 'balance(symbol primary key,json)', 'total(symbol,date,close,primary key(symbol,date))', 'universe(id primary key,name,market,ref,ipo,rank)', 'recent(id primary key,seen)', 'market(id,date,close,primary key(id,date))'):
        db.execute('create table if not exists ' + t)
    if 'pb' not in [x[1] for x in db.execute('pragma table_info(prices)')]: db.execute('alter table prices add column pb')
    return db

def web(url, form=None):
    q = urllib.request.Request(url, urllib.parse.urlencode(form).encode() if form else None, headers={'User-Agent': 'stock-signals/1.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(q, timeout=40) as r:
        b = r.read()
        return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b)

# ---------- BaoStock ----------
# 官方规定: 不能并发连接, 每天不超过 5 万次请求; 违反会进黑名单, 要联系管理员解封(QQ 群或邮箱, 要提供自己的互联网 IP)。https://www.baostock.com/blacklist
# 所以: 全程只用一个连接(别的进程也不能再开), 每天最多 5000 次, 进了黑名单就停下, 24 小时内不再连接, 之后每天只登录一次看解封没有。正在等的搜索优先于后台补数据。
DAILY = 5000
class Blocked(RuntimeError): pass

class Wire:
    """服务器断开时报错。原来的库遇到断线会一直空转"""
    def __init__(self, s): self.s = s
    def send(self, b): return self.s.sendall(b)
    def recv(self, n):
        b = self.s.recv(n)
        if not b: raise ConnectionError('连接断开')
        return b
    def close(self): self.s.close()
    def settimeout(self, t): self.s.settimeout(t)

class Bao:
    lock, waiting, used, door = threading.Lock(), 0, 0, None
    def login(self):
        import baostock as bs, baostock.common.context as ctx
        if time.time() - self.used < 60: return bs
        if not self.door:
            f = open(HERE / '.bao.lock', 'w')
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: f.close(); raise Blocked('另一个程序正在使用 A 股数据源，请先将其关闭再重试。¦Another program is using the data source for mainland China stocks. Close it and try again.')
            self.door = f
        if hasattr(ctx, 'default_socket'):
            with contextlib.suppress(Exception): ctx.default_socket.settimeout(5); bs.logout()
            with contextlib.suppress(Exception): ctx.default_socket.close()
        socket.setdefaulttimeout(30)
        try: a = bs.login()
        finally: socket.setdefaulttimeout(None)
        if a.error_code == '10001011': self.block()
        if a.error_code != '0': raise RuntimeError('BaoStock 登录失败: ' + a.error_msg)
        ctx.default_socket = Wire(ctx.default_socket)
        return bs
    def block(self):
        db = connect(); year = str(date.today().year)
        n = 1 + db.execute("select count(*) from log where symbol like ?", (f'bao:block:{year}:%',)).fetchone()[0]
        until = datetime.now() + timedelta(hours=24)
        with db: mark(db, f'bao:block:{year}:{n}', until)
        db.close(); self.check()
    def check(self):
        db = connect(); now = datetime.now(); day = 'bao:calls:' + now.date().isoformat()
        u = [datetime.fromisoformat(t) for t, in db.execute("select fetched from log where symbol like 'bao:block:%'")]
        n = int((db.execute('select fetched from log where symbol=?', (day,)).fetchone() or [0])[0])
        if u and max(u) > now: db.close(); raise Blocked('A 股数据源限制了当前网络，需联系管理员恢复。¦The data source for mainland China stocks is blocking this network; its administrator must restore access.')
        if n >= DAILY: db.close(); raise Blocked('今日的 A 股数据获取次数已用完，明日自动恢复。¦The daily limit for mainland China data has been reached. It resets tomorrow.')
        with db: db.execute('replace into log values(?,?)', (day, n + 1))
        db.close()
    def __call__(self, name, urgent=False, **kw):
        if urgent: Bao.waiting += 1
        else:
            while Bao.waiting: time.sleep(.05)
        try:
            with self.lock:
                for last in (False, True):
                    self.check()
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            r = getattr(self.login(), name)(**kw); out = []
                            while r.error_code == '0' and r.next(): out.append(dict(zip(r.fields, r.get_row_data())))
                        if r.error_code != '0': raise RuntimeError('BaoStock: ' + r.error_msg)
                        self.used = time.time()
                        return out
                    except Blocked: raise
                    except Exception:
                        self.used = 0        # 重新登录再试一次
                        if last: raise
        finally:
            if urgent: Bao.waiting -= 1
bao = Bao()

def recheck():
    """只登录一次: 解封了就恢复使用, 没解封就再停 24 小时"""
    try: bao.login()
    except Blocked as e: return str(e)
    import baostock; baostock.logout(); db = connect(); now = datetime.now().isoformat(timespec='seconds')
    with db: db.execute("update log set fetched=? where symbol like 'bao:block:%' and fetched>?", (now, now))
    db.close(); bao.used = 0; return '已经解封, A 股数据可以用了。'

def prices_a(ref, start, end, urgent=False):
    # adjustflag=2: 前复权, 最新价等于真实价格; tradestatus=1: 去掉停牌日
    q = bao('query_history_k_data_plus', urgent, code=ref, fields='date,open,high,low,close,volume,peTTM,pbMRQ,tradestatus', start_date=str(start), end_date=str(end), frequency='d', adjustflag='2')
    return [(x['date'], *(float(x[k]) for k in ('open', 'high', 'low', 'close')), int(x['volume'] or 0), *(float(x[k]) if x[k] else None for k in ('peTTM', 'pbMRQ'))) for x in q if x['tradestatus'] == '1']

def report_a(ref, y, q, urgent=False):
    """一季财报(年初至今累计): 报告期, 公布日, 营收, 净利润, 经营现金流。营收 = 净利润 / 净利率"""
    p = bao('query_profit_data', urgent, code=ref, year=y, quarter=q)
    if not p or not p[0]['netProfit'] or not float(p[0]['npMargin'] or 0): return None
    p, c = p[0], (bao('query_cash_flow_data', urgent, code=ref, year=y, quarter=q) or [{}])[0]
    ni = float(p['netProfit'])
    return (p['statDate'], p['pubDate'], ni / float(p['npMargin']), ni, ni * float(c['CFOToNP']) if c.get('CFOToNP') else None, None, None)

CALLS, GATE = [], threading.Lock()
def turn():
    """免费密钥每分钟限 8 次: 到了 8 次就等, 不去撞上限"""
    with GATE:
        while True:
            t = time.time(); CALLS[:] = [x for x in CALLS if t - x < 61]
            if len(CALLS) < 8: CALLS.append(t); return
            time.sleep(CALLS[0] + 61.2 - t)

def prices_us(symbol, adjust='splits'):
    f = HERE / 'key.txt'
    key = (f.read_text().strip() if f.exists() else '') or 'demo'
    if key == 'demo' and symbol != 'AAPL':
        raise RuntimeError('查看美股需要免费密钥，目前仅可查看苹果。请在 twelvedata.com/register 注册，将密钥粘贴到 stock-signals 文件夹的 key.txt 中并保存，然后重新搜索。¦US stocks need a free key; only Apple is available without one. Register at twelvedata.com/register, paste the key into key.txt in the stock-signals folder, save it and search again.')
    if not (key.isascii() and key.isalnum()):      # 不像密钥就不发出去
        raise RuntimeError('key.txt 中的内容不是有效密钥。请清空该文件，仅粘贴 twelvedata.com/account/api-keys 页面上的字母和数字，保存后重新搜索。¦key.txt does not contain a valid key. Clear the file, paste only the letters and digits shown at twelvedata.com/account/api-keys, save it and search again.')
    if len(symbol) > 2 and symbol[-2] == '-': symbol = symbol[:-2] + '.' + symbol[-1]    # BRK-B -> BRK.B
    turn()
    try: d = web('https://api.twelvedata.com/time_series?' + urllib.parse.urlencode(dict(symbol=symbol, interval='1day', outputsize=5000, adjust=adjust, apikey=key)))
    except urllib.error.HTTPError as e: d = dict(code=e.code)
    say = {401: '密钥无效。请在 twelvedata.com/account/api-keys 重新复制，粘贴到 key.txt 并保存，然后重新搜索。¦The key was not accepted. Copy it again from twelvedata.com/account/api-keys into key.txt, save it and search again.',
           403: '免费密钥不支持查看该股票。¦The free key does not cover this stock.', 404: '数据源没有该股票的数据，或免费密钥不支持。¦The data source has no data for this stock, or the free key does not cover it.', 429: '查询过于频繁。免费密钥每分钟限 8 次、每天限 800 次，请一分钟后重试。¦Too many requests. The free key allows 8 per minute and 800 per day; try again in a minute.'}
    if d.get('code') in say: raise RuntimeError(say[d['code']])
    if d.get('status') != 'ok': raise RuntimeError('Twelve Data: ' + d.get('message', '取数失败').replace(key, '***'))
    return [(v['datetime'], *(float(v[k]) for k in ('open', 'high', 'low', 'close')), int(v.get('volume') or 0), None, None) for v in d['values']]

def reports_us(cik):
    """美国证监会官方财报; 去年同期的数字取自同一份文件, 不受后来重述影响。返回 (财报, 基本面)"""
    g = web(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010}.json')['facts'].get('us-gaap', {})
    one_name(g); day, files = date.fromisoformat, {}
    for item, tags in (('rev', ('Revenues',)), ('ni', ('NetIncomeLoss',)), ('cfo', ('NetCashProvidedByUsedInOperatingActivities',))):
        for t in tags:
            for v in g.get(t, {}).get('units', {}).get('USD', []):
                if v['form'] in ('10-Q', '10-K') and 'start' in v:
                    files.setdefault((v['accn'], v['filed']), {}).setdefault(item, {})[(day(v['start']), day(v['end']))] = v['val']
    out = []
    for (_, filed), f in files.items():
        if 'ni' not in f or 'rev' not in f: continue
        end = max(e for _, e in f['ni'])
        span = max(((s, e) for s, e in f['ni'] if e == end and (e - s).days < 380 and (s, e) in f['rev']), key=lambda x: x[1] - x[0], default=None)      # 亚马逊的季报同时给出 12 个月的利润, 要选营收也有的那一段
        if span is None: continue
        ago = [k for k in f['ni'] if 350 < (end - k[1]).days < 380 and abs((k[1] - k[0]) - (span[1] - span[0])).days < 12]
        near = lambda d, k: next((v for (s, e), v in d.items() if k and s == k[0] and e == k[1]), None)
        k = ago[0] if ago else None
        if near(f['rev'], span) is None: continue
        out.append((end.isoformat(), filed, near(f['rev'], span), f['ni'][span], near(f.get('cfo', {}), span), near(f['rev'], k), near(f['ni'], k)))
    return out, basics_us(g, files), years_us(g), ttm_us(g, 'OperatingIncomeLoss'), balance_us(g)

INCOME = ('InvestmentIncomeInterest', 'InterestIncomeOther', 'InvestmentIncomeInterestAndDividend', 'InvestmentIncomeNet')      # 现金和债券赚到的利息
INTEREST = ('InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseDebt', 'InterestPaidNet', 'InterestPaid')

def years_us(g):
    """每个财年: 营收, 净利润, 经营现金流, 资本支出, 股数。同一年有多份文件时用最新的; 也记下第一次公布的日期"""
    day, Y = date.fromisoformat, {}
    for k, unit, tags in (('rev', 'USD', ('Revenues',)), ('ni', 'USD', ('NetIncomeLoss',)),
                          ('cfo', 'USD', ('NetCashProvidedByUsedInOperatingActivitiesContinuingOperations', 'NetCashProvidedByUsedInOperatingActivities')),
                          ('capex', 'USD', ('PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquirePropertyPlantAndEquipment')),
                          ('interest', 'USD', INTEREST[::-1]), ('income', 'USD', INCOME[::-1]), ('shares', 'shares', ('WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfDilutedSharesOutstanding'))):
        for t in tags:          # 排在后面的科目优先
            got = {}
            for v in g.get(t, {}).get('units', {}).get(unit, []):
                if v['form'].startswith('10-K') and 'start' in v and 350 < (day(v['end']) - day(v['start'])).days < 380:
                    if v['end'] not in got or v['filed'] >= got[v['end']][0]: got[v['end']] = (v['filed'], v['val'])
                    y = Y.setdefault(v['end'], {}); y['pub'] = min(y.get('pub', '9'), v['filed'])
            for e, (_, x) in got.items(): Y[e][k] = x
    return [(e, y['pub'], *(y.get(k) for k in ('rev', 'ni', 'cfo', 'capex', 'shares', 'interest', 'income'))) for e, y in sorted(Y.items()) if 'ni' in y]

def balance_us(g):
    """最近一期的有息负债, 现金和有价证券, 少数股东权益, 最近一年利息。不含租赁负债, 也不含对其他公司的长期股权投资"""
    at = {}
    for t, u in g.items():
        for v in u.get('units', {}).get('USD', []):
            if v['form'] in ('10-Q', '10-K') and 'start' not in v: at.setdefault(t, {})[v['end']] = v['val']
    ends = at.get('Assets') or at.get('StockholdersEquity')
    if not ends: return None
    e = max(ends); one = lambda *ts: next((at[t][e] for t in ts if e in at.get(t, {})), None); z = lambda x: x or 0
    now = one('LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent'); short = one('ShortTermBorrowings', 'CommercialPaper'); far = one('LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'); whole = one('LongTermDebt')
    debt = max(z(whole), z(far) + z(now)) + z(short)
    if one('DebtCurrent') is not None: debt = max(debt, z(far) + one('DebtCurrent'))
    if not debt: debt = z(one('ConvertibleDebtNoncurrent', 'ConvertibleLongTermNotesPayable', 'ConvertibleNotesPayableNoncurrent')) + z(one('ConvertibleDebtCurrent', 'ConvertibleNotesPayableCurrent')) + z(one('LongTermLineOfCredit'))      # 只有可转债或银行贷款的公司
    cash = one('CashCashEquivalentsAndShortTermInvestments')
    if cash is None: cash = z(one('CashAndCashEquivalentsAtCarryingValue')) + z(one('MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent', 'ShortTermInvestments', 'DebtSecuritiesCurrent'))
    cash += z(one('MarketableSecuritiesNoncurrent', 'AvailableForSaleSecuritiesDebtSecuritiesNoncurrent'))
    got = [x for x in (ttm_us(g, t) for t in INTEREST) if x and x[0] >= str(int(e[:4]) - 1) + e[4:]]
    return dict(end=e, debt=debt, cash=cash, minority=z(one('MinorityInterest')), interest=max(got)[1] if got else None)

def ttm_us(g, tag):
    """最近一年的合计 = 今年至今 + 上一财年 - 去年同期。返回 (截止日, 数值)"""
    day, V = date.fromisoformat, {}
    for v in sorted(g.get(tag, {}).get('units', {}).get('USD', []), key=lambda v: v['filed']):
        if v['form'] in ('10-Q', '10-K') and 'start' in v: V[(day(v['start']), day(v['end']))] = v['val']
    if not V: return None
    end = max(e for _, e in V); a, x = min(((s, v) for (s, e), v in V.items() if e == end and (end - s).days < 380), key=lambda t: t[0], default=(None, None))
    if a is None: return None
    if (end - a).days > 350: return end.isoformat(), x
    year = [v for (s, e), v in V.items() if abs((e - a).days) < 12 and 350 < (e - s).days < 380]
    ago = [v for (s, e), v in V.items() if 350 < (end - e).days < 380 and abs(((e - s) - (end - a)).days) < 12]
    return (end.isoformat(), x + year[0] - ago[0]) if year and ago else None

def financial(db, w, debt):
    """银行, 券商, 保险, 房地产信托: 现金流估值不适用。看证监会的行业代码(60-64, 67 开头); 名单里没有的, 看有没有公布营业利润"""
    if w['market'] != 'US': return False
    if not SIC: SIC.update({k: v[1] or '' for k, v in json.loads((Path(__file__).parent / 'peers.json').read_text())['sic'].items()} or {'': ''})
    c = SIC.get(str(int(w['ref'])))
    return c[:2] in ('60', '61', '62', '63', '64', '67') if c else bool(debt and debt >= .85 and not db.execute('select 1 from op where symbol=?', (w['id'],)).fetchone())
SIC = {}

REVENUE = ('Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'RegulatedAndUnregulatedOperatingRevenue', 'SalesRevenueNet', 'RevenuesNetOfInterestExpense')      # 最后一个: 银行和券商
PROFIT = ('NetIncomeLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic', 'ProfitLoss')

def one_name(g):
    """公司会换填报科目(卡特彼勒 2011 年以后不再用 NetIncomeLoss), 只认一个科目就会停在旧数据上。
    同一份文件同一段时间: 营收取各科目中最大的(总收入 >= 客户合同收入), 净利润按 PROFIT 的顺序取第一个有的。结果写回 Revenues 和 NetIncomeLoss"""
    for name, tags, best in (('Revenues', REVENUE, True), ('NetIncomeLoss', PROFIT, False)):
        M = {}
        for t in tags:
            for v in g.get(t, {}).get('units', {}).get('USD', []):
                if v['form'][:4] not in ('10-Q', '10-K') or 'start' not in v: continue
                k = (v['accn'], v['start'], v['end'])
                if k not in M or (best and v['val'] > M[k]['val']): M[k] = v
        if M: g[name] = {'units': {'USD': list(M.values())}}
    fix_shares(g)

def fix_shares(g):
    """有的公司(如麦当劳)把股数按百万或千股填报。用 净利润 / 每股收益 核对单位, 对不上就换算成股"""
    usd = {(v['accn'], v.get('start'), v['end']): v['val'] for v in g.get('NetIncomeLoss', {}).get('units', {}).get('USD', [])}; eps = {}
    for t in ('EarningsPerShareDiluted', 'EarningsPerShareBasic'):
        for v in g.get(t, {}).get('units', {}).get('USD/shares', []): eps[(v['accn'], v.get('start'), v['end'])] = v['val']
    for t in ('WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfDilutedSharesOutstanding'):
        L = g.get(t, {}).get('units', {}).get('shares', []); left, good = [], []
        for v in L:
            k = (v['accn'], v.get('start'), v['end']); n, e = usd.get(k), eps.get(k)
            if not v['val'] or not n or not e or abs(e) < .03: left.append(v); continue
            r = n / e / v['val']; v['val'] *= 1e6 if r > 3e4 else 1e3 if r > 30 else 1; good.append(v['val'])
        if good:
            mid = sorted(good)[len(good) // 2]
            for v in left:
                if v['val'] and mid / v['val'] > 300: v['val'] *= 1e6 if mid / v['val'] > 3e4 else 1e3

def basics_us(g, files):
    """净资产, 负债率, 最近一年净利润, 股数。最近一年净利润 = 今年至今 + 去年全年 - 去年同期"""
    day, at, shares, years, out = date.fromisoformat, {}, {}, [], []
    for t in ('StockholdersEquity', 'Assets', 'Liabilities', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'):
        for v in g.get(t, {}).get('units', {}).get('USD', []): at[(t, v['accn'], v['end'])] = v['val']
    for t in ('WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfDilutedSharesOutstanding'):
        for v in sorted(g.get(t, {}).get('units', {}).get('shares', []), key=lambda v: v.get('start', ''), reverse=False): shares[(v['accn'], v['end'])] = v['val']      # 留最短的一段
    for v in g.get('NetIncomeLoss', {}).get('units', {}).get('USD', []):
        if 'start' in v and 350 < (day(v['end']) - day(v['start'])).days < 380: years.append((v['end'], v['filed'], v['val']))
    for (accn, filed), f in files.items():
        if 'ni' not in f: continue
        end = max(e for _, e in f['ni']); s = min(s for s, e in f['ni'] if e == end and (end - s).days < 380); ni, p = f['ni'][(s, end)], end.isoformat()
        if (end - s).days > 350: ttm = ni
        else:
            ago = [v for (a, b), v in f['ni'].items() if 350 < (end - b).days < 380 and abs((b - a) - (end - s)).days < 12]
            fy = [y for y in years if y[1] <= filed and abs((day(y[0]) - s).days) < 12]
            ttm = ni + max(fy, key=lambda y: y[1])[2] - ago[0] if ago and fy else None
        eq, assets, debt = at.get(('StockholdersEquity', accn, p), at.get(('StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest', accn, p))), at.get(('Assets', accn, p)), at.get(('Liabilities', accn, p))
        if debt is None and assets is not None: whole = at.get(('StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest', accn, p), eq); debt = None if whole is None else assets - whole
        out.append((p, filed, eq, debt / assets if assets and debt is not None else None, ttm, shares.get((accn, p))))
    return out

def valuation(db, w, d, c, pe, pb):
    """每个交易日当时的市盈率, 市净率, 净资产收益率(最近一年), 负债率。不计分"""
    B = [dict(zip(('period', 'pub', 'eq', 'debt', 'ttm', 'shares'), r)) for r in db.execute('select period,pub,eq,debt,ttm,shares from basics where symbol=? order by pub,period', (w['id'],))]
    kn = known(d, B); debt = [None if k is None else B[k]['debt'] for k in kn]
    if w['market'] == 'A': return pe, pb, [b / p if p and b else None for p, b in zip(pe, pb)], debt
    cut = max((b['pub'] for a, b in zip(B, B[1:]) if a['shares'] and b['shares'] and not .67 < b['shares'] / a['shares'] < 1.5), default='')      # 拆股以前的股数和现在的股价对不上
    pe, pb, roe = [], [], []
    for day, price, k in zip(d, c, kn):
        b = B[k] if k is not None else {}; n = b.get('shares') if day > cut and '-' not in w['id'] else None; t, e = b.get('ttm'), b.get('eq')
        pe.append(price * n / t if n and t else None); pb.append(price * n / e if n and e and e > 0 else None); roe.append(t / e if t is not None and e and e > 0 else None)
    return pe, pb, roe, debt

def grade(db, sid):
    """给每份财报打分: 四项各 +1/0/-1, 合计 >=2 记为偏好(+1), <=-2 记为偏差(-1)"""
    rows = db.execute('select period,pub,rev,ni,cfo,rev0,ni0 from reports where symbol=? order by pub,period', (sid,)).fetchall()
    past, out = {r[0]: r for r in rows}, []
    for p, pub, rev, ni, cfo, rev0, ni0 in rows:
        if rev0 is None:
            o = past.get(f'{int(p[:4]) - 1}{p[4:]}')
            if o: rev0, ni0 = o[2], o[3]
        yr = rev / rev0 - 1 if rev0 and rev0 > 0 else None
        yn = ni / ni0 - 1 if ni0 and ni0 > 0 else None
        m = ni / rev if rev else None; dm = m - ni0 / rev0 if rev and rev0 and ni0 is not None else None      # 还没有营收的公司没有净利率
        cash = cfo / ni if cfo is not None and ni > 0 and rev and ni / rev > .01 else None      # 亏损或利润接近零时, 这个比值没有意义
        step = lambda x, lo, hi: 0 if x is None else 1 if x > hi else -1 if x < lo else 0
        v = [step(yr, -.05, .05), step(yn, -.05, .05), step(dm, -.005, .005), step(cash, .5, 1) if cash is not None else -1 if cfo is not None and cfo < 0 else 0]      # 改看经营现金流是流入还是流出
        t = sum(v)
        out.append(dict(period=p, pub=pub, rev=yr, ni=yn, margin=m, dm=dm, cash=cash, cf=None if cfo is None else 1 if cfo > 0 else -1, v=v, s=1 if t >= 2 else -1 if t <= -2 else 0))
    return out

def known(dates, reps):
    """每个交易日当时能看到的最新财报: 公布后的下一个交易日才算数"""
    out, j, cur = [], 0, None; old = {}
    for d in dates:
        while j < len(reps) and reps[j]['pub'] < d:
            if cur is None or reps[j]['period'] >= reps[cur]['period']: cur = j
            j += 1
        if cur is not None and cur not in old: old[cur] = (date.fromisoformat(reps[cur]['period']) + timedelta(days=STALE)).isoformat()
        out.append(cur if cur is not None and d <= old[cur] else None)      # 太旧的财报不能和现在的股价放在一起
    return out
STALE = 500      # 天

def sma(x, n):
    return [None if i < n - 1 else sum(x[i - n + 1:i + 1]) / n for i in range(len(x))]

def ema(x, n):
    out, k, e = [None] * len(x), 2 / (n + 1), None
    first = next(i for i, v in enumerate(x) if v is not None)
    for i in range(first + n - 1, len(x)):
        e = sum(x[first:first + n]) / n if e is None else x[i] * k + e * (1 - k)
        out[i] = e
    return out

def rsi(x, n=14):
    out, up, dn = [None] * len(x), 0, 0
    for i in range(1, len(x)):
        d = x[i] - x[i - 1]; u, v = max(d, 0), max(-d, 0)
        if i <= n: up += u / n; dn += v / n
        else: up = (up * (n - 1) + u) / n; dn = (dn * (n - 1) + v) / n
        if i >= n: out[i] = 100 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out

def indicators(c):
    m5, m10, m20, m50, r = sma(c, 5), sma(c, 10), sma(c, 20), sma(c, 50), rsi(c)
    sd = [None if m is None else (sum((v - m) ** 2 for v in c[i - 19:i + 1]) / 20) ** .5 for i, m in enumerate(m20)]
    e12, e26 = ema(c, 12), ema(c, 26)
    macd = [None if a is None or b is None else a - b for a, b in zip(e12, e26)]
    sig = ema(macd, 9)
    up = [None if m is None else m + 2 * s for m, s in zip(m20, sd)]
    lo = [None if m is None else m - 2 * s for m, s in zip(m20, sd)]
    return dict(m5=m5, m10=m10, m20=m20, m50=m50, macd=macd, sig=sig, rsi=r, up=up, lo=lo)

def volume_ratio(v):
    """最近 5 天平均成交量 / 最近 60 天平均成交量"""
    a, b = sma(v, 5), sma(v, 60)
    return [x / y if y else None for x, y in zip(a, b)]

def votes(c, I, vr, fin=None, score_volume=True):
    """均线 -3..3 (5>10, 10>20, 20>50 各一票), MACD ±1: 用来判断强弱, 见 state。
    RSI, 布林带: +1 超卖, -1 超买。成交量: +1 缩量(<0.6 倍), -1 放量(>1.8 倍)。财报: 见 grade。后面这些只显示, 不相加"""
    out = []
    for i in range(len(c)):
        if i < WARM: out.append(None); continue
        up = lambda a, b: 1 if I[a][i] > I[b][i] else -1
        out.append([up('m5', 'm10') + up('m10', 'm20') + up('m20', 'm50'), up('macd', 'sig'),
                    1 if I['rsi'][i] < 30 else -1 if I['rsi'][i] > 70 else 0,
                    1 if c[i] < I['lo'][i] else -1 if c[i] > I['up'][i] else 0,
                    0 if vr[i] is None or not score_volume else 1 if vr[i] < .6 else -1 if vr[i] > 1.8 else 0,
                    fin[i] if fin else 0])
    return out

def early(I):
    """早期提示: 最近 5 天 RSI 到过 40 以下(超跌), 而且 MACD 快线减信号线连续 2 天回升 -> 1; 60 以上且连续 2 天回落 -> -1。同方向 10 天内只提示一次。
    在一半股票的 2022 年以前选定, 在另一半股票的 2022 年以后复查: 比偏买入/偏卖出早约 6 天, 但之后涨跌的方向在统计上不显著"""
    h = [None if a is None or b is None else a - b for a, b in zip(I['macd'], I['sig'])]; r = I['rsi']; out, last, side = [0] * len(h), -99, 0
    for i in range(WARM, len(h)):
        a, b, c = h[i - 2:i + 1]; w = r[i - 4:i + 1]
        s = 1 if a < b < c and min(w) < 40 else -1 if a > b > c and max(w) > 60 else 0
        if s and (s != side or i - last > 10): out[i] = side = s; last = i
    return out

def context(c, pe):
    """只供参考, 不计分: 市盈率在自己最近 3 年里的高低, 52 周位置, 平均每天波动, 近 20 天涨跌"""
    rank, pos, vol, m20 = [], [], [], []
    for i in range(len(c)):
        h = [x for x in pe[max(0, i - 749):i + 1] if x and x > 0]
        rank.append(sum(x <= pe[i] for x in h) / len(h) if pe[i] and pe[i] > 0 and len(h) >= 250 else None)
        w = c[max(0, i - 249):i + 1]; lo, hi = min(w), max(w)
        pos.append((c[i] - lo) / (hi - lo) if len(w) == 250 and hi > lo else None)
        vol.append(sum(abs(c[k] / c[k - 1] - 1) for k in range(i - 19, i + 1)) / 20 if i >= 20 else None)
        m20.append(c[i] / c[i - 20] - 1 if i >= 20 else None)
    return dict(pe=pe, peRank=rank, pos=pos, vol=vol, chg20=m20)

Z = {5: (-2.54, 2.53), 10: (-3.63, 3.56), 15: (-4.48, 4.41), 20: (-5.10, 5.05)}      # 上市太短时借用: 17 只随机 A 股十年的经验
def forecast(c, d, partial):
    """未来 5/10/15/20 个交易日的 80% 范围: 过去涨跌幅 / 当时波动 的 10% 和 90% 位置, 乘上现在的波动。只用当天以前已经知道的结果。
    方法是用 17 只股票选的, 又在另外 24 只上确认过(覆盖约 80%)。涨跌方向在两批股票上都猜不准, 所以不给方向"""
    c = np.array(c, float); n = len(c); r = np.diff(np.log(c)); sm = np.full(n, np.nan)
    for i in range(WARM, n): sm[i] = (np.var(r[i - 60:i], ddof=1) / 2 + np.var(r[max(0, i - 250):i], ddof=1) / 2) ** .5
    fan, lo, hi, own = [], [None] * n, [None] * n, n >= 560
    for h in Z:
        f = np.log(c[h:] / c[:-h]); z = f / sm[:-h]
        if own: a, b = np.quantile(z[WARM:n - h - partial], [.1, .9])
        else: a, b = Z[h]
        fan.append((h, round(c[-1] * np.exp(a * sm[-1]), 2), round(c[-1] * np.exp(b * sm[-1]), 2)))
    if own:
        for i in range(560, n):
            if (i - 560) % 5 == 0: a, b = np.quantile(z[WARM:i - AHEAD + 1], [.1, .9])
            lo[i], hi[i] = round(c[i] * np.exp(a * sm[i]), 2), round(c[i] * np.exp(b * sm[i]), 2)
    past = [lo[i] <= c[i + AHEAD] <= hi[i] for i in range(560, n - AHEAD - partial, 5)]
    days, t = [], date.fromisoformat(d[-1])
    while len(days) < AHEAD:
        t += timedelta(days=1)
        if t.weekday() < 5: days.append(t.isoformat())
    return dict(fan=[(days[h - 1], a, b) for h, a, b in fan], fLo=lo[WARM:], fHi=hi[WARM:], fHit=sum(past) / len(past) if len(past) >= 20 else None, fN=len(past), own=own)

def state(v):
    """技术面强弱, 只看趋势: 均线(-3..3) + MACD(-1..1), >=2 偏强, <=-2 偏弱。
    超买超卖(RSI, 布林带)看的是回归, 和趋势方向相反, 相加会互相抵消, 所以分开显示; 成交量换一批股票后效果不稳, 财报没有检验过, 都不计入"""
    return None if v is None else 1 if v[0] + v[1] >= 2 else -1 if v[0] + v[1] <= -2 else 0

def check(c, st, AHEAD=AHEAD):
    """每种信号出现后 AHEAD 天, 上涨的比例和平均涨跌; 'all' 是不看信号时的平常水平"""
    res = {}
    for name, want in (('buy', 1), ('wait', 0), ('sell', -1), ('all', None)):
        g = [c[i + AHEAD] / c[i] - 1 for i in range(WARM, len(c) - AHEAD) if want is None or st[i] == want]
        res[name] = dict(n=len(g), up=sum(x > 0 for x in g) / len(g) if g else None, avg=sum(g) / len(g) if g else None)
    return res

def backtest(o, c, st):
    """收盘后看到信号, 第二天开盘才成交(不偷看未来)。偏买入->持有, 偏卖出->空仓, 观望->不动"""
    eq, hold, pos, trades, days = [1.0], [1.0], 0, 0, 0
    for i in range(WARM + 1, len(c)):
        want = pos if st[i - 1] == 0 else (1 if st[i - 1] == 1 else 0)
        r = 1.0
        if pos and want: r = c[i] / c[i - 1]
        elif want: r = c[i] / o[i] * (1 - COST); trades += 1
        elif pos: r = o[i] / c[i - 1] * (1 - COST); trades += 1
        pos = want; days += pos
        eq.append(eq[-1] * r)
        hold.append(hold[-1] * (c[i] / o[i] * (1 - COST) if i == WARM + 1 else c[i] / c[i - 1]))
    return eq, hold, trades, days / max(1, len(eq) - 1)

def drawdown(x):
    top, worst = x[0], 0
    for v in x: top = max(top, v); worst = min(worst, v / top - 1)
    return worst

def analyse(rows, partial, reps=(), score_volume=True, value=None, ratio=None):
    d, o, c, v, pe, pb = map(list, zip(*rows)); pe, pb, roe, debt = value(d, c, pe, pb) if value else (pe, pb, [None] * len(c), [None] * len(c)); vr = volume_ratio(v)
    I = indicators(c); kn = known(d, reps); V = votes(c, I, vr, [0 if k is None else reps[k]['s'] for k in kn], score_volume); st = [state(v) for v in V]
    n = len(c) - 1 if partial else len(c)   # 还没收盘的那天不参加历史检验
    R = ratio or [1] * len(c); eq, hold, trades, inv = backtest([a * b for a, b in zip(o[:n], R)], [a * b for a, b in zip(c[:n], R)], st[:n])      # 含分红再投资
    rd = lambda a, k=2: [None if v is None else round(v, k) for v in a[WARM:]]
    return forecast(c, d, partial) | dict(date=d[WARM:], pb=rd(pb), roe=rd(roe, 4), debt=rd(debt, 4), close=rd(c), **{k: rd(v, 3 if k in ('macd', 'sig') else 2) for k, v in I.items()},
                vr=rd(vr), volume=v[WARM:], **{k: rd(x, 4) for k, x in context(c, pe).items()}, votes=V[WARM:], early=early(I)[WARM:], state=st[WARM:], rep=kn[WARM:], reports=list(reps), check=check(c[:n], st[:n]), check5=check(c[:n], st[:n], 5), eq=[round(v, 4) for v in eq], hold=[round(v, 4) for v in hold],
                trades=trades, invested=inv, ddEq=drawdown(eq), ddHold=drawdown(hold), ahead=AHEAD, cost=COST)

# ---------- 股票名单和搜索 ----------
def update_list():
    """股票名单。美股用存好的证监会名单; A 股名单要连 BaoStock, 连不上时美股照常可用, 一天后再试"""
    db = connect(); us = [(t, name, 'US', cik, '', i) for i, (t, name, cik) in enumerate(json.loads((HERE / 'us_list.json').read_text()))]   # 证监会公司名单, 2026-12-31 存的一份
    def put(market, rows, at):
        with db: db.execute('delete from universe where market=?', (market,)); db.executemany('insert or ignore into universe values(?,?,?,?,?,?)', rows); db.execute('replace into log values(?,?)', ('universe', at.isoformat(timespec='seconds')))
    put('US', us, datetime.now() - timedelta(days=29))
    cn = [(x['code'][3:], x['code_name'], 'A', x['code'], x['ipoDate'], 0) for x in bao('query_stock_basic') if x['type'] == '1' and x['status'] == '1']
    if len(cn) < 3000: raise RuntimeError(f'A 股名单不完整: {len(cn)}')
    put('A', cn, datetime.now()); print('名单', len(cn), '只 A 股,', len(us), '只美股', file=sys.stderr)

def info(db, sid):
    r = db.execute('select id,name,market,ref,ipo from universe where id=?', (sid,)).fetchone()
    return r and dict(id=r[0], name=CN.get(r[0], tidy(r[1])) if r[2] == 'US' else r[1], en=EN.get(r[0]) or (tidy(r[1]) if r[2] == 'US' else r[1]), full=r[1], market=r[2], ref=r[3], ipo=r[4])

def search(q):
    db, out = connect(), []
    q = unicodedata.normalize('NFKC', q).strip().upper()
    q = re.sub(r'^([A-Z]{1,5})\.([A-Z])$', r'\1-\2', q)      # BRK.B 也认
    if not q:
        out = [info(db, i) for i, in db.execute('select id from recent order by seen desc limit 8')]
        return [x for x in out if x]
    code = q[2:].lstrip('.') if q[:2] in ('SH', 'SZ') and q[2:].lstrip('.').isdigit() else q
    for sid, name, market, rank in db.execute('select id,name,market,rank from universe'):
        n = unicodedata.normalize('NFKC', name).upper().replace(' ', ''); zh = CN.get(sid, '').upper() if market == 'US' else ''; en = EN.get(sid, '').upper().replace(' ', ''); k = q.replace(' ', '')
        s = 0 if sid == code or k in (n, zh, en) else 1 if sid.startswith(code) else 2 if n.startswith(k) or (zh and zh.startswith(k)) or en.startswith(k) and en else 3 if k in n or (zh and k in zh) or k in en else None
        if s is not None: out.append((s, market != 'A', rank, sid))
    return [info(db, x[3]) for x in sorted(out)[:8]]

# ---------- 取数任务: 先出结果, 再在后台补齐 ----------
CACHE, JOBS, GUARD = {}, {}, threading.Lock()

def publish(db, w, loading, reports_ready, err=None):
    rows = db.execute('select date,open,close,volume,pe,pb from prices where symbol=? order by date', (w['id'],)).fetchall()
    if len(rows) < 120: return False
    m, got = MARKET[w['market']], db.execute('select fetched from log where symbol=?', (w['id'],)).fetchone()
    f = datetime.fromisoformat(got[0]) if got else datetime.now(m['tz'])
    partial = rows[-1][0] == f.date().isoformat() and f.hour < m['close']
    ratio = dividends(db, w, rows)
    out = analyse(rows, partial, grade(db, w['id']), True, lambda *x: valuation(db, w, *x), ratio) | dict(market=w['market'], id=w['id'], name=w['name'], en=w['en'], unit=m['unit'], fetched=f.isoformat(), partial=partial, error=err, loading=loading, reportsReady=reports_ready)
    if w['market'] in model.models():
        hl = db.execute('select date,open,high,low,close,volume from prices where symbol=? order by date', (w['id'],)).fetchall()
        out['ml'] = {k: v[WARM:] if k in ('beat', 'fall', 'rise', 'why') else v for k, v in model.predict(w['market'], *zip(*hl)).items()}
    mk = db.execute('select date,close from market where id=? order by date', (w['market'],)).fetchall(); D, C = [x[0] for x in rows], [x[2] for x in rows]; TR = [a * b for a, b in zip(C, ratio or [1] * len(C))]; out['tr'] = bool(ratio)
    out['risk'] = risk.report(D, TR, mk, w['market'])
    if w['market'] == 'US': years = db.execute('select end,pub,rev,ni,cfo,capex,shares,interest,income from years4 where symbol=? order by end', (w['id'],)).fetchall()
    else: years = [(*x, None, None, None, None) for x in db.execute("select period,max(pub),rev,ni,cfo from reports where symbol=? and period like '%-12-31' group by period order by period", (w['id'],))]
    if years and (date.fromisoformat(D[-1]) - date.fromisoformat(years[-1][0])).days > STALE + 60: years = []      # 年报停在很久以前: 不展示
    b = db.execute('select shares,debt from basics where symbol=? and pub<? order by period desc,pub desc limit 1', (w['id'], D[-1])).fetchone() or (None, None)
    # 税后净利润比税前的营业利润还高: 说明利润里有投资收益等主营以外的收入, 市盈率会显得偏低
    q = db.execute('select op.val,b.ttm from op join basics b on b.symbol=op.symbol and b.period=op.end where op.symbol=? order by b.pub desc limit 1', (w['id'],)).fetchone()
    out['extra'] = bool(q and q[1] and q[0] > 0 and q[1] > q[0]); out['pop'] = round(b[0] * C[-1] / q[0], 1) if q and q[0] > 0 and b[0] and (out['pb'][-1] or out['pe'][-1]) else None
    out['long'] = long.report(D, TR, C[-1], mk, w['market'], years, b[0] if out['pb'][-1] or out['pe'][-1] else None, b[1], out['risk'].get('beta'), json.loads((db.execute('select json from balance where symbol=?', (w['id'],)).fetchone() or ['null'])[0]), financial(db, w, b[1]))
    CACHE[w['id']] = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    return True

def save(db, sid, rows, now, replace=False):
    with db:
        if replace: db.execute('delete from prices where symbol=?', (sid,))
        db.executemany('replace into prices values(?,?,?,?,?,?,?,?,?)', [(sid, *x) for x in rows])
        mark(db, sid, now)

def mark(db, key, now): db.execute('replace into log values(?,?)', (key, now.isoformat(timespec='seconds')))
def marked(db, key):
    r = db.execute('select fetched from log where symbol=?', (key,)).fetchone()
    return r and datetime.fromisoformat(r[0])
def save_reports(db, sid, rows):
    with db: db.executemany('replace into reports values(?,?,?,?,?,?,?,?)', [(sid, *x) for x in rows if x])
def save_basics(db, sid, rows):
    with db: db.executemany('replace into basics values(?,?,?,?,?,?,?)', [(sid, *x) for x in rows if x])

def total_us(db, sid, now):
    """含分红再投资的收盘价, 每周取一次。平时用"含分红 / 不含分红"的比例接着算, 期间新分红最多晚一周计入"""
    t = marked(db, sid + ':total')
    if t and now - t < timedelta(days=7): return
    try: rows = [(sid, x[0], x[4]) for x in prices_us(sid, 'all')]
    except Exception as e: print('分红', sid, e, file=sys.stderr); return
    with db: db.execute('delete from total where symbol=?', (sid,)); db.executemany('insert into total values(?,?,?)', rows); mark(db, sid + ':total', now)

def dividends(db, w, rows):
    """每天 含分红价 / 不含分红价 的比例。A 股的价格本来就是前复权, 已含分红; 美股没取到时返回 None"""
    if w['market'] == 'A': return [1.] * len(rows)
    T = dict(db.execute('select date,close from total where symbol=?', (w['id'],))); out, k = [], None
    T.pop(max(T), None) if T else None      # 最后一天可能是盘中价, 不用来算比例
    if not T: return None
    for x in rows:
        if x[0] in T: k = T[x[0]] / x[2]
        out.append(k)
    first = next((k for k in out if k), None); return first and [k or first for k in out]

def index(db, market, now):
    """大盘, 每天取一次: 美股用标普 500 基金 SPY; A 股用沪深 300 基金 ASHR(美国上市, 持有全部成分股), 乘上汇率换回人民币。
    ASHR 每年年底分红, 要用复权价, 否则分红那天会被当成大跌。取不到就用旧的, 不影响股票本身"""
    t = marked(db, market + ':index2')
    if t and now - t < timedelta(hours=20): return
    try:
        rows = [(x[0], x[4]) for x in prices_us('SPY' if market == 'US' else 'ASHR', 'all')]
        if market == 'A':
            fx = sorted((x[0], x[4]) for x in prices_us('USD/CNY')); days = [d for d, _ in fx]
            rows = [(d, c * fx[bisect.bisect_right(days, d) - 1][1]) for d, c in rows if d >= days[0]]      # 当天没有汇率就用前一天的
    except Exception as e: print('大盘', market, e, file=sys.stderr); return
    with db: db.execute('delete from market where id=?', (market,)); db.executemany('insert into market values(?,?,?)', [(market, *x) for x in rows]); mark(db, market + ':index2', now)

def job_us(db, w, now, urgent):
    save(db, w['id'], prices_us(w['ref_symbol']), now, replace=True)
    t = marked(db, w['id'] + ':reports')
    if not t: publish(db, w, True, False)
    if not t or now - t > timedelta(hours=20) or not marked(db, w['id'] + ':years6'):
        reps, base, years, op, bal = reports_us(w['ref']); save_reports(db, w['id'], reps); save_basics(db, w['id'], base)
        with db:
            db.execute('delete from years4 where symbol=?', (w['id'],)); db.execute('replace into balance values(?,?)', (w['id'], json.dumps(bal))); db.executemany('insert into years4 values(?,?,?,?,?,?,?,?,?,?)', [(w['id'], *y) for y in years])
            db.execute('delete from op where symbol=?', (w['id'],))
            if op: db.execute('insert into op values(?,?,?)', (w['id'], *op))
            mark(db, w['id'] + ':reports', now); mark(db, w['id'] + ':years6', now)
    total_us(db, w['id'], now); index(db, 'US', now)

def job_a(db, w, now, urgent):
    sid, ref, today = w['id'], w['ref'], now.date()
    first = max(date(today.year - YEARS, 1, 1), date.fromisoformat(w['ipo'] or '1990-01-01'))
    full = marked(db, sid + ':history')
    old = dict(db.execute('select date,close from prices where symbol=? order by date desc limit 15', (sid,)).fetchall())
    def windows(end):        # 从新到旧, 每次 3 年, 中间让搜索先走
        while end >= first:
            start = max(first, end - timedelta(days=1095)); yield prices_a(ref, start, end); end = start - timedelta(days=1)
    if full and old:
        new = prices_a(ref, min(old), today, urgent)
        same = {x[0]: x[4] for x in new}
        if all(abs(same.get(d, -1) - c) < 1e-6 for d, c in old.items()): save(db, sid, new, now)
        else: save(db, sid, [x for p in windows(today) for x in p], now, replace=True)     # 除权后历史价格会变, 整段重取
    else:
        recent = max(first, today - timedelta(days=1095))
        save(db, sid, prices_a(ref, recent, today, urgent), now)
        if not publish(db, w, True, False) and first >= recent: return      # 刚上市, 天数不够, 不用再取财报
    done = marked(db, sid + ':reports')
    if not done or now - done > timedelta(hours=20):
        q, have = (today.year, (today.month - 1) // 3 + 1), {r[0] for r in db.execute('select period from reports where symbol=?', (sid,))}
        n = 0
        while date(q[0], q[1] * 3, 28) >= first - timedelta(days=400):
            end = f'{q[0]}-' + ('03-31', '06-30', '09-30', '12-31')[q[1] - 1]
            if n < 3 or end not in have: save_reports(db, sid, [report_a(ref, *q, urgent=urgent and n < 6)])
            n += 1
            if n == 6 and not done: publish(db, w, True, True)     # 最近的财报够算同比了, 先显示
            if done and n >= 3: break
            q = (q[0], q[1] - 1) if q[1] > 1 else (q[0] - 1, 4)
        have = {r[0] for r in db.execute('select period from basics where symbol=?', (sid,))}
        for p, in db.execute('select distinct period from reports where symbol=? order by period desc limit 8', (sid,)).fetchall():      # 最近 8 季的负债率
            if p in have: continue
            b = bao('query_balance_data', urgent, code=ref, year=int(p[:4]), quarter=int(p[5:7]) // 3)
            if b and b[0].get('liabilityToAsset'): save_basics(db, sid, [(p, b[0]['pubDate'], None, float(b[0]['liabilityToAsset']), None, None)])
        with db: mark(db, sid + ':reports', now)
    if not full:
        for p in windows(today - timedelta(days=1096)): save(db, sid, p, now)
        with db: mark(db, sid + ':history', now)

def work(sid, urgent):
    db, err = connect(), None
    try:
        w = info(db, sid); w['ref_symbol'] = sid
        ready = bool(marked(db, sid + ':reports'))
        whole = ready and (w['market'] == 'US' or bool(marked(db, sid + ':history')))
        if sid not in CACHE: publish(db, w, not whole, ready)       # 数据库里有旧数据就先显示
        if w['market'] == 'A': index(db, 'A', datetime.now(MARKET['A']['tz']))
        try: (job_us if w['market'] == 'US' else job_a)(db, w, datetime.now(MARKET[w['market']]['tz']), urgent)
        except Exception as e: err = str(e) or type(e).__name__
        if not publish(db, w, False, True, err): err = err or '上市不足 120 个交易日，数据不足，暂时无法计算。¦This stock has traded for fewer than 120 days, which is too short to calculate results.'
        print(datetime.now().strftime('%H:%M:%S'), sid, w['name'], err or 'ok', file=sys.stderr)
    except Exception as e: err = str(e) or type(e).__name__
    finally:
        db.close()
        with GUARD: JOBS[sid] = dict(running=False, at=time.time(), error=err)

def start(sid, urgent, wait=False):
    with GUARD:
        j = JOBS.get(sid)
        if j and (j['running'] or time.time() - j['at'] < (60 if j['error'] else 3300)): return
        JOBS[sid] = dict(running=True, at=time.time(), error=None)
    t = threading.Thread(target=work, args=(sid, urgent), daemon=True); t.start()
    if wait: t.join()

def stock(sid):
    """网页打开一只股票: 有结果就给结果(可能还在补数据), 没有就说明正在取或为什么取不到"""
    db = connect(); w = info(db, sid)
    if not w: return json.dumps(dict(state='error', name=sid, message='未找到该股票。¦This stock was not found.'), ensure_ascii=False)
    start(sid, True)
    j = JOBS[sid]
    if sid in CACHE:
        with db: db.execute('replace into recent values(?,?)', (sid, time.time()))
        return CACHE[sid]
    return json.dumps(dict(state='loading' if j['running'] else 'error', name=w['name'], en=w['en'], message=j['error']), ensure_ascii=False)

def refresh():
    """每小时更新最近看过的 8 只"""
    db = connect(); ids = [i for i, in db.execute('select id from recent order by seen desc limit 8')]; db.close()
    for i in ids: start(i, False, wait=True)

if __name__ == '__main__' and '--list' in sys.argv: update_list()
if __name__ == '__main__' and '--check' in sys.argv: print(recheck())
