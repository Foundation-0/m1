"""Exposure uniformity and load-time shares from the full-trace pilot."""
import numpy as np
from analyze import load, P_NOM

r = load("raw/pilot_full.bin")
a = r["ev"][r["ev"]["kind"] == 1]
d = a["d"]
ph = np.mod(a["t0"].astype(np.float64), P_NOM * 24) / 24
b = np.minimum((ph / P_NOM * 500).astype(int), 499)
tot = np.bincount(b, minlength=500)
slow = np.bincount(b[(d >= 7) & (d <= 47)], minlength=500)
share = slow / tot
print("loads kept %d of %d (%d not stored: buffer too small, a bug in that run)" % (len(a), r["total"], r["dropped"]))
print("share of loads by ticks:", {int(k): round(float((d == k).mean()), 5) for k in range(0, 10)})
print("share 7..47: %.5f   share >=48: %.6f" % (((d >= 7) & (d <= 47)).mean(), (d >= 48).mean()))
print("all loads per 0.25 us phase bin over the whole trace: min/mean %.4f max/mean %.4f"
      % (tot.min() / tot.mean(), tot.max() / tot.mean()))
print("slow share per bin, whole trace (the line drifts): median %.6f max %.6f" % (np.median(share), share.max()))
