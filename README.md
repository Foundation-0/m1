# m1: inside one Apple M1 Max

Measurements of how one M1 Max laptop chip keeps time, uses memory, spends power and reports temperature.
Ordinary programs did all of it, without administrator (root) access.
This repo holds the log, the probe code, the results and a second agent's check, so that you can test or extend them.

One machine, two days: 27 and 28 December 2026. Start with [LOG.md](LOG.md). Unfinished work is in [OPEN_THREADS.md](OPEN_THREADS.md).

**No search for earlier work was done. Treat every claim here as already known until someone checks.**

## Findings

The labels are the ones [LOG.md](LOG.md) uses:

- **exact**: checked with whole-number arithmetic.
- **measured**: repeated, with a control that should fail and does.
- **lead**: seen, plausible, not nailed down.

"Independent check" means a second agent wrote its own probes from a description of the claim.
It is another Claude model on the same machine, so it may share some habits with the first. Its log is [verify/AUDIT_LOG.md](verify/AUDIT_LOG.md).

| Log | Claim | Label | Independent check |
|---|---|---|---|
| 1 | The 24 MHz system counter is set to floor(n x 46875 / 64) at the start of beat n of a 32,768 Hz clock | exact | Partial overall. The rule, the 27/37 split and the period hold |
| 1 | To stay on that rule, the counter skips or doubles whole ticks, at the predicted rates | measured | Partial: the check found skipped or doubled ticks, which corrected the first description. The log reports no check of the rates |
| 1 | The two clock rates differ by about 4 parts per million. The log says they are most likely two crystals | measured | **No.** Only the first agent's analysis was run on the checker's recordings |
| 1 | Heat moves that gap, seen under GPU and processor load | measured | No |
| 1 | The gap can be read as a thermometer: a locked model, with sensor `TVV0` and a 6 second delay, missed by 1.82 Hz (about 2 C) on a fresh run, against 5.56 Hz for guessing the average | measured, one fresh run | No yet (one is running) |
| 2 | Loads from the shared memory system stall in a window that repeats every 125.084 us | measured | Yes, verified. Cause not tested |
| 2 | The pause hits address bits 7 to 13 alike | measured | No |
| 2 | The pause is not a rigid timer. It slides and sometimes steps by up to 18 us | lead (needs a repeat on a quiet machine) | No |
| 2 | Heavy memory load may stretch the pause's period by a few parts per million | lead | No |
| 3 | Flipping data bits costs power that an ordinary program can read (sensor key `PSVR`) | measured | Yes, verified |
| 3 | macOS seems to hold back its CPU energy counters from ordinary programs | measured | No |
| 5 | Keys `Tp08` and `Tp0S` follow the matrix maths units of the two fast core clusters | measured | Partial: these two behave as claimed. A third key, `Tp0K`, did not fit (explained in the log) |
| 5 | Eight other keys look like one thermometer per fast core. The order of `Tp0O`, `Tp0W`, `Tp0a` is a guess | measured, part guess | No |
| 5 | Paired temperature keys differ by a fixed 8.841 to 9.150 C | measured | No |
| 5 | The Neural Engine thermometers read 0 until the engine is used | measured | No |
| 6 | Nonsense voltage readings are normal 32-bit floating-point numbers read in the wrong format | exact (checked two ways by the first agent) | No |
| 7 | Facts about this one chip and laptop: voltage table, clock reset date, energy use, battery | not labelled | No |
| 8 | Practical advice for timing and benchmarking | not labelled | No |

Section 4 of the log is not published yet.

## What is where

| Path | Contents |
|---|---|
| `LOG.md` | The full write-up, including mistakes made and fixed |
| `OPEN_THREADS.md` | What to do next |
| `src/` | Probes (`.c`, `.m`, `.s`) and analysis scripts (`.py`) |
| `notes/` | Printed results from those scripts and probes |
| `data/` | Small data files and checksums for the large ones |
| `verify/` | The independent check: code, printed output and its log |
| [Release `data-2026-12-27`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-27) | Raw recordings, about 600 MB packed and 2 GB unpacked |
| [Release `data-2026-12-28`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-28) | Second round: the clock-gap thermometer run (`data/hp2`) and the memory-pause recordings (`data/heart`), recorded while other work ran on the machine. Unpack from the repo root with `zstd -dc round2-recordings.tar.zst \| tar -xf -` |

In `data/smc_keys_*.tsv`, every value that is not a floating-point (`flt`) number reads `redacted`.

## Re-run the analysis

You need Python 3 with `numpy`, and `zstd`. Run everything from the repo root.

```sh
gh release download data-2026-12-27 -R Foundation-0/m1
shasum -a 256 -c data/SHA256SUMS
for f in *.tar.zst; do zstd -dc "$f" | tar -xf -; done
```

Each line below prints the results saved in the note on the right.

