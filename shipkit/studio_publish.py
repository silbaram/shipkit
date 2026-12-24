"""Publish only an explicit, checked set of Studio-owned files into Godot 4."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tempfile
from uuid import uuid4

from file_publish import digest, linked
from pixels.engine import output_folder
from pixels.output import destination, staged_output
from studio_files import write_json_atomic
from studio_scene import key


def checked_root(folder):
    folder = Path(folder).absolute()
    for path in (folder, *folder.parents):
        if linked(path):
            raise ValueError(f'연결된 폴더에는 적용할 수 없습니다. {path}')
    return output_folder(folder)


def project_info(root):
    root = checked_root(root)
    config = destination(root, Path('project.godot'))
    text = config.read_text('utf-8-sig')
    if not re.search(r'(?m)^\s*config_version\s*=\s*5\s*$', text):
        raise ValueError('Godot 4 프로젝트의 project.godot을 선택하세요.')
    name = re.search(r'(?m)^config/name\s*=\s*"([^"]+)"', text)
    stat = root.stat()
    return dict(root=str(root), name=name[1] if name else root.name, identity=[stat.st_dev, stat.st_ino])


def inventory(folder):
    files = {}
    for file in sorted(folder.rglob('*')):
        if '.godot' in file.relative_to(folder).parts or file.suffix in ('.uid', '.import', '.log'):
            continue
        if file.is_file():
            rel = file.relative_to(folder)
            files[rel.as_posix()] = digest(destination(folder, rel))
    if 'main.tscn' not in files:
        raise ValueError('장면을 다시 준비하세요.')
    check_resources(folder, files)
    return files


def check_resources(folder, files):
    """Resolve relative Godot resources within the portable file list, including ../Planet.tscn."""
    for name in files:
        if not name.endswith('.tscn'):
            continue
        scene = destination(folder, Path(name))
        for line in scene.read_text('utf-8-sig').splitlines():
            if not line.startswith('[ext_resource '):
                continue
            path = re.search(r'\bpath="([^"]+)"', line)
            if path and ':' not in path[1] and not Path(path[1]).anchor:
                child = (scene.parent / path[1]).resolve()
                if child.is_relative_to(folder.resolve()) and child.relative_to(folder.resolve()).as_posix() in files:
                    continue
            raise ValueError(f'장면에서 참조하는 파일을 확인하세요. {name}\n{line}')


def verify(folder, files):
    for name, expected in files.items():
        f = destination(folder, Path(name))
        if not f.is_file() or digest(f) != expected:
            raise ValueError(f'외부에서 수정하거나 이동한 파일입니다. 별도로 추가하세요.\n{f}')


def clone(src, dst, files):
    for name in files:
        file = destination(dst, Path(name))
        file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(destination(src, Path(name)), file)


def next_example(parent):
    parent = checked_root(parent)
    if any((p / 'project.godot').exists() for p in (parent, *parent.parents)):
        raise ValueError('기존 Godot 프로젝트 밖에 새 예제를 저장하세요.')
    i, name = 1, 'ShipkitGame'
    while (parent / name).exists() or (parent / name).is_symlink():
        i += 1
        name = f'ShipkitGame-{i}'
    return parent / name


def install_example(prepared, target):
    """Publish by same-volume rename. Never merge into an existing folder."""
    if target != next_example(target.parent):
        raise ValueError('저장 위치가 바뀌었습니다. 상위 폴더를 다시 선택하세요.')
    inventory(prepared / 'content')
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.shipkit-') as tmp:
        copy = Path(tmp) / 'project'
        shutil.copytree(prepared, copy)
        if target.exists() or target.is_symlink():
            raise ValueError('다른 폴더를 선택하세요.')
        copy.rename(target)


def connections(store, root):
    info = project_info(root)
    for path in sorted(store.glob('*.json')):
        data = json.loads(path.read_text('utf8'))
        if data['project']['root'] == info['root']:
            if data['project']['identity'] != info['identity']:
                continue
            if path.stem != key(data['slot']):
                raise ValueError('저장된 게임 연결 정보를 확인하세요.')
            yield data


def revision(files):
    return sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


@dataclass
class Change:
    store: Path
    project: dict
    slot: str
    label: str
    source: Path
    files: dict
    before: dict | None
    undo: bool

    @property
    def folder(self):
        return Path(self.project['root']) / 'shipkit' / self.slot

    @property
    def scene_path(self):
        return f'res://shipkit/{self.slot}/main.tscn'

    @property
    def old(self):
        return self.before['files'] if self.before else {}

    @property
    def changes(self):
        names = sorted(self.files.keys() | self.old.keys())
        return {s: '추가' if s not in self.old else '제거' if s not in self.files else '변경'
                for s in names if self.files.get(s) != self.old.get(s)}

    @property
    def record(self):
        return self.store / (self.slot + '.json')

    def check(self):
        root = Path(self.project['root'])
        if project_info(root) != self.project:
            raise ValueError('프로젝트가 바뀌었습니다. project.godot을 다시 선택하세요.')
        checked_root(self.folder)
        if self.before:
            if json.loads(self.record.read_text('utf8')) != self.before:
                raise ValueError('다른 작업에서 먼저 적용했습니다. 대상을 다시 선택하세요.')
            verify(self.folder, self.old)
        elif self.folder.exists() or self.record.exists():
            raise ValueError('이미 사용 중인 장면입니다. 별도로 추가하세요.')
        for name in self.files.keys() - self.old.keys():
            target = destination(self.folder, Path(name))
            if target.exists():
                raise ValueError(f'기존 파일과 겹칩니다. 별도로 추가하세요.\n{target}')
        verify(self.source, self.files)

    def commit(self):
        self.check()
        if not self.changes:
            return False
        self.store.mkdir(parents=True, exist_ok=True)
        previous = None
        if self.before and not self.undo:
            previous = dict(files=self.old, label=self.before['label'])
            backup = self.store / self.slot / revision(self.old)
            if not backup.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=backup.parent) as temp:
                    stage = Path(temp) / 'backup'
                    clone(self.folder, stage, self.old)
                    verify(stage, self.old)
                    stage.rename(backup)
            verify(backup, self.old)
        record = dict(project=self.project, slot=self.slot, label=self.label, files=self.files,
                      revision=revision(self.files), previous=previous)
        def commit_record():
            verify(self.folder, self.files)
            write_json_atomic(self.record, record)

        if not self.before:
            # First installation cannot merge with another project or an existing slot.
            self.folder.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.folder.parent, prefix='.shipkit-') as temp:
                staged = Path(temp) / 'new'
                clone(self.source, staged, self.files)
                verify(staged, self.files)
                self.check()
                staged.rename(self.folder)
                try:
                    commit_record()
                except BaseException:
                    self.folder.rename(staged)
                    raise
        else:
            removed = [Path(n) for n in self.old.keys() - self.files.keys()]
            expected = {Path(name): checksum for name, checksum in self.old.items()}
            with staged_output(self.folder, remove=removed, expected=expected, on_commit=commit_record) as stage:
                # A texture and its metadata are a unit even when only pixels changed.
                changes = self.changes
                changed = {n: h for n, h in self.files.items() if n in changes or n.endswith('.json')}
                clone(self.source, stage, changed)
                verify(stage, changed)
                self.check()
        return True


def plan_change(store, project, prepared, label, *, link=None, undo=False):
    info = project_info(project)
    slot = key(link['slot']) if link else uuid4().hex
    if link and link['project'] != info:
        raise ValueError('연결한 프로젝트와 다른 위치입니다. 프로젝트를 다시 확인하세요.')
    if undo:
        if not link or not link.get('previous'):
            raise ValueError('되돌릴 버전이 없습니다.')
        previous = link['previous']
        files, label = previous['files'], previous['label']
        prepared = store / slot / revision(files)
    else:
        files = inventory(prepared)
    change = Change(store, info, slot, label, prepared, files, link, undo)
    change.check()
    return change
