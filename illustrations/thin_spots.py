#!/usr/bin/env python3
"""Figures for six drafts: a Service that doesn't answer, stuck deletions, many environments, and C's
pointers, stack and heap, and compile stages.

Every claim is in the article the figure sits in. The Kubernetes ones were reproduced on a local 1.37 API
server and controller manager, the C ones with GCC 16.

Usage: python3 illustrations/thin_spots.py [output directory]     (drafts/images until they're published)
"""
import sys
from pathlib import Path

from first_figures import SLATE, frame, rule
from k8s_security import (AMBER, AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, ball, block, card,
                          code, save, text)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "drafts" / "images"
ORANGE = "#dd6b20"


def four_answers():
    p = [*block(450, 92, 420, 50, "kubectl get endpointslices", AMBER, "which addresses did the Service find?")]
    cols = (("No addresses", ("The selector", "matches no Pod"), "compare the labels", RED),
            ("Addresses, none ready", ("describe service", "lists no Endpoints"), "read the probe's error", ORANGE),
            ("Addresses, no port", ("targetPort names", "a port that isn't there"), "compare the port names", PURPLE),
            ("Addresses and a port", ("The Service is right,", "or its number is wrong"), "test hop by hop", BLUE))
    for i, (head, why, do, col) in enumerate(cols):
        x = 126 + i * 216
        p += [rule(450, 100, x, 138), card(x - 100, 140, 200, 176, col, 0.13), text(x, 168, head, 15, TEXT, weight="bold")]
        for d in range(3):
            cx = x - 34 + d * 34
            if i == 0:
                p.append(f'<circle cx="{cx}" cy="198" r="9" fill="none" stroke="{SLATE}" stroke-width="2" stroke-dasharray="3 3"/>')
            elif i == 1:
                p.append(f'<circle cx="{cx}" cy="198" r="9" fill="none" stroke="{ORANGE}" stroke-width="2.5"/>')
            else:
                p.append(ball(cx, 198, GREEN, 10))
        p += [text(x, 236, why[0], 14, TEXT), text(x, 255, why[1], 14, TEXT), rule(x - 70, 270, x + 70, 270, SLATE, 1), text(x, 296, do, 14, AMBER_LIGHT, weight="bold")]
    return frame(900, 345, "What the EndpointSlice says about a Service that doesn't answer", p)


def hop_by_hop():
    p = []
    rows = (("1", "port-forward to the Pod", "your machine", "the application, or its port", GREEN), ("2", "curl the Pod's address", "another Pod", "a network policy, or the network", BLUE),
            ("3", "curl the Service's address", "another Pod", "the Service's port, or kube-proxy", PURPLE), ("4", "curl the Service's name", "another Pod", "DNS, or a missing namespace", ORANGE))
    p += [text(255, 52, "Test, in this order", 16, TEXT, weight="bold"), text(690, 52, "If this is the first to fail, suspect", 16, TEXT, weight="bold")]
    for i, (n, what, start, why, col) in enumerate(rows):
        y = 70 + i * 74
        p += [card(40, y, 430, 54, col, 0.14), ball(70, y + 27, col, 14), code(70, y + 32, n, "#1a202c", 15), text(96, y + 24, what, 16, TEXT, "start", "bold"), text(96, y + 43, f"from {start}", 13, MUTED, "start"),
              arrow(476, y + 27, 516, y + 27, RED), card(524, y, 336, 54, RED, 0.10), text(692, y + 32, why, 15, TEXT)]
        if i < 3:
            p.append(text(255, y + 69, "works: go on", 12, GREEN, "middle", "bold"))
    return frame(900, 380, "Testing a Service one hop at a time", p)


def two_steps():
    p = [*block(120, 190, 150, 54, "kubectl delete", BLUE), arrow(202, 160, 246, 160),
         f'<path d="M330,92 L414,160 L330,228 L246,160 Z" fill="{BLUE}" fill-opacity="0.18" stroke="{BLUE}" stroke-width="2.5"/>', text(330, 156, "any", 15, TEXT, weight="bold"), text(330, 175, "finalizers?", 15, TEXT, weight="bold"),
         arrow(330, 90, 330, 66), text(344, 82, "none", 13, GREEN, "start", "bold"), text(330, 52, "gone at once", 16, GREEN, weight="bold"),
         arrow(418, 160, 470, 160), text(444, 148, "some", 13, AMBER_LIGHT, weight="bold"), *block(560, 196, 164, 66, "Terminating", AMBER, "a deletion time, and a wait"),
         arrow(654, 152, 700, 112, GREEN), arrow(654, 178, 700, 236, RED),
         card(706, 62, 164, 84, GREEN, 0.14), text(788, 88, "its controller", 14, TEXT, weight="bold"), text(788, 107, "cleans up, signs off,", 14, TEXT), text(788, 128, "and it's gone", 14, GREEN, weight="bold"),
         card(706, 194, 164, 84, RED, 0.14), text(788, 220, "no controller,", 14, TEXT, weight="bold"), text(788, 239, "or one that's failing:", 14, TEXT), text(788, 260, "it waits for ever", 14, RED, weight="bold")]
    return frame(900, 310, "What happens between a delete and an object being gone", p)


