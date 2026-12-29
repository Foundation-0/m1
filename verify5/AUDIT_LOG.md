# Audit log: Neural Engine claims

Checker: Claude Sonnet 5.6, on the same machine (Apple M1 Max). Own probes, written from the claims only.

## Pass marks, written before any engine run

- A: at least 100,000 outputs, bit for bit. Pass is zero mismatches. A difference only in the sign of zero is counted apart. Each alternative rule (no drop rule, ties to even, no special case, no sticky overflow) must show mismatches, or the test does not discriminate.
- H: median back-to-back time at background quality of service divided by the same at user-initiated, same model. Pass if 4.4 to 5.4 for a request of 10 ms or more. Preemption: with long requests queued at utility, a short user-interactive request has median below 5 ms, and above 8 ms at equal priority.
- C: time per layer grouped by ceil(channels/32). Pass if within a group times differ by under 10% and between groups the step is at least 70% of the block ratio, from 36 channels up, for input and output varied apart.
- F: engine bytes read per request, 8-bit over 16-bit in 0.50 to 0.60, 4-bit in 0.25 to 0.33, two weight seeds, incompressible weights.
- B: median at 20 ms spacing at least 3 times back to back; with a busy graphics processor the excess falls by more than half.
- E: latency after a gap is high (25 to 60 ms) only for gaps over about 5 to 6.5 s, and the power state channel shows off in that window.
- D: bytes written per request show intermediates written out from about 1.0 MiB per piece (about half) and all from 1.8 to 2.0 MiB.
- G: the compute plan puts each listed operation on the processor. Controls (relu, convolutions up to 13x13) go to the engine.

## Verdicts

| Claim | Verdict | What I did | Numbers |
|---|---|---|---|
| A adding rule | Verified, in the scope below | Own predictor in float64 and integer steps, plus a second checker in Fractions. Compared bit for bit on engine outputs. | 472,000 outputs, 0 mismatches. Second checker: 2,950 sampled outputs, 0 disagreements. |
| H priority and clock | Verified for the timing. The clock rate itself was not read. | Same model at several priority levels. Then a short request while another process queued long ones. | 10.3 ms at default, 49.2 to 49.3 ms at background (4.8 times). 1.56 to 7.2 ms (4.6 times). Behind 17 ms utility work: 3.74 to 3.80 ms. At equal priority: 9.6 to 9.9 ms. |
| C channels | Partial. Blocks of 32 in output channels hold. Input channels do not step in blocks. | 24 parallel 3x3 convolutions summed, input and output counts varied apart, 3 passes. Also plain chains with equal counts. | See below. |
| F squeezed weights | Verified for these models | 8 layers of 1x1 convolution, 512 channels, random weights, 2 seeds, engine read bytes. | 8 bit: 0.537 and 0.534. 4 bit table: 0.308, 0.305. 4 bit linear: 0.309, 0.310. |
| B pace | Partial | 1.55 ms and 10.3 ms requests, back to back and 20 ms apart, with and without my own graphics load. 2 passes, 100 requests each. | 1.55 ms request: 7.7 ms paced (5.0 times), 2.0 to 2.1 ms with graphics busy. 10.3 ms request: 24.8 to 25.8 ms paced (2.4 to 2.5 times, under the claimed 3), 10.6 ms with graphics busy. |
| E switching off | Verified | Power state sampled every 0.27 s after a burst (1 run). First request after a gap, 10 gaps, 3 repeats. | State goes off between 5.8 and 6.05 s. Gaps up to 5.7 s: 8 to 13 ms. Gaps of 6.2 s and more: 46 to 50 ms, except one 6.2 s gap that took 12.4 ms. |
| D memory | Verified | Chains of 8 3x3 layers, 3 channel widths, engine written bytes divided by piece size. | 960 KiB and below: only the output is written. 1024 to 1856 KiB: 3 of 7 inner pieces written. All 7 from 1984 KiB (64 and 128 channels) or 2048 KiB (32 channels). |
| G refusals | Verified as compute plan preference | Each operation alone, then between six large convolutions. | sin, cos, cumsum, topk, argsort, gather, reduce_prod, band_part, conv 14 and 15: processor. relu, conv 7 and 13: engine. |

