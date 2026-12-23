"""The turbo code of 3G and 4G: two small convolutional codes that correct each other.

The encoders are the 8-state ones of LTE, and the interleaver is its quadratic permutation
for 512 bits (3GPP TS 36.212). Half the parity bits are left out to make the rate one half.

Likelihoods are log ratios, positive for a 1, as in Stage 14.
"""

from __future__ import annotations

import numpy as np

K = 512
F1, F2 = 31, 64  # the interleaver's two numbers for this length
TAIL = 3  # steps that bring an encoder back to its first state
LENGTH = 2 * K + 4 * TAIL
SCALE = 0.7  # max-log overstates what it knows: shrink what is passed on

ORDER = (F1 * np.arange(K) + F2 * np.arange(K) ** 2) % K


# ANCHOR: trellis
def step(state: int, bit: int) -> tuple[int, int]:
    """One step of the recursive encoder: feedback 1+D^2+D^3, parity 1+D+D^3.

    Returns the next state and the parity bit. The state holds the last three values fed in,
    newest in the highest place.
    """
    one, two, three = state >> 2 & 1, state >> 1 & 1, state & 1
    fed = bit ^ two ^ three
    return fed << 2 | state >> 1, fed ^ one ^ three


def constituent(bits):
    """Parity of one encoder, then the three tail bits and their parity."""
    state, parity, tail, tail_parity = 0, [], [], []
    for bit in bits:
        state, p = step(state, int(bit))
        parity.append(p)
    for _ in range(TAIL):
        bit = (state >> 1 ^ state) & 1  # the bit that feeds a 0 in
        state, p = step(state, bit)
        tail.append(bit)
        tail_parity.append(p)
    return np.array(parity), tail, tail_parity


# ANCHOR_END: trellis


# ANCHOR: encode
def encode(bits):
    """The bits, the two encoders' parity bits taken in turn, and both tails."""
    bits = np.asarray(bits, int)
    first, tail1, check1 = constituent(bits)
    second, tail2, check2 = constituent(bits[ORDER])
    parity = np.where(np.arange(K) % 2 == 0, first, second)
    return np.concatenate([bits, parity, tail1, check1, tail2, check2])


# ANCHOR_END: encode


def _tables():
    """For each state, where it goes and came from, and each branch's two bits as 2u + p."""
    nexts = np.array([[step(s, u)[0] for u in (0, 1)] for s in range(8)])
    labels = np.array([[2 * u + step(s, u)[1] for u in (0, 1)] for s in range(8)])
    before = [[(s, labels[s, u]) for s in range(8) for u in (0, 1) if nexts[s, u] == t] for t in range(8)]
    came = np.array([[s for s, _ in two] for two in before])
    carried = np.array([[label for _, label in two] for two in before])
    return nexts, labels, came, carried


NEXT, LABEL, CAME, CARRIED = _tables()


# ANCHOR: bcjr
def decode_constituent(systematic, parity, prior):
    """The likelihood of every bit, given the whole block (BCJR, taking the best path only).

    Forwards, how good the best way into each state is; backwards, how good the best way
    on from it. A bit's likelihood is the best path through a 1 less the best through a 0.
    """
    length = len(systematic)
    bit = systematic + np.concatenate([prior, np.zeros(length - len(prior))])
    # What each pair (u, p) earns at each step.
    gains = 0.5 * np.stack([-bit - parity, -bit + parity, bit - parity, bit + parity], axis=1)
    forward = np.full((length + 1, 8), -1e9)
    backward = np.full((length + 1, 8), -1e9)
    forward[0, 0] = backward[length, 0] = 0.0
    for k in range(length):
        forward[k + 1] = (forward[k][CAME] + gains[k][CARRIED]).max(axis=1)
    for k in range(length - 1, -1, -1):
        backward[k] = (gains[k][LABEL] + backward[k + 1][NEXT]).max(axis=1)
    through = forward[:-1, :, None] + gains[:, LABEL] + backward[1:][:, NEXT]
    return through[:, :, 1].max(axis=1) - through[:, :, 0].max(axis=1)


# ANCHOR_END: bcjr


# ANCHOR: decode
def decode(likelihood, iterations: int = 8):
    """Each decoder tells the other what it worked out that the other did not already know.

    Returns the bits, and after each round the number that changed.
    """
    likelihood = np.asarray(likelihood, float)
    systematic = likelihood[:K]
    parity = likelihood[K : 2 * K]
    tails = likelihood[2 * K :].reshape(4, TAIL)
    even = np.arange(K) % 2 == 0
    # A parity bit that was not sent has likelihood 0: it says nothing.
    first, second = np.where(even, parity, 0), np.where(even, 0, parity)
    inputs = [
        (np.concatenate([systematic, tails[0]]), np.concatenate([first, tails[1]])),
        (np.concatenate([systematic[ORDER], tails[2]]), np.concatenate([second, tails[3]])),
    ]
    prior = np.zeros(K)
    bits = (systematic > 0).astype(int)
    changes = []
    for _ in range(iterations):
        out = decode_constituent(*inputs[0], prior)[:K]
        new = SCALE * (out - systematic - prior)  # only what is new goes across
        prior2 = new[ORDER]
        out2 = decode_constituent(*inputs[1], prior2)[:K]
        prior = np.empty(K)
        prior[ORDER] = SCALE * (out2 - systematic[ORDER] - prior2)
        total = np.empty(K)
        total[ORDER] = out2
        decided = (total > 0).astype(int)
        changes.append(int(np.sum(decided != bits)))
        bits = decided
        if not changes[-1]:
            break
    return bits, changes


# ANCHOR_END: decode
