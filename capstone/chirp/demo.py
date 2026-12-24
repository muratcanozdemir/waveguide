"""What the chirp page's Run button does: one typed message through noise.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from chirp.link import encode, impair, receive, transmit

MAX_BYTES = 32
BANDWIDTH = 125_000  # Hz, a common LoRa setting, used only to give times
SHOWN = 20  # symbols in the spectrogram: the preamble and the start of the data


def spectrogram(samples, sf: int):
    """Grey pixels, time across and frequency up, strongest white, over a range of 25 dB."""
    size = 2**sf
    width, hop = size // 4, size // 16
    frames = np.lib.stride_tricks.sliding_window_view(samples, width)[::hop] * np.hanning(width)
    power = np.abs(np.fft.fftshift(np.fft.fft(frames, 128, axis=1), axes=1)) ** 2
    level = 10 * np.log10(np.maximum(power, 1e-12) / power.max())
    pixels = np.clip((level + 25) * 255 / 25, 0, 255).astype(np.uint8).T[::-1]
    return {
        "title": f"What the receiver hears: the first {SHOWN} symbols, time across, frequency up",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def run(
    message: str = "Hello, far away!",
    sf: int = 8,
    snr_db: float = -8.0,
    cfo_bins: float = 6.5,
    coded: bool = True,
    seed: int = 1,
    soft: bool = True,
):
    sent = message.encode()[:MAX_BYTES]
    sf = int(sf)
    size = 2**sf
    rng = np.random.default_rng(int(seed))
    delay = int(rng.integers(0, 4 * size))
    frame = transmit(sent, sf, coded)
    samples = impair(frame, sf, snr_db, cfo_bins, delay, rng)
    got = receive(samples, len(sent), sf, coded, soft=bool(soft))

    chirps = encode(sent, sf, coded)
    wrong = int(np.sum(chirps != got.values))
    line = got.spectra[0] / size
    return {
        "images": [spectrogram(samples[delay : delay + SHOWN * size], sf)],
        "lines": [
            {
                "title": "First data chirp after dechirping: one line per possible value",
                "series": [{"name": "magnitude", "data": [round(float(v), 3) for v in line]}],
            }
        ],
        "facts": [
            ["Received", got.data.decode(errors="replace")],
            ["Checksum", "correct" if got.ok else "failed"],
            ["Chirps decided wrongly", f"{wrong} of {len(chirps)}"],
            ["Frame found", f"at sample {got.start} (sent at {delay})"],
            ["Carrier offset found", f"{got.cfo:.1f} bins (true {cfo_bins:.1f})"],
            ["Time on air at 125 kHz", f"{1000 * len(frame) / BANDWIDTH:.0f} ms"],
        ],
    }
