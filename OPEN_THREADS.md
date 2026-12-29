# Open threads

What is not settled after 27 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What causes the 125.084 us memory pause? (section 2)

The pause is measured and was independently verified. Its cause was not tested. Next questions:

1. Does it depend on which address bits, or which memory channel, a load goes to?
2. Which clock sets its period: the 24 MHz counter, the 32,768 Hz clock or something else?
3. Does temperature change the period?

Start from `src/dram2.c` and `src/pulse2.py`.

## b. The two-clock gap has no independent check (section 1)

The second agent's recordings gave the same line, but with the first agent's analysis (`src/twoclock_heldout.py`).
A real check writes its own probe and its own analysis from the description alone, and includes a control that should fail.

## c. Can the gap be read as a temperature? (section 1)

Direct correlation failed. The key was chosen on two processor runs and missed by about 18 Hz on the GPU run.

Next: fit a thermal-lag model, where the crystals follow the sensors with a delay.
Test it on a fresh recording that played no part in the fit. The GPU run has already been looked at, so it no longer counts as fresh.

Start from `src/heatplace.py` and `src/heatplace_an.py`.

## d. Which core has `Tp0O`, `Tp0W` and `Tp0a`? (section 5)

`Tp0K` to core 6 is seen directly. The order of the other three, among cores 7 to 9, is a guess.
`src/coremap.py` fits only cores 2 to 5, so nothing yet settles cores 7 to 9.

## e. Which of the two clocks is off? (section 1)

The gap says the rates disagree. It does not say which one is wrong. That needs an outside time source.

**Lead:** the 24 MHz counter is locked to the 32,768 Hz clock. If so, the system's long-term rate follows the watch crystal, and any error in that crystal carries into the counter.
Comparing the counter with the watch clock cannot reveal it (section 9).
