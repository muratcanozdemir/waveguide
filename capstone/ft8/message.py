"""What the 77 bits say. The layouts are those of Franke, Somerville and Taylor, "The FT4 and
FT8 communication protocols", QEX, 2020.

A callsign that does not fit is sent as a hash of it. A receiver that has heard the call in
full can put the name back, and otherwise shows <...>.
"""

from __future__ import annotations

import numpy as np

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
FULL = " " + DIGITS + LETTERS + "+-./?"  # free text
CALL = " " + DIGITS + LETTERS + "/"  # callsigns that do not fit the usual shape
# The six places of a usual callsign.
SHAPE = (" " + DIGITS + LETTERS, DIGITS + LETTERS, DIGITS, " " + LETTERS, " " + LETTERS, " " + LETTERS)
TOKENS = 2_063_592  # values of a callsign field below this are words such as CQ
HASHES = 1 << 22
GRIDS = 32_400


def number(bits) -> int:
    value = 0
    for bit in bits:
        value = value << 1 | int(bit)
    return value


def to_bits(value: int, length: int) -> list[int]:
    return [value >> i & 1 for i in range(length - 1, -1, -1)]


def hash22(call: str) -> int:
    value = 0
    for letter in call.ljust(11):
        value = value * 38 + CALL.index(letter)
    return (47_055_833_459 * value & (1 << 64) - 1) >> 42


class Heard:
    """The callsigns received in full, to be recognised by their hashes later."""

    def __init__(self):
        self.calls: dict[int, str] = {}

    def add(self, call: str):
        h = hash22(call)
        self.calls[h] = call

    def find(self, value: int, width: int) -> str:
        for h, call in self.calls.items():
            if h >> (22 - width) == value:
                return f"<{call}>"
        return "<...>"


def _letters(value: int, alphabets) -> str:
    out = []
    for alphabet in reversed(alphabets):
        value, digit = divmod(value, len(alphabet))
        out.append(alphabet[digit])
    return "".join(reversed(out))


# ANCHOR: call
def unpack_call(value: int, heard: Heard) -> str | None:
    """28 bits: a word, a hash, or a callsign of the usual shape in a mixed base."""
    if value < 3:
        return ("DE", "QRZ", "CQ")[value]
    if value < 1003:
        return f"CQ {value - 3:03d}"
    if value < 532_444:
        return f"CQ {_letters(value - 1003, [' ' + LETTERS] * 4).strip()}"
    if value < TOKENS:
        return None
    value -= TOKENS
    if value < HASHES:
        return heard.find(value, 22)
    call = _letters(value - HASHES, SHAPE).strip()
    return call if len(call) >= 3 else None


def pack_call(call: str) -> int:
    if call in ("DE", "QRZ", "CQ"):
        return ("DE", "QRZ", "CQ").index(call)
    # The digit is always third: a call with a one-letter prefix starts with a space.
    six = (call if len(call) > 2 and call[2] in DIGITS else " " + call).ljust(6)
    if len(six) != 6 or any(c not in a for c, a in zip(six, SHAPE, strict=True)):
        raise ValueError(f"{call!r} is not a callsign of the usual shape")
    value = 0
    for letter, alphabet in zip(six, SHAPE, strict=True):
        value = value * len(alphabet) + alphabet.index(letter)
    return TOKENS + HASHES + value


# ANCHOR_END: call


def _report(value: int) -> str:
    return f"{'+' if value >= 0 else '-'}{abs(value):02d}"


def _last_field(value: int, roger: int) -> str:
    """15 bits: a grid square, a signal report or a closing word."""
    if value < GRIDS:
        field, rest = divmod(value, 1800)
        second, rest = divmod(rest, 100)
        square = f"{'ABCDEFGHIJKLMNOPQR'[field]}{'ABCDEFGHIJKLMNOPQR'[second]}{rest:02d}"
        return ("R " if roger else "") + square
    value -= GRIDS
    if value <= 4:
        return ("", "", "RRR", "RR73", "73")[value]
    return ("R" if roger else "") + _report(value - 35)


# ANCHOR: standard
def _standard(bits, kind: int, heard: Heard) -> str | None:
    """Types 1 and 2: two callsigns and a grid square or report."""
    calls = []
    for start in (0, 29):
        value = number(bits[start : start + 28])
        call = unpack_call(value, heard)
        if call is None:
            return None
        if value >= TOKENS + HASHES:
            heard.add(call)
            if bits[start + 28]:
                call += "/R" if kind == 1 else "/P"
        calls.append(call)
    last = _last_field(number(bits[59:74]), bits[58])
    return " ".join(part for part in (*calls, last) if part)


# ANCHOR_END: standard


def _other_call(bits, heard: Heard) -> str:
    """Type 4: one call in full, up to 11 characters, and the other as a hash."""
    full = _letters(number(bits[12:70]), [CALL] * 11).strip()
    hashed = heard.find(number(bits[:12]), 12)
    heard.add(full)
    flipped, last, cq = bits[70], number(bits[71:73]), bits[73]
    if cq:
        return f"CQ {full}"
    first, second = (full, hashed) if flipped else (hashed, full)
    return " ".join(part for part in (first, second, ("", "RRR", "RR73", "73")[last]) if part)


def unpack(payload, heard: Heard | None = None) -> str | None:
    """The message in words, or None if it is of a type not read here."""
    heard = heard if heard is not None else Heard()
    bits = [int(b) for b in payload]
    kind = number(bits[74:77])
    if kind in (1, 2):
        return _standard(bits, kind, heard)
    if kind == 4:
        return _other_call(bits, heard)
    if kind == 0:
        sub, value = number(bits[71:74]), number(bits[:71])
        if sub == 0:
            text = []
            for _ in range(13):
                value, digit = divmod(value, len(FULL))
                text.append(FULL[digit])
            return "".join(reversed(text)).strip() or None
        if sub == 5:
            return f"{value:018X}"
    return None


def pack(text: str):
    """A message of type 1, "CQ CALL GRID" or "CALL CALL REPORT", or up to 13 characters free."""
    words = text.split()
    try:
        if len(words) not in (2, 3):
            raise ValueError
        first, second = (pack_call(w) for w in words[:2])
        last, roger = GRIDS + 1, 0
        if len(words) == 3:
            last, roger = _pack_last(words[2])
        return np.array(
            to_bits(first, 28) + [0] + to_bits(second, 28) + [0, roger] + to_bits(last, 15) + [0, 0, 1]
        )
    except ValueError:
        pass
    if len(text) > 13 or any(c not in FULL for c in text):
        raise ValueError(f"{text!r} does not fit a message")
    value = 0
    for letter in text.rjust(13):
        value = value * len(FULL) + FULL.index(letter)
    return np.array(to_bits(value, 71) + [0] * 6)


def _pack_last(word: str) -> tuple[int, int]:
    # RR73 has a code of its own, but is sent as the grid square it also spells, in the far
    # north Pacific, and that is what stations on the air expect.
    if word in ("RRR", "73"):
        return GRIDS + (2 if word == "RRR" else 4), 0
    if len(word) == 4 and word[0] in LETTERS[:18] and word[1] in LETTERS[:18] and word[2:].isdigit():
        return LETTERS.index(word[0]) * 1800 + LETTERS.index(word[1]) * 100 + int(word[2:]), 0
    roger = int(word.startswith("R"))
    report = int(word[roger:])
    if word[roger] not in "+-" or not -30 <= report <= 49:
        raise ValueError(f"{word!r} is not a report")
    return GRIDS + 35 + report, roger
