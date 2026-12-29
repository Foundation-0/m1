"""Post-hoc looks (labelled as such): chosen after seeing S1-S3."""
import sys
import numpy as np

sys.path.insert(0, ".")
import analyze as A
import score as S

ui, bg = A.analyze("raw/s2_ui.bin"), A.analyze("raw/s2_bg.bin")
s_ui, s_bg = ui["rec"]["start"] / 24e6, bg["rec"]["start"] / 24e6

print("(a) efficiency-core earlier step at the end of S2")
last = [j for j in bg["jumps"] if j["t"] > bg["duration"] - 1.0]
print("  bg steps in last second:", [(round(j["t"], 3), round(j["size"], 2)) for j in last], "duration", round(bg["duration"], 3))
tt = last[-1]["t"] + s_bg - s_ui
print("  same moment in ui time %.3f (ui ends %.3f); ui steps within 1 s:" % (tt, ui["duration"]),
      [(round(j["t"], 3), round(j["size"], 2)) for j in ui["jumps"] if abs(j["t"] - tt) < 1.0])
for tag, r, t_c in (("bg", bg, last[-1]["t"]), ("ui", ui, tt)):
    m = (r["tc"] > t_c - 0.25) & (r["tc"] < t_c + 0.25)
    print("  %s track (t, phase, z):" % tag,
          [(round(float(a), 2), round(float(b % A.P_NOM), 2), int(z)) for a, b, z in
           zip(r["tc"][m], r["phi"][m], r["z"][np.floor(r["tc"][m] / 0.02).astype(int)])])

print("(c) stalls at jumps >= 5 us")
for n in ("s1", "s2_ui", "s2_bg", "s3_dram"):
    r = A.analyze("raw/%s.bin" % n)
    x = [s for s in S.stall_and_core(r, S.big(r["jumps"], 5.0)) if s.get("located")]
    print("  %-8s with stall %d of %d; chance from random moments: %.2f" % (
        n, sum(s["stall_big_enough"] for s in x), len(x), float(np.mean([s["chance"] for s in x]))))

print("(d) a counter step must stall BOTH recorders at once")
a = {round(s["t"] + s_ui, 2): s for s in S.stall_and_core(ui, S.big(ui["jumps"], 5.0)) if s.get("located")}
b = [s for s in S.stall_and_core(bg, S.big(bg["jumps"], 5.0)) if s.get("located")]
pairs = []
for s in b:
    t = s["t"] + s_bg
    c = [k for k in a if abs(k - t) < 0.06]
    if c:
        pairs.append((a[min(c, key=lambda k: abs(k - t))], s))
both = sum(p["stall_big_enough"] and q["stall_big_enough"] for p, q in pairs)
print("  matched jumps >=5us: %d; stall big enough in both: %d; in at most one: %d" % (len(pairs), both, len(pairs) - both))
