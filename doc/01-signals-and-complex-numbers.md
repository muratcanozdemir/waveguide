# Stage 1 — Signals and complex numbers

**Goal:** Represent signals mathematically.

**Source topics (ENS 211 §A):** continuous- and discrete-time signals, periodic/aperiodic signals, fundamental period and frequency, unit impulse, unit step, sinusoids, complex numbers and complex exponentials, phasors, signal transformations.

## Checklist

- [ ] Classify a signal as continuous or discrete time
- [ ] Decide whether a signal is periodic, and find its fundamental period and frequency
- [ ] Write a sinusoid as a complex exponential and as a phasor
- [ ] Apply time shifts, scaling and reflection to a signal
- [ ] Express the unit step and unit impulse in terms of each other

## Interactive demo

Open the [Stage 1 demo](demos/lab/index.html?path=stage01_signals/demo.ipynb) to change frequency, amplitude, phase and time shift, and watch the sinusoid and phasor update.

## Implementation

The functions below are in `implementations/stage01_signals/signals.py`, and the tests are in `tests/test_stage01_signals.py`.

```python
{{#include ../implementations/stage01_signals/signals.py}}
```
