# Inside one M1 Max: expedition log, 27 December 2026

Machine: MacBook Pro 16-inch, M1 Max (MacBookPro18,2), 64 GB, 4 TB, macOS 27.2.1. No root was used. Camera and microphone were not used. During the exploration nothing left the machine.

How to read the labels:

- **Exact**: checked with whole-number arithmetic.
- **Measured**: repeated, with a control that should fail and does.
- **Lead**: seen, plausible, not nailed down.
- No search of earlier work was done, by request. "New to me" is not "new to the world".

Code is in `src/`, raw recordings in `data/`, printed results in `notes/`.

## 1. The Mac keeps time with two clocks that disagree, and hides it (rule exact, the rest measured)

Every program on this Mac tells time with a counter that runs at 24 million ticks a second. That counter is being corrected 32,768 times a second, which is the rate of an ordinary watch crystal.

**The rule (exact).** 24,000,000 / 32,768 = 732 + 27/64, so the two rates do not divide evenly. The hardware handles it the way a calendar handles leap years: 27 of every 64 beats get 733 ticks and the other 37 get 732. The counter's value at the start of beat n is exactly floor(n x 46875 / 64).

There are 64 possible phases for that rule. One phase, and only one, matches the recordings. It was the same one in all seven I tested, spread over 30 minutes.

**How the correction is made (measured).** At each beat the counter is forced to the value the rule demands. If the fast clock has fallen one tick short, a tick value is skipped. If it has run one tick over, a tick lasts double. Independent clocks would give fixed rates for this, with nothing to tune:

| | Predicted | Four recordings |
|---|---|---|
| Tick skipped, when 733 are wanted | 0.578 | 0.564 to 0.573 |
| Tick doubled, when 732 are wanted | 0.422 | 0.417 to 0.425 |

**The two clocks disagree by about 4 parts per million (measured).** The pattern of skips and doubles slides steadily, about 100 ticks a second. In frequency terms it is one sharp line at 101 to 107 Hz (4.2 to 4.5 ppm). Its strength is above 6,000, against at most 13 for the same data shuffled. If one crystal drove both clocks, the line would sit at 0 Hz, and nothing stands out there.

I fixed a range of 95 to 115 Hz before looking at the checker's own recordings, made with different code. Both gave 107.0 Hz.

So these are two independent clocks, most likely two crystals. The watch-rate one is in charge, and the fast one fills in between its beats. That fits another fact: the counter kept counting through 39.6 hours of sleep.

**Heat moves the gap (measured).** With 28 seconds of GPU load the gap fell from 106 to 90 Hz, then climbed back to 103 Hz over the next half minute. Processor load pushed it down too. A program that only reads the clock can therefore tell that the Mac is warming up.

My first try at turning this into a temperature reading failed, with a miss of 18 Hz. Section 11 has the version that works.

## 2. The shared memory system pauses about 7,995 times a second (measured)

Loads that miss the core's own cache are sometimes held up for an extra 170 billionths of a second or more. Those long stalls are not random. They bunch into a window about 4 microseconds wide that repeats every 125.084 microseconds. Two runs agreed on the period to about 2 parts per million.

| Where the loads go | Strength of the 125.084 us beat (1 = none) |
|---|---|
| Main memory, run 1 | 1217 |
| Main memory, run 2 | 1051 |
| 24 MB buffer, mostly in the shared cache | 68 |
| 6 MB buffer, in the core's own cache | 1.0 |
| No memory traffic | 2.2 |

I do not know what it is. The period is 32.02 times the usual 3.906 us DRAM refresh interval, which is close to 32 but not equal to it. Regular memory upkeep of some kind is the obvious guess. Periodic traffic from another part of the chip is also possible. Section 11 shows that it hits all addresses alike and is not a rigid timer.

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
- **Do not check this clock against the watch crystal.** It is locked to that crystal, so the two always agree. Use outside time instead.
- **A flush does not reach memory.** The cache-clean instruction leaves data in the shared cache, so a "flush and reload" test measures that cache.
- **Do not log CPU energy from an ordinary program.** Use SMC `PSVR` or `PSTR`, which refresh once a second.
- SSD, 4 KB random read: 83 us typical, 39 us best. Large reads: 6.4 GB/s.

## 9. Mistakes made and fixed

