# 规则先写死, 再看结果。选择: 前一半股票 + 2022 年以前; 复查: 后一半股票 + 2022 年以后
import sys,sqlite3,numpy as np,pandas as pd; sys.path.insert(0,'.'); import stock as N
part=sys.argv[1]; ONLY=sys.argv[2].split(',') if len(sys.argv)>2 else None
db=sqlite3.connect('train.db')
def zig(c,th=.10):      # 涨跌超过 10% 的一段一段: (起点, 终点, 方向)
    piv=[0];d=0;hi=lo=0
    for i in range(1,len(c)):
        if d>=0 and c[i]>c[hi]:hi=i
        if d<=0 and c[i]<c[lo]:lo=i
        if d==0:
            if c[i]>=c[lo]*(1+th):piv=[lo];d=1;hi=i
            elif c[i]<=c[hi]*(1-th):piv=[hi];d=-1;lo=i
        elif d==1 and c[i]<=c[hi]*(1-th):piv.append(hi);d=-1;lo=i
        elif d==-1 and c[i]>=c[lo]*(1+th):piv.append(lo);d=1;hi=i
    return piv
def pos_of(st):         # 观望时保持原来的方向
    return pd.Series(st,dtype=float).replace(0,np.nan).ffill().fillna(0).values
def E(x,n):return x.ewm(span=n,adjust=False).mean()
def cands(d,mk):
    o,h,l,c,v=(d[k] for k in('open','high','low','close','volume'));C=c.tolist();I=N.indicators(C);vr=N.volume_ratio(v.tolist())
    V=N.votes(C,I,vr,None,mk=='A');cur=np.array([N.state(x) or 0 for x in V],float);R={}
    f=lambda k:pd.Series(I[k],dtype=float)
    R['now']=cur
    sg=lambda b:np.where(b,1.,-1.)
    ext=np.array([0 if x is None else x[2]+x[3]+x[4] for x in V],float)
    tot=lambda s:np.where(s>=2,1.,np.where(s<=-2,-1.,0.))
    m10,m20,m50=f('m10'),f('m20'),f('m50');hist=f('macd')-f('sig')
    R['ema 5/10/20/50']=tot(sg(E(c,5)>E(c,10))+sg(E(c,10)>E(c,20))+sg(E(c,20)>E(c,50))+sg(hist>0)+ext)
    R['price vs ma 5/10/20']=tot(sg(c>f('m5'))+sg(c>m10)+sg(c>m20)+sg(hist>0)+ext)
    R['price vs ma + hist turn']=tot(sg(c>m10)+sg(c>m20)+sg(m20>m20.shift(3))+sg(hist>hist.shift(1))+ext)
    R['hist turn 2 days']=np.where((hist>hist.shift(1))&(hist.shift(1)>hist.shift(2)),1.,np.where((hist<hist.shift(1))&(hist.shift(1)<hist.shift(2)),-1.,0.))
    R['ema 3/8']=sg(E(c,3)>E(c,8))
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1);atr=tr.ewm(alpha=1/10,adjust=False).mean().values
    for k in(2,3):          # 超级趋势: 从最近极值回撤 k 倍日常波动就转向
        s=np.zeros(len(c));D=1;ex=C[0]
        for i in range(1,len(C)):
            if D==1:
                ex=max(ex,C[i])
                if C[i]<ex-k*atr[i]*1.0:D=-1;ex=C[i]
            else:
                ex=min(ex,C[i])
                if C[i]>ex+k*atr[i]*1.0:D=1;ex=C[i]
            s[i]=D
        R[f'swing {k} ATR']=s
    R['breakout 20/10']=np.where(c>=h.shift().rolling(20).max(),1.,np.where(c<=l.shift().rolling(10).min(),-1.,0.))
    u=c.diff();up=u.clip(lower=0).ewm(alpha=.5,adjust=False).mean();dn=(-u).clip(lower=0).ewm(alpha=.5,adjust=False).mean();r2=100-100/(1+up/dn.replace(0,np.nan))
    m200=c.rolling(200).mean()
    R['dip: rsi2 in uptrend']=np.where((c>m200)&(r2<10),1.,np.where(r2>90,-1.,0.))
    w=c.pct_change().rolling(60).std();z=(c/c.shift(5)-1)/(w*5**.5)
    R['5-day overshoot']=np.where(z<-1.5,1.,np.where(z>1.5,-1.,0.))
    return R
