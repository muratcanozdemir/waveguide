"""The numbers in the chapters' worked examples agree with the chapter code."""

import numpy as np
import pytest
from stage01_signals import signals as s1
from stage02_fourier_series import signals as s2
from stage03_fourier_transform import signals as s3
from stage04_lti_systems import signals as s4
from stage05_filtering import signals as s5
from stage06_sampling import signals as s6
from stage08_random_processes import signals as s8
from stage09_propagation import signals as s9
from stage11_digital_modulation import signals as s11
from stage12_source_coding import signals as s12
from stage13_information_theory import signals as s13
from stage14_error_control import signals as s14
from stage15_link_reliability import signals as s15
from stage16_random_access import signals as s16
from stage17_mimo_cellular import signals as s17
from stage18_queueing import signals as s18
from stage19_routing import signals as s19
from stage20_congestion import signals as s20


def approx(value, rel=5e-3):
    return pytest.approx(value, rel=rel, abs=1e-12)


def db(x):
    return 10 * np.log10(x)


def test_signals_and_series():
    t = np.linspace(0, 4, 4001)
    x = lambda s: 3 * np.cos(6 * np.pi * s) + 2 * np.sin(8 * np.pi * s)
    assert s1.fundamental_period(x, t) == approx(1)
    total = s1.phasor(1, 0, 2) + s1.phasor(1, 2 * np.pi / 3, 2)
    assert total == pytest.approx(s1.phasor(1, np.pi / 3, 2))
    a = s2.fourier_coefficients(lambda u: np.sign(np.sin(2 * np.pi * u)), 1.0, 5)
    k = np.arange(-5, 6)
    for top, value in ((1, 1.273), (3, 0.849), (5, 1.103)):
        kept = np.abs(k) <= top
        assert np.sum(a[kept] * np.exp(2j * np.pi * k[kept] / 4)).real == approx(value)
    assert np.sum(np.abs(a) ** 2) == approx(0.933)


def test_transforms_and_filters():
    t = np.linspace(-1e-3, 1e-3, 20001)
    burst = lambda s: np.where(np.abs(s) <= 5e-4, 1.0, 0.0) * np.cos(2 * np.pi * 1e4 * s)
    got = np.abs(s3.ctft(burst, t, np.array([9e3, 1e4, 11e3])))
    assert got[1] == approx(5e-4, rel=1e-2) and got[[0, 2]] == pytest.approx([0, 0], abs=3e-5)
    assert s4.convolve([2, 0, -1], [1, 1, 1]) == pytest.approx([2, 2, 1, -1, -1])
    gain = np.abs(s5.frequency_response(np.ones(3) / 3, np.array([0, 1 / 4, 1 / 3, 1 / 2])))
    assert gain == pytest.approx([1, 1 / 3, 0, 1 / 3], abs=1e-12)
    assert [s6.alias_frequency(f, 8000) for f in (1000, 5000, 9500)] == [1000, 3000, 1500]
    assert [10 * 0.5 / 2, 2 * 2.5**2 / 2, 6.25 / 56.25] == approx([2.5, 6.25, 0.111])


def test_noise_channels_and_pulses():
    assert -174 + db(1e6) + 6 == approx(-108)
    assert [s8.q_function(2), s8.q_function(4)] == approx([0.023, 3.2e-5], rel=2e-2)
    loss = s9.log_distance_path_loss_db(100, 2.4e9, 3)
    assert loss == approx(100)
    assert s9.outage_probability(20 - loss, -90, 8) == approx(0.106, rel=1e-2)
    spread = s9.rms_delay_spread([0, 200e-9], [1, 1])
    assert [spread, s9.coherence_bandwidth_hz(spread)] == approx([100e-9, 2e6])
    assert s11.q_function(np.sqrt(10)) == approx(8e-4, rel=3e-2)
    assert s11.ser_qam(40, 16) == approx(0.0070)


def test_source_coding():
    p = dict(zip("ABCDE", [0.35, 0.25, 0.20, 0.12, 0.08], strict=True))
    code = s12.huffman_code(p)
    assert [len(code[s]) for s in "ABCDE"] == [2, 2, 2, 3, 3]
    assert [s12.mean_length(p, code), s12.entropy(list(p.values()))] == approx([2.2, 2.15])
    assert s12.lzw_encode(b"ABABAB") == [65, 66, 256, 256]


