import numpy as np
import pytest

from learned import classical, net
from learned.compare import CASES, compare
from learned.link import ECHOES, POINTS, Link, amplify, bits_of, send


def test_an_amplifier_at_rest_changes_nothing():
    assert np.array_equal(amplify(POINTS, 0), POINTS)
    driven = amplify(POINTS, 1.0)
    assert np.all(np.abs(driven) < np.abs(POINTS))  # squashed, the corners most
    assert np.argmin(np.abs(driven) / np.abs(POINTS)) == np.argmax(np.abs(POINTS))


def test_the_gradients_are_those_of_the_loss():
    rng = np.random.default_rng(0)
    x, bits = rng.normal(size=(8, 6)), rng.integers(0, 2, (8, 4))
    weights = [rng.normal(size=s) for s in ((6, 5), 5, (5, 5), 5, (5, 4), 4)]

    def loss():
        odds = net.forward(weights, x)[2]
        return np.mean(np.sum(np.logaddexp(0, odds) - bits * odds, axis=1))

    for w, gradient in zip(weights, net.gradients(weights, x, bits), strict=True):
        where = tuple(0 for _ in w.shape)
        before = w[where]
        w[where] = before + 1e-6
        above = loss()
        w[where] = before - 1e-6
        below = loss()
        w[where] = before
        assert gradient[where] == pytest.approx((above - below) / 2e-6, abs=1e-5)


def test_without_noise_every_receiver_undoes_the_echoes():
    rng = np.random.default_rng(0)
    link = Link(snr_db=60, echoes=ECHOES)
    labels, y = send(2000, link, rng)
    test_labels, test = send(2000, link, rng)
    for features in (classical.linear_features, classical.polynomial_features):
        weights = classical.fit(features, y, labels)
        assert np.mean(classical.decide(features, weights, test) != bits_of(test_labels)) < 1e-3
    assert np.mean(net.decide(net.train(y, labels), test) != bits_of(test_labels)) < 1e-2


def test_the_network_wins_only_where_the_model_is_wrong():
    linear, polynomial, network = compare(CASES["noise only"], 4000)
    assert linear < network
    linear, polynomial, network = compare(CASES["saturating amplifier"], 8000)
    assert network < polynomial < linear


def test_with_little_to_learn_from_the_network_loses():
    linear, _, network = compare(CASES["amplifier and echoes"], 250, testing=5000)
    assert linear < network