def run(mk):
    P=pd.read_sql('select * from prices where market=? order by id,date',db,params=(mk,));ids=sorted(P.id.unique());rng=np.random.default_rng(7);rng.shuffle(ids);half=set(ids[:len(ids)//2])
    out={}
    for s,d in P.groupby('id'):
        if (part=='pick')!=(s in half):continue
        d=d.reset_index(drop=True);c=d.close.values;o=d.open.values;dt=d.date.values
        ok=(dt<'2022-01-01') if part=='pick' else (dt>='2022-01-01')
        if ok.sum()<400:continue
        piv=zig(c);R=cands(d,mk);n=len(c);f20=np.full(n,np.nan);f20[:-20]=c[20:]/c[:-20]-1;f5=np.full(n,np.nan);f5[:-5]=c[5:]/c[:-5]-1
        ok[:200]=False
        for name,st in R.items():
            if ONLY and name not in ONLY:continue
            q=pos_of(st);r=out.setdefault(name,dict(lag=[],cap=[],days=[],leg=0,miss=0,f20=[],f5=[],base20=[],base5=[],flip=0,whip=0,yrs=0,eq=[],hold=[],dd=[],ddh=[]))
            for a,b in zip(piv,piv[1:]):
                if not ok[a] or not ok[b]:continue
                D=1 if c[b]>c[a] else -1;leg=abs(c[b]/c[a]-1);r['leg']+=1
                k=next((i for i in range(a,b) if q[i]==D),None)          # 方向和这一段一致的第一天
                if k is None:r['miss']+=1;r['lag'].append(leg);r['cap'].append(0.);continue
                r['lag'].append(abs(c[k]/c[a]-1));r['days'].append(k-a);r['cap'].append(1-abs(c[k]-c[a])/abs(c[b]-c[a]))
            ix=np.where(ok)[0];ch=[i for i in ix[1:] if q[i]!=q[i-1] and q[i-1]!=0]
            r['flip']+=len(ch);r['yrs']+=len(ix)/250;r['whip']+=sum(b-a<=5 for a,b in zip(ch,ch[1:]))
            for i in ch:
                if not np.isnan(f20[i]):r['f20'].append((q[i],f20[i]));r['f5'].append((q[i],f5[i]))
            r['base20'].append(np.nanmean(f20[ok]>0));r['base5'].append(np.nanmean(f5[ok]>0))
            e=1.;p=0;top=1.;dd=0;H=[]
            for i in ix[1:]:
                w=1 if q[i-1]==1 else 0
                if p and w:e*=c[i]/c[i-1]
                elif w:e*=c[i]/o[i]*.999
                elif p:e*=o[i]/c[i-1]*.999
                p=w;top=max(top,e);dd=min(dd,e/top-1)
            y=len(ix)/250;r['eq'].append(e**(1/y)-1);h=c[ix[-1]]/c[ix[0]];r['hold'].append(h**(1/y)-1);r['dd'].append(dd);cc=c[ix];r['ddh'].append((cc/np.maximum.accumulate(cc)-1).min())
    print(f'\n{mk} {part}: stocks {len(r["eq"])}  hold/yr {np.median(r["hold"])*100:.1f}% dd {np.median(r["ddh"])*100:.0f}%  up in 20d normally {np.mean(r["base20"])*100:.0f}%')
    print(f'{"":26}late%  days  part  miss%  turns/yr whip% | buy up20 sell up20 | gap20  gap5 | yr%  dd%')
    for k,r in out.items():
        g=lambda L,s:np.array([x for a,x in L if a==s]);B,Q=g(r['f20'],1),g(r['f20'],-1);b,qq=g(r['f5'],1),g(r['f5'],-1)
        print(f'{k:26}{np.median(r["lag"])*100:5.1f}{np.median(r["days"]):6.0f}{np.median(r["cap"])*100:6.0f}{r["miss"]/r["leg"]*100:7.0f}{r["flip"]/r["yrs"]:9.1f}{r["whip"]/max(1,r["flip"])*100:7.0f} |{(B>0).mean()*100:8.1f}{(Q>0).mean()*100:9.1f} |{(B.mean()-Q.mean())*100:6.2f}{(b.mean()-qq.mean())*100:6.2f} |{np.median(r["eq"])*100:5.1f}{np.median(r["dd"])*100:5.0f}')
for mk in('A','US'):run(mk)
