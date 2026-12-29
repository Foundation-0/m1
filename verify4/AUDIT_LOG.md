# Audit log: periodic memory stalls on an Apple M1 Max

Independent check from the written claims only. Own recorder, own analysis. One machine, one session
of about 20 minutes. Other processes ran the whole time (load average 6 to 13). Every result here is a
sampled measurement. None is a proof. No prior work was searched, so nothing here is claimed as new.

"us" means microseconds. A "held load" is a load that took 1.25 us or more. A "comb" is four held
loads about 120 us apart.

## Verdicts

| Claim | Verdict |
|---|---|
| 1. Patterns A and B and their periods | Failed as written in PREREG. A narrower form holds. |
| 2. A cache loop does not see them | Verified. |
| 3. Restart after a pause of 2.5 s or more, not after 2 s or less | Failed as written. Restart and second-process control hold. |
| 4a. A short stall about every 125.08 us | Verified. |
| 4b. A pushes its phase about 1.7 us and B does not | Failed. |
| Probe: performance core against efficiency core | No difference found. |

The pass and fail marks were written before each recording (PREREG.md). Earlier text there was never
edited: each older version is still the exact start of the file and matches its hash in
prereg_hashes.txt.

## Claim 1: the two patterns

What holds (main run S1, 90 s):

- Two families of combs: 431 (A) and 455 (B) over about 449 rounds.
- Spacing between teeth: A 120.0, 119.9, 120.0 us. B 120.4, 120.6, 120.7 us.
- Median tooth lengths: A 4.33, 4.38, 4.42, 2.50 us. B 5.25, 5.25, 5.25, 3.21 us.
  All are within 0.25 us of the claim.

What failed:

- A straight time grid fitted on the first half predicted 0.1% (A) and 1.1% (B) of the teeth in the
  second half. The mark was 90%. About one round in ten comes some microseconds late, and the delay
  stays. It acts like a timer that is set again each round, not like a fixed clock.
- Predicting each round from the one before (added after the pilot, before S1): A 89.98%, B 90.2%.
  Matched shifted grids hit at most 0.8%. The mark was 90%, so A misses it by a hair.

Periods in S1, mean of round-to-round intervals, with 95% intervals:

- A: 200.49786 ms (200.49780 to 200.49792). Claim 200.4975. Off by +0.36 us. Inside the 0.5 us mark.
- B: 200.51083 ms (200.51079 to 200.51087). Claim 200.5100. Off by +0.83 us. Outside the mark.
- B minus A: 12.98 us. Claim 12.5. Mark 12.5 +/- 0.2. Outside.

The straight-line fit, as first written, gave A 200.49864 and B 200.51024 ms.

Across all recordings (after the fact, results/extras.json): A 200.49746 to 200.49787 ms. B 200.51063
to 200.51090 ms. B minus A 12.9 to 13.2 us. The spread between recordings is larger than the interval
inside one, so these periods are not fixed to better than a few tenths of a microsecond.

Share of held loads: A and B explain 21% of loads held 1.25 us or more in S1. The other 79% are other
things. So the claim describes a part of the held loads, not all of them.

## Claim 2: the cache loop

S1 had a cache-only loop on a second performance core (a different core at every tooth, about 74
million passes per second). It had a held load at 0.45% of 3544 teeth. At two sham times it had one at
0.48% and 0.23%. Verified.

Added after the fact: a cache loop on an efficiency core in S2 hit 0.73% against 0.42% and 0.97% at
sham times. That loop was off its core 37% of the time, so only windows where it ran were counted.

## Claim 3: restart after a pause

S3: 32 pauses of 0.5 to 6 s, half sleeping and half busy-waiting with no memory traffic, random order.

As written, with the frozen finder:

| Pause | Kind | Restarted | Continued | Other |
|---|---|---|---|---|
| 2 s or less | busy | 5 | 1 | 2 |
| 2 s or less | sleep | 2 | 0 | 6 |
| 2.5 s or more | busy | 8 | 0 | 0 |
| 2.5 s or more | sleep | 0 | 0 | 8 |

