#!/usr/bin/env python3
"""Figures for three security articles: the Kubernetes audit log, Secrets at rest, and an SSH server.

The Kubernetes claims were run against a local 1.38 API server and etcd 3.7, the SSH ones with OpenSSH 9.6.

Usage: python3 illustrations/server_side.py [output directory]     (public/images by default)
"""
import sys
from pathlib import Path

from first_figures import SLATE, frame, rule
from k8s_security import AMBER, AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, block, card, code, save, text

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images"


def one_request():
    p = []
    for i, (who, what, col) in enumerate((("a person", "kubectl", BLUE), ("a program", "in a Pod", PURPLE), ("a controller", "in the cluster", GREEN))):
        y = 44 + i * 76
        p += [card(40, y, 170, 58, col, 0.16), text(125, y + 25, who, 16, TEXT, weight="bold"), text(125, y + 45, what, 13, MUTED), arrow(216, y + 29, 300, 148 + (i - 1) * 16)]
    p += [*block(390, 186, 150, 76, "API server", AMBER, "answers each one"), arrow(476, 148, 540, 148), text(508, 134, "writes", 13, MUTED),
          card(548, 44, 322, 210, SLATE, 0.12), text(709, 72, "audit log: one line per request", 15, TEXT, weight="bold")]
    for i, (who, what, ans, col) in enumerate((("alice", "delete configmap", "200", GREEN), ("payments/web", "list secrets", "200", GREEN), ("alice", "get secret", "403", RED))):
        y = 90 + i * 50
        p += [card(564, y, 290, 40, col, 0.12, 1.5), code(576, y + 25, who, AMBER_LIGHT, 13, "start"), code(682, y + 25, what, TEXT, 13, "start"), code(842, y + 25, ans, col, 14, "end")]
    p += [arrow(709, 260, 709, 294, GREEN), card(548, 300, 322, 44, GREEN, 0.14), text(709, 327, "storage outside the cluster", 15, TEXT, weight="bold")]
    return frame(900, 372, "Every request to the API server becomes a line in the audit log", p)


def follow_back():
    p = []
    cells = (("What happened", "payments/web", "list secrets, everywhere", "200", RED), ("Why it was allowed", "temp-fix", "a ClusterRoleBinding", "the reason field", AMBER), ("Who created that", "admin", "granted cluster-admin", "an earlier event", BLUE))
    for i, (head, a, b, c, col) in enumerate(cells):
        x = 160 + i * 290
        p += [text(x, 58, head, 16, AMBER_LIGHT, weight="bold"), card(x - 112, 76, 224, 116, col, 0.15), code(x, 108, a, TEXT, 18), text(x, 138, b, 15, TEXT), text(x, 168, c, 14, MUTED)]
        if i < 2:
            p.append(arrow(x + 118, 134, x + 170, 134))
    p += [arrow(40, 226, 860, 226, MUTED), text(450, 252, "read back in time, from the damage to its cause", 14, MUTED)]
    return frame(900, 280, "Following an incident backwards through the audit log", p)


def where_it_happens():
    p = [card(34, 40, 420, 250, GREEN, 0.06), text(244, 66, "readable, to anyone RBAC allows", 15, GREEN, weight="bold"),
         card(560, 40, 306, 250, RED, 0.06), text(713, 66, "scrambled", 15, "#fc8181", weight="bold"),
         *block(116, 188, 124, 62, "client", BLUE), arrow(188, 156, 258, 156), text(222, 142, "RBAC", 13, MUTED), code(116, 226, "hunter2", TEXT, 17),
         *block(345, 188, 150, 62, "API server", AMBER, "holds or fetches the key"),
         arrow(434, 156, 578, 156), text(506, 142, "encrypts", 13, AMBER_LIGHT, weight="bold"),
         *block(650, 188, 118, 62, "etcd", PURPLE), arrow(716, 156, 744, 156), card(750, 128, 104, 58, SLATE, 0.24), text(802, 154, "disk and", 14, TEXT), text(802, 173, "backups", 14, TEXT),
         code(713, 226, "k8s:enc:…9f.]..MF", TEXT, 15), text(244, 268, "encryption changes nothing here", 14, MUTED), text(713, 268, "useless without the key", 14, MUTED)]
    return frame(900, 320, "Secrets are encrypted between the API server and etcd", p)


def rotation():
    p = []
    steps = (("1. Add", ("old", "new"), "every machine can", "read the new key", SLATE), ("2. Promote", ("new", "old"), "new writes use", "the new key", BLUE),
             ("3. Rewrite", ("new", "old"), "every Secret moves", "to the new key", AMBER), ("4. Remove", ("new",), "nothing needs", "the old key", GREEN))
    for i, (head, keys, a, b, col) in enumerate(steps):
        x = 125 + i * 217
        p += [card(x - 90, 40, 180, 232, col, 0.10), text(x, 70, head, 18, TEXT, weight="bold")]
        for j, k in enumerate(keys):
            c = GREEN if k == "new" else RED
            p += [card(x - 70, 88 + j * 50, 140, 40, c, 0.26), text(x - 56, 113 + j * 50, f"{k} key", 15, TEXT, "start", "bold"), text(x + 58, 113 + j * 50, "writes" if j == 0 else "reads", 12, AMBER_LIGHT if j == 0 else MUTED, "end")]
        p += [text(x, 222, a, 14, TEXT), text(x, 242, b, 14, TEXT)]
        if i < 3:
            p.append(arrow(x + 94, 156, x + 121, 156))
    return frame(900, 300, "Rotating an encryption key without losing a Secret", p)


def first_wins():
    p = []
    sides = ((245, (("50-cloud-init.conf", "PasswordAuthentication yes", True), ("99-hardening.conf", "PasswordAuthentication no", False)), "passwords still work", RED),
             (655, (("00-hardening.conf", "PasswordAuthentication no", True), ("50-cloud-init.conf", "PasswordAuthentication yes", False)), "passwords are refused", GREEN))
    for x, files, out, col in sides:
        p += [card(x - 190, 36, 380, 268, col, 0.07), text(x - 172, 62, "read first", 13, MUTED, "start")]
        for j, (name, line, used) in enumerate(files):
            y = 74 + j * 84
            c = col if used else SLATE
            p += [card(x - 172, y, 344, 68, c, 0.20 if used else 0.08), code(x - 156, y + 27, name, TEXT if used else MUTED, 15, "start"), code(x - 156, y + 51, line, AMBER_LIGHT if used else MUTED, 14, "start"),
                  text(x + 158, y + 27, "used" if used else "ignored", 14, c if used else MUTED, "end", "bold")]
        p.append(text(x, 278, out, 18, col, weight="bold"))
    return frame(900, 330, "SSH uses the first value it reads for each setting", p)


FIGURES = {"k8s/audit_log/one_request": one_request, "k8s/audit_log/follow_back": follow_back, "k8s/secrets_at_rest/where_it_happens": where_it_happens,
           "k8s/secrets_at_rest/rotation": rotation, "linux/ssh_server/first_wins": first_wins}
if __name__ == "__main__":
    save(FIGURES, OUT)
