"""训练和考试: .venv/bin/python train.py [A|US]   读 train.db, 写 model.json
考试规则: 1) 只用考试那年以前的数据训练, 而且结果也要在那年以前就知道; 2) 股票分 4 组, 考哪一组就不用那一组训练。
所以考的都是模型没见过的时间, 也没见过的股票。方法是在更早的年份上选好的, 考试年份只用来打分。"""
import json, sqlite3, sys, warnings
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer, StandardScaler
import model
warnings.filterwarnings('ignore')
AHEAD, JUMP = 20, .10
# 美股没有 beat: 名单是从现在的大公司里抽的, 只挑波动最大的也能 1 元变 7.7 元, 说明成绩来自"提前挑了赢家", 不可信
PLAN = {'A': dict(first=2019, exam=range(2023, 2027), targets=['beat', 'fall', 'rise']), 'US': dict(first=2014, exam=range(2020, 2027), targets=['fall', 'rise'])}
COLS = {'beat': model.FEATS, 'fall': model.VOLS, 'rise': model.VOLS}

def table(market):
    P = pd.read_sql('select * from prices where market=? order by id,date', sqlite3.connect(model.Path(__file__).parent / 'train.db'), params=(market,)); out = []
    for sid, g in P.groupby('id'):
        g = g.reset_index(drop=True); F = model.features(g.open, g.high, g.low, g.close, g.volume)
        F['id'], F['date'], F['end'], F['f20'] = sid, g.date, g.date.shift(-AHEAD), g.close.shift(-AHEAD) / g.close - 1
        F['low'] = pd.concat([g.low.shift(-k) for k in range(1, AHEAD + 1)], axis=1).min(axis=1) / g.close - 1; F['high'] = pd.concat([g.high.shift(-k) for k in range(1, AHEAD + 1)], axis=1).max(axis=1) / g.close - 1
        out.append(F.iloc[250:])
    D = pd.concat(out).dropna().reset_index(drop=True); D['yr'] = D.date.str[:4].astype(int)
    D['beat'] = D.f20 > D.groupby('date').f20.transform('median'); D['fall'] = D.low < -JUMP; D['rise'] = D.high > JUMP
    ids = np.array(sorted(D.id.unique())); D['fold'] = D.id.map({s: i % 4 for i, s in enumerate(np.random.default_rng(7).permutation(ids))})
    return P, D

def fit(D, t, mask):
    i = np.flatnonzero(mask)[::4]; X = D[COLS[t]].iloc[i]
    return make_pipeline(QuantileTransformer(output_distribution='normal', n_quantiles=200, subsample=20000, random_state=0), StandardScaler(), LogisticRegression(C=.02, max_iter=500)).fit(X, D[t].iloc[i])

def pack(p):
    q, s, l = [x[1] for x in p.steps]; r = lambda a, k=6: [float(f'{v:.{k}g}') for v in a]
    return dict(knots=[r(q.quantiles_[:, j]) for j in range(q.quantiles_.shape[1])], mean=r(s.mean_), scale=r(s.scale_), coef=r(l.coef_[0]), bias=float(l.intercept_[0]))

def portfolio(P, Q):
    """每 20 个交易日换一次, 买分数最高的 1/5, 第二天开盘成交, 每次买卖成本 0.1%; 4 个起点取平均"""
    O = P.pivot(index='date', columns='id', values='open').ffill(); R = Q.pivot(index='date', columns='id', values='p'); days, res = list(R.index), []
    for off in (0, 5, 10, 15):
        w, old = np.ones(3), [set()] * 3
        for k in range(off, len(days) - AHEAD - 1, AHEAD):
            z = R.loc[days[k]].dropna(); m = max(3, len(z) // 5); g = O.loc[days[k + AHEAD + 1]] / O.loc[days[k + 1]] - 1
            for j, pick in enumerate((set(z.nlargest(m).index), set(z.index), set(z.nsmallest(m).index))): w[j] *= 1 + g[list(pick)].mean() - .002 * len(pick - old[j]) / len(pick); old[j] = pick
        res.append(w)
    return [round(float(x), 2) for x in np.mean(res, 0)]

def main(market):
    P, D = table(market); plan = PLAN[market]; exam = dict(years=[plan['exam'][0], plan['exam'][-1]], stocks=int(D.id.nunique()))
    targets = {}
    for t in plan['targets']:
        got = []
        for y in plan['exam']:
            for f in range(4):
                te = (D.yr == y) & (D.fold == f)
                if te.any(): got.append(D.loc[te, ['id', 'date', 'yr', t]].assign(p=fit(D, t, (D.end < f'{y}-01-01') & (D.fold != f)).predict_proba(D.loc[te, COLS[t]])[:, 1]))
        Q = pd.concat(got); b = pd.qcut(Q.p, 5)
        exam[t] = dict(auc=round(roc_auc_score(Q[t], Q.p), 3), years=[round(roc_auc_score(z[t], z.p), 2) for _, z in Q.groupby('yr')], usual=round(float(Q[t].mean()), 3), bins=[[round(float(z.p.mean()), 3), round(float(z[t].mean()), 3)] for _, z in Q.groupby(b, observed=True)])
        if t == 'beat': exam['port'] = portfolio(P, Q)
        targets[t] = dict(cols=COLS[t], years={str(y): pack(fit(D, t, D.end < f'{y}-01-01')) for y in range(plan['first'], int(D.date.max()[:4]) + 2)})
    print(market, json.dumps(exam)); return dict(targets=targets, exam=exam)

if __name__ == '__main__':
    f = model.Path(__file__).parent / 'model.json'
    for m in sys.argv[1:] or PLAN:
        part = main(m); M = json.loads(f.read_text()) if f.exists() else {}; M[m] = part; f.write_text(json.dumps(M, separators=(',', ':')))
