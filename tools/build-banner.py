#!/usr/bin/env python3
"""Generate the profile banner: assets/banner-light.svg and assets/banner-dark.svg.

The banner is generated, never edited by hand. Its inputs are:

  * the Ângulo color tokens (tokens.cor.json), read at run time, so no color
    literal lives in this script;
  * the Ângulo display font (Bricolage Grotesque SemiBold, OFL 1.1), whose
    outlines are written into the SVG as paths. GitHub serves README images
    under a content security policy that blocks fonts, so text set in a web
    font has to travel as geometry.

The trace under the name is not decoration made up for the occasion: it is
the D+ and D- lines of one USB full-speed start-of-frame packet (SYNC, PID
0xA5, frame number 1, CRC5, EOP), NRZI-encoded the way a sniffer sees it.
The CRC5 routine is checked against the four reference vectors of the
USB-IF white paper "Cyclic Redundancy Checks in USB" before anything is
drawn.

Usage:
    tools/build-banner.py            write both files
    tools/build-banner.py --check    exit 1 if the committed files differ
                                     from what the inputs generate

Requires fontTools and brotli (for WOFF2).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

REPO = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_ANGULO = pathlib.Path.home() / "Documentos" / "simut-rx" / "design"

NAME = "Ângelo Moisés Alves"

# Geometry, in SVG user units. Every distance is a multiple of the 4-unit
# grid of the Ângulo spacing scale.
WIDTH = 880
HEIGHT = 232
MARGIN = 32          # espaco-6
NAME_SIZE = 48
NAME_BASELINE = 88
TRACKING_EM = -0.02  # the display style of the Ângulo type scale
RADIUS_TOKEN = "cartao"

BIT = 20             # width of one bit time
LABEL_COLUMN = 32    # room for "D+" and "D-" to the left of the lanes
TRACE_TOP = 124      # top of the D+ lane
LANE = 16            # height of one lane (signal swing)
LANE_GAP = 8         # space between the D+ and D- lanes
IDLE_BEFORE = 3      # bit times of idle shown before the packet
RULER_GAP = 12       # from the D- lane down to the field ruler
TICK = 4
LABEL_SIZE = 12
LABEL_DROP = 20      # from the ruler down to the baseline of the labels
STROKE_SIGNAL = 2
STROKE_RULE = 1
NARROW = 600         # below this rendered width the annotations are hidden

# The fields of a start-of-frame packet, in bit times.
FIELDS = (("SYNC", 8), ("PID SOF", 8), ("frame 1", 11), ("CRC5", 5), ("EOP", 3))


# --------------------------------------------------------------------------
# USB packet
# --------------------------------------------------------------------------

def crc5(bits: list[int]) -> list[int]:
    """USB token CRC (x^5 + x^2 + 1), bits in transmission order."""
    reg = 0b11111
    for bit in bits:
        top = (reg >> 4) & 1
        reg = (reg << 1) & 0b11111
        if bit ^ top:
            reg ^= 0b00101
    reg ^= 0b11111
    return [(reg >> shift) & 1 for shift in (4, 3, 2, 1, 0)]


CRC5_VECTORS = {
    # payload bits as sent -> CRC5 bits as sent; from the USB-IF white paper.
    "10101000111": "10111",  # SETUP, address 0x15, endpoint 0xE
    "01011100101": "11100",  # OUT, address 0x3A, endpoint 0xA
    "00001110010": "01110",  # IN, address 0x70, endpoint 0x4
    "10000000000": "10111",  # SOF, frame 0x001
}


def self_check_crc5() -> None:
    for payload, expected in CRC5_VECTORS.items():
        got = "".join(str(b) for b in crc5([int(c) for c in payload]))
        if got != expected:
            raise SystemExit(
                f"CRC5 self-check failed for {payload}: got {got}, expected {expected}"
            )


def lsb_first(value: int, width: int) -> list[int]:
    return [(value >> i) & 1 for i in range(width)]


def sof_packet_bits(frame: int) -> list[int]:
    """Data bits of a start-of-frame packet, in transmission order."""
    sync = lsb_first(0x80, 8)
    pid = lsb_first(0xA5, 8)          # SOF: PID 0101, check field 1010
    number = lsb_first(frame, 11)
    bits = sync + pid + number + crc5(number)
    # Bit stuffing: a zero follows six consecutive ones. Frame 1 never needs
    # it; refuse a frame number that would, rather than draw a wrong trace.
    run = 0
    for bit in bits[len(sync):]:
        run = run + 1 if bit else 0
        if run == 6:
            raise SystemExit("this frame number needs bit stuffing; pick another")
    return bits


def line_states(bits: list[int]) -> list[str]:
    """NRZI-encode to bus states: J and K, then the end-of-packet SE0."""
    states = ["J"] * IDLE_BEFORE
    level = "J"
    for bit in bits:
        if bit == 0:
            level = "K" if level == "J" else "J"
        states.append(level)
    states += ["SE0", "SE0", "J"]
    return states


def lane_path(levels: list[int], x0: float, top: float, x_end: float) -> str:
    """Square-wave path for one line; level 1 is high. The last level is held
    up to x_end, because the bus stays idle after the packet."""
    def y(level: int) -> float:
        return top if level else top + LANE

    parts = [f"M{fmt(x0)} {fmt(y(levels[0]))}"]
    x = x0
    previous = levels[0]
    for level in levels:
        if level != previous:
            parts.append(f"V{fmt(y(level))}")
            previous = level
        x += BIT
        parts.append(f"H{fmt(x)}")
    parts.append(f"H{fmt(x_end)}")
    return "".join(collapse_horizontal(parts))


def collapse_horizontal(parts: list[str]) -> list[str]:
    """Merge consecutive horizontal segments into one."""
    out: list[str] = []
    for part in parts:
        if part.startswith("H") and out and out[-1].startswith("H"):
            out[-1] = part
        else:
            out.append(part)
    return out


# --------------------------------------------------------------------------
# Text to outlines
# --------------------------------------------------------------------------

def fmt(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class Kerning:
    """Pair kerning from the font's GPOS 'kern' feature."""

    def __init__(self, font: TTFont) -> None:
        self.subtables: list[list] = []
        if "GPOS" not in font:
            return
        table = font["GPOS"].table
        wanted: list[int] = []
        for record in table.FeatureList.FeatureRecord:
            if record.FeatureTag == "kern":
                for index in record.Feature.LookupListIndex:
                    if index not in wanted:
                        wanted.append(index)
        for index in sorted(wanted):
            lookup = table.LookupList.Lookup[index]
            group = []
            for sub in lookup.SubTable:
                if lookup.LookupType == 9:
                    sub = sub.ExtSubTable
                if getattr(sub, "LookupType", None) == 2:
                    group.append(sub)
            if group:
                self.subtables.append(group)

    def between(self, left: str, right: str) -> int:
        total = 0
        for group in self.subtables:
            for sub in group:
                if left not in sub.Coverage.glyphs:
                    continue
                if sub.Format == 1:
                    pair_set = sub.PairSet[sub.Coverage.glyphs.index(left)]
                    hit = next(
                        (r for r in pair_set.PairValueRecord if r.SecondGlyph == right),
                        None,
                    )
                    if hit is None:
                        continue
                    total += (hit.Value1.XAdvance or 0) if hit.Value1 else 0
                    break
                if sub.Format == 2:
                    first = sub.ClassDef1.classDefs.get(left, 0)
                    second = sub.ClassDef2.classDefs.get(right, 0)
                    value = sub.Class1Record[first].Class2Record[second].Value1
                    total += (value.XAdvance or 0) if value else 0
                    break
        return total


