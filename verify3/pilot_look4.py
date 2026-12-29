import numpy as np
from analyze import load
r = load("raw/pilot_b.bin")
ev = r["ev"]
t = (ev["t0"].astype(np.int64) - r["start"]) / 24e6
ph = np.mod(ev["t0"].astype(np.float64), 125.084 * 24) / 24
slow = (ev["kind"] == 0) & (ev["d"] >= 7) & (ev["d"] <= 47)
for a, b, c0 in [(7.19, 7.385, 54.3), (7.39, 7.585, 55.0), (7.59, 7.785, 54.0), (7.79, 7.985, 54.1), (8.0, 8.185, 71.7)]:
    m = slow & (t >= a) & (t < b) & (np.abs(ph - c0) < 2.5)
    A = np.polyfit(t[m], ph[m], 1)
    for _ in range(4):
        res = ph - np.polyval(A, t)
        k = m & (np.abs(res) < 0.9)
        A = np.polyfit(t[k], ph[k], 1)
    res = ph - np.polyval(A, t)
    k = m & (np.abs(res) < 0.9)
    out = [(int(c), int((k & (ev["cpu"] == c)).sum()), round(float(np.mean(res[k & (ev["cpu"] == c)])), 3))
           for c in np.unique(ev["cpu"][k])]
    print("tooth %.2f slope %.2f us/s, inside 0.9 us: %.3f; (cpu, n, mean offset us):" % (a, A[0], k.sum() / m.sum()), out)
