#!/usr/bin/env python3
"""Figures for the first Security articles and three on network basics.

The network behaviour was reproduced with Linux network namespaces, the TPM's with swtpm, the CA's with OpenSSL 3.

Usage: python3 illustrations/trust_and_packets.py [output directory]     (public/images by default)
"""
import sys
from pathlib import Path

from first_figures import SLATE, frame, rule
from k8s_security import AMBER, AMBER_LIGHT, BLUE, GREEN, HERE, MUTED, PURPLE, RED, TEXT, arrow, block, card, code, cross, save, text

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "images"


def bold(x, y, s, size=15, color=TEXT, anchor="middle"):
    return text(x, y, s, size, color, anchor, "bold")


def two_parts():
    p = []
    for k, (prefix, y) in enumerate(((24, 70), (26, 210))):
        bits = "".join(f"{o:08b}" for o in (10, 0, 2, 20))
        for i, b in enumerate(bits):
            x = 60 + i * 23 + (i // 8) * 14
            col = BLUE if i < prefix else GREEN
            p += [f'<rect x="{x}" y="{y}" width="20" height="30" rx="3" fill="{col}" fill-opacity="0.38" stroke="{col}"/>', code(x + 10, y + 21, b, TEXT, 15)]
        for o, n in enumerate((10, 0, 2, 20)):
            p.append(code(60 + o * 198 + 91, y - 12, str(n), AMBER_LIGHT, 18))
        cut = 60 + prefix * 23 + (prefix // 8) * 14 - (8.5 if prefix == 24 else 1.5)
        p += [rule(cut, y - 26, cut, y + 62, AMBER, 3), bold(cut - 14, y + 56, f"network: {prefix} bits", 15, "#90cdf4", "end"),
              bold(cut + 14, y + 56, ("8 bits: 256 addresses", "6 bits: 64 addresses")[k], 15, GREEN, "start"), code(60, y + 56, f"10.0.2.20/{prefix}", TEXT, 17, "start")]
    return frame(900, 300, "An IP address is a network part and a machine part", p)


def way_back():
    return frame(900, 300, "A request that arrives, and a reply that can't", [
        *block(120, 150, 150, 70, "client", BLUE), code(120, 176, "10.0.1.10", TEXT, 15), *block(440, 150, 130, 70, "router", AMBER), *block(750, 150, 150, 70, "server", PURPLE), code(750, 176, "10.0.2.20", TEXT, 15),
        arrow(206, 104, 364, 104, GREEN), arrow(516, 104, 664, 104, GREEN), bold(285, 92, "request", 14, GREEN), bold(590, 92, "arrives", 14, GREEN),
        arrow(664, 140, 590, 140, RED, "6 5"), cross(572, 140), text(590, 166, "no reply sent", 14, "#fc8181"),
        card(40, 206, 330, 58, SLATE, 0.12), bold(205, 230, "what the client sees", 14, MUTED), code(205, 252, "Connection timed out", "#fc8181", 15),
        card(530, 206, 330, 58, RED, 0.10), bold(695, 230, "the server's whole routing table", 14, MUTED), code(695, 252, "10.0.2.0/24 dev eth0", TEXT, 15)])


def nat():
    p = [*block(120, 160, 150, 70, "your machine", BLUE), code(120, 188, "10.0.1.10", TEXT, 14), *block(440, 160, 150, 70, "NAT router", AMBER), code(440, 188, "203.0.113.5", TEXT, 14), *block(765, 160, 150, 70, "web server", PURPLE), code(765, 188, "198.51.100.7", TEXT, 14),
         arrow(208, 108, 354, 108, GREEN), arrow(530, 108, 678, 108, GREEN), arrow(676, 146, 532, 146, BLUE), arrow(352, 146, 208, 146, BLUE),
         text(280, 58, "from", 13, MUTED), code(280, 78, "10.0.1.10:44060", TEXT, 14), text(604, 58, "from", 13, MUTED), code(604, 78, "203.0.113.5:61001", AMBER_LIGHT, 14),
         text(604, 170, "reply to 61001", 13, MUTED), text(280, 170, "reply to 44060", 13, MUTED),
         card(250, 216, 380, 66, AMBER, 0.12), bold(440, 240, "the router's note", 14, MUTED), code(440, 266, "61001  =  10.0.1.10:44060", TEXT, 16)]
    return frame(900, 310, "NAT swaps the private address for a public one, and remembers it", p)


def answers():
    p = [*block(110, 215, 150, 80, "one SYN", BLUE, "“can we talk?”")]
    rows = (("SYN-ACK comes back", "succeeded!", "something is listening", GREEN), ("reset comes back", "Connection refused", "machine is up, nothing listening", AMBER), ("silence", "timed out", "dropped, or no way back", RED),
            ("a note from the path", "No route to host", "a reject rule, or host is off", PURPLE), ("never sent", "Network is unreachable", "no route on this machine", SLATE))
    for i, (what, msg, why, col) in enumerate(rows):
        y = 34 + i * 64
        p += [arrow(200, 175 + (i - 2) * 9, 262, y + 26, MUTED), card(270, y, 594, 52, col, 0.14), bold(286, y + 32, what, 15, TEXT, "start"), code(460, y + 32, msg, AMBER_LIGHT, 14, "start"), text(850, y + 32, why, 14, TEXT, "end")]
    return frame(900, 378, "What each connection error means", p)


def trust_map():
    def num(x, y, n):
        return f'<circle cx="{x}" cy="{y}" r="13" fill="{AMBER}"/>' + text(x, y + 5, str(n), 14, "#1a202c", weight="bold")
    p = [card(34, 44, 210, 236, RED, 0.07), bold(139, 70, "outside", 15, "#fc8181"), card(312, 44, 280, 236, BLUE, 0.07), bold(452, 70, "your services", 15, "#90cdf4"), card(670, 44, 196, 236, GREEN, 0.07), bold(768, 70, "your data", 15, GREEN),
         *block(135, 152, 140, 50, "browser", RED), *block(135, 248, 140, 50, "another company", RED), *block(385, 152, 112, 50, "gateway", BLUE), *block(505, 248, 124, 50, "application", BLUE), *block(765, 248, 130, 56, "database", GREEN),
         arrow(216, 126, 318, 126), num(278, 126, 1), arrow(216, 222, 432, 222), num(278, 222, 2), arrow(440, 154, 478, 184, MUTED), arrow(580, 222, 690, 222), num(631, 222, 3),
         card(312, 306, 280, 72, PURPLE, 0.10), *block(385, 366, 122, 44, "build pipeline", PURPLE), arrow(456, 336, 505, 256), num(488, 284, 4), text(532, 350, "its own group", 13, MUTED)]
    return frame(900, 402, "A system drawn as groups, with the arrows that cross between them", p)


def chains():
    p = []
    data = ((165, "a website", ("site's certificate", "intermediate", "root certificate"), "in your trust store", BLUE), (450, "a package", ("the package", "the package list", "distribution's key"), "on the install image", GREEN), (735, "a computer starting", ("kernel", "bootloader", "firmware's key"), "set at the factory", PURPLE))
    for x, head, items, how, col in data:
        p.append(bold(x, 56, head, 17))
        for i, it in enumerate(items):
            y = 76 + i * 76
            root = i == 2
            p += [card(x - 110, y, 220, 48, AMBER if root else col, 0.30 if root else 0.16, 3 if root else 2), bold(x, y + 30, it, 15)]
            if i < 2:
                p += [arrow(x, y + 74, x, y + 54, MUTED), text(x + 14, y + 68, "vouches for", 12, MUTED, "start")]
        p.append(text(x, 296, how, 14, AMBER_LIGHT))
    return frame(900, 322, "Three chains of trust, each resting on a root", p)


def layers():
    p = []
    rows = (("root CA", "offline, used a few times a year", "10 years or more", "every client's trust store must change", RED, AMBER), ("intermediate CA", "online, signs all day", "about a year", "the root signs a new one", GREEN, BLUE), ("server certificates", "one for each server", "days or weeks", "issue another", GREEN, PURPLE))
    p += [text(195, 48, "", 12), bold(478, 48, "lasts", 14, MUTED), bold(720, 48, "if its key is stolen", 14, MUTED)]
    for i, (n, use, life, lost, lc, col) in enumerate(rows):
        y = 62 + i * 92
        p += [card(40, y, 330, 64, col, 0.20), bold(205, y + 27, n, 17), text(205, y + 49, use, 14, MUTED), text(478, y + 38, life, 15, TEXT), card(580, y + 8, 284, 48, lc, 0.12), text(722, y + 37, lost, 14, TEXT)]
        if i < 2:
            p += [arrow(205, y + 66, 205, y + 86), text(222, y + 82, "signs", 13, MUTED, "start")]
    return frame(900, 336, "Root, intermediate and server certificates", p)


def measured_boot():
    p = []
    for y, head, boot, val, out, col in ((44, "a normal start", "bootloader", "7c1e…", "disk key released", GREEN), (190, "a changed bootloader", "changed", "e09b…", "refused", RED)):
        c2 = BLUE if col == GREEN else RED
        p += [bold(40, y + 18, head, 15, col, "start"), *block(110, y + 94, 124, 50, "firmware", BLUE), arrow(180, y + 68, 226, y + 68), *block(300, y + 94, 124, 50, boot, c2), arrow(370, y + 68, 416, y + 68), *block(486, y + 94, 118, 50, "kernel", BLUE),
              text(300, y + 118, "measured, then run", 13, MUTED), text(486, y + 118, "measured, then run", 13, MUTED), arrow(556, y + 68, 604, y + 68, MUTED), card(612, y + 40, 112, 58, AMBER, 0.16), text(668, y + 62, "register", 13, MUTED), code(668, y + 84, val, AMBER_LIGHT, 16),
              arrow(728, y + 68, 756, y + 68, col), card(762, y + 40, 104, 58, col, 0.18)]
        w = out.rsplit(" ", 1) if " " in out else (out,)
        p += [bold(814, y + (63 if len(w) == 2 else 74) + i * 20, s, 14, col) for i, s in enumerate(w)]
    return frame(900, 335, "Each stage is measured before it runs, and the result decides whether the key is released", p)


FIGURES = {"networking/ip_addresses/two_parts": two_parts, "networking/routes_and_nat/way_back": way_back, "networking/routes_and_nat/nat": nat, "networking/refused_or_timed_out/answers": answers,
           "security/trust_boundaries/map": trust_map, "security/root_of_trust/chains": chains, "security/certificate_authorities/layers": layers, "security/tpm/measured_boot": measured_boot}
if __name__ == "__main__":
    save(FIGURES, OUT)
