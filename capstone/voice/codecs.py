"""Three ways to say 20 ms of speech, from 64,000 bits a second down to 2,750.

Each codec turns a frame into bits and bits back into a frame. A decoder is also asked to
cover for a frame that never came.
"""

from __future__ import annotations

import numpy as np

from voice.lpc import FRAME, ORDER, analyse, autocorrelation, levinson, predictor, synthesise

SUB = 40  # samples of a subframe: 5 ms
PULSES = 13  # of the residual sent in each
# Bits for each reflection coefficient, the first ones mattering most.
LAR_BITS = (6, 6, 5, 5, 4, 4, 3, 3, 3, 3)
LAR_RANGE = 2.4


def put(value: int, bits: int) -> list[int]:
    return [value >> i & 1 for i in range(bits - 1, -1, -1)]


class Reader:
    def __init__(self, bits):
        self.bits, self.at = [int(b) for b in bits], 0

    def take(self, bits: int) -> int:
        value = 0
        for bit in self.bits[self.at : self.at + bits]:
            value = value << 1 | bit
        self.at += bits
        return value


def quantise(value: float, low: float, high: float, bits: int) -> int:
    top = (1 << bits) - 1
    return int(np.clip(np.rint((value - low) / (high - low) * top), 0, top))


def level(index: int, low: float, high: float, bits: int) -> float:
    return low + (high - low) * index / ((1 << bits) - 1)


# ANCHOR: lar
def pack_filter(reflections) -> list[int]:
    """As log area ratios, which spread out the region near +-1 where the ear is fussy."""
    lars = np.log((1 + reflections) / (1 - reflections))
    bits: list[int] = []
    for value, size in zip(lars, LAR_BITS, strict=True):
        bits += put(quantise(value, -LAR_RANGE * 2, LAR_RANGE * 2, size), size)
    return bits


def read_filter(reader):
    lars = np.array([level(reader.take(n), -LAR_RANGE * 2, LAR_RANGE * 2, n) for n in LAR_BITS])
    return np.tanh(lars / 2)


# ANCHOR_END: lar


# ANCHOR: mulaw
class MuLaw:
    """G.711: each sample on its own, with finer steps for quiet ones."""

    name, rate = "mu-law (G.711)", 64_000
    bits_per_frame = 8 * FRAME
    MU = 255

    def encode(self, frame) -> list[int]:
        x = np.clip(frame, -1, 1)
        y = np.sign(x) * np.log1p(self.MU * np.abs(x)) / np.log1p(self.MU)
        codes = np.clip(np.rint((y + 1) * 127.5), 0, 255).astype(np.uint8)
        return np.unpackbits(codes).tolist()

    def decode(self, bits):
        y = np.packbits(np.asarray(bits, np.uint8)) / 127.5 - 1
        return np.sign(y) * np.expm1(np.abs(y) * np.log1p(self.MU)) / self.MU


# ANCHOR_END: mulaw


