"""What the adaptive page's Run button does: a run of blocks over a fading channel.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np

from adaptive.link import CONV_TABLE, TABLE, simulate

BLOCKS = 100  # enough to see several fades, few enough to wait for in a browser
ADAPTIVE = -1


def run(
    snr_db: float = 15.0,
    doppler: float = 0.01,
    scheme: int = ADAPTIVE,
    harq: str = "incremental",
    report_error_db: float = 0.0,
    outer_loop: bool = True,
    seed: int = 1,
    code: str = "ldpc",
):
    table = CONV_TABLE if code == "conv" else TABLE
    stats = simulate(
        snr_db,
        np.random.default_rng(int(seed)),
        blocks=BLOCKS,
        harq=harq,
        fixed=None if int(scheme) == ADAPTIVE else table[int(scheme)],
        table=table,
        doppler=doppler,
        report_error_db=report_error_db,
        step_db=0.5 if outer_loop else 0.0,
    )
    channel, schemes, delivered, sends = zip(*stats.trace, strict=True)
    return {
        "lines": [
            {
                "title": "Channel: SNR as each block was first sent, dB",
                "series": [{"name": "channel", "data": [round(s, 2) for s in channel]}],
            },
            {
                "title": "Bits per symbol, block by block",
                "series": [
                    {"name": "scheme chosen", "data": [round(s.efficiency, 3) for s in schemes]},
                    {
                        "name": "got through, retransmissions counted",
                        "data": [
                            round(s.efficiency / n, 3) if ok else 0
                            for s, ok, n in zip(schemes, delivered, sends, strict=True)
                        ],
                    },
                ],
            },
        ],
        "facts": [
            ["Delivered", f"{stats.throughput:.2f} bits per symbol"],
            ["Blocks lost", f"{stats.blocks - stats.delivered} of {stats.blocks}"],
            ["First tries that failed", f"{stats.first_failures} of {stats.blocks}"],
        ],
    }
