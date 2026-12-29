#!/usr/bin/env python3
"""Each fixture must be rejected by the HTML security parser."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_site import security_problems

FIXTURES = {
    "javascript-unquoted.html": "javascript: URL",
    "javascript-entity.html": "javascript: URL",
    "handler.html": "event handler",
    "srcdoc.html": "srcdoc",
    "mixed.html": "mixed-content",
}


def main() -> int:
    root = Path(__file__).resolve().parent / "fixtures"
    failed = 0
    for name, needle in FIXTURES.items():
        problems = security_problems((root / name).read_text(encoding="utf-8"))
        if not any(needle in item for item in problems):
            print(f"{name}: expected {needle}, got {problems}")
            failed = 1
    if failed:
        return 1
    print(f"ok {len(FIXTURES)} security fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
