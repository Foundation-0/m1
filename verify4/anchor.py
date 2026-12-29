"""After-the-fact hypothesis from S1, tested on later recordings (fresh data).

H4b: each comb (A or B) restarts the short-stall train. After a comb, the short-stall phase is
(first tooth start + C) mod P, with P and C fixed from S1.

usage (run from this folder): anchor.py [--clean] data/s2 [data/s3 ...]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as an  # noqa: E402

P = 125.0826     # us, from S1
C = -7.8         # us, from S1
CLAIM_JUMP = {"A": 1.7, "B": 0.0}


def wrap(v):
    return (v + P / 2) % P - P / 2


def resultant(r):
    m = np.exp(2j * np.pi * r / P).mean()
    return float(abs(m)), float(np.angle(m) * P / (2 * np.pi))


def one(prefix, clean):
    meta, th, end, dur = an.load(prefix, 0)
    comb, _, _ = an.find_combs(end, dur)
    if clean:  # after the fact: drop the wake-up noise combs (see posthoc.py)
        starts = np.array([a for (a, _), (k, _) in zip(th["seg"], meta["steps"]) if k == "r"]) / an.US
        for f in comb:
            t = comb[f]["t"]
            age = t - starts[np.maximum(np.searchsorted(starts, t, "right") - 1, 0)]
            keep = (comb[f]["len"][:, :3].mean(axis=1) >= 3.0) & ((age >= 50000) | (len(starts) == 1))
            comb[f] = {key: v[keep] for key, v in comb[f].items()}
    short = (dur >= 7) & (dur <= 48)
    x = end[short] / an.US
    z = np.exp(2j * np.pi * x / P)
    every = sorted([(t, f) for f in "AB" for t in comb[f]["t"]])

    def phase(a, b):
        i, j = np.searchsorted(x, [a, b])
        if j - i < 5:
            return None
        v = z[i:j].mean()
        return None if abs(v) < 0.5 else float(np.angle(v) * P / (2 * np.pi))

    rows = {"A": [], "B": []}
    seen = {"A": 0, "B": 0}
    for k, (t, f) in enumerate(every):
        stop = min(every[k + 1][0] - 20 if k + 1 < len(every) else t + 40000, t + 40000)
        after = phase(t + 400, stop)
        seen[f] += 1
        if after is None:
            continue
        start = max(every[k - 1][0] + 400 if k else 0.0, t - 40000)
        before = phase(start, t - 10)
        rows[f].append((t, after, before))
    out = {"recording": prefix.split("/")[-1] + ("_clean" if clean else ""), "period_us": P, "offset_from_S1_us": C}
    rng = np.random.default_rng(17)
    for f in "AB":
        if len(rows[f]) < 5:
            out[f] = {"n": len(rows[f]), "combs": seen[f]}
            continue
        t = np.array([r[0] for r in rows[f]])
        after = np.array([r[1] for r in rows[f]])
        r = wrap(after - np.mod(t, P))
        res, c = resultant(r)
        null = [resultant(wrap(after - np.mod(rng.permutation(t), P)))[0] for _ in range(200)]
        both = [(a, b, tt) for tt, a, b in rows[f] if b is not None]
        jumps = np.array([wrap(a - b) for a, b, _ in both])
        anch = np.array([wrap(a - np.mod(tt, P) - C) for a, _, tt in both])
        out[f] = {"combs": seen[f], "n": int(len(t)), "resultant": res, "offset_us": c,
                  "shuffled_resultant_p99": float(np.percentile(null, 99)),
                  "n_with_before": int(len(both)),
                  "restart_model_median_abs_error_us": float(np.median(np.abs(anch))),
                  "claim_model_median_abs_error_us": float(np.median(np.abs(wrap(jumps - CLAIM_JUMP[f])))),
                  "restart_model_within_2us": float(np.mean(np.abs(anch) <= 2.0)),
                  "claim_model_within_2us": float(np.mean(np.abs(wrap(jumps - CLAIM_JUMP[f])) <= 2.0))}
    return out


def main():
    args = sys.argv[1:]
    clean = bool(args) and args[0] == "--clean"
    for prefix in args[1 if clean else 0:]:
        out = one(prefix, clean)
        with open("results/anchor_%s.json" % out["recording"], "w") as fh:
            fh.write(json.dumps(out, indent=1) + "\n")
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
