"""The demo pages and the Python behind them agree."""

import importlib
import inspect
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PAGES = {
    match[1]: page
    for page in ROOT.glob("doc/capstone-*.md")
    if (match := re.search(r'data-demo="(\w+)"', page.read_text(encoding="utf-8")))
}
DEMOS = sorted(path.parent.name for path in ROOT.glob("capstone/*/demo.py"))


def test_every_demo_has_a_page():
    assert sorted(PAGES) == DEMOS


@pytest.mark.parametrize("name", DEMOS)
def test_controls_are_arguments_of_run(name):
    form = re.search(r"<form>.*?</form>", PAGES[name].read_text(encoding="utf-8"), re.S)[0]
    controls = set(re.findall(r'name="(\w+)"', form))
    run = importlib.import_module(f"{name}.demo").run
    assert controls and controls <= set(inspect.signature(run).parameters)


def test_the_packaged_sources_are_enough(tmp_path):
    """Build what the browser gets, and run every demo from that alone."""
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, 'scripts'); import build_web, pathlib; "
            "build_web.build(pathlib.Path(sys.argv[1]))",
            str(tmp_path),
        ],
        cwd=ROOT,
        check=True,
    )
    zipfile.ZipFile(tmp_path / "python.zip").extractall(tmp_path / "unpacked")
    code = (
        "import sys, importlib; sys.path[:0] = ['implementations', 'capstone']\n"
        "for name in sys.argv[1:]: importlib.import_module(name + '.demo').run()"
    )
    subprocess.run([sys.executable, "-c", code, *DEMOS], cwd=tmp_path / "unpacked", check=True)
    assert all((tmp_path / f"{name}.example.json").exists() for name in DEMOS)


def starting_values(form):
    """What each control holds when the page opens."""
    values = {}
    for tag in re.findall(r"<input [^>]*>", form):
        name = re.search(r'name="(\w+)"', tag)[1]
        if 'type="checkbox"' in tag:
            values[name] = " checked" in tag
        else:
            values[name] = re.search(r'value="([^"]*)"', tag)[1]
    for name, options in re.findall(r'<select name="(\w+)">(.*?)</select>', form, re.S):
        chosen = re.search(r'value="([^"]*)" selected', options) or re.search(r'value="([^"]*)"', options)
        values[name] = chosen[1]
    return values


@pytest.mark.parametrize("name", DEMOS)
def test_controls_start_at_the_defaults_of_run(name):
    """So the saved example is the result of the controls as they stand."""
    form = re.search(r"<form>.*?</form>", PAGES[name].read_text(encoding="utf-8"), re.S)[0]
    parameters = inspect.signature(importlib.import_module(f"{name}.demo").run).parameters
    for control, value in starting_values(form).items():
        default = parameters[control].default
        assert (value if isinstance(default, str | bool) else float(value)) == default, control


@pytest.mark.parametrize("name", DEMOS)
def test_demo_does_not_need_scipy(name):
    """The worker loads NumPy only."""
    code = (
        "import sys; sys.modules['scipy'] = None\n"
        "sys.path[:0] = ['implementations', 'capstone']\n"
        f"import {name}.demo; {name}.demo.run()"
    )
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


def presets(name):
    """The controls each preset button of a page sets, by the button's text."""
    found = re.findall(r"data-preset='([^']*)'>([^<]*)<", PAGES[name].read_text(encoding="utf-8"))
    return {label: json.loads(values) for values, label in found}


@pytest.mark.parametrize("name", DEMOS)
def test_presets_set_arguments_of_run(name):
    parameters = inspect.signature(importlib.import_module(f"{name}.demo").run).parameters
    for label, values in presets(name).items():
        assert set(values) <= set(parameters), label


def test_the_ofdm_presets_show_what_they_say():
    run = importlib.import_module("ofdm.demo").run
    wrong = {label: int(run(**values)["facts"][0][1].split()[0]) for label, values in presets("ofdm").items()}
    assert wrong["Long echoes, with prefix"] == 0 < wrong["Long echoes, no prefix"]
    assert wrong["Noise, with error correction"] < wrong["Noise, no error correction"] / 4
