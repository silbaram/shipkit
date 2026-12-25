"""Make the decal atlas (run once; the outputs are committed, make_textures.py runs this too):
  decals.png       2048 px RGBA, one material for every lamp and marking (paint.py 'lights'): the lamp palette
                   (opaque colour cells), then white shapes whose alpha is the shape (glTF alphaMode BLEND): stencil
                   letters and digits (clean and worn), fleet emblems (navy clean, outlaw worn, sovereign outlined), small stencil
                   labels, tally marks, a solid cell for stripes; and yellow/black hazard stripes in colour.
                   A marking's own colour is painted per corner (COLOR_0 multiplies the base colour).
  decals_emit.png  512 px RGB: the lamp cells alone, black elsewhere (the material's emission: markings don't glow)
  decals.json      where each cell is, in UV (u0, v0, u1, v1), and the lamp cell centres (paint.py reads it)
Cells filled to their edge (lamps, hazard, solid) stand GAP px clear of every other cell, round the atlas' own edges too:
a marking is mapped to its cell's very edge, where filtering and mips read the texels beyond.
Shapes are drawn as distance tests on a 4x grid and averaged down, so their alpha has a soft one-pixel edge.
Clear texels carry the adjacent ink colour for filtering.
Run:  python shipkit/textures/make_decals.py  (bpy and numpy)."""
import os, json, math, numpy as np, bpy

HERE = os.path.dirname(os.path.abspath(__file__))
N = 2048                    # atlas size
SS = 4                      # supersampling
GAP = 128                   # clear px round the full cells: the first 7 mip levels read none of them from a marking
CHARS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-'
GW, GH = 96, 128            # glyph cell (px); the shape fills a 4 x 6 grid, 18 px a unit, centred
LAMPS = {'red': (1, .08, .05), 'green': (.08, 1, .22), 'white': (1, .97, .9), 'amber': (1, .55, .1)}
HAZARD = ((1, .72, .05), (.05, .05, .05))
CHAMFER = 1.5               # the pen: an octagon |x|, |y| <= 1, |x| + |y| <= CHAMFER (sqrt 2 = regular)

