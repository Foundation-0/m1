"""All pre-registered checks. usage: python3 -I score_run.py (see run.py).

Every function returns plain numbers; nothing here treats later and earlier
differently except where it counts them separately.
"""
import numpy as np

import analyze as A
import check2 as B

JUMP = 3.0
P = A.P_NOM


def big(jumps, thr=JUMP):
    return [j for j in jumps if abs(j["size"]) >= thr]


def nearest(found, t, tol):
    c = [(abs(f["t"] - t), k) for k, f in enumerate(found) if abs(f["t"] - t) <= tol]
    return found[min(c)[1]] if c else None


def line_residuals(res, t0_counter):
    """Offset (us) of each event from the tracked cluster position."""
    cfg = res["cfg"]
    start = res["rec"]["start"]
    t, ph = A.times_and_phases(t0_counter, start, cfg["period"])
    tc, phi = res["tc"], res["phi"]
    w = cfg["window"]
    i = np.searchsorted(tc, t)
    i0 = np.clip(i - 1, 0, len(tc) - 1)
    i1 = np.clip(i, 0, len(tc) - 1)
    k = np.where(np.abs(t - tc[i0]) <= np.abs(t - tc[i1]), i0, i1)
    ok = np.abs(t - tc[k]) <= 0.5 * w + 1e-9
    v = res["rate"]
    return A.wrap(ph - phi[k] - v * (t - tc[k]), cfg["period"]), k, ok, t


def profile(res):
    """Where slow loads sit relative to the tracked line, away from steps."""
    r = res["rec"]
    cfg = res["cfg"]
    ev = A.slow(r, cfg["lo"], cfg["hi"])
    off, k, ok, _t = line_residuals(res, ev)
    bad = np.zeros(len(res["tc"]), bool)
    for j in res["jumps"]:
        bad[max(0, j.get("i_last", j["i"] - 1) - 0):j["i"] + 1] = True
    use = ok & ~bad[k]
    h, edges = np.histogram(off[use], bins=500, range=(-P / 2, P / 2))
    centres = 0.5 * (edges[1:] + edges[:-1])
    main = h[np.abs(centres) < 1.5].sum()
    away = np.where(np.abs(centres) >= 2.5, h, 0)
    m = int(np.argmax(away))
    width3 = away + np.roll(away, 1) + np.roll(away, -1)
    m3 = int(np.argmax(width3))
    return dict(slow_used=int(use.sum()), share_within_1us5=round(float(main / max(use.sum(), 1)), 4),
                biggest_other_peak_us=round(float(centres[m3]), 2),
                biggest_other_peak_vs_main=round(float(width3[m3] / max(main, 1)), 5),
                median_bin_vs_main=round(float(np.median(away[np.abs(centres) >= 2.5]) / max(main, 1)), 6))


def transition(res, j):
    """Times of the last slow load on the old line and the first on the new."""
    r, cfg = res["rec"], res["cfg"]
    ev = A.slow(r, cfg["lo"], cfg["hi"])
    t, ph = A.times_and_phases(ev, r["start"], cfg["period"])
    tc, phi, v = res["tc"], res["phi"], res["rate"]
    a = j.get("i_last", j["i"] - 1)
    b = j["i"]
    lo, hi = tc[a] - 0.04, tc[b] + 0.04
    m = (t >= lo) & (t <= hi)
    tm, pm = t[m], ph[m]
    old = np.abs(A.wrap(pm - phi[a] - v * (tm - tc[a]), cfg["period"])) < 0.8
    new = np.abs(A.wrap(pm - phi[b] - v * (tm - tc[b]), cfg["period"])) < 0.8
    if not old.any() or not new.any():
        return None
    # best split point: old before, new after
    score = np.cumsum(old.astype(int) - new.astype(int))
    s = int(np.argmax(score))
    before = tm[:s + 1][old[:s + 1]]
    after = tm[s + 1:][new[s + 1:]]
    if not len(before) or not len(after):
        return None
    return float(before[-1]), float(after[0])


