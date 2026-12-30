"""Single-ship choices and subprocess lifecycle. No Tk or Blender dependency here."""
from dataclasses import dataclass
import json
import secrets
from pathlib import Path

import catalog
from studio_jobs import Worker
from profiles import FACTIONS, ROLES

from studio_i18n import Labels, tr

CLI = Path(__file__).resolve().parents[1] / 'shipkit.py'
# Only display text lives here. Which choices can be combined comes from the recipes.
ROLE_TEXT = Labels({
    'fighter': ('Fighter', 'Fast, agile craft'), 'corvette': ('Corvette', 'Close escort and patrol'),
    'frigate': ('Frigate', 'Fleet and convoy defense'), 'destroyer': ('Destroyer', 'Fast anti-ship attacks'),
    'cruiser': ('Cruiser', 'Long-range fire support'), 'battleship': ('Battleship', 'Heavy main batteries'),
    'carrier': ('Carrier', 'Fighter launch and service'), 'transport': ('Transport', 'Cargo and fuel transport'),
    'freighter': ('Freighter', 'Bulk cargo transport'), 'miner': ('Miner', 'Prospecting and mining'),
})
FACTION_TEXT = Labels({
    'regular': ('Vanguard', 'Blue-gray armor and angular stealth hull'),
    'outlaw': ('Corsair', 'Graphite hull and asymmetric gear'),
    'sovereign': ('Sovereign', 'Pearl armor with gold trim'),
})
VARIANT_TEXT = Labels({
    None: ('Standard hull', 'Seed controls hull and equipment.'),
    'interceptor': ('Interceptor', 'Light fixed guns intercept fighters.'),
    'strike': ('Strike', 'Heavier faction-specific weapons.'),
    'escort': ('Escort', 'Defensive guns below the hull.'),
    'patrol': ('Patrol', 'Sensors scan the surrounding area.'),
    'early': ('Early', 'Lightest armament in the family.'),
    'refit': ('Refit', 'One more weapon than Early.'),
    'heavy': ('Heavy', 'One more weapon than Refit.'),
    'aa': ('Anti-air', 'Small turrets cover multiple angles.'),
    'missile': ('Missile', 'Vertical launchers or heavy torpedoes.'),
    'recon': ('Recon', 'Scout sensors ahead of the bridge.'),
    'launch': ('Launch', 'Long launch lane and wide hangar.'),
    'service': ('Service', 'Split hangar with service bays.'),
    'haul': ('Hauler', 'Cargo racks or pods.'),
    'fuel': ('Tanker', 'Refueling tanks.'),
    'bore': ('Borer', 'Long drill and tall ore bins.'),
    'survey': ('Survey', 'Short drill and survey sensors.'),
})


def role_names():
    found = catalog.role_names()
    return [r for r in ROLES if r in found] + [r for r in found if r not in ROLES]


def looks(recipe):
    return tuple(k for k, weight in catalog.shares(recipe).items() if weight > 0)


def variants(recipe, look):
    family = (recipe.get('looks', {}).get(look) or {}).get('family')
    return (None, *family['variants']) if family else (None,)


def parse_seed(value):
    value = value.strip()
    if not value.isdecimal():
        raise ValueError(tr('Enter a whole number of 0 or more for the seed.'))
    return int(value)


@dataclass(frozen=True)
class Design:
    role: str = 'fighter'
    look: str = 'regular'
    variant: str | None = None
    seed: int = 0
    profile: str = 'game'
    wear: bool = False
    embed: bool = False
    parent: Path = catalog.STUDIO_DIR
    part: str | None = None

    def args(self, *, preview=True):
        args = ['build', '--roles', self.role, '--look', FACTIONS[self.look],
                '--seed', str(self.seed), '--profile', self.profile]
        if preview: args += ['--preview', 'studio']
        if self.variant: args += ['--variant', self.variant]
        if self.part: args += ['--part', self.part]
        if self.wear: args.append('--wear')
        if self.embed: args.append('--embed-textures')
        return args

    def filename(self):
        names, lk = catalog.selection(self.role, self.look, self.variant)
        if len(names) != 1 or self.variant == 'all' or self.profile not in ('game', 'hi'):
            raise ValueError(tr('Choose one class, variant and quality level.'))
        catalog.check_part(self.role, lk, self.variant, self.part)
        return catalog.seed_plan(names, self.seed, lk, self.variant)[0]['file']


def next_seed(seed, step):
    if step is None:
        # Exclude the number already in the field.
        value = secrets.randbelow(1_000_000)
        return value + (value >= seed)
    return max(0, seed + step)


