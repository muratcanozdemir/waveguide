"""The first two words of a GPS subframe: a preamble to find it by, and the time.

As IS-GPS-200 has them. A word is 24 data bits and 6 of parity, sent at 50 bits a second.
"""

from __future__ import annotations

import numpy as np

PREAMBLE = (1, 0, 0, 0, 1, 0, 1, 1)
WORD = 30
SUBFRAME_SECONDS = 6
# For each parity bit: the bit of the previous word it starts from (29 or 30), and the data bits.
PARITY = (
    (29, (1, 2, 3, 5, 6, 10, 11, 12, 13, 14, 17, 18, 20, 23)),
    (30, (2, 3, 4, 6, 7, 11, 12, 13, 14, 15, 18, 19, 21, 24)),
    (29, (1, 3, 4, 5, 7, 8, 12, 13, 14, 15, 16, 19, 20, 22)),
    (30, (2, 4, 5, 6, 8, 9, 13, 14, 15, 16, 17, 20, 21, 23)),
    (30, (1, 3, 5, 6, 7, 9, 10, 14, 15, 16, 17, 18, 21, 22, 24)),
    (29, (3, 5, 6, 8, 9, 10, 11, 13, 15, 19, 22, 23, 24)),
)


# ANCHOR: parity
def encode_word(data, before):
    """30 bits to send, from 24 data bits and the last two bits sent before them."""
    d29, d30 = before
    word = [bit ^ d30 for bit in data]
    for start, taps in PARITY:
        word.append((d29 if start == 29 else d30) ^ (sum(data[i - 1] for i in taps) % 2))
    return word


def decode_word(word, before):
    """The 24 data bits of a received word, or None when its parity does not hold."""
    data = [bit ^ before[1] for bit in word[:24]]
    return data if encode_word(data, before) == list(word) else None


# ANCHOR_END: parity


def _closed(data, before):
    """A word whose last two data bits are chosen so that it ends in two zeros."""
    for tail in ((0, 0), (0, 1), (1, 0), (1, 1)):
        word = encode_word([*data, *tail], before)
        if word[28:] == [0, 0]:
            return word
    raise AssertionError("two free bits can always close a word")


def subframe(count: int, number: int = 1):
    """The telemetry and handover words of a subframe.

    count is the handover word's time of week: the start of the next subframe, in units of
    6 seconds.
    """
    telemetry = encode_word([*PREAMBLE, *[0] * 16], (0, 0))
    time = [(count >> i) & 1 for i in range(16, -1, -1)]
    flags = [0, 0, *((number >> i) & 1 for i in (2, 1, 0))]
    return np.array(telemetry + _closed(time + flags, telemetry[28:]))


def find_time(bits):
    """Where a subframe starts in received bits, and its time of week in seconds.

    The carrier loop cannot tell a phase from its opposite, so the bits may all be inverted:
    the preamble says which. Returns None when no preamble has both words' parity behind it.
    """
    bits = [int(b) for b in bits]
    for start in range(len(bits) - 2 * WORD + 1):
        for flip in (0, 1):
            if any(bits[start + i] ^ flip != PREAMBLE[i] for i in range(8)):
                continue
            words = [b ^ flip for b in bits[start : start + 2 * WORD]]
            first = decode_word(words[:WORD], (0, 0))
            second = decode_word(words[WORD:], words[WORD - 2 : WORD])
            if first is None or second is None:
                continue
            count = int("".join(map(str, second[:17])), 2)
            return start, (count - 1) * SUBFRAME_SECONDS
    return None
