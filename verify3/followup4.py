"""Post-hoc: slope between consecutive steps, from the loads themselves; and
the pilot's earlier jump written out."""
import sys
import numpy as np

sys.path.insert(0, ".")
import analyze as A
import check2 as B
import score as S

for n in ("s1", "s2_ui", "s3_dram"):
    r = A.analyze("raw/%s.bin" % n)
    ev = A.slow(r["rec"], 7, 47)
    off, k, ok, t = S.line_residuals(r, ev)
    cuts = [0.0] + [j["t"] for j in r["jumps"]] + [r["duration"]]
    slopes = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        i0, i1 = np.searchsorted(t, [a + 0.03, b - 0.03])
        if i1 - i0 < 300 or b - a < 0.15:
            continue
        x, o = t[i0:i1], off[i0:i1]
        m = ok[i0:i1] & (np.abs(o) < 0.9)
        if m.sum() < 200:
            continue
        # offsets are measured against a track drifting at r["rate"]
        phi = o[m] + r["rate"] * (x[m] - r["tc"][k[i0:i1][m]]) + r["phi"][k[i0:i1][m]]
        slopes.append(np.polyfit(x[m], phi, 1)[0])
    s = np.array(slopes)
    print("%s: %d intervals; slope us/s median %.3f, 10th %.3f, 90th %.3f"
          % (n, len(s), np.median(s), np.quantile(s, 0.1), np.quantile(s, 0.9)))

r = A.analyze("raw/pilot_b.bin")
bj = B.run_file("raw/pilot_b.bin")["jumps"]
print("pilot (not scored), jumps:")
for x in S.jump_list(r, bj):
    print("  ", x)
for x in S.stall_and_core(r, [j for j in r["jumps"] if j["size"] <= -3]):
    print("   earlier one, stall/core check:", x)
