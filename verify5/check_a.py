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
    elif cat == "limit":           # products and totals that hit the limit exactly, or miss by one step
        v = np.array([256, 128, 255.875, 181, 64, 512, 1, 2.0**-8, 2.0**-9, 0], np.float64)
        x = sign() * v[rng.choice(len(v), n, p=[.14,.14,.06,.04,.08,.04,.04,.08,.08,.30])]
    elif cat == "mid":             # totals large enough that the last rounding drops bits
        x = sign() * mant() * 2.0 ** rng.integers(-3, 4, n)
    return x.astype(F)

CATS = ["near", "tiny", "edge", "half", "bits", "over", "swing", "spec", "mid"]
NSET = 2
PICK = 4000   # outputs compared per set, chosen at random
# sizes are large because Core ML puts small operations on the processor
MODELS = [("mm128", "mm", (64, 128, 512, 512)), ("mm256", "mm", (64, 256, 512, 512)),
          ("mm320", "mm", (64, 320, 512, 512)), ("mm200", "mm", (64, 200, 512, 512))]
CONVS = [("cv1", (64, 48, 1, 1), (128, 512)), ("cv3", (32, 6, 3, 3), (258, 514)), ("cvw", (32, 300, 1, 1), (64, 128))]
LINS = [("ln", (1024, 512), 1024)]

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
        c, k, m, n = dims
        return {"x": gen(cat, c*k*m, rng).reshape(c, k, m), "y": gen(cat, c*k*n, rng).reshape(c, k, n)}
    if kind == "cv":
        ci, hw = dims
        return {"x": gen(cat, ci*hw[0]*hw[1], rng).reshape(ci, *hw)}
    m, k = dims
    return {"x": gen(cat, m*k, rng).reshape(m, k)}

def all_cases():
    for name, kind, dims in MODELS:
        for cat in CATS:
            yield name, cat, "mm", dims
        if name == "mm128":
            yield name, "limit", "mm", dims
    for name, sh, hw in CONVS:
        for cat in ["near", "tiny", "half", "over", "bits", "spec"]:
            yield f"{name}_{cat}", cat, "cv", (sh[1], hw)
    for name, sh, m in LINS:
        for cat in ["near", "tiny", "over", "bits"]:
            yield f"{name}_{cat}", cat, "ln", (m, sh[1])

def outshape(name, kind, dims):
    if kind == "mm":
        c, k, m, n = dims; return (c, m, n)
    base, cat = name.rsplit("_", 1)
    w = weights(base, cat)
    if kind == "cv":
        hw = dims[1]; return (w.shape[0], hw[0]-w.shape[2]+1, hw[1]-w.shape[3]+1)
    return (dims[0], w.shape[0])

def terms(name, kind, dims, inp, idx):
    """(terms, len(idx)) operand arrays for the chosen output positions, in summation order."""
    x = inp["x"]
    u3 = np.unravel_index(idx, outshape(name, kind, dims))
    if kind == "mm":
        c, m, n = u3
        return x[c, :, m].T, inp["y"][c, :, n].T
    base, cat = name.rsplit("_", 1)
    w = weights(base, cat)
    if kind == "cv":
        o, i, j = u3
        co, ci, kh, kw = w.shape
        a, b = [], []
        for c in range(ci):            # input channel by input channel
            for u in range(kh):
                for v in range(kw):
                    a.append(x[c, i+u, j+v]); b.append(w[o, c, u, v])
        return np.array(a), np.array(b)
    m, n = u3
    return x[m, :].T, w[n, :].T

def path(name, cat, kind):
    return f"{W}/m/a_{name}{'_' + cat if kind == 'mm' and False else ''}.mlmodelc"

if step == "build":
    import coremltools as ct
    sys.argv = ["models.py", W]
    g = {"__name__": "m"}
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.py")).read(), "models.py", "exec"), g)
    from coremltools.converters.mil import Builder as mb
    for name, kind, (c, k, m, n) in MODELS:
        @mb.program(input_specs=g["spec"]((1, c, k, m), (1, c, k, n)), opset_version=g["T"])
        def f(x, y):
            return mb.matmul(x=x, y=y, transpose_x=True, name="z")
        g["save"](f"a_{name}", f)
    for name, sh, hw in CONVS:
        for cat in ["near", "tiny", "half", "over", "bits", "spec"]:
            g["conv"](f"a_{name}_{cat}", weights(name, cat), hw)
    for name, sh, m in LINS:
        for cat in ["near", "tiny", "over", "bits"]:
            g["linear"](f"a_{name}_{cat}", weights(name, cat), m)

if step == "run":
    for name, cat, kind, dims in all_cases():
        if len(sys.argv) > 3 and not name.startswith(sys.argv[3]):
            continue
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
            full = got[s]
            assert full.size == int(np.prod(outshape(name, kind, dims))), (name, full.size)
            where = np.sort(np.random.default_rng(hash_(f"{name}/{cat}/{s}/pick")).choice(full.size, min(PICK, full.size), replace=False))
            a, b = terms(name, kind, dims, inputs(name, cat, s, kind, dims), where)
            g = full[where]
            orders = {"reverse_order": (a[::-1], b[::-1])}
            if name.startswith("cv3"):
                k3 = lambda t: t.reshape(6, 3, 3, -1).transpose(1, 2, 0, 3).reshape(54, -1)
                orders["position_first_order"] = (k3(a), k3(b))
            for on, (oa, ob) in orders.items():
                pr = P.predict(oa, ob)
                d = (pr.view(np.uint16) != g.view(np.uint16)) & ~((pr == 0) & (g == 0))
                altbad[on] = altbad.get(on, 0) + int(d.sum())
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
                            mism.append(dict(model=name, cat=cat, set=s, index=int(where[i]), pred=float(pred[i]), got=float(g[i])))
                    idx = rng.choice(g.size, min(g.size, 25), replace=False)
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
