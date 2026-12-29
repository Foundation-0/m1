"""Fast predictor against the Fraction checker, no engine."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict as P
F = np.float16
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
n = bad = 0
for t in range(4000):
    k = int(rng.integers(1, 9))
    def g():
        mode = rng.integers(0, 3)
        if mode == 0:
            u = rng.integers(0, 0x7c00, k).astype(np.uint16) | (rng.integers(0, 2, k).astype(np.uint16) << 15)
            return u.view(F).copy()
        lo, hi = (-12, -5) if mode == 1 else (5, 9)
        return (rng.choice([-1, 1], k) * (1 + rng.integers(0, 1024, k) / 1024) * 2.0 ** rng.integers(lo, hi, k)).astype(F)
    a, b = g(), g()
    fast = P.predict(a[:, None], b[:, None])[0]
    slow = F(P.slow_one(a, b))
    n += 1
    bad += fast.view(np.uint16) != slow.view(np.uint16)
if bad:
    raise SystemExit(f"FAIL {bad} of {n}")
print("selftest cases", n, "disagreements", bad)
