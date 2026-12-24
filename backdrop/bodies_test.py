#!/usr/bin/env python3
"""Bodies trial: a star, two planets and a moon you can fly to and click, as PixelPlanets sprites (sky_body.gd) at
real places in front of the smooth sky with its sun hidden (the star body stands there and lights the scene), with a
small fleet of shipkit ships imported by the add-on. Each body draws the largest sprite size that still covers TEXEL
screen pixels per sprite pixel, so it stays pixel art from far away to a few radii.
Usage: bodies_test.py SEED OUT_DIR --pack PACK [--res 1024] [--texels 2] [--ships a,b,...]
  PACK: a built game pack (e.g. out/game). --texels: one row of shots per value: screen pixels per sprite pixel (2: the owner's pick, the default;
  --texels 4,2,1 compares it with a coarser and a nearly smooth look).
Makes in OUT_DIR: sky_nosun/ (space3d.py --hide-sun), bodies/ (star, gas, terran, moon: NAME.json + one image per
size in SIZES, made with the bundled PixelPlanets renderer; the star in the sun's hue, the gas giant in the
brightest nebula's, the terran planet's colours a little muted; under a sky not made with --colors raw the planets
and the moon calmed to the nebulae: fleet_test.calm, highest chroma .28), proj/ (a `shipkit.py bench` project
with fleet.gd, sky_body.gd, bodies_shot.gd and the sky shader in proj/backdrop/), shots/<texel>_<view>.png, sheet.png (rows: texels;
columns: the fleet with the planets ahead, from the fleet towards the star, 6 and 2 radii from the terran planet) and
bodies.json (per view and body: sprite size, disc on screen, picking, a mouse click; draw calls without and with the
bodies).
Needs GODOT (Godot 4; default `godot`), numpy and PIL, and on Linux with no display xvfb-run."""
import argparse, colorsys, json, os, subprocess, sys
from fleet_test import HERE, run, project, shot, sheet, tint, calm

SIZES = [16, 32, 64, 128, 256, 512]
VIEWS = ["far (fleet)", "toward the star", "mid (6 radii)", "near (2 radii)"]

def mute(hexcol, sat=0.8):
    h, l, s = colorsys.rgb_to_hls(*(int(hexcol.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s * sat))

def make_bodies(out, sky):
    """PixelPlanets sprites of every size in SIZES for this sky, in OUT/bodies"""
    tool = os.path.join(HERE, "..", "shipkit.py")
    cat = json.load(open(os.path.join(os.path.dirname(tool), "shipkit", "pixels", "planet_catalog.json")))
    p = json.load(open(os.path.join(sky, "params.json")))
    neb = sorted(p.get("nebulae") or [], key=lambda n: -n["intensity"] * max(n["color"]))
    dst = os.path.join(out, "bodies"); os.makedirs(dst, exist_ok=True)
    for name, src in (("star", "star"), ("gas", "gas"), ("terran", "terran"), ("moon", "moon")):
        spec = json.load(open(os.path.join(HERE, "examples", "pixel_planets", src + ".json")))
        spec.pop("export", None)
        spec["pixels"] = SIZES
        colors = spec.get("colors") or cat[spec["type"]]["default_colors"]
        if name == "star" and p.get("sun"):
            colors = [tint(c, p["sun"]["color"]) for c in colors]
        elif name == "gas" and neb:
            colors = [tint(c, neb[0]["color"]) for c in colors]
        elif name == "terran":
            colors = [mute(c) for c in colors]
        if name != "star" and p.get("colors", "raw") != "raw":
            colors = calm(colors)      # planets as calm as the nebulae (raw skies keep the old, vivid planets)
        spec["colors"] = colors
        path = os.path.join(dst, name + ".spec.json"); json.dump(spec, open(path, "w"))
        subprocess.run([sys.executable, tool, "pixel", "render", path, os.path.join(dst, name + ".png")], check=True,
                       stdout=subprocess.DEVNULL)
    return dst

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seed"); ap.add_argument("out")
    ap.add_argument("--pack", required=True); ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--texels", default="2"); ap.add_argument("--ships", default="")
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(os.path.join(out, "shots"), exist_ok=True)
    sky = os.path.join(out, "sky_nosun")
    run(os.path.join(HERE, "space3d.py"), a.seed, sky, str(a.res), "--hide-sun")
    bodies = make_bodies(out, sky)
    proj = project(out, a.pack, ("fleet.gd", "sky_body.gd", "bodies_shot.gd", "skybox_faces.gdshader"))
    texels = [t for t in a.texels.split(",") if t]
    res = {}
    for t in texels:
        args = [sky, bodies, os.path.join(out, "shots", f"texel{t}"), f"--texel={t}"]
        if a.ships: args.append("--ships=" + a.ships)
        res[t] = shot(proj, "bodies_shot.gd", args, "BODIES_SHOT")
    json.dump({"seed": a.seed, "res": a.res, "texels": res}, open(os.path.join(out, "bodies.json"), "w"), indent=1)
    sheet([f"{t} px per sprite pixel" for t in texels], VIEWS,
          lambda i, j: os.path.join(out, "shots", f"texel{texels[i]}_{j}.png"), os.path.join(out, "sheet.png"))
    for t, r in res.items():
        print(f"texel {t}:", {k: int(v["draws"]) for k, v in r["draws"].items()}, "draw calls")
        for view, b in r["views"].items():
            print(" ", view, {n: (x["sprite_px"], round(x["disc_px"]), x["picks"], x["click"]) for n, x in b.items()})
        print("  approach (radii, sprite px, disc px):", [(k, p, round(d)) for k, p, d in r["approach"]])
    print(f"sheet: {os.path.join(out, 'sheet.png')}")

if __name__ == "__main__":
    main()
