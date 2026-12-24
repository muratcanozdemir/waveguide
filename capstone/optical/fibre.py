"""Standard single-mode fibre in spans, with an amplifier after each.

The field has two polarisations, the rows of the array, in units of the square root of a watt.
It obeys the Manakov equation, solved by the split-step Fourier method: dispersion is applied
to the spectrum and the Kerr effect to the samples, in turns, over short steps.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

LIGHT = 299_792_458.0  # m/s
PLANCK = 6.626_070_15e-34  # J s
WAVELENGTH = 1550e-9  # m


@dataclass(frozen=True)
class Fibre:
    """The values of G.652 fibre at 1550 nm."""

    loss_db_per_km: float = 0.2
    dispersion: float = 17.0  # ps/(nm km)
    gamma: float = 1.3  # nonlinear coefficient, 1/(W km)
    span_km: float = 80.0
    noise_figure_db: float = 5.0  # of each amplifier

    @property
    def beta2(self) -> float:
        """Curvature of the phase with frequency, s^2/km."""
        # ps/(nm km) is 1e-6 s/m^2, and there are 1000 m in a km.
        return -self.dispersion * 1e-3 * WAVELENGTH**2 / (2 * np.pi * LIGHT)

    @property
    def alpha(self) -> float:
        """Power lost per km, as a natural logarithm."""
        return self.loss_db_per_km * np.log(10) / 10


def frequencies(n: int, rate: float):
    return np.fft.fftfreq(n, 1 / rate)


def disperse(field, km: float, rate: float, fibre: Fibre = Fibre()):
    """Dispersion alone over km of fibre; a negative length takes it away again."""
    w = 2 * np.pi * frequencies(field.shape[-1], rate)
    return np.fft.ifft(np.fft.fft(field) * np.exp(0.5j * fibre.beta2 * w**2 * km))


# ANCHOR: step
def nonlinear(field, km: float, gamma: float):
    """The Kerr effect: the glass's index, and so the phase, follows the power in both."""
    power = np.sum(np.abs(field) ** 2, axis=0)
    return field * np.exp(1j * (8 / 9) * gamma * power * km)


def span(field, rate: float, fibre: Fibre, steps: int):
    """One span in steps: half the dispersion, the Kerr effect, the other half."""
    h = fibre.span_km / steps
    w = 2 * np.pi * frequencies(field.shape[-1], rate)
    half = np.exp(0.5j * fibre.beta2 * w**2 * h / 2 - fibre.alpha * h / 4)
    # The power falls within a step: use its mean, as seen from the middle.
    effective = np.sinh(fibre.alpha * h / 2) / (fibre.alpha / 2) if fibre.alpha else h
    for _ in range(steps):
        field = np.fft.ifft(np.fft.fft(field) * half)
        field = nonlinear(field, effective, fibre.gamma)
        field = np.fft.ifft(np.fft.fft(field) * half)
    return field


# ANCHOR_END: step


# ANCHOR: amplify
def amplify(field, rate: float, fibre: Fibre, rng):
    """Restore the span's loss, adding the spontaneous emission that no amplifier can avoid."""
    gain = 10 ** (fibre.loss_db_per_km * fibre.span_km / 10)
    # Noise density in each polarisation: n_sp h f (G - 1), with n_sp half the noise figure.
    density = 10 ** (fibre.noise_figure_db / 10) / 2 * PLANCK * LIGHT / WAVELENGTH * (gain - 1)
    sigma = np.sqrt(density * rate / 2)
    noise = sigma * (rng.standard_normal(field.shape) + 1j * rng.standard_normal(field.shape))
    return field * np.sqrt(gain) + noise


# ANCHOR_END: amplify


def propagate(field, rate: float, spans: int, rng, fibre: Fibre = Fibre(), steps: int = 10):
    for _ in range(spans):
        field = amplify(span(field, rate, fibre, steps), rate, fibre, rng)
    return field


# ANCHOR: backwards
def backpropagate(field, rate: float, spans: int, fibre: Fibre = Fibre(), steps: int = 4):
    """Run the link backwards in the receiver: every sign turned round, the noise unknown."""
    h = fibre.span_km / steps
    w = 2 * np.pi * frequencies(field.shape[-1], rate)
    half = np.exp(-0.5j * fibre.beta2 * w**2 * h / 2)
    # field arrives scaled to the launch power; inside a span it was weaker towards the end.
    for _ in range(spans):
        for step in reversed(range(steps)):
            z = step * h
            effective = np.exp(-fibre.alpha * z) * (1 - np.exp(-fibre.alpha * h)) / fibre.alpha
            field = np.fft.ifft(np.fft.fft(field) * half)
            field = nonlinear(field, -effective, fibre.gamma)
            field = np.fft.ifft(np.fft.fft(field) * half)
    return field


# ANCHOR_END: backwards
