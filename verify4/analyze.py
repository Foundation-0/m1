"""Analysis for the load recorder. One file, numpy only.

usage (run from this folder):
  analyze.py main   data/s1            tests 1, 2, 4
  analyze.py cores  data/s2            performance against efficiency core
  analyze.py pauses data/s3 results/main_s1.json [name]   test 3

Finder settings below were set on the pilot recording only and then frozen.
"""
import json
import sys

import numpy as np

US = 24.0                        # counter ticks per microsecond
HELD_MIN, HELD_MAX = 30, 480     # ticks: 1.25 us to 20 us
GAP, LO, HI = 120.0, 118.0, 132.0  # us, spacing from one tooth start to the next
SPLIT = 4.8                      # us, mean length of teeth 1-3: below is A
CLAIM = {"A": 200497.5, "B": 200510.0}  # us
CLAIM_LEN = {"A": [4.2, 4.2, 4.2, 2.3], "B": [5.0, 5.0, 5.0, 3.0]}
SHAMS = [5000.0 + 9500.0 * i + 137.0 * i * i % 3000 for i in range(20)]  # us


def load(prefix, k):
    with open(prefix + ".json") as f:
        meta = json.load(f)
    r = np.fromfile("%s.t%d.ev" % (prefix, k), dtype=np.uint64)
    end = (r >> np.uint64(24)).astype(np.int64)
    dur = (r & np.uint64(0xFFFFFF)).astype(np.int64)
    return meta, meta["threads"][k], end, dur


def held_loads(end, dur):
    sel = (dur >= HELD_MIN) & (dur <= HELD_MAX)
    return (end - dur)[sel] / US, dur[sel] / US


def find_combs(end, dur):
    S, D = held_loads(end, dur)
    used = np.zeros(len(S), bool)
    out = {"A": [], "B": []}
    for i in range(len(S)):
        if used[i]:
            continue
        idx = [i]
        for _ in range(3):
            a = np.searchsorted(S, S[idx[-1]] + LO)
            b = np.searchsorted(S, S[idx[-1]] + HI, "right")
            if b <= a:
                break
            idx.append(int(a + np.argmin(np.abs(S[a:b] - S[idx[-1]] - GAP))))
        if len(idx) == 4 and not used[idx].any():
            used[idx] = True
            fam = "A" if D[idx[:3]].mean() < SPLIT else "B"
            out[fam].append(idx)
    res = {}
    for fam in out:
        c = np.array(out[fam], dtype=np.int64).reshape(-1, 4)
        res[fam] = {"t": S[c[:, 0]], "start": S[c], "len": D[c]}
    return res, S, D


def base_period(t):
    d = np.diff(t)
    d = d[(d > 150e3) & (d < 250e3)]
    return float(np.median(d)) if len(d) else float("nan")


def round_index(t, P0):
    return np.concatenate([[0.0], np.cumsum(np.rint(np.diff(t) / P0))])


def lsq(t, k, trim=None):
    keep = np.ones(len(t), bool)
    A = np.vstack([np.ones_like(k), k]).T
    for _ in range(6):
        co = np.linalg.lstsq(A[keep], t[keep], rcond=None)[0]
        res = t - A @ co
        if trim is None:
            break
        new = np.abs(res - np.median(res[keep])) < trim
        if new.sum() < 3:
            break
        keep = new
    cov = np.linalg.inv(A[keep].T @ A[keep]) * res[keep].var(ddof=2)
    return {"a": float(co[0]), "P_us": float(co[1]), "se_us": float(np.sqrt(cov[1, 1])),
            "resid_sd_us": float(res[keep].std()), "used": int(keep.sum()), "of": int(len(t))}


def adjacent(t, P0, seed=5):
    d = np.diff(t)
    d = d[np.rint(d / P0) == 1]
    med = np.median(d)
    core = d[np.abs(d - med) <= 2.0]
    rng = np.random.default_rng(seed)
    boot = [rng.choice(core, len(core)).mean() for _ in range(2000)]
    late = d[d - med > 2.0]
    early = d[med - d > 2.0]
    return {"P_us": float(core.mean()), "median_us": float(med),
            "ci95_us": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
            "pairs": int(len(d)), "within_2us": int(len(core)),
            "late_over_2us": int(len(late)), "early_over_2us": int(len(early)),
            "late_median_excess_us": float(np.median(late - med)) if len(late) else 0.0}


def has_start(S, x, tol):
    a = np.searchsorted(S, x - tol)
    return bool(a < len(S) and S[a] <= x + tol)


