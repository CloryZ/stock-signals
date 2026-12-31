"""stock.py 只用到 scipy 的三个函数。整个 scipy 要多下载十几 MB, 所以在这里各写一个, 结果和 scipy 核对过。"""
import math, sys, types
import numpy as np

A = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
B = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01, 1.)
C = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
D = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00, 1.)
def ndtri(p):
    """正态分布的分位数: Acklam 的近似公式, 误差约 1e-9"""
    p = np.asarray(p, float); q = np.minimum(p, 1 - p); t = np.sqrt(-2 * np.log(q)); far = np.polyval(C, t) / np.polyval(D, t); r = (p - .5) ** 2
    return np.where(q < .02425, np.where(p < .5, far, -far), (p - .5) * np.polyval(A, r) / np.polyval(B, r))

def _beta(a, b, x):
    """不完全贝塔函数, 连分式"""
    if x <= 0 or x >= 1: return float(x >= 1)
    if x > (a + 1) / (a + b + 2): return 1 - _beta(b, a, 1 - x)
    f = c = 1.; d = 0.
    for i in range(300):
        m = i // 2; n = 1. if i == 0 else m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)) if i % 2 == 0 else -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1 / (1 + n * d or 1e-300); c = 1 + n / c or 1e-300; f *= c * d
        if abs(1 - c * d) < 1e-14: break
    return math.exp(a * math.log(x) + b * math.log(1 - x) + math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)) / a * (f - 1)
def sf(t, n): p = _beta(n / 2, .5, n / (n + t * t)) / 2; return p if t >= 0 else 1 - p

def linregress(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); n = len(x); dx, dy = x - x.mean(), y - y.mean(); k = (dx * dy).sum() / (dx * dx).sum(); a = y.mean() - k * x.mean()
    s = math.sqrt(((y - a - k * x) ** 2).sum() / (n - 2)); e = s / math.sqrt((dx * dx).sum())
    return types.SimpleNamespace(slope=float(k), intercept=float(a), rvalue=float((dx * dy).sum() / math.sqrt((dx * dx).sum() * (dy * dy).sum())), pvalue=2 * sf(abs(k / e), n - 2), stderr=e, intercept_stderr=s * math.sqrt(1 / n + x.mean() ** 2 / (dx * dx).sum()))

def install():
    m, st, sp = (types.ModuleType(k) for k in ('scipy', 'scipy.stats', 'scipy.special')); st.linregress, st.t, sp.ndtri = linregress, types.SimpleNamespace(sf=sf), ndtri; m.stats, m.special = st, sp
    sys.modules.update({'scipy': m, 'scipy.stats': st, 'scipy.special': sp})
