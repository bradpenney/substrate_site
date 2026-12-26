#!/usr/bin/env python3
"""What still stands between this repo and going live. Read-only; exit 1 while anything does.

    npm run build && python3 tools/launch.py
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    left = []
    if n := (ROOT / "wrangler.jsonc").read_text().count('"TODO"'):
        left.append(f"wrangler.jsonc: {n} values still TODO (the D1 database id, the Access audience tag); sign-in stays off until they're set")
    data = json.loads((ROOT / "src/data/sections.json").read_text())["sections"]
    pages = {p if p.startswith("/") else f"/{k}/{p}" for k, s in data.items() for t in s["topics"] for p in t["pages"]}
    told = json.loads((ROOT / "src/data/audio.json").read_text())
    if silent := [p for p in pages if f"{p}/" not in told]:
        left.append(f"{len(silent)} of {len(pages)} articles have no narration")
    if drafts := len(re.findall(r'"draft": True', (ROOT / "tools/sections.py").read_text())):
        left.append(f"{drafts} PACE ladder(s) are drafts (left out of the real build)")
    for name, cmd in {"checks": ["npm", "run", "-s", "check"], "links and review marks": ["python3", "tools/audit.py"], "old addresses": ["python3", "tools/redirects.py", "--check"]}.items():
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
        if r.returncode:
            left.append(f"{name}: failing (run `{' '.join(cmd)}`)")
    print("\n".join(f"  - {x}" for x in left) if left else "ready")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
