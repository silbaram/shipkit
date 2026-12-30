"""Local pointers to successful results. Inspect the actual assets again on open."""
from dataclasses import dataclass
import json
import re
from pathlib import Path

import studio
from ship_projections import PROJECTIONS
from studio_files import write_json_atomic

from studio_i18n import Labels, tr

KINDS = Labels({'model': '3D Model', 'ships': '2D Ship', 'stack': 'Slices', 'scene': '2D Scene', 'bundle': 'Planet sheet',
         'backdrop': 'Live backdrop', 'system': '2D System'})


def result_label(kind, variant=''):
    if kind == 'ships':
        # v0.1.1 kept Korean display text in recent.json.
        view, _, count = variant.partition(':')
        legacy = re.fullmatch(r'(상면|사선) ([0-9]+)방향', variant)
        if legacy:
            view, count = ('top' if legacy[1] == '상면' else 'oblique'), legacy[2]
        if view in PROJECTIONS and count.isdecimal():
            return tr('{0} · {1} directions', PROJECTIONS[view].label, count)
    return variant or KINDS[kind]


@dataclass(frozen=True)
class Result:
    kind: str
    path: Path
    name: str
    seed: int | None = None
    source: Path | None = None
    variant: str = ''

    @property
    def folder(self):
        return self.path.parent

    @classmethod
    def ship(cls, ship):
        return cls('model', ship.folder.absolute() / 'fleet.json', ship.model.stem, ship.design.seed)

    @classmethod
    def system(cls, folder, data):
        centre = data['centre']
        return cls('system', folder.absolute() / 'system.json', centre['name'], centre['spec'].get('seed', 0))

    @property
    def label(self):
        return result_label(self.kind, self.variant)

    def record(self):
        return dict(kind=self.kind, path=str(self.path), name=self.name, seed=self.seed,
                    source=str(self.source) if self.source else None, variant=self.variant)

    @classmethod
    def parse(cls, row):
        if not isinstance(row, dict) or row.get('kind') not in KINDS:
            raise ValueError
        path, source = Path(row['path']), row.get('source')
        if (not path.is_absolute() or not isinstance(row['name'], str) or not row['name']
                or row.get('seed') is not None and type(row['seed']) is not int):
            raise ValueError
        if source is not None:
            source = Path(source)
            if row['kind'] != 'ships' or not source.is_absolute() or source.suffix.lower() != '.glb':
                raise ValueError
        return cls(row['kind'], path, row['name'], row.get('seed'), source,
                   row['variant'] if isinstance(row.get('variant'), str) else '')


class History:
    """No scanning of external drives or dependency on a GLB just to list a sheet."""
    LIMIT = 40

    def __init__(self, path, on_error=None):
        self.path = Path(path).absolute()
        self.on_error = on_error
        self.entries = []
        self.unsaved = False
        try:
            data = json.loads(self.path.read_text('utf8'))
            if isinstance(data, dict) and data.get('schema') == 1 and isinstance(data.get('results'), list):
                for row in data['results'][:self.LIMIT]:
                    try:
                        self.entries.append(Result.parse(row))
                    except (ValueError, KeyError, TypeError):
                        continue
        except (OSError, ValueError):
            pass

    def with_ships(self, ships):
        known = {r.path for r in self.entries}
        return self.entries + [r for r in map(Result.ship, ships) if r.path not in known]

    def remember(self, item, previous=None):
        if not self.unsaved and self.entries and self.entries[0] == item and previous in (None, item):
            return
        self.entries = [item, *(r for r in self.entries if r.path != item.path and r != previous)][:self.LIMIT]
        try:
            self._write()
            self.unsaved = False
        except OSError as exc:
            self.unsaved = True
            if self.on_error:
                self.on_error(exc)

    def _write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = dict(schema=1, results=[r.record() for r in self.entries])
        write_json_atomic(self.path, data)


