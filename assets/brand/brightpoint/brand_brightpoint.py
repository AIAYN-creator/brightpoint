"""Brightpoint brand assets: the bp mark, the wordmark and every export, generated from code.

Usage:  python brand_brightpoint.py OUT_DIR
Needs fontTools (pip) and Chrome (headless, for the PNG export). Letters are outlines of Inter (SIL Open Font License 1.1),
so the SVG files do not depend on any font being installed.
"""
import concurrent.futures
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image

FONT_DIR = Path(r"C:\Program Files\Android\Android Studio\jbr\lib\fonts")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INK, WHITE, AMBER, BLACK = "#0E1116", "#FFFFFF", "#FFB000", "#000000"
MUTED = "#8B949E"
BASE_S, BASE_G = 86.0, 22.0  # stroke of the mark and the gap at the crossing (mark units)

SB = TTFont(FONT_DIR / "Inter-SemiBold.otf")
RG = TTFont(FONT_DIR / "Inter-Regular.otf")


# ---------------------------------------------------------------- the mark
def mark(main, dot, mid, S=BASE_S, g=BASE_G, dot_r=62.0):
    """The bp monogram in its own units. Returns (svg, x0, y0, w, h)."""
    r, cx1, cx2, cy = 175.0, 337.0, 755.0, 458.0
    mx = (cx1 + cx2) / 2
    a = math.acos(r / (mx - cx1))
    tl = (cx1 + r * math.cos(a), cy - r * math.sin(a))
    bl = (tl[0], 2 * cy - tl[1])
    tr = (2 * mx - tl[0], tl[1])
    br = (2 * mx - tl[0], bl[1])
    ux, uy = tl[0] - br[0], tl[1] - br[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    e = 1.5
    u0 = (br[0] - ux * e, br[1] - uy * e)
    u1 = (tl[0] + ux * e, tl[1] + uy * e)
    st = f'fill="none" stroke="{main}" stroke-width="{S}" stroke-linecap="butt" stroke-linejoin="miter"'
    f = lambda p: f"{p[0]:.2f},{p[1]:.2f}"
    body = (
        f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="1000">'
        f'<rect width="1200" height="1000" fill="#fff"/>'
        f'<path d="M{f(bl)} L{f(tr)}" stroke="#000" stroke-width="{S + 2 * g}" stroke-linecap="butt" fill="none"/></mask>'
        f'<path d="M162,80 L162,{cy}" {st}/>'
        f'<path d="M580,470 L580,830" {st}/>'
        f'<path d="M{f(tl)} A{r},{r} 0 1 0 {f(bl)} L{f(tr)}" {st}/>'
        f'<circle cx="{cx2}" cy="{cy}" r="{r}" {st}/>'
        f'<circle cx="752" cy="{cy}" r="{dot_r}" fill="{dot}"/>'
    )
    x0, x1 = 162 - S / 2, 755 + r + S / 2
    return body, x0, 80.0, x1 - x0, 750.0


def place(svg_inner, x0, y0, tx, ty, s):
    return f'<g transform="translate({tx:.2f},{ty:.2f}) scale({s:.5f}) translate({-x0:.2f},{-y0:.2f})">{svg_inner}</g>'


# ---------------------------------------------------------------- the letters
def glyph_d(font, gname, x, y, scale):
    gs = font.getGlyphSet()
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}")
    gs[gname].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
    return pen.getCommands()


def dot_of(font, gname):
    """Bounds (xMin, yMin, xMax, yMax) of the highest contour of a glyph: the dot of an i."""
    gs = font.getGlyphSet()
    rec = RecordingPen()
    gs[gname].draw(rec)
    cs, cur = [], []
    for op, args in rec.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            cs.append(cur)
            cur = []
    best = None
    for c in cs:
        bp = BoundsPen(gs)
        for op, args in c:
            getattr(bp, op)(*args)
        if best is None or bp.bounds[1] > best[1]:
            best = bp.bounds
    return best


def text_block(font, text, size, x, y, color, tracking=0.0, dot_color=None, round_dots=True, kern=None):
    """Outlines of `text` with its baseline at y. Returns (svg, x_end). i dots and the final period are drawn as circles."""
    upm = font["head"].unitsPerEm
    sc = size / upm
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    kern = kern or {}
    out, dots = [], []
    cx = x
    prev = None
    ic = dot_of(font, cmap[ord("i")])
    stem = font.getGlyphSet()[cmap[0x131]]
    bp = BoundsPen(font.getGlyphSet())
    stem.draw(bp)
    stem_w = (bp.bounds[2] - bp.bounds[0]) * sc
    for ch in text:
        if ch == ".":
            r = stem_w * 0.62
            dots.append((cx + size * 0.05 + r, y - r, r, dot_color or color))
            cx += size * 0.05 + 2 * r
            continue
        name = cmap[0x131] if (ch == "i" and round_dots) else cmap[ord(ch)]
        if prev is not None:
            cx += kern.get((prev, ch), 0.0) * size
        out.append(glyph_d(font, name, cx, y, sc))
        if ch == "i" and round_dots:
            dcx = cx + (ic[0] + ic[2]) / 2 * sc
            dcy = y - (ic[1] + ic[3]) / 2 * sc
            dots.append((dcx, dcy, stem_w * 0.60, color))
        cx += hmtx[name][0] * sc + tracking * size
        prev = ch
    svg = f'<path d="{" ".join(out)}" fill="{color}"/>' + "".join(
        f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{r:.2f}" fill="{c}"/>' for a, b, r, c in dots
    )
    return svg, cx


