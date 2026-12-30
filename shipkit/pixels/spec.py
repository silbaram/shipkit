"""PixelPlanets catalogue, palettes and validation."""
import colorsys
import json
import math
import re
import sys
from pathlib import Path

from studio_i18n import tr

CATALOG = json.loads(Path(__file__).with_name("planet_catalog.json").read_text(encoding="utf8"))
HEX = re.compile(r"^#?[0-9a-fA-F]{6}$")


def catalog(t=None):
    if t is None:
        for name, c in CATALOG.items():
            print(f"{name}: {c['n_colors']} colours, layers {', '.join(c['layers'])}")
        return 0
    if not isinstance(t, str) or t not in CATALOG:
        raise ValueError(f"unknown type: {t}")
    c = CATALOG[t]
    print(f"{t}  (colours: {c['n_colors']}, light: {'yes' if c['has_light'] else 'no'})")
    for s in c["color_slots"]:
        print(f"  colours[{s['from']}:{s['to']}]  {s['layer']}: {s['meaning']}")
    print("  default colours:", " ".join(c["default_colors"]))
    for k in c["knobs"]:
        print(f"  extra.{k['layer']}.{k['name']}  {k['min']}..{k['max']} (default {round(k['default'],3)}): {k['meaning']}")
    print("  layers you can hide:", ", ".join(c["layers"]))
    return 0


