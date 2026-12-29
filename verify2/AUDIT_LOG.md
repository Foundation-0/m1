# Audit log: two clock claims on one M1 Max

Date: 2026-12-28. macOS 27.2.1, no root, AC power. All code written for this audit, in `src/`.
The author's code and notes were not opened.

## Verdicts

| Claim | Verdict |
|---|---|
| 1. CNTVCT is forced into step with a 32,768 Hz beat, with a free 24 MHz source in between | VERIFIED, with small exceptions listed below |
| 1b. Therefore two crystals | DOES NOT FOLLOW. What follows: two frequency sources not locked at a fixed ratio |
| 2. Frozen thermometer model predicts the difference, typical miss about 1.8 Hz | FALSIFIED on fresh data |
| 2b. The difference moves with heat | VERIFIED (observation only, no working predictor) |

Prior work was not searched, so treat all of this as known (N0).

## Claim 1: what was tested

"Held" means a value lasted two ticks. "Skip" means a value was never seen.

**Position (exact, over the recorded ticks).** A scanner looked at every tick with no assumption about
where events fall. Two threads on two cores (P with P, then P with E) watched the same instants.
All 46,875 possible offsets were tried, asking for held at B(n)+c and missing at B(n)+c-1, where
B(n) = floor(n*46875/64).

- c = 0 is the best offset. In events seen by both cores it holds 98.9% (P+P) and 99.7% (P+E).
- The runner-up (-13916, a shift of 19 beats) shares 63 of 64 boundaries and scores 63/64 of the best.
  This is what exact alignment predicts.
- The median offset scores 0.000.
- Held ticks followed 732-tick beats in every one of 3,053 and 2,801 cases.
- Skips followed 733-tick beats in 99.3% of cases (19 of 3,059 and 21 of 2,745 did not).
- A branch-free recorder times a held tick at exactly 2.00 ticks.
- Events away from a boundary were mostly seen by one core only (my reader stalling).
  A few were seen by both, in short bursts. These are not explained.

**Rate difference (sampled, four runs of 120 s, then two more).**

| Run | Heat | Mean difference, Hz | ppm |
|---|---|---|---|
| r1 | idle, CPU, idle | 100.1 | 4.17 |
| r2 | GPU 60 s | 105.4 | 4.39 |
| r3 | memory, CPU | 107.9 | 4.50 |
| r4 | mixed | 104.5 | 4.36 |
| r5 | CPU, idle | 101.0 | 4.21 |
| r6 | GPU, CPU | 101.7 | 4.24 |

Range over r1 to r4 in quarter-second windows: 87 to 121 Hz. Three estimators agree to 0.15 Hz rms on
r1 to r4: a model fit, the line near 13,824 Hz, and a line in the raw event rate that does not use the
schedule at all. Synthetic data with 107.3, 83.0 and 0 Hz gave back the right answers. Shuffled events
gave chance.

**Held-out prediction (sampled).** Fit on 0.25 s, predict the next 0.25 s, 120 pairs per run.
Exact three-way accuracy (held, skip, neither):

- two rates, fitted: 0.767 to 0.774 (lowest single window 0.689)
- one crystal (difference 0): 0.509 to 0.511
- sign flipped: 0.511 to 0.512
- fit on permuted codes: 0.509 to 0.512 (highest single window 0.541)
- always "neither": 0.510 to 0.512

**Why 0.77 and not 1.** The edges are soft. The chance of an event goes from 0.15 at 0.15 tick outside
the predicted edge to 0.86 at 0.15 tick inside. That is about 0.14 tick (6 ns) rms if Gaussian.
Both cores see the same outcome, so this jitter is in the clock path and not in the reader.
It also explains the exceptions: about 0.4% of events in the "wrong" beat length, and about 0.1% each
of three-tick holds and two-value skips.

**Slip.** The fitted phase runs one way at a steady rate: 11,981 to 12,922 ticks in 119.8 s,
with 0.03 tick rms surprise from one window to the next.

**Count closure (PARTIAL sub-check).** Held minus skipped, summed over every beat, should equal the line.
On 1 s of contiguous two-core data: 115 to 117 Hz against 111.6 at idle, and 93 against 101.0 under GPU
(97 and 86 without the stall filter). Right sign and size, not exact. Hidden values away from boundaries
(about 100 to 400 per second) are most likely reader stalls. I cannot prove that from timing alone.

## Claim 1: other explanations

| Explanation | Result |
|---|---|
| Reader artefact or loop period | Excluded. Positions are fixed in counter value, and two cores agree |
| Interrupts, power states | Excluded as the source. They do not lock to counter value mod 46,875 |
| Aliasing | A whole extra multiple of 32,768 Hz would need extra ticks in every beat. Not seen |
| Spread spectrum | A bounded wobble cannot give one-way slip of 12,000 ticks. A small one under the 6 ns jitter is not excluded |
| One crystal, divider or locked PLL with a ratio other than 46875/64 | Would give a fixed difference. It moves 34 Hz with load, so excluded for any fixed ratio |
| One crystal, ratio retuned by firmware | NOT excluded. No steps above 1.0 Hz between neighbouring 0.25 s windows |

**Two crystals?** The timing shows two rates whose ratio is not fixed. Both are very steady over short
times (neighbouring 0.25 s windows differ by about 7 to 8 parts in 1e9), so each is a good oscillator.
It does not show that either is a quartz crystal, which chip it sits on, or which one is wrong against
true time. "24 MHz is 4.4 ppm fast" holds only relative to the 32,768 Hz beat.

## Claim 2: the frozen model, scored as given

difference = 152.747863 - 1.006945 * T, T = TVV0 through a 6 s first-order filter.
Sensor logged at 10 Hz from 35 s before each recording. 1 s windows.

