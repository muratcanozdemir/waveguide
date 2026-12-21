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

A **system** maps an input signal to an output signal, y = T{x} [1, 2].

| Property | Test | Fails for |
|---|---|---|
| Linear | T{a·x₁ + b·x₂} = a·T{x₁} + b·T{x₂} | y = x² |
| Time-invariant | a delayed input gives the same output, delayed | y[n] = n·x[n] |
| Causal | y[n] depends only on x[k] with k ≤ n | y[n] = x[n + 1] |
| BIBO stable | every bounded input gives a bounded output | y[n] = Σ x[k] up to n |

To disprove a property, one counterexample is enough. To prove it, the argument must cover all inputs. The functions `is_linear`, `is_time_invariant` and `is_causal` below try random inputs: a `False` is a proof, a `True` is only evidence.

## Convolution in discrete time

Any sequence is a sum of shifted impulses, x[n] = Σ x[k]·δ[n − k]. Let h[n] = T{δ[n]} be the **impulse response**. By time invariance δ[n − k] produces h[n − k], and by linearity the whole input produces [1]

y[n] = Σ x[k]·h[n − k] = (x ∗ h)[n]

So h describes an LTI system completely. To compute it by hand, flip h, shift it to n, multiply by x and add. For finite sequences of lengths L and M the output has length L + M − 1:

{1, 2, 3} ∗ {1, 1} = {1, 3, 5, 3}

Convolution is commutative, associative and distributive. So systems in series have impulse response h₁ ∗ h₂, and systems in parallel h₁ + h₂.

## Convolution in continuous time

The same argument, with the sifting property from Stage 1, gives [2]

y(t) = ∫ x(τ)·h(t − τ) dτ

Example: the RC low-pass has h(t) = (1/τ) e^{−t/τ} u(t). For a unit step input,

y(t) = ∫₀ᵗ (1/τ) e^{−(t−λ)/τ} dλ = 1 − e^{−t/τ}, for t ≥ 0

The code approximates the integral by a sum times the grid step dt.

## Impulse response from an equation

**Difference equation.** Start at rest, put in δ[n] and recurse. For y[n] = 0.8·y[n − 1] + x[n]: h[0] = 1, h[1] = 0.8, h[2] = 0.64, so h[n] = 0.8ⁿu[n].

**Differential equation.** For τ·y′(t) + y(t) = x(t), take the Laplace transform: (τs + 1)·Y(s) = X(s), so H(s) = 1/(τs + 1) = (1/τ)/(s + 1/τ). From the table in Stage 3, h(t) = (1/τ) e^{−t/τ} u(t).

An equation with feedback gives an infinite impulse response (**IIR**). Without feedback it gives a finite one (**FIR**), with h[n] equal to the coefficients b.

## Causality and stability from h

- **Causal** ⇔ h(t) = 0 for all t < 0.
- **Stable** ⇔ Σ |h[n]| < ∞, or ∫ |h(t)| dt < ∞ [2].

The stability condition is sufficient because |y[n]| ≤ max|x| · Σ |h[k]|, and necessary because the input x[n] = sign h[−n] reaches that sum at n = 0. For a causal rational system it is the same as all poles lying inside the unit circle (discrete) or in the left half-plane (continuous). Every FIR system is stable.

In the frequency domain convolution becomes a product, Y = H·X, which is where Stage 5 starts.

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
