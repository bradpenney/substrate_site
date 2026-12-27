#!/usr/bin/env python3
"""Draw the link-preview images (1200 x 630): public/og/home.png and one per section.

The skyline stands on the amber surface; under it are the layers, with the section's own lit.
Rerun after a colour or name changes. PNG output differs by renderer, so there is no --check.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = sorted((Path.home() / ".cache/ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))[-1]
S = json.loads((ROOT / "src/data/sections.json").read_text())["sections"]
F = (ROOT / "node_modules/@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2").as_uri()


def page(title: str, line: str, lit: str | None) -> str:
    bands = "".join(f'<i style="background:{s["colour"]};opacity:{1 if lit in (None, k) else .2}"></i>' for k, s in S.items())
    tops = "".join(f'<b style="width:{w}px;height:{h}px"></b>' for w, h in ((150, 70), (240, 150), (120, 100), (200, 50), (140, 120)))
    return f"""<!doctype html><meta charset=utf-8><style>@font-face{{font-family:A;src:url('{F}');font-weight:100 900;font-stretch:62% 125%}}
body{{margin:0;width:1200px;height:630px;background:#161e29;font-family:A;color:#f3f6f9;overflow:hidden;position:relative}}
h1{{font-size:{92 if len(title) < 14 else 76}px;font-stretch:122%;font-weight:750;letter-spacing:-.02em;margin:0;position:absolute;left:64px;top:52px}}
p{{position:absolute;left:66px;top:170px;font-size:31px;line-height:1.35;color:#a9b6c6;margin:0;width:560px}}
.t{{position:absolute;right:50px;bottom:262px;display:flex;gap:16px;align-items:end;transform:scale(.62);transform-origin:100% 100%}}
b{{border:4px solid #a9b6c6;border-bottom:0;display:block}}
.s{{position:absolute;left:0;right:0;bottom:232px;height:30px;background:#ffc35c}}
.l{{position:absolute;left:0;right:0;bottom:0;height:226px;display:flex;flex-direction:column;gap:5px}}i{{flex:1;display:block}}</style>
<h1>{title}</h1><p>{line}</p><div class=t>{tops}</div><div class=s></div><div class=l>{bands}</div>"""


def main() -> None:
    argparse.ArgumentParser(description=__doc__.split("\n\n")[0]).parse_args()
    out = ROOT / "public/og"
    out.mkdir(exist_ok=True)
    jobs = {"home": page("Substrate", "Every flashy system runs on something. Learn to build what it runs on.", None)}
    jobs |= {k: page(s["name"], s["blurb"], k) for k, s in S.items()}
    with tempfile.TemporaryDirectory() as tmp:
        for k, html in jobs.items():
            src = Path(tmp) / f"{k}.html"
            src.write_text(html)
            subprocess.run([str(CHROME), "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files", "--window-size=1200,630",
                            "--virtual-time-budget=2000", f"--screenshot={out / k}.png", src.as_uri()], check=True, capture_output=True)
    print(f"wrote {len(jobs)} images")


if __name__ == "__main__":
    main()
