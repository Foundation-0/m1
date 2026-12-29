# Inside one M1 Max: expedition log, 27 and 28 December 2026

Machine: MacBook Pro 16-inch, M1 Max (MacBookPro18,2), 64 GB, 4 TB, macOS 27.2.1. No root was used. Camera and microphone were not used. During the exploration nothing left the machine.

How to read the labels:

- **Exact**: checked with whole-number arithmetic.
- **Measured**: repeated, with a control that should fail and does.
- **Lead**: seen, plausible, not nailed down.
- No search of earlier work was done, by request. "New to me" is not "new to the world".

Code is in `src/`, raw recordings in `data/`, printed results in `notes/`.

## 1. The Mac keeps time with two rates that disagree, and hides it (measured, with small exceptions to the rule)

Every program on this Mac tells time with a counter that runs at 24 million ticks a second. That counter is being corrected 32,768 times a second, which is the rate of an ordinary watch crystal.

**The rule.** 24,000,000 / 32,768 = 732 + 27/64, so the two rates do not divide evenly. The hardware handles it the way a calendar handles leap years: 27 of every 64 beats get 733 ticks and the other 37 get 732. At the start of beat n the counter reads floor(n x 46875 / 64).

The arithmetic is exact. The hardware follows it very closely but not perfectly. A second checker found 98.9 to 99.7% of odd ticks exactly where the rule puts them. About 0.5% break it, which fits an edge that jitters by about 6 billionths of a second. Now and then a tick lasts three ticks, or two are skipped.

There are 64 possible phases for that rule. One phase, and only one, matches the recordings. It was the same one in all seven I tested, spread over 30 minutes.

**How the correction is made (measured).** At each beat the counter is forced to the value the rule demands. If the fast clock has fallen one tick short, a tick value is skipped. If it has run one tick over, a tick lasts double. Two unrelated rates would give fixed rates for this, with nothing to tune:

| | Predicted | Four recordings |
|---|---|---|
| Tick skipped, when 733 are wanted | 0.578 | 0.564 to 0.573 |
| Tick doubled, when 732 are wanted | 0.422 | 0.417 to 0.425 |

**The two rates disagree by about 4 parts per million (measured).** The pattern of skips and doubles slides steadily, about 100 ticks a second. In frequency terms it is one sharp line at 101 to 107 Hz (4.2 to 4.5 ppm). Its strength is above 6,000, against at most 13 for the same data shuffled. If the two ran at a fixed ratio, the line would sit at 0 Hz, and nothing stands out there.

I fixed a range of 95 to 115 Hz before looking at the checker's own recordings, made with different code. Both gave 107.0 Hz.

So there are two rates whose ratio is not fixed. The one near 32,768 a second is in charge, and the faster one fills in between its beats. That fits another fact: the counter kept counting through 39.6 hours of sleep.

I first wrote "most likely two crystals". The second checker showed that this does not follow. A single crystal with a fixed divider is ruled out, because the gap moves. Firmware retuning one crystal is not ruled out, and nothing here shows that either source is a crystal.

**Heat moves the gap (measured).** With 28 seconds of GPU load the gap fell from 106 to 90 Hz, then climbed back to 103 Hz over the next half minute. Processor load pushed it down too. The second checker saw it range from 87 to 121 Hz. A program that only reads the clock can therefore notice the Mac warming up.

I have no working way to turn that into a temperature. Two tries failed (section 11).

## 2. The shared memory system pauses about 7,995 times a second (measured)

Loads that miss the core's own cache are sometimes held up for an extra 170 billionths of a second or more. Those long stalls are not random. They bunch into a window about 4 microseconds wide that repeats every 125.084 microseconds. Two runs agreed on the period to about 2 parts per million.

| Where the loads go | Strength of the 125.084 us beat (1 = none) |
|---|---|
| Main memory, run 1 | 1217 |
| Main memory, run 2 | 1051 |
| 24 MB buffer, mostly in the shared cache | 68 |
| 6 MB buffer, in the core's own cache | 1.0 |
| No memory traffic | 2.2 |

