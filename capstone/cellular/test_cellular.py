import numpy as np
import pytest
from stage16_mimo_cellular.signals import downlink_sir_db, erlang_b

from cellular import Layout
from cellular.__main__ import main
from cellular.calls import simulate_calls
from cellular.radio import drop_users, received_db, sinr_db, walk

CORNER = 0.999 * np.exp(1j * np.pi / 6)


def rng():
    return np.random.default_rng(8)


@pytest.mark.parametrize("reuse", [1, 3, 4, 7])
def test_the_pattern_holds_all_round_the_surface(reuse):
    layout = Layout(reuse)
    apart = layout.distance(layout.centres)
    for cell in range(layout.cells):
        others = np.arange(layout.cells) != cell
        same = others & (layout.group == layout.group[cell])
        # The nearest cells of the same group are a reuse distance away, sqrt(3 N).
        assert apart[cell][same].min() == pytest.approx(np.sqrt(3 * reuse))
        assert np.sum(np.isclose(apart[cell][same], np.sqrt(3 * reuse))) == 6
    assert np.bincount(layout.group).tolist() == [layout.cells // reuse] * reuse


def test_every_cell_has_the_same_neighbourhood():
    for reuse, expected in ((1, 6), (3, 6), (7, 18)):
        assert {len(v) for v in Layout(reuse).neighbours().values()} == {expected}


def test_points_are_never_far_from_a_station():
    layout = Layout()
    nearest = layout.distance(layout.random_points(5000, rng())).min(axis=1)
    assert nearest.max() <= 1 + 1e-9


@pytest.mark.parametrize("bad", [dict(reuse=2), dict(reuse=3, side=4), dict(reuse=7, side=6)], ids=str)
def test_a_pattern_that_cannot_tile_is_refused(bad):
    with pytest.raises(ValueError):
        Layout(**bad)


@pytest.mark.parametrize("reuse, i, j", [(3, 1, 1), (4, 2, 0), (7, 2, 1)])
def test_interference_is_near_the_first_ring_formula(reuse, i, j):
    layout = Layout(reuse)
    sinr = sinr_db(layout, received_db(layout, np.array([CORNER])))[1][0]
    ring = downlink_sir_db(CORNER, i, j)
    # Farther rings and noise only take away from it.
    assert ring - 2.5 < sinr < ring


def test_a_larger_reuse_improves_the_weakest_users():
    worst = [np.percentile(drop_users(Layout(n), 4000, rng())[1], 5) for n in (1, 3, 4, 7)]
    assert worst == sorted(worst)


def test_hysteresis_trades_handoffs_for_signal():
    got = walk(Layout(), rng(), (0, 4, 10), walkers=30, steps=300)
    rates, back, lost = zip(*(got[h] for h in (0, 4, 10)), strict=True)
    assert rates[0] > rates[1] > rates[2]
    assert back[0] > back[1] > back[2]
    assert lost[0] == pytest.approx(0) and lost[0] < lost[1] < lost[2]


@pytest.mark.parametrize("load", [6, 10])
def test_fixed_assignment_blocks_as_erlang_b_says(load):
    got = simulate_calls(Layout(7), load, 70, rng(), arrivals=60_000)
    assert got.blocking == pytest.approx(erlang_b(load, 10), rel=0.08)


def test_dynamic_assignment_follows_the_traffic():
    layout = Layout(7)
    hot = np.where(layout.group == 0, 16.0, 4.0)
    fixed, dynamic = (
        simulate_calls(layout, hot, 70, rng(), scheme, arrivals=30_000).blocking
        for scheme in ("fixed", "dynamic")
    )
    assert dynamic < fixed / 4


def test_dynamic_assignment_loses_when_every_cell_is_full():
    fixed, dynamic = (
        simulate_calls(Layout(7), 10, 70, rng(), scheme, arrivals=30_000).blocking
        for scheme in ("fixed", "dynamic")
    )
    assert dynamic > fixed


@pytest.mark.parametrize("scheme", ["fixed", "dynamic"])
def test_guard_channels_save_calls_at_the_cost_of_new_ones(scheme):
    def run(guard):
        return simulate_calls(Layout(7), 6, 70, rng(), scheme, arrivals=30_000, move_rate=1.0, guard=guard)

    none, two = run(0), run(2)
    assert two.dropping < none.dropping / 2
    assert two.blocking > none.blocking


def test_unknown_scheme_is_refused():
    with pytest.raises(ValueError, match="unknown scheme"):
        simulate_calls(Layout(7), 1, 70, rng(), "magic")


def test_users_are_printed_one_cell_to_a_line(capsys):
    main(["users", "--per-cell", "3", "--reuse", "3"])
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 36
    assert sum(len(line.split()) for line in lines) == 108


def test_command_prints_every_table(capsys):
    main(["--arrivals", "200", "--users", "200", "--walkers", "2"])
    out = capsys.readouterr().out
    for heading in ("Downlink SINR", "Moving users", "Blocking with", "One cell in seven", "Calls that move"):
        assert heading in out
