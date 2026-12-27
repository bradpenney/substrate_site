#!/usr/bin/env python3
"""Check the built site in dist/: every internal link, #anchor and image
resolves, no id repeats, and no old Material syntax shows in the text. Also that
nothing ships unreviewed: an article the old sites never published needs a
`reviewed: YYYY-MM-DD` line in its front matter, which is Brad's to give.

    python3 tools/audit.py    # read-only; exit 1 on any fault
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

DIST = Path(__file__).resolve().parent.parent / "dist"
LEFT = re.compile(r':(?:material|octicons|fontawesome)-|!!! |\?\?\? |=== "|\(\d+\)!|:::|--8<--|\{: ?\.|\*\*\[')


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.links: list[str] = []
        self.text: list[str] = []
        self.skip: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("pre", "code", "script", "style", "annotation"):
            self.skip.append(tag)
        if a.get("id"):
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])

    def handle_endtag(self, tag):
        if self.skip and self.skip[-1] == tag:
            self.skip.pop()

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)


# Answered by worker/index.js and by Cloudflare Access, not by a file in dist/.
SERVED = {"/api/login", "/api/progress", "/cdn-cgi/access/logout"}


def main() -> int:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    pages = {}
    for f in DIST.rglob("*.html"):
        p = Page()
        p.feed(f.read_text())
        pages["/" + str(f.relative_to(DIST)).removesuffix("index.html")] = p
    faults, links = [], 0
    root = DIST.parent
    live = {f"/{k}{p}" for k, s in json.loads((root / "src/data/old_urls.json").read_text()).items() for p in s["pages"]}
    for f in (root / "src/content").rglob("*.md"):
        url = f"/{f.relative_to(root / 'src/content')}".removesuffix(".md") + "/"
        head = f.read_text().split("\n---\n")[0]
        moved = re.search(r'^split_from: "([^"]+)"', head, re.M)
        if url not in live and not (moved and f"/{moved[1]}/" in live) and not re.search(r'^reviewed: "?\d{4}-\d\d-\d\d', head, re.M):
            faults.append(f"{url}: never published before, and not marked reviewed")
    for path, p in sorted(pages.items()):
        for i in {i for i in p.ids if p.ids.count(i) > 1}:
            faults.append(f"{path}: id {i!r} repeats")
        for m in LEFT.finditer("".join(p.text)):
            t = "".join(p.text)
            faults.append(f"{path}: old syntax shows: {t[max(0, m.start() - 20):m.end() + 40]!r}")
        for link in set(p.links):
            u = urlparse(link)
            if u.scheme or u.netloc:
                continue
            links += 1
            dest = unquote(u.path) or path
            if dest in SERVED:
                continue
            if dest in pages:
                if u.fragment and unquote(u.fragment) not in pages[dest].ids:
                    faults.append(f"{path}: no #{u.fragment} on {dest}")
            elif not (DIST / dest.lstrip("/")).is_file():
                faults.append(f"{path}: {link} does not exist")
    print(f"{len(pages)} pages, {links} internal links, {len(faults)} faults")
    for f in faults:
        print("  !", f)
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
