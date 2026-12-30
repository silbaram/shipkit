"""Editable 2D layouts. The saved file contains references, never a Godot project."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
from uuid import uuid4

from pixels.engine import asset_name
from pixels.spec import CATALOG
from studio_files import write_json_atomic
from studio_results import KINDS, inspect_result, result_label

from studio_i18n import tr

SHIPS = ('ships', 'stack')
PLACEMENT_TYPES = (*SHIPS, 'bundle', 'backdrop', 'system')


def number(value, low=-1000000, high=1000000):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(tr('Check the range. {0} to {1}', low, high))
    return value


def key(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{32}', value):
        raise ValueError(tr('Check the scene or placement ID.'))
    return value


def relative(path, base):
    if base is not None:
        try:
            return os.path.relpath(path, base)
        except ValueError:  # Different Windows drive.
            pass
    return str(path)


def asset_detail(data):
    kind = data['kind']
    if kind in SHIPS:
        return f"{result_label(kind, data.get('variant', ''))} · {data['mpp']:g} m/px"
    if kind == 'system':
        if data['bodies'] == 1:
            return tr('System · 1 body')
        return tr('System · {0} bodies', data['bodies'])
    return tr('{0} · Seed {1}', KINDS[kind], data['seed'])


@dataclass(frozen=True)
class Asset:
    path: Path
    kind: str
    name: str
    version: str
    size: float = 72
    source: str = ''
    mpp: float = 0.0
    turn: float = 0.0
    extent: float = 1.0
    variant: str = ''
    seed: int | None = None
    bodies: int = 0
    needs_relink: bool = False

    def label_data(self):
        data = dict(kind=self.kind, name=self.name)
        if self.kind in SHIPS:
            data.update(variant=self.variant, mpp=self.mpp)
        elif self.kind == 'system':
            data.update(bodies=self.bodies)
        else:
            data.update(seed=self.seed)
        return data

    @property
    def detail(self):
        return tr('Relink required') if self.needs_relink else asset_detail(self.label_data())

    @classmethod
    def open(cls, path):
        # Keep the same directory spelling as a saved layout, including Windows 8.3 paths.
        path = Path(path)
        item, payload = inspect_result(path.parent.resolve() / path.name, allow_scene=False)
        if item.kind not in PLACEMENT_TYPES:
            raise ValueError(tr('Convert 3D ships to 2D first. Use Open for scene files.'))
        scene = item.path.with_suffix('.tscn')
        asset_name(scene.stem)
        digest = sha256(scene.read_bytes())
        if scene != item.path:
            digest.update(item.path.read_bytes())
        info = dict(path=item.path, kind=item.kind, name=item.name, version=digest.hexdigest())
        if item.kind in SHIPS:
            if item.kind == 'ships':
                meta = json.loads(item.path.read_text('utf8'))
                mpp = payload.mpp
            else:
                meta, mpp = payload
            return cls(**info, size=meta['cell'], source=meta.get('source_id', ''), mpp=mpp,
                       variant=item.variant)
        if item.kind == 'system':
            return cls(**info, size=100, bodies=len(payload['bodies']) + 1)
        data, _ = payload
        pixels = data['pixels']
        size = min(pixels) if isinstance(pixels, list) else pixels
        return cls(**info, size=size, seed=item.seed,
                   turn=data.get('turn_seconds', 0), extent=CATALOG[item.name]['relative_scale'])

    def verify(self):
        actual = Asset.open(self.path)
        if actual.kind != self.kind or actual.version != self.version:
            raise ValueError(tr('The source changed. Relink it. {0}', self.path))
        return actual

    def compatible(self, other):
        if self.kind in SHIPS and other.kind in SHIPS and self.kind != other.kind:
            if not self.source or self.source != other.source or not math.isclose(self.mpp, other.mpp):
                raise ValueError(tr('To switch between sheets and slices, use the same source and scale. Add other ships separately.'))


@dataclass(frozen=True)
class Placement:
    id: str
    asset: Asset
    x: float
    y: float
    angle: float = 0
    diameter: int | None = None
    turn: float | None = None

    def __post_init__(self):
        key(self.id)
        number(self.x)
        number(self.y)
        number(self.angle)
        if self.diameter is not None:
            if type(self.diameter) is not int:
                raise ValueError(tr('Enter a whole number for the diameter.'))
            number(self.diameter, 16, 4096)
        if self.turn is not None and (type(self.turn) not in (int, float) or not math.isfinite(self.turn)):
            raise ValueError(tr('The rotation period must be finite.'))

    def exchange(self, asset):
        self.asset.compatible(asset)
        if asset.kind == self.asset.kind or asset.kind in SHIPS and self.asset.kind in SHIPS:
            return replace(self, asset=asset)
        return Placement(self.id, asset, self.x, self.y)


@dataclass(frozen=True)
class Layout:
    id: str
    items: tuple = ()
    width: int = 960
    height: int = 540
    single: bool = False

    def __post_init__(self):
        key(self.id)
        if len({p.id for p in self.items}) != len(self.items):
            raise ValueError(tr('Duplicate placement ID.'))
        for value in (self.width, self.height):
            if type(value) is not int or not 64 <= value <= 16384:
                raise ValueError(tr('Enter a whole number from 64 to 16384 px for the screen size.'))
        if type(self.single) is not bool or self.single and len(self.items) != 1:
            raise ValueError(tr('Check the asset details.'))

    @classmethod
    def empty(cls):
        return cls(uuid4().hex)

    @classmethod
    def one(cls, asset):
        # The root of a standalone asset is the anchor in the user's game.
        return cls(uuid4().hex, (Placement('0' * 32, asset, 0, 0),), single=True)

    def add(self, asset):
        entry = Placement(uuid4().hex, asset, self.width / 2, self.height / 2)
        return replace(self, items=(*self.items, entry))

    def label_data(self):
        if self.single:
            return self.items[0].asset.label_data()
        return dict(kind='scene', count=len(self.items), id=self.id[:6])

    def record(self, base=None):
        if base is not None:
            base = Path(base).resolve()
        rows = []
        for p in self.items:
            a = p.asset
            rows.append(dict(id=p.id, path=relative(a.path, base), kind=a.kind, name=a.name,
                             version=a.version, x=p.x, y=p.y, angle=p.angle, diameter=p.diameter, turn=p.turn))
        return dict(format='shipkit.scene', schema=1, id=self.id, width=self.width,
                    height=self.height, single=self.single, items=rows)

    def save(self, path):
        if any(path.resolve() == p.asset.path.resolve() for p in self.items):
            raise ValueError(tr('Choose a scene filename different from the source.'))
        write_json_atomic(path, self.record(path.parent))

    @classmethod
    def parse(cls, doc, base):
        if (not isinstance(doc, dict) or doc.get('format') != 'shipkit.scene' or doc.get('schema') != 1
                or not isinstance(doc.get('items'), list)):
            raise ValueError(tr('Unsupported 2D scene.'))
        items = []
        for row in doc['items']:
            if (not isinstance(row, dict) or row.get('kind') not in PLACEMENT_TYPES or
                    not {'id', 'x', 'y'} <= row.keys() or
                    not all(isinstance(row.get(k), str) and row[k] for k in ('name', 'path', 'version'))):
                raise ValueError(tr('Check the placed assets.'))
            path = (base / row['path']).resolve()
            asset = Asset(path, row['kind'], row['name'], row['version'])
            try:
                asset = asset.verify()
            except (OSError, ValueError, TypeError, KeyError, IndexError):
                asset = replace(asset, needs_relink=True)
            items.append(Placement(row['id'], asset, row['x'], row['y'], row.get('angle', 0),
                                   row.get('diameter'), row.get('turn')))
        return cls(doc['id'], tuple(items), doc['width'], doc['height'], doc.get('single', False))