def stall_and_core(res, jumps, seed=1):
    """Could a counter step or recorder stall explain a jump? A step of +J in
    the counter must show as one gap >= J between two loads at the change."""
    r = res["rec"]
    ev = r["ev"]
    # a "stall" is a hole between loads, or one very long load (a counter step
    # could fall in either); both are used for the jump and for the chance rate
    g = ev[(ev["kind"] == 2) | ((ev["kind"] == 0) & (ev["d"] >= 36))]
    order0 = np.argsort(g["t0"], kind="stable")
    g = g[order0]
    gt = (g["t0"].astype(np.int64) - r["start"]) / 24e6
    gd = g["d"] / 24.0
    s = ev[ev["kind"] != 2]
    st = (s["t0"].astype(np.int64) - r["start"]) / 24e6
    order = np.argsort(st, kind="stable")
    st, sc = st[order], s["cpu"][order]
    rng = np.random.default_rng(seed)
    out = []
    for j in jumps:
        tr = transition(res, j)
        if tr is None:
            out.append(dict(t=j["t"], size=j["size"], located=False))
            continue
        a, b = tr[0] - 0.001, tr[1] + 0.001
        inside = gd[(gt >= a) & (gt <= b)]
        need = abs(j["size"]) - 0.5
        starts = rng.uniform(0, res["duration"] - 1, 400)
        base = np.mean([bool((gd[np.searchsorted(gt, x):np.searchsorted(gt, x + (b - a))] >= need).any())
                        for x in starts])
        i0, i1 = np.searchsorted(st, [tr[0] - 0.005, tr[0]])
        k0, k1 = np.searchsorted(st, [tr[1], tr[1] + 0.005])
        c0 = np.bincount(sc[i0:i1 + 1]).argmax() if i1 >= i0 and i0 < len(sc) else -1
        c1 = np.bincount(sc[k0:k1 + 1]).argmax() if k1 >= k0 and k0 < len(sc) else -1
        out.append(dict(t=round(j["t"], 3), size=round(j["size"], 2), located=True,
                        change_ms=round((tr[1] - tr[0]) * 1e3, 2),
                        largest_stall_us=round(float(inside.max()), 2) if len(inside) else 0.0,
                        stall_big_enough=bool((inside >= need).any()), chance=round(float(base), 3),
                        core_changed=bool(c0 != c1)))
    return out


def jump_list(res, b_jumps):
    """A's jumps with B's confirmation and the two-pulse flag."""
    out = []
    for j in big(res["jumps"]):
        f = nearest(b_jumps, j["t"], 0.15)
        confirmed = f is not None and np.sign(f["size"]) == np.sign(j["size"]) and abs(f["size"]) >= 2.0
        pc = A.pulse_check(res, j)
        out.append(dict(t=round(j["t"], 3), size=round(j["size"], 2),
                        b_size=None if f is None else round(f["size"], 2), confirmed=bool(confirmed),
                        two_pulse=pc["two_pulse"], stay=round(pc["stay"], 3), early=round(pc["early"], 3),
                        across_gap=bool(j["gap_s"] > 0.1)))
    return out


def excursions(jumps):
    """Earlier jump followed within 5 s by a later one that restores the line."""
    out = []
    for k, j in enumerate(jumps):
        if j["size"] > -JUMP:
            continue
        net = j["size"]
        for m in jumps[k + 1:]:
            if m["t"] - j["t"] > 5:
                break
            net += m["size"]
            if m["size"] > 0 and abs(net) <= 5.0:
                out.append(dict(t_out=j["t"], t_back=m["t"], net=round(net, 2)))
                break
    return out


