"""ane_memory.py <part> <seed> : what goes in and out of the Neural Engine's own memory?
Bytes come from the system's counters (IOReport, AMC Stats, ANE0 RD and WR), which include the shared cache.
Parts:  limit    how large can the data between two layers grow before the engine sends it out?
        packed   how much does squeezing the weights save, in bytes read and in time?
        size     does the saving in time depend on how much there is to read?
Writes data/ane_memory_<part>_<seed>.json."""
import json, random, sys, time
import numpy as np
from ane_lib import Engine, chain, make, weights

part, seed = sys.argv[1], int(sys.argv[2]); eng = Engine(); rng = random.Random(seed); start = time.time(); out = dict(part=part, seed=seed)

if part == 'limit':
    # Six layers, so five pieces of data between layers. Count how many of them are written out per request.
    L = 6; rows = []; known = {}
    def spilled(c, h, w):
        if (c, h, w) not in known:
            m = eng.load(chain(c, h, w, L, 3, seed))[0]; eng.run(m, 3); r = eng.run(m, 24)
            assert eng.units(m) == {'ne'} and r['interrupts'] > 24, 'not on the engine'
            known[c, h, w] = r['ANE0 WR'] / 24 / (c * h * w * 2) - 1; eng.drop(m)          # minus the output itself
        return known[c, h, w]
    def edge(c, w, lo, hi, level):                           # the height where the count passes level
        lo, hi = (int(v * 2 ** 20 / (2 * c * w)) for v in (lo, hi)); assert spilled(c, lo, w) < level < spilled(c, hi, w), (c, w, spilled(c, lo, w), spilled(c, hi, w))
        while hi - lo > 1: mid = (lo + hi) // 2; lo, hi = (mid, hi) if spilled(c, mid, w) < level else (lo, mid)
        return lo, hi
    print('data between two layers, in MiB: largest size that stays and smallest that does not')
    for c, w in rng.sample([(96, 128), (160, 64), (48, 256), (224, 64), (112, 96), (80, 160)], 4):
        size = lambda h: 2 * c * w * h / 2 ** 20; a = edge(c, w, .6, 1.4, 1.); b = edge(c, w, 1.4, 2.6, 3.7)
        rows.append(dict(c=c, w=w, some=[size(a[0]), size(a[1])], all=[size(b[0]), size(b[1])], counts=[spilled(c, a[0], w), spilled(c, a[1], w), spilled(c, b[0], w), spilled(c, b[1], w)]))
        print(f'  {c:3d} channels, width {w:3d}: every other piece goes out from {size(a[0]):.3f}-{size(a[1]):.3f}, every piece from {size(b[0]):.3f}-{size(b[1]):.3f}   (pieces out of 5: {", ".join("%.1f" % q for q in rows[-1]["counts"])})', flush=True)
    out['rows'] = rows

if part in ('packed', 'size'):
    import coremltools.optimize.coreml as cto
    quant = lambda **k: lambda m: cto.linear_quantize_weights(m, cto.OptimizationConfig(global_config=cto.OpLinearQuantizerConfig(mode='linear_symmetric', weight_threshold=0, **k)))
    table = lambda b: lambda m: cto.palettize_weights(m, cto.OptimizationConfig(global_config=cto.OpPalettizerConfig(mode='uniform', nbits=b, weight_threshold=0)))
    zeros = lambda s: lambda m: cto.prune_weights(m, cto.OptimizationConfig(global_config=cto.OpMagnitudePrunerConfig(target_sparsity=s, weight_threshold=0)))
    kinds = {'16 bit': None, '8 bit': quant(dtype='int8'), '4 bit': quant(dtype='int4'), '4 bit, blocks of 32': quant(dtype='int4', granularity='per_block', block_size=32), 'table of 256 values': table(8), 'table of 64 values': table(6),
             'table of 16 values': table(4), 'table of 4 values': table(2), 'table of 2 values': table(1), 'a quarter zeros': zeros(.25), 'half zeros': zeros(.5), 'three quarters zeros': zeros(.75), '90% zeros': zeros(.9)}

if part == 'packed':
    C, H, L = 1024, 8, 8; full = L * C * C * 2; rows = {}
    ms = {k: eng.load(chain(C, H, H, L, 1, seed, f, '_' + ''.join(ch if ch.isalnum() else '_' for ch in k)))[0] for k, f in kinds.items()}
    print(f'{L} layers, {C} channels, {H}x{H} picture, {full / 1e6:.1f} MB of 16-bit weights, run back to back')
    for k in kinds:
        if 'cpu' in eng.units(ms[k]): rows[k] = None
    for _ in range(4):                                       # keep the best round: in some the clock does not get to the top
        for k in rng.sample([q for q in kinds if q not in rows or rows[q]], len(kinds) - sum(v is None for v in rows.values())):
            r = eng.hot(ms[k], 150, 700); q = dict(read=r['ANE0 RD'] / 150 / full, us=r['med_us'], gbs=r['ANE0 RD'] / r['wall_us'] / 1e3); rows[k] = min(rows.get(k, q), q, key=lambda v: v['us'])
    out['rows'] = rows; full_us = rows['16 bit']['us']
    for k in kinds: v = rows[k]; print(f'  {k:22s}' + (f"reads {v['read']:4.2f} of the 16-bit size, {v['us']:5.0f} us, {full_us / v['us']:.2f} times as fast, {v['gbs']:4.1f} GB/s" if v else 'Core ML used the processor instead'))

if part == 'size':
    kinds = {k: kinds[k] for k in ('16 bit', '8 bit', '4 bit', 'table of 16 values', 'half zeros')}; shapes = [(512, 8), (768, 4), (512, 32), (1024, 8), (1536, 8)]; ms = {}; rows = {}
    for c, l in shapes:
        for k, f in kinds.items(): ms[c, l, k] = eng.load(chain(c, 8, 8, l, 1, seed, f, '_' + ''.join(ch if ch.isalnum() else '_' for ch in k)))[0]; assert eng.units(ms[c, l, k]) == {'ne'}, (c, l, k)
    for _ in range(10):                                      # three requests in flight: with one, these are too short to keep the clock up
        for q in rng.sample(list(ms), len(ms)): r = eng.hot(ms[q], 400, 500, 3); rows.setdefault(q, []).append((r['wall_us'] / 1200, r['ANE0 RD'] / 1200))
    from itertools import product
    mid = lambda q: float(np.median([v[0] for v in rows[q]])); wins = lambda a, b: np.mean([x[0] < y[0] for x, y in product(rows[a], rows[b])])
    print('8x8 picture, 1x1 layers, three requests in flight. Time for each request in us, middle of ten rounds.\nThen the speed against 16 bit, and how often a round beats a 16-bit round')
    for c, l in shapes:
        print(f'  {l:2d} layers of {c:4d} channels, {l * c * c * 2 / 1e6:4.1f} MB: ' + ' | '.join(f"{k} {mid((c, l, k)):.0f}" + ('' if k == '16 bit' else f", {mid((c, l, '16 bit')) / mid((c, l, k)):.2f}x, {100 * wins((c, l, k), (c, l, '16 bit')):.0f}%") for k in kinds))
    out['rows'] = [dict(channels=c, layers=l, kind=k, us=[v[0] for v in r], read=[v[1] for v in r]) for (c, l, k), r in rows.items()]

json.dump(out, open(f'data/ane_memory_{part}_{seed}.json', 'w')); eng.close(); print(f'{time.time() - start:.0f} s', file=sys.stderr)
