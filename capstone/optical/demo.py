"""What the optical page's Run button does: one link, and its quality against launch power.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

from optical.fibre import Fibre
from optical.link import SYMBOL_RATE, points_of, receive, run_link, send

SHOWN = 700  # symbols in a constellation
POWERS = (-4, -2, 0, 2, 4)  # dBm, of the sweep


def run(
    modulation: str = "16QAM",
    spans: int = 20,
    power_dbm: float = 0.0,
    compensate: str = "dispersion",
    linewidth_khz: float = 100.0,
    seed: int = 1,
    code: str = "5/6",
):
    """spans is the number of 80 km spans; power_dbm is what both polarisations are launched with."""
    settings = dict(modulation=modulation, spans=int(spans), linewidth_hz=1e3 * linewidth_khz, seed=int(seed))
    link = run_link(
        power_dbm=power_dbm, compensate=compensate, code=None if code == "none" else code, **settings
    )
    ideal = [[float(p.real), float(p.imag)] for p in points_of(modulation)]

    def constellation(row, name):
        data = [[round(float(s.real), 3), round(float(s.imag), 3)] for s in link.symbols[row, :SHOWN]]
        return {"title": f"Polarisation {name} after the receiver", "data": data, "ideal": ideal}

    methods = (("dispersion only", "dispersion"), ("backpropagation", "backpropagation"))
    sweep = [{"name": label, "data": []} for label, _ in methods]
    for p in POWERS:
        # One trip through the fibre, read both ways.
        field, sent = send(power_dbm=p, symbols=4096, **settings)
        for series, (_, how) in zip(sweep, methods, strict=True):
            snr = receive(field, sent, int(spans), modulation, p, how)[1]
            series["data"].append(round(max(snr, 0.0), 1))
    bits = {"QPSK": 2, "16QAM": 4, "64QAM": 6}[modulation]
    corrected = []
    if link.after_fec is not None:
        after = f"{link.after_fec:.2e}" if link.after_fec else "none"
        corrected = [["Wrong after error correction", after]]
    return {
        "points": [constellation(0, "X"), constellation(1, "Y")],
        "lines": [{"title": "SNR, dB, against launch power from -4 to 4 dBm", "series": sweep}],
        "facts": [
            ["Distance", f"{int(spans) * Fibre().span_km:.0f} km"],
            ["Bit rate, both polarisations", f"{2 * bits * SYMBOL_RATE / 1e9:.0f} Gbit/s"],
            ["Bits wrong", f"{link.ber:.2e}" if link.ber else "none"],
            *corrected,
            ["SNR after the receiver", f"{link.snr_db:.1f} dB"],
            ["Laser offset the receiver found", f"{link.offset_hz / 1e6:.0f} MHz of 500"],
        ],
    }
