"""Run every capstone demo of the built book in a real browser.

Serves book/, clicks Run on each demo page, and each preset and the map where a page has them.
Needs Google Chrome, and the network for Pyodide. Run from the repo root after build_web.py:

    uv run python scripts/check_demos.py          # every page
    uv run python scripts/check_demos.py 1/3      # the first of three equal shares, as CI does
"""

from __future__ import annotations

import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).parents[1]
TIMEOUT_MS = 180_000  # the first run on a page downloads Python


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def finished(page):
    """Wait for the run just started to end, and check that it succeeded and shows something."""
    status = page.locator(".demo-status")
    expect(status).to_have_text(re.compile("^Done|could not run"), timeout=TIMEOUT_MS)
    expect(status).to_have_text("Done.")
    expect(page.locator(".demo-output dd").first).not_to_be_empty()


def start(page, act):
    """Do what starts a run, after blanking the status so that an earlier "Done." cannot pass."""
    page.locator(".demo-status").evaluate("node => (node.textContent = '')")
    act()
    finished(page)


def check(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator(".demo-output dd").first).not_to_be_empty()  # the saved example

    # Touching a control loads Python without running anything.
    page.locator(".demo form").dispatch_event("pointerdown")
    status = page.locator(".demo-status")
    expect(status).to_have_text(re.compile("^Python (is ready|did not load)"), timeout=TIMEOUT_MS)
    expect(status).to_have_text("Python is ready.")

    start(page, page.locator(".demo button[type=submit]").click)
    for preset in page.locator(".demo [data-preset]").all():
        start(page, preset.click)
    maps = page.locator(".demo canvas.demo-map")
    if maps.count():
        start(page, lambda: maps.click(position={"x": 60, "y": 60}))
    assert not errors, errors


def share(names, shard: str):
    """The pages of shard "i/n": every n-th one, starting at the i-th."""
    index, count = (int(part) for part in shard.split("/"))
    if not 1 <= index <= count:
        raise ValueError(f"no shard {shard}")
    return names[index - 1 :: count]


def main(shard: str = "1/1"):
    book = ROOT / "book"
    names = share(sorted(path.parent.name for path in ROOT.glob("capstone/*/demo.py")), shard)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=book))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failed = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for name in names:
            page = browser.new_page()
            try:
                check(page, f"http://127.0.0.1:{server.server_port}/capstone-{name}.html")
                print(f"{name}: ok", flush=True)
            except Exception as error:  # report every page, not just the first to fail
                failed.append(name)
                print(f"{name}: FAILED\n{error}", flush=True)
            page.close()
        browser.close()
    server.shutdown()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
