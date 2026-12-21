# Stage 2 — Fourier series

**Goal:** Decompose periodic signals.

**Source topics (ENS 211):** frequency and angular frequency, amplitude and phase spectra, complex exponential representation, Fourier series, analysis and synthesis, harmonics, spectra of periodic signals.

**Depends on:** Stage 1.

## Checklist

- [ ] Compute Fourier series coefficients of a periodic signal
- [ ] Reconstruct a signal from its coefficients (synthesis)
- [ ] Plot amplitude and phase spectra, and identify the harmonics
- [ ] Explain how the fundamental period sets the harmonic spacing

## The idea

A periodic signal with period T₀ can be written as a sum of complex exponentials whose frequencies are whole multiples of f₀ = 1/T₀ [1, 2]:

**Synthesis:** x(t) = Σ aₖ e^{j2πkf₀t}, over all integers k

**Analysis:** aₖ = (1/T₀) ∫ x(t) e^{−j2πkf₀t} dt, over any one period

The analysis formula works because the exponentials are **orthogonal** over a period: the average of e^{j2πkf₀t}·e^{−j2πmf₀t} is 1 when k = m and 0 otherwise. Multiplying x(t) by e^{−j2πmf₀t} and averaging therefore removes every term but the m-th.

The series converges to x(t) wherever x is continuous and well behaved (the Dirichlet conditions), and to the midpoint of a jump where it is not [2].

## Coefficients: a worked example

Take the square wave that is +1 on the first half of each period and −1 on the second.

- a₀ is the average value, here 0.
- For k ≠ 0, the two half-period integrals give aₖ = (1 − (−1)ᵏ)/(jπk).

So aₖ = 2/(jπk) for odd k and 0 for even k. Pairing k with −k gives a real series:

x(t) = (4/π)·[sin(ω₀t) + sin(3ω₀t)/3 + sin(5ω₀t)/5 + …], with ω₀ = 2πf₀

Useful symmetries for a real signal:

- a₋ₖ = aₖ*, so the amplitude spectrum is even and the phase spectrum is odd.
- x even (x(−t) = x(t)) gives real aₖ. x odd gives imaginary aₖ.
- Half-wave symmetry, x(t + T₀/2) = −x(t), removes all even harmonics.

## Synthesis and the Gibbs phenomenon

A computer keeps finitely many terms, |k| ≤ K. For a smooth signal the error falls quickly as K grows. At a jump, the partial sum overshoots by about 9 % of the jump height. Adding terms makes the ripple narrower but not lower [3]. The overshoot is called the **Gibbs phenomenon**.

How fast |aₖ| decays tells you how smooth the signal is: 1/k for a signal with jumps (square wave), 1/k² for a continuous signal with corners (triangle wave).

## Amplitude and phase spectra

Plot |aₖ| and arg aₖ against frequency kf₀ to get a **line spectrum**. Each line is a **harmonic**: k = ±1 is the fundamental, k = ±2 the second harmonic, and so on. k = 0 is the DC term, the average value. A real cosine A cos(2πf₀t + φ) has two lines, at ±f₀, each of height A/2 and with phases ±φ.

**Parseval's theorem** says the average power can be computed in either domain [2]:

(1/T₀) ∫ |x(t)|² dt = Σ |aₖ|²

For the square wave the power is 1, and the two fundamental lines alone carry 8/π² ≈ 81 % of it.

## Period and harmonic spacing

Lines sit at kf₀ = k/T₀, so their spacing is 1/T₀. A longer period packs the lines closer together. For a pulse train with fixed pulse width τ, the coefficients are

aₖ = (τ/T₀)·sinc(kτ/T₀), with sinc(u) = sin(πu)/(πu)

As T₀ grows, the lines crowd together under a fixed sinc-shaped envelope whose first zero is at 1/τ. In the limit T₀ → ∞ the signal is a single pulse and the line spectrum becomes a continuous one: the Fourier transform of Stage 3.

## Interactive demo

Open the [Stage 2 demo](demos/lab/index.html?path=stage02_fourier_series/demo.ipynb) to choose a waveform, change the number of harmonics and the period, and watch the partial sum and the line spectrum.

## Implementation

The functions below are in `implementations/stage02_fourier_series/signals.py`, and the tests are in `tests/test_stage02_fourier_series.py`.

```python
{{#include ../implementations/stage02_fourier_series/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapter 3.
2. A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd ed., Prentice Hall, 1997. Chapter 3.
3. J. W. Gibbs, "Fourier's series", *Nature*, vol. 59, p. 606, 1899. [doi:10.1038/059606a0](https://doi.org/10.1038/059606a0)
