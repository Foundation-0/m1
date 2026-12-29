"""Pilot-only exploration (not scored)."""
import numpy as np
from analyze import load

r = load("raw/pilot_full.bin")
ev = r["ev"]
a = ev[ev["kind"] == 1]
g = ev[ev["kind"] == 2]
d = a["d"]
print("loads", r["total"], "kept", len(a), "dropped", r["dropped"], "gaps", len(g))
h = np.bincount(np.minimum(d, 100))
print("duration ticks share:", {i: round(float(h[i]) / len(d), 6) for i in range(min(16, len(h))) if h[i]})
print("share 7..47", round(float(((d >= 7) & (d <= 47)).mean()), 5), "share >=48", float((d >= 48).mean()))
print("gap ticks quantiles", np.quantile(g["d"], [0, .5, .9, .99, 1]) if len(g) else None)
print("cpus", np.bincount(a["cpu"]))
rel = a["t0"].astype(np.int64) - r["start"]

def scan(m, periods, label, seg_s=0.25, res_us=0.5):
    """incoherent mean Rayleigh power using a finely binned series per segment"""
    us = rel[m] / 24.0
    segus = seg_s * 1e6
    nb = int(segus / res_us)
    nseg = int(us.max() // segus)
    acc = np.zeros(len(periods))
    centres = (np.arange(nb) + 0.5) * res_us
    basis = np.exp(2j * np.pi * centres[None, :] / periods[:, None]).astype(np.complex64) if len(periods) <= 64 else None
    used = 0
    for s in range(nseg):
        lo, hi = np.searchsorted(us, [s * segus, (s + 1) * segus])
        if hi - lo < 100:
            continue
        c = np.bincount(((us[lo:hi] - s * segus) / res_us).astype(np.int64), minlength=nb)[:nb].astype(np.float32)
        nz = np.flatnonzero(c)
        for k in range(0, len(periods), 100):
            z = np.exp(2j * np.pi * np.outer(1.0 / periods[k:k + 100], centres[nz[::1]])).astype(np.complex64) @ c[nz] if len(nz) < 40000 else None
            if z is None:
                z = np.array([np.dot(np.exp(2j * np.pi * centres / p).astype(np.complex64), c) for p in periods[k:k + 100]])
            acc[k:k + 100] += np.abs(z) ** 2 / c.sum()
        used += 1
    acc /= used
    k = int(np.argmax(acc))
    print(label, "n", int(m.sum()), "best period us", round(float(periods[k]), 4), "power", round(float(acc[k]), 1),
          "median", round(float(np.median(acc)), 2), "segments", used)
    return acc

sl = (d >= 7) & (d <= 47)
scan(sl, np.linspace(124.6, 125.6, 101), "slow 7..47 coarse")
scan(sl, np.linspace(125.06, 125.11, 51), "slow 7..47 fine")
for per in (62.542, 41.695, 31.271, 250.168):
    scan(sl, np.array([per * 0.9999, per, per * 1.0001]), "harmonic %.3f" % per)
