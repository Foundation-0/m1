# Pre-registration

Written before any recording. Time written: 2026-12-29 02:01:36 CST.
Later sections are added at the end, each with its own time. Earlier text is not edited.

## Words used

- Tick: one step of the system counter, 1/24,000,000 s (41.7 ns).
- Pass: one turn of the loop. One dependent load, then a counter read that must wait for the load.
- Held load: a pass of 30 ticks (1.25 us) or more. Its end is the counter read. Its start is end minus length.
- Comb: four held loads whose starts are about 120 us apart.

## Recording budget

Under 480 s in total, all runs counted. Planned: pilot 20 s, main run S1 70 s, core run S2 45 s,
pause run S3 about 145 s, control run S4 about 45 s. Total about 325 s.

## Pilot (not scored)

20 s, one memory loop and one cache loop on two performance cores.
Used only to set the finder (spacing window, record threshold) and to check event rates.
No verdict uses pilot data.

## Test 1: claim 1 (patterns A and B). Data: S1.

The finder is frozen after the pilot. Combs are split into two families by tooth length only.
Each family gets a period by least squares against a whole-number round index.

Verified needs all of:
- 1a. Two families. One period is 200.4975 +/- 0.0005 ms, the other 200.5100 +/- 0.0005 ms.
  Their difference is 12.5 +/- 0.2 us.
- 1b. Held-out: a grid fitted on the first half of S1 predicts the second half. At least 0.90 of
  predicted teeth have a held load starting within 3 us. Matched null: the same grid shifted by
  20 sham offsets. No sham offset hits more than 0.10.
- 1c. Median tooth spacing 120 +/- 1 us. Median tooth lengths within 0.5 us of 4.2, 4.2, 4.2, 2.3 (A)
  and 5, 5, 5, 3 (B).

Narrowed: 1a and 1b pass and something in 1c does not.
Failed: no periodic family, or a period off by more than 0.005 ms, or held-out hit fraction under 0.5.
Also reported, with no pass mark: the share of all held loads that A and B explain.

## Test 2: claim 2 (cache loop does not see them). Data: S1.

For every tooth the memory loop sees, look for a slow pass in the cache loop that overlaps the
tooth widened by 1 us on each side. Sham: the same windows shifted by +37.7 ms and by -53.3 ms.

Verified: cache loop hit fraction for passes of 1.25 us or more is at most sham + 0.02, and for
passes of the record threshold or more is at most sham + 0.05. The two loops must be on different
cores, and the cache loop must be running through the windows.
Failed: cache loop hit fraction over 0.2. Anything between: narrowed.

## Test 3: claim 3 (restart after a pause). Data: S3 and S4.

S3: pauses of 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0 s, four of each (two sleeping, two busy-waiting
on the counter with no memory traffic), in a seeded random order, with 2.0 s of loading between pauses.
Periods are taken from S1. For each pause, e is the phase of a pattern after the pause minus the phase
predicted from before it, wrapped to half a period either side.
- Continued: |e| under 50 us for both A and B.
- Restarted: |e| over 200 us for A or B, and at the resume B follows A by 0.4 to 0.6 ms
  (first round after resume, corrected by 12.5 us per round).
- Other: anything else. A pause with no comb found before or after is listed as not scored.

Verified: pauses of 2.0 s or less all continue, and pauses of 2.5 s or more all restart, with at most
one exception in each group.
Narrowed: a threshold exists but is elsewhere, or only one kind of pause restarts.
Failed: long pauses do not restart, or short pauses often restart.

S4 (control): a second process walks its own 1 GiB chain without stopping, while the recorder
pauses 3, 4 and 6 s (sleep and busy-wait). Pass: no restart at all. Fail: any restart.

## Test 4: claim 4 (short stall near 125.08 us). Data: S1.

Short passes: 7 to 48 ticks (0.29 to 2.0 us). Phase is taken from the end of the pass.
Period search from 124.0 to 126.0 us. Power is summed over the stretches between successive A combs,
so each stretch has its own free phase. A jump is the phase just after an event minus just before,
positive meaning later.

