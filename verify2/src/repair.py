"""EXPLORATORY repair: two thermal terms. Leave-one-run-out; every choice (sensor, lags) made on the three training runs only.
usage: repair.py            (cross-validate, then freeze a model fitted on r1-r4 into out/frozen_repair.json)"""
import sys, json, csv, numpy as np
import pathlib
sys.path.insert(0, __file__.rsplit("/", 1)[0])
exec(pathlib.Path(__file__.rsplit("/", 1)[0] + "/anl_claim2.py").read_text().split("S = {r:")[0])
RUNS = ["r1","r2","r3","r4"]
raw = {r: sensors(r) for r in RUNS}
names = raw["r1"][3]
t_all = np.concatenate([raw[r][0] for r in RUNS]); tv_all = np.concatenate([raw[r][1] for r in RUNS])
tf_all = np.concatenate([raw[r][2] for r in RUNS]); M_all = np.concatenate([raw[r][4] for r in RUNS])
print("gaps between sensor logs (s):", [round(float(raw[b][0][0]-raw[a][0][-1]),1) for a,b in zip(RUNS[:-1],RUNS[1:])])
data = {r: measured(r, 1.0) for r in RUNS}
tm_all = np.concatenate([data[r][0] for r in RUNS]); y_all = np.concatenate([data[r][1] for r in RUNS])
run_id = np.concatenate([np.full(len(data[r][0]), i) for i, r in enumerate(RUNS)])
cache = {}
def feat(key, tau):
    if (key, tau) not in cache:
        if key == "TVV0": cache[(key,tau)] = np.interp(tm_all, t_all, lowpass(t_all, tv_all, tau))
        else: cache[(key,tau)] = np.interp(tm_all, tf_all, lowpass(tf_all, M_all[:, names.index(key)], tau))
    return cache[(key,tau)]
usable = [k for j, k in enumerate(names) if np.ptp(M_all[:,j]) > 0 and M_all[:,j].min() > 5]
def solve(cols, mask):
    X = np.column_stack([np.ones(len(y_all))] + cols)
    c, *_ = np.linalg.lstsq(X[mask], y_all[mask], rcond=None)
    return c, X @ c - y_all
FAM = {
  "A: TVV0 twice (two lags)": [(("TVV0",t1),("TVV0",t2)) for t1 in (2,4,6,8,12) for t2 in (20,30,45,60,90,120,180,300)],
  "B: TVV0 + one other sensor": [(("TVV0",t1),(k,t2)) for t1 in (2,4,6,8,12) for k in usable if k != "TVV0" for t2 in (0,10,20,30,60)],
}
rms = lambda e: float(np.sqrt(np.mean(e**2)))
frozen = {}
for fam, cands in FAM.items():
    held = np.zeros(len(y_all)); picks = []
    for i, r in enumerate(RUNS):
        tr = run_id != i; te = run_id == i
        best = min(cands, key=lambda c: rms(solve([feat(*c[0]), feat(*c[1])], tr)[1][tr]))
        coef, err = solve([feat(*best[0]), feat(*best[1])], tr)
        held[te] = err[te]; picks.append((r, best, rms(err[te])))
    print(f"\nfamily {fam}: {len(cands)} candidates")
    for p in picks: print(f"   held-out {p[0]}: rmse {p[2]:6.2f}   chosen on the other three: {p[1]}")
    print(f"   pooled held-out rmse {rms(held):.2f}  mae {np.mean(np.abs(held)):.2f}")
    best = min(cands, key=lambda c: rms(solve([feat(*c[0]), feat(*c[1])], run_id >= 0)[1]))
    coef, err = solve([feat(*best[0]), feat(*best[1])], run_id >= 0)
    print(f"   fitted on all four: {best} a={coef[0]:.4f} b1={coef[1]:.4f} b2={coef[2]:.4f} in-sample rmse {rms(err):.2f}")
    frozen[fam[0]] = {"terms": [list(best[0]), list(best[1])], "coef": [float(x) for x in coef]}
ho = np.zeros(len(y_all))
for i in range(4): ho[run_id==i] = y_all[run_id!=i].mean() - y_all[run_id==i]
print(f"\nconstant fitted on the other three runs: pooled held-out rmse {rms(ho):.2f}  mae {np.mean(np.abs(ho)):.2f}")
pathlib.Path("out/frozen_repair.json").write_text(json.dumps(frozen, indent=1))
