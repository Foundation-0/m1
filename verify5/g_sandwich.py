"""Claim G with each operation between large convolutions, so size alone does not send it to the processor."""
import os, sys, numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.py")).read())

def sandwich(name, fn, k=3, seed=1):
    r = np.random.default_rng(seed)
    w = lambda co, ci, kk: (r.uniform(-1, 1, (co,ci,kk,kk)) / (ci*kk*kk)**0.5).astype(np.float16)
    ws = [w(64,64,3) for _ in range(6)]
    @mb.program(input_specs=spec((1,64,64,64)), opset_version=T)
    def f(x):
        for i in range(3):
            x = mb.conv(x=x, weight=ws[i], pad_type="same", name=f"a{i}")
        x = fn(x)
        co = x.shape[1]
        first = ws[3] if co == 64 else w(64, co, 3)
        x = mb.conv(x=x, weight=first, pad_type="same", name="b0")
        for i in (4, 5):
            x = mb.conv(x=x, weight=ws[i], pad_type="same", name=f"b{i}")
        return x
    save(name, f)

sandwich("s_relu", lambda x: mb.relu(x=x, name="op"))
sandwich("s_sin", lambda x: mb.sin(x=x, name="op"))
sandwich("s_cos", lambda x: mb.cos(x=x, name="op"))
sandwich("s_cumsum", lambda x: mb.cumsum(x=x, axis=3, name="op"))
sandwich("s_topk", lambda x: mb.topk(x=x, k=4, axis=1, name="op")[0])
sandwich("s_argsort", lambda x: mb.cast(x=mb.argsort(x=x, axis=1), dtype="fp16", name="op"))
sandwich("s_gather", lambda x: mb.gather(x=x, indices=np.arange(63,-1,-1).astype(np.int32), axis=1, name="op"))
sandwich("s_reduce_prod", lambda x: mb.reduce_prod(x=x, axes=[1], keep_dims=True, name="op"))
sandwich("s_band_part", lambda x: mb.band_part(x=x, lower=1, upper=1, name="op"))
for k in (7, 13, 14, 15):
    ww = (np.random.default_rng(k).uniform(-1,1,(64,64,k,k)) / (64*k*k)**0.5).astype(np.float16)
    sandwich(f"s_conv{k}", lambda x: mb.conv(x=x, weight=ww, pad_type="same", name="op"))
for h, c, wd in ((960,128,64),(1088,128,64),(1856,128,64),(1984,128,64)):
    chain(f"d2_{h}", c, (h*1024//(2*c*wd), wd), 8)
    chain(f"d3_{h}", 32, (h*1024//(2*32*256), 256), 8)
