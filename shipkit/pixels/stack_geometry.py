"""Reduce overdraw in the fixed-pitch game mesh without changing the atlas."""
import math


def _partition(mask, penalty, x=0, y=0, depth=0):
    box = mask.getbbox()
    if not box:
        return [], 0
    l, t, r, b = box
    width, height = r-l, b-t
    x, y = x+l, y+t
    whole = [[x, y, x+width, y+height]]
    # Each region costs two quads. Avoid extra vertices for small savings.
    cost = width * height + penalty
    if depth == 7 or width * height < max(180, penalty):
        return whole, cost
    if width >= height:
        mid = (l+r) // 2
        parts = [(l, t, mid, b), (mid, t, r, b)]
    else:
        mid = (t+b) // 2
        parts = [(l, t, r, mid), (l, mid, r, b)]
    regions, total = [], 0
    for part in parts:
        sub, amount = _partition(mask.crop(part), penalty, x+part[0]-l, y+part[1]-t, depth+1)
        regions.extend(sub)
        total += amount
    return (regions, total) if total < cost else (whole, cost)


def region_penalty(meta, mpp):
    # Fine subdivision pays off on large hulls. Tiny projected quads cost
    # more in vertices than they save in fragments at the game's 2x resolve.
    return 64 if meta['voxels_per_metre'] * mpp < 1.5 else 440


def draw_regions(path, meta, penalty):
    from PIL import Image, ImageChops, ImageFilter, ImageOps
    k = meta['squash']
    displacement = math.sqrt(1-k*k) / k
    w, h, layers = meta['size']
    regions = []
    above = above_half = None

    def covered(mask, rise):
        # At any yaw the ray can move by at most rise * cot(pitch).
        # Transparent padding keeps the next atlas cell out of the test.
        radius = math.ceil(displacement * rise)
        solid = ImageOps.expand(mask, radius).filter(ImageFilter.MinFilter(2*radius+1))
        return solid.crop((radius, radius, radius+w, radius+h))

    with Image.open(path) as image:
        alpha = image.getchannel('A')
    for z in reversed(range(layers)):
        x, y = z % meta['columns'] * w, z // meta['columns'] * h
        mask = alpha.crop((x, y, x+w, y+h))
        half = covered(mask, 0.5)
        exposed = mask
        if above is not None:
            # Each cell draws two faces at z ± 0.25. Both are hidden if the
            # next layer covers them a full unit up, or if each is covered
            # by its immediate successor (same layer, then next layer).
            adjacent = ImageChops.darker(half, above_half)
            hidden = ImageChops.lighter(covered(above, 1.0), adjacent)
            exposed = ImageChops.subtract(mask, hidden)
        regions.append(_partition(exposed, penalty)[0])
        above, above_half = mask, half
    return regions[::-1]
