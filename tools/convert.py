#!/usr/bin/env python3
"""Convert the exploring_* MkDocs Material pages into this site's Markdown.

The old repos are only read. Articles go to src/content/<section>/<old path>.md
and their figures to public/images/<section>/. The pages to convert, and the
section or topic that replaces each old overview, come from sections.json.

    python3 tools/convert.py --dry-run   # convert in memory, report, write nothing
    python3 tools/convert.py             # write src/content and public/images
    python3 tools/convert.py --drafts    # the unpublished articles, to drafts/ (never built)

What it rewrites: admonitions become ::: directives; content tabs become
::::tabs; figures become HTML; card grids become :::grid (:::recap under
Quick Recap); icon shortcodes go; the generated pathway roadmap goes (the site
draws its own place markers); links to any old site become links here. Code
annotation marks `(1)!` are kept: remark-learn pairs them with their list.
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT.parent
DATA = json.loads((ROOT / "src/data/sections.json").read_text())
SECTIONS, GUESTS = DATA["sections"], DATA["guests"]
REPO = {k: v["repo"] for k, v in {**SECTIONS, **GUESTS}.items()}

ARTICLES = sorted({
    tuple(p[1:].split("/", 1)) if p.startswith("/") else (key, p)
    for key, s in SECTIONS.items() for t in s["topics"] for p in t["pages"]
})
KNOWN = set(ARTICLES)
OVERVIEWS = {(k, old): f"/{k}/{topic}/" for k, s in SECTIONS.items() for old, topic in s["old"].items()}
HOMES = {**{k: f"/{k}/" for k in SECTIONS}, **{k: f"/{g['home']}/{g['topic']}/" for k, g in GUESTS.items()}}

LEVELS = {"day_one": "Day One", "essentials": "Essentials", "efficiency": "Efficiency"}
ICON = re.compile(r":(?:material|octicons|fontawesome|simple)-[\w-]+:(?:\{[^}]*\})?[ ]*")
ADMONITION = re.compile(r'^(?P<ind> *)(?P<kind>!!!|\?\?\?\+?) (?P<type>[a-z]+)(?: "(?P<title>.*)")?\s*$')
TAB = re.compile(r'^(?P<ind> *)=== "(?P<name>.+)"\s*$')
FENCE = re.compile(r"^(?P<ind> *)(?P<mark>`{3,}|~{3,}) *(?P<info>.*)$")
IMAGE = re.compile(r'!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\)(?:\{[^}]*?(?:width="?(?P<w>\d+))?[^}]*\})?')
GRID = re.compile(r'^(?P<ind> *)<div class="grid cards[^"]*" markdown>\s*$')
problems: list[str] = []


def draft_slug(page: str) -> str:
    """There is no Mastery level here: what was drafted for it is Efficiency."""
    return re.sub(r"^mastery/", "efficiency/", page)


def find_drafts() -> list[tuple[str, str]]:
    """Every article in the old repos that was never published. Overviews and home pages aren't articles."""
    out = []
    for key, repo in REPO.items():
        docs = SRC / repo / "docs"
        for f in sorted(docs.rglob("*.md")):
            page = str(f.relative_to(docs)).removesuffix(".md")
            if "/" in page and "overview" not in page and (key, page) not in KNOWN:
                out.append((key, page))
    return out


DRAFTS = find_drafts()
DRAFT_URLS = {(k, p): f"/{k}/{draft_slug(p)}/" for k, p in DRAFTS}


