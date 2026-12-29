import json
import numpy as np
from analyze import load, analyze, summary, wrap, P_NOM, TICKS_PER_US

r = load("raw/pilot_full.bin")
ev = r["ev"]
a = ev[ev["kind"] == 1]
d = a["d"]
rel = (a["t0"].astype(np.int64) - r["start"]) / 24.0
ph = np.mod(a["t0"].astype(np.float64), P_NOM * 24) / 24
first = rel < 0.2e6
nb = 500
b = (ph[first] / P_NOM * nb).astype(int)
tot = np.bincount(b, minlength=nb)
for lo, hi in [(5, 6), (7, 47), (48, 10**9)]:
    s = np.bincount(b[(d[first] >= lo) & (d[first] <= hi)], minlength=nb)
    share = s / np.maximum(tot, 1)
    k = int(np.argmax(share))
    print("band", lo, hi, "n", int(s.sum()), "peak bin phase", round(k * P_NOM / nb, 2), "peak share",
          round(float(share[k]), 5), "median share", round(float(np.median(share)), 6))
    print("  share around peak (0.25 us bins):", [round(float(share[(k + j) % nb]), 4) for j in range(-6, 9)])
print("exposure by phase (all loads): min %d max %d mean %.1f" % (tot.min(), tot.max(), tot.mean()))
# mean duration by phase
md = np.bincount(b, weights=np.minimum(d[first], 47), minlength=nb) / np.maximum(tot, 1)
print("mean dur ticks: median over phase %.4f max %.4f" % (np.median(md), md.max()))
res = analyze("raw/pilot_b.bin")
print(json.dumps(summary(res), indent=0))
np.save("raw/pilot_tpl.npy", res["template"])
tpl = res["template"]
print("template around 0:", [round(float(tpl[j % 500]), 2) for j in range(-10, 14)])
tc, phi = res["tc"], res["phi"]
print("phi every 5th window:", [round(float(x), 2) for x in phi[::5]])
