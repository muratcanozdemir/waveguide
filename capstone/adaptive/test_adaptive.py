import numpy as np
import pytest
from stage13_information_theory.signals import ergodic_capacity_rayleigh

from adaptive import TABLE, coding, simulate
from adaptive.__main__ import main
from adaptive.link import SLOT, block_error_rate, choose


def rng():
    return np.random.default_rng(4)


@pytest.mark.parametrize("scheme", TABLE, ids=lambda s: f"{s.bits_per_symbol}-{s.rate}")
def test_a_scheme_fills_one_slot_and_keeps_its_rate(scheme):
    order = coding.ring(scheme.rate, scheme.coded)
    assert sorted(order) == list(range(scheme.coded))
    assert scheme.sent == SLOT * scheme.bits_per_symbol
    top, bottom = map(int, scheme.rate.split("/"))
    assert (scheme.block + 2) * bottom == scheme.sent * top
    keep = np.resize(coding.PATTERNS[scheme.rate], scheme.coded)
    assert keep.sum() == scheme.sent  # the first transmission is exactly the punctured code


@pytest.mark.parametrize("scheme", TABLE, ids=lambda s: f"{s.bits_per_symbol}-{s.rate}")
def test_the_table_thresholds_are_where_one_block_in_ten_fails(scheme):
    assert 0.02 < block_error_rate(scheme, scheme.needs_db, rng(), blocks=150) < 0.25


def test_faster_schemes_need_more_signal():
    assert [s.needs_db for s in TABLE] == sorted(s.needs_db for s in TABLE)
    assert [s.efficiency for s in TABLE] == sorted(s.efficiency for s in TABLE)


def test_the_choice_follows_the_report():
    assert choose(-20) == TABLE[0]
    assert choose(100) == TABLE[-1]
    assert choose(10) == TABLE[3]


def test_a_good_channel_needs_one_transmission():
    got = simulate(30, rng(), blocks=40, fading=False)
    assert got.first_failures == 0 and got.loss_rate == 0
    assert got.transmissions == got.blocks == 40
    assert got.throughput == pytest.approx(TABLE[-1].efficiency, rel=0.05)


def test_combining_retransmissions_rescues_a_scheme_that_is_too_fast():
    def run(harq):
        return simulate(6, rng(), blocks=100, fixed=TABLE[4], fading=False, harq=harq)

    none, chase, incremental = run("none"), run("chase"), run("incremental")
    assert none.loss_rate > 0.95
    assert chase.loss_rate < 0.6
    assert incremental.loss_rate < 0.1
    assert incremental.throughput > chase.throughput > none.throughput


@pytest.mark.parametrize("snr", [5, 15])
def test_adapting_beats_any_one_scheme(snr):
    adaptive = simulate(snr, rng(), blocks=600)
    for scheme in (TABLE[1], TABLE[3], TABLE[5]):
        assert adaptive.throughput > simulate(snr, rng(), blocks=600, fixed=scheme).throughput
    assert adaptive.throughput < float(ergodic_capacity_rayleigh(10 ** (snr / 10)))
    assert len(adaptive.schemes) > 3


def test_the_outer_loop_corrects_a_report_that_is_too_hopeful():
    def run(step):
        return simulate(15, rng(), blocks=800, report_error_db=4, step_db=step)

    blind, corrected = run(0.0), run(0.5)
    assert blind.first_error_rate > 0.35
    assert corrected.first_error_rate == pytest.approx(0.1, abs=0.04)
    assert corrected.throughput > blind.throughput


def test_unknown_harq_is_refused():
    with pytest.raises(ValueError, match="unknown harq"):
        simulate(10, rng(), blocks=1, harq="magic")


def test_command_prints_every_table(capsys):
    main(["--blocks", "3"])
    out = capsys.readouterr().out
    for heading in ("Rayleigh fading", "HARQ without fading", "report that is wrong", "Doppler"):
        assert heading in out
