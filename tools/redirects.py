#!/usr/bin/env python3
"""Old addresses, page by page, to their new ones.

One Cloudflare rule per old host adds the old subdomain's name in front of the path
(k8s.bradpenney.io/x/ -> substrate.bradpenney.io/k8s/x/), so an article needs nothing here.
public/_redirects covers what isn't a page any more: the old overviews, now topics; the 29
addresses the old sites were already redirecting; images; feeds; and the C site's front page.

    python3 tools/redirects.py --refresh   # re-read the live sitemaps and the old repos' stubs (before cutover)
    python3 tools/redirects.py --check     # every old address reaches a built page in at most one hop (after a build)
    python3 tools/redirects.py --live [section ...]   # request each old address for real (after a section's cutover)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
OLD = ROOT / "src/data/old_urls.json"
RULES = ROOT / "public/_redirects"
DATA = json.loads((ROOT / "src/data/sections.json").read_text())["sections"]
REPOS = {**{k: s["repo"] for k, s in DATA.items()}, "c": "exploring_c"}
SITE = "https://" + re.search(r"HOST = '([^']+)'", (ROOT / "src/data/site.mjs").read_text())[1]


def refresh() -> None:
    old = {}
    for key, repo in REPOS.items():
        with urllib.request.urlopen(f"https://{key}.bradpenney.io/sitemap.xml", timeout=30) as r:
            pages = [urlsplit(u).path for u in re.findall(r"<loc>([^<]+)</loc>", r.read().decode())]
        docs = ROOT.parent / repo / "docs"
        stubs = {}
        for f in subprocess.run(["git", "ls-files", "docs"], cwd=docs.parent, capture_output=True, text=True, check=True).stdout.split():
            if f.endswith("/index.html"):
                to = re.search(r'canonical" href="https://[a-z0-9]+\.bradpenney\.io([^"]+)', (docs.parent / f).read_text())
                if not to:
                    raise SystemExit(f"{repo}/{f}: a stub with no canonical")
                stubs["/" + f.removeprefix("docs/").removesuffix("index.html")] = to[1]
        old[key] = {"pages": sorted(pages), "stubs": stubs}
    OLD.write_text(json.dumps(old, indent=1) + "\n")


def rules() -> dict[str, str]:
    old = json.loads(OLD.read_text())
    out = {"/c/": "/cs/c/"}
    for key, s in DATA.items():
        for page, topic in s.get("old", {}).items():
            out[f"/{key}/{page}/"] = f"/{key}/{topic}/"
    for key, o in old.items():
        for frm, to in o["stubs"].items():
            out[f"/{key}{frm}"] = out.get(f"/{key}{to}", f"/{key}{to}")
    return out


def write() -> None:
    lines = [f"{a} {b} 301" for a, b in rules().items()]
    for key in REPOS:
        lines.append(f"/{key}/images/* /images/{key}/:splat 301")
        home = "cs" if key == "c" else key
        lines += [f"/{key}/{f}.xml /{home}/feed.xml 301" for f in ("feed_rss_created", "feed_rss_updated")]
        lines.append(f"/{key}/sitemap.xml /sitemap.xml 301")
    RULES.write_text("# written by tools/redirects.py\n" + "\n".join(lines) + "\n")


def built(path: str) -> bool:
    return (DIST / path.strip("/") / "index.html").is_file()


def check() -> int:
    r, bad, n = rules(), [], 0
    for key, o in json.loads(OLD.read_text()).items():
        for path in [*o["pages"], *o["stubs"]]:
            n += 1
            new = f"/{key}{path}"
            if new in r and built(new):
                bad.append(f"{new}: both a page and a redirect")
            if not built(r.get(new, new)):
                bad.append(f"{key}.bradpenney.io{path} -> {r.get(new, new)}: no such page")
    print("\n".join(bad) or f"redirects: all {n} old addresses reach a page")
    return bool(bad)


class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def status(url: str) -> tuple[int, str]:
    try:
        with urllib.request.build_opener(NoFollow).open(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "substrate-check"}), timeout=30) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location", "")


def live(keys: list[str]) -> int:
    r = rules()
    jobs = [(k, p) for k, o in json.loads(OLD.read_text()).items() if not keys or k in keys for p in [*o["pages"], *o["stubs"]]]

    def one(job: tuple[str, str]) -> str:
        key, path = job
        code, to = status(f"https://{key}.bradpenney.io{path}")
        if code != 301 or to != f"{SITE}/{key}{path}":
            return f"{key}.bradpenney.io{path}: {code} {to}"
        want = r.get(f"/{key}{path}")
        if want:
            code, to = status(SITE + f"/{key}{path}")
            if code != 301 or urlsplit(to).path != want:
                return f"/{key}{path}: {code} {to}, want {want}"
        code, _ = status(SITE + (want or f"/{key}{path}"))
        return "" if code == 200 else f"{want or path}: {code}"

    with ThreadPoolExecutor(8) as ex:
        bad = [b for b in ex.map(one, jobs) if b]
    print("\n".join(bad + [f"live: {len(jobs) - len(bad)} of {len(jobs)} old addresses reach a working page"]))
    return bool(bad)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--refresh", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--live", nargs="*", metavar="section")
    a = ap.parse_args()
    if a.refresh:
        refresh()
        write()
        return 0
    return check() if a.check else live(a.live)


if __name__ == "__main__":
    sys.exit(main())
