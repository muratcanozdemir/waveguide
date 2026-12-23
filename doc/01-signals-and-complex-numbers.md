# Stage 1 — Signals and complex numbers

**Goal:** Represent signals mathematically.

**Topics:** continuous- and discrete-time signals, periodic/aperiodic signals, fundamental period and frequency, unit impulse, unit step, sinusoids, complex numbers and complex exponentials, phasors, signal transformations.

## Checklist

- [ ] Classify a signal as continuous or discrete time
- [ ] Decide whether a signal is periodic, and find its fundamental period and frequency
- [ ] Write a sinusoid as a complex exponential and as a phasor
- [ ] Apply time shifts, scaling and reflection to a signal
- [ ] Express the unit step and unit impulse in terms of each other

## Continuous and discrete time

A **continuous-time** signal $x(t)$ has a value at every real time $t$. A **discrete-time** signal $x[n]$ is defined only for integer $n$: it is a sequence. Sampling gives one from the other, $x[n] = x(nT_s)$, where $T_s$ is the sampling period (Stage 6) [1].

The classification is about the time axis, not the values. A discrete-time signal can still take any real or complex value. A computer only holds samples, so the code below evaluates "continuous" signals on a fine grid.

## Periodic signals

$x(t)$ is **periodic** if $x(t + T) = x(t)$ for all $t$, for some $T > 0$. The smallest such $T$ is the **fundamental period** $T_0$. The **fundamental frequency** is $f_0 = 1/T_0$ in Hz, or $\omega_0 = 2\pi f_0$ in rad/s. A signal with no such $T$ is **aperiodic**. A constant repeats with every $T$, so it has no smallest period.

A sum of periodic signals is periodic when the ratios of their periods are rational. $T_0$ is then the least common multiple of the periods. For $\cos(4\pi t) + \cos(6\pi t)$, the periods are $1/2$ s and $1/3$ s, so $T_0 = 1$ s and $f_0 = 1$ Hz. $\cos(t) + \cos(\pi t)$ is aperiodic.

In discrete time the period $N$ must be an integer. $\cos(2\pi F n)$, with $F$ in cycles per sample, is periodic only if $F$ is rational. If $F = k/N$ in lowest terms, the fundamental period is $N$. So $\cos(2\pi \cdot \tfrac{3}{10} n)$ has period 10, while $\cos(n)$ is aperiodic.

`fundamental_period` in the code below searches a sampled grid. It only finds periods that are a whole number of grid steps and at most half the window, so `None` does not prove that a signal is aperiodic. It also returns `None` for a constant; `is_periodic` returns `True` for one.

## Complex numbers

With $j^2 = -1$, a complex number can be written in two ways:

- rectangular: $z = a + jb$
- polar: $z = r e^{j\theta}$, with $r = \lvert z \rvert = \sqrt{a^2 + b^2}$ and $\theta$ the angle of the point $(a, b)$, `atan2(b, a)`

**Euler's formula** links them [1]: $$e^{j\theta} = \cos\theta + j \sin\theta$$ It follows that $\cos\theta = (e^{j\theta} + e^{-j\theta})/2$ and $\sin\theta = (e^{j\theta} - e^{-j\theta})/(2j)$.

Add in rectangular form. Multiply in polar form: magnitudes multiply and angles add. The conjugate $z^* = a - jb = r e^{-j\theta}$ gives $z z^* = \lvert z \rvert^2$.

## Sinusoids, complex exponentials and phasors

A real sinusoid is $x(t) = A \cos(2\pi f t + \varphi)$, with amplitude $A$, frequency $f$ and phase $\varphi$. By Euler's formula it is the real part of a complex exponential:

$$x(t) = \mathrm{Re}\{A e^{j(2\pi f t + \varphi)}\} = \mathrm{Re}\{X e^{j2\pi f t}\}, \quad \text{where } X = A e^{j\varphi}$$

$X$ is the **phasor**. It keeps amplitude and phase and leaves the frequency implicit. So sinusoids of the **same frequency** add by adding their phasors:

$3\cos(\omega t) + 4\cos(\omega t + \pi/2)$ has $X = 3 + 4j = 5 e^{j0.927}$, so the sum is $5\cos(\omega t + 0.927)$.

A sine is a delayed cosine: $\sin(\omega t) = \cos(\omega t - \pi/2)$, so its phasor is $-j$.

## Signal transformations

| Operation | Formula | Effect |
|---|---|---|
| Shift | $y(t) = x(t - t_0)$ | $t_0 > 0$ delays, $t_0 < 0$ advances |
| Scaling | $y(t) = x(at)$, $a > 0$ | $a > 1$ compresses, $a < 1$ stretches |
| Reflection | $y(t) = x(-t)$ | mirrors about $t = 0$ |

