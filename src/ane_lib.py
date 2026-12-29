"""Shared parts of the Neural Engine experiments: build small Core ML models and drive bin/ane.

Needs numpy and coremltools (made with coremltools 9.0 on Python 3.12). Compiled models are kept in
data/ane, or in the folder named by ANE_WORK, and are not part of the repo."""
import contextlib, io, json, logging, os, shutil, subprocess, time, warnings
import numpy as np

WORK = os.environ.get('ANE_WORK', 'data/ane')
BIN = os.environ.get('ANE_BIN', 'bin/ane')


class Engine:
    """One bin/ane process. Each method sends a command and returns the answer."""
    def __init__(self):
        self.p = subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.count = 0; self.stretches = {}; self.least = {}; self.others = 0; self.waited = 0.
        os.makedirs(WORK, exist_ok=True)
        self.file = os.path.join(os.path.abspath(WORK), f'tmp_{self.p.pid}')

    def ask(self, *words):
        self.p.stdin.write(' '.join(map(str, words)) + '\n'); self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line: raise RuntimeError(f'bin/ane stopped on: {words}')
        r = json.loads(line)
        if 'error' in r: raise RuntimeError(f"{words}: {r['error']}")
        return r

    def load(self, model, unit='ne'):
        self.count += 1; name = f'm{self.count}'
        ms = self.ask('load', name, os.path.abspath(model), unit)['load_us'] / 1e3
        return name, ms

    def clear(self, limit=90):
        """Wait until nothing else is using the engine. Other programs do use it, and that ruins timings without a trace."""
        t = time.time()
        while time.time() - t < limit:
            r = self.ask('idle', 250)
            if r['interrupts'] <= 5 and r['ANE0 RD'] < 1.5e7: self.waited += time.time() - t - .25; return
        raise RuntimeError('another program kept the Neural Engine busy')

    def run(self, m, n, gap=0, threads=1, *files):
        """Send n requests per thread. If the engine raised far more interrupts than our requests explain, another
        program was on it: throw the run away and repeat it."""
        for _ in range(6):
            r = self.ask('run', m, n, gap, threads, *files)
            if self.trust(m, r): return r
            self.others += 1; self.clear()
        raise RuntimeError('another program kept the Neural Engine busy')

    def trust(self, m, r):
        """Our own requests always read about the same number of bytes. They raise about 4 interrupts each back to back, and
        up to 6 when spaced out or slow. A powered engine also reads about 12 MB a second by itself."""
        n = r['n']; read = max(r['ANE0 RD'] - 1.4e7 * r['wall_us'] / 1e6, 0) / n; least = self.least.setdefault(m, read)
        if n >= 20: self.least[m] = min(least, read)
        return r['interrupts'] <= 6.3 * self.stretches.get(m, 1) * n + 10 and (n < 20 or read <= 1.15 * least + 2.5e5)

    def split(self, m, stretches): self.stretches[m] = stretches   # for models that leave the engine and come back

    def times(self, m, n, gap=0, threads=1):
        """Like run, but returns every request as [start, end] in microseconds, and the counters."""
        r = self.run(m, n, gap, threads, self.file + '.t')
        t = np.fromfile(self.file + '.t', np.uint64).reshape(-1, 2).astype(float) / 24
        return t - t[:, 0].min(), r

    def output(self, m, x):
        """Run once on x (float16) and return the raw output, and the engine's interrupt count."""
        np.asarray(x, np.float16).tofile(self.file + '.in'); self.ask('in', m, self.file + '.in')
        r = self.ask('run', m, 1, 0, 1, '-', self.file + '.out')
        return np.fromfile(self.file + '.out', np.float16), r['interrupts']

    def hot(self, m, n, ms=900, threads=1):
        """Keep the engine busy until its clock is up, then measure n requests."""
        self.clear(); t = time.time(); k = 20
        while time.time() - t < ms / 1e3: k = max(1, int(k * 5e4 / max(self.run(m, k, 0, threads)['wall_us'], 1e3)))
        return self.run(m, n, 0, threads)

    def plan(self, m): return self.ask('plan', m)['plan']
    def units(self, m): return {q[1] for q in self.plan(m)}
    def idle(self, ms): return self.ask('idle', ms)
    def qos(self, q): self.ask('qos', q)
    def drop(self, m): self.ask('drop', m)

    def close(self, report=True):
        if report: print(f'other programs on the engine: {self.others} runs thrown away and repeated, {self.waited:.0f} s spent waiting for them')
        self.p.stdin.close(); self.p.wait()
        for end in ('.t', '.in', '.out'):
            with contextlib.suppress(FileNotFoundError): os.remove(self.file + end)


