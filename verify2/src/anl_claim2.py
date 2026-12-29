"""Claim 2: score the frozen model Hz = 152.747863 - 1.006945 * LP6(TVV0), exactly as given, against nulls. Exploratory part separate."""
import sys, csv, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
A0, B1, TAU = 152.747863, -1.006945, 6.0
RECS = ["r1", "r2", "r3", "r4"]

def lowpass(t, x, tau):
    if tau <= 0: return x.copy()
    y = np.empty_like(x); y[0] = x[0]
    for k in range(1, len(x)):
        y[k] = y[k-1] + (1.0 - np.exp(-(t[k]-t[k-1])/tau)) * (x[k]-y[k-1])
    return y

def sensors(rec):
    with open(f"data/{rec}/smc.csv") as f:
        rows = list(csv.reader(f))
    head = rows[0]
    t = np.array([int(r[0]) for r in rows[1:]], float) / 24e6
    tv = np.array([float(r[1]) for r in rows[1:]])
    full = [r for r in rows[1:] if len(r) == len(head)]
    tf = np.array([int(r[0]) for r in full], float) / 24e6
    M = np.array([[float(v) for v in r[2:]] for r in full])
    return t, tv, tf, head[2:], M

def phases(rec):
    with open(f"data/{rec}/phases.csv") as f:
        return [(r["type"], int(r["start"])/24e6, int(r["end"])/24e6) for r in csv.DictReader(f)]

def measured(rec, win):
    """Difference in Hz per window of `win` seconds, from the model fit of quarter-second pieces (median-free mean)."""
    z = np.load(f"data/{rec}/fit.npy"); mid = z[:,0]*46875/64/24e6; f = z[:,1]
    k = int(round(win/0.25))
    m = len(f)//k
    return mid[:m*k].reshape(m,k).mean(1), f[:m*k].reshape(m,k).mean(1)

def score(err):
    return f"rmse {np.sqrt(np.mean(err**2)):6.3f}  mae {np.mean(np.abs(err)):6.3f}  median|e| {np.median(np.abs(err)):6.3f}  bias {np.mean(err):+6.3f}"

S = {r: sensors(r) for r in RECS}
for win in (0.25, 1.0, 5.0):
    print(f"\n######## windows of {win} s ########")
    pool = {}
    def add(k, v): pool.setdefault(k, []).append(v)
    Y = []
    for rec in RECS:
        t, tv, tf, names, M = S[rec]
        tm, y = measured(rec, win)
        lp = lowpass(t, tv, TAU)
        pred = A0 + B1*np.interp(tm, t, lp)
        raw = A0 + B1*np.interp(tm, t, tv)
        Y.append(y)
        add("frozen model (LP 6 s)", pred - y)
        add("unlagged sensor, same numbers", raw - y)
        for sh in (-60,-40,-20,-10,-5,5,10,20,40,60):
            k = int(round(sh/win)); add(f"time-shifted {sh:+d} s (circular)", np.roll(pred, k) - y)
        add("oracle constant per recording (mean)", y.mean() - y)
        if win == 1.0:
            print(f"  {rec}: measured {y.min():7.2f}..{y.max():7.2f} Hz; TVV0 {tv.min():.1f}..{tv.max():.1f} C; frozen: {score(pred-y)}")
    y = np.concatenate(Y)
    pool["best single constant, fitted on this fresh data (mean)"] = [y.mean() - y]
    pool["best single constant for mae (median)"] = [np.median(y) - y]
    print(f"  pooled n={len(y)}; spread of measured values: sd {y.std():.3f} Hz, mean {y.mean():.3f}")
    for k, v in pool.items():
        print(f"    {k:55s} {score(np.concatenate(v))}")

