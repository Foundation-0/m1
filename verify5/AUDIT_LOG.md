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