def hit_fraction(S, preds, off=0.0, tol=3.0):
    if not preds:
        return float("nan")
    return float(np.mean([has_start(S, p + off, tol) for p in preds]))


def test1(comb, S, total_us):
    out = {}
    half = total_us / 2
    for fam in "AB":
        c = comb[fam]
        t = c["t"]
        if len(t) < 10:
            out[fam] = {"combs": int(len(t))}
            continue
        P0 = base_period(t)
        k = round_index(t, P0)
        sp = np.diff(c["start"], axis=1)
        r = {"combs": int(len(t)), "rounds_spanned": int(k[-1]) + 1,
             "lsq_all": lsq(t, k), "lsq_trim10us": lsq(t, k, trim=10.0),
             "adjacent": adjacent(t, P0),
             "claimed_us": CLAIM[fam],
             "len_median_us": [float(v) for v in np.median(c["len"], axis=0)],
             "len_q25_us": [float(v) for v in np.percentile(c["len"], 25, axis=0)],
             "len_q75_us": [float(v) for v in np.percentile(c["len"], 75, axis=0)],
             "spacing_median_us": [float(v) for v in np.median(sp, axis=0)]}
        first = t < half
        sp1 = np.median(sp[first], axis=0)
        off = np.concatenate([[0.0], np.cumsum(sp1)])
        fit = lsq(t[first], k[first])
        P1 = adjacent(t[first], P0)["P_us"]
        # as written first: one straight grid from the first half
        rounds = np.arange(int(np.ceil((half - fit["a"]) / fit["P_us"])),
                           int((total_us - 1000 - fit["a"]) / fit["P_us"]) + 1)
        preds = [fit["a"] + n * fit["P_us"] + o for n in rounds for o in off]
        r["heldout_grid_hit"] = hit_fraction(S, preds)
        r["heldout_grid_sham_max"] = max(hit_fraction(S, preds, s) for s in SHAMS)
        # added before the main run: predict each round from the round before it
        step = [x + P1 + o for x in t[t >= half] if x + P1 < total_us - 1000 for o in off]
        r["heldout_step_hit"] = hit_fraction(S, step)
        r["heldout_step_sham_max"] = max(hit_fraction(S, step, s) for s in SHAMS)
        r["heldout_step_predictions"] = len(step)
        out[fam] = r
    members = 4 * (len(comb["A"]["t"]) + len(comb["B"]["t"]))
    out["share_of_held_loads_in_A_or_B"] = float(members / len(S))
    out["held_loads"] = int(len(S))
    return out


def cpu_at(thread, t_us):
    cp = thread["cpu"]
    ts = np.array([a for a, _ in cp]) / US
    ids = np.array([b for _, b in cp])
    return ids[np.maximum(np.searchsorted(ts, t_us, "right") - 1, 0)]


def test2(comb, td, tc, cend, cdur, thr):
    teeth_s = np.concatenate([comb[f]["start"].ravel() for f in "AB"])
    teeth_d = np.concatenate([comb[f]["len"].ravel() for f in "AB"])
    cs = (cend - cdur) / US
    ce = cend / US
    out = {"teeth": int(len(teeth_s))}
    for name, mind in (("thr_passes", thr), ("held_1p25us", HELD_MIN)):
        sel = cdur >= mind
        s, e = cs[sel], ce[sel]
        for lab, off in (("real", 0.0), ("sham_plus37.7ms", 37700.0), ("sham_minus53.3ms", -53300.0)):
            lo = teeth_s + off - 1.0
            hi = teeth_s + off + teeth_d + 1.0
            ok = (lo > 0) & (hi < ce.max())
            # passes do not overlap, so ends are sorted: first pass ending after lo
            j = np.searchsorted(e, lo[ok])
            j2 = np.minimum(j, len(e) - 1)
            hit = (j < len(e)) & (s[j2] <= hi[ok])
            out["%s_%s" % (name, lab)] = float(hit.mean())
    out["different_cpu"] = float(np.mean(cpu_at(td, teeth_s) != cpu_at(tc, teeth_s)))
    out["cache_passes_per_s"] = float(tc["iters"] / ((tc["seg"][0][1] - tc["seg"][0][0]) / (US * 1e6)))
    out["cache_slow_passes"] = int(len(cdur))
    return out


def phasor(x, P):
    return np.exp(2j * np.pi * x / P)


