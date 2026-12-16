#!/usr/bin/env python3
"""Build Unified 10.6 playable HTML by injecting Offseason Hub adapter, mount bridge, and Stitch UI."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE_HTML = ROOT / "releases" / "playable" / "GCC-Unified-10.5.html"
OUT_HTML = ROOT / "releases" / "playable" / "GCC-Unified-10.6.html"
ADAPTER_JS = ROOT / "src" / "adapters" / "offseason.js"
MOUNT_JS = ROOT / "src" / "adapters" / "offseasonMount.js"
STITCH_HTML = ROOT / "design" / "stitch" / "offseason.html"


def inline_module(js_text: str) -> str:
    lines = []
    for line in js_text.splitlines():
        if line.startswith("import "):
            continue
        if line.startswith("export function "):
            line = line.replace("export function ", "function ", 1)
        elif line.startswith("export "):
            line = line.replace("export ", "", 1)
        lines.append(line)
    return "\n".join(lines)


def build() -> Path:
    if not BASE_HTML.exists():
        raise FileNotFoundError(f"Missing baseline build: {BASE_HTML}")

    html = BASE_HTML.read_text(encoding="utf-8")
    adapter_code = inline_module(ADAPTER_JS.read_text(encoding="utf-8"))
    mount_code = inline_module(MOUNT_JS.read_text(encoding="utf-8"))

    stitch_block = ""
    if STITCH_HTML.exists():
        stitch_block = (
            '\n<template id="gcc-stitch-offseason-template">\n'
            + STITCH_HTML.read_text(encoding="utf-8")
            + "\n</template>\n"
        )

    injection = f"""{stitch_block}
<script id="gcc-unified-10-6-offseason">
(function() {{
{adapter_code}
{mount_code}
  window.GCCOffseason = {{
    buildOffseasonViewModel: buildOffseasonViewModel,
    dispatchOffseasonAction: dispatchOffseasonAction,
    mountOffseasonHub: mountOffseasonHub
  }};
}})();
</script>
"""
    if "</body>" in html:
        html = html.replace("</body>", injection + "\n</body>", 1)
    else:
        html += injection

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    return OUT_HTML


if __name__ == "__main__":
    out = build()
    print(f"Built {out} ({out.stat().st_size} bytes)")
    sys.exit(0)
