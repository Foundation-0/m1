"""Picture of slow loads: phase (vertical) against time. usage:
python3 -I -c '...' or import and call picture()."""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analyze import load, P_NOM


def picture(path, out, t_lo=0.0, t_hi=None, dt=0.01, dph=0.25, ph_lo=0.0, ph_hi=P_NOM, lo=7, hi=47,
            width=16, height=7, marks=()):
    r = load(path)
    ev = r["ev"]
    m = (ev["kind"] == 0) & (ev["d"] >= lo) & (ev["d"] <= hi)
    t0 = ev["t0"][m]
    t = (t0.astype(np.int64) - r["start"]) / 24e6
    ph = np.mod(t0.astype(np.float64), P_NOM * 24) / 24
    if t_hi is None:
        t_hi = (r["finish"] - r["start"]) / 24e6
    H, _, _ = np.histogram2d(t, ph, bins=[int(round((t_hi - t_lo) / dt)), int(round((ph_hi - ph_lo) / dph))],
                             range=[[t_lo, t_hi], [ph_lo, ph_hi]])
    fig = plt.figure(figsize=(width, height))
    plt.imshow(H.T, origin="lower", aspect="auto", extent=[t_lo, t_hi, ph_lo, ph_hi], cmap="magma",
               vmax=max(1.0, np.quantile(H, 0.999)), interpolation="antialiased")
    for x in marks:
        plt.axvline(x, color="cyan", lw=0.5, alpha=0.6)
    plt.xlabel("seconds")
    plt.ylabel("phase of 125.084 us (us)")
    plt.tight_layout()
    plt.savefig(out, dpi=100)
    plt.close(fig)
