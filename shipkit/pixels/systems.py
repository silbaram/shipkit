"""Edit a 2D system independently of the Shipkit 3D sky."""
import json
import shutil
import sys
from pathlib import Path

import credits

from .engine import PROJECT, asset_name, output_folder, notice
from .spec import CATALOG, read
from . import orbits
from .scenes import write_bundle, GD_SCRIPT
from .output import destination, staged_output

from studio_i18n import tr


SYS_FILE = "system.json"


def _load(folder):
    data = json.loads(destination(folder, Path(SYS_FILE)).read_text(encoding='utf-8-sig'))
    orbits.check_tree(data)
    return data


def _body_files(body):
    name, spec = body['name'], body['spec']
    base = Path(name)
    files = {base / (name + suffix) for suffix in ('.tscn', '.json', '.spec.json')}
    sizes = spec.get('pixels')
    stems = [f'{name}_{px}' for px in sizes] if isinstance(sizes, list) else [name]
    for stem in stems:
        files.add(base / (stem + '.png'))
        if spec.get('normal_map'):
            files.add(base / (stem + '_normal.png'))
    return files


def load(folder):
    return _load(output_folder(folder))


def check_target(folder, previous):
    if previous is None:
        for name in (SYS_FILE, 'system.tscn', GD_SCRIPT, 'orbit.gd', 'planet_lit.gdshader'):
            if destination(folder, Path(name)).exists():
                raise ValueError('system already exists, choose a separate directory')
    elif _load(folder) != previous:
        raise ValueError(tr('The system changed on disk. Reopen its folder.'))


def check_outputs(folder, old, body, source):
    obsolete = _body_files(old) if old else set()
    reuse_source = False
    if old:
        name = old['name']
        saved = destination(folder, Path(name) / (name + '.spec.json'))
        reuse_source = bool(source and Path(source).resolve() == saved)
        expected = body['spec'] if reuse_source else old['spec']
        if not saved.is_file() or json.loads(saved.read_text('utf-8-sig')) != expected:
            raise ValueError(f'missing or edited spec: {saved}')
    if body:
        for rel in _body_files(body) - obsolete:
            if destination(folder, rel).exists():
                raise ValueError(f'output already exists: {rel}')
    if reuse_source:
        obsolete.remove(saved.relative_to(folder))
    return obsolete, reuse_source


def publish(folder, data, old, body, source, *, before, prepared=None, reuse=False):
    obsolete, reuse_source = check_outputs(folder, old, body, source)
    if reuse:
        obsolete.clear()
    with staged_output(folder, remove=obsolete, protect=[source] if source else []) as stage:
        credits.write(stage, credits.parts('system'), existing=folder)
        if body and not reuse:
            name = body['name']
            target = stage / name
            target.mkdir()
            if not reuse_source:
                (target / (name + '.spec.json')).write_text(
                    json.dumps(body['spec'], ensure_ascii=False, indent=2), encoding='utf8')
            if prepared is None:
                write_bundle(body['spec'], target, name, shared_script=True)
            else:
                for rel in _body_files(body):
                    if rel.name != name + '.spec.json':
                        destination(prepared, Path(rel.name)).replace(target / rel.name)
        if not reuse:
            notice(stage)
            for script in (GD_SCRIPT, 'orbit.gd', 'planet_lit.gdshader'):
                shutil.copy(PROJECT / 'tools/godot' / script, stage)
        (stage / SYS_FILE).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
        _sys_write_scene(stage, data)
        # A CLI render may take minutes. Recheck the snapshot and paths before
        # staged_output can replace anything another editor saved in the meantime.
        check_target(folder, before)
        if body and prepared is None and not reuse:
            check_outputs(folder, old, body, source)
    if old and not body:
        target = folder / old['name']
        if not any(target.iterdir()):
            target.rmdir()


