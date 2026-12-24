def box_uv(me, scale=0.5):
    """Box projection baked into UVs, with u flipped on faces that look down a negative axis,
    so every face sees the texture un-mirrored (keeps normal-map tangents consistent)."""
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        sgn = 1 if n[ax] > 0 else -1
        if ax == 1: sgn = -sgn                 # y-facing: axes (x, z) are left-handed seen from +y
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (sgn * co[a] * scale, co[b] * scale)


def plain_panel(me, center, *, faces=None, radius=.015):
    """Fit the selected box projections inside one uninterrupted plate.
    A uniform scale preserves winding and nonzero UV area for normal maps."""
    data = me.uv_layers['UVMap'].data
    uv = data if faces is None else [data[i] for face in faces for i in face.loop_indices]
    if not uv:
        return
    u, v = zip(*(item.uv for item in uv))
    u0, u1, v0, v1 = min(u), max(u), min(v), max(v)
    span = max(u1 - u0, v1 - v0)
    if not span:
        return
    scale = 2 * radius / span
    mid_u, mid_v = (u0 + u1) / 2, (v0 + v1) / 2
    for item, x, y in zip(uv, u, v):
        item.uv = (center[0] + (x - mid_u) * scale, center[1] + (y - mid_v) * scale)
