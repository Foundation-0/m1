import sys, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pathlib
sys.path.insert(0, __file__.rsplit("/", 1)[0])
exec(pathlib.Path(__file__.rsplit("/", 1)[0] + "/anl_claim2.py").read_text().split("S = {r:")[0])
fig, ax = plt.subplots(4, 2, figsize=(16, 13))
for i, rec in enumerate(["r1","r2","r3","r4"]):
    t, tv, tf, names, M = sensors(rec); tm, y = measured(rec, 1.0); t0 = tm[0]
    pred = A0 + B1*np.interp(tm, t, lowpass(t, tv, TAU))
    a = ax[i,0]; a.plot(tm-t0, y, "k", label="measured difference"); a.plot(tm-t0, pred, "r", label="frozen model")
    for typ, s, e in phases(rec):
        if typ != "idle": a.axvspan(s-t0, e-t0, alpha=0.12); a.text(s-t0, 118, typ)
    a.set_ylabel(rec + "  Hz"); a.set_ylim(50, 125); a.legend(loc="lower left", fontsize=7)
    b = ax[i,1]
    for k in ["TVV0","TaLP","TW0P","TB0T","TDEL","TCMb"]:
        v = M[:, names.index(k)]; b.plot(tf-t0, v - v[0], label=f"{k} (start {v[0]:.1f})")
    b.legend(fontsize=7, loc="upper left"); b.set_ylabel("C, change")
plt.tight_layout(); plt.savefig("out/series.png", dpi=80)

print("per recording, 1 s windows: rmse of frozen model / this recording's own mean as a constant / constant = pooled mean")
allm = np.concatenate([measured(r,1.0)[1] for r in ["r1","r2","r3","r4"]]).mean()
for rec in ["r1","r2","r3","r4"]:
    t, tv, *_ = sensors(rec); tm, y = measured(rec, 1.0); pred = A0 + B1*np.interp(tm, t, lowpass(t, tv, TAU))
    r = lambda e: float(np.sqrt(np.mean(e**2)))
    print(f"  {rec}: frozen {r(pred-y):6.2f}  own-mean constant {r(y-y.mean()):6.2f}  pooled-mean constant {r(y-allm):6.2f}  correlation(prediction, measured) {np.corrcoef(pred,y)[0,1]:+.3f}")
print("exploratory splits: a constant fitted on the training runs, scored on the test runs")
for train, test in ((["r1","r2"],["r3","r4"]), (["r3","r4"],["r1","r2"])):
    c = np.concatenate([measured(r,1.0)[1] for r in train]).mean(); y = np.concatenate([measured(r,1.0)[1] for r in test])
    print(f"  train {'+'.join(train)} test {'+'.join(test)}: constant {c:.2f} -> rmse {np.sqrt(np.mean((y-c)**2)):.2f} mae {np.mean(np.abs(y-c)):.2f}")