**r1 to r4 pooled (479 windows).**

| Predictor | rms Hz | mean abs Hz |
|---|---|---|
| frozen model | 21.5 | 16.7 |
| unlagged sensor | 21.7 | 17.2 |
| sensor shifted by 5 to 60 s | 21.0 to 24.8 | 16.8 to 20.5 |
| one constant (best for this data) | 7.6 | 6.1 |
| each run's own mean | 7.0 | 5.3 |

Bias of the frozen model: -16.6 Hz. Window length (0.25, 1, 5 s) makes no difference.

**Per run.**

| Run | frozen rms | own-mean constant rms | correlation |
|---|---|---|---|
| r1 idle, CPU (cool start) | 3.2 | 8.4 | +0.99 |
| r2 GPU 60 s | 33.6 | 10.2 | +0.04 |
| r3 memory, CPU | 20.7 | 2.5 | +0.88 |
| r4 mixed | 16.8 | 4.2 | +0.86 |
| r5 CPU, idle (recorded later) | 4.4 | 8.0 | +0.98 |
| r6 GPU, CPU (recorded later) | 21.5 | 6.5 | +0.64 |

So the model is good in the narrow case of a cool start with CPU load only (3.2 and 4.4 Hz, about half
the error of a constant, still not 1.8). After or during GPU load it is far worse than a constant.

**Why.** TVV0 follows a hot part of the chip and reached 100 C under GPU load. In r2 the difference fell
from 107 to 87 Hz and then climbed back to 121 Hz while TVV0 was still rising. One sensor with one lag
cannot do that. It looks like two parts in different places warming at different speeds (a reading of
the plot, `out/series.png`, not a tested fact). The response takes seconds, so heat rather than supply
voltage.

## Exploratory (not the claim; refits)

- TVV0 refit, 6 s lag: the slope changes with the data used (-0.06, -0.38, -0.12). No stable coefficient.
- All 210 usable temperature keys, chosen on two runs and tested on the other two: none transfers
  (test rms of the top picks 13.7 to 29 Hz). Best in hindsight: 3.3 Hz (TaLP, 20 s) on one split only.
- Repaired idea, two temperature terms with different lags. Leave one run out on r1 to r4: 9.5 Hz (two
  TVV0 lags) and 9.6 Hz (TVV0 plus one other key) against 8.0 Hz for a constant. Not supported there.
- Both repairs were then frozen (`out/frozen_repair.json`, sha256 061b2b89..., 20:47:38) before r5 and r6
  were recorded. r5: A 7.5, B 5.2, constant 8.0. r6: A 3.7, B 5.7, constant 6.5.
  B is TVV0 at 12 s plus TC41 at 20 s: 80.2132 - 0.9358*T1 + 1.5537*T2.
  This is a lead to test on another day. It is not a result.

## Bugs in my own code (kept on record)

1. A counting loop with a branch mis-timed held ticks (1.3 to 2.2 ticks). Branch-free reading gives 2.00.
2. The first long recorder's burst covered only 30 ticks, so it missed 99.9% of beats.
3. The first offset scan tested one event type at a time, so 732 looked as good as 0. It also counted
   reader stalls as skips. Fixed with a joint test, a neighbour-run filter and two observers.
4. The long recorder's classifier was one-sided: it kept skips in 732-tick beats and threw away the mirror
   case. Its held-minus-skip rate reads 33 to 115 Hz low (predicted 26 to 103). Not used for any verdict.
5. The first closure recorder found only half the held ticks. The next accounting dropped two-value jumps.
6. Unclosed files made output differ under `-W error`. Fixed.
7. One small JSON copy was written to /tmp by mistake and then deleted.

## Runtime check

controls, anl_claim1, anl_claim2, anl_scan, anl_full, score_new and repair give identical output under
`python3 -I -B`, `-I -O -B` and `-I -B -W error` (`out/parity.txt`, `out/parity2.txt`; the two lines that
differ in `parity.txt` were fixed and rerun in `parity2.txt`).

## Limits

One machine, one session of about 40 minutes. Other programs were running (Spotlight indexing near one
full core at the start). "Idle" still includes one core spinning in my recorder. No sleep or wake, no
battery, no outside time reference, no second Mac. The meaning of TVV0 is not known to me.
SMC access was read only (selector 2, with data8 9, 5, and 8 to list key names).
Raw contiguous data (770 MB) was deleted after analysis. `src/full.c` regenerates it.

## How to rerun (from this folder)

    mkdir -p data/full out
    clang -O2 -o out/scan src/scan.c
    clang -O2 -o out/probe src/probe.c
    clang -O2 -o out/full src/full.c
    clang -O2 -o out/check2 src/check2.c
    clang -O2 -o out/smc src/smc.c -framework IOKit -framework CoreFoundation
    clang -O2 -fobjc-arc -o out/load src/load.m -framework Foundation -framework Metal
    ./out/scan 150 data/scan_pp pp
    ./out/scan 150 data/scan_pe pe
    python3 -I -B src/anl_scan.py
    ./src/runall.sh
    python3 -I -B src/anl_claim1.py
    python3 -I -B src/anl_phase.py
    python3 -I -B src/anl_claim2.py
    ./out/full 4 data/full/idle
    ./out/load "gpu:14" data/full/gpu_phase.csv &
    sleep 7; ./out/full 4 data/full/gpu; wait
    python3 -I -B src/anl_full.py
    python3 -I -B src/repair.py
    ./src/run.sh r5 "idle:30,cpu:30,idle:20,cpu:20,idle:20"
    ./src/run.sh r6 "idle:20,gpu:35,idle:20,cpu:25,idle:20"
    python3 -I -B src/score_new.py r5 r6

The saved scan and recording files in `data/` are the ones behind the numbers above.
