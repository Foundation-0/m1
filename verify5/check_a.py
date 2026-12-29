"""Claim A. usage: check_a.py WORKDIR build|run|cmp"""
import sys, os, subprocess, numpy as np, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict as P

W = os.path.abspath(sys.argv[1]); step = sys.argv[2]
A = os.path.join(W, "a"); os.makedirs(A, exist_ok=True)
F = np.float16

def gen(cat, n, rng):
    sign = lambda: rng.choice([-1.0, 1.0], n)
    mant = lambda: 1 + rng.integers(0, 1024, n) / 1024
    if cat == "near":
        x = rng.standard_normal(n)
    elif cat == "tiny":
        x = sign() * mant() * 2.0 ** rng.integers(-24, -2, n)
    elif cat == "edge":            # exponent sums around -17
        x = sign() * mant() * 2.0 ** rng.integers(-11, -6, n)
    elif cat == "half":            # products that land on half steps
        x = sign() * (2 * rng.integers(0, 8, n) + 1) * 2.0 ** rng.integers(-11, -6, n)
    elif cat == "bits":
        u = rng.integers(0, 0x7c00, n).astype(np.uint16) | (rng.integers(0, 2, n).astype(np.uint16) << 15)
        return u.view(F).copy()
    elif cat == "over":
        x = sign() * mant() * 2.0 ** rng.integers(3, 9, n)
    elif cat == "swing":           # sums cross the limit and come back
        x = sign() * mant() * 2.0 ** rng.choice([6, 7], n)
    elif cat == "spec":            # mostly small, a few products past the limit
        x = rng.standard_normal(n)
        big = rng.random(n) < 0.12
        x = np.where(big, sign() * mant() * 2.0 ** 8, x)
    elif cat == "mid":             # totals large enough that the last rounding drops bits
        x = sign() * mant() * 2.0 ** rng.integers(-3, 4, n)
    return x.astype(F)

CATS = ["near", "tiny", "edge", "half", "bits", "over", "swing", "spec", "mid"]
NSET = 3
# name, kind, dims
MODELS = [("mm1", "mm", (64, 1, 128)), ("mm2", "mm", (64, 2, 128)), ("mm7", "mm", (64, 7, 128)),
          ("mm40", "mm", (64, 40, 128)), ("mm200", "mm", (64, 200, 128))]
CONVS = [("cv1", (48, 64, 1, 1), (16, 64)), ("cv3", (6, 32, 3, 3), (34, 66)), ("cvw", (300, 32, 1, 1), (8, 64))]
LINS = [("ln", (128, 48), 128)]

def weights(name, cat):
    rng = np.random.default_rng(abs(hash_(name + cat)))
    shape = dict((c[0], c[1]) for c in CONVS).get(name) or dict((l[0], l[1]) for l in LINS)[name]
    return gen(cat, int(np.prod(shape)), rng).reshape(shape)

def hash_(s):
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) % 2**32
    return h

def inputs(name, cat, s, kind, dims):
    rng = np.random.default_rng(hash_(f"{name}/{cat}/{s}/in"))
    if kind == "mm":
        m, k, n = dims
        return {"x": gen(cat, m*k, rng).reshape(m, k), "y": gen(cat, k*n, rng).reshape(k, n)}
    if kind == "cv":
        ci, hw = dims
        return {"x": gen(cat, ci*hw[0]*hw[1], rng).reshape(ci, *hw)}
    m, k = dims
    return {"x": gen(cat, m*k, rng).reshape(m, k)}

def all_cases():
    for name, kind, dims in MODELS:
        for cat in CATS:
            yield name, cat, "mm", dims
    for name, sh, hw in CONVS:
        for cat in ["near", "tiny", "half", "over", "bits", "spec"]:
            yield f"{name}_{cat}", cat, "cv", (sh[1], hw)
    for name, sh, m in LINS:
        for cat in ["near", "tiny", "over", "bits"]:
            yield f"{name}_{cat}", cat, "ln", (m, sh[1])

def terms(name, kind, dims, inp):
    x = inp["x"]
    if kind == "mm":
        y = inp["y"]; m, k, n = dims
        a = np.repeat(x.T[:, :, None], n, axis=2).reshape(k, m*n)
        b = np.repeat(y[:, None, :], m, axis=1).reshape(k, m*n)
        return a, b
    base, cat = name.rsplit("_", 1)
    w = weights(base, cat)
    if kind == "cv":
        co, ci, kh, kw = w.shape
        H, Wd = x.shape[1] - kh + 1, x.shape[2] - kw + 1
        a, b = [], []
        for c in range(ci):            # input channel by input channel
            for u in range(kh):
                for v in range(kw):
                    a.append(np.broadcast_to(x[c, u:u+H, v:v+Wd], (co, H, Wd)).reshape(-1))
                    b.append(np.broadcast_to(w[:, c, u, v][:, None, None], (co, H, Wd)).reshape(-1))
        return np.array(a), np.array(b)
    n, k = w.shape; m = x.shape[0]
    a = np.repeat(x.T[:, :, None], n, axis=2).reshape(k, m*n)
    b = np.repeat(w.T[:, None, :], m, axis=1).reshape(k, m*n)
    return a, b

