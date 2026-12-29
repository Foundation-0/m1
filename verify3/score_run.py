"""Run every pre-registered check on the recordings and write results/*.json.

usage (from this folder):  python3 -I -B score_run.py S1 S2 S3 S4
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402
import check2 as B   # noqa: E402
import score as S    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = dict(S1=["s1"], S2=["s2_ui", "s2_bg"], S3=["s3_dram"], S4=["s4_gpu"], S5=["s5_burst"])


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x


def one(name, full):
    path = os.path.join(HERE, "raw", name + ".bin")
    res = A.analyze(path)
    bres = B.run_file(path)
    rec = res["rec"]
    jumps = S.jump_list(res, bres["jumps"])
    seg = A.segments_rate(res)
    rates = np.array([s["rate_ppm"] for s in seg]) if seg else np.array([np.nan])
    st = np.array([j["size"] for j in res["jumps"]])
    small = st[(np.abs(st) >= 1.0) & (np.abs(st) < S.JUMP)]
    big_a = S.big(res["jumps"])
    b_big = S.big(bres["jumps"])
    b_only = [dict(t=round(j["t"], 2), size=round(j["size"], 2)) for j in b_big
              if S.nearest(res["jumps"], j["t"], 0.15) is None]
    # best fold period by scanning, independent of the default
    ev = A.slow(rec, res["cfg"]["lo"], res["cfg"]["hi"])
    t = (ev.astype(np.int64) - rec["start"]) / 24e6
    seg_id = (t / 0.1).astype(int)
    nseg = seg_id.max() + 1
    cnt = np.bincount(seg_id, minlength=nseg)
    scan = []
    for p in np.arange(125.066, 125.1025, 0.0005):
        z = np.exp(2j * np.pi * (ev.astype(np.float64) % (p * 24)) / (p * 24))
        tot = np.bincount(seg_id, z.real, nseg) + 1j * np.bincount(seg_id, z.imag, nseg)
        scan.append((float(np.mean(np.abs(tot[cnt > 0]) ** 2 / cnt[cnt > 0])), float(p)))
    out = dict(
        name=name, seconds=round(res["duration"], 1), loads=rec["total"], dropped=rec["dropped"],
        lo_ticks=res["cfg"]["lo"], slow_events=len(ev), slow_share=round(len(ev) / rec["total"], 6),
        windows=res["nwin"], good_windows=res["ngood"], good_share=round(res["ngood"] / res["nwin"], 4),
        median_z=round(float(np.median(res["z"])), 1), best_period_us=round(max(scan)[1], 4),
        local_slope_us_per_s=round(float(res["rate"]), 3),
        rate_ppm=dict(spans=len(seg), median=round(float(np.median(rates)), 2),
                      p05=round(float(np.quantile(rates, 0.05)), 2), p95=round(float(np.quantile(rates, 0.95)), 2),
                      within_6=round(float(np.mean(np.abs(rates) <= 6)), 3)),
        small_steps=dict(later=int((small > 0).sum()), earlier=int((small < 0).sum()),
                         median_later=round(float(np.median(small[small > 0])), 2) if (small > 0).any() else None,
                         per_second=round(len(small) / res["duration"], 2)),
        later=sum(j["size"] >= S.JUMP for j in jumps), earlier=sum(j["size"] <= -S.JUMP for j in jumps),
        later_confirmed=sum(j["size"] >= S.JUMP and j["confirmed"] and not j["two_pulse"] and not j["across_gap"] for j in jumps),
        earlier_confirmed=sum(j["size"] <= -S.JUMP and j["confirmed"] and not j["two_pulse"] and not j["across_gap"] for j in jumps),
        b_later=sum(j["size"] > 0 for j in b_big), b_earlier=sum(j["size"] < 0 for j in b_big),
        b_only=b_only,
        later_sizes=sorted(j["size"] for j in jumps if j["size"] > 0),
        earlier_sizes=sorted(j["size"] for j in jumps if j["size"] < 0),
        excursions=S.excursions(jumps), jumps=jumps, profile=S.profile(res),
        stall=S.stall_and_core(res, big_a))
    if full:
        out["variants"] = S.variants(path, res)
        out["mirror"] = S.mirror(path)
    if name == "s1":
        out["inject"] = S.inject(path, 20261228, n_each=3)
    return out, res


def main():
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    for tag in sys.argv[1:]:
        got = {}
        for name in FILES[tag]:
            out, res = one(name, full=name in ("s1", "s4_gpu", "s3_dram", "s5_burst"))
            got[name] = res
            with open(os.path.join(HERE, "results", name + ".json"), "w") as f:
                json.dump(plain(out), f, indent=1)
            print(name, "done: later %d earlier %d" % (out["later"], out["earlier"]))
        if tag == "S2":
            x = S.two_recorders(got["s2_ui"], got["s2_bg"])
            with open(os.path.join(HERE, "results", "s2_pair.json"), "w") as f:
                json.dump(plain(x), f, indent=1)
        if tag == "S3":
            x = S.l1_control(got["s3_dram"], os.path.join(HERE, "raw", "s3_l1.bin"))
            with open(os.path.join(HERE, "results", "s3_l1_control.json"), "w") as f:
                json.dump(plain(x), f, indent=1)


if __name__ == "__main__":
    main()
