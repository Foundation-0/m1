# Inside one M1 Max: expedition log, 27 to 29 December 2026

Machine: MacBook Pro 16-inch, M1 Max (MacBookPro18,2), 64 GB, 4 TB, macOS 27.2.1. No root was used. Camera and microphone were not used. During the exploration nothing left the machine.

How to read the labels:

- **Exact**: checked with whole-number arithmetic.
- **Measured**: repeated, with a control that should fail and does.
- **Lead**: seen, plausible, not nailed down.
- No search of earlier work was done, by request, except for the Neural Engine (section 12). "New to me" is not "new to the world".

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

I do not know what it is. The period is 32.02 times the usual 3.906 us DRAM refresh interval, which is close to 32 but not equal to it. Regular memory upkeep of some kind is the obvious guess. Periodic traffic from another part of the chip is also possible. Section 11 has later results: it takes a new timing about ten times a second, around bursts of longer stalls that look like two background jobs.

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
- I called the memory pause a steady timer that only gets pushed later. It is not steady: bursts of memory stalls move it about ten times a second. My step search used bins of 25 to 100 ms and ignored anything under 3 us, so it could not see a 1.7 us push every 200 ms. The third checker saw it.
- I wrote "never earlier". The third checker recorded one clear jump earlier under a burst of load.
- My first way of measuring the drift between pushes subtracted one estimate from another, and failed its prediction.
- To find which train moves the pause, I kept only loads near where I expected it. Only 2 to 3% of the loads in the gap passed, so the answer was built in.
- I gave 2 to 2.5 s as the quiet time that restarts the trains, from my own runs on one afternoon. The fourth checker saw restarts after 250 ms.
- My burst finder allowed 6 us of jitter between stalls and silently missed bursts. The misses looked like unexplained jumps.
- I measured the pulse's place by averaging the slow loads. Unrelated loads dragged the average about, and I read the scatter as jumps with no cause.
- My slide estimator searched only down to -10 ppm. On a busy run the true value needed was outside what it handled, and every window came back at the edge without any warning.

- I wrote in the README that graphics load is most of why the slide moves. The fresh run `g3` gave a difference that a matched null did not separate (8 of 20 placements as large). The claim is withdrawn, and the README row now says so.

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

**Fourth round, 29 December.** A fourth agent got the claims about the stall trains and nothing else. Its log is `verify4/AUDIT_LOG.md`.

| Claim | Verdict | Result |
|---|---|---|
| Two trains of four stalls, every 200.4975 and 200.5100 ms | Failed as written, narrower form holds | The stalls hold. B is 200.5108 ms, 13 us longer than A, not 12.5. About one round in ten is late |
| A cache loop does not see them | Verified | At chance level |
| Restart after 2.5 s of quiet, not after 2 s | Failed as written | Restarts after 250 ms were seen. The restart and the second-program control hold |
| A short stall about every 125.08 us | Verified | 125.0826 us |
| Train A moves it and train B does not | Failed | Every burst restarts it |

**Fifth round, 29 December.** A fifth agent got eight claims about the Neural Engine (section 12) and wrote its own runner, models and predictor. Its log is `verify5/AUDIT_LOG.md`.

| Claim | Verdict | Result |
|---|---|---|
| The adding rule | Verified | 0 wrong of 472,000 outputs, matmul, convolution and linear. Six altered rules all failed. Bias and one-channel-each layers not tested |
| Background priority is slower, and long work gives way | Verified | 4.6 and 4.8 times. A short request took 3.7 to 3.8 ms behind "utility" work, 9.6 to 9.9 at equal priority. It did not read the clock |
| Requests every 20 ms take 3 times as long or more | Narrowed | 5.0 times for a 1.55 ms request, 2.4 to 2.5 for a 10.3 ms one. A busy graphics chip removes most of it |
| Channels go in blocks of 32 | Narrowed | Output channels do. Input channels do not |
| Switches off after about 6 s | Verified | Between 5.8 and 6.05 s. The next request takes 46 to 50 ms |
| About 2 MiB of its own memory | Verified | Pieces start to go out at 1,024 KiB, all of them from 1,984 or 2,048 |
| Squeezed weights | Bytes verified | 8 bit reads 0.53 to 0.54, 4 bit 0.31. Its 8-bit network ran slower, one request at a time |
| Layers sent to the processor | Verified | From Core ML's plan. It did not run them |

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

