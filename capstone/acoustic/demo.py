"""What the acoustic page's Run button does: a message, as sound, through a simulated room.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64
import io
import wave

import numpy as np

from acoustic.link import converse
from acoustic.passband import FS
from acoustic.room import room

LIMIT = 256  # bytes of message, to keep the sound and the wait short
TOP_HZ = 12_000  # of the spectrogram


def _sound(title, audio):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(FS)
        out.writeframes(np.round(np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    return {"title": title, "wav": base64.b64encode(data.getvalue()).decode("ascii")}


def spectrogram(audio, columns: int = 240, size: int = 512):
    """A grey picture of the sound: time across, frequency up to TOP_HZ upwards, dark is loud."""
    starts = np.linspace(0, max(len(audio) - size, 0), columns).astype(int)
    padded = np.pad(audio, (0, size))
    frames = np.stack([padded[s : s + size] for s in starts]) * np.hanning(size)
    power = np.abs(np.fft.rfft(frames, axis=1)[:, : TOP_HZ * size // FS]) ** 2
    decibels = 10 * np.log10(power / max(power.max(), 1e-30) + 1e-12)
    return (255 * np.clip(-decibels / 50, 0, 1)).astype(np.uint8).T[::-1]


def run(
    message: str = "Hello from the waveguide!",
    snr_db: float = 25.0,
    reverb_ms: float = 4.0,
    clock_ppm: float = 0.0,
    repeat: int = 1,
    seed: int = 1,
    rounds: int = 0,
):
    data = str(message).encode("utf-8")[:LIMIT]
    noise = np.random.default_rng([int(seed), 1])
    recorded = []

    def channel(audio):
        same = np.random.default_rng(int(seed))  # the same echoes every time, and new noise
        heard = room(audio, same, snr_db, reverb_ms / 1000, clock_ppm=clock_ppm, noise_rng=noise)
        recorded.append(heard)
        return recorded[-1]

    got, turns = converse(data, channel, int(rounds), int(repeat))
    sent, heard = turns[0], recorded[0]

    picture = spectrogram(heard)
    if got.data is not None:
        outcome = got.data.decode("utf-8", errors="replace")
    elif got.total:
        outcome = f"nothing: {len(got.missing)} of {got.total} packets were lost"
    else:
        outcome = "nothing: no packet was readable"
    return {
        "audio": [_sound("Sent", sent), _sound("At the microphone", heard)],
        "images": [
            {
                "title": f"At the microphone, 0 to {TOP_HZ // 1000} kHz against time",
                "width": picture.shape[1],
                "height": picture.shape[0],
                "pixels": base64.b64encode(picture.tobytes()).decode("ascii"),
            }
        ],
        "facts": [
            ["Received", outcome],
            ["Times sent again", str(len(turns) // 2)],
            ["Clock error corrected for", f"{got.clock_ppm:+.0f} ppm"],
            ["Length of the sound, all turns", f"{sum(map(len, turns)) / FS:.1f} s"],
        ],
    }
