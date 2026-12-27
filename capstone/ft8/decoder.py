"""Fifteen seconds of audio to every message in it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ft8 import code, deep
from ft8.message import Heard, unpack
from ft8.radio import COSTAS, DATA, FS, GRAY, MARKERS, SPACING, SYMBOL, SYMBOLS, tones, waveform

STEPS = 4  # spectra to a symbol
BINS = 2  # frequencies to a tone spacing
EARLIEST = -1.5  # seconds: signals are looked for from here, relative to half a second in
LATEST = 3.0
LOW, HIGH = 100.0, 3100.0  # Hz
CLOSER = 2.2  # a place whose markers score this much is worth a second look
ITERATIONS = 20  # of belief propagation on a second look
AGREES = 0.12  # ordered statistics: the most a word may disagree with what was heard


@dataclass(frozen=True)
class Decode:
    text: str
    frequency: float  # Hz of the lowest tone
    offset: float  # seconds after the nominal half second
    snr: float  # dB in 2500 Hz, roughly
    payload: tuple


def spectrogram(audio):
    """The magnitude at every quarter symbol and half tone, padded so signals may overhang."""
    lead = int(-(EARLIEST - 0.5) * FS)
    padded = np.concatenate([np.zeros(lead), audio, np.zeros(int((LATEST + 1.5) * FS))])
    step = SYMBOL // STEPS
    count = (len(padded) - SYMBOL) // step + 1
    # Picked out one by one: a view of every window would be too big for a browser's 32 bits.
    frames = padded[step * np.arange(count)[:, None] + np.arange(SYMBOL)]
    top = int((HIGH + 8 * SPACING) / SPACING * BINS) + 1
    return np.abs(np.fft.rfft(frames, SYMBOL * BINS, axis=1))[:, :top], lead


# ANCHOR: search
def search(magnitude, lead, most: int = 600, floor: float = 1.3):
    """Where the markers stand out: (score, first frame, lowest bin), best first.

    At each of the 21 marker symbols, the expected tone's level in dB less the mean of the
    eight, averaged over them all. Every start and frequency is scored.
    """
    level = 20 * np.log10(magnitude + 1e-9)
    nominal = (lead + FS // 2) // (SYMBOL // STEPS)
    starts = np.arange(int(EARLIEST * FS), int(LATEST * FS), SYMBOL // STEPS) // (SYMBOL // STEPS) + nominal
    bins = np.arange(int(LOW / SPACING * BINS), magnitude.shape[1] - 7 * BINS)
    # How far each tone's place stands above the mean of the eight, for every frame and bin.
    eight = np.stack([level[:, bins + BINS * k] for k in range(8)])
    contrast = eight - eight.mean(axis=0)
    score = np.zeros((len(starts), len(bins)))
    for marker in MARKERS:
        for i, tone in enumerate(COSTAS):
            frames = np.clip(starts + (marker + i) * STEPS, 0, len(level) - 1)
            score += contrast[tone][frames]
    score /= len(MARKERS) * len(COSTAS)
    # Keep only the best in each neighbourhood.
    peak = score > floor
    for dt in range(-STEPS // 2, STEPS // 2 + 1):
        for df in range(-BINS, BINS + 1):
            if dt or df:
                peak &= score >= np.roll(score, (dt, df), (0, 1))
    rows, columns = np.nonzero(peak)
    order = np.argsort(-score[rows, columns])[:most]
    return [
        (float(score[r, c]), int(starts[r]), int(bins[c]))
        for r, c in zip(rows[order], columns[order], strict=True)
    ]


# ANCHOR_END: search


# ANCHOR: likelihoods
def likelihoods(magnitude, candidates):
    """For each candidate, how much each of its 174 bits looks like a 1.

    For every data symbol and each of its three bits: the strongest tone that would mean a 1
    against the strongest that would mean a 0. The whole word is then scaled to one spread.
    """
    frames = np.array([start for _, start, _ in candidates])[:, None] + STEPS * np.array(DATA)
    bins = np.array([low for _, _, low in candidates])[:, None] + BINS * np.arange(8)
    frames = np.clip(frames, 0, len(magnitude) - 1)
    level = np.log(magnitude[frames[:, :, None], bins[:, None, :]] + 1e-9)
    by_value = level[:, :, GRAY]  # indexed by the three bits sent
    values = np.arange(8)
    soft = np.stack(
        [
            by_value[:, :, values >> shift & 1 == 1].max(axis=2)
            - by_value[:, :, values >> shift & 1 == 0].max(axis=2)
            for shift in (2, 1, 0)
        ],
        axis=2,
    ).reshape(len(candidates), code.N)
    return soft * np.sqrt(24 / soft.var(axis=1, keepdims=True))


# ANCHOR_END: likelihoods


def _snr(magnitude, start, low, symbols):
    """The signal's power against the noise in 2500 Hz."""
    frames = np.clip(start + STEPS * np.arange(SYMBOLS), 0, len(magnitude) - 1)
    signal = np.mean(magnitude[frames, low + BINS * symbols] ** 2)
    noise = np.median(magnitude[frames] ** 2) / np.log(2)  # the median of noise power is ln 2 of its mean
    bandwidth = FS / SYMBOL  # the noise bandwidth of one symbol's rectangular window
    return float(10 * np.log10(max(signal - noise, 1e-3 * noise) / noise * bandwidth / 2500))


