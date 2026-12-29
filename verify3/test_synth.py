"""Both detectors on synthetic data with a known answer.

Truth = every real discontinuity (sawtooth resets and injected jumps).
A truth step of |size| >= 3.5 should be found with the right sign; a reported
step of |size| >= 3 should sit on a truth step of |size| >= 2.5 with that sign.
"""
import os

import numpy as np

import analyze
import check2
import synth


def nearest(found, t, tol):
    c = [(abs(f["t"] - t), k) for k, f in enumerate(found) if abs(f["t"] - t) <= tol]
    return found[min(c)[1]] if c else None


def score(name, tag, found, truth):
    big = [(t, s) for t, s in truth if abs(s) >= 3.5]
    hits = [(t, s, nearest(found, t, 0.06)) for t, s in big]
    ok = [(t, s, f) for t, s, f in hits if f is not None and np.sign(f["size"]) == np.sign(s)]
    err = np.array([abs(f["size"] - s) for t, s, f in ok]) if ok else np.zeros(1)
    false_ = []
    for f in found:
        if abs(f["size"]) < 3.0:
            continue
        c = [s for t, s in truth if abs(f["t"] - t) <= 0.06]
        if not any(abs(s) >= 2.5 and np.sign(s) == np.sign(f["size"]) for s in c):
            false_.append((round(f["t"], 2), round(f["size"], 1)))
    nl = sum(s > 0 for _, s in big)
    ne = sum(s < 0 for _, s in big)
    fl = sum(s > 0 for _, s, _f in ok)
    fe = sum(s < 0 for _, s, _f in ok)
    print("%-24s det %s: later %2d/%2d  earlier %2d/%2d  |err| med %.2f max %.2f  false %d %s" % (
        name, tag, fl, nl, fe, ne, np.median(err), err.max(), len(false_), false_[:5] if false_ else ""))
    return fl, nl, fe, ne, len(false_)


def run(name, seed, jumps=(), duration=60.0, **kw):
    ev = synth.make(seed, duration=duration, jumps=jumps, **kw)
    truth = synth.make.truth
    synth.write("raw/synth.bin", ev, duration)
    a = analyze.analyze("raw/synth.bin")
    score(name, "A", a["jumps"], truth)
    score(name, "B", check2.run_file("raw/synth.bin")["jumps"], truth)
    big = analyze.big(a)
    flags = sum(analyze.pulse_check(a, j)["two_pulse"] for j in big)
    print("%-24s det A two-pulse flags: %d of %d reported jumps" % (name, flags, len(big)))


def main():
    os.makedirs("raw", exist_ok=True)
    rng = np.random.default_rng(5)
    times = np.sort(rng.choice(np.arange(2.0, 58.0, 2.3), 20, replace=False) + rng.uniform(0, 0.3, 20))
    sizes = np.array([3.5, -3.5, 5, -5, 8, -8, 12, -12, 18, -18, 25, -25, 4, -4, 6, -6, 10, -10, 40, -40], float)
    rng.shuffle(sizes)
    truth = [(float(t), float(s)) for t, s in zip(times, sizes)]
    run("mixed signs", 1, truth)
    run("later only", 2, [(t, abs(s)) for t, s in truth])
    run("earlier only", 3, [(t, -abs(s)) for t, s in truth])
    run("no jumps (null)", 4)
    run("no jumps, noisy resets", 6, reset_sd=0.8)
    run("no jumps, bg x20", 7, bg_rate=5000.0)
    run("weak cluster mixed", 8, truth, cl_rate=800.0, bg_rate=2000.0)
    run("excursion in burst", 9, [(7.15, -16.0), (8.0, 18.0)], duration=20.0, bursts=[(7.14, 7.18, 40000.0)])
    run("two pulses 90/10 trade", 10, duration=30.0, second=(-16.0, [7.0, 8.0, 19.0, 22.0]))
    run("no sawtooth, mixed", 11, truth, saw_rate=0.0, mean_rate=-3.0, reset_sd=0.0)


if __name__ == "__main__":
    main()
