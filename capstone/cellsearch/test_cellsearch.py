import numpy as np
import pytest

from cellsearch import access, message
from cellsearch.block import SYMBOL, Cell, grid, places, samples_to_grid, symbols_to_samples
from cellsearch.message import Mib
from cellsearch.search import air, cancel, primary_search, search
from cellsearch.sequences import all_sss, gold, pss, zadoff_chu


def test_the_primary_signals_are_one_m_sequence_shifted():
    x = pss(0)
    assert x @ x == 127
    for k in (1, 2):
        assert np.array_equal(pss(k), np.roll(x, -43 * k))
        assert x @ pss(k) == -1


def test_all_1008_cells_have_their_own_pair_of_signals():
    table = np.concatenate([all_sss(k) for k in range(3)])
    assert len({row.tobytes() for row in table}) == 1008
    # Of one primary signal, two secondary ones hardly agree.
    cross = all_sss(0) @ all_sss(0).T
    assert np.abs(cross - np.diag(np.diag(cross))).max() < 40


def test_the_scrambling_bits_are_balanced():
    bits = gold(12345, 4000)
    assert 0.47 < bits.mean() < 0.53


def test_zadoff_chu_shifts_do_not_correlate():
    z = zadoff_chu(3, 839)
    assert np.allclose(np.abs(z), 1)
    assert abs(np.vdot(z, np.roll(z, 57))) < 1e-8


def test_the_block_has_the_standards_shape():
    data, pilots = places(5)
    assert len(data[0]) == 432 and len(pilots[0]) == 144
    assert set(pilots[1] % 4) == {1}
    values = grid(Cell(5))
    assert not values[0, :56].any() and not values[2, 48:56].any()


def test_the_grid_survives_the_ofdm():
    values = grid(Cell(100))
    np.testing.assert_allclose(samples_to_grid(symbols_to_samples(values), 0), values, atol=1e-12)


def test_the_message_and_its_code():
    mib = Mib(frame=1023, subcarrier_offset=11, sib1=201, barred=True)
    assert len(message.to_bits(mib)) == 32
    assert message.from_bits(message.to_bits(mib)) == mib
    coded = message.encode(mib, 42)
    assert len(coded) == 864
    likelihood = 4.0 * (2 * coded - 1)
    assert message.decode(likelihood, 42) == mib
    assert message.decode(likelihood, 43) is None


@pytest.mark.parametrize("seed", range(5))
def test_a_cell_is_found_whatever_its_time_and_carrier(seed):
    rng = np.random.default_rng(seed)
    cell = Cell(int(rng.integers(1008)), int(rng.integers(8)), Mib(frame=int(rng.integers(1024))))
    start = int(rng.integers(100, 8000))
    offset = float(rng.uniform(-17e3, 17e3))
    found, _ = search(air([(cell, start, 0)], 3, rng, offset))
    assert [f.cell for f in found] == [cell]
    assert abs(found[0].start - start) <= 2
    assert found[0].offset == pytest.approx(offset, abs=600)


def test_two_cells_and_echoes():
    rng = np.random.default_rng(0)
    cells = [(Cell(10), 600, 0), (Cell(700, 5), 4000, -6)]
    found, _ = search(air(cells, 10, rng, 3000, (1, 0, 0.4j)))
    assert [f.cell.identity for f in found] == [10, 700]


@pytest.mark.parametrize("later", [0, 130, 600])
def test_a_weaker_cell_underneath_is_found_after_cancelling(later):
    rng = np.random.default_rng(0)
    cells = [(Cell(10), 600, 0), (Cell(700, 5), 600 + later, -10)]
    samples = air(cells, 10, rng, 3000, (1, 0, 0.4j))
    assert [f.cell.identity for f in search(samples, cancelling=False)[0]] == [10]
    assert [f.cell for f in search(samples)[0]] == [cell for cell, _, _ in cells]


def test_cancelling_a_cell_leaves_little_but_noise():
    rng = np.random.default_rng(0)
    samples = air([(Cell(10), 600, 0)], 10, rng, 3000, (1, 0, 0.4j))
    found, _ = search(samples, 1)
    block = slice(600, 600 + 4 * SYMBOL)
    left = np.mean(np.abs(cancel(samples, found[0])[block]) ** 2)
    assert left == pytest.approx(10 ** (-10 / 10), rel=0.15)


def test_noise_alone_holds_no_cell():
    for seed in range(5):
        assert not primary_search(air([], 0, np.random.default_rng(seed)))[0]


def test_each_preamble_is_told_apart_and_placed():
    rng = np.random.default_rng(0)
    for preamble, distance in ((0, 0.0), (6, 16_000.0), (7, 3000.0), (63, 9000.0)):
        heard = access.detect(access.receive([(preamble, distance, 1.0)], 10, rng))
        assert [h.preamble for h in heard] == [preamble]
        assert heard[0].distance_m == pytest.approx(distance, abs=80)


def test_two_phones_at_once():
    rng = np.random.default_rng(0)
    heard = access.detect(access.receive([(3, 1000.0, 1.0), (4, 8000.0, 0.5j)], -5, rng))
    assert [h.preamble for h in heard] == [3, 4]


def test_the_advance_is_in_the_standards_steps():
    assert access.STEP == pytest.approx(0.52e-6, rel=0.01)
    assert access.Heard(0, 100 * access.STEP, 20).advance == 100
    assert access.max_range() == pytest.approx(17_000, rel=0.01)
    assert access.collision_chance(1) == 0 and access.collision_chance(2) == pytest.approx(1 / 64)
