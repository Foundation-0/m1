"""ane_clock.py <part> <c> <h> <w> <k> <seed> : how fast is the Neural Engine's clock, and what moves it?
The model is a chain of k x k convolutions with c channels on an h x w picture. It must fit in the engine's own memory.
Parts:  peak   time per added layer once the clock is up
        steps  does the engine's speed move along the firmware's table of six clock speeds?
        pace   the same request sent back to back, or once every so often
        long   isolated requests of growing length
        near   paced requests while other parts of the chip are busy (needs bin/load)
        width  does the time per layer go up smoothly with the number of channels, or in groups? (c picks one of two channel lists, 1 or 2)
        queue  how soon full speed comes with one request in flight, and with two
Writes data/ane_clock_<part>_<seed>.json."""
import json, random, subprocess, sys, time
import numpy as np
from ane_lib import Engine, chain, core

part, (c, h, w, k, seed) = sys.argv[1], map(int, sys.argv[2:7])
TABLE = [300, 540, 780, 1020, 1260, 1500]                    # voltage-states8 in notes/vf_tables.txt, MHz
CYCLES = c * c * h * w * k * k / 4096                        # per layer, if 16 cores each do 256 multiply-adds a cycle
rng = random.Random(seed); eng = Engine(); start = time.time(); out = dict(part=part, shape=[c, h, w, k], seed=seed)
model = lambda layers: eng.load(chain(c, h, w, layers, k, seed))[0]
print(f'{part}: ' + (f'channel list {c}' if part == 'width' else f'{c} channels, {h}x{w}') + f', kernel {k}, seed {seed}' + ('' if part == 'width' else f'. One layer is {CYCLES * 4096 / 1e6:.0f} million multiply-adds, {CYCLES:.0f} cycles at 4096 a cycle'))

if part == 'peak':
    L = (4, 8, 16, 32); ms = {n: model(n) for n in L}; best = {n: [] for n in L}
    for _ in range(5):
        for n in rng.sample(L, len(L)): best[n].append(eng.hot(ms[n], 100, 700)['med_us'])
    t = np.array([min(best[n]) for n in L]); s, b = np.polyfit(L, t, 1)
    out.update(layers=L, us=t.tolist(), slope=s, fixed=b)
    print('best round, us by layers:', ', '.join(f'{n}: {v:.0f}' for n, v in zip(L, t))); print(f'each layer adds {s:.1f} us, fixed cost {b:.0f} us, {CYCLES * 4096 / s / 1e6:.2f} trillion multiply-adds a second, {100 * CYCLES / s / 1500:.1f}% of 4096 a cycle at 1500 MHz')

