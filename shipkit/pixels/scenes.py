"""Portable Sprite2D bundles and real-time shader scenes."""
import json
import math
import shutil
from pathlib import Path

import credits

from .engine import PROJECT, asset_name, output_folder, notice, report_stage
from .render import sheet_path, write_sheets
from .output import check_scene, staged_output
from .spec import read

from studio_i18n import tr


GD_SCRIPT = "planet_sprite.gd"


def bundle(spec_path, out_dir, name=None):
    name = asset_name(name or Path(spec_path).stem.removesuffix('.spec'))
    out = output_folder(out_dir)
    spec = read(spec_path)
    sheet_path(spec_path, out / (name + '.png'))
    check_scene(out, name, GD_SCRIPT)
    with staged_output(out, protect=[spec_path]) as stage:
        write_bundle(spec, stage, name)
        credits.write(stage, credits.parts('bundle'), existing=out)
        products = sorted(p.name for p in stage.iterdir() if p.suffix in ('.png', '.json'))
    for product in products:
        print(out / product)
    print(out / (name + '.tscn'))
    return 0


def write_bundle(spec, out, name, *, shared_script=False):
    meta = write_sheets(spec, out / (name + '.png'))
    report_stage(tr('Writing scene'))
    if shared_script:
        script_path = '../' + GD_SCRIPT
    else:
        shutil.copy(PROJECT / 'tools/godot' / GD_SCRIPT, out)
        notice(out)
        script_path = GD_SCRIPT
    scene = out / (name + '.tscn')
    scene.write_text(_tscn(meta, name, script_path), encoding='utf8')


def _tscn(meta, name, script_path=GD_SCRIPT):
    # paths are relative to the .tscn, so the folder can go anywhere in a project
    ext, n = [f'[ext_resource type="Script" path="{script_path}" id="script"]'], 0
    sheets, normals = [], []
    for s in meta["sizes"]:
        n += 1
        ext.append(f'[ext_resource type="Texture2D" path="{s["image"]}" id="sheet{n}"]')
        sheets.append(f'ExtResource("sheet{n}")')
        if s["normal_map"]:
            ext.append(f'[ext_resource type="Texture2D" path="{s["normal_map"]}" id="normal{n}"]')
            normals.append(f'ExtResource("normal{n}")')
    sizes = ", ".join(str(s["pixels"]) for s in meta["sizes"])
    return "\n".join([
        f'[gd_scene load_steps={len(ext) + 1} format=3]', "", *ext, "",
        f'[node name="{name}" type="Sprite2D"]',
        'texture_filter = 1',
        'script = ExtResource("script")',
        f'sheets = Array[Texture2D]([{", ".join(sheets)}])',
        f'normal_maps = Array[Texture2D]([{", ".join(normals)}])',
        f'sizes = PackedInt32Array({sizes})',
        f'relative_scale = {meta["relative_scale"]}',
        f'frames = {meta["frames"]}',
        f'columns = {meta["columns"]}',
        f'fps = {meta["fps"]}',
        f'diameter = {float(meta["sizes"][0]["pixels"])}', ""])


LIVE_SCRIPT = "planet_live.gd"


def _gd(v):
    """A JSON value written as a Godot scene value."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(float(v)) if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, dict):
        return "{" + ", ".join(f"{json.dumps(k)}: {_gd(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_gd(x) for x in v) + "]"
    raise ValueError(v)


def backdrop(spec_path, out_dir, name=None, turn=None):
    """A planet drawn live by PixelPlanets' shaders in the game, at any size: for a
    big planet behind a battle. Writes NAME.tscn and planet_live.gd into OUT_DIR."""
    report_stage(tr('Writing live scene'))
    spec = read(spec_path, live=True)
    if turn is None:
        turn = spec.get("turn_seconds", 120.0)
    if not math.isfinite(turn):
        raise ValueError("expected a finite turn duration")
    name = asset_name(name or Path(spec_path).stem.removesuffix('.spec'))
    folder = output_folder(out_dir)
    if name.casefold() == 'system':
        raise ValueError('choose a name other than system for a live scene')
    check_scene(folder, name, LIVE_SCRIPT)
    light = spec.get("light", [0.39, 0.39])
    props = [f'planet_type = {json.dumps(spec["type"])}',
             f'planet_seed = {int(spec.get("seed", 0))}',
             f'extended_seed = {_gd(spec.get("extended_seed", False))}',
             f'pixels = {int(spec.get("pixels", 100))}',
             f'light = Vector2({float(light[0])}, {float(light[1])})',
             f'tilt = {float(spec.get("rotation", 0.0))}',
             f'dither = {_gd(bool(spec.get("dither", True)))}',
             f'turn_seconds = {float(turn)}']
    if spec.get("colors"):
        vals = []
        for h in spec["colors"]:
            vals += [round(int(h.lstrip("#")[i:i + 2], 16) / 255.0, 6) for i in (0, 2, 4)] + [1]
        props.append(f'colors = PackedColorArray({", ".join(str(v) for v in vals)})')
    if spec.get("extra"):
        props.append(f'extra = {_gd(spec["extra"])}')
    if spec.get("layers"):
        props.append(f'layers = {_gd(spec["layers"])}')
    text = "\n".join(['[gd_scene load_steps=2 format=3]', "",
                      f'[ext_resource type="Script" path="{LIVE_SCRIPT}" id="script"]', "",
                      f'[node name="{name}" type="Node2D"]', 'script = ExtResource("script")',
                      *props, ""])
    with staged_output(folder, protect=[spec_path]) as stage:
        credits.write(stage, credits.parts('backdrop'), existing=folder)
        notice(stage)
        shutil.copy(PROJECT / 'tools/godot' / LIVE_SCRIPT, stage)
        shutil.copytree(PROJECT / 'Planets', stage / 'Planets',
                        ignore=shutil.ignore_patterns('*.uid', '.godot'))
        (stage / (name + ".tscn")).write_text(text, encoding="utf8")
    print(folder / (name + ".tscn"))
    return 0
