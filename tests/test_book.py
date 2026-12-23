"""Every finished chapter includes its code, links its demo and cites its references."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
STAGES = sorted(p.parent for p in ROOT.glob("implementations/stage*/signals.py"))


@pytest.mark.parametrize("stage", STAGES, ids=lambda p: p.name)
def test_chapter_is_complete(stage):
    number = stage.name[len("stage") : len("stage") + 2]
    (chapter,) = ROOT.glob(f"doc/{number}-*.md")
    text = chapter.read_text(encoding="utf-8")
    assert f"{{{{#include ../implementations/{stage.name}/signals.py}}}}" in text
    assert f"demos/lab/index.html?path={stage.name}/demo.ipynb" in text
    assert (stage / "demo.ipynb").exists()

    assert "\n## Worked example\n" in text

    body, separator, references = text.partition("\n## References\n")
    assert separator, "no References section"
    listed = [int(n) for n in re.findall(r"^(\d+)\. ", references, re.M)]
    assert listed == list(range(1, len(listed) + 1)) and listed
    cited = {
        int(n) for group in re.findall(r"(?<![\w)\]])\[(\d+(?:, \d+)*)\]", body) for n in group.split(", ")
    }
    assert set(listed) <= cited, f"listed but never cited: {set(listed) - cited}"
    assert cited <= set(listed) | {0}, f"cited but not listed: {cited - set(listed)}"


@pytest.mark.parametrize("chapter", sorted(ROOT.glob("doc/*.md")), ids=lambda p: p.stem)
def test_relative_links_resolve(chapter):
    for target in re.findall(r"\]\(([^)#:?]+\.md)\)", chapter.read_text(encoding="utf-8")):
        assert (chapter.parent / target).exists(), target


@pytest.mark.parametrize("stage", STAGES, ids=lambda p: p.name)
def test_every_checklist_item_has_an_exercise(stage):
    (chapter,) = ROOT.glob(f"doc/{stage.name[len('stage') : len('stage') + 2]}-*.md")
    text = chapter.read_text(encoding="utf-8")
    items = text.count("\n- [ ] ")
    exercises = text.partition("\n## Exercises\n")[2].partition("\n## ")[0]
    assert [int(n) for n in re.findall(r"^\*\*(\d+)\.\*\* ", exercises, re.M)] == list(range(1, items + 1))
    assert exercises.count("<details>") == exercises.count("</details>") == items
