"""Make the kit's shared surface textures (run once; the outputs are committed). One tile is TILE (4) m square on
every ship (export.TILE_M), drawn at WORK px (1 mm a px) from a panel layout (layout()) and averaged down to OUT_PX:
  hull_normal.png       tangent-space normal map (OpenGL, +v up) of the layout's height: thin V grooves between the
                        panels, a few panels raised a little, hatches, vent slots, bolt rows
  hull_base.png         grey albedo detail: panels nearly one tone (a few replaced ones darker), grooves and slots
                        dark, a little grime along the seams, soft large-scale wear
  hull_lights_base.png  the same with windows (windows()): dark glass, lit ones in their light's colour, dark frames
  hull_windows_emit.png the lit windows' light (RGB), for the hull_lights material's emission
  hull_base_worn.png, hull_lights_base_worn.png: the same, weathered (worn()): seams grimy, dark streaks run down
                        from seams and vents, chipped and scratched paint, blotches, more replaced panels; for the
                        corsair (paint.FINISH 'worn'), whose design is rough forged graphite
  hull_mr.png           glTF metallicRoughness: G = roughness per panel (grooves rough), B = 1 (metal comes from
                        each material's metallicFactor), R = 1
  hull.json             far_uv: a plain point of the window textures as bright as their plates' mean (export.FAR_UV)
  decals.png, decals_emit.png, decals.json: the lamp palette and the markings, one atlas (make_decals.py, run from here)
All tile. A ship's own colour is not in them: it is painted per corner (COLOR_0, see paint.py), so every ship shares
these files.  Run:  python shipkit/textures/make_textures.py  (a Python with bpy and numpy).
Until 2026-12 the normal map was the original generator's (overlapping rectangles with letter-like insets): its plates,
each its own tone, read as brickwork on big ships and its insets as letters ('ㅁㅁ', 'コ') all over every hull."""
import os, json, numpy as np, bpy, make_decals

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PX = 2048
WORK = 4096             # px per tile the layout is drawn at (1 mm a px at TILE 4 m)
TILE = 4.0
PM = WORK / TILE        # px per metre
MEAN = .82              # hull_base.png's mean: ships render as bright as on the old texture (mean .8877, whose bumpy,
                        # tilted normal map darkened them ~8%), on which the faction colours (paint.FACTIONS) were picked

def save(name, rgb, folder=HERE):
    h, w = rgb.shape[:2]; img = bpy.data.images.new(name, w, h)
    img.pixels[:] = np.dstack([rgb, np.ones((h, w), np.float32)]).ravel()
    img.filepath_raw = os.path.join(folder, name); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)

def blur(a, sigma):
    """Gaussian blur that wraps (the textures tile), by FFT."""
    h, w = a.shape; fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2)))).astype(np.float32)

