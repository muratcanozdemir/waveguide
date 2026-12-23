import numpy as np
import pytest

from network.links import Network, Spec
from network.scenario import BOTTLENECK, links, run
from network.transport import Receiver, Sender


def late(result, i=0):
    """Packets a second of one user over the second half."""
    return result.rates[i][len(result.times) // 2 :].mean()


@pytest.mark.parametrize("control", ["reno", "delay"])
def test_one_user_fills_the_slowest_link(control):
    got = run(control=control, flows=1)
    assert late(got) == pytest.approx(BOTTLENECK, rel=0.05)


def test_every_packet_arrives_once_and_in_order():
    network = Network(links(places=5), np.random.default_rng(0), loss=0.1)
    sender, receiver = Sender(network, 0, "A", "B"), Receiver(network, 0, "B", "A")
    sender.start()
    network.clock.run(20)
    assert receiver.expected == len(receiver.arrivals) > 100
    assert 0 <= receiver.expected - sender.oldest <= sender.highest - sender.oldest
    assert np.all(np.diff(receiver.arrivals) >= 0)


def test_two_alike_share_evenly():
    got = run(seconds=30)
    assert late(got, 0) + late(got, 1) == pytest.approx(BOTTLENECK, rel=0.05)
    assert late(got, 0) == pytest.approx(late(got, 1), rel=0.2)


def test_radio_loss_costs_the_rate_and_link_retries_win_it_back():
    bare = run(flows=1, loss=0.01)
    mended = run(flows=1, loss=0.01, retries=3)
    assert late(bare) < 0.7 * BOTTLENECK
    assert late(mended) == pytest.approx(BOTTLENECK, rel=0.05)
    assert mended.counts["sent again by a link"] > 0 == mended.counts["lost on the air"]


def test_a_large_buffer_bloats_the_round_trip_under_reno_only():
    reno = run(places=200)
    delay = run(places=200, control="delay", other="delay")
    assert reno.round_trips[0] > 3 * delay.round_trips[0]


def test_a_delay_based_sender_is_starved_by_reno():
    got = run(seconds=30, control="reno", other="delay")
    assert late(got, 0) > 2 * late(got, 1)


def test_the_network_goes_round_a_cut_link():
    got = run(seconds=30, cut_at=10)
    total = got.rates[0] + got.rates[1]
    assert total[got.times == 10.5] == 0  # before the routers know
    assert total[got.times > 20].mean() == pytest.approx(250, rel=0.1)  # the longer way is slower
    assert got.counts["lost on a cut link"] > 0


def test_routes_take_the_short_way_until_it_is_cut():
    network = Network(links(), np.random.default_rng(0))
    assert network.tables["R1"]["B"] == "R2"
    network.cut("R1", "R2", noticed_after=1.0)
    network.clock.run(2.0)
    assert network.tables["R1"]["B"] == "R3"


def test_an_unreachable_destination_drops_what_is_sent():
    network = Network([Spec("A", "B", 10, 0.01), Spec("C", "D", 10, 0.01)], np.random.default_rng(0))
    sender = Sender(network, 0, "A", "D")
    sender.start()
    network.clock.run(1)
    assert network.count["lost on a cut link"] > 0


def test_an_unknown_control_is_refused():
    with pytest.raises(ValueError):
        run(control="hope")
