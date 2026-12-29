# Open threads

What is not settled after 28 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What causes the 125.084 us memory pause, and what pushes it? (sections 2 and 11)

The pause is measured and was independently verified. Its cause was not tested.
Lead: it behaves like a steady timer that only gets pushed later, by a few microseconds, about every 3 seconds.

Next:

1. Two fresh quiet runs against the prediction in `notes/stair_prereg.txt`.
2. An independent check of the one-way jumps, with its own recorder and a control that should fail.
3. See whether jumps line up with memory clock changes. IOReport lists `PMP` channels with `DCS` in their names.
4. Fit the jumps out and compare the slide with the clock gap, to find which rate times the pause.

Start from `src/heart.c`, `src/stair2.py` and `src/rigid.py`.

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
