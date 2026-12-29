"""Claim 1 alternatives: phase continuity (slip), steadiness of the difference, edge jitter, other spectral lines."""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
W = 8192
for rec in ["r1", "r2", "r3", "r4"]:
    n, a, ok, code = load_beats(f"data/{rec}/beats.bin")
    rows = []; d0 = None
    for s in range(0, len(n) - W + 1, W):
        sl = slice(s, s+W)
        if ok[sl].mean() < 0.5: rows.append(None); continue
        f, th, sc = fit_window(n[sl], a[sl], ok[sl])
        mid = n[s + W//2]; phase = (th + (mid*(f/FS)) % 1.0) % 1.0
        rows.append((mid, f, phase, sc, s))
    good = [r for r in rows if r]
    # unwrap the fitted phase window to window, predicting each step from the two fitted differences
    total = 0.0; miss = []
    for p, q in zip(good[:-1], good[1:]):
        expect = 0.5*(p[1] + q[1])/FS*(q[0]-p[0])
        got = (q[2] - p[2] - expect + 0.5) % 1.0 - 0.5
        miss.append(got); total += expect + got
    miss = np.array(miss); f = np.array([r[1] for r in good])
    T = (good[-1][0] - good[0][0]) / FS
    print(f"\n== {rec}: {len(good)} quarter-second windows; unwrapped slip {total:.1f} ticks in {T:.1f} s = {total/T:.3f} Hz")
    print(f"  step-to-step phase surprise: rms {np.sqrt((miss**2).mean()):.4f} tick, max {np.abs(miss).max():.3f}; in-window agreement median {np.median([r[3] for r in good]):.4f}")
    d1 = np.diff(f); print(f"  difference between neighbouring windows: rms {np.sqrt((d1**2).mean()):.3f} Hz, max {np.abs(d1).max():.2f} Hz  (two-sample deviation {np.sqrt((d1**2).mean()/2)/24e6:.2e})")
    if rec == "r1":
        # edge jitter: event fraction against signed distance (tick) from the nearest edge of the predicted interval
        D = []; E = []
        for r in good:
            s = r[4]; sl = slice(s, s+W); m = ok[sl]; nn = n[sl][m]; aa = a[sl][m]
            th = (r[2] - (r[0]*(r[1]/FS)) % 1.0) % 1.0
            e = (th + (nn*(r[1]/FS)) % 1.0) % 1.0
            lo, ln, sign = interval(nn)
            u = (e - lo) % 1.0
            dist = np.where(u < ln, np.minimum(u, ln-u), -np.minimum(u-ln, 1.0-u))
            D.append(dist); E.append(aa != 0)
        D = np.concatenate(D); E = np.concatenate(E)
        print("  event fraction by distance from the predicted edge (tick; positive = inside):")
        for c in [-0.15,-0.08,-0.05,-0.03,-0.02,-0.01,0,0.01,0.02,0.03,0.05,0.08,0.15]:
            m = np.abs(D - c) < 0.005
            if m.sum(): print(f"    {c:+.2f}: {E[m].mean():.3f} (n={int(m.sum())})")
        print(f"  overall disagreement: {np.mean(E != (D > 0)):.4f}")
        # other periodic disturbances: spectrum of the signed prediction residual over 4 s of quiet data
        resid = np.zeros(len(n))
        for r in good:
            s = r[4]; sl = slice(s, s+W); th = (r[2] - (r[0]*(r[1]/FS)) % 1.0) % 1.0
            resid[sl] = np.where(ok[sl], a[sl] - predict(n[sl], th, r[1]/FS), 0)
        L = 1 << 17
        P = np.zeros(L//2+1)
        for s in range(0, L*4, L): P += np.abs(np.fft.rfft(resid[s:s+L]))**2
        fr = np.arange(L//2+1) * FS / L
        o = np.argsort(P[8:])[::-1][:6] + 8
        print("  strongest residual lines (Hz, power / median):", [(round(float(fr[i]),1), round(float(P[i]/np.median(P[8:])),1)) for i in o])
    np.save(f"data/{rec}/fit.npy", np.array([(r[0], r[1], r[3]) for r in good]))
