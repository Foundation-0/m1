# m1: inside one Apple M1 Max

Measurements of how one M1 Max laptop chip keeps time, uses memory, runs neural networks, spends power and reports temperature.
Ordinary programs did all of it, without administrator (root) access.
This repo holds the log, the probe code, the results and five rounds of checks by other agents, so that you can test or extend them.

The illustrated version is at <https://foundation-0.github.io/m1/>. Its files are in `docs/`.

One machine, three days: 27 to 29 December 2026. Start with [LOG.md](LOG.md). Unfinished work is in [OPEN_THREADS.md](OPEN_THREADS.md).

**Earlier work was looked up only for the Neural Engine ([notes/ane_prior_work.md](notes/ane_prior_work.md)). Treat every other claim here as already known until someone checks.**

## Findings

The labels are the ones [LOG.md](LOG.md) uses:

- **exact**: checked with whole-number arithmetic.
- **measured**: repeated, with a control that should fail and does.
- **lead**: seen, plausible, not nailed down.

"Independent check" means another agent wrote its own probes from a description of the claim.
It is another Claude model on the same machine, so it may share some habits with the first. The logs are [verify/AUDIT_LOG.md](verify/AUDIT_LOG.md) (first round), [verify2/AUDIT_LOG.md](verify2/AUDIT_LOG.md) (second), [verify3/AUDIT_LOG.md](verify3/AUDIT_LOG.md) (third), [verify4/AUDIT_LOG.md](verify4/AUDIT_LOG.md) (fourth) and [verify5/AUDIT_LOG.md](verify5/AUDIT_LOG.md) (fifth, the Neural Engine).