def compare(base, other, tol_t=0.05, tol_s=1.0, thr=3.5):
    """Share of base jumps (|size| >= thr) found in other with the same sign."""
    b = big(base, thr)
    hit = size_ok = 0
    for j in b:
        f = nearest(other, j["t"], tol_t)
        if f is not None and np.sign(f["size"]) == np.sign(j["size"]):
            hit += 1
            size_ok += abs(f["size"] - j["size"]) <= tol_s
    return dict(n=len(b), same_sign=hit, size_within=int(size_ok))


def run_a(rec_path, **over):
    return A.analyze(rec_path, over or None)


def variants(path, base):
    """Same data, other choices. Each entry: match against the default run."""
    out = {}
    trials = [("period -20ppm", dict(period=P * (1 - 20e-6))), ("period +20ppm", dict(period=P * (1 + 20e-6))),
              ("period -100ppm", dict(period=P * (1 - 100e-6))), ("period +100ppm", dict(period=P * (1 + 100e-6))),
              ("window 30ms", dict(window=0.030)), ("window 50ms", dict(window=0.050)),
              ("cut 0.8", dict(cut=0.8)), ("band 8-47", dict(lo=8)), ("band 9-47", dict(lo=9))]
    for name, over in trials:
        try:
            r = run_a(path, **over)
        except ValueError as e:
            out[name] = dict(error=str(e))
            continue
        c = compare(base["jumps"], r["jumps"], tol_t=0.08)
        c["later"] = sum(j["size"] >= JUMP for j in r["jumps"])
        c["earlier"] = sum(j["size"] <= -JUMP for j in r["jumps"])
        c["good_share"] = round(r["ngood"] / r["nwin"], 3)
        out[name] = c
    # a different step rule on the same track
    two = A.detect_steps_twosided(base["tc"], base["phi"], base["cfg"])
    c = compare(base["jumps"], two, tol_t=0.08, tol_s=2.5)
    c["later"] = sum(j["size"] >= JUMP for j in two)
    c["earlier"] = sum(j["size"] <= -JUMP for j in two)
    out["two-sided step rule"] = c
    return out


def inject(path, seed, n_each=3, sizes=(3.5, -3.5, 5, -5, 10, -10, 20, -20)):
    """Add known shifts of both signs to real data and look for them."""
    rec = A.load(path)
    base = A.analyze(path)
    cfg = base["cfg"]
    rng = np.random.default_rng(seed)
    step_t = np.array([j["t"] for j in base["jumps"]])
    want = list(sizes) * n_each
    rng.shuffle(want)
    chosen = []
    dur = base["duration"]
    tries = 0
    while len(chosen) < len(want) and tries < 200000:
        tries += 1
        x = float(rng.uniform(1.0, dur - 1.0))
        if len(step_t) and np.min(np.abs(step_t - x)) < 0.06:
            continue
        if any(abs(x - c) < 1.0 for c in chosen):
            continue
        chosen.append(x)
    chosen.sort()
    want = want[:len(chosen)]
    ev = rec["ev"].copy()
    t = (ev["t0"].astype(np.int64) - rec["start"]) / 24e6
    shift = np.zeros(len(ev), np.int64)
    for x, s in zip(chosen, want):
        shift[t >= x] += int(round(s * 24))
    ev["t0"] = (ev["t0"].astype(np.int64) + shift).astype(np.uint64)
    res, bj = run_events(rec, ev, cfg)
    out = {}
    for tag, found in (("A", res["jumps"]), ("B", bj)):
        hit = sign = close = 0
        for x, s in zip(chosen, want):
            f = nearest(found, x, 0.06)
            if f is None:
                continue
            hit += 1
            sign += np.sign(f["size"]) == np.sign(s)
            close += abs(f["size"] - s) <= 1.0
        out[tag] = dict(injected=len(chosen), found=hit, sign_right=int(sign), size_within_1us=int(close),
                        later_injected=sum(s > 0 for s in want), earlier_injected=sum(s < 0 for s in want))
    return out


