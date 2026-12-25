"""From IQ samples to sound and a name."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fm.rds import differences, mend_groups, read_groups, read_name, read_text
from fm.station import (
    AUDIO_DOWN,
    DEVIATION,
    EMPHASIS,
    IQ_RATE,
    MPX_RATE,
    PILOT,
    RDS_BIT,
    UP,
    emphasis,
    filtered,
    lowpass,
)

PILOT_FLOOR = 0.03  # a pilot weaker than this is no pilot
QUIET = (16_000, 18_000)  # Hz: a station sends nothing here, so what is heard is noise
BLEND = (20, 30)  # dB: mono below the first, full stereo above the second


# ANCHOR: demodulate
def demodulate(iq):
    """Select the channel, and read the baseband from how fast the phase turns."""
    channel = lowpass(np.asarray(iq, dtype=complex), IQ_RATE, 90_000, 20_000)[::UP]
    step = np.angle(channel[1:] * np.conj(channel[:-1]))
    baseband = np.append(step, step[-1]) * MPX_RATE / (2 * np.pi * DEVIATION)
    # A tuning error only adds a constant.
    return baseband - np.mean(baseband)


# ANCHOR_END: demodulate


# ANCHOR: pilot
def pilot_phase(baseband):
    """The phase of the 19 kHz pilot at every sample, and its amplitude.

    Mixed down to zero, only what lies within 100 Hz of the pilot is kept. What is left is
    the pilot's amplitude and how its phase differs from the receiver's own 19 kHz.
    """
    own = 2 * np.pi * PILOT / MPX_RATE * np.arange(len(baseband))
    kept = lowpass(baseband * np.exp(-1j * own), MPX_RATE, 50, 100)
    return own + np.angle(kept), float(2 * np.median(np.abs(kept)))


# ANCHOR_END: pilot


def audio_response(f, seconds: float = EMPHASIS):
    """The de-emphasis and the 15 kHz low-pass that every channel of sound goes through."""
    over = np.clip((np.abs(f) - 15_000) / 3_000, 0, 1)
    return (0.5 + 0.5 * np.cos(np.pi * over)) / emphasis(f, seconds) / 0.9


# ANCHOR: blend
def difference_noise(baseband, seconds: float = EMPHASIS) -> float:
    """The noise power to expect in the difference channel, from a quiet part of the band.

    After FM demodulation the noise's power grows as the square of the frequency. How high
    that square law lies is read where the station sends nothing, and the law then says how
    much there is around 38 kHz.
    """
    n = len(baseband)
    f = np.fft.fftfreq(n, 1 / MPX_RATE)
    quiet = (np.abs(f) >= QUIET[0]) & (np.abs(f) <= QUIET[1])
    level = np.mean(np.abs(np.fft.fft(baseband)[quiet]) ** 2 / f[quiet] ** 2)
    carried = (f - 2 * PILOT) ** 2 + (f + 2 * PILOT) ** 2  # mixed down from both sides of 38 kHz
    return float(level * np.sum(carried * np.abs(audio_response(f, seconds)) ** 2) / n**2)


def blend_weight(noise: float) -> float:
    """How much of the difference channel to use, 0 (mono) to 1 (stereo).

    All of it while a full-scale tone would stand BLEND[1] dB over the noise in the
    difference, none below BLEND[0] dB, and a share between. Turning towards mono brings
    the two ears together, and takes most of the hiss with it.
    """
    low, high = BLEND
    quality = 10 * np.log10(0.5 / max(noise, 1e-12))
    return float(np.clip((quality - low) / (high - low), 0, 1))


# ANCHOR_END: blend


# ANCHOR: stereo
def decode_audio(baseband, phase, stereo: bool, seconds: float = EMPHASIS, blend: bool = True):
    """Left, right and how much stereo was used, with the treble boost undone."""

    def audio(x):
        return filtered(x, MPX_RATE, lambda f: audio_response(f, seconds))[::AUDIO_DOWN]

    total = audio(baseband)
    if not stereo:
        return total, total, 0.0
    # Twice the pilot's phase is the suppressed 38 kHz carrier of the difference.
    difference = audio(2 * baseband * np.cos(2 * phase))
    weight = blend_weight(difference_noise(baseband, seconds)) if blend else 1.0
    difference = weight * difference
    return total + difference, total - difference, weight


# ANCHOR_END: stereo


# ANCHOR: rds
def rds_levels(baseband, phase):
    """How high or low each half-and-half symbol of the data was heard, near the third multiple of the pilot.

    A real station need not hold its data carrier to three times the pilot's phase: it may be
    a quarter turn off, or drift by a few hertz. The square of the signal has lost the data's
    sign and turns at twice the carrier's remaining phase, which it gives away.
    """
    mixed = lowpass(2 * baseband * np.exp(-3j * phase), MPX_RATE, 2000, 800)
    turn = np.unwrap(np.angle(lowpass(mixed**2, MPX_RATE, 12, 12))) / 2
    wave = (mixed * np.exp(-1j * turn)).real
    shape = np.repeat([1.0, -1.0], RDS_BIT // 2)
    matched = np.correlate(wave, shape, "valid")
    # Bits start where sampling every RDS_BIT gives the largest values.
    offset = max(range(RDS_BIT), key=lambda k: np.abs(matched[k::RDS_BIT]).sum())
    # The sign is the level sent and the size is how firmly it was heard. Differential coding
    # puts the data in the changes, so the sign of the carrier does not matter.
    return matched[offset::RDS_BIT]


# ANCHOR_END: rds


@dataclass
class Reception:
    left: np.ndarray
    right: np.ndarray
    stereo: bool  # a pilot was heard
    pilot: float  # its amplitude, where full modulation is 1
    name: str
    groups: int  # RDS groups that checked
    baseband: np.ndarray
    text: str = ""  # RadioText, as far as it was heard
    blend: float = 0.0  # how much of the difference channel was used


def receive(iq, seconds: float = EMPHASIS, blend: bool = True, repair: bool = True):
    """seconds is the treble boost to undo: 50 us in Europe, 75 us in the Americas.

    blend turns towards mono as noise grows in the difference channel; repair puts right the
    RDS bits that were faintly heard.
    """
    baseband = demodulate(iq)
    phase, level = pilot_phase(baseband)
    stereo = level > PILOT_FLOOR
    left, right, weight = decode_audio(baseband, phase, stereo, seconds, blend)
    groups = []
    if stereo:
        levels = rds_levels(baseband, phase)
        groups = mend_groups(levels) if repair else read_groups(differences(levels))
    name, text = read_name(groups), read_text(groups)
    return Reception(left, right, stereo, level, name, len(groups), baseband, text, weight)