KERN = {("g", "h"): -0.006, ("h", "t"): -0.004, ("t", "p"): -0.004}
NAME = "brightpoint."
TRACK = -0.008


def metrics():
    cmap = SB.getBestCmap()
    gs = SB.getGlyphSet()
    sc = 1000 / SB["head"].unitsPerEm
    b = BoundsPen(gs)
    gs[cmap[ord("b")]].draw(b)
    p = BoundsPen(gs)
    gs[cmap[ord("p")]].draw(p)
    return b.bounds[3] * sc, p.bounds[1] * sc  # ascender of b, descender of p (size 1000)


ASC, DESC = metrics()


def logo_h(main, dot, mid="gap"):
    """Horizontal lockup, units of a 1000 px text size. Returns (svg, w, h)."""
    ext = ASC - DESC
    hm = 1.07 * ext
    pad = 0.07 * hm
    m, x0, y0, mw, mh = mark(main, dot, mid)
    s = hm / mh
    parts = [place(m, x0, y0, pad, pad, s)]
    tx = pad + mw * s + 0.30 * 1000
    base = pad + (hm - ext) / 2 + ASC
    t, xe = text_block(SB, NAME, 1000, tx, base, main, TRACK, dot, kern=KERN)
    parts.append(t)
    return "".join(parts), xe + pad, hm + 2 * pad


def logo_v(main, dot, mid="gap"):
    """Vertical lockup: mark over the name."""
    size = 1000
    t, xe = text_block(SB, NAME, size, 0, 0, main, TRACK, dot, kern=KERN)
    tw = xe
    m, x0, y0, mw, mh = mark(main, dot, mid)
    ms = 0.40 * tw / mw
    mh_px = mh * ms
    pad = 0.07 * tw
    gap = 0.20 * tw
    W = tw + 2 * pad
    base = pad + mh_px + gap + ASC
    parts = [place(m, x0, y0, (W - mw * ms) / 2, pad, ms)]
    t, _ = text_block(SB, NAME, size, pad, base, main, TRACK, dot, kern=KERN)
    parts.append(t)
    return "".join(parts), W, base - DESC + pad


def svg_doc(inner, w, h, title, bg=None, extra=""):
    bgr = f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" width="{w:.0f}" height="{h:.0f}" role="img" '
        f'aria-label="{title}"><title>{title}</title>{extra}{bgr}{inner}</svg>\n'
    )


# ---------------------------------------------------------------- tiles (icons)
def tile_icon(shape, size, mark_frac, small=False, bg=INK, mid="gap"):
    S, g, r = (110.0, 28.0, 66.0) if small else (BASE_S, BASE_G, 62.0)
    m, x0, y0, mw, mh = mark(WHITE, AMBER, mid, S=S, g=g, dot_r=r)
    ms = mark_frac * size / mw
    tx = (size - mw * ms) / 2
    ty = (size - mh * ms) / 2
    if shape == "circle":
        bgs = f'<circle cx="{size / 2}" cy="{size / 2}" r="{size / 2}" fill="{bg}"/>'
    elif shape == "rounded":
        bgs = f'<rect width="{size}" height="{size}" rx="{size * 0.22}" fill="{bg}"/>'
    else:
        bgs = f'<rect width="{size}" height="{size}" fill="{bg}"/>'
    return svg_doc(bgs + place(m, x0, y0, tx, ty, ms), size, size, "brightpoint")


