# Clean-room verification, 2026-12-27 (verifier: sonnet). Nothing in ../src ../notes ../data was opened.
Code: common.h smc.h a.c a2.c an_a*.py b.c an_b.py c.c an_c.py d.c an_d.py. Raw data: *.bin, c*.txt, d*.txt.

A (PARTIAL): a.c/an_a.py first pass showed no short tick. Bug in my analysis: it discarded jumps of +2 ticks as
preemption, which removed the effect. a2.c (L1-resident windows) + an_a3/an_a4: skipped or doubled whole ticks.
B (VERIFIED): a first an_b.py refine step was too slow; killed (my own process) and optimised.
C (VERIFIED): c.c 3 reps x 4 conditions, run twice (seeds 11, 29).
D (PARTIAL): d.c, 3 repeats with dgemm2/fma8/fma2/idle. Tp0K does not follow the claim. Thread placement confounds.
