"""After-the-fact extras: periods in every recording, and claim 2 on an efficiency core.

usage (run from this folder): extras.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as an  # noqa: E402
import posthoc as ph  # noqa: E402


def intervals(prefix, k):
    """round-to-round intervals, only inside one loading stretch"""
    meta, th, end, dur = an.load(prefix, k)
    comb, _, _ = an.find_combs(end, dur)
    t = np.concatenate([comb[f]["t"] for f in "AB"])
    ml = np.concatenate([comb[f]["len"][:, :3].mean(axis=1) for f in "AB"])
    t, ml = t[ml >= 3.0], ml[ml >= 3.0]
    out = {"A": [], "B": []}
    for (a, b), (kind, _) in zip(th["seg"], meta["steps"]):
        if kind != "r":
            continue
        a, b = a / an.US, b / an.US
        m = (t >= a + (50000 if len(meta["steps"]) > 1 else 0)) & (t < b)
        if len(meta["steps"]) > 1:
            fam = ph.families(t[m], ml[m])
        else:
            fam = {f: comb[f]["t"] for f in "AB"}
        if fam is None:
            continue
        for f in "AB":
            d = np.diff(np.sort(fam[f]))
            out[f].extend(d[np.abs(d - an.CLAIM[f]) < 100.0])
    return meta, {f: np.array(v) for f, v in out.items()}


def main():
    rng = np.random.default_rng(23)
    res = {"periods": {}}
    for name, k in (("pilot", 0), ("s1", 0), ("s2", 0), ("s2", 1), ("s3", 0), ("s4", 0), ("s5", 0)):
        meta, iv = intervals("data/" + name, k)
        row = {"load_before": meta["load_before"][0], "load_after": meta["load_after"][0]}
        for f in "AB":
            d = iv[f]
            med = np.median(d)
            core = d[np.abs(d - med) <= 2.0]
            boot = [rng.choice(core, len(core)).mean() for _ in range(2000)]
            row[f] = {"n": int(len(d)), "mean_us": float(core.mean()),
                      "ci95_us": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                      "share_late_over_2us": float(np.mean(d - med > 2.0))}
        row["B_minus_A_us"] = row["B"]["mean_us"] - row["A"]["mean_us"]
        res["periods"][name + ("_E" if k else "")] = row

    # claim 2 again with the cache loop on an efficiency core (S2)
    _, _, end, dur = an.load("data/s2", 0)
    _, tc, cend, cdur = an.load("data/s2", 2)
    comb, _, _ = an.find_combs(end, dur)
    s = np.concatenate([comb[f]["start"].ravel() for f in "AB"])
    d = np.concatenate([comb[f]["len"].ravel() for f in "AB"])
    cs, ce = (cend - cdur) / an.US, cend / an.US
    total = tc["seg"][0][1] - tc["seg"][0][0]
    share_off = float(cdur[cdur > an.HELD_MAX].sum() / total)  # passes over 20 us: the loop was not running
    off_s, off_e = cs[cdur > an.HELD_MAX], ce[cdur > an.HELD_MAX]
    sel = (cdur >= an.HELD_MIN) & (cdur <= an.HELD_MAX)
    cs, ce = cs[sel], ce[sel]
    row = {"teeth": int(len(s)), "share_of_time_cache_loop_not_running": share_off}
    for lab, off in (("real", 0.0), ("sham_plus37.7ms", 37700.0), ("sham_minus53.3ms", -53300.0)):
        lo, hi = s + off - 1.0, s + off + d + 1.0
        j = np.searchsorted(ce, lo)
        hit = (j < len(ce)) & (cs[np.minimum(j, len(ce) - 1)] <= hi)
        q = np.searchsorted(off_e, lo)
        away = (q < len(off_e)) & (off_s[np.minimum(q, len(off_e) - 1)] <= hi)
        row[lab] = float(hit[~away].mean())
        row[lab + "_windows_with_loop_running"] = int((~away).sum())
    res["claim2_cache_loop_on_efficiency_core"] = row
    # the frozen test 4 again on two later recordings without long gaps in loading
    res["test4_on_later_recordings"] = {}
    for name in ("s2", "s4"):
        _, _, end, dur = an.load("data/" + name, 0)
        comb, _, _ = an.find_combs(end, dur)
        for f in comb:
            keep = comb[f]["len"][:, :3].mean(axis=1) >= 3.0
            comb[f] = {key: v[keep] for key, v in comb[f].items()}
        t4 = an.test4(comb, end, dur)
        res["test4_on_later_recordings"][name] = {key: t4[key] for key in (
            "stretches", "peak_period_us", "peak_power", "null_p999_power", "jump_at_A", "jump_at_sham")}
    with open("results/extras.json", "w") as fh:
        fh.write(json.dumps(res, indent=1) + "\n")
    for n, r in res["periods"].items():
        print("%-6s load %5.1f  A %.3f [%.3f, %.3f] n %d late %.2f  B %.3f [%.3f, %.3f] n %d late %.2f  B-A %.2f" % (
            n, r["load_before"], r["A"]["mean_us"], *r["A"]["ci95_us"], r["A"]["n"], r["A"]["share_late_over_2us"],
            r["B"]["mean_us"], *r["B"]["ci95_us"], r["B"]["n"], r["B"]["share_late_over_2us"], r["B_minus_A_us"]))
    print(res["claim2_cache_loop_on_efficiency_core"])


if __name__ == "__main__":
    main()
