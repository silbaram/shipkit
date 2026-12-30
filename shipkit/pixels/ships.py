"""Bake orthographic GLBs with one palette for all headings."""
import json
import os
from pathlib import Path
import tempfile

import credits
from ship_projections import PROJECTIONS
from .output import check_scene, staged_output, destination
from .stack_source import input_files, read_model, signature
from .engine import PROJECT, asset_name, output_folder, notice, run_script, require_images, report_stage

from studio_i18n import tr

OBLIQUE_SQUASH = PROJECTIONS['oblique'].squash


def shrink(tmp, info, n_colors, outline):
    """Big renders -> one pixel per metres_per_pixel. Returns colour, normal and glow
    frames as uint8 RGBA arrays."""
    import numpy as np
    from PIL import Image
    ss, cell, dirs = info["supersample"], info["cell"], info["directions"]

    def load(look, i):
        a = np.asarray(Image.open(os.path.join(tmp, f"{look}_{i}.png")).convert("RGBA")).astype(np.float32) / 255
        return a.reshape(cell, ss, cell, ss, 4)

    cols, norms, glows, insides = [], [], [], []
    for i in range(dirs):
        c, n, g = load("color", i), load("normal", i), load("glow", i)
        a = c[..., 3]
        cover = a.mean(axis=(1, 3))
        w = a.sum(axis=(1, 3))[..., None] + 1e-9
        rgb = (c[..., :3] * a[..., None]).sum(axis=(1, 3)) / w
        nv = ((n[..., :3] * 2 - 1) * a[..., None]).sum(axis=(1, 3))
        # Opposite subpixel normals can cancel at a thin edge. A neutral
        # camera-facing normal is stable under lighting, unlike a zero vector.
        magnitude = np.linalg.norm(nv, axis=-1, keepdims=True)
        neutral = magnitude[..., 0] <= w[..., 0] * (3**.5 / 255)
        nv /= np.maximum(magnitude, 1e-9)
        nv[neutral] = (0, 0, 1)
        # Small lights can occupy only a few subpixels in a fighter-sized cell.
        coverage = (g[..., 0] * a).sum(axis=(1, 3)) / w[..., 0]
        glow = coverage > 0.12
        inside = cover >= 0.4
        # a lit part keeps its glow colour even if the hull around it outvotes it
        grgb = (c[..., :3] * (g[..., :1] * a[..., None])).sum(axis=(1, 3)) / ((g[..., 0] * a).sum(axis=(1, 3))[..., None] + 1e-9)
        rgb = np.where(glow[..., None], grgb, rgb)
        cols.append(rgb), norms.append(nv), glows.append(glow & inside), insides.append(inside)

    # one palette for every heading, so the ship's colours don't flicker as it turns
    stack = np.concatenate([c[m] for c, m in zip(cols, insides)])
    if len(stack) == 0:
        return None
    # Retain dark corsair panels and rare accent colours in a small shared palette.
    # Change colour only. Socket coordinates, normals and light masks stay geometric.
    def lift(rgb):
        return np.power(rgb, 0.76)

    stack = lift(stack)
    accents = stack[np.ptp(stack, axis=1) > 0.15]
    if len(accents):
        repeats = min(8, len(stack) // (5 * len(accents)))
        stack = np.concatenate((stack, np.tile(accents, (repeats, 1))))
    # Reserve some palette weight for lights too small for median cut to notice.
    lamps = np.concatenate([c[m] for c, m in zip(cols, glows)])
    if len(lamps):
        repeats = min(256, len(stack) // (10 * len(lamps)))
        stack = np.concatenate((stack, np.tile(lift(lamps), (repeats, 1))))
    strip = Image.fromarray((stack[None] * 255).round().astype(np.uint8))
    pal_img = strip.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = np.array(pal_img.getpalette()[:3 * n_colors]).reshape(-1, 3)
    used = np.flatnonzero(np.bincount(np.asarray(pal_img).ravel()))
    palette = palette[used]
    dark = palette[np.argmin(palette.sum(axis=1))] * 0.45

    out_c, out_n, out_g = [], [], []
    for rgb, nv, glow, inside in zip(cols, norms, glows, insides):
        # Transparent padding can occupy most of a long ship's square cell.
        px = lift(rgb[inside]) * 255
        # Avoid allocating an entire large frame times 64 candidate colours.
        idx = np.empty(len(px), dtype=np.intp)
        for start in range(0, len(px), 16384):
            block = px[start:start + 16384]
            distance = ((block[:, None, :] - palette[None]) ** 2).sum(-1)
            idx[start:start + len(block)] = np.argmin(distance, axis=1)
        ci = np.zeros((cell, cell, 4), np.uint8)
        ci[inside, :3] = palette[idx]
        ci[..., 3] = inside * 255
        ni = np.zeros((cell, cell, 4), np.uint8)
        ni[..., :3] = ((nv * 0.5 + 0.5) * 255).round().astype(np.uint8)
        ni[..., 3] = inside * 255
        if outline:
            p = np.pad(inside, 1)
            ring = ~inside & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
            ci[ring, :3] = dark.round().astype(np.uint8)
            ci[ring, 3] = 255
            ni[ring] = (128, 128, 255, 255)
        gi = np.zeros((cell, cell, 4), np.uint8)
        gi[glow] = (255, 255, 255, 255)
        out_c.append(ci), out_n.append(ni), out_g.append(gi)
    return out_c, out_n, out_g, len(palette)


def sheet(frames, columns):
    import numpy as np
    from PIL import Image
    cell = frames[0].shape[0]
    rows = -(-len(frames) // columns)
    s = np.zeros((rows * cell, columns * cell, 4), np.uint8)
    for i, f in enumerate(frames):
        s[(i // columns) * cell:(i // columns + 1) * cell, (i % columns) * cell:(i % columns + 1) * cell] = f
    return Image.fromarray(s)


def tscn(name, meta):
    script = PROJECTIONS[meta.get('projection', 'top')].script
    return "\n".join([
        '[gd_scene load_steps=6 format=3]', "",
        f'[ext_resource type="Script" path="{script}" id="script"]',
        '[ext_resource type="Shader" path="ship_lit.gdshader" id="shader"]',
        f'[ext_resource type="Texture2D" path="{meta["image"]}" id="sheet"]',
        f'[ext_resource type="Texture2D" path="{meta["normal_map"]}" id="normal"]',
        f'[ext_resource type="Texture2D" path="{meta["glow_map"]}" id="glow"]', "",
        '[sub_resource type="ShaderMaterial" id="lit"]', 'shader = ExtResource("shader")',
        'shader_parameter/glow_map = ExtResource("glow")', "",
        f'[node name="{name}" type="Sprite2D"]',
        'texture_filter = 1', 'material = SubResource("lit")', 'script = ExtResource("script")',
        'sheet = ExtResource("sheet")', 'normal_map = ExtResource("normal")',
        f'directions = {meta["directions"]}', f'columns = {meta["columns"]}',
        *([f'azimuth_deg = {meta["azimuth_deg"]}'] if 'azimuth_deg' in meta else []), ""])


def validate_scale(directions, mpp):
    try:
        valid = type(directions) in (str, int) and 1 <= int(directions) <= 64
    except (TypeError, ValueError, OverflowError):
        valid = False
    if not valid:
        raise ValueError(tr('Enter an integer from 1 to 64 for directions (--directions).'))
    try:
        valid = type(mpp) in (str, int, float) and 0.01 <= float(mpp) <= 10
    except (TypeError, ValueError, OverflowError):
        valid = False
    if not valid:
        raise ValueError(tr('Enter 0.01 to 10 m per pixel (--mpp).'))


def ships(a):
    preset = PROJECTIONS[a.projection]
    if a.directions is None:
        a.directions = preset.directions
    if not 1 <= a.supersample <= 16:
        raise ValueError("--supersample must be 1..16")
    validate_scale(a.directions, a.mpp)
    if not (2 <= a.colors <= 64):
        raise ValueError("--colors must be 2..64")
    files = []
    for source in map(Path, a.inputs):
        files.extend(sorted(source.glob("*.glb")) if source.is_dir() else [source])
    if not files:
        raise ValueError("no .glb files given")
    names = {"ships", "fleet", "system"}
    out = output_folder(a.out)
    for file in files:
        if not file.is_file() or file.suffix.lower() != ".glb":
            raise ValueError(f"expected a GLB file: {file}")
        key = asset_name(file.stem).casefold()
        products = {key, key + "_normal", key + "_glow"}
        if products & names or out == file.resolve().parent:
            raise ValueError(f"duplicate ship or source folder: {file}")
        names.update(products)
    require_images()
    # A model may refer to another ship's future sheet path as its texture.
    # Protect the complete batch, including nested and URI-encoded paths.
    protected = {path for file in files for path in input_files(file)}
    for file in files:
        for suffix in ('.png', '_normal.png', '_glow.png'):
            target = out / (file.stem + suffix)
            if target in protected:
                raise ValueError(tr('An output name conflicts with a source texture. Choose another folder. {0}', target))
    for name in ['ships', *(file.stem for file in files)]:
        path = destination(out, Path(name + '.json'))
        if path.exists():
            previous = json.loads(path.read_text('utf-8-sig'))
            key = 'ships' if name == 'ships' else 'sockets_px'
            if not isinstance(previous, dict) or key not in previous:
                raise ValueError(f'not ship metadata, choose another output: {path}')
            if previous.get('projection', 'top') != a.projection:
                raise ValueError(tr('Use a separate output folder for each projection.'))
    for file in files:
        check_scene(out, file.stem, preset.script)
    runtime = sorted({'ship_sprite.gd', 'ship_lit.gdshader', preset.script})
    with staged_output(out, protect=protected, shared=[PROJECT / 'tools/godot' / f for f in runtime]) as stage:
        origins = _bake(a, files, stage)
        credits.write(stage, credits.parts('ships', origins), existing=out)
    return 0


def _identity(model):
    try:
        data, binary, images = read_model(model)
    except (OSError, ValueError):
        # Godot accepts image formats unavailable to the voxelizer.
        return None, credits.origin(model)
    return signature(data, binary, images), credits.document_origin(data)


def _bake(a, files, out):
    notice(out)
    index = []
    columns = min(a.directions, 8)
    preset = PROJECTIONS[a.projection]
    for glb in files:
        name = glb.stem
        source_id, origin = _identity(glb)
        report_stage(tr('Rendering ship'))
        with tempfile.TemporaryDirectory() as tmp:
            run_script("tools/ships/bake_ship.gd", glb.resolve(), tmp, a.mpp, a.directions,
                       a.supersample, preset.squash, preset.azimuth, timeout=900)
            report_stage(tr('Building sprite sheet'))
            info = json.loads((Path(tmp) / "info.json").read_text("utf8"))
            got = shrink(tmp, info, a.colors, not a.no_outline)
        if not got:
            raise ValueError(f"empty sprite sheet: {name}")
        c, n, g, used = got
        sheet(c, columns).save(os.path.join(out, name + ".png"))
        sheet(n, columns).save(os.path.join(out, name + "_normal.png"))
        sheet(g, columns).save(os.path.join(out, name + "_glow.png"))
        cell = info["cell"]
        sockets = {k: [round(v[0] / a.mpp, 2), round(v[1] / a.mpp, 2)] for k, v in info["sockets_m"].items()}
        meta = {"name": name, "image": name + ".png", "normal_map": name + "_normal.png",
                "glow_map": name + "_glow.png", "cell": cell, "directions": a.directions,
                "columns": columns, "rows": -(-a.directions // columns),
                "metres_per_pixel": a.mpp, "colors": used, "reach_px": round(info["reach_m"] / a.mpp, 1),
                "sockets_px": sockets, "length_px": round(info["size_m"][0] / a.mpp, 1),
                "width_px": round(info["size_m"][1] / a.mpp, 1),
                "note": "frame i faces i*360/directions degrees clockwise from screen right; the sprite "
                        "turns about the ship's middle seen from above; sockets_px are at heading 0 "
                        "from that middle (x forward, y down)"}
        if a.projection != 'top':
            frames = info['sockets_by_frame_px']
            meta.update(projection=a.projection, squash=preset.squash, center_m=info['center_m'],
                        sockets_px=frames[0], sockets_by_frame_px=frames,
                        note='Clockwise from right. Use sockets_by_frame_px[frame] from the cell center.',
                        **preset.camera)
            if preset.azimuth:
                meta['note'] = ('Frame i turns +X toward +Z by i*360/directions degrees. Camera azimuth '
                                'is measured from +Z toward +X. Use sockets_by_frame_px[frame] from the cell center.')
        if _identity(glb) != (source_id, origin):
            raise ValueError(tr('The source or a texture changed during conversion. Convert again. {0}', glb))
        if source_id:
            meta['source_id'] = source_id
        meta['ship_origin'] = origin
        (out / (name + ".json")).write_text(json.dumps(meta, indent=2), encoding="utf8")
        (out / (name + ".tscn")).write_text(tscn(name, meta), encoding="utf8")
        entry = {"name": name, "cell": cell, "scene": name + ".tscn", "ship_origin": origin}
        if source_id:
            entry['source_id'] = source_id
        index.append(entry)
        print(f"{name}: {cell}x{cell} px per heading, {used} colours", flush=True)
    data = {"metres_per_pixel": a.mpp, "directions": a.directions, "ships": index}
    if a.projection != 'top':
        data.update(projection=a.projection, squash=preset.squash, **preset.camera)
    (out / "ships.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    return {row['ship_origin'] for row in index}
