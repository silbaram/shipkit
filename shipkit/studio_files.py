"""Portable Studio settings and deliberate delivery of one selected ship. No Tk or bpy import."""
from dataclasses import replace
from importlib import metadata
import json
from pathlib import Path
import re
import shutil
import tempfile

import catalog
import credits
from profiles import FACTIONS, LOOK_OF
from studio import CLI, Design, Ship, Worker

from studio_i18n import tr

FORMAT = 'shipkit.studio'
SCHEMA = 1
GENERATOR = '15-5'


def bpy_version():
    try:
        return metadata.version('bpy')
    except metadata.PackageNotFoundError:
        return None


def check_parts(names):
    for name in names:
        if (not re.fullmatch(r'[a-zA-Z0-9_]+', name)
                or not (Path(catalog.HERE) / 'parts' / (name + '.json')).is_file()):
            raise ValueError(tr('Blueprint part not found. {0}', name))


def used_parts(spec):
    return [spec['hull'], spec['nose'], *(p['use'] for p in spec['parts'])]


def write_json_atomic(path, data):
    """Keep the old file intact even if writing or closing the temporary file fails."""
    stream = tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8', suffix='.tmp')
    tmp = Path(stream.name)
    try:
        with stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def save_settings(path, design, ship=None):
    """Persist the inputs, never a reference to a local export directory or executable."""
    design.filename()
    settings = dict(format=FORMAT, schema=SCHEMA, generator_version=GENERATOR, bpy_version=bpy_version(),
                    role=design.role, faction=FACTIONS[design.look], variant=design.variant, seed=design.seed,
                    profile=design.profile, wear=design.wear, embed_textures=design.embed, manual_part=design.part)
    if ship and ship.design == design:
        settings['required_parts'] = sorted(set(used_parts(ship.spec)))
    if path.exists():
        existing = json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(existing, dict) or existing.get('format') != FORMAT:
            raise ValueError(tr('Only settings files can be overwritten. Choose a new name.'))
    write_json_atomic(path, settings)


def from_spec(path, spec, parent, notes):
    """Recover the input number from an exported spec, including a balanced retry and --variant all."""
    role = spec['role']
    match = re.fullmatch(re.escape(role) + r'-(\d+)(?:r\d+)?', spec['seed'])
    if not match: raise ValueError(tr('Cannot read the input seed from the blueprint.'))
    seed = int(match[1])
    if spec.get('family_seed', seed) != seed:
        raise ValueError(tr('The family and blueprint seeds differ.'))
    check_parts(used_parts(spec))
    profile = catalog.spec_profile(spec)
    if not profile:
        notes.append(tr('Unknown output quality. Using Game.'))
    elif profile == 'ultra':                       # Studio builds game and hi; an ultra ship is the hi one with closer levels
        notes.append(tr('Studio opens ultra blueprints in High (hi). To rebuild at ultra quality, use --profile ultra on the command line.'))
        profile = 'hi'
    manifest = path.parent / 'fleet.json'
    embed = None
    if manifest.is_file():
        file = path.name.removesuffix('.spec.json') + '.glb'
        rows = json.loads(manifest.read_text(encoding='utf-8'))
        embed = next((r['textures_embedded'] for r in rows
                      if r['file'] == file and r['seed'] == spec['seed'] and r['look'] == spec['look']), None)
    if embed is None:
        notes.append(tr('Unknown texture embedding setting. Using shared textures.'))
    part = spec.get('manual_part')
    if part and catalog.with_part(spec, part) != spec:
        raise ValueError(tr('The selected part differs from the saved blueprint.'))
    return Design(role, spec['look'], spec.get('variant'), seed, profile or 'game',
                  spec.get('wear', False), embed or False, parent, part)


def load_settings(path, parent):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict): raise ValueError(tr('Choose Shipkit settings or a blueprint.'))
    notes = []
    try:
        if data.get('format') == FORMAT:
            if data.get('schema') != SCHEMA:
                raise ValueError(tr('Unsupported settings file format.'))
            check_parts(data.get('required_parts', []))
            for field, label, current in [('generator_version', tr('Generator'), GENERATOR), ('bpy_version', 'bpy', bpy_version())]:
                if data.get(field) != current:
                    notes.append(tr('Different {0} versions can change the result. Saved {1} / current {2}', label, data.get(field), current))
            d = Design(data['role'], LOOK_OF[data['faction']], data['variant'], data['seed'], data['profile'],
                       data['wear'], data['embed_textures'], parent, data['manual_part'])
        elif 'parts' in data and 'seed' in data:
            d = from_spec(path, data, parent, notes)
        else:
            raise ValueError(tr('Choose Shipkit settings or a blueprint.'))
        if (not isinstance(d.role, str) or d.role not in catalog.role_names() or
                type(d.seed) is not int or d.seed < 0 or type(d.wear) is not bool or type(d.embed) is not bool or
                d.look not in FACTIONS or catalog.shares(catalog.recipe(d.role)).get(d.look, 0) <= 0):
            raise ValueError(tr('Check the ship class, faction, seed and output options.'))
        d.filename()
    except (KeyError, TypeError, AttributeError, SystemExit) as exc:
        raise ValueError(tr('Invalid settings or blueprint field. {0}', exc)) from exc
    return d, notes


def copy_pack(ship, parent):
    """Copy only manifest assets to a new pack. Publish fleet.json last."""
    ship.load()
    paths = [ship.model, ship.blueprint, *(ship.folder / name for name in ship.row['textures']),
             ship.folder / 'fleet.json']
    for path in paths:
        if not path.resolve().is_relative_to(ship.folder.resolve()):
            raise ValueError(tr('Cannot export files outside the work folder. {0}', path.name))
    target = catalog.reserve_folder(ship.design.seed, parent) / ship.design.profile
    target.mkdir()
    for src in paths:
        dest = target / src.relative_to(ship.folder)
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(src, dest)
        if src == ship.model:
            credits.write(target, credits.parts('model', [credits.origin(dest)]))
    return target


class Export(Worker):
    """Build a different finish in isolation, and deliver it only after verification."""
    def __init__(self, source, design, parent):
        self.parent = parent
        self.source = source
        self.temp = tempfile.TemporaryDirectory(prefix='shipkit-export-')
        root = Path(self.temp.name)
        self.ship = Ship(design, root / design.profile)
        self.launch([str(CLI), *design.args(preview=False), '--out', str(root)],
                    source.folder.parent / 'export.log', tr('Exporting'))

    def result(self):
        super().result()
        self.ship.load()
        def layout(spec):
            return {k: v for k, v in spec.items() if k not in ('bevel_segments', 'bevel_limit', 'bevel_profile')}
        if layout(self.source.spec) != layout(self.ship.spec):
            raise ValueError(tr('Export stopped because the rebuilt design differs from the selected ship.'))
        return copy_pack(self.ship, self.parent)


def export_ship(ship, parent, profile, embed):
    ship.load()
    design = replace(ship.design, profile=profile, embed=embed)
    if design == ship.design:
        return copy_pack(ship, parent)
    return Export(ship, design, parent)