# ---- glyphs: strokes on a 4 x 6 grid (x right, y up); stroke centre lines run on these
L, R, B, T, M = .6, 3.4, .6, 5.4, 3.0
GLYPHS = {
    '0': [[(L, B), (R, B), (R, T), (L, T), (L, B)], [(1.5, 2.1), (2.5, 3.9)]],
    '1': [[(1.2, T), (2.3, T), (2.3, B)], [(1.2, B), (3.4, B)]],
    '2': [[(L, T), (R, T), (R, M), (L, M), (L, B), (R, B)]],
    '3': [[(L, T), (R, T), (R, B), (L, B)], [(1.5, M), (R, M)]],
    '4': [[(L, T), (L, M), (R, M)], [(2.6, 4.2), (2.6, B)]],
    '5': [[(R, T), (L, T), (L, M), (R, M), (R, B), (L, B)]],
    '6': [[(R, T), (L, T), (L, B), (R, B), (R, M), (L, M)]],
    '7': [[(L, T), (R, T), (R, 4.2), (1.8, 2.6), (1.8, B)]],
    '8': [[(L, B), (R, B), (R, T), (L, T), (L, B)], [(L, M), (R, M)]],
    '9': [[(L, B), (R, B), (R, T), (L, T), (L, M), (R, M)]],
    'A': [[(L, B), (L, 4.4), (1.6, T), (2.4, T), (R, 4.4), (R, B)], [(L, M), (R, M)]],
    'B': [[(L, B), (L, T), (2.3, T), (2.9, 4.6), (2.9, 3.6), (2.3, M), (L, M)], [(2.3, M), (2.7, M), (R, 2.3), (R, 1.3), (2.7, B), (L, B)]],   # cut corners: not an 8
    'C': [[(R, T), (L, T), (L, B), (R, B)]],
    'D': [[(L, B), (L, T), (2.4, T), (R, 4.4), (R, 1.6), (2.4, B), (L, B)]],
    'E': [[(R, T), (L, T), (L, B), (R, B)], [(L, M), (2.8, M)]],
    'F': [[(R, T), (L, T), (L, B)], [(L, M), (2.8, M)]],
    'G': [[(R, T), (L, T), (L, B), (R, B), (R, M), (2.2, M)]],
    'H': [[(L, B), (L, T)], [(R, B), (R, T)], [(L, M), (R, M)]],
    'I': [[(2, B), (2, T)], [(1, T), (3, T)], [(1, B), (3, B)]],
    'J': [[(R, T), (R, B), (L, B), (L, 2.2)]],
    'K': [[(L, B), (L, T)], [(L, M), (2.0, M), (R, 4.4), (R, T)], [(2.0, M), (R, 1.6), (R, B)]],
    'L': [[(L, T), (L, B), (R, B)]],
    'M': [[(L, B), (L, T), (R, T), (R, B)], [(2, T), (2, 2.4)]],
    'N': [[(L, B), (L, T), (R, B), (R, T)]],
    'O': [[(L, B), (R, B), (R, T), (L, T), (L, B)]],
    'P': [[(L, B), (L, T), (R, T), (R, M), (L, M)]],
    'Q': [[(R, 1.6), (R, T), (L, T), (L, B), (2.4, B)], [(2.2, 1.8), (R, B)]],
    'R': [[(L, B), (L, T), (R, T), (R, M), (L, M)], [(2.2, M), (R, 1.8), (R, B)]],
    'S': [[(R, T), (1.4, T), (L, 4.6), (L, 3.8), (1.4, M), (2.6, M), (R, 2.2), (R, 1.4), (2.6, B), (L, B)]],   # cut corners: not a 5
    'T': [[(L, T), (R, T)], [(2, T), (2, B)]],
    'U': [[(L, T), (L, B), (R, B), (R, T)]],
    'V': [[(L, T), (L, 2.4), (2, B), (R, 2.4), (R, T)]],
    'W': [[(L, T), (L, B), (R, B), (R, T)], [(2, B), (2, 3.6)]],
    'X': [[(L, T), (L, 4.4), (R, 1.6), (R, B)], [(L, B), (L, 1.6), (R, 4.4), (R, T)]],
    'Y': [[(L, T), (L, 4.0), (2, 2.6), (R, 4.0), (R, T)], [(2, 2.6), (2, B)]],
    'Z': [[(L, T), (R, T), (R, 4.4), (L, 1.6), (L, B), (R, B)]],
    '-': [[(1.0, M), (3.0, M)]],
}
HW = .58                    # half the stroke width, grid units

# ---- shape tests over a pixel grid (x right, y up, any units) -----------------------
def octnorm(x, y):
    ax, ay = np.abs(x), np.abs(y); return np.maximum(np.maximum(ax, ay), (ax + ay) / CHAMFER)

def stroke(X, Y, pts, hw):
    """Inside a polyline drawn with an octagonal pen of half width hw (turned with each segment): squared-off ends,
    outer corners cut at 45 degrees, inner corners sharp."""
    out = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] or pts):
        dx, dy = bx - ax, by - ay; ln = math.hypot(dx, dy)
        ux, uy = (dx / ln, dy / ln) if ln else (1, 0)
        px, py = X - ax, Y - ay; along = px * ux + py * uy; perp = -px * uy + py * ux
        out |= octnorm(along - np.clip(along, 0, ln), perp) <= hw
    return out

def poly(X, Y, pts):
    """Inside a polygon (even-odd)."""
    out = np.zeros(X.shape, bool); n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if y0 == y1: continue
        c = ((Y >= min(y0, y1)) & (Y < max(y0, y1))) & (X < x0 + (Y - y0) * (x1 - x0) / (y1 - y0))
        out ^= c
    return out

def disc(X, Y, c, r): return (X - c[0]) ** 2 + (Y - c[1]) ** 2 <= r * r
def ring(X, Y, c, r0, r1):
    d = (X - c[0]) ** 2 + (Y - c[1]) ** 2; return (d >= r0 * r0) & (d <= r1 * r1)

def grid(w, h, x0, x1, y0, y1):
    """Supersampled pixel centres of a w x h px cell, mapped onto [x0, x1] x [y0, y1] (y up)."""
    xs = x0 + (np.arange(w * SS) + .5) / (w * SS) * (x1 - x0)
    ys = y1 - (np.arange(h * SS) + .5) / (h * SS) * (y1 - y0)      # image rows top down
    return np.meshgrid(xs, ys)