# ---------------------------------------------------------------- social cards
def grid(w, h, step=64):
    lines = []
    for x in range(0, int(w) + 1, step):
        op = 0.075 if (x // step) % 4 == 0 else 0.04
        lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="#fff" stroke-opacity="{op}" stroke-width="1"/>')
    for y in range(0, int(h) + 1, step):
        op = 0.075 if (y // step) % 4 == 0 else 0.04
        lines.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#fff" stroke-opacity="{op}" stroke-width="1"/>')
    return "".join(lines)


def card(w, h, tagline, logo_frac=0.56, dy=-0.04):
    inner, lw, lh = logo_h(WHITE, AMBER, "gapc")
    s = logo_frac * w / lw
    ty = (h - lh * s) / 2 + dy * h
    parts = [grid(w, h), f'<g transform="translate({(w - lw * s) / 2:.2f},{ty:.2f}) scale({s:.5f})">{inner}</g>']
    tag, xe = text_block(RG, tagline, 1000, 0, 0, MUTED, 0.16, round_dots=False)
    ts = (0.0135 * w * 1.9) / 1000 * 1.0
    ts = h * 0.034 / 0.727 / 1000 * 1000 / 1000
    size = h * 0.036
    tag, xe = text_block(RG, tagline, size, 0, 0, MUTED, 0.16, round_dots=False)
    tx = (w - xe) / 2
    ty2 = ty + lh * s + h * 0.02
    parts.append(f'<g transform="translate({tx:.2f},{ty2 + size * 0.73:.2f})">{tag}</g>')
    return svg_doc("".join(parts), w, h, "brightpoint", bg=INK)


# ---------------------------------------------------------------- export
def render_png(svg_path, png_path, w, h):
    work = Path(tempfile.mkdtemp(prefix="bp_"))
    try:
        html = work / "p.html"
        html.write_text(
            f'<html><body style="margin:0;background:transparent"><img src="{svg_path.resolve().as_uri()}" '
            f'style="display:block;width:{w}px;height:{h}px"></body></html>',
            encoding="utf-8",
        )
        shot = work / "s.png"
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={work / 'prof'}",
             "--default-background-color=00000000", f"--window-size={w},{h}", f"--screenshot={shot}", html.resolve().as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        im = Image.open(shot).convert("RGBA")
        if im.size != (w, h):
            im = im.crop((0, 0, w, h))
        im.save(png_path, optimize=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(out):
    out = Path(out)
    for d in ("svg", "png", "icons", "social"):
        (out / d).mkdir(parents=True, exist_ok=True)
    jobs = []  # (svg, png, w, h)

    variants = {"on-dark": (WHITE, AMBER), "on-light": (INK, AMBER), "black": (BLACK, BLACK), "white": (WHITE, WHITE)}
    for tag, (main_c, dot_c) in variants.items():
        m, x0, y0, mw, mh = mark(main_c, dot_c, "gap")
        pad = 0.07 * mh
        (out / "svg" / f"mark-{tag}.svg").write_text(
            svg_doc(place(m, x0, y0, pad, pad, 1.0), mw + 2 * pad, mh + 2 * pad, "brightpoint mark"), encoding="utf-8")
        jobs.append((out / "svg" / f"mark-{tag}.svg", out / "png" / f"mark-{tag}-1024.png", 1024, round(1024 * (mh + 2 * pad) / (mw + 2 * pad))))
        for name, fn, pw in (("logo", logo_h, 2400), ("logo-vertical", logo_v, 1600)):
            inner, w, h = fn(main_c, dot_c)
            p = out / "svg" / f"{name}-{tag}.svg"
            p.write_text(svg_doc(inner, w, h, "brightpoint"), encoding="utf-8")
            jobs.append((p, out / "png" / f"{name}-{tag}-{pw}.png", pw, round(pw * h / w)))

    icons = out / "icons"
    (icons / "favicon.svg").write_text(tile_icon("circle", 128, 0.70, small=True), encoding="utf-8")
    (icons / "icon.svg").write_text(tile_icon("rounded", 512, 0.62), encoding="utf-8")
    (icons / "icon-maskable.svg").write_text(tile_icon("square", 512, 0.50), encoding="utf-8")
    (icons / "avatar.svg").write_text(tile_icon("circle", 1024, 0.62), encoding="utf-8")
    for n in (16, 32, 48, 64):
        jobs.append((icons / "favicon.svg", icons / f"favicon-{n}.png", n, n))
    for n, nm in ((180, "apple-touch-icon"), (192, "icon-192"), (512, "icon-512")):
        jobs.append((icons / "icon.svg", icons / f"{nm}.png", n, n))
    jobs.append((icons / "icon-maskable.svg", icons / "icon-maskable-512.png", 512, 512))
    for n in (512, 1024):
        jobs.append((icons / "avatar.svg", icons / f"avatar-{n}.png", n, n))

    soc = out / "social"
    EN, ES = "VISION SYSTEMS • PRECISION METROLOGY", "SISTEMAS DE VISIÓN • METROLOGÍA DE PRECISIÓN"
    for nm, w, h, frac in (("social-preview", 1280, 640, 0.56), ("og-image", 1200, 630, 0.56), ("x-header", 1500, 500, 0.40)):
        for suf, tg in (("", EN), ("-es", ES)):
            p = soc / f"{nm}{suf}.svg"
            p.write_text(card(w, h, tg, frac), encoding="utf-8")
            jobs.append((p, soc / f"{nm}{suf}.png", w, h))

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda j: render_png(*j), jobs))

    big = Image.open(icons / "avatar-1024.png").convert("RGBA")
    big.resize((256, 256), Image.LANCZOS).save(icons / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)])
    # the .ico is built from the small PNGs for sharper small sizes
    ims = [Image.open(icons / f"favicon-{n}.png").convert("RGBA") for n in (16, 32, 48, 64)]
    ims[-1].save(icons / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)], append_images=ims[:-1])
    print("done", len(jobs), "renders")


if __name__ == "__main__":
    main(sys.argv[1])