I do not know what it is. The period is 32.02 times the usual 3.906 us DRAM refresh interval, which is close to 32 but not equal to it. Regular memory upkeep of some kind is the obvious guess. Periodic traffic from another part of the chip is also possible. Section 11 has later results: it is pushed later five times a second.

The independent check found the same 125.084 us with a blind search. It also found that almost all of these stalls add less than about 300 ns.

## 3. Flipping bits costs power you can read without permission (measured)

Four cores ran the same instructions at the same speed. Only the data changed.

| Run | All zeros | Random | Every bit flipping | Flipping / zeros |
|---|---|---|---|---|
| 11 | 11.70 W | 12.63 W | 13.50 W | 1.154 |
| 12 | 11.11 W | 12.38 W | 13.27 W | 1.194 |
| 13 | 12.00 W | 12.64 W | 13.59 W | 1.132 |

(SMC key `PSVR`.) The average gap is 1.85 W across 48.6 billion 128-bit operations a second, about 0.3 picojoules per bit position. The thermodynamic floor for erasing a bit at this temperature is about 3 x 10^-21 joules, roughly a hundred million times less.

The same runs also showed:

- The key `PZC0` did not react to the data in any run (0.99, 1.00, 0.97). It looks like an estimate from activity, not a measurement.
- macOS seems to hold back its official CPU energy counters from ordinary programs. They did not change once in 60 one-second polls with all 8 fast cores busy, while the GPU counter changed 59 times. The SMC still gives the data-dependent reading once a second to anyone. That is a possible side channel. Once a second is very slow, so I would call it a curiosity until someone shows it leaks a real secret.

Correction: after run 11 I thought `PHPC` was also blind to data. Run 12 showed 1.20, so that claim is withdrawn.

## 4. Held back

This section is not published yet. The owner has to decide how to report it first.

## 5. A heat map drawn by the chip's own unnamed sensors (measured)

I ran ten kinds of work in random order, three times, and watched 1,756 numeric SMC keys and about 1,400 other channels. 166 keys responded the same way in the discovery run and both repeats.

- **Each cluster's matrix unit has its own thermometer.** Apple does not document the unit. `Tp08` follows the one in fast cluster 0 and `Tp0S` the one in cluster 1. With one thread of matrix maths on cluster 0, `Tp08` rose 26 to 29 C and `Tp0S` only 2 to 4 C (six blocks). When a second thread ran on cluster 1, both rose about 30 C (four blocks). Ordinary vector maths on one core moved `Tp08` by about 3 C.
- **The other eight look like one sensor per fast core.** `Tp00`, `Tp04`, `Tp0C` and `Tp0G` heat up with cores 2 to 5, in that order. `Tp0K`, `Tp0O`, `Tp0W` and `Tp0a` belong to cores 6 to 9. Only `Tp0K` to core 6 is seen directly in that group. The order of the other three is a guess.
- **The Neural Engine's thermometers read 0** until it is used, then about 48 C. The whole block, sensors included, appears to be switched off when idle.
- **There is a constant added to the core temperatures.** `Tp01` is always `Tp00` plus 8.996 C, `Tp0D` is `Tp0C` plus 9.150 C, and so on. The ten offsets range from 8.841 to 9.150 C and did not move at all while temperatures swung by 30 C. Monitoring apps that read the higher key would show about 9 C more than the raw sensor.

## 6. The voltage sensors are readable, but garbled (exact decode, checked two ways)

About half the regulator readings from the standard sensor interface are nonsense, such as "16,151 volts". The raw 32 bits are a normal floating-point number read in the wrong format. Reading the same bits correctly gives 1.805 V, 3.302 V, 1.048 V and so on. The SMC, a separate route, reports 1.81, 3.302 and 1.055 V for the same rails.

## 7. This particular chip

