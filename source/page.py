import re
# 本机版网页: page.js + 这里的版式和样式 -> site/index.html。在 stock-signals 文件夹里运行: python3 source/page.py
P='site/index.html'; h=open('source/v6/index.html').read()
price=[l for l in h.split('\n')][82:89]           # 原来的画图代码, 只改文字
price='\n'.join(price)
def rp(a,b):
    global price
    assert price.count(a)==1,(price.count(a),a[:60]); price=price.replace(a,b)
rp("esc(e.tag)","esc(ev(e.tag))"); rp("ev=(E?E.events:[]).filter(e=>e.k==null||e.k>=a)","evs=(E?E.events:[]).filter(e=>e.k==null||e.k>=a)")
rp("mk(-1,'triangle-down',css('--sell')),","mk(-1,'triangle-down',css('--sell')),...(span>252?[]:[1,-1].map(w=>{const X=[],Y=[];for(let i=a;i<n;i++)if(d.early[i]==w){X.push(d.date[i]);Y.push(w>0?d.lo[i]*.985:d.up[i]*1.015)}return{x:X,y:Y,mode:'markers',marker:{symbol:w>0?'triangle-up-open':'triangle-down-open',size:9,color:css(w>0?'--buy':'--sell'),line:{width:1.6}},hoverinfo:'skip'}})),")
rp("annotations:[","annotations:[{xref:'paper',yref:'paper',x:0,y:.06,xanchor:'right',yanchor:'middle',xshift:-3,text:_('成交量','Volume'),showarrow:false,font:{size:11}},")
rp("{x:ev.map(","{x:evs.map("); rp("y:ev.map(()","y:evs.map(()"); rp("color:ev.map(","color:evs.map(")
rp("'收盘 '+d.unit+'%{y:.2f}<br>5 日 %{customdata[0]}<br>10 日 %{customdata[1]}<br>20 日 %{customdata[2]}<br>50 日 %{customdata[3]}<br>成交 %{customdata[4]} 股%{customdata[5]}<extra></extra>'",
   "_('收盘价 ','Close ')+d.unit+'%{y:.2f}'+[5,10,20,50].map((m,k)=>`<br>${m}${_(' 日均线',' day average')} %{customdata[${k}]}`).join('')+'<br>'+_('成交量 ','Volume ')+'%{customdata[4]}'+_(' 股','')+'%{customdata[5]}<extra></extra>'")
rp('if(p)sig(a+p.pointNumber)','if(p&&D)sig(a+p.pointNumber)');rp('()=>sig(n-1)','()=>D&&D.id==d.id&&sig(n-1)')
css=h[h.index('<style>')+7:h.index('</style>')]
def rc(a,b):
    global css
    assert css.count(a)==1,(css.count(a),a[:60]); css=css.replace(a,b)
