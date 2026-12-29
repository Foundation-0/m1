"""After-the-fact rescoring of the pause runs. Same marks as PREREG test 3; repaired finder.

Why it exists: after some sleeps the first 100 ms of a stretch is full of 1.29 us loads, which the
frozen finder chains into false combs; and a fixed length split now and then files an A comb under B.

Repairs: (1) drop combs whose teeth 1 to 3 average under 3.0 us; (2) inside each stretch, group combs
by when they recur (not by length), then call the longer group B; (3) skip the first 50 ms of every
stretch (a wake-up burst of held loads 20 to 40 ms after some sleeps also makes false combs).
--skip-ms 0 leaves repair 3 out.

usage (run from this folder): posthoc.py [--skip-ms N] data/s3 [data/s4 ...]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as an  # noqa: E402

with open("results/main_s1.json") as fh:
    REF = json.load(fh)["test1"]
PA, PB = REF["A"]["adjacent"]["P_us"], REF["B"]["adjacent"]["P_us"]
PM = (PA + PB) / 2


def wrap(v, P):
    return (v + P / 2) % P - P / 2


def families(t, ml):
    """two largest recurring groups; returns {'A': times, 'B': times} or None"""
    if len(t) < 4:
        return None
    ph = np.mod(t, PM)
    order = np.argsort(ph)
    groups, cur = [], [order[0]]
    for i, j in zip(order[:-1], order[1:]):
        if ph[j] - ph[i] > 150.0:
            groups.append(cur)
            cur = []
        cur.append(j)
    groups.append(cur)
    if len(groups) > 1 and ph[order[0]] + PM - ph[order[-1]] <= 150.0:
        groups[0] = groups.pop() + groups[0]
    groups = sorted(groups, key=len, reverse=True)[:2]
    if len(groups) < 2 or len(groups[1]) < 4:
        return None
    a, b = sorted(groups, key=lambda g: np.median(ml[g]))
    return {"A": np.sort(t[a]), "B": np.sort(t[b]),
            "len": (float(np.median(ml[a])), float(np.median(ml[b])))}


def score(prefix, skip_us):
    meta, td, end, dur = an.load(prefix, 0)
    comb, _, _ = an.find_combs(end, dur)
    t = np.concatenate([comb[f]["t"] for f in "AB"])
    ml = np.concatenate([comb[f]["len"][:, :3].mean(axis=1) for f in "AB"])
    keep = ml >= 3.0
    dropped = int((~keep).sum())
    t, ml = t[keep], ml[keep]
    steps = meta["steps"]
    seg = [(a / an.US, b / an.US) for a, b in td["seg"]]
    fam = {}
    for i, (kind, _) in enumerate(steps):
        if kind == "r":
            m = (t >= seg[i][0] + skip_us) & (t < seg[i][1])
            fam[i] = families(t[m], ml[m])
    rows = []
    for i, (kind, secs) in enumerate(steps):
        if kind == "r":
            continue
        pre, post = fam[i - 1], fam[i + 1]
        row = {"pause_s": secs, "kind": "sleep" if kind == "s" else "busy"}
        if pre is None or post is None:
            row["outcome"] = "not scored"
            rows.append(row)
            continue
        for f, P in (("A", PA), ("B", PB)):
            d = post[f][0] - pre[f][-1]
            row["e_%s_us" % f] = float(d - np.rint(d / P) * P)
        ta = post["A"][0]
        tb = post["B"][np.argmin(np.abs(post["B"] - ta))]
        rounds = np.floor((ta - seg[i + 1][0]) / PA)
        row["B_minus_A_at_resume_us"] = float(wrap(tb - ta, PA) - (PB - PA) * rounds)
        tap, tbp = pre["A"][-1], pre["B"][np.argmin(np.abs(pre["B"] - pre["A"][-1]))]
        row["B_minus_A_before_pause_us"] = float(wrap(tbp - tap, PA))
        row["first_A_after_resume_ms"] = float((ta - seg[i + 1][0]) / 1e3)
        row["lengths_us"] = list(post["len"])
        ea, eb, d0 = abs(row["e_A_us"]), abs(row["e_B_us"]), row["B_minus_A_at_resume_us"]
        if ea < 50 and eb < 50:
            row["outcome"] = "continued"
        elif (ea > 200 or eb > 200) and 400 <= d0 <= 600:
            row["outcome"] = "restarted"
        else:
            row["outcome"] = "other"
        rows.append(row)
    table = {}
    for r in rows:
        table.setdefault("%g %s" % (r["pause_s"], r["kind"]), []).append(r["outcome"])
    return {"combs_dropped_as_noise": dropped, "table": table, "pauses": rows}


def main():
    args = sys.argv[1:]
    skip = 50.0
    if args and args[0] == "--skip-ms":
        skip, args = float(args[1]), args[2:]
    for prefix in args:
        out = score(prefix, skip * 1000.0)
        out["skip_ms"] = skip
        tag = prefix.split("/")[-1] + ("" if skip == 50.0 else "_skip%g" % skip)
        with open("results/posthoc_pauses_%s.json" % tag, "w") as fh:
            fh.write(json.dumps(out, indent=1) + "\n")
        print(tag, "noise combs dropped", out["combs_dropped_as_noise"])
        for r in out["pauses"]:
            print("  %-5g %-5s %-10s" % (r["pause_s"], r["kind"], r["outcome"]),
                  " ".join("%s=%.0f" % (k.replace("_us", "").replace("B_minus_A", "BA"), r[k]) for k in
                           ("e_A_us", "e_B_us", "B_minus_A_before_pause_us", "B_minus_A_at_resume_us",
                            "first_A_after_resume_ms") if k in r))
        oc = {}
        for r in out["pauses"]:
            g = "2.0 s or less" if r["pause_s"] <= 2.0 else "2.5 s or more"
            oc.setdefault((g, r["kind"]), []).append(r["outcome"])
        for k in sorted(oc):
            print("  ", k, {x: oc[k].count(x) for x in sorted(set(oc[k]))})


if __name__ == "__main__":
    main()
