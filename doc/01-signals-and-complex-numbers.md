# Stage 1 — Signals and complex numbers

**Goal:** Represent signals mathematically.

**Source topics (ENS 211):** continuous- and discrete-time signals, periodic/aperiodic signals, fundamental period and frequency, unit impulse, unit step, sinusoids, complex numbers and complex exponentials, phasors, signal transformations.

## Checklist

- [ ] Classify a signal as continuous or discrete time
- [ ] Decide whether a signal is periodic, and find its fundamental period and frequency
- [ ] Write a sinusoid as a complex exponential and as a phasor
- [ ] Apply time shifts, scaling and reflection to a signal
- [ ] Express the unit step and unit impulse in terms of each other

## Continuous and discrete time

A **continuous-time** signal x(t) has a value at every real time t. A **discrete-time** signal x[n] is defined only for integer n: it is a sequence. Sampling gives one from the other, x[n] = x(n·Ts), where Ts is the sampling period (Stage 6) [1].

The classification is about the time axis, not the values. A discrete-time signal can still take any real or complex value. A computer only holds samples, so the code below evaluates "continuous" signals on a fine grid.

## Periodic signals

x(t) is **periodic** if x(t + T) = x(t) for all t, for some T > 0. The smallest such T is the **fundamental period** T₀. The **fundamental frequency** is f₀ = 1/T₀ in Hz, or ω₀ = 2πf₀ in rad/s. A signal with no such T is **aperiodic**. A constant repeats with every T, so it has no smallest period.

A sum of periodic signals is periodic when the ratios of their periods are rational. T₀ is then the least common multiple of the periods. For cos(4πt) + cos(6πt), the periods are 1/2 s and 1/3 s, so T₀ = 1 s and f₀ = 1 Hz. cos(t) + cos(πt) is aperiodic.

In discrete time the period N must be an integer. cos(2πF·n), with F in cycles per sample, is periodic only if F is rational. If F = k/N in lowest terms, the fundamental period is N. So cos(2π·(3/10)·n) has period 10, while cos(n) is aperiodic.

`fundamental_period` in the code below searches a sampled grid. It only finds periods that are a whole number of grid steps and at most half the window, so `None` does not prove that a signal is aperiodic.

## Complex numbers

With j² = −1, a complex number can be written in two ways:

- rectangular: z = a + jb
- polar: z = r·e^{jθ}, with r = |z| = √(a² + b²) and θ the angle of the point (a, b), `atan2(b, a)`

**Euler's formula** links them: e^{jθ} = cos θ + j sin θ [1]. It follows that cos θ = (e^{jθ} + e^{−jθ})/2 and sin θ = (e^{jθ} − e^{−jθ})/(2j).

Add in rectangular form. Multiply in polar form: magnitudes multiply and angles add. The conjugate z* = a − jb = r·e^{−jθ} gives z·z* = |z|².

## Sinusoids, complex exponentials and phasors

A real sinusoid is x(t) = A cos(2πf t + φ), with amplitude A, frequency f and phase φ. By Euler's formula it is the real part of a complex exponential:

x(t) = Re{A·e^{j(2πf t + φ)}} = Re{X·e^{j2πf t}}, where X = A·e^{jφ}

X is the **phasor**. It keeps amplitude and phase and leaves the frequency implicit. So sinusoids of the **same frequency** add by adding their phasors:

3 cos(ωt) + 4 cos(ωt + π/2) has X = 3 + 4j = 5·e^{j0.927}, so the sum is 5 cos(ωt + 0.927).

A sine is a delayed cosine: sin(ωt) = cos(ωt − π/2), so its phasor is −j.

## Signal transformations

| Operation | Formula | Effect |
|---|---|---|
| Shift | y(t) = x(t − t₀) | t₀ > 0 delays, t₀ < 0 advances |
| Scaling | y(t) = x(a·t), a > 0 | a > 1 compresses, a < 1 stretches |
| Reflection | y(t) = x(−t) | mirrors about t = 0 |

Order matters when they are combined. For y(t) = x(2t − 4) = x(2(t − 2)), either shift by 4 and then compress by 2, or compress by 2 and then shift by 2.

## Unit step and unit impulse

The **unit step** u is 1 for time ≥ 0 and 0 before it.

In discrete time the **unit impulse** δ[n] is 1 at n = 0 and 0 elsewhere. Each gives the other:

- δ[n] = u[n] − u[n − 1] (first difference)
- u[n] = Σ δ[k], summed over all k ≤ n (running sum)

In continuous time δ(t) is zero for t ≠ 0 and has unit area. It is not an ordinary function, so it is defined by what it does inside an integral:

- u(t) = ∫ δ(τ) dτ, from −∞ to t
- δ(t) = du(t)/dt
- ∫ x(t)·δ(t − t₀) dt = x(t₀) (sifting property)

The sifting property is the basis of convolution in Stage 4 [2].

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
