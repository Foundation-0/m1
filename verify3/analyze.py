"""Detector A: template cross-correlation tracking + two-sided step test.

Sign convention everywhere: phase = (counter time) mod period, in microseconds.
A POSITIVE step means the cluster moved LATER. Nothing here treats the two
signs differently.
"""
import json
import sys

import numpy as np

TICKS_PER_US = 24.0
P_NOM = 125.084
EV = np.dtype([("t0", "<u8"), ("d", "<u4"), ("cpu", "<u2"), ("kind", "<u2")])
CLK = np.dtype([("cnt", "<u8"), ("mach", "<i8"), ("cont", "<i8")])

CFG = dict(period=P_NOM, lo=7, hi=47, window=0.020, nbins=500, zmin=5.0,
           side=4, step_min=1.0, snr_min=5.0, jump=3.0, cut=0.4)


def load(path):
    with open(path, "rb") as f:
        h = np.fromfile(f, "<u8", 8)
        if h[0] != 0x3143455245564552:
            raise ValueError("bad magic in " + path)
        ne, nms, nc = int(h[1]), int(h[2]) & 0xffffffff, int(h[3])
        thr = int(h[2]) >> 32
        ev = np.fromfile(f, EV, ne)
        perms = np.fromfile(f, "<u4", nms)
        clk = np.fromfile(f, CLK, nc)
    return dict(start=int(h[4]), finish=int(h[5]), total=int(h[6]),
                dropped=int(h[7]), thr=thr or 7, ev=ev, perms=perms, clk=clk)


def wrap(x, p):
    return (x + p / 2) % p - p / 2


def times_and_phases(t0, start, period):
    """Seconds since start, and phase from the ABSOLUTE counter value."""
    t = (t0.astype(np.int64) - int(start)) / (TICKS_PER_US * 1e6)
    pt = period * TICKS_PER_US
    ph = np.mod(t0.astype(np.float64), pt) / TICKS_PER_US
    return t, ph


def histograms(t, ph, window, nbins, period, nwin):
    wi = np.floor(t / window).astype(np.int64)
    ok = (wi >= 0) & (wi < nwin)
    b = np.minimum((ph[ok] / period * nbins).astype(np.int64), nbins - 1)
    return np.bincount(wi[ok] * nbins + b, minlength=nwin * nbins).reshape(nwin, nbins).astype(float)


def circ_corr(H, template):
    n = H.shape[1]
    return np.fft.irfft(np.fft.rfft(H, axis=1) * np.conj(np.fft.rfft(template)), n=n, axis=1)


def peak(C, period, excl_us=6.0):
    """Sub-bin peak shift (us) and a robust z score for every row of C."""
    nw, nb = C.shape
    k = np.argmax(C, axis=1)
    r = np.arange(nw)
    y0, y1, y2 = C[r, (k - 1) % nb], C[r, k], C[r, (k + 1) % nb]
    den = y0 - 2 * y1 + y2
    frac = np.where(den < 0, 0.5 * (y0 - y2) / np.where(den == 0, 1, den), 0.0)
    shift = np.mod((k + frac + 0.5) * period / nb, period)
    shift = np.mod(shift - 0.5 * period / nb, period)
    excl = int(round(excl_us / (period / nb)))
    lag = np.abs(wrap(np.arange(nb)[None, :] - k[:, None], nb))
    rest = np.where(lag > excl, C, np.nan)
    med = np.nanmedian(rest, axis=1)
    mad = 1.4826 * np.nanmedian(np.abs(rest - med[:, None]), axis=1)
    z = (y1 - med) / np.where(mad > 0, mad, np.inf)
    return shift, z


def gauss_kernel(nbins, period, sigma_us):
    x = wrap(np.arange(nbins) * period / nbins, period)
    g = np.exp(-0.5 * (x / sigma_us) ** 2)
    return g - g.mean()


