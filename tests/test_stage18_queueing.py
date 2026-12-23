import numpy as np
import pytest
from stage18_queueing.signals import (
    mg1_waiting,
    mm1,
    mm1k_loss,
    mm1k_probabilities,
    poisson_arrivals,
    simulate_queue,
)


@pytest.mark.parametrize("fixed", [False, True])
def test_simulated_waiting_matches_pollaczek_and_khinchine(fixed):
    rng = np.random.default_rng(18)
    arrivals = poisson_arrivals(7.0, 200_000, rng)
    work = np.full(len(arrivals), 0.1) if fixed else rng.exponential(0.1, len(arrivals))
    departures, kept = simulate_queue(arrivals, work)
    assert kept.all()
    waiting = np.mean(departures - arrivals - work)
    assert waiting == pytest.approx(mg1_waiting(7.0, 0.1, 0.0 if fixed else 0.01), rel=0.05)


def test_little_and_the_mm1_formulas_agree():
    q = mm1(8.0, 10.0)
    assert q["number"] == pytest.approx(q["load"] / (1 - q["load"]))
    assert q["waiting"] == pytest.approx(mg1_waiting(8.0, 0.1, 0.01))


def test_a_small_buffer_loses_what_the_formula_says():
    rng = np.random.default_rng(1)
    arrivals = poisson_arrivals(9.0, 200_000, rng)
    _, kept = simulate_queue(arrivals, rng.exponential(0.1, len(arrivals)), places=5)
    assert 1 - kept.mean() == pytest.approx(mm1k_loss(0.9, 5), rel=0.05)
    assert mm1k_probabilities(0.9, 5).sum() == pytest.approx(1)


def test_a_queue_loaded_beyond_one_is_refused():
    with pytest.raises(ValueError):
        mm1(10, 10)
    with pytest.raises(ValueError):
        mg1_waiting(10, 0.2, 0)