class Ship:
    """One verified output folder. Keep its settings separate from the live form."""
    def __init__(self, design, folder, filename=None):
        self.design, self.folder = design, folder
        self.filename = filename or design.filename()
        self.model = folder / self.filename
        self.blueprint = self.model.with_suffix('.spec.json')
        self.preview = self.image('persp')

    def image(self, view):
        return self.folder / f'preview_{self.model.stem}_{view}.png'

    def load(self):
        rows = json.loads((self.folder / 'fleet.json').read_text(encoding='utf-8'))
        if len(rows) != 1 or rows[0]['file'] != self.filename:
            raise ValueError(tr('The files do not match fleet.json.'))
        row = rows[0]
        spec = json.loads(self.blueprint.read_text(encoding='utf-8'))
        args = catalog.rebuild_args(row, spec, direct=True)
        if (row.get('manual_part') != self.design.part or spec.get('manual_part') != self.design.part or
                row['parts'] != [p['use'] for p in spec['parts']] or
                self.design.part and catalog.with_part(spec, self.design.part) != spec):
            raise ValueError(tr('The selected part differs from the blueprint.'))
        if (row['seed'] != spec['seed'] or row['role'] != self.design.role or spec['role'] != row['role'] or
                row['look'] != self.design.look or spec['look'] != self.design.look or
                spec.get('variant') != self.design.variant or row.get('variant') != self.design.variant or
                args[2] != self.design.profile or
                bool(spec.get('wear')) != self.design.wear or row['textures_embedded'] != self.design.embed):
            raise ValueError(tr('The ship settings differ from its saved blueprint.'))
        if (not row.get('size_m') or not row.get('length_m') or not row.get('mb') or
                not isinstance(row.get('weapons'), list) or not isinstance(spec.get('parts'), list)):
            raise ValueError(tr('Dimensions or equipment data are missing.'))
        for item in row['textures']:
            if not isinstance(item, str) or not item.startswith('textures/') or item != 'textures/' + Path(item).name:
                raise ValueError(tr('Invalid texture path.'))
        for path in (self.model, *(self.folder / item for item in row['textures'])):
            if not path.is_file():
                raise FileNotFoundError(tr('Source file not found.\n{0}', path))
        self.row, self.spec = row, spec
        return row

    def command(self):
        return 'python shipkit.py ' + ' '.join(catalog.rebuild_args(self.row, self.spec, direct=True)) + ' --preview studio'


def saved_ship(run, profile=None):
    """Only the verified profile of a completed Studio run can enter either history."""
    log = run / 'build.log'
    if (run / '.studio-pending').exists():
        raise ValueError(tr('Choose the game or hi folder of a completed Studio ship.'))
    with log.open('rb') as f:
        f.seek(max(0, log.stat().st_size - 4096))
        tail = f.read()
    verified = next((p for p in ('game', 'hi') if f'[{p}] verify: 1 of 1 ok'.encode() in tail), None)
    if not verified or (profile and profile != verified) or not run.name.startswith('seed-'):
        raise ValueError(tr('Only verified ships can be opened.'))
    folder = run.absolute() / verified
    [row] = json.loads((folder / 'fleet.json').read_text(encoding='utf-8'))
    seed = parse_seed(folder.parent.name.split('-')[1])
    design = Design(row['role'], row['look'], row.get('variant'), seed, verified,
                    bool(row.get('wear')), row['textures_embedded'], run.parent, row.get('manual_part'))
    ship = Ship(design, folder)
    ship.load()
    return ship


def recent(parent, limit=20):
    """Read successful single-ship Studio runs, including existing 15-2 output folders."""
    found = []
    for log in parent.glob('seed-*/build.log'):
        try:
            found.append((log.stat().st_mtime_ns, log))
        except OSError:
            continue
    ships = []
    for _, log in sorted(found, reverse=True):
        try:
            ship = saved_ship(log.parent)
        except (OSError, ValueError, KeyError, TypeError, IndexError, SystemExit):
            continue
        ships.append(ship)
        if len(ships) == limit: break
    return ships


class Build(Ship, Worker):
    def __init__(self, design):
        filename = design.filename()  # Validate before reserving a destination.
        root = catalog.reserve_folder(design.seed, design.parent.absolute())
        super().__init__(design, root / design.profile, filename)
        self.pending = root / '.studio-pending'
        self.pending.touch()
        self.launch([str(CLI), *design.args(), '--out', str(root)], root / 'build.log', tr('Building'))

    def result(self):
        super().result()
        row = self.load()
        if not self.preview.is_file(): raise FileNotFoundError(self.preview)
        self.pending.unlink(missing_ok=True)
        return row


class Render(Worker):
    def __init__(self, ships, view):
        self.view = view
        self.ships = ships
        renderer = Path(__file__).with_name('rend.py')
        self.launch([str(renderer), view, *(str(s.model) for s in ships)],
                    ships[-1].folder.parent / 'render.log', tr('Rendering preview'))