def one_artifact():
    p = [card(36, 56, 196, 236, SLATE, 0.10), text(134, 82, "config repo", 16, TEXT, weight="bold"), *block(134, 150, 150, 40, "base", AMBER)]
    for i, (n, col) in enumerate((("overlays/dev", GREEN), ("overlays/staging", BLUE), ("overlays/prod", RED))):
        p += [card(56, 168 + i * 38, 156, 30, col, 0.22), code(134, 188 + i * 38, n, TEXT, 13)]
    p += [arrow(238, 174, 296, 174), text(267, 160, "release", 13, MUTED), *block(376, 216, 142, 84, "one artifact", AMBER, "base and overlays"), text(376, 240, "signed, versioned", 13, MUTED)]
    for i, (n, ref, col) in enumerate((("dev", ">=1.0.0-0", GREEN), ("staging", ">=1.0.0-0", BLUE), ("production", "v1.3.0 exactly", RED))):
        y = 44 + i * 90
        p += [arrow(460, 174, 536, y + 38), card(544, y, 320, 76, col, 0.13, 3 if i == 2 else 2), text(562, y + 30, n, 17, TEXT, "start", "bold"), text(846, y + 30, "accepts", 12, MUTED, "end"), code(846, y + 52, ref, AMBER_LIGHT, 14, "end"),
              code(562, y + 54, ("overlays/dev", "overlays/staging", "overlays/prod")[i], TEXT, 14, "start")]
    return frame(900, 330, "One artifact, three clusters, three overlays", p)


def two_variables():
    p = [card(60, 76, 330, 110, BLUE, 0.16), code(225, 106, "p", TEXT, 20), code(225, 146, "0x7ffebc963d54", AMBER_LIGHT, 22), text(225, 174, "its value is an address", 14, MUTED),
         card(550, 76, 290, 110, GREEN, 0.16), code(695, 106, "port", TEXT, 20), code(695, 146, "8080", TEXT, 26), text(695, 174, "its value is a number", 14, MUTED),
         arrow(396, 138, 540, 138), text(468, 124, "leads to", 14, MUTED), code(695, 64, "address 0x7ffebc963d54", AMBER_LIGHT, 14),
         card(60, 212, 380, 58, SLATE, 0.10), code(130, 247, "&port", AMBER_LIGHT, 18), text(196, 247, "where port is", 15, TEXT, "start"),
         card(460, 212, 380, 58, SLATE, 0.10), code(520, 247, "*p", AMBER_LIGHT, 18), text(560, 247, "what's there: 8080", 15, TEXT, "start")]
    return frame(900, 300, "A pointer holds another variable's address", p)


def two_lifetimes():
    xs = (190, 370, 570, 800)
    p = [text(28, 50, "", 12)]
    for x, s in zip(xs, ("main calls make_ids", "make_ids returns", "main calls free", "")):
        if s:
            p += [rule(x, 62, x, 318, SLATE, 1.5, "4 6"), text(x, 52, s, 14, AMBER_LIGHT, weight="bold")]
    p += [text(40, 112, "stack", 17, TEXT, "start", "bold"), text(40, 262, "heap", 17, TEXT, "start", "bold"), rule(36, 206, 864, 206, SLATE, 1.5),
          card(110, 84, 754, 46, BLUE, 0.18), text(717, 112, "main's frame: keeps the address", 14, TEXT),
          card(190, 142, 180, 50, PURPLE, 0.30), text(280, 164, "make_ids's frame", 14, TEXT, weight="bold"), text(280, 182, "gone on return", 13, MUTED),
          card(236, 226, 334, 60, GREEN, 0.28), text(470, 252, "4,000 bytes from malloc", 15, TEXT, weight="bold"), text(470, 272, "outlives make_ids", 13, MUTED),
          card(576, 226, 286, 60, RED, 0.08), text(719, 252, "given back", 15, TEXT, weight="bold"), text(719, 272, "using it from here on is a bug", 13, RED),
          arrow(110, 336, 860, 336, MUTED), text(485, 356, "time", 13, MUTED)]
    return frame(900, 385, "A function's variables end when it returns; a heap block ends when it's freed", p)


def four_stages():
    p = []
    for k, (src, y) in enumerate((("main", 74), ("greet", 170))):
        cells = ((f"{src}.c", "source", SLATE), ("plain C", "preprocessor", BLUE), (f"{src}.s", "compiler", PURPLE), (f"{src}.o", "assembler", GREEN))
        for i, (name, stage, col) in enumerate(cells):
            x = 100 + i * 150
            p += [card(x - 52, y, 104, 50, col, 0.24), code(x, y + 31, name, TEXT, 15)]
            if i < 3:
                p.append(arrow(x + 54, y + 25, x + 92, y + 25))
            if k == 0:
                p.append(text(x, 56, stage, 14, AMBER_LIGHT, weight="bold"))
    p += [arrow(606, 99, 668, 138), arrow(606, 195, 668, 160), text(738, 56, "linker", 14, AMBER_LIGHT, weight="bold"), *block(738, 180, 128, 62, "app", AMBER, "one program"), card(674, 204, 128, 38, SLATE, 0.14), text(738, 228, "C library", 14, TEXT), arrow(738, 202, 738, 186, MUTED),
          card(48, 262, 556, 66, BLUE, 0.08), text(326, 288, "One file at a time", 15, TEXT, weight="bold"), code(326, 312, "error: implicit declaration of ‘greet’", RED, 14),
          card(620, 262, 244, 66, AMBER, 0.08), text(742, 288, "All of them together", 15, TEXT, weight="bold"), code(742, 312, "undefined reference", RED, 14)]
    return frame(900, 355, "The four stages, and which one each error comes from", p)


FIGURES = {
    "k8s/service_connectivity/four_answers": four_answers, "k8s/service_connectivity/hop_by_hop": hop_by_hop, "k8s/stuck_terminating/two_steps": two_steps,
    "gitops/many_environments/one_artifact": one_artifact, "c/what_is_a_pointer/two_variables": two_variables, "c/stack_vs_heap/two_lifetimes": two_lifetimes,
    "c/compilation_process/four_stages": four_stages,
}
if __name__ == "__main__":
    save(FIGURES, OUT)
