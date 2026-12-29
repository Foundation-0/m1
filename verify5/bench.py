"""Drive the timing tests. usage: bench.py WORKDIR c|fan|d|f|g|plan"""
import sys, subprocess, re, os
W = sys.argv[1]; what = sys.argv[2]
def drv(*a, timeout=100):
    r = subprocess.run([f"{W}/drv", *map(str, a)], capture_output=True, text=True, timeout=timeout)
    return (r.stdout + ("" if r.returncode == 0 else f" rc={r.returncode} {r.stderr[-200:]}")).strip()
def m(n): return f"{W}/m/{n}.mlmodelc"
def kv(s): return {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", s)}

if what == "plan":
    for n in sys.argv[3:]:
        print(n, drv("plan", m(n)), flush=True)
if what in ("c", "fan"):
    qos = sys.argv[3]
    names = ([f"c{k}_{c}" for k in (1, 3) for c in (8,16,20,24,28,32,36,48,64,68,80,96,100,128)] if what == "c" else
             [f"{t}{k}_{v}" for k in (1, 3) for t in ("fo", "fi") for v in (28,32,36,48,60,64,68,80,92,96,100,128)])
    names = [n for n in names if n[:2] in sys.argv[4:] or not sys.argv[4:]]
    for n in names:
        o = drv("time", m(n), 40, 0, qos, 0.3)
        d = kv(o)
        print(f"{n} med={d.get('med')} min={d.get('min')} p90={d.get('p90')} rd={d.get('rd')} wr={d.get('wr')}", flush=True)
if what == "d":
    for k in (512,768,896,960,1088,1152,1280,1536,1700,1856,1984,2112,2304,2560):
        h = k*1024//(2*64*128); piece = 64*128*h*2
        d = kv(drv("time", m(f"d_{k}"), 30, 0, "def", 0.3))
        print(f"piece_KiB={piece//1024} rd_per_piece={d['rd']/piece:.2f} wr_per_piece={d['wr']/piece:.2f} med_ms={d['med']}", flush=True)
if what == "f":
    for seed in (1, 2):
        base = None
        for t in ("f16", "f8", "f4p", "f4l"):
            d = kv(drv("time", m(f"{t}_{seed}"), 100, 0, "def", 0.3))
            base = base or d
            print(f"seed={seed} {t} rd={d['rd']:.0f} ratio={d['rd']/base['rd']:.3f} wr={d['wr']:.0f} med_ms={d['med']}", flush=True)
