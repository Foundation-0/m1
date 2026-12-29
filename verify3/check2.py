"""Detector B: second checker, shares no code with analyze.py.

Own file parsing (struct), exact integer folding, no drift removal in the
tracker: a Viterbi path over circular phase offsets with a symmetric
small-move kernel plus a uniform "go anywhere" move. Both signs cost the same.
"""
import json
import struct
import sys

import numpy as np

PERIOD_NS = 125084
WIN_S = 0.020
NB = 384
EPS = 1e-4          # chance per window of a free move
REACH = 2           # small moves, bins
SIG_MOVE = 0.8      # bins


def read(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    magic, ne, _nms, _nc, start, finish, _total, _drop = struct.unpack("<8Q", raw[:64])
    if magic != 0x3143455245564552:
        raise ValueError("bad magic")
    rows = np.frombuffer(raw, dtype=np.dtype([("a", "<u8"), ("b", "<u4"), ("c", "<u2"), ("k", "<u2")]),
                         count=ne, offset=64)
    return rows, start, finish


def fold(ticks, period_ns=PERIOD_NS):
    """bin index; one tick is 125/3 ns, so t mod period is exact in thirds of ns."""
    third = (ticks.astype(object) if ticks.max(initial=0) > 7e16 else ticks.astype(np.int64)) * 125
    m = third % (period_ns * 3)
    return (m * NB // (period_ns * 3)).astype(np.int64)


def window_counts(ticks, start, finish, period_ns, win_s):
    wt = int(round(win_s * 24e6))
    nw = int((finish - start) // wt)
    wi = (ticks.astype(np.int64) - start) // wt
    ok = (wi >= 0) & (wi < nw)
    b = fold(ticks[ok], period_ns)
    return np.bincount(wi[ok] * NB + b, minlength=nw * NB).reshape(nw, NB).astype(float)


def loglik(H, alpha, sig_bins):
    d = np.minimum(np.arange(NB), NB - np.arange(NB))
    p = 1.0 + alpha * np.exp(-0.5 * (d / sig_bins) ** 2)
    lp = np.log(p / p.sum()) - np.log(1.0 / NB)
    # LL[w, o] = sum_b H[w, b] * lp[(b - o) mod NB]
    return np.fft.irfft(np.fft.rfft(H, axis=1) * np.conj(np.fft.rfft(lp)), n=NB, axis=1)


def fit_shape(H, period_us):
    best = None
    sub = H[:: max(1, len(H) // 500)]
    for sig_us in (0.3, 0.6, 1.2, 2.4):
        for alpha in (0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0):
            ll = loglik(sub, alpha, sig_us / (period_us / NB))
            top = ll.max(axis=1, keepdims=True)
            marg = float(np.sum(top[:, 0] + np.log(np.mean(np.exp(ll - top), axis=1))))
            if best is None or marg > best[0]:
                best = (marg, alpha, sig_us)
    return best[1], best[2]


def viterbi(LL):
    nw = len(LL)
    deltas = np.arange(-REACH, REACH + 1)
    k = np.exp(-0.5 * (deltas / SIG_MOVE) ** 2)
    lk = np.log((1 - EPS) * k / k.sum())
    free = np.log(EPS / NB)
    score = LL[0].copy()
    back = np.zeros((nw, NB), dtype=np.int16)
    jumped = np.zeros((nw, NB), dtype=bool)
    idx = np.arange(NB)
    for w in range(1, nw):
        stack = np.stack([np.roll(score, int(dd)) + lk[n] for n, dd in enumerate(deltas)])
        n = np.argmax(stack, axis=0)
        near = stack[n, idx]
        src = (idx - deltas[n]) % NB
        top = int(np.argmax(score))
        far = score[top] + free
        use_far = far > near
        back[w] = np.where(use_far, top, src)
        jumped[w] = use_far
        score = np.where(use_far, far, near) + LL[w]
        score -= score.max()
    path = np.zeros(nw, dtype=int)
    flag = np.zeros(nw, dtype=bool)
    path[-1] = int(np.argmax(score))
    for w in range(nw - 1, 0, -1):
        flag[w] = jumped[w, path[w]]
        path[w - 1] = back[w, path[w]]
    return path, flag


def circ(x, p):
    return (x + p / 2) % p - p / 2


def jumps_from_path(path, flag, support, period_us, win_s, min_us=2.0):
    step = circ(np.diff(path * period_us / NB), period_us)
    u = np.concatenate([[path[0] * period_us / NB], path[0] * period_us / NB + np.cumsum(step)])
    t = (np.arange(len(path)) + 0.5) * win_s
    # boundaries: free moves, plus runs where the path moves fast over 0.4 s
    marks = [w for w in range(1, len(path)) if flag[w] and abs(u[w] - u[w - 1]) > 0.5]
    groups = []
    for w in marks:
        if groups and (w - groups[-1][-1]) * win_s <= 0.045:
            groups[-1].append(w)
        else:
            groups.append([w])
    out = []
    reach = 5
    for gi, g in enumerate(groups):
        lo_lim = groups[gi - 1][-1] if gi else 0
        hi_lim = groups[gi + 1][0] if gi + 1 < len(groups) else len(path)
        # leave out the window on each side of the move (it can be mixed)
        L = np.arange(max(lo_lim, g[0] - reach - 1), g[0] - 1)
        R = np.arange(g[-1] + 1, min(hi_lim, g[-1] + 1 + reach))
        L = L[support[L]]
        R = R[support[R]]
        if len(L) < 2 or len(R) < 2:
            out.append(dict(t=float(t[g[0]]), size=float(circ(u[g[-1]] - u[g[0] - 1], period_us)), weak=True))
            continue
        x = np.concatenate([t[L], t[R]])
        y = np.concatenate([u[L], u[R]])
        side = np.concatenate([np.zeros(len(L)), np.ones(len(R))])
        A = np.stack([1 - side, side, x], axis=1)
        keep = np.ones(len(x), bool)
        for _ in range(3):
            c = np.linalg.lstsq(A[keep], y[keep], rcond=None)[0]
            r = y - A @ c
            keep = np.abs(r - np.median(r)) <= max(0.5, 3 * 1.4826 * np.median(np.abs(r - np.median(r))))
        out.append(dict(t=float(0.5 * (t[g[0]] + t[g[0] - 1])),
                        size=float(circ(c[1] - c[0], period_us)), weak=False))
    return [j for j in out if abs(j["size"]) >= min_us]


def run(ticks, start, finish, period_ns=PERIOD_NS, win_s=WIN_S):
    H = window_counts(ticks, start, finish, period_ns, win_s)
    period_us = period_ns / 1000.0
    alpha, sig_us = fit_shape(H, period_us)
    LL = loglik(H, alpha, sig_us / (period_us / NB))
    path, flag = viterbi(LL)
    at = LL[np.arange(len(path)), path]
    support = at > 2.0       # this window on its own favours the path position
    jumps = jumps_from_path(path, flag, support, period_us, win_s)
    return dict(alpha=alpha, sig_us=sig_us, supported=float(support.mean()), jumps=jumps,
                path=path, support=support)


def run_file(path, lo=7, hi=47, **kw):
    rows, start, finish = read(path)
    with open(path, "rb") as fh:
        thr = struct.unpack("<8Q", fh.read(64))[2] >> 32
    if lo >= 7:
        lo = max(lo, thr)
    m = (rows["k"] == 0) & (rows["b"] >= lo) & (rows["b"] <= hi)
    return run(rows["a"][m], start, finish, **kw)


if __name__ == "__main__":
    r = run_file(sys.argv[1])
    print(json.dumps(dict(alpha=r["alpha"], sig_us=r["sig_us"], supported=round(r["supported"], 3),
                          jumps=[dict(t=round(j["t"], 2), size=round(j["size"], 2), weak=j["weak"])
                                 for j in r["jumps"]]), indent=1))
