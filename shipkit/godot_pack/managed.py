"""Ownership and refresh policy for standalone 3D Godot projects."""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from file_publish import destination, digest, linked, publish_files

RECORD = Path('.shipkit-project.json')


def check_links(folder):
    for node in (folder, *folder.parents):
        if linked(node):
            raise ValueError(f'linked --out path: {node}')


def _path(name):
    """Only canonical, project-relative file names can enter the ownership list."""
    rel = Path(name)
    if (not rel.parts or rel.anchor or rel.as_posix() != name or '\\' in name or ':' in name
            or any(part.startswith('.') or part.endswith((' ', '.')) for part in rel.parts)
            or rel.suffix.lower() in ('.uid', '.import') or (rel.name == 'project.godot' and len(rel.parts) != 1)):
        raise ValueError(f'invalid managed path: {name!r}')
    return rel


def _checksum(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _read(record, kind):
    raw = record.read_bytes()
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise ValueError(f'invalid project record: {record}') from exc
    checksum = data.pop('checksum', None) if isinstance(data, dict) else None
    if (not checksum or data.get('format') != 1
            or not isinstance(data.get('files'), dict) or 'project.godot' not in data['files']
            or checksum != _checksum(data)):
        raise ValueError(f'invalid project record: {record}')
    if data.get('kind') != kind:
        raise ValueError(f'{record.parent} is not a managed {kind} project')
    files = {}
    for name, value in data['files'].items():
        rel = _path(name)
        if rel in files or not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
            raise ValueError(f'invalid file entry in {record}: {name}')
        files[rel] = value
    return files, sha256(raw).hexdigest()


def _verify(folder, files):
    for rel, value in files.items():
        file = destination(folder, rel)
        if not file.is_file() or digest(file) != value:
            raise ValueError(f'managed file modified or missing: {file}')


@dataclass(frozen=True)
class Installation:
    identity: tuple | None
    files: dict
    record_hash: str | None


def inspect(folder, kind):
    """Reject existing games and edits before starting a potentially long build."""
    check_links(folder)
    for parent in folder.parents:
        if os.path.lexists(parent / 'project.godot'):
            raise ValueError(f'--out is inside another Godot project: {parent}')
    if not folder.exists():
        return Installation(None, {}, None)
    if not folder.is_dir():
        raise ValueError(f'--out is not a directory: {folder}')
    stat = folder.stat()
    identity = (stat.st_dev, stat.st_ino)
    record = destination(folder, RECORD)
    if not record.exists():
        if any(folder.iterdir()):
            raise ValueError(f'no {RECORD} in non-empty --out (existing game or older build): {folder}. '
                             'Choose a new, empty --out folder.')
        return Installation(identity, {}, None)
    files, stamp = _read(record, kind)
    _verify(folder, files)
    return Installation(identity, files, stamp)


def publish(stage, folder, kind, before):
    """Keep Godot metadata local. Only seed new .import settings when absent."""
    files = {}
    imports = set()
    for file in sorted(stage.rglob('*')):
        if not file.is_file():
            continue
        rel = file.relative_to(stage)
        destination(stage, rel)
        if rel.suffix == '.import':
            imports.add(rel)
        else:
            files[_path(rel.as_posix())] = digest(file)
    if Path('project.godot') not in files:
        raise ValueError('missing staged project.godot')
    data = dict(format=1, kind=kind, files={p.as_posix(): h for p, h in files.items()})
    data['checksum'] = _checksum(data)
    (stage / RECORD).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf8')

    # The destination or its contents may have changed while Blender was running.
    if inspect(folder, kind) != before:
        raise ValueError(f'--out changed during build: {folder}')
    if before.identity is None:
        stage.rename(folder)
        return

    changes = {}
    for rel in sorted(before.files.keys() | files.keys()):
        if before.files.get(rel) == files.get(rel):
            continue
        target = destination(folder, rel)
        if rel not in before.files and target.exists():
            raise ValueError(f'file not managed by Shipkit: {target}')
        changes[rel] = rel in files
    for rel in sorted(imports):
        if not destination(folder, rel).exists():
            changes[rel] = True
    record_hash = digest(stage / RECORD)
    if before.record_hash != record_hash:
        changes[RECORD] = True
    if not changes:
        return
    expected = {**before.files, RECORD: before.record_hash}
    # A local save may also touch a file that this refresh did not replace.
    committed = {**files, RECORD: record_hash}
    publish_files(folder, stage, changes, expected=expected, on_commit=lambda: _verify(folder, committed))