# ANCHOR: pulses
class PulseCoder:
    """Regular pulse excitation with a long-term predictor, in the manner of GSM full rate.

    Each frame sends the filter. Each subframe sends how far back the pitch repeats and how
    strongly, and of what is still left every third sample, in three bits each.
    """

    name, rate = "regular pulses", 13_500
    bits_per_frame = sum(LAR_BITS) + 4 * (7 + 3 + 2 + 6 + 3 * PULSES)
    PAST = 147  # the longest pitch period looked for
    SPACING = 3

    def __init__(self):
        self.input = np.zeros(ORDER)  # the last samples heard, for the next residual
        self.excitation = np.zeros(self.PAST)  # what the decoder will have
        self.output = np.zeros(ORDER)

    def encode(self, frame) -> list[int]:
        bits = pack_filter(levinson(autocorrelation(frame)))
        a = predictor(read_filter(Reader(bits)))  # as the decoder will see it
        residual = analyse(frame, a, self.input)
        self.input = frame[-ORDER:]
        for start in range(0, FRAME, SUB):
            target = residual[start : start + SUB]
            lag, gain = self._pitch(target)
            gain_code = quantise(gain, 0.0, 1.05, 3)
            repeated = level(gain_code, 0.0, 1.05, 3) * self._back(lag)
            left = target - repeated
            offset = int(np.argmax([np.sum(left[i :: self.SPACING][:PULSES] ** 2) for i in range(3)]))
            pulses = left[offset :: self.SPACING][:PULSES]
            peak = max(float(np.max(np.abs(pulses))), 1e-4)
            peak_code = quantise(np.log2(peak), -13.3, 1.0, 6)
            peak = 2 ** level(peak_code, -13.3, 1.0, 6)
            codes = [quantise(p / peak, -1, 1, 3) for p in pulses]
            bits += put(lag - SUB, 7) + put(gain_code, 3) + put(offset, 2) + put(peak_code, 6)
            for code in codes:
                bits += put(code, 3)
            self._remember(repeated, offset, peak, codes)
        return bits

    def _back(self, lag: int):
        start = len(self.excitation) - lag
        return self.excitation[start : start + SUB]

    def _pitch(self, target):
        """The lag whose past excitation, scaled, is closest to the target."""
        best, lag, gain = 0.0, SUB, 0.0
        for candidate in range(SUB, self.PAST + 1):
            past = self._back(candidate)
            cross, energy = float(target @ past), float(past @ past)
            if cross > 0 and cross * cross > best * energy:
                best, lag, gain = cross * cross / energy, candidate, cross / energy
        return lag, gain

    def _remember(self, repeated, offset, peak, codes):
        excitation = repeated.copy()
        positions = offset + self.SPACING * np.arange(PULSES)
        excitation[positions] += [peak * level(c, -1, 1, 3) for c in codes]
        self.excitation = np.concatenate([self.excitation, excitation])[-self.PAST :]
        return excitation

    def decode(self, bits):
        reader = Reader(bits)
        a = predictor(read_filter(reader))
        self.last = []
        for _ in range(0, FRAME, SUB):
            lag, gain = reader.take(7) + SUB, level(reader.take(3), 0.0, 1.05, 3)
            offset = reader.take(2)
            peak = 2 ** level(reader.take(6), -13.3, 1.0, 6)
            codes = [reader.take(3) for _ in range(PULSES)]
            lag = min(lag, self.PAST)
            self.last.append(self._remember(gain * self._back(lag), offset, peak, codes))
        frame = synthesise(np.concatenate(self.last), a, self.output)
        self.output, self.filter, self.lag = frame[-ORDER:], a, lag
        return frame

    def take_over(self, frame, a):
        """Learn from a frame that was made some other way, with the filter a."""
        residual = analyse(frame, a, self.output)
        self.excitation = np.concatenate([self.excitation, residual])[-self.PAST :]
        self.output, self.filter = frame[-ORDER:], a

    def conceal(self, fade: float):
        """Carry on as before: repeat the last pitch period, fading."""
        lag = getattr(self, "lag", SUB)
        excitation = np.resize(self.excitation[-lag:], FRAME) * fade
        self.excitation = np.concatenate([self.excitation, excitation])[-self.PAST :]
        frame = synthesise(excitation, getattr(self, "filter", predictor(np.zeros(ORDER))), self.output)
        self.output = frame[-ORDER:]
        return frame


# ANCHOR_END: pulses


# ANCHOR: vocoder
class Vocoder:
    """Only the filter, the loudness and the pitch; the receiver makes the source itself."""

    name, rate = "vocoder", 2_750
    bits_per_frame = sum(LAR_BITS) + 7 + 6

    def __init__(self):
        self.output = np.zeros(ORDER)
        self.input = np.zeros(ORDER)
        self.rng = np.random.default_rng(0)
        self.wait = 0  # samples until the next pulse
        self.filter, self.gain, self.period = predictor(np.zeros(ORDER)), 0.0, 0

    def encode(self, frame) -> list[int]:
        bits = pack_filter(levinson(autocorrelation(frame)))
        a = predictor(read_filter(Reader(bits)))
        residual = analyse(frame, a, self.input)
        self.input = frame[-ORDER:]
        rms = float(np.sqrt(np.mean(residual**2)))
        bits += put(pitch_period(frame), 7) + put(quantise(np.log2(rms + 1e-5), -16, 0, 6), 6)
        return bits

    def decode(self, bits):
        reader = Reader(bits)
        self.filter = predictor(read_filter(reader))
        self.period = reader.take(7)
        self.gain = 2 ** level(reader.take(6), -16, 0, 6)
        return self._speak(self.gain)

    def conceal(self, fade: float):
        self.gain *= fade
        return self._speak(self.gain)

    def _speak(self, gain: float):
        if self.period:  # voiced: a pulse every period, with the same energy as the noise
            excitation = np.zeros(FRAME)
            while self.wait < FRAME:
                excitation[self.wait] = gain * np.sqrt(self.period)
                self.wait += self.period
            self.wait -= FRAME
        else:
            excitation, self.wait = gain * self.rng.standard_normal(FRAME), 0
        frame = synthesise(excitation, self.filter, self.output)
        self.output = frame[-ORDER:]
        return frame


def pitch_period(frame) -> int:
    """The delay at which the frame best repeats, or 0 if it does not much."""
    x = frame - frame.mean()
    if np.sqrt(np.mean(x**2)) < 1e-3:
        return 0
    scores = {}
    for lag in range(20, 128):
        a, b = x[lag:], x[:-lag]
        scores[lag] = float(a @ b / np.sqrt((a @ a) * (b @ b) + 1e-12))
    best = max(scores.values())
    if best < 0.4:
        return 0
    # A period also repeats at twice itself: take the shortest that is nearly as good.
    return min(lag for lag, score in scores.items() if score > 0.85 * best)


# ANCHOR_END: vocoder


CODECS = {"mulaw": MuLaw, "pulses": PulseCoder, "vocoder": Vocoder}
