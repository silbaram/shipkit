"""Blender preview framing and view-local lighting. Run with the kit's bpy Python."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import rend
import paint
import spaceship_generator
from geometry.mesh import reset_scene
from preview_frame import read_frame_m


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        reset_scene()
        self.addCleanup(reset_scene)

    def test_material_and_world_nodes_without_deprecated_switches(self):
        with warnings.catch_warnings():
            warnings.simplefilter('error', DeprecationWarning)
            materials = paint.materials({'glow': (.55, .5)}, look='sovereign')
            self.assertEqual(len(materials), 8)
            # Assembly binds the add-on's draws to a stream that only exists during a build.
            rng = Random(0)
            with patch.multiple(spaceship_generator, random=rng.random, uniform=rng.uniform):
                original = spaceship_generator.create_materials()
            for mat in materials + original:
                output = mat.node_tree.get_output_node('ALL')
                self.assertTrue(output.inputs['Surface'].is_linked, mat.name)
            bpy.ops.mesh.primitive_cube_add()
            ship = bpy.context.object
            ship.data.materials.append(materials[0])
            rend.render(ship, self.folder / 'nodes', views=('persp',), res=64, samples=1, transparent=True)
            world = bpy.context.scene.world.node_tree
            self.assertEqual(world.nodes['Background'].inputs['Strength'].default_value, 1.5)
            self.assertTrue(world.get_output_node('ALL').inputs['Surface'].is_linked)
            self.assert_framed(self.folder / 'nodes_persp.png')

    def assert_framed(self, path):
        image = bpy.data.images.load(str(path))
        try:
            w, h = image.size
            data = np.empty(w*h*4, dtype=np.float32)
            image.pixels.foreach_get(data)
            y, x = np.where(data.reshape(h, w, 4)[:, :, 3] > .1)
            self.assertGreater(len(x), 0)
            for axis, size in ((x, w), (y, h)):
                left, right = axis.min(), size-1-axis.max()
                self.assertGreaterEqual(min(left, right), size * rend.MARGIN - 2)
                self.assertLessEqual(abs(left - right), 3)
        finally:
            bpy.data.images.remove(image)
        self.assertGreater(read_frame_m(path), 0)

    def test_corsair_barrel_from_build_and_saved_glb(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'shipkit.py'), 'build', '--roles', 'fighter',
             '--profile', 'game', '--seed', '1', '--preview', 'studio', '--out', str(self.folder)],
            cwd=ROOT, capture_output=True, encoding='utf8', errors='replace', timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout[-800:] + result.stderr[-800:])
        folder = self.folder / 'game'
        image = folder / 'preview_fighter_02_persp.png'
        self.assert_framed(image)
        original = read_frame_m(image)
        image.unlink()
        rend.saved_view(folder / 'fighter_02.glb', 'persp')
        self.assert_framed(image)
        self.assertAlmostEqual(read_frame_m(image), original, places=3)

    def test_projection_includes_child_barrel_but_ignores_hidden_mesh(self):
        bpy.ops.mesh.primitive_cube_add(location=(7, -3, 2))
        ship = bpy.context.object
        bpy.ops.mesh.primitive_cube_add(size=.5)
        barrel = bpy.context.object
        barrel.parent = ship
        barrel.location = (5, -4, 0)
        bpy.ops.mesh.primitive_cube_add(size=100)
        hidden = bpy.context.object
        hidden.parent = ship
        hidden.hide_render = True
        rend.render(ship, self.folder / 'test', views=('persp', 'side'), res=160, samples=2,
                    transparent=True, inspect=True)
        for view in ('persp', 'side'):
            path = self.folder / f'test_{view}.png'
            self.assert_framed(path)
            self.assertTrue(6 < read_frame_m(path) < 10)

    def test_view_order_isolates_fill_and_restores_stamp(self):
        bpy.ops.mesh.primitive_cube_add()
        ship = bpy.context.object
        settings = bpy.context.scene.render
        settings.stamp_note_text = 'original'
        settings.use_stamp_note = False
        lights = []

        def record(scene, *args):
            lights.append(sorted(o.data.energy for o in scene.objects if o.type == 'LIGHT'))

        bpy.app.handlers.render_pre.append(record)
        self.addCleanup(bpy.app.handlers.render_pre.remove, record)
        for views in [('side', 'bottom', 'top', 'persp'), ('bottom', 'side')]:
            rend.render(ship, self.folder / 'test', views=views, res=64, samples=1, inspect=True)
            self.assertEqual([o.name for o in bpy.context.scene.objects if o.type == 'LIGHT'], ['Key'])
            self.assertEqual(len(bpy.data.lights), 1)
        self.assertEqual(lights, [[3, 8], [8, 9], [8], [8], [8, 9], [3, 8]])
        self.assertEqual(settings.stamp_note_text, 'original')
        self.assertFalse(settings.use_stamp_note)

    def test_fill_cleanup_on_failure_preserves_existing_light(self):
        bpy.ops.object.light_add(type='SUN')
        existing = bpy.context.object
        existing.name = 'Keel'
        with self.assertRaisesRegex(RuntimeError, 'cancelled'):
            with rend._keel_light(bpy.context.scene, 3):
                raise RuntimeError('cancelled')
        self.assertEqual(list(bpy.data.lights), [existing.data])
        self.assertEqual(list(bpy.context.scene.objects), [existing])
