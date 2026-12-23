"""From IQ samples to sound and a name."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fm.rds import read_groups, read_name, read_text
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


# ANCHOR: stereo
def decode_audio(baseband, phase, stereo: bool, seconds: float = EMPHASIS):
    """Left and right, with the treble boost undone."""

    def audio(x):
        flat = filtered(x, MPX_RATE, lambda f: 1 / emphasis(f, seconds))
        return lowpass(flat, MPX_RATE, 15_000, 3_000)[::AUDIO_DOWN] / 0.9

    total = audio(baseband)
    if not stereo:
        return total, total
    # Twice the pilot's phase is the suppressed 38 kHz carrier of the difference.
    difference = audio(2 * baseband * np.cos(2 * phase))
    return total + difference, total - difference


# ANCHOR_END: stereo


# ANCHOR: rds
def rds_bits(baseband, phase):
    """The data bits near the third multiple of the pilot.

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
    level = matched[offset::RDS_BIT] > 0
    # Differential coding: a 1 is a change, so the sign of the carrier does not matter.
    return (level[1:] ^ level[:-1]).astype(int)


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


def receive(iq, seconds: float = EMPHASIS):
    """seconds is the treble boost to undo: 50 us in Europe, 75 us in the Americas."""
    baseband = demodulate(iq)
    phase, level = pilot_phase(baseband)
    stereo = level > PILOT_FLOOR
    left, right = decode_audio(baseband, phase, stereo, seconds)
    groups = read_groups(rds_bits(baseband, phase)) if stereo else []
    name, text = read_name(groups), read_text(groups)
    return Reception(left, right, stereo, level, name, len(groups), baseband, text)