def test4(comb, end, dur):
    short = (dur >= 7) & (dur <= 48)
    x = end[short] / US
    dx = dur[short] / US
    tA, tB = comb["A"]["t"], comb["B"]["t"]
    stretches = []
    for a, b in zip(tA[:-1], tA[1:]):
        if b - a < 250e3:
            i, j = np.searchsorted(x, [a + 400.0, b - 10.0])
            if j - i > 50:
                stretches.append((i, j))

    def power(Ps, sub=None):
        tot = np.zeros(len(Ps))
        for i, j in stretches:
            y = x[i:j] - x[i]
            for c0 in range(0, len(Ps), 100):
                z = np.exp(2j * np.pi * np.outer(1.0 / Ps[c0:c0 + 100], y)).sum(axis=1)
                tot[c0:c0 + 100] += np.abs(z) ** 2 / (j - i)
        return tot / len(stretches)

    coarse = np.arange(124.0, 126.0 + 1e-9, 0.004)
    pc = power(coarse)
    p0 = coarse[np.argmax(pc)]
    fine = np.arange(p0 - 0.01, p0 + 0.01 + 1e-9, 0.0002)
    pf = power(fine)
    P = float(fine[np.argmax(pf)])
    far = pc[np.abs(coarse - P) > 0.3]
    out = {"stretches": len(stretches), "short_passes": int(len(x)),
           "peak_period_us": P, "peak_power": float(pf.max()),
           "null_p999_power": float(np.percentile(far, 99.9)),
           "median_power": float(np.median(pc))}
    z = phasor(x, P)
    R = [np.abs(z[i:j].mean()) for i, j in stretches]
    out["resultant_length_median"] = float(np.median(R))
    bands = {}
    for lo_, hi_ in ((0.29, 0.5), (0.5, 1.0), (1.0, 2.01)):
        m = (dx >= lo_ - 0.01) & (dx < hi_)
        r = [np.abs(z[i:j][m[i:j]].mean()) for i, j in stretches if m[i:j].sum() > 10]
        bands["%.2f-%.2f" % (lo_, hi_)] = {"count": int(m.sum()),
                                          "resultant_median": float(np.median(r)) if r else None}
    out["bands"] = bands

    def span(a, b):
        i, j = np.searchsorted(x, [a, b])
        return z[i:j]

    W = 40000.0

    def to_us(c):
        return float(np.angle(c) * P / (2 * np.pi))

    def event_jumps(times):
        js = []
        for t in times:
            before, after = span(t - W, t - 10.0), span(t + 400.0, t + W)
            if len(before) >= 20 and len(after) >= 20:
                js.append(to_us(after.sum() * np.conj(before.sum())))
        return np.array(js)

    def summary(js, seed=7):
        if len(js) == 0:
            return {"n": 0}
        rng = np.random.default_rng(seed)
        boot = [np.median(rng.choice(js, len(js))) for _ in range(2000)]
        return {"n": int(len(js)), "median_us": float(np.median(js)),
                "ci95_us": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                "frac_positive": float(np.mean(js > 0)),
                "q25_us": float(np.percentile(js, 25)), "q75_us": float(np.percentile(js, 75))}

    out["jump_at_A"] = summary(event_jumps(tA))
    sham = [a + o for a in tA for o in (67000.0, 133000.0)
            if len(tB) and np.min(np.abs(tB - (a + o))) > W and np.min(np.abs(tA - (a + o))) > W]
    out["jump_at_sham"] = summary(event_jumps(sham))

    # per B event, only where no A comb is inside either window
    # rounds where the A comb was not detected still have an A there: fill them in
    P0 = base_period(tA)
    full = [tA[0] - P0]
    for a, b in zip(tA[:-1], tA[1:]):
        n = max(int(np.rint((b - a) / P0)), 1)
        full += [a + (b - a) * m / n for m in range(n)]
    full = np.array(full + [tA[-1], tA[-1] + P0])
    jb = []
    for t in tB:
        near = full - t
        lw = min(W, float(np.min(-near[near < 0])) - 400.0) if (near < 0).any() else W
        rw = min(W, float(np.min(near[near > 0])) - 10.0) if (near > 0).any() else W
        if lw >= 5000 and rw >= 5000:
            before, after = span(t - lw, t - 10.0), span(t + 400.0, t + rw)
            if len(before) >= 20 and len(after) >= 20:
                jb.append(to_us(after.sum() * np.conj(before.sum())))
    out["jump_at_B_separate_windows"] = summary(np.array(jb))

    # pooled: phase against the 40 ms before A, between A and B, and after B
    def pooled(pairs):
        rows = []
        for a, b in pairs:
            before = span(a - W, a - 10.0)
            if len(before) < 20:
                continue
            ref = np.conj(before.sum() / np.abs(before.sum()))
            nxt = tA[tA > a + 1000]
            stop = min(b + 400.0 + W, (nxt[0] - 10.0) if len(nxt) else b + 400.0 + W)
            rows.append((span(a + 400.0, b - 20.0).sum() * ref, span(b + 400.0, stop).sum() * ref))
        rows = np.array(rows).reshape(-1, 2)
        if len(rows) < 5:
            return {"rounds": int(len(rows))}

        def est(r):
            mid, aft = to_us(r[:, 0].sum()), to_us(r[:, 1].sum())
            return mid, aft, (aft - mid + P / 2) % P - P / 2

        rng = np.random.default_rng(9)
        boot = np.array([est(rows[rng.integers(0, len(rows), len(rows))]) for _ in range(2000)])
        e = est(rows)
        res = {"rounds": int(len(rows))}
        for i, n in enumerate(("phase_between_A_and_B", "phase_after_B", "jump_at_B")):
            res[n + "_us"] = e[i]
            res[n + "_ci95_us"] = [float(np.percentile(boot[:, i], 2.5)), float(np.percentile(boot[:, i], 97.5))]
        return res

    pairs = []
    for a in tA:
        nb = tB[(tB > a + 500) & (tB < a + 100e3)]
        if len(nb):
            pairs.append((a, nb[0]))
    out["B_minus_A_ms_range"] = [float(min(b - a for a, b in pairs) / 1e3),
                                 float(max(b - a for a, b in pairs) / 1e3)] if pairs else None
    out["pooled"] = pooled(pairs)
    out["pooled_sham"] = pooled([(a + 100e3, b + 100e3) for a, b in pairs
                                 if np.min(np.abs(tA - (a + 100e3))) > W])
    return out


