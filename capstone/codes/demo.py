"""What the codes page's Run button does: a picture through noise, under each code.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np
from ofdm.demo import picture

from codes import ldpc, polar, turbo
from codes.link import CODES, K, likelihoods, limit_db


def grey(title, bits):
    side = int(np.sqrt(bits.size))
    pixels = (np.asarray(bits, np.uint8) * 255).reshape(side, side)
    return {
        "title": title,
        "width": side,
        "height": side,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
    }


def run(ebn0_db: float = 2.0, size: int = 8, iterations: int = 30, rounds: int = 8, seed: int = 1):
    """Send a black and white picture, a block at a time, through the same noise for each."""
    message = (picture() > 100).astype(int).ravel()
    blocks = message.reshape(-1, K)
    rng = np.random.default_rng(int(seed))
    noise = rng.standard_normal((len(blocks), turbo.LENGTH))
    decoders = {
        "uncoded": CODES["uncoded"],
        "convolutional": CODES["convolutional"],
        "LDPC": (ldpc.encode, lambda llr: ldpc.decode(llr, int(iterations))[0]),
        "turbo": (turbo.encode, lambda llr: turbo.decode(llr, int(rounds))[0]),
        "polar": (polar.encode, lambda llr: polar.decode(llr, int(size))),
    }
    images, facts = [grey("Sent", message)], []
    for name, (encode, decode) in decoders.items():
        got = np.concatenate(
            [decode(likelihoods(encode(b), ebn0_db, n)) for b, n in zip(blocks, noise, strict=True)]
        )
        wrong = got != message
        images.append(grey(name.capitalize() if name != "LDPC" else name, got))
        bad = int(wrong.reshape(-1, K).any(axis=1).sum())
        facts.append([f"{name}: wrong bits", f"{int(wrong.sum())}, in {bad} of {len(blocks)} blocks"])
    facts.append(["Shannon's limit at rate 1/2", f"{limit_db():.2f} dB"])

    # How belief propagation closes in, block by block.
    histories = [
        ldpc.decode(likelihoods(ldpc.encode(b), ebn0_db, n), int(iterations))[1]
        for b, n in zip(blocks, noise, strict=True)
    ]
    longest = max(map(len, histories))
    padded = np.array([h + [h[-1]] * (longest - len(h)) for h in histories])
    return {
        "images": images,
        "lines": [
            {
                "title": "LDPC: parity checks failing after each iteration, of 512",
                "series": [
                    {"name": "worst block", "data": padded.max(axis=0).tolist()},
                    {"name": "average block", "data": [round(float(v), 1) for v in padded.mean(axis=0)]},
                ],
            }
        ],
        "facts": facts,
    }
