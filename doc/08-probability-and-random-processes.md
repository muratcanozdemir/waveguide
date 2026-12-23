# Stage 8 — Probability and random processes

**Goal:** Model noise and uncertainty.

**Topics:** probability distributions, random variables, random processes, power spectra, noise.

**Depends on:** Stages 1 and 3.

## Checklist

- [ ] Use probability density functions and the CDF of common distributions
- [ ] Compute the mean, variance and autocorrelation of a random process
- [ ] Explain a wide-sense stationary process
- [ ] Describe Gaussian noise and its role in SNR
- [ ] Relate the power spectral density to the autocorrelation

## Random variables

A random variable $X$ has a **cumulative distribution function** $F(x) = P(X \le x)$ and, when it is continuous, a **probability density** $p(x) = dF/dx$. Probabilities are areas under $p$. The **mean** is $E[X] = \int x\, p(x)\, dx$ and the **variance** is $E[(X - E[X])^2]$ [1].

| Distribution | Density | Mean | Variance | Where it appears |
|---|---|---|---|---|
| Uniform on $(a, b)$ | $1/(b - a)$ | $(a + b)/2$ | $(b - a)^2/12$ | unknown carrier phase |
| Gaussian $N(\mu, \sigma^2)$ | $e^{-(x - \mu)^2/2\sigma^2}/(\sigma\sqrt{2\pi})$ | $\mu$ | $\sigma^2$ | thermal noise |
| Rayleigh($\sigma$) | $(r/\sigma^2)\, e^{-r^2/2\sigma^2}$, $r \ge 0$ | $\sigma\sqrt{\pi/2}$ | $(2 - \pi/2)\sigma^2$ | fading envelope |
| Exponential, mean $\Omega$ | $e^{-x/\Omega}/\Omega$, $x \ge 0$ | $\Omega$ | $\Omega^2$ | fading power |

The Gaussian CDF has no elementary form. Wireless texts use its tail, $Q(x) = P(Z > x)$ for $Z \sim N(0, 1)$, so $P(X > a) = Q((a - \mu)/\sigma)$. The Rayleigh envelope is $\sqrt{A^2 + B^2}$ for independent $A, B \sim N(0, \sigma^2)$, and its square is exponential with mean $2\sigma^2$ [2].

The **central limit theorem** says a sum of many small independent effects is close to Gaussian. That is why Gaussian models fit both thermal noise and the sum of many scattered radio paths.

## Random processes

A **random process** $x(t)$ is a random signal: one random variable for each time, or equivalently a random choice of a whole waveform, called a **realisation**. It is described by [1]

- mean: $m(t) = E[x(t)]$
- variance: $E[\lvert x(t) - m(t) \rvert^2]$
- autocorrelation: $R(t_1, t_2) = E[x(t_1)\, x^*(t_2)]$

**Wide-sense stationary (WSS):** the mean is constant and the autocorrelation depends only on the lag $\tau = t_1 - t_2$. Then $R(0)$ is the average power and $\lvert R(\tau) \rvert \le R(0)$. Example: $A \cos(2\pi f t + \Theta)$ with $\Theta$ uniform is WSS, with $R(\tau) = (A^2/2) \cos 2\pi f \tau$. With a fixed phase it is not, because its mean changes with time.

A process is **ergodic** when time averages of one realisation equal the ensemble averages. The estimators in the code assume this.

## Power spectral density

The **Wiener–Khinchin theorem** states that the power spectral density of a WSS process is the Fourier transform of its autocorrelation [3, 4]:

$$S(f) = \int R(\tau)\, e^{-j2\pi f \tau}\, d\tau$$

$S(f) \ge 0$, and its integral is the average power $R(0)$. Through an LTI filter, $S_y(f) = \lvert H(f) \rvert^2 S_x(f)$.

Example: the first-order recursion $x[n] = \rho\, x[n - 1] + \text{noise}$ has $R[m] = \rho^{\lvert m \rvert}$ at unit power, and so $S(F) = (1 - \rho^2)/(1 - 2\rho \cos 2\pi F + \rho^2)$. Slow correlation ($\rho$ near 1) puts the power at low frequencies.

The **periodogram** $\lvert X(F) \rvert^2/N$ of one block is a noisy estimate of $S$. Averaging over blocks reduces the variance.

## Gaussian noise and SNR

**Additive white Gaussian noise** (AWGN) is the standard receiver noise model [5, 6]:

- additive: $r(t) = s(t) + n(t)$
- white: flat PSD $N_0/2$ over all frequencies of interest, so samples are uncorrelated
- Gaussian: each sample is normally distributed

For thermal noise $N_0 = kT$, with Boltzmann's constant $k$, about −174 dBm/Hz at 290 K. A receiver of bandwidth $B$ and noise figure NF sees noise power $N = -174 + 10 \log_{10} B + \text{NF}$ dBm. The **signal-to-noise ratio** $\text{SNR} = P/N$ decides how well symbols can be told apart (Stage 11) and how many bits per second are possible (Stage 13).

## Worked example

A receiver has 1 MHz of bandwidth and a noise figure of 6 dB, and the signal arrives at −98 dBm.

1. Noise power: $-174 + 10\log_{10} 10^6 + 6 = -174 + 60 + 6 = -108$ dBm.
2. SNR: $-98 - (-108) = 10$ dB.

What does noise do to a decision? Suppose a sample should be $+1$ V or $-1$ V, the noise has $\sigma = 0.5$ V, and the receiver takes the sign. When $+1$ is sent, an error needs noise below $-1$ V, which is two standard deviations: $P = Q(2) \approx 0.023$. Halve $\sigma$ and it is four standard deviations, $Q(4) \approx 3 \cdot 10^{-5}$. **A little more SNR removes a great many errors.**

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** $X$ is Gaussian with mean 1 and variance 4. Find $P(X > 5)$. A fading power is exponential with mean $\Omega$: how likely is it to be below $\Omega/10$?

<details>
<summary>Solution</summary>

$P(X > 5) = Q((5 - 1)/2) = Q(2) \approx 0.023$. For the power, the CDF gives $1 - e^{-0.1} \approx 0.095$.

</details>

**2.** $w[n]$ is zero-mean, unit-variance white noise and $x[n] = w[n] + w[n - 1]$. Find its mean, variance and autocorrelation.

<details>
<summary>Solution</summary>

The mean is 0 and the variance is $1 + 1 = 2$. $R[0] = 2$, $R[\pm 1] = 1$ (one shared noise sample) and $R[m] = 0$ for larger lags.

</details>

**3.** Is $x(t) = A \cos(2\pi f t)$ wide-sense stationary when $A$ is random with zero mean and unit variance?

<details>
<summary>Solution</summary>

No. The mean is constant (zero), but $E[x(t_1) x(t_2)] = \cos(2\pi f t_1) \cos(2\pi f t_2)$ depends on the two times themselves, not only on their difference.

</details>

**4.** A receiver has 200 kHz bandwidth and a 7 dB noise figure. Find the noise power, and the SNR for a signal of −100 dBm.

<details>
<summary>Solution</summary>

$N = -174 + 10 \log_{10}(2 \times 10^5) + 7 \approx -114$ dBm, so the SNR is about 14 dB.

</details>

**5.** Find the power spectral density of $x[n] = w[n] + w[n - 1]$ from its autocorrelation, and check the total power.

<details>
<summary>Solution</summary>

$$S(F) = \sum_m R[m]\, e^{-j2\pi F m} = 2 + 2 \cos 2\pi F$$

It is largest at $F = 0$ and zero at $F = 0.5$. Its average over one period is 2, which equals $R[0]$.

</details>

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
