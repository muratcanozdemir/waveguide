"""The link: choose a scheme from a channel report, send, combine retransmissions, learn."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from ofdm.modem import Config, soft_bits
from stage09_propagation.signals import fading_process
from stage11_digital_modulation.signals import complex_noise

from adaptive import coding

SLOT = 120  # symbols in every transmission, whatever the scheme


@dataclass(frozen=True)
class Scheme:
    bits_per_symbol: int
    rate: str
    needs_db: float  # SNR at which about 1 block in 10 fails in noise alone

    @property
    def sent(self) -> int:
        """Coded bits in one transmission."""
        return SLOT * self.bits_per_symbol

    @property
    def block(self) -> int:
        """Information bits in a block: what fills one slot at this rate, less the 2 ending bits."""
        top, bottom = map(int, self.rate.split("/"))
        return self.sent * top // bottom - 2

    @property
    def coded(self) -> int:
        """Bits the rate 1/2 code makes from a block."""
        return 2 * (self.block + 2)

    @property
    def efficiency(self) -> float:
        """Information bits per symbol, if the block gets through at once."""
        return self.block / SLOT


TABLE = (
    Scheme(1, "1/2", -0.1),
    Scheme(2, "1/2", 3.2),
    Scheme(2, "3/4", 6.3),
    Scheme(4, "1/2", 9.8),
    Scheme(4, "3/4", 12.9),
    Scheme(6, "2/3", 18.2),
    Scheme(6, "3/4", 19.1),
    Scheme(6, "5/6", 20.3),
)


# ANCHOR: transmit
def send(coded, scheme: Scheme, start: int, gain: complex, n0: float, rng):
    """One transmission over a channel with this gain and noise.

    Returns the positions of the coded bits it carried and their likelihood ratios.
    """
    points = Config(bits_per_symbol=scheme.bits_per_symbol).points
    count = scheme.sent
    where = coding.select(scheme.rate, scheme.coded, start, count)
    order = coding.interleaver(count)
    labels = coded[where][order].reshape(-1, scheme.bits_per_symbol)
    labels = labels @ (1 << np.arange(scheme.bits_per_symbol)[::-1])
    received = gain * points[labels] + complex_noise(len(labels), n0, rng)
    likelihood = np.empty(count)
    gains = np.full(len(labels), gain)
    likelihood[order] = soft_bits(received / gain, gains, points) / n0
    return where, likelihood


# ANCHOR_END: transmit


def block_error_rate(scheme: Scheme, snr_db: float, rng, blocks: int = 200) -> float:
    """Fraction of first transmissions that fail in noise alone."""
    failed = 0
    for _ in range(blocks):
        bits = rng.integers(0, 2, scheme.block)
        total = np.zeros(scheme.coded)
        where, likelihood = send(coding.encode(bits), scheme, 0, 1.0, 10 ** (-snr_db / 10), rng)
        np.add.at(total, where, likelihood)
        failed += not np.array_equal(coding.decode(total), bits)
    return failed / blocks


# ANCHOR: choose
def choose(snr_db: float, table=TABLE) -> Scheme:
    """The most efficient scheme that this SNR is enough for, or else the most robust one."""
    usable = [s for s in table if s.needs_db <= snr_db]
    return max(usable, key=lambda s: s.efficiency) if usable else table[0]


# ANCHOR_END: choose


@dataclass
class Stats:
    blocks: int = 0
    delivered: int = 0
    first_failures: int = 0
    transmissions: int = 0
    bits: int = 0  # information bits delivered
    schemes: dict = field(default_factory=dict)  # (bits per symbol, rate) to blocks
    trace: list = field(default_factory=list)  # per block: SNR as it was first sent, scheme, delivered, sent

    @property
    def throughput(self) -> float:
        """Information bits delivered per symbol sent, retransmissions included."""
        return self.bits / (self.transmissions * SLOT)

    @property
    def first_error_rate(self) -> float:
        return self.first_failures / self.blocks

    @property
    def loss_rate(self) -> float:
        return 1 - self.delivered / self.blocks


# ANCHOR: simulate
def simulate(
    mean_snr_db: float,
    rng,
    blocks: int = 1000,
    harq: str = "incremental",
    attempts: int = 4,
    fixed: Scheme | None = None,
    fading: bool = True,
    doppler: float = 0.01,
    delay: int = 1,
    report_error_db: float = 0.0,
    target: float = 0.1,
    step_db: float = 0.5,
) -> Stats:
    """Send blocks one at a time (stop and wait) over a slowly fading channel.

    harq is 'incremental', 'chase' (send the same bits again) or 'none' (forget failures).
    doppler is in cycles per transmission. The sender sees the SNR of delay transmissions
    ago, wrong by report_error_db. step_db = 0 turns the outer loop off.
    """
    if harq not in ("incremental", "chase", "none"):
        raise ValueError(f"unknown harq {harq!r}")
    slots = blocks * attempts + delay
    if fading:
        gains = fading_process(np.arange(slots), doppler, rng)
    else:
        gains = np.ones(slots, complex)
    n0 = 10 ** (-mean_snr_db / 10)
    snr_db = mean_snr_db + 20 * np.log10(np.abs(gains))

    stats, offset, now = Stats(), 0.0, delay
    for _ in range(blocks):
        scheme = fixed or choose(snr_db[now - delay] + report_error_db + offset)
        bits = rng.integers(0, 2, scheme.block)
        coded = coding.encode(bits)
        total = np.zeros(scheme.coded)
        start, first = 0, now
        for attempt in range(attempts):
            where, likelihood = send(coded, scheme, start, gains[now], n0, rng)
            now += 1
            stats.transmissions += 1
            if harq == "none":
                total[:] = 0
            np.add.at(total, where, likelihood)
            if harq == "incremental":
                start += len(where)
            done = np.array_equal(coding.decode(total), bits)  # stands for a perfect CRC
            if attempt == 0:
                stats.first_failures += not done
                # Outer loop: settles where failures are the target fraction of blocks. At
                # either end of the table there is nothing to change to, so it holds still.
                if done and scheme != TABLE[-1]:
                    offset += step_db * target / (1 - target)
                elif not done and scheme != TABLE[0]:
                    offset -= step_db
            if done:
                stats.delivered += 1
                stats.bits += scheme.block
                break
        stats.blocks += 1
        stats.trace.append((float(snr_db[first]), scheme, bool(done), attempt + 1))
        key = (scheme.bits_per_symbol, scheme.rate)
        stats.schemes[key] = stats.schemes.get(key, 0) + 1
    return stats


# ANCHOR_END: simulate