def build_template(H, period, iters=4):
    nb = H.shape[1]
    tpl = gauss_kernel(nb, period, 1.0)
    for _ in range(iters):
        shift, z = peak(circ_corr(H, tpl), period)
        use = z >= np.quantile(z, 0.3)
        k = np.round(shift[use] / (period / nb)).astype(int)
        idx = (np.arange(nb)[None, :] + k[:, None]) % nb
        avg = np.take_along_axis(H[use], idx, axis=1).mean(axis=0)
        avg = avg - np.median(avg)
        # put the smoothed maximum of the average shape at lag 0
        sm = circ_corr(avg[None, :], gauss_kernel(nb, period, 0.5))[0]
        tpl = np.roll(avg, -int(np.argmax(sm)))
        tpl = tpl - tpl.mean()
    return tpl


def unwrap(tc, s, period):
    """Unwrap good-window phases, predicting with the median local rate."""
    d = wrap(np.diff(s), period)
    dt = np.diff(tc)
    near = dt < 1.5 * np.min(dt) if len(dt) else dt > 0
    v = float(np.median(d[near] / dt[near])) if near.any() else 0.0
    out = np.empty_like(s)
    out[0] = s[0]
    for i in range(1, len(s)):
        pred = out[i - 1] + v * (tc[i] - tc[i - 1])
        out[i] = pred + wrap(s[i] - pred, period)
    return out, v


def pair_slopes(t, y):
    i, j = np.triu_indices(len(t), 1)
    return (y[j] - y[i]) / (t[j] - t[i])


def step_at(tc, phi, i, side, skip=1):
    """Step at the boundary before window i. Uses `side` windows on each side,
    leaving out the `skip` windows touching the boundary; both sides share one
    slope (median of within-side pairwise slopes)."""
    L = np.arange(max(0, i - skip - side), max(0, i - skip))
    R = np.arange(min(len(tc), i + skip), min(len(tc), i + skip + side))
    if len(L) < 3 or len(R) < 3:
        return None
    slope = np.median(np.concatenate([pair_slopes(tc[L], phi[L]), pair_slopes(tc[R], phi[R])]))
    rl = phi[L] - slope * tc[L]
    rr = phi[R] - slope * tc[R]
    a, b = np.median(rl), np.median(rr)
    res = np.concatenate([rl - a, rr - b])
    noise = 1.4826 * np.median(np.abs(res))
    return float(wrap(b - a, P_NOM)), float(max(noise, 0.05)), float(slope)


def detect_steps_twosided(tc, phi, cfg):
    side = cfg["side"]
    n = len(tc)
    step = np.zeros(n)
    snr = np.zeros(n)
    for i in range(1, n):
        r = step_at(tc, phi, i, side)
        if r is None:
            continue
        step[i] = r[0]
        snr[i] = abs(r[0]) / (r[1] * np.sqrt(2.0 / side))
    cand = [i for i in range(n) if abs(step[i]) >= cfg["step_min"] and snr[i] >= cfg["snr_min"]]
    cand.sort(key=lambda i: (-abs(step[i]) * min(snr[i], 30), i))
    taken = np.zeros(n, bool)
    out = []
    for i in cand:
        if taken[max(0, i - side):i + side + 1].any():
            continue
        lo, hi = max(1, i - 2), min(n, i + 3)
        inc = phi[lo:hi] - phi[lo - 1:hi - 1]
        j = lo + int(np.argmax(np.sign(step[i]) * inc))
        r = step_at(tc, phi, j, side)
        if r is None or abs(r[0]) < cfg["step_min"] or np.sign(r[0]) != np.sign(step[i]):
            j, r = i, step_at(tc, phi, i, side)
        taken[j] = True
        out.append(dict(i=int(j), t=float(0.5 * (tc[j] + tc[j - 1])), size=r[0], noise=r[1],
                        gap_s=float(tc[j] - tc[j - 1])))
    return sorted(out, key=lambda o: o["i"])


