# Waveguide

Interactive, Python-first implementations of the signals (ENS 211) and wireless
communications (TE 412 / EE 413) curriculum. Each stage has a working implementation,
tests, and an interactive demo.

**Read the book:** <https://muratcanozdemir.github.io/waveguide/>

## Layout

- `doc/`: the book (mdBook source), one chapter per stage
- `implementations/stageNN_*/`: code and marimo demos (`demo.py`)
- `tests/`: pytest suite
- `scripts/build_demos.sh`: exports demos to `book/demos/` after `mdbook build`
- `docs/chat.md`: the original course notes the curriculum was built from

## Build

```bash
uv sync
uv run pytest
mdbook build
scripts/build_demos.sh
```

Run a demo locally from the repo root:

```bash
uv run marimo edit implementations/stage01_signals/demo.py
```

Scheduling-heavy cellular material from 3G onwards is implemented in Elixir (Livebook).
