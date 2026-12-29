"""ane_rule_check.py <file.npz>... : the Neural Engine's adding rule, checked again without an engine.
Reads outputs saved by ane_arith.py together with every pair of numbers behind them. Works in exact fractions and
shares no code with ane_rule.py. Run with python3 -I -B, -I -O -B and -I -B -W error."""
import sys
from fractions import Fraction as Fr
import numpy as np

STEP = Fr(1, 1 << 16); LIMIT = Fr(32768)

def nearest(v, unit):
    """v rounded to a whole number of units, halves away from zero."""
    q = abs(v) / unit; n = (2 * q.numerator + q.denominator) // (2 * q.denominator); return (n if v >= 0 else -n) * unit

def level(v):
    """Power of two at or below |v|, never under 2^-14."""
    e = -14
    while Fr(2) ** (e + 1) <= abs(v): e += 1
    return e

def predict(xs, ws):
    total = Fr(0); infinite = 0
    for x, w in zip(xs, ws):
        x, w = Fr(float(x)), Fr(float(w)); p = nearest(x * w, STEP) if level(x) + level(w) > -17 else Fr(0)
        if infinite:
            if p * infinite <= -LIMIT: return 0.0                             # infinity met an infinite product of the other sign
            continue
        total += p
        for v in (p, total):
            if abs(v) >= LIMIT and not infinite: infinite = 1 if v > 0 else -1
    return infinite * float('inf') if infinite else float(nearest(total, Fr(2) ** (level(total) - 10)))

bad = n = 0
for f in sys.argv[1:]:
    d = np.load(f); kinds = sorted(k[:-2] for k in d.files if k.endswith('.x'))
    for k in kinds:
        wrong = sum(predict(x, w) != float(o) for x, w, o in zip(d[k + '.x'], d[k + '.w'], d[k + '.out'])); bad += wrong; n += len(d[k + '.out'])
        print(f"{f.split('/')[-1]} {k:36s} {len(d[k + '.out'])} outputs of {d[k + '.x'].shape[1]:4d} products each: {wrong} wrong")
print(f'TOTAL: {bad} wrong of {n}'); sys.exit(bad > 0 or n == 0)
