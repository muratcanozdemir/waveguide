"""A simulated room, loudspeaker and microphone, to test the modem without any of them."""

from __future__ import annotations

import numpy as np

from acoustic.passband import FS


# ANCHOR: room
def room(
    audio,
    rng,
    snr_db: float = 25.0,
    reverb_s: float = 0.004,
    echoes: int = 20,
    clock_ppm: float = 0.0,
    gain: float = 0.3,
    silence_s: float = 0.2,
):
    """What a microphone might record.

    The direct sound, then echoes that die away with time constant reverb_s; noise; an unknown
    quiet stretch at each end; and a recorder whose clock is fast or slow by clock_ppm.
    """
    response = np.zeros(int(5 * reverb_s * FS) + 1)
    response[0] = 1.0
    delays = rng.integers(1, len(response), echoes)
    np.add.at(response, delays, 0.5 * rng.standard_normal(echoes) * np.exp(-delays / (reverb_s * FS)))
    # Convolved through the FFT: a long echo makes the direct sum very slow.
    length = len(audio) + len(response) - 1
    size = 1 << length.bit_length()
    heard = gain * np.fft.irfft(np.fft.rfft(audio, size) * np.fft.rfft(response, size), size)[:length]

    lead, tail = (rng.uniform(0.5, 1.0, 2) * silence_s * FS).astype(int)
    heard = np.concatenate([np.zeros(lead), heard, np.zeros(tail)])
    if clock_ppm:
        at = np.arange(int(len(heard) / (1 + clock_ppm * 1e-6))) * (1 + clock_ppm * 1e-6)
        heard = np.interp(at, np.arange(len(heard)), heard)

    loud = heard[np.abs(heard) > 0.01 * np.abs(heard).max()]
    noise = np.sqrt(np.mean(loud**2) * 10 ** (-snr_db / 10))
    return heard + noise * rng.standard_normal(len(heard))


# ANCHOR_END: room
