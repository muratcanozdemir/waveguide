# Stage 3 — Fourier transform

**Goal:** Move between time and frequency domains.

**Topics:** CTFT, forward and inverse transforms, transforms of periodic and aperiodic signals, Laplace transform, Z-transform.

**Depends on:** Stage 2.

## Checklist

- [ ] Compute the CTFT of a basic aperiodic signal and its inverse
- [ ] Find the transform of a periodic signal (impulse train, sinusoid)
- [ ] Apply the main transform properties (linearity, shift, scaling, convolution)
- [ ] State the Laplace and Z-transform definitions and their regions of convergence
- [ ] Use a transform table to invert a simple transform

## The continuous-time Fourier transform

Letting the period of a Fourier series grow without bound turns the line spectrum into a continuous one [1, 2]:

**Forward:** $$X(f) = \int x(t)\, e^{-j2\pi f t}\, dt$$

**Inverse:** $$x(t) = \int X(f)\, e^{j2\pi f t}\, df$$

Both integrals run over all of $\mathbb{R}$. Books often use $\omega = 2\pi f$, which puts a factor $1/2\pi$ on the inverse. This book uses $f$ in Hz.

Two transforms worth computing by hand:

- **Rectangular pulse** of width $\tau$: $X(f) = \int_{-\tau/2}^{\tau/2} e^{-j2\pi f t}\, dt = \tau\, \mathrm{sinc}(f\tau)$, with $\mathrm{sinc}(u) = \sin(\pi u)/(\pi u)$. A narrow pulse has a wide spectrum.
- **Decaying exponential** $e^{-at}u(t)$, $a > 0$: $X(f) = \int_0^\infty e^{-(a + j2\pi f)t}\, dt = 1/(a + j2\pi f)$.

## Periodic signals

A periodic signal has infinite energy, so its transform uses delta functions:

| $x(t)$ | $X(f)$ |
|---|---|
| $1$ | $\delta(f)$ |
| $e^{j2\pi f_0 t}$ | $\delta(f - f_0)$ |
| $\cos 2\pi f_0 t$ | $\tfrac{1}{2}[\delta(f - f_0) + \delta(f + f_0)]$ |
| $\sum a_k e^{j2\pi kt/T_0}$ | $\sum a_k\, \delta(f - k/T_0)$ |
| $\sum \delta(t - nT)$ (impulse train) | $(1/T) \sum \delta(f - k/T)$ |

An impulse train in time is an impulse train in frequency. This is the fact behind the sampling theorem in Stage 6.

## Properties

| Property | Time | Frequency |
|---|---|---|
| Linearity | $a x(t) + b y(t)$ | $a X(f) + b Y(f)$ |
| Time shift | $x(t - t_0)$ | $X(f)\, e^{-j2\pi f t_0}$ |
| Frequency shift | $x(t)\, e^{j2\pi f_0 t}$ | $X(f - f_0)$ |
| Scaling | $x(at)$ | $X(f/a)/\lvert a \rvert$ |
| Convolution | $x(t) * h(t)$ | $X(f) H(f)$ |
| Multiplication | $x(t) y(t)$ | $X(f) * Y(f)$ |

A delay changes only the phase. **Parseval:** $$\int \lvert x(t) \rvert^2\, dt = \int \lvert X(f) \rvert^2\, df$$

## Laplace transform

The (bilateral) Laplace transform replaces $j2\pi f$ by a complex variable $s = \sigma + j\omega$:

$$X(s) = \int x(t)\, e^{-st}\, dt$$

It converges for $s$ in a vertical strip or half-plane, the **region of convergence** (ROC). The formula alone does not fix the signal: both $e^{-at}u(t)$ and $-e^{-at}u(-t)$ give $1/(s + a)$, the first for $\mathrm{Re}\, s > -a$ and the second for $\mathrm{Re}\, s < -a$ [2].

If the ROC contains the imaginary axis, $X(f)$ is $X(s)$ at $s = j2\pi f$. For a causal system with rational $H(s)$, the ROC is to the right of the rightmost pole, so the system is stable exactly when every pole has $\mathrm{Re}\, p < 0$.

## Z-transform

The discrete-time counterpart is [1, 2]:

$$X(z) = \sum x[n]\, z^{-n}$$

The ROC is an annulus. For example $a^n u[n]$ gives $1/(1 - a z^{-1})$ with $\lvert z \rvert > \lvert a \rvert$. The frequency response is $X(z)$ on the unit circle, $z = e^{j2\pi F}$. A causal rational $H(z)$ is stable exactly when every pole satisfies $\lvert p \rvert < 1$.

## Inverting with a table

| $x$ | $X$ | ROC |
|---|---|---|
| $\delta(t)$ | $1$ | all $s$ |
| $u(t)$ | $1/s$ | $\mathrm{Re}\, s > 0$ |
| $e^{-at}u(t)$ | $1/(s + a)$ | $\mathrm{Re}\, s > -a$ |
| $t e^{-at}u(t)$ | $1/(s + a)^2$ | $\mathrm{Re}\, s > -a$ |
| $\delta[n]$ | $1$ | all $z$ |
| $u[n]$ | $1/(1 - z^{-1})$ | $\lvert z \rvert > 1$ |
| $a^n u[n]$ | $1/(1 - a z^{-1})$ | $\lvert z \rvert > \lvert a \rvert$ |