- **Its fingerprint.** The factory voltage table is set per chip. Fast cluster 1 needs 962 mV at top speed, cluster 0 needs 950 mV. The four GPU sections need 878, 881, 893 and 893 mV.
- **Its last blackout.** The real-time clock counts back to zero at 15 March 2024, about 21:32 local time. Setup files date from November 2022. **Confirmed by the owner:** the machine was opened for cleaning and repairs that day, including work on the battery.
- **Its last 16.8 days.** Processor cores 5.49 MJ, GPU 1.87 MJ, memory chips 2.45 MJ, Neural Engine 0.01 MJ. The busiest fast core used 4.3 times the energy of the least busy one. 87% of fast-core energy went on the top speed setting.
- **Battery.** 569 cycles, 6,856 of 8,694 mAh left (79%), held at 80% charge.

## 8. How to work well on this machine

- **Short bursts never reach full speed.** A core waking from 60 ms of rest runs at 2.2 GHz from about 0.1 ms to 5 ms, then climbs, and is near 3.0 GHz only after 45 ms. Warm up for at least 50 ms before timing anything.
- **Keep two chatty threads in one cluster.** Passing a cache line costs about 37 to 42 ns inside a cluster and 154 to 206 ns between clusters.
- **Stay under 8 MB per thread.** Memory latency is 0.9 ns to 128 KB, 5.5 to 7 ns to 8 MB, then 20 ns at 10 MB, 60 ns at 32 MB and 125 ns in main memory.
- **Do not trust single timings below about 100 ns.** The clock steps by 41.7 ns, and about 16,000 times a second it skips a step or holds one twice (section 1).
- **Do not check this clock against a 32,768 Hz source on the same Mac.** The counter is forced to follow one, so the two always agree. Use outside time instead.
- **A flush does not reach memory.** The cache-clean instruction leaves data in the shared cache, so a "flush and reload" test measures that cache.
- **Do not log CPU energy from an ordinary program.** Use SMC `PSVR` or `PSTR`, which refresh once a second.
- SSD, 4 KB random read: 83 us typical, 39 us best. Large reads: 6.4 GB/s.
- **Memory loads are held for 2 to 5 us, eight times in each 200.5 ms** (section 11). A latency test shorter than that may or may not catch it. Data already in the cache is not affected.

## 9. Mistakes made and fixed

- The recorder first asked for key descriptions instead of values, so every sensor looked frozen. Fixed, and the baseline from that run was not used.
- The first SSD test read from memory (13 GB/s). That block is excluded from the comparison.
- The first memory probe never left the cache.
- The first bit-flip analysis mixed two clocks that differ by the time spent asleep, and printed nothing.
- I first wrote that odd clock ticks were "43% long" or "139% long". Those were averages. The checker showed that whole ticks are skipped or doubled, and my own recordings agree once each tick is counted separately.
- I raced the watch crystal against the counter and got a difference of zero. That test could not have shown anything else, because the counter is locked to the same crystal. It is withdrawn, and the two-clock test in section 1 replaces it.
- I first wrote that all eight core thermometers heat less under matrix maths than under full load. The checker found `Tp0K` did not clearly do so. The reason is that its matrix thread was running on core 6, the core `Tp0K` sits on.
- I compiled code during the last seconds of heat-map run 3. It may have slightly disturbed the final blocks.
- I wrote that the gap works as a thermometer, to about 2 C, after one fresh run. A second checker ran six and it failed. My one run was too mild to show this: its sensor stayed between 40 and 69 C.
- I wrote "two crystals". The data only show two rates with no fixed ratio.
- I fitted one slide to each whole recording. Under heat the slide changes, and the fit then made up strings of small jumps in both directions.
- I locked a sensor formula for the pause's slide from one heating run, and it failed on the next. One run is not enough to choose a sensor.
- I counted pause "steps" of 3 us and more without asking how many a perfectly steady signal would show. In two 100 s runs the fakes gave about 59 and 37, so much of what I counted was noise.
- I called the memory pause a steady timer that only gets pushed later. It is not steady: it is pushed five times a second. My step search used bins of 25 to 100 ms and ignored anything under 3 us, so it could not see a 1.7 us push every 200 ms. The third checker saw it.
- I wrote "never earlier". The third checker recorded one clear jump earlier under a burst of load.
- My first way of measuring the drift between pushes subtracted one estimate from another, and failed its prediction.
- My slide estimator searched only down to -10 ppm. On a busy run the true value needed was outside what it handled, and every window came back at the edge without any warning.

