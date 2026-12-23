"""One direction of a call: speech in, packets across, speech out, on time."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from voice.codecs import CODECS, FRAME
from voice.path import PERIOD, bursty_losses, over_radio, queueing_delays
from voice.speech import FS

QUIET = 0.01  # a frame whose speech is weaker than this is a pause
CONCEALMENTS = ("silence", "repeat")


# ANCHOR: buffer
def playout_delays(delays, pauses, fixed: float | None = None, margin: float = 4.0):
    """How long after it was spoken each packet is due to be played, seconds.

    fixed waits the same for every packet. Otherwise follow the mean delay and how far it
    strays, as RTP does, and move the playout point only in pauses, where nobody hears it.
    """
    if fixed is not None:
        return np.full(len(delays), fixed)
    arrived = delays[np.isfinite(delays)]
    mean, spread = float(arrived[0]) if len(arrived) else 0.1, 0.01
    due = mean + margin * spread
    out = np.empty(len(delays))
    for i, (delay, pause) in enumerate(zip(delays, pauses, strict=True)):
        if pause:
            due = mean + margin * spread
        out[i] = due
        # The receiver learns from a packet only once it has arrived.
        if np.isfinite(delay):
            spread += (abs(delay - mean) - spread) / 16
            mean += (delay - mean) / 16
    return out


# ANCHOR_END: buffer


@dataclass
class Call:
    played: np.ndarray
    codec: str
    rate: int  # bits a second of the codec
    damaged: int  # packets the radio spoiled
    dropped: int  # packets the network lost
    late: int  # packets that came after their time
    packets: int
    delays: np.ndarray  # seconds through the network, inf if it never came
    due: np.ndarray  # seconds each was given

    @property
    def missing(self) -> int:
        return self.damaged + self.dropped + self.late

    @property
    def mouth_to_ear(self) -> float:
        """Mean seconds from speaking to hearing: the frame itself, then the wait."""
        return PERIOD + float(np.mean(self.due))


# ANCHOR: call
def call(
    voice,
    codec: str = "pulses",
    ebn0_db: float | None = None,
    loss: float = 0.0,
    burst: float = 2.0,
    load: float = 0.0,
    buffer: float | None = None,
    conceal: str = "repeat",
    seed: int = 1,
) -> Call:
    """buffer is the fixed playout delay in seconds, or None for one that adapts.

    ebn0_db None leaves out the radio hop.
    """
    if conceal not in CONCEALMENTS:
        raise ValueError(f"conceal must be one of {CONCEALMENTS}")
    rng = np.random.default_rng(seed)
    kind = CODECS[codec]
    encoder, decoder = kind(), kind()
    count = len(voice) // FRAME
    frames = np.asarray(voice[: count * FRAME]).reshape(count, FRAME)

    packets = [encoder.encode(frame) for frame in frames]
    if ebn0_db is not None:
        packets = [over_radio(p, ebn0_db, rng) for p in packets]
    damaged = sum(p is None for p in packets)
    lost = bursty_losses(count, loss, burst, rng)
    delays = queueing_delays(count, load, rng)
    delays[lost | np.array([p is None for p in packets])] = np.inf

    pauses = np.sqrt(np.mean(frames**2, axis=1)) < QUIET
    due = playout_delays(delays, pauses, buffer)

    played, run, late, dropped = [], 0, 0, 0
    for packet, delay, deadline, gone in zip(packets, delays, due, lost, strict=True):
        if delay <= deadline:
            played.append(decoder.decode(packet))
            run = 0
            continue
        dropped += int(gone and packet is not None)
        late += int(np.isfinite(delay))
        run += 1
        if conceal == "silence" or not hasattr(decoder, "conceal"):
            # mu-law has no model of the voice: it can only repeat the last samples.
            last = played[-1] if played and conceal == "repeat" else np.zeros(FRAME)
            played.append(last * (0.7 if run < 4 else 0.0))
        else:
            played.append(decoder.conceal(1.0 if run == 1 else 0.6))

    return Call(
        np.clip(np.concatenate(played), -1, 1),
        codec,
        kind.rate,
        damaged,
        dropped,
        late,
        count,
        delays,
        due,
    )


# ANCHOR_END: call


def distortion(voice, played, size: int = 256) -> float:
    """Mean difference of the two spectra in decibels, over the frames where someone speaks."""
    window = np.hanning(size)
    distances = []
    for i in range(0, min(len(voice), len(played)) - size, FRAME):
        a, b = voice[i : i + size], played[i : i + size]
        if np.sqrt(np.mean(a**2)) > QUIET:
            spectra = [20 * np.log10(np.abs(np.fft.rfft(x * window)) + 1e-3) for x in (a, b)]
            distances.append(np.sqrt(np.mean((spectra[0] - spectra[1]) ** 2)))
    return float(np.mean(distances))


__all__ = ["FS", "Call", "call", "distortion", "playout_delays"]
