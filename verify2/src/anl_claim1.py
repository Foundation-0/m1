"""Claim 1: frequency by four estimators, held-out prediction against matched nulls, jitter, phase continuity."""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
rng = np.random.default_rng(20261228)
W = 8192                                   # 0.25 s training window, next 0.25 s held out
for rec in ["r1", "r2", "r3", "r4"]:
    n, a, ok, code = load_beats(f"data/{rec}/beats.bin")
    print(f"\n== {rec}: beats {len(n)}; plain {int((code==0).sum())} held {int((code==1).sum())} skip {int((code==2).sum())} unobserved {int((code==3).sum())} other {int((code==4).sum())}")
    lo, ln, sign = interval(n)
    ev = ok & (a != 0)
    print(f"  events whose beat length disagrees with the rule (held only after 732, skip only after 733): {int((a[ev] != sign[ev]).sum())} of {int(ev.sum())}")
    res = {k: [] for k in ["model", "d0", "neg", "perm", "allplain"]}
    hz = []
    for s in range(0, len(n) - 2*W, 4*W):
        tr = slice(s, s+W); te = slice(s+W, s+2*W)
        if ok[tr].mean() < 0.5 or ok[te].mean() < 0.5: continue
        f, th, _ = fit_window(n[tr], a[tr], ok[tr])
        hz.append((f, est_demod(n[tr], a[tr], ok[tr]), est_count(a[tr], ok[tr]), est_rate_line(a[tr], ok[tr])))
        def acc(theta, d): return float((predict(n[te], theta, d)[ok[te]] == a[te][ok[te]]).mean())
        res["model"].append(acc(th, f/FS))
        th0, _ = fit_theta(n[tr], a[tr], ok[tr], 0.0); res["d0"].append(acc(th0, 0.0))
        thn, _ = fit_theta(n[tr], a[tr], ok[tr], -f/FS); res["neg"].append(acc(thn, -f/FS))
        ap = a[tr].copy()                  # permute observed codes within each beat-length class: keeps every count, destroys order
        for sg in (1, -1):
            m = np.flatnonzero(ok[tr] & (sign[tr] == sg)); ap[m] = ap[rng.permutation(m)]
        fp, tp, _ = fit_window(n[tr], ap, ok[tr]); res["perm"].append(acc(tp, fp/FS))
        res["allplain"].append(float((a[te][ok[te]] == 0).mean()))
    print(f"  held-out exact 3-way code accuracy over {len(res['model'])} window pairs (fit on 0.25 s, predict the next 0.25 s):")
    for k, lab in [("model", "two rates, fitted difference"), ("d0", "one crystal (difference 0)"), ("neg", "difference with sign flipped"), ("perm", "fit on permuted training codes"), ("allplain", "always guess plain")]:
        v = np.array(res[k]); print(f"    {lab:34s} mean {v.mean():.4f}  median {np.median(v):.4f}  min {v.min():.4f}  max {v.max():.4f}")
    h = np.array(hz)
    print(f"  difference Hz, per 0.25 s window: model mean {h[:,0].mean():.2f} (range {h[:,0].min():.2f}..{h[:,0].max():.2f}); ppm = Hz/24 -> {h[:,0].mean()/24:.3f}")
    for i, lab in [(1, "demodulated line"), (2, "held-minus-skip count"), (3, "blind event-rate line |f|")]:
        e = h[:,i] - h[:,0]; print(f"    {lab:28s} minus model: mean {e.mean():+.3f}  rms {np.sqrt((e**2).mean()):.3f}  max {np.abs(e).max():.2f}")
