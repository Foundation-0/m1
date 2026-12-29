"""The Neural Engine's arithmetic, imitated with whole numbers only. Every rule here was found by experiment (LOG section 12).

A layer that multiplies and adds (convolution, linear, matmul) works like this:
  1. Each product is rounded to a whole number of steps of 2^-16, halves away from zero.
     If the exponents of the two float16 factors add up to -17 or less, the product counts as 0.
  2. The steps are added as whole numbers, one input channel at a time.
     If a product or the running total reaches 32768 in size, the total is infinite and stays so, whatever comes later.
     One exception: if an infinite product of the opposite sign then arrives, the result is 0, and stays 0.
  3. The total is rounded to float16, halves away from zero.
Plain add and multiply do not use the steps: they round the exact answer to float16, halves away from zero."""
import numpy as np

LIMIT = 1 << 31                      # 32768 in steps of 2^-16

def bits(a): return np.asarray(a, np.float16).view(np.uint16).astype(np.int64)
def field(a): return np.maximum((bits(a) >> 10) & 31, 1) - 15             # exponent as stored: -14 for the smallest numbers

def parts(a):
    """float16 -> whole numbers m, e with value m * 2^e, exactly."""
    b = bits(a); e = (b >> 10) & 31; m = (b & 1023) + np.where(e > 0, 1024, 0)
    return np.where(b >> 15, -m, m), np.maximum(e, 1) - 25

def shift(v, k, ties='away'):
    """v / 2^k as a whole number. k may be negative (then it is exact)."""
    a = np.abs(v); k = np.broadcast_to(k, a.shape); d = np.clip(k, 0, 62); q = a >> d; rest = a - (q << d); half = np.where(d > 0, 1 << np.maximum(d - 1, 0), LIMIT << 20)
    up = {'away': rest >= half, 'even': (rest > half) | ((rest == half) & (q & 1 == 1)), 'cut': np.zeros(a.shape, bool)}[ties]
    r = np.where(k < 0, a << np.clip(-k, 0, 40), q + up)
    return np.where(v < 0, -r, r)

def products(x, w, ties='away', skip=True):
    """Step 1: products in steps of 2^-16."""
    (mx, ex), (mw, ew) = parts(x), parts(w); g = shift(mx * mw, -(ex + ew + 16), ties)
    return np.where(field(x) + field(w) <= -17, 0, g) if skip else g

def to16(total, ties='away', scale=16):
    """Step 3: a whole number of steps of 2^-scale -> float16."""
    a = np.abs(total); n = np.zeros(a.shape, np.int64); t = a.copy()
    for s in (32, 16, 8, 4, 2, 1): big = (t >> s) > 0; n += np.where(big, s, 0); t = np.where(big, t >> s, t)
    drop = np.maximum(n - 10, 0); v = np.ldexp(shift(a, drop, ties).astype(float), drop - scale)
    with np.errstate(over='ignore'): return np.where(total < 0, -v, v).astype(np.float16)

def layer(terms, products_ties='away', out_ties='away', skip=True, overflow=True):
    """terms yields (x, w) pairs in input-channel order; each pair broadcasts to the output's shape."""
    run = sign = 0; dead = False                             # sign of the infinite total, or 0; dead: infinity met its opposite
    for x, w in terms:
        g = products(x, w, products_ties, skip); run = run + g
        if overflow: p, r = np.sign(g) * (np.abs(g) >= LIMIT), np.sign(run) * (np.abs(run) >= LIMIT); dead = dead | (sign * p < 0); sign = np.where(sign != 0, sign, np.where(p != 0, p, r))
    out = to16(run, out_ties)
    return np.where(dead, 0, np.where(sign != 0, np.copysign(np.inf, sign), out)).astype(np.float16) if overflow else out

def _exact(v, e):                    # whole number v times 2^e -> float16, rounded to 11 significant bits, then to the float16 grid
    a = np.abs(v); n = np.zeros(a.shape, np.int64); t = a.copy()
    for s in (32, 16, 8, 4, 2, 1): big = (t >> s) > 0; n += np.where(big, s, 0); t = np.where(big, t >> s, t)
    d = np.maximum(n - 10, 0); m, e = shift(a, d), e + d
    under = np.maximum(-24 - e, 0); m, e = shift(m, under), e + under
    with np.errstate(over='ignore'): r = np.ldexp(m.astype(float), e); return np.where(v < 0, -r, r).astype(np.float16)

def multiply(x, y):
    (a, ea), (b, eb) = parts(x), parts(y); return _exact(a * b, ea + eb)

def add(x, y):
    (a, ea), (b, eb) = parts(x), parts(y); e = np.minimum(ea, eb); return _exact((a << (ea - e)) + (b << (eb - e)), e)