def planet_input(folder, fallback, live):
    """A sheet is independently usable. Never infer custom layers or colours from its pixels."""
    from pixels import spec
    spec.check(fallback, live)
    try:
        data = spec.read(folder / 'source.spec.json', live=live)
    except (OSError, ValueError):
        data = {}

    def sizes(value):
        return sorted(value) if isinstance(value, list) else [value]

    if (data.get('type') == fallback['type'] and data.get('seed', 0) == fallback['seed']
            and data.get('extended_seed', False) == fallback.get('extended_seed', False)
            and sizes(data.get('pixels', 100)) == sizes(fallback['pixels'])):
        restored = {**fallback, **data}
        if live:
            restored['turn_seconds'] = fallback['turn_seconds']
        else:
            restored.pop('turn_seconds', None)
            restored['normal_map'] = fallback['normal_map']
            restored['export'] = {**data.get('export', {}), **fallback['export']}
        return restored, True
    return fallback, False


def live_input(path, text):
    """Read just the scalar properties emitted by pixels.scenes.backdrop, never run the scene."""
    values = dict(line.split(' = ', 1) for line in text.splitlines() if ' = ' in line)
    data = dict(type=json.loads(values['planet_type']), seed=int(values['planet_seed']),
                pixels=int(values['pixels']), turn_seconds=float(values['turn_seconds']))
    if 'extended_seed' in values:
        data['extended_seed'] = json.loads(values['extended_seed'])
    return planet_input(path.parent, data, True)


def inspect_result(path, previous=None, *, allow_scene=True):
    """Return the validated result plus the payload needed to restore its workspace."""
    path = Path(path).absolute()
    # A verified 3D run must also reopen in a generator-only installation.
    if path.name == 'fleet.json':
        ship = studio.saved_ship(path.parent.parent, path.parent.name)
        return Result.ship(ship), ship
    if path.suffix.lower() not in ('.json', '.tscn'):
        raise ValueError(tr('Choose a result JSON file or Godot scene.'))

    try:
        from pixels import systems
        from pixels.engine import asset_name
        from pixels.sprite_sheet import PlanetSheet, SpriteSheet
    except ModuleNotFoundError as exc:
        raise ValueError(tr('Opening a 2D result requires the Shipkit pixel module.')) from exc

    if path.suffix.lower() == '.tscn':
        text = path.read_text('utf-8-sig')
        if 'path="stack_sprite.gd"' in text:
            from pixels.delivery import stack_info
            return Result('stack', path, path.stem), stack_info(path)
        if 'path="planet_live.gd"' in text:
            data, full = live_input(path, text)
            return Result('backdrop', path, data['type'], data['seed']), (data, full)
        path = path.with_suffix('.json')
    if path.name == 'system.json':
        data = systems.load(path.parent)
        return Result.system(path.parent, data), data
    meta = json.loads(path.read_text('utf-8-sig'))
    if not isinstance(meta, dict):
        raise ValueError(tr('Choose a planet or ship sheet metadata file.'))
    if meta.get('format') == 'shipkit.scene':
        if not allow_scene:
            raise ValueError(tr('Open other scenes separately. They cannot be added as assets.'))
        from studio_scene import Layout
        return Result('scene', path, path.stem), Layout.parse(meta, path.parent)
    if path.name == 'ships.json' and 'ships' in meta:
        rows = meta['ships']
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError(tr('Select the JSON file for one ship at a time.'))
        stem = asset_name(rows[0]['name'])
        if meta.get('projection') == 'stack':
            return inspect_result(path.with_name(stem + '.tscn'))
        if stem.casefold() in ('ships', 'fleet', 'system'):
            raise ValueError(tr('Invalid ship name.'))
        path = path.with_name(stem + '.json')
    if 'directions' in meta or 'ships' in meta:
        sheet = SpriteSheet.read(path)
        variant = f'{sheet.projection}:{sheet.directions}'
        return Result('ships', path, path.stem, source=previous.source if previous else None, variant=variant), sheet
    if 'sizes' in meta:
        sheet = PlanetSheet.read(path)
        sizes = list(sheet.sizes)
        basic = dict(type=meta['type'], seed=meta.get('seed', 0), pixels=sizes if len(sizes) > 1 else sizes[0],
                     normal_map=bool(meta['sizes'][0].get('normal_map')),
                     export=dict(frames=sheet.frames, columns=sheet.columns, fps=sheet.fps))
        if 'extended_seed' in meta:
            basic['extended_seed'] = meta['extended_seed']
        data, full = planet_input(path.parent, basic, False)
        return Result('bundle', path, data['type'], data['seed']), (data, full)
    raise ValueError(tr('Select a result JSON file or scene. To load input settings, use Open settings under Planets.'))
