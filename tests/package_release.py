"""Build the source ZIP from the Git index and verify the files a user receives."""
import argparse
import hashlib
import ntpath
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_docs import ROOT, check

VERSION = '0.1.1'
RELEASE_DATE = '2026-12-24'
NAME = f'shipkit-{VERSION}'
SOURCE_DIRS = ('backdrop', 'design_system', 'docs', 'godot', 'licenses', 'pixelplanets',
               'preview', 'shipkit', 'tests')
SOURCE_FILES = (
    'README.md', 'README.en.md', 'LICENSE', 'setup.cmd', 'studio.cmd', 'shipkit.py',
    'requirements.txt', 'requirements-2d.txt', '.gitattributes', '.gitignore',
    '.github/workflows/ci.yml',
)
SOURCES = SOURCE_FILES + SOURCE_DIRS
EXCLUDED = {'.git', '.godot', 'bpyenv', '__pycache__', 'node_modules', '.env'}
EXCLUDED_SUFFIXES = {'.exe', '.dll', '.pyc', '.log', '.uid', '.zip'}
REQUIRED = {
    'README.md', 'README.en.md', 'setup.cmd', 'studio.cmd', 'shipkit.py',
    'requirements.txt', 'requirements-2d.txt', 'docs/14_release.md', 'docs/14_release.en.md',
    'shipkit/studio_ui.py', 'shipkit/roles/fighter.json', 'shipkit/textures/hull_base.png',
    'preview/index.html', 'preview/app.js', 'preview/make_samples.py',
    'godot/prototype/project.godot', 'godot/benchmark/project.godot', 'pixelplanets/project.godot',
    'LICENSE', 'licenses/SpaceshipGenerator-LICENSE.txt', 'licenses/webgl-noise-LICENSE.txt',
    'backdrop/LICENSES.md', 'backdrop/LICENSES.ko.md', 'pixelplanets/LICENSE',
    'pixelplanets/addons/gdgifexporter/LICENSE', 'pixelplanets/addons/gdgifexporter/gif-lzw/LICENSE',
    'pixelplanets/Silkscreen-OFL.txt', 'pixelplanets/tools/ships/ply2d-LICENSE.txt',
}


def archive_files(archive):
    """Check Windows extraction rules even when building on Linux."""
    files = set()
    seen = set()
    for entry in archive.infolist():
        name = entry.filename
        path = PurePosixPath(name)
        key = path.as_posix().casefold()
        if (not path.parts or path.parts[0] != NAME or '..' in path.parts or '\\' in name
                or ntpath.isreserved(name) or path.as_posix() != name.removesuffix('/')
                or (len(path.parts) == 1 and not entry.is_dir())
                or stat.S_ISLNK(entry.external_attr >> 16) or key in seen):
            raise ValueError(f'Invalid or duplicate release path: {name}')
        seen.add(key)
        if any(part in EXCLUDED or part.startswith('.env.') for part in key.split('/')):
            raise ValueError(f'Unexpected release path: {name}')
        if entry.is_dir():
            continue
        rel = path.relative_to(NAME).as_posix()
        if ((path.parts[1] not in SOURCE_DIRS and rel not in SOURCE_FILES)
                or path.suffix.lower() in EXCLUDED_SUFFIXES):
            raise ValueError(f'Unexpected release file: {rel}')
        files.add(rel)
    return files


def verify(archive):
    """Validate notices, launchers and documentation inside the ZIP."""
    files = archive_files(archive)
    if missing := REQUIRED - files:
        raise ValueError(f'Missing release files: {sorted(missing)}')
    if bad := archive.testzip():
        raise ValueError(f'Corrupt ZIP member: {bad}')
    for file in REQUIRED:
        if not archive.getinfo(f'{NAME}/{file}').file_size:
            raise ValueError(f'Empty release file: {file}')
    for launcher in ('setup.cmd', 'studio.cmd'):
        data = archive.read(f'{NAME}/{launcher}')
        if b'\r\n' not in data or re.search(rb'[\r\n]', data.replace(b'\r\n', b'')):
            raise ValueError(f'Expected Windows line endings: {launcher}')
    pages = {p: archive.read(f'{NAME}/{p}').decode('utf-8-sig') for p in files if p.endswith('.md')}
    for guide in ('docs/14_release.md', 'docs/14_release.en.md'):
        downloads = set(re.findall(r'\bshipkit-[\w.-]+\.zip(?:\.\w+)?\b', pages[guide]))
        if downloads != {f'{NAME}.zip', f'{NAME}.zip.sha256'}:
            raise ValueError(f'Update the ZIP and checksum filenames in {guide}')
    errors, counts = check(files, pages)
    if errors:
        raise ValueError('\n'.join(errors))
    print(f"{len(files)} files, {len(pages)//2} language pairs, {counts['links']} local links OK")


def build(destination):
    if destination.exists():
        raise FileExistsError(f'Choose a new output directory: {destination}')
    if not (ROOT / '.git').exists():
        raise ValueError('Build the distribution from a Git checkout.')
    # Snapshot the index once. The same tree and release date give stable ZIP timestamps.
    diff = subprocess.run(['git', '-c', 'core.safecrlf=false', 'diff', '--quiet', '--', *SOURCES], cwd=ROOT)
    if diff.returncode == 1:
        raise ValueError('Review unstaged changes to distribution files before packaging.')
    diff.check_returncode()
    tree = subprocess.check_output(['git', 'write-tree'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp)
        path = stage / f'{NAME}.zip'
        subprocess.run(['git', '-c', 'core.autocrlf=false', 'archive', '--format=zip',
                        f'--prefix={NAME}/', f'--mtime={RELEASE_DATE}T00:00:00Z',
                        f'--output={path}', tree, *SOURCES],
                       cwd=ROOT, check=True, env=dict(os.environ, TZ='UTC'))
        with ZipFile(path) as archive:
            verify(archive)
        with path.open('rb') as stream:
            checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
        (stage / f'{path.name}.sha256').write_bytes(f'{checksum}  {path.name}\n'.encode('ascii'))
        stage.rename(destination)
    print(destination / path.name)
    print(f'SHA-256 {checksum}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'out/releases' / VERSION)
    args = parser.parse_args()
    try:
        build(args.out.absolute())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Release build failed: {exc}\n')
