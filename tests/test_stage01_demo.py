"""The Stage 1 notebook runs, and its copied functions match the package."""
import json
from pathlib import Path

import matplotlib
import numpy as np

from stage01_signals import signals

NOTEBOOK = Path(__file__).parents[1] / "implementations" / "stage01_signals" / "demo.ipynb"


def test_demo_runs_and_matches_signals():
    matplotlib.use("Agg")
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    env = {}
    for cell in cells:
        source = "".join(cell["source"])
        # The install cell uses top-level await, and magics are not Python.
        if cell["cell_type"] != "code" or "micropip" in source:
            continue
        exec("".join(l for l in source.splitlines(True) if not l.startswith("%")), env)

    t = np.linspace(-1, 1, 101)
    x = lambda s: signals.sinusoid(s, 1.5, 0.4, 2.0)
    for name, args in [
        ("complex_exponential", (t, 1.5, 0.4, 2.0)),
        ("sinusoid", (t, 1.5, 0.4, 2.0)),
        ("phasor", (1.5, 0.4, 2.0)),
        ("time_shift", (x, t, 0.3)),
        ("time_scale", (x, t, 2.0)),
        ("time_reflect", (x, t)),
    ]:
        assert np.allclose(env[name](*args), getattr(signals, name)(*args)), name

    env["show_transform"](0.5, True)
