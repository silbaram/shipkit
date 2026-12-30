"""Read and rewrite a GLB: LOD nodes into MSFT_lod (lods_to_msft), vertex colours to bytes (colors_to_bytes), images out
to shared files (images_out)."""
import os, json, struct, hashlib
from pathlib import Path

from studio_i18n import tr

def read_document(stream):
    """Read the GLB JSON separately so sheet export can protect all referenced files."""
    header = stream.read(20)
    if len(header) != 20 or header[:8] != b'glTF\x02\x00\x00\x00' or header[16:] != b'JSON':
        raise ValueError(tr('Choose a GLB 2.0 model. {0}', stream.name))
    total, length = struct.unpack_from('<II', header, 8)
    if total != Path(stream.name).stat().st_size or length > total - 20:
        raise ValueError(tr('Check the GLB file length. {0}', stream.name))
    data = json.loads(stream.read(length))
    if not isinstance(data, dict):
        raise ValueError(tr('Invalid GLB model data.'))
    for key in ('images', 'buffers', 'nodes', 'scenes'):
        items = data.get(key, [])
        if not isinstance(items, list) or any(not isinstance(row, dict) for row in items):
            raise ValueError(tr('Check the {0} field in the GLB.', key))
    for item in (*data.get('images', []), *data.get('buffers', [])):
        if 'uri' in item and not isinstance(item['uri'], str):
            raise ValueError(tr('Check the external file paths in the GLB.'))
    return data


def shipkit_hull(data):
    """Match the integer format version emitted by the generator, excluding JSON true."""
    for node in data.get('nodes', []):
        extras = node.get('extras')
        if isinstance(extras, dict) and type(extras.get('shipkit')) is int and extras['shipkit'] == 1:
            return extras
    return None


def read(path):
    """-> (gltf JSON as a dict, the bytes after the JSON chunk)"""
    with open(path, 'rb') as fh: b = fh.read()
    magic, _, _ = struct.unpack_from('<III', b, 0); n, kind = struct.unpack_from('<II', b, 12)
    if magic != 0x46546C67 or kind != 0x4E4F534A: raise ValueError(f'{path}: not a GLB')
    return json.loads(b[20:20 + n]), b[20 + n:]

def write(path, js, rest):
    j = json.dumps(js, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)   # chunks are 4-byte aligned
    with open(path, 'wb') as fh:
        fh.write(struct.pack('<IIIII', 0x46546C67, 2, 20 + len(j) + len(rest), len(j), 0x4E4F534A) + j + rest)

def lods_to_msft(path, levels):
    """levels: {node name: [its LOD node names]} (the ship and each turret head and gun). The LOD nodes, children of
    their node, become its MSFT_lod levels: they leave the scene, so a reader without MSFT_lod shows each piece alone
    instead of drawing every LOD on top of it, and take their node's own transform (the ship's, a head's place on the
    ship, a gun's place in its head)."""
    if not levels: return
    js, rest = read(path); nodes = js['nodes']
    at = {n.get('name'): i for i, n in enumerate(nodes)}
    out = {at[l] for ls in levels.values() for l in ls}
    for n in nodes:
        if 'children' in n:
            n['children'] = [c for c in n['children'] if c not in out]
            if not n['children']: del n['children']
    for sc in js.get('scenes', []): sc['nodes'] = [i for i in sc['nodes'] if i not in out]
    for node, ls in levels.items():
        s = at[node]; ids = [at[l] for l in ls]
        for i in ids:
            for k in ('translation', 'rotation', 'scale', 'matrix'):
                nodes[i].pop(k, None)
                if k in nodes[s]: nodes[i][k] = nodes[s][k]
        nodes[s].setdefault('extensions', {})['MSFT_lod'] = {'ids': ids}
    if 'MSFT_lod' not in js.setdefault('extensionsUsed', []): js['extensionsUsed'].append('MSFT_lod')
    write(path, js, rest)

def off_scene(path, owner, names):
    """Take the nodes called names (children of owner) out of the scene, keeping them in the file with owner's own
    transform, as lods_to_msft does with LOD nodes: the far mesh, which only the Godot add-on shows."""
    js, rest = read(path); nodes = js['nodes']; at = {n.get('name'): i for i, n in enumerate(nodes)}
    out = {at[n] for n in names}; s = at[owner]
    for n in nodes:
        if 'children' in n:
            n['children'] = [c for c in n['children'] if c not in out]
            if not n['children']: del n['children']
    for sc in js.get('scenes', []): sc['nodes'] = [i for i in sc['nodes'] if i not in out]
    for i in out:
        for k in ('translation', 'rotation', 'scale', 'matrix'):
            nodes[i].pop(k, None)
            if k in nodes[s]: nodes[i][k] = nodes[s][k]
    write(path, js, rest)

def in_scene(js, name):
    """Whether the node called name is reached from the scene."""
    nodes = js['nodes']; reach, todo = set(), [i for sc in js.get('scenes', []) for i in sc['nodes']]
    while todo:
        i = todo.pop(); reach.add(i); todo += nodes[i].get('children', [])
    return any(nodes[i].get('name') == name for i in reach)

