#!/usr/bin/env python3
"""Point bradpenney.io's links at Substrate, one cut-over section at a time.

    python3 tools/hub.py gitops c            # list what would change in ../bradpenney_io
    python3 tools/hub.py gitops c --write    # change it; review with git diff there
"""
from __future__ import annotations

import argparse
import re
import sys

from redirects import ROOT, REPOS, SITE, rules

APP = ROOT.parent / "bradpenney_io/code/app"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sections", nargs="+", choices=sorted(REPOS))
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    to, total = rules(), 0

    def new(m: re.Match) -> str:
        path = f"/{m[1]}{m[2] or '/'}"
        return SITE + to.get(path, path) + (m[3] or "")

    for f in sorted([*APP.rglob("*.ts"), *APP.rglob("*.tsx")]):
        text, n = re.subn(rf"https://({'|'.join(args.sections)})\.bradpenney\.io(/[\w/.-]*)?(#[\w-]+)?", new, f.read_text())
        if n:
            total += n
            print(f"{f.relative_to(APP)}: {n}")
            if args.write:
                f.write_text(text)
    print(f"{total} links {'changed' if args.write else 'to change'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
