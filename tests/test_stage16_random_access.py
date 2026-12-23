import numpy as np
import pytest
from stage16_random_access.signals import (
    Wifi,
    aloha_throughput,
    attempt_probability,
    csma_throughput,
    dcf_throughput,
    simulate_aloha,
    simulate_dcf,
)


def rng():
    return np.random.default_rng(16)


@pytest.mark.parametrize("slotted, best_load, best", [(False, 0.5, 0.184), (True, 1.0, 0.368)])
def test_aloha_peaks_where_it_should(slotted, best_load, best):
    loads = np.linspace(0.01, 3, 3000)
    got = aloha_throughput(loads, slotted)
    assert got.max() == pytest.approx(best, abs=1e-3)
    assert loads[got.argmax()] == pytest.approx(best_load, abs=2e-3)


@pytest.mark.parametrize("slotted", [False, True])
@pytest.mark.parametrize("load", [0.2, 1.0, 2.0])
def test_simulated_aloha_matches_the_formula(load, slotted):
    measured = simulate_aloha(load, 200_000, rng(), slotted)
    assert measured == pytest.approx(float(aloha_throughput(load, slotted)), rel=0.03)


@pytest.mark.parametrize("slotted", [False, True])
def test_listening_first_helps_only_if_the_delay_is_short(slotted):
    loads = np.logspace(-2, 3, 500)
    near, far = (csma_throughput(loads, a, slotted).max() for a in (0.01, 1.0))
    assert near > 0.8 > aloha_throughput(loads, slotted).max() > far


@pytest.mark.parametrize("n", [1, 5, 20])
def test_the_model_solves_its_own_equations(n):
    tau, p = attempt_probability(n)
    assert p == pytest.approx(1 - (1 - tau) ** (n - 1), abs=1e-9)


def test_a_lone_station_waits_half_its_window():
    assert attempt_probability(1) == pytest.approx((2 / 33, 0), abs=1e-12)


@pytest.mark.parametrize("rts_cts", [False, True])
@pytest.mark.parametrize("n", [2, 10, 50])
def test_the_backoff_behaves_as_bianchi_says(n, rts_cts):
    throughput, collided = simulate_dcf(n, rng(), rts_cts=rts_cts)
    assert throughput == pytest.approx(dcf_throughput(n, rts_cts=rts_cts), rel=0.02)
    assert collided == pytest.approx(attempt_probability(n)[1], abs=0.02)


def test_rts_and_cts_pay_off_in_a_crowd():
    assert dcf_throughput(2, rts_cts=True) < dcf_throughput(2)
    assert dcf_throughput(50, rts_cts=True) > dcf_throughput(50) + 0.15


def test_a_wider_window_suits_a_crowd():
    assert dcf_throughput(50, Wifi(window=128)) > dcf_throughput(50, Wifi(window=16))
    assert dcf_throughput(2, Wifi(window=128)) < dcf_throughput(2, Wifi(window=16))