def system(a):
    folder = output_folder(a.folder)
    before = old = body = None
    if a.op == 'new':
        check_target(folder, None)
        name = asset_name(a.name or Path(a.spec).stem.removesuffix('.spec'))
        data = orbits.create(name, read(a.spec))
        body = data['centre']
    else:
        before = data = _load(folder)
        centre, bodies = data['centre'], data['bodies']
        if a.op == 'show':
            print(f"{centre['name']}: {centre['spec']['type']} (centre)")
            for b in bodies:
                print(f"{b['name']}: {b['spec']['type']} around {b['around']}, "
                      f"{b['orbit']} px, {b['period']} s")
            return 0
        old = next((b for b in bodies if b['name'] == a.name), None)
        if a.op == 'remove':
            data = orbits.remove(data, a.name)
        else:
            data = orbits.put(data, a.name, read(a.spec), a.orbit, around=a.around,
                              period=a.period, phase=a.phase, diameter=a.diameter)
            body = next(b for b in data['bodies'] if b['name'] == a.name)
            for first, second, gap in orbits.overlaps(data):
                if a.name in (first, second):
                    print(f"warning: overlapping orbit, allow about {gap:g} px ({first}, {second})",
                          file=sys.stderr)
    publish(folder, data, old, body, getattr(a, 'spec', None), before=before)
    print(folder / 'system.tscn')
    return 0


def _star_light_colour(spec):
    cols = spec.get("colors") or CATALOG[spec["type"]]["default_colors"]
    hx = cols[2] if spec["type"] == "Star" else cols[0]
    r, g, b = (int(hx.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return [round(0.5 + 0.5 * x, 3) for x in (r, g, b)]  # half way to white


def _sys_write_scene(d, sysd):
    c = sysd["centre"]
    reach = max([b["orbit"] for b in sysd["bodies"] if b["around"] == c["name"]] + [100.0])
    lc = _star_light_colour(c["spec"])
    ext = ['[ext_resource type="Script" path="orbit.gd" id="orbit"]',
           '[ext_resource type="Shader" path="planet_lit.gdshader" id="lit"]',
           f'[ext_resource type="PackedScene" path="{c["name"]}/{c["name"]}.tscn" id="b_{c["name"]}"]']
    for b in sysd["bodies"]:
        ext.append(f'[ext_resource type="PackedScene" path="{b["name"]}/{b["name"]}.tscn" id="b_{b["name"]}"]')
    sub = ['[sub_resource type="Gradient" id="falloff"]',
           'offsets = PackedFloat32Array(0, 0.75, 1)',
           'colors = PackedColorArray(1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0)', "",
           '[sub_resource type="GradientTexture2D" id="light_tex"]',
           'gradient = SubResource("falloff")', 'width = 256', 'height = 256',
           'fill = 1', 'fill_from = Vector2(0.5, 0.5)', 'fill_to = Vector2(1, 0.5)', "",
           '[sub_resource type="CanvasItemMaterial" id="unshaded"]', 'light_mode = 1', "",
           '[sub_resource type="ShaderMaterial" id="night_side"]', 'shader = ExtResource("lit")',
           'shader_parameter/ambient = Color(0.16, 0.16, 0.22, 1)', ""]
    # the star light only reaches this system's bodies (light mask 2), and each body
    # darkens its own night side, so nothing else in the game changes
    nodes = ['[node name="SolarSystem" type="Node2D"]', "",
             '[node name="Center" type="Node2D" parent="."]', "",
             f'[node name="{c["name"]}" parent="Center" instance=ExtResource("b_{c["name"]}")]',
             'material = SubResource("unshaded")', 'z_index = 0', "",
             '[node name="StarLight" type="PointLight2D" parent="Center"]',
             f'color = Color({lc[0]}, {lc[1]}, {lc[2]}, 1)', 'energy = 1.4',
             'texture = SubResource("light_tex")', f'texture_scale = {round(reach * 1.6 / 128.0, 2)}',
             'height = 30.0', 'range_item_cull_mask = 2', ""]
    path = {c["name"]: "Center"}
    for b in orbits.ordered(sysd):
        if b is c:
            continue
        parent = path[b["around"]]
        nodes += [f'[node name="Orbit_{b["name"]}" type="Node2D" parent="{parent}"]',
                  'script = ExtResource("orbit")', f'radius = {float(b["orbit"])}',
                  f'period = {float(b["period"])}', f'phase_degrees = {float(b["phase"])}', "",
                  f'[node name="{b["name"]}" parent="{parent}/Orbit_{b["name"]}" instance=ExtResource("b_{b["name"]}")]',
                  'light_mask = 2', 'material = SubResource("night_side")']
        if b.get("diameter"):
            nodes.append(f'diameter = {float(b["diameter"])}')
        nodes.append("")
        path[b["name"]] = f'{parent}/Orbit_{b["name"]}'
    text = "\n".join([f'[gd_scene load_steps={len(ext) + 6} format=3]', "", *ext, "", *sub, *nodes])
    (d / 'system.tscn').write_text(text, encoding='utf8')
