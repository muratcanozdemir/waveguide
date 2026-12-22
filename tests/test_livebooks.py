"""The Livebooks carry the tested Elixir modules. CI also runs them (scripts/run_livebooks.sh)."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("sync_demos", ROOT / "scripts" / "sync_demos.py")
sync_demos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_demos)

LIVEBOOKS = sorted(ROOT.glob("implementations/stage*/*.livemd"))


def test_there_is_one_livebook_per_generation():
    assert [p.stem for p in LIVEBOOKS] == ["hsdpa", "lte", "nr"]


@pytest.mark.parametrize("livebook", LIVEBOOKS, ids=lambda p: p.stem)
def test_livebook_module_is_current(livebook):
    text = livebook.read_text(encoding="utf-8")
    assert sync_demos.MARKED_BLOCK.search(text)
    assert sync_demos.embedded(text, livebook.parent) == text, "stale: run scripts/sync_demos.py"