| Log | Claim | Label | Independent check |
|---|---|---|---|
| 1 | The 24 MHz system counter is set to floor(n x 46875 / 64) at the start of beat n of a 32,768 Hz clock | measured | Yes, second round: verified, with about 0.5% exceptions |
| 1 | To stay on that rule, the counter skips or doubles whole ticks, at the predicted rates | measured | Partial: both rounds saw the skips and doubles. The second found each tied to the predicted beat length |
| 1 | The two rates differ by about 4 parts per million, with no fixed ratio | measured | Yes, second round. "Two crystals", as first written, does not follow |
| 1 | Heat moves that gap, seen under GPU and processor load | measured | Yes, second round |
| 1 | **Withdrawn:** reading the gap as a thermometer through sensor `TVV0`. It passed one run and failed six more, missing by 21.5 Hz against 7.6 Hz for one constant | failed | Yes, second round: failed |
| 2 | Loads from the shared memory system stall in a window that repeats every 125.084 us | measured | Yes, verified. Cause not tested |
| 2 | The pause hits address bits 7 to 13 alike | measured | No |
| 2 | Around each burst of memory stalls the 125 us pause takes a new timing: 7.35 or 8.5 us before the burst, plus whole periods. This is what moves it by about 2 us each round | measured | Yes, fourth round: found there |
| 2 | The new timing is in place 133 us before the first long stall, so the long stalls do not cause it | measured | No: my code, on the fourth round's recordings |
| 2 | The bursts act like two jobs that wait 200 ms, then work for 0.5 ms | measured, found after the fact | No. Fresh run planned |
| 2 | Memory loads are held by two trains of four stalls, every 200.498 and 200.511 ms. Cached data is not affected. Both restart after memory goes quiet | measured | Yes, fourth round: narrowed |
| 2 | Now and then the pulse jumps 3 to 27 us. On a quiet machine jumps go later. They are rounds where a job ran late: 25 of 28 were forecast one round ahead (16 of 19 outside the recording that set the constant) | measured. The cause was found after the fact | Third round: narrowed. The cause: no |
| 2 | Between bursts the pause may be counting 3002 ticks of the 24 MHz clock. It failed one run on a busy machine. A fresh run close to quiet passed its marks (one run. Mean offset -0.13 ppm, not explained) | lead | No |
| 2 | Under graphics load the movement per round grows, up to 3 us, in three recordings | measured | No |
| 2 | **Withdrawn:** graphics load is most of why the slide moves. A fresh run did not separate load from chance (8 of 20 placements as large) | failed | Yes, 29 December retest: failed |
| 2 | **Withdrawn:** only the first train moves the pause. My test had the answer built in | failed | Yes, fourth round: failed |
| 2 | **Withdrawn:** 2.5 s of quiet as the rule for a restart. Restarts were seen after 250 ms | failed | Yes, fourth round: failed |
| 2 | Seven kinds of short job (graphics, memory, processor, Neural Engine, disk) do not set the jumps off | measured | No |
| 2 | A sensor formula for the slide failed its test | failed | No |
| 2 | Memory load may move the slide by a few ppm. The preset test missed | lead | No |
| 3 | Flipping data bits costs power that an ordinary program can read (sensor key `PSVR`) | measured | Yes, verified |
| 3 | macOS seems to hold back its CPU energy counters from ordinary programs | measured | No |
| 5 | Keys `Tp08` and `Tp0S` follow the matrix maths units of the two fast core clusters | measured | Partial: these two behave as claimed. A third key, `Tp0K`, did not fit (explained in the log) |
| 5 | Eight other keys look like one thermometer per fast core. The order of `Tp0O`, `Tp0W`, `Tp0a` is a guess | measured, part guess | No |
| 5 | Paired temperature keys differ by a fixed 8.841 to 9.150 C | measured | No |
| 5 | The Neural Engine thermometers read 0 until the engine is used | measured | No |
| 6 | Nonsense voltage readings are normal 32-bit floating-point numbers read in the wrong format | exact (checked two ways by the first agent) | No |
| 7 | Facts about this one chip and laptop: voltage table, clock reset date, energy use, battery | not labelled | No |
| 8 | Practical advice for timing and benchmarking | not labelled | No |
| 12 | The Neural Engine adds in whole steps of 1/65,536 and gives infinity from 32,768 up. The full rule matched 2,224,704 fresh outputs bit for bit | exact | Yes, fifth round: 472,000 outputs, none wrong |
| 12 | Its clock climbs in steps while work keeps coming, up to 1500 MHz | measured | No |
| 12 | A request of 1.3 ms takes about five times as long when sent every 20 ms as back to back | measured | Fifth round: narrowed. A 10 ms request takes 2.4 times as long |
| 12 | At background priority it runs 4.86 times slower, even back to back | measured | Yes, fifth round: 4.6 and 4.8 times |
| 12 | Background work uses 0.40 of the energy per operation, by the chip's own estimate | measured, one run | No |
| 12 | It switches off 5.7 to 5.8 s after its last request. The next one takes about 39 ms | measured | Yes, fifth round: 46 to 50 ms |
| 12 | It has about 2 MiB of its own memory. Data over 1 MiB between two layers starts to spill | measured | Yes, fifth round |
| 12 | Squeezed weights cut memory traffic, 8-bit ones too | measured | Yes, fifth round |
| 12 | They also save time in networks that are mostly weights, 1.3 to 1.9 times at 16.8 MB or more | measured, on the third try | Not confirmed. Its 8-bit network ran slower, at an unsteady clock |
| 12 | Output channels cost time in blocks of 32 | lead: missed its marks three times | Fifth round: narrowed to output channels |
| 12 | 20 of 66 kinds of layer are sent to the processor. Each trip costs about 0.16 ms | measured | Yes for the refusals, fifth round. The cost: no |
| 12 | A long request is put aside partway for a short one of higher priority | measured | Yes, fifth round |
| 12 | Which part of the chip is fastest for three whole networks | measured, one run | No |
| 12 | Practical advice for running networks on it | not labelled | No |

Section 4 of the log is not published yet.

## What is where

