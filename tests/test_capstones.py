"""Every capstone package has its place in the book, and every include in the book resolves."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PACKAGES = sorted(p.parent for p in ROOT.glob("capstone/*/__init__.py"))
CHAPTERS = sorted(ROOT.glob("doc/*.md"))


@pytest.mark.parametrize("package", PACKAGES, ids=lambda p: p.name)
def test_package_is_shown_in_the_book(package):
    pages = [c.read_text(encoding="utf-8") for c in ROOT.glob("doc/capstone-*.md")]
    assert any(f"../capstone/{package.name}/" in page for page in pages)


@pytest.mark.parametrize("chapter", CHAPTERS, ids=lambda p: p.stem)
def test_includes_resolve(chapter):
    for target in re.findall(r"\{\{#include ([^}]+)\}\}", chapter.read_text(encoding="utf-8")):
        path, _, anchor = target.partition(":")
        source = (chapter.parent / path).resolve()
        assert source.exists(), target
        if anchor:
            text = source.read_text(encoding="utf-8")
            assert re.search(rf"ANCHOR: {anchor}$", text, re.M), target
            assert re.search(rf"ANCHOR_END: {anchor}$", text, re.M), target


def test_capstone_pages_are_listed():
    summary = (ROOT / "doc/SUMMARY.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for page in ROOT.glob("doc/capstone-*.md"):
        assert f"({page.name})" in summary
        assert f"/{page.stem}.html" in readme
