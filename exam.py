# RULE FIXED BEFORE THE NEW DATA ARRIVED (2026-12-31 00:25): the model trained on the 48 old stocks is examined on the ~152 new ones, 2023-2026.
# SECOND RULE, FIXED 2026-12-31 before any new data: RSI + Bollinger (oversold +1 / overbought -1) and volume heat, each alone, on the ~152 NEW stocks only (checks/signals.py with the 48 old ones removed).
# Each passes only if the 20-day gap against the same-day average is above zero with its 95% month-bootstrap range above zero, and positive both before 2022 and from 2022 on. Otherwise it stays "for reference only".
# "beat" passes if AUC > 0.52 with the 5% bound of a month bootstrap > 0.50 AND the top fifth ends above the average after costs. fall/rise pass if every fifth is within 5 points of what the model said.
import sys;P0=sys.argv[1];sys.path.insert(0,P0);sys.dont_write_bytecode=True
import sqlite3,numpy as np,pandas as pd,model,train as T
from joblib import Parallel,delayed
tab=sys.argv[2];P=pd.read_sql(f"select * from {tab} where market='A' order by id,date",sqlite3.connect(P0+'/train.db'))
def one(sid,g):
    g=g.reset_index(drop=True);m=model.predict('A',list(g.date),g.open,g.high,g.low,g.close,g.volume);F=pd.DataFrame(dict(id=sid,date=g.date,f20=g.close.shift(-20)/g.close-1))
    F['low']=pd.concat([g.low.shift(-k) for k in range(1,21)],axis=1).min(axis=1)/g.close-1;F['high']=pd.concat([g.high.shift(-k) for k in range(1,21)],axis=1).max(axis=1)/g.close-1
    for t in('beat','fall','rise'):F['p_'+t]=pd.Series(m[t],dtype=float)
    return F.iloc[250:]
D=pd.concat(Parallel(6)(delayed(one)(s,g) for s,g in P.groupby('id')));D=D[(D.date>='2023')].dropna().reset_index(drop=True)
D['beat']=D.f20>D.groupby('date').f20.transform('median');D['fall']=D.low<-.1;D['rise']=D.high>.1;D['mon']=D.date.str[:7];D['yr']=D.date.str[:4]
print(tab,D.id.nunique(),'stocks',len(D),'rows',D.date.min(),D.date.max())
for t in('beat','fall','rise'):
    p=D['p_'+t];G=[(z[t].values,z['p_'+t].values) for _,z in D.groupby('mon')];r=np.random.default_rng(0);b=[]
    for _ in range(100):
        k=r.integers(0,len(G),len(G));b.append(T.roc_auc_score(np.concatenate([G[i][0] for i in k]),np.concatenate([G[i][1] for i in k])))
    print(t,'AUC %.3f [%.3f,%.3f]'%(T.roc_auc_score(D[t],p),*np.quantile(b,[.05,.95])),'years',[round(T.roc_auc_score(z[t],z['p_'+t]),2) for _,z in D.groupby('yr')],'said->happened',' '.join(f"{z['p_'+t].mean():.2f}->{z[t].mean():.2f}" for _,z in D.groupby(pd.qcut(p,5))))
v=P.sort_values(['id','date']).groupby('id').close.transform(lambda c:np.sqrt(np.log(c).diff().rolling(60).var()/2+np.log(c).diff().rolling(250,min_periods=120).var()/2));D=D.merge(P[['id','date']].assign(vol=v),on=['id','date'])
print('portfolio top/avg/bottom: model',T.portfolio(P,D.assign(p=D.p_beat)),'| only low volatility',T.portfolio(P,D.assign(p=-D.vol)))