def down(mask):
    h, w = mask.shape; return mask.reshape(h // SS, SS, w // SS, SS).mean(axis=(1, 3)).astype(np.float32)

def blur(a, s):
    """Gaussian blur by FFT (wraps: used on noise only)."""
    h, w = a.shape; fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2))))

def wear(alpha, rng, amount=.22, scratches=(2, 5)):
    """Chipped paint: soft noise holes and a few scratches out of a shape's alpha (outlaws' markings)."""
    h, w = alpha.shape
    n = blur(rng.standard_normal((h, w)), max(h, w) / 30); n += .25 * blur(rng.standard_normal((h, w)), max(h / 60, 2.5))
    n = (n - n.mean()) / n.std(); t = np.quantile(n, 1 - amount)
    keep = np.clip((t - n) * 4, 0, 1)
    Y, X = np.mgrid[0:h, 0:w]
    for _ in range(rng.integers(*scratches)):                            # scratches: short thin lines
        ang = rng.uniform(-.5, .5) + (math.pi / 2 if rng.random() < .3 else 0); cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        along = (X - cx) * math.cos(ang) + (Y - cy) * math.sin(ang); d = np.abs(-(X - cx) * math.sin(ang) + (Y - cy) * math.cos(ang))
        cut = (np.abs(along) < rng.uniform(.15, .4) * w) * np.clip(1.5 - d / (.01 * w + .5), 0, 1)
        keep *= 1 - cut
    return alpha * keep

# ---- emblems on [-1, 1]^2, y up --------------------------------------------------------
def star(c, r0, r1, k=4, turn=0):
    return [(c[0] + (r1 if i % 2 == 0 else r0) * math.sin(turn + math.pi * i / k), c[1] + (r1 if i % 2 == 0 else r0) * math.cos(turn + math.pi * i / k)) for i in range(2 * k)]

def navy(i, X, Y):
    if i == 0:   # four-point star in a ring
        return ring(X, Y, (0, 0), .7, .86) | poly(X, Y, star((0, 0), .2, .62))
    if i == 1:   # chevron over a bar
        return stroke(X, Y, [(-.72, -.1), (0, .62), (.72, -.1)], .17) | stroke(X, Y, [(-.5, -.62), (.5, -.62)], .13)
    if i == 2:   # winged delta
        d = poly(X, Y, [(0, .82), (.5, -.3), (-.5, -.3)]) & ~poly(X, Y, [(0, .22), (.24, -.3), (-.24, -.3)])
        return d | stroke(X, Y, [(-.86, -.5), (.86, -.5)], .09) | stroke(X, Y, [(-.62, -.72), (.62, -.72)], .06)
    if i == 3:   # ring with wings
        return ring(X, Y, (0, 0), .3, .44) | disc(X, Y, (0, 0), .14) | stroke(X, Y, [(.52, 0), (.95, 0)], .1) \
            | stroke(X, Y, [(-.52, 0), (-.95, 0)], .1) | stroke(X, Y, [(.52, .2), (.82, .2)], .06) | stroke(X, Y, [(-.52, .2), (-.82, .2)], .06)
    if i == 4:   # shield with a stripe
        sh = [(-.62, .78), (.62, .78), (.62, -.1), (0, -.84), (-.62, -.1)]
        return (poly(X, Y, sh) & ~poly(X, Y, [(x * .78, y * .78 + .02) for x, y in sh])) | (poly(X, Y, sh) & (np.abs(X) < .13))
    if i == 5:   # hexagon round a triangle
        hx = [(.82 * math.sin(math.pi / 3 * k), .82 * math.cos(math.pi / 3 * k)) for k in range(6)]
        return stroke(X, Y, hx + hx[:1], .09) | poly(X, Y, [(0, .5), (.44, -.3), (-.44, -.3)])
    if i == 6:   # arrowhead
        return poly(X, Y, [(0, .86), (.62, -.7), (0, -.3), (-.62, -.7)]) & ~poly(X, Y, [(0, .4), (.18, -.05), (-.18, -.05)])
    # double chevron
    return stroke(X, Y, [(-.7, .05), (0, .7), (.7, .05)], .14) | stroke(X, Y, [(-.7, -.55), (0, .1), (.7, -.55)], .14)

