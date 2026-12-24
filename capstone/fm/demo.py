"""What the FM page's Run button does: one second of a made-up broadcast, received.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64
import io
import wave

import numpy as np

from fm.receiver import REPAIR, receive
from fm.station import AUDIO_DOWN, AUDIO_RATE, IQ_RATE, MPX_RATE, filtered, modulate, multiplex, on_air

SECONDS = 1.0
LEFT = (262, 330, 392, 523)  # Hz, a rising chord, note by note
RIGHT = (880, 0, 880, 0)  # beeps


def tune(notes):
    """Four notes in a second, each faded in and out."""
    n = int(MPX_RATE * SECONDS) // len(notes)
    t = np.arange(n) / MPX_RATE
    fade = np.minimum(1, np.minimum(t, t[::-1]) / 0.01)
    return np.concatenate([0.5 * fade * np.sin(2 * np.pi * f * t) for f in notes])


def wav(left, right) -> str:
    samples = (np.clip(np.column_stack([left, right]), -1, 1) * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(AUDIO_RATE)
        file.writeframes(samples.tobytes())
    return base64.b64encode(out.getvalue()).decode()


def spectrum(x, low: float, high: float, rate: float, bins: int = 400):
    """The strongest component in each of bins steps from low to high Hz, dB below the top."""
    power = np.abs(np.fft.fftshift(np.fft.fft(x * np.hanning(len(x))))) ** 2
    f = np.fft.fftshift(np.fft.fftfreq(len(x), 1 / rate))
    edges = np.searchsorted(f, np.linspace(low, high, bins + 1))
    peaks = np.maximum.reduceat(power, edges[:-1])
    level = 10 * np.log10(np.maximum(peaks, 1e-20) / peaks.max())
    return [round(float(v), 1) for v in np.maximum(level, -80)]


def hiss_db(got, sent) -> float:
    """How far the wanted sound stands above everything else that came with it."""
    # The demodulator measures the turn from one sample to the next: half a sample late.
    half = lambda f: np.exp(1j * np.pi * f / MPX_RATE)  # noqa: E731
    want = filtered(sent, MPX_RATE, half)[::AUDIO_DOWN]
    edge = AUDIO_RATE // 100
    got, want = got[edge:-edge], want[edge:-edge]
    rest = got - want * (got @ want) / (want @ want)
    return float(10 * np.log10((got @ got) / max(rest @ rest, 1e-20)))


def run(
    name: str = "WAVEFM",
    cnr_db: float = 30.0,
    error_khz: float = 3.0,
    neighbour: float = 20.0,
    stereo: bool = True,
    seed: int = 1,
    blend: bool = True,
    repair: bool = True,
):
    left, right = tune(LEFT), tune(RIGHT)
    signal = modulate(multiplex(left, right, name, pilot=stereo))
    beside = None if neighbour < 0 else neighbour
    iq = on_air(signal, np.random.default_rng(int(seed)), cnr_db, 1000 * error_khz, beside)
    got = receive(iq, blend=bool(blend), repair=REPAIR if repair else 0)

    mono = (left + right) / 2
    radio = spectrum(iq, -IQ_RATE / 2, IQ_RATE / 2 - 1000, IQ_RATE)
    facts = [
        ["Station", got.name if got.groups else "no name heard"],
        ["RDS groups read", str(got.groups)],
        ["Pilot", f"{got.pilot:.3f}: stereo" if got.stereo else "none: mono"],
        ["Sound over noise, both ears together", f"{hiss_db((got.left + got.right) / 2, mono):.0f} dB"],
    ]
    if got.stereo:
        facts.append(["Stereo used", f"{got.blend:.0%}"])
        facts.append(["Sound over noise, left ear in stereo", f"{hiss_db(got.left, left):.0f} dB"])
    return {
        "audio": [{"title": "Left and right, as received", "wav": wav(got.left, got.right)}],
        "lines": [
            {
                "title": "What the radio samples, −450 to 450 kHz, dB",
                "series": [{"name": "power", "data": radio}],
            },
            {
                "title": "After FM demodulation, 0 to 60 kHz, dB",
                "series": [{"name": "power", "data": spectrum(got.baseband, 0, 60_000, MPX_RATE)}],
            },
        ],
        "facts": facts,
    }
