"""Claim C, inputs and outputs varied apart. usage: c_sum.py WORKDIR reps"""
import sys, subprocess, re
W = sys.argv[1]; res = {}
vals = (20,32,36,48,60,64,68,80,92,96,100,112,128)
for rep in range(int(sys.argv[2])):
    for t in ("so", "si"):
        for v in (vals if rep % 2 == 0 else vals[::-1]):
            o = subprocess.run([f"{W}/drv", "time", f"{W}/m/{t}_{v}.mlmodelc", "60", "0", "ui", "0.4"], capture_output=True, text=True, timeout=30).stdout
            d = dict(re.findall(r"(\w+)=([\d.]+)", o))
            res.setdefault((t, v), []).append((float(d["med"]), float(d["rd"])))
for (t, v), r in res.items():
    print(t, v, "med_ms", " ".join(f"{m:.3f}" for m, _ in r), "rd", int(r[0][1]))