### The memory pause takes a new timing around each burst of stalls (measured)

The pause of section 2 is a short stall about every 125.083 us. Between bursts it keeps almost perfect time. Around each burst of longer stalls (next section) it changes timing, in this order:

| Time from the first long stall | What happens |
|---|---|
| Up to about 150 us before | Short stalls on the old timing |
| 133 us before | One short stall, already on the new timing |
| 0, 120, 240 and 360 us | The four long stalls |
| From 492 us | Short stalls again, on the new timing |

The new timing puts a short stall 7.35 us (train B) or 8.5 us (train A) before the burst's start, plus whole periods.

The next section, "The trains are jobs that wait 200 ms", accounts for train B's offset and most of the large jumps.

**The long stalls do not cause the change.** It is in place 133 us before the first of them. A burst begins earlier than it looks. What sets it off is unknown.

I first saw this in the third check's recordings, in time windows with no pass mark (`notes/handover.txt`). I then wrote marks and ran them on the fourth checker's recordings (`notes/handover_prereg.txt`, P13). All passed: the early stall is there in 43% of train A bursts and 51% of train B bursts, the old timing runs at full rate until 180 us before, and in the last 120 us it falls to 5% of that. My code did this, so no other agent has checked it.

Before train B, about a third of bursts also have a short stall 113 us ahead. Train A does not, and I do not know why.

So what I had called "pushes" are mostly not pushes. A round lasts not quite a whole number of stall periods, so each new timing leaves the pulse about 2 us later than it would have been. What I called the slide is the average of this.

**How the offsets were found and checked.** The fourth checker noticed it in its first recording, wrote down the numbers, and passed them on a later one, with train A missing on another that had too little data for it. I then wrote a prediction for the third check's recordings, made before anyone had the idea (`notes/comb_reset_prereg.txt`, P10).

| After a burst of | Predicted offset | Found in four recordings |
|---|---|---|
| Train B | -7.8 us | -7.30 to -7.45 us, nearly the same every time |
| Train A | -7.8 us | -8.02 to -8.72 us, less tight. One recording missed my mark for tightness |

My control, shifting the burst times by a fixed amount, could not have told anything for train B.

**The large jumps looked only partly explained.** Most of the shortfall was my estimator (next section). With A and B offsets taken from P10, the burst times predict each round's move within 1.5 us in 91%, 90% and 68% of rounds in three recordings. For moves of 6 us or more the figures are 61%, 66% and 24%.

My written version of this test (P11) **failed**. Its typical error was 0.5 to 2.1 us against a mark of under 0.5, and only about a third of the rounds that moved 3 us or more were predicted to.

**The jumps, as observations.** A jump is a round where the pulse moves 3 us or more. In my earlier recordings, counting only jumps where the folded pulse itself moves, there are 134 later and none earlier in 1450 s. The third checker found 147 later and none confirmed earlier in 420 s, and one of 15 us earlier during a burst of outside load.

In my runs they came from 0.02 to 0.4 a second and got rarer the longer the machine had been quiet. A graphics job, a memory sweep, a processor spin, a Neural Engine request, disk reads, disk writes and drive flushes, run at random moments, did not set them off.

**Why I trust that the jumps are real.** In two 100 s runs there were 26 and 22 steps of 6 us or more, against at most 3 and 2 in 200 fake recordings with a perfectly steady beat. Real recordings played backwards turned every forward jump into a backward one. A written prediction (`notes/stair_prereg.txt`) passed on two fresh runs, the second only just.

### The trains are jobs that wait 200 ms, then work for half a millisecond (measured, found after the fact)

This is a fresh look at the third and fourth checks' recordings. No new data was taken. Code: `src/timer_chain.py`. Output: `notes/timer_chain.txt`. Another agent has not checked it.

**The round splits in two.** A short stall comes about 132 us before the first long one. Call it the early stall. In a 1 us slot it shows up in 35 to 52% of bursts, which is about how often my loop catches any pulse, against 1% or less in the same slot 50 ms later.

| | Train A | Train B |
|---|---|---|
| Work: early stall to the end of the last long stall | 493.3 to 494.2 us | 496.2 to 497.6 us |
| Wait: from there to the next early stall | 200,003.6 to 200,003.8 us | 200,013.1 to 200,013.3 us |

