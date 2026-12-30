"""Isolate the visible glTF scene and package its paint for ply2d."""
from io import BytesIO
import hashlib
import json
import math
from pathlib import Path
import struct
from urllib.parse import unquote

from glb import read_document, shipkit_hull
from ship_projections import PROJECTIONS

from studio_i18n import tr


def input_files(model):
    model = Path(model).resolve()
    yield model
    with model.open('rb') as stream:
        data = read_document(stream)
    for row in (*data.get('images', []), *data.get('buffers', [])):
        uri = row.get('uri')
        if uri and not uri.startswith('data:'):
            yield (model.parent / unquote(uri)).resolve()


def read_model(model):
    model = Path(model).resolve()
    with model.open('rb') as stream:
        data = read_document(stream)
        header = stream.read(8)
        if header[4:] != b'BIN\0' or any('uri' in buf for buf in data.get('buffers', [])):
            raise ValueError(tr('Embed the mesh in the GLB. {0}', model))
        length = struct.unpack_from('<I', header)[0]
        binary = stream.read(length)
        if len(binary) != length:
            raise ValueError(tr('Check the GLB mesh length. {0}', model))
    images = {}
    for i, image in enumerate(data.get('images', [])):
        if 'uri' in image:
            if image['uri'].startswith('data:'):
                raise ValueError(tr('Embed textures in the GLB or save them as PNG or JPG files.'))
            file = (model.parent / unquote(image['uri'])).resolve()
            if not file.is_relative_to(model.parent) or file.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
                raise ValueError(tr('Use a PNG or JPG inside the model folder. {0}', file))
            if not file.is_file():
                raise ValueError(tr('Ship texture missing. {0}', file))
            images[i] = file.read_bytes()
    return data, binary, images


def signature(data, binary, images):
    """Stable across moves and renames, including paint stored outside the GLB."""
    digest = hashlib.sha256()
    for part in (json.dumps(data, sort_keys=True).encode(), binary, *images.values()):
        digest.update(hashlib.sha256(part).digest())
    return digest.hexdigest()


def check_source(model, sheet):
    data, binary, images = read_model(model)
    validate_reference(data, signature(data, binary, images), sheet)


def validate_reference(data, source, sheet):
    """Check the same snapshot that is going to be voxelized, even on cache hits."""
    message = tr('This GLB differs from the sheet source. Choose the original or convert again.')
    if not isinstance(sheet, dict) or sheet.get('source_id', source) != source:
        raise ValueError(message)
    try:
        points = _socket_positions(data)
        sockets = sheet.get('sockets_px', {})
        if points.keys() != sockets.keys():
            raise ValueError(message)
        if not points:
            return
        k = sheet.get('squash', 1.0)
        azimuth = math.radians(PROJECTIONS[sheet.get('projection', 'top')].azimuth)
        lift = math.sqrt(1 - k*k)
        mpp = sheet['metres_per_pixel']
        center = sheet.get('center_m')
        frames = sheet.get('sockets_by_frame_px', [sockets])
        if not frames or frames[0] != sockets or (k != 1 and len(frames) != sheet['directions']):
            raise ValueError(message)
        for i, frame in enumerate(frames):
            angle = math.tau * i / len(frames) + azimuth
            c, s = math.cos(angle), math.sin(angle)
            # Old top sheets omit their origin. Match offsets from the first socket.
            origin = (0, 0) if center is not None else None
            for name, pos in points.items():
                x, y, z = (pos if center is None else [p - v for p, v in zip(pos, center, strict=True)])
                u, v = frame[name]
                delta = ((c*x - s*z) / mpp - u, (k*(s*x + c*z) - lift*y) / mpp - v)
                if origin is None:
                    origin = delta
                if not math.dist(delta, origin) <= .03:
                    raise ValueError(message)
    except (AttributeError, KeyError, IndexError, TypeError, RecursionError, ArithmeticError) as exc:
        raise ValueError(message) from exc


