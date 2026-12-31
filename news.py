"""重大消息: 只用官方公告。A 股: 巨潮资讯(法定信息披露网站); 美股: 美国证监会 EDGAR。
按标题或事件类型归类, 不判断真假, 也不计入信号分数。每只股票最多 15 分钟查一次。"""
import json, re, threading, time
from datetime import date, datetime, timedelta, timezone
import stock

TTL, KEEP = 900, 370      # 秒; A 股第一次取最近一年
LOCK, NET, BUSY = threading.Lock(), threading.Lock(), set()
def ask(url, form):      # 巨潮: 一次只发一个请求, 中间停一下
    with NET:
        try: return stock.web(url, form)
        finally: time.sleep(.4)
NAME = '(说明会|摘要|法律意见|核查意见|独立董事|保荐|受托管理|制度|管理办法|工作细则|章程|翌日披露|月报表|英文|会议日期|通知$|鉴证|评级|会议资料|财务顾问|上会稿|修订稿|注册稿|会议安排|募投项目|优先股|新增股份上市|业绩说明)'
MINOR = '(股东(大)?会|董事会.*决议|监事会|可持续|社会责任|审计报告|内部控制|薪酬|会计政策|自查|专项(报告|说明)|激励计划|持股计划|行动方案|风险评估)'
# (类别, 倾向, 标题里的关键词): 倾向 -1 留意风险, 1 偏好消息, 0 要看内容
RISK = [('退市风险', 0, '撤销.*(退市|风险警示)'), ('退市风险', -1, '终止上市|退市|风险警示'), ('立案或处罚', -1, '立案|行政处罚|纪律处分|公开谴责|监管措施|警示函|监管函'),
        ('融资', 0, '审核.{0,8}问询|注册.*批复'), ('监管问询', 0, '(问询函|关注函|工作函).*回复|回复.*(问询函|关注函|工作函)'), ('监管问询', -1, '问询函|关注函|工作函'),
        ('破产重整', -1, '破产|重整|清算'), ('债务风险', -1, '逾期|违约|无法偿还|宽限期|本息偿付|展期'), ('财报更正', -1, '会计差错|(定期|年度|季度)报告.*更正'), ('资产减值', -1, '减值'),
        ('诉讼', -1, '诉讼|仲裁'), ('股份冻结', -1, '冻结'), ('停产事故', -1, '停产|事故'), ('股东减持', 0, '减持.*(完成|完毕|结果|届满|终止|提前)|不减持'), ('股东减持', -1, '减持')]
REST = [('业绩预告', 1, '预增|扭亏|预盈'), ('业绩预告', -1, '预减|预亏|续亏|首亏'), ('业绩预告', 0, '业绩预告'), ('业绩快报', 0, '业绩快报'), ('股份解禁', -1, '限售股.*(上市|流通)|解除限售'), ('公布业绩', 0, '(季度|半年度|年度|中期|年)报告(（|\\(|$|全文)|业绩公[布告]|经营数据'), ('产销数据', 0, '产销'),
        ('股东增持', 1, '增持'), ('回购股份', 1, '回购'), ('分红', 1, '权益分派|利润分配|分红|派息'), ('重组并购', 0, '重大资产|收购|购买资产|出售|吸收合并|要约'),
        ('控制权变化', 0, '控制权|实际控制人'), ('大股东变动', 0, '控股股东.*(捐赠|转让)|权益变动|协议转让'), ('融资', 0, '特定对象发行|非公开发行|定增|配股|可转换公司债|可转债|发行股份'), ('重大合同', 1, '重大合同|中标|战略合作'),
        ('股份质押', 0, '质押'), ('停牌复牌', 0, '停牌|复牌'), ('异常波动', 0, '异常波动'),
        ('高管变动', 0, '(董事长|总经理|总裁|首席|财务(总监|负责人)|高级管理人员).*(辞|离任|聘|变更|调整|选举)|(辞|离任|聘|选举).*(董事长|总经理|总裁|首席|财务(总监|负责人)|高级管理人员)'), ('重大事项', 0, '重大事项|投资建设|对外投资')]
