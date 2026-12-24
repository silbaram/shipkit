"""Backdrop trial: one seed's sky, in three looks, behind a small fleet of shipkit ships imported the way a game imports
them (the shipkit add-on), as one sheet of screenshots.
Usage: fleet_test.py SEED OUT_DIR --pack PACK [--res 1024] [--planets | --pp PP_DIR] [--ships a,b,...]
  PACK: a built game pack (e.g. out/game).
  --planets: render the sprites of examples/pixel_planets with the bundled PixelPlanets renderer into
  OUT_DIR/pp: a planet pixel as big as a pixel-sky pixel, the star in the sun's hue, the giant and the galaxy in the
  hues of the two brightest nebulae (saturation x .85); under a sky not made with --colors raw every body but the star is
  calmed (calm(): its most colourful colour at chroma CALM_CHROMA .28). --pp PP_DIR: sprites made elsewhere (star,
  giant(+_normal), moon(+_normal), galaxy).
Makes in OUT_DIR: sky/ (smooth), sky_px/ (pixel), with planets sky_nosun/ and sky_px_nosun/ (the sun left to the Star
sprite), proj/ (a `shipkit.py bench` project, Compatibility renderer, with fleet_shot.gd and the sky shaders in
proj/backdrop/), shots/<look>_<view>.png, sheet.png (rows: looks; columns: toward the sun, sun behind, side) and
draws.json (draw calls with a black background, the sky, the sky + planets).
Needs GODOT (Godot 4; default `godot`), numpy and PIL, and on Linux with no display xvfb-run."""
import argparse, colorsys, json, os, shutil, signal, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
VIEWS = ["toward the sun", "sun behind", "side"]
PLANETS = {"star": 9, "galaxy": 20, "giant": 18, "moon": 4.5}     # body size in degrees (rings, corona aside)

def godot(args, display=True, timeout=900):
    """run Godot; stdout. A script error in a SceneTree script stops its coroutine and Godot runs on, never quitting:
    after TIMEOUT seconds it is killed (with xvfb-run and its X server: a process group of their own)"""
    cmd = [os.environ.get("GODOT", "godot")] + args
    if display and sys.platform.startswith("linux") and not os.environ.get("DISPLAY") \
            and not os.environ.get("WAYLAND_DISPLAY") and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a", "-s", "-screen 0 1280x720x24"] + cmd
    options = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        options.update(startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
        if display:
            cmd[1:1] = ["--windowed", "--position", "-32000,-32000"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf8",
                         errors="replace", start_new_session=True, **options)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            p.kill()
        else:
            os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        sys.exit(f"godot gave no result in {timeout} s (a script error?): {' '.join(args)}\n{(err or out)[-2000:]}")
    if p.returncode:
        sys.exit(f"godot failed ({p.returncode}): {' '.join(args)}\n{err[-2000:]}")
    return out

def run(*args):
    subprocess.run([sys.executable, *args], check=True)

def project(out, pack, files):
    """OUT/proj: a `shipkit.py bench` project (Compatibility) with the pack's ships imported by the shipkit add-on,
    and these files of this folder in proj/backdrop/"""
    proj = os.path.join(out, "proj")
    run(os.path.join(KIT, "shipkit.py"), "bench", "--pack", os.path.abspath(pack), "--out", proj, "--renderer", "gl_compatibility")
    os.makedirs(os.path.join(proj, "backdrop"), exist_ok=True)
    for f in files:
        shutil.copy2(os.path.join(HERE, f), os.path.join(proj, "backdrop", f))
    godot(["--headless", "--import", "--path", proj], display=False)
    return proj

def shot(proj, script, args, tag):
    """run res://backdrop/SCRIPT in the project; the JSON it printed after TAG"""
    log = godot(["--rendering-driver", "opengl3", "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy",
                 "--path", proj, "-s", f"res://backdrop/{script}", "--"] + args, timeout=300)
    line = [l for l in log.splitlines() if l.startswith(tag + " ")]
    if not line: sys.exit(f"{script} printed no result for {args}:\n{log[-2000:]}")
    return json.loads(line[-1][len(tag) + 1:])

def sheet(rows, cols, image, path, size=(640, 360)):
    """a sheet of tiles of SIZE: image(i, j) for row i, column j, labelled 'row: column'"""
    (w, h), pad, lab = size, 6, 30
    out = Image.new("RGB", (len(cols) * (w + pad) + pad, len(rows) * (h + lab + pad) + pad), "white")
    try: font = ImageFont.load_default(size=20)
    except TypeError: font = ImageFont.load_default()
    d = ImageDraw.Draw(out)
    for i, row in enumerate(rows):
        for j, col in enumerate(cols):
            im = Image.open(image(i, j)).convert("RGB").resize((w, h), Image.LANCZOS)
            x, y = pad + j * (w + pad), pad + i * (h + lab + pad)
            out.paste(im, (x, y + lab)); d.text((x + 4, y + 4), f"{row}: {col}", fill="black", font=font)
    out.save(path)

def tint(hexcol, rgb, sat=0.85):
    """hexcol in the hue of rgb (0-1), keeping its lightness, saturation x sat"""
    _, l, s = colorsys.rgb_to_hls(*(int(hexcol.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(colorsys.rgb_to_hls(*rgb)[0], l, s * sat))

CALM_CHROMA = 0.28   # highest planet chroma (RGB max - min) under a calm sky: colour left, no louder than the nebulae

def calm(colors, chroma=CALM_CHROMA):
    """a palette with its most colourful colour brought down to CHROMA (max - min of RGB), the others by the same factor
    (HLS saturation x f; at a fixed lightness chroma goes with it, so their order and the lightness stay): planets for
    the calmer nebula colours (space3d.py --colors other than raw). Measured as chroma, not HLS saturation: a near-white
    cloud reads s .83 with almost no colour (chroma .07), and taking it as the most saturated greyed a terran planet's
    land and sea (chroma .34 -> .14: 'a dead planet')"""
    rgb = [tuple(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)) for c in colors]
    top = max((max(c) - min(c) for c in rgb), default=0)
    f = min(1.0, chroma / top) if top else 1.0
    hls = [colorsys.rgb_to_hls(*c) for c in rgb]
    return ["#%02x%02x%02x" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s * f)) for h, l, s in hls]

