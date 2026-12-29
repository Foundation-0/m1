# Open threads

What is not settled after 27 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What causes the 125.084 us memory pause? (sections 2 and 11)

The pause is measured and was independently verified. Its cause was not tested.
Section 11 adds leads, not results: the pause hits address bits 7 to 13 alike, it slides and steps rather than ticking like a rigid timer, and heavy memory load may change its period. That second run had other work on the machine, so it needs a quiet repeat.

Next:

1. Repeat the pause recordings on a quiet machine.

Start from `src/dram2.c` and `src/pulse2.py`.

## b. The two-clock gap has no independent check (section 1)

The second agent's recordings gave the same line, but with the first agent's analysis (`src/twoclock_heldout.py`).
A real check writes its own probe and its own analysis from the description alone, and includes a control that should fail.

## c. Can the clock gap be read as a temperature? (sections 1 and 11)

The locked model (sensor `TVV0`, 6 second delay) missed a fresh run by 1.82 Hz, about 2 C, against 5.56 Hz for guessing the average. Only the first agent has run this, so it is not yet independently checked.

Next:

1. Independent check of the thermometer: a second agent writes its own probes and analysis from the description alone, and includes a control that should fail.
2. Find out where sensor `TVV0` sits.

Start from `src/lag.py` and `src/lagscore.py`.

## d. Which core has `Tp0O`, `Tp0W` and `Tp0a`? (section 5)

`Tp0K` to core 6 is seen directly. The order of the other three, among cores 7 to 9, is a guess.
`src/coremap.py` fits only cores 2 to 5, so nothing yet settles cores 7 to 9.

## e. Which of the two clocks is off? (section 1)

The gap says the rates disagree. It does not say which one is wrong. That needs an outside time source.

**Lead:** the 24 MHz counter is locked to the 32,768 Hz clock. If so, the system's long-term rate follows the watch crystal, and any error in that crystal carries into the counter.
Comparing the counter with the watch clock cannot reveal it (section 9).