def text_outline(font: TTFont, text: str, size: float, x: float, baseline: float):
    """Return (path data, advance width in user units) for a line of text."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    metrics = font["hmtx"].metrics
    scale = size / font["head"].unitsPerEm
    tracking = TRACKING_EM * font["head"].unitsPerEm
    kerning = Kerning(font)

    names = []
    for char in text:
        if ord(char) not in cmap:
            raise SystemExit(f"the display font has no glyph for {char!r}")
        names.append(cmap[ord(char)])

    pen = SVGPathPen(glyphs, ntos=fmt)
    cursor = 0.0
    for index, name in enumerate(names):
        if index:
            cursor += kerning.between(names[index - 1], name) + tracking
        transform = (scale, 0, 0, -scale, x + cursor * scale, baseline)
        glyphs[name].draw(TransformPen(pen, transform))
        cursor += metrics[name][0]
    return pen.getCommands(), cursor * scale


# --------------------------------------------------------------------------
# SVG
# --------------------------------------------------------------------------

def load_tokens(angulo: pathlib.Path):
    colors = json.loads((angulo / "tokens.cor.json").read_text(encoding="utf-8"))
    common = json.loads((angulo / "tokens.comum.json").read_text(encoding="utf-8"))
    return colors, common


def build(theme: str, colors: dict, common: dict, font: TTFont) -> str:
    color = {key: value["valor"] for key, value in colors[theme].items() if key != "_"}
    radius = common["raio"][RADIUS_TOKEN]["valor"]
    mono = common["fonte"]["mono"]["pilha"]

    name_path, name_width = text_outline(font, NAME, NAME_SIZE, MARGIN, NAME_BASELINE)
    if MARGIN + name_width > WIDTH - MARGIN:
        raise SystemExit("the name does not fit the banner")

    bits = sof_packet_bits(frame=1)
    if len(bits) + 3 != sum(width for _, width in FIELDS):
        raise SystemExit("the field table does not add up to the packet")
    states = line_states(bits)
    d_plus = [1 if s == "J" else 0 for s in states]
    d_minus = [1 if s == "K" else 0 for s in states]

    x0 = MARGIN + LABEL_COLUMN
    x_end = WIDTH - MARGIN
    if x0 + len(states) * BIT > x_end:
        raise SystemExit("the packet does not fit the banner")
    minus_top = TRACE_TOP + LANE + LANE_GAP
    ruler_y = minus_top + LANE + RULER_GAP
    label_y = ruler_y + LABEL_DROP

    # Field ruler: one tick at each boundary, one label per field.
    ticks = []
    labels = []
    x = x0 + IDLE_BEFORE * BIT
    ruler_start = x
    for label, width in FIELDS:
        ticks.append(f"M{fmt(x)} {fmt(ruler_y - TICK)}V{fmt(ruler_y)}")
        labels.append(
            f'<text x="{fmt(x + width * BIT / 2)}" y="{fmt(label_y)}" text-anchor="middle">{label}</text>'
        )
        x += width * BIT
    ticks.append(f"M{fmt(x)} {fmt(ruler_y - TICK)}V{fmt(ruler_y)}")
    ruler = f"M{fmt(ruler_start)} {fmt(ruler_y)}H{fmt(x)}" + "".join(ticks)

    lane_label_drop = LANE / 2 + LABEL_SIZE / 3
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="t d">
<!-- Generated by tools/build-banner.py from the Ângulo tokens ({theme}). Do not edit: change the script and run it again. -->
<title id="t">{NAME}</title>
<desc id="d">The name set in Bricolage Grotesque, above the D+ and D- lines of one USB full-speed start-of-frame packet: SYNC, PID 0xA5, frame 1, CRC5, end of packet.</desc>
<style>.a text{{font:500 {LABEL_SIZE}px {mono};fill:{color['tinta-2']}}}@media (max-width:{NARROW - 1}px){{.a{{display:none}}}}</style>
<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="{radius}" fill="{color['fundo']}" stroke="{color['linha']}"/>
<path fill="{color['tinta']}" d="{name_path}"/>
<path fill="none" stroke="{color['acento']}" stroke-width="{STROKE_SIGNAL}" stroke-linejoin="round" stroke-linecap="round" d="{lane_path(d_plus, x0, TRACE_TOP, x_end)}"/>
<path fill="none" stroke="{color['linha-forte']}" stroke-width="{STROKE_SIGNAL}" stroke-linejoin="round" stroke-linecap="round" d="{lane_path(d_minus, x0, minus_top, x_end)}"/>
<g class="a">
<text x="{MARGIN}" y="{fmt(TRACE_TOP + lane_label_drop)}">D+</text>
<text x="{MARGIN}" y="{fmt(minus_top + lane_label_drop)}">D-</text>
<path fill="none" stroke="{color['linha-forte']}" stroke-width="{STROKE_RULE}" d="{ruler}"/>
{chr(10).join(labels)}
</g>
</svg>
"""


