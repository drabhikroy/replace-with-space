#!/usr/bin/env python3
"""Build every icon file in Assets from one description of the artwork.

The icon is a close-up of a file in Finder. The bottom of a plain document
fills the top of the tile, cut off by the tile edge, and under it sits the
file name a_b.txt, where Finder shows a name. A pink school eraser stands
just above the underscore, having rubbed most of it away. The left end is
still solid, the rest is a faint trace, and shavings trail toward the b.

There is a dark version on a near black tile and a light version on a pale
gray tile. Both share every shape and differ only in the colors listed in
THEMES.

Run it from the repository root:

    python3 Scripts/make_icons.py

It needs cairosvg and Pillow. PNG files are written with no text, time, or
color profile chunks, so they carry pixels and nothing else.
"""

import io
import math
import random
import struct
import zlib
from pathlib import Path

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Assets"
PNG_DIR = ASSETS / "png"

PAPER = "#F4F1EA"
ORANGE = "#E3891F"
FACE, BEVEL, EDGE, SLIVER = "#E8838F", "#F2A9B1", "#C9636F", "#E0707E"

# The two appearances. Everything else in the icon is shared.
THEMES = {
    "dark": {"tile": "#11161C", "page": PAPER, "page_edge": None, "lines": "#C9CDD3", "text": PAPER},
    "light": {"tile": "#E6E9EE", "page": "#FFFFFF", "page_edge": "#C3C9D2", "lines": "#D3D8DF", "text": "#2B3440"},
}

TILE = (100, 100, 824, 184)

# The letters a, b, ., t, x, t of a_b.txt, set in Inter Bold at 212 pixels on
# a 724 pixel baseline and converted to outlines, so the icon needs no font
# to build. Inter is by Rasmus Andersson under the SIL Open Font License 1.1.
# The underscore is left out of the outlines and drawn below, in the slot the
# font gives it, so that it can be partly erased.
NAME_PATH = (
    "M204.2 726.3C221.3 726.3 232.5 718.7 238 708H239.1V724H268.5V646.1C268"
    ".5 618 244.3 606.8 219.4 606.8C193.5 606.8 174.9 618.3 169 638.4L197.5"
    " 643.2C200 635.7 207.3 629.8 219.3 629.8C230.9 629.8 237.4 635.4 237.4"
    " 645.2V645.7C237.4 653.3 229.2 654.1 209.4 656.1C186.6 658.3 165.7 665"
    ".7 165.7 691.6C165.7 714.5 182.1 726.3 204.2 726.3ZM213 704.4C202.7 70"
    "4.4 195.5 699.8 195.5 690.8C195.5 681.5 203.2 677 214.7 675.3C221.5 67"
    "4.4 233.8 672.8 237.6 670.1V682.6C237.6 694.8 227.5 704.4 213 704.4ZM4"
    "60.7 726C487.4 726 507.8 704.8 507.8 666.3C507.8 626.8 486.6 606.8 460"
    ".9 606.8C441.2 606.8 432.1 618.5 427.9 627.7H427V569.8H395.9V724H426.4"
    "V705.5H427.9C432.2 714.8 441.8 726 460.7 726ZM451.2 701C435.3 701 426."
    "2 687.1 426.2 666.2C426.2 645.2 435.2 631.7 451.2 631.7C467.4 631.7 47"
    "6 645.9 476 666.2C476 686.6 467.3 701 451.2 701ZM551.7 726C561.8 726 5"
    "69.6 718.2 569.6 708.2C569.6 698.1 561.8 690.4 551.7 690.4C541.6 690.4"
    " 533.8 698.1 533.8 708.2C533.8 718.2 541.6 726 551.7 726ZM657.8 608.3H"
    "636.2V580.7H605.1V608.3H589.2V632H605.1V692.8C605.1 714.1 617.7 725.7 "
    "640.9 725.7C647.1 725.7 654.1 724.9 661 722.9L656.6 699.6C654.3 700.2 "
    "649.1 700.9 646.7 700.9C639.2 700.9 636.2 697.5 636.2 690.2V632H657.8Z"
    "M669.1 724H702L714.8 702.2C719.1 694.7 722.5 687.3 725.8 680C729.2 687"
    ".3 732.9 694.7 737.2 702.2L750 724H783.4L746 665L781.7 608.3H748.8L737"
    ".9 626.5C733.6 634.1 730 641.7 726.5 649.1C723.1 641.7 719.6 634.1 715"
    ".4 626.5L704.9 608.3H671.4L706.4 664.6ZM858.4 608.3H836.8V580.7H805.7V"
    "608.3H789.8V632H805.7V692.8C805.7 714.1 818.4 725.7 841.5 725.7C847.8 "
    "725.7 854.7 724.9 861.6 722.9L857.2 699.6C854.9 700.2 849.7 700.9 847."
    "3 700.9C839.8 700.9 836.8 697.5 836.8 690.2V632H858.4Z"
)
UNDERSCORE = {"x": 281.7, "y": 724, "w": 100.9, "h": 27.5}

