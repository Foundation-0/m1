"""Post-hoc: do the large jumps fall on the same 200 ms grid as the small ones?"""
import sys
import numpy as np

sys.path.insert(0, ".")
import analyze as A

for n in ("s1", "s3_dram"):
    r = A.analyze("raw/%s.bin" % n)
    small = np.array([j["t"] for j in r["jumps"] if 1.0 <= j["size"] < 3.0])
    big = np.array([j["t"] for j in r["jumps"] if abs(j["size"]) >= 3.0])
    # best grid period near 0.2 s from the small steps
    per = np.linspace(0.195, 0.210, 30001)
    R = [abs(np.exp(2j * np.pi * small / p).mean()) for p in per]
    p = float(per[int(np.argmax(R))])
    mean = np.angle(np.exp(2j * np.pi * small / p).mean())
    off = lambda x: (np.angle(np.exp(1j * (2 * np.pi * x / p - mean))) / (2 * np.pi)) * p * 1000
    print("%s: grid period %.6f s; small steps off-grid ms: median |%.1f|, within 25 ms %.3f"
          % (n, p, np.median(np.abs(off(small))), np.mean(np.abs(off(small)) < 25)))
    print("   large jumps: n %d, within 25 ms of the grid %d, median |offset| %.1f ms; spacing between large jumps s: min %.2f median %.2f max %.2f"
          % (len(big), int((np.abs(off(big)) < 25).sum()), np.median(np.abs(off(big))),
             np.diff(big).min(), np.median(np.diff(big)), np.diff(big).max()))
