"""Bake linear RGB scalar fields for celestial.gdshader. No colour or lighting is baked in.

The default fields ship with the kit. Only a new --body-seed needs NumPy.
Longitude wraps and every longitude at a pole samples the same point on the sphere.
"""
import hashlib
import json
import math
import struct
import zlib

import numpy as np

from .systems import MOON_TYPES, MOON_VARIANTS

DEFAULT_SEED = 'shipkit-1'


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def noise(rng, xyz, frequency):
    """Smooth lattice noise sampled in 3D, not tiled across a flat map."""
    grid = rng.standard_normal((64, 64, 64), dtype=np.float32)
    def axis(a):
        p = a * frequency + 128
        i = np.floor(p).astype(np.int32)
        return i % 64, (i + 1) % 64, smooth(p - i.astype(np.float32))
    (x, u, a), (y, v, b), (z, w, c) = map(axis, xyz)
    def layer(k):
        return ((1-a) * grid[x, y, k] + a * grid[u, y, k]) * (1-b) + (
            (1-a) * grid[x, v, k] + a * grid[u, v, k]) * b
    return layer(z) * (1-c) + layer(w) * c


def fractal(rng, p, f, steps, decay=0.56):
    return sum(decay**i * noise(rng, p, f * 2**i) for i in range(steps))


def terran(rng, p, lon, lat):
    # R elevation, G cloud density, B moisture. Warp weather separately from land.
    land = fractal(rng, p, 2.6, 6, 0.62)
    wind = fractal(rng, p, 3.2, 4)
    x, y, z = p
    clouds = fractal(rng, (x, 2.7*y + 0.34*wind, z), 4.6, 5, 0.67)
    moisture = fractal(rng, p, 4.5, 4)
    return 0.47 + 0.23*land, 0.41 + 0.29*clouds, 0.5 + 0.26*moisture


def gas(rng, p, lon, lat, metadata=None):
    # A large vortex and smaller eddies bend the streamline *before* sampling its bands.
    x, y, z = p
    detail = fractal(rng, (x, 4*y, z), 6, 4, 0.65)
    flow = lat + 0.027 * fractal(rng, p, 3.8, 4) + 0.012 * detail
    eye = np.zeros_like(x)
    for i in range(15):
        if i == 0:
            u, v, r = rng.uniform(0.04, 0.32), rng.uniform(-0.36, -0.14), 0.145
            if metadata is not None:
                metadata['storm'] = [float(u), float(v), r]
        else:
            u, v, r = rng.uniform(-math.pi, math.pi), rng.uniform(-1.0, 1.0), rng.uniform(0.032, 0.089)
        dx = ((lon - u + np.pi) % (2*np.pi) - np.pi) * np.cos(v) / (r * 1.8)
        dy = (lat - v) / r
        d = np.hypot(dx, dy)
        t = smooth(1.0 - d / 2.1)
        angle = t * (5.0 if i % 2 else -5.0)
        flow = flow + r * (dy * (np.cos(angle) - 1) + dx * np.sin(angle))
        spiral = np.cos(np.arctan2(dy, dx) + 11*d + 0.8*detail)
        core = 0.75 + 0.12*detail + 0.22*spiral*smooth(d*2)
        eye = np.maximum(eye, smooth((1.04 - d + 0.09*detail)*3) * core)
    phases = rng.uniform(0, 2*np.pi, 4)
    bands = sum(w*np.sin(flow*f + a) for w, f, a in zip((0.18, 0.11, 0.09, 0.056), (21, 38, 72, 144), phases))
    return 0.53 + bands + 0.063*detail, eye, 0.5 + detail*0.21


def fractures(rng, p, scale, bend):
    """Distance to curved plate boundaries, from the two nearest sites on a sphere."""
    warped = [a + bend * fractal(rng, p, 4.2, 3) for a in p]
    nearest = np.full_like(p[0], -np.inf)
    second = nearest.copy()
    for site in rng.standard_normal((scale, 3)).astype(np.float32):
        x, y, z = site / np.linalg.norm(site)
        dot = x*warped[0] + y*warped[1] + z*warped[2]
        second = np.maximum(second, np.minimum(nearest, dot))
        nearest = np.maximum(nearest, dot)
    return (nearest - second) * scale


