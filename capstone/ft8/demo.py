"""What the FT8 page's Run button does: a slot full of stations, and what is read in it.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64
import io
import wave

import numpy as np

from ft8.decoder import decode, spectrogram
from ft8.radio import FS
from ft8.sky import message, slot


def waterfall(audio):
    """Time downwards, frequency to the right, darker where there is more."""
    magnitude, _ = spectrogram(audio)
    level = 20 * np.log10(magnitude[::2, 32:992] + 1e-9)
    level = level.reshape(len(level), -1, 2).max(axis=2)
    low, high = np.percentile(level, (50, 99.5))
    pixels = (255 * (1 - np.clip((level - low) / (high - low), 0, 1))).astype(np.uint8)
    return {
        "title": "Waterfall: 100 to 3100 Hz across, time downwards",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def sound(audio):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(FS)
        out.writeframes((audio / np.max(np.abs(audio)) * 30000).astype("<i2").tobytes())
    return {
        "title": "What a receiver tuned to the band would play",
        "wav": base64.b64encode(data.getvalue()).decode(),
    }


def run(
    text: str = "CQ Q1ABC JO21",
    snr_db: float = -15.0,
    stations: int = 6,
    passes: int = 2,
    seed: int = 1,
    look: str = "second",
):
    """snr_db is your station's, in 2500 Hz. The others are up to 20 dB stronger."""
    rng = np.random.default_rng(int(seed))
    text = " ".join(text.upper().split())
    sent = [(text, float(rng.uniform(300, 2700)), 0.0, 0.0)]
    for _ in range(int(stations) - 1):
        place = float(rng.uniform(300, 2700))
        sent.append((message(rng), place, float(rng.uniform(-0.3, 0.8)), float(rng.uniform(0, 20))))
    try:
        audio = slot(sent, snr_db, rng)
    except ValueError as error:
        return {"facts": [["Cannot send that", str(error)]]}
    got = decode(audio, int(passes), closer=look != "one", ordered=2 if look == "ordered" else 0)
    heard = {d.text for d in got}
    facts = [
        ["Your message", "read" if text in heard else "not read"],
        ["Messages read", f"{len(heard & {s[0] for s in sent})} of {len(sent)}"],
    ]
    facts += [[f"{d.frequency:.0f} Hz, {d.snr:+.0f} dB", d.text] for d in got]
    return {"images": [waterfall(audio)], "audio": [sound(audio)], "facts": facts}