def run_events(rec, ev, cfg):
    """Run both detectors on a modified event array."""
    m = (ev["kind"] == 0) & (ev["d"] >= cfg["lo"]) & (ev["d"] <= cfg["hi"])
    t0 = np.sort(ev["t0"][m])
    dur = (rec["finish"] - rec["start"]) / 24e6
    res = A.analyze_events(t0, rec["start"], dur, cfg)
    bj = B.run(t0, rec["start"], rec["finish"])["jumps"]
    return res, bj


def mirror(path):
    """Negate every phase inside its period: all jumps must change sign."""
    rec = A.load(path)
    base = A.analyze(path)
    cfg = base["cfg"]
    pt = cfg["period"] * 24.0
    ev = rec["ev"].copy()
    x = ev["t0"].astype(np.float64)
    n = np.floor(x / pt)
    ev["t0"] = np.round((2 * n + 1) * pt - x).astype(np.uint64)
    res, bj = run_events(rec, ev, cfg)
    base_b = B.run_file(path)["jumps"]
    out = {}
    for tag, a, b in (("A", base["jumps"], res["jumps"]), ("B", base_b, bj)):
        flipped = [dict(j, size=-j["size"]) for j in b]
        out[tag] = compare(a, flipped, tol_t=0.06, tol_s=1.0)
        out[tag]["mirrored_later"] = sum(j["size"] >= JUMP for j in b)
        out[tag]["mirrored_earlier"] = sum(j["size"] <= -JUMP for j in b)
    return out


def l1_control(dram, l1_path, half=0.9):
    """Do the slow reads of a cache-hit loop sit on the DRAM cluster line?"""
    other = A.load(l1_path)
    ev = other["ev"]
    t0 = ev["t0"][ev["kind"] == 0]
    cfg = dram["cfg"]
    off, k, ok, _t = line_residuals(dram, t0)
    n = int(ok.sum())
    inside = int((np.abs(off[ok]) < half).sum())
    d0 = A.slow(dram["rec"], cfg["lo"], cfg["hi"])
    off0, k0, ok0, _t0 = line_residuals(dram, d0)
    return dict(l1_thr=other["thr"], l1_slow=n, l1_share_near=round(inside / max(n, 1), 4),
                uniform_share=round(2 * half / cfg["period"], 4),
                dram_slow=int(ok0.sum()), dram_share_near=round(float((np.abs(off0[ok0]) < half).mean()), 4))


def two_recorders(r1, r2, tol_t=0.05, tol_s=1.0, thr=3.5):
    """Match jumps of two recorders running at once, on the shared counter."""
    s1, s2 = r1["rec"]["start"] / 24e6, r2["rec"]["start"] / 24e6
    lo = max(s1, s2) + 0.3
    hi = min(s1 + r1["duration"], s2 + r2["duration"]) - 0.3
    def shift(r, s):
        return [dict(t=j["t"] + s - lo, size=j["size"]) for j in r["jumps"] if lo <= j["t"] + s <= hi]
    a, b = shift(r1, s1), shift(r2, s2)
    # absolute phase difference of the two tracks at common times
    t1, t2 = r1["tc"] + s1, r2["tc"] + s2
    grid = t1[(t1 >= lo) & (t1 <= hi)]
    k = np.clip(np.searchsorted(t2, grid), 1, len(t2) - 1)
    k = np.where(np.abs(t2[k - 1] - grid) < np.abs(t2[k] - grid), k - 1, k)
    close = np.abs(t2[k] - grid) < 0.011
    i1 = np.searchsorted(t1, grid)
    d = A.wrap(r2["phi"][k] + r2["rate"] * (grid - t2[k]) - r1["phi"][i1], r1["cfg"]["period"])
    return dict(overlap_s=round(float(hi - lo), 1), first_in_second=compare(a, b, tol_t, tol_s, thr),
                second_in_first=compare(b, a, tol_t, tol_s, thr),
                phase_diff_us_median=round(float(np.median(d[close])), 3),
                phase_diff_us_mad=round(float(np.median(np.abs(d[close] - np.median(d[close])))), 3))
