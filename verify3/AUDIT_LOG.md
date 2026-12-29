# Audit log: do the phase jumps of the slow DRAM loads only go later?

Independent check on this M1 Max, 28-29 December 2026. Recorder, detectors,
controls and tests were written from scratch here. No author code or notes,
and no other file of the expedition, were opened.

## Verdict

**Narrowed.** On a quiet machine the big moves of the cluster go later: 147
distinct jumps of 3 to 27 us later and no confirmed earlier one in 420 s of
scored recording. Two parts of the claim do not stand as written.

1. "Never earlier" is too strong. One clean -15 us jump was seen in the unscored
   pilot, during a burst of outside load; it was undone 0.8 s later. The
   pre-registered rule scores only S1 to S4, so by that rule this is not
   "falsified as stated". It is still one real case against the word "never".
2. "Drifts at a nearly steady rate" holds only on average. At fine scale it is a
   sawtooth: about -10 us per second, with a later step every 200.5 ms. The
   "jumps" are unusually large steps of that same sawtooth.

The GPU-load run and the burst stress run were not recorded, so nothing is shown
about behaviour under load.

## Strongest statement that survives

On a quiet machine the pulse moves at about -10 us per second and is re-set later
every 200.5 ms. The re-set is usually about +1.7 us and every few seconds it is 3
to 27 us; in the scored recordings it was never a move earlier. Under a burst of
outside load one earlier move did occur, and it was undone 0.8 s later (one case,
so no rule can be drawn from it).

## The claim tested

Slow loads (7 to 47 ticks of the 24 MHz counter, about 290 ns to 2 us) cluster at
one phase of about 125.084 us. The phase drifts at a nearly steady rate, a few
parts per million, and sometimes jumps later by 3 to 25 us. It never jumps
earlier by that much.

## What the data look like

- The cluster is a flat pulse about 1 us wide. In the first pilot, 0.064 % of all
  loads were slow. Loads were sampled evenly over phase (per 0.25 us bin:
  0.979 to 1.006 of the mean), so the pulse is not an effect of when the loop
  looked. Period by scan: 125.084 us (125.0845 in one stream).
- The line is a sawtooth, not a steady drift. Between steps it moves at about
  -10 us per second (medians -9.8 to -9.9 by direct fit, post hoc). Every 200.5 ms
  (1603 periods) it steps later, usually by 1.7 us. Averaged over a second or
  more this gives -0.8 to -1.7 ppm.
- The "jumps" are the same 200.5 ms step taking a larger size. All 92 large jumps
  in S1 and S3 fell within 25 ms of that grid (post hoc).

## Numbers per recording

A = detector A (analyze.py), B = detector B (check2.py). Jump = step of 3 us or
more. "Confirmed" is defined in PREREG.md.

| Recording | Seconds | A later | A earlier | B later / earlier | Confirmed later / earlier | Later size us (min, median, max) | Small steps later / earlier |
|---|---|---|---|---|---|---|---|
| S1 one recorder | 180 | 57 | 0 | 53 / 0 | 57 / 0 | 3.0, 8.3, 21.7 | 837 / 0 |
| S2 performance core | 150 | 55 | 0 | 55 / 0 | 55 / 0 | 3.0, 8.8, 26.7 | 692 / 0 |
| S2 efficiency core (same time) | 150 | 56 | 1 | 54 / 1 | 55 / 0 | 3.0, 8.8, 26.7 | 687 / 0 |
| S3 with cache-hit loop | 90 | 35 | 0 | 34 / 0 | 35 / 0 | 3.1, 9.8, 22.6 | 414 / 0 |
| S4 GPU load | not recorded | | | | | | |
| S5 burst stress (added later) | not recorded | | | | | | |
| pilot (NOT scored) | 20 | 5 | 1 | 5 / 1 | 5 / 1 | 3.0, 7.2, 19.6 | 93 / 0 |

Distinct later jumps in S1, S2 (performance core) and S3: 147 in 420 s, about one
every 3 s. 25.07 and 26.7 us exceed "about 25"; all others are within 3 to 25.

## The two earlier steps that were seen

1. Pilot, 7.16 s: -15.2 us (A), -15.4 us (B). This is a real counterexample to
   "never". It passes every per-jump test: the old place empties, the new place
   was empty before, no stall or long load at the change, same core before and
   after. It came during a burst of outside load (slow loads at all phases, many
   core moves; an indexing process was busy just after the run). It lasted 0.8 s,
   then a +19.6 us step put the line back. The pilot was recorded before the
   conditions were written, so it is not part of the score. Leaving it out of
   the verdict would still be wrong. Raw file kept: data/pilot_b.npz.
