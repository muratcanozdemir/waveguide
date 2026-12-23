"""What the weak-signal page's Run button does: a slot of a busy band, and what is read in it.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64
import io
import wave

import numpy as np

from weaksignal.message import clean
from weaksignal.radio import RATE, SPACING, Station, band
from weaksignal.receiver import HIGH, LOW, PASSES, receive, waterfall

MINE = 1000.0  # Hz
MY_START = 0.8  # seconds
OTHERS = (
    ("CQ DX N0CALL", 620.0, 0.5, -10),
    ("73 GOOD DX", 1710.0, 1.3, -15),
    ("QRZ? N0CALL", 2240.0, 0.9, -18),
)
FULL_SCALE = 5.0  # of the noise's standard deviation, for the sound file


def sound(title, audio):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(np.round(np.clip(audio / FULL_SCALE, -1, 1) * 32767).astype("<i2").tobytes())
    return {"title": title, "wav": base64.b64encode(data.getvalue()).decode("ascii")}


def picture(audio):
    """The band as a waterfall: frequency across, time down, loud is white."""
    power = waterfall(audio)[:, int(LOW / SPACING * 2) : int((HIGH + 100) / SPACING * 2)]
    power = power[: len(power) // 2 * 2, : power.shape[1] // 2 * 2]
    pooled = power.reshape(len(power) // 2, 2, -1, 2).max(axis=(1, 3))
    decibels = 10 * np.log10(pooled / np.median(pooled))
    pixels = (np.clip(decibels / 15, 0, 1) * 255).astype(np.uint8)
    pixels = np.repeat(pixels, 2, axis=0)
    return {
        "title": f"The slot: {LOW:.0f} to {HIGH + 100:.0f} Hz across, 15 seconds down",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def run(
    message: str = "HELLO WORLD",
    snr_db: float = -16.0,
    others: int = 3,
    covered: bool = False,
    passes: int = PASSES,
    seed: int = 1,
):
    """Send the message among other stations; covered puts a louder one right on top of it."""
    text = clean(message) or "HELLO WORLD"
    stations = [Station(text, MINE, MY_START, snr_db)]
    stations += [Station(*o) for o in OTHERS[: int(others)]]
    if covered:
        stations.append(Station("BIG SIGNAL", MINE + 3 * SPACING, MY_START, snr_db + 12))
    audio = band(stations, np.random.default_rng(int(seed)))
    heard = receive(audio, int(passes))

    mine = next((h for h in heard if h.text == text), None)
    listed = "\n".join(
        f"{h.text}: {h.frequency:.0f} Hz, {h.snr_db:+.0f} dB, pass {h.pass_number}"
        for h in sorted(heard, key=lambda h: h.frequency)
    )
    return {
        "audio": [sound("What the receiver hears", audio)],
        "images": [picture(audio)],
        "facts": [
            ["Your message", f"read: {mine.text}" if mine else "not read"],
            ["Decoded", listed or "nothing"],
            ["Stations on the air", str(len(stations))],
        ],
    }
