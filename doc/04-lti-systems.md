# Stage 4 — LTI systems

**Goal:** Understand impulse responses and convolution.

**Source topics (ENS 211):** system representation and properties, linearity, time invariance, causality, stability, impulse response, convolution (continuous and discrete), input-output relationships.

**Depends on:** Stages 1–3.

## Checklist

- [ ] Test a system for linearity, time invariance, causality and stability
- [ ] Compute the output of a discrete-time LTI system by convolution
- [ ] Compute the output of a continuous-time LTI system by convolution
- [ ] Derive the impulse response from a difference or differential equation
- [ ] Relate the impulse response to causality and stability

## Systems and their properties

A **system** maps an input signal to an output signal, $y = T\{x\}$ [1, 2].

| Property | Test | Fails for |
|---|---|---|
| Linear | $T\{a x_1 + b x_2\} = a T\{x_1\} + b T\{x_2\}$ | $y = x^2$ |
| Time-invariant | a delayed input gives the same output, delayed | $y[n] = n x[n]$ |
| Causal | $y[n]$ depends only on $x[k]$ with $k \le n$ | $y[n] = x[n + 1]$ |
| BIBO stable | every bounded input gives a bounded output | $y[n] = \sum_{k \le n} x[k]$ |

To disprove a property, one counterexample is enough. To prove it, the argument must cover all inputs. The functions `is_linear`, `is_time_invariant` and `is_causal` below try random inputs: a `False` is a proof, a `True` is only evidence.

## Convolution in discrete time

Any sequence is a sum of shifted impulses, $x[n] = \sum_k x[k]\, \delta[n - k]$. Let $h[n] = T\{\delta[n]\}$ be the **impulse response**. By time invariance $\delta[n - k]$ produces $h[n - k]$, and by linearity the whole input produces [1]

$$y[n] = \sum_k x[k]\, h[n - k] = (x * h)[n]$$

So $h$ describes an LTI system completely. To compute it by hand, flip $h$, shift it to $n$, multiply by $x$ and add. For finite sequences of lengths $L$ and $M$ the output has length $L + M - 1$:

$$\{1, 2, 3\} * \{1, 1\} = \{1, 3, 5, 3\}$$

Convolution is commutative, associative and distributive. So systems in series have impulse response $h_1 * h_2$, and systems in parallel $h_1 + h_2$.

## Convolution in continuous time

The same argument, with the sifting property from Stage 1, gives [2]

$$y(t) = \int x(\tau)\, h(t - \tau)\, d\tau$$

Example: the RC low-pass has $h(t) = (1/\tau)\, e^{-t/\tau} u(t)$. For a unit step input,

$$y(t) = \int_0^t \frac{1}{\tau} e^{-(t - \lambda)/\tau}\, d\lambda = 1 - e^{-t/\tau}, \quad t \ge 0$$

The code approximates the integral by a sum times the grid step $dt$.

## Impulse response from an equation

**Difference equation.** Start at rest, put in $\delta[n]$ and recurse. For $y[n] = 0.8\, y[n - 1] + x[n]$: $h[0] = 1$, $h[1] = 0.8$, $h[2] = 0.64$, so $h[n] = 0.8^n u[n]$.

**Differential equation.** For $\tau y'(t) + y(t) = x(t)$, take the Laplace transform: $(\tau s + 1)\, Y(s) = X(s)$, so $H(s) = 1/(\tau s + 1) = (1/\tau)/(s + 1/\tau)$. From the table in Stage 3, $h(t) = (1/\tau)\, e^{-t/\tau} u(t)$.

An equation with feedback gives an infinite impulse response (**IIR**). Without feedback it gives a finite one (**FIR**), with $h[n]$ equal to the coefficients $b$.

## Causality and stability from h

- **Causal** $\iff h(t) = 0$ for all $t < 0$.
- **Stable** $\iff \sum \lvert h[n] \rvert < \infty$, or $\int \lvert h(t) \rvert\, dt < \infty$ [2].

The stability condition is sufficient because $\lvert y[n] \rvert \le \max \lvert x \rvert \cdot \sum \lvert h[k] \rvert$, and necessary because the input $x[n] = \mathrm{sign}\, h[-n]$ reaches that sum at $n = 0$. For a causal rational system it is the same as all poles lying inside the unit circle (discrete) or in the left half-plane (continuous). Every FIR system is stable.

In the frequency domain convolution becomes a product, $Y = HX$, which is where Stage 5 starts.

## Interactive demo

Open the [Stage 4 demo](demos/lab/index.html?path=stage04_lti_systems/demo.ipynb) to step through a convolution and to see how the feedback coefficient sets stability.

## Implementation

The functions below are in `implementations/stage04_lti_systems/signals.py`, and the tests are in `tests/test_stage04_lti_systems.py`.

```python
{{#include ../implementations/stage04_lti_systems/signals.py}}
```

## References

1. J. H. McClellan, R. W. Schafer and M. A. Yoder, *Signal Processing First*, Pearson Prentice Hall, 2003. Chapters 5 and 9.
2. A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd ed., Prentice Hall, 1997. Chapters 1 and 2.
