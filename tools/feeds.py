#!/usr/bin/env python3
"""Write dist/sitemap.xml, dist/feed.xml and a feed per section, from the built pages.  Runs after astro build."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = "https://" + re.search(r"HOST = '([^']+)'", (ROOT / "src/data/site.mjs").read_text())[1]
NAME = re.search(r"NAME = '([^']+)'", (ROOT / "src/data/site.mjs").read_text())[1]
SECTIONS = json.loads((ROOT / "src/data/sections.json").read_text())["sections"]


def feed(path: str, title: str, about: str, items: list[dict]) -> None:
    body = "".join(f"<item><title>{escape(i['title'])}</title><link>{SITE}/{i['id']}/</link><guid>{SITE}/{i['id']}/</guid>"
                   f"<pubDate>{format_datetime(i['date'])}</pubDate><description>{escape(i['description'])}</description></item>\n" for i in items)
    (DIST / path).write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
                             f'<title>{escape(title)}</title><link>{SITE}/{path.rpartition("/")[0]}</link><description>{escape(about)}</description>'
                             f'<atom:link href="{SITE}/{path}" rel="self" type="application/rss+xml"/>\n{body}</channel></rss>\n')


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    items = []
    for key, s in SECTIONS.items():
        for t in s["topics"]:
            for p in t["pages"]:
                pid = p[1:] if p.startswith("/") else f"{key}/{p}"
                head = (ROOT / "src/content" / f"{pid}.md").read_text().split("\n---\n", 1)[0]
                meta = {k: json.loads(v) for k, v in re.findall(r'^(\w+): (".*")$', head, re.M)}
                date = datetime.fromisoformat(meta["date"][:16]).replace(tzinfo=timezone.utc)
                items.append({"id": pid, "section": key, "title": meta["title"], "description": meta["description"], "date": date})
    items.sort(key=lambda i: i["date"], reverse=True)
    feed("feed.xml", NAME, "Secure, resilient platforms from first principles.", items[:30])
    for key, s in SECTIONS.items():
        feed(f"{key}/feed.xml", f"{NAME}: {s['name']}", s["blurb"], [i for i in items if i["section"] == key][:30])
    skip = {"search", "reading-log"}
    rels = sorted(r for f in DIST.rglob("index.html") if (r := f.parent.relative_to(DIST).as_posix()) not in skip)
    rels = [r for r in rels if f'rel="canonical" href="{SITE}/' in (DIST / r / "index.html").read_text()]  # not the ones an old site still owns
    urls = "".join(f"<url><loc>{SITE}/{'' if r == '.' else r + '/'}</loc></url>\n" for r in rels)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    print(f"feeds: 1 + {len(SECTIONS)}; sitemap: {len(rels)} pages")


if __name__ == "__main__":
    main()
