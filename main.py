#!/usr/bin/env python3
"""World news in one image: Sunday 6 December 2026.

Draws a 1024x1024 hand-made pixel-art news poster with the Python
standard library only. No network, no files read, no randomness: the
same run always writes the same bytes.

Layout: a masthead with the date, then eight story cards in a
two-by-four grid, each with a small pixel icon, a headline and a
three-line standfirst, then an ALSO line and a footer.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# Palette: deep navy paper, pale ink, warm amber accent.
PAPER = (13, 21, 38)
CARD = (22, 35, 58)
INK = (240, 234, 214)
MUTED = (148, 163, 184)
AMBER = (245, 166, 35)
RULE = (245, 166, 35)
ACCENTS = [
    (229, 72, 77),    # red
    (247, 107, 21),   # orange
    (255, 197, 61),   # yellow
    (70, 167, 88),    # green
    (62, 155, 255),   # blue
    (18, 165, 148),   # teal
    (142, 78, 198),   # purple
    (233, 61, 130),   # pink
]

# 5x7 pixel font, drawn from scratch. '#' is a lit pixel.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}

# 13x13 pixel icons, one per story. '#' paints the card accent,
# 'W' paints pale ink, '.' is transparent.
ICONS = {
    "tanker": (
        ".....W.......",
        "....WWW......",
        "...W.W.W.....",
        "....WWW......",
        ".....W.......",
        ".............",
        ".###########.",
        ".#..#.#..#.#.",
        ".###########.",
        "..#########..",
        "...#######...",
        ".............",
        ".............",
    ),
    "jet": (
        "...........##",
        "..........##.",
        "....#...###..",
        "..#########..",
        "...#######...",
        "....#####....",
        "...##...##...",
        "..##.....##..",
        ".............",
        ".............",
        ".............",
        ".............",
        ".............",
    ),
    "tunnel": (
        ".....W.......",
        "....WWW......",
        "...WWWWW.....",
        "....WWW......",
        ".....W.......",
        "...#####.....",
        "..#######....",
        "..#######....",
        "..##...##....",
        "..##...##....",
        "..##...##....",
        "..#######....",
        ".............",
    ),
    "mine": (
        "......#......",
        ".....###.....",
        "....#.#.#....",
        "...##...##...",
        "..##.....##..",
        ".##.......##.",
        "#############",
        ".##.#####.##.",
        ".##.#####.##.",
        "..#########..",
        ".............",
        ".............",
        ".............",
    ),
    "podium": (
        "......W......",
        ".....WWW.....",
        "......W......",
        "......#......",
        ".....###.....",
        "...#######...",
        "...#######...",
        "....#####....",
        "....#####....",
        "....#####....",
        "...#######...",
        "..#########..",
        ".............",
    ),
    "missile": (
        "......#......",
        ".....###.....",
        ".....###.....",
        "....#####....",
        "....#####....",
        "....#####....",
        "...#######...",
        "..##.###.##..",
        "..#..###..#..",
        ".....###.....",
        "....##.##....",
        "...##...##...",
        ".............",
    ),
    "passport": (
        ".###########.",
        ".#.........#.",
        ".#.#######.#.",
        ".#.#.....#.#.",
        ".#.#.###.#.#.",
        ".#.#.....#.#.",
        ".#.#######.#.",
        ".#.........#.",
        ".#.#######.#.",
        ".#.#.....#.#.",
        ".###########.",
        ".............",
        ".............",
    ),
    "ball": (
        "....#####....",
        "...#######...",
        "..##.###.##..",
        "..#.#####.#..",
        ".#.#######.#.",
        ".#.#######.#.",
        "..#######.#..",
        "...#######...",
        "....#####....",
        ".............",
        ".............",
        ".............",
        ".............",
    ),
}

# The day's eight stories: tag, headline, standfirst, icon key.
# Each was checked against at least two public news sources dated
# 6 December 2026 (or the front pages of that morning). The coloured
# tag on each card follows the 3 December winner's layout: it names
# the story's region or field at a glance.
STORIES = [
    (
        "MIDDLE EAST",
        "FIVE TANKERS ABLAZE IN HORMUZ",
        "IRAN SAYS FIVE TANKERS WERE HIT BY BLASTS AND FIRE IN THE "
        "STRAIT. THE CLAIMS ARE UNVERIFIED.",
        "tanker",
    ),
    (
        "MIDDLE EAST",
        "F-16 DOWN OVER HORMUZ",
        "A U.S. JET WENT DOWN NEAR THE STRAIT AND ITS PILOT WAS "
        "RESCUED BY A DRONE BOAT. THE CAUSE IS UNCLEAR.",
        "jet",
    ),
    (
        "CHINA",
        "TUNNEL FIRE KILLS 26 IN CHINA",
        "A TRUCK FIRE IN A FUJIAN EXPRESSWAY TUNNEL TRAPPED A BUS. "
        "THE DEADLIEST ROAD TUNNEL FIRE IN YEARS.",
        "tunnel",
    ),
    (
        "PAKISTAN",
        "PAKISTAN ENDS MINE SIEGE",
        "ALL MILITANTS WERE KILLED AND EIGHT HOSTAGES DIED AT THE "
        "REKO DIQ MINE, OFFICIALS SAID.",
        "mine",
    ),
    (
        "U.S.",
        "WALTZ NAMED PRESS SECRETARY",
        "TRUMP TAPPED U.N. ENVOY MIKE WALTZ AS HIS NEXT PRESS "
        "SECRETARY. HE STARTS ON JANUARY 1.",
        "podium",
    ),
    (
        "SAUDI ARABIA",
        "SAUDIS DOWN MISSILE AT RIYADH",
        "THE COALITION INTERCEPTED A HOUTHI MISSILE AND DRONE "
        "HEADED FOR THE SAUDI CAPITAL.",
        "missile",
    ),
    (
        "EUROPE",
        "FRANCE TO HALVE RUSSIAN VISAS",
        "PARIS WILL CUT TOURIST VISAS FOR RUSSIANS IN HALF IN 2027 "
        "OVER THE WAR IN UKRAINE.",
        "passport",
    ),
    (
        "SPORT",
        "MAN UTD END WINLESS RUN",
        "UNITED BEAT COVENTRY 3-1 TO END AN 11-GAME WINLESS RUN IN "
        "THE PREMIER LEAGUE.",
        "ball",
    ),
]

ALSO_LINE = "ALSO: GAZA FLOODING RAISES HEALTH RISKS FOR FAMILIES IN TENTS"
FOOTER = "SUNDAY 6 DECEMBER 2026 - THE WORLD IN ONE IMAGE"


class Canvas:
    """A plain RGB pixel buffer with tiny drawing helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        stride = self.width * 3
        for yy in range(y0, y1):
            base = yy * stride + x0 * 3
            self.pixels[base:base + len(row)] = row

    def text(self, x, y, line, scale, colour):
        """Draw one line of 5x7 text at integer scale."""
        cx = x
        for ch in line:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(
                            cx + col * scale, y + row * scale,
                            scale, scale, colour,
                        )
            cx += 6 * scale

    def text_width(self, line, scale):
        return len(line) * 6 * scale - scale

    def centred_text(self, y, line, scale, colour):
        w = self.text_width(line, scale)
        self.text((self.width - w) // 2, y, line, scale, colour)

    def icon(self, x, y, name, scale, colour, pale):
        grid = ICONS[name]
        for row, line in enumerate(grid):
            for col, cell in enumerate(line):
                if cell == "#":
                    self.fill_rect(x + col * scale, y + row * scale,
                                   scale, scale, colour)
                elif cell == "W":
                    self.fill_rect(x + col * scale, y + row * scale,
                                   scale, scale, pale)


def wrap(text, max_chars, max_lines):
    """Greedy word wrap, capped at max_lines lines."""
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if len(trial) <= max_chars:
            current = trial
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
    if len(lines) < max_lines and current:
        lines.append(current)
    return lines[:max_lines]


def png_bytes(canvas):
    """Encode the canvas as a PNG (filter 0, fixed zlib level)."""
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        raw += canvas.pixels[y * stride:(y + 1) * stride]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height,
                       8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def draw_poster():
    art = Canvas(WIDTH, HEIGHT, PAPER)

    # Masthead.
    art.centred_text(26, "WORLD NEWS", 7, INK)
    art.centred_text(92, "SUNDAY 6 DECEMBER 2026", 4, AMBER)
    art.fill_rect(48, 138, WIDTH - 96, 4, RULE)

    # Story grid: two columns, four rows.
    grid_top = 162
    grid_left = 24
    gap = 16
    card_w = 480
    card_h = 182
    for index, (tag, headline, standfirst, icon) in enumerate(STORIES):
        col = index % 2
        row = index // 2
        x = grid_left + col * (card_w + gap)
        y = grid_top + row * (card_h + gap)
        accent = ACCENTS[index % len(ACCENTS)]
        art.fill_rect(x, y, card_w, card_h, CARD)
        art.fill_rect(x, y, 6, card_h, accent)
        art.icon(x + card_w - 66, y + 14, icon, 4, accent, INK)
        art.text(x + 18, y + 10, tag, 2, accent)
        head_lines = wrap(headline, 21, 2)
        for i, line in enumerate(head_lines):
            art.text(x + 18, y + 30 + i * 26, line, 3, INK)
        art.fill_rect(x + 18, y + 86, 44, 3, accent)
        sub_lines = wrap(standfirst, 37, 3)
        for i, line in enumerate(sub_lines):
            art.text(x + 18, y + 98 + i * 17, line, 2, MUTED)
        art.text(x + 18, y + card_h - 28, "%02d" % (index + 1), 2, accent)

    # Also line and footer.
    art.centred_text(950, ALSO_LINE, 2, AMBER)
    art.centred_text(980, FOOTER, 2, MUTED)
    return art


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = png_bytes(draw_poster())
    with open(path, "wb") as handle:
        handle.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