Over seven recordings the wait moves by 0.11 us (A) and 0.18 us (B), and the period by 0.86 and 1.53 us. More than 90% of any change in the period is in the work.

**It behaves like a timer set again after each job.** Of 5,252 rounds within 200 us of the usual length, 183 came more than 2 us late and none came more than 2 us early. The delay stays. The fourth checker's finder lists some early rounds. Those I looked at are train A bursts filed as B, or false patterns.

**Train B's offset is explained.**

- **Train B restarts the pulse at its early stall.** Up to there the old beat is as strong as ever (0.37 to 0.39 stalls a period). In the next period it is gone (0.01 to 0.02). Afterwards the pulse follows the early stall to about 0.03 us, against 0.09 us for the first long stall. 132.7 - 125.08 = 7.6 us, close to the 7.35 us above.
- **Train A sets it once more, at its last long stall.** The pulse then follows that stall to 0.13 us, against 0.25 to 0.29 us for the first. That is why A's offset looked loose.

**The jumps are late rounds.** The forecast is: pulse after B = end of B's last stall one round earlier + 200,013.23 us. The constant comes from one recording (`s1` of the third check).

| Recording | Forecast within 0.5 us | Guessing the same move every round | Jumps of 3 us or more forecast |
|---|---|---|---|
| Third check `s1` (constant fitted here) | 99.6% | 80% | 9 of 9 |
| Third check `s2_ui` | 99.8% | 80% | 6 of 6 |
| Third check `s3_dram` | 99.5% | 75% | 6 of 6 |
| Fourth check `s1` | 97.7% | 82% | 3 of 6 |
| Fourth check `s2` | 97.1% | 80% | 1 of 1 |

The forecast and jump columns count every round where both bursts were found. The guess is scored on rounds with a clear pulse. Shuffled rounds score under 3%. A jump here is a move at least 3 us beyond the usual one. All 28 went later, and all 15 of 6 us or more were forecast. The three misses are not explained.

Away from bursts the pulse did not move: 9,880 comparisons of one 30 ms slice with the next, and no move over 1 us.

**What was wrong before.** `comb_reset.py` found the pulse by averaging, and unrelated slow loads drag an average about. On the third check's `s1`, with the same windows, it gave 130 moves of 3 us or more. Taking the sharpest point gives 34.

**After a restart the two jobs run back to back.** The smallest gap from the end of A to B's early stall is 9.2 to 9.9 us, seen in 8 of 33 stretches. The next group is about 13 us later, one round of sliding.

**Most other held loads are probably not memory.** In the fourth check's `s1`, a cache-only loop on another core had 159 held loads a second outside the trains, and the memory loop 164. That fits the core being interrupted. For loads held 3 us or more the memory loop had more (91 against 72), so some may be memory.

**Limits.** One machine. The idea came from these same recordings. Pass marks for a fresh run are in `notes/chain_prereg.txt`, and it has not been run. What the jobs are is still unknown. Upkeep of the memory by firmware would fit, and nothing here tests it.

### Two trains of memory stalls (measured)

The third check's recorder kept how long every slow load took. It shows bursts of four held loads, in two trains.

| | Period | Four stalls, about 120 us apart |
|---|---|---|
| Train A | 200.498 ms | 4.3, 4.4, 4.4 and 2.5 us |
| Train B | 200.511 ms | 5.2, 5.2, 5.2 and 3.2 us |

- B is about 13 us longer than A each round, so the two slide apart.
- **Only memory is held.** A cache-only loop running at the same moment sees the bursts no more than chance.
- Performance cores and efficiency cores see the same stalls, with lengths within 0.1 us.
- The periods are not fixed to better than a few tenths of a microsecond. About one round in ten comes a few microseconds late, and the delay stays.
- These are not the only stalls. In the fourth check's main run they were 21% of the loads held 1.25 us or more.
- **The trains restart after memory goes quiet,** with B about 0.5 ms after A. Another program loading memory without pause prevents it.

**How long a quiet spell it takes is not fixed.** In my run, pauses up to 2 s restarted nothing and 2.5 s did. The fourth checker saw restarts after 250 ms (3 of 8) and usually from 1.5 s. Other processes ran both times, and their memory traffic may decide it.