```sh
python3 -I -B src/carry.py data/tf[012].bin                    # notes/carry.txt
python3 -I -B src/skip.py data/tf[0123].bin                    # notes/skip_tf*.txt
python3 -I -B src/twoclock.py data/tf[0123].bin                # notes/twoclock_tf*.txt
python3 -I -B src/twoclock_heldout.py                          # notes/twoclock_heldout.txt
python3 -I -B src/sub64.py data/tf[012].bin                    # notes/sub64.txt
python3 -I -B src/tickfine_an.py data/tf2.bin                  # notes/tf2.txt
python3 -I -B src/swclock_an.py data/sw[01].bin                # notes/swclock.txt
python3 -I -B src/fold.py data/dram3_{0,1,5000}.bin            # notes/fold.txt
python3 -I -B src/fold.py data/tick[01].bin data/dram2.bin     # notes/fold_ctl.txt
python3 -I -B src/pulse.py                                     # notes/pulse.txt
python3 -I -B src/pulse2.py                                    # notes/pulse2.txt
python3 -I -B src/refresh.py                                   # notes/refresh.txt (about 2 minutes)
python3 -I -B src/ebits_an.py 11                               # line 1 is notes/ebits11.txt. Also 12, 13
python3 -I -B src/atlas_an.py                                  # notes/atlas.txt, rewrites data/atlas_matrix.json
python3 -I -B src/tri.py                                       # notes/tri.txt
python3 -I -B src/heatplace_an.py                              # notes/heatplace.txt
python3 -I -B src/coremap.py                                   # notes/coremap.txt
python3 -I -B src/ramp_an.py data/ramp.bin                     # notes/ramp.txt
```

Also `src/clk_an.py data/clk[01].txt`, `src/dram_an.py data/dram_[ab].bin` and `src/dram_fft.py data/dram2.bin`.

The checker's scripts run from inside `verify/`: `an_a.py a0.bin a1.bin`, `an_a2.py a0.bin a1.bin`, `an_a3.py a2.bin a2b.bin`, and `an_a4.py`, `an_b.py`, `an_c.py`, `an_d.py` with no arguments.

## Record your own data

This needs an Apple silicon Mac with the Xcode command line tools. The originals ran on an M1 Max with macOS 27.2.1. Other chips and versions are untested.

Build from the repo root:

```sh
mkdir -p bin data
for p in beat c2c dram dram2 ebits gaps lat ramp ssdlat swclock tick tickfine; do
  clang -O2 -o bin/$p src/$p.c
done
for p in clk smc smcrate; do clang -O2 -o bin/$p src/$p.c -framework IOKit; done
clang -O2 -o bin/mrs src/mrs.c src/mrsstub.s

m() { n=$1; shift; clang -O2 -fobjc-arc -o bin/$n src/$n.m -framework Foundation "$@"; }
m dram3 -framework Metal
m epoll -lIOReport
m hidsens -framework IOKit
m ior -lIOReport
m load -framework Metal -framework Vision -framework CoreGraphics -framework Accelerate
m rec -framework IOKit -lIOReport

for p in a a2 b; do clang -O2 -o bin/v_$p verify/$p.c; done
clang -O2 -o bin/v_c verify/c.c -framework IOKit
clang -O2 -o bin/v_d verify/d.c -framework IOKit -framework Accelerate
```

Arguments:

| Log | Probe and arguments |
|---|---|
| 1 | `tickfine <seconds> <out>`, `beat <seconds> <out>`, `swclock <seconds> <out>`, `clk <seconds> <out>` |
| 2 | `dram <loads> <out> <offset_lines>`, `dram2 <loads> <out> <MB>`, `dram3 <loads> <out> <offset_lines>`, `tick <loads> <out>` (no-memory control) |
| 3 | `ebits <zero/ones/flip/rand> <seconds> <threads>`, `epoll <polls>` |
| 5 | `rec <seconds> <out>`, `load <mode> <seconds> <threads>`, `ior list`, `ior sample <ms> [n]`, `smc`, `smcrate <key>...` |
| 6 | `hidsens` to list, `hidsens <samples> <interval_ms>` to record |
| 8 | `ramp <repeats> <out>`, `c2c <seconds>`, `lat`, `ssdlat <file>` |
| other | `gaps <seconds> <out>` (read by `tri.py`), `mrs` |

Three scripts drive whole experiments: `src/atlas.py <seed> <big_file>`, `src/ebits.py <seed>` and `src/heatplace.py <tag> <seed or gpu>`. They expect the programs in `bin/`. New runs overwrite files of the same name in `data/`.

Two scripts need care:

- `src/ebits_an.py` has a fixed number, `OFF`, that belongs to one boot of one laptop. Replace it for new recordings. `tickfine` prints yours as `cntvct-mach offset ticks`.
- `src/vf.py` reads an `ioreg` dump that is not published. Keep yours on your own machine. Its original output is `notes/vf_tables.txt`.

## Contributing

- **Never commit raw `ioreg` or `system_profiler` dumps. They contain serial numbers.**
- Treat raw `smc` and `ior list` output the same way. They copy whatever the system reports, which may identify your machine or network. Remove those values first.
- Give each new claim one of the three labels and say what it was tested on. Keep failed attempts.

## Who did this

Claude Opus 5.6 did the exploration. A Claude Sonnet agent did the independent check. The repo owners asked for the work.

No license has been chosen yet.