def shrink(a, n):
    """Mean down to n x n pixels (any trailing channels kept)."""
    h, w = a.shape[:2]; return a.reshape(n, h // n, n, w // n, *a.shape[2:]).mean(axis=(1, 3))

# windows: one row per deck, DECKS per tile (the tile is 4 m on every ship, export.TILE_M), each row its own kind
# (width m, height m, per tile, corner radius m); row LONG is the panoramic one bridge bands are lined up with
# (export: bridge windows show it whatever their height)
DECKS = [(.40, .18, 7, .04), (.18, .18, 11, .09), (.70, .16, 4, .04), (.30, .14, 9, .035)]
LONG = 2
LIGHT = [((1, .84, .58), .62), ((1, .94, .82), .22), ((.74, .87, 1), .1), ((1, .62, .3), .06)]   # warm, white, cool, amber
GLASS = np.array([.05, .06, .08], np.float32)
BAND = (.36, .64)       # share of a deck row its windows may use (the tallest is .18 of 1 m): no seam or feature there
FAR_ROUGH = .6          # far point's roughness: Godot far meshes then match the near ship's mean brightness (by
                        # faction within ~.6/255 in the game pack); a .51 point read 5/255 darker, a .57 one 1.6 darker

def windows(n, seed=33):
    """Window rows over one tile of n px: -> (glass coverage, frame ring, lit light RGB), each n x n, rows of the image
    bottom up (Blender's pixel order: v = up). Rooms: runs of lit (~70%) and dark windows, each run in one light."""
    rng = np.random.default_rng(seed); pm = n / TILE
    glass = np.zeros((n, n), np.float32); frame = np.zeros((n, n), np.float32); emit = np.zeros((n, n, 3), np.float32)
    for r, (w, h, k, rad) in enumerate(DECKS):
        yc = (r + .5) * n / len(DECKS); pitch = n / k; x0 = rng.uniform(0, pitch); on = rng.random() < .8; col = None
        for j in range(k):
            if rng.random() < (.15 if on else .5): on = not on; col = None
            if col is None:
                p = rng.random(); acc = 0
                for c, sh in LIGHT:
                    acc += sh
                    if p < acc: col = np.array(c, np.float32); break
            xc = x0 + (j + .5) * pitch; hw, hh, rr = w * pm / 2, h * pm / 2, rad * pm; m = int(pm * .03) + 2
            y0, y1, x1, x2 = int(yc - hh - m), int(yc + hh + m), int(xc - hw - m), int(xc + hw + m)
            py, px = np.meshgrid(np.arange(y0, y1) + .5, np.arange(x1, x2) + .5, indexing='ij')
            qx = np.abs(px - xc) - (hw - rr); qy = np.abs(py - yc) - (hh - rr)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr   # rounded box
            cov = np.clip(.5 - d, 0, 1); fr = np.clip(.5 - (d - pm * .025), 0, 1) - cov
            ix = np.ix_(np.arange(y0, y1) % n, np.arange(x1, x2) % n)
            glass[ix] = np.maximum(glass[ix], cov); frame[ix] = np.maximum(frame[ix], fr)
            if on:
                b = rng.uniform(.65, 1.0) * (1 - .3 * np.clip((py - yc) / hh, -1, 1) ** 2)    # dimmer at top and bottom
                emit[ix] = np.maximum(emit[ix], (cov * b)[..., None] * col)
    return glass, frame, emit

LENGTHS = ([.4, .6, .8, 1.0, 1.2, 1.6, 2.0], [.08, .16, .2, .2, .16, .12, .08])   # panel lengths (m) and odds

def layout(rng):
    """Panels of one tile in metres, (x0, y0, x1, y1), x wrapping at TILE: one row per window deck (1 m, seams between
    the decks), each cut along x into panels of mixed length (a random start per row, so seams don't line up), some
    cut again across outside the window band or into a small cluster. -> list of (rect, row)."""
    out = []
    for r in range(len(DECKS)):
        x = start = rng.uniform(0, TILE)
        while x < start + TILE - 1e-6:
            L = float(rng.choice(LENGTHS[0], p=LENGTHS[1]))
            if start + TILE - x - L < .45: L = start + TILE - x
            p = rng.random()
            if p < .3:                                         # cut across, above or below the window band
                yc = r + (BAND[0] - .1 if rng.random() < .5 else BAND[1] + .1)
                out += [((x, r, x + L, yc), r), ((x, yc, x + L, r + 1), r)]
            elif p < .5 and L >= .8:                           # a cluster: 2-3 pieces, each maybe cut across too
                k = int(rng.integers(2, 4)); cuts = np.sort(rng.uniform(.25, .75, k - 1)) * L; xs = [x, *(x + cuts), x + L]
                for a, b in zip(xs, xs[1:]):
                    if rng.random() < .6:
                        yc = r + (BAND[0] - .12 if rng.random() < .5 else BAND[1] + .12)
                        out += [((a, r, b, yc), r), ((a, yc, b, r + 1), r)]
                    else: out.append(((a, r, b, r + 1), r))
            else: out.append(((x, r, x + L, r + 1), r))
            x += L
    return out

def px(v): return int(round(v * PM))

def put(a, x0, y0, x1, y1, val, op='set'):
    """Write val into a's px rect [x0, x1) x [y0, y1), wrapping in both axes."""
    ix = np.ix_(np.arange(y0, y1) % WORK, np.arange(x0, x1) % WORK)
    if op == 'set': a[ix] = val
    elif op == 'min': a[ix] = np.minimum(a[ix], val)
    else: a[ix] = a[ix] + val

def rrect(w, h, rad):
    """Signed distance (px) of a rounded box of w x h px, corner rad px, over its own px grid (inside < 0)."""
    py, pxx = np.meshgrid(np.arange(h) + .5, np.arange(w) + .5, indexing='ij')
    qx = np.abs(pxx - w / 2) - (w / 2 - rad); qy = np.abs(py - h / 2) - (h / 2 - rad)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad

GROOVE = 12             # seam width px (mm); depth GDEPTH mm
GDEPTH = 3.0

def surface(rng):
    """-> height (mm), albedo, roughness, panel ids (-1 in seams), all WORK x WORK, and the plain panels (for far_uv)."""
    H = np.zeros((WORK, WORK), np.float32); A = np.ones_like(H); R = np.zeros_like(H)
    lab = np.full((WORK, WORK), -1, np.int32)
    panels = layout(rng); plain = []
    for i, ((x0, y0, x1, y1), r) in enumerate(panels):
        g = GROOVE // 2
        X0, Y0, X1, Y1 = px(x0) + g, px(y0) + g, px(x1) - g, px(y1) - g
        put(lab, X0, Y0, X1, Y1, i)
        tone = rng.uniform(.955, 1.0) if rng.random() > .1 else rng.uniform(.885, .925)       # a few replaced panels
        rough = rng.uniform(.5, .62); lift = 1.2 if rng.random() < .18 else 0.0                # a few stand proud
        put(A, X0, Y0, X1, Y1, tone); put(R, X0, Y0, X1, Y1, rough); put(H, X0, Y0, X1, Y1, lift)
        w, h = x1 - x0, y1 - y0
        bands = [(y0 + .05, r + BAND[0] - .02), (r + BAND[1] + .02, y1 - .05)]          # where features may go
        bands = [(a, b) for a, b in bands if b - a >= .12 and a >= y0 + .04 and b <= y1 - .04]
        f = rng.random(); feat = None
        if bands and w >= .45 and f < .14: feat = 'hatch'
        elif bands and w >= .35 and f < .24: feat = 'vent'
        elif bands and w >= .5 and f < .34: feat = 'bolts'
        elif bands and w >= .3 and f < .44: feat = 'access'
        elif w >= .5 and f < .52: feat = 'line'
        if feat is None and w >= .3: plain.append((x0, y0, x1, y1, r))
        if feat == 'hatch':                                    # a rounded hatch: a thin seam ring, its door a little in
            a, b = bands[int(rng.integers(len(bands)))]; hh = min(b - a, rng.uniform(.14, .24)); hw = min(w - .16, rng.uniform(.22, .45))
            cx = rng.uniform(x0 + .08 + hw / 2, x1 - .08 - hw / 2); cy = rng.uniform(a + hh / 2, b - hh / 2)
            W_, H_ = px(hw), px(hh); d = rrect(W_, H_, px(.025)); X, Y = px(cx) - W_ // 2, px(cy) - H_ // 2
            ring = np.clip(1 - np.abs(d + 5) / 4, 0, 1); inner = d < -9
            put(H, X, Y, X + W_, Y + H_, -2.2 * ring - .6 * inner, 'add'); put(A, X, Y, X + W_, Y + H_, -.34 * ring, 'add')
            put(R, X, Y, X + W_, Y + H_, .2 * ring, 'add')
            gx = px(cx + hw * (.3 if rng.random() < .5 else -.3)); gw, gh = px(.06), 8           # a grip slot
            put(H, gx - gw // 2, px(cy) - gh // 2, gx + gw // 2, px(cy) + gh // 2, -1.5, 'add')
            put(A, gx - gw // 2, px(cy) - gh // 2, gx + gw // 2, px(cy) + gh // 2, -.3, 'add')
        elif feat == 'vent':                                   # a frame of short dark slots
            a, b = bands[int(rng.integers(len(bands)))]; vh = min(b - a, rng.uniform(.1, .2)); n = int(rng.integers(4, 9))
            pitch = .045; vw = n * pitch + .03
            cx = rng.uniform(x0 + .06 + vw / 2, max(x0 + .06 + vw / 2, x1 - .06 - vw / 2)); cy = rng.uniform(a + vh / 2, b - vh / 2)
            X, Y, W_, H_ = px(cx - vw / 2), px(cy - vh / 2), px(vw), px(vh)
            put(H, X, Y, X + W_, Y + H_, -.8, 'add'); put(A, X, Y, X + W_, Y + H_, -.12, 'add')
            for j in range(n):
                sx = X + px(.015 + j * pitch + pitch / 2) - 9
                put(H, sx, Y + 10, sx + 18, Y + H_ - 10, -3.0, 'add'); put(A, sx, Y + 10, sx + 18, Y + H_ - 10, -.55, 'add')
                put(R, sx, Y + 10, sx + 18, Y + H_ - 10, .3, 'add')
        elif feat == 'access':                                 # a small service plate: seam ring, a screw in each corner
            a, b = bands[int(rng.integers(len(bands)))]; ah = min(b - a, rng.uniform(.1, .18)); aw = min(w - .12, rng.uniform(.14, .3))
            cx = rng.uniform(x0 + .06 + aw / 2, x1 - .06 - aw / 2); cy = rng.uniform(a + ah / 2, b - ah / 2)
            W_, H_ = px(aw), px(ah); d = rrect(W_, H_, 6); X, Y = px(cx) - W_ // 2, px(cy) - H_ // 2
            ring = np.clip(1 - np.abs(d + 4) / 3, 0, 1)
            put(H, X, Y, X + W_, Y + H_, -1.6 * ring, 'add'); put(A, X, Y, X + W_, Y + H_, -.3 * ring, 'add')
            d0 = rrect(9, 9, 4.5); dome = np.clip(-d0 / 4.5, 0, 1)
            for sx, sy in ((X + 14, Y + 14), (X + W_ - 14, Y + 14), (X + 14, Y + H_ - 14), (X + W_ - 14, Y + H_ - 14)):
                put(H, sx - 4, sy - 4, sx + 5, sy + 5, .6 * np.sqrt(dome), 'add'); put(A, sx - 4, sy - 4, sx + 5, sy + 5, -.12 * (dome > 0), 'add')
        elif feat == 'line':                                   # a fine seam across the panel (a joint under the paint)
            lx = px(rng.uniform(x0 + .15, x1 - .15))
            put(H, lx - 3, px(y0) + 6, lx + 3, px(y1) - 6, -1.4, 'add'); put(A, lx - 3, px(y0) + 6, lx + 3, px(y1) - 6, -.18, 'add')
        elif feat == 'bolts':                                  # a row of small bolt heads along the panel's top or foot
            yb = (y0 + .035) if rng.random() < .5 else (y1 - .035); pitch = rng.uniform(.08, .12)
            n = int((w - .08) / pitch); d0 = rrect(11, 11, 5.5); dome = np.clip(-d0 / 5.5, 0, 1)
            for j in range(n + 1):
                bx = px(x0 + .04 + j * pitch) - 5; by = px(yb) - 5
                put(H, bx, by, bx + 11, by + 11, .9 * np.sqrt(dome), 'add'); put(A, bx, by, bx + 11, by + 11, -.1 * (dome > 0), 'add')
    seam = lab < 0
    H[seam] = -GDEPTH; A[seam] = .62; R[seam] = .8
    return H, A, R, lab, plain

def streaks(src, decay, rng):
    """Dark runs down from src (v goes up the rows): each row keeps the row above it times decay, broken into thin
    columns of random strength (a drip runs where a seam or slot leaks)."""
    out = np.zeros_like(src); run = np.zeros(src.shape[1], np.float32)
    for y in range(src.shape[0] - 1, -1, -1):
        run = np.maximum(src[y], run * decay); out[y] = run
    cols = rng.random(src.shape[1])
    cols = np.convolve(np.concatenate([cols[-4:], cols, cols[:4]]), np.ones(9) / 9, 'valid')   # a few mm wide, wraps
    cols = np.clip((cols - .45) * 3, 0, 1).astype(np.float32)
    return out * cols[None, :]

def worn(A, lab, seam, rng):
    """Weathering for the corsair textures: a multiplier on the clean albedo (mean 1 over plates) at WORK px."""
    ids = np.unique(lab[lab >= 0]); old = np.ones(lab.max() + 1, np.float32)
    pick = rng.random(len(ids)) < .06; old[ids[pick]] = rng.uniform(.9, .95, pick.sum())          # a few more replaced panels
    W = np.where(lab >= 0, old[np.maximum(lab, 0)], 1).astype(np.float32)
    W *= 1 - .12 * np.clip(blur(seam, 6.0) * 2.5, 0, 1)                                           # grime in the seams
    patchy = blur(rng.standard_normal(A.shape).astype(np.float32), 200.0); patchy /= np.abs(patchy).max()
    leak = blur((A < .65).astype(np.float32), 2.0) * (patchy > .1)                                 # some seams and the slots leak
    W *= 1 - .24 * np.clip(blur(streaks(np.clip(leak * 3, 0, 1), .998, rng), 3.0), 0, 1)         # runs ~.5 m down
    blot = blur(rng.standard_normal(A.shape).astype(np.float32), 120.0); blot /= np.abs(blot).max()
    fleck = blur(rng.standard_normal(A.shape).astype(np.float32), 30.0); fleck /= np.abs(fleck).max()
    W *= 1 + .16 * blot + .05 * fleck                                                              # blotchy weathering
    edge = np.clip(blur(seam, 18.0) * 3, 0, 1) - np.clip(blur(seam, 3.0) * 3, 0, 1)                # just off the seams
    chip = blur(rng.standard_normal(A.shape).astype(np.float32), 5.0); chip /= np.abs(chip).max()
    W *= 1 + .22 * ((chip > .3) & (edge > .2))                                                     # paint chipped off near edges
    for _ in range(220):                                                                           # scratches: short bright lines
        x, y = rng.uniform(0, WORK, 2); a = rng.uniform(0, np.pi); L = rng.uniform(40, 220); t = np.linspace(0, L, int(L))
        xs = (x + t * np.cos(a)).astype(int) % WORK; ys = (y + t * np.sin(a)).astype(int) % WORK
        W[ys, xs] *= 1.22; W[ys, (xs + 1) % WORK] *= 1.15; W[(ys + 1) % WORK, xs] *= 1.08
    return W

def main(n=OUT_PX, folder=HERE):
    """n px a tile into folder. Only the kit's own folder gets hull.json and the decals: the ultra profile's larger set
    (closeup.textures) is the same drawing, not averaged down."""
    rng = np.random.default_rng(7)
    H, A, R, lab, plain = surface(rng)
    seam = (lab < 0).astype(np.float32)
    Hs = blur(H, 1.6)                                          # soft V grooves and edges
    gy, gx = np.gradient(Hs)                                   # mm per mm (1 px = 1 mm): rows go up in v
    k = 1.0
    nrm = np.dstack([-gx * k, -gy * k, np.ones_like(Hs)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    nrm = shrink(nrm, n); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    grime = np.clip(blur(seam, 5.0) * 1.8, 0, 1)               # dirt settles a little along the seams
    wear = blur(rng.standard_normal((WORK, WORK)).astype(np.float32), 260.0); wear /= np.abs(wear).max()
    fine = blur(rng.standard_normal((WORK, WORK)).astype(np.float32), 3.0); fine /= np.abs(fine).max()
    clean = A * (1 - .1 * grime) * (1 + .035 * wear + .015 * fine)
    rgh = np.clip(R + .08 * grime + .04 * wear, 0, 1)
    W = worn(A, lab, seam, rng)
    rgh = shrink(rgh, n)
    save('hull_normal.png', nrm * .5 + .5, folder)
    save('hull_mr.png', np.dstack([np.ones_like(rgh), rgh, np.ones_like(rgh)]), folder)
    glass, frame, emit = windows(n)
    save('hull_windows_emit.png', emit, folder)
    Ls = []
    for tag, alb in (('', clean), ('_worn', clean * W)):
        base = shrink(alb, n); base = np.clip(base * (MEAN / base.mean()), 0, 1)
        g = np.repeat(base[..., None], 3, 2)
        lights = g * (1 - .6 * frame[..., None]) * (1 - glass[..., None]) + glass[..., None] * (GLASS + .85 * emit)
        save(f'hull_base{tag}.png', g, folder); save(f'hull_lights_base{tag}.png', lights, folder); Ls.append(lights.mean(axis=2))
    if folder != HERE: return
    # far_uv: a point of a plain panel (8 cm off its edges, off the window band) whose surroundings in both
    # window textures are nearest their plates' mean and flat, its roughness nearest FAR_ROUGH; the far mesh reads a
    # few texels round it
    best = None; s = n / TILE
    for x0, y0, x1, y1, r in plain:
        for u in np.arange(x0 + .08, x1 - .08, .04):
            for v in np.arange(y0 + .08, y1 - .08, .04):
                if r + BAND[0] - .04 < v < r + BAND[1] + .04: continue
                X, Y = int(u % TILE * s), int(v * s); ps = [L[Y - 12:Y + 12, X - 12:X + 12] for L in Ls]
                if ps[0].shape != (24, 24): continue
                rp = float(rgh[Y - 12:Y + 12, X - 12:X + 12].mean())
                e = sum(abs(p.mean() - MEAN) + p.std() for p in ps) + abs(rp - FAR_ROUGH)
                if best is None or e < best[0]:
                    best = (e, u % TILE / TILE, v / TILE, [round(float(p.mean()), 4) for p in ps], round(rp, 4))
    print(f'{len(plain)} plain panels; far_uv {best[1]:.4f} {best[2]:.4f} reads {best[3]} (mean {MEAN}), '
          f'roughness {best[4]} (want {FAR_ROUGH})')
    with open(os.path.join(HERE, 'hull.json'), 'w') as fh:
        json.dump({'far_uv': [round(best[1], 4), round(best[2], 4)]}, fh); fh.write('\n')
    make_decals.main()

if __name__ == '__main__':
    main()
