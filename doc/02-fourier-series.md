# Stage 2 — Fourier series

**Goal:** Decompose periodic signals.

**Topics:** frequency and angular frequency, amplitude and phase spectra, complex exponential representation, Fourier series, analysis and synthesis, harmonics, spectra of periodic signals.

**Depends on:** Stage 1.

> **Here for the sound?** Adding sines by hand is how a
> [drawbar organ](https://muratcanozdemir.github.io/signalforge/05-drawbar-organ.html) makes its tones.
> Signalforge builds one. To stay with telecommunications, read on.

## Checklist

- [ ] Compute Fourier series coefficients of a periodic signal
- [ ] Reconstruct a signal from its coefficients (synthesis)
- [ ] Plot amplitude and phase spectra, and identify the harmonics
- [ ] Explain how the fundamental period sets the harmonic spacing

## The idea

A periodic signal with period $T_0$ can be written as a sum of complex exponentials whose frequencies are whole multiples of $f_0 = 1/T_0$ [1, 2]:

**Synthesis**, over all integers $k$:

$$x(t) = \sum_{k=-\infty}^{\infty} a_k\, e^{j2\pi k f_0 t}$$

**Analysis**, over any one period:

$$a_k = \frac{1}{T_0} \int_{T_0} x(t)\, e^{-j2\pi k f_0 t}\, dt$$

The analysis formula works because the exponentials are **orthogonal** over a period: the average of $e^{j2\pi k f_0 t} \cdot e^{-j2\pi m f_0 t}$ is 1 when $k = m$ and 0 otherwise. Multiplying $x(t)$ by $e^{-j2\pi m f_0 t}$ and averaging therefore removes every term but the $m$-th.

The series converges to $x(t)$ wherever $x$ is continuous and well behaved (the Dirichlet conditions), and to the midpoint of a jump where it is not [2].

## Coefficients of a square wave

Take the square wave that is +1 on the first half of each period and −1 on the second.

- $a_0$ is the average value, here 0.
- For $k \neq 0$, the two half-period integrals give $a_k = \dfrac{1 - (-1)^k}{j\pi k}$.

So $a_k = 2/(j\pi k)$ for odd $k$ and 0 for even $k$. Pairing $k$ with $-k$ gives a real series:

$$x(t) = \frac{4}{\pi} \left[ \sin \omega_0 t + \frac{\sin 3\omega_0 t}{3} + \frac{\sin 5\omega_0 t}{5} + \dots \right], \quad \omega_0 = 2\pi f_0$$

Useful symmetries for a real signal:

- $a_{-k} = a_k^{\ast}$, so the amplitude spectrum is even and the phase spectrum is odd.
- $x$ even ($x(-t) = x(t)$) gives real $a_k$. $x$ odd gives imaginary $a_k$.
- Half-wave symmetry, $x(t + T_0/2) = -x(t)$, removes all even harmonics.

## Synthesis and the Gibbs phenomenon

A computer keeps finitely many terms, $\lvert k \rvert \le K$. For a smooth signal the error falls quickly as $K$ grows. At a jump, the partial sum overshoots by about 9 % of the jump height. Adding terms makes the ripple narrower but not lower [3]. The overshoot is called the **Gibbs phenomenon**.

How fast $\lvert a_k \rvert$ decays tells you how smooth the signal is: $1/k$ for a signal with jumps (square wave), $1/k^2$ for a continuous signal with corners (triangle wave).

## Amplitude and phase spectra

Plot $\lvert a_k \rvert$ and $\arg a_k$ against frequency $kf_0$ to get a **line spectrum**. Each line is a **harmonic**: $k = \pm 1$ is the fundamental, $k = \pm 2$ the second harmonic, and so on. $k = 0$ is the DC term, the average value. A real cosine $A \cos(2\pi f_0 t + \varphi)$ has two lines, at $\pm f_0$, each of height $A/2$ and with phases $\pm\varphi$.

**Parseval's theorem** says the average power can be computed in either domain [2]:

$$\frac{1}{T_0} \int_{T_0} \lvert x(t) \rvert^2\, dt = \sum_{k=-\infty}^{\infty} \lvert a_k \rvert^2$$

For the square wave the power is 1, and the two fundamental lines alone carry $8/\pi^2 \approx 81\,\%$ of it.

## Period and harmonic spacing

Lines sit at $kf_0 = k/T_0$, so their spacing is $1/T_0$. A longer period packs the lines closer together. For a pulse train with fixed pulse width $\tau$, the coefficients are

$$a_k = \frac{\tau}{T_0}\, \mathrm{sinc}\left(\frac{k\tau}{T_0}\right), \quad \mathrm{sinc}(u) = \frac{\sin \pi u}{\pi u}$$

As $T_0$ grows, the lines crowd together under a fixed sinc-shaped envelope whose first zero is at $1/\tau$. In the limit $T_0 \to \infty$ the signal is a single pulse and the line spectrum becomes a continuous one: the Fourier transform of Stage 3.

## Worked example

Watch the square wave being built at $t = T_0/4$, the middle of its positive half, where the true value is 1. There $\sin\omega_0 t = 1$, $\sin 3\omega_0 t = -1$ and $\sin 5\omega_0 t = 1$:

| Terms kept | Sum | Value |
|---|---|---|
| 1 | $4/\pi$ | 1.273 |
| up to the 3rd harmonic | $\frac{4}{\pi}(1 - \frac13)$ | 0.849 |
| up to the 5th harmonic | $\frac{4}{\pi}(1 - \frac13 + \frac15)$ | 1.103 |

The sum swings about 1 and closes in. Parseval measures how much is still missing: the power in these three harmonics is $\frac{8}{\pi^2}(1 + \frac19 + \frac1{25}) \approx 0.933$ of a total of 1.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the Fourier series coefficients of $x(t) = 1 + 2\cos(2\pi f_0 t) + \sin(4\pi f_0 t)$ without integrating.

<details>
<summary>Solution</summary>

Expand with Euler's formula and read off the factor of each exponential: $a_0 = 1$, $a_1 = a_{-1} = 1$, $a_2 = 1/(2j) = -j/2$ and $a_{-2} = j/2$. All others are 0.

</details>

**2.** A real signal has $a_0 = 2$, $a_1 = e^{j\pi/3}$, $a_{-1} = e^{-j\pi/3}$ and no other nonzero coefficients. Synthesise it.

<details>
<summary>Solution</summary>

$x(t) = 2 + e^{j(2\pi f_0 t + \pi/3)} + e^{-j(2\pi f_0 t + \pi/3)} = 2 + 2\cos(2\pi f_0 t + \pi/3)$.

</details>

**3.** A pulse train of height 1 is on for a quarter of each period. Give the amplitudes of harmonics 0 to 4. Which harmonics are missing?

<details>
<summary>Solution</summary>

$a_k = 0.25\, \mathrm{sinc}(k/4)$, so the amplitudes are 0.25, 0.225, 0.159, 0.075 and 0. Every fourth harmonic ($k = \pm 4, \pm 8, \dots$) is missing, because the sinc is zero there.

</details>

**4.** A pulse train has 0.5 ms pulses every 2 ms. What are the line spacing and the first zero of the envelope? What changes if the period doubles?

<details>
<summary>Solution</summary>

The spacing is $1/T_0 = 500$ Hz and the first zero is at $1/\tau = 2$ kHz. With a 4 ms period the lines are 250 Hz apart. The zero stays at 2 kHz, because it depends only on the pulse width.

</details>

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