print("\n######## by load phase, 1 s windows, frozen model ########")
by = {}
for rec in RECS:
    t, tv, *_ = S[rec]; tm, y = measured(rec, 1.0); err = A0 + B1*np.interp(tm, t, lowpass(t, tv, TAU)) - y
    ph = phases(rec)
    for tt, e, yy in zip(tm, err, y):
        lab = next((p[0] for p in ph if p[1] <= tt < p[2]), "outside")
        by.setdefault(lab, []).append((e, yy, np.interp(tt, t, tv)))
for k, v in by.items():
    v = np.array(v); print(f"  {k:8s} n={len(v):4d}  measured mean {v[:,1].mean():7.2f}  TVV0 mean {v[:,2].mean():5.1f}  {score(v[:,0])}")

print("\n######## EXPLORATORY (refits; not the frozen claim), 1 s windows ########")
data = {rec: measured(rec, 1.0) for rec in RECS}
def feats(rec, x_t, x, tau):
    tm, _ = data[rec]; return np.interp(tm, x_t, lowpass(x_t, x, tau))
def fit(train, test, getx):
    X = np.concatenate([getx(r) for r in train]); Y = np.concatenate([data[r][1] for r in train])
    b, a = np.polyfit(X, Y, 1)
    err = np.concatenate([a + b*getx(r) - data[r][1] for r in test])
    return a, b, err
taus = [0,1,2,3,4,5,6,7,8,10,12,15,20,30,45,60]
for train, test in ((["r1","r2"], ["r3","r4"]), (["r3","r4"], ["r1","r2"]), (RECS, RECS)):
    getx = lambda r: feats(r, S[r][0], S[r][1], TAU)
    a, b, err = fit(train, test, getx)
    print(f"  TVV0, tau 6 refit, train {'+'.join(train)} test {'+'.join(test)}: a={a:.3f} b={b:.4f}  {score(err)}")
    best = None
    for tau in taus:
        gx = lambda r: feats(r, S[r][0], S[r][1], tau)
        _, _, etr = fit(train, train, gx)
        sc = np.sqrt(np.mean(etr**2))
        if best is None or sc < best[0]: best = (sc, tau, gx)
    a, b, err = fit(train, test, best[2])
    print(f"     tau chosen on train: {best[1]} s, a={a:.3f} b={b:.4f}  test {score(err)}")
names = S["r1"][3]
for r in RECS: need(S[r][3] == names, "same sensor list")
for train, test in ((["r1","r2"], ["r3","r4"]), (["r3","r4"], ["r1","r2"])):
    out = []
    for j, nm in enumerate(names):
        if any(np.ptp(S[r][4][:,j]) == 0 or (S[r][4][:,j] < 5).any() for r in RECS): continue
        best = None
        for tau in (0,2,4,6,8,12,20,30):
            gx = lambda r, j=j, tau=tau: feats(r, S[r][2], S[r][4][:,j], tau)
            _, _, etr = fit(train, train, gx); sc = np.sqrt(np.mean(etr**2))
            if best is None or sc < best[0]: best = (sc, tau, gx)
        a, b, err = fit(train, test, best[2])
        out.append((np.sqrt(np.mean(err**2)), best[0], nm, best[1], b))
    print(f"  all temperature keys, train {'+'.join(train)} test {'+'.join(test)}: {len(out)} usable")
    tr = sorted(out, key=lambda o: o[1])
    print("    top 6 chosen by TRAIN error (key, tau, slope, train rmse, test rmse):", [(o[2], o[3], round(float(o[4]),3), round(float(o[1]),2), round(float(o[0]),2)) for o in tr[:6]])
    te = sorted(out)
    print("    top 4 by TEST error (hindsight):", [(o[2], o[3], round(float(o[0]),2)) for o in te[:4]])
    for o in out:
        if o[2] == "TVV0": print(f"    TVV0 (2 Hz log): tau {o[3]}, test rmse {o[0]:.2f}; rank by train {1+[x[2] for x in tr].index('TVV0')}, by test {1+[x[2] for x in te].index('TVV0')}")