def detect_steps(tc, phi, cfg):
    """Segmentation: cut wherever one window-to-window increment departs from
    the local drift by more than cfg['cut'] us, then compare the two segments
    meeting at each cut. Resolution is about two windows; no period of any
    sawtooth is assumed."""
    n = len(tc)
    inc = np.diff(phi)
    dt = np.diff(tc)
    near = dt < 1.5 * cfg["window"]
    v = np.empty(n - 1)
    half = int(round(1.0 / cfg["window"]))
    allv = np.median(inc[near] / dt[near])
    for k in range(n - 1):
        a, b = max(0, k - half), min(n - 1, k + half)
        sel = near[a:b]
        v[k] = np.median(inc[a:b][sel] / dt[a:b][sel]) if sel.sum() > 10 else allv
    err = inc - v * dt
    breaks = [k + 1 for k in range(n - 1) if abs(err[k]) > cfg["cut"]]
    # segments are [start, end) runs of windows between breaks
    edges = [0] + breaks + [n]
    segs = [(a, b) for a, b in zip(edges[:-1], edges[1:]) if b - a >= 2]
    out = []
    for (a0, b0), (a1, b1) in zip(segs[:-1], segs[1:]):
        T = 0.5 * (tc[b0 - 1] + tc[a1])
        vv = v[min(b0 - 1, n - 2)]
        L = np.arange(max(a0, b0 - 6), b0)
        R = np.arange(a1, min(b1, a1 + 6))
        lv = phi[L] - vv * (tc[L] - T)
        rv = phi[R] - vv * (tc[R] - T)
        # shortest way round: the unwrapped track can pick up a whole period
        # while passing through windows with no clear cluster
        size = float(wrap(np.median(rv) - np.median(lv), cfg["period"]))
        if abs(size) < cfg["step_min"]:
            continue
        noise = 1.4826 * np.median(np.abs(np.concatenate([lv - np.median(lv), rv - np.median(rv)])))
        out.append(dict(i=int(a1), i_last=int(b0 - 1), t=float(T), size=size, noise=float(max(noise, 0.05)),
                        gap_s=float(tc[a1] - tc[b0 - 1])))
    return out


