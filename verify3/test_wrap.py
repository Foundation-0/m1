"""Regression for the wrap bug: a track that goes once round the circle in
noise-only windows must not turn a small step into one near -125 us."""
import sys
import numpy as np

sys.path.insert(0, ".")
import analyze as A

P = A.P_NOM
W = 0.020
tc = (np.arange(200) + 0.5) * W
phi = 40.0 - 10.0 * tc
phi[100:] += 12.0 - P          # same circle point as +12
cfg = dict(A.CFG)
for name, out in (("segments", A.detect_steps(tc, phi, cfg)), ("two-sided", A.detect_steps_twosided(tc, phi, cfg))):
    sizes = [round(j["size"], 3) for j in out]
    ok = len(sizes) == 1 and abs(sizes[0] - 12.0) < 0.01
    print(name, sizes, "PASS" if ok else "FAIL")
    if not ok:
        sys.exit(1)
