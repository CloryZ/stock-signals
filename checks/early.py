# 早期提示 / 趋势转向, 网页上实际用的规则; 复查用的一半股票, 2022 年以后。提示 = 前 10 天内真有 10% 级别的转折才算对
import sys,sqlite3; sys.path.insert(0,'.'); sys.dont_write_bytecode=True
S,mk='checks',sys.argv[1]; sys.argv=['x','check','none']
exec(open(S+'/fast.py').read().split("for mk in('A','US')")[0]); from joblib import Parallel,delayed
P=pd.read_sql('select * from prices where market=? order by id,date',sqlite3.connect('train.db'),params=(mk,)); ids=sorted(P.id.unique()); rng=np.random.default_rng(7); rng.shuffle(ids); half=set(ids[:len(ids)//2])
def one(d):
    d=d.reset_index(drop=True); c=d.close.values; n=len(c); ok=(d.date.values>='2022-01-01'); 
    if ok.sum()<400: return []
    piv=zig(c); turn=np.zeros(n)
    for a,b in zip(piv,piv[1:]): turn[a]=1 if c[b]>c[a] else -1
    I=N.indicators(c.tolist()); V=N.votes(c.tolist(),I,N.volume_ratio(d.volume.tolist()),None,True); st=np.array([N.state(v) or 0 for v in V],float); q=pos_of(st)
    ev={'early':np.array([x or 0 for x in N.early(I)],float),'trend':np.r_[0,np.where((q[1:]!=q[:-1])&(q[:-1]!=0),q[1:],0)]}; f=np.full(n,np.nan); f[:-20]=c[20:]/c[:-20]-1; ok[-21:]=False; R=[]
    for k,e in ev.items():
        for D in (1,-1):
            near=np.array([(turn[max(0,i-10):i+1]==D).any() for i in range(n)]); ix=np.where(ok&(e==D))[0]
            R+=[(k,D,'sig',near[i],f[i],d.date[i][:7],0) for i in ix]; R+=[(k,D,'any',near[ok].mean(),(f[ok]>0).mean(),'',len(ix))]
            for a in np.where(ok&(turn==D))[0]:
                z=[i for i in range(a,min(n,a+11)) if e[i]==D]; R+=[(k,D,'turn',bool(z),z[0]-a if z else np.nan,'',abs(c[z[0]]/c[a]-1) if z else np.nan)]
    R.append(('years',0,'y',ok.sum()/250,0,'',0)); return R
D=pd.DataFrame(sum(Parallel(5)(delayed(one)(g) for s,g in P.groupby('id') if s not in half),[]),columns='k d t a b mon c'.split()); yr=D[D.k=='years'].a.sum(); g=np.random.default_rng(0)
for k in ('early','trend'):
    z=D[D.k==k]; s,t,w=z[z.t=='sig'],z[z.t=='turn'],z[z.t=='any']; print(mk,k,'n',len(s),'per stock-year %.1f'%(len(s)/yr),'| real turn %.0f%% false %.0f%% by chance %.0f%%'%(100*s.a.astype(float).mean(),100-100*s.a.astype(float).mean(),100*np.average(w.a.astype(float),weights=w.c)),'| turns caught %.0f%% days late %.0f move %.1f%%'%(100*t.a.astype(float).mean(),t.b.median(),100*t.c.median()))
    for d in (1,-1):
        x,u=s[s.d==d],np.average(w[w.d==d].b.astype(float),weights=w[w.d==d].c); M=[v.values for _,v in x.assign(u=x.b>0).groupby('mon').u]; bs=[np.concatenate([M[i] for i in g.integers(0,len(M),len(M))]).mean() for _ in range(500)]; print('   ','up sign' if d>0 else 'down sign','n',len(x),'later up %.0f%% [%.0f,%.0f], any day %.0f%%'%(100*(x.b>0).mean(),*np.quantile(bs,[.025,.975])*100,100*u))