# The document page, larger than the tile so the tile edge cuts it off, and
# its lines of text, ragged on the right like real prose.
PAGE = {"x": 232, "y": 20, "w": 560, "h": 470, "r": 30}
LINE_WIDTHS = (0.92, 0.86, 0.95, 0.6, 0.9, 0.82)


def n(value):
    """One decimal, trailing zeros dropped, so the SVG text stays short."""
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def eraser_faces(length=330, width=132, height=46, bevel=40, yaw=8, elev=72):
    """A school eraser as a solid, projected flat.

    Its side profile is a trapezoid, shorter on top by the bevel at each end,
    which gives the slanted end facets that make an eraser read as an
    eraser. It is seen mostly from above, so the broad face fills the view.
    Faces that point away are dropped, and the rest are kept back to front.
    """
    L, W, H, b = length, width, height, bevel
    points = {"b0": (0, 0, 0), "b1": (L, 0, 0), "b2": (L, W, 0), "b3": (0, W, 0),
              "t0": (b, 0, H), "t1": (L - b, 0, H), "t2": (L - b, W, H), "t3": (b, W, H)}
    faces = {"top": (["t0", "t1", "t2", "t3"], FACE), "front": (["b0", "b1", "t1", "t0"], EDGE),
             "back": (["b3", "t3", "t2", "b2"], EDGE), "left": (["b0", "t0", "t3", "b3"], BEVEL),
             "right": (["b1", "b2", "t2", "t1"], BEVEL)}
    ya, el = math.radians(yaw), math.radians(elev)

    def turn(p):
        x, y, z = p
        return (x * math.cos(ya) - y * math.sin(ya), x * math.sin(ya) + y * math.cos(ya), z)

    def screen(p):
        x, y, z = turn(p)
        return (x, -y * math.sin(el) - z * math.cos(el))

    view = (0, -math.cos(el), math.sin(el))
    visible = []
    for keys, color in faces.values():
        q = [turn(points[k]) for k in keys]
        a = [q[1][i] - q[0][i] for i in range(3)]
        c = [q[2][i] - q[0][i] for i in range(3)]
        normal = (a[1] * c[2] - a[2] * c[1], a[2] * c[0] - a[0] * c[2], a[0] * c[1] - a[1] * c[0])
        if sum(normal[i] * view[i] for i in range(3)) > 0:
            visible.append((sum(p[1] for p in q) / 4, [screen(points[k]) for k in keys], color))
    visible.sort(key=lambda face: -face[0])
    # The anchor is the middle of the lower end, where the eraser stands.
    return visible, screen((0, W / 2, 0))


def eraser_outlines(foot, tilt=72, scale=0.42):
    """The visible faces of the eraser as path data, placed on the page.

    The eraser stands on one end with its lower end centered on foot. It
    leans up and to the left, the mirror of most photos of one, which keeps
    it clear of the tall stroke of the b.
    """
    faces, anchor = eraser_faces()
    t = math.radians(tilt)
    placed = []
    for _, pts, color in faces:
        moved = []
        for x, y in pts:
            x, y = -(x - anchor[0]) * scale, (y - anchor[1]) * scale
            moved.append((foot[0] + x * math.cos(t) - y * math.sin(t), foot[1] + x * math.sin(t) + y * math.cos(t)))
        placed.append(("M" + "L".join(f"{n(x)} {n(y)}" for x, y in moved) + "Z", color))
    return placed


def eraser(foot):
    # A stroke in the face color rounds every corner, as molded rubber is.
    return "".join(f'<path d="{d}" fill="{color}" stroke="{color}" stroke-width="22" stroke-linejoin="round"/>'
                   for d, color in eraser_outlines(foot))