## 10. Independent check

A second agent tested the four main claims from their description only. It wrote its own probes and did not open my code, notes or data. It is another Claude model on the same machine, so it does not share my code but may share some habits. Its log is `verify/AUDIT_LOG.md`.

| Claim | Verdict | Result |
|---|---|---|
| Clock rule | Partial | The rule, the 27/37 split and the period hold. My description of the odd ticks was wrong. Fixed in section 1. |
| Memory pause at 125.084 us | Verified | Blind search peaks at 125.084 us. Its small-buffer control shows no matching beat. Cause not tested. |
| Data-dependent power | Verified | Flipping / zeros = 1.18 on `PSVR`, 0.98 on `PZC0`. All-ones data gave 0.98, so the cost comes from flipping, not from ones. |
| Matrix-unit thermometers | Partial | `Tp08` and `Tp0S` behave as claimed. `Tp0K` did not fit. Explained and corrected in section 5. |

That first round did not check the two-clock gap, apart from finding it in the checker's recordings with my analysis. The thermometer placement test and sections 4, 6, 7 and 8 were not checked.

**Second round, 28 December.** Another agent wrote its own recorders and analysis for two claims, again without opening my code, notes or data. Its log is `verify2/AUDIT_LOG.md`.

| Claim | Verdict | Result |
|---|---|---|
| Counter follows floor(n x 46875 / 64) | Verified, small exceptions | Of all 46,875 possible offsets, zero fits best |
| Therefore two crystals | Does not follow | Two rates with no fixed ratio is what follows |
| The gap moves with heat | Verified | Seen, with no working predictor |
| My locked thermometer formula | Failed | 21.5 Hz miss against 7.6 Hz for one constant |

**Third round, 29 December.** A third agent wrote its own recorder and two detectors for one claim: the memory pause's jumps only go later. Its log is `verify3/AUDIT_LOG.md`. Its overall verdict is **narrowed**.

| Claim | Verdict | Result |
|---|---|---|
| Large jumps go later, never earlier | Narrowed | 147 later and no confirmed earlier one in 420 s of quiet, scored recording. One clean 15 us jump earlier under a burst of load, in an unscored trial run |
| Between jumps the drift is nearly steady | Narrowed | It is a sawtooth with a later step every 200.5 ms. The jumps are unusually large steps |
| Behaviour under load | Not tested | The machine was not quiet enough to record it |

## 11. Second round, 28 December

### The thermometer failed

My formula was: gap in Hz = 152.75 - 1.007 x (sensor `TVV0` in C, passed through a 6 second lag). I chose it from 3,743 combinations, locked it, and it missed one fresh run by 1.82 Hz. I called that measured.

The second checker scored the same locked numbers on six new runs. Pooled over the first four, it missed by 21.5 Hz, while guessing one constant missed by 7.6 Hz.

| Runs | Locked formula | One constant |
|---|---|---|
| Cool start, processor load only (two runs) | 3.2 and 4.4 Hz | about 8 Hz |
| With or after GPU load (four runs) | 17 to 34 Hz | 2.5 to 10 Hz |

Under GPU load `TVV0` reached 100 C. The gap fell from 107 to 87 Hz and then climbed to 121 Hz while the sensor was still rising. One sensor with one lag cannot do that.

A lead, not a result: a formula with two sensors (`TVV0` and `TC41`), locked before two further runs, beat the constant on both (5.2 against 8.0 Hz, and 5.7 against 6.5 Hz). It had failed on the four runs before.

