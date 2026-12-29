"""ane_energy.py <seed> : energy per multiply-add on the Neural Engine, at its top clock and at its lowest.
The system adds up the engine's energy itself (IOReport, Energy Model, ANE0) but shows a new total only every few minutes.
So keep the engine working without a break until the total has changed twice, and count the requests in between.
Three loads: normal priority, background priority (lowest clock), and one request every 3 seconds, which keeps the engine on.
Takes up to an hour. Writes data/ane_energy_<seed>.json."""
import json, sys, time
import numpy as np
from ane_lib import Engine, chain

seed = int(sys.argv[1]); C, H, W, K, L = 64, 56, 72, 7, 32; work = C * C * H * W * K * K * L; start = time.time(); out = {}
eng = Engine(); m = eng.load(chain(C, H, W, L, K, seed))[0]; short = eng.load(chain(C, H, W, 2, K, seed))[0]
for name, qos in (('normal', 'ui'), ('background', 'bg'), ('on, almost idle', 'ui')):
    eng.qos(qos); sent = 0; last = eng.ask('energy')['ANE0']; seen = []; t0 = time.time(); us = []
    while time.time() - t0 < 1500:
        if name.startswith('on'): eng.ask('run', short, 1, 0, 1); time.sleep(3)
        else: r = eng.ask('run', m, 100 if qos == 'ui' else 20, 0, 2); sent += r['n']; us.append(r['wall_us'] / r['n'])
        e = eng.ask('energy')['ANE0']
        if e != last:
            now = dict(t=time.time() - t0, mJ=e, sent=sent)
            if seen and now['t'] - seen[-1]['t'] < 10: seen[-1] = now     # totals sometimes change twice in a row
            else: seen.append(now)
            last = e
        if len(seen) >= 3 or (len(seen) == 2 and seen[1]['t'] - seen[0]['t'] > 240 and time.time() - t0 - seen[1]['t'] > 11): break
    if len(seen) < 2: print(f'{name}: the total changed {len(seen)} times in {time.time() - t0:.0f} s, not enough', flush=True); continue
    a, b = seen[0], seen[-1]; s, joule, n = b['t'] - a['t'], (b['mJ'] - a['mJ']) / 1e3, b['sent'] - a['sent']; q = out[name] = dict(seconds=s, joule=joule, requests=n, watts=joule / s, seen=seen, us=float(np.median(us)) if us else None)
    if n: q['pJ'] = joule / (n * work) * 1e12
    print(f"{name}: {joule:.1f} J over {s:.0f} s = {q['watts']:.2f} W" + (f", {n} requests of {work / 1e9:.1f} billion multiply-adds, {q['us'] / 1e3:.2f} ms each: {q['pJ']:.3f} trillionths of a joule per multiply-add" if n else ''), flush=True)
if 'normal' in out and 'background' in out: r = out['background']['pJ'] / out['normal']['pJ']; print(f"background uses {r:.3f} of the energy per multiply-add. Voltage squared, from the firmware's table: (550 / 884)^2 = {(550 / 884) ** 2:.3f}")
json.dump(out, open(f'data/ane_energy_{seed}.json', 'w')); eng.close(False); print(f'{time.time() - start:.0f} s', file=sys.stderr)
