"""公开版网页: 本机版的 site/index.html + site.js -> docs/index.html。改设计时改本机版, 再运行这个。"""
import base64, hashlib, sys, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent; h = (HERE.parent / 'site' / 'index.html').read_text()
def r(a, b, n=1):
    global h; assert h.count(a) == n, (h.count(a), a[:80]); h = h.replace(a, b)
r("const get=u=>", "let get=u=>")
r("{id:'688981',name:'中芯国际',en:'SMIC'},{id:'600519',name:'贵州茅台',en:'Kweichow Moutai'}", "{id:'MSFT',name:'微软',en:'Microsoft'},{id:'KO',name:'可口可乐',en:'Coca-Cola'},{id:'CAT',name:'卡特彼勒',en:'Caterpillar'}")
r("AAPL · 688981 · NVDA · 600519 · TSLA · 300750 · MSFT · 002594 · AMZN · 601318 · ", "AAPL · KO · NVDA · JPM · TSLA · COST · MSFT · CAT · AMZN · LLY · ")
r("'本地服务未启动，请先运行 serve.py。','The local server is not running. Start serve.py first.'", "'数据没有加载成功，请刷新页面。','The data did not load. Please refresh the page.'")
r("_('本地服务未启动','The local server is not running'),_('请先运行 .venv/bin/python serve.py','Start it with .venv/bin/python serve.py')", "_('数据没有加载成功','The data did not load'),_('正在重试，也可以刷新页面','Trying again; you can also refresh the page')")
r("未找到。目前支持沪深 A 股和美股，不含港股和北交所。','Not found. US stocks and mainland China stocks (Shanghai and Shenzhen) are covered.", "未找到。本站仅支持美股。','Not found. This site covers US stocks only.")
r("支持沪深 A 股和美股。仅供学习，不构成投资建议。','Covers US stocks and mainland China stocks. For learning only, not investment advice.", "支持美股。财报与公告来自美国证监会，股价图由 TradingView 提供。仅供学习，不构成投资建议。','Covers US stocks. Reports and filings from the US SEC, price charts by TradingView. For learning only, not investment advice.")
r("可查看短线的走势强弱、公告和未来约一个月的估计，或长线的历史表现、公司成长与估值。专业名词均附有简明解释。','Enter a company name or ticker for a short-term view of the trend, filings and the month ahead, or a long-term view of track record, growth and value. Every technical term comes with a plain explanation.",
  "可查看股价图、公告和财务状况，公司的成长与估值，以及与同行的对比。专业名词均附有简明解释。','Enter a company name or ticker to see its price chart, filings and financial health, its growth and value, and how it compares with similar companies. Every technical term comes with a plain explanation.")
