# Open threads

What is not settled after 29 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What are the memory stall trains, and why do they restart the pause? (sections 2 and 11)

Two trains of four stalls repeat about every 200.5 ms. Each acts like a job that waits 200 ms, works for about 0.5 ms, and waits again. Around each burst the short stall that comes every 125.083 us takes a new timing, already in place 133 us before the first long stall. What the jobs are is not known.

Next:

1. Record the fresh run in `notes/chain_prereg.txt` and score it. The wait-and-work account was found after the fact and needs this.
2. Find what the trains are. See whether they change with heat, memory speed, or GPU loading. Look for the same periods in IOReport's `PMP` channels with `DCS` in their names.
3. Explain the extra stall 113 us before train B, train A's offset (8.5 us), and why A sets the pulse again at its last stall and B does not.
4. Explain the three jumps in the fourth check's `s1` that the forecast missed.
5. Find what decides how long memory must be quiet before the trains restart.
6. See whether particular addresses are held by one train and not the other.
7. The 3002-tick idea passed its marks once in run `g3` (29 December), on a machine close to quiet. Next: a replication with a new preregistration and a gate that reads current CPU, not averages (`src/g3.sh`, marks in `notes/saw_prereg.txt`).
8. Record the third check's two missing load runs: `verify3/run_scored.sh S4 S5`.
9. Try another Mac or chip.
10. Test graphics load again. Run `g3` had 12 of 20 windows loaded, and its push contrast was no larger than chance (`notes/g3_null.txt`). Write the design and the matched null before running.

Start from `src/timer_chain.py`, `src/bursts.c`, `src/handover_v4.py`, `verify4/rec.c` and `verify4/`.

## b. What are the two rates? (section 1)

The gap was independently checked and holds. What makes it is not known.
"Two crystals" does not follow. Firmware retuning one crystal is not ruled out.

Next:

1. Get an outside time source, to say which rate is off and by how much.
2. Look harder for small steps in the gap, which retuning would leave.

## c. Can the clock gap give a temperature? (sections 1 and 11)

The one-sensor formula failed. A two-sensor version (`TVV0` and `TC41`), locked before two runs, beat a constant on both after failing on four earlier ones.

Next:

1. Test that two-sensor version, unchanged, on another day. The numbers are in `verify2/out/frozen_repair.json`.
2. Find out where those sensors sit.

## d. Which core has `Tp0O`, `Tp0W` and `Tp0a`? (section 5)

`Tp0K` to core 6 is seen directly. The order of the other three, among cores 7 to 9, is a guess.
`src/coremap.py` fits only cores 2 to 5, so nothing yet settles cores 7 to 9.

## e. Which of the two rates is off? (section 1)

The gap says the rates disagree. It does not say which one is wrong. That needs an outside time source.

**Lead:** the 24 MHz counter is forced to follow the 32,768 Hz beat. If so, the system's long-term rate follows that beat, and any error in it carries into the counter.
Comparing the counter with a 32,768 Hz clock on the same Mac cannot reveal it (section 9).
