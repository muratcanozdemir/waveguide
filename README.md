# Waveguide

Interactive, Python-first implementations of the signals (ENS 211) and wireless
communications (TE 412 / EE 413) curriculum. Each stage has a working implementation,
tests, and an interactive Jupyter notebook.

**Read the book:** <https://muratcanozdemir.github.io/waveguide/>

## Layout

- `doc/`: the book (mdBook source), one chapter per stage
- `implementations/stageNN_*/`: code (`signals.py`) and Jupyter notebooks (`demo.ipynb`)
- `tests/`: pytest suite
- `scripts/build_demos.sh`: builds the notebooks into a JupyterLite site under `book/demos/`
- `docs/chat.md`: the original course notes the curriculum was built from

## Build

```bash
uv sync --all-groups
uv run pytest
mdbook build
scripts/build_demos.sh
```

Run a notebook locally:

```bash
uv run jupyter lab implementations/stage01_signals/demo.ipynb
```

The demos run in the browser on GitHub Pages through JupyterLite, so no local install is needed to use them.

Scheduling-heavy cellular material from 3G onwards is implemented in Elixir (Livebook).
