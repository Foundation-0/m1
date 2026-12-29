"""Shrink a raw recording for keeping, and rebuild a readable one.

usage: python3 -I -B pack.py pack raw/s1.bin data/s1.npz [BIN_SECONDS]
       python3 -I -B pack.py unpack data/s1.npz raw/s1.bin
Kept: all slow loads and all loop gaps, clock records, per-ms load counts.
Dropped: the random exposure samples (they only feed the uniformity check).
The analysis gives the same numbers from a rebuilt file.
"""
import os
import sys

import numpy as np

EV = np.dtype([("t0", "<u8"), ("d", "<u4"), ("cpu", "<u2"), ("kind", "<u2")])
CLK = np.dtype([("cnt", "<u8"), ("mach", "<i8"), ("cont", "<i8")])


def pack(src, dst):
    with open(src, "rb") as f:
        h = np.fromfile(f, "<u8", 8)
        ne, nms, nc = int(h[1]), int(h[2]) & 0xffffffff, int(h[3])
        ev = np.fromfile(f, EV, ne)
        perms = np.fromfile(f, "<u4", nms)
        clk = np.fromfile(f, CLK, nc)
    ev = ev[ev["kind"] != 1]
    delta = np.diff(ev["t0"].astype(np.int64), prepend=np.int64(h[4]))
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    np.savez_compressed(dst, h=h, delta=delta.astype(np.int32), d=np.minimum(ev["d"], 65535).astype(np.uint16),
                        cpu=ev["cpu"].astype(np.uint8), kind=ev["kind"].astype(np.uint8), perms=perms, clk=clk)
    print(dst, len(ev), "events,", os.path.getsize(dst), "bytes")


def unpack(src, dst):
    z = np.load(src)
    h = z["h"].copy()
    ev = np.zeros(len(z["d"]), EV)
    ev["t0"] = (np.int64(h[4]) + np.cumsum(z["delta"].astype(np.int64))).astype(np.uint64)
    ev["d"], ev["cpu"], ev["kind"] = z["d"], z["cpu"], z["kind"]
    h[1] = len(ev)
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    with open(dst, "wb") as f:
        h.tofile(f)
        ev.tofile(f)
        z["perms"].tofile(f)
        z["clk"].tofile(f)


if __name__ == "__main__":
    {"pack": pack, "unpack": unpack}[sys.argv[1]](sys.argv[2], sys.argv[3])