For a rational function, split into **partial fractions** and read each term off the table. For example

$$H(z) = \frac{1}{(1 - 0.5z^{-1})(1 - 0.25z^{-1})} = \frac{2}{1 - 0.5z^{-1}} - \frac{1}{1 - 0.25z^{-1}}$$

so $h[n] = (2 \cdot 0.5^n - 0.25^n)\, u[n]$ for the causal ROC $\lvert z \rvert > 0.5$. `inverse_z` checks this by running the difference equation on an impulse.

## Worked example

A radio sends one burst: a 10 kHz carrier switched on for $\tau = 1$ ms. What does its spectrum look like?

1. Write it as a product, $x(t) = p(t)\cos(2\pi f_0 t)$, with $p$ a rectangular pulse of width $\tau$ and $f_0 = 10$ kHz.
2. The pulse alone has $P(f) = \tau\,\mathrm{sinc}(f\tau)$: height 0.001 at $f = 0$, first zero at $1/\tau = 1$ kHz.
3. The cosine is two exponentials, so by the frequency-shift property $X(f) = \tfrac12 P(f - f_0) + \tfrac12 P(f + f_0)$.

The result is two copies of the pulse's spectrum, half as high, at $\pm 10$ kHz. Each main lobe reaches from 9 to 11 kHz. A burst ten times shorter would spread ten times wider: **short in time means wide in frequency**.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the transform of $x(t) = e^{-2\lvert t \rvert}$.

<details>
<summary>Solution</summary>

Split the integral at 0 and use the decaying exponential twice:

$$X(f) = \frac{1}{2 - j2\pi f} + \frac{1}{2 + j2\pi f} = \frac{4}{4 + (2\pi f)^2}$$

It is real and even, as $x$ is.

</details>

**2.** Find the transform of $x(t) = 3 + \cos(100\pi t)$.

<details>
<summary>Solution</summary>

The constant gives $3\delta(f)$ and the 50 Hz cosine gives two impulses of weight one half:

$$X(f) = 3\delta(f) + \tfrac12 \delta(f - 50) + \tfrac12 \delta(f + 50)$$

</details>

**3.** A pulse of height 1 and width $\tau$ has transform $\tau\, \mathrm{sinc}(f\tau)$. Find the transform of the same pulse delayed by $\tau/2$, and of the pulse compressed to $x(2t)$.

<details>
<summary>Solution</summary>

The delay only adds phase: $\tau\, \mathrm{sinc}(f\tau)\, e^{-j\pi f \tau}$. Scaling gives $X(f/2)/2 = (\tau/2)\, \mathrm{sinc}(f\tau/2)$: half as long in time, twice as wide in frequency.

</details>

**4.** Find the Laplace transform and region of convergence of $x(t) = e^{-3t}u(t) + e^{2t}u(-t)$. Give the Z-transform of $0.5^n u[n]$ with its region.

<details>
<summary>Solution</summary>

The first term is $1/(s + 3)$ for $\mathrm{Re}\, s > -3$. The second is $-1/(s - 2)$ for $\mathrm{Re}\, s < 2$. So

$$X(s) = \frac{1}{s + 3} - \frac{1}{s - 2}, \quad -3 < \mathrm{Re}\, s < 2$$

For the sequence, $X(z) = 1/(1 - 0.5 z^{-1})$ for $\lvert z \rvert > 0.5$.

</details>

**5.** Find the causal signal whose transform is $X(s) = (s + 3)/((s + 1)(s + 2))$.

<details>
<summary>Solution</summary>

Partial fractions give $X(s) = 2/(s + 1) - 1/(s + 2)$, so from the table $x(t) = (2e^{-t} - e^{-2t})\, u(t)$.

</details>

## Interactive demo

Open the [Stage 3 demo](demos/lab/index.html?path=stage03_fourier_transform/demo.ipynb) to change pulse width, delay and decay rate and watch the spectrum, then move poles and see the impulse response and frequency response.

## Implementation

The functions below are in `implementations/stage03_fourier_transform/signals.py`, and the tests are in `tests/test_stage03_fourier_transform.py`. The fast Fourier transform, which computes samples of a spectrum efficiently [3], is in NumPy as `np.fft`; here the integral is evaluated directly so that the code reads like the definition.

```python
{{#include ../implementations/stage03_fourier_transform/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapters 7, 8 and 11.
2. A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd ed., Prentice Hall, 1997. Chapters 4, 9 and 10.
3. J. W. Cooley and J. W. Tukey, "An algorithm for the machine calculation of complex Fourier series", *Mathematics of Computation*, vol. 19, pp. 297–301, 1965. [doi:10.1090/S0025-5718-1965-0178586-1](https://doi.org/10.1090/S0025-5718-1965-0178586-1)