def outlaw(i, X, Y):
    if i == 0:   # skull
        head = disc(X, Y, (0, .18), .56) | poly(X, Y, [(-.36, -.2), (.36, -.2), (.3, -.58), (-.3, -.58)])
        holes = disc(X, Y, (-.22, .14), .15) | disc(X, Y, (.22, .14), .15) | poly(X, Y, [(0, -.06), (.08, -.2), (-.08, -.2)])
        teeth = (Y < -.36) & (Y > -.58) & ((np.abs(X) < .025) | (np.abs(np.abs(X) - .14) < .025))
        return head & ~holes & ~teeth
    if i == 1:   # three claw slashes
        return stroke(X, Y, [(-.62, .74), (-.3, -.74)], .1) | stroke(X, Y, [(-.12, .84), (.12, -.8)], .11) | stroke(X, Y, [(.4, .74), (.6, -.6)], .1)
    if i == 2:   # crossed bones
        b = np.zeros(X.shape, bool)
        for s in (1, -1):
            b |= stroke(X, Y, [(-.6 * s, -.6), (.6 * s, .6)], .1)
            for e in (1, -1): b |= disc(X, Y, (e * .66 * s + .1 * s * e, e * .66 - .06), .12) | disc(X, Y, (e * .66 * s - .06 * s * e, e * .66 + .1), .12)
        return b
    if i == 3:   # crescent and a dot
        return (disc(X, Y, (0, 0), .78) & ~disc(X, Y, (.3, .18), .66)) | disc(X, Y, (.3, .1), .14)
    if i == 4:   # broken crosshair
        r = ring(X, Y, (0, 0), .5, .64) & (np.abs(X) > .12) & (np.abs(Y) > .12)
        return r | stroke(X, Y, [(0, .9), (0, .3)], .07) | stroke(X, Y, [(0, -.9), (0, -.3)], .07) \
            | stroke(X, Y, [(.9, 0), (.3, 0)], .07) | stroke(X, Y, [(-.9, 0), (-.3, 0)], .07) | disc(X, Y, (0, 0), .09)
    # lightning bolt
    return poly(X, Y, [(.12, .9), (-.5, -.08), (-.05, -.08), (-.2, -.9), (.52, .16), (.06, .16), (.32, .9)])

