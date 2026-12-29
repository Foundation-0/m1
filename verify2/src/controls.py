"""Known-answer controls for the estimators (synthetic, seeded). Not evidence about the machine."""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
rng = np.random.default_rng(7)
def synth(n, hz, theta, jitter, missing):
    e = theta + (n * (hz/FS)) % 1.0 + rng.normal(0, jitter, len(n))
    g = np.floor(e + sfrac(n)); 
    eprev = np.empty_like(e); eprev[1:] = e[1:] - hz/FS; eprev[0] = e[0]
    jp = np.r_[0.0, (e - ((theta + (n*(hz/FS)) % 1.0)))[:-1]]
    eprev = theta + (n*(hz/FS)) % 1.0 - hz/FS + jp
    a = (g - np.floor(eprev + sfrac(n-1))).astype(np.int8)
    ok = rng.random(len(n)) >= missing
    return a, ok
n = 51_000_000_000 + np.arange(16384)
for label, hz, jit, miss in [("two rates 107.3 Hz", 107.3, 0.01, 0.02), ("two rates 83.0 Hz", 83.0, 0.01, 0.02), ("one crystal, 0 Hz", 0.0, 0.01, 0.02)]:
    a, ok = synth(n, hz, 0.3137, jit, miss); tr = slice(0, 8192); te = slice(8192, 16384)
    f, th, _ = fit_window(n[tr], a[tr], ok[tr], d0=None)
    acc = float((predict(n[te], th, f/FS)[ok[te]] == a[te][ok[te]]).mean())
    print(f"{label:22s}: model {f:8.2f}  demod {est_demod(n, a, ok):8.2f}  count {est_count(a, ok):8.2f}  blind line {est_rate_line(a, ok):8.2f}  held-out accuracy {acc:.4f}")
a, ok = synth(n, 107.3, 0.3137, 0.01, 0.02); a = a[rng.permutation(len(a))]
f, th, _ = fit_window(n[:8192], a[:8192], ok[:8192])
print(f"{'shuffled events':22s}: model {f:8.2f}  held-out accuracy {float((predict(n[8192:], th, f/FS)[ok[8192:]] == a[8192:][ok[8192:]]).mean()):.4f}")
