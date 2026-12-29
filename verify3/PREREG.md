# Pass and fail conditions, written before the scored recordings

Written 2026-12-28 22:36:52 CST. Only the 25 s pilot (two files, raw/pilot_*) had been recorded.

## What the pilot had already shown (so these conditions are not blind to it)
- The slow loads form a flat pulse about 1 us wide, period 125.084 us.
- The line is a sawtooth: inside 200 ms teeth it drifts at -10 us per second,
  then steps later by about 1 to 3 us.
- Larger steps sit on top: +7, +14, +20, +3 us, and one of -15 us (earlier)
  during a burst of outside load, which came back 0.8 s later.
So I already had reason to doubt "never earlier". The pilot is not scored.

## Words
- phase: (counter time of the load) mod 125.084 us. Positive change = later.
- step: a discontinuity of the phase. jump: a step of at least 3.0 us either way.
- confirmed jump: detector A (analyze.py) has it; detector B (check2.py) has a
  step of the same sign, at least 2 us, within 0.15 s; the old place empties
  and the new place was empty (not two pulses trading strength: under 5 % left
  behind); the windows around it are no more than 0.1 s apart.
- excursion: an earlier jump undone within 5 s by a later one (net within 5 us).

## Recordings (quiet wait of 60 s before each; about 9 min in all with pilot)
S1 one recorder, performance core, 180 s.
S2 two recorders at once (performance and efficiency core), 150 s.
S3 DRAM recorder plus a cache-hit loop at once, 90 s.
S4 DRAM recorder while my own GPU job loads memory, 100 s.

## Conditions
C1 cluster: in each DRAM recording (efficiency-core one reported apart),
   at least 80 % of 20 ms windows have z >= 5, and the best fold period is
   125.084 +- 0.004 us.
C2 drift: average rate between jumps within +-6 ppm in at least 90 % of spans
   of 1 s or more. "Nearly steady" is narrowed if the line is a regular
   sawtooth with steps of 1 us or more (steady only on average).
C3 later jumps: at least 10 confirmed later jumps pooled, and at least 80 % of
   them between 3 and 25 us.
C4 never earlier: no confirmed earlier jump in S1-S4. One is enough to fail.
   A burst of outside load is not an exemption. Excursions are reported as
   such but still count.
C5 artefacts (needed before any earlier or later jump is believed):
   a two recorders: at least 90 % of jumps (>= 3.5 us) in each appear in the
     other within 50 ms, same sign, size within 1 us.
   b fold period +-20 and +-100 ppm, windows 30 and 50 ms, cut 0.8 us,
     two-sided step rule: at least 90 % of jumps kept with the same sign.
     Bands 8-47 and 9-47: at least 70 %.
   c counter step or recorder stall: at least 80 % of jumps of 5 us or more
     have no stall as long as the jump at the moment of change.
   d core: jumps also happen with no core change.
   e cache-hit loop: reported. Expected: its slow reads sit near the DRAM line
     at less than 3 times the uniform share. If not, the pulse is not specific
     to DRAM loads, which would be a finding about cause, not about the claim.
C6 detector competence: on S1 with 24 known shifts added (+-3.5, 5, 10, 20 us)
   A finds at least 90 % with the right sign and size within 1 us, B at least
   80 % with the right sign; with every phase negated, at least 90 % of jumps
   flip sign. Synthetic data (test_synth.py): no false jumps without jumps,
   both signs found.

## Verdict rule
- INCONCLUSIVE if C6 fails, or fewer than 10 confirmed jumps in all (both signs
  counted together).
- FALSIFIED AS STATED if C4 fails while C5 and C6 hold. I will then say what
  narrower statement survives, with counts.
- NARROWED if C4 holds but C2 or C3 (or the size range) fails.
- VERIFIED only if C1 to C6 all hold, and then only for the time recorded.

## Code frozen at (sha256, first 16 hex)
  analyze.py  de51087fcf9554bb
  check2.py  f8e56ea2a7f659c9
  score.py  9bcc622fc8a0463d
  score_run.py  48bef865c3bb5fe6
  rec.c  8643ee7f2921c1f1
  run_scored.sh  ff8c4eb9f5259349

Any later change to these files is listed in AUDIT_LOG.md with its reason.

Wording of the INCONCLUSIVE line made exact at 2026-12-28 22:38:37, before S1 had started.

## Addendum, 2026-12-28 23:20:13: one more recording, decided after S1-S3 were scored
S1-S3 showed no confirmed earlier jump. The one earlier jump I have (pilot)
came during a burst of outside load. S5 tries to make that happen again:
140 s of the DRAM recorder while my own program (burst.c) applies 0.6 s bursts
of memory copying, file writing and GPU work every 4 s.
Scored with the same code and the same definition of a confirmed jump. A
confirmed earlier jump in S5 counts against "never" under load. None in S5
does not restore anything. Total recording time stays under 12 minutes.