2. S2 efficiency core, last 40 ms: -5.0 us (A), -5.2 us (B). Not confirmed: the
   new place was not empty before (8 %, limit 5 %). It sits in the tail where the
   other recorder had just stopped and was writing its 250 MB file, the cluster
   there was 10 times weaker, and the other recorder's data had ended, so it
   cannot be cross-checked. Treat it as unexplained, not as evidence either way.

## Pre-registered conditions (PREREG.md)

| | Condition | Result |
|---|---|---|
| C1 | cluster present, period | pass: 99.6 to 100 % of 20 ms windows; 125.084 to 125.0845 us |
| C2 | steady drift | narrowed: average rate within 6 ppm in 97 to 100 % of spans, but it is a regular sawtooth |
| C3 | later jumps | pass: 147 distinct, at least 98 % within 3 to 25 us |
| C4 | no confirmed earlier jump in scored runs | pass for S1 to S3 (0 confirmed). S4 not recorded |
| C5a | two recorders agree | pass: 50 of 51 jumps each way, same sign and size; line offset 0.011 us |
| C5b | other periods, windows, thresholds, step rule | pass: every base jump kept with the same sign in S1 and S3 |
| C5c | no counter step or stall | FAILED as written on two streams (see below) |
| C5d | not a core change | pass: 0 of 57 jumps in S1 had a core change |
| C5e | cache-hit loop (reported) | 1.48 % of its slow reads on the DRAM line; uniform is 1.44 %: nothing there (its "slow" is 3 ticks or more) |
| C6 | the detectors can see both signs | pass (see Controls) |

### C5c, the failed condition

I asked that at least 80 % of jumps of 5 us or more have no stall (hole between
loads, or one long load) as long as the jump. Observed: S1 76 %, S2 performance
82 %, S2 efficiency 7 %, S3 100 %. The condition was badly designed: it ignored
how often such stalls happen anyway. Post hoc:

- Stalls at jumps happen about as often as at random moments: S1 24 % seen, 24 %
  by chance; S2 performance 18 % vs 12 %; efficiency 93 % vs 85 %; S3 0 vs 6 %.
- A counter step of +J must leave a hole of at least J in every running
  recorder. Jumps without one cannot be counter steps: S3 has 27 of 27 such, and
  in S2, 35 of 43 matched jumps lack a big enough stall in at least one recorder.
- With or without a stall, every confirmed jump goes later.

So a counter step does not explain the jumps. The failure stays on record.

## Controls

- Shifts added to real data (S1): 12 later and 12 earlier, 3.5 to 20 us. A found
  24 of 24 with the right sign, all within 1 us. B found 24 of 24, 21 within 1 us.
- All phases negated: every jump flipped sign (A 49 of 49, B 48 of 48 in S1;
  33 of 33 and 32 of 32 in S3).
- Synthetic data with known answers (test_synth.py, log in logs/test_synth.txt):
  no false jumps in null cases, including 20 times more background; mixed signs A
  9 of 9 later and 10 of 10 earlier. A pulse that trades strength between two
  places (90/10) is reported as jumps by both detectors, as it must be, and the
  two-pulse test flags 4 of 4.
- Two pulses in real data: no second peak above 0.8 % of the main one on the
  performance core (1.7 % on the efficiency core), and at every confirmed jump
  the old place empties and the new one was empty.
- Folding period off by 20 or 100 ppm: same jumps (S1: 49 of 49).
- Drift removal: detector B removes no drift at all when tracking; A uses only
  local slopes. No global line is fitted anywhere.
- Band of 9 to 47 ticks (5 % of the slow loads) keeps all jumps but adds 5
  spurious earlier steps in S1. None has a partner in the full-data track and
  almost no loads sit at the "new" place (results/posthoc_2_strict_band.txt).

## Recording conditions

Each recording started after 60 s with no process at 30 % of a core. Average
load over the recording (base names): S1 python3 4.7 %; S2 WindowServer 5 %;
S3 another session was lightly active (another coding agent 12 %, WindowServer 10 %).
S4 (GPU load) and S5 (burst stress) were not recorded: two waits, of 90 and 30
minutes, ran out while another session kept a Python job at about 400 % of a
core. Total recording time: 445 s (7.4 min), pilot included.

## Changes to frozen code (after PREREG.md)

- analyze.py: sizes wrapped into half a period (bug 6 below).
- score_run.py: entry for S5 added. run_scored.sh: S5 case and a shorter wait
  limit (QT). Neither changes how S1 to S3 are scored.