def ice(rng, p, lon, lat):
    # Packed floes with dark leads, raised edges and wind-deposited snow.
    edge = fractures(rng, p, 70, 0.034)
    snow = fractal(rng, p, 3.5, 5)
    frost = fractal(rng, p, 13, 4)
    lead = 1 - smooth(edge / 0.24)
    ridge = np.exp(-((edge-0.32)*6)**2)
    height = 0.51 + 0.18*snow + 0.065*frost + 0.13*ridge - 0.19*lead
    return height, lead, 0.50 + 0.14*frost + 0.28*ridge


def desert(rng, p, lon, lat):
    # Branching canyons cut through tilted sandstone strata. Align dune crests
    # with a local wind field, independent of the latitude grid.
    x, y, z = p
    warp = fractal(rng, p, 2.2, 4)
    relief = fractal(rng, (x+0.12*warp, y, z), 2.9, 5)
    channel = abs(fractal(rng, (x, y+0.17*warp, z), 2.0, 4, 0.46))
    canyon = (1 - smooth(channel / 0.24)) * smooth(0.76 + 0.42*relief)
    height = 0.54 + 0.19*relief - 0.36*canyon
    wind = 0.7*y + 0.28*x + 0.14*z + 0.055*warp
    dune = (0.5 + 0.5*np.cos(wind*174))**2 * (1-canyon)
    return height, canyon, dune


def ocean(rng, p, lon, lat):
    # Submerged ridges split into chains of islands with shallow shelves.
    x, y, z = p
    ridge = abs(fractal(rng, p, 2.1, 3, 0.48))
    peaks = fractal(rng, p, 10.5, 5)
    bank = np.exp(-(ridge * 3.2)**2)
    depth = 0.22 + 0.11*fractal(rng, p, 3.1, 4)
    height = depth + bank * (0.39 + 0.18*peaks)
    humidity = fractal(rng, p, 4.9, 4)
    clouds = fractal(rng, (x, 3.6*y + 0.29*humidity, z), 5.5, 5, 0.62)
    return height, 0.35 + 0.26*clouds, 0.5 + 0.26*humidity


def lava(rng, p, lon, lat):
    # Fissures along plate boundaries feed low-lying lakes.
    edge = fractures(rng, p, 46, 0.065)
    basalt = fractal(rng, p, 4.1, 5, 0.66)
    rubble = fractal(rng, p, 19, 3)
    heat = fractal(rng, p, 2.1, 4)
    channel = np.exp(-edge*6.2) * smooth(0.75+0.40*heat)
    height = 0.53 + 0.20*basalt + 0.058*rubble - 0.17*channel
    molten = np.maximum(channel, smooth((0.30-height)*6.0))
    return height, molten, 0.5 + 0.19*rubble + 0.12*heat