def run_main(prefix):
    meta, td, end, dur = load(prefix, 0)
    _, tc, cend, cdur = load(prefix, 1)
    total = (td["seg"][0][1]) / US
    comb, S, _ = find_combs(end, dur)
    out = {"recording_s": total / 1e6, "load_before": meta["load_before"],
           "load_after": meta["load_after"], "overflow": [td["overflow"], tc["overflow"]]}
    out["test1"] = test1(comb, S, total)
    out["test2"] = test2(comb, td, tc, cend, cdur, meta["thr"])
    out["test4"] = test4(comb, end, dur)
    return out


def run_cores(prefix):
    meta, _, _, _ = load(prefix, 0)
    out = {"load_before": meta["load_before"], "load_after": meta["load_after"], "threads": []}
    found = []
    for k, th in enumerate(meta["threads"]):
        _, t, end, dur = load(prefix, k)
        cp = t["cpu"]
        ts = np.array([a for a, _ in cp] + [t["seg"][0][1]], dtype=float)
        ids = np.array([b for _, b in cp])
        w = np.diff(ts)
        hist = np.array(t["hist"])
        info = {"role": t["role"], "core": t["core"], "overflow": t["overflow"],
                "median_pass_ticks": int(np.searchsorted(np.cumsum(hist), hist.sum() / 2)),
                "mean_pass_ns": float((t["seg"][0][1] - t["seg"][0][0]) / US * 1000 / t["iters"]),
                "time_share_on_cpu0_1": float(w[(ids == 0) | (ids == 1)].sum() / w.sum())}
        if t["role"] == "dram":
            comb, S, _ = find_combs(end, dur)
            found.append((t["core"], comb, info["mean_pass_ns"] / 1000, info["median_pass_ticks"] / US))
            for fam in "AB":
                c = comb[fam]
                if len(c["t"]) > 10:
                    P0 = base_period(c["t"])
                    info[fam] = {"combs": int(len(c["t"])), "adjacent": adjacent(c["t"], P0),
                                 "lsq_trim10us": lsq(c["t"], round_index(c["t"], P0), trim=10.0),
                                 "len_median_us": [float(v) for v in np.median(c["len"], axis=0)],
                                 "spacing_median_us": [float(v) for v in np.median(np.diff(c["start"], axis=1), axis=0)]}
                else:
                    info[fam] = {"combs": int(len(c["t"]))}
            info["held_loads"] = int(len(S))
        else:
            info["slow_passes"] = int(len(dur))
            info["held_1p25us"] = int((dur >= HELD_MIN).sum())
        out["threads"].append(info)
    p = [f for f in found if f[0] == "P"][0]
    e = [f for f in found if f[0] == "E"][0]
    rng = np.random.default_rng(3)
    for fam in "AB":
        cp_, ce_ = p[1][fam], e[1][fam]
        diffs, dstart = [], []
        for i, t in enumerate(cp_["t"]):
            if len(ce_["t"]) == 0:
                break
            j = int(np.argmin(np.abs(ce_["t"] - t)))
            if abs(ce_["t"][j] - t) < 20.0:
                diffs.append(ce_["len"][j] - cp_["len"][i])
                dstart.append(ce_["start"][j] - cp_["start"][i])
        if len(diffs) < 10:
            out["matched_" + fam] = {"n": len(diffs)}
            continue
        diffs = np.array(diffs)
        res = {"n": int(len(diffs)), "tooth_start_diff_median_us": [float(v) for v in np.median(dstart, axis=0)]}
        for lab, corr in (("raw", 0.0), ("minus_median_pass", e[3] - p[3])):
            meds, cis = [], []
            for n in range(4):
                v = diffs[:, n] - corr
                boot = [np.median(rng.choice(v, len(v))) for _ in range(2000)]
                meds.append(float(np.median(v)))
                cis.append([float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))])
            res[lab + "_E_minus_P_us"] = meds
            res[lab + "_ci95_us"] = cis
        out["matched_" + fam] = res
    return out


