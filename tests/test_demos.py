"""Every notebook runs, at the ends of every control, on the tested code."""

import itertools
import json
import re
import warnings
from pathlib import Path

import ipywidgets
import matplotlib.pyplot as plt
import pytest

IMPLEMENTATIONS = Path(__file__).parents[1] / "implementations"
NOTEBOOKS = sorted(IMPLEMENTATIONS.glob("stage*/demo.ipynb"))


def _choices(control):
    """The default and the extreme values of one interact() argument."""
    if isinstance(control, bool):
        return [False, True]
    if hasattr(control, "options"):
        return list(control.options)
    return [control.min, control.value, control.max]


@pytest.mark.parametrize("notebook", NOTEBOOKS, ids=lambda p: p.parent.name)
def test_demo_runs(notebook, monkeypatch):
    calls = []
    monkeypatch.setattr(
        ipywidgets, "interact", lambda function, /, **controls: calls.append((function, controls))
    )
    monkeypatch.setattr(plt, "show", lambda: plt.close("all"))
    env = {}
    module_cells = 0
    for cell in json.loads(notebook.read_text(encoding="utf-8"))["cells"]:
        source = "".join(cell["source"])
        if "module" in cell["metadata"].get("tags", []):
            module_cells += 1
            assert source == notebook.with_name("signals.py").read_text(encoding="utf-8").rstrip("\n"), (
                "stale notebook: run scripts/sync_demos.py"
            )
        # The install cell uses top-level await, and magics are not Python.
        if cell["cell_type"] == "code" and "micropip" not in source:
            exec("".join(line for line in source.splitlines(True) if not line.startswith("%")), env)
    assert module_cells == 1
    assert calls, "the demo has no interactive control"

    for function, controls in calls:
        names = list(controls)
        values = [_choices(controls[n]) for n in names]
        defaults = [c if isinstance(c, bool) else c.value for c in controls.values()]
        # All defaults, then one control at a time, then all minima and all maxima.
        cases = [defaults, [v[0] for v in values], [v[-1] for v in values]]
        for i, options in enumerate(values):
            cases += [defaults[:i] + [o] + defaults[i + 1 :] for o in options]
        for case in [c for c, _ in itertools.groupby(cases)]:
            with warnings.catch_warnings():
                warnings.simplefilter("error", RuntimeWarning)
                function(**dict(zip(names, case, strict=True)))
            plt.close("all")


@pytest.mark.parametrize("notebook", NOTEBOOKS, ids=lambda p: p.parent.name)
def test_test_files_named_in_the_notebook_exist(notebook):
    for name in re.findall(r"tests/[\w.]+\.py", notebook.read_text(encoding="utf-8")):
        assert (IMPLEMENTATIONS.parent / name).exists(), name
