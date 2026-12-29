#!/usr/bin/env python3
"""HTML/CSS checks for the shipped V14 static sites. Stdlib only."""

from __future__ import annotations

import html
import html.parser
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
HOSTS = {
    "main": ROOT / "site" / "main",
    "apps": ROOT / "site" / "apps",
}
SCRIPT_RE = re.compile(r"<script\b([^>]*)>", re.I)
BLANK_RE = re.compile(r"""target\s*=\s*(['"]?)_blank\1""", re.I)
URL_ATTRS = {"href", "src", "action", "poster", "formaction", "cite", "data", "srcset"}
SUBRESOURCE_ATTRS = {"src", "poster", "data", "srcset"}
CTRL_RE = re.compile(r"[\x00-\x20\x7f]+")


def normalize_attr(value: str) -> str:
    return CTRL_RE.sub("", html.unescape(value)).lower()


class SecurityParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.problems: list[str] = []
        self.csp = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {name.lower(): (value or "") for name, value in attrs}
        if tag == "meta" and attr_map.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = attr_map.get("content", "")
        for name, value in attrs:
            lname = name.lower()
            if lname.startswith("on"):
                self.problems.append(f"event handler {lname}")
            if lname == "srcdoc":
                self.problems.append("srcdoc attribute")
            if value is None:
                continue
            norm = normalize_attr(value)
            if lname in URL_ATTRS and "javascript:" in norm:
                self.problems.append("javascript: URL")
            mixed = lname in SUBRESOURCE_ATTRS or (tag == "link" and lname == "href")
            if mixed and norm.startswith("http://"):
                self.problems.append("mixed-content http:// subresource")


def security_problems(text: str) -> list[str]:
    parser = SecurityParser()
    parser.feed(text)
    parser.close()
    return parser.problems
HREF_RE = re.compile(r"""\b(?:href|src|poster)\s*=\s*['"]([^'"]+)['"]""", re.I)


class _Collector(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.has_html = False
        self.has_head = False
        self.has_body = False
        self.has_title = False
        self._in_title = False
        self.title_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "html":
            self.has_html = True
        elif tag == "head":
            self.has_head = True
        elif tag == "body":
            self.has_body = True
        elif tag == "title":
            self.has_title = True
            self._in_title = True
        for name, value in attrs:
            if name == "id" and value:
                self.ids.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text += data


def resolve_existing(candidate: Path) -> Path | None:
    if candidate.is_file():
        return candidate
    if candidate.is_dir() and (candidate / "index.html").is_file():
        return candidate / "index.html"
    return None


def local_target(site: Path, page: Path, raw: str) -> Path | None:
    if raw.startswith(("mailto:", "tel:", "data:", "https://", "http://")):
        return None
    if raw.startswith("/theme"):
        return None
    parsed = urlparse(raw)
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path or path.startswith("#"):
        return None
    if path.startswith("/"):
        return site / path.lstrip("/")
    return (page.parent / path).resolve()


def check_host(name: str, site: Path, errors: list[str]) -> int:
    html_files = sorted(site.rglob("*.html"))
    if not html_files:
        errors.append(f"{name}: no HTML files")
        return 0
    css = site / "style.css"
    if css.is_file():
        css_text = css.read_text(encoding="utf-8")
        if "prefers-color-scheme" not in css_text:
            errors.append(f"{name}/style.css does not follow prefers-color-scheme")
        if "#theme" in css_text or "theme:checked" in css_text:
            errors.append(f"{name}/style.css still contains a theme toggle")
        if ".theme-choice" not in css_text:
            errors.append(f"{name}/style.css is missing the theme control")
    for theme_name in ("theme.css", "theme-system.css", "theme-light.css", "theme-dark.css"):
        if not (site / theme_name).is_file():
            errors.append(f"{name}/{theme_name} is missing")
    for page in html_files:
        rel = f"{name}/{page.relative_to(site).as_posix()}"
        text = page.read_text(encoding="utf-8")
        if BLANK_RE.search(text):
            errors.append(f"{rel}: target=_blank")
        for problem in security_problems(text):
            errors.append(f"{rel}: {problem}")
        scanner = SecurityParser()
        scanner.feed(text)
        scanner.close()
        if "script-src 'none'" not in scanner.csp:
            errors.append(f"{rel}: missing meta CSP with script-src 'none'")
        if page.name not in {"index.html", "404.html"}:
            errors.append(f"{rel}: page permalink file must be index.html")
        for raw in HREF_RE.findall(text):
            parsed = urlparse(raw)
            host = parsed.hostname or ""
            if parsed.path.endswith(".html") and (not parsed.scheme or host.endswith("moosematrix.com")):
                errors.append(f"{rel}: internal href ends in .html: {raw}")
        if 'id="theme"' in text or "Toggle dark mode" in text:
            errors.append(f"{rel}: old checkbox theme toggle remains")
        if 'class="theme-choice"' not in text or "/theme.css" not in text:
            errors.append(f"{rel}: missing theme control or /theme.css")
        if 'set=system' not in text or 'set=light' not in text or 'set=dark' not in text:
            errors.append(f"{rel}: theme control is missing System/Light/Dark links")
        for match in SCRIPT_RE.finditer(text):
            errors.append(f"{rel}: <script> tag")
        parser = _Collector()
        parser.feed(text)
        parser.close()
        if not (parser.has_html and parser.has_head and parser.has_body and parser.has_title and parser.title_text.strip()):
            errors.append(f"{rel}: missing html/head/body/title")
        dupes = {item for item in parser.ids if parser.ids.count(item) > 1}
        if dupes:
            errors.append(f"{rel}: duplicate ids {sorted(dupes)}")
        for raw in HREF_RE.findall(text):
            target = local_target(site, page, raw)
            if target is None:
                continue
            try:
                target.relative_to(site.resolve())
            except ValueError:
                errors.append(f"{rel}: link escapes site root {raw}")
                continue
            if resolve_existing(target) is None:
                errors.append(f"{rel}: broken local link {raw}")
    sitemap = site / "sitemap.xml"
    if sitemap.is_file():
        for loc in re.findall(r"<loc>([^<]+)</loc>", sitemap.read_text(encoding="utf-8")):
            if urlparse(loc).path.endswith(".html"):
                errors.append(f"{name}: sitemap entry ends in .html: {loc}")
    js_files = [p for p in site.rglob("*") if p.suffix.lower() in {".js", ".mjs", ".cjs"}]
    for path in js_files:
        errors.append(f"{name}: shipped JavaScript file {path.relative_to(site).as_posix()}")
    return len(html_files)


def main() -> int:
    errors: list[str] = []
    counts = []
    for name, site in HOSTS.items():
        counts.append(f"{name}={check_host(name, site, errors)}")
    if errors:
        print("\n".join(errors))
        return 1
    print("ok " + " ".join(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
