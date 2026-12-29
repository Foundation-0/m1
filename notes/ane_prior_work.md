# Earlier work on Apple's Neural Engine

Collected 29 December 2026 by a search agent, before the fresh tests in [LOG.md](../LOG.md) section 12. It covers M1 and M1 Max, with other chips where nothing else was found.
This was not an exhaustive search. The longest source was read in part: numerics, execution, speed, power, memory and differences between chips.

"Not found" below means not found in these sources.

## Sources

| Short name | What it is |
|---|---|
| Bryngelson | S. H. Bryngelson, *Apple Neural Engine: Architecture, Programming, and Performance*, [arXiv 2606.22283](https://arxiv.org/abs/2606.22283). By far the fullest. It uses private calls |
| Companion papers | [arXiv 2611.19101](https://arxiv.org/abs/2611.19101) (energy and speed) and [arXiv 2606.17090](https://arxiv.org/abs/2606.17090) (a tool for programming the engine) |
| Orion | [arXiv 2603.06728](https://arxiv.org/abs/2603.06728), mostly M4 |
| Hollemans | [The Neural Engine: what do we know about it?](https://github.com/hollance/neural-engine), from about 2020, which its author says may be wrong in places |
| Apple, transformers | [Deploying Transformers on the Apple Neural Engine](https://machinelearning.apple.com/research/neural-engine-transformers) |
| Apple, coremltools | [Number types](https://apple.github.io/coremltools/docs-guides/source/typed-execution.html), [flexible inputs](https://apple.github.io/coremltools/docs-guides/source/flexible-inputs.html), [speed of quantized models](https://apple.github.io/coremltools/docs-guides/source/opt-quantization-perf.html) |
| Apple, WWDC 2023 | [Improve Core ML integration with async prediction](https://developer.apple.com/videos/play/wwdc2023/10049/) |
| Linux driver | [eiln/ane](https://github.com/eiln/ane) |
| maderix | [Inside the M4 Apple Neural Engine](https://maderix.substack.com/p/inside-the-m4-apple-neural-engine), read through a summarising tool |

Bryngelson uses "M1" for both the M1 and the M1 Max.

## What they say, next to what section 12 found

| Subject | Earlier work | Here |
|---|---|---|
| Number format | float16 for weights and data (Apple) | Same |
| Plain sum over channels | Rounded in groups of four, then added like 32-bit floating point. 4096 and 1,024 ones give 5116 (Bryngelson 3.2) | Also 5116 |
| Sum in a layer with weights | Described the same way | Whole steps of 1/65,536, one channel at a time. The same sum gives 5120 |
| Ties | To even, from one case he calls unresolved (3.6) | Away from zero |
| Overflow | At 32,768 in multiply-add layers (3.7) | Same |
| Infinity minus infinity | 0 (3.6) | Same, and it stays 0 |
| Own memory | 2 MB (9.2, 21.5). A Linux project says 4 MB | About 2 MiB |
| 4-bit tables and zeros | Save memory traffic (3.3) | Same |
| 8-bit weights | Unpacked before reading, so no saving (3.3) | Read 0.54 of the 16-bit bytes |
| 3x3 kernels | The compiler uses Winograd's shortcut (4.1, 20.5) | No sign of it in the timing |
| Large kernels | Over 13 refused | Same |
| Clock | About 1.14 GHz, one state (10.5, 12.7) | Steps up to 1500 MHz |
| Time for the smallest request | 0.16 to 0.23 ms (2.3) | Fixed part of a request 0.22 to 0.33 ms, through Core ML |
| Requests at once | One. Two threads gave 1.04 times the speed (2.2) | One. Eight threads gave 1.03 times |
| Switched off when idle | Yes, no delay given. Linux's 1 s is the driver's own choice | After 5.7 to 5.8 s |
| First request after that | About 260 ms, a single report (10.5) | 38.6 ms |
| Energy | About 0.5 pJ for each floating-point operation, two to a multiply-add (10.4) | 0.60 pJ at full speed and 0.24 at background priority, by the same kind of counter |
| Loading | First load compiles, later ones use a cache tied to the path (Apple) | Same, with times |
| Cost of a detour to the processor | "Every switch has overhead" (Hollemans). No figure found | About 0.16 ms |
| Priority | Not found | Background is 4.86 times slower |

## Figures that disagree among the sources

- Top speed for the M1 appears as anything from 1.8 to 12 trillion floating-point operations a second. Shapes and methods differ.
- Memory of its own: 2, 4 and 32 MB. The last is a guess about the M4.
- Whether 8-bit weights speed up the arithmetic on the M1: yes in one chapter of Bryngelson, no in another.