def ramp(hexcol, n, hue_shift=0.04):
    """Light -> dark shades of one colour, drifting the hue a little as it darkens,
    the way PixelPlanets' own random palettes do."""
    if not HEX.fullmatch(hexcol) or not 1 <= n <= 256 or not math.isfinite(hue_shift):
        raise ValueError("expected #rrggbb, 1..256 shades and a finite shift")
    r, g, b = (int(hexcol.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(n):
        f = i / max(1, n - 1)
        hh = (h + hue_shift * f) % 1.0
        ss = min(1.0, s * (1.0 + 0.3 * f))
        vv = max(0.08, v * (1.0 - 0.72 * f))
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append("#%02x%02x%02x" % (round(rr * 255), round(gg * 255), round(bb * 255)))
    return out


def _lum(h):
    r, g, b = (int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


MAX_SHEET_PIXELS = 2048   # a spritesheet cell; larger planets go live (backdrop)
MAX_LIVE_PIXELS = 4096
MAX_TEXTURE = 16384       # Godot's largest texture side
SAFE_TEXTURE = 8192       # what web and many phones can load


def read(path, live=False, *, allow_live=False):
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    check(data, live, allow_live=allow_live)
    return data


def check(spec, live=False, *, allow_live=False):
    errors, warnings = validate(spec, live)
    if errors and allow_live and not live:
        live_errors, live_warnings = validate(spec, True)
        if not live_errors:
            errors, warnings = live_errors, live_warnings
    for warning in warnings:
        print("warning:", warning, file=sys.stderr)
    if errors:
        raise ValueError("\n".join(errors))


def number(value):
    return type(value) in (int, float) and abs(value) <= sys.float_info.max and math.isfinite(value)


def validate(spec, live=False):
    """live=True checks a spec for `backdrop`, drawn by the shaders in the game:
    it takes one size up to MAX_LIVE_PIXELS and has no sheet to fit."""
    errors, warnings = [], []
    if not isinstance(spec, dict):
        return ["expected a planet spec object"], []
    if 'sizes' in spec:
        return [tr('Open the planet sheet from Recent. To load settings, choose the original .spec.json file.')], []
    for key in ("extra", "layers", "export"):
        if not isinstance(spec.get(key, {}), dict):
            return [f"{key} must be an object"], []
    for key in ("normal_map", "dither", "extended_seed"):
        if not isinstance(spec.get(key, False), bool):
            errors.append(f"{key} must be true or false")
    if not number(spec.get("rotation", 0)):
        errors.append("rotation must be a number")
    if not number(spec.get("turn_seconds", 120)):
        errors.append("turn_seconds must be a finite number")
    if "colors" in spec and not isinstance(spec["colors"], list):
        return ["colors must be a list"], []
    t = spec.get("type")
    if not isinstance(t, str) or t not in CATALOG:
        return [f"type must be one of: {', '.join(CATALOG)}"], []
    c = CATALOG[t]
    if type(spec.get("seed", 0)) is not int or abs(spec.get("seed", 0)) > 2**53 - 1:
        errors.append("seed must be an exact whole number in the JSON range ±(2^53 - 1)")
    elif not spec.get("extended_seed") and spec.get("seed", 0) % 1000 != spec.get("seed", 0):
        warnings.append("the base shader seed repeats every 1000; cloud cover can still differ")
    px = spec.get("pixels", 100)
    sizes = px if isinstance(px, list) else [px]
    top = MAX_LIVE_PIXELS if live else MAX_SHEET_PIXELS
    if live and isinstance(px, list):
        errors.append("a backdrop has one size: give pixels as one number, the size on screen")
    elif not sizes or not all(isinstance(x, int) and 16 <= x <= top for x in sizes):
        errors.append(f"pixels must be a whole number from 16 to {top}, or a list of them"
                      + ("" if live else f"; for a bigger planet use backdrop (up to {MAX_LIVE_PIXELS})"))
    elif len(set(sizes)) != len(sizes):
        errors.append("pixels lists a size twice")
    light = spec.get("light", [0.39, 0.39])
    if not (isinstance(light, list) and len(light) == 2 and all(number(x) and -0.5 <= x <= 1.5 for x in light)):
        errors.append("light must be [x, y], each about 0..1 (0,0 = top left)")
    cols = spec.get("colors")
    if cols is not None:
        if len(cols) != c["n_colors"]:
            errors.append(f"{t} takes exactly {c['n_colors']} colours, got {len(cols)}")
        bad = [x for x in cols if not (isinstance(x, str) and HEX.fullmatch(x))]
        if bad:
            errors.append(f"colours must be #rrggbb: {bad}")
        if not bad and len(cols) == c["n_colors"]:
            for s in c["color_slots"]:
                grp = cols[s["from"]:s["to"]]
                if len(grp) > 1 and "밝은→어두운" in s["meaning"] and _lum(grp[0]) < _lum(grp[-1]):
                    warnings.append(f"colours[{s['from']}:{s['to']}] ({s['layer']}) should go light -> dark")
    for layer, vis in spec.get("layers", {}).items():
        if layer not in c["layers"]:
            errors.append(f"unknown layer {layer}; {t} has {c['layers']}")
        elif not isinstance(vis, bool):
            errors.append(f"layers.{layer} must be true or false")
    knobs = {(k["layer"], k["name"]): k for k in c["knobs"]}
    for layer, params in spec.get("extra", {}).items():
        if layer not in c["layers"]:
            errors.append(f"extra: unknown layer {layer}")
            continue
        if not isinstance(params, dict):
            errors.append(f"extra.{layer} must be an object")
            continue
        for name, val in params.items():
            if name not in c["advanced"].get(layer, []):
                errors.append(f"extra.{layer}.{name} does not exist")
            elif not number(val):
                errors.append(f"extra.{layer}.{name} must be a number")
            elif (layer, name) in knobs:
                k = knobs[(layer, name)]
                if not k["min"] <= val <= k["max"]:
                    warnings.append(f"extra.{layer}.{name}={val} is outside the tested range {k['min']}..{k['max']}")
            else:
                warnings.append(f"extra.{layer}.{name} is an untested knob; check the picture")
    if spec.get("normal_map") and t in NO_NORMALS:
        errors.append(f"{t} glows by itself, so it gets no normal map; drop normal_map")
    if spec.get("lighting", "baked") not in ("baked", "flat"):
        errors.append('lighting must be "baked" or "flat"')
    ex = spec.get("export", {})
    if ex:
        if ex.get("margin", 0) != 0:
            errors.append("export.margin must be 0 for Godot sheets")
        f, cl = ex.get("frames", 1), ex.get("columns", 1)
        if not (type(f) is int and 1 <= f <= 256):
            errors.append("export.frames must be 1..256")
        fps = ex.get("fps", 10)
        if not (number(fps) and 0 < fps <= 60):
            errors.append("export.fps must be above 0 and at most 60")
        if not (type(cl) is int and cl >= 1):
            errors.append("export.columns must be 1 or more")
    if not live and not errors:
        f, cl = int(ex.get("frames", 1)), int(ex.get("columns", 1))
        rows = -(-f // cl)
        for x in sizes:
            cell = x * int(c["relative_scale"])
            w, h = cell * cl, cell * rows
            if max(w, h) > MAX_TEXTURE:
                fit = max(1, MAX_TEXTURE // cell)
                errors.append(f"at {x} pixels the sheet is {w}x{h}, past Godot's {MAX_TEXTURE} limit; "
                              f"a row or column holds at most {fit} frames of this size, so use at most "
                              f"{fit * fit} frames, or use backdrop to draw it live")
            elif max(w, h) > SAFE_TEXTURE:
                warnings.append(f"at {x} pixels the sheet is {w}x{h}; web and many phones load "
                                f"at most {SAFE_TEXTURE}, so use fewer frames or backdrop there")
    return errors, warnings


NO_NORMALS = {"Galaxy", "Star", "Black Hole"}  # glowing things: no surface to light
