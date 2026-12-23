import zlib

import numpy as np
import pytest
from stage15_link_reliability.signals import (
    CRC8,
    CRC16,
    CRC32,
    arq_efficiency,
    crc,
    crc_append,
    crc_ok,
    frame_error_rate,
    simulate_arq,
)


def bits_of(data: bytes):
    return np.unpackbits(np.frombuffer(data, np.uint8))


def test_crc_matches_published_check_values():
    # The CRC catalogue's check string, for the variants with zero start and no reversal.
    message = bits_of(b"123456789")
    assert int("".join(map(str, crc(message, CRC16))), 2) == 0x31C3  # CRC-16/XMODEM
    assert int("".join(map(str, crc(message, CRC8))), 2) == 0xF4  # CRC-8/SMBUS


def test_crc32_polynomial_is_the_one_in_zlib():
    reverse = lambda v: int(f"{v:032b}"[::-1], 2)
    assert reverse(CRC32[1]) == 0xEDB88320  # the reversed form that zlib uses
    assert zlib.crc32(b"123456789") == 0xCBF43926


@pytest.mark.parametrize("polynomial", [CRC8, CRC16, CRC32])
def test_every_burst_no_longer_than_the_crc_is_caught(polynomial):
    rng = np.random.default_rng(0)
    width = polynomial[0]
    frame = crc_append(rng.integers(0, 2, 100), polynomial)
    assert crc_ok(frame, polynomial)
    for _ in range(300):
        length = int(rng.integers(1, width + 1))
        start = int(rng.integers(0, len(frame) - length))
        error = np.zeros(len(frame), int)
        error[start : start + length] = rng.integers(0, 2, length)
        error[start] = 1
        assert not crc_ok(frame ^ error, polynomial)


@pytest.mark.parametrize("scheme", ["stop-and-wait", "go-back-n", "selective-repeat"])
def test_arq_simulation_matches_theory(scheme):
    got = simulate_arq(scheme, 0.1, 5, 200_000, np.random.default_rng(1))
    assert got == pytest.approx(arq_efficiency(scheme, 0.1, 5, window=11), rel=0.02)


def test_arq_with_a_small_window():
    assert arq_efficiency("go-back-n", 0, 5, window=1) == arq_efficiency("stop-and-wait", 0, 5)
    assert arq_efficiency("selective-repeat", 0, 5, window=1) == pytest.approx(1 / 11)
    with pytest.raises(ValueError):
        arq_efficiency("hope", 0.1, 1)
    with pytest.raises(ValueError):
        simulate_arq("hope", 0.1, 1, 10, np.random.default_rng(0))


def test_frame_error_rate():
    assert frame_error_rate(1e-3, 1000) == pytest.approx(1 - 0.999**1000)
