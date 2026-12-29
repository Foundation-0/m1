"""ane_power.py <seed> : when does the Neural Engine switch off after the last request, and what does waking it cost?
Reads the power state that the system counts for the engine (IOReport, SoC Stats, Cluster Power States, ANE0)."""
import json, random, sys, time
import numpy as np
from ane_lib import Engine, chain

seed = int(sys.argv[1]); rng = random.Random(seed); eng = Engine(); start = time.time(); on = []; wake = {'after 3 s, still on': [], 'after it switched off': []}; hits = {k: [] for k in wake}
m, _ = eng.load(chain(48, 64, 96, 8, 7, seed))
for what in rng.sample(['off'] * 4 + ['on'] * 4, 8):
    eng.clear(); eng.run(m, 60); r = eng.idle(7000 if what == 'off' else 3000); p = r['ANE0 power']
    if what == 'off': on.append(p['ACT'] / 24e6 if p['INACT'] else None)
    q = eng.ask('run', m, 1, 0, 1); first = q['med_us'] / 1e3; hits['after it switched off' if what == 'off' else 'after 3 s, still on'].append(q['interrupts'])   # not eng.run: waking raises extra interrupts, which it takes for another program
    wake['after it switched off' if what == 'off' else 'after 3 s, still on'].append(first)
print('switched off this many seconds after the last request:', [round(x, 2) if x else 'stayed on' for x in on])
for a, v in wake.items(): print(f'first request {a}: median {np.median(v):.1f} ms, {np.round(sorted(v), 1).tolist()}, interrupts {sorted(hits[a])}')
eng.run(m, 60); eng.drop(m); r = eng.idle(7000)['ANE0 power']; print(f"with the model released right after its last request: off after {r['ACT'] / 24e6:.2f} s")
json.dump(dict(seed=seed, off_s=on, wake_ms=wake, interrupts=hits, released_off_s=r['ACT'] / 24e6), open(f'data/ane_power_{seed}.json', 'w')); eng.close(); print(f'{time.time() - start:.0f} s', file=sys.stderr)
