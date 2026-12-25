"""Find 802.11a/g frames in a recording at 20 MHz and read them."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from wifi import mac, phy

PLATEAU = 0.75  # how alike samples 16 apart must be, for a short training field
LASTS = 48  # for this many samples
EARLY = 3  # samples into the cyclic prefix that each symbol is cut, to stay clear of the next
_LONG = np.fft.ifft(phy.LONG) * phy.N / np.sqrt(52)


@dataclass
class Reception:
    start: int  # the first sample of the first long training symbol
    mbps: int
    psdu: bytes
    ok: bool  # the check sequence holds
    offset: float  # carrier frequency offset, Hz
    snr_db: float
    constellation: np.ndarray  # the equalised data subcarriers, symbol by symbol

    @property
    def frame(self) -> mac.Frame | None:
        return mac.parse(self.psdu) if self.ok else None


def _sliding(x, width: int):
    total = np.concatenate([[0], np.cumsum(x)])
    return total[width:] - total[:-width]


# ANCHOR: detect
def detect(samples):
    """Where short training fields begin, and the frequency offset each suggests.

    The field repeats every 16 samples whatever the channel does to it, so samples 16 apart
    agree. Their angle is how far the carrier turned in 16 samples.
    """
    if len(samples) < 400:
        return
    alike = _sliding(samples[16:] * samples[:-16].conj(), LASTS)
    power = _sliding(np.abs(samples[16:]) ** 2, LASTS)
    metric = np.abs(alike) / np.maximum(power, 1e-9 * power.max() + 1e-30)
    above = np.flatnonzero((metric > PLATEAU) & (power > 1e-4 * power.max()))
    last = -1000
    for i in above:
        if i - last < 400 or i + 32 >= len(metric) or not np.all(metric[i : i + 32] > PLATEAU):
            continue
        last = i
        yield int(i), float(np.angle(alike[i + 16]) / 16)


# ANCHOR_END: detect


def _turn(samples, per_sample: float):
    return samples * np.exp(-1j * per_sample * np.arange(len(samples)))


# ANCHOR: align
def _align(samples, coarse: int):
    """The first long training symbol's start: where two copies of it match, 64 apart."""
    window = samples[coarse : coarse + 400]
    if len(window) < 400:
        return None
    match = np.abs(np.correlate(window, _LONG))  # correlate conjugates its second argument
    both = match[:-64] + match[64:]
    return coarse + int(np.argmax(both))


# ANCHOR_END: align


def _equalise(spectrum, gains, number: int):
    """Data subcarriers of one symbol, with the phase left over taken out.

    The pilots show what the channel estimate no longer does: the carrier has turned by the
    same angle on every subcarrier, and a sampling clock that drifts by an angle that grows
    with frequency. A line through the four pilots gives both.
    """
    expected = gains[phy.PILOTS] * phy.PILOT_VALUES * phy.POLARITY[number % 127]
    seen = spectrum[phy.PILOTS] * expected.conj()
    common = np.angle(seen.sum())
    angles = np.angle(seen * np.exp(-1j * common))
    weights = np.abs(seen)
    slope = np.sum(weights * phy.PILOTS * angles) / np.sum(weights * phy.PILOTS**2)
    turned = np.exp(-1j * (common + slope * phy.DATA))
    gain = gains[phy.DATA]
    return spectrum[phy.DATA] * turned / np.where(gain == 0, 1, gain)


def _soft(symbols, gains, width: int):
    """For each coded bit, how sure the channel is that it is a 1."""
    points = phy.points(width)
    distance = np.abs(symbols[:, None] - points[None, :]) ** 2
    labels = np.arange(len(points))
    soft = np.empty((len(symbols), width))
    for b in range(width):
        one = (labels >> (width - 1 - b)) & 1 == 1
        soft[:, b] = distance[:, ~one].min(axis=1) - distance[:, one].min(axis=1)
    soft *= np.abs(gains[:, None]) ** 2  # a faded subcarrier is believed less
    return soft.ravel()[phy.interleaver(width)]


