"""What the pictures page's Run button does: a picture sent from orbit and received.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from pictures import air, apt, radio, sstv
from pictures.card import card

SSTV_RATE = 24_000
APT_RATE = 50_000


def show(title, pixels, wide=False):
    height, width = pixels.shape[:2]
    return {
        "title": title,
        "width": width,
        "height": height,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": wide,
    }


def _slow_scan(snr_db, offset, clock_ppm, rng):
    sent = card()
    audio = sstv.modulate(sent, sstv.TINY, SSTV_RATE)
    quiet = np.zeros(SSTV_RATE // 2)
    carrier = radio.fm_modulate(np.concatenate([quiet, audio, quiet]), SSTV_RATE, sstv.DEVIATION)
    samples = air.through(carrier, SSTV_RATE, snr_db, rng, offset, clock_ppm)
    heard = radio.fm_demodulate(samples, SSTV_RATE, 6000, 1) / sstv.DEVIATION
    found = sstv.decode(heard, SSTV_RATE)

    images = [show("Sent", sent)]
    facts = [["Time on the air", f"{len(audio) / SSTV_RATE:.0f} s"]]
    if found:
        _, mode, received, syncs = found[0]
        images.append(show("Received", received))
        facts += [["Mode in the header", mode.name], ["Sync pulses heard", f"{syncs:.0%}"]]
        error = np.abs(received.astype(float) - sent.astype(float)).mean()
        facts.append(["Average error of a pixel", f"{error:.0f} of 255"])
    else:
        facts.append(["Mode in the header", "no header heard, so no picture"])
    hz = sstv.pitch(heard[: int(1.5 * SSTV_RATE)], SSTV_RATE)[::24]
    trace = {
        "title": "The first second and a half: the tone's frequency in kHz",
        "series": [{"name": "kHz", "data": [round(float(np.clip(v, 500, 2800)) / 1000, 2) for v in hz]}],
    }
    return images, [trace], facts


def _weather(snr_db, offset, clock_ppm, rng):
    scene = card(apt.PICTURE, 60).astype(float) @ (0.299, 0.587, 0.114) / 255
    samples = air.through(apt.modulate(scene, APT_RATE), APT_RATE, snr_db, rng, offset, clock_ppm)
    received, sure = apt.decode(samples, APT_RATE)
    half = received[:, apt.FIRST[0] : apt.FIRST[0] + apt.PICTURE]
    images = [
        show("Sent, to both cameras' channels", (255 * scene[:, ::3]).astype(np.uint8), wide=True),
        show("Received: the whole line, with both channels and their sync pulses", received[:, ::6], True),
    ]
    error = np.abs(half.astype(float) - 255 * scene[: len(half)]).mean()
    facts = [
        ["Time on the air", f"{len(scene) / 2:.0f} s"],
        ["Lines received", str(len(received))],
        ["Lines with a clear sync", str(int(np.sum(sure > 0.5)))],
        ["Average error of a pixel", f"{error:.0f} of 255"],
    ]
    return images, [], facts


def run(
    mode: str = "sstv",
    snr_db: float = 15.0,
    offset_khz: float = 2.0,
    clock_ppm: float = 100.0,
    seed: int = 1,
):
    rng = np.random.default_rng(int(seed))
    send = _slow_scan if mode == "sstv" else _weather
    images, lines, facts = send(snr_db, 1000 * offset_khz, clock_ppm, rng)
    return {"images": images, "lines": lines, "facts": facts}
