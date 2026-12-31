// 完整版的计算: 用访客自己的 Twelve Data 密钥取股价, 在浏览器里运行 data/code.json 里的 Python 代码(和本机版是同一份)。
// 密钥只用在发给 api.twelvedata.com 的请求里, 不传进 Python, 也不发到别处。
const CDN='https://cdn.jsdelivr.net/pyodide/v0.29.5/full/',API='https://api.twelvedata.com';
let boot,key='',calls=[],spy=0,queue=[],busy=false;
const note=(k,n)=>postMessage({note:k,n}),nap=t=>new Promise(r=>setTimeout(r,t));
async function start(){note('code');const {loadPyodide}=await import(CDN+'pyodide.mjs'),p=await loadPyodide({indexURL:CDN});await p.loadPackage(['numpy','pandas','sqlite3','tzdata']);
 const r=await fetch('data/code.json');if(!r.ok)throw Error('code');for(const [f,t] of Object.entries(await r.json()))p.FS.writeFile('/home/pyodide/'+f,t);
 p.runPython("import sys; sys.path.insert(0,'/home/pyodide'); import lab");return p}
async function pace(){for(;;){const t=Date.now();calls=calls.filter(x=>t-x<61e3);if(calls.length<8){calls.push(t);return}const s=Math.ceil((calls[0]+61200-t)/1000);note('wait',s);await nap(Math.min(s,5)*1000)}}      // 免费密钥每分钟限 8 次
async function series(sym,adjust,again){await pace();note('price');const u=API+'/time_series?'+new URLSearchParams({symbol:sym,interval:'1day',outputsize:5000,adjust,apikey:key});let d;
 try{const r=await fetch(u);d=await r.json().catch(()=>({code:r.status}))}catch(e){throw{code:'net'}}
 if(d.code==429&&!again&&!/day/i.test(d.message||'')){calls=Array(8).fill(Date.now());return series(sym,adjust,true)}
 if(d.status!='ok'||!d.values)throw{code:d.code||'net'};return JSON.stringify(d)}
async function run(m){boot=boot||start().catch(e=>{boot=null;throw{code:'code'}});const p=await boot,lab=p.pyimport('lab'),s=m.id.length>2&&m.id.at(-2)=='-'?m.id.slice(0,-2)+'.'+m.id.at(-1):m.id;
 lab.GOT.set(s+' splits',await series(s,'splits'));
 try{lab.GOT.set(s+' all',await series(s,'all'))}catch(e){if(e.code==401)throw e}                   // 取不到含分红的价格时, 照常计算, 页面会注明
 if(Date.now()-spy>72e6)try{lab.GOT.set('SPY all',await series('SPY','all'));spy=Date.now()}catch(e){if(e.code==401)throw e}
 note('math');await nap(30);lab.company(m.id,m.full,String(m.cik),m.raw);const out=lab.run(m.id);return{out,fig:out.startsWith('{"short"')?null:lab.figures(m.id)}}
async function next(){if(busy)return;busy=true;while(queue.length){const m=queue.splice(Math.max(0,queue.findIndex(x=>x.urgent)),1)[0];try{postMessage({id:m.id,...await run(m)})}catch(e){postMessage({id:m.id,error:e&&e.code||'math',detail:String(e&&e.message||'').slice(-300)})}}busy=false;note('')}
onmessage=e=>{const m=e.data;if('key'in m){key=m.key;return}queue=queue.filter(x=>x.id!=m.id);queue.push(m);next()};
