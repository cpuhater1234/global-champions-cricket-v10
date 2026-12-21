#!/usr/bin/env python3
"""Verify Unified 10.6 playable release artifact and record SHA-256 checksum."""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT_HTML = ROOT / "releases" / "playable" / "GCC-Unified-10.6.html"
SUMS_FILE = ROOT / "SHA256SUMS"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build106.py")], check=True)
    subprocess.run([sys.executable, str(ROOT / "tests" / "offseason.py")], check=True)

    content = OUT_HTML.read_text(encoding="utf-8")
    for marker in ("buildOffseasonViewModel", "dispatchOffseasonAction", "mountOffseasonHub", "ADVANCE_SEASON"):
        if marker not in content:
            raise RuntimeError(f"Release verification failed: missing {marker} in {OUT_HTML}")

    digest = sha256_file(OUT_HTML)
    rel_path = "releases/playable/GCC-Unified-10.6.html"
    existing = SUMS_FILE.read_text(encoding="utf-8").splitlines() if SUMS_FILE.exists() else []
    filtered = [line for line in existing if not line.endswith(rel_path)]
    filtered.append(f"{digest}  {rel_path}")
    SUMS_FILE.write_text("\n".join(filtered) + "\n", encoding="utf-8", newline="\n")

    print(f"Verified {rel_path}: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
