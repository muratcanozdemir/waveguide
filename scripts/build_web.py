"""Add to the built book what its demos load: the Python sources and an example result each.

Run from the repo root after mdbook:  uv run python scripts/build_web.py
"""

from __future__ import annotations

import importlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / "implementations"), str(ROOT / "capstone")]


def sources():
    """The modules a demo can import: no tests, notebooks or Elixir."""
    for folder in ("implementations", "capstone"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            if not path.name.startswith("test_") and "elixir" not in path.parts:
                yield path


def demos():
    return sorted(path.parent.name for path in ROOT.glob("capstone/*/demo.py"))


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "python.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sources():
            archive.write(path, path.relative_to(ROOT))
    for name in demos():
        result = importlib.import_module(f"{name}.demo").run()
        (out / f"{name}.example.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    build(ROOT / "book" / "demo")
    print(f"Added to book/demo/: {', '.join(demos())}")
