"""Post-hoc: what are the extra earlier steps when only loads of 9+ ticks are used?"""
import sys
import numpy as np

sys.path.insert(0, ".")
import analyze as A
import score as S

base = A.analyze("raw/s1.bin")
nine = A.analyze("raw/s1.bin", dict(lo=9))
allb = base["jumps"]
ev9 = A.slow(base["rec"], 9, 47)
ev7 = A.slow(base["rec"], 7, 47)
print("slow loads: 7+ ticks %d, 9+ ticks %d" % (len(ev7), len(ev9)))
off, k, ok, t = S.line_residuals(base, ev9)
for j in [j for j in nine["jumps"] if j["size"] <= -3]:
    near = [round(x["size"], 2) for x in allb if abs(x["t"] - j["t"]) < 0.1]
    a = int(round(j["t"] / 0.02))
    zz = nine["z"][a - 3:a + 4]
    # where do the 9+ tick loads of the next 40 ms sit, against the 7+ track?
    m = ok & (t >= j["t"]) & (t < j["t"] + 0.04)
    on_line = int((np.abs(off[m]) < 0.9).sum())
    moved = int((np.abs(A.wrap(off[m] - j["size"], A.P_NOM)) < 0.9).sum())
    print("t %7.2f size %7.2f | 7+ track steps there: %s | min z %.1f | 9+ loads next 40 ms: %d, on 7+ line %d, at new place %d"
          % (j["t"], j["size"], near, float(zz.min()), int(m.sum()), on_line, moved))
