"""Port of wwwtyro/space-3d's generator: seeded params + point-star layer in numpy,
nebula/stars/sun in a Godot shader. Usage: space3d.py SEED OUT_DIR [RES] [--no-sun ...] [--colors MODE]
--colors (nebulae and sun; the same random draws in every mode, so shapes and places stay; default space, the
owner's pick of 2026-12-18):
  raw: space-3d's uniform random RGB (vivid greens and magentas, green or pink suns; the only colours before);
  muted: each colour's hue kept, saturation x .45, value x .6; the sun's saturation x .35;
  space: hues snapped to the nearest of SPACE_HUES (amber dust, teal, blue, violet, rose), saturation .3-.5, value
    .25-.5; the sun the STAR_COLORS one for its hue (blue to orange, like real stars);
  mono: as space, but every nebula in the first one's hue (+-12 deg): one colour family per sky."""
import colorsys, json, math, os, shutil, subprocess, sys
import numpy as np
from PIL import Image

FACES = {  # name: (target, up) exactly as space-3d.js
    "front": ([0, 0, -1], [0, 1, 0]), "back": ([0, 0, 1], [0, 1, 0]),
    "left": ([-1, 0, 0], [0, 1, 0]), "right": ([1, 0, 0], [0, 1, 0]),
    "top": ([0, 1, 0], [0, 0, 1]), "bottom": ([0, -1, 0], [0, 0, -1])}

def basis(target, up):
    t = np.array(target, float); u = np.array(up, float)
    Z = -t; X = np.cross(u, Z); X /= np.linalg.norm(X); Y = np.cross(Z, X)
    return X, Y, t

SPACE_HUES = [28, 188, 222, 262, 325]          # degrees: amber dust, teal, blue, violet, rose
# real stars' colours by the raw sun's hue (up to that many degrees): red/orange -> orange, yellow -> yellow, green ->
# white, cyan -> blue-white, blue -> blue, violet/pink (no such stars) -> white
STAR_COLORS = [(45, (1.0, 0.74, 0.5)), (90, (1.0, 0.87, 0.66)), (170, (1.0, 0.97, 0.92)), (230, (0.84, 0.89, 1.0)),
               (290, (0.66, 0.76, 1.0)), (360, (1.0, 0.97, 0.92))]
COLOR_MODES = ("raw", "muted", "space", "mono")

def _hue_near(h):
    return min(SPACE_HUES, key=lambda x: min(abs(h * 360 - x), 360 - abs(h * 360 - x))) / 360

def tame(neb, sun, mode):
    """the nebulae's and the sun's colours in MODE (raw: unchanged), from their raw colours"""
    for i, n in enumerate(neb):
        h, s, v = colorsys.rgb_to_hsv(*n["color"])
        if mode == "muted":
            s, v = s * 0.45, v * 0.6
        elif mode in ("space", "mono"):
            if mode == "mono" and i:
                h0 = _hue_near(colorsys.rgb_to_hsv(*neb[0]["raw_color"])[0])
                h = (h0 + (h - 0.5) * 24 / 360) % 1.0     # the raw hue picks a shift within +-12 deg
            else:
                h = _hue_near(h)
            s, v = 0.3 + 0.2 * s, 0.25 + 0.25 * v
        n["color"] = list(colorsys.hsv_to_rgb(h, s, v))
    if sun:
        h, s, v = colorsys.rgb_to_hsv(*sun["color"])
        if mode == "muted":
            sun["color"] = list(colorsys.hsv_to_rgb(h, s * 0.35, v))
        elif mode in ("space", "mono"):
            sun["color"] = list(next(c for top, c in STAR_COLORS if h * 360 < top))

def hashcode(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))

def rot(rng):
    a, b, c = rng.random(3) * 2 * math.pi
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

def rand_dir(rng):
    return (rot(rng) @ np.array([0, 0, 1.0])).tolist()

