"""Guard the mesh cleanup that Blender's glTF exporter would perform in place."""
import bpy
import numpy as np


def _faces(mesh):
    """Group coincident loops by vertex indices, keeping winding and material for the audit."""
    groups = {}
    for face in mesh.polygons:
        loop = tuple(face.vertices)
        start = loop.index(min(loop))
        loop = loop[start:] + loop[:start]
        reverse = loop[:1] + loop[:0:-1]
        groups.setdefault(min(loop, reverse), set()).add((loop > reverse, face.material_index))
    return groups


def _positions(mesh):
    positions = np.empty(3 * len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get('co', positions)
    return positions


def _edges(mesh):
    return {tuple(sorted(edge.vertices)) for edge in mesh.edges}


def validate_export_mesh(mesh, *, reduced=False):
    """Allow only duplicate face and edge removal on baked hull LODs and FAR meshes.

    Decimation can collapse both sides of a plate onto one loop. Match the glTF
    exporter's choice of side, and report when the copies differ. Never weld
    distinct vertices or apply modifiers here.
    """
    before = mesh.copy() if reduced else None
    try:
        if not mesh.validate():
            return
        if before is None:
            raise ValueError(f'{mesh.name}: unexpected mesh repair before glTF export')
        count, kept = len(before.polygons), len(mesh.polygons)
        edges, remaining = len(before.edges), len(mesh.edges)
        summary = f'{mesh.name}: faces {count} -> {kept}, edges {edges} -> {remaining}'
        old, new = _faces(before), _faces(mesh)
        unique_edges = _edges(before)
        if ((count, edges) == (kept, remaining)
                or kept != len(new) or old.keys() != new.keys()
                or remaining != len(unique_edges) or unique_edges != _edges(mesh)
                or any(not variants <= old[key] for key, variants in new.items())
                or not np.array_equal(_positions(before), _positions(mesh)) or mesh.validate()):
            raise ValueError(f'{summary}, expected only duplicate faces or edges before glTF export')
        opposite = sum(len({side for side, _ in group}) > 1 for group in old.values())
        mixed = sum(len({slot for _, slot in group}) > 1 for group in old.values())
        print(f'[mesh] {summary}, duplicates {count - kept}, opposite groups {opposite}, mixed materials {mixed}')
    finally:
        if before is not None:
            bpy.data.meshes.remove(before)