### The memory pause is pushed later five times a second (measured)

An earlier version of this section said the pause acts like a steady timer that is now and then pushed later. The third checker showed that it is not steady.

**The pattern, on a quiet machine.**

- Between pushes the pulse runs at a fixed rate.
- Every 200.5 ms it is pushed later, usually by 1.75 us.
- Now and then one push is 3 to 27 us. These are the "jumps".
- What I had called the slide is the average of the drift and the pushes.

**Tested on recordings the checker never saw.** Before looking for it, I wrote down what would count (`notes/saw_prereg.txt`, P1). All seven of my quiet recordings have it: a peak at 200.5 ms, a push of 1.72 to 1.84 us, and a fit explaining 96 to 98% of the folded shape. In the three runs I judged, the peak was 39 to 59 times the largest one from shuffled data. A fit in 10 s windows succeeded in all 155 windows of ten recordings.

**Jumps.** In my earlier recordings, counting only jumps where the folded pulse itself moves 3 us or more, there are 134 later and none earlier in 1450 s (I added that check after seeing the data). The checker found 147 later and none confirmed earlier in 420 s. It also recorded one jump of 15 us **earlier**, during a burst of outside load, undone 0.8 s later. So earlier jumps are rare, not impossible.

Jumps are mostly 4 to 15 us. In my runs they came from 0.02 to 0.4 a second and got rarer the longer the machine had been quiet.

**Why I trust the jumps.** In two 100 s runs there were 26 and 22 steps of 6 us or more, against at most 3 and 2 in 200 fake recordings with a perfectly steady beat. A model that fits a slide plus jumps of either sign recovered known fake data correctly. Real recordings played backwards turned every forward jump into a backward one.

A written prediction (`notes/stair_prereg.txt`) then passed on two fresh runs, with 11 forward and 0 back, and 12 and 1. The second passed only just: a slightly different slide setting gave 12 and 2, which would have failed.

**Not the trigger of jumps, as tested.** A graphics job, a 256 MB memory sweep, a processor spin, a Neural Engine request, a disk read, a disk write and a drive flush each ran 27 to 35 times at random moments. A jump followed 0 to 4% of them, the same as after doing nothing (3 to 4%).

**The pushes come with stalls in memory**, described next. The push timer also does not keep one phase from one recording to the next: even 15 s apart the next push can be off by 58 ms. The stalls explain where to look for why.

### Memory is held in two trains of stalls, each about five times a second (measured)

The third check's recorder kept how long every slow load took. At each push there are loads held for several microseconds. They come in two trains.

| | Period | Four stalls, 120 us apart |
|---|---|---|
| Train A | 200.4975 ms | 4.2, 4.2, 4.2 and 2.3 us |
| Train B | 200.5100 ms | 5.0, 5.0, 5.0 and 3.0 us |

- A program loading from memory is held eight times in each round, about 0.02% of its time.
- B is 12.5 us longer than A each round, so the two slide apart.
- Both trains are in all recordings, mine included, each in 92 to 98% of rounds, and each keeps a steady period to within tens of microseconds.
- **Only memory is held.** A loop on cached data, running on another core at the same moment, sees almost none of it (1% of the excess the memory loop sees).
- Two recorders on different cores are held at the same instants.
- **Train A pushes the pause, train B does not (lead).** In the gap between them the pause has already moved the full 1.7 us. One of three recordings shows this less clearly.
- A large push does not come with more stalling. What makes a push large is unknown.

**How this was checked.** I wrote my own recorder and, before running it, what would count: four-stall patterns one period apart in 90% of rounds, and a cache-only loop seeing under 10% of the excess.

The second passed. The first **failed**, at 62%: with another job using memory, my pattern finder also matched look-alikes between the real ones. Followed from round to round, the pattern is there in 95% of rounds, and a grid moved away from it finds none. I did that after seeing the failure.