The sleep rows broke because of a fault in my finder (see Bugs). Short pauses already restarted often
in the clean busy rows, so the claim fails as written.

After repairing the finder (posthoc.py, after the fact):

- 2 s or less: 13 of 16 restarted, 2 continued, 1 other (moved 31 and 58 us, just over the 50 us line).
- 2.5 s or more: 16 of 16 restarted.

S5 looked for the threshold (busy-wait, eight pauses each): no pause (sham) 0/8, 3 ms 0/8, 30 ms 0/8,
100 ms 0/8, 250 ms 3/8. In S3: 0.5 s 2/4, 1.0 s 3/4, 1.5 s 4/4, 2.0 s 4/4. So on this day restarts
began between 0.1 and 0.25 s and were usual from 1.5 s.

A second check with no comb finder (check2.py) agrees: 12 of 16 at 2 s or less, 16 of 16 at 2.5 s or
more, 3 of 8 at 250 ms.

What holds:

- After a restart, B follows A by a median 518 us (499 to 560, 29 restarts). "About 0.5 ms" is right.
- Second process (S4): with another process walking memory without stopping, all six pauses of 3, 4 and
  6 s continued after the repair. As written, five continued and one was "other" (a comb filed under
  the wrong family). B minus A grew steadily from 1.25 to 3.6 ms, so nothing reset it.

One thing the claim does not say: the first A after traffic resumes came anywhere from 4 to 197 ms
later. So the restart is not timed from the resume. It may happen during the pause, or after a variable
delay. I did not test which.

## Claim 4: the short stall

Part a, verified. In S1 the period search peaks at 125.0826 us. Peak power is 268. The 99.9th
percentile away from the peak is 2.5. S2 gives 125.0826 and S4 gives 125.0828. Almost all of these slow
passes are 0.29 to 0.5 us. Only 0.5% are longer.

Part b, failed.

- Jump across A, 40 ms on each side: median +3.75 us (95% interval 3.43 to 4.11), 87% positive, 431
  events. The mark was +1.2 to +2.2. Sham times gave +0.08. Later recordings: S2 +3.39, S4 +2.65
  (interval 1.46 to 3.82).
- B alone: the method written before S1 could not tell (interval -57 to +50 us). By that method B was
  not tested.

Why, found after the fact on S1: after every comb, A or B, the short stall sits at
(comb start - 7.8 us) plus a whole number of 125.0826 us steps. The stall train behaves as if each comb
restarts it.

I wrote that down with fixed numbers before recording S2 and S3 (amendment 2):

| Recording | A resultant | B resultant | Note |
|---|---|---|---|
| S1 (where it was found) | 0.95 | 0.99 | not a test |
| S2 (held out) | 0.97 | 0.99 | pass. Shuffled 99th percentile 0.21 and 0.17 |
| S3 (held out) | 0.44 | 0.997 | A misses the mark, see below |
| S4 (extra) | 0.91 | 0.999 | |
| S5 (extra) | 0.85 | 0.98 | |

A resultant of 1 means the same offset every time. 0 means no relation.

In S2 the measured offsets were -7.96 (A) and -7.33 us (B), against -7.8 predicted. The median error
of this model was 2.7 and 0.75 us. The error of the claim's model (+1.7 at A, 0 at B) was 25.7 and 20.5.

S3 on A fails the written mark. After a restart B follows A by 0.5 ms, which leaves too few passes in
between, and my finder also made false A combs. After removing those, only 8 A windows remain, most of
them where B was missed. A was not really testable there, but by the letter it is a miss.

check2.py, with its own burst detector, gives 0.90, 0.74, 0.69 and 0.66 on S1, S2, S4 and S5, against
0.03 to 0.25 for moved burst times, with offsets of -6.2 to -7.7 us. Same direction, coarser.