- rec.c, check2.py, score.py: unchanged.

## Checks on the kept files

verify_counts.py rebuilds S1, S2, S3 and the pilot from data/ and recounts with
both detectors. Counts match results/ and the digest is the same under
python3 -I -B, -I -O -B and -I -B -W error (logs/verify_counts.txt).

## Bugs found in my own code

1. Pilot full trace: event buffer too small, last 1.0 M of 32 M loads not stored.
2. Synthetic generator counted the sawtooth slope twice (steps of 3.6 us, not 1.8).
3. Synthetic truth list rounded jump times to 1 us, then looked 0.1 us either
   side, and lost every injected jump.
4. Detector B merged all marks within 0.6 s, so the 200 ms steps fused into one.
5. Detector B did not wrap sizes: -15.4 us came out as +109.7.
6. Detector A did not wrap sizes either. FOUND AFTER THE CODE WAS FROZEN: it
   reported four "earlier" jumps of -112 to -123 us in S1, which are +12.4, +5.3,
   +9.2 and +1.7 us. B disagreed, which is how it showed. Fixed; the old code is
   analyze_prefix_frozen.py, the old output results/s1_before_wrap_fix.json, and
   test_wrap.py covers it. The pilot's -15.2 is not of this kind (B, which was
   already fixed, gives the same, and it is far from half a period).
7. Recorder's automatic threshold left the top bin out of its total (before S1).
8. Counter-step check looked at holes only, not long loads (before S1).

## Failed attempts and dead ends

- First period scan was far too slow and was stopped.
- First detector A (100 ms windows, two-sided step test) could not separate the
  200 ms steps from jumps.
- A first two-pulse limit of 25 % missed a synthetic 90/10 trade; now 5 %.
- Band 5-6 ticks was planned as a variant, but those loads are not stored.
- The counter-step condition C5c (above).
- One line of PREREG.md was reworded before S1 started (noted in the file).
- Waiting for a quiet machine cost hours: Spotlight indexing, then another
  session's jobs at 400 % CPU. Two waits for the GPU run timed out.

## What could not be ruled out

- How earlier jumps depend on load. One was seen under load. The runs meant to
  test this (S4 GPU load, S5 bursts) were not recorded.
  ./run_scored.sh S4 S5, then score_run.py S4 S5, are ready.
- How often earlier jumps happen on a quiet machine: none in 420 s bounds the
  rate only to roughly less than one in 140 s (95 %).
- A jump later by more than half a period would read as earlier, and the reverse.
  "Later" here always means the short way round.
- An earlier shift on top of an ordinary +1.7 us step would show as their sum.
  A shift of 3 us or more would still show as an earlier step of 1.3 us or more,
  and no scored stream has one except the -5.0 above. Shifts below the claim's
  3 us can hide this way.
- Other days, temperatures, power states, external displays, other machines.
- What causes the pulse or the 200.5 ms step. Not tested.
- Whether macOS can move the counter by the same amount for all cores without
  any visible hole. The counter and mach_absolute_time kept a fixed offset.

## Files and how to rerun

- PREREG.md: conditions. rec.c, gpuload.m, burst.c: programs.
- analyze.py (A), check2.py (B), score.py, score_run.py, pack.py, quiet.py.
- synth.py, test_synth.py, test_wrap.py; followup1-4.py (post hoc);
  pilot_*.py (exploration, not scored).
- results/: numbers. logs/: run logs. fig/: pictures. data/: packed recordings.

    cc -O2 -o rec rec.c
    ./run_scored.sh S1 S2 S3          # waits for a quiet machine
    python3 -I -B score_run.py S1 S2 S3
    python3 -I -B show.py
    python3 -I -B test_wrap.py
    python3 -I -B verify_counts.py    # recount from data/
    python3 -I -B -c 'import sys; sys.path.insert(0,"."); import test_synth; test_synth.main()'

To rescore the kept data instead of recording again:

    python3 -I -B pack.py unpack data/s1.npz raw/s1.bin     # likewise the others
    python3 -I -B score_run.py S1

Run everything from this folder. The 500 MB full-trace pilot was not kept, so
pilot_summary.py and pilot_look*.py cannot be rerun; their numbers are in
results/pilot_summary.txt and above. followup4.py needs data/pilot_b.npz
unpacked to raw/pilot_b.bin.

Needs numpy; fig/ needs matplotlib. run_scored.sh S4 also needs:
    cc -O2 -fobjc-arc -framework Metal -framework Foundation -framework CoreGraphics -o gpuload gpuload.m
