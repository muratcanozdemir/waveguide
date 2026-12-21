# Stage 3 — Fourier transform

**Goal:** Move between time and frequency domains.

**Source topics (ENS 211):** CTFT, forward and inverse transforms, transforms of periodic and aperiodic signals, Laplace transform, Z-transform. The Laplace and Z-transforms appear in the archived 2021 syllabus.

**Depends on:** Stage 2.

## Checklist

- [ ] Compute the CTFT of a basic aperiodic signal and its inverse
- [ ] Find the transform of a periodic signal (impulse train, sinusoid)
- [ ] Apply the main transform properties (linearity, shift, scaling, convolution)
- [ ] State the Laplace and Z-transform definitions and their regions of convergence
- [ ] Use a transform table to invert a simple transform

## The continuous-time Fourier transform

Letting the period of a Fourier series grow without bound turns the line spectrum into a continuous one [1, 2]:

**Forward:** X(f) = ∫ x(t) e^{−j2πft} dt

**Inverse:** x(t) = ∫ X(f) e^{j2πft} df

Both integrals run over all of ℝ. Books often use ω = 2πf, which puts a factor 1/2π on the inverse. This book uses f in Hz.

Two transforms worth computing by hand:

- **Rectangular pulse** of width τ: X(f) = ∫ e^{−j2πft} dt over |t| < τ/2 = τ·sinc(fτ), with sinc(u) = sin(πu)/(πu). A narrow pulse has a wide spectrum.
- **Decaying exponential** e^{−at}u(t), a > 0: X(f) = ∫₀^∞ e^{−(a+j2πf)t} dt = 1/(a + j2πf).

## Periodic signals

A periodic signal has infinite energy, so its transform uses delta functions:

| x(t) | X(f) |
|---|---|
| 1 | δ(f) |
| e^{j2πf₀t} | δ(f − f₀) |
| cos 2πf₀t | ½[δ(f − f₀) + δ(f + f₀)] |
| Σ aₖ e^{j2πkt/T₀} | Σ aₖ δ(f − k/T₀) |
| Σ δ(t − nT) (impulse train) | (1/T) Σ δ(f − k/T) |

An impulse train in time is an impulse train in frequency. This is the fact behind the sampling theorem in Stage 6.

## Properties

| Property | Time | Frequency |
|---|---|---|
| Linearity | a·x(t) + b·y(t) | a·X(f) + b·Y(f) |
| Time shift | x(t − t₀) | X(f) e^{−j2πft₀} |
| Frequency shift | x(t) e^{j2πf₀t} | X(f − f₀) |
| Scaling | x(at) | X(f/a)/\|a\| |
| Convolution | x(t) ∗ h(t) | X(f)·H(f) |
| Multiplication | x(t)·y(t) | X(f) ∗ Y(f) |

A delay changes only the phase. **Parseval:** ∫ |x(t)|² dt = ∫ |X(f)|² df.

## Laplace transform

The (bilateral) Laplace transform replaces j2πf by a complex variable s = σ + jω:

X(s) = ∫ x(t) e^{−st} dt

It converges for s in a vertical strip or half-plane, the **region of convergence** (ROC). The formula alone does not fix the signal: both e^{−at}u(t) and −e^{−at}u(−t) give 1/(s + a), the first for Re s > −a and the second for Re s < −a [2].

If the ROC contains the imaginary axis, X(f) is X(s) at s = j2πf. For a causal system with rational H(s), the ROC is to the right of the rightmost pole, so the system is stable exactly when every pole has Re p < 0.

## Z-transform

The discrete-time counterpart is [1, 2]:

X(z) = Σ x[n] z^{−n}

The ROC is an annulus. For example aⁿu[n] gives 1/(1 − a z^{−1}) with |z| > |a|. The frequency response is X(z) on the unit circle, z = e^{j2πF}. A causal rational H(z) is stable exactly when every pole satisfies |p| < 1.

## Inverting with a table

| x | X | ROC |
|---|---|---|
| δ(t) | 1 | all s |
| u(t) | 1/s | Re s > 0 |
| e^{−at}u(t) | 1/(s + a) | Re s > −a |
| t·e^{−at}u(t) | 1/(s + a)² | Re s > −a |
| δ[n] | 1 | all z |
| u[n] | 1/(1 − z^{−1}) | \|z\| > 1 |
| aⁿu[n] | 1/(1 − a z^{−1}) | \|z\| > \|a\| |

For a rational function, split into **partial fractions** and read each term off the table. For example

H(z) = 1/((1 − 0.5z^{−1})(1 − 0.25z^{−1})) = 2/(1 − 0.5z^{−1}) − 1/(1 − 0.25z^{−1})

so h[n] = (2·0.5ⁿ − 0.25ⁿ) u[n] for the causal ROC |z| > 0.5. `inverse_z` checks this by running the difference equation on an impulse.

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
