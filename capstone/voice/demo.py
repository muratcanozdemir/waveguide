"""What the voice call page's Run button does: say a phrase down the line and play it back.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64
import io
import wave

import numpy as np

from voice.call import call, distortion
from voice.speech import FS, speech

SECONDS = 3.0


def sound(title, samples):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(FS)
        out.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return {"title": title, "wav": base64.b64encode(data.getvalue()).decode("ascii")}


def loudness(samples):
    """The peak in each 20 ms, to draw."""
    return [round(float(v), 3) for v in np.abs(samples).reshape(-1, 160).max(axis=1)]


def run(
    codec: str = "pulses",
    radio: bool = False,
    ebn0_db: float = 8.0,
    loss: float = 0.0,
    burst: float = 2.0,
    load: float = 0.0,
    buffer_ms: float = 0.0,
    conceal: str = "repeat",
    seed: int = 1,
    spare: str = "none",
    code: str = "ldpc",
):
    """loss and load are in percent; buffer_ms 0 lets the playout delay adapt."""
    voice = speech(SECONDS)
    got = call(
        voice,
        codec,
        ebn0_db if radio else None,
        loss / 100,
        burst,
        load / 100,
        buffer_ms / 1000 or None,
        conceal,
        int(seed),
        None if spare == "none" else spare,
        code,
    )
    delays = np.where(np.isfinite(got.delays), got.delays, 0) * 1000
    return {
        "audio": [sound("What was said", voice), sound("What was heard", got.played)],
        "lines": [
            {
                "title": "Loudness, each 20 ms",
                "series": [
                    {"name": "said", "data": loudness(voice[: len(got.played)])},
                    {"name": "heard", "data": loudness(got.played)},
                ],
            },
            {
                "title": "Delay through the network and the time allowed, ms (0: never came)",
                "series": [
                    {"name": "delay", "data": [round(float(v), 1) for v in delays]},
                    {"name": "allowed", "data": [round(float(v) * 1000, 1) for v in got.due]},
                ],
            },
        ],
        "facts": [
            ["Speech codec", f"{got.rate / 1000:g} kbit/s"],
            ["Packets not played", f"{got.missing} of {got.packets}"],
            ["Spoiled by the radio", str(got.damaged)],
            ["Lost in the network", str(got.dropped)],
            ["Too late", str(got.late)],
            ["Mouth to ear", f"{1000 * got.mouth_to_ear:.0f} ms"],
            ["Distortion of the spectrum", f"{distortion(voice, got.played):.1f} dB"],
        ],
    }