rc(".wait .card,.wait details,.wait #nw{display:none}",""".wait .card,.wait details,.wait #nw,.cover .app,body:not(.cover) #cv{display:none}
[data-tip]{cursor:help}.q{text-decoration:underline dotted;text-decoration-color:var(--hold);text-underline-offset:3px}[data-tip]:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:3px}
#tip{position:fixed;z-index:20;max-width:270px;background:var(--ink);color:var(--bg);font-size:13px;line-height:1.5;padding:8px 11px;border-radius:8px;pointer-events:none}
.tl{display:flex;gap:6px;justify-content:flex-end;margin:0}.tl a{font-size:12px;color:var(--ink);text-decoration:none;border:1px solid var(--line);border-radius:12px;padding:1px 10px;background:var(--card)}.tl a:hover{border-color:var(--ink)}
.lang{display:inline-flex;border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:hidden}.lang button{border:0;border-radius:0;padding:1px 10px;font-size:12px}
#cv{--card:#fff;--ink:#17324c;--mut:#5b6873;--line:#d9d5ca;--bg:#f1eee6;color-scheme:light;position:relative;min-height:100vh;min-height:100dvh;overflow:hidden;background:#f5f3ed;color:#1f3a54;display:flex;flex-direction:column}
#cv>div,#cv>header,#cv>footer{width:100%;max-width:1120px;margin:0 auto;padding:0 40px;position:relative;z-index:2}#cv>header{display:flex;justify-content:space-between;align-items:center;padding-top:26px}#cv .name{font-size:15px;font-weight:600}
#cv .lang{border-color:#8b9aa6;background:#fff;border-radius:18px}#cv .lang button{color:#1f3a54;background:none;font-size:14px;padding:5px 16px}#cv .lang button[aria-pressed=true]{background:#1f3a54;color:#fff}#cv .lang button:focus-visible{outline-color:#d0722e;outline-offset:-4px}
#cv .mid{margin-top:clamp(36px,9vh,96px)}#cv h1{font-size:clamp(38px,7.6vw,68px);line-height:1.12;font-weight:700;letter-spacing:-.01em;text-wrap:balance}#cv .lead{margin-top:14px;font-size:16px;line-height:1.65;max-width:33em;color:#4c5a66}
#cv form{display:flex;gap:8px;margin-top:26px;max-width:560px}#cv .find{flex:1;width:auto}#cv .find input{border-radius:10px;border:1.5px solid #1f3a54;background:#fff;color:#17324c;padding:12px 16px;font-size:16px}#cv .find input:focus{outline:3px solid #f0b46a}#cv #res{left:0;right:auto;width:100%;color:var(--ink)}#cv #res a{background-clip:padding-box}
#cv .go{background:#1f3a54;color:#fff;border:0;border-radius:10px;font-size:16px;font-weight:600;padding:0 20px}#cv .go:hover{background:#2f5475}#cv .go:focus-visible{outline-color:#d0722e}
#rec{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:16px;max-width:640px;font-size:13px;color:#4c5a66}#rec a{color:#1f3a54;text-decoration:none;border:1px solid #8b9aa6;border-radius:16px;padding:4px 13px;background:#fff}#rec a:hover,#rec a:focus-visible{background:#1f3a54;color:#fff;outline:0}
#cv .art{flex:1 0 190px;width:100%;max-width:none;padding:0;z-index:1;margin-top:18px}#cv .art svg,#cv .art canvas{position:absolute;inset:0;width:100%;height:100%;will-change:transform}
#cv>footer{padding-bottom:20px;font-size:12.5px;color:#4c5a66}""")
rc(".app{max-width:1200px;margin:auto;padding:12px 20px;display:flex;flex-direction:column;gap:10px}",".app{max-width:1200px;margin:auto;padding:8px 20px;display:flex;flex-direction:column;gap:8px}")
rc(".ml small{display:block;color:var(--mut);font-size:12px;white-space:nowrap}",".ml small{display:block;color:var(--mut);font-size:12px}")
rc(".ml .n small{display:inline;font-weight:400}","")
rc("#price{height:184px}","#price{height:152px}.new #dgrid,.new #hcd,.new #rcd{display:none}.new #ltest{grid-template-columns:1fr}#grow{height:206px}#gb{height:158px}#gb:has(>p){height:auto;color:var(--mut)}#gn:empty{display:none}#gn{margin-top:4px}.pane{display:flex;flex-direction:column;gap:8px}.app:not([data-t=short]) .sh,.app:not([data-t=long]) .lo,.app:not([data-t=peer]) .pr0,[hidden],.wait .nav #tm{display:none}.nav{display:flex;justify-content:space-between;align-items:center;gap:8px}#tm{display:inline-flex;border:1.5px solid var(--ink);border-radius:9px;overflow:hidden}#tm button{border:0;border-radius:0;padding:4px 14px;font-size:12.5px;background:var(--card)}#tm button b{font-size:14px;color:var(--ink)}#tm button:hover{background:var(--bg)}#tm button[aria-pressed=true]{background:var(--ink)}#tm button[aria-pressed=true] b{color:var(--bg)}#tm button:focus-visible{outline-offset:-4px}.duo.one{grid-template-columns:1fr}.duo.one #gb{height:106px}#psp{height:140px}.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:7px;align-items:center}#pc{display:contents}.chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:16px;padding:2px 4px 2px 12px;font-size:13px;background:var(--bg)}.chip small{color:var(--mut);font-size:12px}.chip.on{border-color:var(--ink)}.chip button{border:0;padding:0 7px;font-size:16px;line-height:22px;color:var(--mut)}.chip button:hover{color:var(--ink)}#pb button{padding:0 9px;font-size:12px;margin-left:4px;color:var(--ink)}.add{width:150px}.add input{padding:3px 12px!important;font-size:13px!important;border-width:1px!important}#pr{position:absolute;left:0;top:calc(100% + 5px);width:270px;max-width:calc(100vw - 48px);z-index:9;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.16);padding:6px;max-height:260px;overflow:auto}#pr a{display:flex;justify-content:space-between;gap:10px;padding:6px 10px;border-radius:8px;cursor:pointer;font-size:13px}#pr a span:last-child{color:var(--mut);font-size:12px}#pr a[aria-selected=true],#pr a:hover{background:var(--bg)}#pr p{color:var(--mut);font-size:13px;padding:4px 10px}.pp{width:100%;margin:0;table-layout:fixed;font-size:13px}.wait .card{display:none!important}.nav .tl{flex:none}.tl a{white-space:nowrap}.pp+p{font-size:12px;margin-top:6px}.pp th,.pp td{text-align:left;padding:3px 8px;vertical-align:bottom;border-bottom:0}.pp th{padding-bottom:6px;font-size:12.5px;line-height:1.3;border-bottom:1px solid var(--line)}.pp th a{color:var(--ink);text-underline-offset:3px}.pp th.me{color:var(--ink);font-weight:700}.pp .g td{border-top:1px solid var(--line)}.pp td:first-child,.pp th:first-child{padding-left:0;width:96px;color:var(--mut)}.pp td b{font-weight:600;white-space:nowrap}.pp td i{display:block;height:4px;border-radius:0 2px 2px 0;background:var(--hold);margin-top:2px}.pp td i.me{background:var(--m10)}.pp td i.neg{background:var(--sell)}.pp td i.rf{background:var(--line)}.pp .rf b{font-weight:400;color:var(--mut)}.pp .me{background:var(--bg)}.pp .on{background:var(--fan)}#dc{font-size:12.5px;color:var(--mut)}#dc h2,#dc b{color:var(--ink)}#dc label{display:block;margin-top:3px}#dc input{width:100%;margin:2px 0 0;height:18px;accent-color:var(--ink);cursor:pointer}.dv{margin-top:3px}.dv small{display:block;font-size:12px}.dv b{font-size:21px;line-height:1.25}.kp{width:100%;font-size:13px;margin-top:4px}.kp td,.kp th{padding:3px 0 3px 10px;vertical-align:top;font-weight:600}.kp th{font-weight:400;font-size:12px;white-space:nowrap}.kp td:first-child{text-align:left;padding-left:0;font-weight:400}.kp small{display:block;color:var(--mut);font-size:12px}.kp .g{font-weight:600;padding-top:8px}#ltest .cal .bar .all{background:var(--line)}")
rc(".sig .v{font-size:22px;",".sig .v{white-space:nowrap;font-size:22px;")
rc(".two{display:grid;grid-template-columns:1fr 1fr;gap:10px}",".two{display:grid;grid-template-columns:1fr 1fr;gap:10px}.two .card{display:flex;flex-direction:column}:lang(en) .sig .v{font-size:19px;line-height:1.5}:lang(en) .sig b{font-size:13px}:lang(en) .lg{column-gap:8px}")
rc(".ex{display:grid;grid-template-columns:64px 1fr;",".ex{display:grid;grid-template-columns:auto 1fr;")
rc(".rk{height:172px;margin-top:4px}",".rk{height:172px;margin-top:auto;padding-top:4px}"); rc(".rk:has(>p){height:auto}",".rk:has(>p){height:auto;margin-top:0}")
rc(".fd{display:grid;grid-template-columns:1fr 1fr;gap:9px 14px;margin-top:10px",".fd{display:grid;grid-template-columns:1fr 1fr;gap:7px 14px;margin-top:8px");rc(".nl{height:118px",".nl{height:108px")
rc(".pf{display:grid;grid-template-columns:86px 1fr 56px;",".pf{display:grid;grid-template-columns:auto 1fr auto;")
rc(".bar{height:14px}",".bar{height:14px}.cal{display:grid;grid-template-columns:auto 1fr auto;gap:3px 8px;align-items:center;font-size:12px;color:var(--mut);margin-top:9px}.cal h4{grid-column:1/-1;margin:0;font-size:13px;font-weight:600;color:var(--ink)}.cal b{color:var(--ink);text-align:right}.cal .bar{height:10px}.now{margin-top:10px;font-size:13px}.pt2{margin-top:16px}")
rc("details li{margin:3px 0}","details li{margin:4px 0}details h3{font-size:13px;color:var(--ink);margin:14px 0 2px}details ul{margin:0;padding-left:18px;max-width:78ch}")
rc("@media(max-width:559px){","@media(max-width:760px){:lang(en) #tm button span{display:none}:lang(en) .fd{gap:7px 10px;grid-template-columns:auto auto;font-size:11.5px}:lang(en) .fd b{font-size:12px}}@media(max-width:625px){#tm button span{display:none}}@media(max-width:559px){.pp{min-width:554px;margin-left:-14px}.pp td:first-child,.pp th:first-child{position:sticky;left:-14px;padding-left:14px;width:112px;background:var(--card);z-index:1}#cv>div,#cv>header,#cv>footer{padding-left:20px;padding-right:20px}#cv .art{padding:0}#slot{width:100%}.nav{flex-wrap:wrap}#tm{width:100%}#tm button{flex:1;padding:6px 8px}#yr{flex-wrap:wrap}")
HTML='''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>个股分析</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.35.2/plotly.min.js"></script>
<style>'''+css+'''</style></head><body class="cover">
<main id="cv"><header><span class="name" id="cn"></span><span class="lang" role="group" aria-label="语言 Language"><button data-l="zh" lang="zh-CN">中文</button><button data-l="en" lang="en">English</button></span></header>
<div class="mid"><h1 id="ch"></h1><p class="lead" id="cl"></p><form id="cf"><button class="go" id="go"></button></form><div id="rec"></div></div>
<div class="art" aria-hidden="true"><svg viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice"><defs><filter id="sh1" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#1f3a54" flood-opacity=".28"/></filter></defs><path id="p1" d="M-60 70C160 10 330 40 520 120S900 250 1260 120" fill="none" stroke="#b7ccd6" stroke-width="46" filter="url(#sh1)"/></svg><canvas></canvas>
<svg viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice"><defs><filter id="sh2" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#1f3a54" flood-opacity=".28"/></filter></defs><path id="p2" d="M-60 235C150 280 330 225 520 150S900 20 1260 215" fill="none" stroke="#f3bd78" stroke-width="46" filter="url(#sh2)"/></svg><canvas></canvas></div>
<footer id="cd"></footer></main>
<div class="app">
<header class="hd"><div><h1 id="h"></h1><p class="sub" id="s"></p></div><div id="slot"><div class="find"><input id="q" type="search" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-controls="res"><div id="res" role="listbox" hidden></div></div></div></header>
<div class="nav"><div id="tm" role="group"></div><div class="tl"><a href="#" id="home"></a><span class="lang" role="group" aria-label="语言 Language"><button data-l="zh" lang="zh-CN">中文</button><button data-l="en" lang="en">English</button></span></div></div>
<p class="warn" id="w"></p>
<p id="nw"></p>
<div class="pane sh">
<section class="card ml" id="ml"></section>
<section class="card sig" id="sig" aria-live="off"></section>
<section class="card"><div class="top"><div class="cap"><h2 id="ct"></h2><p class="sub" id="cs"></p></div><div class="rg" id="rg"></div></div><div class="lg" id="lg"></div><div id="price"></div></section>
<div class="duo"><section class="card"><h2 id="nt"></h2><p class="sub" id="ns"></p><div class="nl" id="nl"></div></section><section class="card"><h2 id="ft"></h2><p class="sub" id="fs"></p><div class="fd" id="fd"></div></section></div>
<div class="two" id="test"><section class="card"><h2 id="et"></h2><p class="sub" id="es"></p><div class="ex" id="ex"></div></section><section class="card"><h2 id="pt"></h2><p class="sub" id="ps"></p><div id="pf"></div></section></div>
<details><summary id="sum"></summary><div id="more"></div></details>
</div><div class="pane lo" id="lp">
<section class="card ml" id="st"></section>
<section class="card" id="lcd"><div class="top"><div class="cap"><h2 id="yt"></h2><p class="sub" id="ys"></p></div><div class="rg" id="yr"></div></div><div class="lg" id="yl"></div><div id="grow"></div></section>
<div class="duo" id="dgrid"><section class="card"><h2 id="gt"></h2><p class="sub" id="gs"></p><div class="lg" id="gl"></div><div id="gb"></div><p class="sub" id="gn"></p></section>
<section class="card" id="dc"><h2 id="dt"></h2><p class="sub" id="ds"></p><div class="dv" id="dv"></div><label id="dgl" for="dg"></label><input type="range" id="dg" min="-10" max="40" step="1"><label id="drl" for="dr"></label><input type="range" id="dr" min="6" max="14" step="0.1"></section></div>
<div class="two" id="ltest"><section class="card" id="hcd"><h2 id="ot"></h2><p class="sub" id="os"></p><div id="ho"></div></section><section class="card"><h2 id="kt"></h2><p class="sub" id="ks"></p><div id="ke"></div></section></div>
<div class="two" id="rcd"><section class="card"><h2 id="bt"></h2><p class="sub" id="bs"></p><div class="rk" id="beta"></div></section><section class="card"><h2 id="vt"></h2><p class="sub" id="vs"></p><div class="rk" id="tail"></div></section></div>
<details><summary id="sum2"></summary><div id="fm"></div></details>
</div><div class="pane pr0" id="pp0">
<section class="card"><h2 id="px"></h2><p class="sub" id="pb"></p><div class="chips"><span id="pc"></span><span class="find add"><input id="pq" type="search" autocomplete="off" spellcheck="false"><div id="pr" hidden></div></span></div></section>
<div class="pane" id="pgrid" hidden><section class="card" id="psc"><h2 id="pst"></h2><p class="sub" id="pss"></p><div id="psp"></div></section>
<section class="card tw" id="pt2"></section></div>
<details><summary id="sum3"></summary><div id="pm"></div></details>
</div>
</div><div id="tip" role="tooltip" hidden></div><script>
'''
JS=open('source/page.js').read()
assert JS.count('/*PRICE*/')==1
open(P,'w').write(HTML+JS.replace('/*PRICE*/',price)+'</script></body></html>\n')
