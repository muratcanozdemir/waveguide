import numpy as np
import pytest

from cdma.downlink import PATHS, SF, bits_of, despread, downlink, qpsk, scrambling, search, transmit
from cdma.uplink import uplink


def rng():
    return np.random.default_rng(0)


def test_qpsk_and_back():
    bits = rng().integers(0, 2, 200)
    assert np.array_equal(bits_of(qpsk(bits)), bits)


def test_orthogonal_codes_leave_no_trace_of_one_another():
    data = np.stack([qpsk(rng().integers(0, 2, 40)), qpsk(np.zeros(40, int)) * -1])
    code = scrambling(20 * SF, 1)
    chips = transmit(data, code)
    from stage17_mimo_cellular.signals import walsh_codes

    unused = despread(chips, code, 0, walsh_codes(SF)[9], 20)
    assert np.abs(unused).max() < 1e-12


def test_the_searcher_finds_the_paths():
    code = scrambling(100 * SF, 2)
    chips = transmit(qpsk(rng().integers(0, 2, 200))[None], code)
    received = np.zeros(len(chips) + 40, complex)
    for delay, gain in ((2, 1.0), (11, 0.7j), (23, -0.5)):
        received[delay : delay + len(chips)] += gain * chips
    delays, _ = search(received, code, 6, 100)
    assert delays == [2, 11, 23]


@pytest.mark.parametrize("paths", PATHS)
def test_without_noise_the_rake_recovers_the_bits(paths):
    assert downlink(users=1, paths=paths, ebn0_db=60).errors < 0.002


def test_more_fingers_collect_more_of_the_echoes():
    one, four = (np.mean([downlink(8, f, "four", seed=s).errors for s in range(6)]) for f in (1, 4))
    assert four < one / 3


def test_one_path_needs_one_finger():
    assert downlink(8, 4, "one").delays == [0]


def test_echoes_break_the_codes_orthogonality():
    alone, crowded = (downlink(users, 4, "four", 30).errors for users in (1, 48))
    assert alone < 0.001 < 0.03 < crowded


def test_too_many_users_are_refused():
    with pytest.raises(ValueError):
        downlink(users=SF)


def test_power_control_rescues_the_far_phone():
    without, with_it = uplink(control=False), uplink()
    assert without.errors[2] > 0.3 > 0.05 > with_it.errors[2]
    assert np.std(with_it.received_db[2, 100:]) < np.std(without.received_db[2, 100:]) / 2
    # The far phone is told to send far more.
    assert with_it.sent_db[2].mean() - with_it.sent_db[0].mean() == pytest.approx(20, abs=4)


def test_more_phones_mean_more_errors():
    assert uplink([0.0] * 24).errors.mean() > 2 * uplink([0.0] * 4).errors.mean()