if part == 'steps':
    # Three requests stay queued, so the time between completions is the engine's own: a fixed cost plus cycles / clock.
    # The cycles are known beforehand (multiply-adds / 4096). The fixed cost is mostly memory, so one busy processor core holds
    # the memory at its top speed. That leaves one unknown per model, and the clock table has to explain every cluster of times.
    tests = [('4 layers', chain(c, h, w, 4, k, seed), 4), ('6 layers', chain(c, h, w, 6, k, seed), 6), ('6 layers, tiny input and output', core(c, h, w, 6, k, seed), 6)]; data = {}
    for name, path, layers in tests:
        m = eng.load(path)[0]; eng.run(m, 5); eng.clear(); busy = subprocess.Popen(['bin/load', 'int', '60', '1'], stdout=subprocess.DEVNULL); time.sleep(.3); gap = []
        for i in range(40): time.sleep(.2); d = np.diff(np.sort(eng.times(m, 18, 0, 3)[0][:, 1])); gap += list(d[1:][np.abs(d[1:] / d[:-1] - 1) < .03])   # a spacing counts if the one before agrees
        d = np.diff(np.sort(eng.times(m, 500, 0, 3)[0][:, 1])); gap += list(d[1:][np.abs(d[1:] / d[:-1] - 1) < .03][-150:]); busy.terminate(); busy.wait(); data[name] = (np.array(gap), layers * CYCLES)
    fixed = np.arange(100, 401, 5.)
    def fit(table, gap, cycles):                             # best share of spacings within 2% of a level, over the fixed cost
        lev = np.log(fixed[:, None] + cycles / np.array(table)[None]); hit = (np.abs(np.log(gap)[:, None, None] - lev[None]) < .02).any(2).mean(0); i = int(hit.argmax()); return float(hit[i]), float(fixed[i])
    r = np.random.default_rng(seed); real = {n: fit(TABLE, *d) for n, d in data.items()}; thin = {n: (r.choice(g, min(len(g), 300), False), y) for n, (g, y) in data.items()}; fake = []
    mean = lambda table: np.mean([fit(table, *d)[0] for d in thin.values()])
    while len(fake) < 1000:
        x = np.sort(np.exp(r.uniform(np.log(300), np.log(1500), 4))); x = np.r_[300, x, 1500]
        if (np.diff(np.log(x)) > .08).all(): fake.append(mean(x))
    true = mean(TABLE); p = (1 + sum(f >= true for f in fake)) / 1001; out.update(tests={n: dict(gap_us=np.round(g, 1).tolist(), cycles=y, share=real[n][0], fixed=real[n][1]) for n, (g, y) in data.items()}, p=p, share=true, fake=np.round(fake, 3).tolist())
    for n, (g, y) in data.items():
        print(f'{n}: {len(g)} steady spacings, {100 * real[n][0]:.0f}% within 2% of a table speed, fixed cost {real[n][1]:.0f} us')
        for a in TABLE: want = real[n][1] + y / a; q = g[np.abs(np.log(g / want)) < .04]; print(f'   {a:5d} MHz should take {want:5.0f} us' + (f': {len(q):4d} there, middle {np.median(q):5.0f} us ({100 * (np.median(q) / want - 1):+.1f}%)' if len(q) > 5 else ': not visited'))
    print(f'all three models: {100 * true:.0f}% within 2%. 1000 made-up tables with the same ends: median {100 * np.median(fake):.0f}%, best {100 * max(fake):.0f}%, chance p = {p:.3f}')