def wrap(v, P):
    return (v + P / 2) % P - P / 2


def run_pauses(prefix, mainfile):
    meta, td, end, dur = load(prefix, 0)
    with open(mainfile) as f:
        ref = json.load(f)["test1"]
    P = {f: ref[f]["adjacent"]["P_us"] for f in "AB"}
    comb, _, _ = find_combs(end, dur)
    steps = meta["steps"]
    seg = [(a / US, b / US) for a, b in td["seg"]]
    rows = []
    for i, (kind, secs) in enumerate(steps):
        if kind == "r":
            continue
        pre, post = seg[i - 1], seg[i + 1]
        row = {"pause_s": secs, "kind": "sleep" if kind == "s" else "busy",
               "measured_gap_s": (post[0] - pre[1]) / 1e6}
        firsts = {}
        for fam in "AB":
            t = comb[fam]["t"]
            a = t[(t >= pre[0]) & (t < pre[1])]
            b = t[(t >= post[0]) & (t < post[1])]
            row["combs_before_" + fam], row["combs_after_" + fam] = int(len(a)), int(len(b))
            if len(a) and len(b):
                k = np.rint((b[0] - a[-1]) / P[fam])
                row["e_" + fam + "_us"] = float(b[0] - a[-1] - k * P[fam])
            if len(b):
                firsts[fam] = float(b[0])
                row["first_" + fam + "_after_resume_ms"] = float((b[0] - post[0]) / 1e3)
        if len(firsts) == 2:
            raw = wrap(firsts["B"] - firsts["A"], P["A"])
            rounds = np.floor((firsts["A"] - post[0]) / P["A"])
            row["B_minus_A_at_resume_us"] = float(raw - (P["B"] - P["A"]) * rounds)
        if "e_A_us" in row and "e_B_us" in row and "B_minus_A_at_resume_us" in row:
            ea, eb, d0 = abs(row["e_A_us"]), abs(row["e_B_us"]), row["B_minus_A_at_resume_us"]
            if ea < 50 and eb < 50:
                row["outcome"] = "continued"
            elif (ea > 200 or eb > 200) and 400 <= d0 <= 600:
                row["outcome"] = "restarted"
            else:
                row["outcome"] = "other"
        else:
            row["outcome"] = "not scored"
        rows.append(row)
    table = {}
    for r in rows:
        key = "%.1f %s" % (r["pause_s"], r["kind"])
        table.setdefault(key, []).append(r["outcome"])
    return {"periods_used_us": P, "load_before": meta["load_before"], "load_after": meta["load_after"],
            "overflow": td["overflow"], "table": table, "pauses": rows}


def main():
    mode, prefix = sys.argv[1], sys.argv[2]
    tag = prefix.split("/")[-1]
    if mode == "main":
        out = run_main(prefix)
    elif mode == "cores":
        out = run_cores(prefix)
    elif mode == "pauses":
        out = run_pauses(prefix, sys.argv[3])
        if len(sys.argv) > 4:
            tag = sys.argv[4]
    else:
        raise SystemExit("unknown mode")
    text = json.dumps(out, indent=1)
    with open("results/%s_%s.json" % (mode, tag), "w") as f:
        f.write(text + "\n")
    if mode == "pauses":
        print(json.dumps(out["table"]))
    else:
        print(text)


if __name__ == "__main__":
    main()
