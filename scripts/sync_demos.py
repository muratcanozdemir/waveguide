#!/usr/bin/env python3
"""Copy tested code into the demos that repeat it.

Each notebook cell tagged "module" gets its stage's signals.py, so it runs in the browser
without installing the package. Each Livebook block after a `<!-- module: path -->` comment
gets that file, so it runs on its own. Run this after editing either kind of source:
uv run python scripts/sync_demos.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sync(notebook: Path) -> bool:
    """Update one notebook. Returns True if it changed."""
    module = notebook.with_name("signals.py").read_text(encoding="utf-8").rstrip("\n")
    nb = json.loads(notebook.read_text(encoding="utf-8"))
    changed = False
    for cell in nb["cells"]:
        if "module" in cell["metadata"].get("tags", []):
            source = module.splitlines(keepends=True)
            changed |= cell["source"] != source
            cell["source"] = source
    if changed:
        notebook.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return changed


MARKED_BLOCK = re.compile(r"(<!-- module: (\S+) -->\n\n```elixir\n).*?(\n```\n)", re.S)


def embedded(text: str, folder: Path) -> str:
    """The Livebook text with every marked block replaced by its source file."""
    return MARKED_BLOCK.sub(
        lambda m: m[1] + (folder / m[2]).read_text(encoding="utf-8").rstrip("\n") + m[3], text
    )


def sync_livebook(livebook: Path) -> bool:
    """Update one Livebook. Returns True if it changed."""
    text = livebook.read_text(encoding="utf-8")
    new = embedded(text, livebook.parent)
    if new != text:
        livebook.write_text(new, encoding="utf-8")
    return new != text


if __name__ == "__main__":
    for path in sorted(ROOT.glob("implementations/stage*/demo.ipynb")):
        if sync(path):
            print(f"updated {path.relative_to(ROOT)}")
    for path in sorted(ROOT.glob("implementations/stage*/*.livemd")):
        if sync_livebook(path):
            print(f"updated {path.relative_to(ROOT)}")
