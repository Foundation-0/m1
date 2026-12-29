"""ane_arith.py [seed] : does the rule in ane_rule.py predict the Neural Engine's output, bit for bit?
Random weights and inputs, several layer types and sizes of number. Rival rules are scored on the same outputs.
Saves 60 outputs of each kind, with their inputs, in data/ane_arith_<seed>.npz for src/ane_rule_check.py.
A case only counts if the engine raised interrupts, because Core ML may quietly use the processor instead."""
import sys, time, zlib
import numpy as np
from ane_lib import Engine, make
import ane_rule as R

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
rng = np.random.default_rng(seed); eng = Engine(); total = [0, 0]; start = time.time()
rand = lambda *s, k=1.: (rng.standard_normal(s) * k).astype(np.float16)
same = lambda a, b: float(((a == b) | (np.isnan(a) & np.isnan(b))).mean())

def engine(tag, shapes, body, feeds, fixed=()):              # fixed: the weights. Their fingerprint goes in the name, so that an old model is never reused
    safe = ''.join(ch if ch.isalnum() else '_' for ch in tag)
    name, _ = eng.load(make(f'arith_{safe}_{seed}_{zlib.crc32(b"".join(np.asarray(q).tobytes() for q in fixed)):08x}', shapes, body)); out, hits = eng.output(name, np.concatenate([f.reshape(-1) for f in feeds])); units = eng.units(name); eng.drop(name)
    return out, hits > 0 and units == {'ne'}

