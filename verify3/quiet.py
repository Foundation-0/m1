"""Wait until no process has used >= LIMIT percent of one core for HOLD seconds.

Shares come from cumulative CPU-time differences, not ps %CPU. Prints process
base names only. Exit 0 when quiet, 3 on time-out.
usage: python3 -I quiet.py [--hold 60] [--limit 30] [--timeout 3600] [--snapshot]
"""
import json
import os
import subprocess
import sys
import time


def sample():
    out = subprocess.run(["ps", "-Ao", "pid=,time=,comm="], capture_output=True, text=True).stdout
    table = {}
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        pid, clock, comm = int(parts[0]), parts[1], parts[2]
        secs = 0.0
        for piece in clock.replace("-", ":").split(":"):
            secs = secs * 60 + float(piece)
        table[pid] = (secs, os.path.basename(comm.strip()))
    return table


def shares(a, b, dt):
    rows = []
    for pid, (t1, name) in b.items():
        if pid == os.getpid() or name == "ps":
            continue
        t0 = a.get(pid, (0.0, name))[0]
        rows.append((100.0 * (t1 - t0) / dt, name))
    rows.sort(reverse=True)
    return rows


def arg(flag, default):
    return float(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


def fmt(rows):
    return ", ".join("%s %.1f%%" % (n, s) for s, n in rows[:5])


def main():
    hold, limit, timeout = arg("--hold", 60), arg("--limit", 30), arg("--timeout", 3600)
    step = 5.0
    a, ta = sample(), time.time()
    if "--mark" in sys.argv:          # store totals, to average over a recording
        with open(sys.argv[sys.argv.index("--mark") + 1], "w") as f:
            json.dump([ta, a], f)
        return 0
    if "--since" in sys.argv:
        with open(sys.argv[sys.argv.index("--since") + 1]) as f:
            then, old = json.load(f)
        old = {int(k): tuple(v) for k, v in old.items()}
        print("average over %.0f s: %s" % (ta - then, fmt(shares(old, a, ta - then))))
        return 0
    if "--snapshot" in sys.argv:
        time.sleep(step)
        b, tb = sample(), time.time()
        print("busiest over %.0f s: %s" % (tb - ta, fmt(shares(a, b, tb - ta))))
        return 0
    begin, quiet_since, last_note = time.time(), None, 0.0
    while True:
        time.sleep(step)
        b, tb = sample(), time.time()
        rows = shares(a, b, tb - ta)
        if rows and rows[0][0] >= limit:
            quiet_since = None
            if tb - last_note > 60:
                print("busy: " + fmt(rows), flush=True)
                last_note = tb
        elif quiet_since is None:
            quiet_since = ta
        if quiet_since is not None and tb - quiet_since >= hold:
            print("quiet for %.0f s; busiest in last %.0f s: %s" % (tb - quiet_since, tb - ta, fmt(rows)))
            return 0
        if tb - begin > timeout:
            print("not quiet after %.0f s: %s" % (tb - begin, fmt(rows)))
            return 3
        a, ta = b, tb


if __name__ == "__main__":
    raise SystemExit(main())