def moon(rng, p, lon, lat, material=None):
    # R albedo, GB slopes. Crater floors sit below their raised rims.
    x, y, z = p
    stone = fractal(rng, p, 3.2, 6, 0.69)
    basin = smooth((-stone - 0.36) * 1.7)
    height = 0.005 * stone
    albedo = 0.62 + stone*0.095 - 0.21*basin
    if material == 'ice':
        lead = np.exp(-fractures(rng, p, 42, 0.028)*3.5)
        albedo -= lead*0.33
        height -= lead*0.006
    elif material == 'volcanic':
        vents = np.exp(-fractures(rng, p, 28, 0.072)*4.8)
        height += 0.003*stone - 0.007*vents
        # Reserve the high end of red for exposed magma after crater carving.
    count = {'rock': 470, 'ice': 155, 'volcanic': 105}.get(material, 390)
    for i in range(count):
        if material and i < 5:
            u, v = rng.uniform(-np.pi, np.pi), np.arcsin(rng.uniform(-1, 1))
            radius = rng.uniform(0.13, 0.25)
        elif i < 3:
            u, v = ((0.51, 0.19), (0.02, -0.42), (0.92, -0.31))[i]
            u += rng.uniform(-0.13, 0.13)
            v += rng.uniform(-0.11, 0.11)
            radius = rng.uniform(0.13, 0.21)
        else:
            u, v = rng.uniform(-np.pi, np.pi), np.arcsin(rng.uniform(-1, 1))
            radius = rng.uniform(0.016, 0.145) if i < 65 else rng.uniform(0.012, 0.055)
        rows = np.abs(lat[:, 0] - v) < radius*1.65
        dot = (x[rows]*np.sin(u) + z[rows]*np.cos(u))*np.cos(v) + y[rows]*np.sin(v)
        d = np.sqrt(np.maximum(0, 2-2*dot)) / radius
        rim = np.exp(-((d - 1) * 6.5)**2)
        floor = smooth((1.0 - d) * 2.5)
        height[rows] += radius * (0.10*rim - 0.19*floor)
        albedo[rows] += 0.19*rim - 0.13*floor
    if material == 'volcanic':
        albedo = np.maximum(np.clip(albedo*0.73, 0, 0.64), np.sqrt(vents))
    step = np.pi / len(lat)
    east = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * step * np.maximum(0.08, np.cos(lat)))
    north = -np.gradient(height, step, axis=0)
    return albedo, 0.5 + 0.42*east, 0.5 + 0.42*north


def star(rng, p, lon, lat):
    active = fractal(rng, p, 3.1, 4)
    plasma = fractal(rng, p, 9, 4, 0.65)
    cells = np.abs(noise(rng, p, 38) + 0.35*noise(rng, p, 85))
    return 0.5 + 0.25*active, 0.5 + 0.23*plasma, np.exp(-cells*2.7)


FIELDS = {'star': star, 'gas': gas, 'terran': terran, 'moon': moon}
TERRAIN = {'ice': ice, 'desert': desert, 'ocean': ocean, 'lava': lava}
SATELLITES = {f'moon_{kind}_{i}': kind for kind in MOON_TYPES for i in range(MOON_VARIANTS)}


def generate(name, seed, height=512, metadata=None):
    """Equirectangular map in north-to-south order, texel centres only."""
    state = hashlib.sha256(f'{name}/{seed}'.encode()).digest()
    rng = np.random.default_rng(int.from_bytes(state[:8], 'little'))
    lon = ((np.arange(2*height, dtype=np.float32) + 0.5) / height - 1)[None, :] * np.pi
    lat = (0.5 - (np.arange(height, dtype=np.float32) + 0.5) / height)[:, None] * np.pi
    x, z = np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat)
    xyz = x, np.broadcast_to(np.sin(lat), x.shape), z
    if name == 'gas':
        channels = gas(rng, xyz, lon, lat, metadata)
    elif name in SATELLITES:
        channels = moon(rng, xyz, lon, lat, SATELLITES[name])
    else:
        fn = TERRAIN[name] if name in TERRAIN else FIELDS[name]
        channels = fn(rng, xyz, lon, lat)
    return np.rint(np.clip(np.stack(channels, axis=-1), 0, 1)*255).astype(np.uint8)


def encode(field):
    """Unprofiled RGB8 PNG for Godot's lossless data import, without a Pillow dependency."""
    h, w, _ = field.shape
    def chunk(key, data):
        return struct.pack('>I', len(data)) + key + data + struct.pack('>I', zlib.crc32(key + data))
    header = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    rows = b''.join(b'\0' + row.tobytes() for row in field)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
            chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def bake_extra(names, seed):
    return {f'{name}_field.png': encode(generate(name, seed, 256 if name in SATELLITES else 512))
            for name in names}


def bake(folder, seed, extra=()):
    """Prepare every numeric texture and its metadata before changing a project."""
    result = bake_extra(extra, seed)
    for name in FIELDS:
        meta = json.loads((folder / f'{name}.json').read_text(encoding='utf8'))
        meta['body_seed'] = seed
        result[f'{name}_field.png'] = encode(generate(name, seed, metadata=meta))
        result[f'{name}.json'] = (json.dumps(meta, indent=2) + '\n').encode('utf8')
    return result