def eraser_line_art(foot):
    """The eraser in one color, drawn as the outline of each face.

    A solid eraser in the same tint as the name would merge into the letters,
    so this variant draws the edges only, which still shows the slanted ends.
    """
    return "".join(f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="9" stroke-linejoin="round"/>'
                   for d, _ in eraser_outlines(foot))


def eraser_knockout(foot):
    """The eraser grown by a margin, in black, for a mask that clears a gap
    around it in whatever lies behind."""
    return "".join(f'<path d="{d}" fill="#000" stroke="#000" stroke-width="44" stroke-linejoin="round"/>'
                   for d, _ in eraser_outlines(foot))


def page_and_lines(theme, clip_id, clip_shape, mono=False):
    p = PAGE
    lines = "".join(f'<rect x="292" y="{160 + i * 48}" width="{n(440 * w)}" height="16" rx="8"/>'
                    for i, w in enumerate(LINE_WIDTHS))
    if mono:
        # The lines are cut out of the page, so a single tint still shows them.
        holes = "".join(rounded_rect(292, 160 + i * 48, 440 * w, 16, 8) for i, w in enumerate(LINE_WIDTHS))
        body = f'<path d="{rounded_rect(p["x"], p["y"], p["w"], p["h"], p["r"])}{holes}" fill="currentColor" fill-rule="evenodd"/>'
    else:
        edge = ""
        if theme["page_edge"]:
            edge = (f'<rect x="{p["x"]}" y="{p["y"]}" width="{p["w"]}" height="{p["h"]}" rx="{p["r"]}" '
                    f'fill="none" stroke="{theme["page_edge"]}" stroke-width="8"/>')
        body = (f'<rect x="{p["x"]}" y="{p["y"]}" width="{p["w"]}" height="{p["h"]}" rx="{p["r"]}" fill="{theme["page"]}"/>'
                + edge + f'<g fill="{theme["lines"]}">{lines}</g>')
    return f'<clipPath id="{clip_id}">{clip_shape}</clipPath><g clip-path="url(#{clip_id})">{body}</g>'


def rounded_rect(x, y, w, h, r):
    return (f"M{n(x + r)} {n(y)}H{n(x + w - r)}A{n(r)} {n(r)} 0 0 1 {n(x + w)} {n(y + r)}"
            f"V{n(y + h - r)}A{n(r)} {n(r)} 0 0 1 {n(x + w - r)} {n(y + h)}"
            f"H{n(x + r)}A{n(r)} {n(r)} 0 0 1 {n(x)} {n(y + h - r)}V{n(y + r)}A{n(r)} {n(r)} 0 0 1 {n(x + r)} {n(y)}Z")


