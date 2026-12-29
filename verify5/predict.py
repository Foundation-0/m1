"""Exact predictor for claim A. Values are float16 arrays. Own code, from the written claim only."""
import numpy as np
from fractions import Fraction
import math

def exps(x):
    b = x.view(np.uint16).astype(np.int64)
    e = (b >> 10) & 31
    return np.where(e == 0, -14, e - 15)

def products(a, b, drop=True, ties_even=False):
    """steps of 2^-16 (float64 integers), and the overflow sign (+1/-1/0)."""
    fa, fb = a.astype(np.float64), b.astype(np.float64)
    x = fa * fb * 65536.0              # exact: 22 significand bits
    q = np.rint(np.abs(x)) if ties_even else np.floor(np.abs(x) + 0.5)
    q = np.where(x < 0, -q, q)
    if drop:
        q = np.where((exps(a) + exps(b)) <= -17, 0.0, q)
    big = np.where(np.abs(q) >= 2.0**31, np.sign(q), 0.0)
    return q, big

def predict(A, B, drop=True, ties_even=False, special=True, sticky=True, total_even=False):
    """A,B: (terms, outputs) float16 arrays, terms in summation order. Returns float16 (outputs,)."""
    n = A.shape[1]
    T = np.zeros(n)                    # integers, exact below 2^53
    st = np.zeros(n, np.int8)          # 0 finite, 1 +inf, -1 -inf, 2 zero for good
    for k in range(A.shape[0]):
        q, big = products(A[k], B[k], drop, ties_even)
        fin = st == 0
        pos = st == 1
        neg = st == -1
        if special:
            st = np.where((pos & (big < 0)) | (neg & (big > 0)), 2, st).astype(np.int8)
        newT = T + np.where(big == 0, q, 0.0)
        over = np.abs(newT) >= 2.0**31
        st = np.where(fin & (big != 0), big.astype(np.int8), st).astype(np.int8)
        st = np.where(fin & (big == 0) & over, np.sign(newT).astype(np.int8), st).astype(np.int8)
        T = np.where(st == 0, newT, T)
        if not sticky:                 # alternative: judge the range only at the end
            T = newT
            st = np.where(np.abs(st) == 1, 0, st).astype(np.int8)
    if not sticky:
        st = np.where(np.abs(T) >= 2.0**31, np.sign(T), 0).astype(np.int8)
    out = round16(T, total_even)
    out = np.where(st == 1, np.float16(np.inf), out)
    out = np.where(st == -1, np.float16(-np.inf), out)
    out = np.where(st == 2, np.float16(0.0), out)
    return out.astype(np.float16)

def round16(T, even=False):
    v = np.abs(T) / 65536.0
    _, e = np.frexp(v)                 # v = m*2^e, 0.5<=m<1
    quantum = np.ldexp(1.0, np.maximum(e - 1, -14) - 10)
    r = v / quantum
    r = np.rint(r) if even else np.floor(r + 0.5)
    r = r * quantum
    r = np.where(T < 0, -r, r)
    r = np.where(T == 0, 0.0, r)
    with np.errstate(over="ignore"):
        return r.astype(np.float16)

# Second checker: Fraction and Python integers only, no shared code with the above.
def _half_away(fr):
    s = -1 if fr < 0 else 1
    fr = abs(fr)
    return s * int((fr.numerator * 2 + fr.denominator) // (2 * fr.denominator))

def _exp(v):
    v = abs(v)
    if v < 2.0**-14:
        return -14
    return math.frexp(v)[1] - 1

def slow_one(a_terms, b_terms):
    total, state = 0, None
    lim = 32768 * 65536
    for a, b in zip(a_terms, b_terms):
        a, b = float(a), float(b)
        if state == "zero":
            continue
        if a == 0 or b == 0 or _exp(a) + _exp(b) <= -17:
            p = 0
        else:
            p = _half_away(Fraction(a) * Fraction(b) * 65536)
        if state in (1, -1):
            if abs(p) >= lim and (p > 0) != (state > 0):
                state = "zero"
            continue
        if abs(p) >= lim:
            state = 1 if p > 0 else -1
            continue
        total += p
        if abs(total) >= lim:
            state = 1 if total > 0 else -1
    if state == "zero":
        return 0.0
    if state is not None:
        return state * math.inf
    if total == 0:
        return 0.0
    v = Fraction(abs(total), 65536)
    e = v.numerator.bit_length() - v.denominator.bit_length()
    if Fraction(2) ** e > v:
        e -= 1
    q = Fraction(2) ** (max(e, -14) - 10)
    return (1 if total > 0 else -1) * float(_half_away(v / q) * q)
