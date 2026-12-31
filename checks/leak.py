# 泄漏检查: 1) 每个考试年份, 训练样本的结果日期最晚是哪天  2) 再空出 20 / 60 天, 分数有没有变低(有泄漏就会明显变低)  3) 故意放进重叠样本作对照
import sys; sys.path.insert(0,'.'); sys.dont_write_bytecode=True
import numpy as np,pandas as pd,train as T
from joblib import Parallel,delayed
m=sys.argv[1]; P,D=T.table(m); plan=T.PLAN[m]; dates=np.array(sorted(D.date.unique()))
bad=0
for y in plan['exam']:
    tr=D[D.end<f'{y}-01-01']; te=D[D.yr==y]; bad+=(tr.end>=te.date.min()).sum(); print(m,y,'train signal days to',tr.date.max(),'| their outcomes end',tr.end.max(),'| exam starts',te.date.min())
print('training rows whose outcome reaches into the exam year:',bad)
# end 确实是 20 个交易日以后, 最高最低也不超过它
g=P[P.id==P.id.iloc[0]].reset_index(drop=True); z=D[D.id==g.id[0]].iloc[100]; k=g.index[g.date==z.date][0]; print('outcome day is +20 rows:',g.date[k+20]==z.end,'| low matches days 1-20:',abs(g.low[k+1:k+21].min()/g.close[k]-1-z.low)<1e-12)
def one(t,y,f,gap):
    cut=f'{y}-01-01'; i=np.searchsorted(dates,cut)
    mask=(D.date<cut) if gap<0 else (D.end<(dates[i-gap] if gap else cut)); te=(D.yr==y)&(D.fold==f)
    return D.loc[te,[t]].assign(p=T.fit(D,t,mask&(D.fold!=f)).predict_proba(D.loc[te,T.COLS[t]])[:,1]).rename(columns={t:'y'}) if te.any() else None
for t in plan['targets']:
    out=[]
    for gap in (0,20,60,-1):
        Q=pd.concat(Parallel(6)(delayed(one)(t,y,f,gap) for y in plan['exam'] for f in range(4))); out.append(T.roc_auc_score(Q.y,Q.p))
    print(m,t,'AUC as built %.4f | extra 20-day gap %.4f | extra 60-day gap %.4f | overlap let in on purpose %.4f'%tuple(out))
