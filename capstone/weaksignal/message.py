"""From a short text to the 79 tones that carry it, and back.

The shape is FT8's: 77 message bits, a 14-bit check, a (174, 91) code, three bits to a tone
and three Costas arrays to find it by. The packing of the text and the code's matrix are this
project's own, so it cannot talk to real FT8 stations.
"""

from __future__ import annotations

import numpy as np

from weaksignal import code

ALPHABET = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ+-./?"
LENGTH = 13  # characters
MESSAGE_BITS = 77
CHECK = 0x2757  # the polynomial of the 14-bit check
CHECK_BITS = 14
COSTAS = (3, 1, 4, 0, 6, 5, 2)  # every shift of it matches it in at most one place
GRAY = (0, 1, 3, 2, 5, 6, 4, 7)  # neighbouring tones differ in one bit
SYNC_AT = (0, 36, 72)  # where the three arrays begin
SYMBOLS = 79
DATA_AT = tuple(i for i in range(SYMBOLS) if not any(s <= i < s + 7 for s in SYNC_AT))


def check(bits):
    """The remainder of the bits, followed by zeros, divided by the polynomial."""
    register = 0
    for bit in np.asarray(bits).tolist():
        top = (register >> (CHECK_BITS - 1)) ^ bit
        register = ((register << 1) & ((1 << CHECK_BITS) - 1)) ^ (CHECK if top else 0)
    return np.array([(register >> i) & 1 for i in range(CHECK_BITS - 1, -1, -1)])


def clean(text: str) -> str:
    """The text as it can be sent: capitals, known characters, at most 13 of them."""
    return "".join(c for c in str(text).upper() if c in ALPHABET)[:LENGTH].rstrip()


def pack(text: str):
    """13 characters of 42 as one number, in 77 bits."""
    value = 0
    for c in clean(text).ljust(LENGTH):
        value = value * len(ALPHABET) + ALPHABET.index(c)
    return np.array([(value >> i) & 1 for i in range(MESSAGE_BITS - 1, -1, -1)])


def unpack(bits):
    """The text, or None when the bits are no text's."""
    value = int("".join(str(int(b)) for b in bits), 2)
    if value >= len(ALPHABET) ** LENGTH:
        return None
    characters = []
    for _ in range(LENGTH):
        value, c = divmod(value, len(ALPHABET))
        characters.append(ALPHABET[c])
    return "".join(reversed(characters)).rstrip()


# ANCHOR: tones
def tones(text: str):
    """The 79 tone numbers, 0 to 7, of a message."""
    message = pack(text)
    word = code.encode(np.concatenate([message, check(message)]))
    symbols = np.zeros(SYMBOLS, int)
    for start in SYNC_AT:
        symbols[start : start + 7] = COSTAS
    threes = word.reshape(-1, 3) @ (4, 2, 1)
    symbols[list(DATA_AT)] = np.array(GRAY)[threes]
    return symbols


# ANCHOR_END: tones
