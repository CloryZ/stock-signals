# 信号拆开检验: 之后 20 天的上涨比例, 以及比同一天全部股票的平均多/少多少; 区间按月重抽
import sys,sqlite3; sys.path.insert(0,'.'); sys.dont_write_bytecode=True
import numpy as np,pandas as pd,stock as N
from joblib import Parallel,delayed
m=sys.argv[1]; P=pd.read_sql('select id,date,open,close,volume from prices where market=? order by id,date',sqlite3.connect('train.db'),params=(m,))
T=pd.read_sql('select * from total',sqlite3.connect('checks/total.db')).set_index(['id','date']).close if m=='US' else None
def one(s,g):
    c=list(g.close); q=np.ones(len(g)) if T is None else (T[s].reindex(g.date.values).ffill().bfill().values/g.close.values)      # 含分红
    I=N.indicators(c);V=N.votes(c,I,N.volume_ratio(list(g.volume)),None,True)
    a=pd.DataFrame([v or [np.nan]*6 for v in V],columns=['ma','macd','rsi','bb','vol','fin']);a['id']=s;a['date']=g.date.values;k=g.close.reset_index(drop=True)*q;a['f']=k.shift(-20)/k-1
    rows={}
    for n,sc in {'trend':a.ma+a.macd,'reversal':a.rsi+a.bb,'sum without volume':a.ma+a.macd+a.rsi+a.bb,'sum with volume':a.ma+a.macd+a.rsi+a.bb+a.vol}.items():
        th=2 if n!='reversal' else 1; st=[None if np.isnan(x) else 1 if x>=th else -1 if x<=-th else 0 for x in sc]; a[n]=[np.nan if x is None else x for x in st]
        e,h,t,inv=N.backtest(list(g.open.values*q),list(g.close.values*q),st); rows[n]=(e[-1]**(250/len(e))-1,h[-1]**(250/len(h))-1,N.drawdown(e),N.drawdown(h),t/(len(e)/250))
    a['volume alone']=a.vol; return a,rows
R=Parallel(6)(delayed(one)(s,g) for s,g in P.groupby('id')); D=pd.concat([x[0] for x in R]).dropna(subset=['f','ma']); D['x']=D.f-D.groupby('date').f.transform('mean'); D['mon']=D.date.str[:7]; mons=sorted(D.mon.unique()); rg=np.random.default_rng(0); W=rg.integers(0,len(mons),(400,len(mons)))
print(f'== {m}: {D.id.nunique()} stocks {D.date.min()}..{D.date.max()}, any day up {100*(D.f>0).mean():.1f}%, mean {100*D.f.mean():.2f}%')
for n in ('trend','reversal','volume alone','sum without volume','sum with volume'):
    out=[]
    for late in (False,True):
        z=D[(D.date>='2022')==late]; b,s=z[z[n]==1],z[z[n]==-1]; out.append('%s strong up %.1f%% weak up %.1f%%, gap vs same-day avg %+.2f'%('2022+' if late else 'before',100*(b.f>0).mean(),100*(s.f>0).mean(),100*(b.x.mean()-s.x.mean())))
    G=D.groupby(['mon',n]).x.agg(['sum','count']).unstack(fill_value=0).reindex(mons).fillna(0); g=lambda k:G[('sum',k)].values[W].sum(1)/G[('count',k)].values[W].sum(1); q=np.quantile(g(1.)-g(-1.),[.025,.975])*100
    print(f'{n:19} | {out[0]} | {out[1]} | all-years gap 95% range [{q[0]:+.2f}, {q[1]:+.2f}] | strong on {100*(D[n]==1).mean():.0f}% of days, weak {100*(D[n]==-1).mean():.0f}%')
for n in R[0][1]:
    a=np.array([x[1][n] for x in R]); print(f'   follow {n:19} median yearly {np.median(a[:,0])*100:+.1f}% vs hold {np.median(a[:,1])*100:+.1f}%, better in {100*(a[:,0]>a[:,1]).mean():.0f}% of stocks; worst fall {np.median(a[:,2])*100:.0f}% vs {np.median(a[:,3])*100:.0f}%; {np.median(a[:,4]):.0f} trades a year')
for n in ('trend','reversal','volume alone','sum with volume'): b,s=D[D[n]==1],D[D[n]==-1]; print(f'ALL {m} {n}: strong/oversold/thin up {100*(b.f>0).mean():.1f}%, weak/overbought/heavy up {100*(s.f>0).mean():.1f}%, any {100*(D.f>0).mean():.1f}%, gap {100*(b.x.mean()-s.x.mean()):+.2f}')