- The recorder first asked for key descriptions instead of values, so every sensor looked frozen. Fixed, and the baseline from that run was not used.
- The first SSD test read from memory (13 GB/s). That block is excluded from the comparison.
- The first memory probe never left the cache.
- The first bit-flip analysis mixed two clocks that differ by the time spent asleep, and printed nothing.
- I first wrote that odd clock ticks were "43% long" or "139% long". Those were averages. The checker showed that whole ticks are skipped or doubled, and my own recordings agree once each tick is counted separately.
- I raced the watch crystal against the counter and got a difference of zero. That test could not have shown anything else, because the counter is locked to the same crystal. It is withdrawn, and the two-clock test in section 1 replaces it.
- I first wrote that all eight core thermometers heat less under matrix maths than under full load. The checker found `Tp0K` did not clearly do so. The reason is that its matrix thread was running on core 6, the core `Tp0K` sits on.
- I compiled code during the last seconds of heat-map run 3. It may have slightly disturbed the final blocks.

## 10. Independent check

A second agent tested the four main claims from their description only. It wrote its own probes and did not open my code, notes or data. It is another Claude model on the same machine, so it does not share my code but may share some habits. Its log is `verify/AUDIT_LOG.md`.

| Claim | Verdict | Result |
|---|---|---|
| Clock rule | Partial | The rule, the 27/37 split and the period hold. My description of the odd ticks was wrong. Fixed in section 1. |
| Memory pause at 125.084 us | Verified | Blind search peaks at 125.084 us. Its small-buffer control shows no matching beat. Cause not tested. |
| Data-dependent power | Verified | Flipping / zeros = 1.18 on `PSVR`, 0.98 on `PZC0`. All-ones data gave 0.98, so the cost comes from flipping, not from ones. |
| Matrix-unit thermometers | Partial | `Tp08` and `Tp0S` behave as claimed. `Tp0K` did not fit. Explained and corrected in section 5. |

The two-clock gap was not independently checked, apart from being found in the checker's recordings with my analysis. The thermometer placement test and sections 4, 6, 7 and 8 were not checked either.

## 11. Second round, 28 December

**The two clocks work as a thermometer (measured, one fresh run).** The first attempt compared the gap with sensor temperatures directly. The fix is to delay the sensor reading, because the crystals warm more slowly than the sensors.

The model is: gap in Hz = 152.75 - 1.007 x (sensor `TVV0` in C, passed through a 6 second lag). I chose the sensor and delay out of 3,743 combinations on two processor recordings, then locked every number.

Then I recorded a new run a day later, with loads the model had not seen: memory reads, GPU and Neural Engine.

| Way of predicting the gap | Typical miss |
|---|---|
| Locked model, 6 s delay | 1.82 Hz |
| Same sensor, no delay | 3.93 Hz |
| Always guess the training average | 5.56 Hz |
| Always guess the run's first value | 12.39 Hz |

Turned around, a program that reads only the clock can estimate that delayed temperature to about 2 C. I do not know where `TVV0` sits.

As I recall, heat-driven clock drift has been used before to identify computers from far away. I have not looked that up.

**The memory pause may not be a rigid timer (lead, needs a quiet repeat).** Another agent was compiling and compressing on this Mac during all the recordings below, so some of the movement may be its doing. I tracked the pause's position for 1 to 2 minutes at a time. It stays one sharp beat, but it slides, and sometimes steps by up to 18 us. A plain counter running off either crystal would not do that.

- It hits addresses alike. Address bits 7 to 13 sit inside one memory page, so they are real hardware bits. In two recordings none made a difference beyond chance (largest z = 2.0 over 14 tries). Memory units picked by higher or scrambled bits would not show this way.
- The steps did not line up with my own probes starting (0.24 of them, against 0.21 by chance).
- Heavy memory load may stretch the period by a few parts per million (lead). One run showed about 6. A second run with quiet and busy blocks in turn showed a smaller, noisy difference of 1 to 3.
- **Failed test.** I meant to learn which crystal times the pause by checking whether its drift follows the clock gap. It drifts several ppm by itself, far more than the gap moves, so the test could not decide.

## 12. Files

`src/` holds the probes, `notes/` their printed results, `verify/` the independent check. Small data files are in `data/`. The large raw recordings are attached to the GitHub release.
