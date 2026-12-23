# Stage 7 — Analog modulation

**Goal:** Encode information onto carrier signals.

**Topics:** amplitude modulation (AM), basic AM transmitter principles, AM demodulation, modulation in time and frequency domains.

**Depends on:** Stages 2, 3 and 5.

## Checklist

- [ ] Write an AM signal and find its spectrum (carrier plus sidebands)
- [ ] Explain the basic structure of an AM transmitter
- [ ] Demodulate an AM signal (envelope or synchronous detection)
- [ ] Describe what modulation does to the spectrum in time and frequency domains

## Why modulate

A message such as speech occupies low frequencies. An efficient antenna is a sizeable fraction of a wavelength, and many users must share the air. Moving each message up to its own **carrier** frequency $f_c$ solves both.

## The AM signal

With a message $m(t)$, normalised so that $\lvert m \rvert \le 1$, conventional AM is [1]

$$s(t) = A_c\, [1 + \mu\, m(t)] \cos 2\pi f_c t$$

where $\mu$ is the **modulation index**. The bracket is the **envelope**. While $\mu \le 1$ it never goes negative.

For a tone $m(t) = \cos 2\pi f_m t$, the product-to-sum identity gives

$$s(t) = A_c \cos 2\pi f_c t + \frac{A_c \mu}{2} \cos 2\pi (f_c - f_m)t + \frac{A_c \mu}{2} \cos 2\pi (f_c + f_m)t$$

a **carrier** and two **sidebands**. In general, by the frequency-shift property of Stage 3,

$$S(f) = \frac{A_c}{2} \big(\delta(f - f_c) + \delta(f + f_c)\big) + \frac{A_c \mu}{2} \big(M(f - f_c) + M(f + f_c)\big)$$

The message spectrum is copied to $\pm f_c$. A message of bandwidth $B$ needs a transmission bandwidth of $2B$.

The carrier carries no information but most of the power. The sideband fraction is $\mu^2 P_m/(1 + \mu^2 P_m)$, at most $\tfrac13$ for a tone at $\mu = 1$. **Double sideband suppressed carrier** (DSB-SC), $m(t) \cos 2\pi f_c t$, drops the carrier and saves that power, at the price of a harder receiver.

## Transmitter

A basic AM transmitter has these blocks:

1. **Audio stage:** amplify the message and band-limit it to $B$.
2. **Oscillator:** a stable carrier at $f_c$.
3. **Modulator:** add the bias (the "1") and multiply by the carrier.
4. **Power amplifier and band-pass filter:** raise the level and keep only $f_c \pm B$.
5. **Antenna.**

## Demodulation

**Synchronous (coherent) detection.** Multiply by a local carrier:

$$s(t) \cos(2\pi f_c t + \theta) = \tfrac12 \cdot \text{envelope} \cdot \big(\cos\theta + \cos(4\pi f_c t + \theta)\big)$$

A low-pass filter removes the term at $2f_c$. The output is scaled by $\cos\theta$, so the receiver must track the carrier phase: at $\theta = 90°$ it gets nothing. This works for any $\mu$ and for DSB-SC.

**Envelope detection.** A diode charges a capacitor at each carrier peak and a resistor discharges it slowly. No local oscillator is needed. It requires $\mu \le 1$, and a time constant $RC$ with $1/f_c \ll RC \ll 1/B$: short enough to follow the message, long enough to bridge carrier cycles. With $\mu > 1$ the envelope folds over and the output is distorted.

## Time and frequency views

| Operation | Time | Frequency |
|---|---|---|
| Modulation | amplitude of the carrier follows the message | spectrum moves to $\pm f_c$ |
| Demodulation | recover the envelope | move back to 0, then low-pass |

Modulation is linear but **time-varying**, so it can create new frequencies, which no LTI system can. Modern digital systems use the same idea with two carriers 90° apart, cos and sin (Stage 11) [2].

## Worked example

A 1 MHz carrier of amplitude 10 V is modulated by a 5 kHz tone with $\mu = 0.5$.

1. The envelope is $10\,(1 + 0.5\cos 2\pi \cdot 5000t)$, swinging between 5 V and 15 V. It stays positive, so an envelope detector works.
2. The lines are the carrier at 1000 kHz, 10 V, and sidebands at 995 and 1005 kHz of $10 \cdot 0.5/2 = 2.5$ V each.
3. The bandwidth is $2 \cdot 5 = 10$ kHz.
4. Into 1 Ω, a sinusoid of amplitude $A$ carries $A^2/2$: the carrier 50 W, the two sidebands $2 \cdot 3.125 = 6.25$ W.

Only $6.25/56.25 \approx 11$ % of the transmitted power carries the message.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** For $s(t) = 10\, [1 + 0.5 \cos(2\pi \cdot 1000 t)] \cos(2\pi \cdot 10^5 t)$, give the spectral lines, the bandwidth and the fraction of power in the sidebands.

<details>
<summary>Solution</summary>

A carrier of amplitude 10 at 100 kHz and sidebands of amplitude $A_c\mu/2 = 2.5$ at 99 and 101 kHz. The bandwidth is 2 kHz. The sideband fraction is $0.125/1.125 = 1/9 \approx 11\,\%$.

</details>

**2.** A transmitter has a 5 kHz message and a 1 MHz carrier. What should the audio filter and the final band-pass filter pass?

<details>
<summary>Solution</summary>

The audio stage passes 0 to 5 kHz. After modulation and amplification, the band-pass filter keeps $f_c \pm B$, from 995 to 1005 kHz, and removes harmonics of the carrier.

</details>

**3.** A synchronous detector has a phase error of 60°. What does it do to the output? For an envelope detector with the same carrier and message, suggest an $RC$.

<details>
<summary>Solution</summary>

The output is multiplied by $\cos 60^\circ = 0.5$, a 6 dB loss. The envelope detector needs $1\ \mu\text{s} \ll RC \ll 200\ \mu\text{s}$; about 20 µs works.

</details>

**4.** Where are the spectral lines of $\cos(2\pi f_m t) \cos(2\pi f_c t)$? Could an LTI filter produce it from the message?

<details>
<summary>Solution</summary>

Two lines at $f_c - f_m$ and $f_c + f_m$ (and their negatives), each a cosine of amplitude one half, with none at $f_c$. An LTI filter cannot create a frequency that is not in its input, so this needs a time-varying operation.

</details>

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
