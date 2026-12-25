"""What the whole stack page's Run button does: a download and a call through every layer.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

from voice.demo import sound

from stack import sim


def trace(title, series):
    return {
        "title": title,
        "series": [{"name": name, "data": [round(float(v), 2) for v in data]} for name, data in series],
    }


def run(
    mean_db: float = 18.0,
    tunnel: float = 1.0,
    speed_kmh: float = 30.0,
    others: int = 3,
    scheduler: str = "proportional fair",
    attempts: int = 4,
    priority: bool = True,
    seed: int = 1,
):
    got = sim.run(8.0, mean_db, speed_kmh, tunnel, int(others), scheduler, int(attempts), priority, int(seed))
    facts = [
        ["Downloaded in 8 s", f"{got.megabytes:.2f} MB"],
        ["Longest the download stood still", f"{got.stall:.2f} s"],
        ["Speech lost or late", f"{got.missing:.1%}"],
        ["Mouth to ear", f"{1000 * got.mouth_to_ear:.0f} ms"],
        ["Blocks the radio sent again", str(got.counts["sent again by a link"])],
        ["Packets lost on the air", str(got.counts["lost on the air"])],
        ["Packets dropped at a full queue", str(got.counts["dropped at a queue"])],
    ]
    return {
        "lines": [
            trace("Radio: signal to noise, dB, over 8 seconds", [("dB", got.snr_db)]),
            trace("Base station: packets waiting", [("packets", got.queue)]),
            trace("TCP: window, packets", [("packets", got.window)]),
            trace("Application: download, Mbit/s", [("Mbit/s", got.rate)]),
        ],
        "audio": [sound("What the caller said", got.voice), sound("What you heard", got.heard)],
        "facts": facts,
    }