def make(name, shapes, body, compress=None, fresh=False):
    """Compile body(mb, *inputs) to WORK/<name>.mlmodelc. Inputs and outputs are float16.
    An existing model of that name is reused unless fresh is set, so the name must say everything that matters."""
    done = os.path.join(WORK, name + '.mlmodelc')
    if os.path.isdir(done) and not fresh: return done
    shutil.rmtree(done, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True); warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
    with contextlib.redirect_stderr(io.StringIO()):
        import coremltools as ct
        from coremltools.converters.mil import Builder as mb
        from coremltools.converters.mil.mil import Function, Program, types
        inputs = {f'x{i}': mb.placeholder(shape=s, dtype=types.fp16) for i, s in enumerate(shapes)}
        program = Program()
        with Function(inputs, opset_version=ct.target.iOS18) as f: f.set_outputs([body(mb, *f.inputs.values())])
        program.add_function('main', f)
        m = ct.convert(program, convert_to='mlprogram', minimum_deployment_target=ct.target.iOS18, compute_precision=ct.precision.FLOAT16, skip_model_load=True)
        if compress: m = compress(m)
        package = os.path.join(WORK, name + '.mlpackage'); shutil.rmtree(package, ignore_errors=True); m.save(package)
    r = subprocess.run(['xcrun', 'coremlcompiler', 'compile', package, WORK], capture_output=True, text=True)
    shutil.rmtree(package, ignore_errors=True)
    if not os.path.isdir(done): raise RuntimeError(r.stdout + r.stderr)
    return done


def weights(*shape, seed=0):
    """Random float16 weights, scaled so that a long chain of layers neither grows nor fades."""
    n = int(np.prod(shape[1:]))
    return (np.random.default_rng(seed).standard_normal(shape) / np.sqrt(n)).astype(np.float16)


def core(c, h, w, layers, k, seed=0):
    """Like chain, but almost nothing goes in or out: the engine enlarges a small picture 8 times and averages the result.
    That leaves the engine's own work, with little time spent on memory. h and w must be multiples of 8."""
    def body(mb, x):
        x = mb.upsample_nearest_neighbor(x=x, scale_factor_height=8, scale_factor_width=8)
        for i in range(layers): x = mb.conv(x=x, weight=weights(c, c, k, k, seed=seed + i), pad_type='same')
        return mb.reduce_mean(x=x, axes=[2, 3], keep_dims=True)
    return make(f'core_{c}x{h}x{w}_k{k}_L{layers}_s{seed}', [(1, c, h // 8, w // 8)], body)


def chain(c, h, w, layers, k, seed=0, compress=None, tag='', groups=1):
    """A chain of k x k convolutions on an h x w picture with c channels. Work per layer: c*c*h*w*k*k / groups."""
    def body(mb, x):
        for i in range(layers): x = mb.conv(x=x, weight=weights(c, c // groups, k, k, seed=seed + i), groups=groups, pad_type='same')
        return x
    return make(f'chain{tag}_{c}x{h}x{w}_k{k}_L{layers}_s{seed}' + (f'_g{groups}' if groups > 1 else ''), [(1, c, h, w)], body, compress)
