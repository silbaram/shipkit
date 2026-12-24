"""Blender mesh validation just before glTF export."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
from validation.mesh import validate_export_mesh


class ExportMeshTests(unittest.TestCase):
    def mesh(self, faces, edges=()):
        mesh = bpy.data.meshes.new('test_LOD2')
        self.addCleanup(bpy.data.meshes.remove, mesh)
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], edges, faces)
        return mesh

    def test_opposite_sides_match_the_exporter_and_keep_the_unique_face(self):
        mesh = self.mesh([(0, 1, 2), (1, 0, 2), (2, 3, 0)])
        for name in ('front', 'back'):
            mat = bpy.data.materials.new(name)
            self.addCleanup(bpy.data.materials.remove, mat)
            mesh.materials.append(mat)
        mesh.polygons[1].material_index = 1
        reference = mesh.copy()
        self.addCleanup(bpy.data.meshes.remove, reference)
        self.assertTrue(reference.validate())
        count = len(bpy.data.meshes)
        log = StringIO()
        with redirect_stdout(log):
            validate_export_mesh(mesh, reduced=True)
            validate_export_mesh(mesh, reduced=True)
        self.assertEqual(len(bpy.data.meshes), count)
        self.assertEqual(log.getvalue().count('[mesh]'), 1)
        self.assertIn('faces 3 -> 2', log.getvalue())
        self.assertIn('opposite groups 1, mixed materials 1', log.getvalue())
        self.assertEqual(len(mesh.polygons), 2)
        for actual, expected in zip(mesh.polygons, reference.polygons):
            self.assertEqual(tuple(actual.vertices), tuple(expected.vertices))
            self.assertEqual(actual.material_index, expected.material_index)

    def test_duplicate_edge_only(self):
        mesh = self.mesh([(0, 1, 2)], [(0, 1), (1, 2), (2, 0)])
        mesh.edges.add(1)
        mesh.edges[-1].vertices = (1, 0)
        log = StringIO()
        with redirect_stdout(log):
            validate_export_mesh(mesh, reduced=True)
        self.assertIn('faces 1 -> 1, edges 4 -> 3', log.getvalue())
        self.assertFalse(mesh.validate())

    def test_source_mesh_repair_is_an_error(self):
        mesh = self.mesh([(0, 1, 2), (2, 1, 0)])
        with self.assertRaisesRegex(ValueError, mesh.name):
            validate_export_mesh(mesh)

    def test_losing_a_unique_face_even_alongside_a_duplicate_is_an_error(self):
        mesh = self.mesh([(0, 1, 2), (2, 1, 0), (0, 2, 3)])
        mesh.loops[-1].vertex_index = 2
        count = len(bpy.data.meshes)
        with self.assertRaisesRegex(ValueError, mesh.name):
            validate_export_mesh(mesh, reduced=True)
        self.assertEqual(len(bpy.data.meshes), count)
