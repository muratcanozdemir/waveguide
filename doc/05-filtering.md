# Stage 5 — Filtering

**Goal:** Modify signals in the frequency domain.

**Source topics (ENS 211):** FIR filters, frequency response of LTI systems, FIR filters and continuous-time systems, magnitude and phase response, frequency-selective filters (low-, high-, band-pass), time- and frequency-domain filtering.

**Depends on:** Stage 4.

## Checklist

- [ ] Compute the frequency response of an FIR filter from its impulse response
- [ ] Read magnitude and phase response plots
- [ ] Identify low-pass, high-pass and band-pass behaviour from a response
- [ ] Filter a signal in time (convolution) and in frequency (spectrum multiplication), and compare
- [ ] Explain how filtering can be done by spectrum manipulation

**Practical:** signal visualisation and filtering. The course uses MATLAB; here it is NumPy and Matplotlib.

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