Order matters when they are combined. For $y(t) = x(2t - 4) = x(2(t - 2))$, either shift by 4 and then compress by 2, or compress by 2 and then shift by 2.

## Unit step and unit impulse

The **unit step** $u$ is 1 for time $\ge 0$ and 0 before it.

In discrete time the **unit impulse** $\delta[n]$ is 1 at $n = 0$ and 0 elsewhere. Each gives the other:

- $\delta[n] = u[n] - u[n - 1]$ (first difference)
- $u[n] = \sum_{k \le n} \delta[k]$ (running sum)

In continuous time $\delta(t)$ is zero for $t \ne 0$ and has unit area. It is not an ordinary function, so it is defined by what it does inside an integral:

- $u(t) = \int_{-\infty}^{t} \delta(\tau)\, d\tau$
- $\delta(t) = du(t)/dt$
- $\int x(t)\, \delta(t - t_0)\, dt = x(t_0)$ (sifting property)

The sifting property is the basis of convolution in Stage 4 [2].

## Worked example

Is $x(t) = 3\cos(6\pi t) + 2\sin(8\pi t)$ periodic?

1. Read each frequency: $2\pi f = 6\pi$ gives 3 Hz, and $8\pi$ gives 4 Hz.
2. The periods are $1/3$ s and $1/4$ s. Their ratio, $4/3$, is rational, so the sum is periodic.
3. The first time both repeat together is after 1 s: three turns of one, four of the other. So $T_0 = 1$ s.

Now add two sinusoids of the same frequency, $2\cos\omega t + 2\cos(\omega t + 2\pi/3)$. Trigonometric identities would do it, but phasors are only addition:

1. The phasors are $X_1 = 2$ and $X_2 = 2e^{j2\pi/3} = -1 + j\sqrt{3}$.
2. Their sum is $1 + j\sqrt{3} = 2e^{j\pi/3}$.
3. So the signal is $2\cos(\omega t + \pi/3)$: as large as either part, and halfway between them in phase.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** A thermometer is read once a minute and each reading is stored as a real number. Is the stored signal continuous-time or discrete-time? What about the air temperature itself?

<details>
<summary>Solution</summary>

The stored readings are **discrete-time**: they exist only at integer reading numbers $n$, even though each value is real. The air temperature is **continuous-time**, with a value at every instant.

</details>

**2.** Find the fundamental period and frequency of $x(t) = \cos(10\pi t) + \sin(15\pi t)$. What is the fundamental period of $x[n] = \cos(0.4\pi n)$?

<details>
<summary>Solution</summary>

The two terms have frequencies 5 Hz and 7.5 Hz. The largest frequency that divides both is $f_0 = 2.5$ Hz, so $T_0 = 0.4$ s. For the sequence, $F = 0.4\pi/2\pi = 1/5$ cycles per sample, so $N = 5$.

</details>

**3.** Write $x(t) = -2 \sin(100\pi t)$ as the real part of a complex exponential, and give its phasor.

<details>
<summary>Solution</summary>

Since $-\sin\theta = \cos(\theta + \pi/2)$, $x(t) = 2\cos(100\pi t + \pi/2) = \mathrm{Re}\{2 e^{j(100\pi t + \pi/2)}\}$. The phasor is $X = 2 e^{j\pi/2} = 2j$.

</details>

**4.** Let $x(t)$ be 1 for $0 \le t < 2$ and 0 elsewhere. Where are $x(2t - 4)$ and $x(-t)$ equal to 1?

<details>
<summary>Solution</summary>

$x(2t - 4) = 1$ when $0 \le 2t - 4 < 2$, that is for $2 \le t < 3$: shifted by 4, then compressed by 2. $x(-t) = 1$ when $0 \le -t < 2$, that is for $-2 < t \le 0$.

</details>

**5.** Write the sequence that is 1 for $n = 0, 1, 2, 3$ and 0 elsewhere, once with unit steps and once with unit impulses. What is the derivative of $u(t) - u(t - 2)$?

<details>
<summary>Solution</summary>

With steps it is $u[n] - u[n - 4]$. With impulses it is $\delta[n] + \delta[n - 1] + \delta[n - 2] + \delta[n - 3]$. The derivative is $\delta(t) - \delta(t - 2)$: an impulse up where the pulse rises and one down where it falls.

</details>

## Interactive demo

Open the [Stage 1 demo](demos/lab/index.html?path=stage01_signals/demo.ipynb) to change frequency, amplitude, phase and time shift, and watch the sinusoid and phasor update. A second set of sliders scales and reflects a pulse.

## Implementation

The functions below are in `implementations/stage01_signals/signals.py`, and the tests are in `tests/test_stage01_signals.py`.

```python
{{#include ../implementations/stage01_signals/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapter 2 and Appendix A.
2. A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd ed., Prentice Hall, 1997. Chapter 1.