def underscore_and_shavings(clip_id, mono=False):
    """The underscore, rubbed away from its middle to its right end.

    The left end stays solid up to a ragged edge. The rest is a faint trace
    with a few streaks of leftover color running the way the eraser moved.
    Nothing here paints the background color over the line, so the same
    drawing works on any background. A fixed seed keeps the ragged edge and
    the shavings the same on every build.
    """
    rng = random.Random(7)
    u = UNDERSCORE
    x0, y0, w, h = u["x"], u["y"], u["w"], u["h"]
    split = x0 + w * 0.5
    edge = [(split + rng.uniform(-6, 6), y0 - 4 + (h + 8) * i / 5) for i in range(6)]
    keep = f"M{n(x0 - 4)} {n(y0 - 4)}" + "".join(f"L{n(x)} {n(y)}" for x, y in edge) + f"L{n(x0 - 4)} {n(y0 + h + 4)}Z"
    color = "currentColor" if mono else ORANGE
    solid = (f'<clipPath id="{clip_id}"><path d="{keep}"/></clipPath>'
             f'<rect x="{n(x0)}" y="{n(y0)}" width="{n(w)}" height="{n(h)}" rx="4" fill="{color}" clip-path="url(#{clip_id})"/>')
    trace = f'<rect x="{n(split)}" y="{n(y0)}" width="{n(x0 + w - split)}" height="{n(h)}" rx="4" fill="{color}" fill-opacity="0.12"/>'
    streaks = "".join(
        f'<path d="M{n(sx)} {n(sy)}L{n(min(sx + length, x0 + w - 3))} {n(sy)}" stroke="{color}" stroke-opacity="{opacity}" '
        f'stroke-width="2.5" stroke-linecap="round"/>'
        for sx, sy, length, opacity in ((split + 6, y0 + 6, 30, 0.3), (split + 14, y0 + 14, 22, 0.22), (split + 4, y0 + 20, 18, 0.2)))
    # Shavings trail behind the eraser toward the b: mostly thin slivers,
    # some specks, thickest close to the eraser and thinning out after.
    shavings = ""
    sliver = "currentColor" if mono else SLIVER
    for _ in range(30):
        spread = rng.random() ** 1.6
        x = split + 16 + spread * 150 + rng.uniform(-6, 6)
        y = y0 + h / 2 + rng.uniform(-14, 30) * (0.6 + spread)
        if rng.random() < 0.25:
            shavings += f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(rng.uniform(1.6, 2.8))}" fill="{sliver}"/>'
            continue
        length = rng.uniform(4, 12) * (1.1 - spread * 0.5)
        r = math.radians(rng.uniform(0, 180))
        ex, ey = x + length * math.cos(r), y + length * math.sin(r)
        bend = rng.uniform(-2, 2)
        mx, my = (x + ex) / 2 - bend * math.sin(r), (y + ey) / 2 + bend * math.cos(r)
        shavings += (f'<path d="M{n(x)} {n(y)}Q{n(mx)} {n(my)} {n(ex)} {n(ey)}" fill="none" stroke="{sliver}" '
                     f'stroke-width="{n(rng.uniform(2, 3.6))}" stroke-linecap="round"/>')
    return solid + trace + streaks, shavings, (split, y0 - 16)


def artwork(theme, clip_shape, prefix, text_attr=None):
    """Everything but the tile, in one appearance."""
    line, shavings, foot = underscore_and_shavings(f"{prefix}u")
    text = text_attr or f' fill="{theme["text"]}"'
    return (page_and_lines(theme, f"{prefix}p", clip_shape) + line
            + f'<path d="{NAME_PATH}"{text}/>' + shavings + eraser(foot))


def tile_clip():
    x, y, size, radius = TILE
    return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{radius}"/>'


def square_clip():
    # Without a tile there is no rounded edge to cut the page, so the page is
    # cut straight across the top instead.
    return '<rect x="100" y="100" width="824" height="824"/>'


def svg(view_box, body, size, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="{view_box}">'
            f'{style}{body}</svg>\n')


def app_icon(mode):
    theme = THEMES[mode]
    x, y, size, radius = TILE
    tile = f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{radius}" fill="{theme["tile"]}"/>'
    return svg("0 0 1024 1024", tile + artwork(theme, tile_clip(), "a"), 1024)


def icon_transparent():
    # No tile, for pages and README rows. The name and the page follow the
    # reader's light or dark appearance, and the page keeps a gray edge on a
    # light page.
    light, dark = THEMES["light"], THEMES["dark"]
    style = (f"<style>.n{{fill:{light['text']}}}.f{{fill:{light['page']}}}.g{{stroke:{light['page_edge']}}}"
             f"@media (prefers-color-scheme:dark){{.n{{fill:{dark['text']}}}.f{{fill:{dark['page']}}}.g{{stroke:none}}}}</style>")
    theme = dict(light, page="var(--page)", page_edge="var(--edge)")
    body = artwork(theme, square_clip(), "t", text_attr=' class="n"')
    body = body.replace('fill="var(--page)"', 'class="f"').replace('stroke="var(--edge)"', 'class="g"')
    return svg("100 100 824 824", body, 824, style)


def icon_for_installer(mode):
    # Installer shows a separate background in each appearance, and the
    # renderer here does not read media queries, so each variant is fixed.
    theme = THEMES[mode]
    if mode == "dark":
        theme = dict(theme, page_edge=None)
    return svg("100 100 824 824", artwork(theme, square_clip(), "i"), 824)


def icon_tile(mode):
    # A 48 unit tile with a corner radius of 7, matching the tile used across
    # the other projects, with the same artwork scaled into it.
    theme = THEMES[mode]
    scale = 48 / TILE[2]
    inner = (f'<g transform="scale({scale:.6f}) translate(-100 -100)">'
             + artwork(theme, tile_clip(), "s") + "</g>")
    return svg("0 0 48 48", f'<rect width="48" height="48" rx="7" fill="{theme["tile"]}"/>' + inner, 48)


