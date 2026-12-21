#!/usr/bin/env python3
"""Copy each stage's signals.py into the notebook cell tagged "module".

The notebooks repeat the code so that they run in the browser without installing the
package. Run this after editing a signals.py:  uv run python scripts/sync_demos.py
"""
import json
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


if __name__ == "__main__":
    for path in sorted(ROOT.glob("implementations/stage*/demo.ipynb")):
        if sync(path):
            print(f"updated {path.relative_to(ROOT)}")
