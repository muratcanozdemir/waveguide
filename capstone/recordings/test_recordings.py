"""The receivers on real recordings. Skipped where the files have not been fetched.

CI fetches them first. Elsewhere: PYTHONPATH=implementations:capstone uv run python -m recordings
"""

import hashlib

import pytest
from ft8.message import pack
from gps.acquisition import BLOCK, PER_CHIP

from recordings import files, run


def fetched(recording):
    path = files.folder() / recording.name
    if not path.exists():
        pytest.skip(f"{recording.name} has not been fetched")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == recording.sha256
    return path


def test_the_fm_station_is_read():
    got = run.fm(fetched(files.FM))
    assert got.stereo
    assert got.groups >= 44
    assert got.text == "WayFM Uplifting. Upbeat. Real."


def test_an_airliner_is_followed():
    found, aircraft = run.adsb(fetched(files.ADSB))
    assert len(found) >= 180
    (known,) = aircraft.values()
    assert known["callsign"] == "AMC421"
    assert known["altitude"] > 0
    assert 36 < known["latitude"] < 38 and 13 < known["longitude"] < 15


def test_satellites_are_found_and_move_as_their_doppler_says():
    path = fetched(files.GPS)
    first = {s.prn: s for s, _ in run.gps(path)}
    later = {s.prn: s for s, _ in run.gps(path, start=1.0)}
    assert sorted(first) == sorted(later) == [1, 11, 13, 17, 20, 23, 32]
    for prn, now in first.items():
        assert later[prn].doppler == pytest.approx(now.doppler, abs=200)
        # A carrier raised by f Hz has its code raised by f / 1540 chips a second.
        moved = (later[prn].delay - now.delay + BLOCK // 2) % BLOCK - BLOCK // 2
        assert moved == pytest.approx(-PER_CHIP * now.doppler / 1540, abs=2)


@pytest.mark.parametrize("pair, least", list(zip(files.FT8, (22, 25, 4), strict=True)), ids=lambda v: str(v))
def test_ft8_off_the_air_is_read(pair, least):
    decodes, _, both = run.ft8(*map(fetched, pair))
    assert len(both) >= least
    # What we would send for each ordinary message is what its sender did send.
    for d in decodes:
        ordinary = d.payload[74:] == (0, 0, 1) and "<" not in d.text and "/" not in d.text
        if ordinary and not d.text.startswith("CQ DX"):
            assert tuple(pack(d.text)) == d.payload, d.text


def test_a_changed_file_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("WAVEGUIDE_RECORDINGS", str(tmp_path))
    source = tmp_path / "source"
    source.write_bytes(b"something else")
    wrong = files.Recording("x", source.as_uri(), "0" * 64, 100)
    with pytest.raises(ValueError, match="checksum"):
        files.fetch(wrong)
    assert not (tmp_path / "x").exists()


def test_every_wifi_frame_off_the_cable_passes():
    names = set()
    for recording in files.WIFI_CABLE:
        frames = run.wifi(fetched(recording))
        assert len(frames) >= 17 and all(f.ok for f in frames), recording.name
        names |= {f.frame.network for f in frames if f.frame.network}
    assert names == {"AP3-5"}


def test_wifi_frames_off_the_air_are_the_ones_the_author_captured():
    passed = same = 0
    for recording, listing in files.WIFI_AIR:
        good = [f.psdu for f in run.wifi(fetched(recording)) if f.ok]
        known = set(run.captured(fetched(listing)))
        passed, same = passed + len(good), same + sum(p in known for p in good)
    assert passed >= 60 and same >= passed - 1


def test_ships_are_heard_near_the_receiver():
    for recording in files.AIS:
        heard = [said for _, said in run.ais(fetched(recording))]
        assert len(heard) >= 150, recording.name
        placed = [said for said in heard if "latitude" in said]
        near = [s for s in placed if 38.5 < s["latitude"] < 40 and -77.5 < s["longitude"] < -75.5]
        assert len(placed) >= 100 and len(near) >= 0.98 * len(placed)
        assert "CARRIED AWAY" in {said.get("name") for said in heard}


def test_a_weather_picture_comes_down():
    picture, sure = run.apt(fetched(files.APT))
    assert len(picture) >= 470
    assert (sure > 0.5).sum() >= 300  # the first minute or so is below the horizon


def test_the_space_station_sends_a_picture():
    ((seconds, mode, picture, syncs),) = run.sstv(fetched(files.SSTV))
    assert mode.name == "PD120" and 75 < seconds < 78
    assert syncs > 0.98
    assert picture.shape == (496, 640, 3)


def test_a_ship_is_seen_by_the_television_it_reflects():
    ship, *_ = run.passive(*(fetched(recording) for recording in files.PASSIVE))
    track, by_doppler, by_delay = ship
    assert len(track) == 5  # every frame there is room for, after the lag
    assert all(13 < d.doppler < 15 and 80 < d.delay < 85 for _, d in track)
    assert 7 < by_doppler < 9 and 5 < by_delay < 15  # a short stretch measures the delay roughly
