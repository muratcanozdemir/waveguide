# Stage 8 — Probability and random processes

**Goal:** Model noise and uncertainty.

**Source:** Not covered in the ENS 211 syllabus. This stage is needed for TE 412 and comes from the mathematical foundations in the introduction.

**Depends on:** Stages 1 and 3.

## Checklist

- [ ] Use probability density functions and the CDF of common distributions
- [ ] Compute the mean, variance and autocorrelation of a random process
- [ ] Explain a wide-sense stationary process
- [ ] Describe Gaussian noise and its role in SNR
- [ ] Relate the power spectral density to the autocorrelation

## Random variables

A random variable X has a **cumulative distribution function** F(x) = P(X ≤ x) and, when it is continuous, a **probability density** p(x) = dF/dx. Probabilities are areas under p. The **mean** is E[X] = ∫ x·p(x) dx and the **variance** is E[(X − E[X])²] [1].

| Distribution | Density | Mean | Variance | Where it appears |
|---|---|---|---|---|
| Uniform on (a, b) | 1/(b − a) | (a + b)/2 | (b − a)²/12 | unknown carrier phase |
| Gaussian N(μ, σ²) | e^{−(x−μ)²/2σ²}/(σ√(2π)) | μ | σ² | thermal noise |
| Rayleigh(σ) | (r/σ²)e^{−r²/2σ²}, r ≥ 0 | σ√(π/2) | (2 − π/2)σ² | fading envelope |
| Exponential, mean Ω | e^{−x/Ω}/Ω, x ≥ 0 | Ω | Ω² | fading power |

The Gaussian CDF has no elementary form. Wireless texts use its tail, Q(x) = P(Z > x) for Z ~ N(0, 1), so P(X > a) = Q((a − μ)/σ). The Rayleigh envelope is √(A² + B²) for independent A, B ~ N(0, σ²), and its square is exponential with mean 2σ² [2].

The **central limit theorem** says a sum of many small independent effects is close to Gaussian. That is why Gaussian models fit both thermal noise and the sum of many scattered radio paths.

## Random processes

A **random process** x(t) is a random signal: one random variable for each time, or equivalently a random choice of a whole waveform, called a **realisation**. It is described by [1]

- mean: m(t) = E[x(t)]
- variance: E[|x(t) − m(t)|²]
- autocorrelation: R(t₁, t₂) = E[x(t₁)·x*(t₂)]

**Wide-sense stationary (WSS):** the mean is constant and the autocorrelation depends only on the lag τ = t₁ − t₂. Then R(0) is the average power and |R(τ)| ≤ R(0). Example: A·cos(2πft + Θ) with Θ uniform is WSS, with R(τ) = (A²/2)·cos 2πfτ. With a fixed phase it is not, because its mean changes with time.

A process is **ergodic** when time averages of one realisation equal the ensemble averages. The estimators in the code assume this.

## Power spectral density

The **Wiener–Khinchin theorem** states that the power spectral density of a WSS process is the Fourier transform of its autocorrelation [3, 4]:

S(f) = ∫ R(τ) e^{−j2πfτ} dτ

S(f) ≥ 0, and its integral is the average power R(0). Through an LTI filter, S_y(f) = |H(f)|²·S_x(f).

Example: the first-order recursion x[n] = ρ·x[n − 1] + noise has R[m] = ρ^{|m|} at unit power, and so S(F) = (1 − ρ²)/(1 − 2ρ cos 2πF + ρ²). Slow correlation (ρ near 1) puts the power at low frequencies.

The **periodogram** |X(F)|²/N of one block is a noisy estimate of S. Averaging over blocks reduces the variance.

## Gaussian noise and SNR

**Additive white Gaussian noise** (AWGN) is the standard receiver noise model [5, 6]:

- additive: r(t) = s(t) + n(t)
- white: flat PSD N₀/2 over all frequencies of interest, so samples are uncorrelated
- Gaussian: each sample is normally distributed

For thermal noise N₀ = k·T, with Boltzmann's constant k, about −174 dBm/Hz at 290 K. A receiver of bandwidth B and noise figure NF sees noise power N = −174 + 10·log₁₀B + NF dBm. The **signal-to-noise ratio** SNR = P/N decides how well symbols can be told apart (Stage 10) and how many bits per second are possible (Stage 11).

## Interactive demo

Open the [Stage 8 demo](demos/lab/index.html?path=stage08_random_processes/demo.ipynb) to compare histograms with densities, and autocorrelation with the spectrum.

## Implementation

The functions below are in `implementations/stage08_random_processes/signals.py`, and the tests are in `tests/test_stage08_random_processes.py`.

```python
{{#include ../implementations/stage08_random_processes/signals.py}}
```

## References

1. A. Papoulis and S. U. Pillai, *Probability, Random Variables, and Stochastic Processes*, 4th ed., McGraw-Hill, 2002.
2. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapter 3 and Appendix B. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
3. N. Wiener, "Generalized harmonic analysis", *Acta Mathematica*, vol. 55, pp. 117–258, 1930. [doi:10.1007/BF02546511](https://doi.org/10.1007/BF02546511)
4. A. Khintchine, "Korrelationstheorie der stationären stochastischen Prozesse", *Mathematische Annalen*, vol. 109, pp. 604–615, 1934. [doi:10.1007/BF01449156](https://doi.org/10.1007/BF01449156)
5. S. O. Rice, "Mathematical analysis of random noise", *Bell System Technical Journal*, vol. 23, pp. 282–332, 1944. [doi:10.1002/j.1538-7305.1944.tb00874.x](https://doi.org/10.1002/j.1538-7305.1944.tb00874.x)
6. J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed., McGraw-Hill, 2008.
