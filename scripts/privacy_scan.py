#!/usr/bin/env python3
"""Advisory privacy scan for the static tree, zips, HTML, and image metadata.
Never prints denylist values. Fails closed if the term file is missing or empty.
"""

from __future__ import annotations

import base64
import html
import os
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]


def load_terms(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    terms = [part.strip() for chunk in raw.splitlines() for part in chunk.split(",")]
    terms = [term for term in terms if term]
    if not terms:
        raise SystemExit("privacy scan: term file empty")
    return terms


def forms(term: str) -> set[str]:
    encoded = {
        term,
        term.lower(),
        quote(term),
        quote(term, safe=""),
        html.escape(term),
        base64.b64encode(term.encode()).decode(),
        base64.b64encode(term.encode()).decode().rstrip("="),
    }
    return {item for item in encoded if item}


def scan_blob(label: str, blob: bytes, term_forms: list[tuple[int, set[str]]]) -> list[str]:
    hits: list[str] = []
    text = blob.decode("utf-8", "ignore")
    lowered = text.lower()
    decoded = unquote(text)
    for index, variants in term_forms:
        for variant in variants:
            if variant.lower() in lowered or variant in text or variant in decoded:
                hits.append(f"term #{index} in {label}")
                break
    return hits


def image_metadata(path: Path) -> bytes:
    data = path.read_bytes()
    # Keep printable metadata runs from JPEG/PNG/WebP without decoding pixels.
    return bytes(b if 32 <= b < 127 or b in (9, 10, 13) else 32 for b in data[:65536])


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: privacy_scan.py <term-file>", file=sys.stderr)
        return 2
    terms = load_terms(Path(sys.argv[1]))
    term_forms = [(i, forms(term)) for i, term in enumerate(terms, 1)]
    hits: list[str] = []
    scanned = 0
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or not path.is_file():
            continue
        scanned += 1
        rel = path.relative_to(ROOT).as_posix()
        suffix = path.suffix.lower()
        if suffix == ".zip":
            with zipfile.ZipFile(path) as archive:
                for info in archive.infolist():
                    hits.extend(scan_blob(f"{rel}:{info.filename}", archive.read(info), term_forms))
            continue
        if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}:
            hits.extend(scan_blob(rel + "#metadata", image_metadata(path), term_forms))
            continue
        hits.extend(scan_blob(rel, path.read_bytes(), term_forms))
    if scanned == 0:
        print("privacy scan: no files", file=sys.stderr)
        return 2
    if hits:
        print("privacy scan: hits (values withheld)")
        print("\n".join(hits))
        return 1
    print(f"privacy scan: clean ({scanned} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
