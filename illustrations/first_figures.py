#!/usr/bin/env python3
"""One figure each for the thirteen articles that had none.

Every claim and number is in the article the figure sits in; the Big-O curves are computed here, and
the thread and process timings are the article's own measurements.

Usage: python3 illustrations/first_figures.py [output directory]
"""
import math
import sys
from pathlib import Path

from k8s_security import (AMBER, AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, ball, block, card,
                          code, common_defs, cross, panel, save, svg, text)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images"
SLATE = "#718096"


def frame(w, h, title, body):
    return svg(w, h, "\n".join([common_defs(), panel(15, 15, w - 30, h - 30), *body]), title)


def rule(x1, y1, x2, y2, color=MUTED, width=2, dash=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"' + (f' stroke-dasharray="{dash}"/>' if dash else "/>")


def four_pillars():
    p = [*block(450, 92, 330, 50, "build a search feature", AMBER)]
    cols = (("Decomposition", "split it into parts", BLUE, ("read the query", "find matches", "rank them", "show them", "handle none")),
            ("Pattern recognition", "seen this before?", PURPLE, ("find = filter a list", "rank = sort", "show = the", "usual template")),
            ("Abstraction", "hide what's inside", GREEN, ("ranking can't see", "the display;", "the display can't", "see the ranking")),
            ("Algorithm design", "write the steps", "#dd6b20", ("split into words", "count words per item", "sort by count", "return the top 20")))
    for i, (a, b, col, items) in enumerate(cols):
        x = 126 + i * 216
        p += [rule(450, 100, x, 138, MUTED), card(x - 100, 140, 200, 224, col, 0.12), text(x, 168, a, 16, TEXT, weight="bold"), text(x, 190, b, 14, AMBER_LIGHT)]
        p += [text(x, 226 + j * 26, s, 14, TEXT) for j, s in enumerate(items)]
    return frame(900, 390, "Four ways of looking at one problem", p)


def growth():
    x0, y0, W, H = 90, 372, 560, 300
    n_max, top = 100, 1000
    p = [rule(x0, y0, x0 + W, y0), rule(x0, y0, x0, y0 - H), text(x0 + W / 2, 402, "items (n), from 1 to 100", 14, MUTED), text(x0 - 12, y0 - H + 5, "1,000", 13, MUTED, "end"),
         text(x0 - 12, y0 + 4, "0", 13, MUTED, "end"), text(x0 + 6, 54, "operations", 14, MUTED, "start")]
    curves = (("O(1)", lambda n: 1, GREEN), ("O(log n)", math.log2, "#4fd1c5"), ("O(n)", lambda n: n, BLUE),
              ("O(n log n)", lambda n: n * math.log2(n), AMBER), ("O(n²)", lambda n: n * n, "#ed8936"), ("O(2ⁿ)", lambda n: 2 ** n, RED))
    for i, (name, f, col) in enumerate(curves):
        pts = []
        for k in range(1, 401):
            n = 1 + (n_max - 1) * k / 400
            if f(n) > top:
                break
            pts.append(f"{x0 + W * n / n_max:.1f},{y0 - H * f(n) / top:.1f}")
        p.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="3.5"/>')
        at_100 = f(100)
        y = 330 - i * 50 + 12
        p += [rule(684, y - 5, 708, y - 5, col, 4), text(718, y, name, 16, TEXT, "start", "bold"),
              text(718, y + 19, f"{at_100:,.0f} at n=100" if at_100 < 1e6 else "1.27 × 10³⁰ at n=100", 13, MUTED, "start")]
    return frame(900, 425, "Operations as the input grows", p)


def pattern_match():
    p = [code(450, 84, r"(\d{3})-(\d{4})", TEXT, 34)]
    cw = 34 * 0.6
    left = 450 - 15 * cw / 2
    for a, n, name, col, dx in ((0, 7, "group 1: three digits", BLUE, -60), (7, 1, "a literal hyphen", AMBER, 0), (8, 7, "group 2: four digits", GREEN, 60)):
        x = left + a * cw
        cx = x + n * cw / 2
        p += [rule(x + 3, 98, x + n * cw - 3, 98, col, 4)]
    p += [text(280, 128, "group 1: three digits", 14, BLUE, weight="bold"), text(450, 128, "a hyphen", 14, AMBER_LIGHT, weight="bold"), text(620, 128, "group 2: four digits", 14, GREEN, weight="bold")]
    s = "Call 555-1234"
    bw = 46
    sx = 450 - len(s) * bw / 2
    for i, ch in enumerate(s):
        col = BLUE if 5 <= i < 8 else AMBER if i == 8 else GREEN if i > 8 else SLATE
        p += [card(sx + i * bw + 3, 176, bw - 6, 52, col, 0.28 if i >= 5 else 0.06), code(sx + i * bw + bw / 2, 210, ch if ch != " " else "", TEXT if i >= 5 else MUTED, 22)]
    g = lambda i: sx + i * bw
    p += [text(g(2.5), 256, "no match here: moves on", 14, MUTED), rule(g(5) + 3, 246, g(8) - 3, 246, BLUE, 3), rule(g(9) + 3, 246, g(13) - 3, 246, GREEN, 3),
          code(g(6.5), 274, "group(1)", BLUE, 15), code(g(11), 274, "group(2)", GREEN, 15), rule(g(5) + 3, 296, g(13) - 3, 296, TEXT, 3), code(g(9), 322, "group(0): the whole match", TEXT, 15)]
    return frame(900, 350, "A regular expression matching part of a string", p)


def types_as_sets():
    p = []
    def dots(cx, cy, names, col, title, note):
        p.extend([f'<ellipse cx="{cx}" cy="{cy}" rx="104" ry="58" fill="{col}" fill-opacity="0.13" stroke="{col}" stroke-width="2.5"/>', text(cx, cy - 74, title, 16, TEXT, weight="bold")])
        for i, n in enumerate(names):
            x = cx + (i - (len(names) - 1) / 2) * (62 if len(names) < 4 else 40)
            p.extend([ball(x, cy - 8, col, 11), code(x, cy + 26, n, TEXT, 14)])
        p.append(text(cx, cy + 84, note, 14, MUTED))
    dots(140, 150, ("true", "false"), BLUE, "Boolean", "2 values")
    dots(760, 150, ("…", "-1", "0", "1", "…"), PURPLE, "Integer", "no end in either direction")
    p.append(text(450, 60, "A type is a set of values", 18, AMBER_LIGHT, weight="bold"))
    p.append(text(450, 92, "and the operations allowed on them", 14, MUTED))
    p += [code(450, 150, "not true", GREEN, 16), text(450, 172, "allowed", 13, GREEN), code(450, 206, "not \"abc\"", RED, 16), text(450, 228, "\"abc\" isn't in the set", 13, RED)]
    for x0, head, sub, vals, col in ((40, "Both at once: a product", "Boolean × Boolean = 2 × 2", ("true, true", "true, false", "false, true", "false, false"), GREEN),
                                     (460, "One or the other: a sum", "Boolean | Null = 2 + 1", ("true", "false", "null"), AMBER)):
        p += [card(x0, 262, 400, 122, col, 0.08), text(x0 + 200, 288, head, 16, TEXT, weight="bold"), code(x0 + 200, 312, sub, AMBER_LIGHT, 14)]
        n = len(vals)
        for i, v in enumerate(vals):
            x = x0 + 200 + (i - (n - 1) / 2) * (96 if n == 4 else 118)
            p += [ball(x, 338, col, 9), code(x, 368, v, TEXT, 12 if n == 4 else 14)]
    return frame(900, 410, "Types as sets of values", p)


def core_questions():
    p = [*block(450, 100, 260, 54, "a problem", AMBER)]
    qs = (("Can it be computed?", "Some can't, ever:", "will this program halt?", BLUE), ("How efficiently?", "Sorting a million: an instant.", "Every route through 100 cities: no.", PURPLE),
          ("How do we write it down?", "State machines, grammars,", "Turing machines, languages", GREEN), ("How do we keep it working?", "Millions of lines, attacks,", "failures, billions of users", "#dd6b20"))
    for i, (q, a, b, col) in enumerate(qs):
        x, y = 235 + (i % 2) * 430, 148 + (i // 2) * 122
        p += [card(x - 200, y, 400, 104, col, 0.13), ball(x - 168, y + 32, col, 13), code(x - 168, y + 37, str(i + 1), "#1a202c", 14),
              text(x - 142, y + 38, q, 17, TEXT, "start", "bold"), text(x - 142, y + 64, a, 14, MUTED, "start"), text(x - 142, y + 84, b, 14, MUTED, "start")]
    return frame(900, 400, "The four questions computer science asks of any problem", p)


def three_parts():
    p = [card(40, 44, 250, 300, SLATE, 0.10), text(165, 72, "your kubeconfig file", 15, TEXT, weight="bold")]
    ctx = (("company-dev", GREEN, "dev cluster", "my-team-dev"), ("company-staging", BLUE, "staging cluster", "my-team-staging"), ("company-prod", RED, "production cluster", "my-team-prod"))
    for i, (name, col, cl, ns) in enumerate(ctx):
        y = 96 + i * 82
        on = i == 0
        p += [card(56, y, 218, 62, col, 0.30 if on else 0.06, 3 if on else 1.5), code(165, y + 28, name, TEXT, 15), text(165, y + 49, "current" if on else "", 13, GREEN, weight="bold")]
        p += [card(520, y, 340, 62, col, 0.12 if on else 0.04), text(690, y + 26, cl, 16, TEXT if on else MUTED, weight="bold"), code(690, y + 48, f"namespace: {ns}", AMBER_LIGHT if on else SLATE, 13)]
        if on:
            p.append(arrow(280, y + 31, 510, y + 31))
        else:
            p.append(rule(280, y + 31, 510, y + 31, SLATE, 1.5, "4 6"))
    p += [code(395, 112, "kubectl delete …", TEXT, 14), text(395, 150, "goes wherever", 13, MUTED), text(395, 167, "current points", 13, MUTED),
          text(690, 72, "cluster, login and namespace", 15, TEXT, weight="bold")]
    return frame(900, 370, "One context is current, and every command goes there", p)


def ask_the_server():
    rows = (("How does this command work?", ("man", "--help"), BLUE), ("What runs here, and how is it started?", ("systemctl list-units", "systemctl cat"), PURPLE),
            ("What did the team mean to do?", ("README", "deploy scripts"), GREEN), ("How does this package behave here?", ("rpm -qd", "/usr/share/doc"), "#dd6b20"),
            ("Who changed it, and why?", ("git log", "git blame"), RED), ("What is it set to do?", ("/etc/<service>/",), AMBER))
    p = [text(250, 52, "Your question", 16, TEXT, weight="bold"), text(660, 52, "Where the server keeps the answer", 16, TEXT, weight="bold")]
    for i, (q, a, col) in enumerate(rows):
        y = 72 + i * 52
        p += [card(40, y, 400, 42, col, 0.12), text(240, y + 27, q, 15, TEXT), arrow(446, y + 21, 486, y + 21)]
        w = 370 / len(a) - (6 if len(a) > 1 else 0)
        for j, s in enumerate(a):
            p += [card(494 + j * (w + 12), y, w, 42, col, 0.26), code(494 + j * (w + 12) + w / 2, y + 26, s, TEXT, 14)]
    return frame(900, 405, "Which source answers which question", p)


def key_pair():
    p = [card(36, 44, 370, 300, BLUE, 0.08), text(221, 72, "your machine", 16, TEXT, weight="bold"), card(494, 44, 370, 300, GREEN, 0.08), text(679, 72, "the server", 16, TEXT, weight="bold")]
    p += block(221, 150, 270, 50, "private key", RED, "id_ed25519: never leaves")
    p += block(221, 250, 270, 50, "public key", GREEN, "id_ed25519.pub: safe to share")
    p += block(679, 250, 290, 50, "authorized_keys", GREEN, "your public key, copied here")
    p += block(679, 150, 290, 50, "host key", PURPLE, "proves it's the right server")
    p += [arrow(368, 228, 524, 228), text(446, 212, "once", 13, MUTED), arrow(524, 128, 368, 128), text(446, 112, "fingerprint", 13, MUTED),
          text(221, 288, "At login your machine proves it holds the", 14, TEXT), text(221, 308, "private key, without sending it", 14, TEXT),
          text(679, 288, "Compare its fingerprint with the one your", 14, TEXT), text(679, 308, "team publishes, before you type yes", 14, TEXT)]
    return frame(900, 370, "What each side holds, and what it proves", p)


def before_you_run():
    p = []
    qs = ("Do I understand it?", "Tested somewhere lower?", "Can I roll it back?", "Is there a backup?")
    for i, q in enumerate(qs):
        x = 112 + i * 182
        p += [f'<path d="M{x},62 L{x + 80},122 L{x},182 L{x - 80},122 Z" fill="{BLUE}" fill-opacity="0.18" stroke="{BLUE}" stroke-width="2.5"/>']
        a, b = q.rsplit(" ", 1) if len(q) < 20 else (q.split(" ", 1)[0], q.split(" ", 1)[1])
        p += [text(x, 118, a, 14, TEXT, weight="bold"), text(x, 138, b, 14, TEXT, weight="bold"), arrow(x, 186, x, 246, RED), text(x + 12, 220, "no", 14, RED, "start", "bold")]
        p += [arrow(x + 80, 122, x + (100 if i < 3 else 114), 122), text(x + (91 if i < 3 else 98), 104, "yes", 13, GREEN, weight="bold")]
    p += [*block(820, 148, 74, 52, "run it", GREEN), card(32, 254, 640, 60, RED, 0.16), text(352, 291, "Stop and get help. One “no” is enough.", 17, TEXT, weight="bold")]
    return frame(900, 345, "Questions to answer before a change in production", p)


def one_before_all():
    p = []
    steps = (("1", "--dry-run", "says what it would do", 0, BLUE), ("2", "one server", "not a critical one", 1, AMBER), ("3", "look at it", "check the result by hand", 1, PURPLE), ("4", "the fleet", "now it's worth the speed", 20, GREEN))
    for i, (n, a, b, lit, col) in enumerate(steps):
        x = 128 + i * 215
        p += [text(x, 60, f"{n}. {a}", 18, TEXT, weight="bold"), text(x, 84, b, 14, MUTED)]
        for k in range(20):
            on = k < lit
            cx, cy = x - 64 + (k % 5) * 32, 122 + (k // 5) * 32
            p.append(ball(cx, cy, col, 10) if on else f'<circle cx="{cx}" cy="{cy}" r="9" fill="none" stroke="{SLATE}" stroke-width="2"/>')
        p.append(text(x, 266, ("nothing changes", "a mistake costs one", "a mistake costs one", "a mistake costs them all")[i], 14, (GREEN, AMBER_LIGHT, AMBER_LIGHT, RED)[i], weight="bold"))
        if i < 3:
            p.append(arrow(x + 88, 168, x + 124, 168))
    return frame(900, 300, "Try it on one before you run it on all", p)


def flip_over():
    p = [card(36, 44, 330, 300, GREEN, 0.09), text(201, 74, "stay in bash", 18, GREEN, weight="bold"), card(534, 44, 330, 300, BLUE, 0.10), text(699, 74, "reach for Python", 18, BLUE, weight="bold")]
    p += [text(201, 112 + i * 34, s, 15, TEXT) for i, s in enumerate(("one command into the next", "quick file operations", "setting up an environment", "a one-off you run by hand"))]
    p += [code(201, 280, "journalctl | grep | tail", AMBER_LIGHT, 15), text(201, 318, "the data passes through", 14, MUTED)]
    p += [text(699, 112 + i * 34, s, 15, TEXT) for i, s in enumerate(("results collected across a loop", "a third awk", "ifs nested four deep", "tests, or JSON output", "someone else will maintain it"))]
    p += [text(699, 318, "you do something with the data", 14, MUTED), text(450, 164, "the script", 15, TEXT, weight="bold"), text(450, 184, "keeps growing", 15, TEXT, weight="bold"), arrow(380, 206, 520, 206)]
    return frame(900, 370, "When a script has outgrown bash", p)


def threads_or_processes():
    p = [text(235, 54, "40 services, every one hanging", 16, TEXT, weight="bold"), text(235, 76, "mostly waiting: threads win", 14, MUTED)]
    for i, (name, s, col) in enumerate((("one at a time", 120, RED), ("20 threads", 6, GREEN))):
        y = 108 + i * 78
        w = 330 * s / 120
        p += [text(50, y, name, 14, TEXT, "start"), f'<rect x="50" y="{y + 10}" width="{w}" height="30" rx="4" fill="{col}" fill-opacity="0.75"/>', text(50 + w + 10 if s < 60 else 50 + w - 10, y + 31, f"{s} s", 15, TEXT, "start" if s < 60 else "end", "bold")]
    p += [rule(450, 44, 450, 316), text(670, 54, "4 large configs, loaded and compared", 16, TEXT, weight="bold"), text(670, 76, "mostly computing: processes win", 14, MUTED)]
    for i, (name, s, col) in enumerate((("one at a time", 2.1, RED), ("threads", 2.3, RED), ("processes", 0.6, GREEN))):
        y = 108 + i * 66
        w = 330 * s / 2.4
        p += [text(500, y, name, 14, TEXT, "start"), f'<rect x="500" y="{y + 10}" width="{w}" height="28" rx="4" fill="{col}" fill-opacity="0.75"/>', text(500 + w - 10, y + 30, f"{s} s", 15, TEXT, "end", "bold")]
    p.append(text(235, 288, "Two rounds of 20, three seconds each", 14, MUTED))
    return frame(900, 340, "What threads speed up, and what they don't", p)


def where_values_come_from():
    p = [text(150, 56, "Outside your code", 16, TEXT, weight="bold")]
    for i, (a, b, col) in enumerate((("secrets manager", "", PURPLE), ("CI/CD secrets", "", BLUE), ("Kubernetes Secret", "", GREEN), (".env file", "development only", AMBER))):
        y = 72 + i * 66
        p += [card(40, y, 220, 50, col, 0.18), text(150, y + (31 if not b else 23), a, 15, TEXT, weight="bold"), text(150, y + 41, b, 12, MUTED), arrow(266, y + 25, 326, 190 + (i - 1.5) * 16)]
    p += [*block(420, 226, 170, 72, "os.environ", SLATE, "one place to read"), arrow(516, 186, 560, 186)]
    p += [f'<path d="M640,122 L716,186 L640,250 L564,186 Z" fill="{BLUE}" fill-opacity="0.18" stroke="{BLUE}" stroke-width="2.5"/>', text(640, 182, "all there", 14, TEXT, weight="bold"), text(640, 201, "at startup?", 14, TEXT, weight="bold"),
          arrow(720, 186, 748, 186), text(733, 172, "yes", 13, GREEN, weight="bold"), *block(812, 212, 104, 46, "run", GREEN), arrow(640, 254, 640, 288, RED), text(652, 276, "no", 13, RED, "start", "bold"),
          text(640, 312, "stop now, and name what's missing", 14, RED, weight="bold"),
          card(330, 50, 220, 54, RED, 0.12), text(440, 73, "written in the script", 14, TEXT, weight="bold"), text(440, 92, "never", 13, RED, weight="bold")]
    return frame(900, 345, "Where a script's credentials should come from", p)


FIGURES = {
    "cs/computational_thinking/four_pillars": four_pillars, "cs/big_o_notation/growth": growth, "cs/regular_expressions/pattern_match": pattern_match,
    "cs/type_systems_basics/types_as_sets": types_as_sets, "cs/what_is_computer_science/core_questions": core_questions, "k8s/contexts/three_parts": three_parts,
    "linux/finding_docs/ask_the_server": ask_the_server, "linux/getting_access/key_pair": key_pair, "linux/safety_guide/before_you_run": before_you_run,
    "python/safety_guide/one_before_all": one_before_all, "python/why_python/flip_over": flip_over, "python/stack_health/threads_or_processes": threads_or_processes,
    "python/env_and_secrets/where_values_come_from": where_values_come_from,
}
if __name__ == "__main__":
    save(FIGURES, OUT)
