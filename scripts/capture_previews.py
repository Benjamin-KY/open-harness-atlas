"""Capture real viewer previews and verify warm-cache dataset revalidation."""

from __future__ import annotations

import argparse
import base64
import json
import re
from datetime import UTC, datetime
from hashlib import sha256, sha384
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen

try:
    from scripts._atomic import atomic_write_text
    from scripts.atlas_snapshot import REPO, load_snapshot
    from scripts.build_frontdoor import PREVIEWS
    from scripts.build_frontdoor import main as build_frontdoor
except ModuleNotFoundError:
    from _atomic import atomic_write_text
    from atlas_snapshot import REPO, load_snapshot
    from build_frontdoor import PREVIEWS
    from build_frontdoor import main as build_frontdoor

ASSETS = {
    "https://unpkg.com/3d-force-graph@1.73.4/dist/3d-force-graph.min.js": (
        "3d-force-graph.min.js",
        "https://cdn.jsdelivr.net/npm/3d-force-graph@1.73.4/dist/3d-force-graph.min.js",
        "index.html",
    ),
    "https://d3js.org/d3.v7.min.js": (
        "d3.min.js",
        "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js",
        "2d.html",
    ),
}


def verified_assets() -> tuple[dict[str, bytes], list[dict]]:
    assets, provenance = {}, []
    for original, (name, mirror, viewer) in ASSETS.items():
        html = (REPO / "visuals" / viewer).read_text(encoding="utf-8")
        match = re.search(re.escape(original) + r'"\s+integrity="sha384-([^"]+)"', html)
        if not match:
            raise ValueError(f"Pinned viewer dependency missing: {original}")
        with urlopen(mirror, timeout=30) as response:
            content = response.read(2_000_001)
        if len(content) > 2_000_000 or base64.b64encode(sha384(content).digest()).decode() != match[1]:
            raise ValueError(f"Viewer dependency does not match existing SRI: {original}")
        assets[name] = content
        provenance.append({"source": original, "mirror": mirror, "integrity": "sha384-" + match[1]})
    return assets, provenance


def stale_fixture(graph_text: str) -> bytes:
    graph = json.loads(graph_text)
    lens = next(item for item in graph["use_cases"] if item["id"] == "sovereign-harness")
    lens["members"]["auto"] = []
    shortlisted = set(lens["members"]["featured"]) | set(lens["members"]["recommended"])
    for node in graph["nodes"]:
        if node["id"] not in shortlisted:
            node["use_cases"] = [item for item in node["use_cases"] if item["id"] != "sovereign-harness"]
    return json.dumps(graph).encode("utf-8")


def make_handler(assets: dict[str, bytes], state: dict):
    visuals = (REPO / "visuals").resolve()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, _format, *_args):
            pass

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path.startswith("/__assets__/"):
                name = path.removeprefix("/__assets__/")
                if name not in assets:
                    self.send_error(404)
                    return
                content, mime = assets[name], "application/javascript"
            elif path == "/graph-data.json":
                content = state["stale"] if state["old_data"] else state["current"]
                mime = "application/json"
                state["graph_requests"].append(dict(self.headers))
                etag = '"' + sha256(content).hexdigest() + '"'
                if self.headers.get("If-None-Match") == etag:
                    self.send_response(304)
                    self.send_header("ETag", etag)
                    self.send_header("Cache-Control", "max-age=600")
                    self.end_headers()
                    return
            else:
                target = (visuals / path.lstrip("/")).resolve()
                if not target.is_relative_to(visuals) or target.suffix not in {
                    ".html",
                    ".svg",
                    ".png",
                    ".json",
                }:
                    self.send_error(400)
                    return
                if not target.is_file():
                    self.send_error(404)
                    return
                content = target.read_bytes()
                mime = {
                    ".html": "text/html",
                    ".svg": "image/svg+xml",
                    ".png": "image/png",
                    ".json": "application/json",
                }[target.suffix]
                if target.suffix == ".html":
                    html = content.decode("utf-8")
                    for original, (name, _mirror, _viewer) in ASSETS.items():
                        html = html.replace(original, "/__assets__/" + name)
                    if not state["fixed_loader"]:
                        html = html.replace("fetch(dataUrl, {cache: 'no-cache'})", "fetch(dataUrl)")
                    content = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") else ""))
            self.send_header("Cache-Control", "max-age=600" if path == "/graph-data.json" else "no-cache")
            self.send_header("Content-Length", str(len(content)))
            if path == "/graph-data.json":
                self.send_header("ETag", '"' + sha256(content).hexdigest() + '"')
            self.end_headers()
            self.wfile.write(content)

    return Handler


def browser_page(playwright, channel: str, profile: Path, viewport: dict):
    context = playwright.chromium.launch_persistent_context(
        str(profile),
        channel=None if channel == "chromium" else channel,
        headless=True,
        chromium_sandbox=True,
        viewport=viewport,
        color_scheme="dark",
        reduced_motion="reduce",
        accept_downloads=False,
    )
    context.add_init_script("""
        if (location.protocol === 'http:') {
            localStorage.setItem('oha-seen-onboarding', '1');
            localStorage.setItem('oha-seen-onboarding-3d', '1');
            localStorage.setItem('oha-theme', 'dark');
        }
    """)
    page = context.new_page()
    session = context.new_cdp_session(page)
    session.send("Network.enable")
    session.send("Network.setBlockedURLs", {"urls": ["https://*"]})
    return context, page


