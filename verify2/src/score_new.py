"""Fresh runs, recorded after out/frozen_repair.json was written. Scores the claim's frozen model and the frozen repairs; no refitting."""
import sys, json, csv, numpy as np
import pathlib
sys.path.insert(0, __file__.rsplit("/", 1)[0])
exec(pathlib.Path(__file__.rsplit("/", 1)[0] + "/anl_claim2.py").read_text().split("S = {r:")[0])
REP = json.loads(pathlib.Path("out/frozen_repair.json").read_text())
HIST = ["r1","r2","r3","r4"]
prior_mean = 104.488     # mean of the measured difference over r1-r4, fixed before r5/r6
def rms(e): return float(np.sqrt(np.mean(e**2)))
for rec in sys.argv[1:]:
    n, a, ok, code = load_beats(f"data/{rec}/beats.bin")
    W = 8192; rows = []
    for s in range(0, len(n)-W+1, W):
        sl = slice(s, s+W)
        if ok[sl].mean() < 0.5: continue
        f, th, sc = fit_window(n[sl], a[sl], ok[sl]); rows.append((n[s+W//2], f, sc))
    z = np.array(rows); np.save(f"data/{rec}/fit.npy", z)
    ev = ok & (a != 0)
    tm, y = measured(rec, 1.0)
    t, tv, tf, names, M = sensors(rec)
    print(f"\n== {rec}: phases {[p[0] for p in phases(rec)]}; {len(y)} one-second windows; measured {y.min():.2f}..{y.max():.2f} Hz (mean {y.mean():.2f}); TVV0 {tv.min():.1f}..{tv.max():.1f} C; in-window model agreement median {np.median(z[:,2]):.3f}")
    lp = lowpass(t, tv, TAU); pred = A0 + B1*np.interp(tm, t, lp)
    out = [("claim's frozen model (LP 6 s)", pred - y), ("unlagged sensor, same numbers", A0 + B1*np.interp(tm,t,tv) - y)]
    for sh in (-20,-10,10,20): out.append((f"time-shifted {sh:+d} s (circular)", np.roll(pred, sh) - y))
    out += [("constant = mean of r1-r4 (fixed beforehand)", prior_mean - y), ("constant = this run's own mean (hindsight)", y.mean() - y)]
    t_all = np.concatenate([sensors(r)[0] for r in HIST] + [t]); tv_all = np.concatenate([sensors(r)[1] for r in HIST] + [tv])
    tf_all = np.concatenate([sensors(r)[2] for r in HIST] + [tf]); M_all = np.concatenate([sensors(r)[4] for r in HIST] + [M])
    for fam, m in REP.items():
        cols = []
        for key, tau in m["terms"]:
            if key == "TVV0": cols.append(np.interp(tm, t_all, lowpass(t_all, tv_all, tau)))
            else: cols.append(np.interp(tm, tf_all, lowpass(tf_all, M_all[:, names.index(key)], tau)))
        c = m["coef"]; out.append((f"frozen repair {fam} {m['terms']}", c[0] + c[1]*cols[0] + c[2]*cols[1] - y))
    for k, e in out:
        print(f"    {k:55s} rmse {rms(e):6.2f}  mae {np.mean(np.abs(e)):6.2f}  bias {np.mean(e):+6.2f}")
    print(f"    correlation of the claim's prediction with the measurement: {np.corrcoef(pred,y)[0,1]:+.3f}")