def outlined_gold(mask):
    """Dark edge around the gold ink on pearl. Work at stencil resolution,
    then keep the atlas straight-alpha so neither edge gets blended twice."""
    outer = mask.copy()
    straight = ((0, 1), (2, 1), (1, 0), (1, 2))
    diagonal = ((0, 0), (0, 2), (2, 0), (2, 2))
    # Alternate axial and diagonal neighbours to approximate a round pen.
    for i in range(2 * SS):
        padded = np.pad(outer, 1)
        for dy, dx in (straight if i % 2 else diagonal):
            outer |= padded[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    alpha = down(outer)
    fill = down(mask) / np.maximum(alpha, 1.0 / SS**2)
    # These tint the ship's gold COLOR_0. Keep the edge colour in the gutter.
    edge = np.array([.27, .31, .44], dtype=np.float32)
    core = np.array([.97, .91, .77], dtype=np.float32)
    return alpha, edge + fill[..., None] * (core - edge)

def sovereign(i, X, Y):
    """Minimal geometric marks of the sovereign fleet: rings, wings, blades (thin, clean)."""
    if i == 0:   # ring with swept wings
        return ring(X, Y, (0, .05), .34, .46) | stroke(X, Y, [(.5, .1), (.95, .42)], .07) | stroke(X, Y, [(-.5, .1), (-.95, .42)], .07) \
            | stroke(X, Y, [(.48, -.12), (.82, .08)], .05) | stroke(X, Y, [(-.48, -.12), (-.82, .08)], .05)
    if i == 1:   # double ring round a diamond
        return ring(X, Y, (0, 0), .62, .7) | ring(X, Y, (0, 0), .8, .86) | poly(X, Y, [(0, .42), (.26, 0), (0, -.42), (-.26, 0)])
    if i == 2:   # crest of three nested chevrons under an arc
        arc = ring(X, Y, (0, -.2), .82, .9) & (Y > .05)
        return arc | stroke(X, Y, [(-.6, .3), (0, -.3), (.6, .3)], .07) | stroke(X, Y, [(-.42, .52), (0, .12), (.42, .52)], .06) \
            | stroke(X, Y, [(-.24, .72), (0, .5), (.24, .72)], .05)
    # split ring and a blade
    return (ring(X, Y, (0, 0), .56, .68) & (np.abs(X) > .14)) | poly(X, Y, [(0, .92), (.1, 0), (0, -.92), (-.1, 0)])

def slash(X, Y, rng):
    """A rough burnt-orange war-paint slash (corsairs) on [-2, 2] x [-1, 1]: a brush band from low left to high right,
    ragged ends and edges."""
    edge = .85 + .07 * np.sin(Y * 9 + 1.3) + .05 * np.sin(Y * 23)
    band = np.abs(X - Y * .9) < edge
    ends = (np.abs(Y) < .9 + .05 * np.sin(X * 17))
    return band & ends

def label(i, X, Y, rng):
    """Small stencil plates (2:1, on [-2, 2] x [-1, 1]): rows of dashes that read as text from a distance, with a box,
    a warning triangle, an arrow or a valve ring."""
    out = np.zeros(X.shape, bool)
    def words(y, x0, x1, h):
        nonlocal out; x = x0
        while x < x1 - .2:
            w = min(rng.uniform(.25, .9), x1 - x)
            out |= (np.abs(Y - y) <= h / 2) & (X >= x) & (X <= x + w); x += w + rng.uniform(.12, .2)
    kind = i % 8
    if kind in (0, 4): out |= stroke(X, Y, [(-1.85, -.85), (1.85, -.85), (1.85, .85), (-1.85, .85), (-1.85, -.85)], .07)
    if kind == 1: words(.45, -1.8, 1.8, .34); words(-.1, -1.8, 1.0, .16); words(-.45, -1.8, 1.6, .16)
    elif kind == 2:
        out |= stroke(X, Y, [(-1.75, -.65), (-.95, -.65), (-1.35, .65), (-1.75, -.65)], .09) | ((np.abs(X + 1.35) < .06) & (Y > -.3) & (Y < .25))
        words(.3, -.65, 1.8, .26); words(-.3, -.65, 1.4, .16)
    elif kind == 3:
        out |= stroke(X, Y, [(-1.8, 0), (-.9, 0)], .12) | poly(X, Y, [(-.95, .38), (-.55, 0), (-.95, -.38)]); words(0, -.35, 1.8, .3)
    elif kind == 4: words(.32, -1.55, 1.55, .26); words(-.28, -1.55, 1.2, .2)
    elif kind == 5:
        out |= ring(X, Y, (-1.3, 0), .38, .55) | ((np.abs(X + 1.3) < .07) & (np.abs(Y) < .38)); words(.25, -.55, 1.8, .24); words(-.25, -.55, 1.3, .16)
    elif kind == 6:
        plate = (np.abs(X) <= 1.9) & (np.abs(Y) <= .7); txt = np.zeros(X.shape, bool); o = out; out = txt
        words(.2, -1.6, 1.6, .26); words(-.28, -1.6, .8, .16); out = o | (plate & ~txt)
    else:
        out |= stroke(X, Y, [(-1.85, .7), (1.85, .7)], .06) | stroke(X, Y, [(-1.85, -.7), (1.85, -.7)], .06)
        words(.15, -1.6, 1.6, .3); words(-.35, -1.6, .4, .14)
    return out

def tally(X, Y, rng, groups=3):
    out = np.zeros(X.shape, bool); x = -1.8
    for g in range(groups):
        for k in range(4): out |= stroke(X, Y, [(x + k * .2 + rng.uniform(-.03, .03), -.6), (x + k * .2 + rng.uniform(-.05, .05), .6)], .05)
        out |= stroke(X, Y, [(x - .12, -.45), (x + .72, .45)], .05); x += 1.25
    return out

# ---- layout ---------------------------------------------------------------------------
def main():
    rng = np.random.default_rng(21)
    rgb = np.ones((N, N, 3), np.float32); a = np.zeros((N, N), np.float32)
    cells = {}
    def put(name, x, y, w, h, alpha, color=None):
        a[y:y + h, x:x + w] = alpha
        if color is not None: rgb[y:y + h, x:x + w] = color
        cells[name] = [x / N, 1 - (y + h) / N, (x + w) / N, 1 - y / N]  # UV: v up
    lamps = {}
    full = 1664 + GAP                                                       # the full cells' row, below all the others
    for k, (name, c) in enumerate(LAMPS.items()):                          # a row of 128 px cells
        x, y = GAP + k * 128, full
        put(f'lamp.{name}', x, y, 128, 128, 1.0, c); lamps[name] = [(x + 64) / N, 1 - (y + 64) / N]
    u = 18                                                                  # px per glyph grid unit
    for style, y0 in (('clean', 256), ('worn', 512)):
        for k, ch in enumerate(CHARS):
            x, y = (k % 21) * GW, y0 + (k // 21) * GH
            X, Y = grid(GW, GH, -(GW / u - 4) / 2, 4 + (GW / u - 4) / 2, -(GH / u - 6) / 2, 6 + (GH / u - 6) / 2)
            m = np.zeros(X.shape, bool)
            for line in GLYPHS[ch]: m |= stroke(X, Y, line, HW)
            al = down(m); put(f'{style}.{ch}', x, y, GW, GH, wear(al, rng, .14, (0, 2)) if style == 'worn' else al)
    for k in range(8):                                                     # navy emblems: 7 on top, 1 below
        x, y = (256 + k * 256, 0) if k < 7 else (0, 768)
        X, Y = grid(256, 256, -1.08, 1.08, -1.08, 1.08); put(f'navy.{k}', x, y, 256, 256, down(navy(k, X, Y)))
    for k in range(6):
        X, Y = grid(256, 256, -1.08, 1.08, -1.08, 1.08)
        put(f'outlaw.{k}', 256 + k * 256, 768, 256, 256, wear(down(outlaw(k, X, Y)), rng, .16))
    for k in range(16):                                                    # labels: 8 clean, the same 8 worn
        X, Y = grid(256, 128, -2.1, 2.1, -1.05, 1.05)
        al = down(label(k, X, Y, np.random.default_rng(100 + k % 8)))
        put(f"{'worn' if k >= 8 else 'clean'}.label{k % 8}", (k % 8) * 256, 1024 + (k // 8) * 128, 256, 128, wear(al, rng, .12, (0, 3)) if k >= 8 else al)
    X, Y = grid(256, 64, 0, 4, 0, 1)                                       # hazard stripes: 45 degrees, tile along u
    band = down(((X + Y) % 1) < .5)[..., None]; hz = band * np.array(HAZARD[0], np.float32) + (1 - band) * np.array(HAZARD[1], np.float32)
    put('hazard', 768, full, 256, 64, 1.0, hz)
    put('hazard_worn', 1152, full, 256, 64, wear(np.ones((64, 256), np.float32), rng, .3), hz)
    X, Y = grid(256, 128, -2.1, 2.1, -1.05, 1.05); put('tally', 512, 1280, 256, 128, wear(down(tally(X, Y, rng)), rng, .15))
    put('solid', 1536, full, 64, 64, 1.0)
    for k in range(4):                                                     # sovereign emblems (clean), a row below
        X, Y = grid(256, 256, -1.08, 1.08, -1.08, 1.08)
        put(f'sovereign.{k}', k * 256, 1408, 256, 256, *outlined_gold(sovereign(k, X, Y)))
    X, Y = grid(256, 128, -2.1, 2.1, -1.05, 1.05)                          # corsair war-paint slash (worn)
    put('slash', 1024, 1408, 256, 128, wear(down(slash(X, Y, rng)), rng, .14, (1, 3)))
    img = bpy.data.images.new('decals', N, N, alpha=True)
    img.pixels[:] = np.dstack([rgb, a])[::-1].ravel()                      # Blender rows bottom up
    img.filepath_raw = os.path.join(HERE, 'decals.png'); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    n = 512; emit = np.zeros((n, n, 3), np.float32); s = N // n               # the lamp cells alone (32 px each)
    for k, c in enumerate(LAMPS.values()): emit[full // s:(full + 128) // s, (GAP + k * 128) // s:(GAP + k * 128 + 128) // s] = c
    img = bpy.data.images.new('decals_emit', n, n)
    img.pixels[:] = np.dstack([emit, np.ones((n, n), np.float32)])[::-1].ravel()
    img.filepath_raw = os.path.join(HERE, 'decals_emit.png'); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    with open(os.path.join(HERE, 'decals.json'), 'w') as fh:
        json.dump({'size': N, 'lamps': lamps, 'chars': CHARS, 'glyph_aspect': GW / GH, 'cells': cells}, fh, indent=1)

if __name__ == '__main__':
    main()
