# Stage 7 — Modulation

**Goal:** Encode information onto carrier signals.

**Source topics (ENS 211):** amplitude modulation (AM), basic AM transmitter principles, AM demodulation, modulation in time and frequency domains.

**Depends on:** Stages 2, 3 and 5.

## Checklist

- [ ] Write an AM signal and find its spectrum (carrier plus sidebands)
- [ ] Explain the basic structure of an AM transmitter
- [ ] Demodulate an AM signal (envelope or synchronous detection)
- [ ] Describe what modulation does to the spectrum in time and frequency domains

## Why modulate

A message such as speech occupies low frequencies. An efficient antenna is a sizeable fraction of a wavelength, and many users must share the air. Moving each message up to its own **carrier** frequency f_c solves both.

## The AM signal

With a message m(t), normalised so that |m| ≤ 1, conventional AM is [1]

s(t) = A_c [1 + μ·m(t)] cos 2πf_c t

where μ is the **modulation index**. The bracket is the **envelope**. While μ ≤ 1 it never goes negative.

For a tone m(t) = cos 2πf_m t, the product-to-sum identity gives

s(t) = A_c cos 2πf_c t + (A_c μ/2) cos 2π(f_c − f_m)t + (A_c μ/2) cos 2π(f_c + f_m)t

a **carrier** and two **sidebands**. In general, by the frequency-shift property of Stage 3,

S(f) = (A_c/2)·(δ(f − f_c) + δ(f + f_c)) + (A_c μ/2)·(M(f − f_c) + M(f + f_c))

The message spectrum is copied to ±f_c. A message of bandwidth B needs a transmission bandwidth of 2B.

The carrier carries no information but most of the power. The sideband fraction is μ²P_m/(1 + μ²P_m), at most ⅓ for a tone at μ = 1. **Double sideband suppressed carrier** (DSB-SC), m(t)·cos 2πf_c t, drops the carrier and saves that power, at the price of a harder receiver.

## Transmitter

A basic AM transmitter has these blocks:

1. **Audio stage:** amplify the message and band-limit it to B.
2. **Oscillator:** a stable carrier at f_c.
3. **Modulator:** add the bias (the "1") and multiply by the carrier.
4. **Power amplifier and band-pass filter:** raise the level and keep only f_c ± B.
5. **Antenna.**

## Demodulation

**Synchronous (coherent) detection.** Multiply by a local carrier:

s(t)·cos(2πf_c t + θ) = ½·envelope·(cos θ + cos(4πf_c t + θ))

A low-pass filter removes the term at 2f_c. The output is scaled by cos θ, so the receiver must track the carrier phase: at θ = 90° it gets nothing. This works for any μ and for DSB-SC.

**Envelope detection.** A diode charges a capacitor at each carrier peak and a resistor discharges it slowly. No local oscillator is needed. It requires μ ≤ 1, and a time constant RC with 1/f_c ≪ RC ≪ 1/B: short enough to follow the message, long enough to bridge carrier cycles. With μ > 1 the envelope folds over and the output is distorted.

## Time and frequency views

| Operation | Time | Frequency |
|---|---|---|
| Modulation | amplitude of the carrier follows the message | spectrum moves to ±f_c |
| Demodulation | recover the envelope | move back to 0, then low-pass |

Modulation is linear but **time-varying**, so it can create new frequencies, which no LTI system can. Modern digital systems use the same idea with two carriers 90° apart, cos and sin (Stage 10) [2].

## Interactive demo

Open the [Stage 7 demo](demos/lab/index.html?path=stage07_modulation/demo.ipynb) to change the modulation index and compare both detectors.

## Implementation

The functions below are in `implementations/stage07_modulation/signals.py`, and the tests are in `tests/test_stage07_modulation.py`.

```python
{{#include ../implementations/stage07_modulation/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapter 12.
2. J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed., McGraw-Hill, 2008.
