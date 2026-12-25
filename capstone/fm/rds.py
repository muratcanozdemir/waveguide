"""The Radio Data System: the bits that carry a station's name (IEC 62106).

A group is four blocks of 16 data bits and 10 check bits. Each block's check bits are offset
by a word of its own, so that a receiver finds where the blocks begin from the bits alone.
"""

from __future__ import annotations

from itertools import combinations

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


def read_groups(bits) -> list[tuple[int, int, int, int]]:
    """The groups in a run of bits whose four blocks all check, as their four data words."""
    bits = [int(b) for b in bits]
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
WEAK = 8  # how many of a block's most faintly heard levels may be doubted
FLIPS = 3  # and how many of those may be taken as wrong at once
DOUBT = 0.8  # the most strength, in average levels, that may be overruled in a block
MARGIN = 0.6  # by how much the best explanation must beat the next


def differences(levels) -> list[int]:
    """The data bits: a 1 where the level changes."""
    high = np.asarray(levels) > 0
    return (high[1:] ^ high[:-1]).astype(int).tolist()


def mend_block(value: int, offset: int, strength) -> tuple[int, float] | None:
    """A block that checks, and the strength overruled to get it, or None if in doubt.

    strength is how firmly each of the block's 27 levels was heard. A level heard wrongly
    spoils the bit before it and the bit after. Of the ways of taking a few faint levels as
    wrong that make the block check, the one overruling the least strength wins.
    """
    if not syndrome(value, offset):
        return value, 0.0
    faint = np.argsort(strength)[:WEAK].tolist()
    found = []
    for count in range(1, FLIPS + 1):
        for levels in combinations(faint, count):
            wrong = 0
            for level in levels:
                wrong ^= (3 << (BLOCK - level) >> 1) & ((1 << BLOCK) - 1)  # bits level - 1 and level
            if not syndrome(value ^ wrong, offset):
                found.append((float(sum(strength[i] for i in levels)), value ^ wrong))
    found.sort()
    if not found or found[0][0] > DOUBT or (len(found) > 1 and found[1][0] - found[0][0] < MARGIN):
        return None
    return found[0][1], found[0][0]


def mend_groups(levels) -> list[tuple[int, int, int, int]]:
    """The groups in a run of received levels, with faintly heard bits put right.

    The blocks' places are found from those that check as they are. At least two must, or a
    stretch of noise would be mended into messages.
    """
    bits = differences(levels)
    strength = np.abs(levels) / max(np.mean(np.abs(levels)), 1e-12) if len(bits) else []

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
    groups = []
    for at in range(start, len(bits) - GROUP + 1, GROUP):
        words, overruled = [], 0.0
        for k, offset in enumerate(OFFSETS):
            a = at + k * BLOCK
            mended = mend_block(block_at(a), offset, strength[a : a + BLOCK + 1])
            if mended is None:
                break
            words.append(mended[0] >> 10)
            overruled += mended[1]
        if len(words) == 4:
            groups.append((overruled, tuple(words)))
    # The most doubtful first, so that what needed less mending has the last word.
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
