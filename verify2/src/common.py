"""Shared loaders and estimators. a_n = +1 (B held two ticks), -1 (B-1 never seen), 0 (plain); n = absolute beat number."""
import numpy as np
FS = 32768.0
def need(c, msg):
    if not c: raise SystemExit("check failed: " + msg)

def load_beats(path):
    with open(path, "rb") as f:
        n0, cnt = np.frombuffer(f.read(16), "<u8")
        code = np.frombuffer(f.read(), np.uint8)
    need(len(code) == int(cnt), "length")
    n = int(n0) + np.arange(int(cnt), dtype=np.int64)
    a = np.zeros(len(code), np.int8); a[code == 1] = 1; a[code == 2] = -1
    ok = code <= 2
    return n, a, ok, code

def sfrac(n):                      # fractional part of n*46875/64
    return ((n * 46875) % 64) / 64.0

def interval(n):
    """An event happens iff e = frac(theta + n d) lies in [lo, lo+ln)."""
    s1, s0 = sfrac(n), sfrac(n - 1)
    lo = 1.0 - np.maximum(s1, s0)
    ln = np.abs(s1 - s0)
    sign = np.where(s1 > s0, 1, -1)   # +1: 732-tick beat (can only be held); -1: 733 (can only skip)
    return lo, ln, sign

def predict(n, theta, d):
    e1 = theta + (n * d) % 1.0; e0 = e1 - d
    return (np.floor(e1 + sfrac(n)) - np.floor(e0 + sfrac(n - 1))).astype(np.int8)

def line_peak(x, fmin, fmax, pad=8):
    """Frequency (cycles/beat) of the largest line of x in [fmin,fmax], by zero-padded FFT plus parabola."""
    L = 1 << int(np.ceil(np.log2(len(x) * pad)))
    z = np.fft.rfft(x, L); p = np.abs(z)
    i0, i1 = max(1, int(fmin * L)), min(len(p) - 2, int(fmax * L) + 1)
    i = i0 + int(np.argmax(p[i0:i1]))
    y0, y1, y2 = np.log(p[i-1:i+2] + 1e-12)
    off = 0.5 * (y0 - y2) / (y0 - 2*y1 + y2) if (y0 - 2*y1 + y2) != 0 else 0.0
    return (i + off) / L, p[i]

K0 = 27.0 / 64.0
def est_demod(n, a, ok, span_hz=1000.0):
    """Line near 13824 Hz after removing the known schedule step; returns difference in Hz."""
    r = np.where(ok, a - (sfrac(n) - sfrac(n - 1)), 0.0)
    r = r - np.where(ok, r[ok].mean(), 0.0)
    f, _ = line_peak(r, K0 - span_hz/FS, K0 + span_hz/FS)
    return (f - K0) * FS

def est_rate_line(a, ok):
    """Blind: line in the any-event rate; uses neither the schedule nor the sign. Returns |difference| in Hz."""
    x = np.where(ok, (a != 0).astype(float), 0.0); x = x - np.where(ok, x[ok].mean(), 0.0)
    f, _ = line_peak(x, 20.0/FS, 1000.0/FS)
    return f * FS

def est_count(a, ok):
    """Held minus skipped per 32768 observed beats."""
    return float(a[ok].astype(float).mean() * FS)

NB = 1280
def fit_theta(n, a, ok, d):
    """Best theta for a given d: maximise the number of beats whose event/no-event is predicted."""
    n = n[ok]; a = a[ok]
    lo, ln, sign = interval(n)
    w = np.where(a == sign, 1.0, -1.0)          # reward theta that predicts an event iff one (of the right sign) was seen
    start = np.round(((lo - (n * d) % 1.0) % 1.0) * NB).astype(np.int64) % NB
    end = start + np.round(ln * NB).astype(np.int64)
    diff = np.bincount(start, w, 2*NB) - np.bincount(end, w, 2*NB)
    acc = np.cumsum(diff)
    tot = acc[:NB] + acc[NB:]
    best = np.flatnonzero(tot >= tot.max() - 1e-9)
    ang = best / NB * 2*np.pi                    # circular middle of the maximising set
    mid = (np.angle(np.exp(1j*ang).sum()) / (2*np.pi)) % 1.0
    i = best[np.argmin(np.abs(((best/NB - mid + 0.5) % 1.0) - 0.5))]
    return i / NB, float(tot[i] + (a != sign).sum()) / len(n)

def fit_window(n, a, ok, d0=None, half_hz=2.0, step_hz=0.1):
    """Model fit: returns (difference Hz, theta, agreement fraction on event/no-event)."""
    if d0 is None: d0 = est_demod(n, a, ok)
    grid = d0 + np.arange(-half_hz, half_hz + 1e-9, step_hz)
    res = [(fit_theta(n, a, ok, g/FS), g) for g in grid]
    sc = np.array([r[0][1] for r in res])
    i = int(np.argmax(sc))
    g = grid[i]
    fine = g + np.arange(-step_hz, step_hz + 1e-9, step_hz/10)
    res2 = [(fit_theta(n, a, ok, h/FS), h) for h in fine]
    sc2 = np.array([r[0][1] for r in res2]); top = np.flatnonzero(sc2 >= sc2.max() - 1e-12)
    j = top[len(top)//2]
    return res2[j][1], res2[j][0][0], res2[j][0][1]