def params(seed, opts):
    h = hashcode(seed)
    r = np.random.default_rng(h + 1000); copies = []
    while opts["pointStars"]:
        copies.append(rot(r))
        if r.random() < 0.2: break
    r = np.random.default_rng(h + 3000); stars = []
    while opts["stars"] and len(stars) < 256:
        stars.append(rand_dir(r) + [r.random() * 2**20 + 2**20])
        if r.random() < 0.01: break
    r = np.random.default_rng(h + 2000); neb = []
    while opts["nebulae"] and len(neb) < 16:
        neb.append({"scale": r.random() * 0.5 + 0.25, "color": r.random(3).tolist(),
                    "intensity": r.random() * 0.2 + 0.9, "falloff": r.random() * 3 + 3,
                    "offset": (r.random(3) * 2000 - 1000).tolist()})
        if r.random() < 0.5: break
    r = np.random.default_rng(h + 4000); sun = None
    if opts["sun"]:
        sun = {"pos": rand_dir(r), "color": r.random(3).tolist(),
               "size": r.random() * 0.0001 + 0.0001, "falloff": r.random() * 16 + 8}
    return copies, stars, neb, sun

def point_star_layers(copies, res, out):
    r = np.random.default_rng(hashcode("best seed ever") + 5000)
    n = 100000
    z = r.random(n) * 2 - 1; th = r.random(n) * 2 * math.pi; s = np.sqrt(1 - z * z)
    base = np.stack([np.cos(th) * s, np.sin(th) * s, z], 1)  # seeded (original used Math.random here)
    bright = (r.random(n) ** 4.0 * 255).astype(np.uint8)
    for name, (t, u) in FACES.items():
        X, Y, F = basis(t, u); img = np.zeros((res, res), np.uint8)
        for R in copies:
            d = base @ R.T
            zf = d @ F; ok = zf > 1e-6
            x = (d[ok] @ X) / zf[ok]; y = (d[ok] @ Y) / zf[ok]; b = bright[ok]
            hs = (0.05 / 128.0) / zf[ok] * res / 2  # quad half-size in pixels
            px = (x + 1) / 2 * res; py = (1 - y) / 2 * res
            ix = np.round(px - 0.5).astype(int); iy = np.round(py - 0.5).astype(int)
            hit = (np.abs(px - (ix + 0.5)) <= hs) & (np.abs(py - (iy + 0.5)) <= hs)
            hit &= (ix >= 0) & (ix < res) & (iy >= 0) & (iy < res)
            img[iy[hit], ix[hit]] = b[hit]
        Image.fromarray(img).convert("RGB").save(os.path.join(out, f"ps_{name}.png"))

def main():
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and sys.argv[i - 1] != "--colors"]
    seed, out = a[0], os.path.abspath(a[1]); res = int(a[2]) if len(a) > 2 else 1024
    opts = {k: f"--no-{k.lower()}" not in sys.argv for k in ("pointStars", "stars", "nebulae", "sun")}
    os.makedirs(out, exist_ok=True)
    copies, stars, neb, sun = params(seed, opts)
    mode = sys.argv[sys.argv.index("--colors") + 1] if "--colors" in sys.argv else "space"
    if mode not in COLOR_MODES: sys.exit(f"--colors: one of {', '.join(COLOR_MODES)}")
    if mode != "raw":
        for n in neb: n["raw_color"] = n["color"]
        if sun: sun["raw_color"] = sun["color"]
        tame(neb, sun, mode)
    point_star_layers(copies, res, out)
    faces = {n: [v.tolist() for v in basis(t, u)] for n, (t, u) in FACES.items()}
    json.dump({"sun_hidden": "--hide-sun" in sys.argv, "seed": seed, "colors": mode, "res": res, "faces": faces, "stars": stars, "nebulae": neb, "sun": sun,
               "point_star_copies": len(copies)}, open(os.path.join(out, "params.json"), "w"), indent=1)
    here = os.path.dirname(os.path.abspath(__file__))
    cmd = [os.environ.get("GODOT", "godot"), "--rendering-driver", "opengl3", "--rendering-method", "gl_compatibility",
           "--audio-driver", "Dummy", "--path", here, "-s", "render_faces.gd", "--quit-after", "3000", "--", out]
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") \
            and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a"] + cmd                 # no display (a server): a virtual one; elsewhere a window flashes
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    # cube cross like space-3d's cubemap.png
    cross = Image.new("RGB", (res * 4, res * 3))
    for name, (cx, cy) in {"left": (0, 1), "top": (1, 0), "front": (1, 1), "bottom": (1, 2), "right": (2, 1), "back": (3, 1)}.items():
        cross.paste(Image.open(os.path.join(out, f"{name}.png")), (cx * res, cy * res))
    cross.save(os.path.join(out, "cubemap.png"))
    print(f"{len(copies)} point-star layers, {len(stars)} bright stars, {len(neb)} nebulae, sun={bool(sun)}")

main()