def target(url: str, section: str, page: str) -> str:
    """Where a link on an old page should go now."""
    if url.startswith("#"):
        return url
    origin = section
    m = re.match(r"https?://(\w+)\.bradpenney\.io(?:/(.*))?$", url)
    if m and m.group(1) in REPO:
        section, path = m.group(1), m.group(2) or ""
    elif re.match(r"[a-z]+:", url):
        return url
    elif url.startswith("/"):
        path = url[1:]
    else:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(page), url.partition("#")[0])) + "#" + url.partition("#")[2]
    path, _, anchor = path.partition("#")
    slug = re.sub(r"(^|/)index$", "", path.strip("/").removesuffix(".md"))
    frag = f"#{anchor}" if anchor else ""
    if slug in ("", "."):
        return HOMES[section]
    if (section, slug) in KNOWN:
        return f"/{section}/{slug}/{frag}"
    if (section, slug) in OVERVIEWS:
        return OVERVIEWS[section, slug]
    if (section, slug) in DRAFT_URLS and (origin, page) in DRAFT_URLS:  # one draft to another
        return DRAFT_URLS[section, slug] + frag
    problems.append(f"{section_page(section, page)}: link to {url} has no page here")
    return url


def section_page(section: str, page: str) -> str:
    return f"{section}/{page}"


def dedent(lines: list[str], n: int) -> list[str]:
    return [l[n:] if l[:n].strip() == "" else l.lstrip() for l in lines]


def body_end(lines: list[str], start: int, indent: int) -> int:
    """The index after the block indented under the line at `start`."""
    i = start + 1
    while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) >= indent + 4):
        i += 1
    while i > start + 1 and not lines[i - 1].strip():
        i -= 1
    return i


def blocks(lines: list[str], recap: bool = False) -> tuple[list[str], int]:
    """Convert admonitions, tabs and card grids, however they nest. Returns the
    lines and how deep the directives go, since an outer one needs more colons."""
    out: list[str] = []
    deep = 0
    fence = None
    i = 0
    while i < len(lines):
        line = lines[i]
        f = FENCE.match(line)
        if fence:
            out.append(line)
            if f and f["mark"][0] == fence[0] and len(f["mark"]) >= len(fence) and not f["info"]:
                fence = None
            i += 1
            continue
        if f:
            info = re.sub(r'\s*linenums="\d+"', "", f["info"]).strip()
            fence = f["mark"]
            out.append(f"{f['ind']}{f['mark']}{info or 'text'}")
            i += 1
            continue
        if re.match(r"^#{1,6} ", line):
            recap = line.startswith("## Quick Recap")
        a, t, g = ADMONITION.match(line), TAB.match(line), GRID.match(line)
        if a:
            n = len(a["ind"])
            end = body_end(lines, i, n)
            inner, d = blocks(dedent(lines[i + 1:end], n + 4))
            colons = ":" * (3 + d)
            title = ICON.sub("", a["title"]).strip() if a["title"] else ""
            attrs = {"???": "{collapsed}", "???+": "{open}"}.get(a["kind"], "")
            body = [f"{colons}{a['type']}{f'[{title}]' if title else ''}{attrs}", *inner, colons]
            i = end
        elif t:
            n = len(t["ind"])
            tabs = []
            while i < len(lines):
                t = TAB.match(lines[i])
                if not t or len(t["ind"]) != n:
                    break
                end = body_end(lines, i, n)
                tabs.append((ICON.sub("", t["name"]).strip(), *blocks(dedent(lines[i + 1:end], n + 4))))
                i = end
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and (nxt := TAB.match(lines[j])) and len(nxt["ind"]) == n:
                    i = j
            d = max(x[2] for x in tabs) + 1
            colons = ":" * (3 + d)
            body = [f"{colons}tabs"]
            for name, inner, _ in tabs:
                body += [f"{colons[1:]}tab[{name}]", *inner, colons[1:]]
            body.append(colons)
        elif g:
            n = len(g["ind"])
            end = next(j for j in range(i, len(lines)) if lines[j].strip() == "</div>")
            inner, d = blocks(cards(dedent(lines[i + 1:end], n)))
            colons = ":" * (3 + d)
            body = [f"{colons}{'recap' if recap else 'grid'}", *inner, colons]
            i = end + 1
        else:
            out.append(line)
            i += 1
            continue
        out += [(" " * n + l) if l.strip() else "" for l in ["", *body, ""]]
        deep = max(deep, d + 1)
    return out, deep


def cards(lines: list[str]) -> list[str]:
    """A card grid's items: the rule between a card's title and its text goes."""
    return [("- " + l[4:] if l.startswith("-   ") else l[2:] if l.startswith("    ") else l)
            for l in lines if l.strip() != "---"]


