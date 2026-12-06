#!/usr/bin/env python3
"""The World in One Page -- 6 Dec 2026: 38 stories.

A one-page newspaper front page drawn entirely in code (Python 3.13
standard library only).  Three AI-generated scene images are composited
in; every letter on the page is drawn by the built-in 5x7 bitmap font
below, so the text stays sharp at any size.

Deterministic: no network, no randomness, no clock.  Running this
script twice produces byte-identical output.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024

PAPER = (248, 242, 228)
INK = (22, 22, 22)
RED = (168, 32, 26)
GREY = (96, 90, 80)
BAR = (28, 28, 28)

# ---------------------------------------------------------------- font
# 5x7 bitmap glyphs, one integer per row (bit 4 = leftmost pixel).
# Uppercase only; lowercase input is folded to uppercase.

GLYPHS = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "+": (0x00, 0x04, 0x04, 0x0E, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00),
    "*": (0x00, 0x15, 0x0E, 0x15, 0x00, 0x00, 0x00),
    "<": (0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02),
    ">": (0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08),
    "_": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    "~": (0x00, 0x00, 0x00, 0x0E, 0x15, 0x00, 0x00),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "[": (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    "]": (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
}


def glyph(ch):
    return GLYPHS.get(ch.upper(), GLYPHS["?"])


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def wrap_words(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        cur = ""
        for word in words:
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= max_chars:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self):
        self.px = bytearray(PAPER * (W * H))

    def put(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(W, x + w)
        y1 = min(H, y + h)
        for yy in range(y0, y1):
            base = (yy * W + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def draw_text(self, x, y, text, scale=1, color=INK):
        cx = x
        for ch in text:
            rows = glyph(ch)
            for r in range(7):
                bits = rows[r]
                for c in range(5):
                    if bits & (0x10 >> c):
                        for dy in range(scale):
                            for dx in range(scale):
                                self.put(cx + c * scale + dx,
                                         y + r * scale + dy, color)
            cx += 6 * scale
        return cx

    def draw_centered(self, y, text, scale=1, color=INK):
        self.draw_text((W - text_width(text, scale)) // 2, y, text,
                       scale, color)

    def draw_block(self, x, y, text, max_chars, scale=1, color=INK,
                   leading=None):
        """Wrapped text block; returns the y just below the last line."""
        lh = 7 * scale + (2 if leading is None else leading)
        for line in wrap_words(text, max_chars):
            self.draw_text(x, y, line, scale, color)
            y += lh
        return y


# ---------------------------------------------------------------- PNG io

def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(path):
    """Decode an 8-bit non-interlaced RGB/RGBA PNG to (w, h, rows)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG: " + path
    pos = 8
    w = h = None
    ctype = None
    idat = bytearray()
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            assert depth == 8 and inter == 0, "unsupported PNG depth/interlace"
            assert ctype in (2, 6), "unsupported colour type %d" % ctype
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
        pos += 12 + ln
    ch = 3 if ctype == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b = prev[i]
            c = prev[i - ch] if i >= ch else 0
            if f == 1:
                line[i] = (line[i] + a) & 0xFF
            elif f == 2:
                line[i] = (line[i] + b) & 0xFF
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 0xFF
            elif f == 4:
                line[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        rows.append(bytes(line))
        prev = line
    return w, h, ch, rows


def blit_cover(cv, path, x, y, bw, bh):
    """Draw image into box (x, y, bw, bh), centre-cropped to fill."""
    sw, sh, ch, rows = decode_png(path)
    # Posterise the photo a little: keeps the final PNG small and the
    # print look consistent.  6 bits per channel is plenty at this size.
    # Largest source window with the box aspect ratio, centred.
    cw = min(sw, int(sh * bw / bh))
    chh = int(cw * bh / bw)
    ox = (sw - cw) // 2
    oy = (sh - chh) // 2
    for dy in range(bh):
        sy = oy + int(dy * chh / bh)
        srow = rows[sy]
        for dx in range(bw):
            sx = ox + int(dx * cw / bw)
            i = sx * ch
            r = srow[i] & 0xFC
            g = srow[i + 1] & 0xFC
            b = srow[i + 2] & 0xFC
            cv.put(x + dx, y + dy, (r, g, b))
    # Thin frame around the picture.
    cv.hline(x, y, bw, INK)
    cv.hline(x, y + bh - 1, bw, INK)
    cv.rect(x, y, 1, bh, INK)
    cv.rect(x + bw - 1, y, 1, bh, INK)


def encode_png(cv):
    def chunk(kind, body):
        out = struct.pack(">I", len(body)) + kind + body
        return out + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += cv.px[yy * W * 3:(yy + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- content
# 38 verified stories (each checked against at least two sources).
# Format: (region, headline + one-line body).  Gambia: voting was held
# 5 Dec; official results were expected Sunday night -- no winner is
# claimed anywhere on this page.

STORIES = [
    ("NORTH AMERICA",
     "BITCOIN BELOW $41,000: low $40,906.74 on Sat, first since Jan 2024; "
     "down 50% in a month from $80,428."),
    ("NORTH AMERICA",
     "CRYPTO LIQUIDATIONS $3.5-3.9BN in 24 hours, mostly longs; US spot "
     "ETF outflows in the hundreds of millions."),
    ("NORTH AMERICA",
     "BITCOIN MARKET CAP below $1tn; total crypto under $2tn; Fear & "
     "Greed Index at a record low of 2-9."),
    ("NORTH AMERICA",
     "STANDARD CHARTERED cuts its Bitcoin target to $60,000 for end-2026, "
     "citing network upgrade coordination risk."),
    ("NORTH AMERICA",
     "SELLOFF TRIGGERS: an NSA warning and AI encryption findings; "
     "OpenAI and Anthropic say nothing was hacked."),
    ("NORTH AMERICA",
     "NIDAL HASAN executed by firing squad at Fort Hood, Sat 13:00 CST; "
     "first US military execution since 1961."),
    ("NORTH AMERICA",
     "TRUMP names UN envoy Mike Waltz White House press secretary from "
     "1 Jan; third senior comms pick of the term."),
    ("NORTH AMERICA",
     "TRUMP renames San Bernardino National Forest after actor John Wayne."),
    ("NORTH AMERICA",
     "MANGIONE lawyers ask for a maximum sentence of 25 years."),
    ("NORTH AMERICA",
     "HEGSETH seeks a $1.5tn Pentagon budget for 2027, up from $901bn "
     "approved for 2026."),
    ("NORTH AMERICA",
     "US F-16 crashes near the Strait of Hormuz; the pilot is rescued "
     "with help from a drone boat."),
    ("NORTH AMERICA",
     "NVIDIA chief Jensen Huang testifies behind closed doors to "
     "Congress; 10-Q delayed, material weakness found."),
    ("NORTH AMERICA",
     "JOHN BOLTON sentenced to 6 months in prison over mishandling "
     "classified material."),
    ("NORTH AMERICA",
     "TRUMP pardons jazz singer Billie Holiday posthumously, plus 63 "
     "other pardons and commutations."),
    ("EUROPE",
     "MI6 CHIEF: 600,000+ Russian troops killed in Ukraine; warns of "
     "\"potentially catastrophic\" AI risk."),
    ("EUROPE",
     "RUSSIAN STRIKE on Kyiv, 2 Dec, kills 6; the British ambassador's "
     "residence is damaged."),
    ("EUROPE",
     "SAROV NUCLEAR CENTRE fire kills 5 staff in a propellant blast; "
     "officials say no radiation leaked."),
    ("EUROPE",
     "RUSSIA proposes a local ceasefire from 5 Dec to repair power lines "
     "at the Zaporizhzhia nuclear plant."),
    ("EUROPE",
     "SPAIN ELECTION: PP first, majority with Vox (provisional); Sanchez "
     "quits as Socialist leader."),
    ("EUROPE",
     "FRANCE to halve Russian tourist visas 2025-27; Russia summons UK "
     "and French envoys over an alleged fake call transcript."),
    ("EUROPE",
     "WMO WARNS a strong El Nino could persist into 2027."),
    ("MIDDLE EAST",
     "SAUDI-LED COALITION strikes the Houthis after a Ras Isa warning; "
     "the Houthis threaten Jeddah and Riyadh."),
    ("MIDDLE EAST",
     "FLOODS swamp Gaza tent camps housing about 1.4m displaced people; "
     "aid groups warn of cold and disease."),
    ("MIDDLE EAST",
     "HEZBOLLAH chief Naim Qassem announces a political movement as "
     "protests enter day five."),
    ("AFRICA",
     "GAMBIA VOTES 5 Dec; Barrow seeks a third term; 7 candidates, "
     "~1.15m voters; results due Sun night."),
    ("AFRICA",
     "AT LEAST 23 African migrants die as a boat sinks off Tunisia, "
     "including 4 children."),
    ("AFRICA",
     "MADAGASCAR court issues international arrest warrants for "
     "ex-president Rajoelina and ex-PM Ntsay."),
    ("AFRICA",
     "FRN REBELS seize Luvungi in South Kivu, DR Congo, pushing toward "
     "Uvira; residents flee to Burundi."),
    ("ASIA",
     "REKO DIQ ATTACK in Pakistan: 8 killed, incl. 2 Australians and 1 "
     "South African; about 30 staff held hostage."),
    ("ASIA",
     "INDIA'S RBI raises the repo rate 50 bps to 6%, the biggest hike "
     "since Sep 2022; inflation 6.1% in Oct."),
    ("ASIA",
     "INDIA passes delimitation and 33% women's reservation bills; Lok "
     "Sabha seats to rise to a maximum of 850."),
    ("ASIA",
     "CHINA TUNNEL FIRE kills 26 as a truck burns inside an expressway "
     "tunnel."),
    ("ASIA",
     "REUTERS: China tests satellite-based missile interception."),
    ("ASIA",
     "KIM JONG UN ends a state visit to China after meeting President "
     "Xi Jinping."),
    ("ASIA",
     "INDONESIA: at least 62 killed in unrest after an attack on Papuan "
     "students, police say."),
    ("LATIN AMERICA & OCEANIA",
     "BOLSONARO leaves hospital to recover at home under house arrest; "
     "serving a 27-year sentence."),
    ("LATIN AMERICA & OCEANIA",
     "EDMUNDO GONZALEZ returns to Venezuela after 27 months in exile "
     "in Spain."),
    ("LATIN AMERICA & OCEANIA",
     "BONDI BEACH: about 15,000 expected at the 1st anniversary Sunday; "
     "PM Albanese warns of a \"very difficult\" weekend."),
]

TIMELINE = [
    "2 DEC - RUSSIA STRIKES KYIV, 6 KILLED",
    "3 DEC - INDIA PASSES DELIMITATION BILLS 177-65",
    "4 DEC ~04:30 UTC - RBI SETS REPO RATE AT 6%",
    "4 DEC EVE - SAROV FIRE KILLS 5; BITCOIN UNDER $50,000",
    "5 DEC EARLY - REKO DIQ ATTACK; BITCOIN UNDER $41,000",
    "5 DEC 08:00-17:00 GMT - GAMBIA VOTES, MARBLES INTO DRUMS",
    "5 DEC 19:00 UTC - NIDAL HASAN EXECUTED AT FORT HOOD",
    "5-6 DEC - CHINA TUNNEL FIRE KILLS 26; BOLSONARO LEAVES HOSPITAL",
    "6 DEC EVE - GAMBIA RESULTS EXPECTED",
]

TICKER = ("BITCOIN $40,906.74, DOWN 50% IN A MONTH  -  REKO DIQ: 8 KILLED, "
          "~30 HOSTAGES  -  GAMBIA VOTES, RESULTS DUE SUN NIGHT  -  MI6: "
          "600,000+ RUSSIAN TROOPS KILLED  -  RBI RATE 6%  -  CHINA TUNNEL "
          "FIRE: 26 DEAD  -  SPAIN: PP FIRST  -  ")

FOOTER = ("SOURCES: REUTERS - BBC - CNBC - AP - AL JAZEERA - WMO - XINHUA - "
          "THE HINDU - FXSTREET - EVERY STORY CHECKED AGAINST AT LEAST TWO "
          "SOURCES - ALL TEXT DRAWN IN CODE")


def build():
    cv = Canvas()
    here = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.join(here, "assets")

    # ---- masthead ---------------------------------------------------
    cv.hline(24, 16, W - 48, INK, 3)
    cv.draw_centered(26, "THE WORLD IN ONE PAGE", 5, INK)
    cv.hline(24, 66, W - 48, INK, 2)
    cv.draw_centered(74, "SUNDAY 6 DECEMBER 2026  -  38 STORIES  -  7 REGIONS",
                     1, RED)
    cv.draw_centered(88, "THE WORLD IN ONE PAGE - 6 DEC 2026: 38 STORIES",
                     1, INK)
    cv.hline(24, 104, W - 48, INK, 1)

    # ---- lead + main photo ------------------------------------------
    cv.draw_text(24, 116, "LEAD - MARKETS IN FREEFALL", 1, RED)
    y = cv.draw_block(24, 130, "BITCOIN CRASHES BELOW $41,000", 26, 2, INK)
    y = cv.draw_block(24, y + 4,
                      "Lowest since Jan 2024 as $3.9bn of crypto positions "
                      "are liquidated; Standard Chartered slashes its target "
                      "to $60,000.", 52, 1, INK)
    y = cv.draw_block(24, y + 6,
                      "REKO DIQ: 8 KILLED, ~30 HOSTAGES in a Pakistan mine "
                      "attack. GAMBIA VOTES: 1.15m voters cast marbles; "
                      "results due Sunday night.", 52, 1, INK)
    blit_cover(cv, os.path.join(assets, "scene-bitcoin.png"), 576, 116, 424, 168)
    cv.draw_text(576, 290, "BITCOIN BELOW $41,000 - LOWEST SINCE JAN 2024",
                 1, GREY)

    # ---- photo row ----------------------------------------------------
    blit_cover(cv, os.path.join(assets, "scene-map.png"), 24, 312, 480, 152)
    blit_cover(cv, os.path.join(assets, "scene-gambia.png"), 520, 312, 480, 152)
    cv.draw_text(24, 470, "38 STORIES, 7 REGIONS - FORT HOOD TO BONDI BEACH",
                 1, GREY)
    cv.draw_text(520, 470, "GAMBIA VOTES WITH MARBLES - RESULTS DUE SUN NIGHT",
                 1, GREY)
    cv.hline(24, 486, W - 48, INK, 2)

    # ---- story columns ------------------------------------------------
    cols = [STORIES[0:13], STORIES[13:26], STORIES[26:38]]
    xs = (24, 352, 680)
    cw = 312
    max_chars = cw // 6
    for ci, col in enumerate(cols):
        x = xs[ci]
        yy = 494
        region = None
        for reg, text in col:
            if reg != region:
                region = reg
                cv.draw_text(x, yy, region, 1, RED)
                cv.hline(x, yy + 10, cw, RED, 1)
                yy += 13
            n = STORIES.index((reg, text)) + 1
            yy = cv.draw_block(x, yy, "%02d  %s" % (n, text), max_chars,
                               1, INK)
            yy += 2
    cv.hline(24, 878, W - 48, INK, 2)

    # ---- timeline ------------------------------------------------------
    cv.draw_text(24, 888, "TIMELINE (UTC)", 1, RED)
    tline = "  -  ".join(TIMELINE)
    yy = cv.draw_block(24, 902, tline, 160, 1, INK)
    cv.hline(24, 950, W - 48, INK, 1)

    # ---- ticker + footer ----------------------------------------------
    cv.rect(24, 958, W - 48, 22, BAR)
    cv.draw_text(30, 964, TICKER[:155], 1, (248, 242, 228))
    cv.draw_centered(988, FOOTER, 1, GREY)
    return cv


def output_dir():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(d, exist_ok=True)
    return d


def main():
    cv = build()
    path = os.path.join(output_dir(), "entry.png")
    with open(path, "wb") as f:
        f.write(encode_png(cv))
    print("wrote %s (%d bytes)" % (path, os.path.getsize(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