**What they are** is unknown. My guess, and only a guess, is upkeep of the memory done in steps.

**Checks.** The fourth checker wrote its own recorder (`verify4/AUDIT_LOG.md`). My own first test of the trains also **failed** as written, finding the period in 62% of rounds where 90% was needed, because my finder matched look-alikes (`notes/burst_prereg.txt`).

![The two trains of stalls](fig/stall_trains.png)

### How the account of the pause changed

Each of these was published here before being corrected.

1. "A steady timer that only gets pushed later." The third check showed it moves every 200.5 ms.
2. "It is pushed later five times a second." The movement is real, but it comes from restarts.
3. "Train A pushes it and train B does not." **Wrong.** My test kept only loads near where I expected the pulse, 2 to 3% of those in the gap, so the answer was built in.
4. "The trains restart after 2.5 s of quiet, not after 2 s." **Wrong** as a rule. It was one afternoon's figure.
5. "Bursts of long stalls restart the pause." The timing changes before the first long stall.
6. "The large jumps are only partly explained." Narrowed: they are late rounds. Found after the fact.

### Between restarts, the pause may be counting the 24 MHz clock (lead)

Here a "step" is the movement of about 2 us that the pause makes once a round.

In seven quiet recordings the drift between steps was -13.45 to -13.60 ppm from 125.08443 us, steady to 0.05 ppm within each run. That is a period of 125.08274 us.

3002 ticks of a 24 MHz clock last 125.08333 us. Section 1 found that the 24 MHz source runs about 4 ppm fast against the 32,768 Hz one that the counter follows. Seen through the counter, 3002 of its ticks should then look about 4 ppm short, which is close to what is measured. So the prediction is: drift between steps = -8.767 ppm minus the gap, with nothing to adjust.

- **Failed as first tested.** On the two load runs that have gap recordings, my estimate (slide minus steps) missed: by 0.27 ppm typically on `h2`, just outside the mark, and by 0.82 ppm on `g1`.
- **Fits with a better measurement, chosen afterwards.** Reading the drift directly inside each 200 ms stretch gives correlation 0.995 (`h2`) and 0.989 (`g1`) with the gap, with a constant miss of 0.13 to 0.15 ppm that I cannot explain.
- **Failed its one fresh test.** Run `g2` was recorded while another job used four cores. There were 2.5 times more slow loads and the measurement was too noisy: correlation 0.24.

It stays a lead. The retest with the same pass marks, run `g3` on 29 December, is in the next paragraph.

**Fresh test, run g3 (29 December, measured).** The run used the same code and pass marks as `g2`. The code had last changed before `g2` was analysed. It started after a gate that waited for a quiet minute.

P4b passed. Over 20 windows, the measured drift matches the prediction of -8.767 ppm minus the gap. Mean error -0.131 ppm (the band was -0.25 to -0.05), spread 0.035, gap span 0.84 ppm, correlation +0.993. A post hoc null (`src/g3_null.py`, `notes/g3_null.txt`) ranks the real pairing above all 20 circular alignments of the two series. That is the smallest p-value that 20 windows can give (0.05).

Limits. It is one run. The mean offset of -0.13 ppm is not zero and is not explained.

The gate read `ps` CPU figures, which macOS reports as averages over each process's life, so it did not measure current use. The slow-load rate during the run was 0.079%. That is above the eight quiet runs (0.051 to 0.070%) and well below `g2` (0.138%). So the machine was close to quiet but not verified quiet. The 3002 idea passed one fresh test and remains a lead.

### Under graphics load the move per round grows (measured)

| Recording | Slide when cool | Slide at its highest | Step under load |
|---|---|---|---|
| `g1`, graphics load for 35 s | -4.0 ppm | +1.9 ppm | up to 2.7 us |
| `h1`, graphics load for 60 s | -5.0 ppm | +3.4 ppm | up to 3.0 us |
| `h2`, graphics load for 30 s | -4.7 ppm | -1.2 ppm | up to 2.2 us |

A written prediction (P2) passed on `h1` and `h2`: the step grew with the slide, by enough to account for most of it, and the drift between steps moved by under 1.5 ppm. About 70% of the change in slide is bigger steps. `h2` had only two loaded windows.

