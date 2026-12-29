"""ane_examples.py : small sums anyone can check by hand, run on the Neural Engine, the processor and the graphics processor.
The website draws these. Writes data/ane_examples.json."""
import json, sys
import numpy as np
from ane_lib import Engine, make

eng = Engine(); out = {}
C, H, W, O = 1024, 64, 128, 512          # O: outputs. Most are spare, to make the model large enough to be sent where we ask
def run(tag, weight, x):
    p = make('ex_' + tag, [(1, C, H, W)], lambda mb, z: mb.conv(x=z, weight=weight.reshape(-1, C, 1, 1), pad_type='valid'), fresh=True); r = {}
    for u in ('ne', 'cpu', 'gpu'): m = eng.load(p, u)[0]; assert eng.units(m) == {u}, (tag, u, eng.units(m)); v, hits = eng.output(m, x); assert (hits > 0) == (u == 'ne'); r[u] = v.reshape(-1, H, W)
    return r

# 1. add up 1,024 copies of one small number, for 256 small numbers from 0 to 5 steps of 1/65536
p = (np.arange(256) / 255 * 5 / 65536).astype(np.float16); x = np.broadcast_to(np.repeat(p, H * W // 256).reshape(1, 1, H, W), (1, C, H, W)); one = np.ones((O, C), np.float16)
r = run('tiny', one, x); out['tiny'] = dict(value=p.astype(float).tolist(), copies=C, **{u: v[0].reshape(256, -1)[:, 0].astype(float).tolist() for u, v in r.items()})

# 2. the order big, small, minus big; a product of 200 x 200; and 1,024 products of 0.25
w = np.zeros((O, C), np.float16); w[0, [0, 1, 2]] = 1, 1, -1; w[1, 3] = 1; w[2, 4:] = 1; x = np.zeros((1, C, H, W), np.float16); x[:, 0] = x[:, 2] = 4096; x[:, 1] = 1; x[:, 3] = 200; w[1, 3] = 200; x[:, 4:] = .25
r = run('hand', w, x); out['hand'] = [dict(sum=n, true=t, **{u: (str(float(v[i, 0, 0])) if not np.isfinite(v[i, 0, 0]) else float(v[i, 0, 0])) for u, v in r.items()}) for i, (n, t) in enumerate((('4096 + 1 - 4096', 1), ('200 x 200', 40000), ('1020 x 0.25', 255)))]
for q in out['hand']: print(q)

# 3. 4096 and then 1,024 ones, as one layer and as a plain sum over the channels. An earlier paper reports 5116 on the M1. The right answer is 5120
C = 1056; x = np.zeros((1, C, H, W), np.float16); x[:, 0] = 4096; x[:, 1:1025] = 1; r = run('ones', np.ones((O, C), np.float16), x); out['ones'] = {u: float(v[0, 0, 0]) for u, v in r.items()}
p = make('ex_ones_sum', [(1, C, H, W)], lambda mb, z: mb.reduce_sum(x=mb.conv(x=z, weight=np.eye(C, dtype=np.float16).reshape(C, C, 1, 1), pad_type='valid'), axes=[1], keep_dims=True), fresh=True); m = eng.load(p, 'ne')[0]
v, hits = eng.output(m, x); out['ones']['ne, plain sum'] = float(v.reshape(-1)[0]) if hits > 0 and eng.units(m) == {'ne'} else None; print('4096 + 1,024 ones:', out['ones'])
t = out['tiny']; print('1,024 copies of', *(f"{t['value'][i]:.3g}" for i in (20, 60, 100, 150, 250))); [print(f'  {u}:', *(f"{t[u][i]:.4f}" for i in (20, 60, 100, 150, 250))) for u in ('ne', 'cpu', 'gpu')]; print('  exact:', *(f"{t['value'][i] * t['copies']:.4f}" for i in (20, 60, 100, 150, 250)))
json.dump({k: {a: [float('%.6g' % q) for q in b] if isinstance(b, list) else b for a, b in v.items()} if isinstance(v, dict) else v for k, v in out.items()}, open('data/ane_examples.json', 'w')); eng.close()
