"""Synthetic recordings with a known answer, written in the recorder's format."""
import numpy as np

EV = np.dtype([("t0", "<u8"), ("d", "<u4"), ("cpu", "<u2"), ("kind", "<u2")])
P = 125.084
START = 37_000_000_000_000


def make(seed, duration=60.0, bg_rate=250.0, cl_rate=4500.0, width=1.0, jumps=(),
         saw_period=0.2, saw_rate=-10.0, reset_sd=0.4, mean_rate=-1.0,
         second=None, gaps=(), bursts=()):
    """Cluster phase = sawtooth (saw_rate inside teeth of saw_period, a reset at
    each tooth edge) + jumps [(t_seconds, size_us)], positive = later.
    width: top-hat width in us. second: (offset_us, swap_times): a second fixed
    pulse; strength moves between the two at each swap (no real jump).
    gaps: [(t0, t1)] with no cluster. bursts: [(t0, t1, rate)] slow loads at
    all phases."""
    rng = np.random.default_rng(seed)
    nteeth = int(duration / saw_period) + 3
    edge = 0.0371
    # offset at the start of each tooth
    # progression of the tooth-start offset; the visible edge step is
    # (mean_rate - saw_rate) * saw_period = about +1.8 us by default
    steps = mean_rate * saw_period + rng.normal(0, reset_sd, nteeth)
    base = 40.0 + np.concatenate([[0.0], np.cumsum(steps)[:-1]])

    def phase_of(t):
        k = np.floor((t - edge) / saw_period).astype(int) + 1
        t_start = edge + (k - 1) * saw_period
        p = base[k] + saw_rate * (t - t_start)
        for tj, sz in jumps:
            p = p + sz * (t >= tj)
        return p

    n_bg = rng.poisson(bg_rate * duration)
    t_bg = rng.uniform(0, duration, n_bg)
    for a, b, rate in bursts:
        t_bg = np.concatenate([t_bg, rng.uniform(a, b, rng.poisson(rate * (b - a)))])
    tc = rng.uniform(0, duration, rng.poisson(cl_rate * duration))
    for a, b in list(gaps) + [(x, y) for x, y, _ in bursts]:
        tc = tc[(tc < a) | (tc >= b)]
    jit = rng.uniform(-width / 2, width / 2, len(tc))
    off = np.zeros(len(tc))
    if second is not None:
        offset, swaps = second
        k = np.searchsorted(np.asarray(swaps), tc)
        p2 = np.where(k % 2 == 1, 0.9, 0.1)
        off = np.where(rng.uniform(size=len(tc)) < p2, offset, 0.0)
    ph = phase_of(tc)
    n = np.round((tc * 1e6 - ph) / P)
    t_cl = (n * P + ph + jit + off) / 1e6
    # phase is defined against the ABSOLUTE counter: remove START's own phase
    b0 = np.mod(np.float64(START), P * 24.0) / 24.0
    t_cl = t_cl - b0 / 1e6
    t = np.concatenate([t_bg, t_cl])
    t = t[(t >= 0) & (t < duration)]
    ticks = START + np.floor(t * 24e6 + rng.uniform(0, 1, len(t))).astype(np.int64)
    ticks.sort()
    ev = np.zeros(len(ticks), EV)
    ev["t0"] = ticks
    ev["d"] = 7 + rng.geometric(0.6, len(ticks)) - 1
    ev["cpu"] = 4
    ev["kind"] = 0
    # true discontinuities: every tooth edge and every jump, merged if together
    edges = edge + saw_period * np.arange(nteeth)
    cuts = sorted(set(np.round(edges[edges < duration - 0.05], 6).tolist() + [round(float(t), 6) for t, _ in jumps]))
    truth = []
    for c in cuts:
        if c < 0.05:
            continue
        size = float(phase_of(np.array([c + 3e-6]))[0] - phase_of(np.array([c - 3e-6]))[0])
        truth.append((float(c), size))
    make.truth = truth
    return ev


def write(path, ev, duration):
    nms = int(duration * 1000)
    h = np.array([0x3143455245564552, len(ev), nms, 0, START, START + int(duration * 24e6),
                  len(ev) * 1000, 0], "<u8")
    with open(path, "wb") as f:
        h.tofile(f)
        ev.tofile(f)
        np.zeros(nms, "<u4").tofile(f)
