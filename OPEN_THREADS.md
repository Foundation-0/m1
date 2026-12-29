# Open threads

What is not settled after 29 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What holds memory, and what pushes the pause? (sections 2 and 11)

Two trains of four memory stalls repeat every 200.4975 ms and 200.5100 ms. The first pushes the pause later, usually by 1.75 us, now and then by 3 to 27 us. Under graphics load the push grows. What the trains are is not known.

Next:

1. Find what the trains are. See whether the stalls change with heat, with memory speed, or when the GPU does the loading. Look for the same periods in IOReport's `PMP` channels with `DCS` in their names.
2. See whether particular addresses are held by one train and not the other. That would say which part of memory each one looks after.
3. Explain why only the first train moves the pause.
4. Find what makes a push large. It is not longer stalls.
5. Find what the 2 to 2.5 s cut-off for restarts belongs to, and whether the trains run at all while memory is quiet.
6. Retest the 3002-tick idea on a quiet machine (`src/g3.sh`, pass marks in `notes/saw_prereg.txt`). If it holds, explain the 0.14 ppm miss.
7. Record the third check's two missing load runs: `verify3/run_scored.sh S4 S5`.
8. Have someone who has not read this code check the two trains.

Start from `src/bursts.c`, `src/trains.py` and `src/which_train.py`.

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
