"""The Radio Data System: the bits that carry a station's name (IEC 62106).

A group is four blocks of 16 data bits and 10 check bits. Each block's check bits are offset
by a word of its own, so that a receiver finds where the blocks begin from the bits alone.
"""

from __future__ import annotations

import numpy as np

POLYNOMIAL = 0x5B9  # x^10 + x^8 + x^7 + x^5 + x^4 + x^3 + 1
OFFSETS = (0x0FC, 0x198, 0x168, 0x1B4)  # blocks A, B, C and D
BLOCK = 26
GROUP = 4 * BLOCK
NAME = 8  # characters in a station's name, sent two to a group


# ANCHOR: blocks
def crc(word: int) -> int:
    """The remainder of a 16-bit word, shifted up 10 places, divided by the polynomial."""
    remainder = word << 10
    for bit in range(25, 9, -1):
        if remainder >> bit & 1:
            remainder ^= POLYNOMIAL << (bit - 10)
    return remainder


def block(word: int, offset: int) -> list[int]:
    bits = word << 10 | (crc(word) ^ offset)
    return [bits >> i & 1 for i in range(BLOCK - 1, -1, -1)]


def encode_name(name: str, pi: int = 0x54A8):
    """The four groups of type 0A that spell out a station's name."""
    text = name.encode("ascii", "replace")[:NAME].ljust(NAME)
    bits: list[int] = []
    for segment in range(NAME // 2):
        words = (pi, segment, 0xE0E0, text[2 * segment] << 8 | text[2 * segment + 1])
        for word, offset in zip(words, OFFSETS, strict=True):
            bits += block(word, offset)
    return np.array(bits)


def _value(bits) -> int:
    value = 0
    for bit in bits:
        value = value << 1 | bit
    return value


def syndrome(received: int, offset: int) -> int:
    """Zero for a block that checks; otherwise it depends only on which bits are wrong."""
    return crc(received >> 10) ^ offset ^ (received & 0x3FF)


def read_groups(bits, repair: int = 0) -> list[tuple[int, int, int, int]]:
    """The groups in a run of bits, as their four data words.

    repair is the longest run of wrong bits that may be put right in a block; 0 takes only
    groups whose four blocks all check.
    """
    bits = [int(b) for b in bits]
    if repair:
        return _repaired_groups(bits, repair)
    groups, at = [], 0
    while at + GROUP <= len(bits):
        words = []
        for k, offset in enumerate(OFFSETS):
            value = _value(bits[at + k * BLOCK : at + (k + 1) * BLOCK])
            if syndrome(value, offset):
                break
            words.append(value >> 10)
        if len(words) == 4:
            groups.append(tuple(words))
            at += GROUP
        else:
            at += 1
    return groups


# ANCHOR_END: blocks


# ANCHOR: repair
def bursts(longest: int) -> dict[int, int]:
    """The wrong bits that each syndrome points to, for runs of up to longest bits."""
    table = {}
    for length in range(1, longest + 1):
        # A run of this length starts and ends with a wrong bit.
        for inside in range(1 << max(length - 2, 0)):
            pattern = 1 if length == 1 else 1 << (length - 1) | inside << 1 | 1
            for shift in range(BLOCK - length + 1):
                table.setdefault(syndrome(pattern << shift, 0), pattern << shift)
    return table


def _repaired_groups(bits, repair: int):
    """Find the blocks' places from those that check, then mend the others.

    Once the places are known, each block is known by its offset word, and its syndrome says
    which few bits would explain it. At least two blocks must check as they are, or a
    stretch of noise would be mended into messages.
    """

    def block_at(at):
        return _value(bits[at : at + BLOCK])

    def clean(start):
        return sum(
            not syndrome(block_at(at + k * BLOCK), offset)
            for at in range(start, len(bits) - GROUP + 1, GROUP)
            for k, offset in enumerate(OFFSETS)
        )

    start = max(range(GROUP), key=clean)
    if clean(start) < 2:
        return []
    table, groups = bursts(repair), []
    for at in range(start, len(bits) - GROUP + 1, GROUP):
        words, mended = [], 0
        for k, offset in enumerate(OFFSETS):
            value = block_at(at + k * BLOCK)
            wrong = syndrome(value, offset)
            if wrong:
                if wrong not in table:
                    break
                value ^= table[wrong]
                mended += 1
            words.append(value >> 10)
        if len(words) == 4:
            groups.append((mended, tuple(words)))
    # The most mended first, so that what needed less mending has the last word.
    return [words for _, words in sorted(groups, key=lambda g: -g[0])]


# ANCHOR_END: repair


def read_name(groups) -> str:
    """The name as far as the groups of type 0 give it, with a dot for each letter not heard."""
    name = ["·"] * NAME
    for _, second, _, fourth in groups:
        if second >> 12 == 0:
            segment = second & 3
            name[2 * segment] = chr(fourth >> 8)
            name[2 * segment + 1] = chr(fourth & 0xFF)
    return "".join(name)


def read_text(groups) -> str:
    """RadioText, the longer message of groups of type 2A: up to 64 characters, four a group.

    A carriage return ends it, and a dot stands for each character not heard.
    """
    text = ["·"] * 64
    last = 0
    for _, second, third, fourth in groups:
        if second >> 11 == 0b00100:  # type 2, version A
            segment = second & 15
            four = (third >> 8, third & 0xFF, fourth >> 8, fourth & 0xFF)
            text[4 * segment : 4 * segment + 4] = map(chr, four)
            last = max(last, 4 * segment + 4)
    return "".join(text[:last]).split("\r")[0].rstrip()
