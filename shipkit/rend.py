from contextlib import contextmanager
import math
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np

from preview_frame import HULL_FACTOR, NOTE


# Explicit camera roll keeps the bow on the left even when looking straight up or down.
INSPECTION = {'top': (0, 0, 180), 'side': (90, 0, 180), 'bottom': (0, 180, 0)}
ANGLES = {'rear': (180, 10), 'front': (0, 10), 'side': (90, 10), 'top': (0, 89), 'persp': (45, 30)}
MARGIN = 0.025  # Minimum space on each side of the square image.


def _visible_points(ship):
    """Sample the evaluated hull and attached parts once, before moving the camera."""
    graph = bpy.context.evaluated_depsgraph_get()
    clouds = []
    for obj in (ship, *ship.children_recursive):
        if obj.type != 'MESH' or obj.hide_render:
            continue
        mesh = obj.evaluated_get(graph)
        vertices = mesh.data.vertices
        if not vertices:
            continue
        points = np.empty(3 * len(vertices), dtype=np.float32)
        vertices.foreach_get('co', points)
        transform = np.asarray(mesh.matrix_world)
        clouds.append(points.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3])
    if not clouds:
        raise ValueError(f'{ship.name}: no visible mesh to preview')
    return np.concatenate(clouds)


def _frame(cam, points, hull_length, name, inspect):
    if inspect and name in INSPECTION:
        cam.rotation_euler = tuple(map(math.radians, INSPECTION[name]))
    else:
        az, el = map(math.radians, ANGLES[name])
        direction = Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)))
        cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    rotation = cam.rotation_euler.to_matrix()
    # With row vectors, multiplying by the camera basis projects onto its axes.
    projected = points @ np.asarray(rotation)
    low, high = projected.min(axis=0), projected.max(axis=0)
    width, height, depth = high - low
    cam.data.ortho_scale = max(hull_length * HULL_FACTOR, max(width, height) / (1 - 2 * MARGIN))
    center = Vector((low + high) * 0.5)
    center.z += 2 * max(hull_length, depth)
    cam.location = rotation @ center


@contextmanager
def _keel_light(scene, energy):
    if not energy:
        yield
        return
    light = bpy.data.lights.new('Keel', 'SUN')
    fill = bpy.data.objects.new('Keel', light)
    try:
        light.energy = energy
        scene.collection.objects.link(fill)
        fill.rotation_euler = tuple(map(math.radians, (145, -25, 150)))
        yield
    finally:
        bpy.data.objects.remove(fill, do_unlink=True)
        bpy.data.lights.remove(light)


def render(o, out, views=('front','side','top','persp'), res=280, samples=12, transparent=False, inspect=False):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.film_transparent = transparent
    sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    w = bpy.data.worlds.get('World') or bpy.data.worlds.new('World'); sc.world = w
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.5
    if not sc.camera:
        cd = bpy.data.cameras.new('Cam'); c = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(c); sc.camera = c
    if not any(x.type == 'LIGHT' for x in sc.objects):     # same key light every time, whatever was cleared before
        ld = bpy.data.lights.new('Key', 'SUN'); ld.energy = 8; L = bpy.data.objects.new('Key', ld)
        sc.collection.objects.link(L); L.rotation_euler = (math.radians(35), math.radians(-25), math.radians(150))
    cam = sc.camera
    cam.data.type = 'ORTHO'
    points = _visible_points(o)
    hull_length = max(o.dimensions)
    settings = sc.render
    previous = settings.use_stamp, settings.use_stamp_note, settings.stamp_note_text
    try:
        # Store the real width of each view in PNG metadata, without drawing a stamp.
        settings.use_stamp = False
        settings.use_stamp_note = True
        for name in views:
            _frame(cam, points, hull_length, name, inspect)
            settings.stamp_note_text = f'{NOTE}{cam.data.ortho_scale:.9g}'
            settings.filepath = f'{out}_{name}.png'
            energy = {'bottom': 9, 'side': 3}.get(name) if inspect else None
            with _keel_light(sc, energy):
                bpy.ops.render.render(write_still=True)
    finally:
        settings.use_stamp, settings.use_stamp_note, settings.stamp_note_text = previous


def saved_view(path, view):
    """Render the actual exported ship, including turret heads. No recipe or export work."""
    if view != 'persp' and view not in INSPECTION: raise ValueError(f'unknown view: {view}')
    path = path.resolve(strict=True)
    dest = path.with_name(f'preview_{path.stem}_{view}.png')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    ship = bpy.context.scene.objects[path.stem]
    # The convex hull, standalone LODs and FAR are never part of a preview.
    visible = {ship, *ship.children_recursive}
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj.name.endswith('-convcolonly') or obj not in visible
    # Never publish an incomplete PNG if Studio cancels the worker.
    with tempfile.TemporaryDirectory(dir=path.parent, prefix='.render-') as tmp:
        render(ship, str(Path(tmp) / 'view'), views=(view,), res=480, samples=16, transparent=True, inspect=True)
        (Path(tmp) / f'view_{view}.png').replace(dest)


if __name__ == '__main__':
    for model in sys.argv[2:]:
        saved_view(Path(model), sys.argv[1])
