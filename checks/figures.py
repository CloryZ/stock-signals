# 每只存着的美股: 用当天股价 / (最近四个季度的每股收益) 独立核对市盈率; 财报日期不能太旧
import sys,json,sqlite3,time; sys.path.insert(0,'.'); sys.dont_write_bytecode=True; import stock as N
D=N.date.fromisoformat; db=N.connect(); bad=n=0
for t in sys.argv[1:] or [i for i, in db.execute("select distinct symbol from years4")]:
    w=N.info(db,t)|{'ref_symbol':t}; N.publish(db,w,False,True); d=json.loads(N.CACHE[t]); g=N.web(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(w['ref']):010}.json")['facts'].get('us-gaap',{}); V={}
    for v in sorted(g.get('EarningsPerShareDiluted',{}).get('units',{}).get('USD/shares',[]),key=lambda v:v['filed']):
        if 'start' in v and v['form'] in('10-K','10-Q'): V[(v['start'],v['end'])]=v['val']
    Q=sorted(((e,x) for (s,e),x in V.items() if 80<(D(e)-D(s)).days<100),reverse=True); Y=sorted(((e,x,s) for (s,e),x in V.items() if 350<(D(e)-D(s)).days<380),reverse=True); eps=None
    if Y and Q:
        e,x,s=Y[0]; new=[q for q in Q if q[0]>e]; old=[q for q in Q if s<q[0]<e][-9:]; old=sorted([q for q in Q if q[0]<=e and q[0]>s])[:len(new)]; eps=x+sum(q[1] for q in new)-sum(q[1] for q in old) if len(old)==len(new) else None
    pe=d['pe'][-1]; price=d['close'][-1]; mine=price/eps if eps else None; f=d['long'].get('firm') or [{}]; v=d['long'].get('dcf'); off=bool(pe and mine and not .9<pe/mine<1.12); bad+=off; n+=1
    print(f"{t:6} P/E {pe} | from EPS {mine and round(mine,1)} {'<<< CHECK' if off else ''} | report to {d['reports'][-1]['period'] if d['reports'] else '-'} | year {f[-1].get('y')} | {d['long'].get('nodcf') or 'DCF debt %.0fbn'%(v['debt']/1e9) if v or d['long'].get('nodcf') else '-'}",flush=True); time.sleep(.2)
print(n,'stocks,',bad,'to check')
