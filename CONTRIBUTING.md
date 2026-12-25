# Contributing to Waveguide

Corrections, clearer explanations, exercises and new material are welcome. Open an
[issue](https://github.com/muratcanozdemir/waveguide/issues) to report a mistake or to discuss a
larger change before writing it.

## Set up

You need [uv](https://docs.astral.sh/uv/). The [README](README.md#build) lists what else the
book, the Elixir code and the browser demos need.

```bash
uv sync --all-groups
uv run ruff check . && uv run ruff format --check .
uv run pytest -n auto
```

## How the repository fits together

- A chapter includes its code straight from the tested file, so the book shows what the tests run.
- Notebooks and Livebooks hold copies of that code. After editing a `signals.py` or an Elixir
  module, run `uv run python scripts/sync_demos.py`. The tests fail if a copy is stale.
- Numbers in worked examples and exercise solutions are checked in
  `tests/test_worked_examples.py` and `tests/test_exercises.py`.

## A stage chapter

The tests require each stage to have:

- `implementations/stageNN_name/` with `signals.py` and `demo.ipynb`
- `doc/NN-name.md`, listed in `doc/SUMMARY.md`, that includes the code and links the demo
- a checklist, a worked example and one exercise with a solution for each checklist item
- numbered references, each cited in the text

Add the stage to the table in `doc/introduction.md`, and its tests to `tests/`.

## A capstone

A capstone is a package in `capstone/` with its tests beside it, a page `doc/capstone-name.md`,
and rows in the README and the introduction. A browser demo is a `demo.py` with a `run()`
function; it may use NumPy but not SciPy.

A `python -m` entry point gets a row in `tests/test_cli.py`, which runs it at its smallest size.
What a user can get wrong on the command line, such as a missing or empty file, should end in a
message and not a traceback.

## Pull requests

Make one change per pull request, with its tests and documentation. CI must pass.

## Licenses

By contributing you agree that your code is released under the [MIT License](LICENSE), and your
text and figures in `doc/` under [CC BY 4.0](LICENSE-book).