def figures(text: str, section: str, page: str, images: set[str]) -> str:
    def place(src: str) -> str:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(page), src))
        images.add(path)
        return f"/images/{section}/{path.removeprefix('images/')}"

    def figure(m: re.Match) -> str:
        ind, block = m.group(1), m.group(2)
        img = IMAGE.search(block)
        if not img:
            problems.append(f"{section}/{page}: a figure with no image")
            return m.group(0)
        cap = re.search(r"<figcaption>(.*?)</figcaption>", block, re.S)
        width = f' width="{img["w"]}"' if img["w"] else ""
        alt = img["alt"].replace('"', "&quot;")
        out = ["<figure>", f'<img src="{place(img["src"])}" alt="{alt}"{width} loading="lazy">']
        if cap:
            out.append(f"<figcaption>{inline_html(' '.join(cap.group(1).split()), section, page)}</figcaption>")
        return "\n".join(ind + l for l in [*out, "</figure>"])

    text = re.sub(r"^( *)<figure markdown[^>]*>\n(.*?)\n *</figure>", figure, text, flags=re.S | re.M)
    return IMAGE.sub(lambda m: m.group(0) if re.match(r"[a-z]+:|/", m["src"]) else f"![{m['alt']}]({place(m['src'])})", text)


def inline_html(md: str, section: str, page: str) -> str:
    """A caption's inline Markdown, written as HTML because it sits in an HTML block."""
    md = re.sub(r"`([^`]+)`", lambda m: "<code>" + m[1].replace("&", "&amp;").replace("<", "&lt;") + "</code>", md)
    md = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{target(m[2], section, page)}">{m[1]}</a>', md)
    md = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", md)
    return re.sub(r"(?<![\w*])[*_](?=\S)(.+?)(?<=\S)[*_](?![\w*])", r"<em>\1</em>", md)


SITES = {"k8s": "Kubernetes", "linux": "Linux", "cs": "Computer Science", "gitops": "GitOps", "python": "Python",
         "networking": "Networking", "tools": "Dev Tools", "containers": "Containers", "c": "C"}


def one_site(line: str) -> str:
    """The old sites called each other sites; here they are sections of one."""
    line = re.sub(r" \((%s)\.bradpenney\.io\)(?=\**\])" % "|".join(SITES), lambda m: f" ({SITES[m[1]]})", line)
    line = re.sub(r"\b([Oo]n|of) the (CS|%s) site\b" % "|".join(SITES.values()),
                  lambda m: {"on": "in", "On": "In"}.get(m[1], m[1]) + f" the {SITES['cs'] if m[2] == 'CS' else m[2]} section", line)
    return line


def prose(lines: list[str], section: str, page: str) -> list[str]:
    """Links, icons, attribute lists, keys and math, everywhere but in code."""
    out, fence = [], None
    for line in lines:
        f = FENCE.match(line)
        if fence:
            out.append(line)
            if f and f["mark"][0] == fence[0] and len(f["mark"]) >= len(fence) and not f["info"]:
                fence = None
            continue
        if f:
            fence = f["mark"]
            out.append(line)
            continue
        bits = re.split(r"(`+[^`]+`+)", line)  # inline code is left alone
        for k in range(0, len(bits), 2):
            b = ICON.sub("", bits[k])
            b = re.sub(r"\+\+([a-z0-9+\"-]+)\+\+", lambda m: "+".join(f"<kbd>{x.strip(chr(34)).capitalize()}</kbd>" for x in m[1].split("+")), b)
            b = re.sub(r"(\]\([^)]*\)|\*\*)\{[:.#][^}\n]*\}", r"\1", b)
            b = re.sub(r"\\\((.+?)\\\)", r"$$\1$$", b)
            if section == "cs":  # single-dollar math; the other sections' dollars are shell variables
                b = re.sub(r"(?<![\\$])\$(?=[^\s$])([^$\n]+?)(?<=\S)\$(?![\d$])", r"$$\1$$", b)
            bits[k] = b
        line = one_site("".join(bits))
        line = re.sub(r"\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)",
                      lambda m: m[0] if m[1].startswith("/images/") else f"]({target(m[1], section, page)}{m[2]})", line)
        ind = line[: len(line) - len(line.lstrip())]
        if m := re.match(r"^\s*\\\[(.*?)\\\]\s*$", line):
            out += [f"{ind}$$", f"{ind}{m[1].strip()}", f"{ind}$$"]
        elif re.match(r"^\s*\\[\[\]]\s*$", line):
            out.append(f"{ind}$$")
        elif line.strip() != "---":
            out.append(line)
    return out