if part == 'width':
    # c x c channels. The picture shrinks as the channels grow, so that each layer's data stays the same size (0.87 MiB).
    C = [16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128] if c == 1 else [16, 28, 32, 36, 44, 52, 60, 64, 72, 88, 96]; size = {x: 3584 // x for x in C}; L = {x: (8, 24) if x < 40 else (4, 12) for x in C}; keys = [(x, n) for x in C for n in L[x]]; best = {q: 1e9 for q in keys}
    ms = {(x, n): eng.load(chain(x, size[x], 128, n, k, seed))[0] for x, n in keys}
    for _ in range(3):
        for q in rng.sample(keys, len(keys)): best[q] = min(best[q], eng.hot(ms[q], 60, 500)['med_us'])
    ideal = np.array([x * x * size[x] * 128 * k * k / 4096 / 1500 for x in C]); t = np.array([(best[x, L[x][1]] - best[x, L[x][0]]) / (L[x][1] - L[x][0]) for x in C]); C = np.array(C); up = lambda g: -(-C // g) * g
    rules = {'smooth': C / C, 'groups of 16': C / up(16), 'groups of 32, or one of 16': np.where(C <= 16, 1, C / up(32)), 'groups of 64': C / up(64)}; busy = ideal / t; miss = {n: float(np.max(np.abs(busy / v / np.median(busy / v) - 1))) for n, v in rules.items()}
    out.update(channels=C.tolist(), us=t.tolist(), busy=busy.tolist(), miss=miss); print('  channels  picture   us per layer  multipliers busy, at 1500 MHz')
    for x, y, z in zip(C, t, busy): print(f'  {x:8d}  {size[x]:3d}x128 {y:13.1f} {100 * z:9.0f}%')
    print('worst miss of each rule for the busy share, after scaling:', ', '.join(f'{n} {100 * v:.0f}%' for n, v in miss.items()))

if part == 'pace':
    m = model(8); rows = {}
    for every in rng.sample([0, 2, 5, 10, 20, 33, 100], 7):
        eng.clear(); time.sleep(.6)
        if every == 0: r = eng.hot(m, 200, 1500)
        else: r = eng.run(m, max(20, int(2500 / max(every, 8))), f'p{every * 1000}')
        rows[every] = r['med_us']
    out['rows'] = rows
    for every in sorted(rows): print(f"  {'back to back' if every == 0 else f'one every {every} ms':18s} {rows[every]:7.0f} us each, {rows[every] / rows[0]:.1f} times the back-to-back figure")

if part == 'long':
    L = [2, 4, 8, 12, 16, 24, 32, 48, 64, 96]; ms = {n: model(n) for n in L}; [eng.run(m, 2) for m in ms.values()]; got = {n: [] for n in L}
    eng.clear()
    for n in rng.sample(L * 7, 7 * len(L)): time.sleep(.2); got[n].append(eng.run(ms[n], 1)['med_us'])
    y = np.array([np.median(got[n]) for n in L]); slow = CYCLES / 300 / .93; out.update(layers=L, us=y.tolist())
    print('  layers  median us   us per added layer (at 300 MHz it would be about %.0f, at 1500 about %.0f)' % (slow, slow / 5))
    for i, n in enumerate(L): print(f'  {n:5d} {y[i]:10.0f}' + (f'   {(y[i] - y[i - 1]) / (n - L[i - 1]):8.0f}' if i else ''))

if part == 'near':
    m = model(8); eng.run(m, 5); conds = {'nothing': None, 'one core busy': 'int 9 1', 'graphics busy': 'gpu 9 1'}; got = {a: [] for a in conds}
    for _ in range(5):
        for a in rng.sample(list(conds), 3):
            q = subprocess.Popen(['bin/load', *conds[a].split()], stdout=subprocess.DEVNULL) if conds[a] else None
            eng.clear(); time.sleep(.3); got[a].append(eng.run(m, 60, 'p20000')['med_us'])
            if q: q.terminate(); q.wait()                    # our own load, started two lines up
            time.sleep(.3)
    out['rows'] = got
    for a, v in got.items(): print(f'  one request every 20 ms, {a:14s} {np.median(v):7.0f} us (five rounds: {np.round(sorted(v)).astype(int).tolist()})')

if part == 'queue':
    out['rows'] = {}
    for n in (12,):
        m = model(n); eng.run(m, 5); top = {th: np.median(np.diff(np.sort(eng.times(m, 2800 // n, 0, th)[0][:, 1]))[-300 // n:]) for th in (1, 2)}; got = {1: [], 2: []}
        for _ in range(10):
            for th in rng.sample([1, 2], 2):
                eng.clear(); time.sleep(.2); e = np.sort(eng.times(m, 3600 // n // th, 0, th)[0][:, 1]); ok = np.convolve(np.diff(e) < 1.25 * top[th], np.ones(4), 'valid') == 4
                got[th].append(float(e[1:][ok.argmax()] / 1e3) if ok.any() else float(e[-1] / 1e3))
        out['rows'][n] = got
        for th, v in got.items(): print(f'  {n:2d} layers, {th} in flight: within 25% of full speed after {np.median(v):5.0f} ms (10 tries: {np.round(sorted(v)).astype(int).tolist()})')
        print(f'  {n:2d} layers: two in flight were quicker in {sum(b < a for a, b in zip(got[1], got[2]))} of 10 pairs')

json.dump(out, open(f'data/ane_clock_{part}_{seed}.json', 'w')); eng.close(); print(f'{time.time() - start:.0f} s', file=sys.stderr)