ITEM = {'1.03': ('破产重整', -1), '4.02': ('旧财报不可靠', -1), '3.01': ('退市警告', -1), '2.04': ('债务提前到期', -1), '2.06': ('资产减值', -1), '1.05': ('网络安全事故', -1), '1.02': ('重大合同终止', -1),
        '2.02': ('公布业绩', 0), '2.01': ('完成收购或出售', 0), '5.01': ('控制权变化', 0), '1.01': ('重大合同', 0), '5.02': ('高管或董事变动', 0), '2.05': ('裁员或重组', 0), '4.01': ('更换审计师', 0),
        '2.03': ('新增大额债务', 0), '3.02': ('发行新股', 0), '8.01': ('其他重要事项', 0), '7.01': ('公司主动披露', 0)}
FORM = {'10-Q': ('季度报告', 0), '10-K': ('年度报告', 0), '20-F': ('年度报告', 0), '6-K': ('公司公告', 0), 'NT 10-Q': ('财报推迟', -1), 'NT 10-K': ('财报推迟', -1), 'SC 13D': ('大股东持股超 5%', 0), 'SCHEDULE 13D': ('大股东持股超 5%', 0)}

def sort_a(title):
    if re.search(NAME, title): return None
    for tag, tone, k in RISK:
        if re.search(k, title): return tag, tone
    if re.search(MINOR, title) and not re.search('利润分配|回购.*(方案|预案)', title): return None
    return next(((tag, tone) for tag, tone, k in REST if re.search(k, title)), None)

def fetch_a(db, w, pages=range(1, 2)):
    site = 'https://www.cninfo.com.cn/new/'
    org = db.execute('select org from orgs where id=?', (w['id'],)).fetchone()
    if not org:
        org = [(x['orgId'],) for x in ask(site + 'information/topSearch/query', dict(keyWord=w['id'], maxNum=10)) if x['code'] == w['id']]
        if not org: raise RuntimeError('巨潮资讯没有这只股票')
        org = org[0]
        with db: db.execute('replace into orgs values(?,?)', (w['id'], org[0]))
    since, out = date.today() - timedelta(days=KEEP), []
    for page in pages:
        d = ask(site + 'hisAnnouncement/query', dict(stock=f"{w['id']},{org[0]}", tabName='fulltext', pageSize=30, pageNum=page, column='sse' if w['id'][0] == '6' else 'szse', isHLtitle='false'))
        got = d.get('announcements') or []
        for a in got:
            t = re.sub(r'<[^>]+>', '', a['announcementTitle']).strip(); day = (datetime.fromtimestamp(a['announcementTime'] / 1000, timezone.utc) + timedelta(hours=8)).date().isoformat(); s = sort_a(t)
            if not s: continue
            hk = t.startswith(('港股公告', 'H股公告')); t = re.sub(r'^港股公告[：:]', '', t); t = re.sub(r'^H股公告（(.*)）$', r'\1', t)
            t = re.sub('^' + re.escape(w['name'].replace('*ST', '').replace('ST', '')), '', t)       # 去掉标题里重复的公司名和"关于…的公告"
            t = re.sub(r'^.{0,24}有限公司', '', t); t = re.sub(r'^(投资|集团|控股|股份)(?=\d|股|关于)', '', t); t = re.sub(r'^.{0,6}?关于(公司)?', '', t); t = re.sub(r'的?公告$', '', t) or s[0]
            out.append((w['id'], a['announcementId'], day, day, *s, t, f"{site}disclosure/detail?stockCode={w['id']}&announcementId={a['announcementId']}&orgId={org[0]}&announcementTime={day}", int(hk)))
        if len(got) < 30 or day < since.isoformat(): break
    return out

