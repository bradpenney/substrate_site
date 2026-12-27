#!/usr/bin/env python3
"""Figures for the four Kubernetes security articles (src/content/k8s/essentials/).

Every claim is in the article the figure sits in. Sources: the Kubernetes docs
pages on security contexts, Pod Security Standards, Pod Security Admission and
RBAC good practices.

Usage: python3 illustrations/k8s_security.py [output directory]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d,  # noqa: E402
                     common_defs, panel, shade, svg, text)

BLUE, PURPLE = "#4299e1", "#9f7aea"
MONO = "JetBrains Mono, Consolas, monospace"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images" / "k8s"


def code(x, y, s, fill=AMBER_LIGHT, size=14, anchor="middle"):
    return text(x, y, s, size, fill, anchor).replace("<text ", f'<text font-family="{MONO}" ', 1)


def arrow(x1, y1, x2, y2, color=AMBER, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="3"{d} marker-end="url(#arrow)"/>'


def card(x, y, w, h, color, op=0.12, width=2):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{color}" fill-opacity="{op}" '
            f'stroke="{color}" stroke-width="{width}"/>')


def block(cx, base, w, h, label, color, sub="", mono=False):
    out = box3d(cx - w / 2, base, w, 22, h, shade(color, -0.45))
    mid = base - h / 2 + 5
    draw = code if mono else lambda x, y, s, f, z: text(x, y, s, z, f, weight="bold")
    out.append(draw(cx, mid - (9 if sub else 0), label, TEXT, 14))
    if sub:
        out.append(text(cx, mid + 11, sub, 13, "#cbd5e0"))
    return out


def ball(x, y, color, r=15):
    gid = f"b{color[1:]}"
    return (f'<radialGradient id="{gid}" cx="35%" cy="32%" r="70%"><stop offset="0" stop-color="#fff"/>'
            f'<stop offset="0.4" stop-color="{color}"/><stop offset="1" stop-color="{shade(color, -0.6)}"/></radialGradient>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{gid})"/>')


def cross(x, y, r=9):
    return (f'<path d="M{x - r},{y - r} L{x + r},{y + r} M{x + r},{y - r} L{x - r},{y + r}" stroke="{RED}" '
            'stroke-width="5" stroke-linecap="round"/>')


def what_each_stops():
    w, h = 900, 500
    p = [common_defs(), panel(15, 15, w - 30, h - 30),
         text(215, 56, "What an intruder tries", 17, RED, weight="bold"),
         text(650, 56, "What stops it", 17, GREEN, weight="bold")]
    rows = [("Act as root", "own any file, change any setting", "runAsNonRoot: true"),
            ("Install a tool", "or alter the app on disk", "readOnlyRootFilesystem: true"),
            ("Gain privileges", "by running a setuid program", "allowPrivilegeEscalation: false"),
            ("Use one of root's powers", "forge packets, change owners", "capabilities: drop ALL"),
            ("Attack the kernel", "through a rarely used system call", "seccompProfile: RuntimeDefault")]
    for i, (move, how, setting) in enumerate(rows):
        y = 120 + i * 78
        p += [ball(62, y - 2, RED), text(92, y - 4, move, 16, TEXT, "start", "bold"), text(92, y + 16, how, 14, MUTED, "start"),
              arrow(345, y, 440, y, RED, "7 6").replace("url(#arrow)", "none")]
        p += box3d(476, y + 25, 350, 20, 48, shade(GREEN, -0.55))
        p += [cross(452, y), code(651, y + 6, setting, TEXT, 15)]
    return svg(w, h, "\n".join(p), "Five moves an intruder makes, and the setting that stops each")


def two_levels():
    w, h = 900, 390
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    for x, bw, color, head, sub in ((40, 230, BLUE, "Pod only", "spec.securityContext"),
                                    (290, 270, AMBER, "Either", "the container's value wins"),
                                    (580, 280, GREEN, "Container only", "repeat for every container")):
        p += [card(x, 45, bw, 300, color), text(x + bw / 2, 78, head, 18, TEXT, weight="bold"),
              (code if "." in sub else text)(x + bw / 2, 102, sub, size=14, fill=MUTED)]
    for cx, bw, color, items in ((146, 180, BLUE, ["fsGroup"]),
                                 (416, 210, AMBER, ["runAsNonRoot", "runAsUser", "runAsGroup", "seccompProfile"]),
                                 (711, 246, GREEN, ["readOnlyRootFilesystem", "allowPrivilegeEscalation", "capabilities"])):
        for i, s in enumerate(items):
            p += block(cx, 166 + i * 54, bw, 34, s, color, mono=True)
    return svg(w, h, "\n".join(p), "Which securityContext fields go on the Pod, the container, or either")


def blast_radius():
    w, h = 900, 470
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    creds = [("database password", AMBER), ("API key", BLUE), ("signing key", PURPLE)]
    apps = ["web", "worker", "reports"]
    for x0, head, shared in ((35, "One Secret, shared", True), (465, "One Secret each", False)):
        p += [card(x0, 40, 400, 385, RED if shared else GREEN, 0.06),
              text(x0 + 200, 74, head, 18, TEXT, weight="bold")]
        if shared:
            p += [card(x0 + 20, 95, 360, 110, RED, 0.16, 3), code(x0 + 200, 122, "app-secrets", TEXT, 14)]
        for i, ((cred, col), app) in enumerate(zip(creds, apps)):
            cx = x0 + 75 + i * 125
            hit = i == 0
            if not shared:
                p.append(card(cx - 57, 95, 114, 110, RED if hit else GREEN, 0.16, 3 if hit else 2))
                p.append(code(cx, 122, f"{app}-secret", TEXT, 12))
            p += [ball(cx, 150, col, 14)]
            first, *rest = cred.split(" ")
            p += [text(cx, 183, cred if shared and len(cred) < 13 else first, 13, TEXT)]
            if rest and not (shared and len(cred) < 13):
                p.append(text(cx, 198, " ".join(rest), 13, TEXT))
            bad = shared or hit
            p.append(arrow(cx, 210, cx, 256, RED if bad else MUTED))
            p += block(cx - 7, 312, 92, 44, app, RED if bad else GREEN)
            p.append(text(cx, 338, "broken into" if hit else ("new keys" if shared else "unaffected"), 13,
                          RED if bad else GREEN, weight="bold"))
        p += [text(x0 + 200, 378, "3 credentials leaked" if shared else "1 credential leaked", 17, RED if shared else GREEN, weight="bold"),
              text(x0 + 200, 402, "3 workloads need new ones" if shared else "1 workload needs a new one", 14, MUTED)]
    return svg(w, h, "\n".join(p), "A shared Secret leaks everything; separate Secrets leak one")


def who_what_where():
    w, h = 900, 400
    p = [common_defs(), panel(15, 15, w - 30, h - 30), card(35, 40, 830, 275, BLUE, 0.07),
         text(450, 70, "Where: the namespace payments", 17, BLUE, weight="bold")]
    p += [text(160, 112, "Who", 18, AMBER_LIGHT, weight="bold"), text(160, 134, "a subject", 14, MUTED),
          text(730, 112, "What", 18, AMBER_LIGHT, weight="bold"), text(730, 134, "a Role", 14, MUTED)]
    for i, s in enumerate(("user", "group", "service account")):
        p += block(155, 188 + i * 48, 170, 32, s, AMBER)
    p += box3d(355, 262, 180, 34, 78, shade(GREEN, -0.45))
    p += [text(445, 220, "RoleBinding", 17, TEXT, weight="bold"), text(445, 243, "joins the two", 14, "#cbd5e0"),
          arrow(270, 222, 347, 222), arrow(614, 222, 566, 222)]
    p += box3d(622, 282, 200, 24, 126, shade(PURPLE, -0.45))
    p += [text(722, 183, "verbs", 13, "#cbd5e0"), code(722, 204, "get list watch", TEXT, 14),
          text(722, 238, "on resources", 13, "#cbd5e0"), code(722, 260, "pods", TEXT, 14),
          text(450, 352, "No binding, no access. Everything not granted is refused.", 16, TEXT, weight="bold")]
    return svg(w, h, "\n".join(p), "A RoleBinding joins a subject to a Role inside one namespace")


def three_profiles():
    w, h = 900, 480
    p = [common_defs(), panel(15, 15, w - 30, h - 30), card(35, 35, 830, 410, RED, 0.08),
         text(60, 68, "privileged", 18, RED, "start", "bold"), text(170, 68, "allows anything: node agents, storage drivers", 14, TEXT, "start"),
         card(65, 88, 770, 332, AMBER, 0.10), text(90, 121, "baseline", 18, AMBER_LIGHT, "start", "bold"),
         text(185, 121, "blocks the known ways out to the node", 14, TEXT, "start")]
    for i, s in enumerate(("no privileged containers", "no host network or processes", "no hostPath volumes")):
        p += [cross(102 + i * 242, 151, 5), text(116 + i * 242, 156, s, 14, TEXT, "start")]
    p += [card(95, 178, 710, 216, GREEN, 0.14, 3), text(120, 212, "restricted", 18, GREEN, "start", "bold"),
          text(222, 212, "also makes the Pod give up what it doesn't need", 14, TEXT, "start")]
    for i, (a, b) in enumerate((("Non-root", "user"), ("No", "capabilities"), ("No privilege", "escalation"), ("Seccomp", "profile"))):
        cx = 185 + i * 172
        p += box3d(cx - 70, 312, 132, 20, 62, shade(GREEN, -0.5))
        p += [text(cx - 4, 277, a, 15, TEXT, weight="bold"), text(cx - 4, 297, b, 15, TEXT, weight="bold")]
    p.append(text(450, 362, "Aim here for every application", 17, GREEN, weight="bold"))
    return svg(w, h, "\n".join(p), "Three nested Pod Security profiles")


def where_it_fails():
    w, h = 900, 350
    p = [common_defs(), panel(15, 15, w - 30, h - 30)]
    for cx, name, color, note, sub in ((130, "Deployment", GREEN, "accepted", "a warning at most"),
                                       (375, "ReplicaSet", GREEN, "accepted", "gets the error"),
                                       (770, "Pod", RED, "refused", "never created")):
        p += block(cx, 160, 160, 62, name, color)
        p += [text(cx, 192, note, 16, color, weight="bold"), text(cx, 213, sub, 14, MUTED)]
    p += [arrow(232, 126, 285, 126), text(258, 86, "creates", 13, MUTED), arrow(477, 126, 535, 126), text(506, 86, "creates", 13, MUTED)]
    p += [f'<rect x="548" y="50" width="78" height="150" rx="10" fill="url(#panel)" stroke="{AMBER}" stroke-width="3"/>',
          text(587, 108, "Pod", 14, AMBER_LIGHT, weight="bold"), text(587, 127, "Security", 14, AMBER_LIGHT, weight="bold"),
          text(587, 146, "check", 14, AMBER_LIGHT, weight="bold"),
          f'<line x1="632" y1="126" x2="676" y2="126" stroke="{RED}" stroke-width="3" stroke-dasharray="6 5"/>', cross(655, 126),
          f'<path d="M587,204 L587,258 L375,258 L375,226" fill="none" stroke="{RED}" stroke-width="3" marker-end="url(#arrow)"/>',
          code(481, 280, "FailedCreate event", RED, 14),
          code(130, 258, "kubectl apply", TEXT, 14), text(130, 280, "reports success", 14, MUTED),
          code(770, 258, "READY 0/2", TEXT, 14), text(770, 280, "is all you see", 14, MUTED)]
    return svg(w, h, "\n".join(p), "A Deployment is accepted while its Pods are refused")


def save(figures, out=None):
    for path, draw in figures.items():
        f = (out or OUT) / f"{path}.svg"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(draw(), encoding="utf-8")
        print(f.relative_to(HERE.parent) if f.is_relative_to(HERE.parent) else f)


if __name__ == "__main__":
    save({"security_context/what_each_stops": what_each_stops, "security_context/two_levels": two_levels,
          "handling_secrets/blast_radius": blast_radius, "understanding_access/who_what_where": who_what_where,
          "pod_security_standards/three_profiles": three_profiles,
          "pod_security_standards/where_it_fails": where_it_fails})
