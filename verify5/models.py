"""Build and compile the test models. usage: models.py WORKDIR group..."""
import sys, os, subprocess, numpy as np, coremltools as ct
from coremltools.converters.mil import Builder as mb
from coremltools.converters.mil.mil import types

W = sys.argv[1]
M = os.path.join(W, "m")
os.makedirs(M, exist_ok=True)
T = ct.target.macOS15

def save(name, prog, post=None):
    m = ct.convert(prog, convert_to="mlprogram", compute_precision=ct.precision.FLOAT16,
                   minimum_deployment_target=T, skip_model_load=True)
    if post:
        m = post(m)
    p = f"{M}/{name}.mlpackage"
    m.save(p)
    subprocess.run(["xcrun", "coremlcompiler", "compile", p, M], check=True, stdout=subprocess.DEVNULL)

def spec(*shapes):
    return [mb.TensorSpec(s, dtype=types.fp16) for s in shapes]

def matmul(name, m, k, n):
    @mb.program(input_specs=spec((1,1,m,k), (1,1,k,n)), opset_version=T)
    def f(x, y):
        return mb.matmul(x=x, y=y, name="z")
    save(name, f)

def conv(name, weights, hw):
    co, ci, kh, kw = weights.shape
    @mb.program(input_specs=spec((1,ci)+hw), opset_version=T)
    def f(x):
        return mb.conv(x=x, weight=weights.astype(np.float16), pad_type="valid", name="z")
    save(name, f)

def linear(name, weights, m):
    n, k = weights.shape
    @mb.program(input_specs=spec((1,1,m,k)), opset_version=T)
    def f(x):
        return mb.linear(x=x, weight=weights.astype(np.float16), name="z")
    save(name, f)

def chain(name, c, hw, layers, k=3, seed=1, post=None):
    rng = np.random.default_rng(seed)
    ws = [(rng.uniform(-1, 1, (c,c,k,k)) / (c*k*k)**0.5).astype(np.float16) for _ in range(layers)]
    @mb.program(input_specs=spec((1,c)+hw), opset_version=T)
    def f(x):
        for i, w in enumerate(ws):
            x = mb.conv(x=x, weight=w, pad_type="same", name=f"l{i}")
        return x
    save(name, f, post)

def fan(name, ci, co, hw, n, k, seed=2):
    """n independent ci->co convolutions from one input, then nothing else."""
    rng = np.random.default_rng(seed)
    ws = [(rng.uniform(-1, 1, (co,ci,k,k)) / (ci*k*k)**0.5).astype(np.float16) for _ in range(n)]
    @mb.program(input_specs=spec((1,ci)+hw), opset_version=T)
    def f(x):
        return tuple(mb.conv(x=x, weight=w, pad_type="same", name=f"z{i}") for i, w in enumerate(ws))
    save(name, f)

def opmodel(name, fn, shape=(1,64,64,64)):
    @mb.program(input_specs=spec(shape), opset_version=T)
    def f(x):
        return fn(x)
    save(name, f)

for g in sys.argv[2:]:
    if g == "perf":
        chain("short", 64, (32,32), 4)
        chain("mid", 128, (64,64), 12)
        chain("long", 128, (64,64), 96)
    if g == "c":
        for k in (1, 3):
            for c in (8,16,20,24,28,32,36,48,64,68,80,96,100,128):
                chain(f"c{k}_{c}", c, (32,64), 24, k)
    if g == "fan":
        for k in (1, 3):
            for v in (28,32,36,48,60,64,68,80,92,96,100,128):
                fan(f"fo{k}_{v}", 64, v, (32,64), 16, k)
                fan(f"fi{k}_{v}", v, 64, (32,64), 16, k)
    if g == "sum":
        def summed(name, ci, co, hw, n=24, seed=3):
            rng = np.random.default_rng(seed)
            ws = [(rng.uniform(-1, 1, (co,ci,3,3)) / (ci*9)**0.5 / n).astype(np.float16) for _ in range(n)]
            @mb.program(input_specs=spec((1,ci)+hw), opset_version=T)
            def f(x):
                acc = mb.conv(x=x, weight=ws[0], pad_type="same", name="l0")
                for i, w in enumerate(ws[1:]):
                    acc = mb.add(x=acc, y=mb.conv(x=x, weight=w, pad_type="same", name=f"l{i+1}"))
                return acc
            save(name, f)
        for v in (20,32,36,48,60,64,68,80,92,96,100,112,128):
            summed(f"so_{v}", 64, v, (48,64))
            summed(f"si_{v}", v, 64, (48,64))
    if g == "d":
        for kib in (512,768,896,960,1088,1152,1280,1536,1700,1856,1984,2112,2304,2560):
            h = kib*1024//(2*64*128)
            chain(f"d_{kib}", 64, (h,128), 8)
    if g == "f":
        from coremltools.optimize.coreml import (OptimizationConfig, OpLinearQuantizerConfig,
             linear_quantize_weights, OpPalettizerConfig, palettize_weights)
        for seed in (1, 2):
            chain(f"f16_{seed}", 512, (8,8), 8, 1, seed)
            chain(f"f8_{seed}", 512, (8,8), 8, 1, seed, lambda m: linear_quantize_weights(m,
                OptimizationConfig(global_config=OpLinearQuantizerConfig(mode="linear_symmetric", dtype="int8"))))
            chain(f"f4p_{seed}", 512, (8,8), 8, 1, seed, lambda m: palettize_weights(m,
                OptimizationConfig(global_config=OpPalettizerConfig(nbits=4, mode="uniform"))))
            chain(f"f4l_{seed}", 512, (8,8), 8, 1, seed, lambda m: linear_quantize_weights(m,
                OptimizationConfig(global_config=OpLinearQuantizerConfig(mode="linear_symmetric", dtype="int4"))))
    if g == "g":
        opmodel("g_sin", lambda x: mb.sin(x=x, name="z"))
        opmodel("g_cos", lambda x: mb.cos(x=x, name="z"))
        opmodel("g_cumsum", lambda x: mb.cumsum(x=x, axis=3, name="z"))
        opmodel("g_topk", lambda x: mb.topk(x=x, k=4, axis=1, name="z")[0])
        opmodel("g_argsort", lambda x: mb.cast(x=mb.argsort(x=x, axis=1), dtype="fp16", name="z"))
        opmodel("g_gather", lambda x: mb.gather(x=x, indices=np.arange(63,-1,-1).astype(np.int32), axis=1, name="z"))
        opmodel("g_reduce_prod", lambda x: mb.reduce_prod(x=x, axes=[1], keep_dims=True, name="z"))
        opmodel("g_band_part", lambda x: mb.band_part(x=x, lower=1, upper=1, name="z"))
        opmodel("g_relu", lambda x: mb.relu(x=x, name="z"))
        for k in (7, 11, 13, 14, 15, 17):
            conv(f"g_conv{k}", np.random.default_rng(k).uniform(-.01,.01,(32,32,k,k)), (64,64))
