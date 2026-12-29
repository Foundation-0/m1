import numpy as np
from analyze import load
r = load("raw/pilot_b.bin")
ev = r["ev"]
t = (ev["t0"].astype(np.int64) - r["start"]) / 24e6
slow = ev["kind"] == 0
gap = ev["kind"] == 2
for a, b in [(0, 1.36), (1.36, 3.6), (3.6, 7.1), (7.19, 7.99), (8.0, 20)]:
    m = slow & (t >= a) & (t < b)
    print("span %.2f-%.2f cpu counts of slow loads:" % (a, b), np.bincount(ev["cpu"][m], minlength=10).tolist())
print("cpu changes (samples):")
m = ev["kind"] == 1
c = ev["cpu"][m]; tt = t[m]
ch = np.flatnonzero(np.diff(c.astype(int)) != 0)
print(len(ch), "changes; times", np.round(tt[ch][:60], 3).tolist())
g = np.flatnonzero(gap)
big = g[ev["d"][g] >= 48]
print("gaps total", len(g), "gaps near 6.9-8.3:", [(round(float(t[i]), 4), round(float(ev["d"][i]) / 24, 2)) for i in g if 6.9 < t[i] < 8.3][:60])
print("largest gaps:", sorted([(round(float(ev["d"][i]) / 24, 1), round(float(t[i]), 3)) for i in g], reverse=True)[:12])
# clock records
k = r["clk"]
print("mach-cnt offsets", np.unique(k["mach"])[:10], "n", len(np.unique(k["mach"])), "cont-abs", np.unique(k["cont"])[:5], len(np.unique(k["cont"])))