**What it is** is unknown. My guess, and only a guess, is upkeep of the memory done in steps.

**The trains restart after a quiet spell.** While memory is kept busy they run on. When a program's memory traffic stopped for 2.5 s or more and then resumed, both started over, with B 0.5 ms after A. Pauses of 30 ms to 2 s made no difference.

A second program loading memory without pause prevented the restart, so it follows the memory traffic of the whole machine. Each of those two results was written down before its run.

So was a guess that failed: starting other programs while the recorder ran, even a second copy that filled 1 GB, restarted nothing. The restarts are why the push grid never carried from one recording to the next.

![The two trains of stalls](fig/stall_trains.png)

### Between pushes, the pause may be counting the 24 MHz clock (lead)

In seven quiet recordings the drift between pushes was -13.45 to -13.60 ppm from 125.08443 us, steady to 0.05 ppm within each run. That is a period of 125.08274 us.

3002 ticks of a 24 MHz clock last 125.08333 us. Section 1 found that the 24 MHz source runs about 4 ppm fast against the 32,768 Hz one that the counter follows. Seen through the counter, 3002 of its ticks should then look about 4 ppm short, which is close to what is measured. So the prediction is: drift between pushes = -8.767 ppm minus the gap, with nothing to adjust.

- **Failed as first tested.** On the two load runs that have gap recordings, my estimate (slide minus pushes) missed: by 0.27 ppm typically on `h2`, just outside the mark, and by 0.82 ppm on `g1`.
- **Fits with a better measurement, chosen afterwards.** Reading the drift directly inside each 200 ms stretch gives correlation 0.995 (`h2`) and 0.989 (`g1`) with the gap, with a constant miss of 0.13 to 0.15 ppm that I cannot explain.
- **Failed its one fresh test.** Run `g2` was recorded while another job used four cores. There were 2.5 times more slow loads and the measurement was too noisy: correlation 0.24.

It stays a lead until it passes on a quiet machine. A retest with the same pass marks was queued on 29 December.

### Under graphics load the push grows (measured), and so the slide moves

| Recording | Slide when cool | Slide at its highest | Push under load |
|---|---|---|---|
| `g1`, graphics load for 35 s | -4.0 ppm | +1.9 ppm | up to 2.7 us |
| `h1`, graphics load for 60 s | -5.0 ppm | +3.4 ppm | up to 3.0 us |
| `h2`, graphics load for 30 s | -4.7 ppm | -1.2 ppm | up to 2.2 us |

A written prediction (P2) passed on `h1` and `h2`: the push grew with the slide, by enough to account for most of it, and the drift between pushes moved by under 1.5 ppm. About 70% of the change in slide is bigger pushes. `h2` had only two loaded windows.

**Failed: a sensor formula for the slide.** From `h1` I locked -14.32 + 0.232 x `TVV0` (20 s lag) and tested it on `h2` (`notes/heat2_prereg.txt`). It missed by 1.08 ppm where under 1.0 was needed, by 70% as much as a constant guess where under 50% was needed, with correlation 0.80 where above 0.9 was needed.

### Other things about the pause

- It hits addresses alike. Address bits 7 to 13 sit inside one memory page, so they are real hardware bits. In two recordings none made a difference beyond chance (largest z = 2.0 over 14 tries). Memory units picked by higher or scrambled bits would not show this way.
- **Memory load: the preset test missed (lead).** I had said a load effect would count only at p < 0.01. It came out at p = 0.035 to 0.05, so it does not count. The two load runs also overlapped macOS search indexing.
- With the jumps taken out, stretches with memory load slid 1.4 to 3.2 ppm later than stretches without, in three runs. The same labels laid over quiet runs gave +0.2 and -0.6. This is a second look at the same data.

## 12. Files

`src/` holds the probes, `notes/` their printed results, `verify/`, `verify2/` and `verify3/` the independent checks. Small data files are in `data/`. The large raw recordings are attached to the GitHub release.