def analyze_events(t0, start, duration, cfg=None, template=None):
    """t0: counter values of the slow loads already selected by duration."""
    cfg = dict(CFG, **(cfg or {}))
    period, w, nb = cfg["period"], cfg["window"], cfg["nbins"]
    t, ph = times_and_phases(t0, start, period)
    nwin = int(duration // w)
    H = histograms(t, ph, w, nb, period, nwin)
    tpl = build_template(H, period) if template is None else template
    shift, z = peak(circ_corr(H, tpl), period)
    tc = (np.arange(nwin) + 0.5) * w
    good = z >= cfg["zmin"]
    if good.sum() < 4 * cfg["side"]:
        return dict(cfg=cfg, nwin=nwin, ngood=int(good.sum()), jumps=[], tc=tc[good],
                    phi=shift[good], z=z, rate=np.nan, template=tpl, H=H)
    phi, v = unwrap(tc[good], shift[good], period)
    jumps = detect_steps(tc[good], phi, cfg)
    return dict(cfg=cfg, nwin=nwin, ngood=int(good.sum()), jumps=jumps, tc=tc[good], phi=phi,
                z=z, rate=v, template=tpl, H=H)


def slow(rec, lo, hi):
    ev = rec["ev"]
    m = (ev["kind"] == 0) & (ev["d"] >= lo) & (ev["d"] <= hi)
    return ev["t0"][m]


def analyze(path, cfg=None):
    rec = load(path)
    cfg = dict(CFG, **(cfg or {}))
    cfg["lo"] = max(cfg["lo"], rec["thr"]) if cfg["lo"] >= 7 else cfg["lo"]
    dur = (rec["finish"] - rec["start"]) / 24e6
    res = analyze_events(slow(rec, cfg["lo"], cfg["hi"]), rec["start"], dur, cfg)
    res["rec"] = rec
    res["duration"] = dur
    return res


def pulse_check(res, j, span=(0.02, 0.10), half=0.9):
    """Is the old place empty after the jump, and the new place empty before?
    Counts slow loads within `half` us of each place, background removed."""
    cfg = res["cfg"]
    rec = res["rec"]
    t, ph = times_and_phases(slow(rec, cfg["lo"], cfg["hi"]), rec["start"], cfg["period"])
    tc, phi, i = res["tc"], res["phi"], j["i"]
    last = j.get("i_last", i - 2)
    L = np.arange(max(0, last + 1 - cfg["side"]), last + 1)
    R = np.arange(i, min(len(tc), i + cfg["side"]))
    sl = np.median(np.concatenate([pair_slopes(tc[L], phi[L]), pair_slopes(tc[R], phi[R])]))
    old = np.median(phi[L] - sl * tc[L])
    out = {}
    for name, a, b in (("before", j["t"] - span[1], j["t"] - span[0]),
                       ("after", j["t"] + span[0], j["t"] + span[1])):
        m = (t >= a) & (t < b)
        line = old + sl * t[m]
        frac = 2 * half / cfg["period"]
        for place, off in (("old", 0.0), ("new", j["size"])):
            inside = int((np.abs(wrap(ph[m] - line - off, cfg["period"])) < half).sum())
            out[place + "_" + name] = max(0.0, inside - frac * (int(m.sum()) - inside) / (1 - frac))
    stay = out["old_after"] / max(out["old_before"], 1.0)
    early = out["new_before"] / max(out["new_after"], 1.0)
    out.update(stay=float(stay), early=float(early), two_pulse=bool((stay > 0.05 and out["old_after"] >= 5) or
                                                         (early > 0.05 and out["new_before"] >= 5)))
    return out


def big(res):
    return [j for j in res["jumps"] if abs(j["size"]) >= res["cfg"]["jump"]]


def segments_rate(res, min_s=1.0):
    """Between jumps of at least cfg['jump']: average rate (us/s = ppm), small
    resets included, from the two ends of the span."""
    tc, phi = res["tc"], res["phi"]
    cuts = [0] + [j["i"] for j in big(res)] + [len(tc)]
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        a2, b2 = a + 2, b - 2
        if b2 - a2 < 20 or tc[b2 - 1] - tc[a2] < min_s:
            continue
        x, y = tc[a2:b2], phi[a2:b2]
        sl = np.polyfit(x, y, 1)[0]
        out.append(dict(t0=float(x[0]), t1=float(x[-1]), rate_ppm=float(sl)))
    return out


def summary(res):
    seg = segments_rate(res)
    st = np.array([j["size"] for j in res["jumps"]])
    jc = res["cfg"]["jump"]
    return dict(duration_s=round(res.get("duration", 0), 1), windows=res["nwin"],
                good=res["ngood"], median_z=round(float(np.median(res["z"])), 1),
                local_rate_us_per_s=round(float(res["rate"]), 3),
                steps=len(st),
                small_later=int(((st >= res["cfg"]["step_min"]) & (st < jc)).sum()),
                small_earlier=int(((st <= -res["cfg"]["step_min"]) & (st > -jc)).sum()),
                later=int((st >= jc).sum()), earlier=int((st <= -jc).sum()),
                jumps=[dict(t=round(j["t"], 2), size=round(j["size"], 2), noise=round(j["noise"], 2),
                            gap_s=round(j["gap_s"], 2)) for j in big(res)],
                avg_rate_ppm=[round(s["rate_ppm"], 2) for s in seg])


if __name__ == "__main__":
    over = {}
    for a in sys.argv[2:]:
        k, v = a.split("=")
        over[k] = type(CFG[k])(float(v))
    print(json.dumps(summary(analyze(sys.argv[1], over)), indent=1))
