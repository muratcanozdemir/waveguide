"""The command lines: each runs at its smallest size, and bad input gets a message, not a traceback.

The measurements themselves are checked beside each capstone. These runs only show that every
`python -m` entry point still fits the code under it. `python -m recordings` needs the network
and is run by CI on its own.
"""

import importlib
import wave

import numpy as np
import pytest


def command(name: str):
    return importlib.import_module(f"{name}.__main__")


SMALLEST = {
    "adsb": ["--trials", "1"],
    "ais": ["--messages", "5"],
    "cdma": ["--trials", "1"],
    "cellsearch": ["--trials", "1"],
    "chirp": ["--frames", "1"],
    "dsl": [],
    "fm": ["--trials", "1"],
    "ft8": ["--trials", "1"],
    "gps": ["--trials", "1"],
    "learned": ["--seeds", "1"],
    "network": ["--trials", "1", "--seconds", "2"],
    "optical": ["--trials", "1"],
    "passive": ["--trials", "1"],
    "pictures": [],
    "receiver": ["--frames", "1"],
    "satellite": ["--frames", "1"],
    "stack": ["--seeds", "1"],
    "voice": ["--trials", "1", "--seconds", "1"],
    "wifi": ["--trials", "1"],
}


def shorter(monkeypatch, name: str):
    """Four have no setting that makes them quick, so their work is cut down here."""
    if name == "ft8":
        decode = command(name).decode
        monkeypatch.setattr(command(name), "decode", lambda *a, **kw: decode(*a, **{**kw, "ordered": 0}))
    elif name == "optical":
        link = command(name).run_link
        monkeypatch.setattr(command(name), "run_link", lambda **kw: link(**{**kw, "spans": 1}))
    elif name == "satellite":
        whole = command(name).run_pass
        monkeypatch.setattr(command(name), "run_pass", lambda *a, **kw: whole(*a, **{**kw, "step": 120.0}))
    elif name == "learned":
        compare = command(name).compare
        monkeypatch.setattr(
            command(name), "compare", lambda link, _, seed: compare(link, 250, 1000, seed, steps=20)
        )


@pytest.mark.parametrize("name", SMALLEST)
def test_the_measurements_run_and_print(name, monkeypatch, capsys):
    shorter(monkeypatch, name)
    command(name).main(SMALLEST[name])
    assert len(capsys.readouterr().out.splitlines()) > 2


def refused(capsys, name: str, *arguments) -> str:
    """The message with which a command line turns its input down."""
    with pytest.raises(SystemExit) as stopped:
        command(name).main([str(a) for a in arguments])
    assert stopped.value.code == 2
    return capsys.readouterr().err


def wav(path, rate: int, samples: int):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(2 * samples))
    return path


def test_acoustic_says_what_is_wrong_with_its_files(tmp_path, capsys):
    text = tmp_path / "text.wav"
    text.write_text("not a recording")
    note = tmp_path / "note.txt"
    note.write_text("hello")
    out = tmp_path / "out.wav"
    assert "text.wav" in refused(capsys, "acoustic", "receive", text, tmp_path / "copy")
    assert "missing" in refused(capsys, "acoustic", "send", tmp_path / "missing", out)
    assert "text.wav" in refused(capsys, "acoustic", "send", note, out, "--answer", text)
    assert not out.exists()


@pytest.mark.parametrize("samples", [0, 100])
def test_acoustic_hears_no_request_in_a_recording_with_nothing_in_it(samples, tmp_path, capsys):
    note = tmp_path / "note.txt"
    note.write_text("hello")
    silent = wav(tmp_path / "silent.wav", 48_000, samples)
    arguments = ["send", str(note), str(tmp_path / "out.wav"), "--answer", str(silent)]
    assert command("acoustic").main(arguments) == 1
    assert "no request" in capsys.readouterr().err


def test_ft8_says_what_is_wrong_with_its_input(tmp_path, capsys):
    text = tmp_path / "text.wav"
    text.write_text("not a recording")
    (tmp_path / "empty.wav").touch()
    assert "text.wav" in refused(capsys, "ft8", text)
    assert "empty.wav" in refused(capsys, "ft8", tmp_path / "empty.wav")
    assert "12 kHz" in refused(capsys, "ft8", wav(tmp_path / "fast.wav", 48_000, 48_000))
    long = "THIS IS FAR TOO LONG A MESSAGE"
    assert "does not fit" in refused(capsys, "ft8", tmp_path / "out.wav", "--send", long)


def test_passive_says_what_is_wrong_with_its_recordings(tmp_path, capsys):
    empty = tmp_path / "empty.ci8"
    empty.touch()
    assert "empty.ci8" in refused(capsys, "passive", empty, empty)
    assert "missing" in refused(capsys, "passive", tmp_path / "missing", empty)


def test_passive_leaves_out_a_byte_without_its_partner(tmp_path, capsys):
    odd = tmp_path / "odd.ci8"
    odd.write_bytes(bytes(2001))
    command("passive").main([str(odd), str(odd)])
    assert "0 frames" in capsys.readouterr().out


def test_pictures_says_what_is_wrong_with_its_input(tmp_path, capsys):
    empty = tmp_path / "empty.cf32"
    empty.touch()
    assert "empty" in refused(capsys, "pictures", "apt", empty, "--rate", 100_000)
    assert "positive" in refused(capsys, "pictures", "apt", empty, "--rate", -5)
    assert "missing" in refused(capsys, "pictures", "apt", tmp_path / "missing", "--rate", 100_000)


@pytest.mark.parametrize("kind, rate", [("apt", 100_000), ("sstv", 22_050)])
def test_pictures_reads_a_silent_recording_into_a_new_folder(kind, rate, tmp_path):
    silent = tmp_path / "silent.cf32"
    np.zeros(3 * rate, np.complex64).tofile(silent)
    out = tmp_path / "new" / "folder"
    command("pictures").main([kind, str(silent), "--rate", str(rate), "--out", str(out)])
    assert out.is_dir()
    assert (out / "apt.png").exists() == (kind == "apt")


def test_pictures_reads_sstv_sampled_below_24000_a_second(tmp_path, capsys):
    from pictures import radio, sstv
    from pictures.card import card

    rate = 22_050
    audio = sstv.modulate(card(sstv.TINY.width, sstv.TINY.rows), sstv.TINY, rate)
    sent = tmp_path / "sent.cf32"
    radio.fm_modulate(audio, rate, sstv.DEVIATION).tofile(sent)
    command("pictures").main(["sstv", str(sent), "--rate", str(rate), "--out", str(tmp_path)])
    assert "tiny" in capsys.readouterr().out
    assert (tmp_path / "sstv0.png").exists()