Verified needs all of: the peak is at 125.08 +/- 0.02 us; peak power is at least 5 times the 99.9th
percentile of power at periods more than 0.3 us from the peak; median jump at A is +1.2 to +2.2 us
with at least 0.70 of jumps positive; median jump at B is within 0.4 us of zero; median jump at sham
times is within 0.4 us of zero.
Narrowed: the periodic stall is there but a jump number differs. Failed: no periodic peak.

## Probe: performance core against efficiency core. Data: S2.

A memory loop on a performance core and a memory loop on an efficiency core run at the same time,
with a cache loop on an efficiency core. Same finder.
Lengths differ if, over teeth seen by both, the median of (E length minus P length) is over 0.2 us in
size and its bootstrap 95% interval excludes zero. This is reported raw, and again after taking each
core's median pass length off its holds. Periods differ if they are more than 0.2 us apart and more
than 3 combined standard errors apart. The E loop must be shown to have run on efficiency cores.

## Amendment 1, after the pilot and before S1. Time: 2026-12-29 02:07:10 CST.

The finder is now frozen (see the constants at the top of analyze.py): held loads 1.25 to 20 us, next
tooth 118 to 132 us after the last, four teeth, family A if teeth 1 to 3 average under 4.8 us.

What the pilot showed, and what I change because of it. All original tests above are still run and
reported as written.

1. Some rounds come several us late and the delay stays. So one straight grid drifts off.
   - 1a: besides the straight-line fit, I report the mean of adjacent-round intervals that lie within
     2 us of their median, with a bootstrap interval. The same +/- 0.0005 ms mark applies to it.
   - 1b: besides the straight grid, each round is predicted from the round before it (period from the
     first half). Same 0.90 mark, same 3 us, same sham offsets.
   - If a claim passes only on these added measures, the verdict is "narrowed", not "verified".
2. B follows A by under 2 ms in the pilot. A window on each side of B then has A's jump in it.
   - I keep the 40 ms per-round jump at A as written. It holds whatever A and B do together.
   - To split them: phase is referred to the 40 ms before A, then pooled over rounds in the gap
     between A and B, and in the 40 ms after B. The gap value is A alone. After minus gap is B.
     The marks are the same: A in +1.2 to +2.2 us, B within 0.4 us of zero. If B's 95% interval is
     wider than +/- 0.8 us, B is "not tested".
   - S1 is lengthened to 90 s so that the gap between A and B has time to grow.

## Amendment 2, after S1 and before S2 and S3. Time: 2026-12-29 02:10:50 CST.

S1 has been scored with the tests above. S1 showed something the claim did not say (this is found after
the fact, on S1): the short stall does not just move a little at A. After A and after B alike, its phase
sits at (first tooth start of that comb + C) mod P. I write it down now and test it on fresh data.

H4b: P = 125.0826 us and C = -7.8 us, both fixed from S1. Data: the performance-core memory loop of S2,
and S3. Windows: from 0.4 ms after a comb to the next comb or 40 ms. A window needs 5 short passes and a
resultant of 0.5.
Pass: for each family the resultant of (phase minus comb time) is at least 0.9 and above the 99th
percentile of 200 shuffles of the comb times, the measured offset is within 2 us of C, and the median
error of the restart model is smaller than that of the claim's model (phase moves +1.7 us at A, 0 at B).
Fail: resultant under 0.5 for either family. Between: partial.

S2 and S3 are also read with the frozen tests (periods, lengths). No finder setting changes.

## Amendment 3, after S3 and S4 and before S5. Time: 2026-12-29 02:18:15 CST.

S3 and S4 have been scored as written and again with the after-the-fact rescoring in posthoc.py.
Pauses of 0.5 s already restart the patterns here, so claim 3's threshold did not hold on this run.

S5 (exploratory, no pass mark for the claim): where is the threshold on this machine today?
Busy-wait pauses of 0 (sham), 3, 30, 100 and 250 ms, eight of each, random order (seed 57, in
data/s5_schedule.txt), 1.1 s of loading between. Scored with posthoc.py. A restart is the same rule
as test 3. The sham shows how often the rule says "restarted" when nothing stopped.