In the restart picture, this means the burst period or the stall period changes under load. Which one has not been tested.

**Fresh test, run g3 (29 December, measured).** P5b passed its mark. Push was 2.42 us in windows near a graphics burst and 2.11 us otherwise, a difference of +0.31 us against a mark of 0.2. The post hoc null does not separate it. When the same load pattern is placed at each of the 20 circular positions, 8 of 20 placements, the observed one included, give a difference at least this large (`src/g3_null.py`).

Twelve of the 20 windows are loaded, so the contrast is weak by design. The claim that graphics load raises the push is not established. The table above counts steps. It is not a test.

**Failed: a sensor formula for the slide.** From `h1` I locked -14.32 + 0.232 x `TVV0` (20 s lag) and tested it on `h2` (`notes/heat2_prereg.txt`). It missed by 1.08 ppm where under 1.0 was needed, by 70% as much as a constant guess where under 50% was needed, with correlation 0.80 where above 0.9 was needed.

### Other things about the pause

- It hits addresses alike. Address bits 7 to 13 sit inside one memory page, so they are real hardware bits. In two recordings none made a difference beyond chance (largest z = 2.0 over 14 tries). Memory units picked by higher or scrambled bits would not show this way.
- **Memory load: the preset test missed (lead).** I had said a load effect would count only at p < 0.01. It came out at p = 0.035 to 0.05, so it does not count. The two load runs also overlapped macOS search indexing.
- With the jumps taken out, stretches with memory load slid 1.4 to 3.2 ppm later than stretches without, in three runs. The same labels laid over quiet runs gave +0.2 and -0.6. This is a second look at the same data.

## 12. The Neural Engine, 29 December

The Neural Engine is the part of the chip built for neural networks. This Mac has one, with 16 cores. Apple calls the type `h13g`.
Programs cannot talk to it directly. They hand a network to Core ML, Apple's library, and Core ML decides which part of the chip runs each step.

All of this used ordinary Core ML calls, without root, on networks I made with random weights. Numbers go in and out as 16-bit floating point (float16).

I explored first, then wrote pass marks (`notes/ane_prereg.txt`) and ran each test on new random seeds. There were six sets. **Nine of the tests failed their marks.** They are listed at the end of this section. Scripts are `src/ane_*.py`, results `notes/ane_*.txt`.

### How it adds (exact, on 2,224,704 fresh outputs)

A layer that multiplies and adds works in three steps:

1. Each product is rounded to a whole number of steps of 1/65,536. Halves round away from zero.
2. The steps are added as whole numbers, one input channel at a time.
3. The total is rounded to float16, again with halves away from zero.

There are three special cases:

- If the exponents of the two factors add up to -17 or less, the product counts as 0.
- If a product or the running total reaches 32,768 in size, the total becomes infinite and stays so, even if later numbers would have brought it back.
- If an infinite product then meets an infinite product or total of the other sign, the result is 0 and stays 0.

**A plain sum over channels is different.** 4096 and then 1,024 ones gives 5120 in a layer with weights, which is right, and 5116 in a `reduce_sum`. I have not worked out the rule for `reduce_sum`.

Plain adding and multiplying of two arrays do not use the steps. They round the exact answer once, with halves away from zero. That matched all of another 50,331,648 fresh outputs. Only my own script has checked this part.

I wrote this rule in whole-number arithmetic (`src/ane_rule.py`) and compared it with the engine bit by bit, over 14 kinds of layer: several kernel sizes, matmul, linear, bias, large numbers and tiny ones. In the fresh runs it was wrong on none of 2,224,704 outputs.

A second script that shares no code found 0 wrong in the 4,860 saved outputs of these layers. Three rival rules (no special case for small products, halves to even, products cut off instead of rounded) were all wrong somewhere.

**What this means in practice:**

| Sum | Right answer | Neural Engine | Processor | Graphics |
|---|---|---|---|---|
| 4096 + 1 - 4096 | 1 | 1 | 0 | 1 |
| 200 x 200 | 40,000 | infinity | 40,000 | 40,000 |
| 1,020 x 0.25 | 255 | 255 | 255 | 255 |