# ANCHOR: subtract
def subtract(audio, symbols, frequency: float, offset: float):
    """Take a decoded signal out of the audio, so that weaker ones under it can be seen.

    Its shape is known exactly. What is left to find is how strong it was and at what phase,
    which may drift, so they are measured afresh over every few symbols.
    """
    start = int(round((0.5 + offset) * FS))
    shape = waveform(symbols, frequency)
    # The quarter-turned copy, so that any phase is a mix of the two.
    analytic = _analytic(shape)
    low, high = max(start, 0), min(start + len(shape), len(audio))
    if high <= low:
        return audio
    piece, reference = audio[low:high], analytic[low - start : high - start]
    smooth = np.hanning(3 * SYMBOL)
    smooth /= smooth.sum()
    mixed = piece * np.conj(reference)
    size = len(mixed) + len(smooth)
    gain = np.fft.ifft(np.fft.fft(mixed, size) * np.fft.fft(smooth, size))[len(smooth) // 2 :][: len(mixed)]
    out = audio.copy()
    out[low:high] -= 2 * np.real(gain * reference)
    return out


def _analytic(x):
    spectrum = np.fft.fft(x)
    spectrum[len(x) // 2 + 1 :] = 0
    spectrum[1 : (len(x) + 1) // 2] *= 2
    return np.fft.ifft(spectrum)


# ANCHOR_END: subtract


def _refine(audio, symbols, frequency, offset):
    """The frequency and start, to a fraction of a bin and of a spectrum."""
    best = (0.0, frequency, offset)
    start = int(round((0.5 + offset) * FS))
    for df in np.arange(-1.6, 1.61, 0.4):
        reference = np.conj(_analytic(waveform(symbols, frequency + df)))
        for shift in range(-SYMBOL // 8, SYMBOL // 8 + 1, SYMBOL // 32):
            low, high = max(start + shift, 0), min(start + shift + len(reference), len(audio))
            product = audio[low:high] * reference[low - start - shift : high - start - shift]
            power = np.sum(np.abs(np.add.reduceat(product, np.arange(0, len(product), 4 * SYMBOL))) ** 2)
            if power > best[0]:
                best = (power, frequency + df, offset + shift / FS)
    return best[1], best[2]


def _closer(spec, lead, frequency: float, offset: float):
    """Look again at one place: its fine frequency and start, and its tones measured there."""
    base = deep.bring_down(spec, frequency)
    start = int(round(((0.5 + offset) * FS + lead) / deep.STEP))
    df, start = deep.align(base, start)
    return frequency + df, (start * deep.STEP - lead) / FS - 0.5, deep.symbols(base, df, start)


def decode(
    audio, passes: int = 3, heard: Heard | None = None, closer: bool = True, ordered: int = 0
) -> list[Decode]:
    """Every message that checks. Each pass takes out what it decoded and looks again.

    closer gives the likely places that did not check a second look. ordered, 1 or 2, then
    searches near what was heard for words that still do not check, turning over that many
    of the surest bits. It reads more, and now and then invents a message.
    """
    heard = heard if heard is not None else Heard()
    audio = np.asarray(audio, float)
    found: dict[tuple, Decode] = {}

    def accept(word, magnitude, start, low, frequency, offset) -> bool:
        """Keep the message in this word, if it checks and is new."""
        payload = tuple(int(b) for b in word[: code.PAYLOAD])
        check = int("".join(map(str, word[code.PAYLOAD : code.K])), 2)
        # A word of zeros satisfies every check there is.
        if payload in found or not any(payload) or code.crc14(payload) != check:
            return False
        text = unpack(payload, heard)
        if text is None:
            return False
        symbols = tones(word)
        found[payload] = Decode(text, frequency, offset, _snr(magnitude, start, low, symbols), payload)
        new.append((symbols, frequency, offset))
        return True

    for _ in range(passes):
        magnitude, lead = spectrogram(audio)
        candidates = search(magnitude, lead)
        if not candidates:
            break
        bits, good = code.decode(likelihoods(magnitude, candidates))
        new, failed = [], []
        for (score, start, low), word, passed in zip(candidates, bits, good, strict=True):
            frequency = low * SPACING / BINS
            offset = (start * (SYMBOL // STEPS) - lead) / FS - 0.5
            if passed:
                accept(word, magnitude, start, low, frequency, offset)
            elif closer and score >= CLOSER:
                failed.append((start, low, frequency, offset))
        if failed:
            spec = deep.spectrum(audio, lead)
            looks = [_closer(spec, lead, frequency, offset) for _, _, frequency, offset in failed]
            values = np.array([v for *_, v in looks])
            # Three readings of each place: its symbols judged one, two and three at a time.
            soft = np.stack([deep.together(values, n) for n in (1, 2, 3)], axis=1)
            bits, good = code.decode(soft.reshape(-1, code.N), iterations=ITERATIONS)
            for i, ((start, low, _, _), (frequency, offset, _)) in enumerate(zip(failed, looks, strict=True)):
                place = (magnitude, start, low, frequency, offset)
                if any(good[j] and accept(bits[j], *place) for j in range(3 * i, 3 * i + 3)):
                    continue
                if ordered and not good[3 * i : 3 * i + 3].any():
                    for reading in soft[i]:
                        word, disagreement = deep.ordered(reading, ordered)
                        if disagreement < AGREES and accept(word, *place):
                            break
        if not new:
            break
        for symbols, frequency, offset in new:
            audio = subtract(audio, symbols, *_refine(audio, symbols, frequency, offset))
    return sorted(found.values(), key=lambda d: d.frequency)