def make_planets(out, sky, sky_px):
    """PixelPlanets sprites for this sky (see --planets) in OUT/pp"""
    tool = os.path.join(HERE, "..", "shipkit.py")
    p = json.load(open(os.path.join(sky, "params.json")))
    px_deg = Image.open(os.path.join(sky_px, "front.png")).width / 90
    neb = sorted(p.get("nebulae") or [], key=lambda n: -n["intensity"] * max(n["color"]))
    hue = {"star": (p.get("sun") or {}).get("color"), "giant": neb[0]["color"] if neb else None,
           "galaxy": neb[1]["color"] if len(neb) > 1 else None}
    dst = os.path.join(out, "pp"); os.makedirs(dst, exist_ok=True)
    for name, deg in PLANETS.items():
        spec = json.load(open(os.path.join(HERE, "examples", "pixel_planets", name + ".json")))
        spec["pixels"] = max(16, round(deg * px_deg))
        if hue.get(name):
            spec["colors"] = [tint(c, hue[name]) for c in spec.get("colors", [])]
        if name != "star" and spec.get("colors") and p.get("colors", "raw") != "raw":
            spec["colors"] = calm(spec["colors"])
        path = os.path.join(dst, name + ".spec.json"); json.dump(spec, open(path, "w"))
        subprocess.run([sys.executable, tool, "pixel", "render", path, os.path.join(dst, name + ".png")], check=True,
                       stdout=subprocess.DEVNULL)
    return dst

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seed"); ap.add_argument("out")
    ap.add_argument("--pack", required=True); ap.add_argument("--res", type=int, default=1024)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--planets", action="store_true"); g.add_argument("--pp", default="")
    ap.add_argument("--ships", default="")
    a = ap.parse_args()
    out = os.path.abspath(a.out); os.makedirs(os.path.join(out, "shots"), exist_ok=True)
    # skies: smooth, pixel; with planets also both without the sun (the Star sprite stands there)
    run(os.path.join(HERE, "space3d.py"), a.seed, os.path.join(out, "sky"), str(a.res))
    run(os.path.join(HERE, "pixelate_sky.py"), os.path.join(out, "sky"), os.path.join(out, "sky_px"))
    looks = [("smooth", "sky", "skybox_faces", False), ("pixel", "sky_px", "skybox_faces_px", False)]
    pp = make_planets(out, os.path.join(out, "sky"), os.path.join(out, "sky_px")) if a.planets else a.pp and os.path.abspath(a.pp)
    if pp:
        run(os.path.join(HERE, "space3d.py"), a.seed, os.path.join(out, "sky_nosun"), str(a.res), "--hide-sun")
        run(os.path.join(HERE, "pixelate_sky.py"), os.path.join(out, "sky_nosun"), os.path.join(out, "sky_px_nosun"))
        looks.append(("pixel + planets", "sky_px_nosun", "skybox_faces_px", True))
    # the project: ships imported by the shipkit add-on, plus this folder's scene scripts and shaders
    proj = project(out, a.pack, ("fleet.gd", "fleet_shot.gd", "skybox_faces.gdshader", "skybox_faces_px.gdshader"))
    draws = {}
    for name, sky, shader, planets in looks:
        args = [os.path.join(out, sky), f"res://backdrop/{shader}.gdshader", os.path.join(out, "shots", name.replace(" + ", "_"))]
        if planets: args.append(pp)
        if a.ships: args.append("--ships=" + a.ships)
        draws[name] = shot(proj, "fleet_shot.gd", args, "FLEET_SHOT")
    json.dump({"seed": a.seed, "res": a.res, **draws}, open(os.path.join(out, "draws.json"), "w"), indent=1)
    # the sheet: a row per look, a column per view
    sheet([l[0] for l in looks], VIEWS, lambda i, j: os.path.join(out, "shots", f"{looks[i][0].replace(' + ', '_')}_{j}.png"),
          os.path.join(out, "sheet.png"))
    for name, r in draws.items():
        print(name, {k: int(v["draws"]) for k, v in r["draws"].items()}, "draw calls")
    print(f"sheet: {os.path.join(out, 'sheet.png')}")

if __name__ == "__main__":
    main()