What this means for "the push per round": the phase change between A and the next B moves by about
13 us each round, so it has no fixed value. The change from one round to the next is set by B: its round
length less 1603 short steps, 200510.83 - 1603 x 125.0826 = 3.4 us. That matches the measured jump.

## Probe: performance core against efficiency core (S2)

Both memory loops ran at the same time. The efficiency loop was on cores 0 and 1 for 100% of the time.
The performance loop was on cores 2 to 9 for 99.8% of the time.

- Tooth lengths, matched tooth by tooth (112 A combs, 128 B combs): efficiency minus performance is at
  most 0.08 us in the median, with 95% intervals inside +/- 0.17 us. The mark for a difference was
  0.2 us. Tooth starts agree exactly in the median.
- A period: 200.49773 (efficiency) and 200.49758 ms (performance). B: 200.51063 and 200.51065 ms.
- The efficiency loop saw fewer combs (A 114 against 230) because it was often pushed off its core.

## Bugs in my own code

1. The trimmed line fit crashed when the trim left no points (seen on S2). Fixed. S1 numbers unchanged.
2. After some sleeps the first 100 ms is full of 1.29 us loads. The frozen finder chained them into
   2281 false combs in S3. This broke the sleep rows of claim 3 and the S3 A test.
3. A second burst of loads near 4 us, 21 to 31 ms after some sleeps, also made false combs. The repair
   skips the first 50 ms of each loading stretch. posthoc.py with --skip-ms 0 shows the result without
   it: 12 of 16 short and 15 of 16 long pauses restarted.
4. The fixed 4.8 us split between families files some A combs as B. This spoiled the straight-line fit
   for B when all points were used.
5. The first version of the "B alone" window used only A combs that were found, so a missed A could sit
   inside it. Found on the pilot and fixed before S1.
6. check2.py picked a wrong cluster in one stretch of S4 and one of S5. Each flags two false restarts.
   posthoc.py finds A and B at the predicted phase across those pauses.
7. rec.c gained an optional threshold per thread after S1, before S2. The load loop did not change.

All analyses give identical results files under python3 -I -B, -I -O -B and -I -B -W error.

## Limits

- The machine was busy. A quiet machine was not tested. Periods and the restart threshold may differ
  there.
- macOS does not let a program fix a thread to a core. Core type was set by priority class and then
  read back.
- No second person has re-tested the failed marks. check2.py is my own second method.

## Recording time

Recorder runs: pilot 20, S1 90, S2 45, S3 148, S4 40, S5 48 s, total 391 s. The second walker in S4
ran 56 s at the same time. Counting it separately gives 447 s. Both are under 480 s.

## How to rerun

Analysis from the saved recordings (needs python3 with numpy):

    sh run_analysis.sh

Record again (this overwrites data/):

    clang -O2 -o rec rec.c
    caffeinate -i ./rec data/pilot r20 6 40 11 dram:P cache:P
    caffeinate -i ./rec data/s1 r90 6 40 101 dram:P cache:P
    caffeinate -i ./rec data/s2 r45 6 40 202 dram:P dram:E:20 cache:E
    caffeinate -i ./rec data/s3 "$(cat data/s3_schedule.txt)" 6 40 303 dram:P
    caffeinate -i ./rec data/loader r56 2000 1 999 dram:P &
    sleep 9
    caffeinate -i ./rec data/s4 r2,s3,r2,b3,r2,s4,r2,b4,r2,s6,r2,b6,r2 6 40 404 dram:P
    caffeinate -i ./rec data/s5 "$(cat data/s5_schedule.txt)" 6 40 505 dram:P

## Files

- rec.c: recorder. analyze.py: frozen tests. anchor.py: the stall restart test.
- posthoc.py and extras.py: after-the-fact work. check2.py: second check.
- PREREG.md and prereg_hashes.txt: marks and their order in time.
- data/: recordings (compressed). results/: every number above, as JSON.