- Long sums do not lose small numbers next to big ones.
- Products below about 0.0000076 vanish, however many there are. Because of the first special case, some up to 0.00003 vanish too. Adding 1,024 copies of a tiny number gives a staircase where the graphics chip gives a straight line.
- Keep totals well under 32,768. float16 itself goes up to 65,504, so a network that is fine elsewhere can overflow here.
- In layers fed small numbers, only 1 or 2% of outputs matched the correctly rounded answer. With numbers near 1 it was 97%.

### Speed and clock (measured)

**Top speed.** Kept busy, each added layer ran at 5.89 and 6.02 trillion multiply-adds a second in two shapes. That is 96% and 98% of 4,096 multiply-adds a cycle at 1500 MHz. Counting the multiply and the add separately it is 12 trillion a second. Apple's figure for the M1 is 11 trillion operations.

**The clock moves in steps.** The firmware's table lists six speeds: 300, 540, 780, 1020, 1260 and 1500 MHz. I sent requests without pause from a cold start and turned the time between finished requests into a clock speed, fitting one fixed cost per network (0.25 to 0.29 ms).

In two fresh shapes 79% and 62% of steady stretches fell within 2% of a listed speed. Of 1,000 made-up tables of six speeds, 0 and 3 did as well (p = 0.001 and 0.004). I never saw 300 MHz this way.

**The pace of requests sets the clock.** The same request, an eight-layer network:

| Sent | Time for each |
|---|---|
| Back to back | 1.29 ms |
| Every 2 ms | 1.54 ms |
| Every 5 ms | 3.84 ms |
| Every 10 ms | 6.00 ms |
| Every 20 ms | 6.29 ms |
| Every 33 ms | 6.40 ms |
| Every 100 ms | 6.64 ms |

So a benchmark that runs back to back flatters an app that sends 30 requests a second, here about five times.

The penalty shrinks as requests grow, because the clock climbs during a long one. The independent check found 5.0 times for a request of 1.55 ms and 2.4 to 2.5 times for one of 10.3 ms.

- **A busy neighbour helps.** One request every 20 ms took 6.25 ms alone, 5.34 with one processor core busy and 1.67 with the graphics chip busy, in five rounds of five. Why is not known.
- **Two requests in flight help the clock climb.** With a 12-layer network it reached near full speed in 67 ms instead of 186. The engine still runs one request at a time. With shorter requests I saw no gain.
- **Background priority is slow.** A layer took 4.86 times as long as at normal priority, even back to back. 1500 / 300 is 5, so the clock probably stays at its lowest speed. "Utility" priority ran at full speed.

**Slow is cheaper (measured, one run).** These are readings of the chip's own energy counter, which is Apple's estimate and not a meter. It changes only every 5 to 11 minutes, so each row covers one gap between changes. The load was a 32-layer network, back to back.

| Priority | Time for each request | Power | Energy for one multiply-add |
|---|---|---|---|
| Normal | 4.64 ms | 6.53 W | 1.20 pJ |
| Background | 22.16 ms | 0.55 W | 0.48 pJ |

A pJ is a trillionth of a joule. The background run used 0.40 of the energy for the same work. The firmware's table gives 550 mV at 300 MHz and 884 mV at 1500, and energy should go roughly as voltage squared, which predicts 0.39. I wrote that down first. It is a second sign that background work runs at 300 MHz. Switched on with almost nothing to do, the engine used under a thousandth of a watt by the same counter.

### Sleep and waking (measured)

The engine switches itself off 5.7 to 5.8 s after its last request. The first request after that took 38.6 ms (36.5 to 43.4). The independent check got 46 to 50 ms with its own network. After 3 s of rest, still switched on, it took 8.8 ms.

### Feeding it

**Output channels go in blocks of 32 (lead).** The time for a layer climbs in steps. 36 channels cost about as much as 64, so nearly half the work is wasted.

From 20 channels up every run fits this, but it missed its marks in all three tests, the last by a hair (15.4% against 15%). Smaller layers are uneven. Sixteen channels cost as much as 32 with a 7x7 kernel (616 against 609 us) and 0.63 as much with 5x5. Eight cost less with both.

My layers had as many channels going in as coming out. The independent check varied them apart: time jumps every 32 output channels and rises smoothly with input channels. It narrowly missed its own mark too (a step of 0.65 where 0.70 was needed).

