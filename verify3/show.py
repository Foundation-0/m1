"""Print the main numbers of results/*.json."""
import json
import sys

names = sys.argv[1:] or ["s1", "s2_ui", "s2_bg", "s3_dram", "s4_gpu"]
for n in names:
    o = json.load(open("results/%s.json" % n))
    print("=====", n)
    for k in ("seconds", "lo_ticks", "slow_events", "slow_share", "good_share", "best_period_us",
              "local_slope_us_per_s", "rate_ppm", "small_steps", "later", "earlier", "later_confirmed",
              "earlier_confirmed", "b_later", "b_earlier", "b_only", "excursions", "profile", "mirror", "inject"):
        if k in o:
            print(" ", k, "=", o[k])
    for k, v in o.get("variants", {}).items():
        print("  variant", k, v)
    ls = o["later_sizes"]
    if ls:
        import statistics as st
        print("  later sizes: n %d min %.2f median %.2f max %.2f; in 3..25: %d" % (
            len(ls), min(ls), st.median(ls), max(ls), sum(3 <= x <= 25 for x in ls)))
    print("  earlier sizes:", o["earlier_sizes"])
    for j in o["jumps"]:
        if j["size"] < 0 or not j["confirmed"] or j["two_pulse"] or j["across_gap"] or j["size"] > 25:
            print("  look:", j)
    s = o["stall"]
    loc = [x for x in s if x.get("located")]
    big5 = [x for x in loc if abs(x["size"]) >= 5]
    print("  stall check: located %d of %d; >=5us: %d, with no stall big enough %d; 3-5us: %d, no stall %d, mean chance %.2f"
          % (len(loc), len(s), len(big5), sum(not x["stall_big_enough"] for x in big5),
             len(loc) - len(big5), sum(not x["stall_big_enough"] for x in loc if abs(x["size"]) < 5),
             sum(x["chance"] for x in loc if abs(x["size"]) < 5) / max(1, len(loc) - len(big5))))
    print("  core changed at jump: %d of %d" % (sum(x["core_changed"] for x in loc), len(loc)))
