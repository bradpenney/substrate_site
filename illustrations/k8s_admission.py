#!/usr/bin/env python3
"""Figures for the admission policy article (src/content/k8s/essentials/admission_policies.md).

What each figure claims was run against a Kubernetes 1.37 API server on 2026-12-26.

Usage: python3 illustrations/k8s_admission.py [output directory]
"""
from pathlib import Path
import sys

from k8s_security import (AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, ball, block, card, code,
                          common_defs, cross, panel, save, svg, text)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images" / "k8s"


def pipeline():
    w, h = 900, 400
    p = [common_defs(), panel(15, 15, w - 30, h - 30), card(334, 44, 396, 306, GREEN, 0.07), text(532, 72, "admission", 17, GREEN, weight="bold")]
    for x, a, b, col in ((100, "Who are you?", "authentication", BLUE), (250, "Allowed?", "RBAC", BLUE),
                         (428, "Change it", "first", PURPLE), (634, "Check it", "second", GREEN), (800, "Stored", "etcd", BLUE)):
        p += block(x, 170, 150 if x in (428, 634) else 122, 58, a, col, b)
    for x1, x2 in ((174, 184), (324, 348), (516, 554), (722, 740)):
        p.append(arrow(x1, 142, x2, 142))
    p += [text(428, 206, "a LimitRange fills in", 14, TEXT), text(428, 226, "a missing memory limit", 14, TEXT),
          text(634, 206, "Pod Security", 14, TEXT), text(634, 226, "your own rules", 14, AMBER_LIGHT, weight="bold"),
          f'<path d="M634,240 L634,284" stroke="{RED}" stroke-width="3" stroke-dasharray="6 5"/>', cross(634, 296, 9),
          text(634, 330, "refused: nothing is stored", 14, RED, weight="bold"),
          text(175, 206, "about the person", 14, MUTED), text(428, 296, "about the object", 14, MUTED)]
    return svg(w, h, "\n".join(p), "Admission changes an object first and checks it second")


def looks_on():
    w, h = 900, 400
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    rows = (("no binding", "", "let in, silently", False), ("binding: Warn", "", "let in, with a warning", False),
            ("Ignore", "and the rule hits an error", "let in, silently", False), ("Deny + Fail", "", "refused", True))
    for i, (a, b, out, ok) in enumerate(rows):
        x = 126 + i * 216
        col = GREEN if ok else RED
        p += [card(x - 94, 36, 188, 328, col, 0.07), ball(x, 74, "#fc8181", 14), text(x, 110, "the same bad Pod", 13, MUTED),
              arrow(x, 120, x, 152)]
        p += block(x, 226, 150, 52, "policy", GREEN if ok else "#718096", "installed")
        p += [text(x, 262, a, 16, TEXT, weight="bold"), text(x, 282, b, 13, MUTED)]
        p.append(cross(x, 312, 9) if ok else arrow(x, 292, x, 326))
        p.append(text(x, 350, out, 15, col, weight="bold"))
    return svg(w, h, "\n".join(p), "Three ways a policy can be installed and enforce nothing")


def rollout():
    w, h = 900, 300
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    steps = (("1. Look", "list the Pods that", "already break it", "no policy yet", MUTED, BLUE),
             ("2. Watch", "bind it, and", "refuse nothing", '["Warn", "Audit"]', AMBER_LIGHT, "#b7791f"),
             ("3. Fix", "until nothing", "new turns up", '["Warn", "Audit"]', AMBER_LIGHT, "#b7791f"),
             ("4. Enforce", "change one line", "of the binding", '["Deny"]', GREEN, GREEN))
    for i, (a, b, c, act, col, fill) in enumerate(steps):
        x = 125 + i * 215
        p += block(x, 116, 150, 52, a, fill)
        p += [text(x, 158, b, 15, TEXT), text(x, 180, c, 15, TEXT), card(x - 86, 204, 172, 40, col, 0.12)]
        p.append(text(x, 229, act, 14, col) if i == 0 else code(x, 229, act, col, 13))
        if i < 3:
            p.append(arrow(x + 94, 90, x + 132, 90))
    return svg(w, h, "\n".join(p), "Turning a rule on in four steps")


if __name__ == "__main__":
    save({f"admission_policies/{f.__name__}": f for f in (pipeline, looks_on, rollout)}, OUT)
