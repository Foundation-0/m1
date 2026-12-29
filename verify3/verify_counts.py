"""Rebuild recordings from data/*.npz and recount jumps with both detectors.

Prints one line per recording and a digest of every jump size and time.
Exit 1 if a count differs from results/*.json. No assert statements, so
python -O checks the same things.
"""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as A  # noqa: E402
import check2 as B   # noqa: E402
import pack          # noqa: E402


def main():
    bad = 0
    digest = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for name in ("s1", "s2_ui", "s2_bg", "s3_dram", "pilot_b"):
            path = os.path.join(tmp, name + ".bin")
            pack.unpack(os.path.join(HERE, "data", name + ".npz"), path)
            a = [j for j in A.analyze(path)["jumps"] if abs(j["size"]) >= 3.0]
            b = [j for j in B.run_file(path)["jumps"] if abs(j["size"]) >= 3.0]
            got = (sum(j["size"] > 0 for j in a), sum(j["size"] < 0 for j in a),
                   sum(j["size"] > 0 for j in b), sum(j["size"] < 0 for j in b))
            for j in a + b:
                digest.update(("%s %.2f %.1f;" % (name, j["t"], j["size"])).encode())
            note = ""
            saved = os.path.join(HERE, "results", name + ".json")
            if os.path.exists(saved):
                with open(saved) as f:
                    o = json.load(f)
                want = (o["later"], o["earlier"], o["b_later"], o["b_earlier"])
                note = "matches results" if want == got else "DIFFERS from results %s" % (want,)
                bad += want != got
            print("%-8s A later %d earlier %d | B later %d earlier %d %s" % ((name,) + got + (note,)))
            os.remove(path)
    print("digest", digest.hexdigest()[:16])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