def faction_for(model, data):
    # Older Shipkit exports carry the look in a sibling spec. Never infer it from a filename.
    hull = shipkit_hull(data)
    if not hull:
        return 'neutral'
    if hull.get('shipkit_faction') in ('vanguard', 'corsair', 'sovereign'):
        return hull['shipkit_faction']
    try:
        spec = json.loads(model.with_suffix('.spec.json').read_text('utf-8-sig'))
        return {'regular': 'vanguard', 'outlaw': 'corsair', 'sovereign': 'sovereign'}.get(spec['look'], 'neutral')
    except (OSError, KeyError, TypeError, ValueError):
        return 'neutral'


def _socket_positions(data):
    """World-space translations, including nested gun nodes and scaled parents."""
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError(tr('Checking source sockets requires NumPy. Run python -m pip install numpy')) from exc
    sockets = {}
    visited = set()

    def visit(index, parent):
        if type(index) is not int or index < 0 or index in visited:
            raise ValueError(tr('Check the GLB for duplicate or incorrectly linked nodes.'))
        visited.add(index)
        node = data['nodes'][index]
        if 'matrix' in node:
            local = np.array(node['matrix']).reshape(4, 4).T
        else:
            x, y, z, w = node.get('rotation', [0, 0, 0, 1])
            cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
            local = np.eye(4)
            local[:3, :3] = (np.eye(3) + 2 * (w * cross + cross @ cross)) * node.get('scale', [1, 1, 1])
            local[:3, 3] = node.get('translation', [0, 0, 0])
        world = parent @ local
        name = node.get('name', '')
        if not isinstance(name, str) or not np.isfinite(world).all():
            raise ValueError(tr('Check GLB node names and transforms.'))
        if name.startswith('socket_'):
            if name in sockets:
                raise ValueError(tr('Duplicate socket name. {0}', name))
            sockets[name] = world[:3, 3].tolist()
        for child in node.get('children', []):
            visit(child, world)

    for index in data['scenes'][data.get('scene', 0)]['nodes']:
        visit(index, np.eye(4))
    return sockets


def prepare(data, binary, images, target):
    from PIL import Image
    for node in data['nodes']:
        name = node.get('name', '')
        if name.endswith(('_FAR', '-col')) or '_LOD' in name or 'colonly' in name:
            node.pop('mesh', None)
    # glTF factors and COLOR_0 are linear. ply2d samples the texture in display space.
    used = set()
    for material in data.get('materials', []):
        pbr = material.setdefault('pbrMetallicRoughness', {})
        base = pbr.get('baseColorFactor', [1] * 4)
        if 'baseColorTexture' in pbr:
            used.add(data['textures'][pbr['baseColorTexture']['index']]['source'])
        elif sum(material.get('emissiveFactor', [])) > .03:
            base = [*material['emissiveFactor'], 1]
        pbr['baseColorFactor'] = [*(v ** (1/2.2) for v in base[:3]), base[3]]

    blob = bytearray(binary)
    for i in sorted(used):
        desc = data['images'][i]
        if i in images:
            source = images[i]
        else:
            view = data['bufferViews'][desc['bufferView']]
            start = view.get('byteOffset', 0)
            source = binary[start:start + view['byteLength']]
        png = BytesIO()
        with Image.open(BytesIO(source)) as image:
            image.convert('RGBA').save(png, 'PNG')
        desc.pop('uri', None)
        desc.update(mimeType='image/png', bufferView=len(data['bufferViews']))
        data['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=png.tell()))
        blob.extend(png.getvalue())
        blob.extend(bytes(-len(blob) % 4))
    data['buffers'][0]['byteLength'] = len(blob)
    header = json.dumps(data, separators=(',', ':')).encode()
    header += b' ' * (-len(header) % 4)
    with Path(target).open('wb') as out:
        out.write(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(header) + len(blob), len(header), b'JSON'))
        out.write(header)
        out.write(struct.pack('<I4s', len(blob), b'BIN\0'))
        out.write(blob)
    return _socket_positions(data)
