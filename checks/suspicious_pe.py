# 市盈率检验用的样本里, 有没有单位或科目错误造成的离谱市盈率
import sqlite3,pandas as pd
Y=pd.read_sql('select * from y order by id,end',sqlite3.connect('checks/sec60.db')); P=pd.read_sql("select id,date,close from prices where market='US' order by date",sqlite3.connect('train.db')); bad=[]
for s,d in Y.groupby('id'):
    p=P[P.id==s]; d=d.reset_index(drop=True); n=d.shares.astype(float).copy()
    for i in range(len(d)-1,0,-1):
        q=n[i]/n[i-1] if n[i-1] else float('nan')
        if q>1.5 or q<.6: n[:i]*=round(q) if q>1.5 else q
    for i in range(len(d)):
        t=p[p.date>d['pub'][i]]
        if len(t) and n[i]>0 and d.ni[i]==d.ni[i] and d.ni[i]>0:
            x=t.close.iloc[0]*n[i]/d.ni[i]
            if x<3 or x>1000: bad.append((s,d.end[i],round(x,3),d.shares[i]))
print(len(Y),'company-years; P/E below 3 or above 1000:',bad)