pick = np.random.default_rng(seed + 1); saved = {}
def keep(tag, out, terms, n=60):
    """Save a few outputs with every number that went into them, so that the rule can be checked without an engine."""
    i = pick.choice(out.size, n, replace=False); big = [np.abs(np.asarray(a, float) * b) >= 32768 for a, b in terms]; two = np.flatnonzero(np.broadcast_to(sum(q.astype(int) for q in big), out.shape).reshape(-1) >= 2)
    i[:len(two[:n // 2])] = two[:n // 2]; at = lambda a: np.broadcast_to(a, out.shape).reshape(-1)[i]
    x, w = zip(*[(at(a), at(b)) for a, b in terms]); safe = tag.replace(' ', '_').replace(',', '')
    saved.update({safe + '.x': np.stack(x, 1).astype(np.float16), safe + '.w': np.stack(w, 1).astype(np.float16), safe + '.out': out.reshape(-1)[i]})

def report(tag, out, rule, ok, exact=None, rivals=()):
    if not ok: print(f'{tag:34s} NOT ON THE ENGINE, not counted', flush=True); return
    n = out.size; wrong = int(round((1 - same(out, rule)) * n)); total[0] += n; total[1] += wrong
    s = f'{tag:34s} {n:8d} outputs, {int((~np.isfinite(out)).sum()):6d} infinite | rule wrong on {wrong}'
    if exact is not None: s += f' | correctly rounded answer {100 * same(out, exact):6.2f}%'
    s += f' | {int((np.isfinite(out) & ~np.isfinite(exact)).sum()):5d} finite where the true sum is infinite' if exact is not None and not np.isfinite(exact).all() else ''
    print(s + ''.join(f' | {a} {100 * same(out, b):.2f}%' for a, b in rivals), flush=True)

def conv(tag, c, h, w, o, k, sx, sw, groups=1, bias=None, show=4, rivals=False, stride=1):
    x = rand(1, c, h, w, k=sx); W = rand(o, c // groups, k, k, k=sw); b = rand(o, k=bias) if bias else None
    out, ok = engine(tag, [x.shape], lambda mb, z: mb.conv(x=z, weight=W, pad_type='valid', groups=groups, strides=[stride] * 2, **({'bias': b} if bias else {})), [x], [W] + ([b] if bias else []))
    H, V = (h - k) // stride + 1, (w - k) // stride + 1; rows = min(H, 64); out = out.reshape(o, H, V)[:show, :rows]
    def terms(j):
        first = j if groups == c else 0; n = c // groups
        if bias: yield np.full((rows, V), b[j]), np.float16(1)
        for i in range(n):
            for p in range(k):
                for q in range(k): yield x[0, first + i, p:p + rows * stride:stride, q:q + V * stride:stride][:rows, :V], W[j, i, p, q]
    if ok: keep(tag, out[0], list(terms(0)))
    go = lambda **kw: np.stack([R.layer(terms(j), **kw) for j in range(show)])
    exact = np.stack([sum(a.astype(float) * float(t) for a, t in terms(j)) for j in range(show)])
    with np.errstate(over='ignore'): exact = exact.astype(np.float16)
    report(tag, out, go(), ok, exact, [('no skip rule', go(skip=False)), ('halves to even', go(products_ties='even', out_ties='even')), ('products cut off', go(products_ties='cut'))] if rivals else ())

print(f'seed {seed}. "rule wrong on" should be 0')
conv('1x1, numbers near 1', 64, 256, 256, 96, 1, 1, 1, rivals=True)
conv('1x1, small numbers', 64, 256, 256, 96, 1, .02, .02, rivals=True)
conv('1x1, tiny weights', 64, 256, 256, 96, 1, 1, .0005, rivals=True)
conv('1x1, large, some overflow', 64, 256, 256, 96, 1, 150, 20, rivals=True)
conv('1x1, large, many infinite products', 64, 256, 256, 96, 1, 150, 60, rivals=True)
conv('1x1, 512 channels', 512, 128, 128, 128, 1, 1, .05)
conv('1x1 with bias', 64, 256, 256, 96, 1, .05, .05, bias=.003)
conv('3x3', 48, 128, 128, 96, 3, .1, .1, show=3)
conv('3x3, stride 2', 48, 256, 256, 96, 3, .1, .1, show=3, stride=2)
conv('5x5', 32, 128, 128, 64, 5, .1, .1, show=2)
conv('7x7', 32, 128, 128, 64, 7, .1, .1, show=2)
conv('3x3, one channel at a time', 256, 128, 128, 256, 3, .1, .1, groups=256, show=16)
n = 1024; a, b = rand(1, 1, n, n, k=.1), rand(1, 1, n, n, k=.1); out, ok = engine('matmul', [a.shape, b.shape], lambda mb, p, q: mb.matmul(x=p, y=q), [a, b]); r = 64
keep('matmul of two inputs', out.reshape(n, n)[:r], [(a[0, 0, :r, i:i + 1], b[0, 0, i:i + 1]) for i in range(n)])
report('matmul of two inputs', out.reshape(n, n)[:r], R.layer((a[0, 0, :r, i:i + 1], b[0, 0, i:i + 1]) for i in range(n)), ok, (a[0, 0, :r].astype(float) @ b[0, 0].astype(float)).astype(np.float16))
n = 640; a, W = rand(1, n, n, k=.1), rand(n, n, k=.1); out, ok = engine('linear', [a.shape], lambda mb, p: mb.linear(x=p, weight=W), [a], [W])
keep('linear, fixed weights', out.reshape(n, n)[:r], [(a[0, :r, i:i + 1], W[None, :, i]) for i in range(n)])
report('linear, fixed weights', out.reshape(n, n)[:r], R.layer((a[0, :r, i:i + 1], W[None, :, i]) for i in range(n)), ok, (a[0, :r].astype(float) @ W.T.astype(float)).astype(np.float16))
for k in (1., .01):
    x, y = rand(1, 64, 256, 256, k=k), rand(1, 64, 256, 256, k=k)
    for tag, f, rule, exact in (('add', lambda mb, p, q: mb.add(x=p, y=q), R.add, x.astype(float) + y), ('multiply', lambda mb, p, q: mb.mul(x=p, y=q), R.multiply, x.astype(float) * y.astype(float))):
        out, ok = engine(f'{tag}_{k}', [x.shape] * 2, f, [x, y]); report(f'plain {tag}, size {k}', out, rule(x, y).reshape(-1), ok, exact.astype(np.float16).reshape(-1))
np.savez_compressed(f'data/ane_arith_{seed}.npz', **saved)
print(f'TOTAL: rule wrong on {total[1]} of {total[0]} engine outputs'); eng.close(); print(f'{time.time() - start:.0f} s', file=sys.stderr)
