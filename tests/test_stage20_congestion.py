import numpy as np
import pytest
from stage20_congestion.signals import jain_index, mathis_throughput, reno, share, window_throughput


def test_the_window_limits_until_the_path_is_full():
    assert window_throughput(10, 0.1, 500) == 100
    assert window_throughput(100, 0.1, 500) == 500


def test_additive_increase_multiplicative_decrease_becomes_fair():
    windows = share([1, 40], 50, 200)
    assert jain_index(windows[-60:].mean(axis=0)) > 0.999


@pytest.mark.parametrize("add, cut", [((1, 0), (1, 8)), ((0, 0.1), (0.5, 0))])
def test_the_other_rules_do_not(add, cut):
    windows = share([1, 40], 50, 200, add=add, cut=cut)
    assert jain_index(windows[-60:].mean(axis=0)) < 0.7


def test_renos_window_after_losses():
    got = reno(16, losses=[9], threshold=16)
    assert got[:11] == [1, 2, 4, 8, 16, 17, 18, 19, 20, 21, 10.5]
    assert reno(6, timeouts=[3]) == [1, 2, 4, 8, 1, 2]


def test_renos_mean_rate_follows_the_square_root_law():
    # A loss every 1/p packets, as regular as can be.
    p, window, sent, trips, since = 1e-3, 1.0, 0.0, 0, 0.0
    for _ in range(20_000):
        sent, since, trips = sent + window, since + window, trips + 1
        if since >= 1 / p:
            window, since = window / 2, 0.0
        else:
            window += 1
    assert sent / trips == pytest.approx(mathis_throughput(1, 1, p), rel=0.05)
    assert np.isclose(mathis_throughput(1, 1, p / 100), 10 * mathis_throughput(1, 1, p))