def path(name, cat, kind):
    return f"{W}/m/a_{name}{'_' + cat if kind == 'mm' and False else ''}.mlmodelc"

if step == "build":
    import coremltools as ct
    sys.argv = ["models.py", W]
    g = {"__name__": "m"}
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.py")).read(), "models.py", "exec"), g)
    for name, kind, (m, k, n) in MODELS:
        g["matmul"](f"a_{name}", m, k, n)
    for name, sh, hw in CONVS:
        for cat in ["near", "tiny", "half", "over", "bits", "spec"]:
            g["conv"](f"a_{name}_{cat}", weights(name, cat), hw)
    for name, sh, m in LINS:
        for cat in ["near", "tiny", "over", "bits"]:
            g["linear"](f"a_{name}_{cat}", weights(name, cat), m)

if step == "run":
    for name, cat, kind, dims in all_cases():
        out = f"{A}/{name}.{cat}.out"
        sets = [inputs(name, cat, s, kind, dims) for s in range(NSET)]
        args = []
        for key in sets[0]:
            f = f"{A}/{name}.{cat}.{key}"
            np.concatenate([s[key].reshape(-1) for s in sets]).tofile(f)
            args.append(f"{key}={f}")
        r = subprocess.run([f"{W}/drv", "run", path(name, cat, kind), str(NSET), out] + args,
                           capture_output=True, text=True, timeout=100)
        print(name, cat, r.stdout.strip(), r.stderr.strip()[-200:], flush=True)

if step == "cmp":
    tot = bad = 0; percat = {}
    alts = {"claim": {}, "no_drop": dict(drop=False), "ties_even_product": dict(ties_even=True),
            "ties_even_total": dict(total_even=True), "no_special": dict(special=False),
            "not_sticky": dict(sticky=False)}
    altbad = {k: 0 for k in alts}
    slow_n = slow_bad = zsign = 0
    feats = {"overflow_inf": 0, "special_zero": 0, "subnormal_out": 0}
    mism = []
    rng = np.random.default_rng(77)
    for name, cat, kind, dims in all_cases():
        outf = f"{A}/{name}.{cat}.out"
        if not os.path.exists(outf):
            print("missing", name, cat); continue
        got = np.fromfile(outf, dtype=F)
        got = got.reshape(NSET, -1)
        for s in range(NSET):
            a, b = terms(name, kind, dims, inputs(name, cat, s, kind, dims))
            g = got[s]
            assert a.shape[1] == g.size, (name, a.shape, g.size)
            for an, kw in alts.items():
                pred = P.predict(a, b, **kw)
                diff = pred.view(np.uint16) != g.view(np.uint16)
                z = diff & (pred == 0) & (g == 0)
                diff &= ~z
                altbad[an] += int(diff.sum())
                if an == "claim":
                    zsign += int(z.sum()); tot += g.size; bad += int(diff.sum())
                    c = percat.setdefault((name.split("_")[0], cat), [0, 0])
                    c[0] += g.size; c[1] += int(diff.sum())
                    feats["overflow_inf"] += int(np.isinf(pred).sum())
                    feats["special_zero"] += int(((pred == 0) & (P.predict(a, b, special=False) != 0)).sum())
                    feats["subnormal_out"] += int(((pred != 0) & (np.abs(pred) < 2.0**-14)).sum())
                    for i in np.flatnonzero(diff)[:2]:
                        if len(mism) < 60:
                            mism.append(dict(model=name, cat=cat, set=s, index=int(i), pred=float(pred[i]), got=float(g[i])))
                    idx = rng.choice(g.size, min(g.size, 60), replace=False)
                    for i in idx:
                        v = P.slow_one(a[:, i], b[:, i])
                        slow_n += 1
                        slow_bad += int(np.float16(v).view(np.uint16) != pred[i:i+1].view(np.uint16)[0])
    for k, v in percat.items():
        print(f"{k[0]:6s} {k[1]:6s} outputs={v[0]:7d} mismatches={v[1]}")
    print("TOTAL outputs", tot, "mismatches", bad, "zero-sign-only differences", zsign)
    print("alternative rules, mismatches:", altbad)
    print("outputs exercising:", feats)
    print("second checker (Fraction) sample", slow_n, "disagreements with fast predictor", slow_bad)
    for m in mism:
        print("MISMATCH", json.dumps(m))