| Path | Contents |
|---|---|
| `LOG.md` | The full write-up, including mistakes made and fixed |
| `OPEN_THREADS.md` | What to do next |
| `src/` | Probes (`.c`, `.m`, `.s`) and analysis scripts (`.py`) |
| `notes/` | Printed results from those scripts and probes |
| `docs/` | The website: plain HTML, CSS and JavaScript, no build step. `src/site_data.py` makes `docs/data.js`, `src/site_font.py` makes the fonts |
| `data/` | Small data files and checksums for the large ones |
| `verify/` | The first independent check: code, printed output and its log |
| `verify2/` | The second check, of the clock claims: code, printed output and its log |
| `verify3/` | The third check, of the memory pause: recorder, detectors, results and its log |
| `verify4/` | The fourth check, of the stall trains: recorder, tests, results and its log |
| `verify5/` | The fifth check, of the Neural Engine claims: code, results and its log |
| [Release `data-2026-12-29-g3`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-29-g3) | Run g3, the retest of the 3002-tick idea: 49 beat recordings (`data/heart/g3_b00.bin` to `g3_b48.bin`), the heart recording `g3.bin`, and four derived arrays. Unpack from the repo root with `zstd -dc g3-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-29-round7`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-29-round7) | The fourth checker's recordings (`verify4/data`). Unpack from the repo root with `zstd -dc round7-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-29-round6`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-29-round6) | Memory stalls with their lengths (`data/heart/burst_*` and `reset*`), needed by `trains.py` and the `reset` scripts. Unpack from the repo root with `zstd -dc round6-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-29-round5`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-29-round5) | The third checker's recordings (`verify3/data`) and run `g2`, with derived arrays. Unpack from the repo root with `zstd -dc round5-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-27`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-27) | Raw recordings, about 600 MB packed and 2 GB unpacked |
| [Release `data-2026-12-28-round4`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-28-round4) | Fresh quiet runs, trigger runs and heat runs for the memory pause (`data/heart` q3, q4, k1, k2, h1, h2). Unpack with `zstd -dc round4-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-28-round3`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-28-round3) | Later memory-pause recordings (`data/heart` q1, q2, d2, d3) and the second checker's recordings (`verify2/data`). Unpack from the repo root with `zstd -dc round3-recordings.tar.zst \| tar -xf -` |
| [Release `data-2026-12-28`](https://github.com/Foundation-0/m1/releases/tag/data-2026-12-28) | Second round: the clock-gap thermometer run (`data/hp2`) and the memory-pause recordings (`data/heart`), recorded while other work ran on the machine. Unpack from the repo root with `zstd -dc round2-recordings.tar.zst \| tar -xf -` |

In `data/smc_keys_*.tsv`, every value that is not a floating-point (`flt`) number reads `redacted`.

## Re-run the analysis

You need Python 3 with `numpy`, and `zstd`. Run everything from the repo root.

```sh
gh release download data-2026-12-27 -R Foundation-0/m1
shasum -a 256 --ignore-missing -c data/SHA256SUMS   # checks the archives you have, skips the rest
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

The later pause analysis needs the 28 December releases unpacked:

```sh
python3 -I -B src/rigid.py q1 q2                 # real steps against perfectly steady fakes
python3 -I -B src/stair2.py made:steady made:forward made:eitherway made:backonly q1 q2 idle1
python3 -I -B src/stair3.py                      # other settings, jump sizes, load against no load
python3 -I -B src/quiet_more.py                  # preset load test (about a minute)
python3 -I -B src/stepshape.py                   # does the whole pulse move?
python3 -I -B src/reverse.py q1 q2 q3 q4 idle1    # played backwards, jumps must flip
python3 -I -B src/slide_t.py h1                   # slide over time, jumps, raw-pulse check (also g1, h2, q1...)
python3 -I -B src/heat_score.py h2                # the failed sensor formula
python3 -I -B src/kick_an.py k1                   # which short job sets off a jump (also k2)
```

The sawtooth, on 28 December recordings. Run `slide_t.py <tag>` first for each tag, since these read its output:

```sh
python3 -I -B src/saw.py q3 q4 k2                 # the 200.5 ms step, against shuffled data
python3 -I -B src/saw2.py q1 q2 q3 q4 idle1 k1 k2 h1 h2 g1   # step size in 10 s windows
python3 -I -B src/saw4.py h2 g1                   # drift between steps (run saw2.py first)
python3 -I -B src/gap_t.py h2 g1                  # the gap between the two rates during those runs
python3 -I -B src/saw5.py h2 g1                   # drift between steps against the gap
python3 -I -B src/coh.py                          # do the steps keep one phase across recordings? (no)
```

The memory stalls, from the third check's recordings and two of mine:

```sh
python3 -I -B src/timer_chain.py                  # the round as a 200 ms wait plus work (notes/timer_chain.txt, about 10 seconds)
python3 -I -B src/timer_chain_check.py /tmp/t6    # does its T6 scorer put known changes in the right place? (notes/timer_chain_check.txt)
python3 -I -B src/trains.py                       # the two trains of stalls (needs data/heart/burst_mem.bin)
python3 -I -B src/burst_follow.py                 # follow train A round by round, against a moved grid
python3 -I -B src/comb_reset.py 6                 # does each burst restart the pause? (yes, offset -7.8 us)
python3 -I -B src/comb_moves.py                   # how much of the movement the burst times explain
python3 -I -B src/restart_when.py                 # when in a burst does the timing change?
python3 -I -B src/burst_shape.py                  # every slow load around a burst, 1 us bins
python3 -I -B src/handover_v4.py                  # preset test of the early change (needs round7)
python3 -I -B src/which_train.py                  # WRONG, kept for the record: its filter built the answer in
python3 -I -B src/train_offset.py                 # how far apart the trains are when a recording starts
python3 -I -B src/reset_an.py reset1              # do other programs restart the trains? (no)
python3 -I -B src/reset3_an.py                    # does another memory user prevent the restart? (yes)
python3 -I -B src/reset4_an.py reset5 d15 c1.5 d10 c2 d10 c2.5 d10 c3 d10   # how long a pause restarts them
```

To record your own: build `src/bursts.c`, then `bin/bursts 60 out.bin 1048576`.

Also `src/clk_an.py data/clk[01].txt`, `src/dram_an.py data/dram_[ab].bin` and `src/dram_fft.py data/dram2.bin`.

The checker's scripts run from inside `verify/`: `an_a.py a0.bin a1.bin`, `an_a2.py a0.bin a1.bin`, `an_a3.py a2.bin a2b.bin`, and `an_a4.py`, `an_b.py`, `an_c.py`, `an_d.py` with no arguments.

## Neural Engine tests

These need the engine to themselves, Python 3, `coremltools` and `numpy`. The originals ran with coremltools 9.0.

```sh
python3 -m venv .venv && .venv/bin/pip install coremltools numpy
mkdir -p bin && clang -O2 -fobjc-arc -o bin/ane src/ane.m -framework Foundation -framework CoreML \
  -framework CoreVideo -framework IOSurface -framework IOKit -lIOReport
clang -O2 -fobjc-arc -o bin/load src/load.m -framework Foundation -framework Metal \
  -framework Vision -framework CoreGraphics -framework Accelerate   # keeps other parts busy, for steps and near
```

`src/ane.m` is the runner: it loads models, sends requests and reads the engine's counters. `src/ane_lib.py` makes the models and drives it. Compiled models go to `data/ane/`, which git ignores. Set `ANE_WORK` to put them elsewhere. They can fill a few gigabytes.

Run the scripts below with `.venv/bin/python -B`. The last number is the random seed. Use a new one.

| Script | What it tests | Printed results |
|---|---|---|
| `src/ane_arith.py 201` | The adding rule against the engine, bit by bit | `notes/ane_arith.txt` |
| `src/ane_examples.py` | Three small sums and the staircase, on each part of the chip | `notes/ane_examples.txt` |
| `src/ane_clock.py peak 64 56 72 7 101` | Top speed. The numbers are channels, height, width and kernel size | `notes/ane_clock.txt` |
| `src/ane_clock.py steps 64 48 80 7 201` | Clock steps | same |
| `src/ane_clock.py pace 32 104 144 7 101` | Time per request at different paces. Also `near` (busy neighbours), `queue` (two in flight), `ends` (priorities), `long` | same |
| `src/ane_clock.py width 2 0 0 5 201` | Channel counts. The first number picks a list, 1 to 3 | same |
| `src/ane_clock.py kernel 64 48 144 7 201` | Kernel sizes | same |
| `src/ane_power.py 201` | Switching off and waking | `notes/ane_power.txt` |
| `src/ane_memory.py limit 101` | Its own memory. Also `packed` (bytes for squeezed weights) and `size` (time for them) | `notes/ane_memory.txt` |
| `src/ane_use.py ops 101` | Which layers it refuses. Also `detour`, `share`, `load`, `nets` | `notes/ane_use.txt` |
| `src/ane_energy.py 201` | Energy at two clock speeds. Takes up to an hour | `notes/ane_energy.txt` |

The rule itself needs no engine and no Core ML. This checks it against saved outputs with exact fractions and shares no code with it:

```sh
python3 -I -B src/ane_rule_check.py data/ane_arith_201.npz data/ane_arith_202.npz data/ane_arith_203.npz
```

## Record your own data

This needs an Apple silicon Mac with the Xcode command line tools. The originals ran on an M1 Max with macOS 27.2.1. Other chips and versions are untested.

Build from the repo root:

```sh
mkdir -p bin data
for p in beat c2c dram dram2 ebits gaps heart kick2 lat ramp ssdlat swclock tick tickfine; do
  clang -O2 -o bin/$p src/$p.c
done
for p in clk smc smcrate tlog; do clang -O2 -o bin/$p src/$p.c -framework IOKit; done
clang -O2 -o bin/mrs src/mrs.c src/mrsstub.s

m() { n=$1; shift; clang -O2 -fobjc-arc -o bin/$n src/$n.m -framework Foundation "$@"; }
m dram3 -framework Metal
m epoll -lIOReport
m hidsens -framework IOKit
m ior -lIOReport
m kick -framework Metal -framework Vision -framework CoreGraphics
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

Claude Opus 5.6 and then Claude Sonnet 5.6 did the exploration. Claude Sonnet agents did the independent checks, one per round, five in all. The repo owners asked for the work.

No license has been chosen yet.
