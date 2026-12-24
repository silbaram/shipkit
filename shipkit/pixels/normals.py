"""Normal maps for spherical planets, ringed planets and asteroids."""
from .spec import CATALOG


def _sphere_normals(px):
    """Per-pixel sphere normals for a planet body of px pixels, using the same
    pixel grid and circle test as the shaders (uv = floor(UV*px)/px, r < 0.49999)."""
    import numpy as np
    i = np.arange(px)
    u, v = np.meshgrid(i / px, i / px)
    inside = np.hypot(u - 0.5, v - 0.5) < 0.49999
    cx, cy = np.meshgrid((i + 0.5) / px, (i + 0.5) / px)
    x, y = (cx - 0.5) / 0.5, (cy - 0.5) / 0.5
    z = np.sqrt(np.clip(1 - x * x - y * y, 0.0, 1.0))
    n = np.stack([x, -y, z], axis=-1)  # image y points down, normal-map green points up
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return inside, n


def _edge_distances(edge):
    """Exact squared Euclidean distance to the closest edge, in image-sized arrays."""
    import numpy as np
    h, w = edge.shape
    x = np.arange(w, dtype=np.int32)
    far = h + w
    left = x - np.maximum.accumulate(np.where(edge, x, -far), axis=1)
    right = np.minimum.accumulate(np.where(edge, x, w + far)[:, ::-1], axis=1)[:, ::-1] - x
    horizontal = np.minimum(np.minimum(left, right), far) ** 2
    # In each column, row q contributes a parabola horizontal[q] + (y-q)^2.
    # Keep only rows that win somewhere, with the first y where each wins.
    rows = np.zeros_like(horizontal)
    starts = np.zeros_like(horizontal)
    top = np.zeros(w, dtype=np.int32)
    for q in range(1, h):
        cols = x
        while cols.size:
            i = top[cols]
            p = rows[i, cols]
            start = (horizontal[q, cols] + q*q - horizontal[p, cols] - p*p) // (2*(q-p)) + 1
            replace = (i > 0) & (start <= starts[i, cols])
            keep = cols[~replace]
            top[keep] += 1
            rows[top[keep], keep] = q
            starts[top[keep], keep] = start[~replace]
            cols = cols[replace]
            top[cols] -= 1
    result = np.empty_like(horizontal)
    for y in reversed(range(h)):
        while True:
            earlier = (top > 0) & (starts[top, x] > y)
            if not earlier.any():
                break
            top[earlier] -= 1
        p = rows[top, x]
        result[y] = horizontal[p, x] + (y - p) ** 2
    return result


def _blob_normals(alpha):
    """Rounded normals for an irregular shape (asteroids): height from the distance
    to the shape's edge, shaped like a sphere's cap, then its slope."""
    import numpy as np
    h, w = alpha.shape
    inside = alpha > 0
    if not inside.any():
        return np.dstack([np.zeros((h, w)), np.zeros((h, w)), np.ones((h, w))])
    pad = np.pad(inside, 1)
    edge = inside & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    d = np.sqrt(_edge_distances(edge)) + 0.5
    d[~inside] = 0
    r = max(d.max(), 1.0)
    height = np.sqrt(np.clip(1 - (1 - d / r) ** 2, 0, 1)) * r
    for _ in range(3):  # soften the creases a distance map leaves along the middle
        p = np.pad(height, 1, mode="edge")
        height = sum(p[a:a + h, b:b + w] for a in range(3) for b in range(3)) / 9.0
        height[~inside] = 0
    gy, gx = np.gradient(height)
    n = np.dstack([-gx, gy, np.ones((h, w))])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    n[~inside] = (0, 0, 1)
    return n


def write_normal_map(spec, color_png, out_png, ring_png=None):
    import numpy as np
    from PIL import Image
    t = spec["type"]
    px = int(spec.get("pixels", 100))
    scale = int(CATALOG[t]["relative_scale"])
    cell = px * scale
    ex = spec.get("export", {"frames": 1, "columns": 1})
    frames, cols = int(ex.get("frames", 1)), int(ex.get("columns", 1))
    def alpha(path):
        with Image.open(path) as image:
            if image.size != (cols * cell, -(-frames // cols) * cell):
                raise ValueError(f'unexpected sheet dimensions for {path}: {image.size}')
            return np.asarray(image.getchannel("A"))

    opacity = alpha(color_png)
    out = np.zeros(opacity.shape + (4,), dtype=np.uint8)
    flat = np.array([128, 128, 255], dtype=np.uint8)
    ring = None
    if t != "Asteroid":
        inside, n = _sphere_normals(px)
        body = np.zeros((cell, cell, 3), dtype=np.uint8)
        body[:] = flat  # rings and anything outside the ball face the camera
        o = px * (scale - 1) // 2
        enc = np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)
        sub = body[o:o + px, o:o + px]
        sub[inside] = enc[inside]
        if ring_png:  # the near side of a ring crosses the ball: keep it flat there
            ring = alpha(ring_png) > 0
    for f in range(frames):
        y0, x0 = (f // cols) * cell, (f % cols) * cell
        a = opacity[y0:y0 + cell, x0:x0 + cell]
        if t == "Asteroid":
            n = _blob_normals(a)
            rgb = np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)
        else:
            rgb = body
        if ring is not None:
            rgb = body.copy()
            rgb[ring[y0:y0 + cell, x0:x0 + cell]] = flat
        out[y0:y0 + cell, x0:x0 + cell, :3] = rgb
        out[y0:y0 + cell, x0:x0 + cell, 3] = a
    Image.fromarray(out).save(out_png)
