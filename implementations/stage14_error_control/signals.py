"""Stage 14 — error control coding: Hamming, BCH, Reed-Solomon and convolutional codes.

Bits and symbols are integer arrays. Codes are systematic unless said otherwise.
"""

from __future__ import annotations

import numpy as np


def hamming_distance(a, b) -> int:
    """Number of places where two words differ."""
    return int(np.sum(np.asarray(a) != np.asarray(b)))


def minimum_distance(generator) -> int:
    """Of a binary linear code: the smallest weight of a nonzero codeword, by trying them all."""
    generator = np.asarray(generator)
    k = len(generator)
    messages = (np.arange(1, 2**k)[:, None] >> np.arange(k)) & 1
    return int((messages @ generator % 2).sum(axis=1).min())


# Hamming (7,4) code, systematic form G = [I | P], H = [P^T | I].
_P = np.array([[1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
HAMMING_G = np.hstack([np.eye(4, dtype=int), _P])
HAMMING_H = np.hstack([_P.T, np.eye(3, dtype=int)])


def hamming_encode(bits):
    """Bits (length a multiple of 4) to 7-bit codewords."""
    return (np.asarray(bits).reshape(-1, 4) @ HAMMING_G % 2).ravel()


def hamming_decode(coded):
    """Correct up to one error per codeword from the syndrome, and return the data bits."""
    words = np.array(coded).reshape(-1, 7)
    syndromes = words @ HAMMING_H.T % 2
    for i, syndrome in enumerate(syndromes):
        if syndrome.any():
            words[i, np.argmax((HAMMING_H.T == syndrome).all(axis=1))] ^= 1
    return words[:, :4].ravel()


def _data_positions(r: int):
    """Positions 1 ... 2^r - 1 that are not powers of two, which are left to the data."""
    return [p for p in range(1, 2**r) if p & (p - 1)]


def secded_encode(data, r: int = 3):
    """Extended Hamming code (2^r, 2^r - r - 1): one word, its overall parity bit first.

    Bit i sits at position i, and parity bit 2^j covers the positions whose number has bit j set.
    """
    word = np.zeros(2**r, int)
    word[_data_positions(r)] = data
    for j in range(r):
        word[1 << j] = sum(word[p] for p in range(2**r) if p >> j & 1) % 2
    word[0] = word.sum() % 2
    return word


def secded_decode(received):
    """Returns (data, status): 'ok', 'corrected' (one error) or 'detected' (two errors)."""
    word = np.array(received)
    r = len(word).bit_length() - 1
    syndrome = 0
    for position in np.flatnonzero(word):
        syndrome ^= int(position)
    odd = int(word.sum()) % 2
    if odd:
        word[syndrome] ^= 1  # syndrome 0 means the overall parity bit itself
        status = "corrected"
    else:
        status = "detected" if syndrome else "ok"
    return word[_data_positions(r)], status


class Field:
    """The finite field GF(2^m). Elements are integers whose bits are polynomial coefficients."""

    def __init__(self, m: int, primitive: int):
        self.order = 2**m - 1  # number of nonzero elements
        self.exp, self.log = [0] * (2 * self.order), [0] * (self.order + 1)
        x = 1
        for i in range(self.order):
            self.exp[i] = self.exp[i + self.order] = x
            self.log[x] = i
            x <<= 1
            if x > self.order:
                x ^= primitive

    def mul(self, a: int, b: int) -> int:
        return self.exp[self.log[a] + self.log[b]] if a and b else 0

    def div(self, a: int, b: int) -> int:
        if not b:
            raise ZeroDivisionError("division by zero in GF(2^m)")
        return self.exp[self.log[a] - self.log[b] + self.order] if a else 0

    def power(self, i: int) -> int:
        """alpha^i, where alpha is the element x."""
        return self.exp[i % self.order]

    def evaluate(self, coefficients, x: int) -> int:
        """A polynomial at x, coefficients given from the highest degree down."""
        value = 0
        for c in coefficients:
            value = self.mul(value, x) ^ int(c)
        return value

    def poly_mul(self, a, b):
        out = [0] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                out[i + j] ^= self.mul(x, y)
        return out


GF16 = Field(4, 0b10011)  # x^4 + x + 1
GF256 = Field(8, 0b100011101)  # x^8 + x^4 + x^3 + x^2 + 1


def _parity(field: Field, message, generator):
    """Remainder of message(x) x^d divided by a monic generator of degree d."""
    register = [0] * (len(generator) - 1)
    for symbol in message:
        feedback = int(symbol) ^ register[0]
        register = register[1:] + [0]
        register = [r ^ field.mul(feedback, g) for r, g in zip(register, generator[1:], strict=True)]
    return register


def _locate(field: Field, syndromes, erased, n: int):
    """Berlekamp-Massey from the erasure locator, then a search for the roots.

    Returns the error locator (lowest degree first) and the positions in the word.
    """
    locator = [1]
    for position in erased:
        locator = field.poly_mul(locator, [1, field.power(n - 1 - position)])
    previous, length, e = list(locator), len(erased), len(erased)
    for step in range(e + 1, len(syndromes) + 1):
        delta = 0
        for k, c in enumerate(locator[: length + 1]):
            delta ^= field.mul(c, syndromes[step - 1 - k])
        previous = [0] + previous
        if delta:
            size = max(len(locator), len(previous))
            old = locator + [0] * (size - len(locator))
            shifted = previous + [0] * (size - len(previous))
            locator = [a ^ field.mul(delta, b) for a, b in zip(old, shifted, strict=True)]
            if 2 * length <= step + e - 1:
                previous, length = [field.div(a, delta) for a in old], step + e - length
    positions = [i for i in range(n) if field.evaluate(locator[::-1], field.power(-(n - 1 - i))) == 0]
    if len(positions) != length:
        raise ValueError("too many errors to correct")
    return locator, positions


def rs_generator(n_parity: int):
    """(x - alpha)(x - alpha^2) ... (x - alpha^n_parity) over GF(256), highest degree first."""
    generator = [1]
    for i in range(1, n_parity + 1):
        generator = GF256.poly_mul(generator, [1, GF256.power(i)])
    return generator


def rs_encode(message, n_parity: int):
    """Append n_parity check bytes. The whole word may hold at most 255 bytes."""
    message = [int(s) for s in message]
    if len(message) + n_parity > 255:
        raise ValueError("a Reed-Solomon word over GF(256) holds at most 255 bytes")
    return np.array(message + _parity(GF256, message, rs_generator(n_parity)))


def rs_decode(received, n_parity: int, erasures=()):
    """Correct e errors and f erasures if 2e + f <= n_parity, and return the message.

    erasures are the positions known to be unreliable. Raises ValueError if it cannot decode.
    """
    word = [int(s) for s in received]
    n, erasures = len(word), sorted(set(erasures))
    if len(erasures) > n_parity:
        raise ValueError("too many erasures to correct")
    syndromes = [GF256.evaluate(word, GF256.power(j)) for j in range(1, n_parity + 1)]
    if any(syndromes):
        locator, positions = _locate(GF256, syndromes, erasures, n)
        # Forney: the error value is Omega(1/X) / Lambda'(1/X).
        omega = GF256.poly_mul(syndromes, locator)[:n_parity]
        derivative = [c if i % 2 == 0 else 0 for i, c in enumerate(locator[1:])]
        for i in positions:
            x = GF256.power(-(n - 1 - i))
            word[i] ^= GF256.div(GF256.evaluate(omega[::-1], x), GF256.evaluate(derivative[::-1], x))
        if any(GF256.evaluate(word, GF256.power(j)) for j in range(1, n_parity + 1)):
            raise ValueError("too many errors to correct")
    return np.array(word[: n - n_parity])


def bch_generator(t: int):
    """Generator of the binary BCH code of length 15 that corrects t errors, highest degree first."""
    roots = {(i << s) % 15 for i in range(1, 2 * t + 1) for s in range(4)}
    generator = [1]
    for i in sorted(roots):
        generator = GF16.poly_mul(generator, [1, GF16.power(i)])
    return generator  # the roots come in whole conjugate sets, so every coefficient is 0 or 1


def bch_encode(message, t: int = 2):
    """(15, 11), (15, 7) or (15, 5) for t = 1, 2, 3."""
    generator = bch_generator(t)
    message = [int(b) for b in message]
    if len(message) != 16 - len(generator):
        raise ValueError(f"the message must have {16 - len(generator)} bits")
    return np.array(message + _parity(GF16, message, generator))


def bch_decode(received, t: int = 2):
    """Correct up to t bit errors and return the message. Raises ValueError if it cannot."""
    word = [int(b) for b in received]
    syndromes = [GF16.evaluate(word, GF16.power(j)) for j in range(1, 2 * t + 1)]
    if any(syndromes):
        for i in _locate(GF16, syndromes, [], len(word))[1]:
            word[i] ^= 1
    return np.array(word[: 16 - len(bch_generator(t))])


def block_interleave(x, rows: int):
    """Write row by row, read column by column. len(x) must be a multiple of rows."""
    return np.asarray(x).reshape(rows, -1).T.ravel()


def block_deinterleave(x, rows: int):
    return np.asarray(x).reshape(-1, rows).T.ravel()


# Rate 1/2, constraint length 3 convolutional code, generators 7 and 5 (octal).
_GENERATORS = (0b111, 0b101)


def _branch(state: int, bit: int):
    register = (bit << 2) | state
    return register >> 1, tuple(bin(register & g).count("1") % 2 for g in _GENERATORS)


def conv_encode(bits):
    """Encode and append two zero bits that return the encoder to state 0."""
    state, out = 0, []
    for bit in [*bits, 0, 0]:
        state, pair = _branch(state, int(bit))
        out += pair
    return np.array(out)


# Every step of the trellis: (state, bit, next state, output pair), worked out once.
_TRELLIS = [(state, bit, *_branch(state, bit)) for state in range(4) for bit in (0, 1)]


def viterbi_decode(received):
    """Maximum-likelihood decoding. Soft values are positive for a 1 and negative for a 0."""
    # Plain floats: with only four states, NumPy's overhead per step would dominate.
    soft = np.asarray(received, dtype=float).reshape(-1, 2).tolist()
    unreached = float("-inf")
    metric = [0.0, unreached, unreached, unreached]
    history = []
    for a, b in soft:
        # How well this received pair agrees with each pair the encoder can send.
        gain = {(0, 0): -a - b, (0, 1): -a + b, (1, 0): a - b, (1, 1): a + b}
        new, back = [unreached] * 4, [None] * 4
        for state, bit, nxt, out in _TRELLIS:
            m = metric[state] + gain[out]
            if m > new[nxt]:
                new[nxt], back[nxt] = m, (state, bit)
        metric = new
        history.append(back)
    state, bits = 0, []
    for back in reversed(history):
        state, bit = back[state]
        bits.append(bit)
    return np.array(bits[::-1][:-2])
