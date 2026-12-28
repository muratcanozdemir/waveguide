# Stage 6 — Sampling

**Goal:** Understand discretisation and aliasing.

**Topics:** sampling continuous-time signals, sampling theorem, Nyquist criterion, aliasing, bandlimited signals, reconstruction, interpolation, continuous-to-discrete conversion.

**Depends on:** Stages 3 and 5.

> **Here for the sound?** Aliasing is what a digital
> [overdrive pedal](https://muratcanozdemir.github.io/signalforge/08-overdrive.html) has to fight.
> Signalforge builds one from its circuit. To stay with telecommunications, read on.

## Checklist

- [ ] State the sampling theorem and the Nyquist rate
- [ ] Show the spectrum of a sampled signal and where replicas appear
- [ ] Given a sampling rate and a signal bandwidth, decide whether aliasing occurs
- [ ] Describe ideal reconstruction and interpolation
- [ ] Explain why an anti-aliasing filter is needed before sampling

## The sampling theorem

A signal is **bandlimited** to $B$ Hz if $X(f) = 0$ for $\lvert f \rvert > B$.

> A signal bandlimited to $B$ is determined by its samples $x(n/f_s)$ if $f_s > 2B$.

$2B$ is the **Nyquist rate**, and $f_s/2$ the **Nyquist frequency**. The result goes back to Nyquist's work on telegraph signalling [1] and was stated and used in this form by Shannon [2].

Converting $x(t)$ to the sequence $x[n] = x(n/f_s)$ is **continuous-to-discrete** (C/D) conversion. A real converter also rounds each sample to a finite number of bits, which is quantisation and is a separate effect.

## Spectrum of a sampled signal

Sampling is multiplication by an impulse train. By the transform pair from Stage 3, that convolves the spectrum with an impulse train [3]:

$$X_s(f) = f_s \sum_k X(f - k f_s)$$

So the sampled spectrum is the original, repeated at every multiple of $f_s$. A cosine at $f_0$ has lines at $\pm f_0 + k f_s$ for every integer $k$.

## Aliasing

If $f_s > 2B$ the copies do not overlap. Otherwise they do, and overlapping parts add and cannot be separated. A high frequency then appears as a low one, its **alias**. For a real sinusoid at $f$ the apparent frequency is the distance from $f$ to the nearest multiple of $f_s$.

At $f_s = 10$ Hz, tones at 3, 7, 13 and 17 Hz all give the same kind of samples, with apparent frequency 3 Hz.

To decide whether aliasing occurs, compare the highest frequency $B$ with $f_s/2$:

| $B$ | $f_s$ | Result |
|---|---|---|
| 3 kHz | 8 kHz | no aliasing |
| 5 kHz | 8 kHz | aliasing; 5 kHz appears at 3 kHz |
| 4 kHz | 8 kHz | not guaranteed; $\sin(2\pi \cdot 4000t)$ samples to all zeros |

## Reconstruction and interpolation

With no aliasing, an ideal low-pass with cutoff $f_s/2$ and gain $1/f_s$ removes all copies but the one at $k = 0$. In time this is **sinc interpolation** [2, 3]:

$$x(t) = \sum_n x[n]\, \mathrm{sinc}(f_s t - n)$$

Each sinc is 1 at its own sample and 0 at all others. The ideal filter is not causal and lasts forever, so practical converters use simpler pulses:

| Method | Pulse | Behaviour |
|---|---|---|
| Zero-order hold | rectangle of width $1/f_s$ | staircase |
| Linear | triangle of width $2/f_s$ | straight lines |
| Sinc | sinc | exact for bandlimited signals |

## Anti-aliasing filter

Real signals and noise are never exactly bandlimited. Anything above $f_s/2$ folds into the band of interest, and no processing after sampling can remove it. So a low-pass **anti-aliasing filter** goes before the sampler. Because it cannot cut off sharply, systems sample somewhat faster than $2B$: audio up to 20 kHz uses 44.1 or 48 kHz.

## Worked example

A recorder samples at 8 kHz with no anti-aliasing filter. Tones at 1, 5 and 9.5 kHz arrive together. What is heard on playback?

For each tone, find the nearest multiple of 8 kHz and take the distance to it:

| Tone | Nearest multiple | Heard at |
|---|---|---|
| 1 kHz | 0 | 1 kHz |
| 5 kHz | 8 kHz | 3 kHz |
| 9.5 kHz | 8 kHz | 1.5 kHz |

Two of the three are now at frequencies that were never sent, and nothing in the samples says so. A low-pass at 4 kHz *before* the sampler would have left only the first.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** A signal is the sum of tones at 1.2 kHz and 3.4 kHz. What is its Nyquist rate?

<details>
<summary>Solution</summary>

The highest frequency is 3.4 kHz, so the Nyquist rate is 6.8 kHz. The sampling rate must be above it.

</details>

**2.** A 3 kHz cosine is sampled at 8 kHz. List the spectral lines with $\lvert f \rvert \le 12$ kHz.

<details>
<summary>Solution</summary>

The lines are at $\pm 3 + 8k$ kHz: $\pm 3$, $\pm 5$ and $\pm 11$ kHz.

</details>

**3.** Tones at 200, 700 and 1300 Hz are sampled at 1000 Hz. What frequency does each appear to have?

<details>
<summary>Solution</summary>

200 Hz is below $f_s/2 = 500$ Hz and is unchanged. 700 Hz and 1300 Hz are each 300 Hz from the nearest multiple of $f_s$, so both appear at 300 Hz and cannot be told apart.

</details>

**4.** With $f_s = 1$ Hz, the samples are 1 at $n = 0$ and 0 elsewhere. What is the value at $t = 0.5$ s with a zero-order hold, linear interpolation and sinc interpolation?

<details>
<summary>Solution</summary>

The hold keeps the last sample: 1. Linear interpolation gives the midpoint: 0.5. Sinc interpolation gives $\mathrm{sinc}(0.5) = 2/\pi \approx 0.637$.

</details>

**5.** Audio is sampled at 48 kHz without a filter, and there is interference at 30 kHz. What is heard, and can it be removed afterwards?

<details>
<summary>Solution</summary>

30 kHz appears at $48 - 30 = 18$ kHz, inside the audio band. Afterwards it cannot be separated from a real 18 kHz sound, so a low-pass filter must remove it **before** the sampler.

</details>

## Interactive demo

Open the [Stage 6 demo](demos/lab/index.html?path=stage06_sampling/demo.ipynb) to move a tone past the Nyquist frequency, watch its alias and replicas, and compare interpolators.

## Implementation

The functions below are in `implementations/stage06_sampling/signals.py`, and the tests are in `tests/test_stage06_sampling.py`.

```python
{{#include ../implementations/stage06_sampling/signals.py}}
```

## References

1. H. Nyquist, "Certain topics in telegraph transmission theory", *Transactions of the AIEE*, vol. 47, pp. 617–644, 1928. [doi:10.1109/T-AIEE.1928.5055024](https://doi.org/10.1109/T-AIEE.1928.5055024)
2. C. E. Shannon, "Communication in the presence of noise", *Proceedings of the IRE*, vol. 37, pp. 10–21, 1949. [doi:10.1109/JRPROC.1949.232969](https://doi.org/10.1109/JRPROC.1949.232969)
3. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapters 4 and 12.
