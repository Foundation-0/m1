"""Full accounting on contiguous two-observer data: does (extra ticks - missing ticks) over EVERY tick equal the line frequency?"""
import sys, numpy as np
from scipy.ndimage import median_filter
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
B = lambda n: (n*46875)//64
FULL = 0.0
def load(path):
    with open(path, "rb") as f:
        first = int(np.frombuffer(f.read(8), "<u8")[0]); r = np.frombuffer(f.read(), np.dtype([("v","<u4"),("c","<u4")]))
    v = first + r["v"].astype(np.int64); c = r["c"].astype(np.float32)
    m = median_filter(c, 101); ratio = c / m
    jump = np.r_[np.diff(v), 1]
    long_extra = np.where(ratio >= 1.6, np.floor(ratio + 0.4).astype(np.int64) - 1, 0)
    gap = (jump > 3) | (jump < 1)
    
    le = dict(zip(v[long_extra > 0].tolist(), long_extra[long_extra > 0].tolist()))
    # a real skip has full-length runs on both sides; a stall of the reading loop eats into them
    full = np.minimum(ratio, np.r_[ratio[1:], 1.0]) >= FULL
    j2 = (jump == 2) & full; j3 = (jump == 3) & full
    ms = set((v[j2 | j3] + 1).tolist()) | set((v[j3] + 2).tolist())
    gaps = [(int(a) - 50, int(a + j) + 50) for a, j in zip(v[gap], jump[gap])]
    return v[200], v[-200], le, ms, gaps
for FULL, cond in [(f, c) for f in (0.0, 0.85, 0.93) for c in ("idle", "gpu")]:
    tot = {k: 0 for k in ["cov","long","miss","bnd","mid","s_long","s_miss","o_long","o_miss","n2","n1"]}; hz_line = []
    for blk in range(4):
        o = [load(f"data/full/{cond}.{blk}.{i}") for i in (0,1)]
        lo = max(o[0][0], o[1][0]); hi = min(o[0][1], o[1][1])
        bad = np.zeros(hi-lo, bool)
        for g in o[0][4] + o[1][4]:
            a, b = max(g[0], lo), min(g[1], hi)
            if b > a: bad[a-lo:b-lo] = True
        good = lambda x: lo <= x < hi and not bad[x-lo]
        L = {v: e for v, e in o[0][2].items() if o[1][2].get(v) == e and good(v)}
        M = {v for v in o[0][3] & o[1][3] if good(v)}
        tot["cov"] += int((~bad).sum()); tot["long"] += sum(L.values()); tot["miss"] += len(M)
        tot["n1"] += sum(e == 1 for e in L.values()); tot["n2"] += sum(e >= 2 for e in L.values())
        for k in (0,1):
            tot["s_long"] += sum(1 for v in o[k][2] if good(v) and v not in L)
            tot["s_miss"] += sum(1 for v in o[k][3] if good(v) and v not in M)
        n = np.arange(lo*64//46875 + 2, hi*64//46875 - 1, dtype=np.int64); b = B(n)
        a = np.array([L.get(int(x),0) + L.get(int(x)-1,0) - ((int(x)-1) in M) - ((int(x)-2) in M) for x in b], np.int64)
        ok = np.array([good(int(x)) and good(int(x)-1) and good(int(x)-2) for x in b])
        atb = {int(x) for x in b} | {int(x)-1 for x in b} | {int(x)-2 for x in b}
        tot.setdefault("sum_a",0); tot.setdefault("nok",0); tot.setdefault("hist",{})
        tot["sum_a"] += int(a[ok].sum()); tot["nok"] += int(ok.sum())
        for u,cnt in zip(*np.unique(a[ok],return_counts=True)): tot["hist"][int(u)] = tot["hist"].get(int(u),0)+int(cnt)
        tot["o_long"] += sum(e for v, e in L.items() if v not in atb); tot["o_miss"] += sum(1 for v in M if v not in atb)
        ac = np.clip(a, -1, 1).astype(np.int8)
        hz_line.append(fit_window(n, ac, ok)[0])
    T = tot["cov"]/24e6
    print(f"== {cond} (neighbour-run filter {FULL}): {T:.3f} s of counter time with both observers clean")
    print(f"   line frequency (model fit per 0.25 s block): {[round(float(x),2) for x in hz_line]}  mean {np.mean(hz_line):.2f} Hz")
    print(f"   all confirmed events: extra ticks {tot['long']} (single {tot['n1']}, double or more {tot['n2']}), missing ticks {tot['miss']}, net {(tot['long']-tot['miss'])/T:+.2f} per second")
    print(f"   BOUNDARY CLOSURE: sum of per-beat corrections x 32768 / beats = {tot['sum_a']*32768/tot['nok']:+.2f} Hz over {tot['nok']} beats; per-beat values {dict(sorted(tot['hist'].items()))}")
    print(f"   of which away from boundaries: extra {tot['o_long']}, missing {tot['o_miss']}, net {(tot['o_long']-tot['o_miss'])/T:+.2f} per second")
    print(f"   seen by one observer only (discarded): long {tot['s_long']}, missing {tot['s_miss']}")
