"""What the DSL page's Run button does: train on a line, load the tones, send, and repair.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np

from dsl import modem
from dsl.session import CODING_GAIN_DB, GAP_DB, connect, loaded, rate, repair, send, train

STATION = (810e3, -95.0, 10e3)  # a medium-wave broadcaster: hertz, dBm/Hz, width
SHOWN = 600


def run(
    km: float = 2.0,
    tap_m: float = 0.0,
    disturbers: int = 10,
    band: str = "ADSL2+",
    teq: bool = True,
    prefix: int = 64,
    margin_db: float = 6.0,
    station: bool = False,
    seed: int = 1,
    window: bool = True,
):
    """station comes on the air after the modems have trained."""
    channel = modem.Line(float(km), float(tap_m) / 1000, int(disturbers))
    taper = modem.WINDOW if window else 0
    path = connect(channel, band, bool(teq), int(prefix), int(seed), taper)
    rng = np.random.default_rng(int(seed))
    gains, gain = train(path, rng)
    gap_db = GAP_DB + margin_db - CODING_GAIN_DB
    bits, power = loaded(gain, gap_db)
    sent = send(path, bits, power, gains, rng)
    facts = [
        ["Rate after training", f"{rate(bits) / 1e6:.2f} Mbit/s"],
        ["Tones in use", f"{int((bits > 0).sum())} of {len(bits)}"],
        ["Bits wrong", f"{sent.ber:.1e}" if sent.ber else "none"],
    ]
    shown_bits, values = bits, sent.symbols
    if station and bits.any():
        fixed = repair(path, bits, power, gains, [STATION], gap_db, rng)
        facts += [
            ["Station comes on: tones spoilt", str(len(fixed.bad))],
            ["Bits wrong with the old table", f"{fixed.before.ber:.1e}" if fixed.before.ber else "none"],
            ["Rate after moving bits", f"{rate(fixed.bits) / 1e6:.2f} Mbit/s"],
            ["Bits wrong after moving them", f"{fixed.after.ber:.1e}" if fixed.after.ber else "none"],
        ]
        shown_bits, values = fixed.bits, fixed.after.symbols

    nominal = 1e-3 * 10 ** (modem.SENT_DBM_HZ / 10) * modem.SPACING
    snr = 10 * np.log10(np.maximum(gain * nominal, 1e-12))
    # The constellation of the commonest size of at least 4 bits, or else the largest there is.
    sizes = [b for b in values if b >= 4]
    chosen = max(sizes, key=lambda b: (shown_bits == b).sum()) if sizes else max(values, default=None)
    points = []
    if chosen:
        points = {
            "title": f"Tones carrying {chosen} bits, after equalisation",
            "data": [[round(float(v.real), 3), round(float(v.imag), 3)] for v in values[chosen][:SHOWN]],
            "ideal": [[float(p.real), float(p.imag)] for p in modem.qam(chosen)],
        }
    return {
        "lines": [
            {
                "title": "Bits on each tone, from 142 kHz upwards",
                "series": [{"name": "bits", "data": shown_bits.tolist()}],
            },
            {
                "title": "SNR of each tone at training, dB",
                "series": [{"name": "SNR", "data": [round(float(max(v, 0)), 1) for v in snr]}],
            },
        ],
        "points": points,
        "facts": facts,
    }
