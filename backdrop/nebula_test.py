#!/usr/bin/env python3
"""Nebula colour trial: the same seeds' skies in each space3d.py --colors mode (raw, muted, space, mono), side by side:
the whole sky as a panorama, and the fleet (fleet_shot.gd --look) in front of each seed's most colourful nebula.
Usage: nebula_test.py OUT_DIR --pack PACK [--seeds a,b,...] [--modes raw,muted,space,mono] [--res 1024] [--ships ...]
Makes in OUT_DIR: sky/<seed>_<mode>/ (space3d.py), proj/ (a `shipkit.py bench` project), shots/<seed>_<mode>_0.png,
panoramas.png and fleet.png (rows: seeds; columns: modes) and colors.json (per seed and mode the nebulae's and the
sun's colours as HSV, and the look direction).
Needs GODOT (Godot 4; default `godot`), numpy and PIL, and on Linux with no display xvfb-run."""
import argparse, colorsys, json, os
import numpy as np
from PIL import Image
from fleet_test import HERE, run, project, shot, sheet

SEEDS = "shipkit-1,shipkit-test,shipkit-4,shipkit-6,shipkit-10,shipkit-11"
MODES = "raw,muted,space,mono"

def directions(w, h):
    """unit directions (Godot world axes) of an equirectangular w x h picture: longitude 0 = -Z (front), +90 = +X"""
    lon = (np.arange(w) + 0.5) / w * 2 * np.pi - np.pi
    lat = np.pi / 2 - (np.arange(h) + 0.5) / h * np.pi
    lon, lat = np.meshgrid(lon, lat)
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), -np.cos(lat) * np.cos(lon)], -1)

def panorama(sky, w=640):
    """the six faces of SKY as one equirectangular picture, w x w/2 (nearest sample)"""
    p = json.load(open(os.path.join(sky, "params.json")))
    d = directions(w, w // 2)
    out = np.zeros(d.shape, np.uint8)
    best = np.full(d.shape[:2], -2.0)
    for name, (X, Y, T) in p["faces"].items():
        X, Y, T = (np.array(v) for v in (X, Y, T))
        z = d @ T
        mine = z > best
        best = np.where(mine, z, best)
        img = np.asarray(Image.open(os.path.join(sky, name + ".png")).convert("RGB"))
        res = img.shape[0]
        zz = np.maximum(z, 1e-6)
        px = np.clip((((d @ X) / zz + 1) / 2 * res).astype(int), 0, res - 1)
        py = np.clip((((1 - (d @ Y) / zz)) / 2 * res).astype(int), 0, res - 1)
        out[mine] = img[py[mine], px[mine]]
    return out

def most_colourful(pano, sun):
    """the direction of the most colourful patch of a panorama (chroma blurred over ~20 deg), at least 35 deg from the
    sun and not steeper than 20 deg up or down (the fleet is seen from the side)"""
    h, w = pano.shape[:2]
    c = pano.max(-1).astype(float) - pano.min(-1)
    k = w // 36
    c = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((w // k, h // k), Image.BOX), float)
    d = directions(w // k, h // k)
    if sun:
        c[d @ np.array(sun) > np.cos(np.radians(35))] = 0
    c[np.abs(d[..., 1]) > np.sin(np.radians(20))] = 0
    i = np.unravel_index(np.argmax(c), c.shape)
    return d[i].tolist()

def hsv(rgb):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return [round(h * 360), round(s, 2), round(v, 2)]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out"); ap.add_argument("--pack", required=True)
    ap.add_argument("--seeds", default=SEEDS); ap.add_argument("--modes", default=MODES)
    ap.add_argument("--res", type=int, default=1024); ap.add_argument("--ships", default="")
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(os.path.join(out, "shots"), exist_ok=True)
    seeds = [s for s in a.seeds.split(",") if s]; modes = [m for m in a.modes.split(",") if m]
    panos, info = {}, {}
    for seed in seeds:
        for mode in modes:
            sky = os.path.join(out, "sky", f"{seed}_{mode}")
            run(os.path.join(HERE, "space3d.py"), seed, sky, str(a.res), "--colors", mode)
            panos[seed, mode] = panorama(sky)
            Image.fromarray(panos[seed, mode]).save(os.path.join(out, "shots", f"{seed}_{mode}_pano.png"))
            p = json.load(open(os.path.join(sky, "params.json")))
            info.setdefault(seed, {})[mode] = {"nebulae": [hsv(n["color"]) for n in p["nebulae"]],
                                                "sun": hsv(p["sun"]["color"]) if p.get("sun") else None}
        p = json.load(open(os.path.join(out, "sky", f"{seed}_{modes[0]}", "params.json")))
        info[seed]["look"] = most_colourful(panos[seed, modes[0]], (p.get("sun") or {}).get("pos"))
    sheet(seeds, modes, lambda i, j: os.path.join(out, "shots", f"{seeds[i]}_{modes[j]}_pano.png"),
          os.path.join(out, "panoramas.png"), size=(640, 320))
    proj = project(out, a.pack, ("fleet.gd", "fleet_shot.gd", "skybox_faces.gdshader"))
    for seed in seeds:
        look = ",".join("%.4f" % x for x in info[seed]["look"])
        for mode in modes:
            args = [os.path.join(out, "sky", f"{seed}_{mode}"), "res://backdrop/skybox_faces.gdshader",
                    os.path.join(out, "shots", f"{seed}_{mode}"), "--look=" + look]
            if a.ships: args.append("--ships=" + a.ships)
            shot(proj, "fleet_shot.gd", args, "FLEET_SHOT")
    sheet(seeds, modes, lambda i, j: os.path.join(out, "shots", f"{seeds[i]}_{modes[j]}_0.png"), os.path.join(out, "fleet.png"))
    json.dump(info, open(os.path.join(out, "colors.json"), "w"), indent=1)
    for seed in seeds:
        print(seed, {m: info[seed][m] for m in modes})
    print("sheets:", os.path.join(out, "panoramas.png"), os.path.join(out, "fleet.png"))

if __name__ == "__main__":
    main()
