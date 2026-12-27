#!/usr/bin/env python3
"""Draw the link-preview images (1200 x 630): one for the site, one per section, one per article.

The site's and the sections' show the skyline standing on the amber surface, with the section's own layer lit.
An article's shows its heading and its first figure. Rerun after an article is added, renamed, or gets a new
first figure: only what changed is drawn again.

  python3 tools/og.py           draw what's missing or out of date
  python3 tools/og.py --all     draw everything again
  python3 tools/og.py --check   change nothing; exit 1 if anything is missing or out of date (the build runs this)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from hashlib import sha256
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public/og"
SEEN = ROOT / "src/data/og.json"  # what each image was drawn from
S = json.loads((ROOT / "src/data/sections.json").read_text())["sections"]
FONT = ROOT / "node_modules/@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2"
FIGURE = re.compile(r'<img src="(/images/[^"]+)"|!\[[^\]]*\]\((/images/[^)\s]+)')
BATCH = 8  # cards on one tall page, so the browser starts once for each eight
STYLE = """@font-face{font-family:A;src:url('FONT');font-weight:100 900;font-stretch:62% 125%}
body{margin:0;width:1200px;background:#161e29}
.card{width:1200px;height:630px;background:#161e29;font-family:A;color:#f3f6f9;overflow:hidden;position:relative}
h1{font-size:92px;font-stretch:122%;font-weight:750;letter-spacing:-.02em;margin:0;position:absolute;left:64px;top:52px}
h1.long{font-size:76px}p{position:absolute;left:66px;top:170px;font-size:31px;line-height:1.35;color:#a9b6c6;margin:0;width:560px}
.t{position:absolute;right:50px;bottom:262px;display:flex;gap:16px;align-items:end;transform:scale(.62);transform-origin:100% 100%}
b{border:4px solid #a9b6c6;border-bottom:0;display:block}
.s{position:absolute;left:0;right:0;bottom:232px;height:30px;background:#ffc35c}
.l{position:absolute;left:0;right:0;bottom:0;height:226px;display:flex;flex-direction:column;gap:5px}i{flex:1;display:block}
.art .s{bottom:62px;height:16px}.art .l{height:56px;gap:3px}
.art h2{position:absolute;left:60px;top:96px;width:500px;height:400px;margin:0;font-weight:750;font-stretch:116%;letter-spacing:-.015em;line-height:1.1;text-wrap:balance;display:flex;align-items:center}
.art.plain h2{width:1040px}
.art .sec{left:60px;top:44px;font-size:28px;font-weight:650;width:auto}
.art .site{left:auto;right:56px;top:44px;font-size:28px;font-weight:700;font-stretch:118%;color:#f3f6f9;width:auto}
.art .fig{position:absolute;left:592px;top:100px;width:552px;height:396px;display:flex;align-items:center;justify-content:center}
.art img{width:552px;height:396px;object-fit:contain}"""


def bands(lit: str | None) -> str:
    return "".join(f'<i style="background:{s["colour"]};opacity:{1 if lit in (None, k) else .2}"></i>' for k, s in S.items())


def cover(title: str, line: str, lit: str | None) -> str:
    tops = "".join(f'<b style="width:{w}px;height:{h}px"></b>' for w, h in ((150, 70), (240, 150), (120, 100), (200, 50), (140, 120)))
    return (f'<div class="card"><h1{"" if len(title) < 14 else " class=long"}>{escape(title)}</h1><p>{escape(line)}</p>'
            f'<div class=t>{tops}</div><div class=s></div><div class=l>{bands(lit)}</div></div>')


def article(section: str, heading: str, figure: Path | None) -> str:
    longest = max(len(w) for w in heading.split())
    size = min(66 if len(heading) < 34 else 56 if len(heading) < 56 else 47, int(500 / (longest * .66))) if figure else 84 if len(heading) < 40 else 70
    img = f'<div class=fig><img src="{figure.as_uri()}"></div>' if figure else ""
    return (f'<div class="card art{"" if figure else " plain"}"><p class=sec style="color:{S[section]["colour"]}">{escape(S[section]["name"])}</p><p class=site>Substrate</p>'
            f'<h2 style="font-size:{size}px"><span>{escape(heading)}</span></h2>{img}<div class=s></div><div class=l>{bands(section)}</div></div>')


def wanted() -> dict[str, tuple[str, str]]:
    """Each image's path, with its card and a mark that changes when the card or its figure does."""
    cards = {"home.png": (cover("Substrate", "Every flashy system runs on something. Learn to build what it runs on.", None), "")}
    cards |= {f"{k}.png": (cover(s["name"], s["blurb"], k), "") for k, s in S.items()}
    for key, s in S.items():
        for page in (p for t in s["topics"] for p in t["pages"]):
            pid = page[1:] if page.startswith("/") else f"{key}/{page}"
            text = (ROOT / "src/content" / f"{pid}.md").read_text()
            found = FIGURE.search(text)
            figure = ROOT / "public" / (found[1] or found[2]).lstrip("/") if found else None
            heading = json.loads(re.search(r'^heading: (".*")$', text, re.M)[1])
            cards[f"{pid}.jpg"] = (article(key, heading, figure), sha256(figure.read_bytes()).hexdigest() if figure else "")
    here = ROOT.as_uri()
    return {k: (html, sha256((STYLE + html.replace(here, "") + fig).encode()).hexdigest()[:16]) for k, (html, fig) in cards.items()}


def still(html: str, tmp: Path) -> str:
    """An animation starts on an empty screen, so show its last frame."""
    for uri in re.findall(r'src="(file://[^"]+\.gif)"', html):
        gif = Path(uri.removeprefix("file://"))
        png = tmp / f"{sha256(uri.encode()).hexdigest()[:12]}.png"
        subprocess.run(["magick", str(gif), "-coalesce", "-delete", "0--2", str(png)], check=True)
        html = html.replace(uri, png.as_uri())
    return html


def draw(jobs: list[tuple[str, str]]) -> None:
    chrome = sorted((Path.home() / ".cache/ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))[-1]
    with tempfile.TemporaryDirectory() as tmp:
        for at in range(0, len(jobs), BATCH):
            some = jobs[at:at + BATCH]
            src, shot = Path(tmp) / "cards.html", Path(tmp) / "cards.png"
            src.write_text(f"<!doctype html><meta charset=utf-8><style>{STYLE.replace('FONT', FONT.as_uri())}</style>{''.join(still(h, Path(tmp)) for _, h in some)}")
            subprocess.run([str(chrome), "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files", f"--window-size=1200,{630 * len(some)}",
                            "--virtual-time-budget=3000", f"--screenshot={shot}", src.as_uri()], check=True, capture_output=True)
            for i, (name, _) in enumerate(some):
                (OUT / name).parent.mkdir(parents=True, exist_ok=True)
                quality = ["-quality", "84", "-sampling-factor", "4:4:4"] if name.endswith("jpg") else []
                subprocess.run(["magick", str(shot), "-crop", f"1200x630+0+{630 * i}", "+repage", "-strip", *quality, str(OUT / name)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    want, seen = wanted(), json.loads(SEEN.read_text()) if SEEN.exists() else {}
    stale = [k for k, (_, mark) in want.items() if args.all or seen.get(k) != mark or not (OUT / k).is_file()]
    extra = [f for f in OUT.rglob("*.*") if f.relative_to(OUT).as_posix() not in want]
    if args.check:
        for k in stale + [f.relative_to(OUT).as_posix() for f in extra]:
            print(f"  ! share picture {k}: run python3 tools/og.py")
        print(f"share pictures: {len(want)}, {len(stale) + len(extra)} faults")
        return 1 if stale or extra else 0
    draw([(k, want[k][0]) for k in stale])
    for f in extra:
        f.unlink()
    SEEN.write_text(json.dumps({k: m for k, (_, m) in sorted(want.items())}, indent=1) + "\n")
    print(f"drew {len(stale)}, removed {len(extra)}, {len(want)} in all")
    return 0


if __name__ == "__main__":
    sys.exit(main())