def icon_mono():
    # One color throughout, for places that tint the mark. The page lines are
    # cut out of the page, the eraser is line art, and a mask clears a gap
    # around the eraser so its outline never runs into the letters.
    line, shavings, foot = underscore_and_shavings("mu", mono=True)
    mask = (f'<mask id="mk" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">'
            f'<rect width="1024" height="1024" fill="#FFF"/>{eraser_knockout(foot)}</mask>')
    behind = (line + f'<path d="{NAME_PATH}" fill="currentColor"/>'
              + shavings.replace('stroke="currentColor"', 'stroke="currentColor" stroke-opacity="0.7"'))
    body = (page_and_lines(None, "mp", square_clip(), mono=True) + mask
            + f'<g mask="url(#mk)">{behind}</g>' + eraser_line_art(foot))
    return svg("100 100 824 824", body, 824)


def strip_png(data):
    """Keep only the chunks that hold the image itself."""
    keep = {b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"}
    out = [data[:8]]
    position = 8
    while position < len(data):
        length = struct.unpack(">I", data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        if kind in keep:
            out.append(data[position:position + 12 + length])
        position += 12 + length
    return b"".join(out)


def write_png(svg_text, size, path):
    raw = cairosvg.svg2png(bytestring=svg_text.encode(), output_width=size, output_height=size)
    buffer = io.BytesIO()
    Image.open(io.BytesIO(raw)).convert("RGBA").save(buffer, format="PNG", optimize=True)
    path.write_bytes(strip_png(buffer.getvalue()))


def write_installer_background(svg_text, path):
    """The icon for the lower left corner of the Installer window, without a tile.

    Installer draws this image at its point size. It is rendered at twice that
    size and marked as 144 dots per inch, the one chunk kept beyond the image
    data, so it stays sharp on a Retina display instead of being scaled up.
    """
    points, icon, margin = 152, 120, 16
    raw = cairosvg.svg2png(bytestring=svg_text.encode(), output_width=icon * 2, output_height=icon * 2)
    canvas = Image.new("RGBA", (points * 2, points * 2), (0, 0, 0, 0))
    canvas.paste(Image.open(io.BytesIO(raw)).convert("RGBA"), (margin * 2, (points - icon - margin) * 2))
    buffer = io.BytesIO()
    canvas.save(buffer, format="PNG", optimize=True)
    data = strip_png(buffer.getvalue())
    # pHYs goes right after IHDR. 5669 pixels per meter is 144 dots per inch.
    body = struct.pack(">IIB", 5669, 5669, 1)
    chunk = struct.pack(">I", len(body)) + b"pHYs" + body + struct.pack(">I", zlib.crc32(b"pHYs" + body))
    header_end = 8 + 12 + struct.unpack(">I", data[8:12])[0]
    path.write_bytes(data[:header_end] + chunk + data[header_end:])


def main():
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    sources = {
        "AppIcon.svg": app_icon("dark"),
        "AppIcon-Light.svg": app_icon("light"),
        "Icon-Transparent.svg": icon_transparent(),
        "Icon-Tile.svg": icon_tile("dark"),
        "Icon-Tile-Light.svg": icon_tile("light"),
        "Icon-Mono.svg": icon_mono(),
    }
    for name, text in sources.items():
        (ASSETS / name).write_text(text, encoding="utf-8")
    # Every size comes from the same artwork, so the icon in the installer
    # and in the README is always the one design.
    count = 0
    for stem in ("AppIcon", "AppIcon-Light"):
        for size in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
            write_png(sources[f"{stem}.svg"], size, PNG_DIR / f"{stem}-{size}.png")
            count += 1
    for stem in ("Icon-Tile", "Icon-Tile-Light"):
        for size in (16, 24, 32, 48):
            write_png(sources[f"{stem}.svg"], size, PNG_DIR / f"{stem}-{size}.png")
            count += 1
    resources = ROOT / "package" / "resources"
    write_installer_background(icon_for_installer("light"), resources / "background.png")
    write_installer_background(icon_for_installer("dark"), resources / "background-dark.png")
    print(f"Wrote {len(sources)} SVG files and {count} PNG files to {ASSETS.relative_to(ROOT)}, and the installer backgrounds")


if __name__ == "__main__":
    main()