def ship_lods(js, ship):
    """Names of the MSFT_lod levels of the node called ship (or any other node: a turret head or gun; empty if none),
    and whether any of them is in the scene."""
    nodes = js['nodes']; s = [i for i, n in enumerate(nodes) if n.get('name') == ship][0]
    ids = nodes[s].get('extensions', {}).get('MSFT_lod', {}).get('ids', [])
    reach, todo = set(), [i for sc in js.get('scenes', []) for i in sc['nodes']]
    while todo:
        i = todo.pop(); reach.add(i); todo += nodes[i].get('children', [])
    return [nodes[i].get('name') for i in ids], any(i in reach for i in ids)

BIN = 0x004E4942
EXT = {'image/jpeg': 'jpg', 'image/png': 'png'}

def chunk(path):
    """-> (gltf JSON, the binary chunk's bytes)"""
    js, rest = read(path); n, kind = struct.unpack_from('<II', rest, 0)
    if kind != BIN: raise ValueError(f'{path}: no binary chunk')
    return js, rest[8:8 + n]

def rebuild(js, data, change):
    """New binary chunk from data with some buffer views changed: change maps a view index to its new bytes, or to None
    to drop the view. Views are packed 4-byte aligned in their order; every 'bufferView' index in js is renumbered.
    Returns the chunk (header included) for write()."""
    views = js['bufferViews']; new = {}; out = bytearray(); keep = []
    for i, v in enumerate(views):
        if i in change and change[i] is None: continue
        out += b'\0' * (-len(out) % 4)                      # accessor data stays 4-byte aligned
        b = change[i] if i in change else data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        v['byteOffset'] = len(out); v['byteLength'] = len(b); out += b; new[i] = len(keep); keep.append(v)
    js['bufferViews'] = keep
    def remap(o):                                          # every 'bufferView' key in glTF is an index into bufferViews
        if isinstance(o, dict):
            for k, x in o.items():
                if k == 'bufferView' and isinstance(x, int): o[k] = new[x]
                else: remap(x)
        elif isinstance(o, list):
            for x in o: remap(x)
    remap({k: x for k, x in js.items() if k != 'bufferViews'})
    out += b'\0' * (-len(out) % 4)
    js['buffers'][0]['byteLength'] = len(out)
    return struct.pack('<II', len(out), BIN) + bytes(out)

def colors_to_bytes(path):
    """Store COLOR_0 as normalized unsigned bytes (RGBA, 4 bytes a vertex) instead of the exporter's floats (RGB,
    12 bytes): the paint is a per-vertex tint, and 8 bits at each vertex, interpolated in between, show no steps."""
    import numpy as np
    js, data = chunk(path); change = {}
    ids = {p['attributes']['COLOR_0'] for m in js.get('meshes', []) for p in m['primitives'] if 'COLOR_0' in p['attributes']}
    for i in sorted(ids):
        a = js['accessors'][i]
        if a['componentType'] != 5126: continue
        v = js['bufferViews'][a['bufferView']]; k = {'VEC3': 3, 'VEC4': 4}[a['type']]
        if v.get('byteStride', 4 * k) != 4 * k or a['bufferView'] in change: raise ValueError(f'{path}: COLOR_0 view is shared or interleaved')
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        c = np.frombuffer(data, '<f4', a['count'] * k, o).reshape(-1, k)
        rgba = np.ones((a['count'], 4), np.float32); rgba[:, :k] = c
        change[a['bufferView']] = np.round(np.clip(rgba, 0, 1) * 255).astype(np.uint8).tobytes()
        v.pop('byteStride', None)
        a.update(componentType=5121, normalized=True, type='VEC4'); a.pop('byteOffset', None); a.pop('min', None); a.pop('max', None)
    if change: write(path, js, rebuild(js, data, change))

def images_out(path, ship, folder='textures'):
    """Move every image of the GLB at path into <its folder>/<folder>/ and point to it by relative URI, so ships share
    one copy of a texture (Godot and other engines then load it once). Files are named by content:
    <image name without the ship's prefix>_<first 6 hex of its md5>.<ext>, so the same texture made by any ship has
    the same file. The image bytes leave the binary chunk. Returns the URIs, in image order."""
    js, data = chunk(path); views = js['bufferViews']; drop = set(); uris = []; rest = None
    os.makedirs(os.path.join(os.path.dirname(path), folder), exist_ok=True)
    for im in js.get('images', []):
        if 'bufferView' not in im: uris.append(im.get('uri')); continue
        v = views[im['bufferView']]; b = data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        stem = im.get('name') or 'image'
        if stem.startswith(ship + '_'): stem = stem[len(ship) + 1:]
        uri = f"{folder}/{stem}_{hashlib.md5(b).hexdigest()[:6]}.{EXT.get(im.get('mimeType'), 'bin')}"
        f = os.path.join(os.path.dirname(path), uri)
        if not os.path.exists(f) or os.path.getsize(f) != len(b):
            with open(f, 'wb') as fh: fh.write(b)
        drop.add(im.pop('bufferView')); im['uri'] = uri; uris.append(uri)
    if drop: rest = rebuild(js, data, {i: None for i in drop})   # the binary chunk without the image bytes
    if rest is None: rest = read(path)[1]
    write(path, js, rest)
    return uris
