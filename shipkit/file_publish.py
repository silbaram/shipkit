"""File-level publishing shared by the 2D exporters and 3D Godot installer."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import stat
import sys
from tempfile import mkdtemp


def digest(file):
    h = sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def destination(folder, relative):
    """Reject links (including Windows junctions) even if they point inside the project."""
    if relative.anchor or '..' in relative.parts or not relative.parts:
        raise ValueError(f'invalid output path: {relative}')
    target = folder
    for part in relative.parts:
        target = target / part
        if linked(target):
            raise ValueError(f'linked output path: {target}')
    if target.exists() and not target.is_file():
        raise ValueError(f'expected a file: {target}')
    return target


def _move_new(source, target):
    """Move a staged file without overwriting a file created since the check."""
    if os.name == 'nt':
        source.rename(target)  # Windows refuses any existing target.
    else:
        # POSIX rename replaces its destination. Both files are on the same volume.
        target.hardlink_to(source)
        source.unlink()


def _rollback(folder, backup, saved, installed, created):
    """Restore independent files even if a local edit blocks one restoration."""
    conflicts = []
    for rel in reversed(installed):
        try:
            target = destination(folder, rel)
            if not target.exists():
                continue
            original, checksum = installed[rel]
            if os.path.samestat(original, target.stat()) and digest(target) == checksum:
                target.unlink()
            else:
                conflicts.append(rel)
        except (OSError, ValueError):
            conflicts.append(rel)
    for rel in reversed(saved):
        try:
            old = backup / rel
            if old.exists():
                target = destination(folder, rel)
                # A POSIX hard link can exist at both names if interrupted before unlink.
                if not target.exists() or not target.samefile(old):
                    _move_new(old, target)
        except (OSError, ValueError):
            conflicts.append(rel)
    for directory in reversed(created):
        try:
            directory.rmdir()
        except OSError:
            pass  # A concurrent writer may have added files. Never clear the directory.
    if conflicts:
        raise OSError(f'could not restore {folder / conflicts[0]}, backups retained in {backup}')
    shutil.rmtree(backup)


def publish_files(folder, stage, changes, *, expected=None, on_commit=None, create_only=()):
    """Apply ordered relative paths. A false value means retire the old file."""
    if not changes:
        if on_commit is not None:
            on_commit()
        return
    # A failed restore must leave its backups outside the disposable staging area.
    backup = Path(mkdtemp(dir=folder, prefix='.previous-')).resolve()
    if backup.parent != folder.resolve():
        raise ValueError(f'invalid backup directory: {backup}')
    saved, installed, created = [], {}, []
    try:
        for rel, install in changes.items():
            target = destination(folder, rel)
            exists = target.exists()
            if exists and rel in create_only:
                raise FileExistsError(f'file appeared during export: {target}')
            if expected is not None and exists != (expected.get(rel) is not None):
                raise ValueError(f'file changed before publication: {target}')
            if install:
                source = destination(stage, rel)
                incoming = source.stat(), digest(source)
            if exists:
                if not target.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                    raise PermissionError(f'read-only output file: {target}')
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                # Track the move first. Ctrl+C may arrive just after the OS rename.
                saved.append(rel)
                _move_new(target, backup / rel)
                # Check exactly the version we moved, including edits made during publication.
                if expected is not None and digest(backup / rel) != expected[rel]:
                    raise ValueError(f'file changed before publication: {target}')
            if install:
                parent = folder
                for part in rel.parts[:-1]:
                    parent /= part
                    if not parent.exists():
                        parent.mkdir()
                        created.append(parent)
                installed[rel] = incoming
                _move_new(source, target)
        if on_commit is not None:
            on_commit()
    except BaseException:
        _rollback(folder, backup, saved, installed, created)
        raise
    try:
        shutil.rmtree(backup)
    except OSError as exc:
        # The output and its record have both committed. Retrying could be destructive.
        print(f'Warning: update completed, could not remove backup {backup}: {exc}', file=sys.stderr)