**Kernel size hardly matters (lead: one run, which missed its mark).** With 64 channels, kernels from 2x2 to 13x13 ran at 86 to 103% of 4,096 multiply-adds a cycle. 1x1 ran at 68%. There was no sign of the usual shortcut for 3x3 kernels (Winograd), which would show as well over 100%. Layers that treat each channel on its own are far less efficient: 5% of the top speed at 3x3, 17% at 7x7 and 56% at 13x13.

**It has about 2 MB of its own memory (measured).** I raised the size of the data passed between layers and counted bytes on the way to shared memory. Below about 1 MiB nothing went out. From 0.98 to 1.02 MiB every other piece did, and from 1.86 to 1.97 MiB every piece. That fits a 2 MiB store that must hold a layer's input and output together. Four shapes agreed.

**Squeezed weights cut the reading, all kinds (measured).** Bytes read, as a share of the 16-bit size, for a network of 16.8 MB:

| 16 bit | 8 bit | 4 bit | Table of 16 values | Table of 4 | Half zeros | 90% zeros |
|---|---|---|---|---|---|---|
| 1.04 | 0.54 | 0.29 | 0.29 | 0.16 | 0.60 | 0.20 |

Weights of 4 bits with a scale for each block of 32 went to the processor instead.

**They also save time (measured).** These are networks of 1x1 layers on a tiny picture, so reading weights is most of the work. Speed against 16 bit:

| Network | 8 bit | 4 bit | Table of 16 values | Half zeros |
|---|---|---|---|---|
| 8 layers of 512 channels, 4.2 MB | 1.19 | 1.15 | 1.14 | 1.29 |
| 4 layers of 768, 4.7 MB | 1.22 | 1.12 | 1.06 | 1.16 |
| 32 layers of 512, 16.8 MB | 1.43 | 1.92 | 1.68 | 1.34 |
| 8 layers of 1,024, 16.8 MB | 1.40 | 1.63 | 1.50 | 1.30 |
| 8 layers of 1,536, 37.7 MB | 1.53 | 1.85 | 1.91 | 1.49 |

In the two small networks the order was less reliable: comparing rounds pair by pair, 16 bit won 8 to 30% of the time. A network that is mostly arithmetic has less to gain.

This took three tries. With one request at a time these networks are too short to keep the clock up, and the same test gave anything from 0.5 to 2.9 times. The independent check, timing one at a time, saw its 8-bit network run slower. Three requests in flight gave steady times.

### Refusals and detours (measured)

I put 66 kinds of layer between convolutions and read Core ML's plan. The engine took 46. These 20 went to the processor: `sin`, `cos`, `tan`, `asin`, `sinh`, `reduce_prod`, `cumsum`, `argmax`, `argsort`, `topk`, `gather`, `gather_along_axis`, `band_part`, `mod`, and convolutions of 14x14, 15x15 and 17x17, with and without shared channels. A 13x13 kernel is fine.

Each trip to the processor and back costs about 0.16 ms (0.12 to 0.18). A network with 16 such steps took twice as long.

Core ML can also move a whole small network to the processor when you asked for the engine, without an error. Read `MLComputePlan`, or watch the engine's own counters.

### Sharing (measured)

- 1, 2, 4 and 8 threads got 711, 736, 737 and 731 requests a second. More threads do not help.
- A short request took 2.1 ms with the engine to itself. Behind another program's long ones (17.7 ms each) it took 9.9 to 11.6 ms.
- With the long ones marked "utility" the short one took 3.5 to 3.6 ms. That is far less than one long request, so the engine must put long work aside partway.
- Marking the long ones "background" is worse for both. The short one took 15.7 to 15.9 ms.

### Loading (measured)

The first load of a model costs about 60 ms plus 4.3 ms for each MB of weights, because Core ML compiles it for the engine. Loading again takes about 10 ms, or 17 to 24 ms from a new program. Moving the file to another place loses most of that saving.

### Whole networks (measured, one run)

Milliseconds for one request. The networks have the usual shapes and random weights. The first number is back to back (best of three rounds), the second is 30 times a second.

| Network | Neural Engine | Graphics | Processor |
|---|---|---|---|
| ResNet-50, one 224x224 picture | 1.67 / 6.72 | 9.77 / 10.30 | 6.44 / 12.23 |
| Text network, 128 words | 1.10 / 5.09 | 5.64 / 8.43 | 3.31 / 13.74 |
| Text network, 512 words | 7.04 / 17.60 | 5.09 / 15.54 | 11.85 / 13.30 |