## Claim A, scope

- Matrix multiply with two run-time inputs: 64 batches, 128, 200, 256 and 320 terms. Core ML kept smaller ones (2, 8, 40 terms) on the processor, and the form without transpose_x too. So these use transpose_x.
- Convolution: 1x1 with 48 and 300 input channels, 3x3 with 6. Linear: 512 inputs.
- Value kinds: normal, tiny with subnormals, exponent sums near -17, products on half steps, all finite bit patterns, overflow, sums that cross the limit and return, rare oversize products, exact limit values, larger values with final rounding.
- 2 input sets per case, 4,000 randomly chosen outputs per set. The rest of each output was not compared.
- Each alternative rule fails, so the test can tell them apart. Mismatches: no drop rule 130,430. Ties to even on products 49,393. Ties to even on the total 5,466. No special case 194,383. Range judged only at the end 214,524. Channels added in reverse order 307. 3x3 added position by position instead of channel by channel 80.
- Not tested: bias, grouped or depthwise convolution, fused activations, infinite or NaN inputs.

## Claim C, numbers (ms per request, median, first pass of c_sum.txt)

| channels | 32 | 36 | 48 | 64 | 68 | 80 | 92 | 96 | 100 | 128 |
|---|---|---|---|---|---|---|---|---|---|---|
| output varied, input 64 | .47 | .85 | .86 | .78 | 1.09 | 1.05 | 1.09 | 1.07 | 1.32 | 1.36 |
| input varied, output 64 | .52 | .50 | .63 | .77 | .80 | .90 | 1.01 | 1.10 | 1.14 | 1.26 |

- Output: flat inside each block of 32, about +0.25 ms per block. Passes 1 to 3 agree.
- The step at 96 to 100 was 0.65 of the block ratio. My mark was 0.70, so it misses by a little.
- Input: rises through the block. It is not a 32 block step. Passes 2 and 3 read higher than pass 1 between 36 and 80.
- Plain chains, equal counts: 36 channels cost 11.1 us per input channel and 64 cost 9.5 us (17 percent apart).
- "Smaller counts are cheaper at some kernel sizes": not tested. My small chains ran on the processor.
- The add layers that join the branches also grow with output channels. They may add to the output step.
- My first design (16 separate outputs) was dominated by output handling and is not used. Its results are kept in c_fan_*.txt.

## Notes on H, B and F

- At background priority the counters show almost no time in the SOC0_ANE_F1 and F2 states (F1 active 48,776 ticks of 195 million). At default, F1 is active 73 percent of the time. This fits a lower clock. It does not show 300 or 1500 MHz.
- The short request behind utility work takes 3.7 ms against about 8.5 ms of average wait left in a 17 ms job. So the long job is very likely set aside partway. The long jobs slow from 17.1 to 17.7 ms each.
- F ratios are total engine reads, inputs and inner data included. The weight bytes alone would give a smaller ratio. The 8 bit models also ran slower (0.375 ms against 0.286 ms).

## What surprised me

- Core ML put many small operations on the processor: relu, a 7x7 convolution, and matrix multiplies of hundreds of millions of multiply-adds. A test that does not check placement can easily time the processor.
- Zero mismatches in A, including the odd special case.
- The pace penalty depends strongly on how long the request is.

## Limits

- One machine, one session. Timings are sampled, not proofs.
- Compute plan is Core ML's preference. For G I did not run those models.
- Engine bytes for my runs were steady across repeats, and read zero in one 2 s idle sample before them. Other programs could still have used the engine at times.
- One command (the gap timing) ran past 2 minutes and finished in the background. It was my own process.
- No prior work was searched.

## Files

predict.py, selftest.py, check_a.py, a_cmp.txt, a_run_*.txt (claim A). drv.m, models.py, g_sandwich.py, bench.py, c_sum.py (probes). The other .txt files are printed results.

## Seen by accident

- git log showed four commit subjects about the author's Neural Engine work (scoring tests, an energy test, channel groups from 20 up, a write-up). I did not open those commits or any file on the closed list.
- A commit made by someone else at 07:23:55 includes early copies of my verify5 files. It holds my pass marks as first written, before my claim A runs.
- A file name in a status listing (LOG.md changed) was visible. I did not open it.