def verify_cache(
    playwright, channel: str, profiles: Path, base: str, state: dict, expected: int
) -> list[dict]:
    from playwright.sync_api import expect

    results = []
    for viewer in ("index.html", "2d.html"):
        context, page = browser_page(
            playwright, channel, profiles / ("cache-" + viewer), {"width": 1600, "height": 1000}
        )
        try:
            state["old_data"], state["fixed_loader"] = True, False
            page.goto(base + viewer + "?cache-test=first")
            count = page.locator('.lens-card[data-id="sovereign-harness"] .lens-count')
            stale_count = sum(
                len(ids)
                for ids in next(
                    item
                    for item in json.loads(state["stale"])["use_cases"]
                    if item["id"] == "sovereign-harness"
                )["members"].values()
            )
            expect(count).to_have_text(f"{stale_count} entries", timeout=30_000)
            requests = len(state["graph_requests"])
            state["old_data"] = False
            page.goto(base + viewer + "?cache-test=stale")
            expect(count).to_have_text(f"{stale_count} entries", timeout=30_000)
            if len(state["graph_requests"]) != requests:
                raise ValueError(f"Warm-cache baseline did not reproduce cached data: {viewer}")
            state["fixed_loader"] = True
            page.goto(base + viewer + "?cache-test=fixed")
            expect(count).to_have_text(f"{expected} entries", timeout=30_000)
            if len(state["graph_requests"]) <= requests:
                raise ValueError(f"Fixed loader did not revalidate data: {viewer}")
            results.append({"viewer": viewer, "stale_count": stale_count, "revalidated_count": expected})
            print(f"Warm-cache browser verified: {viewer} {stale_count} -> {expected}")
        finally:
            context.close()
    state["old_data"], state["fixed_loader"] = False, True
    return results


def main(argv: list[str] | None = None) -> int:
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=["msedge", "chromium"], default="msedge")
    args = parser.parse_args(argv)
    if build_frontdoor(["--metadata-only"]) != 0:
        raise ValueError("Viewer metadata preparation failed")
    snapshot = load_snapshot()
    assets, asset_provenance = verified_assets()
    graph_text = (REPO / "visuals" / "graph-data.json").read_text(encoding="utf-8")
    state = {
        "current": graph_text.encode("utf-8"),
        "stale": stale_fixture(graph_text),
        "old_data": False,
        "fixed_loader": True,
        "graph_requests": [],
    }
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(assets, state))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    scratch = REPO / ".tmp-discovery"
    scratch.mkdir(exist_ok=True)
    previews = {}
    try:
        with (
            TemporaryDirectory(prefix="atlas-previews-", dir=scratch) as temporary,
            sync_playwright() as playwright,
        ):
            profiles = Path(temporary)
            cache_results = verify_cache(
                playwright, args.channel, profiles, base, state, len(snapshot.candidates)
            )
            context, page = browser_page(
                playwright, args.channel, profiles / "capture", {"width": 1600, "height": 1000}
            )
            try:
                for key, (relative, _url, _label) in PREVIEWS.items():
                    target_url = "sovereignty.html?scoutTheme=light" if key == "evidence" else "index.html"
                    if key == "sovereign":
                        target_url += "#lens=sovereign-harness"
                    page.goto(base + target_url)
                    if key == "evidence":
                        expect(page.locator("#level")).to_have_value("source-reviewed", timeout=30_000)
                        expect(page.locator("#count")).to_contain_text(
                            f"{snapshot.source_reviewed} of {snapshot.total} catalog entries", timeout=30_000
                        )
                        expect(page.locator("#results > article")).to_have_count(snapshot.source_reviewed)
                    else:
                        expect(
                            page.locator('.lens-card[data-id="sovereign-harness"] .lens-count')
                        ).to_have_text(f"{len(snapshot.candidates)} entries", timeout=30_000)
                        expect(page.locator("#filter-visible")).to_have_text(
                            f"{len(snapshot.candidates) if key == 'sovereign' else snapshot.total} visible",
                            timeout=30_000,
                        )
                    page.wait_for_timeout(5000)
                    target = REPO / "visuals" / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(target), full_page=False)
                    previews[key] = {
                        "path": relative,
                        "sha256": sha256(target.read_bytes()).hexdigest(),
                        "viewport": {"width": 1600, "height": 1000},
                    }
                    print(f"Captured {relative}")
                page.set_viewport_size({"width": 390, "height": 844})
                for path in (
                    "index.html#lens=sovereign-harness",
                    "2d.html#lens=sovereign-harness",
                    "sovereignty.html?scoutTheme=light",
                ):
                    page.goto(base + path)
                    if path.startswith("sovereignty.html"):
                        expect(page.locator("#count")).to_contain_text(
                            f"{snapshot.source_reviewed} of {snapshot.total} catalog entries", timeout=30_000
                        )
                    else:
                        expect(page.locator("#filter-visible")).to_have_text(
                            f"{len(snapshot.candidates)} visible", timeout=30_000
                        )
                    page.wait_for_timeout(1000)
                    if not page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth"):
                        raise ValueError(f"Mobile horizontal overflow: {path}")
                print("Mobile layouts verified without horizontal overflow.")
            finally:
                context.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    metadata = {
        "captured_at": datetime.now(UTC).isoformat(),
        "coverage": {
            "entries": snapshot.total,
            "edges": snapshot.edges,
            "candidates": len(snapshot.candidates),
            "assessments": snapshot.source_reviewed,
        },
        "source_data_revision": snapshot.revision,
        "rendering": "Isolated sandboxed browser; loopback files; verified local JS; "
        "system fonts; HTTPS blocked.",
        "browser_channel": args.channel,
        "assets": asset_provenance,
        "cache_regression": cache_results,
        "previews": previews,
    }
    atomic_write_text(REPO / "visuals" / "previews.json", json.dumps(metadata, indent=2) + "\n")
    return build_frontdoor([])


if __name__ == "__main__":
    raise SystemExit(main())
