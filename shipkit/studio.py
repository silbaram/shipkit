"""Single-ship choices and subprocess lifecycle. No Tk or Blender dependency here."""
from dataclasses import dataclass
import json
import secrets
from pathlib import Path

import catalog
from studio_jobs import Worker
from profiles import FACTIONS, ROLES

CLI = Path(__file__).resolve().parents[1] / 'shipkit.py'
# Only display text lives here. Which choices can be combined comes from the recipes.
ROLES_KO = {
    'fighter': ('전투기', '날렵한 소형 기체'), 'corvette': ('코르벳', '근거리 호위와 초계'),
    'frigate': ('호위함', '함대와 수송선 보호'), 'destroyer': ('구축함', '기동전과 대함 공격'),
    'cruiser': ('순양함', '장거리 작전과 화력 지원'), 'battleship': ('전함', '대형 주포를 갖춘 주력함'),
    'carrier': ('항모', '함재기 출격과 정비'), 'transport': ('수송선', '화물과 연료 운송'),
    'freighter': ('대형 화물선', '대량 화물 운송'), 'miner': ('채굴선', '광물 탐사와 채굴'),
}
LOOKS_KO = {
    'regular': ('이지스 네이비', '청회색 장갑과 각진 스텔스 선체'),
    'outlaw': ('커세어', '흑연빛 선체와 비대칭 장비'),
    'sovereign': ('소버린', '진주빛 곡면 장갑과 금색 장식'),
}
VARIANTS_KO = {
    None: ('기본형', '씨앗에 따라 선체와 장비를 함께 정합니다.'),
    'interceptor': ('요격형', '가벼운 고정포로 적기를 요격합니다.'),
    'strike': ('타격형', '세력별 공격 무장을 강화합니다.'),
    'escort': ('호위형', '선체 아래에 방어포를 답니다.'),
    'patrol': ('초계형', '주변을 감시하는 센서를 답니다.'),
    'early': ('초기형', '계열에서 무장이 가장 가볍습니다.'),
    'refit': ('개량형', '초기형에 무장을 하나 추가합니다.'),
    'heavy': ('중무장형', '개량형보다 무장을 하나 더 답니다.'),
    'aa': ('대공형', '작은 포탑을 여러 방향으로 배치합니다.'),
    'missile': ('미사일형', '수직 발사관이나 중어뢰를 답니다.'),
    'recon': ('정찰형', '함교 앞쪽에 정찰 센서를 답니다.'),
    'launch': ('출격형', '긴 발진 통로와 넓은 격납구를 씁니다.'),
    'service': ('정비형', '격납구를 나누고 정비 공간을 둡니다.'),
    'haul': ('적재형', '화물 적재대나 적재용 포드를 답니다.'),
    'fuel': ('급유형', '연료 공급용 탱크를 답니다.'),
    'bore': ('굴착형', '긴 드릴과 높은 광석통을 답니다.'),
    'survey': ('탐사형', '짧은 드릴과 탐사 센서를 답니다.'),
}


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
        raise ValueError('씨앗은 0 이상의 정수로 입력하세요.')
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
            raise ValueError('함종, 임무형, 출력 품질을 하나씩 선택하세요.')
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
            raise ValueError('생성한 파일과 fleet.json의 기록이 일치하지 않습니다.')
        row = rows[0]
        spec = json.loads(self.blueprint.read_text(encoding='utf-8'))
        args = catalog.rebuild_args(row, spec, direct=True)
        if (row.get('manual_part') != self.design.part or spec.get('manual_part') != self.design.part or
                row['parts'] != [p['use'] for p in spec['parts']] or
                self.design.part and catalog.with_part(spec, self.design.part) != spec):
            raise ValueError('부품 선택과 설계도가 일치하지 않습니다.')
        if (row['seed'] != spec['seed'] or row['role'] != self.design.role or spec['role'] != row['role'] or
                row['look'] != self.design.look or spec['look'] != self.design.look or
                spec.get('variant') != self.design.variant or row.get('variant') != self.design.variant or
                args[2] != self.design.profile or
                bool(spec.get('wear')) != self.design.wear or row['textures_embedded'] != self.design.embed):
            raise ValueError('이 배의 설정이 저장된 설계도와 일치하지 않습니다.')
        if (not row.get('size_m') or not row.get('length_m') or not row.get('mb') or
                not isinstance(row.get('weapons'), list) or not isinstance(spec.get('parts'), list)):
            raise ValueError('크기나 장비 정보가 없습니다.')
        for item in row['textures']:
            if not isinstance(item, str) or not item.startswith('textures/') or item != 'textures/' + Path(item).name:
                raise ValueError('텍스처 경로가 올바르지 않습니다.')
        for path in (self.model, *(self.folder / item for item in row['textures'])):
            if not path.is_file():
                raise FileNotFoundError(f'원본 파일을 찾을 수 없습니다.\n{path}')
        self.row, self.spec = row, spec
        return row

    def command(self):
        return 'python shipkit.py ' + ' '.join(catalog.rebuild_args(self.row, self.spec, direct=True)) + ' --preview studio'


def saved_ship(run, profile=None):
    """Only the verified profile of a completed Studio run can enter either history."""
    log = run / 'build.log'
    if (run / '.studio-pending').exists():
        raise ValueError('제작을 마친 Studio 함선의 game 또는 hi 폴더를 선택하세요.')
    with log.open('rb') as f:
        f.seek(max(0, log.stat().st_size - 4096))
        tail = f.read()
    verified = next((p for p in ('game', 'hi') if f'[{p}] verify: 1 of 1 ok'.encode() in tail), None)
    if not verified or (profile and profile != verified) or not run.name.startswith('seed-'):
        raise ValueError('검증을 마친 함선만 열 수 있습니다.')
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
        self.launch([str(CLI), *design.args(), '--out', str(root)], root / 'build.log', '생성 중')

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
                    ships[-1].folder.parent / 'render.log', '미리보기 렌더 중')
