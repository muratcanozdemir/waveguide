import numpy as np
import pytest
from adaptive.link import TABLE

from stack import radio, sim


def test_a_block_fails_one_time_in_ten_at_its_threshold():
    assert radio.failure(7.2, 7.2) == pytest.approx(0.1)
    assert radio.failure(5.2, 7.2) > 0.95 and radio.failure(9.2, 7.2) < 0.001
    assert radio.scheme_for(-20) == TABLE[0] and radio.scheme_for(40) == TABLE[-1]


def test_a_tunnel_takes_the_signal_away():
    level = radio.signal(2, 20, 30, np.random.default_rng(0), tunnel=(0.5, 1.0))
    assert np.median(level[500:1000]) < np.median(level[1000:]) - 25


def test_the_download_waits_out_a_tunnel_and_tcp_starts_again():
    clear, dark = sim.run(tunnel=0), sim.run(tunnel=1.0)
    assert dark.stall == pytest.approx(1.0, abs=0.2) and clear.stall < 0.7
    assert dark.megabytes < clear.megabytes - 0.2
    assert dark.window[35:45].min() == 1 and clear.window[35:45].min() > 10
    assert dark.mouth_to_ear > clear.mouth_to_ear + 0.1


def test_a_radio_that_tries_once_ruins_the_download():
    once, again = sim.run(tunnel=0, attempts=1), sim.run(tunnel=0)
    assert once.megabytes < 0.2 * again.megabytes
    assert once.counts["lost on the air"] > 20 * max(again.counts["lost on the air"], 1)


def test_voice_that_waits_its_turn_is_late():
    first, queued = sim.run(tunnel=0), sim.run(tunnel=0, priority=False)
    assert queued.mouth_to_ear > 2 * first.mouth_to_ear


def test_every_packet_of_a_clear_call_is_counted_once():
    got = sim.run(mean_db=35, tunnel=0, others=0)
    assert got.missing < 0.03 and len(got.heard) == len(got.voice)