def test_capacity():
    assert 3100 * s13.spectral_efficiency(1000) == approx(30.9e3)
    powers = s13.water_filling([10, 1, 0.1], 3)
    assert powers == pytest.approx([1.95, 1.05, 0])
    assert np.log2(1 + np.array([10, 1, 0.1]) * powers).sum() == approx(5.39)


def test_error_control():
    field, a = s14.GF16, s14.GF16.power
    table = [1, 2, 4, 8, 3, 6, 12, 11, 5, 10, 7, 14, 15, 13, 9, 1]
    assert [a(i) for i in range(16)] == table
    assert field.mul(a(9), a(11)) == a(5)

    word = [1 if power in (9, 2) else 0 for power in range(14, -1, -1)]
    syndromes = [field.evaluate(word, a(j)) for j in range(1, 5)]
    assert syndromes == [a(11), a(7), a(4), a(14)]
    s_1, s_2, s_3, s_4 = syndromes
    assert s_2 ^ field.mul(a(11), s_1) == 0
    assert s_3 ^ field.mul(a(11), s_2) == a(7)
    assert s_4 ^ field.mul(a(11), s_3) ^ field.mul(a(11), s_2) == 0
    locator = [a(11), a(11), 1]  # highest degree first
    assert {x for x in (a(i) for i in range(15)) if not field.evaluate(locator, x)} == {a(6), a(13)}
    assert not s14.bch_decode(word, 2).any()

    place = field.div(a(8), a(14))
    assert [place, field.div(a(14), place)] == [a(9), a(5)]


def test_links_and_access():
    p = s15.frame_error_rate(1e-6, 12000)
    a = 20 / 2.4
    got = [s15.arq_efficiency(s, p, a, 18) for s in ("stop-and-wait", "go-back-n", "selective-repeat")]
    assert got == approx([0.056, 0.82, 0.99], rel=1e-2)

    tau, collide = s16.attempt_probability(2)
    assert [tau, collide] == approx([0.057, 0.057], rel=1e-2)
    wifi = s16.Wifi()
    assert [*wifi.durations(), wifi.payload, wifi.slot] == [8982, 8713, 8184, 50]
    shares = np.array([(1 - tau) ** 2, 2 * tau * (1 - tau), tau**2])
    assert shares == approx([0.889, 0.108, 0.0033], rel=2e-2)
    assert shares @ [50, *wifi.durations()] == approx(1040, rel=1e-2)
    assert s16.dcf_throughput(2) == approx(0.85)


def test_diversity():
    assert [s17.combine_snr([10, 3], m) for m in ("sc", "egc", "mrc")] == approx([10, 11.98, 13])
    h, s = np.array([1, 1j]), np.array([1, -1])
    sent = s17.alamouti_encode(s)  # antennas x times
    # The code halves each antenna's power; the chapter's sum leaves that factor out.
    assert np.sqrt(2) * (h @ sent) == pytest.approx([1 - 1j, 1 + 1j])
    assert s17.alamouti_decode(h @ sent, h) == pytest.approx(s)


def test_stage18():
    q = s18.mm1(800, 1000)
    assert [q["load"], q["number"], q["time"], q["waiting"]] == approx([0.8, 4, 0.005, 0.004])
    busier = s18.mm1(950, 1000)
    assert [busier["number"], busier["time"]] == approx([19, 0.02])
    assert s18.mg1_waiting(800, 0.001, 0) == approx(0.002)


def test_stage19():
    graph = s19.network([("A", "B", 4), ("A", "C", 1), ("C", "B", 2), ("B", "D", 1), ("C", "D", 5)])
    distance, previous = s19.dijkstra(graph, "A")
    assert distance == {"A": 0, "B": 3, "C": 1, "D": 4}
    assert s19.path(previous, "A", "D") == ["A", "C", "B", "D"]


def test_stage20():
    windows = s20.reno(14, losses=[9], threshold=16)
    assert windows == [1, 2, 4, 8, 16, 17, 18, 19, 20, 21, 10.5, 11.5, 12.5, 13.5]
