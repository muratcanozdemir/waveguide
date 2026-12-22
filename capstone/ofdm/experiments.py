"""Bit error rates of the modem, measured over the channels it is built for."""

from __future__ import annotations

import numpy as np
from channel import awgn, carrier_offset, exponential_profile, fading_multipath, rayleigh_taps

from ofdm.modem import Config, N, receive, transmit


def n0_for(ebn0_db: float, config: Config) -> float:
    """Noise power per sample for an Eb/N0 counted on the data subcarriers.

    It leaves out the energy spent on the prefix, pilots, preamble and training.
    """
    rate = 0.5 if config.coded else 1.0
    return 1 / (rate * config.bits_per_symbol * 10 ** (ebn0_db / 10))


def bit_error_rate(
    config: Config,
    ebn0_db: float,
    rng,
    frames: int = 50,
    n_bits: int = 960,
    powers=(1.0,),
    fading: bool = True,
    genie: bool = False,
    cfo: float = 0.0,
    delay: int = 0,
    doppler: float = 0.0,
) -> float:
    """Fraction of wrong bits over many frames, each with a fresh channel.

    powers is the delay profile. fading=False takes its square roots as fixed gains. genie
    gives the receiver the timing and the channel. cfo is in subcarrier spacings, doppler in
    cycles per sample and delay is silence before the frame.
    """
    wrong = 0
    for _ in range(frames):
        bits = rng.integers(0, 2, n_bits)
        sent = transmit(bits, config)
        if doppler:
            taps = None
            through = fading_multipath(sent, powers, doppler, rng)
        else:
            taps = rayleigh_taps(powers, rng) if fading else np.sqrt(powers).astype(complex)
            through = np.convolve(sent, taps)
        through = np.concatenate([np.zeros(delay), through, np.zeros(N)])
        noisy = awgn(carrier_offset(through, cfo / N), n0_for(ebn0_db, config), rng)
        if genie:
            if taps is None:
                raise ValueError("a fading channel has no single response to give the receiver")
            got = receive(noisy, n_bits, config, start=delay, channel=np.fft.fft(taps, N))
        else:
            got = receive(noisy, n_bits, config)
        wrong += int(np.sum(got.bits != bits))
    return wrong / (frames * n_bits)


MULTIPATH = exponential_profile(8, 2.0)
