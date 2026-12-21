# Stage 1 demo: sinusoids, complex exponentials and phasors.
# Run with:  uv run marimo edit implementations/stage01_signals/demo.py

import marimo

__generated_with = "0.9.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import sys
    from pathlib import Path

    import marimo as mo
    import numpy as np
    import matplotlib.pyplot as plt

    # Run from the repo root so this resolves; pytest uses pyproject's pythonpath instead.
    sys.path.insert(0, str(Path.cwd() / "implementations"))
    from stage01_signals.signals import complex_exponential, phasor, sinusoid, time_shift
    return complex_exponential, mo, np, phasor, plt, sinusoid, time_shift


@app.cell
def _(mo):
    freq = mo.ui.slider(0.5, 5.0, value=1.0, step=0.1, label="frequency f (Hz)")
    amp = mo.ui.slider(0.1, 3.0, value=1.0, step=0.1, label="amplitude A")
    phase = mo.ui.slider(-3.14, 3.14, value=0.0, step=0.05, label="phase φ (rad)")
    shift = mo.ui.slider(-1.0, 1.0, value=0.0, step=0.05, label="time shift t0 (s)")
    mo.vstack([freq, amp, phase, shift])
    return amp, freq, phase, shift


@app.cell
def _(amp, complex_exponential, freq, mo, np, phase, phasor, plt, shift, sinusoid, time_shift):
    t = np.linspace(-1, 2, 2000)
    x = sinusoid(t, freq.value, phase.value, amp.value)
    y = time_shift(lambda s: sinusoid(s, freq.value, phase.value, amp.value), t, shift.value)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5))
    ax1.plot(t, x, label="x(t)")
    ax1.plot(t, y, "--", label="x(t - t0)")
    ax1.set_xlabel("t (s)")
    ax1.set_title("Real sinusoid and its shift")
    ax1.legend()
    ax1.grid(alpha=0.3)

    z = complex_exponential(t, freq.value, phase.value, amp.value)
    X = phasor(freq.value, phase.value, amp.value)
    ax2.plot(z.real, z.imag, alpha=0.5, label="x(t) trajectory")
    ax2.annotate("", xy=(X.real, X.imag), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=2))
    ax2.set_aspect("equal")
    ax2.set_xlim(-3.2, 3.2)
    ax2.set_ylim(-3.2, 3.2)
    ax2.set_title("Phasor X = A e^{jφ}")
    ax2.grid(alpha=0.3)

    mo.vstack([
        mo.as_html(fig),
        mo.md(f"Period T = 1/f = **{1 / freq.value:.3f} s**, |X| = **{abs(X):.2f}**, ∠X = **{np.degrees(np.angle(X)):.1f}°**"),
    ])
    return


@app.cell
def _(mo):
    mo.md(
        "## Code\n\n"
        "The implementation lives in `implementations/stage01_signals/signals.py`:\n\n"
        "- `complex_exponential(t, f, φ, A)` returns `A·exp(j(2πft + φ))`\n"
        "- `sinusoid` is its real part\n"
        "- `phasor(f, φ, A)` returns `A·exp(jφ)`\n"
        "- `time_shift(x, t, t0)` returns `x(t - t0)`\n"
    )
    return


if __name__ == "__main__":
    app.run()
