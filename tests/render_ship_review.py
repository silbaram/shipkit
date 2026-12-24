"""Render the three default GLBs of each role in one orthographic scene."""
from pathlib import Path
import argparse
import json
import math
import sys
import bpy
from mathutils import Matrix, Vector, Euler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import rend

FACTIONS = ('vanguard', 'corsair', 'sovereign')
VIEWS = ('persp', 'top', 'side', 'bottom', 'rear')


def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.render.resolution_percentage = 100
    sc.camera = bpy.data.objects.new('Review', bpy.data.cameras.new('Review'))
    sc.collection.objects.link(sc.camera)
    sc.camera.data.type = 'ORTHO'
    sc.camera.location.z = 10
    world = bpy.data.worlds.new('Review')
    sc.world = world
    tree = world.node_tree
    bg = tree.nodes['Background']
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (0.65, 0.65, 0.65, 1)
    mix.inputs[2].default_value = (0.018, 0.026, 0.042, 1)
    tree.links.new(tree.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], mix.inputs[0])
    tree.links.new(mix.outputs[0], bg.inputs['Color'])
    return sc


def light_cell(sc, cell):
    # Deep stern views must not cast a shadow onto a neighbouring hull.
    for name, angles, energy in [('Key', (30, 30, 0), 5.5), ('Rim', (-63, -40, 0), 2.5)]:
        light = bpy.data.lights.new(name, 'SUN')
        light.energy = energy
        lamp = bpy.data.objects.new(name, light)
        sc.collection.objects.link(lamp)
        lamp.rotation_euler = tuple(map(math.radians, angles))
        lamp.light_linking.receiver_collection = cell
        lamp.light_linking.blocker_collection = cell


def project(name):
    if name in rend.INSPECTION:
        return Euler(tuple(map(math.radians, rend.INSPECTION[name]))).to_matrix().transposed()
    az, el = map(math.radians, rend.ANGLES[name])
    view = Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)))
    return (-view).to_track_quat('-Z', 'Y').to_matrix().transposed()


def load(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    ship = bpy.context.scene.objects[path.stem]
    meshes = [m for m in (ship, *ship.children_recursive)
              if m.type == 'MESH' and not m.name.endswith('-convcolonly')]
    # Keep the original turret transforms when copying the assembly.
    return [(m.data, m.matrix_world.copy(), [Vector(c) for c in m.bound_box]) for m in meshes]


def draw(pack, role, entries, dest):
    sc = make_scene()
    models = [load(pack / row['file']) for row in entries]
    # Never render collision proxies, independent LODs or FAR geometry.
    for obj in list(sc.objects):
        if obj.type == 'MESH':
            obj.hide_render = True
    y = 0
    for name in VIEWS:
        cells = []
        height = 0
        rotation = project(name).to_4x4()
        for meshes in models:
            points = [rotation @ mat @ corner for _, mat, corners in meshes for corner in corners]
            low, high = (Vector(op(axis) for axis in zip(*points)) for op in (min, max))
            scale = 0.94 / max(high.x - low.x, high.y - low.y)
            height = max(height, (high.y - low.y) * scale)
            cells.append((meshes, Matrix.Scale(scale, 4) @ Matrix.Translation(-(low+high)/2) @ rotation))
        for x, (meshes, transform) in enumerate(cells):
            cell = bpy.data.collections.new(f'{name}_{x}')
            sc.collection.children.link(cell)
            light_cell(sc, cell)
            offset = Matrix.Translation((x - 1, -y - height / 2 - 0.035, 0))
            for mesh, mat, _ in meshes:
                obj = bpy.data.objects.new(name, mesh)
                cell.objects.link(obj)
                obj.matrix_world = offset @ transform @ mat
        y += height + 0.07
    sc.camera.location.y = -y / 2
    sc.camera.data.ortho_scale = max(3, y)
    sc.render.resolution_x = 1200
    sc.render.resolution_y = math.ceil(y * 400)
    sc.render.filepath = str(dest / f'{role}.png')
    bpy.ops.render.render(write_still=True)
    print('REVIEW', role, [row['seed'] for row in entries], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path, help='A default pack with one GLB per faction and role')
    parser.add_argument('output', type=Path, help='New folder for the review renders')
    args = parser.parse_args()
    pack = args.pack.resolve()
    dest = args.output.resolve()
    fleet = json.loads((pack / 'fleet.json').read_text('utf8'))
    groups = {}
    for row in fleet:
        groups.setdefault(row['role'], []).append(row)
    if not groups:
        parser.error('Empty fleet')
    for role, entries in groups.items():
        entries.sort(key=lambda row: row['file'])
        if tuple(x['faction'] for x in entries) != FACTIONS or any(
                row['file'] != f'{role}_{i:02d}.glb' or Path(row['file']).name != row['file']
                for i, row in enumerate(entries, 1)):
            parser.error(f'Expected {role}_01, _02, _03 in faction order')
    dest.mkdir(parents=True, exist_ok=False)
    for role, entries in groups.items():
        draw(pack, role, entries, dest)


if __name__ == '__main__':
    main()