def convert(section: str, page: str) -> tuple[str, set[str]]:
    text = (SRC / REPO[section] / "docs" / f"{page}.md").read_text()
    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S) or re.match(r"()", text)
    body = text[fm.end():]
    meta = {k: v.strip().strip("\"'") for k, v in re.findall(r"^(date|title|description): *(.+)$", fm[1], re.M)}
    if (section, page) in DRAFT_URLS:
        meta = {"title": "", "description": "", "date": ""} | meta
    body = re.sub(r"<!-- PATHWAY_ROADMAP:START -->.*?<!-- PATHWAY_ROADMAP:END -->\n?", "", body, flags=re.S)
    body = re.sub(r"^<!--.*?-->\n?", "", body, flags=re.S | re.M)
    body = re.sub(r'^<div class="credential-table" markdown>\n(.*?)\n</div>$', r"\1", body, flags=re.S | re.M)
    h1 = re.search(r"^# (.+)$", body, re.M)
    if not h1:  # some early drafts are only notes
        heading = meta["title"] or page.split("/")[-1].replace("_", " ").capitalize()
    else:
        heading = h1[1]
        body = body[:h1.start()] + body[h1.end():]
    images: set[str] = set()
    body = figures(body, section, page, images)
    lines, _ = blocks(body.splitlines())
    body = re.sub(r"\n{3,}", "\n\n", "\n".join(prose(lines, section, page))).strip() + "\n"
    body = body.replace("#718096", "#a9b6c6")  # a caption grey meant for the old background
    level = LEVELS.get(draft_slug(page).split("/")[0], "Essentials")
    q = lambda s: json.dumps(s, ensure_ascii=False)
    head = [f"title: {q(meta['title'])}", f"heading: {q(ICON.sub('', heading).strip())}", f"description: {q(meta['description'])}",
            f"date: {q(meta['date'])}", f"level: {level}"]
    for left in re.findall(r"^ *(?:!!!|\?\?\?|=== \").*$|--8<--.*$|markdown>", body, re.M):
        problems.append(f"{section}/{page}: left over: {left.strip()[:80]}")
    return "---\n" + "\n".join(head) + "\n---\n\n" + body, images


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="convert and report; write nothing")
    ap.add_argument("--drafts", action="store_true", help="convert the unpublished articles instead, to drafts/")
    args = ap.parse_args()
    count = 0
    todo = DRAFTS if args.drafts else ARTICLES
    texts, media = (ROOT / "drafts", ROOT / "drafts/images") if args.drafts else (ROOT / "src/content", ROOT / "public/images")
    for section, page in todo:
        text, images = convert(section, page)
        count += len(images)
        pairs = [(SRC / REPO[section] / "docs" / i, media / section / i.removeprefix("images/")) for i in sorted(images)]
        for src, _ in pairs:
            if not src.exists():
                problems.append(f"{section}/{page}: missing image {src}")
        if args.dry_run:
            continue
        dest = texts / section / f"{draft_slug(page)}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text)
        for src, out in pairs:
            if args.drafts and not src.exists():
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out)
    print(f"{len(todo)} {'drafts' if args.drafts else 'articles'}, {count} images")
    for p in dict.fromkeys(problems):
        print("  !", p)
    return 1 if problems and not args.drafts else 0  # a draft may point at things not written yet


if __name__ == "__main__":
    sys.exit(main())