r('<p class="warn" id="w"></p>', '<p class="warn" id="w"></p>\n<form class="card" id="ask" hidden><label><span id="pl"></span><input id="pi" inputmode="decimal" autocomplete="off"></label><small id="ph"></small><small id="un" role="status"></small><button type="button" id="ub"></button></form>')
r('<div class="duo"><section class="card"><h2 id="nt">', '<section class="card" id="tc"><h2 id="tt"></h2><p class="sub" id="ts"></p><div id="tv"></div></section>\n<div class="duo"><section class="card"><h2 id="nt">')
r('<div class="tl"><a href="#" id="home"></a>', '<div class="tl"><a href="#" id="home"></a><button type="button" id="kb"></button>')
r('<div id="tip" role="tooltip" hidden></div>', '<dialog id="kd" aria-labelledby="kh"><form id="kf"><h2 id="kh"></h2><ul id="kt0"></ul><label for="ki" id="kl"></label><input id="ki" type="password" autocomplete="off" spellcheck="false"><p class="warn" id="ke0" role="alert"></p><div class="kb"><button type="submit" id="ks0"></button><button type="button" id="kx"></button><button type="button" id="kr"></button></div></form></dialog>\n<div id="tip" role="tooltip" hidden></div>')
css = """#tv{height:392px;margin-top:6px}#tv iframe{width:100%;height:100%;border:0;display:block}body:not(.lite) #tc,.lite #ml,.lite #sig,.lite #test,.lite .card:has(>#price),.wait #ask{display:none}
#ask{display:flex;align-items:center;gap:4px 12px;flex-wrap:wrap;padding:7px 12px}#ask[hidden]{display:none}#ask label{font-size:13px;font-weight:600;display:flex;align-items:center;gap:4px}#ask input{width:84px;font:inherit;font-weight:400;padding:4px 8px;border:1px solid var(--hold);border-radius:7px;background:var(--bg);color:var(--ink)}#ask small{color:var(--mut);font-size:12.5px}#ask small:empty{display:none}#ask input:focus-visible,#kd input:focus-visible{outline:2px solid var(--ink);outline-offset:1px}
#ub{margin-left:auto;font-size:12.5px;padding:4px 12px;border-radius:8px;border:1px solid var(--ink);background:var(--ink);color:var(--card)}#ub[hidden]{display:none}.tl #kb[hidden]{display:none}.tl #kb{font-size:12px;color:var(--ink);border:1px solid var(--line);border-radius:12px;padding:1px 10px;background:var(--card)}.tl #kb:hover{border-color:var(--ink)}
.lite .new #dgrid{display:grid}.nod #hcd,.nod #rcd,.nod #lcd{display:none!important}.nod #ltest{grid-template-columns:1fr}.fd b i{font-weight:400;color:var(--mut);font-size:12px}
.cm{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding-top:14px}.cm div{display:flex;flex-direction:column;gap:3px;font-size:13px}.cm b{font-size:22px;line-height:1.25}.cm small{color:var(--mut);font-size:12px;line-height:1.4}.cm .q{align-self:flex-start}
#kd{border:0;border-radius:14px;padding:0;max-width:480px;width:calc(100vw - 32px);background:var(--card);color:var(--ink)}#kd::backdrop{background:rgba(10,20,30,.5)}#kd form{padding:20px 22px}#kd h2{font-size:18px;margin:0 0 8px}#kd ul{margin:0 0 14px;padding-left:18px;font-size:14px;line-height:1.6}#kd li{margin:5px 0}#kd a{color:inherit}#kd label{font-size:13px;font-weight:600}#kd input{width:100%;box-sizing:border-box;margin-top:4px;padding:9px 11px;font:inherit;border:1px solid var(--hold);border-radius:8px;background:var(--bg);color:var(--ink)}.kb{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}.kb button{padding:7px 15px;font-size:14px;border-radius:8px}.kb #ks0{background:var(--ink);color:var(--card);border-color:var(--ink)}#kr{margin-left:auto}#kr[hidden]{display:none}
@media(max-width:760px){#tm button span{display:none!important}}
@media(max-width:559px){#tv{height:400px}#ub{margin-left:0;width:100%;padding:7px 12px}.tl{justify-content:flex-start}}
"""
r('</style></head>', css + '</style></head>')
r("addEventListener('hashchange',load);", (HERE / 'site.js').read_text() + "addEventListener('hashchange',load);")
src = 'https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.35.2/plotly.min.js'; sri = HERE / 'plotly.sri'
if not sri.exists(): sri.write_text('sha384-' + base64.b64encode(hashlib.sha384(urllib.request.urlopen(src).read()).digest()).decode())
r(f'<script src="{src}"></script>', f'''<meta name="description" content="美股个股分析：财报、估值、同行对比和公告，中英双语。Stock analysis for US companies: reports, valuation, peers and filings.">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://s3.tradingview.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' https://data.sec.gov https://api.twelvedata.com https://cdn.jsdelivr.net; frame-src data: https://*.tradingview-widget.com https://*.tradingview.com; worker-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2317324c'/%3E%3Cpath d='M6 22l7-8 5 4 8-10' fill='none' stroke='%23f0b46a' stroke-width='3.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">
<script src="{src}" integrity="{sri.read_text()}" crossorigin="anonymous"></script>''')
(HERE.parent / 'docs' / 'index.html').write_text(h); print(len(h) // 1024, 'KB')
