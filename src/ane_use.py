"""ane_use.py <part> <seed> : what a program meets when it runs a model on the Neural Engine through Core ML.
Parts:  ops      which operations run on the engine, and which send the model back to the processor?
        detour   what does one trip to the processor and back cost?
        share    two programs, or several threads, on one engine
        load     how long does a model take to load?
        nets     whole networks on the engine, the graphics processor and the processor
Writes data/ane_use_<part>_<seed>.json."""
import json, random, shutil, sys, threading, time
import numpy as np
from ane_lib import WORK, Engine, chain, make, weights

part, seed = sys.argv[1], int(sys.argv[2]); eng = Engine(); rng = random.Random(seed); start = time.time(); out = dict(part=part, seed=seed); F = np.float16
name = lambda s: ''.join(ch if ch.isalnum() else '_' for ch in s)

if part == 'ops':
    c, h, w = 64, 128, 128; full = (1, c, h, w)
    one = lambda op, **k: lambda mb, x: getattr(mb, op)(x=x, **k)
    scale = lambda op, **k: lambda mb, x: mb.mul(x=x, y=getattr(mb, op)(x=x, keep_dims=True, **k))
    conv = lambda k, groups=1, **kw: lambda mb, x: mb.conv(x=x, weight=weights(c, c // groups, k, k, seed=seed), groups=groups, pad_type='same', **kw)
    tests = {n: one(n) for n in 'relu silu sigmoid tanh softplus erf exp exp2 log sqrt rsqrt inverse square abs sin cos tan asin atan sinh round floor ceil sign'.split()}
    tests.update({'gelu': one('gelu', mode='EXACT'), 'softmax': one('softmax', axis=1), 'layer_norm': one('layer_norm', axes=[1], epsilon=F(1e-5)), 'instance_norm': one('instance_norm'),
        'batch_norm': one('batch_norm', mean=np.zeros(c, F), variance=np.ones(c, F)), 'l2_norm': one('l2_norm', epsilon=F(1e-5)), 'avg_pool': one('avg_pool', kernel_sizes=[2, 2], strides=[1, 1], pad_type='same'), 'max_pool': one('max_pool', kernel_sizes=[3, 3], strides=[1, 1], pad_type='same'),
        'reduce_sum': scale('reduce_sum', axes=[1]), 'reduce_max': scale('reduce_max', axes=[2, 3]), 'reduce_prod': scale('reduce_prod', axes=[1]), 'cumsum': one('cumsum', axis=1), 'argmax': lambda mb, x: mb.mul(x=x, y=mb.cast(x=mb.reduce_argmax(x=x, axis=1, keep_dims=True), dtype='fp16')),
        'argsort': lambda mb, x: mb.cast(x=mb.argsort(x=x, axis=1), dtype='fp16'), 'topk': lambda mb, x: mb.tile(x=mb.topk(x=x, k=8, axis=1)[0], reps=[1, 8, 1, 1]), 'gather': one('gather', indices=np.arange(c - 1, -1, -1, dtype=np.int32), axis=1),
        'gather_along_axis': one('gather_along_axis', indices=np.zeros(full, np.int32), axis=1), 'band_part': one('band_part', lower=-1, upper=0), 'mod': one('mod', y=F(1)), 'pow': lambda mb, x: mb.pow(x=mb.abs(x=x), y=F(1.5)), 'real_div': lambda mb, x: mb.real_div(x=x, y=mb.add(x=mb.abs(x=x), y=F(1))),
        'maximum': one('maximum', y=F(0)), 'select': lambda mb, x: mb.select(cond=mb.greater(x=x, y=F(0)), a=x, b=mb.mul(x=x, y=F(.5))), 'transpose': one('transpose', perm=[0, 1, 3, 2]), 'reshape': lambda mb, x: mb.reshape(x=mb.reshape(x=x, shape=[1, 8, 8 * h, w]), shape=list(full)),
        'slice and concat': lambda mb, x: mb.concat(values=[mb.slice_by_index(x=x, begin=[0, 32, 0, 0], end=[1, 64, h, w]), mb.slice_by_index(x=x, begin=[0, 0, 0, 0], end=[1, 32, h, w])], axis=1), 'pixel_shuffle': lambda mb, x: mb.pixel_unshuffle(x=mb.pixel_shuffle(x=x, upscale_factor=2), downscale_factor=np.uint32(2)),
        'upsample_bilinear': lambda mb, x: mb.avg_pool(x=mb.upsample_bilinear(x=x, scale_factor_height=2., scale_factor_width=2.), kernel_sizes=[2, 2], strides=[2, 2], pad_type='valid'), 'matmul': lambda mb, x: mb.matmul(x=x, y=x), 'attention': lambda mb, x: mb.scaled_dot_product_attention(query=x, key=x, value=x),
        'conv dilation 4': conv(3, dilations=[4, 4]), 'conv groups 4': conv(3, 4), **{f'conv {k}x{k}': conv(k) for k in (3, 11, 13, 14, 15, 17)}, **{f'conv {k}x{k}, one channel each': conv(k, c) for k in (3, 13, 14, 15, 17)}})
    rows = {}
    for n, f in tests.items():
        outer = lambda mb, x, i: mb.conv(x=x, weight=weights(c, c, 3, 3, seed=seed + i), pad_type='same')
        try: m = eng.load(make(f'op_{name(n)}_{seed}', [full], lambda mb, x: outer(mb, outer(mb, f(mb, outer(mb, outer(mb, x, 1), 2)), 3), 4)))[0]
        except Exception as x: rows[n] = 'not built: ' + str(x).replace('\n', ' ')[-90:]; continue
        inner = [q for q in eng.plan(m) if q[0].split('.')[-1] not in ('const', 'conv')]; plan = eng.plan(m); away = sorted({q[0].split('.')[-1] for q in plan if q[1] not in ('ne', 'none')}); eng.split(m, 4); r = eng.run(m, 10); eng.drop(m)
        rows[n] = ('engine' if not away else 'processor: ' + ', '.join(away)) if r['interrupts'] > 10 else 'whole model left the engine'
    out['rows'] = rows; yes = [n for n, v in rows.items() if v == 'engine']
    print(f'{len(rows)} operations, each between four 3x3 convolutions on a {c}x{h}x{w} picture'); print(f'on the engine ({len(yes)}):', ', '.join(yes))
    for n, v in rows.items():
        if v != 'engine': print(f'  {n:28s} {v}')

if part == 'detour':
    # sigmoid runs on the engine and sin does not. Both see only 64 numbers, so the difference is the trip.
    def body(fn, k):
        def b(mb, x):
            for i in range(k): x = mb.conv(x=x, weight=weights(64, 64, 3, 3, seed=seed + i), pad_type='same'); x = mb.mul(x=x, y=mb.add(x=getattr(mb, fn)(x=mb.reduce_mean(x=x, axes=[2, 3], keep_dims=True)), y=F(1)))
            return mb.conv(x=x, weight=weights(64, 64, 3, 3, seed=seed + 99), pad_type='same')
        return b
    ms = {}; got = {}; K = (1, 2, 4, 8, 16)
    for k in K:
        for fn in ('sigmoid', 'sin'):
            m = ms[k, fn] = eng.load(make(f'trip_{fn}_{k}_{seed}', [(1, 64, 128, 128)], body(fn, k)))[0]; eng.split(m, k + 1); got[k, fn] = []
            assert sum(q[1] == 'cpu' for q in eng.plan(m) if q[0].split('.')[-1] == 'sin') == (k if fn == 'sin' else 0), 'unexpected plan'
    for _ in range(5):
        for q in rng.sample(list(ms), len(ms)): got[q].append(eng.hot(ms[q], 80, 600)['med_us'])
    rows = [dict(trips=k, stay=got[k, 'sigmoid'], leave=got[k, 'sin']) for k in K]; out['rows'] = rows
    print('five rounds each. The best round shows the engine at full speed. A round counts as slow if it takes over 1.5 times the best')
    for r in rows: a, b = min(r['stay']), min(r['leave']); r['each'] = (b - a) / r['trips']; print(f"  {r['trips']:2d} trips: best {a:5.0f} us without, {b:5.0f} us with, {r['each']:4.0f} us each. Slow rounds: {sum(v > 1.5 * a for v in r['stay'])} without, {sum(v > 1.5 * b for v in r['leave'])} with (worst {max(r['leave']):.0f} us)")
    print(f"  middle value per trip: {np.median([r['each'] for r in rows]):.0f} us")

if part == 'share':
    m = eng.load(chain(64, 64, 64, 8, 7, seed))[0]; rate = {t: [] for t in (1, 2, 4, 8)}
    for _ in range(3):
        for t in rng.sample(list(rate), 4): r = eng.hot(m, 480 // t, 600, t); rate[t].append(r['n'] / r['wall_us'] * 1e6)
    print('requests a second with 1, 2, 4 and 8 threads (middle of 3):', [round(float(np.median(v))) for v in rate.values()]); out['rate'] = rate
    other = Engine(); long = other.load(chain(64, 64, 64, 128, 7, seed))[0]; short = eng.load(chain(64, 64, 64, 2, 7, seed))[0]; other.run(long, 3); eng.run(short, 5); got = {}
    cases = [('ui', 'ui'), ('utility', 'ui'), ('bg', 'ui'), ('ui', 'bg')]
    for a, b in rng.sample(cases * 3, 12):
        other.ask('qos', a); eng.ask('qos', b); keep = {}; th = threading.Thread(target=lambda: keep.update(other.ask('run', long, 45, 0, 2))); th.start(); time.sleep(.5)
        r = eng.ask('run', short, 25, 'p20000', 1); th.join(); got.setdefault(f'{a}/{b}', []).append((r['med_us'] / 1e3, keep['med_us'] / 2e3)); time.sleep(.1)
    r = eng.run(short, 40, 'p20000'); print(f"a short request every 20 ms with the engine to itself: {r['med_us'] / 1e3:.1f} ms"); out.update(alone=r['med_us'] / 1e3, got=got)
    print('the same while another program keeps long requests queued. Time in ms, three runs each:')
    for a, b in cases: v = got[f'{a}/{b}']; print(f'  long at {a:8s} short at {b:3s}: short takes {sorted(round(q[0], 1) for q in v)}, each long request takes {sorted(round(q[1], 1) for q in v)}')
    other.close(False)

if part == 'load':
    rows = []; tag = f'_{int(time.time())}'                   # a new name each time, since macOS keeps what it has prepared before
    for c, L, k in ((64, 4, 3), (256, 4, 3), (256, 16, 3), (512, 16, 3), (1024, 32, 1)):
        p = chain(c, 32, 32, L, k, seed, tag=tag); mb = L * c * c * k * k * 2 / 1e6; first = eng.load(p); again = eng.load(p); g = Engine(); other = g.load(p); g.close(False); copy = p.replace(tag, tag + 'b'); shutil.copytree(p, copy); moved = eng.load(copy); cpu = eng.load(p, 'cpu')
        rows.append(dict(mb=mb, first=first[1], again=again[1], other=other[1], moved=moved[1], cpu=cpu[1])); [eng.drop(q[0]) for q in (first, again, moved, cpu)]
        print(f'  {mb:5.1f} MB of weights: first load {first[1]:4.0f} ms, again {again[1]:3.0f}, in a new program {other[1]:3.0f}, a copy in another place {moved[1]:4.0f}, for the processor {cpu[1]:3.0f}', flush=True); shutil.rmtree(copy)
    out['rows'] = rows; s, b = np.polyfit([r['mb'] for r in rows], [r['first'] for r in rows], 1); print(f'  first load: about {b:.0f} ms plus {s:.1f} ms for each MB')

if part == 'nets':
    def resnet(mb, x):
        n = [seed]
        def cv(x, i, o, k, s=1): n[0] += 1; return mb.conv(x=x, weight=weights(o, i, k, k, seed=n[0]), bias=np.zeros(o, F), strides=[s, s], pad_type='same')
        x = mb.max_pool(x=mb.relu(x=cv(x, 3, 64, 7, 2)), kernel_sizes=[3, 3], strides=[2, 2], pad_type='same'); c = 64
        for i, blocks in enumerate((3, 4, 6, 3)):
            w = 64 * 2 ** i
            for j in range(blocks): s = 2 if j == 0 and i else 1; y = cv(mb.relu(x=cv(mb.relu(x=cv(x, c, w, 1)), w, w, 3, s)), w, 4 * w, 1); z = x if c == 4 * w and s == 1 else cv(x, c, 4 * w, 1, s); x = mb.relu(x=mb.mul(x=mb.add(x=y, y=z), y=F(.7))); c = 4 * w
        return cv(mb.reduce_mean(x=x, axes=[2, 3], keep_dims=True), c, 1000, 1)
    def text(seq, style, d=512, layers=6, heads=8):
        """Six transformer layers. 'conv' follows Apple's advice for the engine: shape (1, d, 1, seq) and 1x1 convolutions. 'linear' is the usual form."""
        z = d // heads
        def b(mb, x):
            n = [seed + 1000]; cs = style == 'conv'
            def dense(x, i, o): n[0] += 1; W = weights(o, i, seed=n[0]); return mb.conv(x=x, weight=W[:, :, None, None], pad_type='valid') if cs else mb.linear(x=x, weight=W)
            norm = lambda x: mb.layer_norm(x=x, axes=[1 if cs else -1], epsilon=F(1e-5))
            for _ in range(layers):
                t = norm(x); q, k, v = [mb.reshape(x=y, shape=[1, heads, z, seq]) if cs else mb.transpose(x=mb.reshape(x=y, shape=[1, seq, heads, z]), perm=[0, 2, 1, 3]) for y in (dense(t, d, d) for _ in range(3))]
                a = mb.softmax(x=mb.mul(x=mb.matmul(x=q, y=k, transpose_x=cs, transpose_y=not cs), y=F(z ** -.5)), axis=-1)
                y = mb.reshape(x=mb.matmul(x=v, y=a, transpose_y=True), shape=[1, d, 1, seq]) if cs else mb.reshape(x=mb.transpose(x=mb.matmul(x=a, y=v), perm=[0, 2, 1, 3]), shape=[1, seq, d])
                x = mb.add(x=x, y=dense(y, d, d)); x = mb.add(x=x, y=dense(mb.gelu(x=dense(norm(x), d, 4 * d), mode='EXACT'), 4 * d, d))
            return x
        return make(f'text_{style}_{seq}_{seed}', [(1, d, 1, seq) if style == 'conv' else (1, seq, d)], b)
    paths = {'ResNet-50, one 224x224 picture': make(f'resnet_{seed}', [(1, 3, 224, 224)], resnet)}
    for seq in (128, 512): paths[f'text, {seq} words, convolutions'] = text(seq, 'conv'); paths[f'text, {seq} words, linear'] = text(seq, 'linear')
    rows = {}; ms = {}
    for n, p in paths.items():
        for u in ('ne', 'gpu', 'cpu'): m = ms[n, u] = eng.load(p, u)[0]; q = [v[1] for v in eng.plan(m) if v[1] != 'none']; rows.setdefault(n, {})[u] = dict(hot=[], paced=[], share=q.count(u) / len(q))
    for _ in range(3):
        for n, u in rng.sample(list(ms), len(ms)): rows[n][u]['hot'].append(eng.hot(ms[n, u], 40, 700)['med_us'] / 1e3)
    for n, u in rng.sample(list(ms), len(ms)): time.sleep(.2); rows[n][u]['paced'].append(eng.run(ms[n, u], 25, 'p33333')['med_us'] / 1e3)
    out['rows'] = rows; print('time per request in ms. Back to back: best of three rounds, and the middle one. Then sent 30 times a second')
    for n in rows: print(f'  {n:34s}' + ' | '.join(f"{a} {min(v['hot']):5.2f} ({np.median(v['hot']):5.2f}), {v['paced'][0]:5.2f}" + ('' if v['share'] == 1 else f" ({100 * v['share']:.0f}% of steps there)") for a, v in (('engine', rows[n]['ne']), ('graphics', rows[n]['gpu']), ('processor', rows[n]['cpu']))))

json.dump(out, open(f'data/ane_use_{part}_{seed}.json', 'w')); eng.close(False); print(f'{time.time() - start:.0f} s', file=sys.stderr)
