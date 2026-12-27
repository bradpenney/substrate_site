#!/usr/bin/env python3
"""Move old sites over in Cloudflare: one redirect rule for every moved host, then each host's DNS record.

    python3 tools/cutover.py gitops c            # show what would change (reads only)
    python3 tools/cutover.py gitops c --apply    # change it: the rule first, then DNS
    python3 tools/cutover.py gitops c --undo --apply    # back to GitHub Pages: DNS first, then the rule

Needs CLOUDFLARE_API_TOKEN, in the environment or in ~/.config/substrate-cloudflare/token.env, for the bradpenney.io zone only:
Zone Read, DNS Edit, Single Redirect Edit. It touches no other rule and no other record, and stops
if a host's record isn't the one it expects.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ZONE = "bradpenney.io"
SECTIONS = "gitops c containers networking python tools cs linux k8s".split()
TOKEN = Path.home() / ".config/substrate-cloudflare/token.env"
API = "https://api.cloudflare.com/client/v4"
PHASE = "http_request_dynamic_redirect"
NAME = "Old sites to Substrate"
OLD = {"type": "CNAME", "content": "bradpenney.github.io", "proxied": False}
NEW = {"type": "AAAA", "content": "100::", "proxied": True}
TARGET = ('wildcard_replace(http.request.full_uri, "http*://*.bradpenney.io/*", '
          '"https://substrate.bradpenney.io/${2}/${3}")')


def token() -> str:
    if given := os.environ.get("CLOUDFLARE_API_TOKEN"):
        return given
    found = re.search(r"^CLOUDFLARE_API_TOKEN=[\"']?([\w-]+)", TOKEN.read_text() if TOKEN.exists() else "", re.M)
    return found[1] if found else sys.exit(f"cutover: no CLOUDFLARE_API_TOKEN in {TOKEN}")


def call(method: str, path: str, body: dict | None = None, missing_ok: bool = False):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing_ok:
            return None
        sys.exit(f"cutover: {method} {path.split('?')[0]}: HTTP {e.code} {e.read().decode()[:300]}")


def rule_for(hosts: list[str]) -> dict:
    return {"description": NAME, "enabled": True, "action": "redirect",
            "expression": "http.host in {" + " ".join(f'"{h}"' for h in hosts) + "}",
            "action_parameters": {"from_value": {"status_code": 301, "preserve_query_string": False,
                                                 "target_url": {"expression": TARGET}}}}


def is_record(record: dict, want: dict) -> bool:
    return all(record.get(k) == v for k, v in want.items())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sections", nargs="+", choices=SECTIONS)
    ap.add_argument("--apply", action="store_true", help="make the changes (otherwise only show them)")
    ap.add_argument("--undo", action="store_true", help="put the hosts back on GitHub Pages")
    args = ap.parse_args()
    hosts = [f"{s}.{ZONE}" for s in args.sections]

    zones = call("GET", f"/zones?name={ZONE}")
    if len(zones) != 1:
        sys.exit(f"cutover: the token can't see {ZONE}")
    zone = f"/zones/{zones[0]['id']}"

    # Read and check everything before changing anything.
    before, after = (NEW, OLD) if args.undo else (OLD, NEW)
    records = []
    for host in hosts:
        found = call("GET", f"{zone}/dns_records?name={host}")
        if len(found) != 1 or not (is_record(found[0], before) or is_record(found[0], after)):
            sys.exit(f"cutover: {host} isn't as expected, nothing changed: "
                     + str([(r["type"], r["content"], r["proxied"]) for r in found]))
        records.append(found[0])
    ruleset = call("GET", f"{zone}/rulesets/phases/{PHASE}/entrypoint", missing_ok=True)
    rules = (ruleset or {}).get("rules", [])
    mine = next((r for r in rules if r.get("description") == NAME), None)
    listed = re.findall(r'"([^"]+)"', mine["expression"]) if mine else []
    wanted = [h for h in listed if h not in hosts] if args.undo else list(dict.fromkeys(listed + hosts))

    def do_rule() -> None:
        others = len(rules) - bool(mine)
        if mine and wanted == listed:
            print(f"rule: already lists {', '.join(listed)}")
            return
        print(f"rule: {', '.join(listed) or 'none'} -> {', '.join(wanted) or 'none'} ({others} other rule(s) left alone)")
        if not args.apply:
            return
        if mine and wanted:
            call("PATCH", f"{zone}/rulesets/{ruleset['id']}/rules/{mine['id']}", rule_for(wanted))
        elif mine:
            call("DELETE", f"{zone}/rulesets/{ruleset['id']}/rules/{mine['id']}")
        elif wanted and ruleset:
            call("POST", f"{zone}/rulesets/{ruleset['id']}/rules", rule_for(wanted))
        elif wanted:
            call("POST", f"{zone}/rulesets", {"name": "default", "kind": "zone", "phase": PHASE, "rules": [rule_for(wanted)]})

    def do_dns() -> None:
        for host, record in zip(hosts, records):
            if is_record(record, after):
                print(f"dns: {host} already {after['type']} {after['content']}")
                continue
            print(f"dns: {host} {record['type']} {record['content']} -> {after['type']} {after['content']}")
            if args.apply:
                call("PUT", f"{zone}/dns_records/{record['id']}", {"name": host, "ttl": 1, **after})

    for step in (do_dns, do_rule) if args.undo else (do_rule, do_dns):
        step()
    print("done" if args.apply else "nothing changed; add --apply to do it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