def fetch_us(db, w):
    r, out = stock.web(f"https://data.sec.gov/submissions/CIK{int(w['ref']):010}.json")['filings']['recent'], []
    for form, at, items, acc, doc in zip(r['form'], r['acceptanceDateTime'], r['items'], r['accessionNumber'], r['primaryDocument']):
        base = form.removesuffix('/A')
        kinds = sorted((ITEM[i] for i in items.split(',') if i in ITEM), key=[*ITEM.values()].index) if base == '8-K' else [FORM[base]] if base in FORM else []
        if not kinds: continue
        t = datetime.fromisoformat(at.replace('Z', '+00:00')).astimezone(stock.MARKET['US']['tz'])
        out.append((w['id'], acc, t.date().isoformat(), (t.date() + timedelta(days=t.hour >= 16)).isoformat(), *kinds[0], ('同时有：' + '、'.join(k[0] for k in kinds[1:]) + ' · ' if len(kinds) > 1 else '') + f'{form} 英文原文',      # 收盘后才公布的, 影响算在下一个交易日
                    f"https://www.sec.gov/Archives/edgar/data/{int(w['ref'])}/{acc.replace('-', '')}/{doc}", 0))
    return out

def keep(db, rows):
    with db: db.executemany('replace into events values(?,?,?,?,?,?,?,?,?)', rows)
def older(w):
    """第一次看的股票: 先给最新一页, 再在后台补齐最近一年"""
    db = stock.connect()
    try:
        keep(db, fetch_a(db, w, range(2, 9)))
        with db: stock.mark(db, w['id'] + ':newsall', datetime.now())
    except Exception as e: print('news', w['id'], type(e).__name__, e)
    finally: BUSY.discard(w['id']); db.close()

def news(sid):
    db, err = stock.connect(), None
    try:
        db.execute('create table if not exists orgs(id primary key,org)')
        db.execute('create table if not exists events(symbol,id,date,day,tag,tone,title,url,hk,primary key(symbol,id))')
        w = stock.info(db, sid)
        if not w: return json.dumps(dict(events=[], error='未找到该股票。¦This stock was not found.'), ensure_ascii=False)
        t = stock.marked(db, sid + ':news'); bad = stock.marked(db, sid + ':newsbad'); now = datetime.now()
        with LOCK:
            go = (not t or now - t > timedelta(seconds=TTL)) and (not bad or now - bad > timedelta(seconds=120)) and sid not in BUSY
            if go: BUSY.add(sid)
        if go:
            more = False
            try:
                keep(db, (fetch_a if w['market'] == 'A' else fetch_us)(db, w)); t = datetime.now()
                with db: stock.mark(db, sid + ':news', t)
                gap = stock.marked(db, sid + ':newsall'); more = w['market'] == 'A' and (not gap or t - gap > timedelta(days=14))
            except Exception as e:
                print('news', sid, type(e).__name__, e); bad = datetime.now()
                with db: stock.mark(db, sid + ':newsbad', bad)
            if more: threading.Thread(target=older, args=(w,), daemon=True).start()
            else: BUSY.discard(sid)
        if bad and (not t or bad > t): err = '本次未能获取新公告，几分钟后将自动重试。¦New filings could not be loaded; retrying in a few minutes.'
        out, once = [], set()
        for r in db.execute('select date,day,tag,tone,title,url from events where symbol=? order by date desc, hk, tone, id desc', (sid,)):
            if (r[0], r[2]) in once: continue        # 同一天同一类只留一条
            once.add((r[0], r[2])); out.append(dict(zip(('date', 'day', 'tag', 'tone', 'title', 'url'), r)))
        return json.dumps(dict(id=sid, events=out, fetched=t and t.astimezone().isoformat(), error=err, more=sid in BUSY, source='巨潮资讯' if w['market'] == 'A' else '美国证监会'), ensure_ascii=False)
    finally: db.close()
