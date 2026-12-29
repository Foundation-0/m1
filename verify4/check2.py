"""Second check of the two results that go against the claims. Imports nothing from the other
scripts: no comb chaining, no A/B split.

Restarts: in each loading stretch, fold the loads held 3.5 to 6.5 us by 200.504 ms and take the
densest 1.5 ms. Compare that phase before and after each pause. A move of over 3 ms is a restart.

Stall phase: a "burst" is 3 or more loads held over 2 us within 400 us. Take the phase of the short
passes (7 to 48 ticks) after each burst, subtract the burst's start time, and ask whether the result
is the same from burst to burst (resultant near 1) or not (near 0).

usage (run from this folder): check2.py
"""
import json

import numpy as np

P_ROUND = 200504.3   # us, between the two round periods
P_SHORT = 125.0826   # us


def read(name):
    with open("data/%s.json" % name) as fh:
        meta = json.load(fh)
    raw = np.fromfile("data/%s.t0.ev" % name, dtype="<u8")
    dur = (raw % (1 << 24)).astype(float) / 24.0
    end = (raw // (1 << 24)).astype(float) / 24.0
    return meta, end - dur, end, dur


def restarts(name):
    meta, start, _, dur = read(name)
    keep = (dur >= 3.5) & (dur <= 6.5)
    t = start[keep]
    phases = {}
    seg = meta["threads"][0]["seg"]
    for i, ((a, b), (kind, _)) in enumerate(zip(seg, meta["steps"])):
        if kind != "r":
            continue
        x = t[(t >= a / 24.0 + 50000) & (t < b / 24.0)] % P_ROUND
        x = np.sort(np.concatenate([x, x[x < 1500] + P_ROUND]))
        count = np.searchsorted(x, x + 1500.0) - np.arange(len(x))
        j = int(np.argmax(count))
        phases[i] = (float(np.median(x[j:j + count[j]]) % P_ROUND), int(count[j]))
    out = []
    for i, (kind, secs) in enumerate(meta["steps"]):
        if kind == "r":
            continue
        move = (phases[i + 1][0] - phases[i - 1][0] + P_ROUND / 2) % P_ROUND - P_ROUND / 2
        out.append((secs, "sleep" if kind == "s" else "busy", bool(abs(move) > 3000.0),
                    min(phases[i - 1][1], phases[i + 1][1])))
    return out


def stall_phase(name):
    _, start, end, dur = read(name)
    h = start[(dur > 2.0) & (dur < 20.0)]
    bursts, i = [], 0
    while i < len(h):
        j = np.searchsorted(h, h[i] + 400.0)
        if 3 <= j - i <= 8:
            bursts.append(h[i])
            i = j
        else:
            i += 1
    bursts = np.array(bursts)
    sel = (dur * 24.0 >= 6.5) & (dur * 24.0 <= 48.5)
    x = end[sel]
    z = np.exp(2j * np.pi * x / P_SHORT)
    r = []
    for k, t in enumerate(bursts):
        stop = min(bursts[k + 1] - 20 if k + 1 < len(bursts) else t + 40000, t + 40000)
        a, b = np.searchsorted(x, [t + 400, stop])
        if b - a >= 10:
            v = z[a:b].mean()
            if abs(v) >= 0.5:
                r.append(np.angle(v * np.exp(-2j * np.pi * t / P_SHORT)))
    m = np.exp(1j * np.array(r)).mean()
    rng = np.random.default_rng(99)
    other = bursts + rng.uniform(1000.0, 3000.0, len(bursts))  # null: move each burst time at random
    r0 = []
    for k, t in enumerate(bursts):
        stop = min(bursts[k + 1] - 20 if k + 1 < len(bursts) else t + 40000, t + 40000)
        a, b = np.searchsorted(x, [t + 400, stop])
        if b - a >= 10:
            v = z[a:b].mean()
            if abs(v) >= 0.5:
                r0.append(np.angle(v * np.exp(-2j * np.pi * other[k] / P_SHORT)))
    m0 = np.exp(1j * np.array(r0)).mean()
    return {"bursts": int(len(bursts)), "used": len(r), "resultant": float(abs(m)),
            "offset_us": float(np.angle(m) * P_SHORT / (2 * np.pi)), "null_resultant": float(abs(m0))}


def main():
    res = {"restarts": {}, "stall_phase": {}}
    for name in ("s3", "s4", "s5"):
        rows = restarts(name)
        groups = {}
        for secs, kind, moved, support in rows:
            g = groups.setdefault("%g" % secs, [0, 0])
            g[0] += moved
            g[1] += 1
        res["restarts"][name] = {"restarted_of_total_by_pause_s": groups,
                                 "smallest_cluster_used": min(r[3] for r in rows)}
    for name in ("s1", "s2", "s4", "s5"):
        res["stall_phase"][name] = stall_phase(name)
    with open("results/check2.json", "w") as fh:
        fh.write(json.dumps(res, indent=1) + "\n")
    for k, v in res["restarts"].items():
        print(k, v)
    for k, v in res["stall_phase"].items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
