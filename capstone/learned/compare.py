"""Train every receiver on the same symbols and count their errors on fresh ones."""

from __future__ import annotations

import numpy as np

from learned import classical, net
from learned.link import ECHOES, Link, bits_of, send

NAMES = ("linear equaliser", "polynomial equaliser", "neural network")

CASES = {
    "noise only": Link(snr_db=16),
    "echoes": Link(snr_db=17, echoes=ECHOES),
    "saturating amplifier": Link(snr_db=18, drive=1.0),
    "amplifier and echoes": Link(snr_db=19, echoes=ECHOES, drive=1.0),
    "wandering phase": Link(snr_db=19, wander=0.08),
}


def compare(link: Link, training: int, testing: int = 50_000, seed: int = 0, steps: int = 3000):
    """The fraction of bits each receiver gets wrong, and the network's trained model."""
    rng = np.random.default_rng(seed)
    labels, y = send(training, link, rng)
    test_labels, test = send(testing, link, rng)
    truth = bits_of(test_labels)
    wrong = []
    for features in (classical.linear_features, classical.polynomial_features):
        weights = classical.fit(features, y, labels)
        wrong.append(np.mean(classical.decide(features, weights, test) != truth))
    model = net.train(y, labels, steps=steps, seed=seed)
    wrong.append(np.mean(net.decide(model, test) != truth))
    return [float(w) for w in wrong]
