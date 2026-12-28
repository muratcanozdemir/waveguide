# Stage 5 — Filtering

**Goal:** Modify signals in the frequency domain.

**Topics:** FIR filters, frequency response of LTI systems, FIR filters and continuous-time systems, magnitude and phase response, frequency-selective filters (low-, high-, band-pass), time- and frequency-domain filtering.

**Depends on:** Stage 4.

> **Here for the sound?** A low-pass filter with feedback is the voice of a
> [fat synth bass](https://muratcanozdemir.github.io/signalforge/02-synth-bass.html).
> Signalforge builds it. To stay with telecommunications, read on.

## Checklist

- [ ] Compute the frequency response of an FIR filter from its impulse response
- [ ] Read magnitude and phase response plots
- [ ] Identify low-pass, high-pass and band-pass behaviour from a response
- [ ] Filter a signal in time (convolution) and in frequency (spectrum multiplication), and compare
- [ ] Explain how filtering can be done by spectrum manipulation

**Practical:** signal visualisation and filtering, with NumPy and Matplotlib.

## Frequency response

Put a complex exponential $x[n] = e^{j2\pi F n}$ into an LTI system. Convolution gives [1]

$$y[n] = \sum_k h[k]\, e^{j2\pi F(n - k)} = H(F)\, e^{j2\pi F n}, \quad \text{where } H(F) = \sum_k h[k]\, e^{-j2\pi F k}$$

The output is the same exponential, multiplied by one complex number. So a sinusoid stays a sinusoid at the same frequency:

$$\cos(2\pi F n) \to \lvert H(F) \rvert \cos\big(2\pi F n + \arg H(F)\big)$$

$F$ is in cycles per sample. $H$ repeats with period 1, and for real $h$ it has conjugate symmetry, so $0 \le F \le 0.5$ tells the whole story.

Example: the two-point average $h = \{\tfrac12, \tfrac12\}$ has $H(F) = \tfrac12(1 + e^{-j2\pi F}) = e^{-j\pi F} \cos(\pi F)$. The gain falls from 1 at $F = 0$ to 0 at $F = 0.5$.

## Reading magnitude and phase plots

- **Magnitude** $\lvert H(F) \rvert$: the gain at each frequency. In decibels it is $20 \log_{10} \lvert H \rvert$, so 0 dB passes unchanged and −40 dB is a gain of 0.01.
- **Phase** $\arg H(F)$: the shift at each frequency. A straight line of slope $-2\pi D$ means every frequency is delayed by the same $D$ samples. Symmetric FIR taps give this **linear phase**, with $D = (L - 1)/2$ for $L$ taps [2]. A jump of $\pi$ in the plot is a sign change of $H$, not a discontinuity in the delay.

## Filter types

| Type | Passes | Stops |
|---|---|---|
| Low-pass | low $F$ | high $F$ |
| High-pass | high $F$ | low $F$ |
| Band-pass | a band | below and above it |

An ideal low-pass with cutoff $F_c$ has $h[n] = 2F_c\, \mathrm{sinc}(2F_c n)$, which lasts forever in both directions. Cutting it to $L$ taps leaves ripples. Multiplying by a smooth **window** (here Hamming) lowers the ripples at the price of a wider transition band, and more taps narrow that band again [2].

Two other filters follow from the low-pass:

- high-pass = $\delta[n - D]$ − low-pass
- band-pass = low-pass($F_\text{high}$) − low-pass($F_\text{low}$)

## Two ways to filter

1. **Time domain:** $y = x * h$.
2. **Frequency domain:** take the DFTs of $x$ and $h$, multiply, and transform back.

A product of DFTs corresponds to **circular** convolution. Zero-padding both sequences to at least $\mathrm{len}(x) + \mathrm{len}(h) - 1$ makes it equal to ordinary convolution, and then the two methods agree to rounding error. With the FFT the second method is much faster for long filters [3].

Manipulating the spectrum directly, for example setting unwanted bins to zero, is also filtering. It is simple but it works on a whole block at once, is not causal, and a sharp cut in frequency spreads ringing in time.

## Filtering continuous-time signals

A digital filter can process an analog signal: sample at rate $f_s$, filter, and reconstruct. For inputs below $f_s/2$ the whole chain behaves as a continuous-time LTI system with response $H(f/f_s)$ [1]. Stage 6 shows why the limit is $f_s/2$.

## Worked example

What does a three-sample moving average, $h = \{\tfrac13, \tfrac13, \tfrac13\}$, do to a signal sampled at 8 kHz?

1. $H(F) = \tfrac13(1 + e^{-j2\pi F} + e^{-j4\pi F})$.
2. Take out the middle term's phase: $H(F) = e^{-j2\pi F}\,\frac{1 + 2\cos 2\pi F}{3}$. The exponential is a delay of one sample at every frequency.
3. Evaluate the size:

| $F$ | Hz at 8 kHz | $\lvert H \rvert$ |
|---|---|---|
| 0 | 0 | 1 |
| 1/4 | 2000 | 1/3 |
| 1/3 | 2667 | 0 |
| 1/2 | 4000 | 1/3 |

It is a low-pass, though a poor one: a tone at 2667 Hz vanishes, since three samples then cover exactly one cycle, but 4000 Hz still gets through at a third.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the frequency response of $h = \{1, 0, -1\}$.

<details>
<summary>Solution</summary>

$$H(F) = 1 - e^{-j4\pi F} = e^{-j2\pi F}\big(e^{j2\pi F} - e^{-j2\pi F}\big) = 2j \sin(2\pi F)\, e^{-j2\pi F}$$

</details>

**2.** For that filter, what is the gain in dB at $F = 0.25$, and by how many samples does it delay the signal?

<details>
<summary>Solution</summary>

$\lvert H(0.25) \rvert = 2$, which is $20 \log_{10} 2 \approx 6$ dB. For $0 < F < 0.5$ the phase is $\pi/2 - 2\pi F$: a straight line of slope $-2\pi$, so the delay is 1 sample, $(L - 1)/2$ for $L = 3$ taps.

</details>

**3.** Classify $\{0.5, -0.5\}$, $\{0.25, 0.5, 0.25\}$ and $\{0.5, 0, -0.5\}$ as low-pass, high-pass or band-pass.

<details>
<summary>Solution</summary>

Their gains are $\sin(\pi F)$, $\cos^2(\pi F)$ and $\lvert \sin 2\pi F \rvert$ for $0 \le F \le 0.5$. The first rises from 0 to 1 (**high-pass**), the second falls from 1 to 0 (**low-pass**), and the third is 0 at both ends and 1 at $F = 0.25$ (**band-pass**).

</details>

**4.** Filter $x = \{1, 1\}$ with $h = \{1, 1\}$ by convolution and again with 4-point DFTs.

<details>
<summary>Solution</summary>

Convolution gives $\{1, 2, 1\}$. The 4-point DFT of each sequence is $\{2, 1 - j, 0, 1 + j\}$. The product is $\{4, -2j, 0, 2j\}$ and its inverse DFT is $\{1, 2, 1, 0\}$: the same result, followed by a zero.

</details>

**5.** What happens in the previous exercise with 2-point DFTs, and why?

<details>
<summary>Solution</summary>

Both DFTs are $\{2, 0\}$, the product is $\{4, 0\}$ and the inverse is $\{2, 2\}$. Multiplying DFTs is **circular** convolution: the third output sample wraps round and adds to the first. Zero-padding to at least 3 points prevents it.

</details>

## Interactive demo

Open the [Stage 5 demo](demos/lab/index.html?path=stage05_filtering/demo.ipynb) to design a filter and apply it to a sum of tones with noise.

## Implementation

The functions below are in `implementations/stage05_filtering/signals.py`, and the tests are in `tests/test_stage05_filtering.py`.

```python
{{#include ../implementations/stage05_filtering/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapters 5 and 6.
2. A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd ed., Prentice Hall, 1997. Chapter 6.
3. J. W. Cooley and J. W. Tukey, "An algorithm for the machine calculation of complex Fourier series", *Mathematics of Computation*, vol. 19, pp. 297–301, 1965. [doi:10.1090/S0025-5718-1965-0178586-1](https://doi.org/10.1090/S0025-5718-1965-0178586-1)