At 512 words sent 30 times a second, the processor was quickest. The graphics chip was also drawing the screen, and its times moved between runs.
Writing the text network's linear layers as convolutions, a common tip, changed the engine's time by 5% at most back to back.

### Advice for running networks on it

1. Measure at the pace your app will use. Back-to-back times mislead.
2. Batch requests up, or keep two in flight.
3. Do not run them from a background thread if anyone is waiting. If nobody is, it takes five times as long for 40% of the engine's energy. Use "utility" for long work that should give way.
4. Before a request that must be quick, send a throwaway one. After 6 s of quiet the engine is off.
5. Use output channel counts that are multiples of 32.
6. Keep the data between layers under 1 MiB where you can.
7. If a network is mostly weights, store them in 8 or 4 bits, or prune them. Check afterwards that it still runs on the engine.
8. Scale sums to stay under 32,768, and products above 0.00003.
9. Check the plan for layers sent to the processor, and gather them at the start or the end.
10. Keep the compiled model in one place.

### Compared with earlier work

This is the only part of the log where I looked. [notes/ane_prior_work.md](notes/ane_prior_work.md) has the sources. The fullest is a 2026 paper by S. H. Bryngelson ([arXiv 2606.22283](https://arxiv.org/abs/2606.22283)).

**Already known, and seen again here:** the 2 MB of memory, one request at a time, overflow at 32,768, infinity minus infinity giving 0, refusal of kernels over 13, and small tables and zeros saving traffic.

**Both right, for different operations.** He reports that sums are rounded in groups of four, so that 4096 and 1,024 ones give 5116. A plain sum over channels gives 5116 here too. In layers with weights I found whole steps of 1/65,536, one channel at a time, and 5120.

**Different here:**

| Subject | Bryngelson | This Mac |
|---|---|---|
| Rounding of ties | To even (one case tested) | Away from zero |
| 8-bit weights | No saving in traffic | Read 0.54 of the bytes |
| Clock | One speed, about 1.14 GHz | Steps up to 1500 MHz |
| First request after sleep | About 260 ms (one report) | 38.6 ms |
| 3x3 shortcut | The compiler uses it | No sign of it in the timing |

Different macOS versions or routes to the engine may explain some of these. That paper used private calls, and I used Core ML.

I found no earlier source for the rule in full, for the background slowdown or for the six seconds. That is not proof that there is none.

### Independent check

A fifth agent tested eight of these claims from a description, with its own code. It confirmed five and narrowed two. For squeezed weights it confirmed the bytes and not the time. The table is in section 10.
### What failed

1. **The first adding rule.** It missed 3 of 2,028,096 outputs from layers that multiply and add. In each, infinity had met infinity of the other sign. I added that case and passed on new seeds.
2. **Clock steps, first try.** The marks asked for more than the noise allowed (56% and 49% of spacings where 60% was needed).
3. **Channel groups, three times.** The clock was still climbing in the first. I had also claimed that 16 channels make a smaller block. The second and third missed as described above.
4. **Sleep, first try.** My guard against other programs took the wake-up for one and threw away the request I wanted.
5. **Squeezed weights, twice.** First one of twelve kinds was timed at a low clock. Then a test over five sizes gave 0.59 times the speed where 1.2 was needed, for the same reason. The repair keeps three requests in flight.
6. **Kernel sizes.** 1x1 ran at 68% where 75% was needed, and 2x2 at 103% where 102% was the most allowed. I did not run it again.

These are tests 1, 2, 4, 8 and 10 of the first set, D and E of the second, I of the third and J of the fourth. The timings in G, which passed, had the same weakness, so I use only its byte counts.

### Limits

One Mac and one macOS version. Clock speeds are worked out from timing, not read from a sensor. Other programs use the engine now and then. My scripts watch the engine's own interrupt counter and throw such runs away, but a quiet one could slip through.

## 13. Files

`src/` holds the probes, `notes/` their printed results, `verify/` and `verify2/` to `verify5/` the independent checks. Small data files are in `data/`. The large raw recordings are attached to the GitHub release.
