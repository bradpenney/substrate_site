#!/usr/bin/env python3
"""Figures for the NetworkPolicy article (src/content/k8s/essentials/network_policies.md).

Every claim is in the article. Source: the Kubernetes docs page on network policies.

Usage: python3 illustrations/k8s_network.py [output directory]
"""
from pathlib import Path

from k8s_security import (AMBER, AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, ball, block, card,  # noqa: E402
                          code, common_defs, cross, panel, save, svg, text)
import sys

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images" / "k8s"


def line(x1, y1, x2, y2, color, dash="6 5"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>'


def both(x1, y1, x2, y2, color):
    return arrow(x1, y1, x2, y2, color).replace("marker-end", 'marker-start="url(#arrow)" marker-end')


def before_after():
    w, h = 900, 500
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    for x0, head, closed in ((30, "No policies", False), (460, "Default-deny, plus allows", True)):
        c = x0 + 205
        p += [text(c, 54, head, 18, TEXT, weight="bold"), card(x0 + 12, 162, 386, 178, GREEN if closed else RED, 0.07),
              text(x0 + 140, 331, "payments", 14, MUTED)]
        p += block(x0 + 80, 118, 130, 40, "ingress", AMBER, "controller")
        p += block(x0 + 320, 118, 130, 40, "another", PURPLE, "team's Pod")
        for i, s in enumerate(("web", "api", "db")):
            p += block(x0 + 80 + i * 120, 262, 76, 46, s, GREEN if closed else BLUE)
        p += [arrow(x0 + 80, 122, x0 + 80, 194), text(c, 436, "the internet", 15, TEXT, weight="bold"),
              card(x0 + 40, 410, 330, 42, BLUE, 0.10)]
        for i in range(2):
            a = x0 + 128 + i * 120
            p.append((arrow if closed else both)(a, 238, a + 26, 238, AMBER))
        if closed:
            p += [line(x0 + 320, 124, x0 + 320, 192, RED), cross(x0 + 320, 152, 8)]
            for i in range(3):
                x = x0 + 80 + i * 120
                p += [line(x, 274, x, 404, RED), cross(x, 374, 8)]
            p.append(text(c, 474, "every other connection is refused", 14, GREEN, weight="bold"))
        else:
            p.append(text(c, 474, "anything can reach anything", 14, RED, weight="bold"))
            p += [arrow(x0 + 320, 122, x0 + 320, 194), arrow(x0 + 290, 122, x0 + 212, 194), arrow(x0 + 262, 122, x0 + 112, 194),
                  f'<path d="M{x0 + 84},270 C{x0 + 100},310 {x0 + 290},310 {x0 + 314},272" fill="none" stroke="{AMBER}" stroke-width="3" '
                  'marker-start="url(#arrow)" marker-end="url(#arrow)"/>']
            for i in range(3):
                p.append(arrow(x0 + 80 + i * 120, 316, x0 + 80 + i * 120, 404))
    return svg(w, h, "\n".join(p), "What each Pod can reach, before and after a default-deny")


def both_ends():
    w, h = 900, 430
    p = [common_defs(), panel(15, 15, w - 30, h - 30), text(345, 50, "web's egress", 15, MUTED), text(565, 50, "api's ingress", 15, MUTED)]
    for i, (out, inn) in enumerate(((True, False), (False, True), (True, True))):
        y = 112 + i * 118
        ok = out and inn
        p += block(170, y + 30, 120, 48, "web", BLUE) + block(760, y + 30, 120, 48, "api", GREEN if ok else BLUE)
        for x, allowed in ((345, out), (565, inn)):
            col = GREEN if allowed else RED
            p += [card(x - 62, y - 28, 124, 62, col, 0.2, 3), text(x, y + 9, "allowed" if allowed else "no rule", 15, col, weight="bold")]
        p.append(arrow(246, y + 4, 278, y + 4))
        p.append(arrow(412, y + 4, 498, y + 4) if out else line(412, y + 4, 498, y + 4, RED))
        if not out:
            p.append(cross(455, y + 4))
        p.append(arrow(632, y + 4, 690, y + 4) if ok else line(632, y + 4, 690, y + 4, RED))
        if out and not inn:
            p.append(cross(661, y + 4))
        p.append(text(450, y + 58, ("Refused at api", "Refused on leaving web", "Connected")[i], 15, GREEN if ok else RED, weight="bold"))
    return svg(w, h, "\n".join(p), "A connection needs a rule at both ends")


def one_dash():
    w, h = 900, 470
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    for x0, dash in ((32, False), (462, True)):
        c = x0 + 203
        p.append(card(x0, 36, 406, 124, RED if dash else GREEN, 0.10))
        rows = [("- namespaceSelector: ", "reporting"), (("- " if dash else "  ") + "podSelector: ", "exporter")]
        for i, (k, v) in enumerate(rows):
            p.append(code(x0 + 28, 70 + i * 28, (k + v).replace("  pod", "\u00a0\u00a0pod"), TEXT, 15, "start"))
        if dash:
            p.append(f'<circle cx="{x0 + 33}" cy="93" r="13" fill="none" stroke="{AMBER}" stroke-width="3"/>')
        p.append(text(c, 142, "either one is enough" if dash else "both must be true", 16, RED if dash else GREEN, weight="bold"))
        for y0, name, pods in ((180, "namespace reporting", ("exporter", "notebook", "scratch")),
                               (308, "your namespace", ("exporter", "web", "worker"))):
            p += [card(x0, y0, 406, 116, BLUE, 0.06), text(x0 + 16, y0 + 24, name, 13, MUTED, "start")]
            for i, s in enumerate(pods):
                rep = y0 == 180
                allowed = (rep and (dash or i == 0)) or (not rep and dash and i == 0)
                meant = rep and i == 0
                col = GREEN if meant else (RED if allowed else MUTED)
                x = x0 + 78 + i * 125
                p += [ball(x, y0 + 52, "#48bb78" if meant else ("#fc8181" if allowed else "#718096"), 13),
                      text(x, y0 + 83, s, 14, TEXT), text(x, y0 + 102, "let in" if allowed else "refused", 13, col, weight="bold")]
    return svg(w, h, "\n".join(p), "One dash changes who a rule lets in")


def old_connection():
    w, h = 900, 360
    p = [common_defs(), panel(15, 15, w - 30, h - 30),
         f'<line x1="70" y1="196" x2="830" y2="196" stroke="{MUTED}" stroke-width="3"/>']
    for x, day, a, b in ((170, "Monday", "api connects to db", "nothing is refused yet"),
                         (450, "Tuesday", "the policy is applied", "with one rule missing"),
                         (730, "Thursday", "a node is drained", "api has to connect again")):
        p += [ball(x, 196, "#f59e0b", 12), text(x, 236, day, 18, TEXT, weight="bold"), text(x, 262, a, 15, TEXT), text(x, 284, b, 14, MUTED)]
    p += [f'<rect x="170" y="104" width="546" height="30" rx="8" fill="{GREEN}" fill-opacity="0.25" stroke="{GREEN}" stroke-width="2"/>',
          text(443, 124, "the same connection, still open", 14, TEXT), cross(748, 119, 10),
          text(310, 84, "works", 15, GREEN, weight="bold"), text(590, 84, "works, so the policy looks right", 15, AMBER_LIGHT, weight="bold"),
          text(790, 84, "refused", 15, RED, weight="bold"),
          f'<path d="M450,300 L450,322 L730,322 L730,304" fill="none" stroke="{RED}" stroke-width="2"/>',
          text(590, 316, "two days apart", 13, RED)]
    return svg(w, h, "\n".join(p), "A missing rule stays hidden until the connection is reopened")


if __name__ == "__main__":
    save({f"network_policies/{f.__name__}": f for f in (before_after, both_ends, one_dash, old_connection)}, OUT)
