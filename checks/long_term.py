# 长线检验重做: 含分红收益, 超额收益 Beta 和夏普比率, 市盈率把亏损公司单独分组
import sys,sqlite3; sys.path.insert(0,'.'); sys.dont_write_bytecode=True
import numpy as np,pandas as pd,risk
S='checks'
T=pd.read_sql('select * from total order by date',sqlite3.connect(S+'/total.db')).pivot(index='date',columns='id',values='close'); spy=T.pop('SPY').dropna(); P=pd.read_sql("select id,date,close from prices where market='US' order by date",sqlite3.connect('train.db')).pivot(index='date',columns='id',values='close'); T=T.reindex(P.index).ffill().where(P.notna())
print('stocks',T.shape[1],'missing',sorted(set(P)-set(T.columns)),'| dividends add per year, median %.2f points'%(100*np.median([(T[s].dropna().iloc[-1]/T[s].dropna().iloc[0])**(250/T[s].count())-(P[s].dropna().iloc[-1]/P[s].dropna().iloc[0])**(250/P[s].count()) for s in T])))
r=T.pct_change(fill_method=None); me=T.groupby(T.index.str[:7]).tail(1).index
vol=r.rolling(250).std()*250**.5; fr=T.shift(-250)/T-1; fv=(r.rolling(250).std()*250**.5).shift(-250)
rfd=pd.Series([risk.rate(d[:7],'US')/21 for d in T.index],index=T.index); ex=r.sub(rfd,axis=0); sh=ex.rolling(750).mean()/ex.rolling(750).std()*250**.5
def groups(f,g,name):
    a,b=[],[]
    for t in me:
        z=pd.concat([f.loc[t],g.loc[t]],axis=1).dropna()
        if len(z)<20: continue
        q=z.iloc[:,0].rank(pct=True); a+=z.iloc[:,1][q>.8].tolist(); b+=z.iloc[:,1][q<=.2].tolist()
    print(f'{name:34} high {100*np.median(a):.1f}%  low {100*np.median(b):.1f}%  n {len(a)}')
groups(vol,fv,'volatility -> next-year volatility'); groups(sh,fr,'Sharpe -> next-year total return')
a=[]
for s in T:
    c=T[s].dropna(); m=P[s].dropna().rolling(200).mean(); p=P[s].dropna(); M=c[c.index.isin(me)]; w=(p>m).reindex(M.index).shift(1)[10:]; g=M.pct_change()[10:]; rf=pd.Series([risk.rate(d[:7],'US') for d in g.index],index=g.index); e=(1+g.where(w==True,rf)-.001*(w.astype(float).diff().abs().fillna(0))).cumprod(); b=(1+g).cumprod(); y=len(g)/12
    if y>=5: a.append((e.iloc[-1]**(1/y)-1,b.iloc[-1]**(1/y)-1))
a=np.array(a); print('200-day rule (cash earns T-bill) %.1f%% vs hold %.1f%%, better in %.0f%%'%(*np.median(a,0)*100,(a[:,0]>a[:,1]).mean()*100))
# Beta
mr=risk.monthly(spy.index,spy.values); rows=[]
for s in T:
    c=T[s].dropna(); z=pd.concat([risk.monthly(c.index,c.values),mr],axis=1,join='inner'); z.columns=['y','x']; z=z[z.index<'2026-12']; z=z.sub([risk.rate(k,'US') for k in z.index],axis=0)
    for k in range(36,len(z)): h=z.iloc[max(0,k-60):k]; f=np.polyfit(h.x,h.y,1); rows.append((s,z.index[k],z.y.iloc[k],z.x.iloc[k],f[0],f[1]))
D=pd.DataFrame(rows,columns='id mon y x b a'.split()); g=pd.qcut(D.b.rank(method='first'),5,labels=False); dn=D.x<-.03; print('Beta: down months (market excess %.1f%%, %d months) by past Beta fifth'%(100*D.x[dn].mean(),D[dn].mon.nunique()),(100*D[dn].groupby(g[dn]).y.mean()).round(1).tolist(),D.mon.min(),D.id.nunique(),'| alpha persists: monthly rank corr %.3f'%np.mean([z.a.corr(z.y-z.b*z.x,method='spearman') for _,z in D.groupby('mon') if len(z)>10]))
# 市盈率
Y=pd.read_sql('select * from y order by id,end',sqlite3.connect(S+'/sec60.db')); R=[]
for s,d in Y.groupby('id'):
    if s not in T: continue
    d=d.reset_index(drop=True); n=d.shares.astype(float).copy()
    for i in range(len(d)-1,0,-1):
        q=n[i]/n[i-1] if n[i-1] else np.nan
        if q>1.5 or q<.6: n[:i]*=round(q) if q>1.5 else q
    p=P[s].dropna(); c=T[s].dropna()
    for i in range(len(d)):
        t=p.index[p.index>d['pub'][i]]
        if len(t)<751 or not n[i]>0 or d.ni[i]!=d.ni[i]: continue
        k=c.loc[t[0]:]; R.append((s,int(d.end[i][:4]),d.ni[i]/(p[t[0]]*n[i]),k.iloc[250]/k.iloc[0]-1,k.iloc[750]/k.iloc[0]-1))
R=pd.DataFrame(R,columns='id yr ey f1 f3'.split()); loss=R[R.ey<=0]; G=R[R.ey>0].copy(); G=G[G.groupby('yr').id.transform('count')>=15]; k=(-G.ey).groupby(G.yr).rank(pct=True)
print('P/E, profitable only:',G.id.nunique(),'companies',G.yr.min(),G.yr.max())
for nm,z in (('high P/E third',G[k>2/3]),('middle third',G[(k>1/3)&(k<=2/3)]),('low P/E third',G[k<=1/3]),('loss-making',loss)): print(f'   {nm:16} n {len(z):3} companies {z.id.nunique():2} median P/E {1/z.ey.median():6.1f} | next 1y {100*z.f1.median():5.1f}% next 3y {100*z.f3.median():5.1f}%  middle half {100*z.f3.quantile(.25):.0f}..{100*z.f3.quantile(.75):.0f}%')
w=np.array([(-q.ey).corr(q.f3,method='spearman') for _,q in G.groupby('yr')]); print('   rank corr of P/E with next 3y return by year: mean %.2f, range %.2f..%.2f, years below zero %d/%d'%(w.mean(),w.min(),w.max(),(w<0).sum(),len(w)))