THEMES = {"light": "claro", "dark": "escuro"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--angulo", type=pathlib.Path, default=DEFAULT_ANGULO,
                        help="directory with tokens.cor.json, tokens.comum.json and fonts/")
    parser.add_argument("--repo", type=pathlib.Path, default=REPO,
                        help="repository whose assets/ is written or checked")
    parser.add_argument("--check", action="store_true",
                        help="compare with the committed files instead of writing")
    args = parser.parse_args()
    repo = args.repo.resolve()

    self_check_crc5()
    colors, common = load_tokens(args.angulo)
    font = TTFont(args.angulo / common["fonte"]["display"]["arquivo"])

    stale = []
    for suffix, theme in THEMES.items():
        target = repo / "assets" / f"banner-{suffix}.svg"
        svg = build(theme, colors, common, font)
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != svg:
                stale.append(target.relative_to(repo))
        else:
            target.parent.mkdir(exist_ok=True)
            target.write_text(svg, encoding="utf-8")
            print(f"wrote {target.relative_to(repo)} ({len(svg.encode('utf-8'))} bytes)")
    if stale:
        for path in stale:
            print(f"stale: {path} differs from what the inputs generate", file=sys.stderr)
        return 1
    if args.check:
        print("banner files match the tokens and the font")
    return 0


if __name__ == "__main__":
    sys.exit(main())
