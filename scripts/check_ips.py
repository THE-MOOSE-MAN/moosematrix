#!/usr/bin/env python3
"""Fail if the tree contains a public/tailnet IP, IPv6 literal, SSH port, or MagicDNS name.
Reports file, line, and kind only. Never prints the matched value.
"""

from __future__ import annotations

import ipaddress
import re
import sys
from pathlib import Path

BINARY = {".woff2", ".woff", ".ttf", ".otf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".avif", ".zip", ".gz", ".tgz", ".mp4"}
SKIP_DIRS = {".git", "node_modules"}
IPV4 = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
IPV6 = re.compile(r"(?<![0-9A-Za-z_:.-])((?:[0-9A-Fa-f]{0,4}:){2,7}(?:[0-9A-Fa-f]{1,4}|\d{1,3}(?:\.\d{1,3}){3})?)(?![0-9A-Za-z_:-]|\.\d)")
PORT = re.compile(r"(?<![0-9A-Za-z])3377[7](?![0-9A-Za-z])")
TSNET = re.compile(r"(?<![a-z0-9-])(?:[a-z0-9-]+\.)*ts\.net(?![a-z0-9-])", re.I)


def allowed_v4(addr: ipaddress.IPv4Address) -> bool:
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_unspecified
        or addr.is_link_local
        or addr in ipaddress.ip_network("192.0.2.0/24")
        or addr in ipaddress.ip_network("198.51.100.0/24")
        or addr in ipaddress.ip_network("203.0.113.0/24")
    )


def allowed_v6(addr: ipaddress.IPv6Address) -> bool:
    return addr.is_unspecified or addr.is_loopback or addr in ipaddress.ip_network("2001:db8::/32") or addr in ipaddress.ip_network("3fff::/20")


def scan_text(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for i, line in enumerate(text.splitlines(), 1):
        for match in IPV4.finditer(line):
            parts = [int(x) for x in match.groups()]
            if any(n > 255 for n in parts):
                continue
            addr = ipaddress.IPv4Address(".".join(str(n) for n in parts))
            if addr in ipaddress.ip_network(".".join(["100", "64", "0", "0"]) + "/10"):
                hits.append((i, "tailnet-ipv4"))
            elif not allowed_v4(addr):
                start = match.start()
                if ' d="' in line[:start] or " d='" in line[:start]:
                    continue
                hits.append((i, "public-ipv4"))
        for match in IPV6.finditer(line):
            try:
                addr = ipaddress.IPv6Address(match.group(1))
            except ValueError:
                continue
            if not allowed_v6(addr):
                hits.append((i, "ipv6"))
        if PORT.search(line):
            hits.append((i, "ssh-port"))
        if TSNET.search(line):
            hits.append((i, "ts.net-name"))
    return hits


def walk(path: Path):
    if path.is_dir():
        for child in path.iterdir():
            if child.name in SKIP_DIRS:
                continue
            yield from walk(child)
    elif path.is_file() and path.suffix.lower() not in BINARY:
        yield path


def main() -> int:
    roots = [Path(p) for p in sys.argv[1:]] or [Path(".")]
    hits: list[str] = []
    for root in roots:
        for file in walk(root):
            try:
                text = file.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for line, kind in scan_text(text):
                hits.append(f"{file}:{line} ({kind})")
    if hits:
        print(f"IP check: {len(hits)} match(es) found (values not shown):")
        print("\n".join(hits))
        return 1
    print("IP check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
