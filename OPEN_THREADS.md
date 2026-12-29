# Open threads

What is not settled after 28 December 2026. Section numbers refer to [LOG.md](LOG.md).
None of this has been searched for in earlier work, so look there before spending long on one.

## a. What pushes the memory pause's timer, and what moves its rate? (sections 2 and 11)

The pause is measured and was independently verified. Its cause was not tested.
It behaves like a steady timer that only gets pushed later, by a few microseconds. Its slide moves by several ppm under graphics load.

Not the trigger, as tested: a graphics job, a memory sweep, a processor spin, a Neural Engine request, disk reads, disk writes, drive flushes.

Next:

1. An independent check of the one-way jumps (running on 28 December).
2. Find what sets the jumps off. Untried: network traffic, screen changes, USB, sleep and wake. Record for an hour and see what the rate follows.
3. Find what moves the slide: heat at the graphics cores, or their power draw. A processor load did not move it.
4. See whether IOReport's `PMP` channels with `DCS` in their names change when a jump happens.

Start from `src/heart.c`, `src/slide_t.py` and `src/kick_an.py`.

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