def _signal(soft):
    """Rate and length from the SIGNAL field, or None if it does not hold together."""
    bits = phy.decode(soft, "1/2")
    names = {r.signal: r.mbps for r in phy.RATES.values()}
    mbps = names.get("".join(map(str, bits[:4])))
    length = int(bits[5:17] @ (1 << np.arange(12)))
    if mbps is None or bits[:18].sum() % 2 or length < 1 or bits[4]:
        return None
    return mbps, length


def _descramble(bits):
    """The sender's seed shows in the first seven bits, which were zeros before scrambling."""
    for seed in range(1, 128):
        if np.array_equal(phy.scrambler(seed, 7), bits[:7]):
            return bits ^ phy.scrambler(seed, len(bits))
    return bits


# ANCHOR: read
def read(samples, coarse: int, step: float) -> Reception | None:
    """The frame whose short training field begins at coarse, if there is one."""
    turned = _turn(samples[coarse : coarse + 480], step)
    start = _align(turned, 0)
    if start is None or start + 128 + phy.SYMBOL > len(turned):
        return None
    first, second = turned[start : start + 64], turned[start + 64 : start + 128]
    fine = np.angle(np.vdot(first, second)) / 64
    step, start = step + fine, coarse + start

    def spectrum(at, count=1):
        """The FFTs of count symbols, the first one's data beginning at sample at."""
        need = samples[at - EARLY : at - EARLY + (count - 1) * phy.SYMBOL + phy.N]
        need = need * np.exp(-1j * step * np.arange(at - EARLY - coarse, at - EARLY - coarse + len(need)))
        rows = np.lib.stride_tricks.sliding_window_view(need, phy.N)[:: phy.SYMBOL]
        return np.fft.fft(rows) * np.sqrt(52) / phy.N

    one, two = spectrum(start)[0], spectrum(start + 64)[0]
    gains = (one + two) / 2 * phy.LONG  # the training symbol is +1 or -1 where used
    noise = np.mean(np.abs(one - two)[phy.USED] ** 2) / 2
    signal = max(np.mean(np.abs(gains[phy.USED]) ** 2) - noise / 2, 1e-12)

    at = start + 128 + phy.CP
    header = _equalise(spectrum(at)[0], gains, 0)
    field = _signal(_soft(header, gains[phy.DATA], 1))
    if field is None:
        return None
    mbps, length = field
    rate = phy.RATES[mbps]
    count = -(-(16 + 8 * length + 6) // rate.data)
    at += phy.SYMBOL
    if at - EARLY + (count - 1) * phy.SYMBOL + phy.N > len(samples):
        return None  # the recording ends inside the frame

    symbols = np.array([_equalise(row, gains, n + 1) for n, row in enumerate(spectrum(at, count))])
    soft = np.concatenate([_soft(row, gains[phy.DATA], rate.width) for row in symbols])
    used = 16 + 8 * length + 6
    # Six zeros follow the frame and bring the encoder to state 0. What comes after them is
    # scrambled padding, so the decoding stops there.
    top, bottom = (int(v) for v in rate.code.split("/"))
    bits = _descramble(phy.decode(soft[: -(-used * bottom // top)], rate.code))
    psdu = np.packbits(bits[16 : used - 6], bitorder="little").tobytes()
    return Reception(
        start,
        mbps,
        psdu,
        mac.check(psdu),
        float(step * phy.SAMPLE_RATE / (2 * np.pi)),
        float(10 * np.log10(signal / max(noise, 1e-12))),
        symbols,
    )


# ANCHOR_END: read


def receive(samples) -> list[Reception]:
    """Every frame whose SIGNAL field can be read."""
    samples = np.asarray(samples, complex)
    found, busy = [], 0
    for coarse, step in detect(samples):
        if coarse < busy:
            continue
        reception = read(samples, coarse, step)
        if reception is not None:
            found.append(reception)
            symbols = len(reception.constellation)
            busy = reception.start + 128 + (1 + symbols) * phy.SYMBOL - 64
    return found
